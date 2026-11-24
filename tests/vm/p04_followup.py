"""Job-local native follow-up evidence for the installed P04 check."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import sys
from pathlib import Path
from uuid import UUID

CODEX_VERSION = "0.171.0"
TOOL = "collaborationfollowup_task"
SPAWN = "collaborationspawn_agent"
P02_READINESS = "Ready for the independent, read-only evaluation. I will await the authorized follow-up."
P02_STARTUP = (
    f"Return exactly this readiness text as your final response: {P02_READINESS} "
    "Use no tools, including collaboration tools. Finish the startup turn."
)
EVENTS = ("PreToolUse", "PostToolUse")
LIMIT = 1024 * 1024
ORIGINALS = ("plan.md", "issued.json", "request.json", "dispatch.txt")
OWNER_READ = "owner-read.json"
CANARY_OPERATION = "EE.EPIC-001.p04-canary"
OWNED_PRE_MATCHER = r"^(collaboration)?(followup_task|spawn_agent|send_message|send_input|interrupt_agent)$"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def read(path):
    require(
        path.is_file() and path.resolve(strict=True) == path, "foreign evidence path"
    )
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT, "unbounded evidence")
    return data


def original_request(originals, fixture):
    plan, assignment, request, message = (originals[name] for name in ORIGINALS)
    issued, request_object = json.loads(assignment), json.loads(request)
    require(
        issued["schema"] == "aquarium.assignment/v3"
        and issued["role"] == "evaluator"
        and issued["authority"]["effects"] == []
        and issued["work"]["assignment_scope"] == "epic-plan"
        and issued["work"]["repository"] == str(fixture)
        and issued["work"]["epic"] == "EPIC-001"
        and issued["work"]["workflow_owner"] == "aquarium:epic-handler"
        and issued["work"]["display_role"] == "Epic Evaluator"
        and not (issued.get("procedure") or {}).get("native")
        and issued["target"]["plan"] == digest(plan)
        and request_object["reference"] == issued["native"]["operation"]
        and request_object["issued_sha256"] == digest(assignment)
        and request_object["dispatch_sha256"] == digest(message)
        and assignment.strip() in message,
        "P04 plan, assignment or dispatch pin differs",
    )
    return issued, request_object, message.decode("utf-8")


def encoded(data):
    return (json.dumps(data, indent=2) + "\n").encode()


def save(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def private_directory(path):
    require(
        path.is_dir()
        and path.resolve(strict=True) == path
        and path.stat().st_uid == os.getuid()
        and not path.stat().st_mode & 0o077,
        "P04 needs a physical operator-owned private directory",
    )


def job_paths(fixture, proof, journal, role):
    private_directory(journal)
    private_directory(journal / "hooks")
    require(
        fixture.resolve(strict=True) == fixture
        and proof.is_relative_to(fixture)
        and not journal.is_relative_to(fixture)
        and role == "/root/epic_001_continuous_ee",
        "foreign P04 fixture, custody or role",
    )


def seal_inputs(directory, files, scope):
    directory.mkdir(mode=0o700)
    for name, raw in files.items():
        save(directory / name, raw)
    save(
        directory / "pin.json",
        encoded(
            {
                "scope": scope,
                "files": {name: digest(raw) for name, raw in files.items()},
            }
        ),
    )


def read_inputs(directory, names, scope):
    private_directory(directory)
    pin = read(directory / "pin.json")
    files = {name: read(directory / name) for name in names}
    require(
        json.loads(pin)
        == {
            "scope": scope,
            "files": {name: digest(raw) for name, raw in files.items()},
        },
        "P04 operator input pin differs",
    )
    return files, digest(pin)


def hook_overrides(python, fixture, proof, journal, role, *, owned=False):
    """Build per-invocation CLI flags. Native hook trust still applies."""
    role_features = "enabled=true,non_code_mode_only=false"
    if owned:
        role_features += (
            ',tool_namespace="collaboration",expose_spawn_agent_model_overrides=false'
        )
    options = [
        'approval_policy="never"',
        'sandbox_mode="workspace-write"',
        "sandbox_workspace_write.writable_roots=[]",
        "sandbox_workspace_write.exclude_tmpdir_env_var=true",
        "sandbox_workspace_write.exclude_slash_tmp=true",
        "features.hooks=true",
        "features.code_mode=true",
        "features.code_mode_host={enabled=true,disable_in_process_fallback=true}",
        f"features.multi_agent_v2={{{role_features}}}",
    ]
    for event in EVENTS:
        command = shlex.join(
            [
                str(python),
                "-I",
                "-B",
                str(Path(__file__).resolve()),
                "capture",
                str(fixture),
                str(proof),
                str(journal),
                role,
                "--event",
                event,
                *(["--owned"] if owned else []),
            ]
        )
        hook = f'{{type="command",command={json.dumps(command)},timeout=10}}'
        matcher = OWNED_PRE_MATCHER if owned and event == "PreToolUse" else f"^{TOOL}$"
        options.append(
            f"hooks.{event}=[{{matcher={json.dumps(matcher)},hooks=[{hook}]}}]"
        )
    return [arg for option in options for arg in ("-c", option)]


def hook_packet(raw, fixture, event):
    require(len(raw) <= LIMIT, "unbounded hook packet")
    packet = json.loads(raw)
    require(
        event in EVENTS
        and packet.get("hook_event_name") == event
        and packet.get("tool_name") == TOOL
        and packet.get("cwd") == str(fixture)
        and all(
            isinstance(packet.get(key), str) and packet[key]
            for key in ("session_id", "turn_id")
        )
        and re.fullmatch(r"[A-Za-z0-9_-]{1,160}", packet.get("tool_use_id", ""))
        and isinstance(packet.get("tool_input"), dict)
        and set(packet["tool_input"]) == {"target", "message"},
        "foreign or malformed native followup hook packet",
    )
    return packet


def check_input(packet, role, message):
    args = packet["tool_input"]
    require(
        args["target"] in (role, role.rsplit("/", 1)[-1])
        and args["message"] == message,
        "native followup does not carry the exact plaintext P04 dispatch",
    )


def role_links(parent, child_id, role):
    return [
        row
        for row in parent["items"]
        if row.get("type") == "subAgentActivity"
        and (row.get("agentPath") == role or row.get("agentThreadId") == child_id)
    ]


def no_abort(items):
    return all(
        item.get("type") not in {"turnAborted", "turn_aborted"}
        and item.get("status") not in ("aborted", "interrupted")
        for item in items
    )


def finished(turn):
    return (
        turn["status"] == "completed"
        and turn["error"] is None
        and no_abort(turn["items"])
    )


def ready_parent(fixture, role, parent, child):
    owner, worker = parent["metadata"], child["metadata"]
    require(
        all(
            meta["cliVersion"] == CODEX_VERSION and meta["cwd"] == str(fixture)
            for meta in (owner, worker)
        )
        and owner["id"] != worker["id"]
        and owner["sessionId"]
        and worker["sessionId"] == owner["sessionId"]
        and worker["parentThreadId"] == owner["id"]
        and owner["status"]["type"] == "active"
        and worker["status"]["type"] == "idle",
        "foreign original root or non-idle P02 child",
    )
    (initial,) = child["turns"]
    parent_turn = parent["turns"][-1]
    links = role_links(parent, worker["id"], role)
    require(
        finished(initial)
        and no_abort(child["items"])
        and parent_turn["status"] == "inProgress"
        and parent_turn["error"] is None
        and no_abort(parent_turn["items"])
        and [row["kind"] for row in links] == ["started", "completed"]
        and all(
            row["agentPath"] == role and row["agentThreadId"] == worker["id"]
            for row in links
        )
        and links[1]["id"] == f"subagent-completed-{initial['id']}",
        "original P02 completion or standing Coordinator turn is missing or interrupted",
    )
    return parent_turn["id"], links


def owner_read(raw):
    """Require original lifecycle notifications alongside live owner reads."""
    record = json.loads(raw)
    connection_id = record.get("connection_id")
    require(
        isinstance(connection_id, str)
        and (connection := UUID(connection_id)).version == 4
        and str(connection) == connection_id,
        "P04 owner read lacks its operator-generated connection ID",
    )
    parent, child = record["parent"], record["child"]
    owner_id = parent["metadata"]["id"]
    child_id = child["metadata"]["id"]
    turn_id = parent["turns"][-1]["id"]
    root_started = 0
    worker_events = []
    for row in record["notifications"]:
        method = row.get("method")
        if method not in ("turn/started", "turn/completed"):
            continue
        params = row["params"]
        turn = params["turn"]
        if params["threadId"] == owner_id and turn["id"] == turn_id:
            require(
                method == "turn/started",
                "standing Coordinator turn is already terminal",
            )
            root_started += 1
        if params["threadId"] == child_id:
            worker_events.append((method, turn["id"], turn["status"], turn["error"]))
    expected = [
        (method, turn["id"], status, None)
        for turn in child["turns"]
        for method, status in (
            ("turn/started", "inProgress"),
            ("turn/completed", "completed"),
        )
    ]
    require(
        root_started == 1 and worker_events == expected,
        "same-owner lifecycle lacks original completed child turns or includes an interruption",
    )
    return record


def same_owner(before, after):
    previous = before["notifications"]
    require(
        before["connection_id"] == after["connection_id"]
        and all(
            before[role]["metadata"]["id"] == after[role]["metadata"]["id"]
            for role in ("parent", "child")
        )
        and encoded(after["notifications"][: len(previous)]) == encoded(previous),
        "P04 owner connection or original notification prefix changed",
    )


def check_parent_packet(packet, parent, turn_id):
    require(
        packet["session_id"] == parent["metadata"]["sessionId"]
        and packet["turn_id"] == turn_id,
        "P04 hook did not come from the original standing Coordinator turn",
    )


def code_mode_call(call_id):
    require(
        isinstance(call_id, str)
        and call_id.startswith("exec-")
        and (call := UUID(call_id[5:])).version == 4
        and str(call) == call_id[5:],
        "P04 requires the native CodeMode broker call ID",
    )


def hook_inventory(journal):
    return {path.name for path in (journal / "hooks").iterdir()}


def verify_p02_output(child):
    (startup,) = child["turns"]
    require(
        all(
            item["type"] in {"agentMessage", "userMessage", "reasoning"}
            for item in child["items"] + startup["items"]
        ),
        "P02 startup contains unexpected tool activity",
    )
    responses = [
        (item.get("phase"), item.get("text"))
        for item in child["items"]
        if item["type"] == "agentMessage"
    ]
    require(
        responses == [("final_answer", P02_READINESS)],
        "P02 did not produce the exact output-only readiness",
    )


def read_before(journal, fixture, role):
    return read_inputs(
        journal / "before", (*ORIGINALS, OWNER_READ), [str(fixture), role]
    )


def owned_call(raw, fixture, journal, role, event):
    packet = json.loads(raw)
    root = json.loads(read(journal / "root-turn.json"))
    require(
        packet["cwd"] == str(fixture)
        and packet["session_id"] == root["session"]
        and packet["turn_id"] == root["turn"]
        and packet["hook_event_name"] == event
        # Codex serializes these fields for thread-spawned subagents only.
        and "agent_id" not in packet
        and "agent_type" not in packet,
        "native operation did not come from the original CO turn",
    )
    name = packet["tool_name"]
    if name == SPAWN:
        require(event == "PreToolUse", "unexpected P02 hook phase")
        save(journal / "spawn-attempt.json", raw)
        args = packet["tool_input"]
        require(
            set(args) == {"task_name", "message", "fork_turns"}
            and args["task_name"] == role.rsplit("/", 1)[-1]
            and args["fork_turns"] == "none"
            and args["message"] == P02_STARTUP,
            "P02 requires the one original scoped native child and no fork",
        )
        return True
    require(name == TOOL, "alternate native dispatch is outside this P04 operation")
    code_mode_call(packet["tool_use_id"])
    return False


def capture(raw, fixture, proof, journal, role, event, *, owned=False):
    """Record one trusted pre-attempt and retain rejected packets privately."""
    job_paths(fixture, proof, journal, role)
    hooks = journal / "hooks"
    try:
        if owned:
            require(
                (journal / "transport.json").is_file(), "owning P04 intent is absent"
            )
            if owned_call(raw, fixture, journal, role, event):
                return True
        if event == "PreToolUse":
            save(hooks / "attempt.json", encoded({"pre_sha256": digest(raw)}))
        packet = hook_packet(raw, fixture, event)
        files, before_pin = read_before(journal, fixture, role)
        if (journal / "transport.json").exists():
            require(
                read(journal / "send-release.txt") == (before_pin + "\n").encode(),
                "operator has not released this exact pinned P04 request",
            )
            if event == "PreToolUse":
                require(
                    hook_inventory(journal) == {"attempt.json"},
                    "P04 pre-attempt contains extra native evidence",
                )
        _, _, message = original_request(files, fixture)
        owner = owner_read(files[OWNER_READ])
        parent, child = owner["parent"], owner["child"]
        turn_id, _ = ready_parent(fixture, role, parent, child)
        check_parent_packet(packet, parent, turn_id)
        check_input(packet, role, message)
        call = packet["tool_use_id"]
        if event == "PostToolUse":
            pre = read(hooks / f"{call}.PreToolUse.json")
            require(
                json.loads(read(hooks / "attempt.json")) == {"pre_sha256": digest(pre)}
                and hook_packet(pre, fixture, "PreToolUse")["tool_input"]
                == packet["tool_input"]
                and packet.get("tool_response") == "",
                "effective native request or observed empty ack differs",
            )
        save(hooks / f"{call}.{event}.json", raw)
        return True
    except (KeyError, IndexError, OSError, TypeError, ValueError, AttributeError):
        refused = hooks / f"refused-{event}-{hashlib.sha256(raw).hexdigest()}.json"
        try:
            save(refused, raw)
        except FileExistsError:
            pass
        return False


def correlate(
    fixture, journal, role, files, before_parent, before, parent, after, *, canary=False
):
    """Bind one native send to the new report of the original P02 child."""
    issued, request, message = original_request(files, fixture)
    require(
        not canary or request["reference"] == CANARY_OPERATION,
        "transport-only report correlation requires the named canary operation",
    )
    turn_id, before_links = ready_parent(fixture, role, before_parent, before)
    owner, child = parent["metadata"], after["metadata"]
    require(
        all(
            {key: value for key, value in current.items() if key != "status"}
            == {key: value for key, value in previous.items() if key != "status"}
            for current, previous in (
                (owner, before_parent["metadata"]),
                (child, before["metadata"]),
            )
        )
        and child["status"]["type"] == "idle"
        and no_abort(after["items"])
        and owner["status"]["type"] == "active",
        "P04 ancestry changed or a participant did not reach its expected state",
    )
    previous = before["turns"]
    require(
        after["turns"][:-1] == previous and len(after["turns"]) == 2,
        "P02 history changed or P04 did not add exactly one child turn",
    )
    links = role_links(parent, child["id"], role)
    require(
        links[:2] == before_links
        and [row["kind"] for row in links[2:]] == ["interacted", "completed"]
        and all(
            row["agentPath"] == role and row["agentThreadId"] == child["id"]
            for row in links[2:]
        ),
        "one new P04 interaction and terminal result are required for the original P02 child",
    )
    parent_turn = parent["turns"][-1]
    interaction = links[2]
    call = interaction["id"]
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,160}", call), "unsafe native call ID")
    require(
        parent["turns"][:-1] == before_parent["turns"][:-1]
        and parent_turn["id"] == turn_id
        and parent_turn["status"] == "inProgress"
        and parent_turn["error"] is None
        and no_abort(parent_turn["items"])
        and sum(item == interaction for item in parent_turn["items"]) == 1
        and not any(
            item.get("id") == call for item in before_parent["turns"][-1]["items"]
        ),
        "P04 interaction is not new in the same standing Coordinator turn",
    )
    hooks = journal / "hooks"
    names = [f"{call}.{event}.json" for event in EVENTS]
    require(
        hook_inventory(journal) == {"attempt.json", *names},
        "native attempt journal contains missing or additional evidence",
    )
    packets = [read(hooks / name) for name in names]
    require(
        json.loads(read(hooks / "attempt.json")) == {"pre_sha256": digest(packets[0])},
        "native pre-attempt fence does not bind its original packet",
    )
    pre, post = (
        hook_packet(raw, fixture, event)
        for raw, event in zip(packets, EVENTS, strict=True)
    )
    for packet in (pre, post):
        check_input(packet, role, message)
        require(packet["tool_use_id"] == call, "foreign native hook call ID")
        check_parent_packet(packet, parent, turn_id)
    require(
        pre["tool_input"] == post["tool_input"] and post.get("tool_response") == "",
        "native request or completion is not attributable to the original parent call",
    )
    turn = after["turns"][-1]
    require(
        finished(turn) and links[3]["id"] == f"subagent-completed-{turn['id']}",
        "native P04 child completion differs",
    )
    echoes = [
        item["content"] for item in turn["items"] if item.get("type") == "userMessage"
    ]
    require(len(echoes) <= 1, "ambiguous native input echo")
    if echoes:
        (content,) = echoes
        require(
            len(content) == 1
            and content[0].get("type") == "text"
            and content[0].get("text") == message
            and content[0].get("text_elements", []) == [],
            "available native echo contradicts the accepted request",
        )
    for item in turn["items"]:
        if item.get("type") == "collabAgentToolCall":
            require(
                item.get("tool") == "wait" and item.get("receiverThreadIds") == [],
                "unexpected nested native dispatch",
            )
        require(item.get("type") != "subAgentActivity", "unexpected native descendant")
    (final,) = [
        item
        for item in turn["items"]
        if item.get("type") == "agentMessage" and item.get("phase") == "final_answer"
    ]
    require(
        turn["items"][-1] == final, "child turn does not close with the original report"
    )
    raw = final["text"].encode("utf-8")
    report = json.loads(raw)
    native = report.get("native")
    require(
        report.get("schema") == "aquarium.evaluator-assessment/v3"
        and report.get("assignment") == issued
        and isinstance(native, dict)
        and native.get("route") == "native"
        and native.get("public_handle") == role,
        "native original report has a foreign assignment, plan or author",
    )
    target = report.get("target", {})
    runtime = native.get("runtime_session")
    require(
        isinstance(target, dict)
        and ("plan" not in target or target["plan"] == issued["target"]["plan"])
        and (runtime is None or runtime == child["id"]),
        "native original report claims a foreign plan or runtime session",
    )
    missing = [
        field
        for field, absent in (
            ("target.plan", "plan" not in target),
            ("native.runtime_session", runtime is None),
        )
        if absent
    ]
    require(
        canary or not missing,
        "native original report lacks its plan or runtime session",
    )
    sender = {
        "operation": request["reference"],
        "call_id": call,
        "parent": owner["id"],
        "child": child["id"],
        "turn": turn["id"],
        "hook_sha256": list(map(digest, packets)),
        "report_sha256": digest(raw),
    }
    if missing:
        sender["missing_report_fields"] = missing
    return raw, sender


def complete_report(shared, raw, issued):
    # Use the installed candidate implementations also called by the existing sealer.
    require(
        shared.is_absolute() and shared.resolve(strict=True) == shared,
        "installed candidate shared directory must be physical",
    )
    sys.path.insert(0, str(shared))
    from adaptive_execution import ordinary
    from adaptive_roles import _complete_assessment

    assignment = ordinary(issued)
    report = json.loads(raw)
    return report.get("assignment") == assignment and _complete_assessment(
        report, assignment
    )


def operator_command(args, *, canary=False):
    fixture, proof, journal, role = args.fixture, args.proof, args.journal, args.role
    job_paths(fixture, proof, journal, role)
    scope = [str(fixture), role]
    if args.command in ("observe-before", "observe-after"):
        before = args.command == "observe-before"
        producer = journal / "producer"
        private_directory(producer)
        raw = read(producer / ("before.json" if before else "after.json"))
        owner = owner_read(raw)
        parent, child = owner["parent"], owner["child"]
        if before:
            require(
                not hook_inventory(journal),
                "P04 was already attempted or native effects are uncertain",
            )
            originals = {name: read(proof / name) for name in ORIGINALS}
            original_request(originals, fixture)
            ready_parent(fixture, role, parent, child)
            if (journal / "transport.json").exists():
                verify_p02_output(child)
            require(
                all(read(proof / name) == data for name, data in originals.items())
                and not hook_inventory(journal),
                "P04 originals or attempt changed before the operator pin",
            )
            seal_inputs(journal / "before", {**originals, OWNER_READ: raw}, scope)
        else:
            files, before_pin = read_before(journal, fixture, role)
            same_owner(owner_read(files[OWNER_READ]), owner)
            seal_inputs(journal / "after", {OWNER_READ: raw}, [*scope, before_pin])
        return 0

    receipt = {"schema": "aquarium.vm-p04-followup-observation/v1"}
    require(not (journal / "receipt.json").exists(), "P04 receipt already exists")
    try:
        files, before_pin = read_before(journal, fixture, role)
        before = owner_read(files[OWNER_READ])
        receipt["before_pin"] = before_pin
        after, after_pin = read_inputs(
            journal / "after", (OWNER_READ,), [*scope, before_pin]
        )
        receipt["after_pin"] = after_pin
        require(
            all(read(proof / name) == files[name] for name in ORIGINALS),
            "fixture originals changed since the operator pin",
        )
        owner = owner_read(after[OWNER_READ])
        same_owner(before, owner)
        raw, sender = correlate(
            fixture,
            journal,
            role,
            files,
            before["parent"],
            before["child"],
            owner["parent"],
            owner["child"],
            canary=canary,
        )
    except (
        KeyError,
        IndexError,
        OSError,
        TypeError,
        ValueError,
        AttributeError,
    ) as error:
        save(
            journal / "receipt.json",
            encoded(
                {
                    **receipt,
                    "correlation": "held",
                    "completeness": "unobserved",
                    "reason": str(error)
                    if type(error) is ValueError
                    else type(error).__name__,
                }
            ),
        )
        return 2

    save(journal / "report.json", raw)
    try:
        passed = not sender.get("missing_report_fields") and complete_report(
            args.shared, raw, json.loads(files["issued.json"])
        )
    except (ImportError, KeyError, OSError, RuntimeError, TypeError, ValueError):
        passed = False
    save(
        journal / "receipt.json",
        encoded(
            {
                **receipt,
                **sender,
                "correlation": "pass",
                "completeness": "pass" if passed else "held",
            }
        ),
    )
    return 0 if passed else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("capture", "flags", "observe-before", "observe-after", "correlate"):
        command = commands.add_parser(name)
        command.add_argument("fixture", type=Path)
        command.add_argument("proof", type=Path)
        command.add_argument("journal", type=Path)
        command.add_argument("role")
        if name == "capture":
            command.add_argument("--event", required=True, choices=EVENTS)
            command.add_argument("--owned", action="store_true")
        if name == "correlate":
            command.add_argument("--shared", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "flags":
        print(
            json.dumps(
                hook_overrides(
                    sys.executable, args.fixture, args.proof, args.journal, args.role
                )
            )
        )
        return 0
    try:
        if args.command != "capture":
            return operator_command(args)
        if capture(
            sys.stdin.buffer.read(LIMIT + 1),
            args.fixture,
            args.proof,
            args.journal,
            args.role,
            args.event,
            owned=args.owned,
        ):
            return 0
    except (
        KeyError,
        IndexError,
        OSError,
        RuntimeError,
        TypeError,
        ValueError,
        AttributeError,
    ):
        pass
    if args.command == "capture" and args.event == "PostToolUse":
        # Dispatch has already occurred. Never ask the Coordinator to retry.
        return 0
    print(
        "P04 evidence held. Stop without resending; the operator must reconcile.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
