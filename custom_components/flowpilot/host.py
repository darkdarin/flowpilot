"""Host operations Home Assistant performs for the FlowPilot runtime (ADR-014)."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

import probatio
from homeassistant.components import conversation, stt, tts
from homeassistant.components.conversation import async_converse
from homeassistant.components.conversation.agent_manager import async_get_agent
from homeassistant.components.homeassistant.exposed_entities import async_should_expose
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import Context, HomeAssistant, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import intent, llm
from homeassistant.helpers.json import JSONEncoder

from . import announce, music, timers
from .client import FlowPilotClient, HostHandler, HostRequest
from .const import (
    ATTACH_TIMEOUT_S,
    CONF_TIMER_DEVICE,
    DEFAULT_AGENT_ID,
    DOMAIN,
    HOST_OP_CONVERSATION,
    HOST_OP_ENTITIES,
    HOST_OP_LLM_CALL,
    HOST_OP_LLM_TOOLS,
    HOST_OP_NAMES,
    HOST_OP_PEOPLE,
    HOST_OP_SERVICE_CALL,
    HOST_OP_STT,
    HOST_OP_TTS,
    HOST_OP_TURN_WHERE,
    INNER_CONVERSATION_PREFIX,
    OPTION_AREA,
    OPTION_CONVERSATION,
    OPTION_STT,
    OPTION_TTS,
    OPTION_USER,
)
from .wav import open_wav

# The Assist API's tool that tells the state of the exposed devices (``GetLiveContext``, named
# ``homeassistant__GetLiveContext`` since Home Assistant 2026.10)
LIVE_CONTEXT = "GetLiveContext"


def live_context_tool(api: llm.APIInstance) -> str | None:
    """The name of the Assist API's live context tool, if it offers one."""
    return next(
        (
            t.name
            for t in api.tools
            if t.name == LIVE_CONTEXT or t.name.endswith(f"__{LIVE_CONTEXT}")
        ),
        None,
    )


async def live_context(api: llm.APIInstance) -> str | None:
    """What the live context tool answers now (the exposed devices, their areas and states), or
    None without the tool or when it fails."""
    if (name := live_context_tool(api)) is None:
        return None
    try:
        result = await api.async_call_tool(llm.ToolInput(tool_name=name, tool_args={}))
    except HomeAssistantError, ValueError:
        return None
    text = result.data.get("result") if not result.error else None
    return str(text) if text else None


def targets_in_area(
    hass: HomeAssistant, response: Any, satellite_id: str | None, device_id: str | None
) -> bool:
    """Whether a done command touched only devices in the area of the satellite that heard it
    (as assist_pipeline decides to play its acknowledge sound)."""
    states = getattr(response, "matched_states", None)
    if getattr(response, "response_type", None) is not intent.IntentResponseType.ACTION_DONE:
        return False
    return entities_in_area(hass, [s.entity_id for s in states or []], satellite_id, device_id)


def targets(response: Any) -> int:
    """How many entities a done command touched; none for an answer without devices (what time
    it is, the weather), which Home Assistant's own pipeline never confirms with a sound."""
    if getattr(response, "response_type", None) is not intent.IntentResponseType.ACTION_DONE:
        return 0
    return len(getattr(response, "matched_states", None) or [])


def area_of(hass: HomeAssistant, satellite_id: str | None, device_id: str | None) -> str | None:
    """The area of the satellite (or device) that heard the turn: the satellite entity's own area,
    else its device's."""
    entities, devices = er.async_get(hass), dr.async_get(hass)
    if satellite_id and (satellite := entities.async_get(satellite_id)) is not None:
        if satellite.area_id:
            return satellite.area_id
        device_id = satellite.device_id or device_id
    device = devices.async_get(device_id) if device_id else None
    return dr.async_get_effective_area_id(hass, device) if device else None


def tool_entities(data: Any) -> list[str]:
    """The entities a Home Assistant intent tool acted on, from its result."""
    if not isinstance(data, dict) or data.get("response_type") != "action_done":
        return []
    found = (data.get("data") or {}).get("success") or []
    return [
        str(t["id"])
        for t in found
        if isinstance(t, dict) and t.get("type") == "entity" and t.get("id")
    ]


