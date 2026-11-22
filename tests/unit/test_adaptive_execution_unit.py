"""Mapped native consumers; fixture reports never attest actual independent agents."""

import copy
import json
import os
import stat
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/aquarium/shared"))
import adaptive_execution as execution
from adaptive_bundles import BundleError, sha256
from adaptive_suitability import qualify_prepared
from test_adaptive_suitability_unit import Oracle, prepared, report_for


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
def admitted(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    value = prepared(tmp_path)
    client = Oracle(tmp_path)
    request = qualify_prepared(tmp_path, value, client=client)
    report = report_for(request["target"])
    retained = qualify_prepared(
        tmp_path, value, client=client, assessment=report, retain=True
    )
    qualification = {"assignment": value, "assessment": report}
    observation = {
        "status": {
            "procedure": retained["binding"]["procedure"],
            "session": {"id": str(uuid.uuid4()), "lifecycle": "running", "revision": 5},
            "current": {
                "node": {"graph_node_id": "deliver"},
                "attempt": {"attempt_id": "a"},
            },
            "goal_revision": 1,
        },
        "guidance": {"node": {"graph_node_id": "deliver"}, "readback": []},
        "active_items": [],
        "mutation_templates": [],
    }
    client.health = lambda: copy.deepcopy(observation)
    return tmp_path, qualification, client, observation, retained


def consume(admitted, **kwargs):
    repository, qualification, client, _, _ = admitted
    return execution.execution_context(
        repository,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=qualification,
        client=client,
        **kwargs,
    )


def test_current_executor_mapping_preserves_original_authority_and_sources(admitted):
    result = consume(admitted)
    assert result["status"] == "dispatch-ready"
    dispatch = result["dispatch"]
    assert dispatch["schema"] == "aquarium.assignment/v3"
    assert dispatch["role"] == "executor"
    assert dispatch["procedure"]["node"] == "deliver"
    assert dispatch["work"] == admitted[1]["assignment"]["work"]
    assert dispatch["authority"] == admitted[1]["assignment"]["authority"]
    assert dispatch["native"]["public_handle"] == "unknown"
    assert dispatch["target"]["active_operation"]["items"][0]["id"] == "documentation"
    assert result["phase_skills"] == []
    assert dispatch["procedure"]["phase_skills"] == result["phase_skills"]


@pytest.mark.parametrize(
    "state,status",
    [
        ("prepared", "prepared-resolved"),
        ("completed", "terminal-resolved"),
        ("cancelled", "terminal-resolved"),
    ],
)
def test_lifecycle_only_never_claims_achievement_or_dispatches(admitted, state, status):
    observation = admitted[3]
    observation["status"]["session"]["lifecycle"] = state
    observation["guidance"] = None
    observation["status"]["current"] = None
    result = consume(admitted)
    assert result["status"] == status
    assert result["dispatch"] is None
    assert "achieved" not in result


def test_running_nonbootstrap_evaluator_uses_actual_mapping_and_report_only_scope(
    admitted,
):
    observation = admitted[3]
    observation["guidance"]["node"]["graph_node_id"] = "assess"
    result = consume(admitted)
    assert result["role"] == "evaluator"
    assert result["dispatch"]["role"] == "evaluator"
    assert result["dispatch"]["authority"]["effects"] == []
    assert {row["node"] for row in result["selected_evidence"]} == {"deliver"}
    assert set(admitted[1]["assignment"]["authority"]["excluded"]).issubset(
        result["dispatch"]["authority"]["excluded"]
    )


@pytest.mark.parametrize(
    "node", ["outcome", "accept", "collect-review", "check-review", "closeout"]
)
def test_native_decisions_review_and_finalization_remain_coordinator_owned(
    admitted, node
):
    admitted[3]["guidance"]["node"]["graph_node_id"] = node
    result = consume(admitted)
    assert result["status"] == "coordinator-owned"
    assert result["dispatch"] is None
    assert result["authority"]["review"]["route"] == "herdr"


@pytest.mark.parametrize("entrypoint", sorted(execution.ACTIVATED))
def test_retired_review_route_stops_before_native_observation(admitted, entrypoint):
    repository, qualification, client, _, _ = admitted
    qualification["assignment"]["authority"]["review"]["route"] = "independent-review"

    def unexpected():
        raise AssertionError("A retired route must stop before native observation")

    client.health = unexpected
    with pytest.raises(BundleError) as error:
        execution.execution_context(
            repository,
            roots=["definitions"],
            entrypoint=entrypoint,
            qualification=qualification,
            client=client,
        )
    assert error.value.code == "route-unavailable"


def test_subagent_runtime_preserves_primary_review_ownership(admitted):
    repository, qualification, client, observation, _ = admitted
    value = qualification["assignment"]
    for owner in (value["authority"], value["target"]["procedure_plan"]):
        owner["review"]["route"] = "subagent-review"
    requested = qualify_prepared(repository, value, client=client)
    qualification["assessment"] = report_for(requested["target"])
    observation["guidance"]["node"]["graph_node_id"] = "collect-review"
    result = consume(admitted)
    assert result["status"] == "coordinator-owned"
    assert result["dispatch"] is None
    assert result["authority"]["review"]["route"] == "subagent-review"


@pytest.mark.parametrize("scenario", ["bookkeeping", "mapped-history"])
def test_custom_review_fields_survive_suitability_admission_and_executor_resume(
    tmp_path, scenario
):
    from adaptive_admission import selected_source
    from adaptive_definitions import canonical_json
    from adaptive_preparation import prepare
    from test_adaptive_qualification_unit import adaptive
    from test_adaptive_suitability_unit import assignment

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    value = assignment(tmp_path, mode="prepare")
    document, binding, context = adaptive()
    for owner in (value["authority"], value["target"]["procedure_plan"]):
        owner["review"]["route"] = "subagent-review"
    context["review"]["route"] = "subagent-review"
    if scenario == "bookkeeping":
        document["node_definitions"]["deliver"]["items"].append(
            {
                "id": "review-route",
                "type": "choice",
                "required": True,
                "prompt": "Classify a historical example in the delivered document",
                "choices": ["example-a", "example-b"],
            }
        )
    else:
        record = document["node_definitions"]["collect-review"]
        contract = context["operation_contracts"].pop(sha256(canonical_json(record)))
        fields = {
            "review-route": "selected-provider",
            "prior-review-route": "review-route",
        }
        for logical, physical in fields.items():
            record["items"].append(
                {
                    "id": physical,
                    "type": "choice",
                    "required": True,
                    "prompt": "Record the " + logical,
                    "choices": [
                        "subagent-review"
                        if logical == "review-route"
                        else "independent-review"
                    ],
                }
            )
        binding["capability_definitions"]["fixture.review-routing/v2"]["fields"].update(
            {logical: {"type": "choice", "required": True} for logical in fields}
        )
        binding["nodes"]["collect-review"]["capabilities"][1]["fields"] = fields
        context["operation_contracts"][sha256(canonical_json(record))] = contract
    draft = value["target"]["procedure_plan"]["drafts"][0]
    draft.update(
        document=document,
        mapping={key: val for key, val in binding.items() if key != "procedure"},
    )
    for row in draft["coverage"]:
        row["obligation"] = "original-goal"
    value["target"]["qualification_context"] = context
    client = Oracle(tmp_path)
    value = prepare(tmp_path, value, client=client, bootstrap=True)["assignment"]
    requested = qualify_prepared(tmp_path, value, client=client)
    report = report_for(requested["target"])
    retained = qualify_prepared(
        tmp_path, value, client=client, assessment=report, retain=True
    )
    assert retained["status"] == "qualified"
    qualification = {"assignment": value, "assessment": report}
    target = value["target"]["prepared_definition"]
    selected = selected_source(
        tmp_path,
        target["source_path"],
        roots=["definitions"],
        entrypoint="task-handler",
        route="subagent-review",
        qualification=qualification,
        binding_path=target["binding_path"],
        client=client,
        runtime_ready=True,
    )
    assert selected["status"] == "ready"
    observation = {
        "status": {
            "procedure": retained["binding"]["procedure"],
            "session": {"id": str(uuid.uuid4()), "lifecycle": "running", "revision": 5},
            "current": {
                "node": {"graph_node_id": "deliver"},
                "attempt": {"attempt_id": "a"},
            },
            "goal_revision": 1,
        },
        "guidance": {"node": {"graph_node_id": "deliver"}, "readback": []},
        "active_items": [],
        "mutation_templates": [],
    }
    client.health = lambda: copy.deepcopy(observation)
    result = consume((tmp_path, qualification, client, observation, retained))
    assert result["status"] == "dispatch-ready"
    assert result["dispatch"]["procedure"]["node"] == "deliver"
    assert result["authority"]["review"]["route"] == "subagent-review"


def test_current_reference_plan_and_review_keep_their_leaf_owners(admitted):
    import yaml
    from adaptive_admission import reference_mapping

    source = (
        ROOT / "plugins/aquarium/assets/podway/procedures/aquarium-task-v2.yaml"
    ).read_bytes()
    document = yaml.safe_load(source)
    binding = reference_mapping(source)
    for definition, expected in (
        ("plan-record", "task-plan"),
        ("review-record", "task-review"),
    ):
        node = next(
            row["id"] for row in document["graph"]["nodes"] if row["use"] == definition
        )
        assert execution.phase_skills(
            document, binding, admitted[1]["assignment"], node
        ) == [expected]


@pytest.mark.parametrize("lifecycle", ["running", "completed"])
def test_verified_commit_survives_finalization_recovery_without_new_dispatch(
    admitted, lifecycle
):
    qualification, observation = admitted[1], admitted[3]
    qualification["pending_operations"] = [
        {"kind": "verified-commit", "commit": "a" * 40, "remaining": "finalization"}
    ]
    observation["status"]["session"]["lifecycle"] = lifecycle
    observation["guidance"]["node"]["graph_node_id"] = "closeout"
    expected = copy.deepcopy(qualification["pending_operations"])
    recovered = consume(admitted)
    assert recovered["dispatch"] is None
    assert recovered["pending_operations"] == expected
    assert recovered["procedure"]["session"] == observation["status"]["session"]
    recovered["pending_operations"][0]["commit"] = "b" * 40
    assert qualification["pending_operations"] == expected
    assert consume(admitted)["pending_operations"] == expected


@pytest.mark.parametrize(
    "change,code",
    [
        ("session", "session-conflict"),
        ("node", "missing-topology"),
        ("missing", "missing-session"),
        ("binding", "corrupt"),
    ],
)
def test_recovery_stops_without_guessed_work_or_replacement(admitted, change, code):
    if change == "session":
        kwargs = {"session": str(uuid.uuid4())}
    else:
        kwargs = {}
    if change == "node":
        admitted[3]["guidance"]["node"]["graph_node_id"] = "missing-node"
    if change == "missing":
        admitted[2].health = lambda: None
    if change == "binding":
        (Path(admitted[4]["retention"]["path"]) / "binding.json").unlink()
    with pytest.raises(BundleError) as error:
        consume(admitted, **kwargs)
    assert error.value.code == code


def test_unchanged_running_basis_retrieves_same_current_assessment_without_new_assignment(
    admitted,
):
    result = consume(admitted)
    assert result["qualification"]["status"] == "qualified"
    admitted[1].pop("assessment")
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == "reassessment-required"
    assert "assignment" not in error.value.details


@pytest.mark.parametrize("entrypoint", ["war-room"])
def test_activated_family_rejects_another_familys_adopted_bundle(admitted, entrypoint):
    with pytest.raises(BundleError) as error:
        execution.execution_context(
            admitted[0],
            roots=["definitions"],
            entrypoint=entrypoint,
            qualification=admitted[1],
            client=admitted[2],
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
    admitted, monkeypatch, resume
):
    import adaptive_admission
    from test_adaptive_bundles_unit import inspector

    repository, qualification, client, observation, retained = admitted
    tool = {
        "executable": "synthetic-oracle",
        "runtime_readiness": {
            "state": "ready",
            "session_procedure": observation["status"]["procedure"] if resume else None,
            "session_lifecycle": "running" if resume else None,
        },
        "managed_procedures": [],
        "readiness_status": "degraded",
    }
    monkeypatch.setattr(inspector, "inspect_podway", lambda *args, **kwargs: tool)
    monkeypatch.setattr(
        adaptive_admission, "NativeClient", lambda *args, **kwargs: client
    )
    path = Path(retained["retention"]["path"])
    result = inspector.inspect_selected_podway(
        repository,
        30,
        source=path / "procedure.yaml",
        binding_path=path / "binding.json",
        roots=["definitions"],
        entrypoint="task-handler",
        route="herdr",
        qualification=qualification,
        resume=resume,
    )
    assert result["selected_procedure"]["status"] == "ready"
    assert (
        result["selected_procedure"]["binding"]["procedure"]
        == retained["binding"]["procedure"]
    )
    assert result["selected_procedure"]["retention_status"] == "resolved"
    result = inspector.inspect_selected_podway(
        repository,
        30,
        source=path / "procedure.yaml",
        binding_path=path / "binding.json",
        roots=["definitions"],
        entrypoint="task-handler",
        route="waived",
        qualification=qualification,
        resume=resume,
    )
    assert result["selected_procedure"]["status"] == "route-unavailable"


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


def test_selected_inspector_lazy_qualification_works_in_a_fresh_interpreter(admitted):
    import json

    repository, qualification, _, _, retained = admitted
    path = repository / "ordinary-context.json"
    path.write_text(json.dumps(qualification))
    program = r"""
import importlib.util,json,sys
from pathlib import Path
shared,inspector_path,repository,context_path,source,binding=sys.argv[1:]
sys.path.insert(0,shared)
import adaptive_admission
from adaptive_bundles import read_regular,sha256
from adaptive_definitions import canonical_json
import yaml
class Oracle:
 def preview(self,path):
  doc=yaml.safe_load(Path(path).read_bytes())
  return {"procedure_id":doc["id"],"procedure_version":doc["version"],"procedure_digest":sha256(canonical_json(doc))}
 def identity(self,path):
  value=self.preview(path)
  return tuple(value[key] for key in ("procedure_id","procedure_version","procedure_digest"))
client=Oracle()
adaptive_admission.NativeClient=lambda *args,**kwargs:client
sys.path.remove(shared)
original_path=sys.path.copy()
spec=importlib.util.spec_from_file_location("standalone_inspector",inspector_path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.inspect_podway=lambda *args,**kwargs:{"executable":"synthetic","runtime_readiness":{"state":"ready","session_procedure":None,"session_lifecycle":None},"managed_procedures":[],"readiness_status":"degraded"}
value=module.inspect_selected_podway(Path(repository),30,source=source,binding_path=binding,roots=["definitions"],entrypoint="task-handler",route="herdr",qualification=json.loads(Path(context_path).read_text()))
assert sys.path == original_path
print(json.dumps(value))
"""
    bundle = Path(retained["retention"]["path"])
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            program,
            str(ROOT / "plugins/aquarium/shared"),
            str(ROOT / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"),
            str(repository),
            str(path),
            str(bundle / "procedure.yaml"),
            str(bundle / "binding.json"),
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["selected_procedure"]["status"] == "ready"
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
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    value = prepared(tmp_path, performance=True)
    client = Oracle(tmp_path)
    request = qualify_prepared(tmp_path, value, client=client)
    assessment = report_for(request["target"])
    retained = qualify_prepared(
        tmp_path, value, client=client, assessment=assessment, retain=True
    )
    observation = {
        "status": {
            "procedure": retained["binding"]["procedure"],
            "session": {"id": str(uuid.uuid4()), "lifecycle": "running"},
            "current": {"attempt": {"attempt_id": "native-measure"}},
        },
        "guidance": {"node": {"graph_node_id": "measure"}},
        "active_items": [],
        "mutation_templates": [],
    }
    client.health = lambda: copy.deepcopy(observation)
    q = {"assignment": value, "assessment": assessment}
    result = execution.execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=q,
        client=client,
    )
    assert (
        result["role"] == "executor"
        and result["dispatch"]["target"]["active_operation"]["items"][0]["type"]
        == "integer"
    )
    observation["guidance"]["node"]["graph_node_id"] = "classify"
    decision = execution.execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=q,
        client=client,
    )
    assert decision["status"] == "coordinator-owned" and decision["dispatch"] is None
    assert {row["node"] for row in decision["selected_evidence"]} == {"measure"}


