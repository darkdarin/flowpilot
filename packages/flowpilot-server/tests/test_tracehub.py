import asyncio
import logging
from typing import Any

import pytest

from flowpilot_core.runtime import TraceEvent
from flowpilot_server.tracehub import BACKLOG, QUEUE_SIZE, TraceHub, recent_turns


def _turn(hub: TraceHub, turn_id: str, nodes: int) -> None:
    sink = hub.sink("main")
    sink.emit(TraceEvent(turn_id, "turn.start"))
    for n in range(nodes):
        sink.emit(TraceEvent(turn_id, "node.start", f"n{n}"))
        sink.emit(TraceEvent(turn_id, "node.end", f"n{n}", attrs={"status": "ok"}))
    sink.emit(TraceEvent(turn_id, "turn.end", attrs={"status": "ok"}))


def test_a_new_editor_gets_the_newest_turns_whole() -> None:
    # more events than the backlog keeps: an editor still gets the last turn up to its end
    hub = TraceHub()
    for t in range(8):
        _turn(hub, f"t{t}", 100)
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(QUEUE_SIZE)
    hub.subscribe("main", queue)
    got = [queue.get_nowait() for _ in range(queue.qsize())]
    assert len(got) <= BACKLOG
    assert got[0]["event"] == "turn.start"
    assert got[-1] == {**got[-1], "turn_id": "t7", "event": "turn.end"}


def test_recent_turns_fit_the_room_and_start_with_a_turn() -> None:
    events = [
        {"event": e, "turn_id": t} for t in ("a", "b") for e in ("turn.start", "x", "turn.end")
    ]
    assert recent_turns(events, 0) == events
    assert recent_turns(events, 4) == events[3:]  # "a" cut short: left out
    assert recent_turns(events, 2) == []


def test_notable_events_go_to_the_log(caplog: pytest.LogCaptureFixture) -> None:
    hub = TraceHub()
    sink = hub.sink("main")
    with caplog.at_level(logging.INFO, logger="flowpilot_server.tracehub"):
        sink.emit(TraceEvent("t1", "turn.start"))
        sink.emit(TraceEvent("t1", "node.start", "stt"))
        sink.emit(TraceEvent("t1", "soniox.stt", "stt", attrs={"ended_by": "end", "chars": 12}))
        sink.emit(TraceEvent("t1", "turn.end", attrs={"status": "ok"}))
    lines = [r.getMessage() for r in caplog.records]
    assert lines == [
        "main t1 soniox.stt [stt] ended_by=end chars=12",
        "main t1 turn.end status=ok",
    ]
