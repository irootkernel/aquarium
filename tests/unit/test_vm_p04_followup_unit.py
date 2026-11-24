"""Local tests for the opt-in P04 hook receipts and public native join."""

import importlib.util
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
import tomllib

SCRIPT = Path(__file__).resolve().parents[1] / "vm/p04_followup.py"
SPEC = importlib.util.spec_from_file_location("p04_followup", SCRIPT)
p04 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p04)
ROLE = "/root/epic_001_continuous_ee"
CALL = "call-followup"
CONNECTION = "3153db98-68a8-4236-8b63-3313922bdc0d"


@pytest.fixture
def operation(tmp_path, request):
    fixture = tmp_path / "fixture"
    proof = fixture / "proof"
    journal = tmp_path / "private"
    proof.mkdir(parents=True)
    journal.mkdir(mode=0o700)
    (journal / "hooks").mkdir(mode=0o700)
    plan = b"# Exact plan\n"
    issued = {
        "schema": "aquarium.assignment/v3",
        "role": "evaluator",
        "authority": {"effects": [], "allowed": [], "excluded": []},
        "work": {
            "assignment_scope": "epic-plan",
            "repository": str(fixture),
            "epic": "EPIC-001",
            "workflow_owner": "aquarium:epic-handler",
            "display_role": "Epic Evaluator",
        },
        "purpose": "Assess the plan",
        "instructions": "Observe one criterion",
        "checkpoint": "epic-plan",
        "evidence": [],
        "gaps": [],
        "deliverables": ["report"],
        "success_criteria": ["criterion"],
        "procedure": None,
        "target": {"plan": p04.digest(plan)},
        "native": {"operation": getattr(request, "param", "EE.EPIC-001.continuous")},
    }
    assignment = json.dumps(issued).encode()
    message = b"Review this exact issued assignment\n" + assignment + b"\n"
    request = {
        "reference": issued["native"]["operation"],
        "issued_sha256": p04.digest(assignment),
        "dispatch_sha256": p04.digest(message),
    }
    files = {
        "plan.md": plan,
        "issued.json": assignment,
        "dispatch.txt": message,
        "request.json": json.dumps(request).encode(),
    }
    for name, content in files.items():
        (proof / name).write_bytes(content)
    pre = {
        "session_id": "owner-session",
        "turn_id": "parent-turn",
        "cwd": str(fixture),
        "hook_event_name": "PreToolUse",
        "tool_name": p04.TOOL,
        "tool_use_id": CALL,
        "tool_input": {"target": ROLE.rsplit("/", 1)[-1], "message": message.decode()},
    }
    post = {**pre, "hook_event_name": "PostToolUse", "tool_response": ""}
    links = [
        {
            "type": "subAgentActivity",
            "agentPath": ROLE,
            "agentThreadId": "child",
            "kind": kind,
            "id": identity,
        }
        for kind, identity in (
            ("started", "spawn"),
            ("completed", "subagent-completed-initial"),
            ("interacted", CALL),
            ("completed", "subagent-completed-report"),
        )
    ]
    base = {
        "cwd": str(fixture),
        "cliVersion": p04.CODEX_VERSION,
        "sessionId": "owner-session",
    }
    initial = {"id": "initial", "status": "completed", "error": None, "items": []}
    report = {
        "schema": "aquarium.evaluator-assessment/v3",
        "assignment": issued,
        "target": issued["target"],
        "native": {
            "route": "native",
            "runtime_session": "child",
            "public_handle": ROLE,
        },
    }
    final = {
        "type": "agentMessage",
        "phase": "final_answer",
        "text": json.dumps(report, indent=2) + "\n",
    }
    parent = {
        "metadata": {**base, "id": "owner", "status": {"type": "active"}},
        "items": links,
        "turns": [
            {
                "id": pre["turn_id"],
                "status": "inProgress",
                "error": None,
                "items": links,
            }
        ],
    }
    before = {
        "metadata": {
            **base,
            "id": "child",
            "parentThreadId": "owner",
            "status": {"type": "idle"},
        },
        "items": [],
        "turns": [initial],
    }
    after = {
        **before,
        "turns": [
            initial,
            {"id": "report", "status": "completed", "error": None, "items": [final]},
        ],
    }
    before_parent = {
        **parent,
        "items": links[:2],
        "turns": [{**parent["turns"][0], "items": links[:2]}],
    }
    return (
        fixture,
        proof,
        journal,
        files,
        before_parent,
        before,
        parent,
        after,
        pre,
        post,
        final,
    )


