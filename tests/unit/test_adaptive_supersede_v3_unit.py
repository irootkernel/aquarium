"""V3 atomic preservation verifies both sides by independent readback."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import NativeClient
from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_execution import (
    scoped_apply,
    scoped_build_request,
    scoped_pending_record,
    scoped_store_journal,
    scoped_store_lock,
)
from adaptive_native_runtime import MANIFEST, START_RESULT, WRAPPED
from adaptive_supersede import (
    execute_transition,
    prepare_transition,
    recover_transition,
    verify_scoped_start,
)

WORKSPACE = "00000000-0000-4000-8000-000000000001"
SESSION = "00000000-0000-4000-8000-000000000002"
PREDECESSOR = "00000000-0000-4000-8000-000000000003"
NEXT = "00000000-0000-4000-8000-000000000004"
BUNDLE = "a" * 64


def test_retired_direct_transition_interfaces_refuse_before_native(
    tmp_path, monkeypatch
):
    def forbidden(*args, **kwargs):
        pytest.fail("Legacy transition started a subprocess")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    client = NativeClient(tmp_path, "not-called")
    with pytest.raises(BundleError, match="scoped v3 transition plan"):
        prepare_transition(
            tmp_path,
            roots=["."],
            qualification={},
            client=client,
            title="old",
            reason="old",
            missing_topology="old",
            pending_operations=[],
            remaining_authority={},
            effects_reconciled=True,
            idempotency_key="old",
        )
    for action in (execute_transition, recover_transition):
        with pytest.raises(BundleError, match="scoped v3"):
            action(tmp_path, checkpoint={}, consent={}, qualification={}, client=client)
    assert list(tmp_path.iterdir()) == []


def start_value():
    return {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.start",
        "expected": {
            "workspace_uuid": WORKSPACE,
            "cursor": None,
            "bundle_id": BUNDLE,
            "operation": None,
        },
        "idempotency_key": "original-start",
        "input": {"title": "Normal checkout", "existing": "absent"},
    }


def use_checkout(repo):
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".gitignore").write_text("/.podway/procedures/.local/\n")


class NativeStore:
    generation = 3

    def __init__(self, repository, *, race=False):
        self.repository = repository
        self.executable = str(Path(__file__).resolve())
        self.race = race
        self.sequence = 9
        self.archives = {}
        self.current = None
        self.envelope = None

    def health(self):
        return self.current

    def successor_identity(self):
        return {"version": "v0.2.20", "contract_manifest_digest": MANIFEST}

    def observe(self, **_):
        if self.current is None:
            raise BundleError("SESSION_NOT_FOUND", "No current session")
        return self.current

    def stamp(self):
        return {
            "uuid": WORKSPACE,
            "root": str(self.repository),
            "latest_workspace_sequence": self.sequence,
        }

    def prepared(self, session):
        return {
            "workspace": WORKSPACE,
            "workspace_sequence": self.sequence,
            "lifecycle": "prepared",
            "decision_entry": None,
            "next_decision_entry": None,
            "base": {"digest": sha256(b"base")},
            "cursor": {
                "session": session,
                "session_revision": 0,
                "attempt": None,
                "goal_revision": None,
                "selected_group": None,
            },
        }

    def read(self, _, command, *__, **___):
        if command == "workspace.show":
            return {
                "workspace": self.stamp(),
                "result": {
                    "initialized": True,
                    "schema_generation": 18,
                    "workspace_kind": "git_worktree",
                    "root_rebind_required": False,
                    "contract_manifest_digest": MANIFEST,
                },
            }
        with (
            pytest.raises(BundleError, match="holds the Store lock"),
            scoped_store_lock(self.repository, WORKSPACE),
        ):
            pytest.fail("the native handoff must be covered by the shared Store lock")
        if command == "session.archive_list":
            return {
                "workspace": self.stamp(),
                "result": {
                    "count": len(self.archives),
                    "truncated": len(self.archives) > 256,
                    "sessions": [
                        {"session_id": identity}
                        for identity in list(self.archives)[:256]
                    ],
                },
            }
        if command == "session.status":
            return {"workspace": self.stamp(), "result": self.observe()}
        assert command == "session.start"
        assert self.current is None
        self.sequence += 1
        result = {
            "schema": START_RESULT,
            "operation": "session.start",
            "session_id": SESSION,
            "procedure_schema": "podway.procedure/v3",
            "procedure_digest": sha256(b"base"),
            "session_state": "prepared",
            "revision": 0,
            "dry_run": False,
            "goal_defined": False,
        }
        if self.race:
            self.sequence += 4
            self.archives[PREDECESSOR] = {"session_id": PREDECESSOR}
            result["existing_session"] = self.archives[PREDECESSOR]
        self.current = self.prepared(SESSION)
        self.envelope = {
            "schema": "podway.output/v4",
            "command": "session.start",
            "workspace": self.stamp(),
            "request_id": "native-start",
            "result": {
                "schema": WRAPPED,
                "workspace_sequence": self.sequence,
                "observation": self.current,
                "mutation_result": result,
            },
        }
        return self.envelope


def setup_apply(monkeypatch, repo, value, *, race=False):
    use_checkout(repo)
    client = NativeStore(repo, race=race)
    monkeypatch.setattr(
        "adaptive_native_runtime.checked_observation", lambda view, *_: view
    )
    monkeypatch.setattr("adaptive_execution.scoped_original_sources", lambda *_: None)
    pair = {
        "base_path": repo / "procedure.yaml",
        "base_key": ("fixture", "1", sha256(b"base")),
        "binding": {"base": {"id": "fixture", "digest": sha256(b"base")}},
    }
    monkeypatch.setattr("adaptive_execution.scoped_pair", lambda *_, **__: pair)
    monkeypatch.setattr("adaptive_execution.scoped_live_pair", lambda *args: args[6])
    packet = {
        "workspace": WORKSPACE,
        "bundle_id": BUNDLE,
        "pairs": {
            BUNDLE: {
                "base_key": ["fixture", "1", sha256(b"base")],
                "group_key": ["fixture-group", "1", sha256(b"group")],
            }
        },
        "authorizations": [
            {
                "command": "session.start",
                "expected": value["expected"],
                "input_digest": sha256(canonical_json(value["input"])),
                "source": "user",
                "reference": "scope",
                "consumed": False,
            }
        ],
    }
    retained = repo / ".podway" / "procedures" / ".local" / BUNDLE
    retained.mkdir(parents=True)
    monkeypatch.setattr(
        "adaptive_bundles.verified_bundle",
        lambda *_args, **_kwargs: {
            key: tuple(member) for key, member in packet["pairs"][BUNDLE].items()
        },
    )
    assignment = {
        "work": {},
        "authority": {"preparation": {"write_root": ".podway/procedures"}},
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_runtime_packet", lambda *_: (assignment, packet)
    )

    def apply(request=value, **options):
        return scoped_apply(
            repo, [".podway/procedures"], "epic-handler", {}, client, request, **options
        )

    return client, apply


def test_first_start_uses_the_same_store_lock_in_an_ordinary_checkout(
    tmp_path, monkeypatch
):
    # On macOS pytest's default fixture checkout is outside /tmp. This also
    # exercises the public path with a normal, non-private parent on any host.
    tmp_path.chmod(0o755)
    value = start_value()
    client, apply = setup_apply(monkeypatch, tmp_path, value)
    with (
        scoped_store_lock(tmp_path, WORKSPACE),
        pytest.raises(BundleError, match="holds the Store lock"),
    ):
        apply()
    assert client.current is None
    result = apply()
    assert result["status"] == "applied"
    assert client.sequence == 10 and client.archives == {}
    assert result["cursor"]["session"] == SESSION


@pytest.mark.parametrize("drift", [None, "count", "returned-ids"])
def test_first_start_checks_truncated_archive_count_and_ids(
    tmp_path, monkeypatch, drift
):
    client, apply = setup_apply(monkeypatch, tmp_path, start_value())
    client.archives = dict.fromkeys(str(UUID(int=i)) for i in range(1000, 1257))
    read = client.read

    def read_with_drift(args, command, *rest, **options):
        reply = read(args, command, *rest, **options)
        if command == "session.start":
            if drift == "count":
                client.archives[PREDECESSOR] = None
            elif drift == "returned-ids":
                del client.archives[next(iter(client.archives))]
                client.archives[PREDECESSOR] = None
        return reply

    monkeypatch.setattr(client, "read", read_with_drift)
    journal = scoped_store_journal(tmp_path, WORKSPACE)
    name = sha256(b"original-start").split(":")[1] + ".json"
    if drift is None:
        assert apply()["status"] == "applied"
        initial = scoped_pending_record(tmp_path, journal, name)["metadata"][
            "first_start"
        ]
        assert initial["archive_truncated"] is True
        assert initial["archive_count"] == 257 and len(initial["archive_ids"]) == 256
    else:
        with pytest.raises(BundleError, match="unexpected native publication") as error:
            apply()
        assert error.value.code == "stale-observation"
        state = scoped_pending_record(tmp_path, journal, name + ".state")
        assert state["status"] == "incident"
        before, after = (state["details"][key] for key in ("pre_start", "post_start"))
        assert before["archive_truncated"] is after["archive_truncated"] is True
        assert after["sequence"] == before["sequence"] + 1
        assert before["archive_count"] == 257
        assert after["archive_count"] == (258 if drift == "count" else 257)
        assert (before["archive_ids"] == after["archive_ids"]) == (drift == "count")


def test_native_auto_archive_quarantines_first_start_until_explicit_recovery(
    tmp_path, monkeypatch
):
    from adaptive_native_runtime import NativeRuntimeClient

    client, apply = setup_apply(monkeypatch, tmp_path, start_value(), race=True)
    with pytest.raises(BundleError, match="unexpected native publication") as error:
        apply()
    assert error.value.code == "stale-observation"
    journal = scoped_store_journal(tmp_path, WORKSPACE)
    name = sha256(b"original-start").split(":")[1] + ".json"
    state = scoped_pending_record(tmp_path, journal, name + ".state")
    assert state["status"] == "incident"
    assert state["details"]["pre_start"]["archive_ids"] == []
    assert state["details"]["post_start"]["archive_ids"] == [PREDECESSOR]
    assert state["details"]["prepared_session"] == SESSION

    begin = start_value()
    begin["command"] = "session.begin"
    begin["expected"]["cursor"] = client.current["cursor"]
    begin["input"] = {
        "goal": "Continue the fixture",
        "criteria": [{"id": "one", "statement": "Continue"}],
    }
    begin["idempotency_key"] = "fresh-begin"
    with pytest.raises(BundleError, match="explicit recovery"):
        apply(begin)
    with pytest.raises(BundleError, match="unexpected native publication"):
        apply()

    monkeypatch.setattr(NativeRuntimeClient, "outcome", lambda *_: client.envelope)
    monkeypatch.setattr(
        NativeRuntimeClient,
        "archive_show",
        lambda *args: {
            "observation": {"lifecycle": "cancelled"},
            "disposition": {
                "kind": "superseded",
                "successor_session_id": NEXT,
            },
        },
    )
    replacement = client.prepared(NEXT)
    consent = {
        "source": "user",
        "reference": "reviewed external replacement",
        "request_digest": state["details"]["request_digest"],
        "archived_session": SESSION,
        "successor_cursor": replacement["cursor"],
    }
    with pytest.raises(BundleError, match="must be explicitly archived and replaced"):
        apply(readback_only=True, consent=consent)
    client.current = replacement
    assert apply(readback_only=True, consent=consent)["status"] == "incident-recovered"
    assert scoped_pending_record(tmp_path, journal, name + ".resolved") is not None


def test_disposed_archive_requires_separate_consent_exact_predecessor_and_both_fences(
    tmp_path, monkeypatch
):
    client = SimpleNamespace(repository=tmp_path)
    cursor = {
        "session": "old",
        "session_revision": 9,
        "selected_group": None,
        "attempt": None,
    }
    observation = {
        "lifecycle": "completed",
        "cursor": cursor,
        "lifecycle_guidance": {"current_terminal_disposition": True},
    }
    expected = {"workspace_uuid": "workspace", "cursor": cursor, "operation": None}
    data = {"title": "successor", "existing": "archive-disposed"}
    grant = {
        "command": "session.start",
        "expected": expected,
        "input_digest": sha256(canonical_json(data)),
        "source": "user",
        "reference": "archive approval",
        "consumed": False,
    }
    request = {
        "command": "session.start",
        "expected": expected,
        "input": data,
        "idempotency_key": "start",
    }
    pair = {
        "base_path": tmp_path / "procedure.yaml",
        "base_key": ("fixture", "1", "base"),
        "binding": {"base": {"id": "fixture"}},
    }
    packet = {"authorizations": [grant]}
    consent = {
        key: grant[key] for key in ("reference", "expected", "input_digest", "source")
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_templates", lambda *_: {"session.start"}
    )
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: "settled")
    with pytest.raises(BundleError, match="Separate exact start consent"):
        scoped_build_request(client, observation, pair, None, {}, packet, request, None)
    stale = observation | {"cursor": cursor | {"session_revision": 10}}
    with pytest.raises(BundleError, match="current native cursor"):
        scoped_build_request(client, stale, pair, None, {}, packet, request, consent)
    native, _ = scoped_build_request(
        client, observation, pair, None, {}, packet, request, consent
    )
    assert native.argv[native.argv.index("--if-session-id") + 1] == "old"
    assert native.argv[native.argv.index("--if-session-revision") + 1] == "9"


def test_preserve_requires_a_prepared_successor_and_exact_archive():
    old_base, next_base = {"digest": "old"}, {"digest": "new"}
    original = {
        "cursor": {"session": "old", "session_revision": 7},
        "base": old_base,
        "lifecycle": "running",
        "reason": "Replace",
    }
    current = {
        "workspace": "fixture",
        "cursor": {
            "session": "new",
            "session_revision": 0,
            "attempt": None,
            "goal_revision": None,
            "selected_group": None,
        },
        "base": next_base,
        "lifecycle": "prepared",
    }
    result = {
        "session_id": "new",
        "procedure_schema": "podway.procedure/v3",
        "procedure_digest": "new",
        "default_group_digest": None,
        "session_state": "prepared",
        "revision": 0,
        "dry_run": False,
        "goal_defined": False,
        "existing_session": {
            "session_id": "old",
            "session_revision": 7,
            "lifecycle": "running",
            "action": "supersede_archive",
        },
    }

    class ReadOnly:
        successor = "new"

        def archive_show(self, workspace, session):
            assert (workspace, session) == ("fixture", "old")
            return {
                "observation": {
                    "base": old_base,
                    "cursor": {"session_revision": 8},
                    "lifecycle": "cancelled",
                },
                "disposition": {
                    "kind": "superseded",
                    "successor_session_id": self.successor,
                    "reason": "Replace",
                },
            }

    native = ReadOnly()
    verify_scoped_start(
        native, current, result, original, next_base, "session.start_replace"
    )
    native.successor = "other"
    with pytest.raises(BundleError, match="archive"):
        verify_scoped_start(
            native, current, result, original, next_base, "session.start_replace"
        )
    with pytest.raises(BundleError, match="Prepared successor"):
        verify_scoped_start(
            native,
            current | {"lifecycle": "running"},
            result,
            original,
            next_base,
            "session.start_replace",
        )


@pytest.mark.parametrize(
    "command,body",
    [
        ("session.retry", {"reason": "Retry"}),
        ("session.cancel", {"reason": "Cancel"}),
        ("session.complete", {}),
        ("group.return", {}),
    ],
)
def test_native_transitions_wait_for_owner_reconciliation(
    tmp_path, monkeypatch, command, body
):
    from adaptive_execution import scoped_owner_path, scoped_save_pending
    from adaptive_finalization import scoped_recover_owner
    from adaptive_native_runtime import NativeRuntimeClient, scoped_request

    client, apply = setup_apply(monkeypatch, tmp_path, start_value())
    live = client.prepared(SESSION)
    attempt = {
        "session": SESSION,
        "base_digest": sha256(b"base"),
        "scope": {"kind": "base"},
        "node": "closeout",
        "attempt": NEXT,
    }
    cursor = live["cursor"] | {
        "attempt": attempt,
        "session_revision": 2,
        "goal_revision": 1,
    }
    live.update(cursor=cursor, lifecycle="running")
    client.current = live
    approval = {"candidate": "approved", "actual": "original"}
    original = {
        "before": {"head": "preimage"},
        "kind": "stage",
        "approval": sha256(canonical_json(approval)),
        "cursor": cursor,
    }
    grant = {"id": "original-owner", "paths": ["record.md"], "preflight": original}
    path = scoped_owner_path(tmp_path, WORKSPACE, grant["id"])
    scoped_save_pending(tmp_path, path.parent, path.name, original)
    value = start_value() | {
        "command": command,
        "input": body,
        "idempotency_key": "transition",
    }
    value["expected"].update(
        cursor=cursor,
        operation={"node": "base/closeout", "digest": sha256(b"operation")},
    )
    executed = []

    def execute(_, req):
        executed.append(req.command)
        return {"request_id": "observed"}

    monkeypatch.setattr(
        "adaptive_execution.scoped_build_request",
        lambda *_: (scoped_request(command, WORKSPACE, "transition", cursor, body), {}),
    )
    monkeypatch.setattr(NativeRuntimeClient, "execute", execute)
    monkeypatch.setattr("adaptive_execution.scoped_readback", lambda *_: (live, {}))
    monkeypatch.setattr("adaptive_execution.scoped_approval_history", lambda *_: None)
    monkeypatch.setattr(
        "adaptive_finalization.scoped_git_images", lambda *_: original["before"]
    )
    packet = {"workspace": WORKSPACE, "effect_approval": approval}

    with pytest.raises(BundleError, match="owner reservation is unresolved"):
        apply(value)
    assert executed == []
    scoped_recover_owner(client, live, packet, grant)
    assert apply(value)["status"] == "applied"
    assert executed == [command]