def test_new_selected_forwarding_rejects_malformed_raw_review_before_native_discovery(
    tmp_path, monkeypatch
):
    from test_adaptive_bundles_unit import inspector
    from test_adaptive_suitability_unit import assignment

    value = assignment(tmp_path)
    value["authority"]["review"] = []

    def unexpected(*args, **kwargs):
        raise AssertionError(
            "Invalid ordinary context must not invoke native discovery"
        )

    monkeypatch.setattr(inspector, "inspect_podway", unexpected)
    result = inspector.inspect_selected_podway(
        tmp_path,
        30,
        source="unused",
        roots=["definitions"],
        entrypoint="task-handler",
        route="herdr",
        qualification={"assignment": value},
    )
    assert result["selected_procedure"]["status"] == "invalid-input"
    assert result["tools"] == {}


@pytest.mark.parametrize("kind", ["known", "new", "established-reuse"])
def test_runtime_source_metadata_preserves_original_suitability(tmp_path, kind):
    import json

    from adaptive_admission import resume_selected
    from adaptive_preparation import prepare
    from test_adaptive_preparation_unit import known_candidate
    from test_adaptive_suitability_unit import assignment, existing_adaptive

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    client = Oracle(tmp_path)
    if kind == "new":
        value = prepared(tmp_path)
    elif kind == "known":
        value = assignment(tmp_path, mode="prepare")
        known_candidate(tmp_path, value)
        value["target"]["procedure_plan"]["drafts"] = []
        value = prepare(tmp_path, value, client=client, bootstrap=True)["assignment"]
    else:
        value, _, _ = existing_adaptive(tmp_path)
        value = prepare(tmp_path, value, client=client, bootstrap=True)["assignment"]
    request = qualify_prepared(tmp_path, value, client=client)
    assessment = report_for(request["target"]) if kind == "new" else None
    retained = qualify_prepared(
        tmp_path, value, client=client, assessment=assessment, retain=True
    )
    qualification = {"assignment": value, "assessment": assessment}
    original = copy.deepcopy(qualification)
    source = tmp_path / "requirements.json"
    data = json.loads(source.read_text())
    data["lifecycle"] = "In Review"
    source.write_text(json.dumps(data))
    resumed = resume_selected(
        tmp_path,
        ["definitions"],
        retained["binding"]["procedure"],
        client=client,
        qualification=qualification,
    )
    assert resumed["qualification"]["status"] in {"qualified", "qualified-known"}
    assert "assignment" not in resumed["qualification"]
    assert qualification == original
    with pytest.raises(BundleError) as error:
        qualify_prepared(tmp_path, value, client=client, assessment=assessment)
    assert error.value.code == "source-drift"
    data["criteria"][0]["text"] = "A materially different original requirement."
    source.write_text(json.dumps(data))
    with pytest.raises(BundleError) as error:
        resume_selected(
            tmp_path,
            ["definitions"],
            retained["binding"]["procedure"],
            client=client,
            qualification=qualification,
        )
    assert error.value.code == "reassessment-required"


def test_current_consumer_recovers_after_nonaffecting_requirement_edit(admitted):
    import json

    source = admitted[0] / "requirements.json"
    data = json.loads(source.read_text())
    data["lifecycle"] = "In Review"
    source.write_text(json.dumps(data))
    original = copy.deepcopy(admitted[1])
    assert consume(admitted)["status"] == "dispatch-ready"
    assert admitted[1] == original


@pytest.mark.parametrize(
    "change", ["part", "source", "adopted", "authority", "plan", "review"]
)
def test_runtime_currency_does_not_mask_relevant_changes(admitted, change):
    import json

    repository, qualification = admitted[:2]
    value = qualification["assignment"]
    source = repository / "requirements.json"
    if change == "part":
        data = json.loads(source.read_text())
        data["criteria"][0]["parts"][0]["text"] = "Different compound obligation."
        source.write_text(json.dumps(data))
    elif change == "source":
        (repository / "different.json").write_bytes(source.read_bytes())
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
        consume(admitted)
    assert error.value.code == "reassessment-required"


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
    admitted, lifecycle, kind
):
    if kind == "known":
        from adaptive_preparation import prepare
        from test_adaptive_preparation_unit import known_candidate
        from test_adaptive_suitability_unit import assignment

        repository, _, client, observation, _ = admitted
        value = assignment(repository, mode="prepare")
        known_candidate(repository, value)
        value["target"]["procedure_plan"]["drafts"] = []
        value = prepare(repository, value, client=client, bootstrap=True)["assignment"]
        retained = qualify_prepared(repository, value, client=client, retain=True)
        qualification = {"assignment": value, "assessment": None}
        observation["status"]["procedure"] = retained["binding"]["procedure"]
        admitted = (repository, qualification, client, observation, retained)
    original = copy.deepcopy(admitted[1]["assignment"])
    recovery = retired_source_context(admitted)
    admitted[3]["status"]["session"]["lifecycle"] = lifecycle
    recovery["checkpoint"]["native"]["session"]["lifecycle"] = lifecycle
    if lifecycle == "completed":
        admitted[3]["guidance"] = None
    result = consume(admitted)
    assert result["status"] == "finalization-resolved"
    assert result["dispatch"] is None
    assert result["procedure"]["session"] == admitted[3]["status"]["session"]
    assert admitted[1]["assignment"] == original
    if kind == "adaptive":
        assert (
            result["qualification"]["target"]["basis"]["criteria"]
            == original["target"]["prepared_definition"]["coverage_plan"]["criteria"]
        )
    else:
        assert result["qualification"]["status"] == "qualified-known"
        assert result["qualification"]["bootstrap"] is None
    assert "achieved" not in result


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
def test_source_retirement_rejects_missing_or_changed_current_proof(
    admitted, change, code
):
    recovery = retired_source_context(admitted)
    if change == "unapproved":
        recovery["approval"]["decision"] = "rejected"
    elif change == "postimage":
        (admitted[0] / "closeout.md").write_text("Changed after assessment")
    elif change == "capture":
        (admitted[0] / "original-requirements-capture.json").write_text(
            "Other criteria"
        )
    elif change == "report":
        (admitted[0] / "affected-evaluator.json").write_text("{}")
    elif change == "native-report":
        recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = (
            "sha256:" + "0" * 64
        )
    elif change == "attempt":
        admitted[3]["status"]["current_trace_history"]["entries"][0][
            "attempt_number"
        ] += 1
    elif change == "session":
        recovery["checkpoint"]["native"]["session"]["id"] = "different-session"
    elif change == "procedure":
        recovery["checkpoint"]["native"]["procedure"]["digest"] = "sha256:" + "0" * 64
    elif change == "prepared":
        admitted[3]["status"]["session"]["lifecycle"] = "prepared"
    else:
        recovery["sources"][0]["path"] = "unapproved.json"
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == code


def test_source_retirement_does_not_relax_prestart_or_unapproved_missing_sources(
    admitted,
):
    recovery = retired_source_context(admitted)
    with pytest.raises(BundleError) as error:
        qualify_prepared(
            admitted[0],
            admitted[1]["assignment"],
            client=admitted[2],
            assessment=admitted[1]["assessment"],
        )
    assert error.value.code == "missing"
    del admitted[1]["finalization_recovery"]
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == "missing"
    assert recovery["proposal"]["targets"]["requirements.json"]["after"] is None


def test_source_retirement_reads_exact_immutable_original_git_bytes(admitted):
    recovery = retired_source_context(admitted)
    repository = admitted[0]
    source = repository / "requirements.json"
    source.write_bytes((repository / "original-requirements-capture.json").read_bytes())
    subprocess.run(["git", "-C", str(repository), "add", "--", source.name], check=True)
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
            "Original requirement fixture",
        ],
        check=True,
    )
    commit = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    source.unlink()
    recovery["sources"] = [{"path": source.name, "commit": commit}]
    assert consume(admitted)["status"] == "finalization-resolved"
    recovery["sources"][0]["commit"] = "HEAD"
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == "invalid-input"


def test_source_retirement_capture_symlink_is_rejected(admitted):
    recovery = retired_source_context(admitted)
    link = admitted[0] / "capture-link.json"
    link.symlink_to("original-requirements-capture.json")
    recovery["sources"][0]["capture"] = link.name
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == "unsafe"


def test_source_retirement_rechecks_approved_targets_after_qualification(
    admitted, monkeypatch
):
    retired_source_context(admitted)
    original = execution.resume_selected

    def changed(*args, **kwargs):
        resolved = original(*args, **kwargs)
        (admitted[0] / "closeout.md").write_text("Changed during qualification")
        return resolved

    monkeypatch.setattr(execution, "resume_selected", changed)
    with pytest.raises(BundleError) as error:
        consume(admitted)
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
def test_retirement_uses_same_work_session_and_native_validity(admitted, change, code):
    import json

    recovery = retired_source_context(admitted)
    report_path = admitted[0] / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    if change == "report-session":
        report["procedure"]["session"]["id"] = "another-session-same-node-and-count"
    elif change == "report-work":
        report["work"]["repository"] = str(admitted[0] / "another-work")
    elif change == "checkpoint-work":
        recovery["checkpoint"]["work"]["repository"] = str(admitted[0] / "another-work")
    elif change == "workspace":
        recovery["selected_evidence"]["workspace"]["root"] = str(
            admitted[0] / "another-work"
        )
    elif change.endswith("invalidated"):
        index = int(change == "consumer-invalidated")
        admitted[3]["status"]["current_trace_history"]["entries"][index]["validity"] = (
            "stale"
        )
        assert admitted[3]["status"]["counters"][0]["attempt_count"] == 2
    else:
        report["procedure"]["source"]["sha256"] = "sha256:" + "0" * 64
    report_path.write_text(json.dumps(report))
    digest = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == code


def test_retirement_scoped_checkpoint_preserves_unverified_global_rows(admitted):
    import json

    recovery = retired_source_context(admitted)
    report_path = admitted[0] / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    report["checkpoint_result"] = "pass"
    report["verdict"] = "evidence-needed"
    report["criteria"].append({"id": "future", "state": "unverified"})
    report_path.write_text(json.dumps(report))
    digest = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest
    admitted[3]["status"]["current_trace_history"]["entries"][1]["lifecycle"] = (
        "running"
    )
    result = consume(admitted)
    assert result["status"] == "finalization-resolved"
    assert result["dispatch"] is None
    assert "achieved" not in result


@pytest.mark.parametrize("drift", [None, "session", "goal", "procedure"])
def test_retirement_reads_native_verbose_status_after_observe(
    admitted, monkeypatch, drift
):
    import json
    from types import SimpleNamespace

    import adaptive_admission

    retired_source_context(admitted)
    repository, qualification, oracle, observation, retained = admitted
    client = adaptive_admission.NativeClient(repository, "fixture-podway")
    client.health = oracle.health
    client.preview = oracle.preview
    client.identity = oracle.identity
    native_status = copy.deepcopy(observation["status"])
    native_status["schema"] = "podway.status-result/v5"
    if drift == "session":
        native_status["session"]["revision"] += 1
    elif drift == "goal":
        native_status["goal_revision"] += 1
    elif drift == "procedure":
        native_status["procedure"]["version"] = "different"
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
                    "result": native_status,
                }
            ).encode(),
        )

    monkeypatch.setattr(adaptive_admission.subprocess, "run", native)
    assert "current_trace_history" not in client.health()["status"]
    current = (repository, qualification, client, observation, retained)
    if drift is None:
        assert consume(current)["status"] == "finalization-resolved"
    else:
        with pytest.raises(BundleError) as error:
            consume(current)
        assert error.value.code == "reassessment-required"
    assert calls
    for argv, kwargs in calls:
        assert argv == [
            "fixture-podway",
            "--contract-generation",
            "2",
            "--worktree",
            str(repository),
            "--json",
            "status",
            "--verbose",
        ]
        assert kwargs["cwd"] == repository


def test_retirement_accepts_ordinary_report_without_optional_procedure_metadata(
    admitted,
):
    import json

    recovery = retired_source_context(admitted)
    report_path = admitted[0] / recovery["assessment"]["path"]
    report = json.loads(report_path.read_text())
    report["procedure"] = None
    report["work"].pop("repository")
    report_path.write_text(json.dumps(report))
    digest = sha256(report_path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest
    assert consume(admitted)["status"] == "finalization-resolved"
    recovery["selected_evidence"]["result"]["source"]["attempt_id"] = (
        "another-session-attempt-with-same-node-and-count"
    )
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == "not-established"


@pytest.mark.parametrize(
    "change", [None, "uncovered", "wrong-before", "current-postimage"]
)
def test_finalization_recovers_approved_changed_and_deleted_sources_together(
    admitted, change
):
    import json

    from adaptive_preparation import requirements

    repository, qualification, client = admitted[:3]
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
    target = qualify_prepared(repository, value, client=client)["target"]
    qualification["assessment"] = report_for(target)
    original_criteria = copy.deepcopy(target["basis"]["criteria"])
    recovery = retired_source_context(admitted)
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
        result = consume(admitted)
        assert (
            result["qualification"]["target"]["basis"]["criteria"] == original_criteria
        )
        assert result["dispatch"] is None
        assert not (repository / "requirements.json").exists()
    else:
        expected = {
            "uncovered": "reassessment-required",
            "wrong-before": "not-established",
            "current-postimage": "reapproval-required",
        }
        with pytest.raises(BundleError) as error:
            consume(admitted)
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
def test_finalization_report_covers_actual_approved_target_images(admitted, change):
    import json

    recovery = retired_source_context(admitted)
    repository = admitted[0]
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
        result = consume(admitted)
        assert result["status"] == "finalization-resolved"
        assert result["dispatch"] is None
    else:
        with pytest.raises(BundleError) as error:
            consume(admitted)
        assert error.value.code == "not-established"


@pytest.mark.parametrize("lifecycle", ["running", "completed"])
def test_public_context_forwards_finalization_recovery_through_native_transport(
    admitted, monkeypatch, capsys, lifecycle
):
    import json
    from types import SimpleNamespace

    import adaptive_admission
    import manage_adaptive_procedure

    recovery = retired_source_context(admitted)
    repository, qualification, oracle, observation, _ = admitted
    observation["status"]["session"]["lifecycle"] = lifecycle
    recovery["checkpoint"]["native"]["session"]["lifecycle"] = lifecycle
    if lifecycle == "completed":
        observation["guidance"] = None
    qualification["pending_operations"] = [
        {"kind": "verified-commit", "commit": "a" * 40, "remaining": "finalization"}
    ]
    original = copy.deepcopy(qualification)
    context_path = repository / "finalization-context.json"
    context_path.write_text(json.dumps(qualification))
    original_bytes = context_path.read_bytes()
    config = repository / ".podway/config.yaml"
    config.parent.mkdir(exist_ok=True)
    config.write_text("{}\n")
    monkeypatch.setattr(adaptive_admission.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(adaptive_admission.platform, "machine", lambda: "arm64")
    original_run = adaptive_admission.subprocess.run
    calls = []

    def native(argv, **kwargs):
        if argv[0] != "fixture-podway":
            return original_run(argv, **kwargs)
        calls.append((argv, kwargs))
        arguments = argv[argv.index("--json") + 1 :]
        if arguments == ["version", "--identity"]:
            command = "version"
            result = {
                "schema": "podway.version-result/v2",
                "product": "podway",
                "version": "v0.2.17",
                "target": "aarch64-apple-darwin",
                "build_identity": "sha256:" + "1" * 64,
                "source_commit": None,
                "contract_manifest_schema": "podway.contract-manifest/v2",
                "contract_manifest_digest": "sha256:" + "2" * 64,
            }
        elif arguments == ["doctor"]:
            command = "workspace.doctor"
            result = {"schema": "podway.doctor-result/v1", "healthy": True}
        elif arguments == ["observe"]:
            command = "session.observe"
            result = copy.deepcopy(observation)
            result["schema"] = "podway.observation-result/v6"
            result["status"].pop("current_trace_history")
        elif arguments == ["status", "--verbose"]:
            command = "session.status"
            result = copy.deepcopy(observation["status"])
            result["schema"] = "podway.status-result/v5"
        elif arguments[:2] == ["procedure", "check"]:
            command = "procedure.check"
            result = {
                "schema": "podway.procedure-diagnostics-result/v1",
                "valid": True,
            }
        elif arguments[:2] == ["procedure", "preview"]:
            command = "procedure.preview"
            result = {
                **oracle.preview(repository / arguments[-1]),
                "schema": "podway.procedure-preview-result/v2",
                "admissible": True,
            }
        else:
            raise AssertionError(arguments)
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {"schema": "podway.output/v4", "command": command, "result": result}
            ).encode(),
            stderr=b"",
        )

    monkeypatch.setattr(adaptive_admission.subprocess, "run", native)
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
            "task-handler",
            "--review-route",
            qualification["assignment"]["authority"]["review"]["route"],
            "--session",
            observation["status"]["session"]["id"],
            "--qualification",
            str(context_path),
            "--podway",
            "fixture-podway",
        ],
    )
    assert manage_adaptive_procedure.main() == 0
    output = capsys.readouterr()
    result = json.loads(output.out)
    assert not output.err
    assert result["status"] == "finalization-resolved"
    assert result["dispatch"] is None
    assert result["pending_operations"] == original["pending_operations"]
    assert result["authority"] == original["assignment"]["authority"]
    assert result["work"] == original["assignment"]["work"]
    assert result["procedure"]["session"] == observation["status"]["session"]
    assert (
        result["qualification"]["target"]["basis"]["criteria"]
        == original["assignment"]["target"]["prepared_definition"]["coverage_plan"][
            "criteria"
        ]
    )
    assert context_path.read_bytes() == original_bytes
    assert qualification == original
    assert "achieved" not in result
    assert any(argv[-2:] == ["status", "--verbose"] for argv, _ in calls)
    assert all(kwargs["cwd"] == repository for _, kwargs in calls)


