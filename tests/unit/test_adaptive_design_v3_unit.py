"""Late direction stays within one visited Design Group."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_definitions import BASE_V3, native_document
from adaptive_design import scoped_diff_approval, scoped_manual_target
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
    target = tmp_path / "documentation.md"
    target.write_bytes(b"before")
    diff = "Exact reviewed proposal"
    proposal = {
        "diff": diff,
        "targets": {
            target.name: {"before": sha256(b"before"), "after": sha256(b"after")}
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
