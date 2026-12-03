"""Live trace stream for the editor's debug mode.

Every deployment of a graph emits into the hub; editor sockets subscribe per graph. Events carry no
payload content (see ``flowpilot_core.runtime.trace``). A short backlog per graph lets a freshly
opened editor show the last turns.

Editor socket (``GET /api/editor/ws``), JSON text frames:

- client → ``{"type": "hello", "token": "..."}`` then ``{"type": "subscribe", "graph": "main",
  "debug": true}`` (one graph at a time; subscribing again switches); ``{"type": "debug", "on":
  bool}`` turns live debug on or off for the subscribed graph (answered with the same message once
  in effect). While any socket has live debug on for a graph, its debug taps run
  (``NodeSpec.debug_tap``).
- server → ``{"type": "hello.ok"}``, ``{"type": "subscribed", "graph": ..}``, then trace events
  ``{"type": "trace", "graph", "turn_id", "event", "node", "t_ms", "attrs"}`` where ``t_ms`` is
  milliseconds since the turn started; ``{"type": "deployed", "graph"}`` after a redeploy.

The add-on log keeps a line per notable event of a turn (what a node reports beyond starting,
ending and its ports, and the turn's end), so a turn can be looked into after the backlog moved
on.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections import deque
from typing import TYPE_CHECKING, Any

from aiohttp import WSMsgType, web

from flowpilot_core.runtime import TraceEvent, TraceSink

if TYPE_CHECKING:
    from .server import FlowPilotServer

_LOGGER = logging.getLogger(__name__)

EDITOR_WS_PATH = "/api/editor/ws"
BACKLOG = 1500  # a few turns: a watched turn reports every output too
QUEUE_SIZE = 2 * BACKLOG  # the backlog and the live events after it
# The runtime's own bookkeeping, not logged: every node and port reports these
QUIET_EVENTS = frozenset(
    {"turn.start", "node.start", "node.end", "port.first_item", "port.end", "host.call"}
)


class _GraphSink:
    def __init__(self, hub: TraceHub, graph_id: str) -> None:
        self._hub, self._graph_id = hub, graph_id

    def emit(self, event: TraceEvent) -> None:
        self._hub.publish(self._graph_id, event)


class TraceHub:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = {}
        self._backlog: dict[str, deque[dict[str, Any]]] = {}
        self._turn_start: dict[str, int] = {}
        self._watchers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = {}

    def sink(self, graph_id: str) -> TraceSink:
        return _GraphSink(self, graph_id)

    def publish(self, graph_id: str, event: TraceEvent) -> None:
        if event.event == "turn.start":
            self._turn_start[event.turn_id] = event.t_mono_ns
        start = self._turn_start.get(event.turn_id, event.t_mono_ns)
        if event.event == "turn.end":
            self._turn_start.pop(event.turn_id, None)
        if event.event not in QUIET_EVENTS:
            _LOGGER.info(
                "%s %s %s%s %s",
                graph_id,
                event.turn_id,
                event.event,
                f" [{event.node_id}]" if event.node_id else "",
                " ".join(f"{k}={v}" for k, v in event.attrs.items()),
            )
        self._send(
            graph_id,
            {
                "type": "trace",
                "graph": graph_id,
                "turn_id": event.turn_id,
                "event": event.event,
                "node": event.node_id,
                "t_ms": round((event.t_mono_ns - start) / 1e6, 3),
                "attrs": _jsonable(event.attrs),
            },
            keep=True,
        )

    def announce(self, graph_id: str, kind: str) -> None:
        self._send(graph_id, {"type": kind, "graph": graph_id}, keep=False)

    def _send(self, graph_id: str, msg: dict[str, Any], *, keep: bool) -> None:
        if keep:
            self._backlog.setdefault(graph_id, deque(maxlen=BACKLOG)).append(msg)
        for queue in self._subscribers.get(graph_id, ()):
            with contextlib.suppress(asyncio.QueueFull):  # a slow editor loses events, not us
                queue.put_nowait(msg)

    def subscribe(self, graph_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        for msg in recent_turns(list(self._backlog.get(graph_id, ())), queue.maxsize):
            with contextlib.suppress(asyncio.QueueFull):
                queue.put_nowait(msg)
        self._subscribers.setdefault(graph_id, set()).add(queue)

    def unsubscribe(self, graph_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers.get(graph_id, set()).discard(queue)
        self.set_debug(graph_id, queue, on=False)

    def set_debug(self, graph_id: str, queue: asyncio.Queue[dict[str, Any]], *, on: bool) -> None:
        watchers = self._watchers.setdefault(graph_id, set())
        if on:
            watchers.add(queue)
        else:
            watchers.discard(queue)

    def watching(self, graph_id: str) -> bool:
        """Someone has live debug on for this graph."""
        return bool(self._watchers.get(graph_id))


def recent_turns(backlog: list[dict[str, Any]], room: int) -> list[dict[str, Any]]:
    """The newest events that fit in ``room`` (0: any number), from the start of a turn: an
    editor shown a turn without its end would take it for one still running."""
    if room > 0 and len(backlog) > room:
        backlog = backlog[-room:]
    start = next((i for i, m in enumerate(backlog) if m.get("event") == "turn.start"), None)
    return backlog[start:] if start is not None else []


def _jsonable(attrs: dict[str, Any]) -> dict[str, Any]:
    return {
        k: v if isinstance(v, str | int | float | bool) or v is None else str(v)
        for k, v in attrs.items()
    }


def _auth_error(message: str) -> dict[str, str]:
    return {"type": "error", "code": "auth", "message": message}


async def editor_socket(request: web.Request, server: FlowPilotServer) -> web.WebSocketResponse:
    hub = server.trace_hub
    ws = web.WebSocketResponse(heartbeat=30)
    await ws.prepare(request)
    server.track_socket(ws)
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(QUEUE_SIZE)
    graph: str | None = None

    async def pump() -> None:
        while True:
            await ws.send_json(await queue.get())

    writer = asyncio.create_task(pump())
    authed = False
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                data = msg.json()
            except ValueError:
                continue
            kind = data.get("type")
            if kind == "hello":
                authed = server.authorized(request, data.get("token"))
                if not authed:
                    await ws.send_json(
                        {"type": "error", "code": "auth", "message": "invalid token"}
                    )
                    break
                await ws.send_json({"type": "hello.ok"})
            elif not authed:
                await ws.send_json(_auth_error("hello first"))
                break
            elif kind == "subscribe":
                if graph is not None:
                    hub.unsubscribe(graph, queue)
                graph = str(data.get("graph"))
                await ws.send_json({"type": "subscribed", "graph": graph})
                hub.subscribe(graph, queue)
                hub.set_debug(graph, queue, on=bool(data.get("debug")))
            elif kind == "debug" and graph is not None:
                on = bool(data.get("on"))
                hub.set_debug(graph, queue, on=on)
                # the editor waits for this before starting a turn that its debug taps should see
                await ws.send_json({"type": "debug", "graph": graph, "on": on})
    finally:
        if graph is not None:
            hub.unsubscribe(graph, queue)
        writer.cancel()
        with contextlib.suppress(asyncio.CancelledError, ConnectionError):
            await writer
        server.untrack_socket(ws)
    return ws