@pytest.mark.parametrize(
    "representation", ["canonical", "dispatch", "historical-capture"]
)
def test_finalization_checkpoint_uses_ordinary_procedure_context(
    admitted, representation
):
    dispatched = consume(admitted)["dispatch"] if representation == "dispatch" else None
    recovery = retired_source_context(admitted)
    checkpoint = recovery["checkpoint"]
    if representation == "dispatch":
        checkpoint["procedure"] = copy.deepcopy(dispatched["procedure"])
        checkpoint["native"] = copy.deepcopy(dispatched["native"])
    elif representation == "canonical":
        checkpoint["procedure"] = checkpoint.pop("native")
        checkpoint["native"] = {
            "harness": "Codex",
            "public_handle": "synthetic-primary",
            "lifecycle": "completed",
        }
    original = copy.deepcopy(checkpoint)
    result = consume(admitted)
    assert result["status"] == "finalization-resolved"
    assert result["dispatch"] is None
    assert result["procedure"]["session"] == admitted[3]["status"]["session"]
    assert checkpoint == original


@pytest.mark.parametrize(
    "change", ["session", "tuple", "malformed", "wrapped-session", "wrapped-tuple"]
)
def test_finalization_never_falls_back_around_declared_checkpoint_procedure(
    admitted, change
):
    wrapped = change.startswith("wrapped-")
    dispatched = consume(admitted)["dispatch"] if wrapped else None
    recovery = retired_source_context(admitted)
    checkpoint = recovery["checkpoint"]
    # The original historical context remains valid; an explicit canonical
    # contradiction must still reject rather than selecting that fallback.
    checkpoint["procedure"] = copy.deepcopy(
        dispatched["procedure"] if wrapped else checkpoint["native"]
    )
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
        consume(admitted)
    assert error.value.code == (
        "invalid-input" if change == "malformed" else "reassessment-required"
    )


def renew_finalization_report(admitted, recovery, report):
    import json

    path = admitted[0] / recovery["assessment"]["path"]
    path.write_text(json.dumps(report))
    digest = sha256(path.read_bytes())
    recovery["assessment"]["sha256"] = digest
    recovery["selected_evidence"]["result"]["page"]["data"]["sha256_digest"] = digest


@pytest.mark.parametrize("files", [None, {}])
def test_finalization_deletion_only_uses_original_before_coverage(admitted, files):
    import json

    recovery = retired_source_context(admitted)
    del recovery["proposal"]["targets"]["closeout.md"]
    recovery["approval"]["proposal"] = copy.deepcopy(recovery["proposal"])
    report = json.loads((admitted[0] / recovery["assessment"]["path"]).read_text())
    if files is None:
        report["target"].pop("files")
    else:
        report["target"]["files"] = files
    # Both ordinary SHA renderings preserve the exact original identity.
    report["target"]["deleted_before"]["requirements.json"] = report["target"][
        "deleted_before"
    ]["requirements.json"].removeprefix("sha256:")
    renew_finalization_report(admitted, recovery, report)
    result = consume(admitted)
    assert result["status"] == "finalization-resolved"
    assert result["dispatch"] is None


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
def test_finalization_obeys_due_checkpoint_and_null_verdict_fallback(
    admitted, checkpoint_result, verdict, accepted
):
    import json

    recovery = retired_source_context(admitted)
    report = json.loads((admitted[0] / recovery["assessment"]["path"]).read_text())
    report["checkpoint_result"] = checkpoint_result
    report["verdict"] = verdict
    report["criteria"].append({"id": "future", "state": "unverified"})
    report["gaps"] = [
        {"scope": "future", "reason": "Original product work remains unverified"}
    ]
    renew_finalization_report(admitted, recovery, report)
    if accepted:
        result = consume(admitted)
        assert result["status"] == "finalization-resolved"
        assert result["dispatch"] is None
        assert "achieved" not in result
    else:
        with pytest.raises(BundleError) as error:
            consume(admitted)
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
def test_finalization_requires_current_role_work_goal_and_verbose_history(
    admitted, change, expected
):
    import json

    repository, qualification, client, observation, retained = admitted
    qualification["assignment"]["work"].update(epic="EPIC-001", task="TASK-001")
    target = qualify_prepared(repository, qualification["assignment"], client=client)[
        "target"
    ]
    qualification["assessment"] = report_for(target)
    recovery = retired_source_context(admitted)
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
    renew_finalization_report(admitted, recovery, report)
    if change == "missing-history":
        # The ordinary observation never advertises verbose history. Its absence
        # must be tested in the actual verbose response, not fail in the fixture.
        client.health = lambda: copy.deepcopy(observation)
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == expected


def test_finalization_rejects_native_drift_only_after_qualification(admitted):
    retired_source_context(admitted)
    client = admitted[2]
    original_read = client.read
    revisions = []

    def read(argv, command, schemas):
        result = original_read(argv, command, schemas)
        if command == "session.status":
            if revisions:
                result["session"]["revision"] += 1
            revisions.append(result["session"]["revision"])
        return result

    client.read = read
    with pytest.raises(BundleError) as error:
        consume(admitted)
    assert error.value.code == "reassessment-required"
    assert revisions == [
        admitted[3]["status"]["session"]["revision"],
        admitted[3]["status"]["session"]["revision"] + 1,
    ]


@pytest.mark.parametrize(
    "case", ["missing-commit", "missing-blob", "tree", "git-runtime", "valid"]
)
def test_finalization_git_original_absence_is_not_established(admitted, case):
    recovery = retired_source_context(admitted)
    repository = admitted[0]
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
        assert consume(admitted)["status"] == "finalization-resolved"
    else:
        with pytest.raises(BundleError) as error:
            consume(admitted)
        assert error.value.code == (
            "git-error" if case == "git-runtime" else "not-established"
        )


@pytest.mark.parametrize("source", ["user", "epic-delegation", None, "unknown"])
def test_finalization_preserves_source_edit_approval_provenance(admitted, source):
    recovery = retired_source_context(admitted)
    if source is None:
        recovery["approval"].pop("source")
    else:
        recovery["approval"]["source"] = source
    original = copy.deepcopy(admitted[1])
    if source in {"user", "epic-delegation"}:
        result = consume(admitted)
        assert result["status"] == "finalization-resolved"
        assert result["dispatch"] is None
        assert result["authority"] == original["assignment"]["authority"]
        assert admitted[1] == original
        assert "achieved" not in result
        assert "acceptance" not in result
    else:
        with pytest.raises(BundleError) as error:
            consume(admitted)
        assert error.value.code == "approval-required"


@pytest.mark.parametrize("action", ["resume", "inspect", "retain"])
@pytest.mark.parametrize("change", ["modified", "deleted"])
def test_public_resume_separates_managed_origin_currency_from_new_adoption(
    tmp_path, monkeypatch, capsys, action, change
):
    import json

    import adaptive_admission
    import manage_adaptive_procedure
    from test_adaptive_bundles_unit import inspector
    from test_adaptive_preparation_unit import managed_custom

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    managed = managed_custom(tmp_path)
    value = prepared(
        tmp_path,
        customization_disposition="Preserve the declared original API guarantee in the work.",
    )
    client = Oracle(tmp_path)
    request = qualify_prepared(tmp_path, value, client=client)
    report = report_for(request["target"])
    retained = qualify_prepared(
        tmp_path, value, client=client, assessment=report, retain=True
    )
    qualification = {"assignment": value, "assessment": report}
    observation = {
        "status": {
            "procedure": retained["binding"]["procedure"],
            "session": {"id": str(uuid.uuid4()), "lifecycle": "running", "revision": 5},
            "current": None,
        },
        "guidance": None,
        "active_items": [],
        "mutation_templates": [],
    }
    client.health = lambda: copy.deepcopy(observation)
    if change == "modified":
        managed.write_bytes(
            managed.read_bytes() + b"\n# New managed source obligation\n"
        )
    else:
        managed.unlink()
    tool = {
        "executable": "synthetic-oracle",
        "runtime_readiness": {
            "state": "ready",
            "session_procedure": observation["status"]["procedure"],
            "session_lifecycle": "running",
        },
        "managed_procedures": [
            {
                "path": ".podway/procedures/aquarium-task-v2.yaml",
                "update_explanation": "local_customization"
                if change == "modified"
                else "missing",
            }
        ],
    }
    monkeypatch.setattr(inspector, "inspect_podway", lambda *args, **kwargs: tool)
    monkeypatch.setattr(
        adaptive_admission, "NativeClient", lambda *args, **kwargs: client
    )
    path = Path(retained["retention"]["path"])
    result = inspector.inspect_selected_podway(
        tmp_path,
        30,
        source=path / "procedure.yaml",
        binding_path=path / "binding.json",
        roots=["definitions"],
        entrypoint="task-handler",
        route="herdr",
        qualification=qualification,
        resume=action == "resume",
    )
    expected = "ready" if action == "resume" else "reassessment-required"
    assert result["selected_procedure"]["status"] == expected
    qualification_path = tmp_path / "resume-context.json"
    qualification_path.write_text(json.dumps(qualification))
    original_context = qualification_path.read_bytes()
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
        str(qualification_path),
        "--podway",
        "synthetic-oracle",
    ]
    if action != "resume":
        argv += [
            "--source",
            str(path / "procedure.yaml"),
            "--binding",
            str(path / "binding.json"),
        ]
    if action == "retain":
        argv += ["--write-root", "definitions"]
    # Share the fixture runtime producer with the launcher's dynamically loaded
    # inspector; execute the actual inspector, admission and resume consumers.
    from types import SimpleNamespace

    spec_from_file = manage_adaptive_procedure.importlib.util.spec_from_file_location
    module_from_spec = manage_adaptive_procedure.importlib.util.module_from_spec

    def inspector_spec(name, path):
        if Path(path).resolve() == Path(inspector.__file__).resolve():
            return SimpleNamespace(
                fixture_inspector=True,
                loader=SimpleNamespace(exec_module=lambda value: None),
            )
        return spec_from_file(name, path)

    monkeypatch.setattr(
        manage_adaptive_procedure.importlib.util,
        "spec_from_file_location",
        inspector_spec,
    )
    monkeypatch.setattr(
        manage_adaptive_procedure.importlib.util,
        "module_from_spec",
        lambda spec: (
            inspector
            if getattr(spec, "fixture_inspector", False)
            else module_from_spec(spec)
        ),
    )
    monkeypatch.setattr(sys, "argv", argv)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    exit_code = manage_adaptive_procedure.main()
    output = capsys.readouterr()
    public = json.loads(output.out)
    assert not output.err
    assert exit_code == (0 if action == "resume" else 2)
    assert public["status"] == expected
    if action == "resume":
        assert public["binding"] == retained["binding"]
        assert public["retention"]["qualification"]["status"] == "qualified"
        assert public["session"]["procedure"] == {
            key: observation["status"]["procedure"][key]
            for key in ("id", "version", "digest")
        }
    assert qualification_path.read_bytes() == original_context
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def applied_source_case(
    repository,
    family="task",
    kind="known",
    originals="capture",
    other_source=None,
    scoped=False,
):
    """Exact original inputs and synthetic active native attempts; no real actors."""
    from unittest.mock import Mock

    from adaptive_admission import reference_mapping
    from adaptive_composition import expand
    from adaptive_definitions import ASSETS
    from adaptive_preparation import prepare, requirements
    from test_adaptive_qualification_unit import adaptive
    from test_adaptive_suitability_unit import assignment

    subprocess.run(["git", "init", "-q", str(repository)], check=True)
    value = assignment(repository, mode="prepare")
    value["work"].update(
        repository=str(repository),
        epic="EPIC-900",
        task="TASK-901" if family == "task" else None,
    )
    for name, text in (
        (
            "roadmap.md",
            "# Original roadmap\nPreserve the full declared delivery obligations.\n",
        ),
        (
            "dossier.md",
            "# Original dossier\nKeep every original requirement and independent assessment.\n",
        ),
    ):
        if name == "dossier.md" and other_source:
            if other_source == "markdown":
                text = (
                    "# Original dossier\n\n## Selected\n"
                    "Keep every original requirement and independent assessment.\n"
                    "\n## Notes\nOriginal note.\n"
                )
            else:
                import json

                text = json.dumps(
                    {
                        "criteria": [
                            {
                                "id": "selected",
                                "text": "Keep every original requirement and independent assessment.",
                                "parts": [{"id": "first", "text": "Original part"}],
                            }
                        ],
                        "notes": "Original note.",
                    }
                )
        path = repository / name
        path.write_text(text)
        source = {"id": name, "path": name, "sha256": sha256(path.read_bytes())}
        if name == "dossier.md" and other_source:
            source.update(
                {"section": "Selected"}
                if other_source == "markdown"
                else {"format": "json"}
            )
        value["work"]["requirement_sources"].append(source)
    criteria = requirements(repository, value)
    value["success_criteria"] = list(criteria)
    plan = value["target"]["procedure_plan"]
    entrypoint = {
        "task": "task-handler",
        "goal": "epic-handler",
        "validation": "epic-validator",
        "design": "new-feature",
        "diagnosis": "war-room",
    }[family]
    plan.update(family=family, entrypoint=entrypoint)
    route = "herdr" if family in {"task", "goal", "validation"} else "not-applicable"
    plan["review"]["route"] = value["authority"]["review"]["route"] = route
    if kind == "adaptive":
        document, binding, context = adaptive()
        value["target"]["qualification_context"] = context
        mapping = {key: item for key, item in binding.items() if key != "procedure"}
    else:
        stem = "war-room" if family == "diagnosis" else family
        raw = (
            ASSETS / "podway/procedures" / ("aquarium-" + stem + "-v2.yaml")
        ).read_bytes()
        if family == "design" and not scoped:
            raw = (ROOT / "tests/fixtures/aquarium-design-v12.yaml").read_bytes()
        mapping = reference_mapping(raw)
    effects = sorted(
        {effect for node in mapping["nodes"].values() for effect in node["effects"]}
    )
    plan["effects"] = effects
    value["authority"]["effects"] = effects[:]
    obligation = next(iter(mapping["obligations"]))
    coverage = [
        {
            "criterion": identifier,
            "part": part["id"],
            "obligation": obligation,
            "reason": part["text"],
        }
        for identifier, criterion in criteria.items()
        for part in criterion["parts"]
    ]
    if kind == "known":
        path = repository / "definitions/original.yaml"
        path.parent.mkdir()
        path.write_bytes(raw)
        plan["candidates"] = [
            {
                "path": str(path.relative_to(repository)),
                "sha256": sha256(raw),
                "coverage": coverage,
                "reason": "The exact released contract covers the original document workflow.",
            }
        ]
        plan["drafts"] = []
    else:
        if kind == "namespaced":
            plan["source_dispositions"]["aquarium-" + stem + "-v2.yaml"] = (
                "The approved fixture requires equivalent namespaced placements while preserving their native obligations."
            )
            import yaml

            document, mapping, _, _ = expand(yaml.safe_load(raw), mapping, "scope", {})
            for row in coverage:
                row["obligation"] = next(iter(mapping["obligations"]))
        plan["drafts"][0].update(document=document, mapping=mapping, coverage=coverage)
    client = Oracle(repository)
    value = prepare(repository, value, client=client, bootstrap=True)["assignment"]
    request = qualify_prepared(repository, value, client=client)
    report = (
        report_for(request["target"])
        if request["status"] == "assessment-required"
        else None
    )
    retained = qualify_prepared(
        repository, value, client=client, assessment=report, retain=True
    )
    observation = {
        "status": {
            "procedure": {
                key: retained["binding"]["procedure"][key]
                for key in ("id", "version", "digest")
            },
            "session": {"id": str(uuid.uuid4()), "lifecycle": "running", "revision": 7},
            "goal_revision": 1,
            "current": None,
            "current_trace_history": {"entries": [], "trace_truncated": False},
        },
        "guidance": None,
        "active_items": [],
        "mutation_templates": [],
    }
    qualification = {
        "assignment": value,
        "assessment": report,
        "pending_operations": [{"kind": "existing-role", "state": "pending"}],
    }
    commit = None
    if originals == "git":
        subprocess.run(
            ["git", "add", "--", "roadmap.md", "dossier.md"], cwd=repository, check=True
        )
        subprocess.run(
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
                "Retain fixture originals",
                "--no-verify",
            ],
            cwd=repository,
            check=True,
        )
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=repository, text=True
        ).strip()
    rows, targets = [], {}
    for name in ("roadmap.md", "dossier.md"):
        path = repository / name
        before = sha256(path.read_bytes())
        capture = repository / ".captures" / name
        capture.parent.mkdir(exist_ok=True)
        capture.write_bytes(path.read_bytes())
        if name == "roadmap.md":
            path.write_text("# Approved delivered roadmap\nCurrent reviewed output.\n")
            after = sha256(path.read_bytes())
        else:
            path.unlink()
            after = None
        rows.append(
            {
                "path": name,
                **(
                    {"commit": commit}
                    if commit
                    else {"capture": str(capture.relative_to(repository))}
                ),
            }
        )
        targets[name] = {"before": before, "after": after}
    proposal = {
        "diff": "Apply the exact approved document changes and last-consumer deletion.",
        "targets": targets,
    }
    approval = {
        "source": "user",
        "decision": "approved",
        "proposal": copy.deepcopy(proposal),
        "reference": "Synthetic explicit original fixture approval",
    }
    recovery = {
        "sources": rows,
        "proposal": proposal,
        "approval": approval,
        "checkpoint": {
            "schema": "aquarium.orchestration-checkpoint/v3",
            "work": copy.deepcopy(value["work"]),
            "procedure": None,
            "native": {"harness": "Codex", "public_handle": "synthetic-executor"},
        },
    }
    qualification["applied_source_recovery"] = recovery
    if family in {"design", "diagnosis"}:
        value["target"][family] = {"proposal": proposal, "applied": True}
        value["authority"]["document_approval"] = approval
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
    return repository, qualification, client, observation, retained


