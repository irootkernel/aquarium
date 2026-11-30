"""Transport fences and canonical replay identities for Podway v3."""

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import NativeClient
from adaptive_bundles import BundleError
from adaptive_native_runtime import (
    ARCHIVE_RESULT,
    DISPOSITION_RESULT,
    LOOKUP_RESULT,
    NativeRuntimeClient,
    bounded_text,
    definitive_refusal,
    disposition_request,
    request_from_pending,
    scoped_request,
    start_request,
    strict_json,
)

WORKSPACE = "00000000-0000-4000-8000-000000000001"
SESSION = "00000000-0000-4000-8000-000000000002"
DIGEST = "sha256:" + "1" * 64
CURSOR = {
    "session": SESSION,
    "session_revision": 0,
    "goal_revision": None,
    "selected_group": None,
    "attempt": None,
}


def stdin_fixture(tmp_path, *, refuse=False):
    capture = tmp_path / "original-stdin"
    script = tmp_path / "fake-podway"
    script.write_text(f"""#!{sys.executable}
import json, sys
from pathlib import Path
Path({str(capture)!r}).write_bytes(sys.stdin.buffer.read())
assert sys.argv[-3:] == ["record", "--stdin", "--with-observation"]
if {refuse!r}:
    print(json.dumps({{"schema": "podway.error/v2", "code": "REQUEST_INVALID",
                      "details": {{"reason": "fixture refusal"}}}}))
    sys.exit(2)
print(json.dumps({{"schema": "podway.output/v4", "command": "item.record_many",
                  "result": {{"schema": "podway.mutation-observation-result/v2"}}}}))
""")
    script.chmod(0o700)
    client = NativeRuntimeClient(NativeClient(tmp_path, str(script), generation=3))
    request = scoped_request("item.record_many", WORKSPACE, "fixture", CURSOR, {})
    request = replace(request, stdin='{"literal":"한글"}\n'.encode())
    return client, request, capture


def test_stdin_worker_forwards_exact_bytes(tmp_path):
    client, request, capture = stdin_fixture(tmp_path)
    assert client._stdin(request)["command"] == "item.record_many"
    assert capture.read_bytes() == request.stdin


def test_stdin_worker_preserves_exit_two_native_error(tmp_path):
    client, request, capture = stdin_fixture(tmp_path, refuse=True)
    with pytest.raises(BundleError) as error:
        client._stdin(request)
    assert capture.read_bytes() == request.stdin
    assert error.value.code == "REQUEST_INVALID" and definitive_refusal(error.value)
    assert error.value.details == {
        "native_exit_status": 2,
        "native_details": {"reason": "fixture refusal"},
    }


def test_outer_stdin_timeout_is_uncertain(tmp_path, monkeypatch):
    client, request, _ = stdin_fixture(tmp_path)

    def timeout(argv, **kwargs):
        assert kwargs["input"] == request.stdin
        assert kwargs["timeout"] == client.client.timeout + 5
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    monkeypatch.setattr("adaptive_native_runtime.subprocess.run", timeout)
    with pytest.raises(BundleError) as error:
        client._stdin(request)
    assert error.value.code == "outcome-unknown"
    assert not definitive_refusal(error.value)


@pytest.mark.parametrize(
    "code,status,refused",
    [
        ("SESSION_REVISION_CONFLICT", 4, True),
        ("ITEM_REVISION_CONFLICT", 4, True),
        ("REQUEST_INVALID", 2, True),
        ("OPTION_GUARD_UNSATISFIED", 1, True),
        ("REQUEST_INVALID", 4, False),
        ("MUTATION_OUTCOME_UNKNOWN", 4, False),
    ],
)
def test_released_error_catalog_distinguishes_refusal_from_uncertainty(
    code, status, refused
):
    assert (
        definitive_refusal(BundleError(code, code, {"native_exit_status": status}))
        is refused
    )