def owner_read(parent, child):
    def event(method, thread, turn):
        return {"method": method, "params": {"threadId": thread, "turn": turn}}

    active = {**parent["turns"][-1], "items": []}
    events = [event("turn/started", parent["metadata"]["id"], active)]
    for turn in child["turns"]:
        thread = child["metadata"]["id"]
        events.append(
            event("turn/started", thread, {**turn, "status": "inProgress", "items": []})
        )
        events.append(event("turn/completed", thread, turn))
    return {
        "connection_id": CONNECTION,
        "parent": parent,
        "child": child,
        "notifications": events,
    }


def seal_before(journal, fixture, files, parent, child):
    p04.seal_inputs(
        journal / "before",
        {**files, p04.OWNER_READ: p04.encoded(owner_read(parent, child))},
        [str(fixture), ROLE],
    )


def capture_pair(fixture, proof, journal, pre, post):
    for packet in (pre, post):
        event = packet["hook_event_name"]
        raw = json.dumps(packet, indent=2).encode() + b"\n"
        assert p04.capture(raw, fixture, proof, journal, ROLE, event)
        stored = journal / "hooks" / f"{CALL}.{event}.json"
        assert stored.read_bytes() == raw
        assert stored.stat().st_mode & 0o777 == 0o600


def test_retains_exact_hooks_and_child_result_without_echo(operation):
    (
        fixture,
        proof,
        journal,
        files,
        before_parent,
        before,
        parent,
        after,
        pre,
        post,
        final,
    ) = operation
    seal_before(journal, fixture, files, before_parent, before)
    capture_pair(fixture, proof, journal, pre, post)
    result, receipt = p04.correlate(
        fixture, journal, ROLE, files, before_parent, before, parent, after
    )
    assert result == final["text"].encode()
    assert receipt["call_id"] == CALL
    assert receipt["report_sha256"] == p04.digest(result)
    with pytest.raises(ValueError, match="named canary operation"):
        p04.correlate(
            fixture,
            journal,
            ROLE,
            files,
            before_parent,
            before,
            parent,
            after,
            canary=True,
        )


@pytest.mark.parametrize("operation", [p04.CANARY_OPERATION], indirect=True)
def test_canary_only_correlates_missing_self_report_fields_without_filling_them(
    operation,
):
    (
        fixture,
        proof,
        journal,
        files,
        before_parent,
        before,
        parent,
        after,
        pre,
        post,
        final,
    ) = operation
    seal_before(journal, fixture, files, before_parent, before)
    capture_pair(fixture, proof, journal, pre, post)
    report = json.loads(final["text"])
    del report["target"]
    report["native"]["runtime_session"] = None
    original = p04.encoded(report)
    final["text"] = original.decode()
    inputs = (fixture, journal, ROLE, files, before_parent, before, parent, after)

    raw, sender = p04.correlate(*inputs, canary=True)
    assert raw == original
    assert sender["missing_report_fields"] == ["target.plan", "native.runtime_session"]
    with pytest.raises(ValueError, match="lacks its plan or runtime session"):
        p04.correlate(*inputs)

    for conflicting in (
        {**report, "target": {"plan": "foreign"}},
        {**report, "native": {**report["native"], "runtime_session": "foreign"}},
    ):
        final["text"] = p04.encoded(conflicting).decode()
        with pytest.raises(ValueError, match="foreign plan or runtime session"):
            p04.correlate(*inputs, canary=True)