def entity_area(hass: HomeAssistant, entry: er.RegistryEntry) -> str | None:
    """The area of an entity: its own, else its device's."""
    if entry.area_id is None and entry.device_id:
        device = dr.async_get(hass).async_get(entry.device_id)
        return dr.async_get_effective_area_id(hass, device) if device else None
    return entry.area_id


def entities_in_area(
    hass: HomeAssistant, entity_ids: list[str], satellite_id: str | None, device_id: str | None
) -> bool:
    """Whether every entity is in the area of the satellite (or device) that heard the turn."""
    if not entity_ids:
        return False
    entities = er.async_get(hass)
    area_id = area_of(hass, satellite_id, device_id)
    if area_id is None:
        return False
    for entity_id in entity_ids:
        entry = entities.async_get(entity_id)
        if entry is None or entity_area(hass, entry) != area_id:
            return False
    return True


class LoopError(Exception):
    """The graph asked to run a FlowPilot entity from inside FlowPilot."""


class HostOpError(Exception):
    """A host operation cannot be performed with the given arguments."""


async def _nothing_held(satellite_id: str | None) -> None:
    return None


async def recognized_intent(
    hass: HomeAssistant,
    agent_id: str,
    text: str,
    language: str | None,
    device_id: str | None,
    satellite_id: str | None,
) -> str | None:
    """The built-in intent Home Assistant's own agent would run for ``text``, without running
    it; None for another agent, a sentence of the household's own (custom sentences, sentence
    triggers) or no full match. Uses the recognition Home Assistant's Assist debug tool uses
    (``async_debug_recognize``; tests/test_quick_commands.py guards it)."""
    agent = async_get_agent(hass, agent_id)
    recognize = getattr(agent, "async_debug_recognize", None)
    if recognize is None:
        return None
    found = await recognize(
        conversation.ConversationInput(
            text=text,
            context=Context(),
            conversation_id=None,
            device_id=device_id,
            satellite_id=satellite_id,
            language=language or hass.config.language,
            agent_id=agent_id,
        )
    )
    if not isinstance(found, dict) or not found.get("match"):
        return None
    if found.get("source") in ("custom", "trigger"):
        return None
    name = (found.get("intent") or {}).get("name")
    return str(name) if name else None