def test_start_and_scoped_identity_are_exact_and_disjoint():
    request = start_request(
        "session.start",
        WORKSPACE,
        "start",
        None,
        "definitions/base.yaml",
        DIGEST,
        {"title": "Start", "existing": "absent"},
    )
    assert request.scope == "workspace"
    assert json.loads(request.identity) == {
        "command": "session.start",
        "workspace_id": WORKSPACE,
        "protocol_major": 1,
        "payload": {
            "source": {"procedure": "definitions/base.yaml"},
            "task_title": "Start",
        },
        "preconditions": {
            "procedure_digest": DIGEST,
            "expected_procedure_digest": DIGEST,
        },
        "return_observation": True,
    }
    scoped = scoped_request(
        "group.replan",
        WORKSPACE,
        "replan",
        CURSOR,
        {"schema": "replan"},
        native_body={"option": "replan"},
    )
    assert scoped.scope == "session"
    assert json.loads(scoped.identity)["fences"] == CURSOR
    assert json.loads(scoped.stdin)["context"]["cursor"] == {
        key: value for key, value in CURSOR.items() if key != "session"
    }
    assert request_from_pending(scoped.pending()) == scoped


def test_preserve_start_uses_paired_fences_and_never_wraps():
    original = CURSOR | {"session_revision": 8}
    request = start_request(
        "session.start_replace",
        WORKSPACE,
        "preserve",
        original,
        "base.yaml",
        DIGEST,
        {"title": "Next", "reason": "Preserve evidence"},
    )
    assert "--on-existing" in request.argv and "--with-observation" not in request.argv
    identity = json.loads(request.identity)
    assert identity["preconditions"]["session_id"] == SESSION
    assert identity["preconditions"]["session_revision"] == 8
    assert identity["payload"]["deletion"] == {
        "mode": "supersede",
        "reason": "Preserve evidence",
        "actor": None,
    }


@pytest.mark.parametrize(
    "text,valid", [("가" * 85 + "x", True), ("가" * 86, False), (" ", False)]
)
def test_key_is_bounded_in_utf8_bytes(text, valid):
    if valid:
        assert bounded_text(text, 256, byte_bound=True) == text
    else:
        with pytest.raises(BundleError):
            bounded_text(text, 256, byte_bound=True)


@pytest.mark.parametrize(
    "source", ['{"x":1,"x":2}', '{"x":1.0}', '{"x":18446744073709551616}']
)
def test_invalid_runtime_json_is_rejected(source):
    with pytest.raises(BundleError):
        strict_json(source)


def test_outcome_rejects_wrong_scope_or_digest():
    request = disposition_request(
        "session.terminal_disposition",
        WORKSPACE,
        "terminal",
        CURSOR,
        {"kind": "not_required", "reason": "No handoff"},
    )
    response = {
        "schema": "podway.output/v4",
        "command": request.command,
        "workspace": {"uuid": WORKSPACE},
        "result": {"schema": DISPOSITION_RESULT, "session_id": SESSION},
    }

    class ReadOnly:
        generation = 3

        def read(self, argv, command, schemas):
            assert command == "outcome.lookup" and schemas == {LOOKUP_RESULT}
            assert argv[-2:] == ["--if-workspace-uuid", WORKSPACE]
            return {
                "idempotency_key": request.key,
                "found": True,
                "outcome": {
                    "scope": self.scope,
                    "request_digest": self.digest,
                    "response": response,
                },
            }

    native = ReadOnly()
    native.scope, native.digest = "session", request.digest
    runtime = NativeRuntimeClient(native)
    assert runtime.outcome(request) == response
    native.scope = "workspace"
    with pytest.raises(BundleError, match="scope or digest"):
        runtime.outcome(request)
    native.scope = "session"
    native.digest = DIGEST
    with pytest.raises(BundleError, match="scope or digest"):
        runtime.outcome(request)


def test_archive_cannot_be_confused_with_a_running_observation():
    class ReadOnly:
        generation = 3

        def read(self, argv, command, schemas):
            assert command == "session.archive_show" and schemas == {ARCHIVE_RESULT}
            return {
                "archive": {"session_id": SESSION},
                "observation": {"schema": "podway.observation-result/v7"},
            }

    with pytest.raises(BundleError, match="v8 observation"):
        NativeRuntimeClient(ReadOnly()).archive_show(WORKSPACE, SESSION)