@pytest.mark.parametrize(
    "problem", ["malformed", "opaque", "wrong_shape", "before_pin"]
)
def test_first_refusal_keeps_raw_bytes_and_consumes_native_attempt(operation, problem):
    fixture, proof, journal, files, before_parent, before, _, _, pre, _, _ = operation
    seal_before(journal, fixture, files, before_parent, before)
    bad = deepcopy(pre)
    if problem == "opaque":
        bad["tool_input"]["message"] = "opaque-envelope"
    elif problem == "wrong_shape":
        bad["tool_use_id"] = "../foreign"
    elif problem == "before_pin":
        (journal / "before" / "dispatch.txt").write_bytes(b"changed")
    raw = b"not JSON" if problem == "malformed" else p04.encoded(bad)
    assert not p04.capture(raw, fixture, proof, journal, ROLE, "PreToolUse")
    assert not p04.capture(
        p04.encoded(pre), fixture, proof, journal, ROLE, "PreToolUse"
    )
    hooks = journal / "hooks"
    assert json.loads((hooks / "attempt.json").read_bytes()) == {
        "pre_sha256": p04.digest(raw)
    }
    assert raw in [path.read_bytes() for path in hooks.glob("refused-*.json")]
    assert not (hooks / f"{CALL}.PreToolUse.json").exists()


@pytest.mark.parametrize(
    "problem", ["retry", "missing_ack", "different_ack", "foreign_call"]
)
def test_extra_attempt_or_bad_ack_holds_without_post_retry_feedback(
    operation, problem, monkeypatch, capsys
):
    (
        fixture,
        proof,
        journal,
        files,
        before_parent,
        before,
        parent,
        after,
        pre,
        post,
        _,
    ) = operation
    seal_before(journal, fixture, files, before_parent, before)
    if problem == "retry":
        capture_pair(fixture, proof, journal, pre, post)
        assert not p04.capture(
            p04.encoded(pre), fixture, proof, journal, ROLE, "PreToolUse"
        )
    else:
        assert p04.capture(
            p04.encoded(pre), fixture, proof, journal, ROLE, "PreToolUse"
        )
        if problem == "missing_ack":
            del post["tool_response"]
        elif problem == "different_ack":
            post["tool_response"] = "not empty"
        else:
            post["tool_use_id"] = "foreign"
        from io import BytesIO
        from types import SimpleNamespace

        monkeypatch.setattr(
            p04.sys, "stdin", SimpleNamespace(buffer=BytesIO(p04.encoded(post)))
        )
        monkeypatch.setattr(
            p04.sys,
            "argv",
            [
                "p04_followup.py",
                "capture",
                str(fixture),
                str(proof),
                str(journal),
                ROLE,
                "--event",
                "PostToolUse",
            ],
        )
        assert p04.main() == 0
        assert capsys.readouterr() == ("", "")
    assert len(list((journal / "hooks").glob("refused-*.json"))) == 1
    with pytest.raises(ValueError, match="attempt journal"):
        p04.correlate(
            fixture, journal, ROLE, files, before_parent, before, parent, after
        )