def pending_source_node(case, node, *, active=True):
    _, qualification, _, observation, _ = case
    attempt = {"attempt_id": str(uuid.uuid4()), "attempt_number": 1}
    observation["guidance"] = {"node": {"graph_node_id": node}, "readback": []}
    observation["status"]["current"] = {
        "node": {"graph_node_id": node},
        "attempt": attempt if active else None,
    }
    observation["status"]["current_trace_history"]["entries"] = (
        [
            {
                "graph_node_id": node,
                **attempt,
                "goal_revision": 1,
                "validity": "valid",
                "lifecycle": "active",
            }
        ]
        if active
        else []
    )
    checkpoint = copy.deepcopy(observation["status"])
    checkpoint.pop("current_trace_history")
    qualification["applied_source_recovery"]["checkpoint"]["procedure"] = checkpoint


def continue_applied(case):
    repository, qualification, client, _, _ = case
    plan = qualification["assignment"]["target"]["procedure_plan"]
    return execution.execution_context(
        repository,
        roots=["definitions"],
        entrypoint=plan["entrypoint"],
        qualification=qualification,
        client=client,
    )


@pytest.mark.parametrize(
    "family,kind,nodes",
    [
        (
            "task",
            "known",
            [
                ("document", "executor"),
                ("evaluator-documentation", "evaluator"),
                ("decide-documentation-assessment", "coordinator"),
            ],
        ),
        (
            "goal",
            "known",
            [
                ("complete-work", "executor"),
                ("evaluator-goal", "evaluator"),
                ("assess-goal", "coordinator"),
            ],
        ),
        (
            "validation",
            "known",
            [
                ("remediate", "executor"),
                ("evaluator-validation", "evaluator"),
                ("prepare-validation-assessment", "coordinator"),
            ],
        ),
        (
            "design",
            "known",
            [
                ("apply-documents", "executor"),
                ("evaluator-application", "evaluator"),
                ("prepare-design-assessment", "coordinator"),
                ("evaluator-design", "evaluator"),
                ("assess-goal", "coordinator"),
            ],
        ),
        (
            "diagnosis",
            "known",
            [
                ("document", "executor"),
                ("evaluator-documentation", "evaluator"),
                ("prepare-diagnostic-assessment", "coordinator"),
                ("evaluator-diagnosis", "evaluator"),
                ("assess-goal", "coordinator"),
            ],
        ),
        (
            "task",
            "adaptive",
            [
                ("deliver", "executor"),
                ("assess", "evaluator"),
                ("outcome", "coordinator"),
            ],
        ),
        (
            "design",
            "namespaced",
            [
                ("scope-apply-documents", "executor"),
                ("scope-evaluator-application", "evaluator"),
                ("scope-assess-goal", "coordinator"),
            ],
        ),
    ],
)
def test_approved_sources_continue_actual_pending_roles_without_future_report(
    tmp_path, family, kind, nodes
):
    case = applied_source_case(tmp_path, family, kind)
    repository, qualification, _, observation, retained = case
    original = copy.deepcopy(qualification["assignment"])
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    for node, role in nodes:
        pending_source_node(case, node)
        result = continue_applied(case)
        assert result["node"] == node and result["role"] == role
        assert result["status"] == (
            "coordinator-owned" if role == "coordinator" else "dispatch-ready"
        )
        assert result["procedure"]["session"] == observation["status"]["session"]
        assert result["bundle_id"] == retained["retention"]["bundle_id"]
        assert result["pending_operations"] == qualification["pending_operations"]
        assert result["work"] == original["work"]
        assert qualification["assignment"] == original
        if kind == "known":
            assert result["qualification"]["status"] == "qualified-known"
            assert result["qualification"]["bootstrap"] is None
        if role != "coordinator":
            dispatched = result["dispatch"]
            assert dispatched["role"] == role
            expected_work = copy.deepcopy(original["work"])
            if family == "goal":
                expected_work["display_role"] = (
                    "Epic Evaluator" if role == "evaluator" else "Task Operator"
                )
            assert dispatched["work"] == expected_work
            sources = dispatched["target"]["applied_source_context"]["sources"]
            assert {row["path"] for row in sources} == {"roadmap.md", "dossier.md"}
            assert all(
                sha256((repository / row["capture"]).read_bytes()) == row["sha256"]
                for row in sources
            )
            assert (
                dispatched["target"]["applied_source_context"]["approval"]
                == qualification["applied_source_recovery"]["approval"]
            )
            if (
                role == "evaluator"
                or family in {"design", "diagnosis"}
                and node in {"apply-documents", "scope-apply-documents", "document"}
            ):
                assert dispatched["authority"]["effects"] == []
        else:
            assert result["dispatch"] is None
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("active", [False, True])
def test_pending_producer_needs_its_native_attempt_but_not_a_future_report(
    tmp_path, active
):
    case = applied_source_case(tmp_path)
    pending_source_node(case, "document", active=active)
    recovery = case[1]["applied_source_recovery"]
    assert "assessment" not in recovery and "selected_evidence" not in recovery
    if not active:
        with pytest.raises(BundleError) as error:
            continue_applied(case)
        assert error.value.code == "not-established"
        return
    result = continue_applied(case)
    assert result["status"] == "dispatch-ready"
    assert result["dispatch"]["checkpoint"] == "document"
    assert result["dispatch"]["work"] == case[1]["assignment"]["work"]
    assert "achieved" not in result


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
        ("other-original", "reassessment-required"),
        ("work", "reassessment-required"),
        ("session", "reassessment-required"),
        ("tuple", "reassessment-required"),
        ("checkpoint-attempt", "reassessment-required"),
        ("invalidated", "not-established"),
        ("old-goal", "not-established"),
        ("absent-attempt", "not-established"),
        ("both-variants", "invalid-input"),
        ("prepared", "invalid-input"),
        ("completed", "invalid-input"),
        ("cancelled", "invalid-input"),
    ],
)
def test_applied_source_view_rejects_unapproved_drift_and_invalid_current_native_state(
    tmp_path, change, code
):
    case = applied_source_case(tmp_path)
    repository, qualification, _, observation, _ = case
    pending_source_node(case, "document")
    recovery = qualification["applied_source_recovery"]
    if change == "no-approval":
        recovery.pop("approval")
    elif change == "rejected":
        recovery["approval"]["decision"] = "rejected"
    elif change == "unknown-source":
        recovery["approval"]["source"] = "evaluator"
    elif change == "proposal":
        recovery["proposal"]["diff"] += " Another change"
    elif change == "postimage":
        (repository / "roadmap.md").write_text("Unapproved later change")
    elif change == "before":
        recovery["proposal"]["targets"]["roadmap.md"]["before"] = "sha256:" + "0" * 64
        recovery["approval"]["proposal"] = copy.deepcopy(recovery["proposal"])
    elif change == "capture":
        (repository / ".captures/roadmap.md").write_text("Wrong original bytes")
    elif change == "unapproved-source":
        recovery["sources"][0]["path"] = "requirements.json"
    elif change == "other-original":
        import json

        path = repository / "requirements.json"
        original = json.loads(path.read_text())
        original["criteria"][0]["text"] = "An unapproved different original requirement"
        path.write_text(json.dumps(original))
    elif change == "work":
        recovery["checkpoint"]["work"]["epic"] = "EPIC-OTHER"
    elif change == "session":
        recovery["checkpoint"]["procedure"]["session"]["id"] = str(uuid.uuid4())
    elif change == "tuple":
        recovery["checkpoint"]["procedure"]["procedure"]["digest"] = (
            "sha256:" + "0" * 64
        )
    elif change == "checkpoint-attempt":
        recovery["checkpoint"]["procedure"]["current"]["attempt"]["attempt_id"] = str(
            uuid.uuid4()
        )
    elif change == "invalidated":
        observation["status"]["current_trace_history"]["entries"][0]["validity"] = (
            "invalidated"
        )
    elif change == "old-goal":
        observation["status"]["current_trace_history"]["entries"][0][
            "goal_revision"
        ] += 1
    elif change == "absent-attempt":
        observation["status"]["current_trace_history"]["entries"] = []
    elif change == "both-variants":
        qualification["finalization_recovery"] = copy.deepcopy(recovery)
    else:
        observation["status"]["session"]["lifecycle"] = change
        recovery["checkpoint"]["procedure"]["session"]["lifecycle"] = change
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    with pytest.raises(BundleError) as error:
        continue_applied(case)
    assert error.value.code == code
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize(
    "change,code",
    [
        ("native", "reassessment-required"),
        ("postimage", "reapproval-required"),
        ("definition", "source-drift"),
    ],
)
@pytest.mark.parametrize("chained", [False, True])
def test_applied_source_continuation_rechecks_after_qualification(
    tmp_path, change, code, chained
):
    import json
    from unittest.mock import Mock

    case = applied_source_case(tmp_path)
    if chained:
        chain_source_changes(case)
    repository, _, client, observation, retained = case
    pending_source_node(case, "document")
    original = client.read
    reads = 0

    def changed(argv, command, schemas):
        nonlocal reads
        if command == "session.status":
            reads += 1
            if reads == 2:
                if change == "native":
                    observation["status"]["current"]["attempt"]["attempt_id"] = str(
                        uuid.uuid4()
                    )
                elif change == "postimage":
                    (repository / "roadmap.md").write_text("Concurrent changed output")
                else:
                    path = Path(retained["retention"]["path"]) / "binding.json"
                    data = json.loads(path.read_text())
                    data["parameters"]["late"] = {
                        "type": "text",
                        "required": False,
                        "description": "Late changed binding",
                    }
                    path.write_text(json.dumps(data))
        return original(argv, command, schemas)

    client.read = Mock(side_effect=changed)
    with pytest.raises(BundleError) as error:
        continue_applied(case)
    assert error.value.code == code


@pytest.mark.parametrize("change", ["plan", "team", "effects", "source-pin"])
def test_source_view_does_not_waive_current_adaptive_basis_or_authority(
    tmp_path, change
):
    case = applied_source_case(tmp_path, "task", "adaptive")
    pending_source_node(case, "assess")
    value = case[1]["assignment"]
    if change == "plan":
        value["target"]["procedure_plan"]["source_dispositions"][
            "aquarium-task-v2.yaml"
        ] += " Changed plan"
    elif change == "team":
        value["authority"]["review"]["team"] = ["different-reviewer"]
        value["target"]["procedure_plan"]["review"]["team"] = ["different-reviewer"]
    elif change == "effects":
        value["authority"]["effects"] = []
    else:
        value["work"]["requirement_sources"][1]["sha256"] = "sha256:" + "0" * 64
    with pytest.raises(BundleError) as error:
        continue_applied(case)
    assert error.value.code in {
        "reassessment-required",
        "authority-required",
        "not-established",
    }


