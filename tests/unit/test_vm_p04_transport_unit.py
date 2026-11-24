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
            {"userAgent": f"codex/{transport.proof.CODEX_VERSION}"},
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


@pytest.fixture
def probe_binding(tmp_path):
    workspace = tmp_path.resolve()
    context = {
        "job_id": "job-one",
        "lease_generation": 42,
        "installation_id": "installation-one",
        "nonce": "a" * 64,
    }
    parent = workspace / "operator-parent-context.json"
    transport.proof.save(parent, transport.proof.encoded([context]))
    held = workspace / "held.json"
    held.write_text(
        json.dumps(
            {
                "ok": True,
                "operation": "inspect",
                "data": {
                    "receipt": {
                        "job_id": "job-one",
                        "lease_generation": 42,
                        "job_state": "awaiting_manual",
                        "resource_id": "macos-main",
                    }
                },
            }
        )
    )
    authority = workspace / "authority.json"
    approval = {
        "source": "user",
        "decision": "approved",
        "job_id": "job-one",
        "lease_generation": 42,
        "candidate": "a" * 40,
        "operation": transport.OPERATIONS["p04"],
        "scope": "native read-only EE and ignored fixture pre-P06 originals",
        "original_reference": "approved-user-turn",
        "install_route": transport.PROBE_ROUTE,
    }
    authority.write_text(json.dumps(approval))
    held.chmod(0o600)
    authority.chmod(0o600)
    receipt = workspace / transport.PROBE_RECEIPT
    receipt.parent.mkdir(mode=0o700)
    args = SimpleNamespace(
        mode="p04",
        workspace=workspace,
        held=held,
        authority=authority,
        candidate="a" * 40,
        cutoff="2999-01-01T01:00:00+00:00",
        probe_install_receipt=receipt,
        shared=workspace / "installed/shared",
        codex=Path("/bin/codex"),
        podway=Path("/bin/podway"),
    )
    return args, context, approval


@pytest.mark.parametrize(
    "route", ["probe", "stock", "implicit", "wrong-path", "canary"]
)
def test_probe_install_route_is_explicit_and_separate(probe_binding, route):
    args, _context, approval = probe_binding
    if route == "stock":
        del approval["install_route"]
        args.probe_install_receipt = None
    elif route == "implicit":
        args.probe_install_receipt = None
    elif route == "wrong-path":
        args.probe_install_receipt = (
            args.workspace / "results/epic-role-procedures/candidate.json"
        )
    elif route == "canary":
        args.mode = "canary"
        approval.update(
            operation=transport.OPERATIONS["canary"],
            scope="native disposable P04 canary",
        )
    args.authority.write_text(json.dumps(approval))
    if route in {"probe", "stock"}:
        transport.held_scope(args)
    else:
        with pytest.raises(ValueError, match="distinct path and explicit authority"):
            transport.held_scope(args)


@pytest.mark.parametrize(
    "drift",
    [
        "lease",
        "installation",
        "authority",
        "sha",
        "version",
        "manifest",
        "tools",
        "inventory",
    ],
)
def test_probe_install_rechecks_original_against_current_observation(
    probe_binding, monkeypatch, drift
):
    args, context, _approval = probe_binding
    current = {
        "candidate_sha": args.candidate,
        "version": "0.1.23-dev." + args.candidate[:12],
        "manifest_sha256": "original-manifest",
        "podway_tools": {
            "identity": {
                "request_id": "first-native-call",
                "generated_at": "first-observed-time",
                "result": {"version": "v0.2.17"},
            },
            "binary_sha256": "original-podway",
        },
        "inventory_sha256": "original-inventory",
    }

    def observe(paths, job, env):
        assert paths is args
        assert job["job_id"] == context["job_id"]
        assert env["HAEPARI_PARENT_CONTEXT"]
        return current

    monkeypatch.setattr(transport, "observe_installed_probe", observe)
    transport.record_probe_install(args)
    authority = args.authority.read_bytes()
    env = {"HAEPARI_PARENT_CONTEXT": "exact-validated-parent"}
    current["podway_tools"]["identity"].update(
        request_id="next-native-call", generated_at="next-observed-time"
    )
    raw = transport.verify_probe_install(args, context, authority, env)
    document = json.loads(raw)
    assert document["schema"] == transport.PROBE_SCHEMA
    assert document["observation"]["podway_tools"]["identity"]["request_id"] == (
        "first-native-call"
    )
    assert args.probe_install_receipt.stat().st_mode & 0o077 == 0
    with pytest.raises(ValueError, match="already exists"):
        transport.record_probe_install(args)

    if drift == "lease":
        context["lease_generation"] += 1
    elif drift == "installation":
        context["installation_id"] = "installation-two"
    elif drift == "authority":
        authority += b"\n"
    elif drift == "tools":
        current["podway_tools"]["identity"]["result"]["version"] = "v0.2.16"
    else:
        fields = {
            "sha": "candidate_sha",
            "version": "version",
            "manifest": "manifest_sha256",
            "inventory": "inventory_sha256",
        }
        current[fields[drift]] = "foreign observed value"
    with pytest.raises(ValueError, match="differs from current installed evidence"):
        transport.verify_probe_install(args, context, authority, env)
    assert args.probe_install_receipt.read_bytes() == raw
    assert not (args.workspace / "results").exists()