@pytest.mark.parametrize(
    "problem",
    [
        "initial_interrupted",
        "initial_aborted",
        "initial_active",
        "final_active",
        "foreign_parent_turn",
        "interaction_outside_turn",
        "earlier_interaction",
        "different_echo",
        "nested_dispatch",
    ],
)
def test_refuses_unproven_native_history(operation, problem):
    (
        fixture,
        proof,
        journal,
        files,
        before_parent,
        before,
        parent,
        after,
        pre,
        post,
        _,
    ) = operation
    seal_before(journal, fixture, files, before_parent, before)
    capture_pair(fixture, proof, journal, pre, post)
    before_parent, before, parent, after = deepcopy(
        (before_parent, before, parent, after)
    )
    if problem == "initial_interrupted":
        before["turns"][0]["status"] = "interrupted"
    elif problem == "initial_aborted":
        before["items"].append({"type": "turnAborted", "status": {"type": "error"}})
    elif problem == "initial_active":
        before["metadata"]["status"]["type"] = "active"
    elif problem == "final_active":
        after["metadata"]["status"]["type"] = "active"
    elif problem == "foreign_parent_turn":
        parent["turns"][-1]["id"] = "other-turn"
    elif problem == "interaction_outside_turn":
        parent["turns"][-1]["items"] = parent["items"][:2]
    elif problem == "earlier_interaction":
        before_parent["turns"][-1]["items"].append({"id": CALL})
    elif problem == "different_echo":
        after["turns"][-1]["items"].insert(0, {"type": "userMessage", "content": []})
    else:
        after["turns"][-1]["items"].insert(0, {"type": "subAgentActivity"})
    with pytest.raises(ValueError):
        p04.correlate(
            fixture, journal, ROLE, files, before_parent, before, parent, after
        )


@pytest.mark.parametrize("drift", [False, True])
def test_operator_cli_pins_reads_and_keeps_exclusive_hold_receipt(
    operation, monkeypatch, drift
):
    (
        fixture,
        proof,
        journal,
        files,
        before_parent,
        before,
        parent,
        after,
        pre,
        post,
        final,
    ) = operation
    producer = journal / "producer"
    producer.mkdir(mode=0o700)
    (producer / "before.json").write_bytes(
        p04.encoded(owner_read(before_parent, before))
    )
    (producer / "after.json").write_bytes(p04.encoded(owner_read(parent, after)))

    def cli(command, *flags):
        monkeypatch.setattr(
            p04.sys,
            "argv",
            [
                "p04_followup.py",
                command,
                str(fixture),
                str(proof),
                str(journal),
                ROLE,
                *flags,
            ],
        )
        return p04.main()

    assert cli("observe-before") == 0
    assert (journal / "before" / "issued.json").read_bytes() == files["issued.json"]
    capture_pair(fixture, proof, journal, pre, post)
    assert cli("observe-after") == 0
    if drift:
        (proof / "dispatch.txt").write_bytes(b"changed after pin")
    shared = SCRIPT.parents[2] / "plugins/aquarium/shared"
    monkeypatch.setattr(p04.sys, "path", list(p04.sys.path))
    assert cli("correlate", "--shared", str(shared)) == 2
    receipt = (journal / "receipt.json").read_bytes()
    parsed = json.loads(receipt)
    assert parsed["correlation"] == ("held" if drift else "pass")
    assert parsed["completeness"] == ("unobserved" if drift else "held")
    assert "settled" not in parsed
    if not drift:
        assert (journal / "report.json").read_bytes() == final["text"].encode()
    assert cli("correlate", "--shared", str(shared)) == 2
    assert (journal / "receipt.json").read_bytes() == receipt


@pytest.mark.parametrize(
    "fault", ["external", "hidden_abort", "no_live_turn", "no_connection"]
)
def test_never_seals_external_or_incomplete_owner_read(operation, monkeypatch, fault):
    fixture, proof, journal, _, parent, child, *_ = operation
    producer = journal / "producer"
    producer.mkdir(mode=0o700)
    actual = deepcopy(owner_read(parent, child))
    if fault == "external":
        actual["child"]["metadata"]["status"] = {"type": "notLoaded"}
    elif fault == "hidden_abort":
        actual["notifications"].insert(
            1,
            {
                "method": "turn/completed",
                "params": {
                    "threadId": "child",
                    "turn": {
                        "id": "prior-aborted",
                        "status": "interrupted",
                        "error": None,
                    },
                },
            },
        )
    elif fault == "no_live_turn":
        actual["notifications"] = actual["notifications"][1:]
    else:
        del actual["connection_id"]
    (producer / "before.json").write_bytes(p04.encoded(actual))
    monkeypatch.setattr(
        p04.sys,
        "argv",
        [
            "p04_followup.py",
            "observe-before",
            str(fixture),
            str(proof),
            str(journal),
            ROLE,
        ],
    )
    assert p04.main() == 2
    assert not (journal / "before").exists()