@pytest.mark.parametrize(
    "change",
    [
        None,
        "annotation-only",
        "canonical-field",
        "direct-field",
        "outcome-scope",
        "body-normalization",
        "catalog-scope",
        "lookup-schema",
        "output-allof",
        "output-extra-arm",
        "nested-constraints",
        "mutation-output",
        "mutation-fence",
        "mutation-result",
        "cursor-type",
        "referenced-cursor-type",
        "workspace-field-type",
        "outcome-field-type",
        "missing-rules",
        "store-digest",
    ],
)
def test_newer_manifest_contract_is_verified_before_native_dispatch(tmp_path, change):
    from adaptive_bundles import sha256
    from adaptive_definitions import canonical_json

    executable = tmp_path / "bin" / "podway"
    executable.parent.mkdir()
    executable.touch()
    root = tmp_path / "share" / "podway"
    fixture = Path(__file__).with_name("fixtures") / "podway_gen2_forward_contract.json"
    assets = json.loads(fixture.read_bytes())["assets"]
    rules = assets["spec/request-identity-v1.json"]
    if change == "canonical-field":
        rules["scoped"]["fields"].remove("return_observation")
    elif change == "direct-field":
        rules["direct"]["preconditions"]["session.start"].remove(
            "expected_procedure_digest"
        )
    elif change == "outcome-scope":
        rules["commands"]["session.start"]["outcome_scope"] = "workspace"
    elif change == "body-normalization":
        rules["commands"]["session.skip"]["defaults"]["reason"] = "skip"
    elif change == "catalog-scope":
        rows = assets["spec/command-catalog.yaml"]["commands"]
        group = next(row for row in rows if row["name"] == "group.activate")
        assert "idempotency_scope" not in group
        group["idempotency_scope"] = "workspace"
    elif change == "missing-rules":
        del assets["spec/request-identity-v1.json"]
    elif change == "lookup-schema":
        lookup = assets["schemas/outcome-lookup-result-v1.schema.json"]
        found = lookup["properties"]["outcome"]["oneOf"][1]
        found["properties"]["response"] = {"type": "string"}
    elif change in {"output-allof", "output-extra-arm"}:
        output = assets["schemas/output-v4.schema.json"]
        constraint = {
            "properties": {"workspace": {"properties": {"uuid": {"type": "integer"}}}}
        }
        if change == "output-allof":
            output["allOf"] = [constraint]
        else:
            output["$defs"]["unexpected"] = constraint
            output["oneOf"].append({"$ref": "#/$defs/unexpected"})
    elif change == "nested-constraints":
        cursor = assets["schemas/observation-result-v7.schema.json"]["$defs"]["cursor"]
        cursor["dependentRequired"] = {"session": ["unexpected"]}
    elif change == "mutation-output":
        mutation = assets["schemas/output-v4.schema.json"]["$defs"]["mutationOutput"]
        mutation["allOf"][1]["properties"]["command"]["enum"].remove("session.complete")
    elif change == "mutation-fence":
        branch = assets["schemas/output-v4.schema.json"]["$defs"][
            "successorCursorMutation"
        ]
        branch["required"].remove("workspace")
    elif change == "mutation-result":
        assets["schemas/successor-cursor-mutation-result-v1.schema.json"][
            "required"
        ].remove("cursor")
    elif change == "cursor-type":
        result = assets["schemas/successor-cursor-mutation-result-v1.schema.json"]
        assert "cursor" in result["required"]
        result["properties"]["cursor"] = {"type": "string"}
    elif change == "referenced-cursor-type":
        cursor = assets["schemas/observation-result-v7.schema.json"]["$defs"]["cursor"]
        assert "session_revision" in cursor["required"]
        cursor["properties"]["session_revision"] = {"type": "string"}
    elif change == "workspace-field-type":
        workspace = assets["schemas/v2-result-components-v4.schema.json"]["$defs"][
            "workspace"
        ]
        workspace["properties"]["uuid"] = {"type": "integer"}
    elif change == "outcome-field-type":
        lookup = assets["schemas/outcome-lookup-result-v1.schema.json"]
        found = lookup["properties"]["outcome"]["oneOf"][1]
        found["properties"]["request_digest"]["type"] = "integer"
    elif change == "annotation-only":
        cursor = assets["schemas/observation-result-v7.schema.json"]["$defs"]["cursor"]
        cursor["description"] = "Clarify the unchanged Gen2 cursor contract."
    rows = []
    for name, value in assets.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = canonical_json(value)
        path.write_bytes(raw)
        rows.append({"kind": "catalog", "path": name, "sha256": sha256(raw)})
    manifest = {
        "schema_version": "podway.contract-manifest/v2",
        "product": "podway",
        "product_version": "0.2.20",
        "assets": rows,
    }
    digest = sha256(canonical_json(manifest))
    path = root / "contracts/contract-manifest-v2.json"
    path.parent.mkdir()
    path.write_bytes(canonical_json({**manifest, "digest": digest}))

    class MutationReached(Exception):
        pass

    calls = []

    class Client:
        generation = 3
        repository = tmp_path

        def successor_identity(self):
            return {"version": "v0.2.20", "contract_manifest_digest": digest}

        def read(self, arguments, command, schemas, **kwargs):
            calls.append(command)
            if command != "workspace.show":
                raise MutationReached
            return {
                "workspace": {"uuid": WORKSPACE, "root": str(tmp_path)},
                "result": {
                    "initialized": True,
                    "schema_generation": 16,
                    "root_rebind_required": False,
                    "contract_manifest_digest": DIGEST
                    if change == "store-digest"
                    else digest,
                },
            }

    client = Client()
    client.executable = str(executable)
    checked = NativeRuntimeClient(client)
    request = scoped_request("session.complete", WORKSPACE, "fixture", CURSOR, {})
    if change in (None, "annotation-only"):
        with pytest.raises(MutationReached):
            checked.execute(request)
    else:
        with pytest.raises(BundleError) as refusal:
            checked.execute(request)
        assert refusal.value.code == "unsupported-runtime"
        if change in {
            "cursor-type",
            "referenced-cursor-type",
            "workspace-field-type",
            "outcome-field-type",
        }:
            assert "response field contract differs" in str(refusal.value.__cause__)
        assert calls == ["workspace.show"]
        assert not (tmp_path / ".podway/runtime").exists()