def build_host_ops(
    hass: HomeAssistant,
    entry: ConfigEntry[FlowPilotClient],
    release_media: Callable[[str | None], Awaitable[None]] = _nothing_held,
) -> dict[str, HostHandler]:
    """``release_media`` gives the media players quieted for a listening satellite their sound
    back (duck.py); the operations that act on the home wait for it, so a command like "louder"
    counts from the real volume."""

    def refuse_own(entity_id: str) -> None:
        entity = er.async_get(hass).async_get(entity_id)
        if entity is not None and entity.platform == DOMAIN:
            raise LoopError(f"{entity_id} is a FlowPilot entity; the graph must use a real one")

    async def conversation_process(request: HostRequest) -> Any:
        args = request.args
        agent_id = args.get("agent_id") or DEFAULT_AGENT_ID
        refuse_own(agent_id)
        await release_media(args.get("satellite_id"))

        user_input: conversation.ConversationInput | None = None
        if request.handle is not None:
            try:
                # Voice turns: Home Assistant calls our conversation entity right after STT.
                async with asyncio.timeout(ATTACH_TIMEOUT_S):
                    user_input = await asyncio.shield(request.handle.attached)
            except TimeoutError:
                user_input = None

        language = args.get("language") or (user_input.language if user_input else None)
        device_id = args.get("device_id") or (user_input.device_id if user_input else None)
        satellite_id = args.get("satellite_id") or (user_input.satellite_id if user_input else None)
        leave = {str(i) for i in args.get("leave_intents") or []}
        if (
            leave
            and (
                left := await recognized_intent(
                    hass, agent_id, str(args["text"]), language, device_id, satellite_id
                )
            )
            in leave
        ):
            # understood, but left to the agent: nothing is done here
            return {
                "targets_in_area": False,
                "targets": [],
                "speech": "",
                "continue_conversation": False,
                "conversation_id": None,
                "response_type": "error",
                "intent": left,
                "error_code": "left_to_agent",
            }

        outer_id = args.get("conversation_id") or (
            user_input.conversation_id if user_input else None
        )
        inner_id = f"{INNER_CONVERSATION_PREFIX}{outer_id}" if outer_id else None
        result = await async_converse(
            hass,
            text=str(args["text"]),
            conversation_id=inner_id,
            context=user_input.context if user_input else Context(),
            language=language,
            agent_id=agent_id,
            device_id=device_id,
            satellite_id=satellite_id,
        )
        speech = result.response.speech.get("plain", {}).get("speech", "")
        return {
            # every device the command touched is in the speaker's room: Home Assistant's own
            # pipeline confirms such commands with a sound instead of words
            "targets_in_area": targets_in_area(hass, result.response, satellite_id, device_id),
            "targets": targets(result.response),
            "speech": speech,
            "continue_conversation": result.continue_conversation,
            "conversation_id": result.conversation_id,
            "response_type": result.response.response_type.value,
            # which intent did it (HassTurnOn, HassTurnOff...): the sound that confirms it
            "intent": result.response.intent.intent_type if result.response.intent else None,
            # why an "error" answer failed: "no_intent_match" (not understood),
            # "no_valid_targets", "failed_to_handle", ...
            "error_code": (
                result.response.error_code.value if result.response.error_code else None
            ),
        }

    async def stt_process(request: HostRequest) -> Any:
        """Run an STT entity on the audio the runtime streams in."""
        args = request.args
        entity_id = str(args["entity_id"])
        refuse_own(entity_id)
        engine = stt.async_get_speech_to_text_entity(hass, entity_id)
        if engine is None:
            raise HostOpError(f"no speech-to-text entity {entity_id}")
        fmt = args["audio"]["format"]
        metadata = stt.SpeechMetadata(
            language=str(args.get("language") or hass.config.language),
            format=stt.AudioFormats.WAV,
            codec=stt.AudioCodecs.PCM,
            bit_rate=stt.AudioBitRates.BITRATE_16,
            sample_rate=stt.AudioSampleRates(int(fmt["sample_rate"])),
            channel=stt.AudioChannels(int(fmt.get("channels", 1))),
        )
        if not engine.check_metadata(metadata):
            raise HostOpError(f"{entity_id} does not support {metadata}")
        result = await engine.internal_async_process_audio_stream(metadata, request.audio())
        return {"text": result.text or "", "state": result.result.value}

    async def tts_synthesize(request: HostRequest) -> Any:
        """Synthesize text with a TTS entity and stream the PCM back to the runtime."""
        args = request.args
        engine = str(args["engine"])
        options: dict[str, Any] = {
            tts.ATTR_PREFERRED_FORMAT: "wav",
            tts.ATTR_PREFERRED_SAMPLE_RATE: int(args.get("sample_rate") or 16000),
            tts.ATTR_PREFERRED_SAMPLE_CHANNELS: 1,
            tts.ATTR_PREFERRED_SAMPLE_BYTES: 2,
        }
        if args.get("voice"):
            options[tts.ATTR_VOICE] = args["voice"]
        stream = tts.async_create_stream(hass, engine, args.get("language"), options)
        stream.async_set_message(str(args["text"]))
        fmt, pcm = await open_wav(stream.async_stream_result())
        await request.send_audio(fmt.as_meta(), pcm)
        return {"sample_rate": fmt.sample_rate}

    async def entities_list(request: HostRequest) -> Any:
        """What graphs may refer to: STT/TTS/conversation entities, Wyoming services, users."""
        registry = er.async_get(hass)

        def foreign(entity_id: str) -> bool:
            entity = registry.async_get(entity_id)
            return entity is None or entity.platform != DOMAIN

        def states(domain: str) -> list[dict[str, str]]:
            return [
                {"id": state.entity_id, "name": state.name}
                for state in hass.states.async_all(domain)
                if foreign(state.entity_id)
            ]

        wyoming: dict[str, list[dict[str, str]]] = {"wyoming.asr": [], "wyoming.tts": []}
        for wy in hass.config_entries.async_entries("wyoming", include_disabled=False):
            host, port = wy.data.get(CONF_HOST), wy.data.get(CONF_PORT)
            if not host or not port:
                continue
            domains = {e.domain for e in er.async_entries_for_config_entry(registry, wy.entry_id)}
            option = {"id": f"tcp://{host}:{port}", "name": wy.title}
            if "stt" in domains:
                wyoming["wyoming.asr"].append(option)
            if "tts" in domains:
                wyoming["wyoming.tts"].append(option)

        people = [
            {"id": user.id, "name": user.name or user.id}
            for user in await hass.auth.async_get_users()
            if user.is_active and not user.system_generated
        ]
        areas = [
            {"id": area.id, "name": area.name} for area in ar.async_get(hass).async_list_areas()
        ]
        return {
            "options": {
                OPTION_USER: people,
                OPTION_AREA: sorted(areas, key=lambda a: a["name"]),
                OPTION_STT: states("stt"),
                OPTION_TTS: states("tts"),
                OPTION_CONVERSATION: states("conversation"),
                **wyoming,
            },
            # Entities outside these lists cannot work; Wyoming services are only suggestions,
            # FlowPilot connects to them directly.
            "strict": [OPTION_STT, OPTION_TTS, OPTION_CONVERSATION],
        }

    async def turn_input(request: HostRequest) -> conversation.ConversationInput | None:
        """The Assist request behind the turn, when Home Assistant started it."""
        if request.handle is None:
            return None
        try:
            async with asyncio.timeout(ATTACH_TIMEOUT_S):
                return await asyncio.shield(request.handle.attached)
        except TimeoutError:
            return None

    def attached_now(request: HostRequest) -> conversation.ConversationInput | None:
        """The Assist request behind the turn if Home Assistant has bound it already."""
        attached = request.handle.attached if request.handle is not None else None
        if attached is None or not attached.done() or attached.cancelled():
            return None
        return attached.result()

    async def turn_input_unless_known(
        request: HostRequest,
    ) -> conversation.ConversationInput | None:
        """The Assist request; not waited for when the caller already names the device (a voice
        turn whose satellite was known from the start), so tools come while the person speaks."""
        if request.args.get("device_id") or request.args.get("satellite_id"):
            return attached_now(request)
        return await turn_input(request)

    async def turn_where(request: HostRequest) -> Any:
        """Where the turn comes from: the satellite or device and its area. In a voice turn Home
        Assistant names them once speech is recognized, so this waits for that (a few seconds)
        unless the caller names them."""
        args = request.args
        user_input = await turn_input_unless_known(request)
        device_id = args.get("device_id") or (user_input.device_id if user_input else None)
        satellite_id = args.get("satellite_id") or (user_input.satellite_id if user_input else None)
        if device_id is None and satellite_id:
            satellite = er.async_get(hass).async_get(satellite_id)
            device_id = satellite.device_id if satellite else None
        area_id = area_of(hass, satellite_id, device_id)
        area = ar.async_get(hass).async_get_area(area_id) if area_id else None
        return {
            "device_id": device_id,
            "satellite_id": satellite_id,
            "area_id": area_id,
            "area": area.name if area else None,
        }

    async def llm_api(request: HostRequest, device_id: str | None = None) -> llm.APIInstance:
        """Home Assistant's Assist LLM API for the turn's person, device and language: only
        entities exposed to Assist, tools run with the person's context. ``device_id`` stands
        in for the turn's device (the speaker a timer of a typed turn rings on)."""
        args = request.args
        user_input = await turn_input_unless_known(request)
        user_id = args.get("user_id")
        context = (
            user_input.context
            if user_input is not None
            else Context(user_id=str(user_id) if user_id else None)
        )
        llm_context = llm.LLMContext(
            platform=DOMAIN,
            context=context,
            language=args.get("language") or (user_input.language if user_input else None),
            assistant=conversation.DOMAIN,
            device_id=device_id
            or args.get("device_id")
            or (user_input.device_id if user_input else None),
        )
        return await llm.async_get_api(hass, llm.LLM_API_ASSIST, llm_context)

    def tool_spec(api: llm.APIInstance, tool: llm.Tool) -> dict[str, Any]:
        """A tool of the Assist API with JSON Schema parameters."""
        schema = probatio.to_openapi(
            tool.parameters, custom_serializer=api.custom_serializer, openapi_version="3.1.0"
        )
        # like Home Assistant's OpenAI integration: providers reject these at the top level
        schema = {
            k: v for k, v in schema.items() if k not in {"oneOf", "anyOf", "allOf", "enum", "not"}
        }
        return {"name": tool.name, "description": tool.description or "", "parameters": schema}

    async def speaker_tools(
        request: HostRequest, api: llm.APIInstance, only: str | None = None
    ) -> dict[str, tuple[dict[str, Any], dict[str, str]]]:
        """In a turn without a speaker of its own, the tools (or just ``only``) a speaker offers
        differently from the turn: name → (the tool as a speaker offers it, the speakers
        offering it: device id → label). See timers.py."""
        devices = timers.timer_devices(hass)
        if not devices or timers.rings_timers(hass, api.llm_context.device_id):
            return {}
        own = {
            t.name: tool_spec(api, t)["parameters"]
            for t in api.tools
            if timers.may_be_a_speakers(t)
        }
        found: dict[str, tuple[dict[str, Any], dict[str, str]]] = {}
        # the chosen speaker first, so its version of a tool is the one the agent sees
        chosen = entry.options.get(CONF_TIMER_DEVICE)
        for device_id in sorted(devices, key=lambda d: d != chosen):
            speaker = await llm_api(request, device_id)
            for tool in speaker.tools:
                if not timers.may_be_a_speakers(tool) or only not in (None, tool.name):
                    continue
                spec = tool_spec(speaker, tool)
                if own.get(tool.name) == spec["parameters"]:
                    continue
                found.setdefault(tool.name, (spec, {}))[1][device_id] = devices[device_id]
        return found

    async def llm_tools(request: HostRequest) -> Any:
        """The Assist API's instructions and tools, with JSON Schema parameters."""
        api = await llm_api(request)
        tools = [tool_spec(api, tool) for tool in api.tools]
        # a turn without a speaker of its own (a chat): the tools a speaker offers of its own
        # (timers, a station's alarms) come as a speaker offers them, and the agent names it
        bound = await speaker_tools(request, api)
        tools = [t for t in tools if t["name"] not in bound]
        tools += [
            timers.with_device_argument(spec, timers.speaker_names(hass, devices))
            for spec, devices in bound.values()
        ]
        # FlowPilot's own tools where Home Assistant's fall short (starting music, saying a text
        # on chosen speakers)
        tools.extend(music.music_tools(hass))
        tools.extend(announce.announce_tools(hass))
        answer: dict[str, Any] = {"prompt": api.api_prompt, "tools": tools}
        # the state of the exposed devices now, so the agent need not ask for it first
        if request.args.get("live_context") and (state := await live_context(api)) is not None:
            answer["live_context"] = state
        return answer

    async def llm_call(request: HostRequest) -> Any:
        """Run one tool of the Assist API; failures come back as text for the model."""
        await release_media(request.args.get("satellite_id"))
        api = await llm_api(request)
        arguments = dict(request.args.get("arguments") or {})
        name = str(request.args["name"])
        # Home Assistant's own intents (but timers) are the same from any speaker
        mine = next((t for t in api.tools if t.name == name), None)
        if mine is None or timers.may_be_a_speakers(mine):
            bound = await speaker_tools(request, api, name)
        else:
            bound = {}
        if name in bound:
            wanted = arguments.pop(timers.DEVICE_ARG, None)
            try:
                device_id = timers.speaker_device(
                    hass,
                    bound[name][1],
                    str(wanted) if wanted else None,
                    entry.options.get(CONF_TIMER_DEVICE),
                )
            except HomeAssistantError as err:
                return {"error": True, "data": {"error": type(err).__name__, "message": str(err)}}
            api = await llm_api(request, device_id)
        if name == announce.TOOL_NAME:
            try:
                said = await announce.announce(hass, api.llm_context.context, arguments)
            except (HomeAssistantError, ValueError) as err:
                return {"error": True, "data": {"error": type(err).__name__, "message": str(err)}}
            return {"error": False, "data": said}
        if name == music.TOOL_NAME:
            try:
                found = await music.play_music(hass, api.llm_context, dict(arguments))
            except (HomeAssistantError, ValueError) as err:
                return {"error": True, "data": {"error": type(err).__name__, "message": str(err)}}
            # "say": the words for the person, so the agent can answer without asking the model
            words = found.pop("say", None)
            return {
                "error": "error" in found,
                "data": json.loads(json.dumps(found, cls=JSONEncoder)),
                **({"say": words} if words else {}),
            }
        tool_input = llm.ToolInput(tool_name=name, tool_args=dict(arguments))
        try:
            result = await api.async_call_tool(tool_input)
        except (HomeAssistantError, ValueError) as err:  # bad arguments, unknown entity, ...
            return {"error": True, "data": {"error": type(err).__name__, "message": str(err)}}
        data = json.loads(json.dumps(result.data, cls=JSONEncoder))
        context = api.llm_context
        here = entities_in_area(
            hass, tool_entities(data), request.args.get("satellite_id"), context.device_id
        )
        return {"error": result.error, "data": data, "targets_in_area": here}

    async def service_call(request: HostRequest) -> Any:
        """Run a Home Assistant action of a skill, as the person who spoke; failures come back as
        text for the model."""
        args = request.args
        domain, _, service = str(args.get("action") or "").partition(".")
        if not domain or not service or not hass.services.has_service(domain, service):
            return {"error": True, "data": {"message": f"no action {args.get('action')!r}"}}
        await release_media(args.get("satellite_id"))
        user_input = await turn_input(request)
        user_id = args.get("user_id")
        context = (
            user_input.context
            if user_input is not None
            else Context(user_id=str(user_id) if user_id else None)
        )
        respond = hass.services.supports_response(domain, service) != SupportsResponse.NONE
        try:
            response = await hass.services.async_call(
                domain,
                service,
                dict(args.get("data") or {}),
                target=dict(args.get("target") or {}) or None,
                blocking=True,
                context=context,
                return_response=respond,
            )
        except (HomeAssistantError, ValueError, probatio.Invalid) as err:  # bad data, no entity
            return {"error": True, "data": {"error": type(err).__name__, "message": str(err)}}
        data = json.loads(json.dumps(response or {"done": True}, cls=JSONEncoder))
        return {"error": False, "data": data}

    async def names_list(request: HostRequest) -> Any:
        """Every name Assist matches: areas, floors and entities exposed to it, with aliases."""
        registry = er.async_get(hass)
        names: set[str] = set()
        for area in ar.async_get(hass).async_list_areas():
            names.update([area.name, *area.aliases])
        for floor in fr.async_get(hass).async_list_floors():
            names.update([floor.name, *floor.aliases])
        for state in hass.states.async_all():
            if not async_should_expose(hass, conversation.DOMAIN, state.entity_id):
                continue
            names.add(state.name)
            entry = registry.async_get(state.entity_id)
            if entry is not None:
                names.update(a for a in entry.aliases if isinstance(a, str))
        return {"names": sorted(n for n in names if n and n.strip())}

    async def people_list(request: HostRequest) -> Any:
        """Who lives in the home: Home Assistant people with where they are, and users without a
        person, so an agent knows who it talks to and who is home."""
        people: list[dict[str, Any]] = []
        users_with_person: set[str] = set()
        for state in hass.states.async_all("person"):
            user_id = state.attributes.get("user_id")
            if isinstance(user_id, str):
                users_with_person.add(user_id)
            people.append(
                {
                    "name": state.name,
                    "user_id": user_id if isinstance(user_id, str) else None,
                    "entity_id": state.entity_id,
                    # "home", "not_home", a zone's name, or "unknown"
                    "state": state.state,
                }
            )
        for user in await hass.auth.async_get_users():
            if user.is_active and not user.system_generated and user.id not in users_with_person:
                people.append(
                    {
                        "name": user.name or user.id,
                        "user_id": user.id,
                        "entity_id": None,
                        "state": None,
                    }
                )
        return {"people": people}

    return {
        HOST_OP_ENTITIES: entities_list,
        HOST_OP_PEOPLE: people_list,
        HOST_OP_TURN_WHERE: turn_where,
        HOST_OP_NAMES: names_list,
        HOST_OP_SERVICE_CALL: service_call,
        HOST_OP_LLM_TOOLS: llm_tools,
        HOST_OP_LLM_CALL: llm_call,
        HOST_OP_CONVERSATION: conversation_process,
        HOST_OP_STT: stt_process,
        HOST_OP_TTS: tts_synthesize,
    }