def settle_applied_sources(case):
    """Synthetic current ordinary delivery selected by completed/active native attempts."""
    import json

    repository, qualification, _, observation, retained = case
    pending_source_node(case, "assess-goal")
    recovery = qualification.pop("applied_source_recovery")
    evaluator = {
        "task": "evaluator-task",
        "goal": "evaluator-goal",
        "validation": "evaluator-validation",
        "design": "evaluator-design",
        "diagnosis": "evaluator-diagnosis",
    }[retained["binding"]["family"]]
    producer = {
        "graph_node_id": evaluator,
        "attempt_id": str(uuid.uuid4()),
        "attempt_number": 2,
    }
    consumer = {
        "graph_node_id": "assess-goal",
        **observation["status"]["current"]["attempt"],
    }
    observation["status"]["current_trace_history"]["entries"].append(
        {**producer, "goal_revision": 1, "validity": "valid", "lifecycle": "completed"}
    )
    report = {
        "schema": "aquarium.evaluator-assessment/v3",
        "work": copy.deepcopy(qualification["assignment"]["work"]),
        "procedure": None,
        "checkpoint_result": "pass",
        "verdict": "pass",
        "target": {
            "files": {
                path: image["after"]
                for path, image in recovery["proposal"]["targets"].items()
                if image["after"] is not None
            },
            "deleted_before": {
                path: image["before"]
                for path, image in recovery["proposal"]["targets"].items()
                if image["after"] is None
            },
        },
        "criteria": [
            {"id": key, "state": "met", "evidence": ["roadmap.md"]}
            for key in qualification["assignment"]["target"]["prepared_definition"][
                "coverage_plan"
            ]["criteria"]
        ],
        "evidence": [
            "roadmap.md",
            "Synthetic current affected report; no independent execution claim.",
        ],
    }
    path = repository / "affected-report.json"
    path.write_text(json.dumps(report))
    recovery["assessment"] = {"path": path.name, "sha256": sha256(path.read_bytes())}
    recovery["selected_evidence"] = {
        "schema": "podway.output/v4",
        "workspace": {"root": str(repository), "uuid": "synthetic-workspace"},
        "result": {
            "schema": "podway.evidence-read-result/v1",
            "source": producer,
            "consumer": consumer,
            "item": {"type": "artifact"},
            "truncated": False,
            "page": {
                "data": {
                    "location_type": "path",
                    "location": path.name,
                    "sha256_digest": sha256(path.read_bytes()),
                }
            },
        },
    }
    qualification["finalization_recovery"] = recovery
    return recovery


@pytest.mark.parametrize("family", ["design", "diagnosis"])
@pytest.mark.parametrize("settled", [False, True])
@pytest.mark.parametrize("source", ["user", "epic-delegation"])
def test_document_source_recovery_preserves_user_only_family_approval(
    tmp_path, family, settled, source
):
    case = applied_source_case(tmp_path, family)
    pending_source_node(case, "apply-documents" if family == "design" else "document")
    recovery = (
        settle_applied_sources(case) if settled else case[1]["applied_source_recovery"]
    )
    recovery["approval"]["source"] = source
    if source != "user":
        with pytest.raises(BundleError) as error:
            continue_applied(case)
        assert error.value.code == "approval-required"
    else:
        result = continue_applied(case)
        assert result["status"] == (
            "finalization-resolved" if settled else "dispatch-ready"
        )
        assert (
            result["dispatch"] is None
            if settled
            else result["dispatch"]["authority"]["effects"] == []
        )
        assert "achieved" not in result


@pytest.mark.parametrize("family", ["task", "goal"])
def test_source_edit_delegation_preserves_scope_without_final_acceptance(
    tmp_path, family
):
    case = applied_source_case(tmp_path, family)
    pending_source_node(case, "document" if family == "task" else "complete-work")
    case[1]["applied_source_recovery"]["approval"]["source"] = "epic-delegation"
    result = continue_applied(case)
    assert result["status"] == "dispatch-ready"
    assert (
        result["dispatch"]["target"]["applied_source_context"]["approval"]["source"]
        == "epic-delegation"
    )
    assert result["dispatch"]["authority"] == case[1]["assignment"]["authority"]
    assert "achieved" not in result and "acceptance" not in result


def test_settled_report_can_have_current_active_native_consumer(tmp_path):
    case = applied_source_case(tmp_path)
    recovery = settle_applied_sources(case)
    result = continue_applied(case)
    assert result["status"] == "finalization-resolved"
    assert result["dispatch"] is None
    assert (
        case[3]["status"]["current_trace_history"]["entries"][0]["lifecycle"]
        == "active"
    )
    (tmp_path / recovery["assessment"]["path"]).unlink()
    with pytest.raises(BundleError) as error:
        continue_applied(case)
    assert error.value.code == "missing"


def test_applied_source_view_reads_immutable_git_originals(tmp_path):
    case = applied_source_case(tmp_path, originals="git")
    pending_source_node(case, "evaluator-documentation")
    result = continue_applied(case)
    assert result["status"] == "dispatch-ready"
    sources = result["dispatch"]["target"]["applied_source_context"]["sources"]
    assert all("commit" in row and "capture" not in row for row in sources)
    assert {row["path"] for row in sources} == {"roadmap.md", "dossier.md"}


@pytest.mark.parametrize(
    "node,role",
    [
        ("apply-documents", "executor"),
        ("evaluator-application", "evaluator"),
        ("assess-goal", "coordinator"),
    ],
)
@pytest.mark.parametrize("chained", [False, True])
def test_public_context_continues_pending_applied_sources_through_real_native_transport(
    tmp_path, monkeypatch, capsys, node, role, chained
):
    import json
    from types import SimpleNamespace

    import adaptive_admission
    import manage_adaptive_procedure

    case = applied_source_case(tmp_path, "design")
    if chained:
        chain_source_changes(case)
    repository, qualification, oracle, observation, retained = case
    pending_source_node(case, node)
    context_path = repository / "applied-context.json"
    context_path.write_text(json.dumps(qualification))
    original_context = context_path.read_bytes()
    config = repository / ".podway/config.yaml"
    config.parent.mkdir(exist_ok=True)
    config.write_text("{}\n")
    monkeypatch.setattr(adaptive_admission.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(adaptive_admission.platform, "machine", lambda: "arm64")
    original_run = adaptive_admission.subprocess.run
    calls = []

    def native(argv, **kwargs):
        if argv[0] != "fixture-podway":
            return original_run(argv, **kwargs)
        arguments = argv[argv.index("--json") + 1 :]
        calls.append(arguments)
        assert Path(kwargs["cwd"]) == repository
        if arguments == ["version", "--identity"]:
            command, value = (
                "version",
                {
                    "schema": "podway.version-result/v2",
                    "product": "podway",
                    "version": "v0.2.17",
                    "target": "aarch64-apple-darwin",
                    "build_identity": "sha256:" + "1" * 64,
                    "source_commit": None,
                    "contract_manifest_schema": "podway.contract-manifest/v2",
                    "contract_manifest_digest": "sha256:" + "2" * 64,
                },
            )
        elif arguments == ["doctor"]:
            command, value = (
                "workspace.doctor",
                {"schema": "podway.doctor-result/v1", "healthy": True},
            )
        elif arguments == ["observe"]:
            command, value = "session.observe", copy.deepcopy(observation)
            value["status"].pop("current_trace_history")
            value["schema"] = "podway.observation-result/v6"
        elif arguments == ["status", "--verbose"]:
            command, value = (
                "session.status",
                {
                    **copy.deepcopy(observation["status"]),
                    "schema": "podway.status-result/v5",
                },
            )
        elif arguments[:2] == ["procedure", "check"]:
            command, value = (
                "procedure.check",
                {"schema": "podway.procedure-diagnostics-result/v1", "valid": True},
            )
        elif arguments[:2] == ["procedure", "preview"]:
            command, value = (
                "procedure.preview",
                {
                    **oracle.preview(repository / arguments[-1]),
                    "schema": "podway.procedure-preview-result/v2",
                    "admissible": True,
                },
            )
        else:
            raise AssertionError(arguments)
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {"schema": "podway.output/v4", "command": command, "result": value}
            ).encode(),
            stderr=b"",
        )

    monkeypatch.setattr(adaptive_admission.subprocess, "run", native)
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
            "new-feature",
            "--session",
            observation["status"]["session"]["id"],
            "--qualification",
            str(context_path),
            "--podway",
            "fixture-podway",
        ],
    )
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    assert manage_adaptive_procedure.main() == 0
    output = capsys.readouterr()
    result = json.loads(output.out)
    assert not output.err
    assert result["role"] == role and result["node"] == node
    assert result["status"] == (
        "coordinator-owned" if role == "coordinator" else "dispatch-ready"
    )
    assert result["bundle_id"] == retained["retention"]["bundle_id"]
    assert result["pending_operations"] == qualification["pending_operations"]
    assert ["status", "--verbose"] in calls
    assert all(
        not row or row[0] not in {"start", "begin", "work", "decide"} for row in calls
    )
    assert context_path.read_bytes() == original_context
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


def chain_source_changes(case, *, deleted=False):
    repository, qualification = case[:2]
    key = (
        "applied_source_recovery"
        if "applied_source_recovery" in qualification
        else "finalization_recovery"
    )
    recovery = qualification[key]
    first = {name: recovery.pop(name) for name in ("proposal", "approval")}
    path = repository / "roadmap.md"
    before = sha256(path.read_bytes())
    if deleted:
        path.unlink()
        after = None
    else:
        path.write_text(
            "# Current approved roadmap\nSecond separately approved output.\n"
        )
        after = sha256(path.read_bytes())
    proposal = {
        "diff": "Apply the second separately approved roadmap change.",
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
                "reference": "Synthetic second actual fixture approval",
            },
        },
    ]
    family = qualification["assignment"]["target"]["procedure_plan"]["family"]
    if family in {"design", "diagnosis"}:
        qualification["assignment"]["target"][family] = {
            "proposal": copy.deepcopy(proposal),
            "applied": True,
        }
        qualification["assignment"]["authority"]["document_approval"] = copy.deepcopy(
            recovery["changes"][-1]["approval"]
        )
    return recovery


@pytest.mark.parametrize(
    "family,kind,nodes",
    [
        (
            "task",
            "known",
            ["document", "evaluator-documentation", "decide-documentation-assessment"],
        ),
        ("task", "adaptive", ["deliver", "assess", "outcome"]),
        ("goal", "known", ["complete-work", "evaluator-goal", "assess-goal"]),
        (
            "design",
            "known",
            ["apply-documents", "evaluator-application", "assess-goal"],
        ),
        ("diagnosis", "known", ["document", "evaluator-documentation", "assess-goal"]),
    ],
)
def test_approved_source_chain_preserves_originals_and_pending_roles(
    tmp_path, family, kind, nodes
):
    case = applied_source_case(tmp_path, family, kind)
    repository, qualification, _, observation, retained = case
    recovery = chain_source_changes(case)
    original = copy.deepcopy(qualification["assignment"])
    expected = copy.deepcopy(recovery["changes"])
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    for node, role in zip(nodes, ["executor", "evaluator", "coordinator"]):
        pending_source_node(case, node)
        result = continue_applied(case)
        assert result["role"] == role and result["node"] == node
        assert result["status"] == (
            "coordinator-owned" if role == "coordinator" else "dispatch-ready"
        )
        assert result["work"] == original["work"]
        assert result["authority"] == original["authority"]
        assert result["pending_operations"] == qualification["pending_operations"]
        assert result["bundle_id"] == retained["retention"]["bundle_id"]
        assert result["procedure"]["session"] == observation["status"]["session"]
        context = result["applied_sources"]
        assert context["changes"] == expected
        assert set(context["targets"]) == {"roadmap.md", "dossier.md"}
        assert context["targets"]["dossier.md"]["after"] is None
        assert not (repository / "dossier.md").exists()
        for row in context["sources"]:
            pin = next(
                source["sha256"]
                for source in original["work"]["requirement_sources"]
                if source["path"] == row["path"]
            )
            assert row["sha256"] == pin
            assert sha256((repository / row["capture"]).read_bytes()) == pin
        if role != "coordinator":
            assert result["dispatch"]["target"]["applied_source_context"] == context
        else:
            assert result["dispatch"] is None
        if kind == "known":
            assert result["qualification"]["status"] == "qualified-known"
            assert result["qualification"]["bootstrap"] is None
        assert qualification["assignment"] == original
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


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
    case = applied_source_case(tmp_path)
    repository = case[0]
    recovery = chain_source_changes(case)
    pending_source_node(case, "document")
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
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    with pytest.raises(BundleError) as error:
        continue_applied(case)
    assert error.value.code == code
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("family", ["design", "diagnosis", "task", "goal"])
@pytest.mark.parametrize("step", [0, 1])
def test_each_source_change_keeps_its_family_approval_authority(tmp_path, family, step):
    case = applied_source_case(tmp_path, family)
    recovery = chain_source_changes(case)
    recovery["changes"][step]["approval"]["source"] = "epic-delegation"
    node = {
        "design": "apply-documents",
        "diagnosis": "document",
        "task": "document",
        "goal": "complete-work",
    }[family]
    pending_source_node(case, node)
    if family in {"design", "diagnosis"}:
        with pytest.raises(BundleError) as error:
            continue_applied(case)
        assert error.value.code == "approval-required"
    else:
        result = continue_applied(case)
        assert result["status"] == "dispatch-ready"
        assert result["authority"] == case[1]["assignment"]["authority"]
        assert (
            result["applied_sources"]["changes"][step]["approval"]["source"]
            == "epic-delegation"
        )
        assert "acceptance" not in result and "achieved" not in result


@pytest.mark.parametrize("deleted", [False, True])
@pytest.mark.parametrize(
    "coverage", ["complete", "earlier-only-missing", "latest-wrong"]
)
def test_settled_source_chain_requires_all_current_target_images(
    tmp_path, deleted, coverage
):
    import json

    case = applied_source_case(tmp_path)
    recovery = settle_applied_sources(case)
    chain_source_changes(case, deleted=deleted)
    targets = {
        path: image
        for step in recovery["changes"]
        for path, image in step["proposal"]["targets"].items()
    }
    report = json.loads((tmp_path / recovery["assessment"]["path"]).read_text())
    report["target"] = {
        "files": {
            p: image["after"]
            for p, image in targets.items()
            if image["after"] is not None
        },
        "deleted_before": {
            p: image["before"] for p, image in targets.items() if image["after"] is None
        },
    }
    if deleted:
        assert (
            report["target"]["deleted_before"]["roadmap.md"]
            != (recovery["changes"][0]["proposal"]["targets"]["roadmap.md"]["before"])
        )
    if coverage == "earlier-only-missing":
        report["target"]["deleted_before"].pop("dossier.md")
    elif coverage == "latest-wrong":
        key = "deleted_before" if deleted else "files"
        report["target"][key]["roadmap.md"] = "0" * 64
    renew_finalization_report(case, recovery, report)
    if coverage == "complete":
        result = continue_applied(case)
        assert result["status"] == "finalization-resolved"
        assert result["dispatch"] is None
        assert result["work"] == case[1]["assignment"]["work"]
        assert "achieved" not in result
    else:
        with pytest.raises(BundleError) as error:
            continue_applied(case)
        assert error.value.code == "not-established"


def test_approved_source_chain_can_recreate_an_approved_absence(tmp_path):
    case = applied_source_case(tmp_path)
    recovery = chain_source_changes(case, deleted=True)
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
    pending_source_node(case, "evaluator-documentation")
    assert continue_applied(case)["status"] == "dispatch-ready"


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

    case = applied_source_case(tmp_path, other_source=other_source)
    repository, qualification, _, _, _ = case
    assignment = qualification["assignment"]
    context = qualification["applied_source_recovery"]
    context["sources"] = [
        row for row in context["sources"] if row["path"] == "roadmap.md"
    ]
    context["proposal"]["targets"].pop("dossier.md")
    dossier = repository / "dossier.md"
    original = (repository / ".captures/dossier.md").read_bytes()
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
        assert not dossier.exists()
    else:
        dossier.write_bytes(current)
        assert current != original
    if approved:
        context["proposal"]["targets"]["dossier.md"] = {
            "before": sha256(original),
            "after": sha256(current),
        }
    context["approval"]["proposal"] = copy.deepcopy(context["proposal"])
    if captured:
        context["sources"].append(
            {"path": "dossier.md", "capture": ".captures/dossier.md"}
        )
    if change in {"outside", "inside"}:
        only_b = copy.deepcopy(assignment)
        only_b["work"]["requirement_sources"] = [
            row
            for row in only_b["work"]["requirement_sources"]
            if row["path"] == "dossier.md"
        ]
        original_b = {
            key: row
            for key, row in assignment["target"]["prepared_definition"][
                "coverage_plan"
            ]["criteria"].items()
            if row["source"] == "dossier.md"
        }
        only_b["success_criteria"] = list(original_b)
        assert (
            requirements(repository, only_b, verify_sources=False) == original_b
        ) == (change == "outside")
    pending_source_node(case, "document")
    if not recovery:
        (repository / "roadmap.md").write_bytes(
            (repository / ".captures/roadmap.md").read_bytes()
        )
        qualification.pop("applied_source_recovery")
    if not ready:
        with pytest.raises(BundleError):
            continue_applied(case)
        return
    result = continue_applied(case)
    assert result["status"] == "dispatch-ready"
    assert result["dispatch"]["work"] == assignment["work"]
    if approved:
        dossier.write_bytes(current + b" ")
        with pytest.raises(BundleError) as error:
            continue_applied(case)
        assert error.value.code == "reapproval-required"