@pytest.mark.parametrize("version", ["v0.2.18", "v0.2.19-beta.1"])
def test_direct_execute_refuses_version_before_workspace_probe(tmp_path, version):
    from unittest.mock import Mock

    import adaptive_native_runtime as runtime

    executable = tmp_path / "podway"
    executable.touch()
    client = Mock(
        generation=3, repository=tmp_path, executable=str(executable), environment=None
    )
    client.successor_identity.return_value = {
        "version": version,
        "contract_manifest_digest": runtime.MANIFEST,
    }
    request = scoped_request("session.complete", WORKSPACE, "key", CURSOR, {})
    with pytest.raises(BundleError, match="0.2.19") as error:
        NativeRuntimeClient(client).execute(request)
    assert error.value.code == "unsupported-runtime"
    client.successor_identity.assert_called_once_with()
    client.read.assert_not_called()


def test_execute_pins_relative_path_for_identity_workspace_argv_and_stdin(
    tmp_path, monkeypatch
):
    from unittest.mock import Mock

    import adaptive_native_runtime as runtime

    root = tmp_path / "worktree"
    executable = root / "bin" / "podway"
    executable.parent.mkdir(parents=True)
    executable.touch(mode=0o755)
    decoy = tmp_path / "bin" / "podway"
    decoy.parent.mkdir()
    decoy.touch(mode=0o755)
    monkeypatch.chdir(tmp_path)
    seen = []
    client = Mock(
        generation=3,
        repository=root,
        executable="podway",
        timeout=30,
        environment={"PATH": "bin"},
    )

    def identity():
        seen.append(("identity", client.executable))
        return {"version": "v0.2.19", "contract_manifest_digest": runtime.MANIFEST}

    def read(args, command, schemas, **kwargs):
        seen.append((command, client.executable))
        if command == "workspace.show":
            return {
                "workspace": {"uuid": WORKSPACE, "root": str(root)},
                "result": {
                    "initialized": True,
                    "schema_generation": 16,
                    "root_rebind_required": False,
                    "contract_manifest_digest": runtime.MANIFEST,
                },
            }
        return {"transport": "argv"}

    def worker(argv, **kwargs):
        seen.append(("stdin", argv[7]))
        return subprocess.CompletedProcess(argv, 0, b'{"transport":"stdin"}', b"")

    import subprocess

    client.successor_identity.side_effect = identity
    client.read.side_effect = read
    monkeypatch.setattr(runtime.subprocess, "run", worker)
    monkeypatch.setattr(runtime, "mutation_result", lambda *_: None)
    checked = NativeRuntimeClient(client)
    direct = scoped_request("session.complete", WORKSPACE, "one", CURSOR, {})
    stdin = scoped_request(
        "item.record_many", WORKSPACE, "two", CURSOR, {"operations": []}, native_body=[]
    )
    assert checked.execute(direct) == {"transport": "argv"}
    assert checked.execute(stdin) == {"transport": "stdin"}
    assert seen == [
        (name, str(executable))
        for name in ("identity", "workspace.show", "session.complete", "stdin")
    ]
