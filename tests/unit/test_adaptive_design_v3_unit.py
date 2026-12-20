"""Late direction stays within one visited Design Group."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import source_records
from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_definitions import ASSETS, BASE_V3, FAMILY_ENTRYPOINTS, native_document
from adaptive_design import (
    _diff_paths,
    scoped_apply_documents,
    scoped_diff_approval,
    scoped_manual_target,
)
from adaptive_design import context as design_context
from adaptive_execution import scoped_build_request, scoped_decision_policy


def test_design_base_approval_replan_selects_native_group_replan(tmp_path, monkeypatch):
    from types import SimpleNamespace

    location = (
        Path(__file__).resolve().parents[2]
        / "plugins/aquarium/assets/podway/procedures/aquarium-design-v3.yaml"
    )
    document = native_document(location.read_bytes(), BASE_V3)
    placement = next(
        row for row in document["graph"]["nodes"] if row["id"] == "approve-diff"
    )
    assert placement["id"] in document["execution_group"]["replan_decisions"]
    session, group, workspace, attempt_id = (
        f"00000000-0000-4000-8000-00000000000{i}" for i in (1, 2, 3, 4)
    )
    digest = sha256(location.read_bytes())
    attempt = {
        "node": "approve-diff",
        "scope": {"kind": "base"},
        "base_digest": digest,
        "session": session,
        "attempt": attempt_id,
    }
    cursor = {
        "session": session,
        "selected_group": group,
        "attempt": attempt,
        "session_revision": 7,
        "goal_revision": 1,
    }
    observation = {
        "workspace": workspace,
        "cursor": cursor,
        "remaining_activations": 3,
        "guidance": {"replan_option_ids": ["replan-requested"]},
    }
    data = {
        "option": "replan-requested",
        "reason": "Original user rejected the exact proposal.",
    }
    expected = {
        "workspace_uuid": workspace,
        "cursor": cursor,
        "operation": {"node": "base/approve-diff", "digest": digest},
    }
    grant = {
        "command": "group.replan",
        "input_digest": sha256(canonical_json(data)),
        "expected": expected,
        "source": "user",
        "reference": "Approved in-scope replan",
        "scope": "in-scope",
        "consumed": False,
    }
    packet = {
        "authorizations": [grant],
        "working_copy_basis": {"digest": digest, "descriptor": "Exact proposal"},
    }
    pair = {
        "binding": {"entrypoints": ["new-feature"]},
        "graph": {"documents": {"base": document}, "structural": {"obligations": []}},
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_frame",
        lambda *_: ("base/approve-diff", {"digest": digest}, placement),
    )
    monkeypatch.setattr("adaptive_execution.scoped_evidence", lambda *_: [])
    monkeypatch.setattr(
        "adaptive_execution.scoped_templates", lambda *_: {"group.replan"}
    )
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: digest)
    monkeypatch.setattr("adaptive_execution.scoped_scoring", lambda *_: None)
    request, _ = scoped_build_request(
        SimpleNamespace(repository=tmp_path),
        observation,
        pair,
        None,
        {},
        packet,
        {
            "command": "group.replan",
            "expected": expected,
            "input": data,
            "idempotency_key": "replan",
        },
        None,
    )
    assert request.argv == ("group", "replan", "--stdin")
    assert "group.activate" not in request.identity.decode()


@pytest.mark.parametrize("node", ["approve-application", "approve-documentation"])
def test_retry_application_requires_original_user_authority_and_approved_needs_receipt(
    node, monkeypatch
):
    observation = {"cursor": {"attempt": {"node": node, "scope": {"kind": "base"}}}}
    pair = {"graph": {"structural": {"obligations": []}}}
    placement = {
        "routes": {
            "retry-application": {"effect": "rework"},
            "approved": {"effect": "advance"},
        }
    }
    monkeypatch.setattr("adaptive_execution.scoped_guard_status", lambda *_: [])
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: "settled")
    request = {
        "command": "session.decide",
        "expected": {},
        "input": {"option": "retry-application"},
    }
    authority = {
        "command": request["command"],
        "expected": {},
        "source": "coordinator",
        "reference": "original",
        "input_digest": sha256(canonical_json(request["input"])),
        "consumed": False,
    }
    packet = {"authorizations": [authority]}
    with pytest.raises(BundleError, match="exact current authority"):
        scoped_decision_policy(None, observation, pair, packet, request, placement, [])
    authority["source"] = "user"
    assert (
        scoped_decision_policy(None, observation, pair, packet, request, placement, [])[
            "effect"
        ]
        == "rework"
    )
    request["input"]["option"] = "approved"
    authority["input_digest"] = sha256(canonical_json(request["input"]))
    with pytest.raises(BundleError, match="original application owner receipt"):
        scoped_decision_policy(None, observation, pair, packet, request, placement, [])


@pytest.mark.parametrize("family", ["design", "diagnosis"])
def test_exact_document_approval_matches_approved_current_and_refuses_drift(
    tmp_path, family
):
    target = tmp_path / "docs/documentation.md"
    target.parent.mkdir()
    target.write_bytes(b"before")
    diff = "--- a/docs/documentation.md\n+++ b/docs/documentation.md\n@@ -1 +1 @@\n-before\n+after\n"
    proposal = {
        "diff": diff,
        "targets": {
            "docs/documentation.md": {
                "before": sha256(b"before"),
                "after": sha256(b"after"),
            }
        },
    }
    assignment = {
        "target": {family: {"proposal": proposal}},
        "authority": {
            "document_approval": {
                "proposal": proposal,
                "source": "user",
                "decision": "approved",
            }
        },
    }
    scoped_diff_approval(tmp_path, assignment, family, sha256(diff.encode()))
    assert target.read_bytes() == b"before"
    with pytest.raises(BundleError, match="exact proposed diff"):
        scoped_diff_approval(tmp_path, assignment, family, sha256(b"altered"))
    target.write_bytes(b"foreign")
    with pytest.raises(BundleError, match="preimages changed"):
        scoped_diff_approval(tmp_path, assignment, family, sha256(diff.encode()))


@pytest.mark.parametrize(
    "path",
    [
        "src/product.md",
        "tests/readme.md",
        "plugins/notes.md",
        "docs/check.py",
        "docs/.private/note.md",
    ],
)
def test_war_room_product_path_refused_even_with_exact_grant(tmp_path, path):
    original = tmp_path / path
    original.parent.mkdir(parents=True)
    original.write_bytes(b"before")
    before, after = sha256(b"before"), sha256(b"after")
    proposal = {
        "diff": "Exact proposed change",
        "targets": {path: {"before": before, "after": after}},
    }
    approval = {"source": "user", "decision": "approved", "proposal": proposal}
    grant = {
        "paths": [path],
        "before": {"targets": {path: before}},
        "after": {path: after},
    }
    observation = {
        "cursor": {"attempt": {"node": "document", "scope": {"kind": "base"}}}
    }
    with pytest.raises(BundleError, match="canonical Markdown") as error:
        scoped_apply_documents(
            SimpleNamespace(repository=tmp_path),
            observation,
            {},
            grant,
            proposal,
            approval,
            expected=observation["cursor"],
            write_documents=lambda _: pytest.fail("Writer invoked"),
        )
    assert error.value.code == "authority-required"
    assert original.read_bytes() == b"before"


@pytest.mark.parametrize(
    "smuggled",
    [
        (
            "diff --git a/src/product.txt b/src/product.txt\n"
            "--- a/src/product.txt\n+++ b/src/product.txt\n@@ -1 +1 @@\n-before\n+after\n"
        ),
        (
            'diff --git "a/src/product name.txt" "b/src/product name.txt"\n'
            "new file mode 100644\n--- /dev/null\n"
            '+++ "b/src/product name.txt"\n@@ -0,0 +1 @@\n+after\n'
        ),
        (
            "diff --git a/docs/doc.md b/docs/doc.md\n"
            "similarity index 100%\nrename from docs/doc.md\nrename to src/product.txt\n"
        ),
        (
            'diff --git "a/src/\\157ther.txt" b/docs/doc.md\n'
            "similarity index 100%\ncopy from src/other.txt\ncopy to docs/doc.md\n"
        ),
    ],
)
def test_document_patch_cannot_smuggle_a_product_path(tmp_path, smuggled):
    name = "docs/doc.md"
    target = tmp_path / name
    target.parent.mkdir()
    target.write_bytes(b"before\n")
    images = {name: {"before": sha256(b"before\n"), "after": sha256(b"after\n")}}
    patch = (
        "diff --git a/docs/doc.md b/docs/doc.md\n"
        "--- a/docs/doc.md\n+++ b/docs/doc.md\n@@ -1 +1 @@\n-before\n+after\n"
        + smuggled
    )
    proposal = {"diff": patch, "targets": images}
    approval = {"source": "user", "decision": "approved", "proposal": proposal}
    grant = {
        "paths": [name],
        "before": {"targets": {name: images[name]["before"]}},
        "after": {name: images[name]["after"]},
    }
    cursor = {"attempt": {"node": "document", "scope": {"kind": "base"}}}
    assignment = {
        "target": {"diagnosis": {"proposal": proposal}},
        "authority": {"document_approval": approval},
    }
    with pytest.raises(BundleError, match="outside the approved targets"):
        scoped_diff_approval(tmp_path, assignment, "diagnosis", sha256(patch.encode()))
    with pytest.raises(BundleError, match="outside the approved targets"):
        scoped_apply_documents(
            SimpleNamespace(repository=tmp_path),
            {"cursor": cursor},
            {},
            grant,
            proposal,
            approval,
            expected=cursor,
            write_documents=lambda _: pytest.fail("Writer invoked"),
        )
    assert target.read_bytes() == b"before\n"


@pytest.mark.parametrize(
    "patch,paths",
    [
        (
            (
                'diff --git "a/docs/caf\\303\\251.md" "b/docs/caf\\303\\251.md"\n'
                'deleted file mode 100644\n--- "a/docs/caf\\303\\251.md"\n+++ /dev/null\n'
                "@@ -1 +0,0 @@\n-old\n"
            ),
            {"docs/café.md"},
        ),
        (
            (
                "diff --git a/docs/source name.md b/docs/copied name.md\n"
                "similarity index 100%\ncopy from docs/source name.md\ncopy to docs/copied name.md\n"
            ),
            {"docs/source name.md", "docs/copied name.md"},
        ),
        (
            (
                "--- a/docs/name with spaces.md\t2026-01-01\n+++ b/docs/name with spaces.md\t2026-01-01\n"
                "@@ -1 +1 @@\n--- a/src/hunk-text\n+++ b/src/hunk-text\n"
            ),
            {"docs/name with spaces.md"},
        ),
    ],
)
def test_diff_paths_read_git_headers_and_skip_hunk_contents(patch, paths):
    assert _diff_paths(patch) == paths


@pytest.mark.parametrize(
    "node,update,accepted",
    [
        ("document", {}, True),
        ("document", {"reason": " "}, False),
        ("document", {"diff": "changed"}, False),
        ("document", {"no_change": 1}, False),
        ("apply-documents", {}, False),
    ],
)
def test_exact_no_change_is_diagnosis_only_and_skips_the_writer(
    tmp_path, monkeypatch, node, update, accepted
):
    proposal = {
        "no_change": True,
        "reason": "Behavior is expected.",
        "diff": "",
        "targets": {},
    } | update
    approval = {"source": "user", "decision": "approved", "proposal": proposal}
    grant = {"paths": [], "before": {"targets": {}}, "after": {}}
    cursor = {"attempt": {"node": node, "scope": {"kind": "base"}}}

    def owner(*args, kind, expected, perform):
        assert kind == "document" and expected == cursor and args[-1] == grant
        perform()
        return {"no_change": True}

    monkeypatch.setattr("adaptive_finalization.scoped_run_owner", owner)
    monkeypatch.setattr(
        "adaptive_execution.scoped_evidence",
        lambda *_: [
            {"detail": {"item": name}, "value": sha256(b"")}
            for name in ("approved-diff-digest", "proposed-diff-digest")
        ],
    )

    def apply():
        return scoped_apply_documents(
            SimpleNamespace(repository=tmp_path),
            {"cursor": cursor},
            {},
            grant,
            proposal,
            approval,
            expected=cursor,
            write_documents=lambda _: pytest.fail("Writer invoked"),
        )

    if accepted:
        assert apply() == {"no_change": True}
    else:
        with pytest.raises(BundleError, match="no-change|targets"):
            apply()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "family,approval",
    [("design", "approve-application"), ("diagnosis", "approve-documentation")],
)
def test_positive_goal_needs_current_native_application_approval(
    family, approval, monkeypatch
):
    cursor = {"attempt": {"node": "assess-goal"}, "selected_group": "current"}
    observation = {"cursor": cursor, "guidance": {}}
    pair = {"binding": {"family": family}, "graph": {"structural": {"obligations": []}}}
    request = {"input": {"option": "achieved"}}
    placement = {"routes": {"achieved": {"effect": "advance"}}}
    history = [
        {
            "attempt": {"node": approval},
            "selected_group": "current",
            "lifecycle": "completed",
            "validity": "valid",
            "decision": {"option": "stopped"},
        }
    ]
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: history)
    with pytest.raises(BundleError, match="current approved application Decision"):
        scoped_decision_policy(None, observation, pair, {}, request, placement, [])
    history[0]["decision"]["option"] = "approved"
    assert scoped_decision_policy(
        None, observation, pair, {}, request, placement, []
    ) == {"effect": "advance"}


def test_manual_rework_requires_both_contracts_and_same_group_history():
    scope = {"kind": "group", "group_execution_id": "current"}
    live = {
        "cursor": {"session": "session", "attempt": {"scope": scope}},
        "guidance": {"manual_rework_targets": ["discover"]},
    }
    definition = {"manual_rework": {"allowed_targets": ["discover"]}}
    prior = {
        "validity": "valid",
        "lifecycle": "completed",
        "attempt": {"session": "session", "node": "discover", "scope": scope},
    }
    scoped_manual_target(live, definition, [prior], "discover")
    with pytest.raises(BundleError, match="visited"):
        scoped_manual_target(
            live,
            definition,
            [
                prior
                | {
                    "attempt": prior["attempt"]
                    | {"scope": {"kind": "group", "group_execution_id": "old"}}
                }
            ],
            "discover",
        )
    with pytest.raises(BundleError, match="visited"):
        scoped_manual_target(
            live, definition, [prior | {"validity": "stale"}], "discover"
        )


@pytest.mark.parametrize(
    ("owner", "profiles"),
    [
        ("aquarium:epic-handler", {}),
        ("aquarium:epic-squad", {"Task Operator": {"cli": "codex", "model": "gpt-5"}}),
    ],
)
def test_design_context_omitting_caller_skips_design_return_and_supplying_preserves_it(
    tmp_path, owner, profiles
):
    dossier = tmp_path / "docs/todo/TODO-AUTO-DOSSIER.md"
    dossier.parent.mkdir(parents=True)
    content = b"# Fixture Auto-Dossier\n"
    dossier.write_bytes(content)
    digest = sha256(content)
    patch = (
        "diff --git a/docs/todo/TODO-AUTO-DOSSIER.md b/docs/todo/TODO-AUTO-DOSSIER.md\n"
        "new file mode 100644\n--- /dev/null\n+++ b/docs/todo/TODO-AUTO-DOSSIER.md\n"
        "@@ -0,0 +1 @@\n+# Fixture Auto-Dossier\n"
    )
    proposal = {
        "diff": patch,
        "targets": {
            "docs/todo/TODO-AUTO-DOSSIER.md": {"before": None, "after": digest}
        },
    }
    approval = {"source": "user", "decision": "approved", "proposal": proposal}
    work = {
        "repository": str(tmp_path),
        "roadmap": "docs/roadmap/README.md",
        "epic": "EPIC-059",
    }
    base_assignment = {
        "work": work,
        "target": {
            "procedure_plan": {"entrypoint": "new-feature"},
            "design": {
                "proposal": proposal,
                "applied": True,
                "commit_required": True,
                "delivery_commit": "a" * 40,
            },
        },
        "authority": {"document_approval": approval},
    }

    # Omitting target.design.caller enables same-conversation DOSSIER_PREP continuation.
    in_flow = design_context(tmp_path, base_assignment, "application")
    assert in_flow["application"]["status"] == "verified-applied"
    assert "collaboration_return" not in in_flow

    # Supplying target.design.caller preserves design_return's new-conversation gate.
    caller = {
        "workflow_owner": owner,
        "repository": str(tmp_path),
        "roadmap": "docs/roadmap/README.md",
        "epic": "EPIC-059",
        "mode": "execute",
    }
    if profiles:
        caller["profiles"] = profiles
    escalated_assignment = {
        **base_assignment,
        "target": {
            **base_assignment["target"],
            "design": {**base_assignment["target"]["design"], "caller": caller},
        },
    }
    escalated = design_context(tmp_path, escalated_assignment, "application")
    assert escalated["application"]["status"] == "verified-applied"
    returned = escalated["collaboration_return"]
    assert returned["status"] == "new-conversation-required"
    assert returned["automatic_delivery"] is False
    assert returned["delivery_commit"] == "a" * 40
    assert returned["request"].startswith(f"${owner} ")
    assert returned["profiles"] == profiles


def test_design_v3_pre_write_stop_and_not_achieved_leave_zero_files_written(
    tmp_path, monkeypatch
):
    location = (
        Path(__file__).resolve().parents[2]
        / "plugins/aquarium/assets/podway/procedures/aquarium-design-v3.yaml"
    )
    document = native_document(location.read_bytes(), BASE_V3)
    placements = {row["id"]: row for row in document["graph"]["nodes"]}
    definitions = document["node_definitions"]

    approve_diff = placements["approve-diff"]
    assert approve_diff["routes"]["approved"] == {
        "to": "apply-documents",
        "effect": "advance",
    }
    assert approve_diff["routes"]["stopped"] == {
        "to": "apply-documents",
        "effect": "advance",
    }
    approve_diff_options = {
        option["id"]: option for option in definitions[approve_diff["use"]]["options"]
    }
    assert any(
        guard["evidence"]["item"] == "diff-approval-binding"
        and guard["equals"] == "exact"
        for guard in approve_diff_options["approved"]["guards"]
    )
    assess_goal = placements["assess-goal"]
    assert definitions[assess_goal["use"]]["assessment"]["outcomes"] == {
        "achieved": "achieved",
        "not-achieved": "not_achieved",
        "superseded": "superseded",
    }

    patch = (
        "diff --git a/docs/todo/TODO-AUTO-DOSSIER.md b/docs/todo/TODO-AUTO-DOSSIER.md\n"
        "new file mode 100644\n--- /dev/null\n+++ b/docs/todo/TODO-AUTO-DOSSIER.md\n"
        "@@ -0,0 +1 @@\n+# Unwritten Draft\n"
    )
    after = sha256(b"# Unwritten Draft\n")
    proposal = {
        "diff": patch,
        "targets": {"docs/todo/TODO-AUTO-DOSSIER.md": {"before": None, "after": after}},
    }
    stopped_approval = {"source": "user", "decision": "stopped", "proposal": proposal}
    assignment = {
        "target": {"design": {"proposal": proposal}},
        "authority": {"document_approval": stopped_approval},
    }
    with pytest.raises(BundleError, match="exact proposed diff") as diff_error:
        scoped_diff_approval(tmp_path, assignment, "design", sha256(patch.encode()))
    assert diff_error.value.code == "authority-required"

    cursor = {"attempt": {"node": "apply-documents", "scope": {"kind": "base"}}}
    grant = {
        "paths": ["docs/todo/TODO-AUTO-DOSSIER.md"],
        "before": {"targets": {"docs/todo/TODO-AUTO-DOSSIER.md": None}},
        "after": {"docs/todo/TODO-AUTO-DOSSIER.md": after},
    }
    with pytest.raises(BundleError, match="not current") as apply_error:
        scoped_apply_documents(
            SimpleNamespace(repository=tmp_path),
            {"cursor": cursor},
            {},
            grant,
            proposal,
            stopped_approval,
            expected=cursor,
            write_documents=lambda _: pytest.fail("Writer invoked on stopped approval"),
        )
    assert apply_error.value.code == "authority-required"

    pair = {
        "binding": {"family": "design"},
        "graph": {"structural": {"obligations": []}},
    }
    goal_obs = {
        "cursor": {
            "attempt": {"node": "assess-goal"},
            "selected_group": "current",
        },
        "guidance": {},
    }
    stopped_history = [
        {
            "attempt": {"node": "approve-application"},
            "selected_group": "current",
            "lifecycle": "completed",
            "validity": "valid",
            "decision": {"option": "stopped"},
        }
    ]
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: stopped_history)
    with pytest.raises(BundleError, match="current approved application Decision"):
        scoped_decision_policy(
            None,
            goal_obs,
            pair,
            {},
            {"input": {"option": "achieved"}},
            assess_goal,
            [],
        )
    assert scoped_decision_policy(
        None,
        goal_obs,
        pair,
        {},
        {"input": {"option": "not-achieved"}},
        assess_goal,
        [],
    ) == {"effect": "advance", "to": "closeout"}
    assert not list(tmp_path.iterdir())


def test_adaptive_admission_keeps_closed_six_family_nine_entrypoint_bounds():
    expected_families = {
        "task": {"task-handler"},
        "goal": {"epic-handler", "epic-squad"},
        "validation": {"epic-validator", "epic-handler", "epic-squad"},
        "design": {"new-feature", "new-project", "refactor"},
        "diagnosis": {"war-room"},
        "initiative": {"initiative-commander"},
    }
    assert FAMILY_ENTRYPOINTS == expected_families
    assert len(FAMILY_ENTRYPOINTS) == 6
    all_entrypoints = {ep for eps in FAMILY_ENTRYPOINTS.values() for ep in eps}
    assert len(all_entrypoints) == 9

    schema = json.loads(
        (ASSETS / "schemas/procedure-binding-v3.schema.json").read_text()
    )
    binding_props = schema["$defs"]["binding_document"]["properties"]
    assert set(binding_props["family"]["enum"]) == set(expected_families)
    assert set(binding_props["entrypoints"]["items"]["enum"]) == all_entrypoints

    v3_records = [record for _, record in source_records(generation=3)]
    assert {record["family"] for record in v3_records} == set(expected_families)
    design_records = [
        record for record in v3_records if record["base"]["id"] == "aquarium-design-v3"
    ]
    assert len(design_records) == 1
    assert set(design_records[0]["binding"]["entrypoints"]) == {
        "new-feature",
        "new-project",
        "refactor",
    }