@pytest.mark.parametrize("fault", ["reconnected", "rewritten_prefix"])
def test_observe_after_requires_same_connection_and_notification_prefix(
    operation, monkeypatch, fault
):
    fixture, proof, journal, files, before_parent, before, parent, after, *_ = operation
    seal_before(journal, fixture, files, before_parent, before)
    producer = journal / "producer"
    producer.mkdir(mode=0o700)
    actual = owner_read(parent, after)
    if fault == "reconnected":
        actual["connection_id"] = "f7a99f04-a085-431a-a685-c9e3fe825780"
    else:
        actual["notifications"][0]["params"]["turn"]["items"] = [{"id": "rewritten"}]
    (producer / "after.json").write_bytes(p04.encoded(actual))
    monkeypatch.setattr(
        p04.sys,
        "argv",
        [
            "p04_followup.py",
            "observe-after",
            str(fixture),
            str(proof),
            str(journal),
            ROLE,
        ],
    )
    assert p04.main() == 2
    assert not (journal / "after").exists()


def test_config_uses_per_run_exact_native_hook_matcher(operation):
    fixture, proof, journal, *_ = operation
    flags = p04.hook_overrides("/usr/bin/python3", fixture, proof, journal, ROLE)
    assert flags[::2] == ["-c"] * (len(flags) // 2)
    config = tomllib.loads("\n".join(flags[1::2]))
    assert config["approval_policy"] == "never"
    assert config["sandbox_mode"] == "workspace-write"
    assert config["sandbox_workspace_write"] == {
        "writable_roots": [],
        "exclude_tmpdir_env_var": True,
        "exclude_slash_tmp": True,
    }
    assert config["features"]["code_mode"] is True
    assert config["features"]["code_mode_host"] == {
        "enabled": True,
        "disable_in_process_fallback": True,
    }
    assert config["features"]["multi_agent_v2"] == {
        "enabled": True,
        "non_code_mode_only": False,
    }
    assert "code_mode" not in config and "multi_agent_v2" not in config
    assert set(config["hooks"]) == set(p04.EVENTS)
    for groups in config["hooks"].values():
        (group,) = groups
        assert group["matcher"] == "^collaborationfollowup_task$"
        assert str(journal) in group["hooks"][0]["command"]


@pytest.fixture
def transport_flags(operation, monkeypatch):
    fixture, proof, journal, *_ = operation
    spec = importlib.util.spec_from_file_location(
        "p04_transport", SCRIPT.with_name("p04_transport.py")
    )
    transport = importlib.util.module_from_spec(spec)
    with monkeypatch.context() as scope:
        scope.setattr(p04.sys, "path", list(p04.sys.path))
        spec.loader.exec_module(transport)
    args = SimpleNamespace(
        mode="canary",
        fixture=fixture,
        proof=proof,
        journal=journal,
        disable_mcp=["remote-server", "local_mcp"],
        flags=journal / "flags.json",
    )
    return transport, args


def test_canary_mcp_cli_keys_are_unquoted(transport_flags):
    transport, args = transport_flags
    options = transport.base_flags(args)[1::2]
    assert [option for option in options if option.startswith("mcp_servers.")] == [
        "mcp_servers.local_mcp.enabled=false",
        "mcp_servers.remote-server.enabled=false",
    ]
    args.disable_mcp = ["nested.key"]
    with pytest.raises(ValueError, match="invalid MCP name"):
        transport.base_flags(args)


def test_native_hook_trust_preserves_literal_dotted_keys(transport_flags):
    transport, args = transport_flags
    base = transport.base_flags(args)
    pins = {
        "/job/probe.123/config.toml:preToolUse:0": "sha256:" + "a" * 64,
        "/job/probe.123/config.toml:postToolUse:1": "sha256:" + "b" * 64,
    }
    trust = transport.hook_trust_flags(pins)
    assert trust[0] == "-c" and len(trust) == 2
    assert tomllib.loads(trust[1])["hooks"]["state"] == {
        key: {"trusted_hash": value} for key, value in pins.items()
    }
    args.flags.write_text(json.dumps([*base, *trust]))
    assert transport.exact_flags(args) == (base, trust)

    legacy = [
        arg
        for key, value in pins.items()
        for arg in (
            "-c",
            f"hooks.state.{json.dumps(key)}.trusted_hash={json.dumps(value)}",
        )
    ]
    args.flags.write_text(json.dumps([*base, *legacy]))
    with pytest.raises(ValueError, match="one inline hook trust table"):
        transport.exact_flags(args)


def owned_feature_layers(owned):
    return [
        {
            "name": {"type": "sessionFlags"},
            "version": "session-version",
            "config": {"features": owned},
        },
        {"name": {"type": "user"}, "version": "user-version", "config": {}},
        {"name": {"type": "system"}, "version": "system-version", "config": {}},
    ]


@pytest.mark.parametrize("mode", ["canary", "p04"])
def test_preflight_uses_owned_session_layer_for_omitted_features(transport_flags, mode):
    transport, args = transport_flags
    args.mode = mode
    base = transport.base_flags(args)
    native_config = tomllib.loads("\n".join(base[1::2]))
    layers = owned_feature_layers(
        {
            name: native_config["features"].pop(name)
            for name in transport.OWNED_FEATURE_TABLES
        }
    )
    native_config["plugins"] = {"aquarium@root-kernel": {"enabled": True}}
    hooks = []
    for index, (event, groups) in enumerate(native_config["hooks"].items()):
        (group,) = groups
        (handler,) = group["hooks"]
        hooks.append(
            {
                "key": f"sessionFlags:hook.{index}",
                "currentHash": "sha256:" + str(index) * 64,
                "eventName": event[0].lower() + event[1:],
                "enabled": True,
                "trustStatus": "trusted",
                "source": "sessionFlags",
                "handlerType": "command",
                "command": handler["command"],
                "matcher": group["matcher"],
                "timeoutSec": handler["timeout"],
            }
        )

    def request(method, params):
        if method == "config/read":
            assert params == {"cwd": str(args.fixture), "includeLayers": True}
            return {"config": native_config, "layers": layers}
        assert method == "hooks/list"
        return {"data": [{"cwd": str(args.fixture), "errors": [], "hooks": hooks}]}

    trust = transport.hook_trust_flags(
        {row["key"]: row["currentHash"] for row in hooks}
    )
    assert transport.verify_preflight(
        SimpleNamespace(request=request), args, base, trust
    ) == {
        "model_provider": None,
        "model": None,
        "model_reasoning_effort": None,
    }


@pytest.mark.parametrize(
    "fault",
    [
        "wrong-effective",
        "disabled-host",
        "higher-layer",
        "disabled-session",
        "wrong-flag",
    ],
)
def test_owned_feature_layer_cannot_mask_contradiction_or_foreign_source(
    transport_flags, fault
):
    transport, args = transport_flags
    owned = tomllib.loads("\n".join(transport.base_flags(args)[1::2]))["features"]
    effective = {"config": {}, "layers": owned_feature_layers(deepcopy(owned))}
    if fault == "wrong-effective":
        effective["config"]["features"] = {
            "multi_agent_v2": {"tool_namespace": "foreign"}
        }
    elif fault == "disabled-host":
        effective["config"]["features"] = {"code_mode_host": False}
    elif fault == "higher-layer":
        effective["layers"][0], effective["layers"][1] = (
            effective["layers"][1],
            effective["layers"][0],
        )
    elif fault == "disabled-session":
        effective["layers"][0]["disabledReason"] = "disabled"
    else:
        effective["layers"][0]["config"]["features"]["multi_agent_v2"][
            "non_code_mode_only"
        ] = True
    with pytest.raises(ValueError, match="P04"):
        transport.verify_owned_feature_config(effective, owned)


@pytest.mark.parametrize(
    ("method", "field", "setting"),
    [
        ("configWarning", "summary", "multi_agent_v2"),
        ("warning", "message", "features.code_mode_host.disable_in_process_fallback"),
    ],
)
def test_owned_setting_warning_stops_preflight(transport_flags, method, field, setting):
    transport, _ = transport_flags
    with pytest.raises(transport.Held, match="ignored an owned P04 feature"):
        transport.reject_ignored_feature_warning(
            {
                "method": method,
                "params": {field: f"session-flags: `{setting}` is ignored."},
            }
        )
    transport.reject_ignored_feature_warning(
        {
            "method": "warning",
            "params": {"message": "Under-development features enabled: code_mode."},
        }
    )


def test_prompt_checks_callable_and_empty_ack_in_the_one_send_block(transport_flags):
    transport, args = transport_flags
    args.cutoff = "2030-01-01T00:00:00Z"
    prompt = transport.prompt(args)
    check = 'if (typeof tools.collaboration__followup_task !== "function")'
    send = "await tools.collaboration__followup_task("
    assert prompt.index(check) < prompt.index(send)
    assert prompt.count(send) == 1
    assert prompt.index(send) < prompt.index('if (result !== "")')
    assert "result === undefined || result === null" in prompt
    assert "resolved with the expected empty string" in prompt
    assert 'collaboration.wait_agent with {"timeout_ms": 120000}' in prompt
    assert "Do not run a separate probe or send." in prompt
    assert json.dumps(p04.P02_STARTUP) in prompt


BROKER_CALL = "exec-1224ab9d-ce44-48d7-9692-5b9658e7b944"
READINESS_CALL = "exec-bee199df-6229-4a09-821f-d38a28d4fc07"


@pytest.fixture
def owned_startup(operation):
    fixture, proof, journal, _, parent, child, *_ = operation
    p04.save(journal / "transport.json", b"{}")
    p04.save(
        journal / "root-turn.json",
        p04.encoded(
            {"root": "owner", "session": "owner-session", "turn": "parent-turn"}
        ),
    )
    producer = journal / "producer"
    producer.mkdir(mode=0o700)
    child["items"].append(
        {"type": "agentMessage", "phase": "final_answer", "text": p04.P02_READINESS}
    )
    args = SimpleNamespace(
        fixture=fixture,
        proof=proof,
        journal=journal,
        role=ROLE,
        command="observe-before",
    )

    def snapshot():
        p04.save(producer / "before.json", p04.encoded(owner_read(parent, child)))
        return p04.operator_command(args)

    return args, snapshot


def native_capture(args, packet):
    return p04.capture(
        p04.encoded(packet),
        args.fixture,
        args.proof,
        args.journal,
        ROLE,
        packet["hook_event_name"],
        owned=True,
    )


def test_owned_before_pins_output_only_p02_and_one_typed_send(operation, owned_startup):
    fixture, proof, journal, _, before_parent, before, parent, after, pre, post, _ = (
        operation
    )
    args, snapshot = owned_startup
    assert snapshot() == 0
    files, pin = p04.read_before(journal, fixture, ROLE)
    p04.save(journal / "send-release.txt", (pin + "\n").encode())
    pre["tool_use_id"] = post["tool_use_id"] = parent["items"][2]["id"] = BROKER_CALL
    for packet in (pre, post):
        assert native_capture(args, packet)
    _, receipt = p04.correlate(
        fixture, journal, ROLE, files, before_parent, before, parent, after
    )
    assert receipt["call_id"] == BROKER_CALL
    assert not native_capture(args, pre)
    with pytest.raises(ValueError, match="additional evidence"):
        p04.correlate(
            fixture, journal, ROLE, files, before_parent, before, parent, after
        )


@pytest.mark.parametrize(
    "fault", ["readiness-message", "child-followup", "root-alternate"]
)
def test_refused_call_preserves_original_without_booking_p04(
    operation, owned_startup, fault
):
    _, _, journal, _, _, _, _, _, pre, *_ = operation
    args, snapshot = owned_startup
    packet = {**pre, "tool_use_id": READINESS_CALL}
    if fault != "child-followup":
        packet.update(
            tool_name="collaborationsend_message",
            tool_input={"target": "/root", "message": p04.P02_READINESS},
        )
    if fault != "root-alternate":
        packet["agent_id"] = "child"
        packet["agent_type"] = "default"
    if fault == "readiness-message":
        packet["turn_id"] = "initial"
    raw = p04.encoded(packet)
    assert not native_capture(args, packet)
    (refused,) = (journal / "hooks").iterdir()
    assert refused.name.startswith("refused-PreToolUse-")
    assert refused.read_bytes() == raw
    with pytest.raises(ValueError, match="already attempted or native effects"):
        snapshot()
    assert not (journal / "before").exists()


@pytest.mark.parametrize("fault", ["early", "wrong-payload"])
def test_original_typed_call_books_even_if_too_early_or_wrong(
    operation, owned_startup, fault
):
    fixture, _, journal, _, _, _, _, _, pre, *_ = operation
    args, snapshot = owned_startup
    pre["tool_use_id"] = BROKER_CALL
    packet = pre
    if fault == "wrong-payload":
        assert snapshot() == 0
        _, pin = p04.read_before(journal, fixture, ROLE)
        p04.save(journal / "send-release.txt", (pin + "\n").encode())
        packet = {**pre, "tool_input": {**pre["tool_input"], "message": "different"}}
    assert not native_capture(args, packet)
    reservation = (journal / "hooks/attempt.json").read_bytes()
    assert json.loads(reservation) == {"pre_sha256": p04.digest(p04.encoded(packet))}
    assert not native_capture(args, pre)
    assert (journal / "hooks/attempt.json").read_bytes() == reservation
    assert not list((journal / "hooks").glob("exec-*"))


@pytest.mark.parametrize("fault", ["tool", "wrong-readiness", "old-version"])
def test_owned_before_requires_clean_current_p02_output(
    operation, owned_startup, fault
):
    _, _, journal, _, parent, child, *_ = operation
    _, snapshot = owned_startup
    if fault == "tool":
        child["turns"][0]["items"].append({"type": "commandExecution"})
    elif fault == "wrong-readiness":
        child["items"][0]["text"] = "Ready."
    else:
        parent["metadata"]["cliVersion"] = child["metadata"]["cliVersion"] = "0.169.0"
    with pytest.raises(ValueError):
        snapshot()
    assert not (journal / "before").exists()


@pytest.mark.parametrize("exact", [True, False])
def test_owned_spawn_requires_the_exact_output_only_instruction(
    operation, owned_startup, exact
):
    _, _, journal, _, _, _, _, _, pre, *_ = operation
    args, _ = owned_startup
    packet = {
        **pre,
        "tool_name": p04.SPAWN,
        "tool_input": {
            "task_name": ROLE.rsplit("/", 1)[-1],
            "fork_turns": "none",
            "message": p04.P02_STARTUP if exact else p04.P02_READINESS,
        },
    }
    raw = p04.encoded(packet)
    assert native_capture(args, packet) == exact
    assert (journal / "spawn-attempt.json").read_bytes() == raw
    assert not native_capture(
        args,
        {**packet, "tool_input": {**packet["tool_input"], "message": p04.P02_STARTUP}},
    )
    assert (journal / "spawn-attempt.json").read_bytes() == raw
    assert not (journal / "hooks/attempt.json").exists()