def other_selected_recovery_case(repository, family, other_source, mode):
    case = applied_source_case(repository, family, other_source=other_source)
    context = case[1]["applied_source_recovery"]
    context["sources"] = [
        row for row in context["sources"] if row["path"] == "roadmap.md"
    ]
    context["proposal"]["targets"].pop("dossier.md")
    context["approval"]["proposal"] = copy.deepcopy(context["proposal"])
    (repository / "dossier.md").write_bytes(
        (repository / ".captures/dossier.md").read_bytes()
    )
    if mode == "finalization":
        settle_applied_sources(case)
    else:
        pending_source_node(
            case,
            {"task": "document", "goal": "complete-work", "design": "apply-documents"}[
                family
            ],
        )
    return case


def retained_reassessment_route(case):
    import yaml
    from adaptive_suitability import reassessment_route

    retained = case[4]
    source = Path(retained["retention"]["path"]) / "procedure.yaml"
    return reassessment_route(yaml.safe_load(source.read_bytes()), retained["binding"])


@pytest.mark.parametrize("family", ["task", "goal", "design"])
@pytest.mark.parametrize("other_source", ["markdown", "json"])
@pytest.mark.parametrize("mode", ["applied", "finalization"])
def test_native_recovered_basis_change_returns_existing_qualified_route(
    tmp_path, family, other_source, mode
):
    case = other_selected_recovery_case(tmp_path, family, other_source, mode)
    baseline = continue_applied(case)
    assert baseline["status"] == (
        "finalization-resolved" if mode == "finalization" else "dispatch-ready"
    )
    expected = retained_reassessment_route(case)
    if family == "task":
        assert expected["status"] == "existing-planning-evaluator"
        assert expected["nodes"] == ["evaluator-plan"]
    elif family == "goal":
        assert expected["status"] == "missing-topology"
        assert expected["nodes"] == []
    path = tmp_path / "dossier.md"
    original = path.read_bytes()
    path.write_bytes(original.replace(b"Keep every", b"Changed actual"))
    assert path.read_bytes() != original
    with pytest.raises(BundleError) as error:
        continue_applied(case)
    assert error.value.code == "reassessment-required"
    assert error.value.details == expected


@pytest.mark.parametrize("family", ["task", "goal", "design"])
@pytest.mark.parametrize("other_source", ["markdown", "json"])
@pytest.mark.parametrize("mode", ["applied", "finalization"])
def test_native_final_recovered_basis_change_retains_qualified_route(
    tmp_path, family, other_source, mode
):
    case = other_selected_recovery_case(tmp_path, family, other_source, mode)
    assert continue_applied(case)["status"] == (
        "finalization-resolved" if mode == "finalization" else "dispatch-ready"
    )
    expected = retained_reassessment_route(case)
    original_read = case[2].read
    reads = []

    def changed(argv, command, schemas):
        if command == "session.status":
            reads.append(command)
            if len(reads) == 2:
                path = tmp_path / "dossier.md"
                original = path.read_bytes()
                path.write_bytes(original.replace(b"Keep every", b"Changed actual"))
                assert path.read_bytes() != original
        return original_read(argv, command, schemas)

    case[2].read = changed
    with pytest.raises(BundleError) as error:
        continue_applied(case)
    assert reads == ["session.status", "session.status"]
    assert error.value.code == "reassessment-required"
    assert error.value.details == expected


@pytest.mark.parametrize("fence", ["session", "work", "attempt", "invalidated"])
def test_native_recovery_fence_is_not_relabelled_as_a_planning_route(tmp_path, fence):
    case = other_selected_recovery_case(tmp_path, "task", "json", "applied")
    context = case[1]["applied_source_recovery"]
    if fence == "session":
        context["checkpoint"]["procedure"]["session"]["revision"] += 1
    elif fence == "work":
        context["checkpoint"]["work"]["epic"] = "EPIC-OTHER"
    elif fence == "attempt":
        context["checkpoint"]["procedure"]["current"]["attempt"]["attempt_id"] = "stale"
    else:
        case[3]["status"]["current_trace_history"]["entries"][0]["validity"] = (
            "invalidated"
        )
    with pytest.raises(BundleError) as baseline:
        continue_applied(case)
    assert "status" not in baseline.value.details
    path = tmp_path / "dossier.md"
    path.write_bytes(path.read_bytes().replace(b"Keep every", b"Changed actual"))
    with pytest.raises(BundleError) as changed:
        continue_applied(case)
    assert changed.value.code == baseline.value.code
    assert changed.value.details == baseline.value.details


def test_scoped_feature_recovers_original_sources_without_diff_approval(tmp_path):
    case = applied_source_case(tmp_path, family="design", scoped=True)
    _, qualification, _, _, _ = case
    assignment = qualification["assignment"]
    recovery = qualification["applied_source_recovery"]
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
    assignment["authority"].pop("document_approval")
    assignment["authority"]["document_write"] = grant
    assignment["target"]["design"] = {"targets": targets, "applied": True}
    recovery.pop("proposal")
    recovery.pop("approval")
    recovery["changes"] = [{"document_write": grant, "targets": targets}]
    pending_source_node(case, "apply-documents")
    result = continue_applied(case)
    assert result["status"] == "dispatch-ready"
    assert result["dispatch"]["target"]["design_context"]["accepted"] is False
    assert (
        result["dispatch"]["target"]["applied_source_context"]["changes"][0][
            "document_write"
        ]
        == grant
    )
    assert result["dispatch"]["authority"]["effects"] == []
    assignment["authority"]["document_write"] = {
        **grant,
        "reference": "Actual explicitly expanded feature scope",
        "paths": {**grant["paths"], "additional.md": ["create"]},
    }
    result = continue_applied(case)
    assert result["status"] == "dispatch-ready"
    assert (
        result["dispatch"]["target"]["applied_source_context"]["changes"][0][
            "document_write"
        ]
        == grant
    )
    assert (
        result["dispatch"]["authority"]["document_write"]["reference"]
        == "Actual explicitly expanded feature scope"
    )
    assert result["dispatch"]["authority"]["effects"] == []
    observed = {}
    for name, images in targets.items():
        path = case[0] / name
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
        path = case[0] / name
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
    result = continue_applied(case)
    assert result["status"] == "dispatch-ready"
    assert (
        result["dispatch"]["target"]["applied_source_context"]["changes"]
        == recovery["changes"]
    )
    assert all(
        b"Observed user edit." in (case[0] / name).read_bytes() for name in observed
    )
    recovery["changes"][0]["document_write"] = {**grant, "decision": "rejected"}
    with pytest.raises(BundleError):
        continue_applied(case)


def role_slot(selector, role, scope, duty):
    return {"selector": selector, "role": role, "scope": scope, "duty": duty}


def slotted_execution(tmp_path, monkeypatch, *, owner="epic-squad"):
    """Exercise the real assignment producer with an exact in-memory retained pair."""
    from types import SimpleNamespace

    from adaptive_definitions import ASSETS
    from test_adaptive_squad_unit import basis, reusable

    _, value, _ = basis.__wrapped__(tmp_path)
    _, binding = reusable()
    source = (ASSETS / "adaptive/reusable/squad-goal.yaml").read_bytes()
    assert sha256(source) == binding["procedure"]["source_sha256"]
    binding["entrypoints"] = [owner]
    target = value["target"]
    target["procedure_plan"]["entrypoint"] = owner
    if owner != "epic-squad":
        target.pop("squad")
        value["authority"]["review"]["route"] = "herdr"
    session = {"id": "workflow", "lifecycle": "running", "revision": 30}
    current = {
        "node": {"graph_node_id": "deliver-work"},
        "attempt": {"attempt_id": "work-attempt", "attempt_number": 1},
    }
    observation = {
        "status": {
            "procedure": binding["procedure"],
            "session": session,
            "current": current,
        },
        "guidance": {"node": current["node"]},
        "active_items": [],
    }

    def retained(*args, **kwargs):
        return {
            "binding": execution.parse_definition(json.dumps(binding)),
            "source": source,
            "bundle_id": "retained-fixture",
            "path": str(tmp_path),
            "qualification": {},
        }

    monkeypatch.setattr(execution, "resume_selected", retained)

    def consume(node="deliver-work"):
        current["node"]["graph_node_id"] = node
        return execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint=owner,
            qualification={"assignment": value},
            client=SimpleNamespace(health=lambda: copy.deepcopy(observation)),
        )

    return binding, value, observation, consume


@pytest.mark.parametrize("owner", ["epic-handler", "epic-squad"])
@pytest.mark.parametrize(
    "case",
    [
        "schema-valid",
        "schema-missing",
        "schema-type",
        "schema-extra",
        "defaults",
        "approved-narrower",
        "unknown-slot",
        "duplicate-slot",
        "wrong-placement",
        "wrong-role",
        "wrong-scope",
        "wrong-duty",
        "wrong-profile",
        "unused-profile-instance",
        "fresh-role-brief",
        "writable-review",
        "writable-without-effect",
        "missing-role",
    ],
)
def test_role_slot_validation_precedes_owner_specific_branches(
    tmp_path, monkeypatch, owner, case
):
    from adaptive_definitions import DefinitionError
    from adaptive_roles import role_slot_profile
    from test_adaptive_roles_unit import slot_claim

    binding, value, _, consume = slotted_execution(tmp_path, monkeypatch, owner=owner)
    delivery = role_slot("deliver", "Task Operator", "implementation", "delivery")
    planning = role_slot("plan", "Task Operator", "task-plan", "delivery")
    review = role_slot("review", "Epic Evaluator", "epic-plan", "verification")
    binding["nodes"]["deliver-work"]["role_slots"] = [delivery]
    binding["nodes"]["prepare-plan"]["role_slots"] = [planning]
    binding["nodes"]["assess-epic-plan"]["role_slots"] = [review]
    if case.startswith("schema-"):
        if case == "schema-missing":
            del delivery["duty"]
        elif case == "schema-type":
            delivery["scope"] = 3
        elif case == "schema-extra":
            delivery["unexpected"] = "field"
        if case == "schema-valid":
            parsed = execution.parse_definition(json.dumps(binding))
            assert parsed["nodes"]["deliver-work"]["role_slots"] == [delivery]
        else:
            with pytest.raises(DefinitionError, match="role_slots/0"):
                execution.parse_definition(json.dumps(binding))
        return

    approved = role_slot_profile(value, delivery["role"], delivery["scope"])
    selected = {**delivery, "profile": approved, "writable": False}
    role_nodes = {"deliver-work": [selected]}
    if case != "defaults":
        value["target"]["procedure_plan"]["role_nodes"] = role_nodes
    if case == "fresh-role-brief":
        output = consume()
        assert output["status"] == "initialization-required"
        assert output["dispatch"] is None and not output.get("dispatches")
        [brief] = output["role_initializations"]
        assert brief["brief"]["profile"] == approved
        assert brief["brief"]["effect_limits"]["effects"] == []
        return
    if case in {"defaults", "approved-narrower"}:
        value["target"]["role_evidence"] = {
            "deliver-work": {
                "instances": {"deliver": [slot_claim(value, delivery, "writer")]}
            }
        }
        output = consume()
        row = output["dispatches"][0] if owner == "epic-squad" else output["dispatch"]
        assert row["work"]["display_role"] == delivery["role"]
        assert row["work"]["assignment_scope"] == delivery["scope"]
        assert row["target"]["role_duty"] == delivery["duty"]
        assert row["target"]["role_execution"] == approved
        assert row["authority"]["effects"] == []
        return

    if case == "wrong-placement":
        role_nodes["prepare-plan"] = [selected]
    elif case == "wrong-profile":
        # This profile is valid for the other actual placement.
        selected["profile"] = role_slot_profile(
            value, planning["role"], planning["scope"]
        )
    elif case == "unused-profile-instance":
        selected["profile"] = {**approved, "instance": 1}
    elif case == "writable-review":
        role_nodes["assess-epic-plan"] = [{**review, "writable": True}]
    elif case == "writable-without-effect":
        binding["nodes"]["prepare-plan"]["effects"] = []
        role_nodes["prepare-plan"] = [{**planning, "writable": True}]
    elif case == "duplicate-slot":
        role_nodes["deliver-work"].append(copy.deepcopy(selected))
    elif case == "missing-role":
        role_nodes["deliver-work"] = []
    else:
        key, wrong = {
            "unknown-slot": ("selector", "unknown-slot"),
            "wrong-role": ("role", "Support Operator"),
            "wrong-scope": ("scope", "task-plan"),
            "wrong-duty": ("duty", "investigation"),
        }[case]
        selected[key] = wrong

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid override reached assignment construction")

    monkeypatch.setattr(execution, "apply_current_role_slots", forbidden)
    if owner == "epic-squad" and case not in {
        "wrong-profile",
        "unused-profile-instance",
    }:
        monkeypatch.setattr("adaptive_squad.validate_mappings", forbidden)
    pattern = {
        "wrong-profile": "Profile override",
        "unused-profile-instance": "actual due seat",
        "writable-review": "Writable intent",
        "writable-without-effect": "Writable intent",
        "missing-role": "Missing required role",
    }.get(case, "disagrees with the pinned slot")
    with pytest.raises(BundleError, match=pattern):
        consume()


