"""Mapped native consumers; fixture reports never attest actual independent agents."""

import copy
import json
import os
import stat
import subprocess
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/aquarium/shared"))
import adaptive_execution as execution
from adaptive_bundles import BundleError, sha256
from adaptive_definitions import parse_definition
from adaptive_suitability import qualify_prepared
from test_adaptive_suitability_unit import Oracle


def evidence_case():
    obligation = {
        "criterion": "foundations",
        "part": "whole",
        "coverage": "test-a",
        "target": "candidate-a",
        "command": ["python", "-m", "pytest", "test-a", ""],
        "inputs": {"test-a": "input-a"},
        "dependencies": {"python": "3.11.0", "plugin": "version-a"},
        "environment": {"cwd": "/fixture", "variables": {"LC_ALL": "C"}},
        "attribution": {"producer": "executor", "scope": "task-result"},
        "policy": {"reuse": "exact", "mandatory": True},
        "impact": "unchanged",
    }
    original = {
        **copy.deepcopy(obligation),
        "receipt": {"id": "original-check", "sha256": "sha256:" + "a" * 64},
        "execution_id": "original-run",
        "verified": True,
        "outcome": "pass",
        "exit_code": 0,
    }
    return original, obligation


def ui_context(placement="task-ui-basis", attempt="basis-1", task="TASK-206"):
    return {
        "session_id": "ui-workflow",
        "placement": placement,
        "attempt_id": attempt,
        "scope": "ui-review",
        "producer": None,
        "work": {
            "repository": "/repository",
            "workflow_owner": "aquarium:epic-squad",
            "epic": "EPIC-043",
            "task": task,
        },
    }


def ui_reviewer(selection, context):
    from test_adaptive_roles_unit import HERDR, OPERATION, brief_for, observations
    from test_adaptive_roles_unit import assignment as role_assignment

    scoped = role_assignment(
        profiles={"Task Operator": HERDR},
        task=context["work"]["task"] or "TASK-206",
        epic=context["work"]["epic"],
        scope=context["scope"],
    )
    scoped["work"]["workflow_owner"] = context["work"]["workflow_owner"]
    scoped["target"].update(
        candidate="candidate-b",
        role_duty="verification",
        procedure_plan={"entrypoint": "epic-squad"},
    )
    brief = brief_for(scoped, context["session_id"])
    scoped["target"]["role_execution"] = brief["profile"]
    scoped["procedure"] = {
        "node": context["placement"],
        "native": {
            "session": {"id": brief["workflow_session"]},
            "current": {
                "node": {"graph_node_id": context["placement"], "node_type": "action"},
                "attempt": {"attempt_id": context["attempt_id"]},
            },
        },
    }
    expected, observed = observations(brief)
    if context["work"]["task"] is None:
        scoped["work"]["task"] = None
        for identity in (expected, observed):
            del identity["work_scope"]["task"]
            identity["work_scope"]["assignment_scope"] = context["scope"]
    basis = {
        "selection": selection,
        "trigger": "The navigation flow changed.",
        "qualification": "Interaction and accessibility review",
        "expected_output": "Independent rendered observations",
        "permission": "read-only",
    }
    claim = {
        "expected": expected,
        "observation": observed,
        "original_operation": OPERATION["reference"],
    }
    if selection == "reuse":
        basis["independent"] = True
        claim["specialist"] = basis
    else:
        basis.update(source="coordinator", scope="Navigation of the changed segment")
    return {
        "assignment": scoped,
        "claim": claim,
        "basis": basis,
        "qualification_verified": True,
        "author_keys": {("runtime", "author-runtime")},
    }


def ui_slice():
    original, comparison = evidence_case()
    original.update(criterion="task-navigation", coverage="list-to-details")
    original["policy"]["reuse"] = "slice"
    comparison.update(
        criterion=original["criterion"],
        coverage=original["coverage"],
        target="candidate-b",
        policy=copy.deepcopy(original["policy"]),
    )
    proof = {
        **{key: original[key] for key in execution.UI_SLICE_FIELDS},
        "before": original["target"],
        "after": comparison["target"],
        "receipt": original["receipt"],
        "verified": True,
        "basis": "The original navigation segment, rendered behavior and environment are unchanged.",
    }
    return {
        "criterion": "epic-navigation",
        "part": "whole",
        "coverage": original["coverage"],
        "impact": "unchanged",
        "prior": {
            "original": original,
            "comparison": comparison,
            "unchanged": proof,
            "independent": True,
            "association": {
                "verified": True,
                "basis": "The Epic navigation criterion covers the same transition.",
                "current": {
                    "criterion": "epic-navigation",
                    "part": "whole",
                    "coverage": original["coverage"],
                },
                "original": {
                    field: original[field] for field in execution.UI_SLICE_FIELDS
                },
                "target": comparison["target"],
                "receipt": copy.deepcopy(original["receipt"]),
            },
        },
    }


@pytest.mark.parametrize(
    "reason", [None, "", "unknown", "Only the release note changed."]
)
def test_conditional_ui_no_impact_needs_a_concrete_reason(reason):
    result = execution.conditional_ui_review(
        target="candidate-b",
        basis_attempt="basis-1",
        slices=[],
        no_impact_reason=reason,
    )
    if reason == "Only the release note changed.":
        assert result["route"] == "not-applicable" and result["reason"] == reason
        assert result["gaps"] == []
    else:
        assert (
            result["route"] == "blocked" and result["gaps"][0]["state"] == "unverified"
        )


@pytest.mark.parametrize(
    "defect, comparison_reason",
    [
        ("unknown-impact", "unknown-impact"),
        ("changed-impact", "changed-impact"),
        ("stale-proof", "scope-proof-conflict"),
        ("unreadable-capture", "original-unverified"),
        ("non-independent", "original-ui-evidence-unestablished"),
        ("original-fail", "verified-unchanged-slice"),
        ("wrong-original-criterion", "coverage-mismatch"),
        ("wrong-flow", "original-ui-evidence-unestablished"),
        ("same-flow-different-requirement", "ui-slice-association-unverified"),
        ("missing-association", "ui-slice-association-unverified"),
        ("wrong-associated-receipt", "ui-slice-association-unverified"),
    ],
)
def test_conditional_ui_reuse_leaves_unsupported_slices_due(defect, comparison_reason):
    row = ui_slice()
    prior = row["prior"]
    if defect.endswith("-impact"):
        row["impact"] = defect.removesuffix("-impact")
    elif defect == "stale-proof":
        prior["unchanged"]["after"] = "previous"
    elif defect == "unreadable-capture":
        prior["original"]["verified"] = False
    elif defect == "non-independent":
        prior["independent"] = False
    elif defect == "original-fail":
        prior["original"].update(outcome="fail", exit_code=1)
    elif defect == "wrong-original-criterion":
        prior["comparison"]["criterion"] = row["criterion"]
    elif defect == "same-flow-different-requirement":
        row["criterion"] = "epic-accessibility"
    elif defect == "missing-association":
        del prior["association"]
    elif defect == "wrong-associated-receipt":
        prior["association"]["receipt"]["id"] = "other-observation"
    else:
        prior["comparison"]["coverage"] = "different-flow"
    result = execution.conditional_ui_review(
        target="candidate-b", basis_attempt="basis-1", slices=[row]
    )
    assert result["route"] == "blocked" and result["covered"] == []
    [gap] = result["gaps"]
    assert gap["state"] == "unverified"
    assert gap["reuse"]["reason"] == comparison_reason
    assert gap["reuse"]["original"] == prior["original"]


@pytest.mark.parametrize(
    "selection, problem",
    [
        ("reuse", None),
        ("assign", None),
        ("assign", "missing"),
        ("assign", "missing-assignment"),
        ("assign", "malformed-assignment"),
        ("assign", "not-ready"),
        ("assign", "unqualified"),
        ("assign", "reuse-claim"),
        ("assign", "author-alias"),
        ("reuse", "duplicate"),
        ("reuse", "foreign-work"),
        ("reuse", "foreign-session"),
        ("reuse", "earlier-action"),
        ("reuse", "stale-assignment-attempt"),
        ("reuse", "stale-assignment-target"),
    ],
)
def test_conditional_ui_uses_ready_independent_specialists(selection, problem):
    context = ui_context()
    reviewer = ui_reviewer(selection, context)
    observation = reviewer["claim"]["observation"]
    supplied = reviewer["assignment"]
    if problem == "missing":
        reviewer["claim"] = None
    elif problem == "missing-assignment":
        del reviewer["assignment"]
    elif problem == "malformed-assignment":
        supplied["procedure"]["native"]["current"] = None
    elif problem == "not-ready":
        observation["ready"] = False
    elif problem == "unqualified":
        reviewer["qualification_verified"] = False
    elif problem == "reuse-claim":
        reviewer["claim"]["specialist"] = {"selection": "reuse"}
    elif problem == "author-alias":
        reviewer["author_keys"] = {("runtime", observation["runtime_session"])}
    elif problem == "duplicate":
        reviewer["other_actors"] = [observation]
    elif problem == "foreign-work":
        supplied["work"]["task"] = "OTHER-TASK"
        for key in ("expected", "observation"):
            reviewer["claim"][key]["work_scope"]["task"] = "OTHER-TASK"
    elif problem == "foreign-session":
        supplied["procedure"]["native"]["session"]["id"] = "other-workflow"
        reviewer["claim"]["expected"]["workflow_session"] = "other-workflow"
    elif problem == "earlier-action":
        supplied["procedure"]["node"] = "earlier-ui-basis"
        supplied["procedure"]["native"]["current"]["node"]["graph_node_id"] = (
            "earlier-ui-basis"
        )
    elif problem == "stale-assignment-attempt":
        supplied["procedure"]["native"]["current"]["attempt"]["attempt_id"] = (
            "old-basis"
        )
    elif problem == "stale-assignment-target":
        supplied["target"]["candidate"] = "previous-target"
    result = execution.conditional_ui_review(
        target="candidate-b",
        basis_attempt="basis-1",
        slices=[
            {
                "criterion": "backend-visible-empty-state",
                "part": "whole",
                "coverage": "empty-list",
                "impact": "changed",
            }
        ],
        reviewer=reviewer,
        review_context=context,
        browser_available=True,
    )
    assert result["route"] == ("review" if problem is None else "blocked")
    assert result["gaps"][0]["reason"] == (
        "rendered-observation-due"
        if problem is None
        else "independent-ui-reviewer-unavailable"
    )


@pytest.mark.parametrize(
    "observation",
    [
        "pass",
        "missing",
        "failed",
        "failed-slice",
        "mixed-fresh",
        "stale-basis",
        "stale-attempt",
        "partial",
        "unresolved",
        "wrong-evidence-slice",
        "stale-evidence-target",
        "stale-evidence-attempt",
        "wrong-evidence-producer",
        "wrong-recorded-producer",
        "stale-review-assignment",
        "failed-no-browser",
        "no-browser",
    ],
)
def test_conditional_ui_reuses_original_task_slice_and_requires_current_epic_observation(
    observation,
):
    context = ui_context("epic-ui-review", "review-1", task=None)
    reviewer = ui_reviewer("reuse", context)
    reused = ui_slice()
    changed = {**reused, "coverage": "details-to-confirmation", "impact": "changed"}
    identity = {key: changed[key] for key in execution.UI_SLICE_FIELDS}
    capture = {
        "path": "captures/current-interaction.png",
        "media_type": "image/png",
        "sha256": "sha256:" + "c" * 64,
        "bytes": 42,
    }
    producer = reviewer["claim"]["observation"]["public_handle"]
    context["producer"] = producer
    resolved = {
        "state": "resolved",
        "slice": identity,
        "source": {
            **context,
            "producer": producer,
            "target": "candidate-b",
            "item_id": "capture",
            "value_digest": "sha256:" + "d" * 64,
        },
        "artifact": capture,
    }
    actual = {
        "target": "candidate-b",
        "basis_attempt": "basis-1",
        "attempt": "review-1",
        "producer": producer,
        "verified": True,
        "outcome": "pass",
        "receipt": {"id": "rendered-review", "sha256": "sha256:" + "b" * 64},
        "slices": [
            {
                **identity,
                "outcome": "pass",
                "evidence": [capture],
            }
        ],
    }
    slices = [reused, changed]
    if observation == "missing":
        actual = None
    elif observation in ("failed", "failed-no-browser"):
        actual["outcome"] = "fail"
        actual["slices"][0]["outcome"] = "fail"
    elif observation == "failed-slice":
        actual["slices"][0]["outcome"] = "fail"
    elif observation == "mixed-fresh":
        actual["outcome"] = "fail"
        failed = {**identity, "coverage": "payment-error"}
        missing = {**identity, "coverage": "payment-cancel"}
        unresolved = {**identity, "coverage": "payment-retry"}
        slices.extend(
            {**row, "impact": "changed"} for row in (failed, missing, unresolved)
        )
        actual["slices"].extend(
            [
                {**failed, "outcome": "fail"},
                {**unresolved, "outcome": "pass", "evidence": [capture]},
            ]
        )
    elif observation == "stale-basis":
        actual["basis_attempt"] = "prior-basis"
    elif observation == "stale-attempt":
        actual["attempt"] = "prior-review"
    elif observation == "partial":
        actual["slices"][0]["evidence"] = []
    elif observation == "unresolved":
        resolved["state"] = "missing"
    elif observation == "wrong-evidence-slice":
        resolved["slice"] = {**identity, "criterion": "epic-accessibility"}
    elif observation == "stale-evidence-target":
        resolved["source"]["target"] = "previous-target"
    elif observation == "stale-evidence-attempt":
        resolved["source"]["attempt_id"] = "previous-review"
    elif observation == "wrong-evidence-producer":
        resolved["source"]["producer"] = "other-reviewer"
    elif observation == "wrong-recorded-producer":
        context["producer"] = "other-reviewer"
    elif observation == "stale-review-assignment":
        reviewer["assignment"]["procedure"]["native"]["current"]["attempt"] = {
            "attempt_id": "earlier-review"
        }
    request = {"target": "candidate-b", "basis_attempt": "basis-1"}
    bypass = execution.conditional_ui_review(**request, slices=[reused])
    assert bypass["route"] == "reuse" and bypass["gaps"] == []
    result = execution.conditional_ui_review(
        **request,
        slices=slices,
        reviewer=reviewer,
        review_context=context,
        browser_available=observation not in {"no-browser", "failed-no-browser"},
        review_selected=True,
        review_attempt="review-1",
        review=actual,
        resolved_evidence=[resolved],
    )
    [entry] = [row for row in result["covered"] if row["source"] == "reuse"]
    assert entry["criterion"] == "epic-navigation"
    assert entry["reuse"]["original"] == reused["prior"]["original"]
    assert entry["reuse"]["covered"]["criterion"] == "task-navigation"
    assert entry["reuse"]["unchanged"] == reused["prior"]["unchanged"]
    assert entry["reuse"]["association"] == reused["prior"]["association"]
    assert result["review"] == actual
    if observation == "pass":
        assert result["route"] == "review" and not result["gaps"]
        assert result["covered"][1]["coverage"] == "details-to-confirmation"
        assert result["covered"][1]["source"] == "review"
    elif observation == "mixed-fresh":
        assert result["route"] == "blocked"
        assert [(row["coverage"], row["source"]) for row in result["covered"]] == [
            (reused["coverage"], "reuse"),
            (changed["coverage"], "review"),
        ]
        assert [
            (row["coverage"], row["state"], row["reason"]) for row in result["gaps"]
        ] == [
            ("payment-error", "unverified", "rendered-observation-failed"),
            (
                "payment-cancel",
                "unverified",
                "current-rendered-observation-unestablished",
            ),
            ("payment-retry", "unverified", "rendered-evidence-unresolved"),
        ]
    else:
        assert result["route"] == "blocked" and len(result["covered"]) == 1
        [gap] = result["gaps"]
        assert gap["coverage"] == "details-to-confirmation"
        assert gap["state"] == "unverified"
        assert gap["reason"] == (
            "rendered-observation-failed"
            if observation in {"failed", "failed-slice", "failed-no-browser"}
            else "rendered-browser-unavailable"
            if observation == "no-browser"
            else "independent-ui-reviewer-unavailable"
            if observation in {"wrong-recorded-producer", "stale-review-assignment"}
            else "current-rendered-observation-unestablished"
            if observation in {"missing", "stale-basis", "stale-attempt"}
            else "rendered-evidence-unresolved"
        )


@pytest.mark.parametrize(
    "outcome, exit_code", [("pass", 0), ("fail", 1), ("unverified", None)]
)
def test_evidence_reuse_preserves_exact_original_scope_and_outcome(outcome, exit_code):
    original, obligation = evidence_case()
    original.update(outcome=outcome, exit_code=exit_code)
    exact = execution.evidence_applicability(original, obligation)
    assert exact["applicable"] and exact["reason"] == "same-target"
    assert exact["original"] == original and exact["original"] is not original
    assert exact["covered"] == {
        "criterion": "foundations",
        "part": "whole",
        "coverage": "test-a",
    }
    assert exact["due"] == (None if outcome == "pass" else exact["covered"])

    obligation["target"] = "candidate-b"
    proof = {
        **exact["covered"],
        "receipt": original["receipt"],
        "before": "candidate-a",
        "after": "candidate-b",
        "verified": True,
        "basis": "The independently checked inputs for this coverage are unchanged.",
    }
    assert (
        execution.evidence_applicability(original, obligation, unchanged=proof)[
            "reason"
        ]
        == "target-mismatch"
    )
    original["policy"]["reuse"] = obligation["policy"]["reuse"] = "slice"
    carried = execution.evidence_applicability(original, obligation, unchanged=proof)
    assert carried["applicable"] and carried["reason"] == "verified-unchanged-slice"
    assert carried["covered"] == exact["covered"]
    assert carried["original"] == original and carried["due"] == exact["due"]
    remaining = execution.evidence_applicability(
        original, {**obligation, "coverage": "integration"}, unchanged=proof
    )
    assert (
        remaining["due"]["coverage"] == "integration" and remaining["covered"] is None
    )

    # Arguments, payloads and observed variable values are opaque.
    for record in (original, obligation):
        record.update(
            command=["unknown", ""],
            inputs={"test-a": "unknown"},
            environment={"cwd": "/fixture", "variables": {"LABEL": "unknown"}},
            dependencies={"runtime": [{"version": "3.11", "options": {}}]},
        )
    for context in ({}, {"dependencies": {}, "environment": {}, "inputs": {}}):
        original.update(context)
        obligation.update(context)
        opaque = execution.evidence_applicability(original, obligation, unchanged=proof)
        assert opaque["applicable"] and opaque["covered"] == exact["covered"]
        assert opaque["original"] == original and opaque["due"] == exact["due"]

    original["environment"] = obligation["environment"] = {"cwd": "unknown"}
    unresolved = execution.evidence_applicability(original, obligation, unchanged=proof)
    assert unresolved["reason"] == "context-incomplete"
    assert unresolved["missing_context"] == ["environment"]
    assert not unresolved["applicable"] and unresolved["covered"] is None
    assert unresolved["due"] == exact["covered"]
    assert unresolved["original"] == original


@pytest.mark.parametrize(
    "change, reason",
    [
        ({"target": "foreign"}, "target-mismatch"),
        ({"part": "different-part"}, "coverage-mismatch"),
        ({"coverage": "integration"}, "coverage-mismatch"),
        ({"command": ["python", "other"]}, "context-changed"),
        ({"inputs": {"test-a": "new-bytes"}}, "context-changed"),
        (
            {"dependencies": {"python": "3.12.0", "plugin": "version-a"}},
            "context-changed",
        ),
        (
            {"dependencies": {"python": "3.11.0", "plugin": "version-b"}},
            "context-changed",
        ),
        (
            {"environment": {"cwd": "/other", "variables": {"LC_ALL": "C"}}},
            "context-changed",
        ),
        ({"environment": None}, "context-incomplete"),
        ("unknown-producer", "context-incomplete"),
        ("unknown-dependency", "context-incomplete"),
        ("unknown-nested-dependency", "context-incomplete"),
        ("unknown-cwd", "context-incomplete"),
        ("unknown-nested-environment", "context-incomplete"),
        ("unknown-target", "context-incomplete"),
        ("unknown-target-slice", "context-incomplete"),
        ("unknown-task-plan", "context-incomplete"),
        ("unknown-epic-plan", "context-incomplete"),
        (
            {"attribution": {"producer": "other", "scope": "task-result"}},
            "context-changed",
        ),
        ({"impact": "unknown"}, "unknown-impact"),
        ({"impact": "changed"}, "changed-impact"),
        ({"policy": {"reuse": "exact", "mandatory": False}}, "policy-unestablished"),
        ("no-original", "original-unverified"),
        ("unverified-original", "original-unverified"),
        ("conflicting-outcome", "original-outcome-conflict"),
        ("fresh", "mandatory-freshness"),
        ("conflicting-proof", "scope-proof-conflict"),
        ("task-plan", "plan-changed"),
        ("epic-plan", "plan-changed"),
    ],
)
def test_evidence_reuse_leaves_changed_or_unverified_coverage_due(change, reason):
    original, obligation = evidence_case()
    proof = None
    if isinstance(change, dict):
        obligation.update(change)
    elif change == "no-original":
        original = None
    elif change == "unverified-original":
        original["verified"] = False
    elif change == "unknown-producer":
        original["attribution"]["producer"] = obligation["attribution"]["producer"] = (
            "unknown"
        )
    elif change == "unknown-dependency":
        original["dependencies"]["plugin"] = obligation["dependencies"]["plugin"] = (
            "unknown"
        )
    elif change == "unknown-nested-dependency":
        for record in (original, obligation):
            record["dependencies"]["plugin"] = {"installed": [{"digest": " Unknown "}]}
    elif change == "unknown-cwd":
        original["environment"]["cwd"] = obligation["environment"]["cwd"] = "unknown"
    elif change == "unknown-nested-environment":
        for record in (original, obligation):
            record["environment"]["runtime"] = {"identity": ["UNKNOWN"]}
    elif change == "unknown-target":
        original["target"] = obligation["target"] = " Unknown "
    elif change == "unknown-target-slice":
        original.update(target="unknown", outcome="fail", exit_code=1)
        original["policy"]["reuse"] = obligation["policy"]["reuse"] = "slice"
        proof = {
            **{
                key: original[key]
                for key in ("criterion", "part", "coverage", "receipt")
            },
            "verified": True,
            "before": original["target"],
            "after": obligation["target"],
            "basis": "The owner verified unchanged inputs for this coverage.",
        }
    elif change in ("unknown-task-plan", "unknown-epic-plan"):
        for record in (original, obligation):
            record["attribution"]["scope"] = change.removeprefix("unknown-")
            record["plan"] = " Unknown "
    elif change == "conflicting-outcome":
        original["exit_code"] = 1
    elif change == "fresh":
        original["policy"]["reuse"] = obligation["policy"]["reuse"] = "fresh"
    elif change == "conflicting-proof":
        proof = {
            **{
                key: original[key]
                for key in ("criterion", "part", "coverage", "receipt")
            },
            "verified": True,
            "before": original["target"],
            "after": "foreign",
            "basis": "A proof for a different candidate.",
        }
    else:
        original["attribution"]["scope"] = obligation["attribution"]["scope"] = change
        original["plan"], obligation["plan"] = "old-plan", "reworked-plan"
    result = execution.evidence_applicability(original, obligation, unchanged=proof)
    assert result["reason"] == reason
    assert not result["applicable"] and result["covered"] is None
    assert result["due"] == {
        key: obligation[key] for key in ("criterion", "part", "coverage")
    }
    assert result["original"] == original


@pytest.mark.parametrize("key", ["variables", "vars"])
@pytest.mark.parametrize("mode", ["exact", "slice"])
@pytest.mark.parametrize(
    "before, after, reason",
    [
        (None, None, "context-incomplete"),
        ("unknown", "unknown", "context-incomplete"),
        ([], [], "context-incomplete"),
        ([], {}, "context-incomplete"),
        ({}, "unknown", "context-incomplete"),
        ({}, {}, "applicable"),
        (
            {"LABEL": "unknown", "EMPTY": "", "UNSET": None},
            {"LABEL": "unknown", "EMPTY": "", "UNSET": None},
            "applicable",
        ),
        ({"LABEL": None}, {"LABEL": ""}, "context-changed"),
    ],
)
def test_evidence_reuse_validates_each_observed_variable_map(
    key, mode, before, after, reason
):
    original, obligation = evidence_case()
    proof = reuse_scope(original, obligation, mode)
    slice_key = {name: original[name] for name in ("criterion", "part", "coverage")}
    alias = "vars" if key == "variables" else "variables"

    for record, value in ((original, before), (obligation, after)):
        record["environment"] = {"cwd": "/fixture", alias: {}, key: value}
    result = execution.evidence_applicability(original, obligation, unchanged=proof)
    assert result["original"] == original
    if reason == "applicable":
        assert result["covered"] == slice_key and result["due"] is None
    else:
        assert result["reason"] == reason
        assert result["covered"] is None and result["due"] == slice_key
        if reason == "context-incomplete":
            assert result["missing_context"] == ["environment"]


def test_evidence_reuse_does_not_substitute_observed_variable_alias():
    original, obligation = evidence_case()
    original["environment"] = {"cwd": "/fixture", "variables": {}}
    obligation["environment"] = {"cwd": "/fixture", "vars": {}}
    result = execution.evidence_applicability(original, obligation)
    assert result["reason"] == "context-changed" and result["due"] is not None


def reuse_scope(original, obligation, mode):
    if mode == "exact":
        return None
    original["policy"]["reuse"] = obligation["policy"]["reuse"] = mode
    obligation["target"] = "candidate-b"
    return {
        **{key: original[key] for key in ("criterion", "part", "coverage", "receipt")},
        "verified": True,
        "before": original["target"],
        "after": obligation["target"],
        "basis": "The owner verified unchanged inputs for this coverage.",
    }


@pytest.mark.parametrize("mode", ["exact", "slice"])
@pytest.mark.parametrize("outcome, exit_code", [("pass", 0), ("fail", 1)])
def test_evidence_reuse_preserves_task199_known_unset_ruby_overrides(
    mode, outcome, exit_code
):
    original, obligation = evidence_case()
    # TASK-199's parser-only receipt records this dependency and environment shape.
    context = {
        "command": ["ruby", "-c", "tests/validate.rb"],
        "coverage": "Ruby parses the exact validator bytes",
        "inputs": {
            "tests/validate.rb": "3f940eee7f700d36c52fd38ab47582654205c612e44b66ce0f4fd7c436108210",
            "tests/support/local_references.rb": "e79c82dc42b887c9fd3cea403919f15543e6d6f3001357e9f109b0ccbcf9efde",
        },
        "dependencies": {
            "ruby": "ruby 3.3.10 (2025-10-23 revision 343ea05002) [arm64-darwin25]",
            "overrides": {"RUBYOPT": None, "RUBYLIB": None},
        },
        "environment": {
            "cwd": "/Volumes/RootKernel/RootKernel/aquarium/aquarium",
            "vars": {"PYTHONDONTWRITEBYTECODE": "1", "GIT_OPTIONAL_LOCKS": "0"},
        },
    }
    for record in (original, obligation):
        record.update(copy.deepcopy(context))
    original.update(outcome=outcome, exit_code=exit_code)
    proof = reuse_scope(original, obligation, mode)
    result = execution.evidence_applicability(original, obligation, unchanged=proof)
    assert result["reason"] == (
        "same-target" if mode == "exact" else "verified-unchanged-slice"
    )
    assert result["applicable"] and result["original"] == original
    slice_key = result["covered"]
    assert result["due"] == (None if outcome == "pass" else slice_key)

    for dependencies in (
        {"ruby": context["dependencies"]["ruby"]},
        {"ruby": context["dependencies"]["ruby"], "overrides": {}},
    ):
        for record in (original, obligation):
            record["dependencies"] = copy.deepcopy(dependencies)
        observed = execution.evidence_applicability(
            original, obligation, unchanged=proof
        )
        assert observed["covered"] == slice_key and observed["original"] == original
        assert observed["due"] == (None if outcome == "pass" else slice_key)

    for record in (original, obligation):
        record["dependencies"] = copy.deepcopy(context["dependencies"])
    for overrides, reason in (
        ({"RUBYLIB": None}, "context-changed"),
        ({"RUBYOPT": "-w", "RUBYLIB": None}, "context-changed"),
        ({"RUBYOPT": "", "RUBYLIB": None}, "context-incomplete"),
    ):
        obligation["dependencies"]["overrides"] = overrides
        changed = execution.evidence_applicability(
            original, obligation, unchanged=proof
        )
        assert changed["reason"] == reason
        assert not changed["applicable"] and changed["due"] == slice_key
        assert changed["original"] == original

    for unknown in (
        {"ruby": "unknown"},
        {"overrides": None},
        {"overrides": {"RUBYOPT": None, "RUBYLIB": None, "other": None}},
        {"extension": {"digest": None}},
    ):
        for record in (original, obligation):
            record["dependencies"] = {**context["dependencies"], **unknown}
        unresolved = execution.evidence_applicability(
            original, obligation, unchanged=proof
        )
        assert unresolved["reason"] == "context-incomplete"
        assert unresolved["missing_context"] == ["dependencies"]
        assert unresolved["covered"] is None and unresolved["due"] == slice_key
        assert unresolved["original"] == original


@pytest.mark.parametrize("mode", ["exact", "slice"])
@pytest.mark.parametrize("outcome, exit_code", [("pass", 0), ("fail", 1)])
@pytest.mark.parametrize("malformed", [[], ["-w"], "-w", None])
@pytest.mark.parametrize("side", ["original", "obligation", "both"])
def test_evidence_reuse_rejects_malformed_ruby_override_maps(
    mode, outcome, exit_code, malformed, side
):
    original, obligation = evidence_case()
    original.update(outcome=outcome, exit_code=exit_code)
    proof = reuse_scope(original, obligation, mode)
    for name, record in (("original", original), ("obligation", obligation)):
        record["dependencies"] = {
            "ruby": "ruby 3.3.10 (2025-10-23 revision 343ea05002) [arm64-darwin25]",
            "overrides": malformed if side in (name, "both") else {},
        }
    saved = copy.deepcopy(original)
    result = execution.evidence_applicability(original, obligation, unchanged=proof)
    assert result["reason"] == "context-incomplete"
    assert result["missing_context"] == ["dependencies"]
    assert not result["applicable"] and result["covered"] is None
    assert result["due"] == {
        key: obligation[key] for key in ("criterion", "part", "coverage")
    }
    assert result["original"] == original == saved


@pytest.mark.parametrize("kind", ["member", "correction", "conditional-closeout"])
def test_shared_acceptance_rejects_invalid_matching_pool_grants(kind):
    closeout = kind == "conditional-closeout"
    scope = {
        "owner": "aquarium:epic-handler",
        "epic": "EPIC-042",
        "task": None if closeout else "TASK-200",
        "kind": kind,
    }
    grant = {**scope, "id": "one-commit", "consumed": False}
    acceptance = {
        "decision": "approved",
        "source": "user" if closeout else "epic-delegation",
        "authority": "original accepted decision",
        "target": "candidate",
    }

    def check(accepted, selected, pool):
        return execution.require_exact_acceptance_grant(
            accepted, selected, pool, target="candidate", **scope, closeout=closeout
        )

    check(acceptance, grant, [copy.deepcopy(grant)])
    for wrong in (
        {"owner": "aquarium:epic-squad"},
        {"kind": "correction" if kind == "member" else "member"},
        {"consumed": True},
        {"epic": "EPIC-043"},
        {"task": "TASK-201"},
    ):
        selected = {**grant, **wrong}
        with pytest.raises(BundleError) as error:
            check(acceptance, selected, [copy.deepcopy(selected)])
        assert error.value.code == "authority-required"
    check(acceptance, grant, [grant, {**grant, "id": "earlier", "consumed": True}])
    for pool in (
        [],
        [grant, copy.deepcopy(grant)],
        [grant, {**grant, "consumed": True}],
        [{**grant, "owner": "aquarium:epic-squad"}, grant],
        [{**grant, "consumed": True}],
    ):
        with pytest.raises(BundleError) as error:
            check(acceptance, grant, pool)
        assert error.value.code == "authority-required"
    with pytest.raises(BundleError) as error:
        check({**acceptance, "target": "stale"}, grant, [copy.deepcopy(grant)])
    assert error.value.code == "authority-required"
    if closeout:
        with pytest.raises(BundleError, match="actual user acceptance"):
            check(
                {**acceptance, "source": "epic-delegation"},
                grant,
                [copy.deepcopy(grant)],
            )
        with pytest.raises(BundleError) as error:
            check({**acceptance, "authority": ""}, grant, [copy.deepcopy(grant)])
        assert error.value.code == "authority-required"


def handler_case(repository, kind):
    owner = "aquarium:epic-handler"
    candidate = sha256(b"exact Handler diff")
    closeout = kind == "epic-closeout"
    work = {
        "repository": str(repository.resolve()),
        "roadmap": "docs/roadmap/README.md",
        "epic": "EPIC-042",
        "task": None if closeout else "TASK-200",
        "workflow_owner": owner,
        "requirement_sources": [{"id": "original", "sha256": sha256(b"original")}],
    }
    grant = {
        "id": "one-commit",
        "owner": owner,
        "epic": work["epic"],
        "task": work["task"],
        "kind": execution.EPIC_COMMIT_GRANT_KINDS[kind],
        "consumed": False,
    }
    assignment = {
        "schema": "aquarium.assignment/v3",
        "purpose": "Handler work",
        "checkpoint": "accept-work",
        "role": "executor",
        "work": work,
        "target": {"procedure_plan": {"entrypoint": "epic-handler"}},
        "authority": {
            "allowed": [],
            "excluded": [],
            "commit_grants": [copy.deepcopy(grant)],
        },
        "procedure": {"session": "handler-session"},
        "native": {"harness": "Codex"},
        "instructions": "Carry the approved Handler context.",
        "deliverables": ["Exact candidate"],
        "success_criteria": ["Complete current work"],
        "evidence": [],
        "gaps": [],
    }
    context = {
        "assignment": assignment,
        "work_unit_kind": kind,
        "authors": ["writer", "diagnosis-author"],
        "candidate": candidate,
        "paths": ["owned.txt"],
        "assessment_basis": {
            "work_unit_kind": kind,
            "candidate": candidate,
            "roles": {},
        },
        "assessment_assignments": {},
    }
    acceptance = {
        "target": candidate,
        "source": "user" if closeout else "epic-delegation",
        "authority": "original current acceptance reference",
        "decision": "approved",
    }
    origin = {key: work[key] for key in ("repository", "roadmap", "epic", "task")}
    origin.update(
        {"workflow-owner": owner, "candidate": candidate, "paths": ["owned.txt"]}
    )
    reports = {}
    scopes = (
        ("affected-result", "affected-epic")
        if closeout or kind == "validation-remediation"
        else ("task-result", "epic-contribution")
    )
    for role, scope, producer in zip(
        ("Task Evaluator", "Epic Evaluator"), scopes, ("te", "ee"), strict=True
    ):
        original = {
            **copy.deepcopy(assignment),
            "role": "evaluator",
            "work": {**work, "display_role": role, "assignment_scope": scope},
            "target": {"candidate": candidate},
            "authority": {"effects": [], "allowed": ["Read"], "excluded": ["Mutate"]},
            "checkpoint": "assess-" + scope,
            "procedure": {
                "session": "handler-session",
                "attempt": "attempt-" + producer,
            },
        }
        rows = [{"id": "current", "state": "met", "evidence": ["original-check"]}]
        global_rows = copy.deepcopy(rows)
        if not closeout:
            global_rows.append(
                {
                    "id": "future",
                    "state": "unverified",
                    "reason": "Epic validation is later",
                }
            )
        context["assessment_assignments"][role] = {
            "assignment": original,
            "producer": producer,
        }
        context["assessment_basis"]["roles"][role] = {
            "scope": scope,
            "checkpoint": original["checkpoint"],
            "criteria": [
                {
                    "criterion": "current",
                    "part": "whole",
                    "due": [
                        {"clause": "Verify current work", "basis": "Current result"}
                    ],
                }
            ],
        }
        if not closeout:
            context["assessment_basis"]["roles"][role]["criteria"].append(
                {
                    "criterion": "future",
                    "part": "whole",
                    "gates": [
                        {"clause": "Integrate the Epic", "basis": "Later validation"}
                    ],
                }
            )
        reports[role] = {
            "schema": "aquarium.evaluator-assessment/v3",
            "assignment": copy.deepcopy(original),
            **{
                key: copy.deepcopy(original[key])
                for key in ("work", "target", "authority", "procedure", "checkpoint")
            },
            "native": {"public_handle": producer, "harness": "Codex"},
            "applicability": {
                "status": "current",
                "target": candidate,
                "basis": "Exact candidate inputs",
            },
            "evidence": ["original-check"],
            "gaps": [],
            "criteria": global_rows,
            "verdict": "pass" if closeout else "evidence-needed",
            "checkpoint_result": "pass",
            "checkpoint_assessment": {
                "phase": scope,
                "state": "met",
                "criteria": rows,
                "basis": "Independent current source and evidence read",
            },
        }
    return context, origin, acceptance, grant, reports


def handler_report_references(repository, reports):
    result = {}
    for role, report in reports.items():
        data = json.dumps(report).encode()
        path = repository / (role + ".json")
        path.write_bytes(data)
        result[role] = {"path": path.name, "sha256": sha256(data), "bytes": len(data)}
    return result


@pytest.mark.parametrize(
    "failure",
    [
        None,
        "referenced-assignment",
        "without-te",
        "without-ee",
        "swapped-scope",
        "stale-candidate",
        "moved-attempt",
        "wrong-source",
        "wrong-handle",
        "author",
        "same-producer",
        "summary",
        "omitted-row",
        "missing-applicability",
        "stale-applicability-text",
        "unverified-applicability-list",
        "implicit-applicability-target",
        "failed-checkpoint",
        "negative-row",
        "open-finding",
        "missing-assignment",
        "changed-bytes",
    ],
)
def test_handler_acceptance_requires_complete_attributed_te_ee_receipts(
    tmp_path, failure
):
    context, origin, acceptance, grant, reports = handler_case(tmp_path, "member-task")
    te, ee = "Task Evaluator", "Epic Evaluator"
    report = reports[te]
    if failure == "referenced-assignment":
        original = tmp_path / "assignment.json"
        data = json.dumps(report["assignment"]).encode()
        original.write_bytes(data)
        report["assignment"] = {
            "path": original.name,
            "sha256": sha256(data),
            "bytes": len(data),
        }
    elif failure == "without-te":
        reports.pop(te)
    elif failure == "without-ee":
        reports.pop(ee)
    elif failure == "swapped-scope":
        report["work"]["assignment_scope"] = reports[ee]["work"]["assignment_scope"]
    elif failure == "stale-candidate":
        report["target"]["candidate"] = "old"
    elif failure == "moved-attempt":
        report["procedure"]["attempt"] = "previous-attempt"
    elif failure == "wrong-source":
        report["work"]["requirement_sources"] = [{"id": "other"}]
    elif failure == "wrong-handle":
        report["native"]["public_handle"] = "unknown"
    elif failure in {"author", "same-producer"}:
        producer = "diagnosis-author" if failure == "author" else "ee"
        report["native"]["public_handle"] = producer
        context["assessment_assignments"][te]["producer"] = producer
    elif failure == "summary":
        reports[te] = {"verdict": "pass"}
    elif failure == "omitted-row":
        report["criteria"].pop()
    elif failure == "missing-applicability":
        report.pop("applicability")
    elif failure == "stale-applicability-text":
        report["applicability"] = "stale for this candidate"
    elif failure == "unverified-applicability-list":
        report["applicability"] = [{"status": "unverified", "target": "old"}]
    elif failure == "implicit-applicability-target":
        report["applicability"].pop("target")
    elif failure == "failed-checkpoint":
        report["checkpoint_result"] = "fail"
    elif failure == "negative-row":
        report["criteria"][0]["state"] = "unmet"
    elif failure == "open-finding":
        report["findings"] = [{"id": "current-blocker", "blocking": True}]
    elif failure == "missing-assignment":
        report.pop("assignment")
    references = handler_report_references(tmp_path, reports)
    if failure == "changed-bytes":
        (tmp_path / references[te]["path"]).write_text("{}")

    def consume():
        return execution.handler_acceptance(
            tmp_path,
            context,
            change_origin=origin,
            assessments=references,
            acceptance=acceptance,
            grant=grant,
        )

    if failure not in (None, "referenced-assignment"):
        with pytest.raises(BundleError):
            consume()
    else:
        before = copy.deepcopy(
            (context, origin, acceptance, grant, reports, references)
        )
        files_before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
        result = consume()
        assert result["effects"] == []
        assert result["assessments"] == {
            role: {"reference": references[role], "report": original}
            for role, original in reports.items()
        }
        assert (context, origin, acceptance, grant, reports, references) == before
        assert {
            path.name: path.read_bytes() for path in tmp_path.iterdir()
        } == files_before


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "other-report",
        "other-target",
        "other-producer",
        "other-scope",
        "stale-status",
        "explicit-refusal",
        "explicit-list-refusal",
        "stale-original-text",
        "inapplicable-original-text",
        "opaque-original-mapping",
        "opaque-original-list",
        "incomplete-affirmative-with-note",
        "incomplete-affirmative",
        "complete-affirmative-with-note",
        "affirmative-list-entry",
        "complete-affirmative",
    ],
)
@pytest.mark.parametrize(
    "original",
    [None, "  ", [{"scope": "epic-contribution"}]],
)
def test_handler_applicability_requires_attributed_exact_proof(
    tmp_path, original, fault
):
    role = "Epic Evaluator"
    context, origin, acceptance, grant, reports = handler_case(tmp_path, "member-task")
    report = reports[role]
    report["applicability"] = original
    if fault == "explicit-refusal":
        report["applicability"] = {"status": "stale", "target": origin["candidate"]}
    elif fault == "explicit-list-refusal":
        report["applicability"] = [{"status": "unverified", "target": "old"}]
    elif fault == "stale-original-text":
        report["applicability"] = "stale for this candidate"
    elif fault == "inapplicable-original-text":
        report["applicability"] = "This assessment does not apply."
    elif fault == "opaque-original-mapping":
        report["applicability"] = {"note": "This assessment does not apply."}
    elif fault == "opaque-original-list":
        report["applicability"] = ["stale for this candidate"]
    elif fault == "incomplete-affirmative-with-note":
        report["applicability"] = {
            "status": "current",
            "note": "stale for this candidate",
        }
    elif fault == "incomplete-affirmative":
        report["applicability"] = {"status": "current"}
    elif fault in {
        "complete-affirmative-with-note",
        "affirmative-list-entry",
        "complete-affirmative",
    }:
        complete = {
            "status": "current",
            "target": origin["candidate"],
            "basis": "Exact candidate inputs",
            "producer": "ee",
            "scope": "epic-contribution",
        }
        if fault == "complete-affirmative-with-note":
            complete["note"] = "stale for this candidate"
        report["applicability"] = (
            [complete] if fault == "affirmative-list-entry" else complete
        )
    refs = handler_report_references(tmp_path, reports)
    proof = {
        "status": "current",
        "target": origin["candidate"],
        "producer": "ee",
        "scope": "epic-contribution",
        "report_sha256": refs[role]["sha256"],
        "basis": "Corroborated exact original candidate and check inputs",
    }
    faults = {
        "other-report": ("report_sha256", sha256(b"unrelated report")),
        "other-target": ("target", "old"),
        "other-producer": ("producer", "te"),
        "other-scope": ("scope", "task-result"),
        "stale-status": ("status", "unverified"),
    }
    if fault in faults:
        field, incorrect = faults[fault]
        proof[field] = incorrect
    refs[role]["applicability_evidence"] = handler_report_references(
        tmp_path, {"verified applicability": proof}
    )["verified applicability"]

    def consume():
        return execution.handler_acceptance(
            tmp_path,
            context,
            change_origin=origin,
            assessments=refs,
            acceptance=acceptance,
            grant=grant,
        )

    if fault in (None, "complete-affirmative"):
        assert consume()["assessments"][role] == {
            "reference": refs[role],
            "report": report,
        }
    else:
        with pytest.raises(BundleError, match="current applicability"):
            consume()


@pytest.mark.parametrize("kind", ["validation-remediation", "epic-closeout"])
@pytest.mark.parametrize(
    "fault",
    [
        "wrong-result-scope",
        "plan-purpose",
        "wrong-checkpoint",
        "missing-basis",
        "missing-role",
        "foreign-basis",
        "stale-basis",
    ],
)
def test_handler_requires_scope_selected_independently_of_seat_and_report(
    tmp_path, kind, fault
):
    role = "Epic Evaluator"
    context, origin, acceptance, grant, reports = handler_case(tmp_path, kind)
    basis = context["assessment_basis"]["roles"][role]
    original = context["assessment_assignments"][role]["assignment"]
    if fault == "missing-basis":
        context.pop("assessment_basis")
    elif fault == "missing-role":
        context["assessment_basis"]["roles"].pop(role)
    elif fault == "foreign-basis":
        context["assessment_basis"]["work_unit_kind"] = "member-task"
    elif fault == "stale-basis":
        context["assessment_basis"]["candidate"] = "old"
    elif fault == "wrong-checkpoint":
        original["checkpoint"] = reports[role]["checkpoint"] = "old-result-checkpoint"
    else:
        wrong = "epic-plan" if fault == "plan-purpose" else "task-result"
        original["work"]["assignment_scope"] = reports[role]["work"][
            "assignment_scope"
        ] = wrong
        reports[role]["checkpoint_assessment"]["phase"] = wrong
        if fault == "plan-purpose":
            basis["scope"] = wrong
    reports[role]["assignment"] = copy.deepcopy(original)
    with pytest.raises(BundleError):
        execution.handler_acceptance(
            tmp_path,
            context,
            change_origin=origin,
            assessments=handler_report_references(tmp_path, reports),
            acceptance=acceptance,
            grant=grant,
        )


@pytest.mark.parametrize("scoped_metadata", [False, True])
@pytest.mark.parametrize(
    "fault",
    [
        None,
        "global-negative",
        "scope-subset",
        "missing-criterion",
        "wrong-scope",
        "non-passing-checkpoint",
    ],
)
def test_handler_closeout_requires_whole_current_pass_with_or_without_checkpoint(
    tmp_path, scoped_metadata, fault
):
    role = "Epic Evaluator"
    context, origin, acceptance, grant, reports = handler_case(
        tmp_path, "epic-closeout"
    )
    report = reports[role]
    if not scoped_metadata:
        report.pop("checkpoint_assessment")
        report.pop("checkpoint_result")
    if fault in {"global-negative", "scope-subset", "missing-criterion"}:
        context["assessment_basis"]["roles"][role]["criteria"].append(
            {
                "criterion": "integration",
                "part": "whole",
                "gates": [{"clause": "Verify integration", "basis": "Epic gate"}],
            }
        )
        if fault != "missing-criterion":
            report["criteria"].append(
                {"id": "integration", "state": "met", "basis": "Qualified integration"}
            )
        if fault == "global-negative":
            report["criteria"][-1].update(
                state="unverified", reason="Integration is still due"
            )
            report["verdict"] = "evidence-needed"
    elif fault == "wrong-scope":
        assignment = context["assessment_assignments"][role]["assignment"]
        assignment["work"]["assignment_scope"] = report["work"]["assignment_scope"] = (
            "epic-plan"
        )
        report["assignment"] = copy.deepcopy(assignment)
    elif fault == "non-passing-checkpoint":
        report["checkpoint_result"] = "inconclusive"

    def consume():
        return execution.handler_acceptance(
            tmp_path,
            context,
            change_origin=origin,
            assessments=handler_report_references(tmp_path, reports),
            acceptance=acceptance,
            grant=grant,
        )

    if fault is None:
        assert consume()["acceptance"]["source"] == "user"
    else:
        with pytest.raises(BundleError):
            consume()


@pytest.mark.parametrize("state", ["unmet", "unverified"])
@pytest.mark.parametrize(
    "fault",
    [
        None,
        "missing-designation",
        "missing-original-reason",
        "undeclared-gap",
        "undeclared-finding",
        "wrong-future-part",
        "current-gap",
        "missing-finding",
        "current-blocker",
        "global-current-defect",
        "scoped-defect",
        "unsupported-scoped-pass",
        "missing-global-attribution",
        "global-scope-current",
        "global-scope-missing",
        "global-clause-missing",
        "global-clause-wrong",
        "global-clause-unselected",
    ],
)
def test_handler_preserves_attributed_future_obligations_on_same_criterion(
    tmp_path, fault, state
):
    role = "Epic Evaluator"
    context, origin, acceptance, grant, reports = handler_case(tmp_path, "member-task")
    basis = context["assessment_basis"]["roles"][role]
    basis["criteria"] = [
        {
            **basis["criteria"][0],
            "later": [
                {"clause": "Run installed Validation", "basis": "Later Epic gate"},
                {"clause": "Record Epic acceptance", "basis": "Later user decision"},
            ],
            "global_future_clause": "Run installed Validation",
        }
    ]
    basis["future_findings"] = {"installed-validation": ["current", "whole"]}
    basis["future_gaps"] = {"missing-installation": ["current", "whole"]}
    report = reports[role]
    report["criteria"] = [
        {
            "id": "current",
            "state": state,
            "scope": "future",
            "global_future_clause": "Run installed Validation",
            "applicability": "Current work is verified. Installed Validation is still due.",
            "evidence": ["original-check"],
        }
    ]
    row = {
        "scope": "future",
        "basis": "Installed Validation still belongs to the Epic gate",
    }
    report["gaps"] = [{"id": "missing-installation", **row}]
    report["findings"] = [{"id": "installed-validation", **row, "required": True}]
    report["verdict"] = "rework"
    if fault == "missing-designation":
        basis["criteria"][0].pop("later")
    elif fault == "missing-original-reason":
        report["criteria"][0].pop("applicability")
    elif fault == "undeclared-gap":
        basis["future_gaps"].clear()
    elif fault == "undeclared-finding":
        basis["future_findings"].clear()
    elif fault == "wrong-future-part":
        basis["future_gaps"]["missing-installation"] = ["unrelated", "whole"]
    elif fault == "current-gap":
        report["gaps"][0]["scope"] = "current"
    elif fault == "missing-finding":
        report["findings"].clear()
    elif fault == "current-blocker":
        report["findings"].append({"id": "current-defect", "blocking": True})
    elif fault == "global-current-defect":
        report["criteria"][0].update(
            scope="current", applicability="A current requirement failed"
        )
    elif fault == "missing-global-attribution":
        basis["criteria"][0].pop("global_future_clause")
    elif fault == "global-scope-current":
        report["criteria"][0]["scope"] = "current"
    elif fault == "global-scope-missing":
        report["criteria"][0].pop("scope")
    elif fault == "global-clause-missing":
        report["criteria"][0].pop("global_future_clause")
    elif fault == "global-clause-wrong":
        report["criteria"][0]["global_future_clause"] = "Verify current work"
    elif fault == "global-clause-unselected":
        report["criteria"][0]["global_future_clause"] = "Record Epic acceptance"
    elif fault == "scoped-defect":
        report["checkpoint_assessment"]["criteria"][0]["state"] = "unmet"
    elif fault == "unsupported-scoped-pass":
        report["checkpoint_assessment"]["criteria"][0].pop("evidence")

    def consume():
        return execution.handler_acceptance(
            tmp_path,
            context,
            change_origin=origin,
            assessments=handler_report_references(tmp_path, reports),
            acceptance=acceptance,
            grant=grant,
        )

    if fault is None:
        assert consume()["assessments"][role]["report"] == report
    else:
        with pytest.raises(BundleError):
            consume()


@pytest.mark.parametrize(
    "kind",
    [
        "member-task",
        "pre-validation-remediation",
        "validation-remediation",
        "epic-closeout",
    ],
)
def test_handler_change_origin_preserves_non_squad_commit_attribution(tmp_path, kind):
    context, origin, acceptance, grant, reports = handler_case(tmp_path, kind)
    references = handler_report_references(tmp_path, reports)

    def consume(verified_origin, decision=acceptance, selected=grant):
        return execution.handler_acceptance(
            tmp_path,
            context,
            change_origin=verified_origin,
            assessments=references,
            acceptance=decision,
            grant=selected,
        )

    result = consume(origin)
    assert result["change-origin"] == origin
    assert result["accepted_target"] == origin["candidate"]
    assert (
        result["workflow_owner"] == origin["workflow-owner"] == "aquarium:epic-handler"
    )
    assert result["grant"] == grant and result["grant"]["consumed"] is False
    for wrong in (
        {"workflow-owner": "aquarium:epic-squad"},
        {"candidate": "old"},
        {"paths": ["other"]},
    ):
        with pytest.raises(BundleError) as error:
            consume({**origin, **wrong})
        assert error.value.code == "incompatible"
    fake_grant = {**grant, "owner": "aquarium:epic-squad"}
    context["assignment"]["authority"]["commit_grants"] = [fake_grant]
    with pytest.raises(BundleError) as error:
        consume(origin, selected=fake_grant)
    assert error.value.code == "authority-required"
    context["assignment"]["authority"]["commit_grants"] = [grant]
    if kind == "epic-closeout":
        with pytest.raises(BundleError, match="actual user acceptance"):
            consume(origin, decision={**acceptance, "source": "epic-delegation"})
    message = (
        "[INT] Preserve original workflow attribution\n\n"
        f"Aquarium-Workflow: {result['change-origin']['workflow-owner']}\n"
        f"Aquarium-Epic: {result['work']['epic']}\n"
        f"Aquarium-Task: {result['work']['task'] or 'none'}\n"
    )
    parsed = subprocess.run(
        ["git", "interpret-trailers", "--parse"],
        cwd=tmp_path,
        input=message,
        capture_output=True,
        text=True,
        check=True,
    )
    assert parsed.stdout.splitlines() == [
        "Aquarium-Workflow: aquarium:epic-handler",
        "Aquarium-Epic: EPIC-042",
        "Aquarium-Task: " + ("none" if kind == "epic-closeout" else "TASK-200"),
    ]
    assert not (tmp_path / ".git").exists()


@pytest.mark.parametrize(
    "operation,capabilities,route,expected",
    [
        ("task-commit", (), None, ["task-commit"]),
        ("release-qa", (), None, ["release-qa"]),
        ("goal-evaluator", (), None, ["goal-evaluator"]),
        ("document-update", (), None, ["document-update"]),
        ("task-document", (), None, []),
        (
            None,
            ("aquarium.goal.phase-assessment/v2",),
            "not-required",
            ["goal-evaluator"],
        ),
        ("technical-review", (), "mulgae", ["use-mulgae"]),
        ("technical-review", (), "herdr", ["herdr-review"]),
        ("technical-review", (), "subagent-review", ["subagent-review"]),
        ("technical-review", (), "not-required", []),
        ("technical-review", (), "waived", []),
        ("unknown", ("unknown",), None, []),
    ],
)
def test_capability_skill_lookup_is_due_action_and_route_scoped(
    operation, capabilities, route, expected
):
    action = {"type": "action"}
    options = {
        "capabilities": [{"signature": signature} for signature in capabilities],
        "due_operations": [operation] if operation else [],
        "review_route": route,
    }
    assert execution.capability_skills(action, **options) == expected
    assert execution.capability_skills({"type": "decision"}, **options) == []
    assert execution.capability_skills(None, **options) == []
    assert execution.capability_skills(action, review_route=route) == []


@pytest.mark.parametrize("route", [None, "", "independent-review", "unknown", []])
def test_capability_skill_lookup_refuses_due_unavailable_review_route(route):
    with pytest.raises(BundleError) as error:
        execution.capability_skills(
            {"type": "action"}, due_operations=["technical-review"], review_route=route
        )
    assert error.value.code == "route-unavailable"
    assert execution.capability_skills({"type": "action"}, review_route=route) == []


@pytest.fixture
def archived_finalization(tmp_path):
    """A preserved v2 checkpoint for read-only tests of original report proofs."""
    from adaptive_preparation import requirements
    from test_adaptive_qualification_unit import known
    from test_adaptive_suitability_unit import assignment

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    value = assignment(tmp_path, mode="prepare")
    value["work"].update(repository=str(tmp_path), epic="EPIC-050", task="TASK-237")
    value["target"]["prepared_definition"] = {
        "coverage_plan": {"criteria": requirements(tmp_path, value), "coverage": []}
    }
    _, binding = known("task")
    qualification = {"assignment": value}
    observation = {
        "status": {
            "procedure": copy.deepcopy(binding["procedure"]),
            "session": {"id": str(uuid.uuid4()), "lifecycle": "running", "revision": 5},
            "current": {
                "node": {"graph_node_id": "closeout"},
                "attempt": {"attempt_id": "a"},
            },
            "goal_revision": 1,
        },
        "guidance": {"node": {"graph_node_id": "closeout"}, "readback": []},
        "active_items": [],
    }
    client = Oracle(tmp_path)
    client.health = lambda: copy.deepcopy(observation)
    return tmp_path, qualification, client, observation, {"binding": binding}


def read_archived_finalization(case):
    from adaptive_finalization import (
        finalization_observation,
        finalization_sources,
        selected_assessment,
    )
    from adaptive_suitability import current_basis

    repository, qualification, client, _, retained = case
    recovery = qualification["finalization_recovery"]
    current = finalization_observation(client, client.health())
    reader, report = finalization_sources(
        repository, qualification["assignment"], recovery, current
    )
    selected_assessment(retained["binding"], recovery, report)
    current_basis(
        repository, qualification["assignment"], in_session=True, source_reader=reader
    )
    return reader, report


@pytest.fixture
def task_context(tmp_path):
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    client, invocation, state, retained = retained_pair_case(
        tmp_path, "task", "task", "task-handler"
    )

    def inspect(part=None, node=None, session=None):
        if part is not None:
            observe_placement(state, retained, part, node)
        return execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint="task-handler",
            qualification=invocation,
            client=client,
            session=session,
        )

    return inspect, invocation, state, retained


def test_current_executor_mapping_preserves_original_authority_and_sources(
    task_context,
):
    inspect, invocation, _, retained = task_context
    original = copy.deepcopy(invocation)
    result = inspect("group", "implement")
    assert result["status"] == "active"
    assert result["expected"]["operation"]["node"] == "group/implement"
    assert result["operation"]["role"] == "executor"
    assert "work" in retained["binding"]["nodes"]["group"]["implement"]["effects"]
    assert invocation == original
    assert all(row.get("requires_authority") is True for row in result["affordances"])


@pytest.mark.parametrize("lifecycle", ["prepared", "completed", "cancelled"])
def test_lifecycle_only_never_claims_achievement_or_dispatches(task_context, lifecycle):
    inspect, _, state, _ = task_context
    state.update(lifecycle=lifecycle, lifecycle_guidance={})
    result = inspect()
    assert result["status"] == lifecycle
    assert result["operation"] is None
    assert result["goal"] is None
    assert result["affordances"] == []


def test_running_nonbootstrap_evaluator_uses_actual_mapping_and_report_only_scope(
    task_context,
):
    inspect, invocation, _, retained = task_context
    before = copy.deepcopy(invocation)
    result = inspect("group", "assess-verification")
    assert result["operation"]["role"] == "evaluator"
    assert retained["binding"]["nodes"]["group"]["assess-verification"]["effects"] == [
        "assessment"
    ]
    assert invocation == before
    assert all("effect" not in row for row in result["affordances"])


@pytest.mark.parametrize(
    "part,node",
    [
        ("base", "record-outcome"),
        ("base", "approve-closeout"),
        ("group", "review"),
        ("group", "decide-review"),
        ("base", "closeout"),
    ],
)
def test_native_decisions_review_and_finalization_remain_coordinator_owned(
    task_context, part, node
):
    inspect, invocation, _, _ = task_context
    result = inspect(part, node)
    assert result["operation"]["role"] == "coordinator"
    assert result["expected"]["operation"]["node"] == f"{part}/{node}"
    assert invocation["assignment"]["authority"]["review"]["route"] == "herdr"
    assert all("effect" not in row for row in result["affordances"])


@pytest.mark.parametrize(
    "family,name,entrypoint",
    [
        ("task", "task", "task-handler"),
        ("goal", "goal", "epic-handler"),
        ("goal", "epic-squad-goal", "epic-squad"),
        ("validation", "validation", "epic-validator"),
        ("design", "design", "new-feature"),
        ("design", "design", "new-project"),
        ("design", "design", "refactor"),
        ("diagnosis", "war-room", "war-room"),
    ],
)
def test_retired_review_route_stops_before_native_observation(
    tmp_path, family, name, entrypoint
):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, invocation, _, _ = retained_pair_case(tmp_path, family, name, entrypoint)
    invocation["assignment"]["authority"]["review"]["route"] = "independent-review"
    with pytest.raises(BundleError) as error:
        execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint=entrypoint,
            qualification=invocation,
            client=client,
        )
    assert error.value.code == "route-unavailable"
    assert client.health_calls == 0
    assert not (tmp_path / ".podway/runtime").exists()


def test_subagent_runtime_preserves_primary_review_ownership(task_context):
    inspect, invocation, _, _ = task_context
    invocation["assignment"]["authority"]["review"]["route"] = "subagent-review"
    result = inspect("group", "review")
    assert result["operation"]["role"] == "coordinator"
    assert result["expected"]["operation"]["node"] == "group/review"
    assert invocation["assignment"]["authority"]["review"]["route"] == "subagent-review"


@pytest.mark.parametrize("scenario", ["bookkeeping", "mapped-history"])
def test_custom_review_fields_survive_suitability_admission_and_executor_resume(
    tmp_path, scenario
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    client, invocation, state, retained = scoped_semantic_case(
        tmp_path, review_field=scenario
    )
    node = "record-original-scope"
    observe_placement(state, retained, "group", node)
    field = "review-route" if scenario == "bookkeeping" else "prior-review-route"
    choice = "example-a" if scenario == "bookkeeping" else "independent-review"
    current = state["guidance"]["definition"]
    [item] = [row for row in current["items"] if row["id"] == field]
    assert choice in item["choices"]
    state["items"] = [{"item_id": field, "value": {"kind": "choice", "value": choice}}]
    original = copy.deepcopy(invocation)
    result = execution.execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=invocation,
        client=client,
        route="subagent-review",
    )
    assert result["status"] == "active"
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["expected"]["operation"]["node"] == f"group/{node}"
    assert result["operation"]["role"] == "executor"
    assert result["items"] == state["items"]
    assert invocation == original
    with pytest.raises(BundleError, match="invocation differs") as error:
        execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint="task-handler",
            qualification=invocation,
            client=client,
            route="independent-review",
        )
    assert error.value.code == "incompatible"


def test_retained_reference_plan_and_review_keep_their_leaf_owners(tmp_path):
    from test_adaptive_preparation_unit import assignment
    from test_adaptive_qualification_unit import known

    document, binding = known("task")
    value = assignment(tmp_path)
    for definition, expected in (
        ("plan-record", "task-plan"),
        ("review-record", "task-review"),
    ):
        node = next(
            row["id"] for row in document["graph"]["nodes"] if row["use"] == definition
        )
        assert execution.phase_skills(document, binding, value, node) == [expected]


@pytest.mark.parametrize("lifecycle", ["running", "completed"])
def test_verified_commit_survives_finalization_recovery_without_new_dispatch(
    task_context, lifecycle
):
    inspect, qualification, observation, _ = task_context
    pending = [
        {"kind": "verified-commit", "commit": "a" * 40, "remaining": "finalization"}
    ]
    qualification["v3_runtime"]["pending_operations"] = pending
    observation.update(lifecycle=lifecycle, lifecycle_guidance={})
    before = copy.deepcopy(qualification)
    view = inspect() if lifecycle == "completed" else inspect("base", "closeout")
    assert view["lifecycle"] == lifecycle
    assert view["expected"]["cursor"] == observation["cursor"]
    assert not any(row.get("effect") == "commit" for row in view["affordances"])
    assert qualification == before


@pytest.mark.parametrize(
    "change,code",
    [
        ("session", "stale-observation"),
        ("node", "not-established"),
        ("missing", "missing-session"),
        ("binding", "missing"),
    ],
)
def test_recovery_stops_without_guessed_work_or_replacement(tmp_path, change, code):
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    client, invocation, observation, result = retained_pair_case(
        tmp_path,
        "task",
        "task",
        "task-handler",
    )
    session = observation["cursor"]["session"]
    if change == "session":
        session = str(uuid.uuid4())
    elif change == "node":
        observe_placement(observation, result, "group", "implement")
        observation["cursor"]["attempt"]["node"] = "other-node"
    elif change == "missing":
        client.health = lambda: None
    else:
        (Path(result["path"]) / "binding.json").unlink()
    with pytest.raises(BundleError) as error:
        execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint="task-handler",
            qualification=invocation,
            client=client,
            session=session,
        )
    assert error.value.code == code
    assert not (tmp_path / ".podway/runtime-requests-v3").exists()


def test_unchanged_running_basis_recovers_known_pair_without_new_assignment(
    task_context,
):
    inspect, invocation, state, retained = task_context
    before = copy.deepcopy(invocation)
    result = inspect("group", "assess-verification")
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["expected"]["cursor"] == state["cursor"]
    assert result["operation"]["role"] == "evaluator"
    assert invocation == before and "assessment" not in invocation


@pytest.mark.parametrize("entrypoint", ["war-room"])
def test_activated_family_rejects_another_familys_adopted_bundle(tmp_path, entrypoint):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, qualification, _, _ = retained_pair_case(
        tmp_path, "task", "task", "task-handler"
    )
    with pytest.raises(BundleError) as error:
        execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint=entrypoint,
            qualification=qualification,
            client=client,
        )
    assert error.value.code == "incompatible"


def test_approved_due_phase_owners_can_combine_documentation_and_verification():
    document = {
        "graph": {"nodes": [{"id": "write-doc", "use": "writer"}]},
        "node_definitions": {"writer": {}},
    }
    binding = {"family": "task", "nodes": {"write-doc": {}}}
    assignment = {
        "target": {
            "procedure_plan": {
                "phase_skills": {"write-doc": ["task-document", "task-verify"]}
            }
        }
    }
    assert execution.phase_skills(document, binding, assignment, "write-doc") == [
        "task-document",
        "task-verify",
    ]
    assert (
        execution.phase_skills(document, {"family": "goal"}, assignment, "write-doc")
        == []
    )
    assignment["target"]["procedure_plan"]["phase_skills"]["write-doc"] = [
        "invented-skill"
    ]
    with pytest.raises(BundleError) as error:
        execution.phase_skills(document, binding, assignment, "write-doc")
    assert error.value.code == "invalid-input"


def handoff(tmp_path):
    session = str(uuid.uuid4())
    path = Path(".podway/runtime/handoffs") / session / "plan.md"
    (tmp_path / path).parent.mkdir(parents=True)
    (tmp_path / path).write_text("# Exact approved plan\n")
    artifact = {
        "location": str(path),
        "location_type": "path",
        "media_type": "text/markdown",
        "sha256_digest": sha256((tmp_path / path).read_bytes()),
        "size_bytes": (tmp_path / path).stat().st_size,
    }
    from adaptive_definitions import canonical_json
    from test_adaptive_qualification_unit import adaptive, bound

    document, mapping, context = adaptive()
    attachment = {
        "type": "action",
        "title": "Record the approved plan",
        "intent": "Record exact approved execution context only",
        "items": [
            {
                "id": "plan-link",
                "type": "artifact",
                "prompt": "Attach approved plan",
                "required": False,
                "allowed_media_types": ["text/markdown"],
            }
        ],
    }
    document["node_definitions"]["record"] = attachment
    document["graph"]["nodes"].insert(
        0, {"id": "approved-input", "use": "record", "next": document["graph"]["entry"]}
    )
    document["graph"]["entry"] = "approved-input"
    next(
        row for row in document["graph"]["nodes"] if row["id"] == "deliver"
    ).setdefault("evidence_from", []).append(
        {"node": "approved-input", "required": False, "items": ["plan-link"]}
    )
    mapping["nodes"]["approved-input"] = {
        "role": "coordinator",
        "kind": "action",
        "effects": [],
        "capabilities": [],
    }
    context["operation_contracts"][sha256(canonical_json(attachment))] = {
        "roles": ["coordinator"],
        "effect": "control",
        "basis": "Exact approved context recording without product work",
    }
    binding = bound(document, mapping)
    assignment = {
        "target": {
            "procedure_plan": {
                "plan_handoff": {
                    "attachment": {"node": "approved-input", "item": "plan-link"},
                    "first_work": ["deliver"],
                }
            },
            "plan_handoff_runtime": {
                "initial_session_id": session,
                "mode": "plan-handoff",
            },
        }
    }
    assignment["authority"] = {"review": {"route": "herdr"}}
    assignment["target"]["qualification_context"] = context
    observation = {
        "status": {
            "session": {"id": session},
            "current": {
                "attempt": {"attempt_id": "native-plan-attempt", "attempt_number": 1}
            },
            "counters": [{"graph_node_id": "approved-input", "attempt_count": 1}],
        },
        "guidance": {"node": {"graph_node_id": "approved-input"}},
        "active_items": [{"item_id": "plan-link", "value": artifact}],
    }
    return document, binding, assignment, observation, artifact, path


def test_mapped_handoff_attachment_binds_exact_local_bytes(tmp_path):
    doc, binding, assignment, observation, artifact, path = handoff(tmp_path)
    result = execution.handoff_context(
        tmp_path, doc, binding, assignment, observation, None
    )
    assert result["verified"] is True
    assert result["artifact"] == artifact
    (tmp_path / path).write_text("changed")
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "source-drift"


def test_mapped_handoff_requires_attachment_and_selected_work_connection(tmp_path):
    doc, binding, assignment, observation, _, _ = handoff(tmp_path)
    observation["active_items"][0]["value"] = None
    assert (
        execution.handoff_context(
            tmp_path, doc, binding, assignment, observation, None
        )["status"]
        == "attachment-required"
    )
    observation["guidance"]["node"]["graph_node_id"] = "deliver"
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "missing-topology"


def test_handoff_rejects_a_later_executor_before_the_actual_work_frontier(tmp_path):
    from adaptive_definitions import canonical_json

    doc, binding, assignment, observation, _, _ = handoff(tmp_path)
    body = copy.deepcopy(doc["node_definitions"]["deliver"])
    doc["node_definitions"]["later"] = body
    doc["graph"]["nodes"].append(
        {"id": "later", "use": "later", "next": "collect-review"}
    )
    next(row for row in doc["graph"]["nodes"] if row["id"] == "deliver")["next"] = (
        "later"
    )
    binding["nodes"]["later"] = copy.deepcopy(binding["nodes"]["deliver"])
    assignment["target"]["procedure_plan"]["plan_handoff"]["first_work"] = ["later"]
    # Both scopes remain covered by the same due final assessment.
    binding["obligations"]["original-goal"]["producers"].append(
        {"node": "later", "item": "documentation"}
    )
    next(row for row in doc["graph"]["nodes"] if row["id"] == "assess")[
        "evidence_from"
    ].append({"node": "later", "required": True, "items": ["documentation"]})
    binding["procedure"]["source_sha256"] = sha256(canonical_json(doc))
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "incompatible"
    assert error.value.details["first_work"] == ["deliver"]


def test_handoff_first_work_stop_and_resume_verify_selected_exact_artifact(tmp_path):
    from unittest.mock import Mock

    doc, binding, assignment, observation, artifact, _ = handoff(tmp_path)
    observation.update(
        status=observation["status"],
        mutation_templates=[{"preconditions": {"workspace_uuid": str(uuid.uuid4())}}],
    )
    observation["guidance"] = {
        "node": {"graph_node_id": "deliver"},
        "readback": [
            {
                "source_graph_node_id": "approved-input",
                "source_attempt_id": "native-plan-attempt",
                "source_attempt_number": 1,
                "state": "resolved",
                "items": [
                    {"item_id": "plan-link", "value_digest": "exact-native-digest"}
                ],
            }
        ],
    }
    client = Mock()
    client.read.return_value = {
        "truncated": False,
        "next_page_token": None,
        "value_digest": "exact-native-digest",
        "page": {"data": artifact},
    }
    stopped = execution.handoff_context(
        tmp_path, doc, binding, assignment, observation, client
    )
    assert stopped["status"] == "stop-before-work"
    assert stopped["verified"] is True
    assignment["target"]["plan_handoff_runtime"]["mode"] = "resume"
    resumed = execution.handoff_context(
        tmp_path, doc, binding, assignment, observation, client
    )
    assert resumed["status"] == "verified"
    client.read.return_value["value_digest"] = "stale-native-digest"
    with pytest.raises(BundleError) as error:
        execution.handoff_context(
            tmp_path, doc, binding, assignment, observation, client
        )
    assert error.value.code == "not-established"


def test_guarded_alternative_first_work_frontiers_remain_supported(tmp_path):
    from adaptive_definitions import canonical_json

    doc, binding, assignment, observation, _, _ = handoff(tmp_path)
    doc["node_definitions"]["choose"] = {
        "type": "decision",
        "title": "Choose actual delivery",
        "objective": "Use the approved work variant",
        "prompt": "Which actual variant is due?",
        "options": [
            {
                "id": "primary",
                "label": "Coordinator",
                "criteria": "Coordinator original variant applies",
            },
            {
                "id": "alternative",
                "label": "Alternative",
                "criteria": "Alternative original variant applies",
            },
        ],
        "reason": {
            "required": True,
            "prompt": "Reference approved actual applicability",
        },
    }
    doc["node_definitions"]["alternative"] = copy.deepcopy(
        doc["node_definitions"]["deliver"]
    )
    next(row for row in doc["graph"]["nodes"] if row["id"] == "approved-input")[
        "next"
    ] = "choose"
    doc["graph"]["nodes"].extend(
        [
            {
                "id": "choose",
                "use": "choose",
                "routes": {
                    "primary": {"to": "deliver", "effect": "advance"},
                    "alternative": {"to": "alternative", "effect": "advance"},
                },
            },
            {"id": "alternative", "use": "alternative", "next": "collect-review"},
        ]
    )
    binding["nodes"]["choose"] = {
        "kind": "decision",
        "role": "coordinator",
        "effects": [],
        "capabilities": [],
    }
    binding["nodes"]["alternative"] = copy.deepcopy(binding["nodes"]["deliver"])
    binding["nodes"]["alternative"]["role"] = "coordinator"
    assess = next(row for row in doc["graph"]["nodes"] if row["id"] == "assess")
    assess["evidence_from"][0]["required"] = False
    assess["evidence_from"].append(
        {"node": "alternative", "items": ["documentation"], "required": False}
    )
    binding["obligations"]["original-goal"]["producers"].append(
        {"node": "alternative", "item": "documentation"}
    )
    binding["procedure"]["source_sha256"] = sha256(canonical_json(doc))
    assignment["target"]["procedure_plan"]["plan_handoff"]["first_work"] = [
        "deliver",
        "alternative",
    ]
    result = execution.handoff_context(
        tmp_path, doc, binding, assignment, observation, None
    )
    assert result["verified"] is True


@pytest.mark.parametrize("resume", [False, True])
def test_selected_inspector_forwards_actual_adaptive_binding_context(
    tmp_path, monkeypatch, resume
):
    import adaptive_admission
    from test_adaptive_bundles_unit import inspector
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    client, qualification, observation, retained = retained_pair_case(
        tmp_path, "task", "task", "task-handler"
    )
    if resume:
        observe_placement(observation, retained, "group", "implement")
    else:
        client.health = lambda: None
    tool = {
        "executable": "synthetic-oracle",
        "runtime_readiness": {"state": "ready"},
        "managed_procedures": [],
        "readiness_status": "degraded",
    }
    monkeypatch.setattr(inspector, "inspect_podway", lambda *args, **kwargs: tool)
    monkeypatch.setattr(
        adaptive_admission, "NativeClient", lambda *args, **kwargs: client
    )
    path = Path(retained["path"])
    members = (
        {}
        if resume
        else {
            "source": path / "procedure.yaml",
            "group": path / "group.yaml",
            "binding_path": path / "binding.json",
        }
    )

    def inspect(route):
        return inspector.inspect_selected_podway(
            tmp_path,
            30,
            roots=["definitions"],
            entrypoint="task-handler",
            route=route,
            qualification=qualification,
            resume=resume,
            **members,
        )["selected_procedure"]

    result = inspect("herdr")
    assert result["status"] == "ready"
    assert result["binding"] == retained["binding"]
    assert result["retention_status"] == "resolved"
    assert result["session"]["cursor"] == (observation["cursor"] if resume else None)
    assert inspect("waived")["status"] == (
        "incompatible" if resume else "route-unavailable"
    )


def test_public_context_bad_ordinary_shape_is_typed_without_native_work(tmp_path):
    import json

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    path = tmp_path / "context.json"
    path.write_text(json.dumps({"assignment": 5}))
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "plugins/aquarium/shared/manage_adaptive_procedure.py"),
            "context",
            "--repository",
            str(tmp_path),
            "--root",
            "definitions",
            "--entrypoint",
            "task-handler",
            "--qualification",
            str(path),
            "--podway",
            "/missing/native-not-called",
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "invalid-input"
    assert result.stderr == b""


def test_namespaced_reference_phase_preserves_its_original_leaf_owner():
    from adaptive_composition import expand
    from test_adaptive_qualification_unit import known

    document, binding = known("task")
    expanded, mapping, _, _ = expand(document, binding, "member", {})
    actual = next(
        row["id"]
        for row in expanded["graph"]["nodes"]
        if row["use"] == "member-implementation-record"
    )
    assert execution.phase_skills(
        expanded, mapping, {"target": {"procedure_plan": {}}}, actual
    ) == ["task-implement"]


@pytest.mark.parametrize(
    "placement,skill",
    [
        ("record-plan", "task-plan"),
        ("implement", "task-implement"),
        ("refine", "task-refine"),
        ("verify", "task-verify"),
        ("document", "task-document"),
        ("review", "task-review"),
    ],
)
def test_typed_item_alias_retains_known_task_phase_owner(placement, skill):
    from adaptive_composition import expand
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import bound, known

    document, binding = known("task")
    use = next(
        row["use"] for row in document["graph"]["nodes"] if row["id"] == placement
    )
    item = document["node_definitions"][use]["items"][0]["id"]
    aliases = {
        row["id"]: {item: "current-" + item}
        for row in document["graph"]["nodes"]
        if row["use"] == use
    }
    expanded, mapping, _, _ = expand(
        document,
        {key: value for key, value in binding.items() if key != "procedure"},
        "member",
        aliases,
    )
    expanded["id"] = "aquarium-adapt-task-phase-alias"
    expanded["version"] = "1"
    mapping = bound(expanded, mapping)
    if placement == "record-plan":
        assert qualify(expanded, mapping)["status"] == "compatible"
    assert execution.phase_skills(
        expanded, mapping, {"target": {"procedure_plan": {}}}, "member-" + placement
    ) == [skill]


def test_selected_inspector_lazy_qualification_works_in_a_fresh_interpreter(tmp_path):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, qualification, _, retained = retained_pair_case(
        tmp_path, "task", "task", "task-handler"
    )
    path = tmp_path / "ordinary-context.json"
    path.write_text(json.dumps(qualification))
    program = r"""
import importlib.util,json,sys
from pathlib import Path
shared,inspector_path,repository,context_path,source,group,binding=sys.argv[1:]
sys.path.insert(0,shared)
import adaptive_admission
from adaptive_bundles import sha256
from adaptive_definitions import BASE_V3,GROUP_V1,native_document,pair_key
class Oracle:
 generation=3
 repository=Path(repository)
 def health(self):
  return None
 def pair_identity(self,base,group):
  pins=json.loads(Path(binding).read_bytes())
  assert sha256(base.read_bytes())==pins["base"]["source_sha256"]
  assert sha256(group.read_bytes())==pins["group"]["source_sha256"]
  return pair_key(pins)
 def preview_pair(self,base,group,*,installed=False):
  base_key,group_key=self.pair_identity(base,group)
  result={"base_key":base_key,"group_key":group_key}
  for part,path,schema in (("base",base,BASE_V3),("group",group,GROUP_V1)):
   raw=path.read_bytes()
   result[part]={"source_sha256":sha256(raw),"document":native_document(raw,schema),"preview":{}}
  return result
client=Oracle()
adaptive_admission.NativeClient=lambda *args,**kwargs:client
sys.path.remove(shared)
original_path=sys.path.copy()
spec=importlib.util.spec_from_file_location("standalone_inspector",inspector_path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.inspect_podway=lambda *args,**kwargs:{"executable":"synthetic","runtime_readiness":{"state":"ready","session_procedure":None,"session_lifecycle":None},"managed_procedures":[],"readiness_status":"degraded"}
value=module.inspect_selected_podway(Path(repository),30,source=source,group=group,binding_path=binding,roots=["definitions"],entrypoint="task-handler",route="herdr",qualification=json.loads(Path(context_path).read_text()))
assert sys.path == original_path
print(json.dumps(value))
"""
    bundle = Path(retained["path"])
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            program,
            str(ROOT / "plugins/aquarium/shared"),
            str(ROOT / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"),
            str(tmp_path),
            str(path),
            str(bundle / "procedure.yaml"),
            str(bundle / "group.yaml"),
            str(bundle / "binding.json"),
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    selected = json.loads(result.stdout)["selected_procedure"]
    assert selected["status"] == "ready", selected
    assert result.stderr == b""


@pytest.mark.parametrize(
    "field,value", [("node", []), ("item", {}), ("boundary", [{}])]
)
def test_mapped_handoff_consumed_endpoint_shapes_are_typed(tmp_path, field, value):
    doc, binding, assignment, observation, _, _ = handoff(tmp_path)
    mapping = assignment["target"]["procedure_plan"]["plan_handoff"]
    if field == "boundary":
        mapping["first_work"] = value
    else:
        mapping["attachment"][field] = value
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "invalid-input"


def test_later_executor_resume_revalidates_existing_plan_metadata(tmp_path):
    from adaptive_definitions import canonical_json

    doc, binding, assignment, observation, artifact, path = handoff(tmp_path)
    doc["node_definitions"]["later"] = copy.deepcopy(doc["node_definitions"]["deliver"])
    doc["graph"]["nodes"].append(
        {"id": "later", "use": "later", "next": "collect-review"}
    )
    next(row for row in doc["graph"]["nodes"] if row["id"] == "deliver")["next"] = (
        "later"
    )
    binding["nodes"]["later"] = copy.deepcopy(binding["nodes"]["deliver"])
    binding["obligations"]["original-goal"]["producers"].append(
        {"node": "later", "item": "documentation"}
    )
    next(row for row in doc["graph"]["nodes"] if row["id"] == "assess")[
        "evidence_from"
    ].append({"node": "later", "required": True, "items": ["documentation"]})
    binding["procedure"]["source_sha256"] = sha256(canonical_json(doc))
    observation["guidance"]["node"]["graph_node_id"] = "later"
    runtime = assignment["target"]["plan_handoff_runtime"]
    runtime["mode"] = "resume"
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "not-established"
    runtime["artifact"] = artifact
    runtime["artifact_reference"] = {
        "session_id": observation["status"]["session"]["id"],
        "node": "approved-input",
        "attempt_id": "native-plan-attempt",
        "attempt_number": 1,
    }
    assert (
        execution.handoff_context(
            tmp_path, doc, binding, assignment, observation, None
        )["verified"]
        is True
    )
    observation["status"]["counters"][0]["attempt_count"] = 2
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "not-established"
    observation["status"]["counters"][0]["attempt_count"] = 1
    (tmp_path / path).write_text("changed plan after handoff")
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "source-drift"


def test_later_evaluator_resume_revalidates_existing_plan_metadata(tmp_path):
    doc, binding, assignment, observation, artifact, path = handoff(tmp_path)
    observation["guidance"]["node"]["graph_node_id"] = "assess"
    runtime = assignment["target"]["plan_handoff_runtime"]
    runtime["mode"] = "resume"
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "not-established"
    runtime["artifact"] = artifact
    runtime["artifact_reference"] = {
        "session_id": observation["status"]["session"]["id"],
        "node": "approved-input",
        "attempt_id": "native-plan-attempt",
        "attempt_number": 1,
    }
    assert execution.handoff_context(
        tmp_path, doc, binding, assignment, observation, None
    )["verified"]
    (tmp_path / path).write_text("changed plan before assessment")
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "source-drift"


@pytest.mark.parametrize("node", ["audit", "remediate"])
def test_internal_validation_handoff_verifies_actual_selected_evidence(tmp_path, node):
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import known

    _, _, assignment, observation, _artifact, path = handoff(tmp_path)
    doc, binding = known("validation")
    mapping = assignment["target"]["procedure_plan"]["plan_handoff"]
    mapping["attachment"] = {
        "node": "capture-baseline",
        "item": "plan-handoff-artifact",
    }
    mapping["first_work"] = ["audit", "remediate"]
    assignment["target"]["qualification_context"] = {"workflow_owner": "epic-handler"}
    proof = qualify(
        doc,
        binding,
        context={"review": {"route": "herdr"}, "workflow_owner": "epic-handler"},
        execution_info=True,
    )
    assert proof["status"] == "compatible"
    assert set(proof["execution"]["first_work"]) == {"audit", "remediate"}
    observation["status"]["counters"][0]["graph_node_id"] = "capture-baseline"
    observation["guidance"]["node"]["graph_node_id"] = "capture-baseline"
    observation["active_items"][0]["item_id"] = "plan-handoff-artifact"
    baseline = execution.handoff_context(
        tmp_path, doc, binding, assignment, observation, None
    )
    assert baseline["verified"]
    placement = next(row for row in doc["graph"]["nodes"] if row["id"] == node)
    assert all(
        row["node"] != "capture-baseline"
        or "plan-handoff-artifact" not in row.get("items", [])
        for row in placement.get("evidence_from", [])
    )
    observation["guidance"] = {
        "node": {"graph_node_id": node},
        "readback": [
            {
                "source_graph_node_id": row["node"],
                "state": "resolved",
                "items": [{"item_id": item} for item in row["items"]],
            }
            for row in placement.get("evidence_from", [])
        ],
    }
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "not-established"
    runtime = assignment["target"]["plan_handoff_runtime"]
    runtime["artifact"] = baseline["artifact"]
    runtime["artifact_reference"] = baseline["artifact_reference"]
    assert (
        execution.handoff_context(
            tmp_path, doc, binding, assignment, observation, None
        )["status"]
        == "stop-before-work"
    )
    runtime["mode"] = "resume"
    assert execution.handoff_context(
        tmp_path, doc, binding, assignment, observation, None
    )["verified"]
    observation["status"]["counters"][0]["attempt_count"] = 2
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "not-established"
    observation["status"]["counters"][0]["attempt_count"] = 1
    (tmp_path / path).write_text("changed epic plan before validation work")
    with pytest.raises(BundleError) as error:
        execution.handoff_context(tmp_path, doc, binding, assignment, observation, None)
    assert error.value.code == "source-drift"


def test_foreign_document_alias_does_not_inherit_task_leaf_ownership():
    from adaptive_composition import expand
    from test_adaptive_qualification_unit import known

    document, binding = known("war-room")
    use = next(
        row["use"] for row in document["graph"]["nodes"] if row["id"] == "document"
    )
    item = document["node_definitions"][use]["items"][0]["id"]
    expanded, mapping, _, _ = expand(
        document, binding, "diagnosis", {"document": {item: "current-" + item}}
    )
    mapping["family"] = "task"
    assignment = {"target": {"procedure_plan": {}}}
    assert (
        execution.phase_skills(expanded, mapping, assignment, "diagnosis-document")
        == []
    )
    assignment["target"]["procedure_plan"]["phase_skills"] = {
        "diagnosis-document": ["task-document"]
    }
    assert execution.phase_skills(
        expanded, mapping, assignment, "diagnosis-document"
    ) == ["task-document"]


def test_frontier_resource_limit_reports_its_actual_consumer_location():
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import known

    document, binding = known("validation")
    context = {"review": {"route": "herdr"}, "workflow_owner": "epic-validator"}
    baseline = qualify(document, binding, context=context)
    assert baseline["status"] == "compatible"
    result = qualify(
        document,
        binding,
        context=context,
        execution_info=True,
        node_budget=baseline["analysis"]["symbolic_nodes"],
    )
    assert result["status"] == "not-established"
    resource = [
        row for row in result["issues"] if row["property"] == "analysis-resource"
    ]
    assert resource and resource[0]["during"] in {
        "first-work-frontier",
        "after-first-work",
    }
    assert resource[0]["location"] in binding["nodes"]


def test_performance_work_dispatches_actual_measurement_and_conditional_producers(
    tmp_path,
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    client, invocation, state, retained = scoped_semantic_case(tmp_path)
    observe_placement(state, retained, "group", "record-original-scope")
    measured = {"item_id": "scope-capacity", "value": {"kind": "integer", "value": 3}}
    state["items"] = [measured]
    view = execution.execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=invocation,
        client=client,
    )
    assert view["operation"]["role"] == "executor"
    assert view["expected"]["operation"]["node"] == "group/record-original-scope"
    assert view["items"] == [measured]
    [capacity] = [
        row
        for row in state["guidance"]["definition"]["items"]
        if row["id"] == "scope-capacity"
    ]
    assert capacity["type"] == "integer"
    declaration = [
        capacity,
        {
            "id": "measurement-proof",
            "type": "artifact",
            "required_when": [{"item": capacity["id"], "equals": 3}],
        },
    ]
    values = {capacity["id"]: measured["value"]["value"]}
    result = {
        "guidance": {
            "ready": True,
            "items": [
                {"item": capacity["id"], "required": True, "satisfied": True},
                {"item": "measurement-proof", "required": True, "satisfied": False},
            ],
        }
    }
    with pytest.raises(BundleError, match="applicable Group result item is missing"):
        execution.scoped_result_ready(result, declaration, values)
    result["guidance"]["items"][1]["satisfied"] = True
    execution.scoped_result_ready(result, declaration, values)


def test_new_selected_forwarding_rejects_malformed_raw_review_before_native_discovery(
    tmp_path, monkeypatch
):
    from test_adaptive_bundles_unit import inspector
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, _, retained = retained_pair_case(
        tmp_path, "task", "task", "task-handler"
    )
    invocation["assignment"]["authority"]["review"] = []
    path = Path(retained["path"])

    def unexpected(*args, **kwargs):
        raise AssertionError(
            "Invalid ordinary context must not invoke native discovery"
        )

    monkeypatch.setattr(inspector, "inspect_podway", unexpected)
    result = inspector.inspect_selected_podway(
        tmp_path,
        30,
        source=path / "procedure.yaml",
        group=path / "group.yaml",
        binding_path=path / "binding.json",
        roots=["definitions"],
        entrypoint="task-handler",
        route="herdr",
        qualification=invocation,
    )
    assert result["selected_procedure"]["status"] == "invalid-input"
    assert result["tools"] == {}


@pytest.mark.parametrize("kind", ["known", "new", "established-reuse"])
def test_runtime_source_metadata_preserves_original_suitability(tmp_path, kind):
    from adaptive_preparation import prepare
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
    from test_adaptive_suitability_unit import existing_adaptive

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    if kind == "new":
        client, invocation, _, retained = scoped_semantic_case(tmp_path)
        value, assessment = invocation["assignment"], invocation["assessment"]
        expected = "qualified"
    else:
        if kind == "known":
            client, value = PairOracle(tmp_path), pair_assignment(tmp_path, reuse=True)
        else:
            client, value, _, _ = existing_adaptive(tmp_path)
        value = prepare(tmp_path, value, client=client)["assignment"]
        result = qualify_prepared(tmp_path, value, client=client, retain=True)
        retained = result["retention"]
        assessment = None
        expected = "qualified-known"
        if kind == "established-reuse":
            value["target"]["prepared_definition"]["reuse_basis"] = result["target"][
                "basis"
            ]
    original = copy.deepcopy(value)
    paths = Path(retained["path"])

    def qualify(*, in_session):
        return qualify_prepared(
            tmp_path,
            value,
            client=client,
            assessment=assessment,
            source_path=paths / "procedure.yaml",
            group_path=paths / "group.yaml",
            binding_path=paths / "binding.json",
            in_session=in_session,
        )

    source = tmp_path / value["work"]["requirement_sources"][0]["path"]
    data = json.loads(source.read_text())
    data["lifecycle"] = "In Review"
    source.write_text(json.dumps(data))
    resumed = qualify(in_session=True)
    assert resumed["status"] == expected
    assert "assignment" not in resumed and resumed["binding"] == retained["binding"]
    assert value == original
    with pytest.raises(BundleError) as error:
        qualify(in_session=False)
    assert error.value.code == "source-drift"
    data["criteria"][0]["text"] = "A materially different original requirement."
    source.write_text(json.dumps(data))
    with pytest.raises(BundleError) as error:
        qualify(in_session=True)
    assert error.value.code == "reassessment-required"


def test_current_consumer_recovers_after_nonaffecting_requirement_edit(tmp_path):
    case = scoped_source_case(tmp_path, adaptive=True)
    _, invocation, _, retained, recovery, originals = case
    before = copy.deepcopy(invocation)
    assert len(recovery["native_decisions"]) == 1
    for path, original in originals.items():
        assert json.loads((tmp_path / path).read_bytes()) == (
            json.loads(original) | {"status": "Applied"}
        )
    result = scoped_source_context(case, "group", "record-original-scope")
    assert result["status"] == "active"
    assert result["operation"]["role"] == "executor"
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert invocation == before


@pytest.mark.parametrize(
    "change", ["part", "source", "adopted", "authority", "plan", "review"]
)
def test_runtime_currency_does_not_mask_relevant_changes(tmp_path, change):
    client, qualification, _, _ = scoped_semantic_case(tmp_path)
    value = qualification["assignment"]
    source = tmp_path / value["work"]["requirement_sources"][0]["path"]

    def qualify():
        return qualify_prepared(
            tmp_path,
            value,
            client=client,
            assessment=qualification["assessment"],
            in_session=True,
        )

    assert qualify()["status"] == "qualified"
    if change == "part":
        data = json.loads(source.read_text())
        data["criteria"][0]["parts"][0]["text"] = "Different compound obligation."
        source.write_text(json.dumps(data))
    elif change == "source":
        (tmp_path / "different.json").write_bytes(source.read_bytes())
        value["work"]["requirement_sources"][0]["path"] = "different.json"
    elif change == "adopted":
        value["work"]["requirement_sources"][0]["role"] = "adopted-customization"
    elif change == "authority":
        value["authority"]["allowed"].append("A different granted effect.")
    elif change == "plan":
        value["target"]["procedure_plan"]["customization_disposition"] = (
            "A different adopted customization preservation basis."
        )
    else:
        for owner in (value["authority"], value["target"]["procedure_plan"]):
            owner["review"]["transmission"].append("different approved source")
    with pytest.raises(BundleError) as error:
        qualify()
    assert error.value.code == (
        "reassessment-required"
        if change in {"part", "source", "adopted"}
        else "not-established"
    )


def test_runtime_markdown_currency_uses_actual_extraction_boundaries(tmp_path):
    from adaptive_preparation import requirements, source_authority
    from adaptive_suitability import current_basis
    from test_adaptive_suitability_unit import assignment

    value = assignment(tmp_path)
    path = tmp_path / "roadmap.md"
    path.write_text(
        "# Requirements\nPreserve every original obligation.\n# Status\nPlanned\n"
    )
    value["work"]["requirement_sources"] = [
        {
            "id": "original",
            "path": path.name,
            "sha256": sha256(path.read_bytes()),
            "section": "Requirements",
        }
    ]
    value["success_criteria"] = ["original:whole"]
    value["target"]["prepared_definition"] = {
        "coverage_plan": {
            "criteria": requirements(tmp_path, value),
            "source_authority": source_authority(tmp_path, value),
        }
    }
    original = current_basis(tmp_path, value)
    path.write_text(path.read_text().replace("Planned", "In Review"))
    assert current_basis(tmp_path, value, in_session=True) == original
    with pytest.raises(BundleError) as error:
        current_basis(tmp_path, value)
    assert error.value.code == "source-drift"
    path.write_text(
        path.read_text().replace("original obligation", "different obligation")
    )
    with pytest.raises(BundleError) as error:
        current_basis(tmp_path, value, in_session=True)
    assert error.value.code == "reassessment-required"


def retired_source_context(admitted):
    """Synthetic ordinary/native declarations; no independent execution claim."""
    import json
    from unittest.mock import Mock

    from adaptive_definitions import definition_id

    repository, qualification, client, observation, retained = admitted
    evaluator = next(
        node
        for node, value in retained["binding"]["nodes"].items()
        if value["role"] == "evaluator"
    )
    original = repository / "requirements.json"
    before = sha256(original.read_bytes())
    capture = repository / "original-requirements-capture.json"
    capture.write_bytes(original.read_bytes())
    result = repository / "closeout.md"
    result.write_text("Durable outcomes retained.\n")
    proposal = {
        "diff": "Retain durable outcomes and delete the approved last-consumer source.",
        "targets": {
            original.name: {"before": before, "after": None},
            result.name: {"before": None, "after": sha256(result.read_bytes())},
        },
    }
    original.unlink()
    report_path = repository / "affected-evaluator.json"
    report = {
        "schema": "aquarium.evaluator-assessment/v3",
        "work": {"repository": str(repository), **qualification["assignment"]["work"]},
        "procedure": {
            "session": copy.deepcopy(observation["status"]["session"]),
            "goal_revision": observation["status"]["goal_revision"],
            "node": evaluator,
            "attempt": {"attempt_id": "actual-attempt", "attempt_number": 2},
            "source": {"sha256": retained["binding"]["procedure"]["source_sha256"]},
            "binding": {"sha256": definition_id(retained["binding"])},
        },
        "verdict": "pass",
        "checkpoint": "current-applied-final-assessment",
        "target": {
            "files": {result.name: sha256(result.read_bytes())},
            "deleted_before": {original.name: before},
        },
        "criteria": [
            {"id": key, "state": "met", "evidence": [result.name, capture.name]}
            for key in qualification["assignment"]["target"]["prepared_definition"][
                "coverage_plan"
            ]["criteria"]
        ],
        "evidence": [result.name, capture.name],
    }
    report_path.write_text(json.dumps(report))
    observation["guidance"]["node"]["graph_node_id"] = "closeout"
    observation["status"]["counters"] = [
        {"graph_node_id": evaluator, "attempt_count": 2}
    ]
    producer = {
        "graph_node_id": evaluator,
        "attempt_id": "actual-attempt",
        "attempt_number": 2,
    }
    consumer_node = next(
        node
        for node, value in retained["binding"]["nodes"].items()
        if value["role"] == "coordinator"
    )
    consumer = {
        "graph_node_id": consumer_node,
        "attempt_id": "consumer-attempt",
        "attempt_number": 1,
    }
    observation["status"]["current_trace_history"] = {
        "entries": [
            {
                **endpoint,
                "validity": "valid",
                "lifecycle": "completed",
                "goal_revision": 1,
            }
            for endpoint in (producer, consumer)
        ],
        "trace_truncated": False,
    }
    original_read = client.read
    client.read = Mock(
        side_effect=lambda argv, command, schemas: (
            copy.deepcopy(observation["status"])
            if command == "session.status"
            else original_read(argv, command, schemas)
        )
    )

    def health():
        current = copy.deepcopy(observation)
        current["status"].pop("current_trace_history")
        return current

    client.health = health
    native = copy.deepcopy(observation["status"])
    native.pop("current")
    native.pop("counters")
    qualification["finalization_recovery"] = {
        "sources": [{"path": original.name, "capture": capture.name}],
        "proposal": proposal,
        "approval": {
            "source": "user",
            "decision": "approved",
            "proposal": copy.deepcopy(proposal),
        },
        "assessment": {
            "path": report_path.name,
            "sha256": sha256(report_path.read_bytes()),
        },
        "checkpoint": {
            "schema": "aquarium.orchestration-checkpoint/v3",
            "work": copy.deepcopy(report["work"]),
            "native": native,
        },
        "selected_evidence": {
            "schema": "podway.output/v4",
            "workspace": {"root": str(repository), "uuid": "synthetic-workspace"},
            "result": {
                "schema": "podway.evidence-read-result/v1",
                "source": producer,
                "consumer": consumer,
                "item": {"type": "artifact"},
                "page": {
                    "data": {
                        "location_type": "path",
                        "location": report_path.name,
                        "sha256_digest": sha256(report_path.read_bytes()),
                    }
                },
                "truncated": False,
            },
        },
    }
    return qualification["finalization_recovery"]


@pytest.mark.parametrize("lifecycle", ["running", "completed"])
@pytest.mark.parametrize("kind", ["adaptive", "known"])
def test_approved_source_retirement_keeps_current_basis_without_product_dispatch(
    tmp_path, lifecycle, kind
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    case = scoped_source_case(tmp_path, adaptive=kind == "adaptive")
    client, invocation, observation, retained, recovery, initial = case
    if kind == "adaptive":
        name = next(iter(initial))
        (tmp_path / name).unlink()
        recovery["proposal"]["targets"][name]["after"] = None
        recovery["approval"]["proposal"] = copy.deepcopy(recovery["proposal"])
    observe_placement(observation, retained, "base", "assess-goal")
    if lifecycle == "completed":
        observation.update(lifecycle="completed", guidance=None, lifecycle_guidance={})
        observation["cursor"]["attempt"] = None
    original = copy.deepcopy(invocation)
    result = execution.execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=invocation,
        client=client,
    )
    assert result["lifecycle"] == lifecycle
    assert result["expected"]["cursor"] == observation["cursor"]
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["goal"] is None
    assert all("effect" not in row for row in result["affordances"])
    if lifecycle == "completed":
        assert result["operation"] is None
    else:
        assert result["expected"]["operation"]["node"] == "base/assess-goal"
        assert result["operation"]["role"] == "coordinator"
    reader = execution.scoped_original_sources(
        client, invocation["assignment"], invocation["v3_runtime"], observation
    )
    for reference in invocation["assignment"]["work"]["requirement_sources"]:
        assert reader(reference) == initial[reference["path"]]
    assert invocation == original


@pytest.mark.parametrize(
    "change,code",
    [
        ("unapproved", "approval-required"),
        ("postimage", "reapproval-required"),
        ("capture", "source-drift"),
        ("report", "source-drift"),
        ("native-report", "not-established"),
        ("attempt", "not-established"),
        ("session", "reassessment-required"),
        ("procedure", "reassessment-required"),
        ("prepared", "invalid-input"),
        ("uncovered-deletion", "not-established"),
    ],
)
def test_archived_source_retirement_rejects_missing_or_changed_current_proof(
    archived_finalization, change, code
):
    recovery = retired_source_context(archived_finalization)
    if change == "unapproved":
        recovery["approval"]["decision"] = "rejected"
    elif change == "postimage":
        (archived_finalization[0] / "closeout.md").write_text(
            "Changed after assessment"
        )
    elif change == "capture":
        (archived_finalization[0] / "original-requirements-capture.json").write_text(
            "Other criteria"
        )
    elif change == "report":
        (archived_finalization[0] / "affected-evaluator.json").write_text("{}")
    elif change == "native-report":
        recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = (
            "sha256:" + "0" * 64
        )
    elif change == "attempt":
        archived_finalization[3]["status"]["current_trace_history"]["entries"][0][
            "attempt_number"
        ] += 1
    elif change == "session":
        recovery["checkpoint"]["native"]["session"]["id"] = "different-session"
    elif change == "procedure":
        recovery["checkpoint"]["native"]["procedure"]["digest"] = "sha256:" + "0" * 64
    elif change == "prepared":
        archived_finalization[3]["status"]["session"]["lifecycle"] = "prepared"
    else:
        recovery["sources"][0]["path"] = "unapproved.json"
    with pytest.raises(BundleError) as error:
        read_archived_finalization(archived_finalization)
    assert error.value.code == code


def test_source_retirement_does_not_relax_prestart_or_unapproved_missing_sources(
    tmp_path,
):
    case = scoped_source_case(tmp_path, adaptive=True)
    client, invocation, _, _, recovery, initial = case
    original = next(iter(initial))
    (tmp_path / original).unlink()
    recovery["proposal"]["targets"][original]["after"] = None
    recovery["approval"]["proposal"] = copy.deepcopy(recovery["proposal"])
    with pytest.raises(BundleError) as error:
        qualify_prepared(
            tmp_path,
            invocation["assignment"],
            client=client,
            assessment=invocation["assessment"],
        )
    assert error.value.code == "missing"
    assert scoped_source_context(case, "base", "assess-goal")["status"] == "active"
    del invocation["v3_runtime"]["original_sources"]
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "base", "assess-goal")
    assert error.value.code == "missing"


def test_source_retirement_reads_exact_immutable_original_git_bytes(tmp_path):
    case = scoped_source_case(tmp_path, original_in_git=True)
    _, _, _, retained, recovery, initial = case
    result = scoped_source_context(case, "base", "assess-goal")
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["goal"] is None
    assert not (tmp_path / "dossier.md").exists()
    for entry in recovery["sources"]:
        assert (
            subprocess.check_output(
                ["git", "show", f"{entry['commit']}:{entry['path']}"], cwd=tmp_path
            )
            == initial[entry["path"]]
        )
    recovery["sources"][0]["commit"] = "HEAD"
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "base", "assess-goal")
    assert error.value.code == "invalid-input"


def test_source_retirement_capture_symlink_is_rejected(tmp_path):
    case = scoped_source_case(tmp_path)
    _, _, _, _, recovery, _ = case
    link = tmp_path / "capture-link.md"
    link.symlink_to(recovery["sources"][0]["capture"])
    recovery["sources"][0]["capture"] = link.name
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "base", "assess-goal")
    assert error.value.code == "unsafe"


def test_source_retirement_rechecks_approved_targets_on_fresh_context(tmp_path):
    case = scoped_source_case(tmp_path, adaptive=True)
    assert scoped_source_context(case, "base", "assess-goal")["status"] == "active"
    for path in case[-1]:
        (tmp_path / path).write_text("Changed after qualification")
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "base", "assess-goal")
    assert error.value.code == "reapproval-required"


@pytest.mark.parametrize(
    "change,code",
    [
        ("report-session", "not-established"),
        ("report-work", "reassessment-required"),
        ("checkpoint-work", "reassessment-required"),
        ("workspace", "not-established"),
        ("source-invalidated", "not-established"),
        ("consumer-invalidated", "not-established"),
        ("definition", "not-established"),
    ],
)
def test_archived_retirement_uses_same_work_session_and_native_validity(
    archived_finalization, change, code
):
    import json

    recovery = retired_source_context(archived_finalization)
    report_path = archived_finalization[0] / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    if change == "report-session":
        report["procedure"]["session"]["id"] = "another-session-same-node-and-count"
    elif change == "report-work":
        report["work"]["repository"] = str(archived_finalization[0] / "another-work")
    elif change == "checkpoint-work":
        recovery["checkpoint"]["work"]["repository"] = str(
            archived_finalization[0] / "another-work"
        )
    elif change == "workspace":
        recovery["selected_evidence"]["workspace"]["root"] = str(
            archived_finalization[0] / "another-work"
        )
    elif change.endswith("invalidated"):
        index = int(change == "consumer-invalidated")
        archived_finalization[3]["status"]["current_trace_history"]["entries"][index][
            "validity"
        ] = "stale"
        assert archived_finalization[3]["status"]["counters"][0]["attempt_count"] == 2
    else:
        report["procedure"]["source"]["sha256"] = "sha256:" + "0" * 64
    report_path.write_text(json.dumps(report))
    digest = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest
    with pytest.raises(BundleError) as error:
        read_archived_finalization(archived_finalization)
    assert error.value.code == code


def test_archived_retirement_scoped_checkpoint_preserves_unverified_global_rows(
    archived_finalization,
):
    import json

    recovery = retired_source_context(archived_finalization)
    report_path = archived_finalization[0] / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    report["checkpoint_result"] = "pass"
    report["verdict"] = "evidence-needed"
    report["criteria"].append({"id": "future", "state": "unverified"})
    report_path.write_text(json.dumps(report))
    digest = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest
    archived_finalization[3]["status"]["current_trace_history"]["entries"][1][
        "lifecycle"
    ] = "running"
    _, recovered = read_archived_finalization(archived_finalization)
    assert recovered["schema"] == "aquarium.evaluator-assessment/v3"
    assert "achieved" not in recovered


@pytest.mark.parametrize("drift", [None, "session", "goal", "procedure"])
def test_retirement_reads_native_verbose_status_after_observe(
    tmp_path, monkeypatch, drift
):
    from types import SimpleNamespace

    import adaptive_admission
    from test_adaptive_recovery_matrix_unit import observe_placement

    case = scoped_source_case(tmp_path)
    client, invocation, observation, retained, _, _ = case
    observe_placement(observation, retained, "base", "assess-goal")
    native_client = adaptive_admission.NativeClient(tmp_path, "fixture-podway")
    client.verbose_status = native_client.verbose_status
    status = copy.deepcopy(observation)
    status["schema"] = "podway.observation-result/v7"
    if drift == "session":
        status["cursor"]["session_revision"] += 1
    elif drift == "goal":
        status["cursor"]["goal_revision"] = 5
    elif drift == "procedure":
        status["base"]["version"] = "different"
    calls = []
    original_run = adaptive_admission.subprocess.run

    def native(argv, **kwargs):
        if argv[0] != "fixture-podway":
            return original_run(argv, **kwargs)
        calls.append((argv, kwargs))
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "schema": "podway.output/v4",
                    "command": "session.status",
                    "result": {
                        "schema": "podway.scoped-verbose-status-result/v1",
                        "observation": status,
                        "trace_length": 1,
                        "attempts": [],
                    },
                }
            ).encode(),
        )

    monkeypatch.setattr(adaptive_admission.subprocess, "run", native)

    def inspect():
        return execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint="task-handler",
            qualification=invocation,
            client=client,
        )

    if drift is None:
        result = inspect()
        assert result["expected"]["cursor"] == observation["cursor"]
        assert result["goal"] is None
    else:
        with pytest.raises(BundleError) as error:
            inspect()
        assert error.value.code == "stale-observation"
    assert len(calls) == 1
    argv, kwargs = calls[0]
    assert argv == [
        "fixture-podway",
        "--contract-generation",
        "2",
        "--worktree",
        str(tmp_path),
        "--json",
        "status",
        "--verbose",
        "--if-workspace-uuid",
        observation["workspace"],
        "--if-session-id",
        observation["cursor"]["session"],
    ]
    assert kwargs["cwd"] == tmp_path


def test_archived_retirement_accepts_ordinary_report_without_optional_procedure_metadata(
    archived_finalization,
):
    import json

    recovery = retired_source_context(archived_finalization)
    report_path = archived_finalization[0] / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    report["procedure"] = None
    report["work"].pop("repository")
    report_path.write_text(json.dumps(report))
    digest = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest
    assert read_archived_finalization(archived_finalization)[1]["verdict"] == "pass"
    recovery["selected_evidence"]["result"]["source"]["attempt_id"] = (
        "another-session-attempt-with-same-node-and-count"
    )
    with pytest.raises(BundleError) as error:
        read_archived_finalization(archived_finalization)
    assert error.value.code == "not-established"


@pytest.mark.parametrize(
    "change", [None, "uncovered", "wrong-before", "current-postimage"]
)
def test_archived_finalization_recovers_approved_changed_and_deleted_sources_together(
    archived_finalization, change
):
    import json

    from adaptive_preparation import requirements

    repository, qualification = archived_finalization[:2]
    value = qualification["assignment"]
    roadmap = repository / "original-roadmap.md"
    roadmap.write_text(
        "# EPIC-001\nPreserve the original delivery contract.\nStatus: In Progress\n"
    )
    original_sha = sha256(roadmap.read_bytes())
    value["work"]["requirement_sources"].append(
        {
            "id": "roadmap",
            "path": roadmap.name,
            "sha256": original_sha,
            "format": "markdown",
        }
    )
    prepared_definition = value["target"]["prepared_definition"]
    prepared_definition["coverage_plan"]["criteria"] = requirements(repository, value)
    prepared_definition["coverage_plan"]["coverage"].append(
        {
            "criterion": "roadmap:whole",
            "part": "whole",
            "obligation": "original-goal",
            "reason": "Retain the complete original roadmap scope through closeout.",
        }
    )
    original_criteria = copy.deepcopy(prepared_definition["coverage_plan"]["criteria"])
    recovery = retired_source_context(archived_finalization)
    capture = repository / "original-roadmap-capture.md"
    capture.write_bytes(roadmap.read_bytes())
    roadmap.write_text(
        "# EPIC-001\nPreserve the original delivery contract.\nStatus: Completed\n"
    )
    recovery["sources"].append({"path": roadmap.name, "capture": capture.name})
    recovery["proposal"]["targets"][roadmap.name] = {
        "before": original_sha,
        "after": sha256(roadmap.read_bytes()),
    }
    recovery["proposal"]["diff"] += "\n-Status: In Progress\n+Status: Completed\n"
    if change == "wrong-before":
        recovery["proposal"]["targets"][roadmap.name]["before"] = "sha256:" + "0" * 64
    recovery["approval"]["proposal"] = copy.deepcopy(recovery["proposal"])
    report_path = repository / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    report["target"]["files"][roadmap.name] = sha256(roadmap.read_bytes())
    report_path.write_text(json.dumps(report))
    digest = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest
    if change == "uncovered":
        recovery["sources"].pop()
    elif change == "current-postimage":
        roadmap.write_text("A different unapproved closeout")
    if change is None:
        reader, recovered = read_archived_finalization(archived_finalization)
        assert (
            requirements(repository, value, verify_sources=False, source_reader=reader)
            == original_criteria
        )
        assert recovered["target"]["files"][roadmap.name] == sha256(
            roadmap.read_bytes()
        )
        assert not (repository / "requirements.json").exists()
    else:
        expected = {
            "uncovered": "reassessment-required",
            "wrong-before": "not-established",
            "current-postimage": "reapproval-required",
        }
        with pytest.raises(BundleError) as error:
            read_archived_finalization(archived_finalization)
        assert error.value.code == expected[change]


@pytest.mark.parametrize(
    "change",
    [
        None,
        "missing-deletion",
        "wrong-deletion-before",
        "missing-postimage",
        "wrong-postimage",
    ],
)
def test_archived_finalization_report_covers_actual_approved_target_images(
    archived_finalization, change
):
    import json

    recovery = retired_source_context(archived_finalization)
    repository = archived_finalization[0]
    report_path = repository / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    # Ordinary check inputs keep files nonempty even when the required product
    # postimage is omitted, so that case reaches the target coverage check.
    capture = repository / "original-requirements-capture.json"
    report["target"]["files"][capture.name] = sha256(capture.read_bytes())
    if change == "missing-deletion":
        del report["target"]["deleted_before"]["requirements.json"]
    elif change == "wrong-deletion-before":
        report["target"]["deleted_before"]["requirements.json"] = "sha256:" + "0" * 64
    elif change == "missing-postimage":
        del report["target"]["files"]["closeout.md"]
    elif change == "wrong-postimage":
        report["target"]["files"]["closeout.md"] = "sha256:" + "0" * 64
    report_path.write_text(json.dumps(report))
    current_sha = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = current_sha
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = (
        current_sha
    )
    if change is None:
        _, recovered = read_archived_finalization(archived_finalization)
        assert recovered["schema"] == "aquarium.evaluator-assessment/v3"
    else:
        with pytest.raises(BundleError) as error:
            read_archived_finalization(archived_finalization)
        assert error.value.code == "not-established"


@pytest.mark.parametrize("lifecycle", ["running", "completed"])
def test_public_context_forwards_finalization_recovery_through_native_transport(
    tmp_path, monkeypatch, capsys, lifecycle
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    case = scoped_source_case(tmp_path)
    _, invocation, observation, retained, _, _ = case
    observe_placement(observation, retained, "base", "assess-goal")
    if lifecycle == "completed":
        observation.update(lifecycle="completed", lifecycle_guidance={}, guidance=None)
        observation["cursor"]["attempt"] = None
    invocation["v3_runtime"]["pending_operations"] = [
        {"kind": "verified-commit", "commit": "a" * 40, "remaining": "finalization"}
    ]
    result, calls = scoped_source_cli(case, monkeypatch, capsys)
    assert result["lifecycle"] == lifecycle
    assert result["expected"]["cursor"] == observation["cursor"]
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["goal"] is None
    assert not any("effect" in affordance for affordance in result["affordances"])
    assert ("status", "--verbose") in calls
    assert ("history", "attempts") in calls


def scoped_source_cli(case, monkeypatch, capsys):
    from types import SimpleNamespace

    import adaptive_admission
    import manage_adaptive_procedure
    from adaptive_native_runtime import MANIFEST

    authoring, invitation, observation, _, _, _ = case
    repository = authoring.repository
    context = repository / "ordinary-runtime.json"
    raw = json.dumps(invitation).encode()
    context.write_bytes(raw)
    config = repository / ".podway/config.yaml"
    config.parent.mkdir(exist_ok=True)
    config.write_text("{}\n")
    workspace = observation["workspace"]
    cursor = observation["cursor"]
    client = adaptive_admission.NativeClient(repository, sys.executable)
    client.pair_identity = authoring.pair_identity
    client.preview_pair = authoring.preview_pair
    monkeypatch.setattr(adaptive_admission, "NativeClient", lambda *_, **__: client)
    native_run = adaptive_admission.subprocess.run
    calls = []

    def native(argv, **kwargs):
        if argv[0] != client.executable:
            return native_run(argv, **kwargs)
        assert argv[1:3] == ["--contract-generation", "2"]
        assert kwargs["cwd"] == repository
        args = argv[argv.index("--json") + 1 :]
        verb = tuple(args[:2])
        calls.append(verb)
        if verb == ("version", "--identity"):
            command = "version"
            payload = {
                "schema": "podway.version-result/v2",
                "product": "podway",
                "version": "v0.2.20",
                "target": "aarch64-apple-darwin",
                "build_identity": sha256(b"fixture identity"),
                "contract_manifest_schema": "podway.contract-manifest/v2",
                "contract_manifest_digest": MANIFEST,
            }
        elif args == ["doctor"]:
            command, payload = "workspace.doctor", {"healthy": True}
        elif args == ["observe"]:
            command, payload = "session.observe", observation
        elif verb == ("workspace", "show"):
            command = "workspace.show"
            payload = {
                "initialized": True,
                "schema_generation": 18,
                "workspace_kind": "git_worktree",
                "root_rebind_required": False,
                "contract_manifest_digest": MANIFEST,
            }
        elif verb == ("status", "--verbose"):
            command = "session.status"
            assert args[2:] == [
                "--if-workspace-uuid",
                workspace,
                "--if-session-id",
                cursor["session"],
            ]
            payload = {
                "schema": "podway.scoped-verbose-status-result/v1",
                "observation": observation | {"schema": "podway.observation-result/v7"},
                "trace_length": len(authoring.source_history),
                "attempts": [],
            }
        elif verb == ("history", "attempts"):
            command = "history.attempts"
            assert args[2:] == [
                "--definition-digest",
                observation["base"]["digest"],
                "--session",
                cursor["session"],
                "--if-workspace-uuid",
                workspace,
            ]
            payload = {
                "schema": "podway.successor-history-attempts-result/v1",
                "workspace": workspace,
                "session": cursor["session"],
                "session_revision": cursor["session_revision"],
                "session_location": "current",
                "truncated": False,
                "next_page_token": None,
                "rows": authoring.source_history,
                "total": len(authoring.source_history),
            }
        else:
            pytest.fail(f"Unexpected native subprocess: {args}")
        envelope = {
            "schema": "podway.output/v4",
            "command": command,
            "workspace": {"root": str(repository), "uuid": workspace},
            "result": payload,
        }
        return SimpleNamespace(
            returncode=0, stdout=json.dumps(envelope).encode(), stderr=b""
        )

    monkeypatch.setattr(adaptive_admission.subprocess, "run", native)
    plan = invitation["assignment"]["target"]["procedure_plan"]
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure.py",
            "context",
            "--repository",
            str(repository),
            "--root",
            "definitions",
            "--entrypoint",
            plan["entrypoint"],
            "--session",
            cursor["session"],
            "--qualification",
            str(context),
            "--podway",
            sys.executable,
        ],
    )
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    code = manage_adaptive_procedure.main()
    output = capsys.readouterr()
    assert code == 0, output.out
    assert not output.err
    assert context.read_bytes() == raw
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before
    return json.loads(output.out), calls


@pytest.mark.parametrize(
    "representation", ["canonical", "dispatch", "historical-capture"]
)
def test_archived_finalization_checkpoint_uses_ordinary_procedure_context(
    archived_finalization, representation
):
    recovery = retired_source_context(archived_finalization)
    checkpoint = recovery["checkpoint"]
    if representation == "dispatch":
        checkpoint["procedure"] = {"native": copy.deepcopy(checkpoint["native"])}
        checkpoint["native"] = {"harness": "Codex", "public_handle": "original"}
    elif representation == "canonical":
        checkpoint["procedure"] = checkpoint.pop("native")
        checkpoint["native"] = {
            "harness": "Codex",
            "public_handle": "synthetic-primary",
            "lifecycle": "completed",
        }
    original = copy.deepcopy(checkpoint)
    _, recovered = read_archived_finalization(archived_finalization)
    assert recovered["schema"] == "aquarium.evaluator-assessment/v3"
    assert (
        recovered["procedure"]["session"]
        == archived_finalization[3]["status"]["session"]
    )
    assert checkpoint == original


@pytest.mark.parametrize(
    "change", ["session", "tuple", "malformed", "wrapped-session", "wrapped-tuple"]
)
def test_archived_finalization_never_falls_back_around_declared_checkpoint_procedure(
    archived_finalization, change
):
    wrapped = change.startswith("wrapped-")
    recovery = retired_source_context(archived_finalization)
    checkpoint = recovery["checkpoint"]
    # The original historical context remains valid; an explicit canonical
    # contradiction must still reject rather than selecting that fallback.
    native = copy.deepcopy(checkpoint["native"])
    checkpoint["procedure"] = {"native": native} if wrapped else native
    public_context = (
        checkpoint["procedure"]["native"] if wrapped else checkpoint["procedure"]
    )
    if change in {"session", "wrapped-session"}:
        public_context["session"]["id"] = "another-session"
    elif change in {"tuple", "wrapped-tuple"}:
        public_context["procedure"]["digest"] = "sha256:" + "0" * 64
    else:
        checkpoint["procedure"] = None
    with pytest.raises(BundleError) as error:
        read_archived_finalization(archived_finalization)
    assert error.value.code == (
        "invalid-input" if change == "malformed" else "reassessment-required"
    )


def renew_finalization_report(archived_finalization, recovery, report):
    import json

    path = archived_finalization[0] / recovery["assessment"]["path"]
    path.write_text(json.dumps(report))
    digest = sha256(path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest


@pytest.mark.parametrize("files", [None, {}])
def test_archived_finalization_deletion_only_uses_original_before_coverage(
    archived_finalization, files
):
    import json

    recovery = retired_source_context(archived_finalization)
    del recovery["proposal"]["targets"]["closeout.md"]
    recovery["approval"]["proposal"] = copy.deepcopy(recovery["proposal"])
    report = json.loads(
        (archived_finalization[0] / recovery["assessment"]["path"]).read_text()
    )
    if files is None:
        report["target"].pop("files")
    else:
        report["target"]["files"] = files
    # Both ordinary SHA renderings preserve the exact original identity.
    report["target"]["deleted_before"]["requirements.json"] = report["target"][
        "deleted_before"
    ]["requirements.json"].removeprefix("sha256:")
    renew_finalization_report(archived_finalization, recovery, report)
    _, recovered = read_archived_finalization(archived_finalization)
    assert recovered["schema"] == "aquarium.evaluator-assessment/v3"


@pytest.mark.parametrize(
    "checkpoint_result,verdict,accepted",
    [
        (None, "pass", True),
        (None, "evidence-needed", False),
        ("pass", "evidence-needed", True),
        ("fail", "pass", False),
        ("", "pass", False),
    ],
)
def test_archived_finalization_obeys_due_checkpoint_and_null_verdict_fallback(
    archived_finalization, checkpoint_result, verdict, accepted
):
    import json

    recovery = retired_source_context(archived_finalization)
    report = json.loads(
        (archived_finalization[0] / recovery["assessment"]["path"]).read_text()
    )
    report["checkpoint_result"] = checkpoint_result
    report["verdict"] = verdict
    report["criteria"].append({"id": "future", "state": "unverified"})
    report["gaps"] = [
        {"scope": "future", "reason": "Original product work remains unverified"}
    ]
    renew_finalization_report(archived_finalization, recovery, report)
    if accepted:
        _, recovered = read_archived_finalization(archived_finalization)
        assert recovered["schema"] == "aquarium.evaluator-assessment/v3"
        assert "achieved" not in recovered
    else:
        with pytest.raises(BundleError) as error:
            read_archived_finalization(archived_finalization)
        assert error.value.code == "not-established"


@pytest.mark.parametrize(
    "change,expected",
    [
        ("non-evaluator-producer", "not-established"),
        ("missing-history", "unsupported-runtime"),
        ("malformed-history", "unsupported-runtime"),
        ("checkpoint-epic", "reassessment-required"),
        ("checkpoint-task", "reassessment-required"),
        ("report-epic", "reassessment-required"),
        ("report-task", "reassessment-required"),
        ("checkpoint-goal", "reassessment-required"),
        ("report-goal", "not-established"),
        ("producer-goal", "not-established"),
        ("consumer-goal", "not-established"),
    ],
)
def test_archived_finalization_requires_current_role_work_goal_and_verbose_history(
    archived_finalization, change, expected
):
    import json

    repository, qualification, client, observation, retained = archived_finalization
    qualification["assignment"]["work"].update(epic="EPIC-001", task="TASK-001")
    recovery = retired_source_context(archived_finalization)
    report = json.loads((repository / recovery["assessment"]["path"]).read_text())
    if change == "non-evaluator-producer":
        executor = next(
            node
            for node, declaration in retained["binding"]["nodes"].items()
            if declaration["role"] == "executor"
        )
        recovery["selected_evidence"]["result"]["source"]["graph_node_id"] = executor
        observation["status"]["current_trace_history"]["entries"][0][
            "graph_node_id"
        ] = executor
        report["procedure"]["node"] = executor
    elif change == "missing-history":
        observation["status"].pop("current_trace_history")
    elif change == "malformed-history":
        observation["status"]["current_trace_history"]["entries"] = {}
    elif change.startswith("checkpoint-"):
        field = change.removeprefix("checkpoint-")
        if field == "goal":
            recovery["checkpoint"]["native"]["goal_revision"] += 1
        else:
            recovery["checkpoint"]["work"][field] = "OTHER-001"
    elif change.startswith("report-"):
        field = change.removeprefix("report-")
        if field == "goal":
            report["procedure"]["goal_revision"] += 1
        else:
            report["work"][field] = "OTHER-001"
    else:
        index = int(change == "consumer-goal")
        observation["status"]["current_trace_history"]["entries"][index][
            "goal_revision"
        ] += 1
    renew_finalization_report(archived_finalization, recovery, report)
    if change == "missing-history":
        # The ordinary observation never advertises verbose history. Its absence
        # must be tested in the actual verbose response, not fail in the fixture.
        client.health = lambda: copy.deepcopy(observation)
    with pytest.raises(BundleError) as error:
        read_archived_finalization(archived_finalization)
    assert error.value.code == expected


def test_finalization_rejects_native_drift_after_a_verified_context(tmp_path):
    case = scoped_source_case(tmp_path, adaptive=True)
    client, _, state, _, _, _ = case
    revisions = []

    def verbose(**fences):
        assert fences == {
            "if_workspace_uuid": state["workspace"],
            "if_session_id": state["cursor"]["session"],
        }
        snapshot = copy.deepcopy(state)
        snapshot["cursor"]["session_revision"] += len(revisions)
        revisions.append(snapshot["cursor"]["session_revision"])
        return {"observation": snapshot}

    client.verbose_status = verbose
    assert scoped_source_context(case, "base", "assess-goal")["status"] == "active"
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "base", "assess-goal")
    assert error.value.code == "stale-observation"
    revision = state["cursor"]["session_revision"]
    assert revisions == [revision, revision + 1]


@pytest.mark.parametrize(
    "case", ["missing-commit", "missing-blob", "tree", "git-runtime", "valid"]
)
def test_archived_finalization_git_original_absence_is_not_established(
    archived_finalization, case
):
    recovery = retired_source_context(archived_finalization)
    repository = archived_finalization[0]
    source = repository / "requirements.json"
    if case in {"missing-commit", "git-runtime"}:
        commit = "0" * 40
        if case == "git-runtime":
            config = repository / ".git/config"
            config.write_text(
                config.read_text() + "\n[core]\nrepositoryformatversion = 999\n"
            )
    else:
        name = source.name if case in {"valid", "tree"} else "unrelated.txt"
        path = repository / name
        if case == "tree":
            path.mkdir()
            path = path / "nested-original.json"
        path.write_bytes(
            (repository / "original-requirements-capture.json").read_bytes()
        )
        subprocess.run(["git", "-C", str(repository), "add", "--", name], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(repository),
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "commit",
                "-qm",
                "Original immutable source lookup fixture",
            ],
            check=True,
        )
        commit = subprocess.run(
            ["git", "-C", str(repository), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if case == "valid":
            source.unlink()
        elif case == "tree":
            path.unlink()
            source.rmdir()
    recovery["sources"] = [{"path": source.name, "commit": commit}]
    if case == "valid":
        assert read_archived_finalization(archived_finalization)[1]["verdict"] == "pass"
    else:
        with pytest.raises(BundleError) as error:
            read_archived_finalization(archived_finalization)
        assert error.value.code == (
            "git-error" if case == "git-runtime" else "not-established"
        )


@pytest.mark.parametrize("source", ["user", "epic-delegation", None, "unknown"])
def test_archived_finalization_preserves_source_edit_approval_provenance(
    archived_finalization, source
):
    recovery = retired_source_context(archived_finalization)
    if source is None:
        recovery["approval"].pop("source")
    else:
        recovery["approval"]["source"] = source
    original = copy.deepcopy(archived_finalization[1])
    if source in {"user", "epic-delegation"}:
        _, recovered = read_archived_finalization(archived_finalization)
        assert recovered["schema"] == "aquarium.evaluator-assessment/v3"
        assert recovered["work"]["task"] == original["assignment"]["work"]["task"]
        assert archived_finalization[1] == original
        assert "achieved" not in recovered
        assert "acceptance" not in recovered
    else:
        with pytest.raises(BundleError) as error:
            read_archived_finalization(archived_finalization)
        assert error.value.code == "approval-required"


@pytest.mark.parametrize("action", ["resume", "inspect", "retain"])
@pytest.mark.parametrize("change", ["modified", "deleted"])
def test_public_resume_separates_managed_origin_currency_from_new_adoption(
    tmp_path, monkeypatch, capsys, action, change
):
    import adaptive_admission
    import manage_adaptive_procedure
    from adaptive_preparation import prepare
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_bundles_unit import inspector
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    raw_base, raw_group, _ = package()
    managed = tmp_path / ".podway/procedures"
    managed.mkdir(parents=True)
    base = managed / "aquarium-task-v3.yaml"
    group = managed / "aquarium-task-default-v3.yaml"
    base.write_bytes(raw_base)
    group.write_bytes(raw_group)

    authoring = PairOracle(tmp_path)
    value = pair_assignment(tmp_path, reuse=True)
    for owner in (value["authority"], value["target"]["procedure_plan"]):
        owner["review"]["route"] = "herdr"
    value["work"].update(
        repository=str(tmp_path), workflow_owner="aquarium:task-handler"
    )
    value["target"]["procedure_plan"]["customization_disposition"] = (
        "Preserve the original managed source scope when selecting this exact pair."
    )
    value = prepare(tmp_path, value, client=authoring)["assignment"]
    result = qualify_prepared(tmp_path, value, client=authoring, retain=True)
    assert result["status"] == "qualified-known"
    client, invocation, state, retained = retained_pair_case(
        tmp_path, "task", "task", "task-handler"
    )
    invocation["assignment"] = value
    observe_placement(state, retained, "group", "implement")
    assert result["retention"]["bundle_id"] == retained["bundle_id"]

    if change == "modified":
        group.write_bytes(raw_group + b"\n# Added managed source requirements\n")
    else:
        group.unlink()
    tool = {"executable": "synthetic-oracle", "runtime_readiness": {"state": "ready"}}
    monkeypatch.setattr(inspector, "inspect_podway", lambda *args, **kwargs: tool)
    monkeypatch.setattr(
        adaptive_admission, "NativeClient", lambda *args, **kwargs: client
    )
    directory = Path(retained["path"])
    source = directory / "procedure.yaml"
    group_source = directory / "group.yaml"
    binding = directory / "binding.json"
    options = (
        {}
        if action == "resume"
        else {
            "source": source,
            "group": group_source,
            "binding_path": binding,
        }
    )
    selected = inspector.inspect_selected_podway(
        tmp_path,
        30,
        roots=["definitions"],
        entrypoint="task-handler",
        route="herdr",
        qualification=invocation,
        resume=action == "resume",
        **options,
    )["selected_procedure"]
    assert selected["status"] == (
        "not-established" if action != "resume" and change == "modified" else "ready"
    )
    qualification = tmp_path / "resume-context.json"
    qualification.write_text(json.dumps(invocation))
    argv = [
        "manage_adaptive_procedure.py",
        action,
        "--repository",
        str(tmp_path),
        "--root",
        "definitions",
        "--entrypoint",
        "task-handler",
        "--review-route",
        "herdr",
        "--qualification",
        str(qualification),
        "--podway",
        "synthetic-oracle",
    ]
    if action != "resume":
        argv += [
            "--source",
            str(source),
            "--group",
            str(group_source),
            "--binding",
            str(binding),
        ]
    if action == "retain":
        argv += ["--write-root", "definitions"]
    monkeypatch.setattr(sys, "argv", argv)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    exit_code = manage_adaptive_procedure.main()
    output = capsys.readouterr()
    public = json.loads(output.out)
    assert not output.err
    if action == "resume":
        assert exit_code == 0, public
        assert public["status"] == "active"
        assert public["expected"]["cursor"] == state["cursor"]
        assert public["expected"]["bundle_id"] == retained["bundle_id"]
    elif action == "inspect":
        assert exit_code == 0, public
        assert public["status"] == "qualified-graph"
        assert public["binding"] == retained["binding"]
    else:
        assert exit_code == 2, public
        assert public["status"] == "reassessment-required"
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def scoped_semantic_case(repository, *, review_field=None):
    import yaml
    from adaptive_definitions import canonical_json, definition_id, pair_key
    from test_adaptive_recovery_matrix_unit import retained_pair_case
    from test_adaptive_suitability_unit import semantic_pair, semantic_report

    subprocess.run(["git", "init", "-q", str(repository)], check=True)
    native, value, binding, operation_digest = semantic_pair(repository)
    if review_field is not None:
        plan = value["target"]["procedure_plan"]
        for review in (plan["review"], value["authority"]["review"]):
            review["route"] = "subagent-review"
        prepared = value["target"]["prepared_definition"]
        path = Path(prepared["group_path"])
        document = yaml.safe_load(path.read_bytes())
        placement = document["node_definitions"]["record-original-scope"]
        name, choices = (
            ("review-route", ["example-a", "example-b"])
            if review_field == "bookkeeping"
            else ("prior-review-route", ["independent-review", "subagent-review"])
        )
        placement["items"].append(
            {
                "id": name,
                "type": "choice",
                "required": True,
                "choices": choices,
                "prompt": "Classify the example in the original scope evidence.",
            }
        )
        contract = binding["semantic_contracts"].pop(operation_digest)
        binding["semantic_contracts"][sha256(canonical_json(placement))] = contract
        raw = canonical_json(document)
        binding["group"].update(digest=sha256(raw), source_sha256=sha256(raw))
        prepared.update(
            group=copy.deepcopy(binding["group"]), bundle_id=definition_id(binding)
        )
        path.write_bytes(raw)
        Path(prepared["binding_path"]).write_bytes(canonical_json(binding))
    request = qualify_prepared(repository, value, client=native)
    report = semantic_report(request, value, binding)
    verdict = qualify_prepared(
        repository, value, client=native, assessment=report, retain=True
    )
    retained = verdict["retention"]
    client, invocation, state, _ = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    base, group = pair_key(binding)
    pair_id = retained["bundle_id"]
    invocation.update(assignment=value, assessment=report)
    invocation["v3_runtime"].update(
        bundle_id=pair_id, pairs={pair_id: {"base_key": base, "group_key": group}}
    )
    state["base"] = dict(zip(("id", "version", "digest"), base, strict=True))
    client.preview_pair = native.preview_pair
    client.pair_identity = native.pair_identity
    return client, invocation, state, retained


def scoped_source_case(
    repository, family="task", *, original_in_git=False, adaptive=False
):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    entrypoint = {
        "task": "task-handler",
        "goal": "epic-handler",
        "validation": "epic-validator",
        "design": "new-feature",
        "diagnosis": "war-room",
    }[family]
    install_name = "war-room" if family == "diagnosis" else family
    if adaptive:
        assert family == "task"
        client, qualification, state, retained = scoped_semantic_case(repository)
    else:
        client, qualification, state, retained = retained_pair_case(
            repository, family, install_name, entrypoint
        )
    value = qualification["assignment"]
    sources, targets = [], {}
    if adaptive:
        initial = {
            row["path"]: (repository / row["path"]).read_bytes()
            for row in value["work"]["requirement_sources"]
        }
    else:
        value["work"].update(
            task="TASK-237" if family == "task" else None, epic="EPIC-050"
        )
        initial = {
            name: f"# Original {name}\nPreserve all original requirements.\n".encode()
            for name in ("roadmap.md", "dossier.md")
        }
        for name, raw in initial.items():
            (repository / name).write_bytes(raw)
        value["work"]["requirement_sources"] = [
            {"id": name, "path": name, "sha256": sha256(raw)}
            for name, raw in initial.items()
        ]
        value["success_criteria"] = [f"{name}:whole" for name in initial]
    work = copy.deepcopy(value["work"])
    original_revision = None
    if original_in_git:
        commands = [
            ["git", "add", "--", *initial],
            [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "commit",
                "-qm",
                "Keep original requirements",
            ],
        ]
        for argv in commands:
            subprocess.run(argv, cwd=repository, check=True, capture_output=True)
        original_revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=repository, text=True
        ).strip()
    captures = repository / ".captures"
    captures.mkdir()
    for name, raw in initial.items():
        target = repository / name
        if original_revision is None:
            capture = captures / name
            capture.write_bytes(raw)
            original = {"capture": str(capture.relative_to(repository))}
        else:
            original = {"commit": original_revision}
        sources.append({"path": name, **original})
        after = None
        if adaptive:
            target.write_text(json.dumps(json.loads(raw) | {"status": "Applied"}))
            after = sha256(target.read_bytes())
        elif name == "roadmap.md":
            target.write_text(
                "# Approved scope\nExact delivered original obligations.\n"
            )
            after = sha256(target.read_bytes())
        else:
            target.unlink()
        targets[name] = {"before": sha256(raw), "after": after}
    proposal = {
        "diff": "Apply the approved document and retire the reviewed dossier.",
        "targets": targets,
    }
    approval = {
        "source": "user",
        "decision": "approved",
        "proposal": copy.deepcopy(proposal),
    }
    recovery = {
        "work": work,
        "sources": sources,
        "proposal": proposal,
        "approval": approval,
    }
    qualification["v3_runtime"]["original_sources"] = recovery
    client.verbose_status = lambda **_fences: {"observation": copy.deepcopy(state)}
    client.source_history = []
    client.history_attempts = lambda *args, **kwargs: {
        "session_revision": state["cursor"]["session_revision"],
        "rows": copy.deepcopy(client.source_history),
        "next_page_token": None,
        "truncated": False,
    }
    case = client, qualification, state, retained, recovery, initial
    pin_source_decisions(case)
    return case


def pin_source_decisions(case, *, count=None):
    client, _, state, _, recovery, _ = case
    if count is None:
        count = len(recovery.get("changes", [None]))
    client.source_history[:] = []
    recovery["native_decisions"] = []
    for sequence in range(1, count + 1):
        attempt = {
            "node": "approve-diff",
            "attempt": str(uuid.uuid4()),
            "session": state["cursor"]["session"],
            "base_digest": state["base"]["digest"],
            "scope": {"kind": "base"},
        }
        recovery["native_decisions"].append({"attempt": attempt, "option": "approved"})
        client.source_history.append(
            {
                "attempt": copy.deepcopy(attempt),
                "decision": {"option": "approved"},
                "trace_sequence": sequence,
                "validity": "valid",
                "lifecycle": "completed",
            }
        )


def scoped_source_context(case, part, node):
    from test_adaptive_recovery_matrix_unit import observe_placement

    client, qualification, state, retained, _, _ = case
    observe_placement(state, retained, part, node)
    entrypoint = qualification["assignment"]["target"]["procedure_plan"]["entrypoint"]
    return execution.execution_context(
        client.repository,
        roots=["definitions"],
        entrypoint=entrypoint,
        qualification=qualification,
        client=client,
        session=state["cursor"]["session"],
    )


@pytest.mark.parametrize(
    "family,adaptive,nodes",
    [
        (
            "task",
            False,
            [
                ("group", "document", "executor"),
                ("group", "assess-verification", "evaluator"),
                ("base", "assess-goal", "coordinator"),
            ],
        ),
        (
            "goal",
            False,
            [
                ("group", "deliver-work", "executor"),
                ("group", "assess-work", "evaluator"),
                ("base", "assess-goal", "coordinator"),
            ],
        ),
        (
            "validation",
            False,
            [
                ("group", "remediate", "executor"),
                ("group", "assess-final-review", "evaluator"),
                ("base", "assess-goal", "coordinator"),
            ],
        ),
        (
            "design",
            False,
            [
                ("base", "apply-documents", "coordinator"),
                ("base", "evaluator-design", "evaluator"),
                ("base", "assess-goal", "coordinator"),
            ],
        ),
        (
            "diagnosis",
            False,
            [
                ("base", "document", "coordinator"),
                ("base", "evaluator-diagnosis", "evaluator"),
                ("base", "assess-goal", "coordinator"),
            ],
        ),
        (
            "task",
            True,
            [
                ("group", "record-original-scope", "executor"),
                ("group", "assess-verification", "evaluator"),
                ("base", "assess-goal", "coordinator"),
            ],
        ),
        (
            "design",
            False,
            [
                ("group", "draft", "executor"),
                ("group", "assess-quality", "evaluator"),
                ("group", "decide-quality", "coordinator"),
            ],
        ),
    ],
)
def test_approved_sources_continue_actual_pending_roles_without_future_report(
    tmp_path, family, adaptive, nodes
):
    case = scoped_source_case(tmp_path, family, adaptive=adaptive)
    _, qualification, state, retained, recovery, initial = case
    original = copy.deepcopy(qualification)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    for part, node, role in nodes:
        result = scoped_source_context(case, part, node)
        assert result["expected"]["operation"]["node"] == f"{part}/{node}"
        assert result["operation"]["role"] == role
        assert result["expected"]["cursor"] == state["cursor"]
        assert result["expected"]["bundle_id"] == retained["bundle_id"]
        assert result["goal"] is None
    assert qualification == original
    assert all(
        (tmp_path / row["capture"]).read_bytes() == initial[row["path"]]
        for row in recovery["sources"]
    )
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("active", [False, True])
def test_pending_producer_needs_its_native_attempt_but_not_a_future_report(
    tmp_path, active
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    case = scoped_source_case(tmp_path)
    client, qualification, state, retained, recovery, _ = case
    observe_placement(state, retained, "group", "document")
    if not active:
        state["cursor"]["attempt"] = None
        state["guidance"] = None
    assert "assessment" not in recovery and "selected_evidence" not in recovery
    result = execution.execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=qualification,
        client=client,
        session=state["cursor"]["session"],
    )
    assert result["goal"] is None
    if active:
        assert result["expected"]["operation"]["node"] == "group/document"
    else:
        assert result["expected"]["operation"] is None
        assert result["operation"] is None


@pytest.mark.parametrize(
    "change,code",
    [
        ("no-approval", "approval-required"),
        ("rejected", "approval-required"),
        ("unknown-source", "approval-required"),
        ("proposal", "reapproval-required"),
        ("postimage", "reapproval-required"),
        ("before", "not-established"),
        ("capture", "source-drift"),
        ("unapproved-source", "not-established"),
        ("other-original", "source-drift"),
        ("work", "reassessment-required"),
        ("session", "stale-observation"),
        ("tuple", "stale-observation"),
        ("checkpoint-attempt", "invalid-input"),
        ("invalidated", "invalid-input"),
        ("old-goal", "stale-observation"),
        ("absent-attempt", "invalid-input"),
        ("both-variants", "invalid-input"),
        ("prepared", "source-drift"),
        ("completed", None),
        ("cancelled", None),
    ],
)
def test_applied_source_view_rejects_unapproved_drift_and_invalid_current_native_state(
    tmp_path, change, code
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    case = scoped_source_case(tmp_path)
    client, qualification, state, retained, recovery, _ = case
    observe_placement(state, retained, "base", "task-basis")
    if change == "no-approval":
        recovery.pop("approval")
    elif change == "rejected":
        recovery["approval"]["decision"] = "rejected"
    elif change == "unknown-source":
        recovery["approval"]["source"] = "evaluator"
    elif change == "proposal":
        recovery["proposal"]["diff"] += " Another change"
    elif change == "postimage":
        (tmp_path / "roadmap.md").write_text("Unapproved later change")
    elif change == "before":
        recovery["proposal"]["targets"]["roadmap.md"]["before"] = sha256(b"foreign")
        recovery["approval"]["proposal"] = copy.deepcopy(recovery["proposal"])
    elif change == "capture":
        (tmp_path / ".captures/roadmap.md").write_text("Wrong original bytes")
    elif change == "unapproved-source":
        recovery["sources"][0]["path"] = "requirements.json"
    elif change == "other-original":
        extra = tmp_path / "other.md"
        extra.write_text("Original untouched requirement")
        qualification["assignment"]["work"]["requirement_sources"].append(
            {"id": extra.name, "path": extra.name, "sha256": sha256(extra.read_bytes())}
        )
        extra.write_text("Unapproved different original requirement")
    elif change == "work":
        recovery["work"]["epic"] = "EPIC-OTHER"
    elif change in {"session", "tuple", "old-goal"}:
        verbose = copy.deepcopy(state)
        if change == "session":
            verbose["cursor"]["session"] = str(uuid.uuid4())
        elif change == "tuple":
            verbose["base"]["digest"] = sha256(b"other Base")
        else:
            verbose["cursor"]["goal_revision"] = 2
        client.verbose_status = lambda **_kwargs: {"observation": verbose}
    elif change == "checkpoint-attempt":
        recovery["native_decisions"][0]["attempt"]["attempt"] = str(uuid.uuid4())
    elif change == "invalidated":
        client.source_history[0]["validity"] = "invalidated"
    elif change == "absent-attempt":
        client.source_history.clear()
    elif change == "both-variants":
        recovery["changes"] = [
            {"proposal": recovery["proposal"], "approval": recovery["approval"]}
        ]
    else:
        state.update(lifecycle=change, lifecycle_guidance={}, guidance=None)
        state["cursor"]["attempt"] = None
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    options = {
        "roots": ["definitions"],
        "entrypoint": "task-handler",
        "qualification": qualification,
        "client": client,
        "session": state["cursor"]["session"],
    }
    if code is None:
        result = execution.execution_context(tmp_path, **options)
        assert result["status"] == change
        assert result["operation"] is None and result["affordances"] == []
        assert result["goal"] is None
    else:
        with pytest.raises(BundleError) as error:
            execution.execution_context(tmp_path, **options)
        assert error.value.code == code
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize(
    "change,code",
    [
        ("native", "stale-observation"),
        ("postimage", "reapproval-required"),
        ("definition", "source-drift"),
    ],
)
@pytest.mark.parametrize("chained", [False, True])
def test_applied_source_continuation_rechecks_after_qualification(
    tmp_path, change, code, chained
):
    import yaml

    case = scoped_source_case(tmp_path)
    client, _, state, retained, _, _ = case
    if chained:
        chain_scoped_sources(case)
    assert scoped_source_context(case, "group", "document")["status"] == "active"
    if change == "native":

        def stale_observation(**_):
            observed = copy.deepcopy(state)
            observed["cursor"]["attempt"]["attempt"] = str(uuid.uuid4())
            return {"observation": observed}

        client.verbose_status = stale_observation
    elif change == "postimage":
        (tmp_path / "roadmap.md").write_text("Concurrent changed output")
    else:
        preview = client.preview_pair

        def changed_pair(*args, **kwargs):
            result = preview(*args, **kwargs)
            path = Path(retained["path"]) / "binding.json"
            value = yaml.safe_load(path.read_bytes())
            value["parameters"]["late"] = {
                "type": "text",
                "required": False,
                "description": "Late changed binding",
            }
            path.write_text(json.dumps(value))
            return result

        client.preview_pair = changed_pair
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "group", "document")
    assert error.value.code == code


@pytest.mark.parametrize("change", ["plan", "team", "effects", "source-pin"])
def test_source_view_does_not_waive_current_adaptive_basis_or_authority(
    tmp_path, change
):
    case = scoped_source_case(tmp_path, adaptive=True)
    _, qualification, _, _, _, _ = case
    value = qualification["assignment"]
    plan = value["target"]["procedure_plan"]
    assert (
        scoped_source_context(case, "group", "assess-verification")["status"]
        == "active"
    )
    if change == "plan":
        locator = next(iter(plan["source_dispositions"]))
        plan["source_dispositions"][locator] += " Changed plan"
    elif change == "team":
        value["authority"]["review"]["team"] = ["different-reviewer"]
        plan["review"]["team"] = ["different-reviewer"]
    elif change == "effects":
        value["authority"]["effects"] = []
    else:
        value["work"]["requirement_sources"][0]["sha256"] = "sha256:" + "0" * 64
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "group", "assess-verification")
    assert error.value.code in {
        "reassessment-required",
        "authority-required",
        "not-established",
    }


@pytest.mark.parametrize("family", ["design", "diagnosis"])
@pytest.mark.parametrize("settled", [False, True])
@pytest.mark.parametrize("source", ["user", "epic-delegation"])
def test_document_source_recovery_preserves_user_only_family_approval(
    tmp_path, family, settled, source
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    case = scoped_source_case(tmp_path, family)
    client, qualification, state, retained, recovery, _ = case
    node = "apply-documents" if family == "design" else "document"
    if settled:
        state.update(lifecycle="completed", lifecycle_guidance={}, guidance=None)
    else:
        observe_placement(state, retained, "base", node)
    recovery["approval"]["source"] = source
    options = {
        "roots": ["definitions"],
        "entrypoint": "new-feature" if family == "design" else "war-room",
        "qualification": qualification,
        "client": client,
        "session": state["cursor"]["session"],
    }
    if source != "user":
        with pytest.raises(BundleError) as error:
            execution.execution_context(tmp_path, **options)
        assert error.value.code == "approval-required"
    else:
        result = execution.execution_context(tmp_path, **options)
        if settled:
            assert result["status"] == "completed"
            assert result["operation"] is None and result["affordances"] == []
        else:
            assert result["expected"]["operation"]["node"] == f"base/{node}"
            assert result["operation"]["role"] == "coordinator"
        assert result["goal"] is None


@pytest.mark.parametrize("family", ["task", "goal"])
def test_source_edit_delegation_preserves_scope_without_final_acceptance(
    tmp_path, family
):
    case = scoped_source_case(tmp_path, family)
    _, invocation, _, _, recovery, _ = case
    recovery["approval"]["source"] = "epic-delegation"
    before = copy.deepcopy(invocation)
    node = "document" if family == "task" else "deliver-work"
    result = scoped_source_context(case, "group", node)
    assert result["status"] == "active"
    assert result["operation"]["role"] == "executor"
    assert result["goal"] is None
    assert invocation == before
    assert not any(row.get("effect") == "commit" for row in result["affordances"])


def test_settled_report_can_have_current_active_native_consumer(archived_finalization):
    repository, _, _, observed, _ = archived_finalization
    recovery = retired_source_context(archived_finalization)
    rows = observed["status"]["current_trace_history"]["entries"]
    rows[1]["lifecycle"] = "active"
    _, report = read_archived_finalization(archived_finalization)
    assert report["verdict"] == "pass"
    assert rows[1]["lifecycle"] == "active"
    (repository / recovery["assessment"]["path"]).unlink()
    with pytest.raises(BundleError) as error:
        read_archived_finalization(archived_finalization)
    assert error.value.code == "missing"


def test_applied_source_view_reads_immutable_git_originals(tmp_path):
    case = scoped_source_case(tmp_path, original_in_git=True)
    client, qualification, state, _, recovery, initial = case
    result = scoped_source_context(case, "group", "assess-verification")
    assert result["operation"]["role"] == "evaluator"
    assert all("commit" in row and "capture" not in row for row in recovery["sources"])
    reader = execution.scoped_original_sources(
        client, qualification["assignment"], qualification["v3_runtime"], state
    )
    for original in qualification["assignment"]["work"]["requirement_sources"]:
        assert reader(original) == initial[original["path"]]


@pytest.mark.parametrize("chained", [False, True])
@pytest.mark.parametrize(
    "part,node,role",
    [
        ("group", "draft", "executor"),
        ("base", "evaluator-design", "evaluator"),
        ("base", "assess-goal", "coordinator"),
    ],
)
def test_public_context_continues_pending_applied_sources_through_real_native_transport(
    tmp_path, monkeypatch, capsys, part, node, role, chained
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    case = scoped_source_case(tmp_path, "design")
    _, invocation, observation, retained, recovery, _ = case
    if chained:
        chain_scoped_sources(case)
    observe_placement(observation, retained, part, node)
    original = copy.deepcopy(invocation)
    result, calls = scoped_source_cli(case, monkeypatch, capsys)
    assert result["status"] == "active"
    assert result["operation"]["role"] == role
    assert result["expected"]["operation"]["node"] == f"{part}/{node}"
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["goal"] is None
    assert "assessment" not in recovery
    assert ("status", "--verbose") in calls and ("history", "attempts") in calls
    assert invocation == original


@pytest.mark.parametrize(
    "family,adaptive,nodes",
    [
        (
            "task",
            False,
            [
                ("group", "document"),
                ("group", "assess-verification"),
                ("base", "assess-goal"),
            ],
        ),
        (
            "task",
            True,
            [
                ("group", "record-original-scope"),
                ("group", "assess-verification"),
                ("base", "assess-goal"),
            ],
        ),
        (
            "goal",
            False,
            [
                ("group", "deliver-work"),
                ("group", "assess-work"),
                ("base", "assess-goal"),
            ],
        ),
        (
            "design",
            False,
            [("group", "draft"), ("base", "evaluator-design"), ("base", "assess-goal")],
        ),
        (
            "diagnosis",
            False,
            [
                ("group", "draft-proposal"),
                ("base", "evaluator-diagnosis"),
                ("base", "assess-goal"),
            ],
        ),
    ],
)
def test_approved_source_chain_preserves_originals_and_pending_roles(
    tmp_path, family, adaptive, nodes
):
    from adaptive_finalization import approved_original_sources

    case = scoped_source_case(tmp_path, family, adaptive=adaptive)
    _, qualification, observation, retained, _, initial = case
    recovery = chain_scoped_sources(case, path=next(iter(initial)))
    original = copy.deepcopy(qualification)
    reader, proof = approved_original_sources(
        tmp_path, qualification["assignment"], recovery
    )
    assert proof["changes"] == recovery["changes"]
    assert set(proof["targets"]) == set(initial)
    if not adaptive:
        assert proof["targets"]["dossier.md"]["after"] is None
        assert not (tmp_path / "dossier.md").exists()
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    for (part, node), role in zip(
        nodes, ["executor", "evaluator", "coordinator"], strict=True
    ):
        result = scoped_source_context(case, part, node)
        assert result["status"] == "active" and result["operation"]["role"] == role
        assert result["expected"]["operation"]["node"] == f"{part}/{node}"
        assert result["expected"]["bundle_id"] == retained["bundle_id"]
        assert result["expected"]["cursor"] == observation["cursor"]
        assert result["goal"] is None
    for source in qualification["assignment"]["work"]["requirement_sources"]:
        assert reader(source) == initial[source["path"]]
        assert sha256(reader(source)) == source["sha256"]
    assert qualification == original
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def chain_scoped_sources(case, *, deleted=False, path="roadmap.md"):
    client, _, _, _, recovery, _ = case
    first = {key: recovery.pop(key) for key in ("proposal", "approval")}
    path = client.repository / path
    before = sha256(path.read_bytes())
    if deleted:
        path.unlink()
        after = None
    elif path.suffix == ".json":
        path.write_text(
            json.dumps(json.loads(path.read_bytes()) | {"status": "Reviewed"})
        )
        after = sha256(path.read_bytes())
    else:
        path.write_text(
            "# Current approved roadmap\nSecond separately approved output.\n"
        )
        after = sha256(path.read_bytes())
    proposal = {
        "diff": "Apply the second independently approved document change.",
        "targets": {path.name: {"before": before, "after": after}},
    }
    recovery["changes"] = [
        first,
        {
            "proposal": proposal,
            "approval": {
                "source": "user",
                "decision": "approved",
                "proposal": copy.deepcopy(proposal),
            },
        },
    ]
    pin_source_decisions(case)
    return recovery


@pytest.mark.parametrize(
    "change,code",
    [
        ("missing-first", "not-established"),
        ("reversed", "not-established"),
        ("first-before", "not-established"),
        ("later-before", "not-established"),
        ("missing-approval", "approval-required"),
        ("rejected-first", "approval-required"),
        ("mismatched-approval", "reapproval-required"),
        ("postimage", "reapproval-required"),
        ("earlier-only-postimage", "reapproval-required"),
        ("capture", "source-drift"),
        ("empty", "invalid-input"),
        ("malformed", "invalid-input"),
        ("mixed", "invalid-input"),
        ("unsafe-path", "invalid-input"),
    ],
)
def test_approved_source_chain_rejects_unproved_steps_or_current_images(
    tmp_path, change, code
):
    case = scoped_source_case(tmp_path)
    repository = tmp_path
    recovery = chain_scoped_sources(case)
    changes = recovery["changes"]
    if change == "missing-first":
        changes.pop(0)
    elif change == "reversed":
        changes.reverse()
    elif change in {"first-before", "later-before"}:
        step = changes[0 if change == "first-before" else 1]
        step["proposal"]["targets"]["roadmap.md"]["before"] = "sha256:" + "0" * 64
        step["approval"]["proposal"] = copy.deepcopy(step["proposal"])
    elif change == "missing-approval":
        changes[1].pop("approval")
    elif change == "rejected-first":
        changes[0]["approval"]["decision"] = "rejected"
    elif change == "mismatched-approval":
        changes[1]["proposal"]["diff"] += " Unapproved change"
    elif change == "postimage":
        (repository / "roadmap.md").write_text("Not approved")
    elif change == "earlier-only-postimage":
        (repository / "dossier.md").write_text("Unapproved recreation")
    elif change == "capture":
        (repository / ".captures/roadmap.md").write_text("Not the original")
    elif change == "empty":
        recovery["changes"] = []
    elif change == "malformed":
        recovery["changes"] = [5]
    elif change == "mixed":
        recovery["proposal"] = changes[1]["proposal"]
    else:
        changes[0]["proposal"]["targets"]["../outside.md"] = {
            "before": None,
            "after": None,
        }
        changes[0]["approval"]["proposal"] = copy.deepcopy(changes[0]["proposal"])
    pin_source_decisions(case)
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    with pytest.raises(BundleError) as error:
        scoped_source_context(case, "group", "document")
    assert error.value.code == code
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("family", ["design", "diagnosis", "task", "goal"])
@pytest.mark.parametrize("step", [0, 1])
def test_each_source_change_keeps_its_family_approval_authority(tmp_path, family, step):
    case = scoped_source_case(tmp_path, family)
    _, invocation, _, _, _, _ = case
    recovery = chain_scoped_sources(case)
    recovery["changes"][step]["approval"]["source"] = "epic-delegation"
    part, node = {
        "design": ("base", "apply-documents"),
        "diagnosis": ("base", "document"),
        "task": ("group", "document"),
        "goal": ("group", "deliver-work"),
    }[family]
    before = copy.deepcopy(invocation)
    if family in {"design", "diagnosis"}:
        with pytest.raises(BundleError) as error:
            scoped_source_context(case, part, node)
        assert error.value.code == "approval-required"
    else:
        result = scoped_source_context(case, part, node)
        assert result["expected"]["operation"]["node"] == f"{part}/{node}"
        assert result["goal"] is None
    assert invocation == before


@pytest.mark.parametrize("deleted", [False, True])
@pytest.mark.parametrize(
    "coverage", ["complete", "earlier-only-missing", "latest-wrong"]
)
def test_settled_source_chain_requires_all_current_target_images(
    archived_finalization, deleted, coverage
):
    repository, _, _, _, _ = archived_finalization
    recovery = retired_source_context(archived_finalization)
    name = "closeout.md"
    target = repository / name
    first = {key: recovery.pop(key) for key in ("proposal", "approval")}
    before = sha256(target.read_bytes())
    if deleted:
        target.unlink()
        after = None
    else:
        target.write_text("The exact final approved output.\n")
        after = sha256(target.read_bytes())
    proposal = {
        "diff": "Apply the separately approved final image",
        "targets": {name: {"before": before, "after": after}},
    }
    recovery["changes"] = [
        first,
        {
            "proposal": proposal,
            "approval": {
                "source": "user",
                "decision": "approved",
                "proposal": copy.deepcopy(proposal),
            },
        },
    ]
    report = json.loads((repository / recovery["assessment"]["path"]).read_text())
    report["target"]["files"].pop(name)
    if deleted:
        assert first["proposal"]["targets"][name]["before"] is None
        report["target"]["deleted_before"][name] = before
    else:
        report["target"]["files"][name] = after
    if coverage == "earlier-only-missing":
        report["target"]["deleted_before"].pop("requirements.json")
    elif coverage == "latest-wrong":
        key = "deleted_before" if deleted else "files"
        report["target"][key][name] = "0" * 64
    renew_finalization_report(archived_finalization, recovery, report)
    if coverage == "complete":
        _, recovered = read_archived_finalization(archived_finalization)
        assert recovered["target"] == report["target"]
        assert "achieved" not in recovered
    else:
        with pytest.raises(BundleError) as error:
            read_archived_finalization(archived_finalization)
        assert error.value.code == "not-established"


def test_approved_source_chain_can_recreate_an_approved_absence(tmp_path):
    case = scoped_source_case(tmp_path)
    recovery = chain_scoped_sources(case, deleted=True)
    path = tmp_path / "roadmap.md"
    path.write_text("# Approved recreated roadmap\nOriginal criteria remain pinned.\n")
    proposal = {
        "diff": "Recreate the specifically approved absent document.",
        "targets": {path.name: {"before": None, "after": sha256(path.read_bytes())}},
    }
    recovery["changes"].append(
        {
            "proposal": proposal,
            "approval": {
                "source": "user",
                "decision": "approved",
                "proposal": copy.deepcopy(proposal),
            },
        }
    )
    pin_source_decisions(case)
    result = scoped_source_context(case, "group", "assess-verification")
    assert result["status"] == "active" and result["operation"]["role"] == "evaluator"
    assert result["goal"] is None


@pytest.mark.parametrize("other_source", ["markdown", "json"])
@pytest.mark.parametrize(
    "change,approved,captured,recovery,ready",
    [
        ("outside", False, False, True, True),
        ("inside", False, False, True, False),
        ("identity", False, False, True, False),
        ("missing", False, False, True, False),
        ("outside", True, False, True, True),
        ("inside", True, False, True, False),
        ("inside", True, True, True, True),
        ("outside", False, False, False, True),
        ("inside", False, False, False, False),
    ],
)
def test_applied_source_recovery_preserves_other_selected_basis(
    tmp_path, other_source, change, approved, captured, recovery, ready
):
    from adaptive_preparation import requirements

    case = scoped_source_case(tmp_path)
    _, invocation, _, retained, context, initial = case
    assignment = invocation["assignment"]
    dossier, reference, original, criterion, criteria = secondary_source_basis(
        case, other_source
    )
    current = original
    if change == "outside":
        current = current.replace(b"Original note.", b"Changed outside selected basis.")
    elif change == "inside":
        current = current.replace(b"Keep every", b"Change the actual")
    elif change == "identity":
        current = current.replace(
            b"## Selected" if other_source == "markdown" else b'"first"',
            b"## Renamed" if other_source == "markdown" else b'"renamed"',
        )
    if change == "missing":
        dossier.unlink()
    else:
        assert current != original
        dossier.write_bytes(current)
    if approved:
        context["proposal"]["targets"][dossier.name] = {
            "before": sha256(original),
            "after": sha256(current),
        }
    context["approval"]["proposal"] = copy.deepcopy(context["proposal"])
    if captured:
        context["sources"].append(
            {"path": dossier.name, "capture": ".captures/dossier.md"}
        )
    if change in {"outside", "inside"}:
        only_dossier = copy.deepcopy(assignment)
        only_dossier["work"]["requirement_sources"] = [reference]
        only_dossier["success_criteria"] = [criterion]
        assert (
            requirements(tmp_path, only_dossier, verify_sources=False)
            == {criterion: criteria[criterion]}
        ) == (change == "outside")
    if not recovery:
        (tmp_path / "roadmap.md").write_bytes(initial["roadmap.md"])
        invocation["v3_runtime"].pop("original_sources")
        with pytest.raises(BundleError, match="Original source changed") as error:
            scoped_source_context(case, "group", "document")
        assert error.value.code == "source-drift"
        return
    if not ready:
        with pytest.raises(BundleError) as error:
            scoped_source_context(case, "group", "document")
        assert error.value.code in {
            "reassessment-required",
            "not-established",
            "missing",
            "invalid-input",
        }
        return
    before = copy.deepcopy(invocation)
    result = scoped_source_context(case, "group", "document")
    assert result["status"] == "active"
    assert result["expected"]["operation"]["node"] == "group/document"
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert invocation == before
    if approved:
        dossier.write_bytes(current + b" ")
        with pytest.raises(BundleError) as error:
            scoped_source_context(case, "group", "document")
        assert error.value.code == "reapproval-required"


def secondary_source_basis(case, other_source):
    from adaptive_preparation import requirements

    client, invocation, _, retained, context, initial = case
    repository = client.repository
    assignment = invocation["assignment"]
    context["sources"].pop()
    context["proposal"]["targets"].pop("dossier.md")
    dossier = repository / "dossier.md"
    reference = assignment["work"]["requirement_sources"][1]
    if other_source == "markdown":
        original = b"# Dossier\n## Selected\nKeep every original obligation.\n## Status\nOriginal note.\n"
        reference["section"] = "Selected"
        criterion = "dossier.md:whole"
    else:
        original = json.dumps(
            {
                "criteria": [
                    {"id": "first", "text": "Keep every original obligation."}
                ],
                "note": "Original note.",
            }
        ).encode()
        reference["format"] = "json"
        criterion = "dossier.md:first"
    reference["sha256"] = sha256(original)
    assignment["success_criteria"][1] = criterion
    initial[dossier.name] = original
    capture = repository / ".captures/dossier.md"
    capture.write_bytes(original)
    dossier.write_bytes(original)
    criteria = requirements(
        repository,
        assignment,
        verify_sources=False,
        source_reader=lambda entry: initial[entry["path"]],
    )
    assignment["target"]["prepared_definition"] = {
        "generation": 3,
        "base": retained["binding"]["base"],
        "group": retained["binding"]["group"],
        "coverage_plan": {"criteria": criteria},
    }
    context["approval"]["proposal"] = copy.deepcopy(context["proposal"])
    return dossier, reference, original, criterion, criteria


def other_selected_recovery_case(repository, family, other_source, mode):
    case = scoped_source_case(repository, family)
    dossier, _, original, _, _ = secondary_source_basis(case, other_source)
    placement = (
        ("base", "assess-goal")
        if mode == "finalization"
        else {
            "task": ("group", "document"),
            "goal": ("group", "deliver-work"),
            "design": ("group", "draft"),
        }[family]
    )
    return case, dossier, original, placement


def retained_reassessment_route(retained):
    import yaml
    from adaptive_suitability import reassessment_route

    directory = Path(retained["path"])
    return reassessment_route(
        yaml.safe_load((directory / "procedure.yaml").read_bytes()),
        retained["binding"],
        group=yaml.safe_load((directory / "group.yaml").read_bytes()),
    )


@pytest.mark.parametrize("family", ["task", "goal", "design"])
@pytest.mark.parametrize("other_source", ["markdown", "json"])
@pytest.mark.parametrize("mode", ["applied", "finalization"])
def test_native_recovered_basis_change_retains_existing_qualified_route(
    tmp_path, family, other_source, mode
):
    case, path, original, placement = other_selected_recovery_case(
        tmp_path, family, other_source, mode
    )
    _, invocation, _, retained, _, _ = case
    result = scoped_source_context(case, *placement)
    assert result["status"] == "active" and result["goal"] is None
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    expected = retained_reassessment_route(retained)
    assert expected["next_owner"] == "Coordinator"
    for row in expected["nodes"]:
        assert (
            retained["binding"]["nodes"][row["document"]][row["node"]]["role"]
            == "evaluator"
        )
    old_invocation = copy.deepcopy(invocation)
    changed = original.replace(b"Keep every", b"Changed actual")
    assert changed != original
    path.write_bytes(changed)
    with pytest.raises(
        BundleError, match="extracted original requirements differ"
    ) as error:
        scoped_source_context(case, *placement)
    assert error.value.code == "reassessment-required"
    assert retained_reassessment_route(retained) == expected
    assert invocation == old_invocation


@pytest.mark.parametrize("family", ["task", "goal", "design"])
@pytest.mark.parametrize("other_source", ["markdown", "json"])
@pytest.mark.parametrize("mode", ["applied", "finalization"])
def test_native_history_read_does_not_mask_changed_recovery_basis(
    tmp_path, family, other_source, mode
):
    case, path, original, placement = other_selected_recovery_case(
        tmp_path, family, other_source, mode
    )
    client, invocation, _, retained, _, _ = case
    assert scoped_source_context(case, *placement)["status"] == "active"
    expected = retained_reassessment_route(retained)
    original_read = client.history_attempts
    reads = []

    def changed(*args, **kwargs):
        page = original_read(*args, **kwargs)
        reads.append(kwargs["if_workspace_uuid"])
        path.write_bytes(original.replace(b"Keep every", b"Changed actual"))
        assert path.read_bytes() != original
        return page

    client.history_attempts = changed
    with pytest.raises(
        BundleError, match="extracted original requirements differ"
    ) as error:
        scoped_source_context(case, *placement)
    assert reads == [invocation["v3_runtime"]["workspace"]]
    assert error.value.code == "reassessment-required"
    assert retained_reassessment_route(retained) == expected


@pytest.mark.parametrize("fence", ["session", "work", "attempt", "invalidated"])
def test_native_recovery_fence_is_not_relabelled_as_a_planning_route(tmp_path, fence):
    case = scoped_source_case(tmp_path, adaptive=True)
    client, _, observed, _, recovery, originals = case
    if fence == "session":

        def stale_status(**_):
            stale = copy.deepcopy(observed)
            stale["cursor"]["session_revision"] += 1
            return {"observation": stale}

        client.verbose_status = stale_status
        code = "stale-observation"
    elif fence == "work":
        recovery["work"]["repository"] = str(tmp_path / "other-work")
        code = "reassessment-required"
    elif fence == "attempt":
        recovery["native_decisions"][0]["attempt"]["attempt"] = str(uuid.uuid4())
        code = "invalid-input"
    else:
        client.source_history[0]["validity"] = "invalidated"
        code = "invalid-input"
    with pytest.raises(BundleError) as baseline:
        scoped_source_context(case, "group", "record-original-scope")
    assert baseline.value.code == code and "status" not in baseline.value.details
    source = tmp_path / next(iter(originals))
    source.write_text("A substantive unapproved postimage change")
    with pytest.raises(BundleError) as changed:
        scoped_source_context(case, "group", "record-original-scope")
    assert changed.value.code == baseline.value.code
    assert changed.value.details == baseline.value.details


def test_scoped_feature_recovers_original_sources_without_diff_approval(tmp_path):
    from adaptive_finalization import approved_original_sources

    case = scoped_source_case(tmp_path, "design")
    _, qualification, _, retained, recovery, initial = case
    assignment = qualification["assignment"]
    targets = recovery["proposal"]["targets"]
    grant = {
        "source": "user",
        "decision": "approved",
        "reference": "actual feature request",
        "work": {
            key: assignment["work"].get(key)
            for key in ("repository", "roadmap", "epic")
        },
        "paths": {
            name: [
                "delete"
                if image["after"] is None
                else "create"
                if image["before"] is None
                else "update"
            ]
            for name, image in targets.items()
        },
    }
    assignment["authority"]["document_write"] = grant
    assignment["target"]["design"] = {"targets": targets, "applied": True}
    recovery.pop("proposal")
    recovery.pop("approval")
    recovery["changes"] = [{"document_write": grant, "targets": targets}]

    def inspect():
        pin_source_decisions(case)
        result = scoped_source_context(case, "base", "apply-documents")
        assert result["status"] == "active" and result["goal"] is None
        assert result["operation"]["role"] == "coordinator"
        assert result["expected"]["bundle_id"] == retained["bundle_id"]
        assert all(
            row.get("requires_grant")
            for row in result["affordances"]
            if "effect" in row
        )
        reader, proof = approved_original_sources(tmp_path, assignment, recovery)
        for reference in assignment["work"]["requirement_sources"]:
            assert reader(reference) == initial[reference["path"]]
        return proof

    assert inspect()["changes"][0]["document_write"] == grant
    assignment["authority"]["document_write"] = {
        **grant,
        "reference": "Actual explicitly expanded feature scope",
        "paths": {**grant["paths"], "additional.md": ["create"]},
    }
    assert inspect()["changes"][0]["document_write"] == grant
    observed = {}
    for name, images in targets.items():
        path = tmp_path / name
        if images["after"] is not None:
            path.write_bytes(path.read_bytes() + b"\nObserved user edit.\n")
            observed[name] = {
                "before": images["after"],
                "after": sha256(path.read_bytes()),
            }
    recovery["changes"].append(
        {
            "document_write": assignment["authority"]["document_write"],
            "targets": observed,
            "origin": {"source": "user", "reference": "Observed fixture user edit"},
        }
    )
    second = {}
    for name, images in observed.items():
        path = tmp_path / name
        if images["after"] is not None:
            path.write_bytes(path.read_bytes() + b"\nSame-scope correction.\n")
            second[name] = {
                "before": images["after"],
                "after": sha256(path.read_bytes()),
            }
    recovery["changes"].append(
        {"document_write": assignment["authority"]["document_write"], "targets": second}
    )
    assignment["target"]["design"].update(
        targets=second, changes=recovery["changes"][:-1]
    )
    assert inspect()["changes"] == recovery["changes"]
    assert all(
        b"Observed user edit." in (tmp_path / name).read_bytes() for name in observed
    )
    recovery["changes"][0]["document_write"] = {**grant, "decision": "rejected"}
    with pytest.raises(BundleError):
        inspect()


def role_slot(selector, role, scope, duty):
    return {"selector": selector, "role": role, "scope": scope, "duty": duty}


@pytest.fixture
def current_action(tmp_path, archived_assets):
    from types import SimpleNamespace

    from test_adaptive_roles_unit import slot_claim
    from test_adaptive_squad_unit import basis, reusable

    _, assignment, _ = basis.__wrapped__(tmp_path)
    assignment["work"]["workflow_owner"] = "aquarium:epic-handler"
    document, binding = reusable()
    binding["entrypoints"] = ["epic-handler"]
    target = assignment["target"]
    target["procedure_plan"]["entrypoint"] = "epic-handler"
    target.pop("squad")
    assignment["authority"]["review"]["route"] = "herdr"
    qualification = {"assignment": assignment}
    calls = []
    pages = {}
    native_reads = {}

    def placement(node):
        return next(row for row in document["graph"]["nodes"] if row["id"] == node)

    def observe(node, *, revision=30, attempt="current", number=1):
        status = {
            "procedure": getattr(fixture, "native_procedure", binding["procedure"]),
            "session": {"id": "workflow", "lifecycle": "running", "revision": revision},
            "goal_revision": 1,
            "current": {
                "node": {
                    "graph_node_id": node,
                    "node_definition_id": placement(node)["use"],
                    "node_type": binding["nodes"][node]["kind"],
                },
                "attempt": {"attempt_id": attempt, "attempt_number": number},
            },
        }
        return {
            "status": status,
            "guidance": {
                **status["current"],
                "revision": revision,
                "procedure_digest": binding["procedure"]["digest"],
                "readback": [],
                "readback_items_truncated": False,
            },
            "active_items": [],
        }

    fixture = SimpleNamespace(
        assignment=assignment,
        binding=binding,
        document=document,
        placement=placement,
        qualification=qualification,
        calls=calls,
        pages=pages,
        observe=observe,
        observation=None,
        repository=tmp_path,
        archived_assets=archived_assets,
    )

    fixture.observation = observe("baseline")

    def health():
        calls.append(("observe",))
        return copy.deepcopy(fixture.observation)

    def read(args, command, schemas):
        calls.append(tuple(args))
        if tuple(args) in native_reads:
            schema, observed = native_reads[tuple(args)]
            assert schema in schemas and observed["schema"] == schema
            return copy.deepcopy(observed)
        assert command == "evidence.read"
        assert schemas == {"podway.evidence-read-result/v1"}
        token = args[args.index("--page-token") + 1] if "--page-token" in args else None
        page = pages[
            args[args.index("--source") + 1], args[args.index("--item") + 1], token
        ]
        if isinstance(page, list):
            page = page.pop(0)
        if isinstance(page, BundleError):
            raise page
        return copy.deepcopy(page)

    def select(source, item_id, kind, value, *, pieces=None):
        observation = fixture.observation
        attempt, digest = (
            f"{source}-attempt",
            execution.native_value_digest(kind, value),
        )
        unit = {"text": "scalars", "list": "entries", "check_result": "bytes"}.get(
            kind, "value"
        )
        total = (
            len(execution.canonical_json(value))
            if unit == "bytes"
            else len(value)
            if unit != "value"
            else 1
        )
        rows = observation["guidance"]["readback"]
        row = next((row for row in rows if row["source_graph_node_id"] == source), None)
        if row is None:
            row = {
                "source_graph_node_id": source,
                "source_attempt_id": attempt,
                "source_attempt_number": 1,
                "items_digest": sha256(source.encode()),
                "state": "resolved",
                "items_truncated": False,
                "items": [],
            }
            rows.append(row)
        item = {
            "item_id": item_id,
            "type": kind,
            "revision": 1,
            "value_digest": digest,
            "size_unit": unit,
            "total_size": total,
        }
        row["items"].append(item)
        row["items_total"] = len(row["items"])
        current = observation["status"]["current"]
        offset = 0
        token = None
        for index, part in enumerate(pieces if pieces is not None else [value]):
            size = (
                len(execution.canonical_json(part))
                if unit == "bytes"
                else len(part)
                if unit != "value"
                else 1
            )
            more = offset + size < total
            next_token = f"page-{index + 1}" if more else None
            pages[source, item_id, token] = {
                "procedure_schema": "podway.procedure/v2",
                "consumer": {
                    "graph_node_id": current["node"]["graph_node_id"],
                    **current["attempt"],
                },
                "source": {
                    "graph_node_id": source,
                    "attempt_id": attempt,
                    "attempt_number": 1,
                    "items_digest": row["items_digest"],
                },
                "item": {key: item[key] for key in ("item_id", "type", "revision")},
                "value_digest": digest,
                "total_size": total,
                "size_unit": unit,
                "page": {"offset": offset, "size": size, "data": part},
                "truncated": more,
                "next_page_token": next_token,
            }
            offset += size
            token = next_token
        return digest

    def slot(node, role="Task Operator", scope="implementation", duty="delivery"):
        row = role_slot("current-slot", role, scope, duty)
        binding["nodes"][node]["role_slots"] = [row]
        target.setdefault("role_evidence", {})[node] = {
            "instances": {"current-slot": [slot_claim(assignment, row, "actor")]},
        }
        return row

    fixture.select, fixture.slot = select, slot
    fixture.native_reads = native_reads
    fixture.transport = SimpleNamespace(repository=tmp_path, health=health, read=read)
    return fixture


@pytest.mark.parametrize(
    "case",
    [
        "coordinator",
        "empty",
        "absent",
        "co-invalid",
        "decision",
        "unknown-placement",
        "unslotted-worker",
        "unsupported",
        "duplicate",
        "worker",
        "custom-implicit",
        "custom-explicit",
        "review-unavailable",
    ],
)
def test_opted_in_context_selects_only_current_action_and_due_skills(
    current_action, task_context, case
):
    f = current_action
    inspect, invocation, state, _ = task_context
    plan = f.assignment["target"]["procedure_plan"]
    plan["due_operations"] = {"baseline": ["task-commit"]}
    if case == "empty":
        plan["due_operations"]["baseline"] = []
    if case == "coordinator":
        f.assignment["authority"]["writer_grants"] = [{"reference": "other Action"}]
    if case == "absent":
        del plan["due_operations"]
    invalid = {
        "co-invalid": {"baseline": "task-commit"},
        "decision": {"decide-task-plan": ["task-commit"]},
        "unknown-placement": {"unknown": []},
        "unslotted-worker": {"deliver-work": []},
        "unsupported": {"baseline": ["upstream"]},
        "duplicate": {"baseline": ["task-commit", "task-commit"]},
    }
    if case in invalid:
        plan["due_operations"] = invalid[case]
        with pytest.raises(BundleError):
            execution.validate_phase_mappings(f.document, f.binding, f.assignment)
        assert f.calls == []
        return
    if case in {"custom-implicit", "custom-explicit"}:
        f.binding["capability_definitions"] = {
            "custom/v2": {
                "kind": "action",
                "guarantee": "phase-assessment",
                "fields": {},
                "relationships": [],
            }
        }
        f.binding["nodes"]["baseline"]["capabilities"] = [
            {"signature": "custom/v2", "fields": {}}
        ]
        plan["due_operations"]["baseline"] = (
            ["goal-evaluator"] if case.endswith("explicit") else []
        )
    if case == "review-unavailable":
        invocation["assignment"]["authority"]["review"]["route"] = "not-applicable"
        with pytest.raises(BundleError, match="Review route") as error:
            inspect("group", "review")
        assert error.value.code == "route-unavailable"
        return
    before = copy.deepcopy(invocation)
    coordinator = inspect("base", "record-plan")
    assert coordinator["operation"]["role"] == "coordinator"
    assert coordinator["expected"]["operation"]["node"] == "base/record-plan"
    if case == "worker":
        f.slot("deliver-work")
        plan["due_operations"]["deliver-work"] = ["document-update"]
        f.placement("deliver-work").pop("evidence_from")
        execution.validate_phase_mappings(f.document, f.binding, f.assignment)
        result = inspect("group", "document")
        assert result["operation"]["role"] == "executor"
        assert result["expected"]["operation"]["node"] == "group/document"
        assert result["expected"]["cursor"]["attempt"] == state["cursor"]["attempt"]
        assert execution.capability_skills(
            f.document["node_definitions"]["deliver-work"],
            due_operations=plan["due_operations"]["deliver-work"],
        ) == ["document-update"]
        assert invocation == before
        return
    assert invocation == before
    assert all("effect" not in row for row in coordinator["affordances"])
    assert execution.capability_skills(
        f.document["node_definitions"]["baseline"],
        capabilities=f.binding["nodes"]["baseline"]["capabilities"],
        due_operations=plan.get("due_operations", {}).get("baseline", []),
    ) == {
        "coordinator": ["task-commit"],
        "custom-explicit": ["goal-evaluator"],
    }.get(case, [])


def external_original(f, path, raw, source, *, mode="reference", scope="coordinator"):
    artifact = {
        "path": str(path),
        "media_type": "application/json",
        "sha256": sha256(raw),
        "bytes": len(raw),
    }
    consumer = execution.current_consumer(f.assignment, f.observation, scope)
    info = path.parent.stat()
    root = {"path": str(path.parent), "device": info.st_dev, "inode": info.st_ino}
    grant = {
        "approval_reference": "approved-original-read",
        "root": root,
        "artifact": artifact,
        "modes": [mode],
        "source": source,
        "consumer": consumer,
    }
    original = {
        "source": source,
        "artifact": artifact,
        "readable_by": consumer,
        "safe_capture": {
            "root": root,
            "artifact": artifact,
            "producer": source["producer"],
            "file": {
                "uid": path.stat().st_uid,
                "mode": path.stat().st_mode,
                "links": path.stat().st_nlink,
            },
        },
    }
    supplied = {"source": source, "artifact": artifact, "mode": mode}
    if mode == "body":
        supplied["body"] = raw.decode()
    f.assignment["authority"]["external_evidence"] = [grant]
    f.qualification["selected_originals"] = [supplied]
    f.qualification["current_action_checkpoint"] = {
        "external_evidence": [copy.deepcopy(grant)],
        "originals": [original],
    }
    return grant, original, supplied


@pytest.mark.parametrize(
    "case",
    [
        "external-reference",
        "external-body",
        "repository",
        "opaque-native-locator",
        "stale-token",
        "moved-snapshot",
        "incomplete-page",
        "wrong-page-digest",
        "missing-required",
        "unauthorized",
        "missing-checkpoint",
        "scope",
        "mode",
        "truncated-body",
        "unsafe-body-capture",
        "wrong-path",
        "path-alias",
        "parent-escape",
        "symlink-file",
        "symlink-root",
        "symlink-ancestor",
        "hard-link",
        "unsafe-mode",
        "wrong-owner",
        "root-inode",
        "root-device",
        "wrong-bytes",
        "wrong-digest",
        "producer",
        "native-digest",
    ],
)
def test_retained_action_requires_complete_exact_original_readback(
    tmp_path_factory,
    monkeypatch,
    current_action,
    case,
):
    f = current_action
    plan = f.assignment["target"]["procedure_plan"]
    plan["due_operations"] = {"baseline": ["task-commit"]}
    f.placement("baseline")["evidence_from"] = [
        {
            "node": "prepare-plan",
            "required": True,
            "items": ["executor-handoff", "plan-summary"],
        },
    ]
    outside = tmp_path_factory.mktemp("task202-original").resolve()
    outside.chmod(0o700)
    path = (f.repository if case == "repository" else outside) / "executor-handoff.json"
    work = execution.work_identity(f.assignment)
    raw = json.dumps(
        {
            "task": work["task"],
            "target": "plan-target",
            "author": "original-actor",
            "observed_producer": {"name": "original-actor"},
            "plan_text": "exact plan",
            "verdict": "rework",
        }
    ).encode()
    path.write_bytes(raw)
    path.chmod(0o644)
    # Generation-2 record-many uses record.reference, projected as a native reference
    # even when the locator names a regular local file.
    record = {
        "type": "artifact",
        "reference": str(path),
        "media_type": "application/json",
        "digest": sha256(raw),
        "size_bytes": len(raw),
    }
    selected_value = {
        "location_type": "path"
        if case in {"repository", "stale-token"}
        else "reference",
        "location": record["reference"],
        "media_type": record["media_type"],
        "sha256_digest": record["digest"],
        "size_bytes": record["size_bytes"],
    }
    if case == "opaque-native-locator":
        selected_value["location"] = "artifact:1"
    value_digest = f.select(
        "prepare-plan", "executor-handoff", "artifact", selected_value
    )
    f.select("prepare-plan", "plan-summary", "text", "αβγ", pieces=["α", "βγ"])
    row = f.observation["guidance"]["readback"][0]
    source = {
        "session_id": "workflow",
        "placement": "prepare-plan",
        "attempt_id": row["source_attempt_id"],
        "item_id": "executor-handoff",
        "value_digest": value_digest,
        "producer": "original-actor",
        "work": work,
        "target": "plan-target",
        "scope": "task-plan",
    }
    mode = (
        "body"
        if case in {"external-body", "truncated-body", "unsafe-body-capture", "mode"}
        else "reference"
    )
    grant, original, supplied = external_original(f, path, raw, source, mode=mode)
    checkpoint = f.qualification["current_action_checkpoint"]
    if case == "repository":
        f.assignment["authority"].pop("external_evidence")
        f.qualification.pop("selected_originals")
    elif case == "stale-token":
        key = ("prepare-plan", "plan-summary", "page-1")
        f.pages[key] = [
            BundleError("EVIDENCE_PAGE_TOKEN_STALE", "fixture"),
            f.pages[key],
        ]
    elif case == "moved-snapshot":
        key = ("prepare-plan", "plan-summary", "page-1")

        class MovingPage(list):
            def pop(self, index):
                f.observation["status"]["session"]["revision"] += 1
                f.observation["guidance"]["revision"] += 1
                return super().pop(index)

        f.pages[key] = MovingPage([BundleError("EVIDENCE_PAGE_TOKEN_STALE", "fixture")])
    elif case == "incomplete-page":
        f.pages["prepare-plan", "plan-summary", "page-1"]["page"]["data"] = "β"
    elif case == "wrong-page-digest":
        f.pages["prepare-plan", "plan-summary", "page-1"]["value_digest"] = sha256(
            b"another"
        )
    elif case == "missing-required":
        row["items"].pop()
        row["items_total"] -= 1
    elif case == "unauthorized":
        f.assignment["authority"].pop("external_evidence")
    elif case == "missing-checkpoint":
        checkpoint.pop("external_evidence")
    elif case == "scope":
        grant["consumer"]["scope"] = "elsewhere"
    elif case == "mode":
        grant["modes"] = ["reference"]
    elif case == "truncated-body":
        supplied["body"] = supplied["body"][:-1]
    elif case == "unsafe-body-capture":
        original["safe_capture"]["file"]["mode"] |= 0o020
    elif case == "wrong-path":
        supplied["artifact"] = {
            **supplied["artifact"],
            "path": str(path.with_suffix(".other")),
        }
    elif case == "path-alias":
        supplied["artifact"] = {
            **supplied["artifact"],
            "path": str(path.parent / "child" / ".." / path.name),
        }
    elif case == "parent-escape":
        grant["root"] = {**grant["root"], "path": str(path.parent / "other")}
    elif case in {"symlink-file", "hard-link"}:
        copy_path = path.with_suffix(".copy")
        path.rename(copy_path)
        if case == "symlink-file":
            path.symlink_to(copy_path)
        else:
            os.link(copy_path, path)
    elif case in {"symlink-root", "symlink-ancestor"}:
        directory = path.parent
        real = directory.with_name(directory.name + "-real")
        directory.rename(real)
        directory.symlink_to(real, target_is_directory=True)
        if case == "symlink-ancestor":
            root = real / "subdirectory"
            root.mkdir()
            (root / path.name).write_bytes(raw)
            grant["root"]["path"] = str(directory / root.name)
            grant["root"]["inode"] = root.stat().st_ino
            original["artifact"]["path"] = str(directory / root.name / path.name)
            selected_value["location"] = original["artifact"]["path"]
            source["value_digest"] = f.select(
                "prepare-plan", "executor-handoff", "artifact", selected_value
            )
            row["items"].pop(0)
            row["items_total"] -= 1
    elif case == "unsafe-mode":
        path.chmod(0o666)
    elif case == "wrong-owner":
        real_fstat = os.fstat

        def foreign_owner(fd):
            info = real_fstat(fd)
            if stat.S_ISREG(info.st_mode):
                fields = list(info)
                fields[4] = os.geteuid() + 1
                return os.stat_result(fields)
            return info

        monkeypatch.setattr(execution.os, "fstat", foreign_owner)
    elif case == "root-inode":
        grant["root"]["inode"] += 1
    elif case == "root-device":
        grant["root"]["device"] += 1
    elif case == "wrong-bytes":
        path.write_bytes(b"short")
    elif case == "wrong-digest":
        path.write_bytes(raw.replace(b"exact plan", b"other plan"))
    elif case == "producer":
        source["producer"] = "different-actor"
    elif case == "native-digest":
        source["value_digest"] = sha256(b"wrong selected item")
    if case not in {"repository", "unauthorized", "missing-checkpoint"}:
        checkpoint["external_evidence"] = [copy.deepcopy(grant)]

    def read_original():
        checkpoint, supplied = execution.current_checkpoint(f.qualification)
        observation = copy.deepcopy(f.observation)
        values = execution.read_current_values(
            f.document,
            f.placement("baseline"),
            observation,
            f.transport,
        )
        return execution.compose_current_action(
            f.repository,
            f.document,
            f.binding,
            f.assignment,
            observation,
            checkpoint,
            supplied,
            values,
            scope="coordinator",
            client=f.transport,
        )

    if case not in {"external-reference", "external-body", "repository", "stale-token"}:
        with pytest.raises(BundleError):
            read_original()
        return
    before = copy.deepcopy(f.assignment)
    evidence = read_original()
    assert f.assignment == before
    assert evidence["values"][1]["value"] == "αβγ"
    original_output = evidence["originals"][0]
    assert original_output["source"] == source
    if case in {"external-body", "repository"}:
        assert json.loads(original_output["body"])["verdict"] == "rework"
    else:
        assert original_output["mode"] == "reference"
        assert original_output["artifact"]["path"] == str(path)
    if case == "stale-token":
        first = [
            call
            for call in f.calls
            if "plan-summary" in call and "--page-token" not in call
        ]
        assert len(first) == 2


def ordinary_original(source, *, evaluator=False, failed=False):
    report = {
        "schema": "aquarium.evaluator-assessment/v3"
        if evaluator
        else "aquarium.executor-handoff/v3",
        "work": {**source["work"], "assignment_scope": source["scope"]},
        "procedure": {
            "node": source["placement"],
            "session": {"id": source["session_id"]},
            "attempt": {"attempt_id": source["attempt_id"]},
        },
        "target": {"candidate": source["target"]},
        "native": {"public_handle": source["producer"]},
        "evidence": ["Pinned original observation"],
        "gaps": [],
        "results": [],
    }
    if evaluator:
        report["work"]["display_role"] = "Epic Evaluator"
        report["checkpoint_result"] = "pass"
        report["authority"] = {"effects": []}
        report["criteria"] = [
            {"id": "affected", "state": "met", "basis": "Original judgment"}
        ]
    report.update(
        authority={
            "effects": [],
            "allowed": ["Scoped original work"],
            "excluded": ["Native effects"],
        },
        deliverables=["Original result"],
        changed_artifacts=[],
        results=[{"fact": "Original outcome"}],
        next_owner="Coordinator",
        settlement={"outputs": []},
        checkpoint=source["placement"],
    )
    if evaluator:
        report.update(
            verdict="pass",
            technical_review={"route": "not-required"},
            executor_result_references=["original work"],
            applicability={
                "status": "current",
                "scope": source["scope"],
                "target": source["target"],
                "producer": source["producer"],
                "basis": "Same actual candidate and assigned criteria",
            },
        )
    if failed:
        report["results"] = [
            {
                **dict.fromkeys(execution.FAILURE_CONTENT, "Recorded original fact"),
                "candidate-state": "no-candidate",
                "original_operation": "delivery-operation",
                "unsettled_operations": [],
            }
        ]
        report["settlement"].update(
            original_operation="delivery-operation",
            execution_settled=True,
            descendants_settled=True,
        )
    report["assignment"] = {
        "schema": "aquarium.assignment/v3",
        "role": "evaluator" if evaluator else "executor",
        **{
            key: copy.deepcopy(report[key])
            for key in ("work", "authority", "target", "procedure")
        },
        "native": {"harness": "Codex", "public_handle": "unknown"},
        "checkpoint": source["placement"],
        "purpose": "Scoped fixture original",
        "instructions": "Return the attributed result",
        "deliverables": ["Original result"],
        "success_criteria": ["affected:whole"] if evaluator else ["original"],
        "evidence": [],
        "gaps": [],
    }
    return report


@pytest.mark.parametrize(
    "case",
    [
        "eligible",
        "historical",
        "wrong-source",
        "prepare-plan-only",
        "stale",
        "wrong-grant",
        "absent-grant",
        "unsettled",
        "descendant",
        "incomplete",
        "unauthorized",
        "wrong-transition",
        "forged-action",
        "forged-target",
        "recorded-wrong-digest",
        "recorded-missing",
        "recorded-partial",
        "missing-assignment",
        "torn-successor",
        "invented-combined",
        "coherent-states",
        "contradictory-candidate",
        "contradictory-assessment",
        "contradictory-selected",
        "partial-active-state",
        "missing-required-active-state",
    ],
)
def test_retained_manual_rework_requires_settled_original_and_current_grant(
    current_action,
    tmp_path_factory,
    case,
):
    f = current_action
    plan = f.assignment["target"]["procedure_plan"]
    plan["due_operations"] = {"deliver-work": [], "task-plan": []}
    plan["manual_rework"] = {
        "task-implement": "deliver-work",
        "task-correct": "local-correction",
        "task-plan": "task-plan",
    }
    f.document["graph"]["nodes"].append({"id": "task-plan", "use": "prepare-plan"})
    f.document["manual_rework"]["allowed_targets"].append("task-plan")
    f.binding["nodes"]["task-plan"] = copy.deepcopy(f.binding["nodes"]["prepare-plan"])
    f.placement("deliver-work").pop("evidence_from")
    f.slot("deliver-work")
    f.slot("task-plan")
    prior = f.observe("deliver-work", attempt="failed-attempt")
    prior["guidance"].update(
        allowed_actions=["session.rework"],
        allowed_manual_rework_targets=["task-plan"],
    )
    f.observation = prior
    prior_scope = execution.current_consumer(f.assignment, prior, "implementation")
    source = {
        **prior_scope,
        "item_id": "executor-handoff",
        "value_digest": sha256(b"original value"),
        "producer": "original-writer",
        "work": execution.work_identity(f.assignment),
        "target": "frozen-original-scope",
    }
    grant = {
        "reference": "approved plan change",
        "source": "coordinator",
        "decision": "approved",
        "plan_change_scope": "retain partial delta pending a new plan",
        "work": source["work"],
        "source_target": source["target"],
        "source_attempt": prior_scope,
        "revision": 30,
        "target": "task-plan",
    }
    f.assignment["authority"]["plan_change"] = copy.deepcopy(grant)
    external = tmp_path_factory.mktemp("task202-failure").resolve()
    external.chmod(0o700)
    path = external / "failure.json"
    report = ordinary_original(source, failed=True)
    if case == "incomplete":
        report["results"][0].pop("resumption_conditions")
    issued = copy.deepcopy(report["assignment"])
    if case == "missing-assignment":
        report.pop("assignment")
    raw = json.dumps(report).encode()
    path.write_bytes(raw)
    recorded = {
        "location_type": "reference",
        "location": str(path),
        "media_type": "application/json",
        "sha256_digest": sha256(raw),
        "size_bytes": len(raw),
    }
    source["value_digest"] = execution.native_value_digest("artifact", recorded)
    prior.update(
        active_items_total=1,
        active_items_truncated=False,
        active_items=[
            {
                "item_id": source["item_id"],
                "type": "artifact",
                "satisfied": True,
                "revision": 1,
                "value_truncated": False,
                "value": recorded,
            }
        ],
    )
    recovery = {
        "source": source,
        "plan_change": grant,
        "settlement": {
            "source": copy.deepcopy(source),
            "original_operation": "delivery-operation",
            "execution_settled": True,
            "descendants_settled": True,
        },
    }
    if case in {
        "historical",
        "wrong-transition",
        "torn-successor",
        "invented-combined",
    }:
        f.observation = f.observe(
            "task-plan", revision=31, attempt="reentered", number=2
        )
        mutation = {
            "schema": "podway.rework-result/v2",
            "revision": 31,
            "reactivated": False,
            "from_graph_node_id": "deliver-work",
            "to_graph_node_id": "task-plan",
            "target_attempt_id": "wrong" if case == "wrong-transition" else "reentered",
            "reason": "Original work could not produce a candidate.",
        }
        successor = copy.deepcopy(f.observation)
        if case == "torn-successor":
            successor["status"]["current"]["attempt"]["attempt_id"] = "different"
            successor["guidance"]["attempt"]["attempt_id"] = "different"
        recovery.update(
            observation=prior,
            successor_observation=successor,
            transition={
                "schema": "podway.output/v4",
                "command": "session.rework",
                "session": {
                    "id": "workflow",
                    "revision_before": 30,
                    "revision_after": 31,
                },
                "result": mutation,
            },
        )
        if case == "invented-combined":
            recovery["transition"]["result"] = {
                "schema": "podway.mutation-observation-result/v1",
                "mutation_result": mutation,
                "observation": successor,
            }
    _, original, _ = external_original(
        f, path, raw, source, mode="body", scope="implementation"
    )
    original["assignment"] = issued
    f.qualification["current_action_checkpoint"]["rework"] = recovery
    if case in {
        "coherent-states",
        "contradictory-candidate",
        "contradictory-assessment",
        "partial-active-state",
        "missing-required-active-state",
    }:
        for name, value in (
            (
                "candidate-state",
                "available" if case == "contradictory-candidate" else "no-candidate",
            ),
            (
                "assessment-state",
                "available" if case == "contradictory-assessment" else "unavailable",
            ),
        ):
            f.document["node_definitions"]["deliver-work"]["items"].append(
                {"id": name, "type": "choice", "required": True}
            )
            prior["active_items"].append(
                {
                    "item_id": name,
                    "type": "choice",
                    "revision": 1,
                    "satisfied": case != "missing-required-active-state",
                    "required_now": True,
                    "value": None if case == "missing-required-active-state" else value,
                    "value_truncated": case == "partial-active-state",
                }
            )
        prior["active_items_total"] = len(prior["active_items"])
    if case == "contradictory-selected":
        f.document["node_definitions"]["baseline"]["items"].append(
            {"id": "candidate-state", "type": "choice", "required": True}
        )
        f.placement("deliver-work")["evidence_from"] = [
            {"node": "baseline", "items": ["candidate-state"]}
        ]
        f.select("baseline", "candidate-state", "choice", "available")
    if case == "wrong-source":
        plan["manual_rework"]["task-implement"] = "affected-correction"
    elif case == "prepare-plan-only":
        prior["guidance"]["allowed_manual_rework_targets"] = ["prepare-plan"]
    elif case in {"forged-action", "forged-target"}:
        recovery["observation"] = copy.deepcopy(prior)
        if case == "forged-action":
            prior["guidance"]["allowed_actions"] = []
        else:
            prior["guidance"]["allowed_manual_rework_targets"] = ["prepare-plan"]
    elif case == "recorded-wrong-digest":
        recorded["sha256_digest"] = sha256(b"different")
    elif case == "recorded-missing":
        prior["active_items"] = []
        prior["active_items_total"] = 0
    elif case == "recorded-partial":
        prior["active_items"][0]["value_truncated"] = True
    elif case == "stale":
        recovery["observation"] = copy.deepcopy(prior)
        prior["status"]["session"]["revision"] += 1
        prior["guidance"]["revision"] += 1
    elif case == "wrong-grant":
        grant["target"] = "prepare-plan"
    elif case == "absent-grant":
        f.assignment["authority"].pop("plan_change")
    elif case == "unsettled":
        recovery["settlement"]["execution_settled"] = False
    elif case == "descendant":
        recovery["settlement"]["descendants_settled"] = False
    elif case == "unauthorized":
        f.assignment["authority"].pop("external_evidence")

    def inspect_originals():
        return read_retained_action(f, "implementation")

    if case in {"unauthorized", "missing-assignment"}:
        with pytest.raises(
            BundleError, match="external original authority|original assignment"
        ):
            inspect_originals()
    else:
        evidence = inspect_originals()
        if case == "historical":
            assert evidence["values"] == []
            assert evidence["rework"]["status"] == "historical-original"
            assert json.loads(evidence["rework"]["original"]["body"]) == report
        else:
            assert evidence["rework"]["status"] == (
                "eligible" if case in {"eligible", "coherent-states"} else "blocked"
            )
            if case.startswith("contradictory-") or case in {
                "partial-active-state",
                "missing-required-active-state",
            }:
                assert evidence["failure"]["status"] == "blocked"
    assert all(
        case == "contradictory-selected" and call[:2] == ("evidence", "read")
        for call in f.calls
    )


def read_retained_action(fixture, scope, *, retained_candidate=None):
    checkpoint, supplied = execution.current_checkpoint(fixture.qualification)
    observation = copy.deepcopy(fixture.observation)
    node = observation["status"]["current"]["node"]["graph_node_id"]
    values = execution.read_current_values(
        fixture.document, fixture.placement(node), observation, fixture.transport
    )
    return execution.compose_current_action(
        fixture.repository,
        fixture.document,
        fixture.binding,
        fixture.assignment,
        observation,
        checkpoint,
        supplied,
        values,
        scope=scope,
        retained_candidate=retained_candidate,
        client=fixture.transport,
    )


@pytest.mark.parametrize(
    "case",
    [
        "available",
        "negative-ee",
        "global-negative-current-pass",
        "scoped-fail-matches-original",
        "scoped-inconclusive-matches-original",
        "global-pass-scoped-fail",
        "global-pass-scoped-inconclusive",
        "scoped-fail-original-met",
        "scoped-inconclusive-original-met",
        "scoped-fail-original-unverified",
        "scoped-inconclusive-original-unmet",
        "applicable-ee",
        "pinned-application",
        "no-candidate",
        "incomplete",
        "wrong-copy",
        "wrong-ee",
        "wrong-ee-scope",
        "missing-ee",
        "missing-applicability",
        "contrary-applicability",
        "wrong-applicability-digest",
        "missing-ee-assignment",
        "captured-assignment",
        "torn-assignment-capture",
        "malformed-criteria",
        "missing-due-criteria",
        "duplicate-criteria",
        "contradictory-criteria",
        "invalid-compound-summary",
        "pass-with-unmet-due",
        "explicit-pass-with-unmet-due",
        "unknown-impact-direct",
        "unknown-impact-pinned",
        "known-impact-direct",
        "contrary-pinned-proof",
    ],
)
def test_retained_affected_cut_blocks_no_candidate_and_conflicting_assessment_state(
    current_action, case
):
    negative_checkpoint = {
        "scoped-fail-matches-original": ("rework", "unmet", "unmet"),
        "scoped-inconclusive-matches-original": (
            "evidence-needed",
            "unverified",
            "unverified",
        ),
        "global-pass-scoped-fail": ("pass", "met", "unmet"),
        "global-pass-scoped-inconclusive": ("pass", "met", "unverified"),
        "scoped-fail-original-met": ("rework", "met", "unmet"),
        "scoped-inconclusive-original-met": ("evidence-needed", "met", "unverified"),
        "scoped-fail-original-unverified": ("rework", "unverified", "unmet"),
        "scoped-inconclusive-original-unmet": ("rework", "unmet", "unverified"),
    }.get(case)
    f = current_action
    f.assignment["target"]["candidate"] = "candidate"
    f.assignment["target"]["procedure_plan"]["due_operations"] = {"baseline": []}
    f.placement("baseline")["evidence_from"] = [
        {"node": "deliver-work", "items": ["executor-handoff", "candidate-state"]},
    ]
    f.document["node_definitions"]["deliver-work"]["items"].append(
        {
            "id": "candidate-state",
            "type": "choice",
            "required": True,
        }
    )
    failed = case in {"no-candidate", "incomplete", "wrong-copy"}
    f.select(
        "deliver-work",
        "candidate-state",
        "choice",
        "no-candidate" if failed else "available",
    )
    originals = []
    sources = [("deliver-work", "executor-handoff")]
    if not failed and case != "missing-ee":
        f.placement("baseline")["evidence_from"].append(
            {
                "node": "assess-affected",
                "items": ["evaluator-assessment"],
            }
        )
        sources.append(("assess-affected", "evaluator-assessment"))
    for node, item in sources:
        evaluator = node == "assess-affected"
        source = {
            "session_id": "workflow",
            "placement": node,
            "attempt_id": f"{node}-attempt",
            "item_id": item,
            "producer": "ee" if evaluator else "writer",
            "work": execution.work_identity(f.assignment),
            "target": "other-candidate"
            if evaluator and case == "wrong-ee"
            else "candidate",
            "scope": "affected-epic"
            if evaluator and case != "wrong-ee-scope"
            else "affected-result",
        }
        report = ordinary_original(source, evaluator=evaluator, failed=failed)
        if case == "incomplete":
            report["results"][0].pop("resumption_conditions")
        if evaluator and negative_checkpoint:
            verdict, original_state, scoped_state = negative_checkpoint
            report["assignment"]["success_criteria"] = ["affected:due"]
            due = {"id": "due", "state": original_state, "basis": "Original due part"}
            report["criteria"] = [
                {
                    "id": "affected",
                    "parts": [
                        due,
                        {
                            "id": "later",
                            "state": "met" if verdict == "pass" else scoped_state,
                            "basis": "Separate later obligation",
                        },
                    ],
                },
            ]
            report.update(
                verdict=verdict,
                checkpoint_result="fail" if scoped_state == "unmet" else "inconclusive",
                checkpoint_assessment={
                    "phase": "affected-epic",
                    "state": scoped_state,
                    "criteria": [
                        {
                            "id": "affected",
                            "parts": [{**due, "state": scoped_state}],
                        },
                    ],
                    "basis": "Exact affected checkpoint judgment",
                },
            )
        issued = copy.deepcopy(report["assignment"])
        proof = None
        if evaluator:
            if case == "negative-ee":
                report.update(
                    verdict="rework",
                    checkpoint_result="fail",
                    findings=[{"id": "still-due", "state": "unmet"}],
                )
                report["criteria"][0]["state"] = "unmet"
                report["criteria"].append(
                    {
                        "id": "downstream",
                        "state": "unverified",
                        "basis": "Future evidence remains due",
                    }
                )
            if case == "applicable-ee":
                report["criteria"][0].update(
                    state="not-applicable", basis="Excluded from the assigned target"
                )
            if case in {"global-negative-current-pass", "explicit-pass-with-unmet-due"}:
                report["verdict"] = "rework"
                if case == "explicit-pass-with-unmet-due":
                    report["criteria"][0]["state"] = "unmet"
                report["checkpoint_assessment"] = {
                    "phase": "affected-epic",
                    "state": "met",
                    "criteria": copy.deepcopy(report["criteria"]),
                    "basis": "Exact affected checkpoint judgment",
                }
                report["criteria"].append(
                    {
                        "id": "later-owner",
                        "state": "unmet",
                        "basis": "An independent later gate still requires evidence",
                    }
                )
            if case == "pass-with-unmet-due":
                report["criteria"][0]["state"] = "unmet"
            if case == "malformed-criteria":
                report["criteria"] = [None]
            if case == "missing-due-criteria":
                report["criteria"][0]["id"] = "unrelated-but-typed"
            if case == "duplicate-criteria":
                report["criteria"].append(copy.deepcopy(report["criteria"][0]))
            if case in {"contradictory-criteria", "invalid-compound-summary"}:
                if case == "invalid-compound-summary":
                    report["criteria"][0]["state"] = "pending"
                report["criteria"][0]["parts"] = [
                    {
                        "id": "whole",
                        "state": "met"
                        if case == "invalid-compound-summary"
                        else "unmet",
                        "basis": "Original part judgment",
                    },
                ]
            if case in {"known-impact-direct", "unknown-impact-direct"}:
                report["applicability"]["unknown_impact"] = (
                    case == "unknown-impact-direct"
                )
            if case in {
                "missing-applicability",
                "pinned-application",
                "wrong-applicability-digest",
                "unknown-impact-pinned",
            }:
                proof = report.pop("applicability")
            if case in {"unknown-impact-pinned", "contrary-pinned-proof"}:
                proof = {**(proof or report["applicability"]), "unknown_impact": True}
            if case == "contrary-applicability":
                report["applicability"]["status"] = "unverified"
            if case == "missing-ee-assignment":
                report.pop("assignment")
            if case in {"captured-assignment", "torn-assignment-capture"}:
                body = json.dumps(issued)
                reference = {
                    "path": "issued-ee.json",
                    "bytes": len(body.encode()),
                    "sha256": sha256(body.encode()),
                }
                issued = {
                    "reference": reference,
                    "body": body + (" " if case == "torn-assignment-capture" else ""),
                }
                report["assignment"] = reference
        raw = json.dumps(report).encode()
        path = f.repository / f"{item}.json"
        path.write_bytes(raw)
        artifact = {
            "path": str(path),
            "media_type": "application/json",
            "sha256": sha256(raw),
            "bytes": len(raw),
        }
        source["value_digest"] = f.select(
            node,
            item,
            "artifact",
            {
                "location_type": "path",
                "location": str(path),
                "media_type": "application/json",
                "sha256_digest": sha256(raw),
                "size_bytes": len(raw),
            },
        )
        original = {"source": source, "artifact": artifact, "assignment": issued}
        if proof and case != "missing-applicability":
            original["applicability"] = {
                **proof,
                "report_sha256": sha256(b"unrelated")
                if case == "wrong-applicability-digest"
                else sha256(raw),
            }
        originals.append(original)
    f.qualification["current_action_checkpoint"] = {"originals": originals}
    f.observation["active_items"] = [
        {
            "item_id": "candidate-state",
            "value": "no-candidate" if case == "no-candidate" else "available",
        },
        {
            "item_id": "assessment-state",
            "value": "unavailable" if failed else "available",
        },
    ]
    if case in {"missing-ee-assignment", "torn-assignment-capture"}:
        with pytest.raises(BundleError, match="[Oo]riginal assignment") as error:
            read_retained_action(f, "coordinator")
        assert error.value.code == "not-established"
        return
    evidence = read_retained_action(f, "coordinator")
    if case in {
        "available",
        "negative-ee",
        "global-negative-current-pass",
        "scoped-fail-matches-original",
        "scoped-inconclusive-matches-original",
        "applicable-ee",
        "pinned-application",
        "captured-assignment",
        "known-impact-direct",
    }:
        assert "failure" not in evidence
        if negative_checkpoint or case in {
            "negative-ee",
            "global-negative-current-pass",
        }:
            [ee] = [
                row
                for row in evidence["originals"]
                if row["source"]["producer"] == "ee"
            ]
            original = json.loads(ee["body"])
            if negative_checkpoint:
                assert original["verdict"] == verdict
                assert original["checkpoint_result"] == report["checkpoint_result"]
                assert (
                    original["checkpoint_assessment"] == report["checkpoint_assessment"]
                )
                assert original["criteria"] == report["criteria"]
                return
            assert original["verdict"] == "rework"
            if case == "negative-ee":
                assert original["checkpoint_result"] == "fail"
                assert original["findings"] == [{"id": "still-due", "state": "unmet"}]
                assert original["criteria"][-1]["state"] == "unverified"
            else:
                assert original["checkpoint_result"] == "pass"
                assert original["criteria"][-1]["state"] == "unmet"
    else:
        assert evidence["failure"]["status"] == "blocked"
        assert evidence["failure"].get("check-state") == (
            "not-designed-not-run" if case == "no-candidate" else None
        )


@pytest.mark.parametrize("case", ["opt-out", "no-slot", "slot-only"])
def test_current_context_preserves_legacy_opt_out_and_no_slot_dispatch(
    current_action, task_context, case
):
    f = current_action
    if case == "opt-out":
        f.binding["entrypoints"] = ["epic-squad"]
        output = execution.execution_context(
            f.repository,
            roots=["definitions"],
            entrypoint="epic-squad",
            qualification=f.qualification,
            client=f.transport,
            opt_out=True,
        )
        assert output["status"] == "podway-inapplicable"
        assert f.calls == []
        return
    inspect, invocation, _, _ = task_context
    original = copy.deepcopy(invocation)
    node = "local-settle" if case == "slot-only" else "document"
    result = inspect("group", node)
    assert result["status"] == "active"
    assert result["expected"]["operation"]["node"] == f"group/{node}"
    assert result["evidence"] == []
    roles = result["operation"].get("role_slots", [])
    if case == "slot-only":
        [writer] = [row for row in roles if row["duty"] == "delivery"]
        assert writer["selector"] == "local-settlement-writer"
    else:
        assert roles == []
    assert invocation == original


def handler_review_case(path, ordinal, route="herdr"):
    scope = {
        "work": {"task": "TASK-200"},
        "goal_revision": 1,
        "candidate": "tree-a",
        "finding_digest": sha256(b"findings"),
        "permitted_delta": ["owned.txt"],
    }
    basis = {
        "review_scope": scope,
        "effective_route": route,
        "prior_ordinal": ordinal - (path == "fresh"),
    }
    state = "waived" if route == "waived" else "complete"
    findings = [{"id": "L1", "severity": "low"}]
    receipt = {
        "route": route,
        "state": state,
        "operation": "op-one",
        "producer": "provider",
        "checked_target": "tree-a",
        "direction": "planned",
        "ordinal": ordinal,
        "kind": "work-unit" if ordinal < 4 else "remediation-confirmation",
        "mode": "remediation-eligible" if ordinal < 4 else "confirmation-only",
        "goal_revision": 1,
        "work": scope["work"],
        "backend": "verified" if route == "mulgae" else "not-provided",
        "counts": {"critical": 0, "high": 0, "medium": 0, "low": 1, "info": 0},
        "findings_sha256": sha256(execution.canonical_json(findings)),
        "terminal_receipt": {
            "operation": "op-one",
            "state": state,
            "settled": True,
            "checked_target": "tree-a",
        },
    }
    if route == "waived":
        basis["waiver_authority"] = "user-approved-waiver"
        receipt.update(
            provenance="coordinator-waiver", authority=basis["waiver_authority"]
        )
    selected = {
        "technical_review": receipt,
        "findings": findings,
        "verification": "pass",
        "dispositions": {
            "L1": {
                "status": "resolved",
                "reference": "resolution-original",
                "authority": "owner",
                "finding_sha256": sha256(execution.canonical_json(findings[0])),
            }
        },
    }
    exact = {
        **scope,
        "route": route,
        "ordinal": ordinal,
        "kind": receipt["kind"],
        "mode": receipt["mode"],
    }
    selected["confirmation_authority"] = {
        "source": "user",
        "decision": "fix-and-review",
        "reference": "auth-one",
        "scope": exact,
        "consumed": True,
        "consumption": {
            "scope": exact,
            "authority": "auth-one",
            "reservation": "reserved-one",
            "operation": "op-one",
        },
    }
    return basis, selected, exact


def a6_original(repository, name, data):
    raw = json.dumps(data).encode()
    (repository / name).write_bytes(raw)
    return {
        "path": name,
        "bytes": len(raw),
        "sha256": sha256(raw),
        "media_type": "application/json",
    }


@pytest.mark.parametrize("path", ["fresh", "prior"])
@pytest.mark.parametrize("ordinal", [1, 4, 5])
@pytest.mark.parametrize("route", ["mulgae", "herdr", "subagent-review", "waived"])
def test_handler_joins_exact_settled_review_and_preserves_historical_authority(
    tmp_path, path, ordinal, route
):
    basis, selected, _ = handler_review_case(path, ordinal, route)
    if ordinal == 5:
        with pytest.raises(BundleError, match="historical confirmation original"):
            execution.handler_review_facts(basis, selected, route, path)
        return
    control = execution.handler_review_facts(basis, selected, route, path)
    assert control["assessment-ordinal"] == ordinal
    assignment = {"authority": {"finding_dispositions": ["owner"]}}
    rows, clear = execution.handler_findings(tmp_path, assignment, selected, control)
    assert rows == selected["findings"] and not clear
    finding = rows[0]
    scope = {
        "finding": finding["id"],
        "finding_sha256": sha256(execution.canonical_json(finding)),
        "review_operation": "op-one",
        "target": "tree-a",
    }
    check = a6_original(
        tmp_path,
        "check.json",
        {
            "outcome": "pass",
            "exit_code": 0,
            "target": "tree-a",
            "producer": "verifier",
            "command": ["focused-test"],
        },
    )
    verification = a6_original(
        tmp_path,
        "verify.json",
        {
            **scope,
            "outcome": "pass",
            "producer": "verifier",
            "original_check": check,
        },
    )
    selected["dispositions"]["L1"]["original"] = a6_original(
        tmp_path,
        "closure.json",
        {
            **scope,
            "decision": "resolved",
            "authority": "owner",
            "verification": verification,
        },
    )
    assert execution.handler_findings(tmp_path, assignment, selected, control)[1]
    (tmp_path / "verify.json").write_text("{}")
    assert not execution.handler_findings(tmp_path, assignment, selected, control)[1]
    if ordinal == 4:
        selected["technical_review"]["kind"] = "work-unit"
        with pytest.raises(BundleError):
            execution.handler_review_facts(basis, selected, route, path)


@pytest.mark.parametrize(
    "case", ["canonical", "self", "missing", "cycle", "unresolved", "wrong-digest"]
)
def test_a7_handler_duplicate_finding_requires_an_independently_closed_canonical(
    tmp_path, case
):
    basis, selected, _ = handler_review_case("fresh", 1, "herdr")
    control = execution.handler_review_facts(basis, selected, "herdr", "fresh")
    assignment = {"authority": {"finding_dispositions": ["owner"]}}
    first = {"id": "first", "severity": "medium"}
    second = {"id": "second", "severity": "medium"}
    rows = selected["findings"] = [first, second]
    receipt = control["receipt"]
    receipt["findings_sha256"] = sha256(execution.canonical_json(rows))
    receipt["counts"] = dict.fromkeys(receipt["counts"], 0)
    receipt["counts"]["medium"] = 2
    check = a6_original(
        tmp_path,
        "duplicate-check.json",
        {
            "outcome": "pass",
            "exit_code": 0,
            "target": control["candidate"],
            "producer": "verifier",
            "command": ["focused-check"],
        },
    )

    def closure(finding, status, duplicate=None):
        exact = {
            "finding": finding["id"],
            "finding_sha256": sha256(execution.canonical_json(finding)),
            "review_operation": receipt["operation"],
            "target": control["candidate"],
        }
        proof = {"duplicate_of": duplicate["id"]} if duplicate else {}
        full_proof = {
            **proof,
            "duplicate_finding_sha256": sha256(execution.canonical_json(duplicate)),
        }
        if case == "wrong-digest":
            full_proof["duplicate_finding_sha256"] = sha256(b"previous review")
        verification = a6_original(
            tmp_path,
            finding["id"] + "-verification.json",
            {
                **exact,
                **full_proof,
                "outcome": "pass",
                "producer": "verifier",
                "original_check": check,
            },
        )
        return {
            "status": status,
            "finding_sha256": exact["finding_sha256"],
            "original": a6_original(
                tmp_path,
                finding["id"] + "-closure.json",
                {
                    **exact,
                    **proof,
                    "decision": status,
                    "authority": "owner",
                    "verification": verification,
                },
            ),
        }

    destination = {
        "self": first,
        "missing": {"id": "absent", "severity": "medium"},
    }.get(case, second)
    selected["dispositions"] = {
        "first": closure(first, "verified-duplicate", destination),
        "second": closure(second, "verified-duplicate", first)
        if case == "cycle"
        else closure(second, "resolved"),
    }
    if case == "unresolved":
        selected["dispositions"].pop("second")
    assert execution.handler_findings(tmp_path, assignment, selected, control)[1] is (
        case == "canonical"
    )


def handler_snapshot_case(repository, kind, *, additions=False, read_only_base=None):
    def git(*arguments):
        return subprocess.run(
            ["git", "-C", str(repository), *arguments], capture_output=True, check=True
        ).stdout

    if read_only_base is None:
        git("init", "-q")
        git("config", "user.name", "Fixture")
        git("config", "user.email", "fixture@example.invalid")
    context, origin, acceptance, grant, reports = handler_case(repository, kind)
    references = handler_report_references(repository, reports)
    before, after = b"Contents before\n", b"Approved update\n"
    (repository / "owned.txt").write_bytes(before)
    (repository / "README.md").write_text("Unchanged record\n")
    (repository / "CHANGELOG.md").write_text("## Unreleased\n")
    if additions:
        (repository / "removed.txt").write_bytes(b"Remove me\n")
    base = read_only_base
    if base is None:
        git("add", ".")
        git("commit", "-qm", "Fixture base")
        base = git("rev-parse", "HEAD").decode().strip()
    (repository / "owned.txt").write_bytes(after)
    changes = {
        "owned.txt": {
            "before": sha256(before),
            "after": sha256(after),
            "before_mode": "100644",
            "after_mode": "100644",
        }
    }
    if additions:
        new = b"Untracked before commit\n"
        (repository / "new.txt").write_bytes(new)
        (repository / "removed.txt").unlink()
        extra = {
            "new.txt": {
                "before": None,
                "after": sha256(new),
                "before_mode": None,
                "after_mode": "100644",
            },
            "removed.txt": {
                "before": sha256(b"Remove me\n"),
                "after": None,
                "before_mode": "100644",
                "after_mode": None,
            },
        }
        changes.update(extra)
        context["paths"] = list(changes)
        origin["paths"] = context["paths"]
    grant.update(target=context["candidate"], paths=context["paths"])
    context["assignment"]["authority"]["commit_grants"] = [copy.deepcopy(grant)]
    decisions = {
        "lifecycle": {
            "decision": "exact-edit",
            "path": "owned.txt",
            "before": sha256(before),
            "after": sha256(after),
            "text": "Approved update",
            "authority": "lifecycle",
            "reason": "Approved transition",
        },
        "record": {
            "decision": "no-edit",
            "path": "README.md",
            "before": sha256(b"Unchanged record\n"),
            "after": sha256(b"Unchanged record\n"),
            "authority": "record",
            "reason": "Existing record applies",
        },
        "release_note": {
            "decision": "intentional-no-note",
            "path": "CHANGELOG.md",
            "before": sha256(b"## Unreleased\n"),
            "after": sha256(b"## Unreleased\n"),
            "open_target": "## Unreleased",
            "authority": "release decision",
            "reason": "Existing release rules apply",
        },
    }
    acceptance.update(
        decisions=copy.deepcopy(decisions),
        change_sha256=sha256(execution.canonical_json(changes)),
    )
    packet = {
        "context": context,
        "change_origin": origin,
        "assessments": references,
        "grant": grant,
        "acceptance": acceptance,
        "decisions": decisions,
        "snapshot": {
            "base": base,
            "target": context["candidate"],
            "changes": changes,
        },
        "submission_state": "not-submitted",
    }
    return git, context["assignment"], packet


@pytest.mark.parametrize("kind", ["member-task", "pre-validation-remediation"])
@pytest.mark.parametrize("additions", [False, True])
def test_handler_checks_exact_acceptance_then_recovers_original_commit(
    tmp_path, kind, additions
):
    git, assignment, packet = handler_snapshot_case(tmp_path, kind, additions=additions)
    accepted = execution.handler_commit_resolution(
        tmp_path, assignment, packet, "new-commit"
    )
    assert accepted["effects"] == []
    for field in ("lifecycle", "record", "release_note"):
        wrong = copy.deepcopy(packet)
        wrong["decisions"][field]["after"] = sha256(b"wrong bytes")
        wrong["acceptance"]["decisions"] = wrong["decisions"]
        with pytest.raises(BundleError, match="Actual state differs"):
            execution.handler_commit_resolution(
                tmp_path, assignment, wrong, "new-commit"
            )
    git("add", "--", *packet["context"]["paths"])
    git("commit", "-qm", "Apply exact fixture")
    commit = git("rev-parse", "HEAD").decode().strip()
    tree = git("rev-parse", "HEAD^{tree}").decode().strip()
    snapshot = packet["snapshot"]
    snapshot.update(commit=commit, tree=tree, residue_sha256=sha256(b""))
    grant = packet["grant"]
    grant.update(consumed=True, consumed_by="commit-op")
    assignment["authority"]["commit_grants"] = [copy.deepcopy(grant)]
    actual = {
        "grant": grant["id"],
        "commit": commit,
        "parent": snapshot["base"],
        "tree": tree,
        "paths": packet["context"]["paths"],
        "operation": "commit-op",
        "effect_verified": True,
        "acceptance_sha256": sha256(execution.canonical_json(packet["acceptance"])),
    }
    packet.update(original_commit=actual, submission_state="settled-verified")
    verified = execution.handler_commit_resolution(
        tmp_path, assignment, packet, "verified-existing"
    )
    assert verified["verified_commit"] == actual
    assert verified["effects"] == []
    with pytest.raises(BundleError):
        execution.handler_commit_resolution(tmp_path, assignment, packet, "new-commit")
    (tmp_path / "owned.txt").write_text("Unexpected hook residue")
    with pytest.raises(BundleError, match="residue"):
        execution.handler_commit_resolution(
            tmp_path, assignment, packet, "verified-existing"
        )
    session = {
        "session": {"id": "workflow"},
        "goal_revision": 1,
        "current": {
            "node": {"graph_node_id": "task-goal-basis"},
            "attempt": {"attempt_id": "later"},
        },
    }
    request = a6_original(tmp_path, "commit.request.json", {"reference": "commit-op"})
    result = a6_original(
        tmp_path,
        "commit.result.json",
        {
            "reference": "commit-op",
            "request_sha256": request["sha256"],
            "settled": True,
            "commit_resolution": packet,
        },
    )
    history = {
        "handler_operations": [
            {
                "kind": "commit",
                "subject": grant["id"],
                "session_id": "workflow",
                "goal_revision": 1,
                "state": "settled-verified",
                "operation": "commit-op",
                "request": request,
                "result": result,
            }
        ]
    }
    with pytest.raises(BundleError):
        execution.handler_retained_commit(tmp_path, assignment, session, {})
    assert (
        execution.handler_retained_commit(tmp_path, assignment, session, history)[
            "commit"
        ]
        == commit
    )


@pytest.mark.parametrize("disposition", ["not-achieved", "superseded"])
def test_handler_completed_negative_keeps_commit_and_requires_actual_authority(
    tmp_path, disposition
):
    context, _, _, _, _ = handler_case(tmp_path, "member-task")
    assignment = context["assignment"]
    work = execution.work_identity(assignment)
    commit = {"commit": "exact-commit", "effect_verified": True}
    basis = {
        "target": "candidate",
        "boundary": "completed",
        "work": work,
        "goal_revision": 1,
        "commit": commit,
        "criterion_groups": {
            key: [[key, "whole"]] for key in execution.HANDLER_CRITERIA
        },
    }
    basis_sha = sha256(execution.canonical_json(basis))
    rows = [
        {
            "criterion_id": key,
            "status": "not_applicable"
            if disposition == "superseded"
            else "unsatisfied",
            "reason": "Exact retained assessment",
        }
        for key in execution.HANDLER_CRITERIA
    ]
    report = {
        "schema": "aquarium.evaluator-assessment/v3",
        "work": {"display_role": "Epic Evaluator"},
        "authority": {"effects": []},
        "target": {"candidate": "candidate"},
        "verdict": "evidence-needed",
        "criteria": [
            {"id": key, "state": "unverified"} for key in execution.HANDLER_CRITERIA
        ],
        "criterion_projection": {
            "goal_revision": 1,
            "basis_sha256": basis_sha,
            "outcome": disposition,
            "rows": rows,
        },
    }
    facts = {
        ("task-goal-basis", "completion-boundary"): "completed",
        ("task-goal-assessment", "evaluator-goal-outcome"): "not-achieved",
        ("task-goal-assessment", "evaluator-verdict"): report["verdict"],
        ("task-goal-assessment", "evaluator-applicability"): {"outcome": "pass"},
        ("task-goal-assessment", "native-criterion-projection"): {"outcome": "pass"},
    }
    observation = {"status": {"goal_revision": 1}}
    authority = {
        "source": "user",
        "recorded_by": "coordinator",
        "reference": "actual-original",
        "decision": "superseded"
        if disposition == "superseded"
        else "assessed-stop-and-handoff",
        "basis_sha256": basis_sha,
        "report_sha256": sha256(execution.canonical_json(report)),
        "goal_revision": 1,
        "work": work,
        "preserved_commit": commit,
    }
    accepted = execution.handler_assessment_boundary(
        assignment,
        observation,
        basis,
        report,
        facts,
        "task-goal-proof-decision",
        authority,
    )
    assert accepted["outcome"] == disposition
    assert accepted["preserved_commit"] == commit
    for invalid in (
        None,
        {**authority, "recorded_by": "operator"},
        {**authority, "preserved_commit": None},
    ):
        with pytest.raises(BundleError):
            execution.handler_assessment_boundary(
                assignment,
                observation,
                basis,
                report,
                facts,
                "task-goal-proof-decision",
                invalid,
            )


@pytest.mark.parametrize(
    "case",
    [
        "dispatch",
        "unknown",
        "author",
        "pending",
        "stale-attempt",
        "fresh-original",
        "retained-original",
        "wrong-operation",
        "omitted-author",
        "tagged-author",
        "tagged-author-missing-proof",
        "tagged-author-foreign-proof",
        "tagged-author-bad-settlement",
    ],
)
def test_archived_handler_current_issues_uses_original_v2_ee_authority(tmp_path, case):
    import adaptive_roles as roles
    from test_adaptive_roles_unit import slot_claim
    from test_procedure_alignment_contracts import historical_package_file

    binding = parse_definition(
        historical_package_file("adaptive/reusable/epic-handler-goal.binding.json")
    )
    context, _, _, _, _ = handler_case(tmp_path, "member-task")
    assignment = context["assignment"]
    assignment["target"]["procedure_plan"]["family"] = "goal"
    assignment["authority"].update(writer_grant={"id": "unrelated"}, effects=["work"])
    node = "task-current-issues"
    status = {
        "session": {"id": "workflow", "revision": 19, "lifecycle": "running"},
        "procedure": binding["procedure"],
        "goal_revision": 1,
        "current": {
            "node": {
                "graph_node_id": node,
                "node_type": "action",
                "node_definition_id": node,
            },
            "attempt": {"attempt_id": "fresh-attempt", "attempt_number": 1},
        },
    }
    proof_path = "prior" if case == "retained-original" else "fresh"
    basis, selected, _ = handler_review_case(proof_path, 1)
    control = execution.handler_review_facts(basis, selected, "herdr", proof_path)
    selected.update(
        review_scope=basis["review_scope"],
        authors=[
            {
                "route": "native",
                "public_handle": "provider",
                "runtime_session": "runtime-provider",
            },
            {
                "route": "native",
                "public_handle": "writer",
                "runtime_session": "runtime-writer",
            },
        ],
    )
    control["receipt"]["terminal_receipt"]["instance"] = selected["authors"][0]
    checkpoint = {}
    if case.startswith("tagged-author"):
        investigation = "task-investigate"
        earlier = copy.deepcopy(status)
        earlier["session"]["revision"] -= 1
        earlier["current"]["node"].update(
            graph_node_id=investigation, node_definition_id=investigation
        )
        earlier["current"]["attempt"]["attempt_id"] = "original-investigation"
        issued = copy.deepcopy(assignment)
        issued.update(
            checkpoint=investigation,
            procedure={"node": investigation, "native": earlier},
        )
        issued["target"].update(
            base="original-base", active_operation={"type": "action"}
        )
        (investigator_slot,) = binding["nodes"][investigation]["role_slots"]
        roles.slot_assignment(
            issued,
            investigator_slot,
            roles.role_slot_profile(
                issued, investigator_slot["role"], investigator_slot["scope"]
            ),
        )
        actor = selected["authors"][1]
        prepared, report = issue_readonly_investigation(tmp_path, issued, actor)
        report.update({field: issued[field] for field in roles.ISSUED_FIELDS})
        reservation = {
            "assignment": issued,
            "request": prepared["request"],
            "instance": actor,
        }
        intaken, observation, _ = intake_readonly_investigation(
            reservation, prepared["issued_assignment"], report
        )
        assert intaken["status"] == "intaken"
        settled = roles.settle(intaken["reservation"], observation)
        assert settled["status"] == "settled"
        author = a6_original(tmp_path, "author.json", report)
        origin = {
            "artifact": author,
            "source": {
                "placement": investigation,
                "session_id": "workflow",
                "attempt_id": "original-investigation",
                "producer": "writer",
                "work": execution.work_identity(assignment),
                "scope": "task-investigation",
                "target": roles._assigned_target(issued),
            },
            "role_reservation": settled["reservation"],
        }
        if case == "tagged-author-foreign-proof":
            origin["source"]["session_id"] = "foreign-workflow"
        if case == "tagged-author-bad-settlement":
            origin["role_reservation"]["settlement"]["operation"]["reference"] = (
                "foreign-operation"
            )
        if case != "tagged-author-missing-proof":
            checkpoint["originals"] = [origin]
    else:
        author = a6_original(
            tmp_path,
            "author.json",
            {
                "schema": "aquarium.executor-handoff/v3",
                "work": assignment["work"],
                "native": selected["authors"][1],
            },
        )
    assignment["target"]["authors"] = ["writer"]
    delivery = {
        "work_authors": {
            "authors": ["writer"],
            "target": "tree-a",
            "reports": {"writer": author},
        }
    }
    if case == "omitted-author":
        selected["authors"].pop()
    slot = {
        "role": "Epic Evaluator",
        "scope": "review-evidence",
        "duty": "verification",
    }
    claim = slot_claim(assignment, slot, "writer" if case == "author" else "ee")
    if case == "unknown":
        claim["observation"]["ready"] = False
    definition = {"type": "action", "title": "Exact current review"}
    hosted = {"instance": claim, "operation_state": "not-submitted"}

    def current():
        return execution.handler_review_dispatch(
            assignment,
            status,
            definition,
            binding,
            control,
            selected,
            {**checkpoint, "hosted_review": hosted},
            delivery,
        )

    if case in {"tagged-author-missing-proof", "tagged-author-foreign-proof"}:
        with pytest.raises(BundleError, match="lacks matching settled author proof"):
            current()
        return
    if case == "tagged-author-bad-settlement":
        with pytest.raises(
            BundleError, match="Settled role result does not bind the raw report"
        ):
            current()
        return
    if case == "omitted-author":
        with pytest.raises(BundleError, match="omits or changes"):
            current()
        return
    if case == "author":
        with pytest.raises(BundleError, match="not independent"):
            current()
        return
    result = current()
    if case == "unknown":
        assert result["status"] == "instance-required"
        return
    assert result["status"] == "dispatch-ready"
    brief = result["dispatch"]
    assert brief["checkpoint"] == node and brief["role"] == "evaluator"
    assert brief["work"]["assignment_scope"] == "review-evidence"
    assert brief["authority"]["effects"] == []
    assert not {"writer_grant", "commit_grants"} & brief["authority"].keys()
    assert result["frame"]["review_operation"] == "op-one"
    if case == "tagged-author":
        assert set(brief["target"]["authors"]) == {"provider", "writer"}
        assert delivery["work_authors"]["reports"]["writer"] == author
        return
    if case == "dispatch":
        return
    hosted["reservation"] = {
        "assignment": copy.deepcopy(brief),
        "instance": {
            key: brief["native"][key]
            for key in ("route", "public_handle", "runtime_session")
        },
        "request": {"reference": "issued-once", "bytes": "exact original request"},
    }
    if case == "stale-attempt":
        hosted["reservation"]["assignment"]["target"]["original_review"]["attempt"] = (
            "past"
        )
        with pytest.raises(BundleError, match="attempt or original operation"):
            current()
    elif case == "pending":
        pending = current()
        assert pending["status"] == "recover-original"
        assert pending["reservation"]["request"]["reference"] == "issued-once"
    else:
        reservation = hosted["reservation"]
        actor, request = reservation["instance"], reservation["request"]
        report = {
            "schema": "aquarium.evaluator-assessment/v3",
            "assignment": reservation["assignment"],
            "native": actor,
            **{key: brief[key] for key in ("work", "procedure", "authority", "target")},
            "evidence": ["Attributable exact settled review"],
            "gaps": [],
            "findings": [],
            "verdict": "pass",
            "checkpoint_result": "pass",
            "criteria": [{"id": "review-evidence", "state": "met"}],
        }
        original = {
            "status": "complete",
            "mode": "body",
            "media_type": "application/json",
            "body": json.dumps(report),
            "instance": actor,
            "request": request,
            "receipt": {"reference": request["reference"]},
        }
        settlement = {
            "basis": "current-observation",
            "instance": actor,
            "request": request,
            "operation": {
                "reference": request["reference"],
                "status": "completed",
                "settled": True,
            },
            "ready": True,
            "modifying_descendants": [],
            "outputs": [],
        }
        hosted.update(original=original, settlement=settlement)
        if case == "retained-original":
            status["current"]["attempt"].update(
                attempt_id="newer-attempt", attempt_number=2
            )
            hosted["applicability"] = {
                "issued": result["frame"],
                "current": {**result["frame"], "attempt": "newer-attempt"},
                "report_sha256": sha256(original["body"].encode()),
                "status": "applicable",
                "basis": "Same original receipt, work and current target",
            }
        elif case == "wrong-operation":
            original["receipt"]["reference"] = "wrong-operation"
            assert current()["reason"] == "original-operation-mismatch"
            return
        reused = current()
        assert reused["status"] == "supported"
        assert reused["producer"] == "ee"
        assert reused["report_sha256"] == sha256(original["body"].encode())
        assert "dispatch" not in reused


@pytest.mark.parametrize("mode", ["new-commit", "verified-existing", "blocked"])
def test_packaged_handler_commit_discovery_is_after_a_checked_new_resolution(
    tmp_path, mode
):
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    client, invocation, state, retained = retained_pair_case(
        tmp_path, "goal", "epic-handler-goal", "epic-handler"
    )
    placement = {
        "new-commit": "task-commit",
        "verified-existing": "task-postcommit",
        "blocked": "task-commit-decision",
    }[mode]
    observe_placement(state, retained, "base", placement)
    before = copy.deepcopy(invocation)
    result = execution.execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="epic-handler",
        qualification=invocation,
        client=client,
    )
    assert result["expected"]["operation"]["node"] == f"base/{placement}"
    assert result["operation"]["role"] == "coordinator"
    offers = [row for row in result["affordances"] if row.get("effect") == "commit"]
    if mode == "new-commit":
        assert offers == [
            {
                "effect": "commit",
                "owner": "existing-writer-or-task-commit",
                "owner_entries": ["adaptive_finalization.apply_owner_effect"],
                "requires_grant": True,
                "requires_settlement": True,
            }
        ]
    else:
        assert offers == []
    assert invocation == before and not (tmp_path / ".podway").exists()


@pytest.mark.parametrize(
    "case",
    [
        "exact",
        "missing",
        "uncertain",
        "copied",
        "wrong-citation",
        "wrong-reason",
        "stale-fence",
        "envelope-mismatch",
        "mode-mismatch",
        "observation-fence",
    ],
)
@pytest.mark.parametrize("wrapped", [False, True])
def test_handler_root_retry_preserves_actual_settled_rows_and_same_attempt(
    tmp_path, case, wrapped
):
    from types import SimpleNamespace

    session = "00000000-0000-4000-8000-000000000002"
    workspace = "00000000-0000-4000-8000-000000000001"
    node = {"graph_node_id": "task-goal-outcome"}
    attempt = {
        "attempt_id": "00000000-0000-4000-8000-000000000003",
        "attempt_number": 1,
    }
    criteria = [
        {
            "criterion_id": key,
            "status": "satisfied",
            "reason": "Current fact",
            "evidence": ["task-goal-assessment"],
        }
        for key in sorted(execution.HANDLER_CRITERIA)
    ]
    submitted = copy.deepcopy(criteria)
    if case in ("wrong-reason", "stale-fence"):
        submitted[0]["reason"] = "Different original reason"
    if case == "wrong-citation":
        submitted[0]["evidence"] = ["task-goal-basis"]
    # Released v0.2.17 guidance deliberately omits reason and citations.
    recorded = [
        {
            "criterion_id": row["criterion_id"],
            "statement": "Read the original",
            "status": row["status"],
        }
        for row in submitted
    ]
    request = {
        "schema": "podway.criterion-assessment-many-input/v1",
        "workspace_uuid": workspace,
        "session_id": session,
        "session_revision": 8,
        "attempt_id": attempt["attempt_id"],
        "goal_revision": 2,
        "idempotency_key": "original-key",
        "assessments": submitted,
    }
    digest_input = {
        "protocol_major": 1,
        "command": "goal.assess_criteria",
        "workspace_id": workspace,
        "preconditions": {
            "attempt_id": attempt["attempt_id"],
            "goal_revision": 2,
            "session_id": session,
            "session_revision": 8,
        },
        "payload": {
            "actor": None,
            "assessments": [{**row, "items": []} for row in submitted],
        },
    }
    if wrapped:
        digest_input["return_observation"] = True
    digest = sha256(
        json.dumps(digest_input, sort_keys=True, separators=(",", ":")).encode()
    )
    results = [
        {
            "criterion_id": row["criterion_id"],
            "status": row["status"],
            "reason": row["reason"],
            "citations": [{"reference_graph_node_id": key} for key in row["evidence"]],
        }
        for row in submitted
    ]
    native = {
        "schema": "podway.outcome-lookup-result/v1",
        "idempotency_key": request["idempotency_key"],
        "found": case != "uncertain",
        "outcome": {
            "recorded_at": "2026-01-01T00:00:00.000Z",
            "scope": "session",
            "request_digest": digest,
            "response": {
                "schema": "podway.output/v4",
                "command": "goal.assess_criteria",
                "workspace": {"uuid": workspace},
                "session": {"id": session, "revision_before": 8, "revision_after": 9},
                "result": {
                    "schema": "podway.criterion-assessment-many-result/v1",
                    **node,
                    "attempt_id": attempt["attempt_id"],
                    "goal_revision": 2,
                    "revision": 9,
                    "mode": "assessment",
                    "results": results,
                    "complete": True,
                    "determined_outcome": "achieved",
                },
            },
        },
    }
    if case == "copied":
        native["outcome"]["request_digest"] = sha256(b"earlier operation")
    if wrapped != (case == "envelope-mismatch"):
        response = native["outcome"]["response"]
        wrap_a7_native_receipt(response)
        if case == "observation-fence":
            response["result"]["observation"]["status"]["session"]["revision"] = 17
    if case == "uncertain":
        native["outcome"] = None
    observation = {
        "status": {
            "session": {"id": session, "revision": 9},
            "current": {"node": node, "attempt": attempt},
            "goal_revision": 2,
            "procedure": {"digest": "native-pin"},
        },
        "guidance": {
            "node": node,
            "attempt": attempt,
            "revision": 9,
            "procedure_digest": "native-pin",
            "goal": {
                "revision": 2,
                "criteria": recorded,
                "determined_outcome": "achieved",
            },
        },
        "mutation_templates": [
            {
                "command": "session.retry",
                "preconditions": {
                    "session_id": session,
                    "session_revision": 9,
                    "attempt_id": attempt["attempt_id"]
                    if case != "stale-fence"
                    else "stale",
                },
            }
        ],
    }

    def lookup(arguments, command, schemas):
        assert arguments == [
            "outcome",
            "lookup",
            "--idempotency-key",
            "original-key",
            "--if-workspace-uuid",
            workspace,
        ]
        assert command == "outcome.lookup" and schemas == {
            "podway.outcome-lookup-result/v1"
        }
        return native

    original = (
        None
        if case == "missing"
        else {
            "request": a6_original(tmp_path, "native.json", request),
            "authority": "recovery-authority",
        }
    )
    if case == "mode-mismatch":
        original["with_observation"] = not wrapped
    result = execution.handler_root_retry(
        tmp_path,
        SimpleNamespace(read=lookup),
        observation,
        {"criteria": criteria, "outcome": "achieved"},
        original,
    )
    expected = {
        "exact": "outcome-ready",
        "wrong-citation": "same-node-retry",
        "wrong-reason": "same-node-retry",
        "stale-fence": "retry-fence-required",
    }
    if case == "observation-fence" and not wrapped:
        expected[case] = "outcome-ready"
    assert result["status"] == expected.get(case, "recover-original")
    if case == "uncertain":
        assert result["original"] == original


def wrap_a7_native_receipt(response):
    session = response["session"]
    mutation = response["result"]
    response["workspace"]["latest_workspace_sequence"] = 27
    response["result"] = {
        "schema": "podway.mutation-observation-result/v1",
        "workspace_sequence": 27,
        "mutation_result": mutation,
        "observation": {
            "schema": "podway.observation-result/v6",
            "status": {
                "session": {"id": session["id"], "revision": session["revision_after"]},
                "current": {
                    "node": {
                        "graph_node_id": mutation.get(
                            "target_graph_node_id", mutation["graph_node_id"]
                        )
                    },
                    "attempt": {
                        "attempt_id": mutation.get(
                            "target_attempt_id", mutation["attempt_id"]
                        )
                    },
                },
            },
        },
    }


@pytest.mark.parametrize(
    "case",
    [
        "unused",
        "pending",
        "uncertain",
        "unknown",
        "copy",
        "foreign-operation",
        "stale-operation",
        "wrong-transition",
        "wrong-record",
        "duplicate-direction",
        "duplicate-transition",
        "mode-mismatch",
        "envelope-mismatch",
        "digest-mismatch",
    ],
)
@pytest.mark.parametrize("wrapped", [False, True])
def test_a6_handler_confirmation_uses_current_reservation_and_original_native_transition(
    tmp_path, case, wrapped
):
    from types import SimpleNamespace

    context, _, _, _, _ = handler_case(tmp_path, "member-task")
    assignment = context["assignment"]
    assignment["authority"]["review"] = {"route": "herdr"}
    basis, selected, exact = handler_review_case("fresh", 5)
    work = execution.work_identity(assignment)
    basis["review_scope"]["work"] = work
    exact["work"] = work
    direction = selected["confirmation_authority"]
    original = {k: v for k, v in direction.items() if k != "consumption"}
    original["consumed"] = False
    assignment["authority"]["user_directions"] = [original]
    session = "00000000-0000-4000-8000-000000000002"
    workspace = "00000000-0000-4000-8000-000000000001"
    earlier = "00000000-0000-4000-8000-000000000004"
    target = "00000000-0000-4000-8000-000000000005"
    current = "00000000-0000-4000-8000-000000000006"
    status = {
        "session": {"id": session, "revision": 21},
        "goal_revision": 1,
        "procedure": {"digest": sha256(b"exact native source")},
        "current": {
            "node": {"graph_node_id": "task-review-herdr"},
            "attempt": {"attempt_id": current},
        },
    }
    request = {
        "workspace_uuid": workspace,
        "session_id": session,
        "session_revision": 10,
        "attempt_id": earlier,
        "goal_revision": 1,
        "idempotency_key": "authorizing-original",
        "actor": "coordinator",
        "reason": "Actual original confirmation direction",
        "option_id": "owned-correction",
    }
    digest = sha256(
        json.dumps(
            {
                "protocol_major": 1,
                "command": "session.decide",
                **({"return_observation": True} if wrapped else {}),
                "workspace_id": workspace,
                "preconditions": {
                    key: request[key]
                    for key in (
                        "session_id",
                        "session_revision",
                        "attempt_id",
                        "goal_revision",
                    )
                },
                "payload": {
                    key: request[key] for key in ("actor", "reason", "option_id")
                },
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    )
    reply = {
        "schema": "podway.outcome-lookup-result/v1",
        "found": True,
        "idempotency_key": request["idempotency_key"],
        "outcome": {
            "scope": "session",
            "request_digest": digest,
            "response": {
                "schema": "podway.output/v4",
                "command": "session.decide",
                "workspace": {"uuid": workspace},
                "session": {"id": session, "revision_before": 10, "revision_after": 11},
                "result": {
                    "schema": "podway.decision-result/v2",
                    "graph_node_id": "task-issues-decision",
                    "attempt_id": earlier,
                    "attempt_number": 4,
                    "option_id": "owned-correction",
                    "effect": "advance",
                    "target_graph_node_id": "task-correction-writer",
                    "target_attempt_id": target,
                    "revision": 11,
                    "session_state": "running",
                    "record": {
                        "procedure_digest": status["procedure"]["digest"],
                        "goal_revision": 1,
                        "session_id": session,
                        "session_revision": 11,
                        "attempt_id": earlier,
                        "graph_node_id": "task-issues-decision",
                        "option_id": "owned-correction",
                        "effect": "advance",
                        "target_graph_node_id": "task-correction-writer",
                        "reason": request["reason"],
                        "actor": request["actor"],
                    },
                },
            },
        },
    }
    if case == "wrong-transition":
        reply["outcome"]["response"]["result"]["target_attempt_id"] = "copied"
    if case == "wrong-record":
        reply["outcome"]["response"]["result"]["record"]["actor"] = "another-actor"
    if case == "digest-mismatch":
        reply["outcome"]["request_digest"] = sha256(b"unverified authorizing request")
    if wrapped != (case == "envelope-mismatch"):
        wrap_a7_native_receipt(reply["outcome"]["response"])
    reservation = {
        "kind": "review",
        "subject": "op-one",
        "session_id": session,
        "goal_revision": 1,
        "placement": "task-review-herdr",
        "attempt_id": earlier if case == "stale-operation" else current,
        "observed_revision": 21,
        "operation": "different-operation" if case == "foreign-operation" else "op-one",
        "route": "herdr",
        "target": "tree-a",
        "reference": "reserved-one",
        "authority": "auth-one",
        "scope": exact,
        "direction": direction,
        "user_direction": a6_original(tmp_path, "user.json", original),
        "authorizing_request": a6_original(tmp_path, "transition.json", request),
        "authorizing_target_attempt": target,
        "state": case
        if case in {"pending", "uncertain", "unknown"}
        else "not-submitted",
    }
    if case == "mode-mismatch":
        reservation["authorizing_with_observation"] = not wrapped
    basis.update(
        next_ordinal=5,
        operation="op-one",
        review_authority=assignment["authority"]["review"],
        confirmation_authority=direction,
    )
    checkpoint = {"handler_operations": [] if case == "copy" else [reservation]}
    if case in {"duplicate-direction", "duplicate-transition"}:
        second = {
            **reservation,
            "subject": "op-two",
            "operation": "op-two",
            "reference": "reserved-two",
        }
        if case == "duplicate-direction":
            second["authorizing_request"] = a6_original(
                tmp_path,
                "another-transition.json",
                {**request, "attempt_id": "another-decision"},
            )
        else:
            second["authority"] = "different-user-direction"
            second["direction"] = {**direction, "reference": second["authority"]}
        checkpoint["handler_operations"].append(second)

    reads = []

    def lookup(arguments, command, schemas):
        reads.append(arguments)
        assert (
            arguments
            == [
                "outcome",
                "lookup",
                "--idempotency-key",
                "authorizing-original",
                "--if-workspace-uuid",
                workspace,
            ]
            and command == "outcome.lookup"
        )
        assert schemas == {"podway.outcome-lookup-result/v1"}
        return reply

    client = SimpleNamespace(read=lookup)
    if case not in {"unused", "pending", "uncertain", "unknown"}:
        with pytest.raises(BundleError):
            execution.handler_review_leaf(
                tmp_path, client, assignment, status, "herdr", basis, checkpoint
            )
    else:
        result = execution.handler_review_leaf(
            tmp_path, client, assignment, status, "herdr", basis, checkpoint
        )
        assert result["status"] == ("ready" if case == "unused" else "recover-original")
        if case != "unused":
            assert result["reservation"] == reservation
        reservation["state"] = "settled-verified"
        assert (
            execution.handler_confirmation(
                tmp_path,
                client,
                assignment,
                status,
                reservation,
                direction,
                exact,
                checkpoint,
            )
            == original["reference"]
        )
    if case in {
        "copy",
        "foreign-operation",
        "stale-operation",
        "duplicate-direction",
        "duplicate-transition",
    }:
        assert not reads


@pytest.mark.parametrize(
    "case", ["absent", "pending", "unknown", "wrong-attempt", "clear"]
)
def test_a6_handler_commit_uses_current_ledger_instead_of_earlier_acceptance(
    tmp_path, monkeypatch, case
):
    context, _, accepted, grant, _ = handler_case(tmp_path, "member-task")
    assignment = context["assignment"]
    node = "task-commit"
    status = {
        "session": {"id": "live-session", "revision": 14},
        "goal_revision": 1,
        "current": {
            "node": {"graph_node_id": node},
            "attempt": {"attempt_id": "commit-attempt"},
        },
    }
    packet = {
        "grant": grant,
        "acceptance": accepted,
        "decisions": {},
        "submission_state": "not-submitted",
    }
    facts = {
        ("task-acceptance", field): {"outcome": "pass"}
        for field in (
            "acceptance-basis-current",
            "commit-resolution-current",
        )
    }
    facts.update(
        {
            ("task-acceptance", key): value
            for key, value in {
                "commit-resolution-mode": "new-commit",
                "acceptance-source": accepted["source"],
                "accepted-target": accepted["target"],
                "acceptance-authority": accepted["authority"],
                "grant-kind": grant["kind"],
                "grant-status": "unused-applicable",
            }.items()
        }
    )
    monkeypatch.setattr(
        execution,
        "handler_control_inputs",
        lambda *args: (facts, {("task-acceptance", "original-evidence"): packet}),
    )
    invoked = []

    def verify(*args, **kwargs):
        invoked.append(args[-1])
        return {"acceptance": accepted, "grant": grant}

    monkeypatch.setattr(execution, "handler_commit_resolution", verify)
    operation = {
        "kind": "commit",
        "subject": grant["id"],
        "session_id": "live-session",
        "goal_revision": 1,
        "placement": node,
        "observed_revision": 14,
        "attempt_id": "other-attempt" if case == "wrong-attempt" else "commit-attempt",
        "state": case if case in {"pending", "unknown"} else "not-submitted",
    }
    options = ({"handler_operations": [] if case == "absent" else [operation]}, [])
    args = (
        tmp_path,
        assignment,
        {"nodes": {node: {}}},
        {},
        {"status": status},
        options,
        [],
    )
    if case in {"absent", "wrong-attempt"}:
        with pytest.raises(BundleError):
            execution.handler_control(*args)
    else:
        got = execution.handler_control(*args)
        assert got["status"] == ("verified" if case == "clear" else "recover-original")
    assert invoked == (["new-commit"] if case == "clear" else [])


@pytest.mark.parametrize(
    "case",
    [
        "review",
        "reuse",
        "reuse-missing",
        "reuse-self-authored",
        "reuse-foreign-task",
        "reuse-unreadable",
        "not-applicable",
        "missing",
        "stale",
        "failed",
        "omitted-author",
        "missing-authors",
        "wrong-candidate",
        "t232-harness-only",
        "t232-partial",
        "t232-contradictory",
        "t232-foreign",
    ],
)
def test_a6_handler_rendered_delivery_consumes_resolved_native_receipt(tmp_path, case):
    context = ui_context("task-ui-review", "review-current", task="TASK-207")
    context["work"]["repository"] = str(tmp_path)
    reviewer = ui_reviewer("assign", context)
    reviewer["assignment"]["work"]["repository"] = str(tmp_path)
    for identity in ("expected", "observation"):
        reviewer["claim"][identity]["work_scope"]["repository"] = str(tmp_path)
    actor = reviewer["claim"]["observation"]
    context["producer"] = reviewer["claim"]["observation"]["public_handle"]
    observation = {"status": {"session": {"id": context["session_id"]}}}
    native_author = {
        "route": "native",
        "public_handle": "original-author",
        "runtime_session": "original-runtime",
    }
    if case == "omitted-author":
        native_author["runtime_session"] = actor["runtime_session"]
    original_author = a6_original(
        tmp_path,
        "ui-author.json",
        {
            "schema": "aquarium.executor-handoff/v3",
            "work": context["work"],
            "target": {"candidate": "candidate-b"},
            "native": native_author,
        },
    )
    work = {
        "work": context["work"],
        "target": {
            "candidate": "candidate-old"
            if case == "wrong-candidate"
            else "candidate-b",
            "authors": ["original-author"],
            "role_evidence": {
                "task-delivery": {
                    "original_authors": (
                        {}
                        if case == "missing-authors"
                        else {"original-author": original_author}
                    )
                }
            },
        },
    }
    route = (
        "reuse"
        if case.startswith("reuse")
        else case
        if case == "not-applicable"
        else "review"
    )
    slice_row = {**ui_slice(), "impact": "changed"}
    identity = {field: slice_row[field] for field in execution.UI_SLICE_FIELDS}
    raw = b"fixture rendered artifact"
    (tmp_path / "capture.png").write_bytes(raw)
    capture = {
        "path": "capture.png",
        "media_type": "image/png",
        "sha256": sha256(raw),
        "bytes": len(raw),
    }
    native_receipt = {}
    if case.startswith("t232-"):
        from test_adaptive_roles_unit import herdr_actor

        native_receipt["native"] = {
            "t232-harness-only": {"harness": "codex", "execution": {"cli": "codex"}},
            "t232-partial": {"public_handle": actor["public_handle"]},
            "t232-contradictory": {
                **herdr_actor("herdr-core"),
                "execution": {"route": "native"},
            },
            "t232-foreign": herdr_actor("herdr-tui"),
        }[case]
    receipt = a6_original(
        tmp_path,
        "rendered.json",
        {
            **native_receipt,
            "receipt_id": "rendered",
            "target": "candidate-b",
            "basis_attempt": "ui-basis-attempt",
            "attempt": "prior-review" if case == "stale" else "review-current",
            "producer": context["producer"],
            "verified": True,
            "outcome": "fail" if case == "failed" else "pass",
            "slices": [
                {
                    **identity,
                    "outcome": "fail" if case == "failed" else "pass",
                    "evidence": [capture],
                }
            ],
        },
    )
    report = {
        "receipt": receipt,
        "receipt_id": "rendered",
        "review_context": context,
        "reviewer": reviewer,
        "resolved_evidence": [
            {
                "state": "resolved",
                "slice": identity,
                "artifact": capture,
                "source": {
                    **context,
                    "target": "candidate-b",
                    "item_id": "capture",
                    "value_digest": sha256(b"native record"),
                },
            }
        ],
    }
    basis = {
        "route": route,
        "inputs": {
            "target": "candidate-b",
            "basis_attempt": "ui-basis-attempt",
            "slices": [slice_row],
            "browser_available": True,
        },
    }
    if route == "reuse":
        slice_row = ui_slice()
        prior = slice_row["prior"]
        original = prior["original"]
        prior_receipt = a6_original(
            tmp_path,
            "previous-ui.json",
            {
                "receipt_id": "prior-ui",
                "work": {
                    **context["work"],
                    **({"task": "TASK-OTHER"} if case == "reuse-foreign-task" else {}),
                },
                "target": original["target"],
                "producer": "independent-prior-ui",
                "native": {
                    "route": "native",
                    "public_handle": "independent-prior-ui",
                    "runtime_session": native_author["runtime_session"]
                    if case == "reuse-self-authored"
                    else "independent-prior-runtime",
                },
                "verified": True,
                "outcome": "pass",
                "slices": [
                    {
                        **{key: original[key] for key in execution.UI_SLICE_FIELDS},
                        "outcome": "pass",
                    }
                ],
            },
        )
        original["receipt"] = {"id": "prior-ui", "sha256": prior_receipt["sha256"]}
        if case != "reuse-missing":
            prior["receipt"] = prior_receipt
        if case == "reuse-unreadable":
            (tmp_path / prior_receipt["path"]).unlink()
        prior["association"]["receipt"] = original["receipt"]
        prior["unchanged"]["receipt"] = original["receipt"]
        basis["inputs"]["slices"] = [slice_row]
    values = [
        {
            "placement": "task-ui-basis",
            "item_id": "ui-basis",
            "attempt_id": "ui-basis-attempt",
        }
    ]
    if case != "missing":
        values.append(
            {
                "placement": "task-ui-review",
                "item_id": "ui-review",
                "attempt_id": "review-current",
            }
        )
    source = {
        **context,
        "item_id": "ui-review",
        "value_digest": sha256(b"exact native artifact"),
        "target": "candidate-b",
    }
    if case.startswith("reuse-"):
        with pytest.raises(
            BundleError,
            match="prior UI receipt|JSON evidence pin|Cannot read definition",
        ):
            execution.handler_ui_delivery(
                tmp_path, work, observation, values, basis, route, report, source
            )
        return
    result = execution.handler_ui_delivery(
        tmp_path, work, observation, values, basis, route, report, source
    )
    assert result["route"] == (
        "blocked"
        if case
        in {
            "missing",
            "stale",
            "failed",
            "omitted-author",
            "missing-authors",
            "wrong-candidate",
            "t232-partial",
            "t232-contradictory",
            "t232-foreign",
        }
        else route
    ), result
    if case in ("review", "t232-harness-only"):
        assert not result["gaps"] and result["covered"][0]["source"] == "review"


@pytest.mark.parametrize(
    "case",
    [
        "exact",
        "missing",
        "wrong-stale-attempt",
        "wrong-stale-original",
        "wrong-applicability",
        "recover-before",
        "recover-before-copy",
        "recover-after",
        "recover-copied",
        "recover-missing",
        "wrong-decision",
        "repeat-page",
        "changed-fence",
        "wrong-bounds",
        "stale-full-original",
        "stale-missing-full",
        "stale-wrong-operation",
        "stale-swapped-original",
    ],
)
def test_a6_handler_reentry_requires_retained_correction_without_fallback(
    tmp_path, case
):
    from types import SimpleNamespace

    context, _, _, _, _ = handler_case(tmp_path, "member-task")
    assignment = context["assignment"]
    recovery = case.startswith("recover-") or case == "wrong-decision"
    consumer = {
        "session_id": "workflow",
        "placement": "task-verification-basis",
        "attempt_id": "verification-reentry",
        "scope": "task-verification-basis",
    }
    work = execution.work_identity(assignment)
    valid_producer = case in {"recover-before", "recover-before-copy"}
    clipped = case.startswith("stale-")
    placed = "task-implement" if valid_producer else "task-correct"
    source = {
        "session_id": "workflow",
        "placement": placed,
        "attempt_id": "completed-producer",
        "item_id": "original-evidence",
        "work": work,
        "target": "corrected-target",
        "scope": "task-implementation"
        if placed == "task-implement"
        else "task-correction",
        "producer": "to",
        "value_digest": sha256(b"original native item"),
    }

    def retained(source, report, filename):
        raw = json.dumps(report).encode()
        path = Path(filename)
        with execution.directory(tmp_path, path.parent, create=True) as parent:
            descriptor = os.open(
                path.name, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600, dir_fd=parent
            )
            with os.fdopen(descriptor, "wb") as output:
                output.write(raw)
        artifact = {
            "path": filename,
            "sha256": sha256(raw),
            "bytes": len(raw),
            "media_type": "application/json",
        }
        source["value_digest"] = execution.native_value_digest(
            "artifact", typed(artifact)
        )
        return {
            "source": source,
            "artifact": artifact,
            "support_for": consumer,
            "assignment": report["assignment"],
            "applicability": {
                "source": source,
                "consumer": consumer,
                "target": source["target"],
                "status": "applicable",
                "basis": "Original target is the subject of this rework",
                "artifact_sha256": artifact["sha256"],
                "rework_trace": 12 if case == "wrong-applicability" else 13,
            },
        }

    def typed(artifact):
        return {
            "location_type": "path",
            "location": artifact["path"],
            "sha256_digest": artifact["sha256"],
            "media_type": artifact["media_type"],
            "size_bytes": artifact["bytes"],
        }

    def native_item(artifact):
        return {
            "item_id": "original-evidence",
            "value": json.dumps(typed(artifact)),
            "value_truncated": False,
        }

    report = ordinary_original(source)
    report["results"] = [{"candidate-state": "candidate", "outcome": "pass"}]
    report["settlement"].update(
        execution_settled=True, descendants_settled=True, original_operation="work-op"
    )
    prefix = ("evidence-" + "a" * 199 + "/") * 11 if clipped else ""
    native_original = retained(source, report, prefix + "candidate.json")
    original = native_original
    if case in {"recover-before-copy", "stale-swapped-original"}:
        original = retained(
            {**source},
            {**report, "evidence": ["Different report"]},
            prefix + "substitute.json",
        )
    originals = [] if case == "missing" else [original]
    origin = "task-recovery-decision" if recovery else "task-correction-decision"
    rework = {
        "trace_sequence": 13,
        "kind": "declared",
        "from_graph_node_id": origin,
        "to_graph_node_id": consumer["placement"],
        "target_attempt_id": consumer["attempt_id"],
        "reactivated": False,
        "reason": "Verify the settled candidate",
        "recorded_at": "2026-11-22T12:00:00.000Z",
    }

    def attempt(seq, node, attempt_id, validity="stale", lifecycle="completed"):
        return {
            "trace_sequence": seq,
            "graph_node_id": node,
            "node_definition_id": node,
            "attempt_id": attempt_id,
            "attempt_number": 1,
            "validity": validity,
            "lifecycle": lifecycle,
            "goal_revision": 1,
        }

    decisions = []
    stale = [
        attempt(12, origin, "rework-decision"),
        attempt(10, "task-result-assessment", "later-result"),
    ]
    valid = [
        attempt(13, consumer["placement"], consumer["attempt_id"], "valid", "active")
    ]
    if recovery:
        stale.insert(1, attempt(11, "task-recover-evidence", "recovered-action"))
        decisions.append(
            {
                "trace_sequence": 12,
                "graph_node_id": origin,
                "attempt_id": "rework-decision",
                "session_id": "workflow",
                "session_revision": 40,
                "procedure_digest": "native-pin",
                "goal_revision": 1,
                "option_id": "unavailable" if case == "wrong-decision" else "recovered",
                "effect": "rework",
                "target_graph_node_id": consumer["placement"],
                "reason": rework["reason"],
                "recorded_at": rework["recorded_at"],
                "references": [
                    {
                        "state": "resolved",
                        "source_graph_node_id": "task-recover-evidence",
                        "source_attempt_id": "recovered-action",
                        "source_attempt_number": 1,
                        "items_digest": sha256(b"native recovery-state snapshot"),
                    }
                ],
            }
        )
        recovery_source = {
            **source,
            "placement": "task-recover-evidence",
            "attempt_id": "recovered-action",
            "scope": "coordinator",
            "producer": "coordinator",
        }
        recovered = ordinary_original(recovery_source)
        recovered["candidate"] = {
            "source": original["source"],
            "artifact": original["artifact"]
            if case != "recover-copied"
            else {
                **original["artifact"],
                "path": "another-candidate.json",
            },
        }
        if case != "recover-missing":
            recovery_original = retained(recovery_source, recovered, "recovery.json")
            originals.append(recovery_original)
            stale[1]["items"] = [
                native_item(recovery_original["artifact"]),
                {
                    "item_id": "recovery-state",
                    "value": "recovered",
                    "value_truncated": False,
                },
            ]
    producer = attempt(
        7,
        placed,
        "different-producer" if case == "wrong-stale-attempt" else source["attempt_id"],
    )
    producer["items"] = [
        native_item(
            {**native_original["artifact"], "path": "copied.json"}
            if case == "wrong-stale-original"
            else native_original["artifact"]
        )
    ]
    if clipped:
        producer["items"][0]["value"] = producer["items"][0]["value"][:2048]
        producer["items"][0]["value_truncated"] = True
        producer["items"].append(
            {
                "item_id": "candidate-state",
                "value": "candidate",
                "value_truncated": False,
            }
        )
        producer["items_total"] = 2
    if valid_producer:
        valid.append({**producer, "validity": "valid"})
        if original is not native_original:
            originals.append(
                {
                    key: value
                    for key, value in native_original.items()
                    if key != "support_for"
                }
            )
    else:
        stale.append(producer)
        # A previous implementation is present but cannot replace a settled correction.
        valid.append(attempt(3, "task-implement", "old-implementation", "valid"))

    current = {
        "node": {"graph_node_id": consumer["placement"]},
        "attempt": {"attempt_id": consumer["attempt_id"], "attempt_number": 2},
    }
    frame = {
        "schema": "podway.status-result/v5",
        "tier": "verbose",
        "session": {"id": "workflow", "revision": 41},
        "goal_revision": 1,
        "procedure": {"digest": "native-pin"},
        "current": current,
        "trace_length": 13,
    }

    def window(stream, limit, cursor):
        filtered = [row for row in stream if row["trace_sequence"] < cursor]
        entries = filtered[:limit]
        return {
            "entries": entries,
            "trace_truncated": len(filtered) > limit,
            "trace_window": {
                "first_sequence": entries[-1]["trace_sequence"],
                "last_sequence": entries[0]["trace_sequence"],
            }
            if entries
            else None,
        }

    def page(cursor):
        return {
            **frame,
            "current_trace_history": window(valid, 32, cursor),
            "stale_attempt_history": window(stale, 1, cursor),
            "decision_history": window(decisions, 1, cursor),
            "rework_history": window([rework], 6, cursor),
        }

    requested = []

    lookup = None
    if clipped and case != "stale-missing-full":
        request = {
            "workspace_uuid": "workspace",
            "session_id": "workflow",
            "session_revision": 24,
            "attempt_id": producer["attempt_id"],
            "idempotency_key": "complete-before-rework",
        }
        items = [
            {
                "item_id": "original-evidence",
                "type": "artifact",
                "value": typed(original["artifact"]),
            },
            {"item_id": "candidate-state", "type": "choice", "value": "candidate"},
        ]
        original["native_completion"] = a6_original(
            tmp_path, "complete.json", {"request": request, "items": items}
        )
        native_artifact = native_original["artifact"]
        # Independent spelling of the released recorded-items author-order digest.
        native_items = [
            {
                "id": "original-evidence",
                "value": {
                    "kind": "artifact",
                    "location_kind": "local_path",
                    "location": native_artifact["path"],
                    "digest": native_artifact["sha256"],
                    "size_bytes": native_artifact["bytes"],
                    "media_type": "application/json",
                },
            },
            {
                "id": "candidate-state",
                "value": {"kind": "choice", "value": "candidate"},
            },
        ]

        def digest(value):
            return sha256(
                json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
            )

        identity = {
            "protocol_major": 1,
            "command": "session.complete",
            "workspace_id": "workspace",
            "preconditions": {
                key: request[key]
                for key in ("session_id", "session_revision", "attempt_id")
            },
            "payload": {},
            "return_observation": True,
        }
        successor = {
            "node": {"graph_node_id": "task-focused-check"},
            "attempt": {"attempt_id": "original-focused"},
        }
        response = {
            "schema": "podway.output/v4",
            "command": "session.complete",
            "workspace": {"uuid": "workspace", "latest_workspace_sequence": 44},
            "session": {"id": "workflow", "revision_before": 24, "revision_after": 25},
            "result": {
                "schema": "podway.mutation-observation-result/v1",
                "workspace_sequence": 44,
                "mutation_result": {
                    "schema": "podway.stage-transition-result/v3",
                    "transition": "complete",
                    "session_state": "running",
                    "revision": 25,
                    "from_graph_node_id": placed,
                    "from_attempt_id": producer["attempt_id"],
                    "to_graph_node_id": "task-focused-check",
                    "to_attempt_id": "original-focused",
                },
                "observation": {
                    "schema": "podway.observation-result/v6",
                    "status": {
                        "session": {"id": "workflow", "revision": 25},
                        "current": successor,
                        "goal_revision": 1,
                    },
                    "guidance": {
                        **successor,
                        "procedure_digest": "native-pin",
                        "revision": 25,
                        "readback": [
                            {
                                "state": "resolved",
                                "source_graph_node_id": placed,
                                "source_attempt_id": producer["attempt_id"],
                                "source_attempt_number": 1,
                                "items_digest": digest(native_items),
                            }
                        ],
                    },
                },
            },
        }
        lookup = {
            "schema": "podway.outcome-lookup-result/v1",
            "found": True,
            "idempotency_key": request["idempotency_key"],
            "outcome": {
                "scope": "session",
                "request_digest": digest(identity)
                if case != "stale-wrong-operation"
                else sha256(b"unrelated completion"),
                "response": response,
            },
        }

    def read(args, command, schemas):
        if command == "outcome.lookup":
            assert args == [
                "outcome",
                "lookup",
                "--idempotency-key",
                "complete-before-rework",
                "--if-workspace-uuid",
                "workspace",
            ]
            assert schemas == {"podway.outcome-lookup-result/v1"} and lookup is not None
            return lookup
        assert command == "session.status" and schemas == {"podway.status-result/v5"}
        cursor = int(args[3])
        assert args == [
            "status",
            "--verbose",
            "--history-before",
            str(cursor),
            "--if-session-id",
            "workflow",
        ]
        requested.append(cursor)
        output = page(14 if case == "repeat-page" else cursor)
        if case == "changed-fence":
            output["session"] = {**frame["session"], "revision": 42}
        if case == "wrong-bounds":
            output["stale_attempt_history"]["trace_window"] = None
        if case != "repeat-page":
            assert not output["rework_history"]["entries"]
        return output

    observation = {
        "status": page(14),
        "guidance": {**current, "revision": 41, "procedure_digest": "native-pin"},
    }
    data = {"nodes": {consumer["placement"]: {}}}
    truth = {
        "placement": "task-implement",
        "item_id": "candidate-state",
        "type": "choice",
        "value": "candidate",
    }
    values = [truth]
    if valid_producer:
        values.append(
            {
                "placement": placed,
                "attempt_id": producer["attempt_id"],
                "attempt_number": 1,
                "item_id": "original-evidence",
                "type": "artifact",
                "value_digest": native_original["source"]["value_digest"],
                "value": typed(native_original["artifact"]),
            }
        )
    args = (
        tmp_path,
        assignment,
        data,
        {},
        observation,
        ({"originals": originals}, []),
        values,
    )
    client = SimpleNamespace(read=read)
    if case in {"exact", "recover-before", "recover-after", "stale-full-original"}:
        result = execution.handler_control(*args, client)
        assert result["target"] == source["target"] and result["producer"] == placed
        assert requested[:2] == ([12, 10] if not recovery else [12, 11])
    else:
        errors = {
            "recover-before-copy": "not the selected native artifact",
            "stale-missing-full": "Full native completion evidence is required",
            "stale-wrong-operation": "original native completion was not verified",
            "stale-swapped-original": "Full retained items differ",
        }
        with pytest.raises(BundleError, match=errors.get(case)):
            execution.handler_control(*args, client)


@pytest.fixture
def archived_packaged_verification_basis(current_action):
    """Keep the original Store 15 Handler Goal verification-wire subject."""
    import yaml
    from test_procedure_alignment_contracts import historical_package_file

    fixture = current_action
    fixture.binding.clear()
    fixture.binding.update(
        parse_definition(
            historical_package_file("adaptive/reusable/epic-handler-goal.binding.json")
        )
    )
    fixture.document.clear()
    fixture.document.update(
        yaml.safe_load(
            historical_package_file("adaptive/reusable/epic-handler-goal.yaml")
        )
    )
    return fixture


def verification_trace(
    sequence, node, attempt, *, validity="valid", lifecycle="completed", number=1
):
    return {
        "trace_sequence": sequence,
        "graph_node_id": node,
        "node_definition_id": node,
        "attempt_id": attempt,
        "attempt_number": number,
        "goal_revision": 1,
        "lifecycle": lifecycle,
        "validity": validity,
    }


def verification_window(*entries, truncated=False):
    return {
        "entries": list(entries),
        "trace_truncated": truncated,
        "trace_window": {
            "first_sequence": entries[-1]["trace_sequence"],
            "last_sequence": entries[0]["trace_sequence"],
        }
        if entries
        else None,
    }


def select_packaged_candidate_original(
    fixture, target, *, approved_target=None, producer="task-implement", failed=False
):
    from test_adaptive_roles_unit import slot_claim

    node = fixture.observation["status"]["current"]["node"]["graph_node_id"]
    slot = fixture.binding["nodes"][node]["role_slots"][0]
    author = a6_original(
        fixture.repository,
        "writer-identity.json",
        {
            "schema": "aquarium.executor-handoff/v3",
            "work": execution.work_identity(fixture.assignment),
            "native": {
                "route": "native",
                "public_handle": "writer",
                "runtime_session": "original-writer",
            },
        },
    )
    fixture.assignment["target"].update(
        candidate=approved_target or target,
        authors=["writer"],
        role_evidence={
            node: {
                "instances": {
                    slot["selector"]: [slot_claim(fixture.assignment, slot, "to")]
                },
                "original_authors": {"writer": author},
                "peer_views_withheld": True,
            }
        },
    )
    source = {
        "session_id": "workflow",
        "placement": producer,
        "attempt_id": f"{producer}-attempt",
        "item_id": "original-evidence",
        "scope": fixture.binding["nodes"][producer]["role_slots"][0]["scope"],
        "producer": "writer",
        "work": execution.work_identity(fixture.assignment),
        "target": target,
    }
    state = "no-candidate" if failed else "candidate"
    report = ordinary_original(source, failed=failed)
    if not failed:
        report["results"] = [{"candidate-state": state}]
    artifact = a6_original(fixture.repository, f"{producer}.json", report)
    value = {
        "location_type": "path",
        "location": artifact["path"],
        "media_type": artifact["media_type"],
        "sha256_digest": artifact["sha256"],
        "size_bytes": artifact["bytes"],
    }
    source["value_digest"] = fixture.select(
        producer, "original-evidence", "artifact", value
    )
    fixture.select(producer, "candidate-state", "choice", state)
    original = {
        "source": source,
        "artifact": artifact,
        "assignment": report["assignment"],
    }
    fixture.qualification["current_action_checkpoint"] = {"originals": [original]}
    return original


@pytest.mark.parametrize("case", ["current", "missing", "truncated", "wrong-attempt"])
def test_a8_packaged_handler_first_verification_basis_uses_native_trace(
    archived_packaged_verification_basis, case
):
    f = archived_packaged_verification_basis
    node = "task-verification-basis"
    f.observation = f.observe(node)
    select_packaged_candidate_original(f, "exact-candidate")
    active = verification_trace(
        4,
        node,
        "different" if case == "wrong-attempt" else "current",
        lifecycle="active",
    )
    current = (
        verification_window(truncated=case == "truncated")
        if case in {"missing", "truncated"}
        else verification_window(active)
    )
    f.native_reads["status", "--verbose"] = (
        "podway.status-result/v5",
        {
            **f.observation["status"],
            "schema": "podway.status-result/v5",
            "tier": "verbose",
            "trace_length": 4,
            "current_trace_history": current,
            "rework_history": verification_window(),
        },
    )
    if case != "current":
        with pytest.raises(
            BundleError, match="Current verification trace|Native history page bounds"
        ):
            archived_verification_result(f)
        return
    control, evidence = archived_verification_result(f)
    assert control == {
        "status": "candidate-current",
        "candidate-state": "candidate",
        "producer": "task-implement",
    }
    assert evidence["originals"][0]["source"]["placement"] == "task-implement"


@pytest.mark.parametrize("case", ["matching", "copied-artifact", "wrong-attempt"])
def test_a8_packaged_handler_affected_postcommit_reentry_pages_native_producer(
    archived_packaged_verification_basis, monkeypatch, case
):
    f = archived_packaged_verification_basis
    node, producer = "task-verification-basis", "task-postcommit"
    base, commit, tree = "a" * 40, "b" * 40, "c" * 40
    _, previous, packet = handler_snapshot_case(
        f.repository, "member-task", read_only_base=base
    )
    f.assignment["work"].update(previous["work"])
    acceptance, grant = packet["acceptance"], packet["grant"]
    grant.update(consumed=True, consumed_by="original-commit")
    f.assignment["authority"]["commit_grants"] = [copy.deepcopy(grant)]
    packet["context"]["assignment"]["authority"]["commit_grants"] = [
        copy.deepcopy(grant)
    ]
    packet["snapshot"].update(commit=commit, tree=tree)
    packet["submission_state"] = "settled-verified"
    packet["original_commit"] = {
        "grant": grant["id"],
        "commit": commit,
        "parent": base,
        "tree": tree,
        "paths": packet["context"]["paths"],
        "operation": "original-commit",
        "effect_verified": True,
        "acceptance_sha256": sha256(execution.canonical_json(acceptance)),
    }

    read_calls = []
    reads = {
        ("rev-parse", "--verify", "HEAD"): commit.encode(),
        (
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
            "--no-renames",
        ): b"",
        ("merge-base", "--is-ancestor", commit, commit): b"",
        ("rev-list", "--parents", "-n", "1", commit): f"{commit} {base}".encode(),
        ("rev-parse", commit + "^{tree}"): tree.encode(),
        (
            "diff-tree",
            "-r",
            "--no-commit-id",
            "--name-only",
            "-z",
            "--no-renames",
            base,
            commit,
        ): b"owned.txt\0",
    }
    for index, (path, before, after) in enumerate(
        [
            ("owned.txt", b"Contents before\n", b"Approved update\n"),
            ("README.md", b"Unchanged record\n", b"Unchanged record\n"),
            ("CHANGELOG.md", b"## Unreleased\n", b"## Unreleased\n"),
        ]
    ):
        for offset, (revision, raw) in enumerate([(base, before), (commit, after)]):
            oid = str(index * 2 + offset + 1) * 40
            reads["--literal-pathspecs", "ls-tree", "-z", revision, "--", path] = (
                f"100644 blob {oid}\t{path}\0".encode()
            )
            reads["cat-file", "blob", oid] = raw
            reads["show", f"{revision}:{path}"] = raw

    def git_readback(repository, *arguments):
        assert repository == f.repository
        read_calls.append(arguments)
        return reads[arguments]

    monkeypatch.setattr(execution, "handler_git", git_readback)
    f.observation = f.observe(node, revision=30, attempt="after-postcommit", number=2)
    select_packaged_candidate_original(f, packet["context"]["candidate"])
    consumer = execution.current_consumer(f.assignment, f.observation, node)
    artifact = a6_original(f.repository, "postcommit.json", packet)
    value = {
        "location_type": "path",
        "location": artifact["path"],
        "media_type": artifact["media_type"],
        "sha256_digest": artifact["sha256"],
        "size_bytes": artifact["bytes"],
    }
    source = {
        "session_id": "workflow",
        "placement": producer,
        "attempt_id": "postcommit-original",
        "item_id": "original-evidence",
        "scope": "coordinator",
        "producer": "co",
        "work": execution.work_identity(f.assignment),
        "target": packet["context"]["candidate"],
        "value_digest": execution.native_value_digest("artifact", value),
    }
    originals = f.qualification["current_action_checkpoint"]["originals"]
    originals.append(
        {
            "source": source,
            "artifact": artifact,
            "support_for": consumer,
            "applicability": {
                "source": source,
                "consumer": consumer,
                "target": source["target"],
                "artifact_sha256": artifact["sha256"],
                "rework_trace": 13,
                "status": "applicable",
                "basis": "Historical commit still applies",
            },
        }
    )
    origin = "task-postcommit-decision"
    current = verification_window(
        verification_trace(
            13, node, consumer["attempt_id"], lifecycle="active", number=2
        )
    )
    rework = {
        "trace_sequence": 13,
        "kind": "declared",
        "from_graph_node_id": origin,
        "to_graph_node_id": node,
        "target_attempt_id": consumer["attempt_id"],
        "reactivated": False,
        "reason": "Affected postcommit verification",
    }
    first = {
        **f.observation["status"],
        "schema": "podway.status-result/v5",
        "tier": "verbose",
        "trace_length": 13,
        "current_trace_history": current,
        "rework_history": verification_window(rework),
        "stale_attempt_history": verification_window(
            verification_trace(12, origin, "postcommit-decision", validity="stale"),
            truncated=True,
        ),
    }
    old = {
        **verification_trace(
            11,
            producer,
            "other-attempt" if case == "wrong-attempt" else source["attempt_id"],
            validity="stale",
        ),
        "items": [
            {
                "item_id": "original-evidence",
                "value_truncated": False,
                "value": json.dumps(
                    {**value, "location": "different.json"}
                    if case == "copied-artifact"
                    else value
                ),
            }
        ],
    }
    f.native_reads["status", "--verbose"] = "podway.status-result/v5", first
    page = (
        "status",
        "--verbose",
        "--history-before",
        "12",
        "--if-session-id",
        "workflow",
    )
    f.native_reads[page] = (
        "podway.status-result/v5",
        {
            **first,
            "current_trace_history": verification_window(),
            "rework_history": verification_window(),
            "stale_attempt_history": verification_window(old),
        },
    )
    if case == "matching":
        control, evidence = archived_verification_result(f)
        assert control == {
            "status": "candidate-current",
            "candidate-state": "candidate",
            "producer": producer,
            "target": source["target"],
        }
        assert evidence["retained_candidate"]["original"]["source"] == source
        assert ("merge-base", "--is-ancestor", commit, commit) in read_calls
        assert ("rev-parse", commit + "^{tree}") in read_calls
    else:
        with pytest.raises(
            BundleError,
            match="Native artifact differs|exact retained original candidate",
        ):
            archived_verification_result(f)
        assert not read_calls
    assert page in f.calls


@pytest.mark.parametrize(
    "origin", ["task-correction-decision", "task-recovery-decision"]
)
@pytest.mark.parametrize("case", ["exact", "wrong-target", "substituted-artifact"])
def test_a9_packaged_verification_uses_the_exact_corrected_original(
    archived_packaged_verification_basis, origin, case
):
    f = archived_packaged_verification_basis
    node, producer = "task-verification-basis", "task-correct"
    target_a, target_b = (
        sha256(b"initial implementation A"),
        sha256(b"corrected candidate B"),
    )
    approved = (
        sha256(b"different approved target") if case == "wrong-target" else target_b
    )
    f.observation = f.observe(
        node, revision=41, attempt="verification-reentry", number=2
    )
    initial = select_packaged_candidate_original(f, target_a, approved_target=approved)
    consumer = execution.current_consumer(f.assignment, f.observation, node)
    originals = f.qualification["current_action_checkpoint"]["originals"]
    stamp = "2026-11-22T12:00:00.000Z"
    reason = "Verify the settled corrected candidate"

    def retain(source_node, target, data=None):
        source = {
            "session_id": "workflow",
            "placement": source_node,
            "attempt_id": f"{source_node}-settled",
            "item_id": "original-evidence",
            "scope": "task-correction" if source_node == producer else "coordinator",
            "producer": "writer" if source_node == producer else "co",
            "work": execution.work_identity(f.assignment),
            "target": target,
        }
        body = ordinary_original(source)
        body["results"] = [{"candidate-state": "candidate"}]
        body["settlement"].update(
            execution_settled=True,
            descendants_settled=True,
            original_operation="exact-correction",
        )
        if data is not None:
            body["candidate"] = data
        artifact = a6_original(f.repository, f"{source_node}-settled.json", body)
        value = {
            "location_type": "path",
            "location": artifact["path"],
            "media_type": artifact["media_type"],
            "sha256_digest": artifact["sha256"],
            "size_bytes": artifact["bytes"],
        }
        source["value_digest"] = execution.native_value_digest("artifact", value)
        proof = {
            "source": source,
            "consumer": consumer,
            "target": target,
            "artifact_sha256": artifact["sha256"],
            "rework_trace": 13,
            "status": "applicable",
            "basis": "Applies to this exact verification attempt",
        }
        original = {
            "source": source,
            "artifact": artifact,
            "assignment": body["assignment"],
            "support_for": consumer,
            "applicability": proof,
        }
        originals.append(original)
        return original, value

    corrected, native = retain(producer, target_b)
    if case == "substituted-artifact":
        native = {**native, "location": initial["artifact"]["path"]}

    def stale_artifact(sequence, original, value):
        source = original["source"]
        return {
            **verification_trace(
                sequence, source["placement"], source["attempt_id"], validity="stale"
            ),
            "items": [
                {
                    "item_id": "original-evidence",
                    "value": json.dumps(value),
                    "value_truncated": False,
                }
            ],
        }

    stale = [
        verification_trace(12, origin, "rework-decision", validity="stale"),
        stale_artifact(7, corrected, native),
    ]
    decisions = []
    if origin == "task-recovery-decision":
        action, action_value = retain(
            "task-recover-evidence",
            target_b,
            {key: corrected[key] for key in ("source", "artifact")},
        )
        stale.insert(1, stale_artifact(11, action, action_value))
        items = [
            {
                "id": "original-evidence",
                "value": execution.native_recorded_value("artifact", action_value),
            },
            {"id": "recovery-state", "value": {"kind": "choice", "value": "recovered"}},
        ]
        decisions.append(
            {
                "trace_sequence": 12,
                "session_id": "workflow",
                "procedure_digest": f.binding["procedure"]["digest"],
                "goal_revision": 1,
                "graph_node_id": origin,
                "attempt_id": "rework-decision",
                "session_revision": 40,
                "option_id": "recovered",
                "effect": "rework",
                "target_graph_node_id": node,
                "recorded_at": stamp,
                "reason": reason,
                "references": [
                    {
                        "state": "resolved",
                        "source_graph_node_id": "task-recover-evidence",
                        "source_attempt_id": action["source"]["attempt_id"],
                        "source_attempt_number": 1,
                        "items_digest": sha256(execution.canonical_json(items)),
                    }
                ],
            }
        )
    rework = {
        "trace_sequence": 13,
        "kind": "declared",
        "from_graph_node_id": origin,
        "to_graph_node_id": node,
        "target_attempt_id": consumer["attempt_id"],
        "reason": reason,
        "recorded_at": stamp,
        "reactivated": False,
    }
    trace = [
        verification_trace(
            13, node, consumer["attempt_id"], lifecycle="active", number=2
        ),
        verification_trace(3, "task-implement", initial["source"]["attempt_id"]),
    ]
    frame = {
        **f.observation["status"],
        "schema": "podway.status-result/v5",
        "tier": "verbose",
        "trace_length": 13,
    }

    def page(before):
        stale_entries = [row for row in stale if row["trace_sequence"] < before]
        return {
            **frame,
            "current_trace_history": verification_window(
                *(row for row in trace if row["trace_sequence"] < before)
            ),
            "decision_history": verification_window(
                *(row for row in decisions if row["trace_sequence"] < before)
            ),
            "rework_history": verification_window(*([rework] if before > 13 else [])),
            "stale_attempt_history": verification_window(
                *stale_entries[:1], truncated=len(stale_entries) > 1
            ),
        }

    f.native_reads["status", "--verbose"] = ("podway.status-result/v5", page(14))
    for row in stale[:-1]:
        boundary = row["trace_sequence"]
        f.native_reads[
            "status",
            "--verbose",
            "--history-before",
            str(boundary),
            "--if-session-id",
            "workflow",
        ] = ("podway.status-result/v5", page(boundary))

    if case != "exact":
        errors = {
            "wrong-target": "Retained candidate differs from the approved verification target",
            "substituted-artifact": "Native artifact differs from the retained original",
        }
        with pytest.raises(BundleError, match=errors[case]):
            archived_verification_result(f)
        return
    control, evidence = archived_verification_result(f)
    assert control == {
        "status": "candidate-current",
        "candidate-state": "candidate",
        "producer": producer,
        "target": target_b,
    }
    [historical] = evidence["originals"]
    assert (
        historical["source"] == initial["source"]
        and historical["artifact"] == initial["artifact"]
    )
    assert json.loads(historical["body"])["target"]["candidate"] == target_a
    retained = evidence["retained_candidate"]
    assert retained["original"]["source"] == corrected["source"]
    assert retained["original"]["artifact"] == corrected["artifact"]
    assert json.loads(retained["original"]["body"])["target"]["candidate"] == target_b
    assert retained["applicability"] == corrected["applicability"]
    assert (
        "status",
        "--verbose",
        "--history-before",
        "12",
        "--if-session-id",
        "workflow",
    ) in f.calls


@pytest.mark.parametrize("case", ["candidate", "no-candidate", "wrong-producer"])
def test_a9_packaged_focused_check_obeys_the_native_correction_choice(
    archived_packaged_verification_basis, case
):
    f = archived_packaged_verification_basis
    node, producer = "task-focused-check", "task-correct"
    f.observation = f.observe(node, attempt="focused-verification")
    original = select_packaged_candidate_original(
        f,
        sha256(b"corrected candidate"),
        producer=producer,
        failed=case == "no-candidate",
    )
    if case == "wrong-producer":
        original["source"]["attempt_id"] = "other-correction"
        with pytest.raises(
            BundleError, match="Selected artifact lacks one attributed original"
        ):
            archived_verification_result(f)
        return
    control, evidence = archived_verification_result(f)
    if case == "candidate":
        assert control == {
            "status": "candidate-current",
            "candidate-state": "candidate",
            "producer": producer,
        }
        assert "failure" not in evidence
    else:
        assert control == {
            "status": "no-candidate",
            "candidate-state": "no-candidate",
            "check-state": "not-designed-not-run",
            "producer": producer,
        }
        assert evidence["failure"]["check-state"] == "not-designed-not-run"
        assert evidence["failure"]["candidate-state"] == "no-candidate"
        assert execution.failure_details(json.loads(evidence["originals"][0]["body"]))
    [selected] = evidence["originals"]
    assert (
        selected["source"] == original["source"]
        and selected["artifact"] == original["artifact"]
    )


@pytest.mark.parametrize(
    "case",
    [
        "complete",
        "failed",
        "partial",
        "foreign-run",
        "missing-membership",
        "wrong-manifest",
        "wrong-projection",
    ],
)
def test_a6_handler_low_uses_successful_receipt_bound_findings_and_real_manifest(
    tmp_path, case
):
    identity = {
        "schema_version": "mulgae-live-source.v1",
        "scope": "head",
        "operand": "",
        "base_oid": "",
        "head_oid": "a" * 40,
        "empty_base": False,
    }
    source_digest = sha256(json.dumps(identity, separators=(",", ":")).encode())
    promoted = "other" if case == "wrong-projection" else "L1"
    scoped_payload = json.dumps(
        {"findings": [{"id": promoted, "severity": "low"}]}
    ).encode()
    manifest = {
        "schema": "aquarium.promoted-evidence/v2",
        "work_unit": {"kind": "task", "id": "TASK-207"},
        "purpose": "hardening-deferral",
        "target": {
            "identity": identity,
            "source_identity_sha256": source_digest,
            "consistency": "resolved_git_objects",
        },
        "source": {"tool": "mulgae"},
        "payloads": [
            {
                "path": "findings.json",
                "media_type": "application/json",
                "sha256": sha256(scoped_payload),
            },
        ],
    }
    manifest_sha = sha256(json.dumps(manifest).encode())
    package = tmp_path / manifest_sha.removeprefix("sha256:")
    package.mkdir()
    (package / "findings.json").write_bytes(scoped_payload)
    ref = a6_original(
        tmp_path, str(package.relative_to(tmp_path) / "manifest.json"), manifest
    )
    assert ref["sha256"] == manifest_sha
    receipt = sha256(b"native-publication")
    native = {
        "run_id": "run-1",
        "publication_receipt": receipt,
        "publication_state": "committed",
        "coverage_status": "complete",
        "ci_decision": "pass",
        "source_identity_sha256": source_digest,
    }
    publication = a6_original(
        tmp_path,
        "published.json",
        {
            "command": "inspect",
            "exit": {"code": 0, "kind": "success"},
            "result": native,
        },
    )
    query = a6_original(
        tmp_path,
        "query.json",
        {
            "command": "findings",
            "exit": {"code": 3, "kind": "error"}
            if case == "failed"
            else {"code": 0, "kind": "success"},
            "result": {
                **native,
                "run_id": "other" if case == "foreign-run" else native["run_id"],
                "next_cursor": "another-page" if case == "partial" else "",
                "minimum_severity": "low",
                "finding_count": 1,
                "returned_count": 1,
                "findings": [
                    {
                        "id": "foreign" if case == "missing-membership" else "L1",
                        "severity": "low",
                    },
                ],
            },
        },
    )
    pages = [{"cursor": "", "response": query}]
    owner = "aquarium:epic-handler"
    assignment = {"work": {"task": "TASK-207", "workflow_owner": owner}}
    decision = {
        "run": "run-1",
        "scope": "current",
        "owner": owner,
        "published_receipt": receipt,
        "manifest": manifest_sha,
        "findings_query": sha256(execution.canonical_json(pages)),
        "finding_ids": ["L1"],
    }
    selected = {
        "low_hardening": decision,
        "low_originals": {
            "inspection": publication,
            "preflight": a6_original(
                tmp_path,
                "preflight.json",
                {"target": identity, "source_identity_sha256": source_digest},
            ),
            "source_consistency": a6_original(
                tmp_path,
                "source-consistency.json",
                {
                    "status": "unchanged",
                    "target": "current-candidate",
                    "run_id": "run-1",
                    "publication_receipt": receipt,
                },
            ),
            "findings_pages": pages,
            "manifest": ref,
        },
    }
    if case == "wrong-manifest":
        (package / "manifest.json").write_text("{}")
    control = {
        "review-route": "mulgae",
        "assessment-ordinal": 2,
        "assessment-kind": "work-unit",
        "candidate": "current-candidate",
        "receipt": {**decision, "independent_ordinal_two": True},
    }
    args = (tmp_path, assignment, control, selected, [{"id": "L1", "severity": "low"}])
    if case == "complete":
        assert execution.handler_low_handoff(*args) == decision
    else:
        with pytest.raises(BundleError):
            execution.handler_low_handoff(*args)


def test_a6_handler_copied_disposition_kind_cannot_reach_goal_outcome(
    tmp_path, monkeypatch
):
    context, _, _, _, _ = handler_case(tmp_path, "member-task")
    assignment = context["assignment"]
    sha = sha256(b"exact native object")
    node = "task-goal-outcome"
    proof = "task-goal-proof-decision"
    parent = "task-goal-assessment"
    authority = {
        "reference": "the user decision",
        "source": "user",
        "decision": "assessed-stop-and-handoff",
    }
    assignment["authority"]["user_directions"] = [authority]
    artifact = {
        "location_type": "path",
        "location": "basis.json",
        "media_type": "application/json",
        "sha256_digest": sha,
        "size_bytes": 10,
    }
    facts = {
        (proof, "root-proof-current"): {"outcome": "pass"},
        (proof, "disposition-authority"): {"outcome": "pass"},
        (proof, "disposition-kind"): "superseded",
        (parent, "evaluator-goal-outcome"): "not-achieved",
        (parent, "evaluator-assessment"): artifact,
        ("task-goal-basis", "terminal-candidate-basis"): artifact,
    }
    originals = {
        (proof, "supersession-authorization"): authority,
        (parent, "evaluator-assessment"): {},
        ("task-goal-basis", "terminal-candidate-basis"): {},
    }
    monkeypatch.setattr(
        execution, "handler_control_inputs", lambda *args: (facts, originals)
    )
    monkeypatch.setattr(
        execution,
        "handler_assessment_boundary",
        lambda *args, **kwargs: {"outcome": "not-achieved"},
    )
    observed = {"status": {"current": {"node": {"graph_node_id": node}}}}
    with pytest.raises(BundleError, match="Recorded disposition kind"):
        execution.handler_control(
            tmp_path, assignment, {"nodes": {node: {}}}, {}, observed, ({}, []), []
        )


@pytest.fixture
def archived_packaged_handler_validation(current_action):
    """Keep the original Store 15 Handler Validation routes and role packet."""
    import yaml
    from test_procedure_alignment_contracts import historical_package_file

    f = current_action
    f.binding.clear()
    f.binding.update(
        json.loads(
            historical_package_file(
                "adaptive/reusable/epic-handler-validation.binding.json"
            )
        )
    )
    f.document.clear()
    f.document.update(
        yaml.safe_load(
            historical_package_file("adaptive/reusable/epic-handler-validation.yaml")
        )
    )
    f.assignment["target"]["procedure_plan"]["family"] = "validation"
    f.assignment["target"]["candidate"] = "current-validation-candidate"
    return f


def validation_observe(
    f, node, *history, reworks=(), stale=(), decisions=(), goal_revision=1, revision=30
):
    f.observation = f.observe(node, revision=revision)
    f.observation["status"]["goal_revision"] = goal_revision
    f.observation["mutation_templates"] = [
        {"command": "session.rework"},
        {"command": "goal.revise"},
    ]
    active = verification_trace(7, node, "current", lifecycle="active")
    f.native_reads["status", "--verbose"] = (
        "podway.status-result/v5",
        {
            **f.observation["status"],
            "schema": "podway.status-result/v5",
            "tier": "verbose",
            "trace_length": 7,
            "current_trace_history": verification_window(active, *history),
            "rework_history": verification_window(*reworks),
            "stale_attempt_history": verification_window(*stale),
            "decision_history": verification_window(*decisions),
        },
    )


def read_archived_validation(fixture):
    from adaptive_finalization import finalization_observation

    return finalization_observation(fixture.transport, fixture.observation)


@pytest.fixture(scope="module")
def archived_assets(tmp_path_factory):
    from test_procedure_alignment_contracts import materialize_historical_assets

    return materialize_historical_assets(tmp_path_factory.mktemp("historical-packages"))


@contextmanager
def use_archived_package_catalog(assets):
    from functools import partial

    import adaptive_admission

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(adaptive_admission, "ASSETS", assets)
        patch.setattr(
            execution,
            "installed_package",
            partial(adaptive_admission.installed_package, generation=2),
        )
        yield


def archived_goal_result(fixture, *, verbose=False):
    observed = read_archived_validation(fixture) if verbose else fixture.observation
    node = observed["status"]["current"]["node"]["graph_node_id"]
    placement = fixture.placement(node)
    context = execution.current_checkpoint(fixture.qualification)
    values = execution.read_current_values(
        fixture.document, placement, observed, fixture.transport
    )
    with use_archived_package_catalog(fixture.archived_assets):
        return execution.handler_control(
            fixture.repository,
            fixture.assignment,
            fixture.binding,
            fixture.document["node_definitions"][placement["use"]],
            observed,
            context,
            values,
            fixture.transport,
        )


def archived_verification_result(fixture):
    node = fixture.observation["status"]["current"]["node"]["graph_node_id"]
    control = archived_goal_result(fixture, verbose=node == "task-verification-basis")
    retained = control.pop("retained_candidate", None)
    slots = fixture.binding["nodes"][node].get("role_slots", [])
    scope = slots[0]["scope"] if slots else "coordinator"
    return control, read_retained_action(fixture, scope, retained_candidate=retained)


@pytest.mark.parametrize(
    "case", ["first", "changed-goal", "direct-manual", "reactivated"]
)
def test_packaged_handler_validation_initial_context_and_direct_bypass(
    archived_packaged_handler_validation, case
):
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    f = archived_packaged_handler_validation
    entry = {
        "trace_sequence": 7,
        "kind": "manual",
        "from_graph_node_id": "epic-goal-outcome",
        "to_graph_node_id": "epic-goal-basis",
        "target_attempt_id": "current",
        "reactivated": case == "reactivated",
    }
    validation_observe(
        f,
        "epic-context" if case in {"first", "changed-goal"} else "epic-goal-basis",
        reworks=() if case in {"first", "changed-goal"} else (entry,),
        goal_revision=2 if case == "changed-goal" else 1,
    )
    if case != "first":
        observed = read_archived_validation(f)
        context = execution.current_checkpoint(f.qualification)
        with pytest.raises(
            BundleError, match="native goal revision|direct native rework"
        ):
            execution.validation_rework_fence(
                f.repository, f.assignment, observed, context, f.transport
            )
        return
    client, invocation, observed, retained = retained_pair_case(
        f.repository, "validation", "epic-handler-validation", "epic-handler"
    )
    observe_placement(observed, retained, "base", "epic-context")
    result = execution.execution_context(
        f.repository,
        roots=["definitions"],
        entrypoint="epic-handler",
        qualification=invocation,
        client=client,
    )
    assert result["status"] == "group-activate"
    assert result["operation"]["role"] == "coordinator"
    assert result["expected"]["operation"]["node"] == "base/epic-context"
    assert {row["command"] for row in result["affordances"]} == {
        "goal.revise",
        "session.start_replace",
    }
    assert all(
        row["requires_authority"] and row["requires_settlement"]
        for row in result["affordances"]
    )


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "unfinished",
        "foreign-commit",
        "duplicate-commit",
        "wrong-trailer",
        "duplicate-trailer",
    ],
)
def test_packaged_handler_validation_checks_substantive_member_roster(
    archived_packaged_handler_validation, fault
):
    import subprocess

    f = archived_packaged_handler_validation
    f.assignment["work"]["task"] = None
    f.assignment["target"]["plan"] = "approved-epic"
    f.assignment["target"].pop("member_scope", None)
    f.assignment["target"]["procedure_plan"].pop("member_scope", None)
    work = execution.work_identity(f.assignment)

    def git(*args):
        return subprocess.check_output(
            [
                "git",
                "-C",
                str(f.repository),
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            text=True,
        ).strip()

    git("init", "-q")
    git("commit", "--allow-empty", "-qm", "Fixture base")
    members = []
    for number in (1, 2):
        task = f"TASK-00{number}"
        if number == 1 or fault != "duplicate-commit":
            actual_task = (
                "TASK-OTHER" if fault == "wrong-trailer" and number == 2 else task
            )
            trailer = f"Aquarium-Task: {actual_task}"
            if fault == "duplicate-trailer" and number == 2:
                trailer += "\nAquarium-Task: TASK-OTHER"
            git(
                "commit",
                "--allow-empty",
                "-qm",
                "Fixture accepted member",
                "-m",
                f"Aquarium-Workflow: {work['workflow_owner']}\nAquarium-Epic: {work['epic']}\n{trailer}",
            )
        session_id = f"member-session-{number}"
        unfinished = fault == "unfinished" and number == 2
        terminal = a6_original(
            f.repository,
            f"{task}-terminal.json",
            {
                "schema": "podway.output/v4",
                "command": "session.observe",
                "workspace": {"uuid": "workspace"},
                "result": {
                    "schema": "podway.observation-result/v6",
                    "status": {
                        "session": {
                            "id": session_id,
                            "lifecycle": "running" if unfinished else "completed",
                            "revision": 12,
                        },
                        "latest_goal_outcome": None if unfinished else "achieved",
                    },
                },
            },
        )
        verified = a6_original(
            f.repository,
            f"{task}-commit.json",
            {
                "task": task,
                "epic": work["epic"],
                "workflow": work["workflow_owner"],
                "reconciled_diff": True,
                "reconciled_identity": True,
                "commit": git("rev-parse", "HEAD"),
                "tree": "a" * 40
                if fault == "foreign-commit"
                else git("rev-parse", "HEAD^{tree}"),
                "parent": git("rev-parse", "HEAD^"),
            },
        )
        disposition = a6_original(
            f.repository,
            f"{task}-disposition.json",
            {
                "schema": "podway.output/v4",
                "command": "session.terminal_disposition",
                "workspace": {"uuid": "workspace"},
                "result": {
                    "schema": "podway.terminal-disposition-result/v2",
                    "session_id": session_id,
                    "session_revision": 12,
                    "disposition": {
                        "kind": "handed_off",
                        "reference": verified["path"],
                    },
                },
            },
        )
        members.append(
            {
                "task": task,
                "scope": "substantive",
                "terminal": terminal,
                "commit": verified,
                "disposition": disposition,
            }
        )
    members.append({"task": "TASK-003", "scope": "record-only-closeout"})
    f.assignment["authority"]["user_directions"] = [
        {
            "source": "user",
            "decision": "approved",
            "plan": "approved-epic",
            "work": work,
            "members": [
                {"task": row["task"], "scope": row["scope"]} for row in members
            ],
        }
    ]
    f.qualification["current_action_checkpoint"] = {
        "handler_member_roster": a6_original(
            f.repository,
            "approved-members.json",
            {
                "work": work,
                "plan": "approved-epic",
                "members": members,
            },
        ),
    }

    def read_roster():
        return execution.validation_member_roster(
            f.repository, f.assignment, f.qualification["current_action_checkpoint"]
        )

    if fault:
        with pytest.raises(
            BundleError,
            match="unfinished|differs from the exact Git commit|distinct Git commits|Git trailers differ",
        ):
            read_roster()
    else:
        assert read_roster() == {"status": "verified-member-roster"}


@pytest.mark.parametrize("source", ["epic-goal-commit-proof", "epic-goal-outcome"])
@pytest.mark.parametrize(
    "fault",
    [
        None,
        "wrong-candidate",
        "wrong-source",
        "unvisited",
        "uncertain",
        "ready",
        "intact",
        "wrong-original",
        "wrapped",
        "bare-wrapped-receipt",
        "malformed-wrapper",
        "completed-parent",
        "receipt",
        "wrong-parent",
        "terminal",
    ],
)
def test_archived_handler_validation_manual_proof_reentry(
    archived_packaged_handler_validation, source, fault
):
    from adaptive_finalization import finalization_observation
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    f = archived_packaged_handler_validation
    if fault == "terminal":
        client, invocation, state, pair = retained_pair_case(
            f.repository, "validation", "epic-handler-validation", "epic-handler"
        )
        state.update(lifecycle="completed", lifecycle_guidance={}, guidance=None)
        final = execution.execution_context(
            f.repository,
            roots=["definitions"],
            entrypoint="epic-handler",
            qualification=invocation,
            client=client,
        )
        assert final["expected"]["bundle_id"] == pair["bundle_id"]
        assert final["status"] == "completed" and final["operation"] is None
        assert final["affordances"] == [] and final["goal"] is None
        return
    session = "workflow"
    workspace = "workspace"
    attempt = "before-manual"
    reason = "The original selected proof needs recovery"
    prior = f.observe(source, revision=29, attempt=attempt)
    prior["guidance"].update(
        allowed_manual_rework_targets=["epic-goal-basis"],
        allowed_actions=["session.rework"],
    )
    proof_items = {
        "epic-goal-basis": [
            {"item_id": "completion-boundary", "type": "choice", "value": "stopped"},
            {"item_id": "terminal-candidate-basis", "type": "artifact", "value": {}},
        ],
        "epic-goal-assessment": [
            {"item_id": "goal-outcome", "type": "choice", "value": "not_achieved"},
            {"item_id": "evaluator-assessment", "type": "artifact", "value": {}},
            *(
                {"item_id": name, "type": "check_result", "value": {"outcome": "pass"}}
                for name in (
                    "native-criterion-projection",
                    "boundary-authority-current",
                    "evaluator-applicability",
                )
            ),
        ],
        "epic-goal-proof-decision": [
            {
                "item_id": "root-proof-current",
                "type": "check_result",
                "value": {"outcome": "pass" if fault == "intact" else "fail"},
            },
        ],
    }
    for placement, items in proof_items.items():
        digest = sha256(
            execution.canonical_json(
                [
                    {
                        "id": row["item_id"],
                        "value": execution.native_recorded_value(
                            row["type"], row["value"]
                        ),
                    }
                    for row in items
                ]
            )
        )
        prior["guidance"]["readback"].append(
            {
                "source_graph_node_id": placement,
                "source_attempt_id": f"{placement}-attempt",
                "source_attempt_number": 1,
                "state": "resolved",
                "items_digest": digest,
                "items_total": len(items),
                "items_truncated": False,
                "items": [],
            }
        )
    if fault == "wrapped":
        prior["guidance"]["allowed_actions"].append("goal.assess_criterion")
    identity = {
        "protocol_major": 1,
        "command": "session.rework",
        "workspace_id": workspace,
        "preconditions": {
            "session_id": session,
            "session_revision": 29,
            "attempt_id": attempt,
        },
        "payload": {
            "target_graph_node_id": "epic-goal-basis",
            "reason": reason,
            "actor": None,
        },
        **({"return_observation": True} if fault == "wrapped" else {}),
    }
    request = a6_original(
        f.repository,
        "validation-rework-request",
        {
            **identity["preconditions"],
            **identity["payload"],
            "workspace_uuid": workspace,
            "idempotency_key": "same-operation",
        },
    )
    approval = {
        "source": "coordinator",
        "decision": "approved",
        "work": execution.work_identity(f.assignment),
        "candidate": "different"
        if fault == "wrong-candidate"
        else f.assignment["target"]["candidate"],
        "procedure": f.binding["procedure"],
        "goal_revision": 1,
        "source_node": "epic-check-plan" if fault == "wrong-source" else source,
        "execution_settled": True,
        "descendants_settled": True,
        "request_sha256": request["sha256"],
        "earlier_proof_sha256": sha256(
            execution.canonical_json(prior["guidance"]["readback"])
        ),
        "defect": "earlier-proof-invalid",
    }
    f.assignment["authority"]["validation_recoveries"] = [approval]
    f.qualification["current_action_checkpoint"] = {
        "validation_recoveries": [
            {
                "request": request,
                "authority": a6_original(
                    f.repository, "validation-authority", approval
                ),
                "observation": prior,
                "proof_items": a6_original(
                    f.repository, "manual-proof-items.json", proof_items
                ),
                "with_observation": fault == "wrapped",
                "state": "uncertain" if fault == "uncertain" else "not-submitted",
            }
        ]
    }
    completed = fault == "completed-parent"
    parent_node = "epic-postcommit-decision" if completed else "epic-stopped-basis"
    parent = verification_trace(2, parent_node, "parent-original")
    parent_decision = (
        (
            {
                "graph_node_id": parent_node,
                "attempt_id": "parent-original",
                "trace_sequence": 2,
                "goal_revision": 1,
                "option_id": "applicable",
                "effect": "advance",
                "target_graph_node_id": "epic-goal-basis",
                "references": [
                    {
                        "source_graph_node_id": "epic-postcommit",
                        "source_attempt_id": "postcommit-exact",
                        "state": "resolved",
                    }
                ],
            },
        )
        if completed
        else ()
    )
    original_basis = verification_trace(4, "epic-goal-basis", "basis-original")
    response = {
        "schema": "podway.output/v4",
        "command": "session.rework",
        "workspace": {"uuid": workspace},
        "session": {"id": session, "revision_before": 29, "revision_after": 30},
        "result": {
            "schema": "podway.rework-result/v2",
            "revision": 30,
            "reactivated": False,
            "from_graph_node_id": source,
            "to_graph_node_id": "epic-goal-basis",
            "target_attempt_id": "bad" if fault == "receipt" else "current",
            "reason": reason,
        },
    }
    if fault in {"wrapped", "bare-wrapped-receipt", "malformed-wrapper"}:
        mutation = response["result"]
        response["workspace"]["latest_workspace_sequence"] = 51
        response["result"] = {
            "schema": "podway.mutation-observation-result/v1",
            "workspace_sequence": 51,
            "mutation_result": mutation,
            "observation": {
                "schema": "podway.observation-result/v6",
                "status": {
                    "session": {"id": session, "revision": 30},
                    "current": {
                        "node": {"graph_node_id": "epic-goal-basis"},
                        "attempt": {"attempt_id": "current"},
                    },
                },
            },
        }
    if fault == "malformed-wrapper":
        response["result"]["observation"] = {"status": "not an observation"}
    has_result = fault not in {"uncertain", "unvisited", "ready"}
    lookup = {
        "schema": "podway.outcome-lookup-result/v1",
        "idempotency_key": "same-operation",
        "found": has_result,
    }
    if has_result:
        lookup["outcome"] = {
            "scope": "session",
            "request_digest": sha256(execution.canonical_json(identity)),
            "response": response,
        }
    f.native_reads[
        "outcome",
        "lookup",
        "--idempotency-key",
        "same-operation",
        "--if-workspace-uuid",
        workspace,
    ] = (lookup["schema"], lookup)
    if has_result:
        stale = verification_trace(6, source, attempt, validity="stale")
        stale["references"] = [
            {**row, "state": "stale"} for row in prior["guidance"]["readback"]
        ]
        if fault == "wrong-original":
            stale["references"][-1]["items_digest"] = sha256(b"another original")
        rework = {
            "trace_sequence": 7,
            "kind": "manual",
            "from_graph_node_id": source,
            "to_graph_node_id": "epic-goal-basis",
            "target_attempt_id": "current",
            "reactivated": False,
            "reason": reason,
        }
        validation_observe(
            f,
            "epic-goal-basis",
            *(() if fault == "wrong-parent" else (parent,)),
            reworks=(rework,),
            stale=(stale,),
            decisions=parent_decision,
        )
    else:
        validation_observe(
            f,
            source,
            *(
                (original_basis, parent)
                if fault in {"uncertain", "ready"}
                else (parent,)
            ),
            revision=29,
        )
        f.observation = prior
        traced = f.native_reads["status", "--verbose"][1]
        traced["current"] = prior["status"]["current"]
        traced["current_trace_history"]["entries"][0]["attempt_id"] = attempt
        a5_native_recipes(f, "achieved", "not-achieved")
        prior["guidance"]["allowed_manual_rework_targets"] = ["epic-goal-basis"]

    def read_fence():
        current = finalization_observation(f.transport, f.observation)
        context = execution.current_checkpoint(f.qualification)
        return execution.validation_rework_fence(
            f.repository, f.assignment, current, context, f.transport
        )

    if fault not in {None, "uncertain", "ready", "completed-parent"}:
        with pytest.raises(
            BundleError,
            match="earlier exact CO|one native transition|original parent|not visited|verified earlier proof defect|stale native references|bare rework response|settled released native receipt",
        ):
            read_fence()
        return
    pending = read_fence()
    if fault in {"uncertain", "ready"}:
        assert pending["status"] == (
            "recover-original" if fault == "uncertain" else "manual-rework-ready"
        )
        assert pending["request"]["idempotency_key"] == "same-operation"
    else:
        assert pending is None
        verbose = f.native_reads["status", "--verbose"][1]
        boundary, recovered = execution.validation_boundary(verbose, f.transport, 7)
        assert boundary == ("completed" if completed else "stopped")
        assert recovered["attempt_id"] == "parent-original"


def select_validation_original(
    f,
    source,
    body,
    item="original-evidence",
    *,
    producer="coordinator",
    scope="coordinator",
    attempt_id=None,
):
    original = a6_original(f.repository, f"{attempt_id or source}.{item}.json", body)
    value = {
        "location_type": "path",
        "location": original["path"],
        "media_type": "application/json",
        "sha256_digest": original["sha256"],
        "size_bytes": original["bytes"],
    }
    digest = f.select(source, item, "artifact", value)
    if attempt_id is not None:
        readback = next(
            row
            for row in f.observation["guidance"]["readback"]
            if row["source_graph_node_id"] == source
        )
        readback["source_attempt_id"] = attempt_id
        for selected in readback["items"]:
            f.pages[source, selected["item_id"], None]["source"]["attempt_id"] = (
                attempt_id
            )
    checkpoint = {
        "source": {
            "session_id": "workflow",
            "placement": source,
            "attempt_id": attempt_id or f"{source}-attempt",
            "item_id": item,
            "value_digest": digest,
            "scope": scope,
            "producer": producer,
            "work": execution.work_identity(f.assignment),
            "target": f.assignment["target"]["candidate"],
        },
        "artifact": original,
    }
    if "assignment" in body:
        checkpoint["assignment"] = body["assignment"]
    f.qualification.setdefault("current_action_checkpoint", {}).setdefault(
        "originals", []
    ).append(checkpoint)
    return original


def select_validation_check(f, source, identifier, outcome="pass"):
    item = next(
        row
        for row in f.document["node_definitions"][source]["items"]
        if row["id"] == identifier
    )
    f.select(
        source,
        identifier,
        "check_result",
        {
            "operation_id": item["operation_id"],
            "operation_digest": item["operation_digest"],
            "outcome": outcome,
        },
    )


def validation_native_receipt(
    f, command, request, payload, result, name, *, wrap=False
):
    workspace, revision = request["workspace_uuid"], request["session_revision"]
    key = request["idempotency_key"]
    preconditions = {
        key: request[key]
        for key in ("session_id", "session_revision", "attempt_id", "goal_revision")
        if key in request
    }
    digest = sha256(
        execution.canonical_json(
            {
                "protocol_major": 1,
                "command": command,
                "workspace_id": workspace,
                "preconditions": preconditions,
                "payload": payload,
                **({"return_observation": True} if wrap else {}),
            }
        )
    )
    response = {
        "schema": "podway.output/v4",
        "command": command,
        "workspace": {"uuid": workspace},
        "session": {
            "id": request["session_id"],
            "revision_before": revision,
            "revision_after": revision + 1,
        },
        "result": result,
    }
    if wrap:
        response["workspace"]["latest_workspace_sequence"] = 70
        if result["schema"] == "podway.stage-transition-result/v3":
            target, attempt = result["to_graph_node_id"], result["to_attempt_id"]
        else:
            target = result.get("target_graph_node_id", result["graph_node_id"])
            attempt = result.get("target_attempt_id", result["attempt_id"])
        response["result"] = {
            "schema": "podway.mutation-observation-result/v1",
            "mutation_result": result,
            "workspace_sequence": 70,
            "observation": {
                "schema": "podway.observation-result/v6",
                "status": {
                    "session": {"id": request["session_id"], "revision": revision + 1},
                    "current": {
                        "node": {"graph_node_id": target},
                        "attempt": {"attempt_id": attempt},
                    },
                },
            },
        }
    schema = "podway.outcome-lookup-result/v1"
    f.native_reads[
        "outcome", "lookup", "--idempotency-key", key, "--if-workspace-uuid", workspace
    ] = (
        schema,
        {
            "schema": schema,
            "idempotency_key": key,
            "found": True,
            "outcome": {
                "scope": "session",
                "request_digest": digest,
                "response": response,
            },
        },
    )
    return {
        "request": a6_original(f.repository, name, request),
        "with_observation": wrap,
    }


def a5_validation_completed(
    f,
    source,
    body,
    item="original-evidence",
    *,
    copied=False,
    revision=20,
    successor=None,
    producer="coordinator",
    scope="coordinator",
    extra=(),
    session_id="workflow",
    attempt_id=None,
    successor_attempt=None,
    attempt_number=1,
):
    """Use the released wrapped completion and its full author-order item digest."""
    select_validation_original(
        f,
        source,
        body,
        item,
        producer=producer,
        scope=scope,
        attempt_id=attempt_id,
    )
    original = f.qualification["current_action_checkpoint"]["originals"][-1]
    original["source"]["session_id"] = session_id
    attempt = original["source"]["attempt_id"]
    items = []
    readback = next(
        row
        for row in f.observation["guidance"]["readback"]
        if row["source_graph_node_id"] == source
    )
    for row in readback["items"]:
        name = row["item_id"]
        value = f.pages[source, name, None]["page"]["data"]
        items.append({"item_id": name, "type": row["type"], "value": value})
    items.extend(extra)
    request = {
        "workspace_uuid": "workspace",
        "session_id": session_id,
        "session_revision": revision,
        "attempt_id": attempt,
        "idempotency_key": f"completed-{attempt_id or source}",
    }
    original["native_completion"] = a6_original(
        f.repository,
        f"{attempt_id or source}-completion.json",
        {"request": request, "items": items},
    )
    if copied:
        record = next(row for row in items if row["item_id"] == item)
        record["value"] = {
            **record["value"],
            "sha256_digest": sha256(b"other artifact"),
        }
    native_items = [
        {
            "id": row["item_id"],
            "value": execution.native_recorded_value(row["type"], row["value"]),
        }
        for row in items
    ]
    node = successor or f.observation["status"]["current"]["node"]["graph_node_id"]
    next_attempt = successor_attempt or (
        "current" if successor is None else f"{node}-attempt"
    )
    payload = {
        "schema": "podway.stage-transition-result/v3",
        "transition": "complete",
        "session_state": "running",
        "from_graph_node_id": source,
        "from_attempt_id": attempt,
        "to_graph_node_id": node,
        "to_attempt_id": next_attempt,
        "revision": revision + 1,
    }
    validation_native_receipt(
        f,
        "session.complete",
        request,
        {},
        payload,
        f"{attempt_id or source}-request",
        wrap=True,
    )
    key = (
        "outcome",
        "lookup",
        "--idempotency-key",
        request["idempotency_key"],
        "--if-workspace-uuid",
        "workspace",
    )
    wrapped = f.native_reads[key][1]["outcome"]["response"]["result"]["observation"]
    wrapped["status"]["goal_revision"] = 1
    wrapped["guidance"] = {
        "procedure_digest": f.binding["procedure"]["digest"],
        "revision": revision + 1,
        "readback": [
            {
                "source_graph_node_id": source,
                "source_attempt_id": attempt,
                "state": "resolved",
                "source_attempt_number": attempt_number,
                "items_digest": sha256(execution.canonical_json(native_items)),
            }
        ],
    }
    return original


@pytest.mark.parametrize(
    "node",
    [
        "epic-evidence-decision",
        "epic-scope-decision",
        "epic-recovery-decision",
        "epic-check-route",
        "epic-first-view-decision",
        "epic-review-route",
        "epic-review-state",
        "epic-review-recovery-state",
        "epic-issues-decision",
        "epic-project-decision",
        "epic-correction-postcommit-decision",
        "epic-postcommit-decision",
    ],
)
def test_a5_packaged_handler_validation_ordinary_decisions(
    archived_packaged_handler_validation, node
):
    f = archived_packaged_handler_validation
    validation_observe(f, node)
    f.assignment["authority"]["commit_grants"] = [{"id": "unrelated"}]
    if node == "epic-scope-decision":
        f.select("epic-scope-basis", "scope-route", "choice", "integration-due")
        select_validation_check(
            f, "epic-scope-basis", "record-only-basis-current", "inconclusive"
        )
    if node == "epic-project-decision":
        relay, assessment, promotion = (
            "epic-project-review",
            "epic-closeout-assessment",
            "epic-promotion-plan",
        )
        validation_observe(
            f,
            node,
            verification_trace(5, relay, f"{relay}-attempt"),
            verification_trace(4, assessment, f"{assessment}-attempt"),
            verification_trace(3, promotion, f"{promotion}-attempt"),
        )
        _, report, verdict = a7_project_originals(f, "failed")
        f.select(relay, "project-state", "choice", "blocked")
        a5_validation_completed(f, relay, {"assessment": report, "verdict": verdict})
    if node == "epic-correction-postcommit-decision":
        f.select("epic-correction-postcommit", "postcommit-state", "choice", "blocked")
    if node == "epic-review-route":
        f.select("epic-review-basis", "review-route", "choice", "blocked")
        select_validation_check(
            f, "epic-review-basis", "review-admission-current", "inconclusive"
        )
    if node == "epic-issues-decision":
        f.select("epic-current-issues", "issue-route", "choice", "blocked")
        select_validation_check(
            f, "epic-current-issues", "review-findings-current", "inconclusive"
        )
    observed = read_archived_validation(f)
    declaration = f.binding["nodes"][node]
    assert declaration["kind"] == "decision" and declaration["role"] == "coordinator"
    assert "commit" not in declaration["effects"]
    execution.validation_affordances(observed, controlled=True, option=None)
    assert observed["mutation_templates"] == []
    assert observed["status"]["current"]["node"]["graph_node_id"] == node


def a5_native_recipes(f, *options):
    def recipe(option):
        return {
            "command": "session.decide",
            "argv": [
                "podway",
                "decide",
                "--option",
                option,
                "--reason",
                "<reason>",
                "--if-session-id",
                "workflow",
                "--if-revision",
                "30",
                "--if-attempt",
                "current",
                "--if-goal-revision",
                "1",
            ],
        }

    recipes = [
        *(recipe(option) for option in options),
        {
            "command": "goal.assess_criterion",
            "argv": [
                "podway",
                "goal",
                "assess-criterion",
                "current",
                "--status",
                "<status>",
            ],
        },
        {"command": "session.rework"},
        {"command": "goal.revise"},
    ]
    f.observation["mutation_templates"] = recipes
    f.observation["guidance"].update(
        suggestions=recipes,
        allowed_option_ids=list(options),
        allowed_actions=[
            "session.decide",
            "goal.assess_criterion",
            "session.rework",
            "goal.revise",
        ],
    )


def a7_project_originals(f, mode):
    relay, assessment, promotion = (
        "epic-project-review",
        "epic-closeout-assessment",
        "epic-promotion-plan",
    )
    target = f.assignment["target"]["candidate"]
    proposal = a5_validation_completed(
        f, promotion, {"target": target}, revision=18, successor=assessment
    )
    report = ordinary_original(
        {
            "placement": assessment,
            "scope": assessment,
            "producer": "ee",
            "session_id": "workflow",
            "attempt_id": f"{assessment}-attempt",
            "work": execution.work_identity(f.assignment),
            "target": target,
        },
        evaluator=True,
    )
    report["native"].update(route="native", runtime_session="closeout-independent-ee")
    report["findings"] = []
    if mode in {"failed", "invalid-ee", "invalid-ee-origin", "invalid-ee-herdr"}:
        report.update(verdict="rework", checkpoint_result="fail")
        report["criteria"][0]["state"] = "unmet"
    if mode == "invalid-ee":
        report["criteria"] = []
    report["target"]["closeout_proposal"] = (
        {**proposal["artifact"], "sha256": sha256(b"other proposal")}
        if mode == "copied-proposal"
        else proposal["artifact"]
    )
    report["assignment"]["target"] = copy.deepcopy(report["target"])
    if mode == "invalid-ee-origin":
        report["procedure"]["native"] = {"current": ["invalid native origin"]}
    if mode == "invalid-ee-herdr":
        report["native"].update(route="herdr", herdr_session="session")
    original = a5_validation_completed(
        f,
        assessment,
        report,
        producer="ee",
        scope=assessment,
        revision=21,
        successor=relay,
    )
    if mode == "unknown-ee-assignment":
        original.pop("assignment")
    return proposal["artifact"], original["artifact"], report["verdict"]


@pytest.mark.parametrize("selected", ["support", "direct", "foreign"])
def test_handler_selected_native_support_branch(
    archived_packaged_handler_validation, selected
):
    from types import SimpleNamespace

    f = archived_packaged_handler_validation
    node = "epic-check-support"
    decision = {
        "graph_node_id": "epic-check-route",
        "trace_sequence": 6,
        "goal_revision": 1,
        "option_id": "support" if selected == "foreign" else selected,
        "effect": "advance",
        "target_graph_node_id": node,
        "references": [
            {
                "source_graph_node_id": "epic-check-plan",
                "source_attempt_id": "other"
                if selected == "foreign"
                else "original-plan",
                "state": "resolved",
            }
        ],
    }
    validation_observe(f, node, decisions=(decision,))
    client = SimpleNamespace(read=lambda args, *_: f.native_reads[tuple(args)][1])
    observation = {**f.observation, "status": f.native_reads["status", "--verbose"][1]}
    values = [
        {
            "placement": "epic-check-plan",
            "attempt_id": "original-plan",
            "item_id": "original-evidence",
        }
    ]
    if selected != "support":
        with pytest.raises(BundleError, match="exact selected native route"):
            execution.handler_support_due(observation, client, node, values)
        return
    execution.handler_support_due(observation, client, node, values)
    slot = f.binding["nodes"][node]["role_slots"][0]
    assert not execution.current_role_seats(
        f.assignment, node, [slot], [(slot["role"], slot["scope"])]
    )
    assert execution.current_role_seats(
        f.assignment,
        node,
        [slot],
        [(slot["role"], slot["scope"])],
        required_selector=slot["selector"],
    ) == [("Support Operator", node, 0)]


def test_handler_auxiliary_factual_support(current_action):
    from test_adaptive_roles_unit import slot_claim

    f = current_action
    node = "prepare-plan"
    f.observation = f.observe(node)
    primary = copy.deepcopy(f.assignment)
    primary["work"].update(display_role="Task Evaluator", assignment_scope="task-plan")
    primary.update(checkpoint=node, role="evaluator")
    primary["procedure"] = {
        "native": f.observation["status"],
        "node": node,
        "phase_skills": ["goal-evaluator"],
    }
    primary["target"].update(
        plan="approved-plan",
        role_execution={
            "display_role": "Task Evaluator",
            "scope": "task-plan",
            "route": "native",
            "instance": 0,
            "configuration": "current-coordinator",
            "requested": None,
        },
        role_duty="verification",
        active_operation={"type": "action"},
    )
    slot = role_slot("primary", "Task Evaluator", "task-plan", "verification")
    actor = slot_claim(primary, slot, "primary")
    secondary = role_slot(
        "separate", "Support Operator", "task-plan", "factual-support"
    )
    authority = {
        "source": "coordinator",
        "session": "workflow",
        "attempt": "current",
        "node": node,
        "primary": "primary-reservation",
        "target": execution.approved_work_target(primary, "task-plan"),
        "facts": "Read the verification evidence",
        "commands": [],
    }
    f.assignment["authority"]["handler_support"] = [authority]
    evidence = {
        "instances": {"primary": [actor]},
        "auxiliary_support": {
            "authority": authority,
            "facts": authority["facts"],
            "commands": [],
            "primary_operation": "primary-reservation",
            "instance": slot_claim(primary, secondary, "independent-so"),
        },
    }
    result = {
        "pending_operations": [
            {
                "assignment": primary,
                "request": {"reference": "primary-reservation"},
                "instance": actor["observation"],
            }
        ]
    }
    assert execution.handler_auxiliary_support(
        f.assignment, primary, slot, evidence, result
    )
    assert result["dispatch"] is None
    (support,) = result["dispatches"]
    assert support["work"]["display_role"] == "Support Operator"
    assert support["authority"]["effects"] == []
    assert not support["procedure"]["phase_skills"]
    assert result["pending_operations"][0]["assignment"] == primary
    for wrong in (
        {**authority, "attempt": "foreign"},
        {**authority, "primary": "other"},
    ):
        with pytest.raises(BundleError, match="exact current reserved primary"):
            execution.handler_auxiliary_support(
                f.assignment,
                primary,
                slot,
                {
                    **evidence,
                    "auxiliary_support": {
                        **evidence["auxiliary_support"],
                        "authority": wrong,
                    },
                },
                result,
            )


def handler_final_reuse_git(f, fault=None):
    from adaptive_preparation import requirements

    worktree = f.repository

    def git(*args):
        return subprocess.check_output(
            [
                "git",
                "-C",
                str(worktree),
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
                *args,
            ],
            text=True,
        ).strip()

    git("init", "-q")
    (worktree / ".git/info/exclude").write_text("/*.json\n/*-request\n")
    roadmap = worktree / "roadmap.md"
    old = b"# Roadmap\n\n## Exact requirement\n\nKeep the original criterion.\n"
    new = old + b"\n## Settlement\n\nRecord the reviewed outcome.\n"
    roadmap.write_bytes(old)
    git("add", "roadmap.md")
    plan_work = f.assignment["work"]
    git("commit", "-qm", "Fixture parent")
    git(
        "commit",
        "--allow-empty",
        "-qm",
        "Original accepted member",
        "-m",
        f"Aquarium-Workflow: {plan_work['workflow_owner']}\n"
        f"Aquarium-Epic: {plan_work['epic']}\nAquarium-Task: TASK-001",
    )
    base = git("rev-parse", "HEAD")
    f.assignment["work"]["requirement_sources"] = [
        {
            "id": "roadmap",
            "path": "roadmap.md",
            "sha256": sha256(old),
            "section": "Exact requirement",
        }
    ]
    f.assignment["success_criteria"] = ["roadmap:whole"]
    f.assignment["target"].setdefault("prepared_definition", {})["coverage_plan"] = {
        "criteria": requirements(worktree, f.assignment),
    }
    roadmap.write_bytes(new)
    git("add", "roadmap.md")
    git("commit", "-qm", "Apply exact approved roadmap postimage")
    commit = git("rev-parse", "HEAD")
    target = f.assignment["target"]["candidate"]
    changes = {"roadmap.md": {"before": sha256(old), "after": sha256(new)}}
    proposal = {"diff": "Record the reviewed outcome", "targets": changes}
    approval = {
        "source": "user",
        "decision": "approved",
        "proposal": proposal,
        "reference": "original controlled approval",
    }
    native_nodes = (
        ("epic-postcommit-decision", "after-commit", 6),
        ("epic-postcommit", "post-hook", 5),
        ("epic-closeout-commit", "commit-from-grant", 4),
        ("epic-record-check", "applied-check", 3),
    )
    decision = {
        "attempt_id": "after-commit",
        "graph_node_id": "epic-postcommit-decision",
        "trace_sequence": 6,
        "option_id": "applicable",
        "effect": "advance",
        "target_graph_node_id": "epic-goal-basis",
        "goal_revision": 1,
        "references": [
            {
                "source_graph_node_id": "epic-postcommit",
                "source_attempt_id": "post-hook",
                "state": "resolved",
            }
        ],
    }
    validation_observe(
        f,
        "epic-goal-assessment",
        *(
            verification_trace(seq, node, attempt)
            for node, attempt, seq in native_nodes
        ),
        decisions=(decision,),
    )
    coordinator = {
        "schema": "aquarium.orchestration-checkpoint/v3",
        "work": execution.work_identity(f.assignment),
        "procedure": {"native": f.observation["status"]},
    }
    source_proof = {
        "checkpoint": coordinator,
        "proposal": proposal,
        "approval": approval,
        "sources": [{"path": "roadmap.md", "commit": base}],
    }
    selection = {
        "recording_context": a6_original(
            worktree, "issued-recording.json", coordinator
        ),
        "approved_sources": a6_original(
            worktree, "approved-sources.json", source_proof
        ),
    }
    recorded_changes = {
        "roadmap.md": {
            **changes["roadmap.md"],
            "before_mode": "100644",
            "after_mode": "100644",
        }
    }
    closeout = {
        "closeout-effect": "records-due",
        "target": target,
        "base": base,
        "paths": ["roadmap.md"],
        "changes": recorded_changes,
    }
    acceptance = {
        "source": "user",
        "decision": "accepted",
        "reference": approval["reference"],
        "work": execution.work_identity(f.assignment),
        "target": target,
        "proposal_sha256": sha256(execution.canonical_json(closeout)),
    }
    grant = {
        "id": "conditional-original",
        "kind": "conditional-closeout",
        "target": target,
        "epic": f.assignment["work"]["epic"],
        "owner": f.assignment["work"]["workflow_owner"],
        "paths": ["roadmap.md"],
        "consumed": True,
        "consumed_by": "original-post-hook-operation",
    }
    f.assignment["authority"].update(
        user_directions=[acceptance], commit_grants=[grant]
    )
    residue = execution.handler_git(
        worktree,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
        "--no-renames",
    )
    commit_receipt = {
        "commit": commit,
        "parent": base,
        "tree": git("rev-parse", "HEAD^{tree}"),
        "effect_verified": True,
        "paths": ["roadmap.md"],
        "grant": grant["id"],
        "operation": grant["consumed_by"],
        "acceptance_sha256": sha256(execution.canonical_json(acceptance)),
    }
    packet = {
        "proposal": closeout,
        "acceptance": acceptance,
        "grant": grant,
        "original_commit": commit_receipt,
        "snapshot": {
            "target": target,
            "base": base,
            "changes": recorded_changes,
            "commit": commit,
            "tree": commit_receipt["tree"],
            "residue_sha256": sha256(residue),
        },
    }
    basis = {
        "target": target,
        "closeout": packet,
        "commit": commit_receipt,
        "parent_attempt": "after-commit",
    }
    a5_validation_completed(
        f,
        "epic-postcommit",
        {
            "target": "foreign" if fault == "foreign-postcommit" else target,
            "closeout": packet,
            "commit": commit_receipt,
        },
        attempt_id="post-hook",
        successor="epic-postcommit-decision",
        successor_attempt="after-commit",
    )
    operation = grant["consumed_by"]
    operation_request = a6_original(
        worktree, "commit-operation-request.json", {"reference": operation}
    )
    f.qualification["current_action_checkpoint"]["handler_operations"] = [
        {
            "kind": "commit",
            "subject": grant["id"],
            "operation": operation,
            "session_id": "workflow",
            "goal_revision": 1,
            "state": "settled-verified",
            "request": operation_request,
            "result": a6_original(
                worktree,
                "commit-operation-result.json",
                {
                    "reference": operation,
                    "request_sha256": operation_request["sha256"],
                    "settled": True,
                    "commit_resolution": packet,
                },
            ),
        }
    ]
    basis["boundary"] = "completed"
    a5_validation_completed(
        f,
        "epic-closeout-commit",
        packet,
        attempt_id="commit-from-grant",
        successor="epic-postcommit",
        successor_attempt="post-hook",
    )
    a5_validation_completed(
        f,
        "epic-record-check",
        packet,
        attempt_id="applied-check",
        successor="epic-record-decision",
        extra=(
            {
                "item_id": "current-closeout-readiness",
                "type": "check_result",
                "value": {"outcome": "fail" if fault == "wrong-check" else "pass"},
            },
        ),
    )
    return basis, selection, native_nodes, decision


@pytest.mark.parametrize(
    "fault", [None, "source-drift", "wrong-check", "foreign-postcommit"]
)
def test_handler_final_reuse_reads_original_git_and_postcommit(
    archived_packaged_handler_validation, fault
):
    from types import SimpleNamespace

    f = archived_packaged_handler_validation
    worktree = f.repository
    basis, selection, _, _ = handler_final_reuse_git(f, fault)
    status = f.native_reads["status", "--verbose"][1]
    execution.validation_verified_boundary(
        worktree,
        f.assignment,
        basis,
        "completed",
        status,
        f.qualification["current_action_checkpoint"],
    )
    if fault == "source-drift":
        with (worktree / "roadmap.md").open("ab") as roadmap:
            roadmap.write(b"Unapproved postimage.\n")
    client = SimpleNamespace(read=lambda args, *_: f.native_reads[tuple(args)][1])
    args = (
        worktree,
        f.assignment,
        {**f.observation, "status": status},
        status,
        (f.qualification["current_action_checkpoint"], []),
        client,
        basis,
        selection,
        status["current_trace_history"]["entries"],
        f.observation,
    )
    if fault is None:
        execution.validation_reuse_closeout(*args)
    else:
        with pytest.raises(
            BundleError, match="not current|post-hook original|applied and committed"
        ):
            execution.validation_reuse_closeout(*args)


def test_handler_early_ee_rejects_unbound_origin(current_action):
    f = current_action
    bad = a6_original(
        f.repository, "foreign-early.json", {"instance": {}, "authority": "copied"}
    )
    with pytest.raises(BundleError, match="approval|approved|assignment/v3|exact"):
        execution.handler_early_ee(
            f.repository,
            f.assignment,
            {
                "handler_early_ee": {
                    name: bad
                    for name in (
                        "request",
                        "result",
                        "approval",
                        "report",
                        "assignment",
                    )
                }
            },
        )


@pytest.mark.parametrize("case", ["original", "nested", "foreign", "co-author"])
def test_handler_correction_brief_uses_attributed_original(current_action, case):
    f = current_action
    work = execution.work_identity(f.assignment)
    f.assignment["target"]["coordinator_identity"] = {"public_handle": "coordinator"}
    f.assignment["authority"]["writer_grant"] = {
        "id": "bounded-grant",
        "paths": ["roadmap.md"],
    }
    producer = "coordinator" if case == "co-author" else "original-to"
    artifact = a6_original(
        f.repository,
        "correction-facts.json",
        {
            "work": {"display_role": "Task Operator"},
            "native": {"public_handle": producer},
            "findings": [{"id": "F1", "state": "observed"}],
        },
    )
    brief = {
        "findings": [{"id": "F1", "report": artifact}],
        "paths": ["roadmap.md"],
        "outcome": "resolve-scoped-findings",
        "judgments": ["affected"],
        "checks": ["check-original-record"],
        "grant": "bounded-grant",
    }
    if case == "nested":
        brief["findings"][0]["repair"] = {"prescription": "apply Coordinator patch"}
    checkpoint = {
        "originals": [
            {
                "artifact": artifact,
                "source": {
                    "producer": producer,
                    "work": work,
                    "session_id": "foreign" if case == "foreign" else "workflow",
                },
            }
        ]
    }
    args = (f.repository, f.assignment, checkpoint, f.observation["status"], brief)
    if case == "original":
        assert execution.handler_correction_brief(*args) == brief
    else:
        with pytest.raises(
            BundleError, match="prescriptions|attributed original|authored by"
        ):
            execution.handler_correction_brief(*args)


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_handler_retain_before_start(tmp_path, family):
    from adaptive_bundles import resolve_bundle
    from adaptive_definitions import definition_id, pair_key
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    entrypoint = "epic-handler"
    client, invocation, _, package = retained_pair_case(
        tmp_path, family, f"epic-handler-{family}", entrypoint
    )
    binding = package["binding"]
    source = Path(package["path"])
    keys = pair_key(binding)
    root = "owned-definitions"
    roots = [root]
    value = invocation["assignment"]
    value["target"]["procedure_plan"]["discovery_roots"] = roots
    value["authority"]["preparation"] = {
        "roots": roots,
        "write_root": root,
        "native_authoring": True,
    }

    def resolve():
        return resolve_bundle(
            tmp_path,
            roots,
            keys,
            native_identity=client.pair_identity,
            bundle_id=definition_id(binding),
        )

    assert resolve()["status"] == "missing"
    result = execution.scoped_retain(
        tmp_path,
        roots,
        entrypoint,
        client,
        invocation,
        source=str(source / "procedure.yaml"),
        group=str(source / "group.yaml"),
        binding=str(source / "binding.json"),
        write_root=root,
    )
    assert result["status"] == "retained"
    assert result["bundle_id"] == definition_id(binding)
    observed = resolve()
    assert observed["status"] == "resolved" and observed["path"] == result["path"]
    assert observed["binding"] == binding
    assert observed["source"] == package["source"]
    assert observed["group_source"] == package["group_source"]
    assert client.health_calls == 0
    assert not (tmp_path / ".podway").exists()


def issue_readonly_investigation(repository, assignment, actor):
    import adaptive_roles as roles

    body = json.dumps(assignment)
    path = repository / "issued-investigation.json"
    path.write_bytes(body.encode())
    reference = {
        "path": str(path),
        "bytes": len(body.encode()),
        "sha256": sha256(body.encode()),
    }
    issued = {"reference": reference, "body": body}
    prepared = roles.prepare_role_dispatch(assignment, "native-investigation", issued)
    report = {
        "schema": "aquarium.executor-handoff/v3",
        "assignment": prepared["issued_assignment"]["reference"],
        "native": actor,
        "deliverables": ["Scoped investigation"],
        "changed_artifacts": [],
        "outputs": [],
        "modifying_descendants": [],
        "results": [
            {
                "id": "scope-and-evidence",
                "fact": (
                    f"Verified issued assignment ({reference['bytes']} bytes, "
                    f"{reference['sha256']}) and pinned requirements identifying "
                    "the affected surface."
                ),
                "evidence": [
                    ".podway/runtime/task-context.json",
                    ".podway/procedures/.candidates/example/procedure.yaml",
                    ".podway/procedures/.candidates/example/binding.json",
                    {
                        "reference": "../../epic043-custody-private/P07-prepared-assignment.original.json",
                        "basis": "Predecessor preparation observation.",
                    },
                    "docs/roadmap/README.md",
                    {"id": "original-requirements"},
                ],
            }
        ],
        "evidence": [
            {
                "reference": ".podway/runtime/issued-investigation.json",
                "basis": "Firsthand byte and SHA-256 verification of the issued assignment.",
            },
            {
                "reference": ".podway/runtime/task-context.json",
                "basis": "Selected Coordinator context.",
            },
            ".podway/procedures/.candidates/example/procedure.yaml",
            ".podway/procedures/.candidates/example/binding.json",
            "../../epic043-custody-private/P07-prepared-assignment.original.json",
            {
                "reference": "../../epic043-custody-private/P04-assessment.json",
                "basis": "Predecessor early Epic assessment.",
            },
            "docs/roadmap/README.md",
            "AGENTS.md",
            {"id": "original-requirements"},
        ],
        "gaps": [],
        "settlement": {},
        "next_owner": "Coordinator",
    }
    return prepared, report


def intake_readonly_investigation(reservation, issued, report):
    import adaptive_roles as roles

    original = {
        "status": "complete",
        "mode": "body",
        "media_type": "application/json",
        "instance": reservation["instance"],
        "request": reservation["request"],
        "receipt": {"reference": reservation["request"]["reference"]},
        "issued_assignment": issued,
        "body": json.dumps(report),
    }
    intaken = roles.intake(reservation, original)
    observation = {
        "instance": reservation["instance"],
        "request": reservation["request"],
        "operation": {
            "reference": reservation["request"]["reference"],
            "status": "completed",
            "settled": True,
        },
        "basis": "current-observation",
        "ready": True,
        "modifying_descendants": [],
        "outputs": [],
    }
    return intaken, observation, original


@pytest.mark.parametrize("entrypoint", ["epic-handler", "epic-squad"])
def test_task211_historical_owner_bound_validation_catalogue(
    tmp_path, monkeypatch, entrypoint
):
    import adaptive_admission
    from test_procedure_alignment_contracts import materialize_historical_assets

    archive = materialize_historical_assets(tmp_path / "legacy-assets")
    monkeypatch.setattr(adaptive_admission, "ASSETS", archive)
    binding = adaptive_admission.installed_package(
        f"adaptive/reusable/{entrypoint}-validation.yaml", generation=2
    )["binding"]
    other = "epic-handler" if entrypoint == "epic-squad" else "epic-squad"
    assignment = {
        "work": {"workflow_owner": f"aquarium:{entrypoint}"},
        "target": {"procedure_plan": {"entrypoint": entrypoint}},
    }
    assert execution.packaged_epic(assignment, binding, "validation")
    assert not execution.packaged_epic(assignment, binding, "goal")
    assignment["work"]["workflow_owner"] = f"aquarium:{other}"
    assert not execution.packaged_epic(assignment, binding, "validation")


def test_task211_policy_does_not_lower_a_review_operation():
    assignment = {
        "work": {
            "repository": "/fixture",
            "epic": "EPIC-044",
            "task": None,
            "roadmap": "docs/roadmap/README.md",
            "workflow_owner": "aquarium:epic-squad",
        },
        "target": {
            "procedure_plan": {"entrypoint": "epic-squad", "family": "validation"}
        },
        "authority": {"review": {"route": "not-required"}},
    }
    basis = {
        "effective_route": "not-required",
        "review_scope": {
            "work": execution.work_identity(assignment),
            "candidate": "candidate",
            "goal_revision": 1,
        },
    }
    pin = {
        "path": "first-view.json",
        "bytes": 10,
        "sha256": "sha256:" + "a" * 64,
        "media_type": "application/json",
    }
    status = {"goal_revision": 1, "session": {"id": "original"}}
    policy = execution.squad_review_policy(
        assignment, status, basis, pin, "policy-producer"
    )
    result = execution.handler_review_facts(
        basis, policy, "not-required", "policy-not-required", policy=policy
    )
    assert result == {
        "review-proof-path": "policy-not-required",
        "review-evidence-kind": "not-required",
        "review-mode": "not-applicable",
        "assessment-kind": "not-applicable",
        "prior-review-route": "not-applicable",
        "prior-review-operation": "not-applicable",
        "candidate": "candidate",
        "policy-not-required": policy,
    }
    with pytest.raises(BundleError):
        execution.handler_review_facts(
            basis,
            {**policy, "attempt": "different"},
            "not-required",
            "policy-not-required",
            policy=policy,
        )
    assignment["work"]["workflow_owner"] = "aquarium:epic-handler"
    assignment["target"]["procedure_plan"]["entrypoint"] = "epic-handler"
    with pytest.raises(BundleError):
        execution.squad_review_policy(assignment, status, basis, pin, "policy-producer")


@pytest.mark.parametrize("transition", ["first-start", "archive", "replace"])
@pytest.mark.parametrize("fault", [None, "receipt", "fresh-readback"])
def test_task211_start_receipt_and_fresh_prepared_observation(
    tmp_path, transition, fault
):
    from unittest.mock import Mock

    from adaptive_native_runtime import START_RESULT, WRAPPED, start_request
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, observation, pair = retained_pair_case(
        tmp_path, "goal", "epic-squad-goal", "epic-squad"
    )
    (tmp_path / ".gitignore").write_text("/.podway/procedures/.local/\n")
    assignment = invocation["assignment"]
    assignment["authority"]["preparation"] = {
        "roots": ["definitions"],
        "write_root": "definitions",
    }
    packet = invocation["v3_runtime"]
    key = packet["start_key"] = "original-start"
    workspace = observation["workspace"]
    original = None
    if transition != "first-start":
        original = copy.deepcopy(observation)
        original["cursor"].update(session=str(uuid.uuid4()), session_revision=27)
        original["lifecycle"] = "running" if transition == "replace" else "completed"
    command = "session.start_replace" if transition == "replace" else "session.start"
    body = {"title": "Admitted successor"}
    if transition == "replace":
        body.update(
            reason="Preserve the predecessor", successor_bundle_id=pair["bundle_id"]
        )
    base_path = Path(pair["path"]) / "procedure.yaml"
    native = start_request(
        command,
        workspace,
        key,
        original["cursor"] if original else None,
        base_path.relative_to(tmp_path).as_posix(),
        observation["base"]["digest"],
        body,
    )
    assert native.outcome_scope == "session" and native.scope == "workspace"
    pending = {
        "native": native.pending(),
        "before": original,
        "fingerprint": {
            "work": copy.deepcopy(assignment["work"]),
            "request": {
                "input": body,
                "expected": {"bundle_id": pair["bundle_id"]},
            },
        },
    }
    journal, name = execution.scoped_journal_location(
        tmp_path, ["definitions"], assignment, packet, key
    )
    execution.scoped_save_pending(tmp_path, journal, name, pending)
    original_bytes = (journal / name).read_bytes()
    result = {
        "schema": START_RESULT,
        "operation": command,
        "procedure_schema": "podway.procedure/v3",
        "procedure_digest": sha256(b"foreign")
        if fault == "receipt"
        else observation["base"]["digest"],
        "default_group_digest": None,
        "session_id": observation["cursor"]["session"],
        "revision": 0,
        "session_state": "prepared",
        "goal_defined": False,
        "dry_run": False,
    }
    runtime = Mock()
    if original:
        result["existing_session"] = {
            "session_id": original["cursor"]["session"],
            "session_revision": 27,
            "lifecycle": original["lifecycle"],
            "action": "supersede_archive" if transition == "replace" else "archive",
        }
        archived = copy.deepcopy(original)
        disposition = {"kind": "handed_off"}
        if transition == "replace":
            archived["cursor"]["session_revision"] += 1
            archived["lifecycle"] = "cancelled"
            disposition = {
                "kind": "superseded",
                "successor_session_id": result["session_id"],
                "reason": body["reason"],
            }
        runtime.archive_show.return_value = {
            "observation": archived,
            "disposition": disposition,
        }
    if native.schema == WRAPPED:
        result = {
            "schema": WRAPPED,
            "workspace_sequence": observation["workspace_sequence"],
            "mutation_result": result,
            "observation": copy.deepcopy(observation),
        }
    runtime.outcome.return_value = {
        "schema": "podway.output/v4",
        "command": command,
        "workspace": {"uuid": workspace},
        "result": result,
    }
    if fault == "fresh-readback":
        observation["cursor"]["session"] = str(uuid.uuid4())

    options = (
        runtime,
        observation,
        pair,
        tmp_path,
        ["definitions"],
        assignment,
        packet,
    )
    if fault:
        with pytest.raises(BundleError, match="Prepared successor") as error:
            execution.scoped_prepared_receipt(*options)
        assert error.value.code == "outcome-unknown"
    else:
        execution.scoped_prepared_receipt(*options)
    runtime.outcome.assert_called_once_with(native)
    if original and not fault:
        runtime.archive_show.assert_called_once_with(
            workspace, original["cursor"]["session"]
        )
    else:
        runtime.archive_show.assert_not_called()
    assert (journal / name).read_bytes() == original_bytes


def test_task211_commit_uses_new_intake_only_for_unused_grant(monkeypatch, tmp_path):
    import adaptive_squad

    calls = []

    def new(repository, value, *, packaged):
        calls.append(("new", value["grant"]["id"]))
        assert packaged and value["grant"]["consumed"] is False
        return {"current_composition": value["composition"]}

    def existing(repository, value, *, verified_existing, packaged):
        calls.append(("existing", value["grant"]["id"]))
        assert verified_existing and packaged and value["grant"]["consumed"] is True
        return {"current_composition": value["composition"]}

    monkeypatch.setattr(adaptive_squad, "commit_handoff", new)
    monkeypatch.setattr(adaptive_squad, "verify_commit_basis", existing)
    composition = {"composition": {"phase": "task-result", "target": "candidate"}}
    acceptance = {
        "decision": "approved",
        "composition_sha256": sha256(execution.canonical_json(composition)),
    }
    packet = {
        "squad_commit": composition,
        "acceptance": acceptance,
        "grant": {"id": "original", "paths": ["changed"], "consumed": False},
    }
    assert (
        execution.squad_commit_approval(tmp_path, {}, packet, ["changed"])["acceptance"]
        == acceptance
    )
    packet["grant"]["consumed"] = True
    assert (
        execution.squad_commit_approval(
            tmp_path, {}, packet, ["changed"], existing=True
        )["acceptance"]
        == acceptance
    )
    packet["squad_commit"] = {"composition": {"phase": "integration"}}
    with pytest.raises(BundleError, match="exact approval"):
        execution.squad_commit_approval(
            tmp_path, {}, packet, ["changed"], existing=True
        )
    assert calls == [("new", "original"), ("existing", "original")]


def packaged_squad_action(f, family):
    import yaml

    package = f"adaptive/reusable/epic-squad-{family}.yaml"
    f.binding.clear()
    with use_archived_package_catalog(f.archived_assets):
        f.binding.update(execution.installed_package(package)["binding"])
    f.document.clear()
    f.document.update(yaml.safe_load((f.archived_assets / package).read_bytes()))
    f.assignment["work"]["workflow_owner"] = "aquarium:epic-squad"
    f.assignment["target"]["procedure_plan"].update(
        entrypoint="epic-squad", family=family
    )
    f.assignment["target"]["squad"] = {"profiles": {}}
    f.assignment["target"]["candidate"] = "current-squad-candidate"
    return f


@pytest.mark.parametrize("stage", ["policy", "policy-intake", "prior-review"])
def test_packaged_squad_goal_review_reads_native_history(
    current_action, monkeypatch, stage
):
    f = packaged_squad_action(current_action, "goal")
    namespace = "task-review"
    source, policy, route = (
        f"{namespace}-{suffix}" for suffix in ("basis", "not-required", "route")
    )
    node = policy if stage == "policy" else "task-current-issues"
    choice = "prior-applies" if stage == "prior-review" else "not-required"
    f.assignment["authority"]["review"]["route"] = (
        "herdr" if stage == "prior-review" else "not-required"
    )
    decision = {
        "trace_sequence": 5,
        "attempt_id": "selected-review-route",
        "option_id": choice,
        "target_graph_node_id": node if stage == "prior-review" else policy,
        "goal_revision": 1,
        "references": [
            {
                "source_graph_node_id": source,
                "source_attempt_id": "review-basis",
                "state": "resolved",
            }
        ],
    }
    history = [verification_trace(5, route, "selected-review-route")]
    if stage == "policy-intake":
        history.insert(0, verification_trace(6, policy, "policy-attempt"))
    validation_observe(f, node, *history, decisions=[decision])
    assert "decision_history" not in f.observation["status"]
    basis = {
        "review_scope": {
            "work": execution.work_identity(f.assignment),
            "goal_revision": 1,
            "candidate": f.assignment["target"]["candidate"],
        },
        "effective_route": f.assignment["authority"]["review"]["route"],
    }
    facts = {(source, "review-route"): choice}
    originals = {(source, "original-evidence"): basis}
    values = [
        {
            "placement": source,
            "attempt_id": "review-basis",
            "item_id": "original-evidence",
        }
    ]
    monkeypatch.setattr(execution, "read_current_values", lambda *args: values)
    monkeypatch.setattr(
        execution, "handler_control_inputs", lambda *args: (facts, originals)
    )
    if stage == "prior-review":
        basis["technical_review"] = {"operation": "original-review"}

        def ledger(*args, **kwargs):
            raise BundleError(
                "not-established", "Original prior review operation is due"
            )

        monkeypatch.setattr(execution, "handler_operation", ledger)
        with pytest.raises(BundleError, match="Original prior review operation is due"):
            archived_goal_result(f, verbose=True)
    else:
        view = "task-first-view-basis"
        pin = a6_original(f.repository, "first-view.json", {"composition": {}})
        monkeypatch.setattr(execution, "verified_squad_first_view", lambda *args: None)
        if stage == "policy":
            monkeypatch.setattr(
                execution,
                "validation_latest_assessment",
                lambda *args, **kwargs: ({}, None, pin),
            )
            control = archived_goal_result(f, verbose=True)
            assert control["status"] == "policy-current"
            assert control["policy-not-required"]["attempt"] == "current"
        else:
            values.extend(
                [
                    {
                        "placement": policy,
                        "attempt_id": "policy-attempt",
                        "item_id": "policy-not-required",
                    },
                    {
                        "placement": view,
                        "attempt_id": "first-view",
                        "item_id": "original-evidence",
                        "value": {
                            "location": pin["path"],
                            "location_type": "path",
                            "media_type": pin["media_type"],
                            "sha256_digest": pin["sha256"],
                            "size_bytes": pin["bytes"],
                        },
                    },
                ]
            )
            originals[view, "original-evidence"] = {}
            originals[policy, "policy-not-required"] = execution.squad_review_policy(
                f.assignment, f.observation["status"], basis, pin, "policy-attempt"
            )
            assert archived_goal_result(f, verbose=True)["issue-route"] == "accept"
    assert ("status", "--verbose") in f.calls


def test_squad_reuse_original_restores_both_roadmap_candidate_aliases(monkeypatch):
    class ReachedOriginalIntegration(Exception):
        pass

    assignment = {
        "work": {"roadmap": "docs/roadmap/README.md"},
        "target": {
            "candidate": "postimage",
            "squad": {"candidate": "postimage", "plan": "original-plan"},
        },
    }
    proposal = {"closeout-effect": "records-due", "paths": ["docs/roadmap/README.md"]}
    basis = {
        "boundary": "completed",
        "commit": "exact-commit",
        "closeout": {"proposal": proposal},
    }
    selection = {
        "scope": {"attempt": "scope"},
        "scope_decision": "chosen",
        "proposal": sha256(execution.canonical_json(proposal)),
        "original_target": "preimage",
    }
    decision = {
        "attempt_id": "chosen",
        "graph_node_id": "epic-scope-decision",
        "option_id": "record-only-closeout",
        "effect": "advance",
        "goal_revision": 1,
        "target_graph_node_id": "epic-promotion-plan",
        "references": [
            {
                "source_graph_node_id": "epic-scope-basis",
                "source_attempt_id": "scope",
                "state": "resolved",
            }
        ],
    }
    attempts = [{"attempt_id": "chosen", "validity": "valid", "lifecycle": "completed"}]
    monkeypatch.setattr(
        execution,
        "handler_history",
        lambda _, window, _client: (
            [decision] if window == "decision_history" else attempts
        ),
    )
    scope = {"integration_artifact": {"path": "original.json"}}
    monkeypatch.setattr(
        execution, "validation_prior_original", lambda *args, **kwargs: (scope, {})
    )

    def record_only(_repo, restored, _observation, _context, _client, original):
        assert execution.approved_work_target(restored, "epic-closeout") == "preimage"
        assert (
            restored["target"]["candidate"] == restored["target"]["squad"]["candidate"]
        )
        assert restored["target"]["squad"]["plan"] == "original-plan"
        assert original == scope
        raise ReachedOriginalIntegration

    monkeypatch.setattr(execution, "validation_record_only", record_only)
    with pytest.raises(ReachedOriginalIntegration):
        execution.validation_reuse_original(
            Path("/fixture"),
            assignment,
            {},
            {"goal_revision": 1},
            ({}, []),
            None,
            basis,
            selection,
        )
    assert (
        assignment["target"]["candidate"]
        == assignment["target"]["squad"]["candidate"]
        == "postimage"
    )


@pytest.fixture
def t232_wrapper_support_action():
    from adaptive_roles import intake, reserve, slot_assignment
    from test_adaptive_roles_unit import (
        WRAPPER_PROFILE,
        brief_for,
        channel_role_case,
        make_original,
        observation_for,
        observations,
        original_channel_report,
        wrapper_assignment,
    )

    state, args = channel_role_case(adapter="herdr-core")
    scoped = args["assignment"]
    approved = wrapper_assignment()
    scoped["work"].update(approved["work"])
    scoped["target"].update(approved["target"])
    slot = role_slot("support", "Support Operator", "deliver-work", "factual-support")
    dispatch = copy.deepcopy(scoped)
    slot_assignment(scoped, slot, scoped["target"]["role_execution"])
    expected, observed = observations(brief_for(scoped), "herdr-core")
    observed["settings"].update(
        observed=WRAPPER_PROFILE.copy(), profile_status="matched"
    )
    args["instance"].update(expected=expected, observation=observed)
    args["context"]["dispatches"] = [copy.deepcopy(scoped)]
    reserved = reserve(**args)
    assert reserved["status"] == "reserved", reserved
    reservation = reserved["reservation"]
    original = make_original(reservation)
    report = json.loads(original["body"])
    report["evidence"][0]["bytes"] = 1
    report["results"] = [
        {"fact": "The original has one byte", "evidence": report["evidence"]}
    ]
    report["gaps"] = []
    outputs = observation_for(reservation)["outputs"]
    outputs[0]["bytes"] = 1
    report["settlement"]["outputs"] = outputs
    assert report["authority"]["effects"] == [] and report["changed_artifacts"] == []
    assert {"writer_grant", "commit_grants"}.isdisjoint(report["authority"])
    original["body"] = json.dumps(report, sort_keys=True, indent=2)
    original = original_channel_report(state, reservation, original)
    admitted = intake(reservation, original)
    assert admitted["status"] == "intaken", admitted
    return state, dispatch, slot, args["instance"], report, admitted["reservation"]


def test_t232_settled_support_compares_canonical_json_and_actor(
    t232_wrapper_support_action,
):
    from adaptive_roles import factual_support_handoff, settle
    from test_adaptive_roles_unit import channel_settlement, herdr_actor

    state, _, _, _, report, received = t232_wrapper_support_action
    scoped, actor = received["assignment"], received["instance"]
    observation = channel_settlement(state, received)
    observation["outputs"][0]["bytes"] = 1
    settled = settle(received, observation)
    assert settled["status"] == "settled", settled
    proof = settled["reservation"]
    assert execution.settled_support_reservation(scoped, actor, report, proof) == proof
    assert (
        factual_support_handoff(scoped, actor, report, settled_reservation=proof)[
            "report"
        ]
        == report
    )

    changed = copy.deepcopy(report)
    changed["evidence"][0]["bytes"] = True
    assert changed == report  # Python equality alone would admit this mutation.
    with pytest.raises(BundleError, match="original attributed result"):
        execution.settled_support_reservation(scoped, actor, changed, proof)
    with pytest.raises(BundleError, match="original attributed result"):
        execution.settled_support_reservation(
            scoped, herdr_actor("herdr-core", handle="other-actor"), report, proof
        )
    with pytest.raises(BundleError, match="original attributed result"):
        execution.settled_support_reservation(
            scoped, herdr_actor("herdr-tui"), report, proof
        )
    foreign = {**proof, "request": {**proof["request"], "reference": "foreign"}}
    with pytest.raises(BundleError, match="settled original support operation"):
        execution.settled_support_reservation(scoped, actor, report, foreign)


@pytest.mark.parametrize(
    ("owner", "family", "node", "selector"),
    [
        (
            "handler",
            "validation",
            "epic-integration-assessment",
            "integration-assessment",
        ),
        ("squad", "goal", "task-epic-contribution", "epic-contribution"),
    ],
)
def test_packaged_v3_epic_evaluator_reservation_uses_exact_group_operation(
    owner, family, node, selector
):
    from adaptive_definitions import canonical_json
    from adaptive_qualification import qualify
    from test_adaptive_admission_v3_unit import documents

    base, group, binding = documents(f"aquarium-epic-{owner}-{family}-v3")
    qualified = qualify(base, binding, group=group)
    assert qualified["status"] == "compatible", qualified
    operation = qualified["operations"][f"group/{node}"]
    [slot] = operation["role_slots"]
    assert (slot["role"], slot["duty"], slot["selector"]) == (
        "Epic Evaluator",
        "verification",
        selector,
    )
    attempt = {
        "node": node,
        "attempt": "group-evaluation-attempt",
        "scope": {"kind": "group", "group_execution_id": "selected-execution"},
    }
    observation = {
        "workspace": "fixture-workspace",
        "cursor": {"attempt": attempt, "goal_revision": 2},
    }
    candidate = sha256(canonical_json(binding))
    assignment = {"role": operation["role"], "target": {}, "authority": {"effects": []}}
    actor = {"route": "native", "runtime_session": "epic-ee", "public_handle": "ee"}
    frame = {
        "workspace": observation["workspace"],
        "attempt": attempt,
        "goal_revision": 2,
        "candidate": candidate,
        "operation_digest": operation["digest"],
    }
    reference = "fixture-ee"
    issued = {
        "assignment": assignment,
        "actor": actor,
        "frame": frame,
        "operation": reference,
    }
    reservation = {
        "assignment": assignment,
        "instance": actor,
        "scoped_frame": frame,
        "request": {"reference": reference, "bytes": canonical_json(issued).decode()},
    }
    packet = {
        "candidate": candidate,
        "_retained_roles": {
            "workspace": observation["workspace"],
            "reservations": {reference: reservation},
        },
    }
    assert (
        execution.scoped_role_dispatch(observation, packet, operation, reference)
        == issued
    )
    with pytest.raises(BundleError, match="another action or candidate"):
        execution.scoped_role_dispatch(
            observation, packet, {**operation, "digest": sha256(b"foreign")}, reference
        )


def test_dirws_journal_and_lock_helpers_skip_git_check_ignore(monkeypatch, tmp_path):
    import shutil
    from unittest.mock import Mock

    import adaptive_bundles
    import adaptive_finalization
    from adaptive_native_runtime import START_RESULT, WRAPPED, start_request
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, observation, pair = retained_pair_case(
        tmp_path, "goal", "goal", "epic-handler"
    )
    shutil.rmtree(tmp_path / ".git", ignore_errors=True)
    pair["base_path"] = Path(pair["path"]) / "procedure.yaml"
    assignment = invocation["assignment"]
    assignment["authority"]["preparation"] = {
        "roots": ["definitions"],
        "write_root": "definitions",
    }
    packet = invocation["v3_runtime"]
    key = packet["start_key"] = "dirws-start-1"
    workspace = observation["workspace"]

    def no_check_ignore(_repo, *args):
        if args and args[0] == "check-ignore":
            raise AssertionError("git check-ignore must not run on directory workspace")
        raise AssertionError(f"unexpected git call: {args}")

    monkeypatch.setattr(adaptive_bundles, "git", no_check_ignore)
    monkeypatch.setattr(adaptive_finalization, "git", no_check_ignore)

    with execution.scoped_store_lock(
        tmp_path, workspace, workspace_kind="directory"
    ) as verify:
        verify()

    base_path = Path(pair["path"]) / "procedure.yaml"
    native = start_request(
        "session.start",
        workspace,
        key,
        None,
        base_path.relative_to(tmp_path).as_posix(),
        observation["base"]["digest"],
        {"title": "Dirws Start"},
    )
    pending = {
        "native": native.pending(),
        "before": None,
        "fingerprint": {
            "work": copy.deepcopy(assignment["work"]),
            "request": {
                "input": {"title": "Dirws Start"},
                "expected": {"bundle_id": pair["bundle_id"]},
            },
        },
    }
    journal, name = execution.scoped_journal_location(
        tmp_path, ["definitions"], assignment, packet, key, workspace_kind="directory"
    )
    execution.scoped_save_pending(tmp_path, journal, name, pending)

    client = Mock(
        generation=3,
        repository=tmp_path,
        workspace_kind="directory",
    )
    runtime = Mock(client=client)
    runtime.outcome.return_value = {
        "schema": "podway.output/v4",
        "command": "session.start",
        "workspace": {"uuid": workspace},
        "result": {
            "schema": WRAPPED,
            "workspace_sequence": observation["workspace_sequence"],
            "mutation_result": {
                "schema": START_RESULT,
                "operation": "session.start",
                "procedure_schema": "podway.procedure/v3",
                "procedure_digest": observation["base"]["digest"],
                "default_group_digest": None,
                "session_id": observation["cursor"]["session"],
                "revision": 0,
                "session_state": "prepared",
                "goal_defined": False,
                "dry_run": False,
            },
            "observation": copy.deepcopy(observation),
        },
    }
    execution.scoped_prepared_receipt(
        runtime, observation, pair, tmp_path, ["definitions"], assignment, packet
    )

    group_exec = observation["cursor"]["selected_group"] or "exec-1"
    observation["cursor"]["selected_group"] = group_exec
    act_key = "dirws-act-1"
    packet["activation_keys"] = {group_exec: act_key}
    act_native = Mock(command="group.activate", key=act_key, workspace=workspace)
    from adaptive_native_runtime import NativeRequest

    act_req = NativeRequest(
        "group.activate",
        ("group", "activate"),
        "podway.successor-group-activation-result/v1",
        act_key,
        workspace,
        "session",
        b"{}",
    )
    runtime.client.successor_identity.return_value = {"version": "v0.2.20"}
    act_journal, act_name = execution.scoped_journal_location(
        tmp_path,
        ["definitions"],
        assignment,
        packet,
        act_key,
        workspace_kind="directory",
    )
    execution.scoped_save_pending(
        tmp_path,
        act_journal,
        act_name,
        {
            "native": act_req.pending(),
            "before": {"cursor": {"session": observation["cursor"]["session"]}},
            "fingerprint": {
                "work": copy.deepcopy(assignment["work"]),
                "native_identity": {"version": "v0.2.20"},
                "request": {
                    "command": "group.activate",
                    "expected": {"bundle_id": pair["bundle_id"]},
                    "input": {"group_bundle_id": pair["bundle_id"]},
                },
            },
        },
    )
    runtime.client.pair_identity.side_effect = lambda *_members: (
        execution.pair_key(pair["binding"])
        if hasattr(execution, "pair_key")
        else (pair["base_key"], pair["group_key"])
    )
    runtime.outcome.return_value = {"result": {"execution_id": group_exec}}
    observation["selection"] = {
        "definition_digest": sha256(b"replacement"),
        "execution": group_exec,
    }
    monkeypatch.setattr(
        execution,
        "scoped_pair",
        lambda *_a, **_kw: (_ for _ in ()).throw(
            BundleError("resolved", "reached scoped_pair")
        ),
    )
    with pytest.raises(BundleError, match="reached scoped_pair"):
        execution.scoped_live_pair(
            tmp_path,
            ["definitions"],
            runtime,
            {},
            assignment,
            packet,
            pair,
            observation,
            lambda _path: (None, None, None),
        )
    assert act_native.key == act_key

    # scoped_recover_owner passes workspace_kind="directory" through to scoped_store_lock.
    monkeypatch.setattr(
        execution, "scoped_reconcile_effect_owner", lambda *_a, **_kw: None
    )
    adaptive_finalization.scoped_recover_owner(
        client, observation, packet, {"id": "g1"}
    )


def test_scoped_apply_xrefs_excluded_from_journal_and_replay_fingerprint(
    monkeypatch, tmp_path
):
    import shutil
    from unittest.mock import Mock

    import adaptive_bundles
    from adaptive_native_runtime import START_RESULT, WRAPPED
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, observation, pair = retained_pair_case(
        tmp_path, "goal", "goal", "epic-handler"
    )
    shutil.rmtree(tmp_path / ".git", ignore_errors=True)
    pair["base_path"] = Path(pair["path"]) / "procedure.yaml"
    assignment = invocation["assignment"]
    assignment["authority"]["preparation"] = {
        "roots": ["definitions"],
        "write_root": "definitions",
    }
    packet = invocation["v3_runtime"]
    workspace = observation["workspace"]
    session = observation["cursor"]["session"]
    refs = ["aq:gul:initiative:INIT-07"]

    monkeypatch.setattr(adaptive_bundles, "git", lambda *_a, **_kw: Mock(returncode=0))
    monkeypatch.setattr(execution, "scoped_original_sources", lambda *_a, **_kw: None)
    monkeypatch.setattr(execution, "scoped_pair", lambda *_a, **_kw: pair)
    monkeypatch.setattr(
        execution, "scoped_check_owner_reservations", lambda *_a, **_kw: None
    )
    monkeypatch.setattr(execution, "scoped_check_journals", lambda *_a, **_kw: None)

    req_base = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.start",
        "expected": {
            "workspace_uuid": workspace,
            "cursor": None,
            "bundle_id": pair["bundle_id"],
            "operation": None,
        },
        "idempotency_key": "xref-replay-1",
        "input": {"title": "Start", "existing": "absent", "context_refs": refs},
    }
    packet["authorizations"] = [
        {
            "command": "session.start",
            "expected": copy.deepcopy(req_base["expected"]),
            "input_digest": sha256(execution.canonical_json(req_base["input"])),
            "source": "user",
            "reference": "auth-xref-1",
            "consumed": False,
        }
    ]
    monkeypatch.setattr(
        execution,
        "scoped_runtime_preflight",
        lambda *_a, **_kw: (assignment, packet, current_request),
    )

    podway_exe = tmp_path / "podway"
    podway_exe.write_text("#!/bin/sh\n")
    client = Mock(
        generation=3,
        repository=tmp_path,
        executable=str(podway_exe),
        environment=None,
        workspace_kind="directory",
    )
    client.health.return_value = None
    client.observe.side_effect = BundleError("SESSION_NOT_FOUND", "none")
    client.successor_identity.return_value = {
        "version": "v0.2.20",
        "contract_manifest_digest": (
            "sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804"
        ),
    }
    client.supports_context_refs.return_value = True
    started_obs = copy.deepcopy(observation)
    started_obs["workspace_sequence"] = 2
    started_obs["lifecycle"] = "prepared"
    started_obs["lifecycle_guidance"] = {"activity": "prepared", "allowed": []}
    started_obs["cursor"].update(
        session_revision=0, attempt=None, goal_revision=None, selected_group=None
    )
    started_obs["selection"] = None
    envelope = {
        "schema": "podway.output/v4",
        "command": "session.start",
        "request_id": "req-xref-1",
        "workspace": {
            "uuid": workspace,
            "root": str(tmp_path),
            "latest_workspace_sequence": 2,
        },
        "result": {
            "schema": WRAPPED,
            "workspace_sequence": 2,
            "mutation_result": {
                "schema": START_RESULT,
                "operation": "session.start",
                "procedure_schema": "podway.procedure/v3",
                "procedure_digest": observation["base"]["digest"],
                "default_group_digest": None,
                "session_id": session,
                "revision": 0,
                "session_state": "prepared",
                "goal_defined": False,
                "dry_run": False,
            },
            "observation": started_obs,
        },
    }

    started_done = False
    recorded_digest = ""

    def fake_read(argv, command, _schemas, **_kw):
        nonlocal started_done
        seq = 2 if started_done else 1
        stamp = {
            "uuid": workspace,
            "root": str(tmp_path),
            "latest_workspace_sequence": seq,
        }
        if command == "workspace.show":
            return {
                "workspace": stamp,
                "result": {
                    "initialized": True,
                    "schema_generation": 18,
                    "workspace_kind": "directory",
                    "root_rebind_required": False,
                    "contract_manifest_digest": client.successor_identity.return_value[
                        "contract_manifest_digest"
                    ],
                },
            }
        if command in {"session.observe", "session.status"}:
            if not started_done:
                raise BundleError("SESSION_NOT_FOUND", "none")
            return {"workspace": stamp, "result": started_obs}
        if command == "session.archive_list":
            return {
                "workspace": stamp,
                "result": {
                    "schema": "podway.session-archive-list-result/v2",
                    "count": 0,
                    "truncated": False,
                    "sessions": [],
                },
            }
        if command == "session.start":
            assert "--context-ref" in argv and refs[0] in argv
            started_done = True
            client.observe.side_effect = None
            client.observe.return_value = started_obs
            return envelope
        if command == "outcome.lookup":
            return {
                "idempotency_key": "xref-replay-1",
                "found": True,
                "outcome": {
                    "scope": "session",
                    "request_digest": recorded_digest,
                    "response": envelope,
                },
            }
        raise AssertionError(f"Unexpected read command: {command}")

    client.read.side_effect = fake_read

    current_request = copy.deepcopy(req_base)
    first = execution.scoped_apply(
        tmp_path, ["definitions"], "epic-handler", {}, client, None
    )
    assert first["status"] == "applied"
    recorded_digest = first["request_digest"]

    journal, name = execution.scoped_journal_location(
        tmp_path,
        ["definitions"],
        assignment,
        packet,
        "xref-replay-1",
        workspace_kind="directory",
    )
    pending = execution.scoped_pending_record(tmp_path, journal, name)
    assert "context_refs" not in pending["fingerprint"]["request"]["input"]
    assert "--context-ref" not in pending["native"]["argv"]

    # Replay with omitted and altered context_refs succeeds with the same idempotency_key.
    current_request = copy.deepcopy(req_base)
    current_request["input"].pop("context_refs")
    recovered = execution.scoped_apply(
        tmp_path, ["definitions"], "epic-handler", {}, client, None
    )
    assert recovered["status"] == "recovered"
    assert recovered["request_digest"] == recorded_digest

    current_request = copy.deepcopy(req_base)
    current_request["input"]["context_refs"] = ["aq:gul:initiative:INIT-99"]
    recovered_changed = execution.scoped_apply(
        tmp_path, ["definitions"], "epic-handler", {}, client, None
    )
    assert recovered_changed["status"] == "recovered"
    assert recovered_changed["request_digest"] == recorded_digest


def test_scoped_apply_xrefs_capability_failure_leaves_no_pending_journal(
    monkeypatch, tmp_path
):
    import shutil
    from unittest.mock import Mock

    import adaptive_bundles
    from adaptive_native_runtime import START_RESULT, WRAPPED
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, observation, pair = retained_pair_case(
        tmp_path, "goal", "goal", "epic-handler"
    )
    shutil.rmtree(tmp_path / ".git", ignore_errors=True)
    pair["base_path"] = Path(pair["path"]) / "procedure.yaml"
    assignment = invocation["assignment"]
    assignment["authority"]["preparation"] = {
        "roots": ["definitions"],
        "write_root": "definitions",
    }
    packet = invocation["v3_runtime"]
    workspace = observation["workspace"]
    session = observation["cursor"]["session"]
    refs = ["aq:gul:initiative:INIT-07"]

    monkeypatch.setattr(adaptive_bundles, "git", lambda *_a, **_kw: Mock(returncode=0))
    monkeypatch.setattr(execution, "scoped_original_sources", lambda *_a, **_kw: None)
    monkeypatch.setattr(execution, "scoped_pair", lambda *_a, **_kw: pair)
    monkeypatch.setattr(
        execution, "scoped_check_owner_reservations", lambda *_a, **_kw: None
    )
    monkeypatch.setattr(execution, "scoped_check_journals", lambda *_a, **_kw: None)

    req_doc = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.start",
        "expected": {
            "workspace_uuid": workspace,
            "cursor": None,
            "bundle_id": pair["bundle_id"],
            "operation": None,
        },
        "idempotency_key": "xref-fail-1",
        "input": {"title": "Start", "existing": "absent", "context_refs": refs},
    }
    packet["authorizations"] = [
        {
            "command": "session.start",
            "expected": copy.deepcopy(req_doc["expected"]),
            "input_digest": sha256(execution.canonical_json(req_doc["input"])),
            "source": "user",
            "reference": "auth-xref-fail",
            "consumed": False,
        }
    ]
    monkeypatch.setattr(
        execution,
        "scoped_runtime_preflight",
        lambda *_a, **_kw: (assignment, packet, req_doc),
    )

    podway_exe = tmp_path / "podway"
    podway_exe.write_text("#!/bin/sh\n")
    client = Mock(
        generation=3,
        repository=tmp_path,
        executable=str(podway_exe),
        environment=None,
        workspace_kind="directory",
    )
    client.health.return_value = None
    client.observe.side_effect = BundleError("SESSION_NOT_FOUND", "none")
    digest_m = "sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804"
    client.successor_identity.return_value = {
        "version": "v0.2.20",
        "contract_manifest_digest": digest_m,
    }
    client.supports_context_refs.return_value = False
    started_obs = copy.deepcopy(observation)
    started_obs["workspace_sequence"] = 2
    started_obs["lifecycle"] = "prepared"
    started_obs["lifecycle_guidance"] = {"activity": "prepared", "allowed": []}
    started_obs["cursor"].update(
        session_revision=0, attempt=None, goal_revision=None, selected_group=None
    )
    started_obs["selection"] = None
    envelope = {
        "schema": "podway.output/v4",
        "command": "session.start",
        "request_id": "req-xref-fail",
        "workspace": {
            "uuid": workspace,
            "root": str(tmp_path),
            "latest_workspace_sequence": 2,
        },
        "result": {
            "schema": WRAPPED,
            "workspace_sequence": 2,
            "mutation_result": {
                "schema": START_RESULT,
                "operation": "session.start",
                "procedure_schema": "podway.procedure/v3",
                "procedure_digest": observation["base"]["digest"],
                "default_group_digest": None,
                "session_id": session,
                "revision": 0,
                "session_state": "prepared",
                "goal_defined": False,
                "dry_run": False,
            },
            "observation": started_obs,
        },
    }
    started_done = False

    def fake_read(argv, command, _schemas, **_kw):
        nonlocal started_done
        seq = 2 if started_done else 1
        stamp = {
            "uuid": workspace,
            "root": str(tmp_path),
            "latest_workspace_sequence": seq,
        }
        if command == "workspace.show":
            return {
                "workspace": stamp,
                "result": {
                    "initialized": True,
                    "schema_generation": 18,
                    "workspace_kind": "directory",
                    "root_rebind_required": False,
                    "contract_manifest_digest": digest_m,
                },
            }
        if command in {"session.observe", "session.status"}:
            if not started_done:
                raise BundleError("SESSION_NOT_FOUND", "none")
            return {"workspace": stamp, "result": started_obs}
        if command == "session.archive_list":
            return {
                "workspace": stamp,
                "result": {
                    "schema": "podway.session-archive-list-result/v2",
                    "count": 0,
                    "truncated": False,
                    "sessions": [],
                },
            }
        if command == "session.start":
            started_done = True
            client.observe.side_effect = None
            client.observe.return_value = started_obs
            return envelope
        raise AssertionError(f"Unexpected read command: {command}")

    client.read.side_effect = fake_read

    with pytest.raises(BundleError, match="session.context") as error:
        execution.scoped_apply(
            tmp_path, ["definitions"], "epic-handler", {}, client, None
        )
    assert error.value.code == "unsupported-runtime"
    journal, name = execution.scoped_journal_location(
        tmp_path,
        ["definitions"],
        assignment,
        packet,
        "xref-fail-1",
        workspace_kind="directory",
    )
    assert execution.scoped_pending_record(tmp_path, journal, name) is None

    # Subsequent apply without blocking journal succeeds cleanly.
    req_doc["idempotency_key"] = "xref-ok-2"
    req_doc["input"].pop("context_refs")
    packet["authorizations"][0]["input_digest"] = sha256(
        execution.canonical_json(req_doc["input"])
    )
    applied = execution.scoped_apply(
        tmp_path, ["definitions"], "epic-handler", {}, client, None
    )
    assert applied["status"] == "applied"
