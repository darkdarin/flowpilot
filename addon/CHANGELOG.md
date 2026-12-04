# Changelog

The app (**FlowPilot**: the runtime and the graph editor) and the integration (**FlowPilot
Assist**) are released together with one version, so Home Assistant offers to update both. Each
version says what changed in each of them: a part that says "No changes" does not need updating.

## 0.1.50

FlowPilot now needs Home Assistant 2026.11 or newer and is checked on Home Assistant 2026.12.
Nothing changes in how it works: update when convenient.

### App

- **Home Assistant 2026.11 or newer.** FlowPilot supports the current and the previous Home
  Assistant release, now 2026.12 and 2026.11. On 2026.10 Home Assistant no longer offers this
  update; update Home Assistant first.

### Integration

- **Checked on Home Assistant 2026.12.** Voice turns, the agent and the graph's speech work on
  2026.12 as on 2026.11; the integration's tests now run on 2026.12.
- **Home Assistant 2026.11 or newer.** The integration is installed from the Marketplace; the
  HACS route for 2026.10 is gone from the instructions.

## 0.1.49

Update both: the app and the integration together stop "turn on …" from starting music.

### App

- **"Turn on the garland" no longer plays a song.** Home Assistant takes any "включи …" whose
  name it does not know for music to search for, and started a song with that name. Quick
  commands now leave music search to the agent, which tells a device from a song and starts music
  that goes on with similar tracks. The list of intents left to the agent is a new setting of
  the quick commands node, **Leave to the agent**; clear it if no agent follows the node. Needs
  the integration of this version.
- **Soniox gives up on silence.** A command with no word in its first 6 seconds of audio now ends
  at once, so the speaker answers instead of listening on in silence; the time is the new
  setting **Give up without words**. After such a command the next one opens a new connection.
- **Debug shows the last turns whole.** A newly opened editor lost the newest events of the
  backlog, so the last turn looked as if it were still running. The app's log now also keeps a
  line for each notable step of a turn (what speech-to-text heard, the tools the agent called,
  how the turn ended), to look into a turn later.

### Integration

- **Music search is left to the agent** when the quick commands ask for it: Home Assistant only
  recognizes the phrase, nothing is played.
- **A speaker's own music is no longer quieted** through its Music Assistant player while the
  speaker listens.

## 0.1.48

Update both: the app connects MCP servers, the integration brings their sign-in back to it.

### App

- **MCP servers.** Agents can use the tools of outside services through the Model Context
  Protocol. Add a server under **Assistant → MCP servers** in the editor: its address and how it
  signs in (OAuth, a token, or none). With OAuth press **Sign in**: the service opens in a window,
  you allow access, and FlowPilot keeps and renews the tokens itself. FlowPilot keeps one
  connection to each server for every graph and reconnects on its own; you can turn single tools
  off. Choose the servers an agent may use in its new setting **MCP servers** (the LLM agent and
  the voice agent). Tools that may change something in the service run only for a person the
  assistant knows, and what a service returns is treated as data, not as instructions.
- **The editor's top bar is tidier.** Memory, voices, quick commands, skills, MCP servers and
  secrets are now in one **Assistant** menu, each with a line on what it is.
- **Soniox no longer loses a command after a pause.** When the Yandex Station keeps listening
  after an answer (the dim light), it sends the whole phrase at once, starting with a pause; an
  end of speech Soniox reported on that pause ended the command before the words. Now an end
  before any word does not end the command.

### Integration

- **The way back from an MCP sign-in.** The sign-in of an MCP server returns to Home Assistant's
  own address, and the integration passes it on to the app (the app's page through Ingress would
  refuse a return from another site). Needed to sign in to MCP servers with OAuth.

## 0.1.47

Update the app; the integration has only a manifest fix.

### App

- **Soniox recognizes speech with `stt-rt-v6`.** Soniox removes the `stt-rt-v5` models on
  December 15, 2026. The Soniox speech-to-text node now uses `stt-rt-v6` by default, and a graph
  saved with `stt-rt-v5` uses it too: nothing to change in your graphs.
- **A dialogue keeps its Soniox connection.** The next command of a conversation goes on the
  connection the previous one opened, so Soniox hears the whole dialogue and no time is spent
  connecting. The node's new setting "Keep the connection, s" (30 by default) says how long a
  connection stays open after a command; 0 opens one per command as before. Soniox bills the time
  a connection is open.
- **Soniox knows what the assistant answered.** Before a command the node tells Soniox the
  assistant's last answer, so a short reply ("in the bedroom", "yes") is recognized against the
  question it answers, and an echo of the assistant's voice is left out of the text. On by
  default ("Tell Soniox the answer"); needs `stt-rt-v6` or newer.

### Integration

- The integration declares that it uses Home Assistant's intent component (a manifest fix for
  Home Assistant's checks). Nothing changes in use: updating is optional.