@pytest.fixture
def current_action(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import yaml
    from adaptive_definitions import ASSETS
    from test_adaptive_roles_unit import slot_claim
    from test_adaptive_squad_unit import basis, reusable

    _, assignment, _ = basis.__wrapped__(tmp_path)
    assignment["work"]["workflow_owner"] = "aquarium:epic-handler"
    _, binding = reusable()
    binding["entrypoints"] = ["epic-handler"]
    target = assignment["target"]
    target["procedure_plan"]["entrypoint"] = "epic-handler"
    target.pop("squad")
    assignment["authority"]["review"]["route"] = "herdr"
    document = yaml.safe_load(
        (ASSETS / "adaptive/reusable/squad-goal.yaml").read_bytes()
    )
    qualification = {"assignment": assignment}
    calls = []
    pages = {}
    native_reads = {}

    def placement(node):
        return next(row for row in document["graph"]["nodes"] if row["id"] == node)

    def observe(node, *, revision=30, attempt="current", number=1):
        status = {
            "procedure": binding["procedure"],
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
        observation=observe("baseline"),
        repository=tmp_path,
    )

    def retained(*args, **kwargs):
        return {
            "binding": binding,
            "source": yaml.safe_dump(document),
            "bundle_id": "fixture",
            "path": str(tmp_path),
            "qualification": {},
        }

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
        unit = {"text": "scalars", "list": "entries"}.get(kind, "value")
        total = len(value) if unit != "value" else 1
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
            size = len(part) if unit != "value" else 1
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

    def consume(**kwargs):
        return execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint=binding["entrypoints"][0],
            qualification=qualification,
            client=SimpleNamespace(health=health, read=read),
            **kwargs,
        )

    monkeypatch.setattr(execution, "resume_selected", retained)
    fixture.select, fixture.slot, fixture.consume = select, slot, consume
    fixture.native_reads = native_reads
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
    current_action, case
):
    f = current_action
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
        with pytest.raises(BundleError):
            f.consume()
        assert f.calls == [("observe",)]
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
        plan["due_operations"]["baseline"] = ["technical-review"]
        f.assignment["authority"]["review"]["route"] = "not-applicable"
        with pytest.raises(BundleError, match="review route"):
            f.consume()
        return
    if case == "worker":
        f.slot("deliver-work")
        plan["due_operations"]["deliver-work"] = ["document-update"]
        f.placement("deliver-work").pop("evidence_from")
        co = f.consume()
        assert co["phase_skills"] == ["task-commit"]
        f.observation = f.observe("deliver-work")
        output = f.consume()
        assert (
            output["dispatch"]["target"]["active_operation"]
            == f.document["node_definitions"]["deliver-work"]
        )
        assert output["dispatch"]["target"]["role_duty"] == "delivery"
        assert output["dispatch"]["authority"]["effects"] == []
        assert output["dispatch"]["procedure"]["phase_skills"] == ["document-update"]
        assert (
            output["dispatch"]["procedure"]["native"]["current"]["attempt"][
                "attempt_id"
            ]
            == "current"
        )
        return
    output = f.consume()
    assert output["status"] == "coordinator-owned"
    assert output["dispatch"] is None
    assert not output.get("dispatches") and not output.get("role_initializations")
    assert "writer_grants" not in output["authority"]
    assert output["phase_skills"] == {
        "coordinator": ["task-commit"],
        "custom-explicit": ["goal-evaluator"],
    }.get(case, [])
    if case != "absent":
        assert output["active_operation"] == f.document["node_definitions"]["baseline"]
    else:
        assert "active_operation" not in output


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
    "foreign_leaf",
    [None, "task-commit", "technical-review", "release-qa", "document-update"],
)
def test_current_mixed_panel_projects_leaves_only_to_assigned_evaluator(
    current_action, foreign_leaf
):
    from test_adaptive_roles_unit import author_references, slot_claim
    from test_adaptive_squad_unit import basis

    f = current_action
    _, assignment, _ = basis.__wrapped__(f.repository)
    f.assignment.clear()
    f.assignment.update(assignment)
    f.binding["entrypoints"] = ["epic-squad"]
    node = "assess-task-plan"
    f.observation = f.observe(node)
    f.placement(node).pop("evidence_from")
    target = f.assignment["target"]
    target["procedure_plan"]["due_operations"] = {node: ["goal-evaluator"]}
    slots = [
        role_slot("assessment", "Task Evaluator", "task-plan", "verification"),
        role_slot("technical", "Task Operator", "task-plan", "verification"),
        role_slot("facts", "Support Operator", "reproduction", "factual-support"),
    ]
    f.binding["nodes"][node]["role_slots"] = slots
    target["role_evidence"] = {
        node: {
            "instances": {
                row["selector"]: [slot_claim(f.assignment, row, row["selector"])]
                for row in slots
            },
            "required_support": ["facts"],
            "peer_views_withheld": True,
            "original_authors": author_references(f.repository, f.assignment),
        }
    }
    if foreign_leaf:
        target["procedure_plan"]["due_operations"][node].append(foreign_leaf)
        with pytest.raises(BundleError, match="no eligible Action owner"):
            f.consume()
        assert f.calls == [("observe",)]
        return
    result = f.consume()
    assert result["status"] == "dispatch-ready"
    assert {
        row["work"]["display_role"]: row["procedure"]["phase_skills"]
        for row in result["dispatches"]
    } == {
        "Task Evaluator": ["goal-evaluator"],
        "Task Operator": [],
        "Support Operator": [],
    }
    assert all(
        row["authority"]["effects"] == [] and "writer_grant" not in row["authority"]
        for row in result["dispatches"]
    )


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
def test_current_context_requires_complete_exact_original_on_resume(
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
    if case not in {"external-reference", "external-body", "repository", "stale-token"}:
        with pytest.raises(BundleError):
            f.consume(session="workflow")
        return
    output = f.consume(session="workflow")
    assert output["status"] == "coordinator-owned"
    evidence = output["current_evidence"]
    assert evidence["values"][1]["value"] == "αβγ"
    original_output = evidence["originals"][0]
    assert original_output["source"] == source
    assert "external_evidence" not in output["authority"]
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
def test_manual_rework_context_requires_settled_original_and_current_grant(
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
    if case in {"unauthorized", "missing-assignment"}:
        with pytest.raises(
            BundleError, match="external original authority|original assignment"
        ):
            f.consume()
    else:
        output = f.consume()
        if case == "historical":
            evidence = output["dispatch"]["target"]["current_evidence"]
            assert evidence["values"] == []
            assert evidence["rework"]["status"] == "historical-original"
            assert json.loads(evidence["rework"]["original"]["body"]) == report
        else:
            assert output["dispatch"] is None
            evidence = output["current_evidence"]
            assert evidence["rework"]["status"] == (
                "eligible" if case in {"eligible", "coherent-states"} else "blocked"
            )
            if case.startswith("contradictory-") or case in {
                "partial-active-state",
                "missing-required-active-state",
            }:
                assert evidence["failure"]["status"] == "blocked"
                assert output["phase_skills"] == []
    assert all(
        call == ("observe",)
        or (case == "contradictory-selected" and call[:2] == ("evidence", "read"))
        for call in f.calls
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
def test_affected_cut_blocks_no_candidate_and_conflicting_assessment_state(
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
            f.consume()
        assert error.value.code == "not-established"
        return
    output = f.consume()
    assert output["dispatch"] is None
    evidence = output["current_evidence"]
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
    current_action, case
):
    f = current_action
    if case == "opt-out":
        f.binding["entrypoints"] = ["epic-squad"]
        output = f.consume(opt_out=True)
        assert output["status"] == "podway-inapplicable"
        assert f.calls == []
        return
    f.observation = f.observe("deliver-work")
    if case == "slot-only":
        f.slot("deliver-work")
    result = f.consume()
    assert result["status"] == "dispatch-ready"
    dispatch = result["dispatch"]
    assert "current_evidence" not in dispatch["target"]
    assert dispatch["target"].get("role_duty") == (
        "delivery" if case == "slot-only" else None
    )
    assert f.calls == [("observe",)]


@pytest.mark.parametrize(
    "case",
    [
        "settled",
        "open",
        "verdict",
        "wrong-attempt",
        "same-author",
        "non-author-to",
        "author-to",
        "to-other-attempt",
        "to-other-target",
        "to-missing-assignment",
        "to-unsettled",
        "to-unknown-path",
        "to-unknown-creator",
        "to-execution-open",
        "to-descendants-open",
        "to-owned-settled",
        "to-owned-borrowed-bare-and-structured",
        "to-owned-borrowed-structured-only",
        "to-owned-borrowed-disposition-only",
        "to-owned-other-work-pin",
        "to-owned-other-target-pin",
        "to-owned-same-producer-pin",
        "to-borrowed-verified",
        "to-borrowed-unproved",
        "to-borrowed-repeated",
        "to-borrowed-conflicting-digest",
        "to-borrowed-conflicting-bytes",
        "to-borrowed-bare-first",
        "to-borrowed-bare-last",
        "to-borrowed-unknown-creator",
        "to-borrowed-conflicting-creator",
        "to-borrowed-relative-verified",
        "to-borrowed-relative-repeated",
        "to-borrowed-relative-bare-first",
        "to-borrowed-relative-bare-last",
        "to-borrowed-relative-bare-only",
        "to-identity-relative-absolute-disposition",
        "to-identity-absolute-relative-disposition",
        "to-identity-relative-absolute-structured",
        "to-identity-absolute-relative-structured",
        "to-identity-relative-absolute-mixed",
        "to-identity-absolute-relative-mixed",
        "to-identity-relative-absolute-borrowed",
        "to-identity-absolute-relative-borrowed",
        "to-identity-relative-absolute-bare",
        "to-identity-absolute-relative-bare",
        "to-identity-relative-dotted-bare",
        "to-identity-physical-alias-disposition",
        "to-identity-alias-physical-mixed",
        "to-identity-physical-physical-borrowed",
        "to-identity-physical-physical-removed",
        "to-identity-absolute-link-structured",
        "to-identity-absolute-hardlink-disposition",
        "to-identity-none-relative-own",
        "to-identity-relative-absolute-distinct",
        "to-identity-relative-absolute-removed",
        "to-identity-absolute-hardbare-baretop",
        "to-identity-absolute-hardbare-bareresult",
        "to-identity-absolute-hardbare-barefirst",
        "to-identity-absolute-hardbare-barelast",
        "to-identity-none-hardbare-bareown",
        "to-identity-none-hardbare-bareownonly",
        "to-identity-absolute-relative-opaque",
        "to-identity-absolute-relative-distincttext",
        "to-identity-physical-equivalent-missingleaf",
        "to-identity-equivalent-physical-missingleaf",
        "to-identity-physical-equivalent-missingparent",
        "to-identity-equivalent-physical-missingparent",
        "to-identity-physical-equivalent-distinctmissing",
        "to-identity-physical-equivalent-distinctparent",
        "so-later",
        "so-unproved",
        "so-foreign-target",
    ],
)
def test_current_context_keeps_factual_support_on_original_action(
    current_action, tmp_path_factory, monkeypatch, case
):
    from test_adaptive_roles_unit import author_references, slot_claim
    from test_adaptive_squad_unit import basis

    f = current_action
    owned = case.startswith("to-owned-")
    identity_case = case.startswith("to-identity-")
    if (
        case
        in {
            "non-author-to",
            "author-to",
            "to-other-attempt",
            "to-other-target",
            "to-missing-assignment",
            "to-unsettled",
            "to-unknown-path",
            "to-unknown-creator",
            "to-execution-open",
            "to-descendants-open",
        }
        or owned
        or identity_case
        or case.startswith("to-borrowed-")
    ):
        node = "assess-epic-plan"
        f.observation = f.observe(node)
        f.placement(node).pop("evidence_from")
        target = f.assignment["target"]
        target["procedure_plan"]["due_operations"] = {node: ["goal-evaluator"]}
        f.slot(node, "Epic Evaluator", "epic-plan", "verification")
        target["authors"] = ["delivery-author"]
        target["plan"] = "affected-plan"
        refs = author_references(
            f.repository,
            {**f.assignment, "target": {"squad": {"authors": target["authors"]}}},
        )
        target["role_evidence"][node].update(
            original_authors=refs, peer_views_withheld=True
        )
        consumer = execution.current_consumer(f.assignment, f.observation, "epic-plan")
        source = {
            **consumer,
            "scope": "facts",
            "producer": "support-to",
            "item_id": "executor-handoff",
            "value_digest": sha256(b"ordinary original"),
            "work": execution.work_identity(f.assignment),
            "target": "foreign-plan" if case == "to-other-target" else "affected-plan",
        }
        if case == "to-other-attempt":
            source["attempt_id"] = "unrelated-attempt"
        report = ordinary_original(source)
        report["work"]["display_role"] = "Task Operator"
        report["target"] = {"plan": source["target"]}
        report["native"].update(
            route="native",
            runtime_session="runtime-delivery-author"
            if case == "author-to"
            else "runtime-support-to",
        )
        report.update(
            changed_artifacts=[],
            results=[
                {"fact": "Reproduced the current issue", "evidence": ["original"]}
            ],
        )
        report["assignment"]["work"] = copy.deepcopy(report["work"])
        report["assignment"]["target"] = copy.deepcopy(report["target"])
        issued = copy.deepcopy(report["assignment"])
        if case == "to-missing-assignment":
            report.pop("assignment")
        if case == "to-unsettled":
            report["settlement"].pop("outputs")
        if case in {"to-execution-open", "to-descendants-open"}:
            field = (
                "execution_settled"
                if case == "to-execution-open"
                else "descendants_settled"
            )
            report["settlement"][field] = False
        borrowed = []
        external_grants = []
        if identity_case:
            pin_form, report_form, claim = case.removeprefix("to-identity-").split("-")
            root = f.repository
            if {pin_form, report_form} & {"physical", "alias", "equivalent"}:
                root = tmp_path_factory.mktemp("task202-physical").resolve()
                root.chmod(0o700)
            output = root / "sample.json"
            data = b"{}"
            output.write_bytes(data)
            spellings = {
                "relative": output.name,
                "absolute": str(output),
                "physical": str(output),
                "dotted": "./" + output.name,
            }
            if "alias" in {pin_form, report_form}:
                alias = tmp_path_factory.mktemp("task202-alias") / "link"
                alias.symlink_to(root, target_is_directory=True)
                spellings["alias"] = str(alias / output.name)
            if report_form in {"link", "hardlink", "hardbare"}:
                link = root / "sibling.json"
                if report_form == "link":
                    link.symlink_to(output)
                else:
                    link.hardlink_to(output)
                spellings[report_form] = (
                    link.name if report_form == "hardbare" else str(link)
                )
            artifact = {
                "path": str(output),
                "bytes": len(data),
                "sha256": sha256(data),
                "media_type": "application/json",
            }
            pin_source = {**source, "producer": "delivery-author"}
            if root != f.repository:
                grant, _, _ = external_original(
                    f, output, data, pin_source, scope="epic-plan"
                )
                f.qualification.pop("selected_originals")
                external_grants.append(grant)
            if "equivalent" in {pin_form, report_form}:
                # Model two no-follow entry names opening the same directory.
                equivalent = root.with_name(root.name + "-equivalent")
                parent = root.parent.stat()
                real_open = os.open
                walked_equivalent = []

                def open_equivalent(path, flags, mode=0o777, *, dir_fd=None):
                    if path == equivalent.name and dir_fd is not None:
                        opened_parent = os.fstat(dir_fd)
                        assert (opened_parent.st_dev, opened_parent.st_ino) == (
                            parent.st_dev,
                            parent.st_ino,
                        )
                        assert flags & os.O_NOFOLLOW and flags & os.O_DIRECTORY
                        walked_equivalent.append(path)
                        path = root.name
                    return real_open(path, flags, mode, dir_fd=dir_fd)

                monkeypatch.setattr(execution.os, "open", open_equivalent)
                monkeypatch.setattr(
                    execution,
                    "read_external_original",
                    lambda *args: pytest.fail("Factual identity opened external bytes"),
                )
                original_tail = Path("retained-parent") / output.name
                claimed_tail = original_tail
                if claim == "distinctmissing":
                    claimed_tail = original_tail.with_name("different.json")
                if claim == "distinctparent":
                    claimed_tail = Path("different-parent") / output.name
                for tail in {original_tail, claimed_tail}:
                    historical = root / tail
                    historical.parent.mkdir(exist_ok=True)
                    historical.write_bytes(data)
                    historical.unlink()
                if claim == "missingparent":
                    (root / original_tail.parent).rmdir()
                roots = {"physical": root, "equivalent": equivalent}
                spellings[pin_form] = str(roots[pin_form] / original_tail)
                spellings[report_form] = str(roots[report_form] / claimed_tail)
                external_grants = [
                    {
                        **grant,
                        "root": {**grant["root"], "path": str(roots[form])},
                        "artifact": {**artifact, "path": spellings[form]},
                    }
                    for form in (pin_form, report_form)
                ]
                f.assignment["authority"]["external_evidence"] = external_grants
            if pin_form != "none":
                borrowed.append(
                    {
                        "source": pin_source,
                        "artifact": {**artifact, "path": spellings[pin_form]},
                    }
                )
            path = spellings[report_form]
            if claim in {"distinct", "removed"}:
                directory = root / "own"
                directory.mkdir()
                own_file = directory / output.name
                own_file.write_bytes(data)
                path = str(own_file)
                if claim == "removed":
                    own_file.unlink()
                    directory.rmdir()
            fact = {**artifact, "path": path, "creator": source["producer"]}
            if claim in {
                "borrowed",
                "bare",
                "baretop",
                "bareresult",
                "barefirst",
                "barelast",
                "opaque",
                "distincttext",
            }:
                fact["creator"] = pin_source["producer"]
                report["evidence"].append(
                    {**fact, "path": spellings[pin_form]}
                    if claim == "borrowed"
                    else path
                )
                if claim == "bare":
                    fact["path"] = spellings[pin_form]
                if claim not in {"borrowed", "bare"}:
                    fact["path"] = spellings[pin_form]
                    report["evidence"].pop()
                    if claim == "baretop":
                        report["evidence"].append(path)
                    elif claim == "bareresult":
                        report["evidence"].append(fact)
                        fact = path
                    elif claim == "barefirst":
                        report["evidence"].extend([path, fact])
                    elif claim == "barelast":
                        report["evidence"].extend([fact, path])
                    elif claim == "opaque":
                        report["evidence"].extend(["An unbound observation"] * 2)
                    else:
                        distinct = root / "different.json"
                        distinct.write_bytes(data)
                        report["evidence"].extend([distinct.name] * 2)
            else:
                removed = claim in {
                    "removed",
                    "missingleaf",
                    "missingparent",
                    "distinctmissing",
                    "distinctparent",
                }
                report["settlement"]["outputs"] = [
                    {
                        "path": str(output)
                        if claim in {"own", "bareown", "bareownonly"}
                        else path,
                        "creator": source["producer"],
                        "disposition": "removed" if removed else "retained",
                        "consumers_settled": True,
                        "creator_settled": True,
                        "consumer": "Coordinator",
                        "reason": "Facts remain available",
                        "retention_end": "After current assessment",
                    }
                ]
                if claim in {"mixed", "own"}:
                    report["evidence"].append(path)
                if claim == "disposition":
                    fact = "Independent observation"
                if claim == "bareown":
                    report["evidence"].append(path)
                    fact["path"] = str(output)
                if claim == "bareownonly":
                    fact = path
            report["results"][0]["evidence"] = [fact]
        elif (
            case
            in {
                "to-unknown-path",
                "to-unknown-creator",
            }
            or owned
            or case.startswith("to-borrowed-")
        ):
            output = f.repository / "sample-fact.txt"
            output.write_text("Observed original fact")
            data = output.read_bytes()
            evidence_path = (
                str(output.relative_to(f.repository))
                if case.startswith("to-borrowed-relative-")
                or case == "to-owned-borrowed-disposition-only"
                else str(output)
            )
            artifact = {
                "path": evidence_path,
                "bytes": len(data),
                "sha256": sha256(data),
                "media_type": "text/plain",
            }
            if case == "to-unknown-path":
                fact = str(output)
            elif case == "to-unknown-creator":
                fact = {"path": str(output)}
            elif owned:
                fact = {**artifact, "creator": source["producer"]}
                if case not in {
                    "to-owned-borrowed-structured-only",
                    "to-owned-borrowed-disposition-only",
                }:
                    report["evidence"].append(evidence_path)
                report["settlement"]["outputs"] = [
                    {
                        "path": evidence_path,
                        "creator": source["producer"],
                        "disposition": "retained",
                        "consumers_settled": True,
                        "creator_settled": True,
                        "consumer": "Coordinator",
                        "reason": "Facts remain available",
                        "retention_end": "After current assessment",
                    }
                ]
                if case != "to-owned-settled":
                    pinned_source = {**source, "producer": "delivery-author"}
                    if case == "to-owned-other-work-pin":
                        pinned_source["work"] = {**source["work"], "task": "other-task"}
                    elif case == "to-owned-other-target-pin":
                        pinned_source["target"] = "other-plan"
                    elif case == "to-owned-same-producer-pin":
                        pinned_source["producer"] = source["producer"]
                    borrowed.append({"source": pinned_source, "artifact": artifact})
                if case == "to-owned-borrowed-disposition-only":
                    fact = "Independent observation"
            else:
                fact = {**artifact, "creator": "delivery-author"}
                if case != "to-borrowed-unproved":
                    borrowed.append(
                        {
                            "source": {**source, "producer": "delivery-author"},
                            "artifact": artifact,
                        }
                    )
                if case == "to-borrowed-relative-verified":
                    report["evidence"].append(f"{evidence_path} is described here")
                elif case == "to-borrowed-relative-bare-only":
                    fact = evidence_path
                elif case not in {"to-borrowed-verified", "to-borrowed-unproved"}:
                    repeated = fact.copy()
                    if case == "to-borrowed-conflicting-digest":
                        repeated["sha256"] = sha256(b"conflicting claim")
                    if case == "to-borrowed-conflicting-bytes":
                        repeated["bytes"] += 1
                    if case == "to-borrowed-unknown-creator":
                        repeated.pop("creator")
                    if case == "to-borrowed-conflicting-creator":
                        repeated["creator"] = "unrelated-creator"
                    if case.endswith("-bare-first"):
                        repeated = evidence_path
                    if case.endswith("-bare-last"):
                        fact = evidence_path
                    report["evidence"].append(repeated)
            report["results"][0]["evidence"] = [fact]
        raw = json.dumps(report).encode()
        path = f.repository / "non-author-facts.json"
        path.write_bytes(raw)
        f.qualification["current_action_checkpoint"] = {
            "external_evidence": external_grants,
            "originals": [
                {
                    "source": source,
                    "support_for": consumer,
                    "assignment": issued,
                    "artifact": {
                        "path": str(path),
                        "media_type": "application/json",
                        "sha256": sha256(raw),
                        "bytes": len(raw),
                    },
                },
                *borrowed,
            ],
        }
        if case not in {
            "non-author-to",
            "to-owned-settled",
            "to-owned-other-work-pin",
            "to-owned-other-target-pin",
            "to-owned-same-producer-pin",
            "to-borrowed-verified",
            "to-borrowed-repeated",
            "to-borrowed-relative-verified",
            "to-borrowed-relative-repeated",
            "to-identity-relative-absolute-borrowed",
            "to-identity-absolute-relative-borrowed",
            "to-identity-physical-physical-borrowed",
            "to-identity-physical-physical-removed",
            "to-identity-none-relative-own",
            "to-identity-relative-absolute-distinct",
            "to-identity-relative-absolute-removed",
            "to-identity-none-hardbare-bareown",
            "to-identity-absolute-relative-opaque",
            "to-identity-absolute-relative-distincttext",
            "to-identity-physical-equivalent-distinctmissing",
            "to-identity-physical-equivalent-distinctparent",
        }:
            with pytest.raises(BundleError, match="support .*|original assignment"):
                f.consume()
        else:
            output = f.consume()["dispatch"]
            assert output["procedure"]["phase_skills"] == ["goal-evaluator"]
            [facts] = output["target"]["current_evidence"]["factual_originals"]
            assert json.loads(facts["body"]) == report
        if identity_case and "equivalent" in {pin_form, report_form}:
            assert walked_equivalent
        return
    _, new_assignment, _ = basis.__wrapped__(f.repository)
    f.assignment.clear()
    f.assignment.update(new_assignment)
    f.binding["entrypoints"] = ["epic-squad"]
    node = "deliver-work"
    f.observation = f.observe(node)
    f.placement(node).pop("evidence_from")
    plan = f.assignment["target"]["procedure_plan"]
    plan["due_operations"] = {node: ["document-update"]}
    delivery = role_slot("owner", "Task Operator", "implementation", "delivery")
    support = role_slot("support", "Support Operator", "facts", "factual-support")
    f.binding["nodes"][node]["role_slots"] = [delivery, support]
    support_actor = slot_claim(f.assignment, support, "factual")
    evidence = {
        "instances": {
            "owner": [slot_claim(f.assignment, delivery, "delivery")],
            "support": [support_actor],
        },
        "required_support": ["support"],
    }
    f.assignment["target"]["role_evidence"] = {node: evidence}
    original = next(
        row
        for row in f.consume()["dispatches"]
        if row["work"]["display_role"] == "Support Operator"
    )
    assert original["procedure"]["phase_skills"] == []
    output_path = str(f.repository / "fact.txt")
    fact = {"path": output_path, "creator": "factual"}
    report = {
        "schema": "aquarium.executor-handoff/v3",
        "assignment": original,
        **{key: original[key] for key in ("work", "target", "procedure", "authority")},
        "native": support_actor["observation"],
        "changed_artifacts": [],
        "results": [{"fact": "Same-action reproduction", "evidence": [fact]}],
        "gaps": [],
        "evidence": [fact],
        "deliverables": ["facts"],
        "next_owner": "Coordinator",
        "settlement": {
            "outputs": [
                {
                    "path": output_path,
                    "creator": "factual",
                    "disposition": "removed",
                    "creator_settled": True,
                    "consumers_settled": case != "open",
                }
            ]
        },
    }
    if case == "verdict":
        report["verdict"] = "pass"
    elif case == "wrong-attempt":
        other = copy.deepcopy(report["procedure"])
        other["native"]["current"]["attempt"]["attempt_id"] = "different"
        report["procedure"] = other
    elif case == "same-author":
        support_actor["expected"]["runtime_session"] = "runtime-delivery"
        support_actor["observation"]["runtime_session"] = "runtime-delivery"
    if case in {"so-later", "so-unproved", "so-foreign-target"}:
        f.observation = f.observe(node, revision=31)
        if case == "so-foreign-target":
            f.assignment["target"]["squad"]["candidate"] = "different-candidate"
        if case != "so-unproved":
            evidence["support_originals"] = {
                "support": {
                    "assignment": original,
                    "applicability": {
                        "status": "preserved",
                        "before_revision": 30,
                        "current_revision": 31,
                        "target": "candidate1",
                        "report_sha256": sha256(execution.canonical_json(report)),
                    },
                }
            }
    evidence["support_reports"] = {"support": report}
    if case in {
        "verdict",
        "wrong-attempt",
        "same-author",
        "so-unproved",
        "so-foreign-target",
    }:
        with pytest.raises(BundleError):
            f.consume()
        return
    dispatched = f.consume()["dispatches"]
    assert all(row["work"]["display_role"] != "Support Operator" for row in dispatched)
    delivery_context = next(
        row["target"]["current_evidence"]
        for row in dispatched
        if row["work"]["display_role"] == "Task Operator"
    )
    assert delivery_context["support"]["support"]["status"] == (
        "open" if case == "open" else "settled"
    )
    assert delivery_context["support"]["support"]["report"] == report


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
    ],
)
def test_handler_hosts_scoped_ee_with_actual_role_and_operation(tmp_path, case):
    from adaptive_definitions import ASSETS
    from test_adaptive_roles_unit import slot_claim

    package = ASSETS / "adaptive/reusable/epic-handler-goal.binding.json"
    binding = execution.parse_definition(package.read_bytes())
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
            {"hosted_review": hosted},
            delivery,
        )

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
    current_action, monkeypatch, mode
):
    import yaml
    from adaptive_definitions import ASSETS

    f = current_action
    reusable = ASSETS / "adaptive/reusable"
    f.binding.clear()
    f.binding.update(
        execution.parse_definition(
            (reusable / "epic-handler-goal.binding.json").read_bytes()
        )
    )
    f.document.clear()
    f.document.update(
        yaml.safe_load((reusable / "epic-handler-goal.yaml").read_bytes())
    )
    plan = f.assignment["target"]["procedure_plan"]
    plan["due_operations"] = {"task-commit": ["task-commit"]}
    f.observation = f.observe("task-commit")
    monkeypatch.setattr(execution, "read_current_values", lambda *args: [])
    monkeypatch.setattr(
        execution, "handler_control", lambda *args: {"status": "verified", "mode": mode}
    )
    calls = []

    def discover(*args, **kwargs):
        calls.append(kwargs)
        return ["task-commit"]

    monkeypatch.setattr(execution, "capability_skills", discover)
    result = f.consume()
    assert result["status"] == "coordinator-owned"
    if mode == "new-commit":
        assert calls == [{"due_operations": ["task-commit"]}]
        assert result["phase_skills"] == ["task-commit"]
    else:
        assert calls == []
        assert result["phase_skills"] == []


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
        "not-applicable",
        "missing",
        "stale",
        "failed",
        "omitted-author",
        "missing-authors",
        "wrong-candidate",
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
    route = case if case in {"reuse", "not-applicable"} else "review"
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
    receipt = a6_original(
        tmp_path,
        "rendered.json",
        {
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
        }
        else route
    ), result
    if case == "review":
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
def packaged_verification_basis(current_action):
    import yaml
    from adaptive_definitions import ASSETS

    fixture = current_action
    package = ASSETS / "adaptive/reusable"
    fixture.binding.clear()
    fixture.binding.update(
        execution.parse_definition(
            (package / "epic-handler-goal.binding.json").read_bytes()
        )
    )
    fixture.document.clear()
    fixture.document.update(
        yaml.safe_load((package / "epic-handler-goal.yaml").read_bytes())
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
    packaged_verification_basis, case
):
    f = packaged_verification_basis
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
            f.consume()
        return
    result = f.consume()
    assert result["status"] == "dispatch-ready"
    assert result["dispatch"]["target"]["handler_goal"] == {
        "status": "candidate-current",
        "candidate-state": "candidate",
        "producer": "task-implement",
    }
    assert result["dispatch"]["authority"]["effects"] == []
    assert not result["dispatch"]["procedure"]["phase_skills"]


