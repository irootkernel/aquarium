"""Read-only scoped finalization holds stale effect and hardening proof."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_finalization import (
    scoped_effect_receipt,
    scoped_finalization_observation,
    scoped_git_images,
    scoped_hardening,
    scoped_stage,
    scoped_task_commit,
    scoped_write_records,
)


def test_external_effect_is_read_only_and_attempt_bound(tmp_path):
    path = tmp_path / "plan.md"
    path.write_bytes(b"approved postimage")
    attempt = {"attempt": "original"}
    obs = {"cursor": {"attempt": attempt, "session_revision": 1}}
    approval = {"active_attempt": attempt, "candidate": "target"}
    grant = {
        "id": "grant",
        "target": "target",
        "consumed_by": "effect",
        "paths": ["plan.md"],
    }
    original = {key: value for key, value in grant.items() if key != "consumed_by"}
    proof = {
        "cursor": obs["cursor"],
        "grant": "grant",
        "approval": sha256(canonical_json(approval)),
        "paths": grant["paths"],
        "kind": "document",
        "grant_digest": sha256(canonical_json(original)),
    }
    grant["preflight"] = proof
    receipt = {
        "kind": "document",
        "cursor": obs["cursor"],
        "attempt": attempt,
        "approval": approval,
        "candidate": "target",
        "grant": "grant",
        "operation": "effect",
        "postimages": {"plan.md": sha256(path.read_bytes())},
        "preflight_digest": sha256(canonical_json(proof)),
    }
    assert scoped_effect_receipt(tmp_path, obs, receipt, approval, grant)
    assert path.read_bytes() == b"approved postimage"
    advanced = {"cursor": obs["cursor"] | {"session_revision": 2}}
    with pytest.raises(BundleError, match="detached"):
        scoped_effect_receipt(tmp_path, advanced, receipt, approval, grant)
    assert scoped_effect_receipt(
        tmp_path, advanced, receipt, approval, grant, revisions=[obs["cursor"]]
    )
    with pytest.raises(BundleError, match="detached"):
        scoped_effect_receipt(
            tmp_path,
            {"cursor": {"attempt": {"attempt": "new"}}},
            receipt,
            approval,
            grant,
        )
    with pytest.raises(BundleError, match="detached"):
        scoped_effect_receipt(
            tmp_path, obs, receipt, approval, grant | {"consumed_by": "other"}
        )


def test_verbose_revision_drift_fails_closed():
    observation = {
        "workspace": "fixture",
        "cursor": {"session": "session", "session_revision": 2},
    }

    class ReadOnly:
        def verbose_status(self, **fences):
            assert fences == {
                "if_workspace_uuid": "fixture",
                "if_session_id": "session",
            }
            return {
                "observation": observation
                | {"cursor": observation["cursor"] | {"session_revision": 3}}
            }

    with pytest.raises(BundleError, match="observation changed"):
        scoped_finalization_observation(ReadOnly(), observation)


@pytest.mark.parametrize(
    "blocked",
    [
        {"severity": "medium"},
        {"completion_required": True},
        {"completion-required": True},
        {"blocking": True},
        {"mandatory": True},
        {"required_criteria": ["completion"]},
    ],
)
def test_hardening_needs_original_ordinal_two_mulgae_receipt(blocked):
    review = {
        "provider": "mulgae",
        "ordinal": 2,
        "candidate": "candidate",
        "operation": "original",
        "original_result": {
            "findings": [{"id": "low", "status": "open", "severity": "low"}]
        },
    }
    deferral = {
        "candidate": "candidate",
        "operation": "original",
        "finding_ids": ["low"],
    }
    authority = deferral | {"source": "user", "decision": "approved-hardening-deferral"}
    original = {"review": review, "deferral": deferral, "authority": authority}
    scoped_hardening("none", None, "candidate", None)
    scoped_hardening("deferred", {"kind": "artifact"}, "candidate", original)
    with pytest.raises(BundleError, match="lineage"):
        scoped_hardening(
            "deferred",
            {"kind": "artifact"},
            "candidate",
            original | {"review": review | {"ordinal": 3}},
        )
    with pytest.raises(BundleError, match="eligible open"):
        scoped_hardening(
            "deferred",
            {"kind": "artifact"},
            "candidate",
            original
            | {
                "review": review
                | {
                    "original_result": {
                        "findings": [
                            {"id": "low", "status": "open", "severity": "low"} | blocked
                        ]
                    }
                }
            },
        )


def test_commit_receipt_rejects_unapproved_changed_paths_and_wrong_head(
    tmp_path, monkeypatch
):
    path = tmp_path / "record.md"
    path.write_bytes(b"approved")
    attempt = {"node": "epic-closeout-commit"}
    cursor = {"attempt": attempt, "session_revision": 3}
    approval = {"active_attempt": attempt, "candidate": "candidate"}
    grant = {
        "id": "commit",
        "target": "candidate",
        "paths": [path.name],
        "tree": "tree",
        "parent": "parent",
    }
    preflight = {
        "cursor": cursor,
        "grant": "commit",
        "approval": sha256(canonical_json(approval)),
        "paths": grant["paths"],
        "kind": "commit",
        "before": {"head": "parent"},
        "grant_digest": sha256(canonical_json(grant)),
    }
    grant |= {"consumed_by": "effect", "preflight": preflight}
    trailers = {
        "Aquarium-Workflow": "aquarium:epic-squad",
        "Aquarium-Epic": "EPIC-050",
        "Aquarium-Task": "none",
    }
    commit = "a" * 40
    reply = {"paths": b"record.md\0", "head": commit}

    def git(_, *args):
        if "show" in args:
            raw = (
                "tree\nparent\n"
                + "\n".join(f"{key}: {value}" for key, value in trailers.items())
            ).encode()
        elif "--name-only" in args:
            raw = reply["paths"]
        elif "diff-tree" in args:
            raw = b"real diff"
        elif "rev-parse" in args:
            raw = reply["head"].encode()
        else:
            raw = b""
        return SimpleNamespace(returncode=0, stdout=raw)

    monkeypatch.setattr("adaptive_finalization.git", git)
    receipt = {
        "kind": "commit",
        "cursor": cursor,
        "attempt": attempt,
        "approval": approval,
        "candidate": "candidate",
        "grant": "commit",
        "operation": "effect",
        "postimages": {path.name: sha256(path.read_bytes())},
        "preflight_digest": sha256(canonical_json(preflight)),
        "commit": commit,
        "tree": "tree",
        "parent": "parent",
        "trailers": trailers,
        "diff_digest": sha256(b"real diff"),
        "residue_digest": sha256(b""),
    }
    assert scoped_effect_receipt(tmp_path, {"cursor": cursor}, receipt, approval, grant)
    assert path.read_bytes() == b"approved"
    reply["paths"] += b"extra.md\0"
    with pytest.raises(BundleError, match="Commit paths"):
        scoped_effect_receipt(tmp_path, {"cursor": cursor}, receipt, approval, grant)
    reply.update(paths=b"record.md\0", head="foreign")
    with pytest.raises(BundleError, match="HEAD"):
        scoped_effect_receipt(tmp_path, {"cursor": cursor}, receipt, approval, grant)


@pytest.mark.parametrize(
    "run,callback",
    [
        (scoped_write_records, "write_records"),
        (scoped_stage, "stage"),
        (scoped_task_commit, "task_commit"),
    ],
)
def test_existing_effect_owner_entries_refuse_before_write(
    tmp_path, monkeypatch, run, callback
):
    checkout(tmp_path)
    monkeypatch.setattr(
        "adaptive_finalization.scoped_finalization_observation", lambda *_: None
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.checked_observation", lambda value, *_: value
    )
    workspace = "00000000-0000-4000-8000-000000000001"
    cursor = {"session": "s", "attempt": {"attempt": "prior"}, "session_revision": 3}
    observation = {"workspace": workspace, "cursor": cursor}
    native = observation | {
        "cursor": cursor
        | {
            "session_revision": 4,
            "attempt": {"attempt": "reworked"},
        }
    }
    client = SimpleNamespace(repository=tmp_path, observe=lambda **_: native)
    changes = []
    baseline = scoped_git_images(tmp_path, [])

    with pytest.raises(BundleError, match="Effect owner cursor changed"):
        run(
            client,
            observation,
            {},
            {"operation": "grant"},
            expected=cursor,
            **{callback: lambda *_: changes.append("external write")},
        )
    assert not changes
    assert scoped_git_images(tmp_path, []) == baseline


WORKSPACE = "00000000-0000-4000-8000-000000000001"


def checkout(repository):
    subprocess.run(["git", "init", "-q", str(repository)], check=True)
    (repository / ".gitignore").write_text("/.podway/procedures/.local/\nignored.txt\n")
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "fixture",
        ],
        check=True,
    )


def guarded_effect(tmp_path, monkeypatch, *, kind="records", node="task-apply-records"):
    checkout(tmp_path)
    attempt = {"node": node, "scope": {"kind": "base"}, "attempt": "exact"}
    cursor = {
        "session": "s",
        "session_revision": 3,
        "goal_revision": 1,
        "attempt": attempt,
    }
    observation = {"workspace": WORKSPACE, "cursor": cursor}
    grant = {
        "id": "grant",
        "operation": "owner-operation",
        "target": sha256(b"candidate"),
        "kind": kind,
        "paths": ["approved.txt"],
        "attempt": attempt,
        "before": scoped_git_images(tmp_path, ["approved.txt"]),
        "after": {"approved.txt": sha256(b"approved")},
    }
    packet = {
        "workspace": WORKSPACE,
        "candidate": grant["target"],
        "effect_approval": {"active_attempt": attempt, "candidate": grant["target"]},
        "_retained_effect_grants": {grant["id"]: grant},
    }
    client = SimpleNamespace(
        repository=tmp_path, generation=3, observe=lambda **_: observation
    )
    monkeypatch.setattr(
        "adaptive_finalization.scoped_finalization_observation", lambda *_: None
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.checked_observation", lambda value, *_: value
    )
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: None)
    monkeypatch.setattr("adaptive_execution.scoped_approval_history", lambda *_: None)
    return client, observation, packet, grant


@pytest.mark.parametrize("unapproved", ["untracked.txt", "ignored.txt", "dirty.txt"])
def test_records_refuse_changes_outside_the_exact_approved_paths(
    tmp_path, monkeypatch, unapproved
):
    from adaptive_execution import scoped_check_owner_reservations
    from adaptive_finalization import apply_owner_effect

    inputs = guarded_effect(tmp_path, monkeypatch)
    client, observation, _, grant = inputs
    outside = tmp_path / unapproved
    if unapproved == "dirty.txt":
        outside.write_bytes(b"pre-existing change")
    monkeypatch.setattr(
        "adaptive_finalization.scoped_owner_inputs", lambda *_, **__: inputs
    )

    def write():
        (tmp_path / "approved.txt").write_bytes(b"approved")
        outside.write_bytes(b"unapproved change")

    with pytest.raises(BundleError, match="outside the approved"):
        apply_owner_effect(
            client,
            roots=[],
            entrypoint="epic-handler",
            qualification={},
            expected=observation["cursor"],
            grant_id=grant["id"],
            kind="records",
            perform=write,
        )
    assert outside.read_bytes() == b"unapproved change"
    with pytest.raises(BundleError, match="owner reservation is unresolved"):
        scoped_check_owner_reservations(tmp_path, WORKSPACE)
    live = scoped_git_images(tmp_path, grant["paths"])
    assert live["head"] == grant["before"]["head"]
    assert live["index_digest"] == grant["before"]["index_digest"]


def test_public_effect_owner_keeps_the_store_locked_through_reconciliation(
    tmp_path, monkeypatch
):
    from adaptive_execution import scoped_check_owner_reservations, scoped_store_lock
    from adaptive_finalization import apply_owner_effect, scoped_owner_receipt

    inputs = guarded_effect(tmp_path, monkeypatch)
    client, observation, packet, grant = inputs
    monkeypatch.setattr(
        "adaptive_finalization.scoped_owner_inputs", lambda *_, **__: inputs
    )
    events = []

    def entry(perform):
        return apply_owner_effect(
            client,
            roots=[],
            entrypoint="epic-handler",
            qualification={},
            expected=observation["cursor"],
            grant_id=grant["id"],
            kind="records",
            perform=perform,
        )

    def contend():
        with pytest.raises(BundleError, match="holds the Store lock"):
            entry(lambda: pytest.fail("concurrent callback must be blocked"))
        events.append("blocked")

    def receipt(*args):
        contend()
        return scoped_owner_receipt(*args)

    def write():
        contend()
        (tmp_path / "approved.txt").write_bytes(b"approved")

    with pytest.raises(BundleError, match="consumed"):
        packet["consumed_grants"] = [grant["id"]]
        entry(lambda: pytest.fail("consumed grant must never write"))
    assert scoped_git_images(tmp_path, grant["paths"]) == grant["before"]
    packet.pop("consumed_grants")
    monkeypatch.setattr("adaptive_finalization.scoped_owner_receipt", receipt)
    accepted, result = entry(write)
    assert events == ["blocked", "blocked"]
    assert result["grant"] == accepted["id"] == grant["id"]
    with scoped_store_lock(tmp_path, WORKSPACE):
        scoped_check_owner_reservations(tmp_path, WORKSPACE)


@pytest.mark.parametrize("drift", ["candidate", "tree", "paths"])
def test_master_new_commit_refuses_before_creating_any_commit(
    tmp_path, monkeypatch, drift
):
    from adaptive_finalization import scoped_staged_tree

    client, observation, packet, grant = guarded_effect(
        tmp_path,
        monkeypatch,
        kind="commit",
        node="epic-closeout-commit",
    )
    tree = scoped_staged_tree(tmp_path)
    grant.update(tree=tree, parent=grant["before"]["head"])
    native = {
        "mode": "new-commit",
        "source": "user",
        "decision": "accepted",
        "session": observation["cursor"]["session"],
        "goal_revision": 1,
        "candidate": grant["target"],
        "paths": grant["paths"],
        "tree": tree,
    }
    packet["master_acceptance"] = native
    monkeypatch.setattr("adaptive_execution.scoped_master_native", lambda *_: native)
    if drift == "candidate":
        native = native | {"candidate": sha256(b"other")}
    elif drift == "tree":
        native = native | {"tree": "c" * 40}
        packet["master_acceptance"] = native
    else:
        monkeypatch.setattr(
            "adaptive_finalization.scoped_staged_paths", lambda _: {"foreign.txt"}
        )
    calls = []
    with pytest.raises(BundleError, match="Master"):
        scoped_task_commit(
            client,
            observation,
            packet,
            grant,
            expected=observation["cursor"],
            task_commit=lambda: calls.append("commit"),
        )
    assert not calls and scoped_git_images(tmp_path, grant["paths"]) == grant["before"]


@pytest.mark.parametrize(
    "kind, node, run, callback, drift",
    [
        (
            "records",
            "epic-apply-records",
            scoped_write_records,
            "write_records",
            "candidate",
        ),
        (
            "records",
            "epic-apply-records",
            scoped_write_records,
            "write_records",
            "paths",
        ),
        ("stage", "epic-closeout-commit", scoped_stage, "stage", "candidate"),
        ("stage", "epic-closeout-commit", scoped_stage, "stage", "paths"),
        ("stage", "epic-closeout-commit", scoped_stage, "stage", "staged-paths"),
    ],
)
def test_master_new_commit_rejects_scope_drift_before_records_or_stage(
    tmp_path,
    monkeypatch,
    kind,
    node,
    run,
    callback,
    drift,
):
    from adaptive_execution import scoped_owner_path

    client, observation, packet, grant = guarded_effect(
        tmp_path,
        monkeypatch,
        kind=kind,
        node=node,
    )
    native = {
        "mode": "new-commit",
        "source": "user",
        "decision": "accepted",
        "session": observation["cursor"]["session"],
        "goal_revision": 1,
        "candidate": grant["target"],
        "paths": grant["paths"],
    }
    observed_paths = ["approved.txt", "foreign.txt"]
    before = scoped_git_images(tmp_path, observed_paths)
    if drift == "candidate":
        forged = sha256(b"other candidate")
        grant["target"] = packet["candidate"] = packet["effect_approval"][
            "candidate"
        ] = forged
    elif drift == "paths":
        grant["paths"] = observed_paths
        grant["before"] = before
    else:
        monkeypatch.setattr(
            "adaptive_finalization.scoped_staged_paths", lambda _: {"foreign.txt"}
        )
    packet["master_acceptance"] = native
    monkeypatch.setattr("adaptive_execution.scoped_master_native", lambda *_: native)

    with pytest.raises(BundleError, match="Master acceptance"):
        run(
            client,
            observation,
            packet,
            grant,
            expected=observation["cursor"],
            **{
                callback: lambda *_: pytest.fail(
                    "Rejected owner callback must never run"
                )
            },
        )
    assert scoped_git_images(tmp_path, observed_paths) == before
    assert not scoped_owner_path(tmp_path, WORKSPACE, grant["id"]).exists()


@pytest.mark.parametrize("no_change", [False, True])
def test_document_application_reconciles_write_or_approved_no_change(
    tmp_path, monkeypatch, no_change
):
    from adaptive_design import application
    from adaptive_execution import scoped_effect_gate, scoped_store_lock

    inputs = guarded_effect(
        tmp_path,
        monkeypatch,
        kind="document",
        node="document" if no_change else "apply-documents",
    )
    client, observation, packet, grant = inputs
    monkeypatch.setattr("adaptive_finalization.scoped_owner_inputs", lambda **_: inputs)
    targets = {
        "approved.txt": {"before": None, "after": grant["after"]["approved.txt"]}
    }
    proposal = {
        "diff": "--- /dev/null\n+++ b/approved.txt\n@@ -0,0 +1 @@\n+approved\n",
        "targets": targets,
    }
    if no_change:
        grant.update(paths=[], before=scoped_git_images(tmp_path, []), after={})
        proposal = {
            "diff": "",
            "targets": {},
            "no_change": True,
            "reason": "No document is due.",
        }
    monkeypatch.setattr(
        "adaptive_execution.scoped_evidence",
        lambda *_: [
            {"detail": {"item": name}, "value": sha256(proposal["diff"].encode())}
            for name in ("approved-diff-digest", "proposed-diff-digest")
        ],
    )
    approval = {"source": "user", "decision": "approved", "proposal": proposal}
    scoped = {
        "client": client,
        "roots": [],
        "entrypoint": "war-room" if no_change else "new-feature",
        "qualification": {},
        "expected": observation["cursor"],
        "grant_id": grant["id"],
    }

    def write(approved):
        assert not no_change
        assert approved == targets
        with (
            pytest.raises(BundleError, match="holds the Store lock"),
            scoped_store_lock(tmp_path, WORKSPACE),
        ):
            pytest.fail("document effect must retain the Store lock")
        (tmp_path / "approved.txt").write_bytes(b"approved")

    admitted, receipt = application(
        tmp_path,
        proposal,
        approval,
        scoped=scoped,
        write_documents=write,
    )
    assert receipt["postimages"] == grant["after"]
    assert receipt.get("no_change") is (True if no_change else None)
    packet.update(effect_receipts=[receipt], effect_grants={grant["id"]: admitted})
    scoped_effect_gate(client, observation, packet, required=True, kind="document")
    assert (tmp_path / "approved.txt").exists() is not no_change