## 0.1.46

Update the integration only.

### App

No changes, no need to update.

### Integration

- **Timers from a chat.** A timer set from Telegram or the Assist chat rings on a speaker: the
  one you name ("on the kitchen"), else the one chosen in the integration's options ("Speaker for
  timers and alarms from chats"), else the only speaker that rings timers; with several and none
  chosen the agent asks which. Home Assistant refused such timers before: a chat has no speaker
  of its own.
- **Alarms from a chat.** The alarms of a Yandex Station (Yandex Quasar 0.2.28 or newer) are set,
  listed and cancelled from a chat on a speaker chosen the same way.
- **Say a text on a speaker.** The agent says a message on the speakers you name ("tell the
  kitchen dinner is ready"); a home with one speaker needs no name. Any voice satellite that can
  announce works, a Yandex Station among them.
- A speaker can be named by the aliases of its satellite or media player in Home Assistant
  ("Alice"), for timers, alarms and messages.

## 0.1.45

Update the app only.

### App

- **The LLM agent knows the quick commands it saved.** It kept offering to save a command that
  was saved already: it did not see them. Now it is told which quick commands exist (the first 30,
  and that there are more), never offers to save one of them again, and offers to add your words
  as another phrase when you said a saved command differently. Ask it "what quick commands are
  there?" and it lists them all.

### Integration

No changes, no need to update.

## 0.1.44

Update the integration only.

### App

No changes, no need to update.

### Integration

- **Quiet media while a satellite listens.** A new option (off by default): from the wake word
  until the command is heard, the playing media players in the satellite's area get quieter (20 %
  of their volume by default); players without a volume control are muted, paused or left alone,
  as you choose, and some can be excluded. The sound comes back before the command runs, so "turn
  the TV down" counts from the real volume; a volume changed meanwhile (say, with the remote) is
  kept. Players need the satellite's area in Home Assistant.
- The integration declares its category (voice assistants) for HACS and Home Assistant.

## 0.1.43

Update both: the voice agent gets Home Assistant's tools only with both new.

### App

- **The voice agent controls the home.** It asks for Home Assistant's tools while the person
  speaks, and got none: Home Assistant named the satellite only after speech was recognized, so
  the request waited and timed out. The agents now pass the satellite along with the device, so
  "here" means the satellite's room.

### Integration

- **A voice turn knows its satellite from the start.** When exactly one satellite is listening, its
  device and room go with the turn, and Home Assistant's tools answer at once instead of waiting
  for speech recognition (the voice agent asks for them while the person speaks; the LLM agent
  sometimes waited too).

## 0.1.42

Update the app only.

### App

- **The voice agent answers seconds sooner.** It took 5–7 s to start answering a short command:
  - the model's judgement of whether a phrase is complete waited seconds for its timeout after
    short commands (and sometimes missed the speech altogether). The end of a command is now a
    pause of 600 ms by default (End of command: By a pause; Pause, ms); judging by meaning stays
    an option;
  - the audio waited for speaker identification (up to 3 s of speech) before it went to the
    model. Now it goes at once; who speaks, facts and tools follow, and the answer still waits
    for them.

### Integration

- No changes, no need to update.

## 0.1.41

Update the app only.

### App

- **Voice agent (new node).** Hears and answers with one speech-to-speech model over the OpenAI
  Realtime API (gpt-realtime-2.1-mini by default, or a compatible API): no separate speech
  recognition and text-to-speech, so the answer starts sooner and sounds more alive. The model
  hears the end of the command itself; the agent has the LLM agent's memory, people, Home
  Assistant tools, skills and web search, and continues the same dialogue. Wire the Client
  input's audio to it and its speech, transcript, delta and response to the Client output. Needs
  an OpenAI API key (a ChatGPT plan through ChatGPT Gateway cannot do audio). Not yet: a
  confirmation sound, teaching quick commands, interrupting the answer.

### Integration

- No changes, no need to update.

## 0.1.40

Update the app only.

### App

- **Web search.** The agent's new setting Web search (in Tools) lets it look up fresh facts on
  the web (news, prices, sports, opening hours) when it does not know them and the home does not
  have them: Tavily or Brave Search with their API key, or your own SearXNG by its address (its
  JSON output must be on). The model calls it only when it needs it, so plain commands are as
  fast as before; a searched answer takes a second or two longer. Off unless set; needs a model
  with function calling.

### Integration

- No changes, no need to update.

## 0.1.39

Update both: speech markup is in the app; "other music" and genres are in the integration.

### App

- **Speech markup for Silero voices.** The agent's new setting Speech markup: Silero has the
  model mark the intonation centre of a question (*word*) and the emphasised word (**word**),
  which Silero v5_6_ru voices read (Wyoming Silero 0.1.1 passes them to the model). The marks go
  only to text-to-speech: chats and the dialogue get the answer without them. Soniox and
  Deepgram voices drop them.