@pytest.mark.parametrize("drift", [None, "marketplace", "disabled", "manifest", "tree"])
def test_probe_observes_the_sealed_installed_consumer(
    probe_binding, monkeypatch, drift
):
    args, _, _ = probe_binding
    home = args.workspace / "home"
    monkeypatch.setattr(transport.Path, "home", lambda: home)
    artifact = args.workspace / "artifact"
    package = artifact / "plugins/aquarium"
    version = "0.1.23-dev." + args.candidate[:12]
    installed = home / ".codex/plugins/cache/root-kernel/aquarium" / version
    manifest = json.dumps({"version": version})
    for directory in (package, installed):
        metadata = directory / ".codex-plugin"
        metadata.mkdir(parents=True)
        (metadata / "plugin.json").write_text(manifest)
    if drift == "manifest":
        (installed / ".codex-plugin/plugin.json").write_text("{}")
    args.shared = installed / "shared"
    args.shared.mkdir()
    args.codex = args.workspace / "codex"
    args.podway = args.workspace / "podway"
    args.codex.write_bytes(b"selected codex")
    inputs = args.workspace / "harness/inputs.json"
    inputs.parent.mkdir()
    inputs.write_bytes(b"sealed inputs")

    registration = {
        "name": "root-kernel",
        "marketplaceSource": {"source": str(artifact)},
    }
    if drift == "marketplace":
        registration["marketplaceSource"]["source"] = "/foreign"
    plugin = {
        "name": "aquarium",
        "version": version,
        "enabled": drift != "disabled",
        "source": {"source": "local", "path": str(package)},
    }

    def native(argv, *, timeout):
        assert argv[:2] == ["/usr/bin/sandbox-exec", "-p"]
        assert "(deny network*)(deny file-write*)" in argv[2]
        assert argv[3:5] == [str(args.codex), "plugin"]
        assert timeout == 20
        row = (
            {"marketplaces": [registration]}
            if argv[5:] == ["marketplace", "list", "--json"]
            else {"installed": [plugin]}
        )
        return SimpleNamespace(returncode=0, stdout=json.dumps(row))

    lib = SimpleNamespace(
        context_value=lambda _: str(args.podway),
        sha256_file=lambda path: path.read_bytes().hex(),
        run=native,
        tree_sha256_from_directory=lambda path: (
            "changed" if path == installed and drift == "tree" else "sealed"
        ),
    )
    context = SimpleNamespace(
        inputs={
            "candidate": {
                "git_sha": args.candidate,
                "base_commit": args.candidate,
                "development_version": "v" + version,
                "dirty_harness_snapshot": False,
            },
        },
        home=home,
        codex=str(args.codex),
        marketplace="root-kernel",
        profile=lambda _: {
            "components": [
                {
                    "name": "codex",
                    "version": transport.proof.CODEX_VERSION,
                    "executable_sha256": "sha256:" + b"selected codex".hex(),
                }
            ]
        },
        profile_digest=lambda _: "selected-profile",
        inventory_entries=lambda: [
            {"installation_scope": "codex-plugin-cache", "relative_path": "aquarium"}
        ],
    )
    observations = []

    def tools(current, stage):
        assert current is context
        observations.append(stage)
        return {"identity": "stock-gen2-readback"}

    sealed = {"artifact_tree_sha256": "admitted"}
    if drift:
        with pytest.raises(ValueError, match="native registration"):
            transport.observe_probe_consumer(args, context, sealed, lib, tools)
        assert observations == []
    else:
        result = transport.observe_probe_consumer(args, context, sealed, lib, tools)
        assert result["manifest_sha256"] == transport.proof.digest(manifest.encode())
        assert result["artifact_tree_sha256"] == "admitted"
        assert result["podway_tools"] == {"identity": "stock-gen2-readback"}
        assert result["inventory_count"] == 1
        assert observations == ["candidate"]