@pytest.mark.parametrize("case", ["matching", "copied-artifact", "wrong-attempt"])
def test_a8_packaged_handler_affected_postcommit_reentry_pages_native_producer(
    packaged_verification_basis, monkeypatch, case
):
    f = packaged_verification_basis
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
        result = f.consume()
        assert result["status"] == "dispatch-ready"
        assert result["dispatch"]["target"]["handler_goal"] == {
            "status": "candidate-current",
            "candidate-state": "candidate",
            "producer": producer,
            "target": source["target"],
        }
        assert result["dispatch"]["authority"]["effects"] == []
        assert "task-commit" not in result["dispatch"]["procedure"]["phase_skills"]
        assert ("merge-base", "--is-ancestor", commit, commit) in read_calls
        assert ("rev-parse", commit + "^{tree}") in read_calls
    else:
        with pytest.raises(
            BundleError,
            match="Native artifact differs|exact retained original candidate",
        ):
            f.consume()
        assert not read_calls
    assert page in f.calls


@pytest.mark.parametrize(
    "origin", ["task-correction-decision", "task-recovery-decision"]
)
@pytest.mark.parametrize("case", ["exact", "wrong-target", "substituted-artifact"])
def test_a9_packaged_verification_uses_the_exact_corrected_original(
    packaged_verification_basis, origin, case
):
    f = packaged_verification_basis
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
            f.consume()
        return
    result = f.consume()
    assert result["status"] == "dispatch-ready"
    dispatch = result["dispatch"]
    assert dispatch["authority"]["effects"] == []
    assert dispatch["target"]["handler_goal"] == {
        "status": "candidate-current",
        "candidate-state": "candidate",
        "producer": producer,
        "target": target_b,
    }
    evidence = dispatch["target"]["current_evidence"]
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
    packaged_verification_basis, case
):
    f = packaged_verification_basis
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
            f.consume()
        return
    result = f.consume()
    if case == "candidate":
        assert result["status"] == "dispatch-ready"
        dispatch = result["dispatch"]
        assert dispatch["target"]["handler_goal"] == {
            "status": "candidate-current",
            "candidate-state": "candidate",
            "producer": producer,
        }
        evidence = dispatch["target"]["current_evidence"]
        assert "failure" not in evidence
        assert dispatch["authority"]["effects"] == []
    else:
        assert result["status"] == "coordinator-owned"
        assert result["dispatch"] is None and not result["phase_skills"]
        assert result["handler_goal"] == {
            "status": "no-candidate",
            "candidate-state": "no-candidate",
            "check-state": "not-designed-not-run",
            "producer": producer,
        }
        evidence = result["current_evidence"]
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