- **Live debug, Data tab: the value instead of "the same as".** An output that passes on what
  another one sent (First present, a condition), and an input wired to it, show that value
  (text, data or sound), with where it came from.

### Integration

- **"Включи другую музыку" plays another mix** instead of a song called "Другая музыка": after
  your own stream a mix or playlist of your library, after anything else your stream.
- **A genre plays a playlist or radio of it.** "Включи рок" played the artist "Рокки"; now a
  genre ("рок", "джаз", "русский рок") plays the playlist or radio station named closest to it,
  your library's first.

## 0.1.38

Update both: the app speaks answers that touched no device; the integration tells it how many
devices a command touched (the app also works with the integration of 0.1.37, by intent).

### App

- **Quick commands answer "what time is it" in words.** Home Assistant answers it as done; with
  Confirm with a sound: Always, the station beeped instead of telling the time. A sound now
  confirms only a command that touched devices, as Home Assistant's own pipeline does.
- **Live debug: the timeline leaves out nodes that took no part in the turn** (the other
  branch of a condition). Failed, cancelled and timed-out nodes stay.

### Integration

- **Quick commands learn how many devices a command touched**, so an answer without devices
  (the time, the weather, a timer) is spoken instead of confirmed with a sound.

## 0.1.37

Update the app only.

### App

- **A long answer no longer breaks off mid-speech.** A Condition that decided by the language of
  the agent's answer did not read its check input; fed by the same output as value, check filled
  up after 32 pieces of the answer and stopped it, so the voice went silent and the turn hung
  until its deadline. Condition now lets go of check once it has decided.
- **Live debug: nodes show only their reaction and delay.** A node's run time is the turn's in
  a streaming graph and said nothing; a node that took no part shows nothing, a failed one its
  status. The output still shows the time to the first sound and the whole turn.
- **Live debug: an output's counter of a failed stream keeps its size.**

### Integration

No changes, no need to update.

## 0.1.36

Update the app only.

### App

- **Text for speech: a new node that spells for a Russian voice what it would misread.** Put it
  between the agent and text-to-speech (in the Russian branch, if a Condition splits them):
  - English words by pronunciation (Queen → квин), from a pronouncing dictionary; unknown ones
    by their letters;
  - acronyms letter by letter (TV → ти-ви, МЧС → эм-че-эс);
  - numbers, times, ordinals, units and currencies in words, the unit agreeing with the number
    (−5 °C → минус пять градусов, 7:05 → семь ноль пять, 2-го → второго, $3 → три доллара);
  - built-in replacements (Wi-Fi, iPhone, YouTube, Home Assistant…) and your own, one per line:
    `word = как сказать`;
  - stress marks (`+` before the vowel) for Silero voices: turn on Stress marks.

  It passes whole words on as they come and leaves text in other languages unchanged.

### Integration

No changes, no need to update.

## 0.1.35

Update the app only.

### App

- **The answer follows the language that was spoken.** Soniox speech-to-text hears what
  language a request is in (Detect the language, on by default; the chosen language becomes a
  hint) and tells it on with the text.
- **The agent says what language it answers in**, for text-to-speech and conditions. Answer
  language: Of the question (what speech recognition heard, known at once) or By the answer's
  text (by its alphabet; the first words wait for it).
- **Text-to-speech speaks the answer's language.** Soniox and Deepgram speak the language of the
  agent's answer when their settings do not fix one; Wyoming, without a chosen voice, takes a
  voice of the service in that language when the answer is not in the turn's language.
- **A language condition in Condition.** Route by the language of the text on check: a
  request, or an agent's answer, decided as the answer begins, before its words. For example,
  Russian to a Russian voice and anything else to a multilingual one.

### Integration

No changes, no need to update.

## 0.1.34

Update both: the home's state in the agent's prompt needs the app and the integration.

### App

- **The agent acts without asking for the home's state first.** The state of the devices
  exposed to Assist goes into the agent's prompt, so "turn off the light if it is on" takes one
  request to the model instead of two. Turn it off in the agent's Tools: Home state in the
  prompt (on by default); every request is longer with it.
- **Live debug shows the turn in three tabs.**
  - **Data**: the turn's nodes, the inputs and outputs of the selected one, and what went
    through each: text, data as a folding JSON tree (with Raw), sound to play and download. It
    is collected only while live debug is on; sound is kept for the graph's last 20 watched
    turns and stays out of backups.
  - **Journal**: what the nodes wrote (model requests, tools, quick commands) and reported, in
    time order, with the selected entry's content on the right and a filter of several nodes.
    Quick commands write each request to Home Assistant, the second try and each action of a
    learned command as entries of their own; the agent's tool calls are JSON.
  - **Timeline**: each node's reaction (first input to first output) and delay (the time it
    added itself), the path to the answer's first sound, whose delays add up to the time to it,
    the time to the first sound and text and the whole turn on top, and a crosshair that tells
    what each node did at one moment.
