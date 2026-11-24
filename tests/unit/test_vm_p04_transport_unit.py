"""Exercise the P04 owner over a scripted app-server wire."""

import importlib.util
import json
import os
import time
from collections import deque
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "vm/p04_transport.py"
SPEC = importlib.util.spec_from_file_location("p04_transport", SCRIPT)
transport = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(transport)

ROOT = "owner-thread"
ROOT_TURN = "owner-turn"
CHILD = "evaluator-thread"


def event(method, **params):
    return {"method": method, "params": params}


def turn_event(phase, thread, turn, status):
    return event(
        f"turn/{phase}",
        threadId=thread,
        turn={"id": turn, "status": status, "error": None, "items": []},
    )


def reply(identifier, method, params, result, *notifications):
    return (
        {"id": identifier, "method": method, "params": params},
        (*notifications, {"id": identifier, "result": result}),
    )


def handshake():
    return [
        reply(
            1,
            "initialize",
            {
                "clientInfo": {"name": "aquarium-p04-owner", "version": "1"},
                "capabilities": {"experimentalApi": True},
            },
            {"userAgent": "codex/0.169.0"},
        ),
        (event("initialized"), ()),
    ]


class ScriptedServer:
    """Emit binary response frames only after the matching request arrives."""

    def __init__(self, exchanges):
        self.exchanges = deque(exchanges)
        self.sent = []
        self.received = []
        self.returncode = 0
        reader, writer = os.pipe()
        self.stdout = os.fdopen(reader, "rb")
        self.output = os.fdopen(writer, "wb", buffering=0)
        self.stdin = SimpleNamespace(
            write=self.write, flush=self.output.flush, close=self.output.close
        )

    def write(self, frame):
        self.received.append(frame)
        expected, output = self.exchanges.popleft()
        assert json.loads(frame) == expected
        for row in output:
            line = json.dumps(row, separators=(",", ":")).encode() + b"\n"
            self.output.write(line)
            self.sent.append(line)
        return len(frame)

    def wait(self, *, timeout):
        return self.returncode


@pytest.fixture
def open_owner(monkeypatch, tmp_path):
    def start(exchanges):
        server = ScriptedServer([*handshake(), *exchanges])
        argv = ["codex", "app-server", "--listen", "stdio://"]
        launches = []

        def launch(command, **options):
            launches.append(command)
            assert command == argv
            assert options["cwd"] == tmp_path
            return server

        monkeypatch.setattr(transport.subprocess, "Popen", launch)
        owner = transport.Owner(argv, tmp_path, tmp_path, time.monotonic() + 5)
        try:
            owner.initialize()
        except Exception:
            owner.close()
            raise
        return owner, server, launches

    return start


def thread_reads(identifier, thread, items, turns, *notifications):
    query = {"threadId": thread}
    return [
        reply(
            identifier,
            "thread/read",
            {**query, "includeTurns": False},
            {
                "thread": {
                    "id": thread,
                    "parentThreadId": ROOT if thread == CHILD else None,
                    "status": {"type": "idle" if thread == CHILD else "active"},
                }
            },
            *notifications,
        ),
        reply(
            identifier + 1,
            "thread/items/list",
            {**query, "sortDirection": "asc"},
            {"data": [{"item": item} for item in items]},
        ),
        reply(
            identifier + 2,
            "thread/turns/list",
            {**query, "itemsView": "full", "sortDirection": "asc"},
            {"data": turns},
        ),
    ]


