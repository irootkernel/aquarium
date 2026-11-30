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