- **The Debug probe is gone**: the Data tab shows every node's inputs and outputs. Probes and
  their wires are removed from saved graphs; their recordings stay for voice samples.
- Text-to-speech nodes (Soniox, Deepgram, Wyoming, Home Assistant) all time their speech the same
  way, from the first text they got: first sound, last sound, seconds of speech and how much
  faster than real time.

### Integration

- **The home's state for the agent**: FlowPilot Assist gives the agent Home Assistant's live
  context (the exposed devices and their states) with its tools, for the setting above.

## 0.1.33

Update both: the agent's quicker answer to music needs the app and the integration.

### App

- **"Play Metallica" is answered sooner.** When the agent starts music, the music tool now gives
  the words to say ("Включаю Metallica") and the agent says them at once instead of asking the
  model again: about 1.5 seconds less.
- The agent no longer tries to confirm music or a question with the satellite's sound, which
  cost a wasted request to the model.

### Integration

- **New music no longer stays paused.** Asking for music while other music played could leave
  the new music paused in Music Assistant while the speaker said it was playing (seen with a
  Yandex Station over Sendspin). The music tool now stops what plays and starts the new music
  once Music Assistant has let go of the player.
- **"Play my music" plays your Deezer Flow.** With nothing particular asked for, the music tool
  plays the provider's own endless stream (Deezer Flow) and otherwise the library mix, which is
  now played only when the library has tracks: an empty mix stopped the music that played.
- The music tool waits 1 second instead of 3 for the start before the agent answers; a start that
  fails at once still reaches the agent.

## 0.1.32

### App

- No changes, no need to update.

### Integration