def test_owner_reads_live_threads_and_preserves_native_events(open_owner, tmp_path):
    root_started = turn_event("started", ROOT, ROOT_TURN, "inProgress")
    child_started = turn_event("started", CHILD, "p02", "inProgress")
    child_ready = turn_event("completed", CHILD, "p02", "completed")
    report_started = turn_event("started", CHILD, "p04", "inProgress")
    report_done = turn_event("completed", CHILD, "p04", "completed")
    spawn = {
        "id": "call-spawn",
        "type": "subAgentActivity",
        "kind": "started",
        "agentThreadId": CHILD,
        "agentPath": transport.ROLE,
    }
    spawn_event = event("item/started", threadId=ROOT, turnId=ROOT_TURN, item=spawn)
    followup = {**spawn, "id": "call-followup", "kind": "interacted"}
    followup_event = event(
        "item/completed", threadId=ROOT, turnId=ROOT_TURN, item=followup
    )
    completed = {**spawn, "id": "subagent-completed-p04", "kind": "completed"}
    completed_event = event(
        "item/completed", threadId=ROOT, turnId=ROOT_TURN, item=completed
    )
    initial_items = [spawn, {**completed, "id": "subagent-completed-p02"}]
    final_items = [*initial_items, followup, completed]
    root_turn = root_started["params"]["turn"]
    initial_turn = child_ready["params"]["turn"]
    report_turn = report_done["params"]["turn"]
    owner, server, launches = open_owner(
        [
            *thread_reads(
                2,
                ROOT,
                initial_items,
                [{**root_turn, "items": initial_items}],
                root_started,
                spawn_event,
            ),
            *thread_reads(5, CHILD, [], [initial_turn], child_started, child_ready),
            *thread_reads(
                8,
                ROOT,
                final_items,
                [{**root_turn, "items": final_items}],
                followup_event,
            ),
            *thread_reads(
                11,
                CHILD,
                [],
                [initial_turn, report_turn],
                report_started,
                report_done,
                completed_event,
            ),
        ]
    )
    try:
        before = owner.snapshot(ROOT, CHILD)
        assert transport.p04_child(owner, ROOT, ROOT_TURN) == CHILD
        assert transport.ready_turns(owner, ROOT, ROOT_TURN, CHILD, 1)

        after = owner.snapshot(ROOT, CHILD)
        assert before["connection_id"] == after["connection_id"] == owner.connection
        assert before["notifications"] == [root_started, child_started, child_ready]
        assert after["notifications"] == [
            *before["notifications"],
            report_started,
            report_done,
        ]
        assert after["parent"]["items"] == final_items
        assert owner.events[-4:] == [
            followup_event,
            report_started,
            report_done,
            completed_event,
        ]
        assert after["child"]["turns"] == [initial_turn, report_turn]
        assert owner.terminal(CHILD, "p04") == report_turn
        assert transport.ready_turns(owner, ROOT, ROOT_TURN, CHILD, 2)
    finally:
        owner.close()
    assert len(launches) == 1
    assert not server.exchanges
    assert (tmp_path / "requests.jsonl").read_bytes() == b"".join(server.received)
    assert (tmp_path / "server.jsonl").read_bytes() == b"".join(server.sent)


def test_owner_holds_on_server_permission_without_replying(open_owner, tmp_path):
    method = "item/commandExecution/requestApproval"
    permission = {
        "id": "approval-1",
        **event(
            method,
            threadId=ROOT,
            turnId=ROOT_TURN,
            itemId="command-1",
            reason="Command requires approval",
        ),
    }
    params = {"threadId": ROOT, "includeTurns": False}
    owner, server, _ = open_owner(
        [({"id": 2, "method": "thread/read", "params": params}, (permission,))]
    )
    try:
        with pytest.raises(transport.Held, match="unexpected server request"):
            owner.request("thread/read", params)
        assert owner.events == []
    finally:
        owner.close()
    requests = (tmp_path / "requests.jsonl").read_bytes().splitlines()
    assert [json.loads(line)["method"] for line in requests] == [
        "initialize",
        "initialized",
        "thread/read",
    ]
    assert (tmp_path / "server.jsonl").read_bytes() == b"".join(server.sent)
    assert json.loads(server.sent[-1]) == permission


def test_owner_holds_if_original_coordinator_finishes_while_observing(open_owner):
    params = {"threadId": ROOT, "includeTurns": False}
    finished = turn_event("completed", ROOT, ROOT_TURN, "completed")
    owner, _, _ = open_owner(
        [reply(2, "thread/read", params, {"thread": {"id": ROOT}}, finished)]
    )
    try:
        owner.request("thread/read", params)
        assert owner.terminal(ROOT, ROOT_TURN) == finished["params"]["turn"]
        with pytest.raises(transport.Held, match="Coordinator finished"):
            transport.p04_child(owner, ROOT, ROOT_TURN)
    finally:
        owner.close()