- **Music no longer leaves the speaker thinking.** Music Assistant fetches some of Spotify (its
  own playlists, an artist's top tracks, radio) with a shared key that Spotify often makes wait
  half a minute. The agent's music tool waited for the start, gave up after 20 seconds, and the
  turn ended in silence while the music began later by itself. Now it waits up to 3 seconds,
  then the agent says what will play and the music starts as soon as Spotify gives it; a start
  that fails later is logged in Home Assistant.

## 0.1.31

### App

- **The LLM agent confirms with a sound too.** The agent has a new output, ack, and may confirm
  a simple command it did (turn on the light) with the satellite's sound instead of words: it
  says so together with the actions, and when they all succeeded the turn ends at once, without
  a second request to the model, so the answer comes sooner. A failed action, a device outside
  the satellite's room (in the default mode) or a reply with nothing done still get an answer in
  words. Set it in the agent's Tools: Confirm with a sound. To use it together with Quick
  commands, join both acks with First present in front of Client output's ack.

### Integration

- No changes, no need to update.

## 0.1.30

### App

- **Confirm with the satellite's own sound.** Client output has a new input, ack: when
  something comes there, the turn is confirmed with a sound instead of words, and the client
  is told what was done: turned on, turned off or just done. Quick commands put it there from
  the action Home Assistant ran, so a Yandex Station plays its own "on" or "off" sound.
- **Sound signal and Voice or text turn are gone.** Client output's ack does what Sound signal
  did, and a Condition on spoken turns does what Voice or text turn did. Graphs are migrated:
  a Voice or text turn becomes a Condition (spoken → yes, typed → no), and what played a Sound
  signal goes to Client output's ack.

### Integration

- **Acknowledge sound.** An answer confirmed with a sound marks the speech with what was done
  (in its `extra_data`), so satellites with their own sounds can play them; others hear Home
  Assistant's acknowledge sound instead of words. Update together with the app.

## 0.1.29

### App

- **Condition passes text streams on again.** A Condition that decided at once (spoken or
  typed, the time) before an agent began its answer passed nothing on: the answer was not spoken.
  Fixed in the runtime, where two waits for the start of a stream could lose it.

### Integration

- No changes, no need to update.

## 0.1.28

### App

- **Voices from a quiet satellite.** A Yandex Station sends very quiet audio, and voice samples
  recorded from it were turned away as too quiet. Speech is now brought to one level before the
  speaker model hears it, for samples and turns alike, so the station's own recordings can be
  used; only near silence is turned away.

### Integration

- No changes, no need to update.

## 0.1.27

### App

- **Who speaks, by voice.** The new node Who speaks stands in the principal wire: when the client
  does not name the person (a satellite never does), it compares the first seconds of speech with
  the household's voice profiles and gives the person it matched, or unknown. Speech-to-text does
  not wait for it. A voice is a convenience, not proof (a recording can fool it), so a person known
  by voice gets low assurance.
- **Voices page** (the microphone button): record each person from the microphone, or take turns a
  Debug probe recorded on the satellite (better: the same microphone and room). Check a voice to
  see how close it is to everyone and tune the threshold on your own voices. Only an embedding of
  each sample is kept, not the audio; profiles are in backups, the speaker model (about 28 MB,
  downloaded when you choose it) is not.

### Integration

- No changes, no need to update.

## 0.1.26

### App

- **A setting can be an input of its node.** Settings that may change from turn to turn have a
  toggle in the inspector: the node gets an input of that name, and a value that comes on it
  overrides the setting for that turn (nothing comes: the setting as it is). The value takes
  the setting's type ("0,8" for a number, "yes" for a switch); one that does not fit is left out.
  So far: the voice and speed of Soniox and Deepgram speech, the instructions and temperature of
  the LLM agent.
- **New node: Value.** A fixed value for such an input. With a Condition: a slower voice at
  night, other instructions for a child.

### Integration

- No changes, no need to update.

## 0.1.25

### App

- **New node: Condition.** Sends what comes in one way or the other: by the turn (spoken or
  typed, a time span that may pass midnight, days of the week, the area of the speaker's device)
  and by what comes on its check input (data came or not; words in any form or a pattern in
  text; who speaks). All of the conditions or any one. The inspector shows the conditions that fit
  what is connected; the node shows them in short, and live debug the branch taken and why.
- **Who speaks travels by wire.** Client input has a new output, principal: the Home Assistant
  user who asks (chat, app, Telegram) or unknown (a satellite does not know who speaks). The LLM
  agent, the Home Assistant agent and Quick commands take who speaks only from their principal
  input; not connected, they treat the person as unknown. Your graphs get this wire by
  themselves, once, so they work as before; a speaker identification node can later stand in it.
- Lists of choices in settings (people, areas, days) are toggles; lists of words are typed one
  per line; times get a time field.

### Integration

- Gives the runtime the areas of Home Assistant and where a turn comes from (the satellite or
  device and its area), for the Condition node. Update it together with the app.

## 0.1.24

### App

- **A port that takes anything; the Debug probe has one input.** Connect the probe to any output:
  audio is recorded to play back, text is shown as before, and any other data (a speaker match,
  say) shows its fields. Probes in your graphs move over by themselves; a probe that had both
  audio and text connected becomes two.
- **Add a node on a wire.** Drag a wire from a port and drop it on empty canvas: a menu of the
  nodes that fit that port opens there, by kind first (speech-to-text, text-to-speech, audio,
  agents, logic, debug), or search them all by typing. The wire stays drawn up to a ghost of the
  node, and the node picked lands there, wired.
- **Copy and paste nodes.** ⌘C / Ctrl+C copies the selected nodes with the wires between them,
  ⌘V pastes (here or in another graph), ⌘D duplicates, ⌘A selects every node.
- **Filter the node list** by what nodes are for: chips under the search.
- **Editor polish.** Dark tooltips that show quickly; the debug panel's height can be dragged;
  the turn list lines up with the node list; the node search keeps its height; the top bar is as
  tall as Home Assistant's header.

### Integration

- No changes, no need to update.

## 0.1.23

### App

- **Deepgram speech-to-text and text-to-speech.** Two new nodes talk to Deepgram's Flux models
  directly, to try against Soniox. *Deepgram speech-to-text* recognizes speech in real time with
  partial results and decides itself when the command is over, like Soniox, so it replaces the
  Soniox node in a graph as is; the multilingual model speaks Russian. *Deepgram text-to-speech*
  speaks while the agent is still writing, with any Flux voice (nine Russian ones among them).
  Add your Deepgram API key under **Secrets** as `deepgram`.

### Integration

- No changes, no need to update.

## 0.1.22

### App

- No changes, no need to update.

### Integration

- **Music goes on after the song you asked for.** Asked to play a song, an artist or an album,
  the speaker keeps playing similar music afterwards (Music Assistant's radio mode) instead of
  falling silent; say "only this song" to hear just the one.

## 0.1.21

### App

- **Skills: your own tools for the LLM agent.** On the new Skills page of the editor, describe a
  tool on top of Home Assistant's actions: a name and when to use it, the fields the agent fills
  in (text, a number, a choice from a list) and the actions to run with them, for example open an
  app on an Android TV over ADB or search YouTube on it. The agent only fills the fields; the
  actions are yours, and text goes into a command only escaped (`{query|url}`, `{query|shell}`).
  Home Assistant runs them as the person who speaks. Quick commands can replay skills too. A
  skill can be turned off without removing it.

### Integration

- Runs the Home Assistant actions of skills for the app. Update it together with the app.

## 0.1.20

### App

- **Changing a quick command no longer makes a copy.** Asked to add phrases to a quick command,
  the LLM agent saved a second one and the first stayed. It now changes the command itself: add
  or remove phrases, replace what it does or its answer; saving a command with a phrase another
  one has replaces that one. Remove copies made before on the Quick commands page.

### Integration

- No changes, no need to update.

## 0.1.19

### App

- **The LLM agent teaches quick commands.** After it did something with Home Assistant that
  people will ask for again (several devices at once, such as "movie night", or a device called
  by a nickname), the agent offers to remember it and, when you agree, saves the phrases and
  exactly what it did. Quick commands then run it at once, without an LLM, as the person who
  speaks, and match the phrase in any form of its words. Ask "remember it as a quick command" or
  "forget the quick command…" yourself too. Only people Home Assistant knows can teach. The new
  setting **Teaches quick commands** (under Tools, on by default) turns it off.
- **Quick commands page** in the editor (the lightning button): every learned command with its
  phrases, what it does step by step, its answer, who taught it and how often it was used; edit
  the phrases and the answer, or remove it.

### Integration

- Tells the app whether the devices a Home Assistant tool touched are in the speaker's room, so
  learned commands can be confirmed with a sound too. Update it together with the app.

## 0.1.18

### App

- **Quick commands understand names in any case.** Home Assistant compares names literally, so
  "включи свет в гостиной" missed the area "Гостиная". When it does not understand a phrase, the
  second try now writes every room, floor and device name the way Home Assistant has it ("в
  гостиной" → "Гостиная", "настольную лампу" → "Настольная лампа"), using a Russian dictionary.
- **A sound instead of words**, as Home Assistant does: Quick commands get the output ack and the
  setting Confirm with a sound (in the same room as the speaker, always, never). Connect the new
  **Sound signal** node to it: it plays Home Assistant's confirmation sound, or a short sound of
  your own uploaded in its settings. Join its sound with text-to-speech using First present, which
  now joins audio too. Without ack connected, answers are spoken as before.

### Integration

- Lists the names Assist knows and tells whether a command touched only devices in the
  speaker's room. Update it together with the app.

## 0.1.17

### App

- **Home Assistant quick commands.** A new node runs the commands Home Assistant understands by
  itself (turn on the light, set the temperature, start a timer, your own custom sentences) in a
  fraction of a second, without an LLM; everything else goes on unchanged to the next agent.
  When Home Assistant does not understand a phrase, it tries once more without punctuation,
  politeness and fillers ("please", "listen", "can you"…) and the words you list, such as the
  assistant's name. What a quick command did becomes part of the dialogue, so the LLM agent knows
  it ("turn it back on").
- **First present** (formerly First utterance) joins two branches of any kind of text: its output
  has the type connected to its inputs, and a text stream passes through as it comes. Use it to
  join a quick command and an agent in front of the client output and text-to-speech.
- **One text input** on Debug probe and Text converter: connect any kind of text. Graphs are
  updated when the app starts: a probe that watched several texts becomes one probe per text.
- Ports may take several types: wires, pins and the legend show the type each port carries in
  the graph, and the editor only lets you connect what fits.
- The dialogue is shared by the nodes of a session; the LLM agent keeps its dialogue there now.

### Integration

- Tells the app why Home Assistant's own agent did not handle a phrase, so quick commands pass
  only those on. Update it together with the app.

## 0.1.16

### App

- **The LLM agent's journal in live debug.** Select the agent (on the canvas or in the waterfall)
  and a journal opens next to the waterfall: the facts and the dialogue it used, the whole prompt
  sent to the model, every model request and answer, and every tool call with its arguments,
  result and time (remembering, controlling the home, playing music). Failed calls stand out.
  The journal is written only while live debug is on; otherwise what people said stays out of the
  trace, as before.

### Integration

- No changes, no need to update.

## 0.1.15

### App

- No changes, no need to update.

### Integration

- **The LLM agent plays music with Music Assistant.** Home Assistant's own tools for language
  models can pause or skip, but not find and start music; FlowPilot Assist adds a tool that does.
  Ask for a song, an artist, an album, a playlist or a radio station, even misspelled: Music
  Assistant searches every source and your library's playlists, and the best match plays at once
  (with several close matches the agent asks which). Without a place, it plays on the Music
  Assistant player in the room of the speaker that heard you; "play some music" plays the
  library's endless mix, or the music the agent remembers you like. Only players exposed to Assist
  are used. Restart Home Assistant after updating.

## 0.1.14

### App

- **The LLM agent controls the home.** It gets Home Assistant's own tools for language models
  (the same that Home Assistant's OpenAI or Ollama conversation agents get): turning devices on
  and off, brightness, climate, media, the current state of the home, timers on satellites. Only
  entities exposed to Assist (Settings → Voice assistants → Expose) can be used, and Home Assistant
  runs every action as the person who speaks; on a satellite, "here" means its area. The new
  setting **Controls the home** (under Tools, on by default) turns it off. Needs a model with
  function calling and the integration of this version.

### Integration

- Gives the app Home Assistant's tools for language models and runs them for the LLM agent.
  Update it together with the app, then restart Home Assistant.

## 0.1.13

### App

- **Live debug shows where time goes in a streaming turn.** Every node used to show about the same
  time, because with streamed audio all of them run for the whole turn. Now each node shows its
  **reaction** (first input to first output: how quickly it starts answering) and the time **after
  its input** (end of input to end of output: what it still did once it had everything). The
  waterfall draws when each node's output flowed and where its input ended, the canvas shows the
  reaction on the node, and the turn's headline shows the time from the end of speech to the first
  text and the first sound.

### Integration

- No changes, no need to update.

## 0.1.12

### App

- **The LLM agent knows who it talks to and who is home.** On every turn it gets the home's people
  from Home Assistant (people with where they are, and users without a person) and is told which
  of them is talking: the Home Assistant user of the Assist chat, or the Telegram user mapped in
  Telegram Assist. The new setting **Knows the household** (under Memory, on by default) turns it
  off. Needs the integration of this version.

### Integration

- Gives the app the home's people and where they are, so the LLM agent knows who it talks to.
  Update it together with the app.

## 0.1.11

### App

- **Reasoning setting for the LLM agent**: how much a reasoning model thinks before answering
  (none, low, medium, high). Thinking helps with tricky questions but delays the first word; None
  suits voice. Not set, the model decides and nothing is sent, so APIs that do not know the setting
  keep working.
- **Remembering works with OpenAI's reasoning models** (such as gpt-6-sol). They refuse tools while
  reasoning, and the agent used to answer without them, so it could not remember anything. Now it
  turns reasoning off for itself and keeps the tools; live debug shows `llm.agent.no_reasoning`.
  Set **Reasoning** to None to skip that first refused request.

### Integration

- No changes, no need to update.

## 0.1.10

### App

- **The agent can remember on its own.** The LLM agent's new setting **Remembers facts**: when
  asked (as before), on its own too, or never. On its own, it also keeps what it learns about the
  home and the family (names, birthdays, pets, routines, habits), never health, money, passwords or
  private matters, and says so in a few words. What it keeps is on the Memory page, marked as
  written by the assistant. **Remember on request** turned off becomes **Never**.
- **Memory settings in one place.** The agent's dialogue, memory and remembering settings open
  from one entry, **Memory**, in the node's settings.
- The agent no longer answers that it cannot remember things for later: it is told it has a
  long-term memory. Facts about the family, pets and the house are kept as the home's; when it is
  not known who is speaking, facts are kept as the home's instead of being refused. The same fact
  is not kept twice.

### Integration

- No changes, no need to update.

## 0.1.9

### App

- **Memory.** A new **Memory** page in the editor (the button next to Secrets) keeps facts the
  assistant knows: the home's, for everyone, and each person's own, only for them. LLM agents put
  them into their instructions on every turn; edits apply at once.
- **The agent remembers on request.** Say "remember that…" or "forget…", and the LLM agent keeps
  or removes the fact itself (needs a model with function calling; the new setting **Remember on
  request** turns it off). A personal fact needs to know who is speaking: the Home Assistant user of
  the Assist chat, or a Telegram user mapped in Telegram Assist; others' personal facts are never
  shown or forgotten.
- **Dialogues survive restarts and graph edits.** They used to be forgotten on every Deploy and app
  restart. A Telegram chat stays one dialogue until `/new`; the new agent setting **Dialogue kept,
  hours** (24) says when a quiet dialogue is forgotten.
- **Voice or text turn has two outputs**: one for spoken turns, one for typed ones, instead of a
  setting. Graphs using it are updated when the app starts.

### Integration

- Lists Home Assistant users to the app, so facts on the Memory page can belong to a person.
  Update it together with the app.

## 0.1.8

### App

- **LLM agent.** A lightweight agent for any OpenAI-compatible API (OpenAI, OpenRouter, Ollama,
  LM Studio…): the answer is streamed, so speech starts on the first words; the dialogue is
  remembered per conversation; instructions can use the current date, time, weekday and language;
  the model is picked from the list the API offers.
- **Voice or text turn.** A filter that lets a text stream through only in spoken turns (or only in
  typed ones). Put it in front of text-to-speech, and typed turns (Assist chat, automations,
  Telegram through Assist) get their answer as text without synthesizing speech.
- Long text settings (an agent's instructions) are edited in a multi-line field.

### Integration

- No changes, no need to update.

## 0.1.7

### App

- **Cloned voices in Soniox text-to-speech.** The voice list adds the voices you cloned in Soniox,
  by name, with a note when a voice is not yet ready for the chosen model.
- **Text converter.** One node turns recognized speech, an utterance, a text stream or an agent's
  answer into all four: for example an answer that comes whole into a stream for text-to-speech,
  or one agent's answer into the next agent's utterance.
- **Client input and output are always there.** Every graph has them exactly once: they are no
  longer in the palette, cannot be deleted, and a graph without one gets it back when opened.
- Node subtitles show the names of choices a node lists itself (a voice, a model) instead of raw
  ids.

### Integration

- No changes, no need to update.

## 0.1.6

### App

- **Soniox nodes.** Soniox speech-to-text and text-to-speech talk to Soniox directly, with every
  setting in the node: model, language, terms and context, how quickly the end of speech is
  detected, the longest command, wake words to cut; voice, speed and sample rate for speech. Speech
  recognition streams partial results and detects the end of speech itself, so it needs no voice
  command segmenter; text-to-speech speaks while the agent is still writing. The Soniox Wyoming app
  is no longer needed for FlowPilot (Assist without FlowPilot still uses it).
- **Secrets.** API keys are entered once under Secrets in the editor (the key button in the top
  bar) and picked by name in node settings. A value is never shown again; graphs that use a secret
  restart when it changes, and a graph whose secret is not set shows a warning.

### Integration

- Renamed to **FlowPilot Assist**, so its updates are not confused with the FlowPilot app's.
  Settings and entities stay as they are.

## 0.1.5

### App

- Gain and Automatic gain nodes for quiet microphones: a fixed gain, or speech brought to an even
  level (quiet speech raised, loud speech lowered, background noise left alone, no clipping). Put
  them in front of Voice command segmenter and speech-to-text.
- Live debug shows what each node reported about the selected turn right on the node: the speech
  level that came in, the gain applied, why a voice command ended.
- Number settings with a range get a slider with a field for exact values and a reset to the
  default. Voice command segmenter and Wyoming timeouts now have upper limits (for example, the
  longest command is at most 60 s).

### Integration

- No changes, no need to update.

## 0.1.4

- FlowPilot text-to-speech: pick `tts.flowpilot_<graph>` (or FlowPilot Text-to-speech for the
  main graph) in an Assist assistant and the answer is spoken by the graph's own text-to-speech
  nodes instead of a Home Assistant voice. Long answers stream; repeated answers come from Home
  Assistant's cache until you deploy a changed graph.
- A fallback voice in the FlowPilot integration options speaks what FlowPilot has no speech for:
  answers of local intents, satellite announcements, `tts.speak`, graphs without text-to-speech.
- Development nodes: the echo agent is gone (use Fixed answer with `{text}`); a beeping
  text-to-speech for trying the speech path without a voice service.

## 0.1.3

- Debug probe: one debugging node for audio and text. Put it next to any output and, in live
  debug, the selected turn's recording plays and its text shows right on the node. Debug probes
  run only while live debug is on (greyed out otherwise), so nothing is recorded unless you look.
- Fixed answer stands in for an agent: it answers with a set text, at once or word by word, and
  `{text}` repeats what was said.
- Try a graph without a satellite: in live debug the Client input node starts a turn with typed
  text, a microphone recording or an audio file.
- Graphs with the Record audio or Fixed text nodes of 0.1.2 are updated to the new nodes when
  loaded. Earlier recordings are no longer listed in the editor.
- Debug nodes are red; a node's run time is green unless it failed.

## 0.1.2

- Each deployed graph gets its own FlowPilot speech-to-text and agent entities, so every Assist
  assistant can run its own graph; the plain FlowPilot entities follow the main graph, which you
  star in the editor.
- Debugging nodes: Record audio (one WAV per turn on any audio wire, played back in live debug,
  kept out of backups) and Fixed text (sends a set text at once or word by word).
- Settings that name a Wyoming service, an entity, a model, a language, a voice or a speaker are
  picked from lists, with your own value one click away; nodes show names instead of raw values.
- Ctrl+S / Cmd+S deploys; two-finger scroll pans the canvas; "Refresh list" shows its progress.

## 0.1.1

- Adding the integration by hand on Home Assistant OS finds the FlowPilot app by itself instead of
  asking for an address and a token.
- New icons and logos for the app and the integration (light and dark), and the same mark in the
  editor.

## 0.1.0

- First release: the FlowPilot runtime with the graph editor in the Home Assistant sidebar
  (light and dark themes, English and Russian), live debug, drafts and deploy without restarts.
- Nodes: Home Assistant conversation agent, speech-to-text and text-to-speech; any Wyoming
  speech-to-text and text-to-speech service; voice command segmenter; first utterance.
- The FlowPilot integration finds the add-on by itself; repair issues when a graph refers to
  Home Assistant entities that are gone.
