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
    )

    fixture.observation = observe("baseline")

    def retained(*args, **kwargs):
        return {
            "binding": binding,
            "source": yaml.safe_dump(document),
            "bundle_id": getattr(fixture, "bundle_id", "fixture"),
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

    def consume(**kwargs):
        return execution.execution_context(
            tmp_path,
            roots=["definitions"],
            entrypoint=binding["entrypoints"][0],
            qualification=qualification,
            client=SimpleNamespace(repository=tmp_path, health=health, read=read),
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
        "tagged-author",
        "tagged-author-missing-proof",
        "tagged-author-foreign-proof",
        "tagged-author-bad-settlement",
    ],
)
def test_handler_hosts_scoped_ee_with_actual_role_and_operation(tmp_path, case):
    import adaptive_roles as roles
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
            "t232-foreign": herdr_actor("herdr-core"),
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


@pytest.fixture
def packaged_handler_validation(current_action):
    import yaml
    from adaptive_definitions import ASSETS

    f = current_action
    package = ASSETS / "adaptive/reusable"
    f.binding.clear()
    f.binding.update(
        json.loads((package / "epic-handler-validation.binding.json").read_bytes())
    )
    f.document.clear()
    f.document.update(
        yaml.safe_load((package / "epic-handler-validation.yaml").read_bytes())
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


@pytest.mark.parametrize(
    "case", ["first", "changed-goal", "direct-manual", "reactivated"]
)
def test_packaged_handler_validation_initial_context_and_direct_bypass(
    packaged_handler_validation, case
):
    f = packaged_handler_validation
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
        with pytest.raises(
            BundleError, match="native goal revision|direct native rework"
        ):
            f.consume()
        return
    result = f.consume()
    assert result["status"] == "coordinator-owned"
    assert result["mutation_templates"] == []
    assert result["dispatch"] is None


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
    packaged_handler_validation, fault
):
    import subprocess

    f = packaged_handler_validation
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
    validation_observe(f, "epic-context")
    if fault:
        with pytest.raises(
            BundleError,
            match="unfinished|differs from the exact Git commit|distinct Git commits|Git trailers differ",
        ):
            f.consume()
    else:
        result = f.consume()
        assert result["handler_validation"]["status"] == "verified-member-roster"
        assert result["dispatch"] is None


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
def test_packaged_handler_validation_manual_proof_reentry(
    packaged_handler_validation, source, fault
):
    f = packaged_handler_validation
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
    if fault == "terminal":
        released_terminal = f.native_reads["status", "--verbose"][1]
        released_terminal["session"].update(lifecycle="completed", revision=38)
        released_terminal["current"] = None
        f.observation["status"]["session"] = released_terminal["session"]
        f.observation["status"]["current"] = None
        f.observation["guidance"] = None
        final = f.consume()
        assert final["status"] == "terminal-resolved" and final["dispatch"] is None
        return
    if fault not in {None, "uncertain", "ready", "completed-parent"}:
        with pytest.raises(
            BundleError,
            match="earlier exact CO|one native transition|original parent|not visited|verified earlier proof defect|stale native references|bare rework response|settled released native receipt",
        ):
            f.consume()
        return
    current = f.consume()
    assert current["dispatch"] is None and current["phase_skills"] == []
    assert current["handler_validation"]["status"] == (
        {"uncertain": "recover-original", "ready": "manual-rework-ready"}.get(
            fault, "basis-required"
        )
    )
    assert current["mutation_templates"] == []
    if completed:
        assert current["handler_validation"]["boundary"] == "completed"


@pytest.mark.parametrize(
    "cause,accepted",
    [("proof-blocked", True), ("no-grant", False), ("not-applicable", False)],
)
def test_packaged_handler_validation_uses_typed_stop_cause(
    packaged_handler_validation, cause, accepted
):
    f = packaged_handler_validation
    node = "epic-master-decision"
    source = "epic-master-acceptance"
    validation_observe(f, node, verification_trace(4, source, f"{source}-attempt"))
    for name, value in {
        "master-state": "declined",
        "grant-kind": "none",
        "grant-status": "not-due",
        "closeout-effect": "no-change",
    }.items():
        f.select("epic-master-acceptance", name, "choice", value)
    proof = next(
        item
        for item in f.document["node_definitions"]["epic-master-acceptance"]["items"]
        if item["id"] == "accepted-closeout-readiness"
    )
    f.select(
        "epic-master-acceptance",
        "accepted-closeout-readiness",
        "check_result",
        {
            "outcome": "fail",
            "operation_id": proof["operation_id"],
            "operation_digest": proof["operation_digest"],
        },
    )
    f.qualification["current_action_checkpoint"] = {
        "validation_decision": {
            "option": "grant-blocked",
            "stop-kind": cause,
            "reason": "Master declined this proposal",
        }
    }
    a5_validation_completed(f, source, {"proposal": {"closeout-effect": "no-change"}})
    if not accepted:
        with pytest.raises(BundleError, match="typed stop cause"):
            f.consume()
        return
    assert f.consume()["handler_validation"]["stop-kind"] == "proof-blocked"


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


def validation_forward(
    f,
    node,
    option,
    target,
    *,
    cause="not-applicable",
    wrapped=False,
    item=True,
    next_attempt="current",
    revision=29,
    effect="advance",
    session_id="workflow",
    attempt_id=None,
    sequence=None,
    recorded_at=None,
    references=(),
):
    attempt = attempt_id or f"{node}-attempt"
    decision_request = {
        "workspace_uuid": "workspace",
        "session_id": session_id,
        "session_revision": revision,
        "attempt_id": attempt,
        "goal_revision": 1,
        "idempotency_key": attempt,
        "reason": "Exact checked choice",
        "option_id": option,
    }
    record = {
        "session_id": session_id,
        "session_revision": revision + 1,
        "procedure_digest": f.binding["procedure"]["digest"],
        "goal_revision": 1,
        "graph_node_id": node,
        "attempt_id": attempt,
        "actor": None,
        "reason": decision_request["reason"],
        "option_id": option,
        "effect": effect,
        "target_graph_node_id": target,
        "trace_sequence": sequence if sequence is not None else revision - 20,
    }
    if recorded_at is not None:
        record["recorded_at"] = recorded_at
    if references:
        record["references"] = list(references)
    result = {
        **record,
        "schema": "podway.decision-result/v2",
        "revision": revision + 1,
        "target_attempt_id": next_attempt,
        "record": record,
    }
    reservation = validation_native_receipt(
        f,
        "session.decide",
        decision_request,
        {key: decision_request.get(key) for key in ("actor", "reason", "option_id")},
        result,
        attempt,
        wrap=wrapped,
    )
    if item:
        chosen = {
            "item_id": "stop-kind",
            "expected_item_revision": 0,
            "record": {"type": "choice", "value": cause},
        }
        item_request = {
            "schema": "podway.item-record-many-input/v1",
            "workspace_uuid": "workspace",
            "session_id": session_id,
            "session_revision": revision - 1,
            "attempt_id": attempt,
            "idempotency_key": f"{attempt}-record",
            "operations": [chosen],
        }
        item_result = {
            "schema": "podway.item-record-many-result/v2",
            "changed": True,
            "graph_node_id": node,
            "attempt_id": attempt,
            "attempt_number": 1,
            "revision": revision,
            "items": [
                {
                    "item_id": "stop-kind",
                    "expected_item_revision": 0,
                    "changed": True,
                    "item_revision": 1,
                    "value_digest": execution.native_value_digest("choice", cause),
                }
            ],
        }
        reservation["items"] = validation_native_receipt(
            f,
            "item.record_many",
            item_request,
            {"operations": [chosen]},
            item_result,
            item_request["idempotency_key"],
            wrap=wrapped,
        )
    f.qualification.setdefault("current_action_checkpoint", {}).setdefault(
        "validation_decisions", {}
    )[next_attempt] = reservation
    return record


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "pending-record",
        "wrong-kind",
        "wrong-acceptance",
        "dirty",
        "bypass",
        "wrong-cause",
    ],
)
def test_packaged_handler_validation_clean_closeout_exposes_no_commit(
    packaged_handler_validation, monkeypatch, fault
):
    f = packaged_handler_validation
    target = f.assignment["target"]["candidate"]
    base, tree = "a" * 40, "b" * 40
    proposal = {
        "closeout-effect": "no-change",
        "target": target,
        "base": base,
        "paths": [],
        "changes": {},
        "due_records": ["record"] if fault == "pending-record" else [],
        "pending_effects": [],
    }
    approval = {
        "source": "user",
        "decision": "accepted",
        "reference": "actual-user-decision",
        "work": execution.work_identity(f.assignment),
        "target": target,
        "proposal_sha256": sha256(execution.canonical_json(proposal)),
    }
    if fault == "wrong-acceptance":
        approval["proposal_sha256"] = "sha256:" + "f" * 64
    f.assignment["authority"]["user_directions"] = [approval]
    packet = {
        "proposal": proposal,
        "acceptance": approval,
        "snapshot": {"target": target, "base": base, "changes": {}},
        "retained_commit": base,
        "retained_tree": tree,
        "grant": {"id": "copied-grant"} if fault == "wrong-kind" else None,
    }
    decision = validation_forward(
        f,
        "epic-record-decision",
        "current",
        "epic-closeout-commit",
        wrapped=True,
        cause="proof-blocked" if fault == "wrong-cause" else "not-applicable",
    )
    validation_observe(f, "epic-closeout-commit", decisions=(decision,))
    if fault == "bypass":
        del f.qualification["current_action_checkpoint"]["validation_decisions"]
    select_validation_original(f, "epic-record-check", packet)
    select_validation_original(f, "epic-master-acceptance", packet)
    f.select("epic-record-check", "closeout-effect", "choice", "no-change")
    f.select("epic-record-check", "grant-kind", "choice", "none")
    f.select("epic-record-check", "grant-status", "choice", "not-due")
    select_validation_check(f, "epic-record-check", "current-closeout-readiness")

    def readonly_git(repository, *args):
        assert repository == f.repository
        if args[:2] == ("rev-parse", "--verify"):
            return base.encode()
        if args[0] == "rev-parse":
            return tree.encode()
        assert args[0] == "status"
        return b"?? extra\0" if fault == "dirty" else b""

    monkeypatch.setattr(execution, "handler_git", readonly_git)
    if fault is not None:
        with pytest.raises(BundleError):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["mode"] == "no-change"
    assert result["dispatch"] is None and result["phase_skills"] == []
    assert "commit_grants" not in result["authority"]


@pytest.mark.parametrize(
    "mode", ["new", "settled", "uncertain", "wrong-hook", "wrong-grant", "changed-mode"]
)
def test_packaged_handler_validation_applied_claim_and_commit_consumption(
    packaged_handler_validation, monkeypatch, mode
):
    f = packaged_handler_validation
    target, path = f.assignment["target"]["candidate"], "record.md"
    base, commit, tree = "a" * 40, "c" * 40, "b" * 40
    before, after = sha256(b"Old record\n"), sha256(b"New record\n")
    changes = {
        path: {
            "before": before,
            "after": after,
            "before_mode": "100644",
            "after_mode": "100644",
        }
    }
    proposal = {
        "closeout-effect": "records-due",
        "target": target,
        "base": base,
        "paths": [path],
        "changes": changes,
    }
    acceptance = {
        "source": "user",
        "decision": "accepted",
        "reference": "actual-user-decision",
        "work": execution.work_identity(f.assignment),
        "target": target,
        "proposal_sha256": sha256(execution.canonical_json(proposal)),
    }
    grant = {
        "id": "conditional",
        "kind": "conditional-closeout",
        "target": target,
        "paths": [path],
        "consumed": False,
        "epic": f.assignment["work"]["epic"],
        "owner": f.assignment["work"]["workflow_owner"],
    }
    snapshot = {"target": target, "base": base, "changes": changes}
    packet = {
        "proposal": proposal,
        "acceptance": acceptance,
        "snapshot": snapshot,
        "grant": grant,
    }
    settled = mode in {"settled", "wrong-hook"}
    f.assignment["authority"]["user_directions"] = [acceptance]
    consumed = {**grant, "consumed": True, "consumed_by": "commit-operation"}
    f.assignment["authority"]["commit_grants"] = [
        consumed if settled or mode == "wrong-grant" else grant
    ]
    node = "epic-closeout-commit"
    decision = validation_forward(f, "epic-record-decision", "current", node)
    validation_observe(f, node, decisions=(decision,))
    select_validation_original(f, "epic-record-check", packet)
    select_validation_original(f, "epic-master-acceptance", packet)
    select_validation_original(f, "epic-record-check", grant, "grant-reference")
    for name, value in {
        "closeout-effect": "records-due",
        "grant-kind": "conditional-closeout",
        "grant-status": "unused-applicable",
    }.items():
        f.select("epic-record-check", name, "choice", value)
    select_validation_check(f, "epic-record-check", "current-closeout-readiness")
    row = {
        "kind": "commit",
        "subject": grant["id"],
        "session_id": "workflow",
        "goal_revision": 1,
        "placement": node,
        "attempt_id": "current",
        "observed_revision": 30,
        "state": "uncertain"
        if mode == "uncertain"
        else "settled-verified"
        if settled
        else "not-submitted",
    }
    if settled:
        receipt = {
            "grant": grant["id"],
            "commit": commit,
            "parent": base,
            "tree": tree,
            "paths": [path],
            "operation": "commit-operation",
            "effect_verified": True,
            "acceptance_sha256": sha256(execution.canonical_json(acceptance)),
        }
        original = {
            **packet,
            "grant": consumed,
            "original_commit": receipt,
            "snapshot": {
                **snapshot,
                "commit": commit,
                "tree": tree,
                "residue_sha256": sha256(b""),
            },
        }
        request = a6_original(
            f.repository, "validation-commit-request", {"reference": "commit-operation"}
        )
        row.update(
            operation="commit-operation",
            request=request,
            result=a6_original(
                f.repository,
                "validation-commit-result",
                {
                    "reference": "commit-operation",
                    "request_sha256": request["sha256"],
                    "settled": True,
                    "commit_resolution": original,
                },
            ),
        )
    f.qualification["current_action_checkpoint"]["handler_operations"] = [row]
    (f.repository / path).write_bytes(b"New record\n")
    if mode == "changed-mode":
        (f.repository / path).chmod(0o755)

    def readonly_git(repository, *args):
        assert repository == f.repository
        match args[0]:
            case "rev-parse":
                if args[-1].endswith("^{tree}"):
                    return ("d" * 40 if mode == "wrong-hook" else tree).encode()
                return (commit if settled else base).encode()
            case "status":
                return b"" if settled else b" M record.md\0"
            case "rev-list":
                return f"{commit} {base}".encode()
            case "diff-tree":
                return b"record.md\0"
            case "--literal-pathspecs":
                return f"100644 blob {'before' if args[3] == base else 'after'}\trecord.md\0".encode()
            case "cat-file":
                return b"Old record\n" if args[-1] == "before" else b"New record\n"
            case _:
                pytest.fail(f"unexpected Git operation {args}")

    monkeypatch.setattr(execution, "handler_git", readonly_git)
    if mode in {"wrong-hook", "wrong-grant", "changed-mode"}:
        with pytest.raises(BundleError):
            f.consume()
        return
    result = f.consume()
    assert (
        result["handler_validation"]["status"]
        == {
            "new": "new-commit",
            "settled": "verified-existing",
            "uncertain": "recover-original",
        }[mode]
    )
    assert result["phase_skills"] == (["task-commit"] if mode == "new" else [])
    assert ("commit_grants" in result["authority"]) == (mode == "new")
    assert result["dispatch"] is None


@pytest.mark.parametrize(
    "node,owner",
    [
        ("epic-focused-check", "epic-correct"),
        ("epic-correction-assessment", "epic-focused-check"),
        ("epic-correction-basis", "epic-correction-assessment"),
    ],
)
def test_packaged_handler_validation_no_candidate_uses_original_choice_port(
    packaged_handler_validation, node, owner
):
    f = packaged_handler_validation
    validation_observe(f, node)
    select_validation_original(
        f,
        "epic-correct",
        {
            "results": [{"candidate-state": "no-candidate"}],
            "settlement": {"execution_settled": True, "descendants_settled": True},
        },
    )
    f.select(owner, "candidate-state", "choice", "no-candidate")
    if node != "epic-focused-check":
        select_validation_original(
            f, "epic-focused-check", {"check_state": "not-designed-not-run"}
        )
    if node == "epic-correction-assessment":
        f.select("epic-focused-check", "check-state", "choice", "not-designed-not-run")
    if node == "epic-correction-basis":
        select_validation_original(
            f, "epic-correction-assessment", {"assessment_state": "unavailable"}
        )
        f.select(
            "epic-correction-assessment", "assessment-state", "choice", "unavailable"
        )
    result = f.consume()
    assert result["handler_validation"]["status"] == "no-candidate"
    assert result["handler_validation"]["check-state"] == "not-designed-not-run"
    assert result["dispatch"] is None and result["phase_skills"] == []


@pytest.mark.parametrize(
    "outcome,fault,settlement",
    [
        ("not_achieved", None, "proof"),
        ("superseded", None, "proof"),
        ("superseded", "wrong-authority", "proof"),
        ("not_achieved", "wrong-count", "proof"),
        ("achieved", "stopped", "proof"),
        ("achieved", None, "proof"),
        ("achieved", None, "companion"),
        ("achieved", None, "fresh"),
        ("achieved", "attachment", "fresh"),
        ("achieved", "attachment", "manual-ready"),
        ("achieved", "attachment", "manual-settled"),
        ("achieved", "intact-attachment", "manual-settled"),
        ("achieved", "wrong-count", "proof"),
        ("superseded", "wrong-producer", "proof"),
        ("not_achieved", None, "criteria-bare"),
        ("not_achieved", None, "criteria-wrapped"),
        ("superseded", None, "criteria-bare"),
        ("superseded", None, "criteria-wrapped"),
        ("not_achieved", None, "partial"),
        ("not_achieved", None, "multi-complete"),
        ("not_achieved", None, "fresh"),
        ("not_achieved", "stale-batch-fence", "fresh"),
        ("superseded", None, "partial"),
        ("not_achieved", "uncertain", "partial"),
        ("not_achieved", "mixed-mode", "partial"),
        ("not_achieved", "retry", "criteria-wrapped"),
    ],
)
def test_packaged_handler_validation_proof_decision_checks_lawful_disposition(
    packaged_handler_validation,
    monkeypatch,
    outcome,
    fault,
    settlement,
):
    f = packaged_handler_validation
    target = f.assignment["target"]["candidate"]
    work = execution.work_identity(f.assignment)
    proof = "epic-goal-proof-decision"
    node = (
        proof
        if settlement == "proof"
        else "epic-goal-commit-proof"
        if settlement == "companion"
        else "epic-goal-outcome"
    )
    origin = "epic-goal-assessment"
    boundary = "stopped" if fault == "stopped" else "completed"
    before = (
        "epic-stopped-basis" if boundary == "stopped" else "epic-postcommit-decision"
    )
    history = verification_trace(5, before, "boundary-attempt")
    decision = {
        "graph_node_id": before,
        "attempt_id": "boundary-attempt",
        "option_id": "applicable",
        "effect": "advance",
        "goal_revision": 1,
        "trace_sequence": 5,
        "target_graph_node_id": "epic-goal-basis",
        "references": [
            {
                "source_graph_node_id": "epic-postcommit",
                "state": "resolved",
                "source_attempt_id": "postcommit-original",
            }
        ],
    }
    decisions = (decision,) if boundary == "completed" else ()
    if node != proof:
        decisions = (
            validation_forward(
                f,
                proof,
                "verify-achieved" if outcome == "achieved" else "record-nonachievement",
                node,
                item=False,
                revision=26,
            ),
            *decisions,
        )
    validation_observe(f, node, history, decisions=decisions)
    base, tree = "a" * 40, "b" * 40
    proposal = {
        "closeout-effect": "no-change",
        "target": target,
        "base": base,
        "paths": [],
        "changes": {},
        "due_records": [],
        "pending_effects": [],
    }
    acceptance = {
        "source": "user",
        "decision": "accepted",
        "reference": "accepted-proposal",
        "work": work,
        "target": target,
        "proposal_sha256": sha256(execution.canonical_json(proposal)),
    }
    closeout = {
        "proposal": proposal,
        "acceptance": acceptance,
        "snapshot": {"target": target, "base": base, "changes": {}},
        "retained_commit": base,
        "retained_tree": tree,
    }
    basis = {
        "target": target,
        "boundary": boundary,
        "work": work,
        "goal_revision": 1,
        "closeout": closeout,
        "commit": None,
        "criterion_groups": {"current": [["affected", "whole"]]},
    }
    multi = settlement in {"partial", "multi-complete"}
    names = [f"criterion-{i:02}" for i in range(1, 18)] if multi else ["current"]
    if multi:
        basis["criterion_groups"] = {name: [[name, "whole"]] for name in names}
    basis_pin = select_validation_original(
        f, "epic-goal-basis", basis, "terminal-candidate-basis"
    )
    select_validation_original(f, "epic-goal-basis", basis)
    f.select("epic-goal-basis", "completion-boundary", "choice", boundary)
    producer = "unrelated" if fault == "wrong-producer" else "independent-ee"
    scope = "epic-goal-assessment"
    report = ordinary_original(
        {
            "placement": origin,
            "scope": scope,
            "producer": "independent-ee",
            "session_id": "workflow",
            "attempt_id": f"{origin}-attempt",
            "work": work,
            "target": target,
        },
        evaluator=True,
    )
    achieved = outcome == "achieved"
    report["findings"] = []
    report.update(
        verdict="pass" if achieved else "rework",
        checkpoint_result="pass" if achieved else "fail",
        criteria=[
            {
                "id": "affected",
                "state": "met" if achieved else "unmet",
                "basis": "Actual criterion result",
            }
        ],
        criterion_projection={
            "goal_revision": 1,
            "basis_sha256": basis_pin["sha256"],
            "outcome": outcome,
            "rows": [
                {
                    "criterion_id": "current",
                    "status": "not_applicable"
                    if outcome == "superseded"
                    else "satisfied"
                    if achieved
                    else "unsatisfied",
                    "reason": "Current independent judgment",
                    "evidence": [] if outcome == "superseded" else [origin],
                }
            ],
        },
    )
    if multi:
        model = report["criterion_projection"]["rows"][0]
        report["criterion_projection"]["rows"] = [
            {**model, "criterion_id": name} for name in names
        ]
        report["criteria"] = [
            {"id": name, "state": "unmet", "basis": "Actual retained assessment"}
            for name in names
        ]
        report["assignment"]["success_criteria"] = [name + ":whole" for name in names]
    report_pin = select_validation_original(
        f, origin, report, "evaluator-assessment", producer=producer, scope=scope
    )
    select_validation_original(
        f, origin, report, producer="independent-ee", scope=scope
    )
    f.select(origin, "goal-outcome", "choice", outcome)
    f.select(origin, "evaluator-verdict", "choice", report["verdict"])
    f.select(
        origin,
        "evaluator-unmet-criteria",
        "integer",
        (1 if achieved else 0)
        if fault == "wrong-count"
        else (0 if achieved else len(names)),
    )
    f.select(origin, "evaluator-unverified-criteria", "integer", 0)
    for field in (
        "native-criterion-projection",
        "boundary-authority-current",
        "evaluator-applicability",
    ):
        select_validation_check(f, origin, field)
    authority = {
        "source": "user",
        "recorded_by": "coordinator",
        "reference": "actual-disposition",
        "decision": "superseded"
        if outcome == "superseded"
        else "assessed-stop-and-handoff",
        "target": target,
        "work": work,
        "goal_revision": 1,
        "basis_sha256": basis_pin["sha256"],
        "report_sha256": report_pin["sha256"],
        "preserved_commit": None,
    }
    f.assignment["authority"]["user_directions"] = [acceptance, authority]
    f.qualification["current_action_checkpoint"]["root_user_authority"] = (
        {**authority, "reference": "copied-disposition"}
        if fault == "wrong-authority"
        else authority
    )
    if node != proof:
        f.select(
            proof,
            "disposition-kind",
            "choice",
            "not-applicable" if achieved else outcome.replace("_", "-"),
        )
        select_validation_check(f, proof, "disposition-authority")
        select_validation_check(f, proof, "root-proof-current")
        select_validation_original(
            f, proof, authority, "disposition-authority-reference"
        )
    if node == "epic-goal-outcome":
        if achieved:
            select_validation_original(
                f,
                "epic-goal-commit-proof",
                {
                    "basis_sha256": basis_pin["sha256"],
                    "report_sha256": sha256(b"another assessed report")
                    if fault == "attachment"
                    else report_pin["sha256"],
                    "preserved_commit": basis["commit"],
                },
                "verified-commit-proof",
            )
        projected = report["criterion_projection"]["rows"]
        recorded = copy.deepcopy(projected)
        if fault == "retry":
            recorded[0]["reason"] = "A genuinely settled bad copy of the reason"
        partition = (
            []
            if settlement in {"fresh", "manual-ready", "manual-settled"}
            else [recorded[:16], recorded[16:]]
            if settlement == "multi-complete"
            else [recorded[:16]]
        )
        assessed = {
            row["criterion_id"]: row["status"] for rows in partition for row in rows
        }
        f.observation["guidance"]["references"] = [
            {"state": "resolved", "source_graph_node_id": origin}
        ]
        f.observation["guidance"]["goal"] = {
            "revision": 1,
            "criteria": [
                {"criterion_id": name, "status": assessed.get(name, "unassessed")}
                for name in names
            ],
            **({"determined_outcome": outcome} if settlement != "partial" else {}),
        }
        f.observation["mutation_templates"].append(
            {
                "command": "goal.assess_criterion",
                "argv": [
                    "podway",
                    "goal",
                    "assess-criterion",
                    names[-1],
                    "--status",
                    "<status>",
                    "--reason",
                    "<reason>",
                ],
                "preconditions": {
                    "workspace_uuid": "workspace",
                    "session_id": "workflow",
                    "session_revision": 29 if fault == "stale-batch-fence" else 30,
                    "attempt_id": "current",
                    "goal_revision": 1,
                },
                "authority": "optimistic_concurrency_only",
                "idempotency_key_required": True,
                "requires_explicit_authorization": False,
            }
        )
        f.observation["guidance"].update(
            allowed_actions=[
                "goal.assess_criterion",
                "session.decide",
                "session.retry",
            ],
            suggestions=[
                {
                    "command": "goal.assess_criterion",
                    "argv": ["podway", "goal", "assess-criterion"],
                }
            ],
        )
        originals = []
        for index, rows in enumerate(partition):
            key = f"exact-assess-{index}"
            prior = 30 - len(partition) + index
            done = settlement != "partial" and index == len(partition) - 1
            request = {
                "schema": "podway.criterion-assessment-many-input/v1",
                "workspace_uuid": "workspace",
                "idempotency_key": key,
                "session_id": "workflow",
                "session_revision": prior,
                "attempt_id": "current",
                "goal_revision": 1,
                "actor": None,
                "assessments": rows,
            }
            expected = []
            for row in rows:
                expected.append(
                    {
                        **{
                            name: value
                            for name, value in row.items()
                            if name != "evidence"
                        },
                        "citations": [
                            {"reference_graph_node_id": name}
                            for name in row["evidence"]
                        ],
                    }
                )
            result = {
                "schema": "podway.criterion-assessment-many-result/v1",
                "graph_node_id": node,
                "attempt_id": "current",
                "goal_revision": 1,
                "revision": prior + 1,
                "mode": "applicability"
                if outcome == "superseded" or fault == "mixed-mode"
                else "assessment",
                "results": expected,
                "complete": done,
                **({"determined_outcome": outcome} if done else {}),
            }
            payload = {
                "actor": None,
                "assessments": [{**row, "items": []} for row in rows],
            }
            originals.append(
                validation_native_receipt(
                    f,
                    "goal.assess_criteria",
                    request,
                    payload,
                    result,
                    key,
                    wrap=settlement != "criteria-bare",
                )
            )
            if fault == "uncertain":
                lookup = f.native_reads[
                    "outcome",
                    "lookup",
                    "--idempotency-key",
                    key,
                    "--if-workspace-uuid",
                    "workspace",
                ][1]
                lookup.update(found=False, outcome=None)
        original = (
            ({"batches": originals} if multi else originals[0]) if originals else None
        )
        if fault == "retry":
            original["authority"] = "exact original governed retry"
            f.observation["mutation_templates"].append(
                {
                    "command": "session.retry",
                    "preconditions": {
                        "session_id": "workflow",
                        "session_revision": 30,
                        "attempt_id": "current",
                    },
                }
            )
        f.qualification["current_action_checkpoint"]["native_record_original"] = (
            original
        )

    def readonly_git(repository, *args):
        assert repository == f.repository
        if args[:2] == ("rev-parse", "--verify"):
            return base.encode()
        if args[0] == "rev-parse":
            return tree.encode()
        assert args[0] == "status"
        return b""

    monkeypatch.setattr(execution, "handler_git", readonly_git)
    if settlement.startswith("manual"):
        assert node == "epic-goal-outcome"
        a6_manual_attachment_case(
            f, history, decision, submitted=settlement == "manual-settled"
        )
        if fault == "intact-attachment":
            with pytest.raises(BundleError, match="no verified earlier proof defect"):
                f.consume()
        else:
            recovery = f.consume()
            assert recovery["handler_validation"]["status"] == (
                "manual-rework-ready"
                if settlement == "manual-ready"
                else "basis-required"
            )
            assert recovery["dispatch"] is None
            assert recovery["phase_skills"] == []
            assert not any(
                row["command"] in {"goal.assess_criteria", "session.decide"}
                for row in recovery["mutation_templates"]
            )
        return
    if fault == "attachment":
        with pytest.raises(
            BundleError, match="earlier read-only verified closeout proof differs"
        ):
            f.consume()
        return
    result = f.consume()
    control = result["handler_validation"]
    if node == proof:
        assert control.get("option") == (
            "boundary-conflict"
            if fault
            else "verify-achieved"
            if achieved
            else "record-nonachievement"
        )
    elif settlement == "companion":
        assert control["status"] == "verified" and control["outcome"] == "achieved"
    elif settlement == "fresh":
        assert control["status"] == (
            "criteria-fence-required"
            if fault == "stale-batch-fence"
            else "criteria-ready"
        )
    elif settlement == "partial":
        if fault:
            assert control["status"] == "recover-original"
        else:
            assert control["status"] == "criteria-ready"
            assert [row["criterion_id"] for row in control["next_batch"]] == names[16:]
    elif fault == "retry":
        assert control["status"] == "same-node-retry"
    else:
        assert control["option"] == outcome.replace("_", "-")
    if node == "epic-goal-outcome":
        commands = {row["command"] for row in result["mutation_templates"]}
        actions = result["guidance"]["allowed_actions"]
        suggestions = {row["command"] for row in result["guidance"]["suggestions"]}
        assert all(
            "goal.assess_criterion" not in rows
            for rows in (commands, actions, suggestions)
        )
        if control["status"] == "criteria-ready" and fault != "stale-batch-fence":
            [batch] = result["mutation_templates"]
            assert commands == set(actions) == suggestions == {"goal.assess_criteria"}
            assert batch["argv"] == [
                "podway",
                "goal",
                "assess-criteria",
                "--stdin",
                "--with-observation",
            ]
            assert json.loads(batch["stdin_template"]) == {
                "schema": "podway.criterion-assessment-many-input/v1",
                "workspace_uuid": "workspace",
                "session_id": "workflow",
                "session_revision": 30,
                "attempt_id": "current",
                "goal_revision": 1,
                "idempotency_key": "<idempotency-key>",
                "assessments": control["next_batch"],
            }
        else:
            assert all(
                "goal.assess_criteria" not in rows
                for rows in (commands, actions, suggestions)
            )
    assert result["dispatch"] is None and result["phase_skills"] == []


def a6_manual_attachment_case(f, parent, parent_decision, *, submitted):
    original = f.observation
    status = original["status"]
    source = "epic-goal-outcome"
    original["guidance"]["allowed_manual_rework_targets"] = ["epic-goal-basis"]
    original["guidance"]["allowed_actions"].append("session.rework")
    capture = {}
    for readback in original["guidance"]["readback"]:
        place = readback["source_graph_node_id"]
        order = {
            row["id"]: index
            for index, row in enumerate(f.document["node_definitions"][place]["items"])
        }
        items = [
            {
                "item_id": item["item_id"],
                "type": item["type"],
                "value": f.pages[place, item["item_id"], None]["page"]["data"],
            }
            for item in sorted(
                readback["items"], key=lambda item: order[item["item_id"]]
            )
        ]
        capture[place] = items
        readback["items_digest"] = sha256(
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
        for item in items:
            f.pages[place, item["item_id"], None]["source"]["items_digest"] = readback[
                "items_digest"
            ]
    reason = "Repair the exact selected mismatched closeout attachment"
    request = {
        "session_id": "workflow",
        "workspace_uuid": "workspace",
        "attempt_id": "current",
        "session_revision": 30,
        "target_graph_node_id": "epic-goal-basis",
        "idempotency_key": "attachment-recovery",
        "reason": reason,
    }
    request_pin = a6_original(f.repository, "attachment-rework-request.json", request)
    approval = {
        "source": "coordinator",
        "decision": "approved",
        "work": execution.work_identity(f.assignment),
        "candidate": f.assignment["target"]["candidate"],
        "procedure": status["procedure"],
        "goal_revision": 1,
        "source_node": source,
        "execution_settled": True,
        "descendants_settled": True,
        "request_sha256": request_pin["sha256"],
        "earlier_proof_sha256": sha256(
            execution.canonical_json(original["guidance"]["readback"])
        ),
        "defect": "earlier-proof-invalid",
    }
    f.assignment["authority"]["validation_recoveries"] = [approval]
    f.qualification["current_action_checkpoint"]["validation_recoveries"] = [
        {
            "request": request_pin,
            "authority": a6_original(
                f.repository, "attachment-approved.json", approval
            ),
            "observation": original,
            "proof_items": a6_original(f.repository, "attachment-items.json", capture),
            "with_observation": False,
            "state": "uncertain" if submitted else "not-submitted",
        }
    ]
    prior_basis = verification_trace(6, "epic-goal-basis", "basis-before-fault")
    if not submitted:
        head = f.native_reads["status", "--verbose"][1]
        current = head["current_trace_history"]["entries"][0]
        head["current_trace_history"] = verification_window(
            current, prior_basis, parent
        )
        f.native_reads[
            "outcome",
            "lookup",
            "--idempotency-key",
            request["idempotency_key"],
            "--if-workspace-uuid",
            "workspace",
        ] = (
            "podway.outcome-lookup-result/v1",
            {
                "schema": "podway.outcome-lookup-result/v1",
                "idempotency_key": request["idempotency_key"],
                "found": False,
            },
        )
        return
    # The old and re-entered attempts have distinct native identities.
    target = "reentered-basis"
    response = {
        "schema": "podway.rework-result/v2",
        "revision": 31,
        "reactivated": False,
        "from_graph_node_id": source,
        "to_graph_node_id": "epic-goal-basis",
        "target_attempt_id": target,
        "reason": reason,
    }
    validation_native_receipt(
        f,
        "session.rework",
        request,
        {
            "target_graph_node_id": "epic-goal-basis",
            "reason": reason,
            "actor": None,
        },
        response,
        "recorded-attachment-recovery",
    )
    stale = verification_trace(7, source, "current", validity="stale")
    stale["references"] = [
        {**row, "state": "stale"} for row in original["guidance"]["readback"]
    ]
    recovery = {
        "trace_sequence": 8,
        "kind": "manual",
        "from_graph_node_id": source,
        "to_graph_node_id": "epic-goal-basis",
        "target_attempt_id": target,
        "reason": reason,
        "reactivated": False,
    }
    validation_observe(
        f,
        "epic-goal-basis",
        parent,
        revision=31,
        reworks=(recovery,),
        stale=(stale,),
        decisions=(parent_decision,),
    )
    current = f.observation["status"]["current"]["attempt"]
    current.update(attempt_id=target, attempt_number=2)
    f.observation["guidance"]["attempt"] = current
    read = f.native_reads["status", "--verbose"][1]
    read["trace_length"] = 8
    read["current_trace_history"] = verification_window(
        verification_trace(8, "epic-goal-basis", target, lifecycle="active", number=2),
        parent,
    )


@pytest.mark.parametrize(
    "path,fault",
    [
        ("prior", None),
        ("fresh", None),
        ("prior", "wrong-basis"),
        ("fresh", "different-operation"),
    ],
)
def test_packaged_handler_validation_joins_selected_native_review_path(
    packaged_handler_validation, path, fault
):
    f = packaged_handler_validation
    work = execution.work_identity(f.assignment)
    target = f.assignment["target"]["candidate"]
    node = "epic-current-issues"
    basis, selected, _ = handler_review_case(path, 1)
    basis["review_scope"].update(work=work, candidate=target)
    receipt = selected["technical_review"]
    receipt.update(work=work, checked_target=target)
    provider = {
        "route": "native",
        "public_handle": "provider",
        "runtime_session": "native-provider",
    }
    author = {
        "route": "native",
        "public_handle": "writer",
        "runtime_session": "native-writer",
    }
    receipt["terminal_receipt"].update(checked_target=target, instance=provider)
    selected["authors"] = [provider, author]
    f.assignment["target"]["authors"] = ["writer"]
    author_pin = a6_original(
        f.repository,
        "author-original.json",
        {
            "schema": "aquarium.executor-handoff/v3",
            "work": f.assignment["work"],
            "native": author,
        },
    )
    if path == "prior":
        basis["prior_review"] = selected
    reference_attempt = (
        "different" if fault == "wrong-basis" else "epic-review-basis-attempt"
    )
    decision = {
        "graph_node_id": "epic-review-route",
        "attempt_id": "review-route-attempt",
        "trace_sequence": 5,
        "goal_revision": 1,
        "option_id": "prior-applies" if path == "prior" else "herdr",
        "target_graph_node_id": node if path == "prior" else "epic-review-herdr",
        "effect": "advance",
        "references": [
            {
                "source_graph_node_id": "epic-review-basis",
                "state": "resolved",
                "source_attempt_id": reference_attempt,
            }
        ],
    }
    validation_observe(
        f,
        node,
        verification_trace(5, "epic-review-route", "review-route-attempt"),
        decisions=(decision,),
    )
    select_validation_original(f, "epic-review-basis", basis)
    select_validation_original(
        f,
        "epic-first-view-basis",
        {
            "work_authors": {
                "authors": ["writer"],
                "target": target,
                "reports": {"writer": author_pin},
            }
        },
    )
    if path == "fresh":
        select_validation_original(f, "epic-review-findings", selected)
    request = a6_original(f.repository, "review-request.json", {"reference": "op-one"})
    result = a6_original(
        f.repository,
        "review-result.json",
        {
            "reference": "op-one",
            "request_sha256": request["sha256"],
            "settled": True,
            "technical_review": dict(receipt, producer="elsewhere")
            if fault == "different-operation"
            else receipt,
        },
    )
    f.qualification["current_action_checkpoint"]["handler_operations"] = [
        {
            "kind": "review",
            "subject": "op-one",
            "operation": "op-one",
            "session_id": "workflow",
            "goal_revision": 1,
            "state": "settled-verified",
            "request": request,
            "result": result,
        }
    ]
    if fault:
        with pytest.raises(
            BundleError, match="different review basis|exact original operation"
        ):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["status"] == "instance-required"
    assert result["handler_validation"]["frame"]["review_operation"] == "op-one"
    assert result["dispatch"] is None and result["phase_skills"] == []


@pytest.mark.parametrize(
    "route,fault", [("direct", None), ("support", None), ("support", "copied-route")]
)
def test_packaged_handler_validation_actual_due_check_route(
    packaged_handler_validation, route, fault
):
    f = packaged_handler_validation
    node = f"epic-check-{route}"
    validation_observe(f, node)
    plan_source = "epic-check-plan"
    plan_route = "direct" if fault else route
    f.assignment["target"]["authors"] = ["first-work-author"]
    f.assignment["target"].setdefault("role_evidence", {})[node] = {
        "original_authors": {
            "first-work-author": a6_original(
                f.repository,
                "check-route-author.json",
                {
                    "schema": "aquarium.executor-handoff/v3",
                    "work": f.assignment["work"],
                    "native": {
                        "route": "native",
                        "public_handle": "first-work-author",
                        "runtime_session": "original-work",
                    },
                },
            )
        }
    }
    due = [
        {
            "id": "one",
            "argv": ["make", "check-log"],
            "coverage": ["record receipts"],
            "input_sha256": sha256(b"input bytes"),
        }
    ]
    select_validation_original(
        f,
        plan_source,
        {
            "route": plan_route,
            "due_checks": due,
            "target": f.assignment["target"]["candidate"],
            "work": execution.work_identity(f.assignment),
        },
    )
    f.select(plan_source, "verification-route", "choice", plan_route)
    [plan_readback] = f.observation["guidance"]["readback"]
    reference = {
        key: plan_readback[key]
        for key in (
            "source_graph_node_id",
            "source_attempt_id",
            "source_attempt_number",
            "items_digest",
            "state",
        )
    }
    decision = validation_forward(
        f,
        "epic-check-route",
        route,
        node,
        item=False,
        sequence=6,
        references=(reference,),
    )
    f.native_reads["status", "--verbose"][1]["decision_history"] = verification_window(
        decision
    )
    if fault:
        with pytest.raises(BundleError, match="check role differs"):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["checks"] == due
    role = "Task Operator" if route == "direct" else "Support Operator"
    assert f.binding["nodes"][node]["role_slots"][0]["role"] == role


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
    packaged_handler_validation, node
):
    f = packaged_handler_validation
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
    result = f.consume()
    assert result["status"] == "coordinator-owned" and result["dispatch"] is None
    assert "commit_grants" not in result["authority"]
    assert result["mutation_templates"] == []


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


def a5_authors(f, *nodes):
    author = "original-ui-author"
    f.assignment["target"]["authors"] = [author]
    carried = getattr(f, "member_authors", None)
    pin = (carried or {}).get(author) or a6_original(
        f.repository,
        "original-ui-author.json",
        {
            "schema": "aquarium.executor-handoff/v3",
            "work": f.assignment["work"],
            "native": {
                "public_handle": author,
                "runtime_session": "original-author-runtime",
                "route": "native",
            },
        },
    )
    for node in nodes:
        f.assignment["target"].setdefault("role_evidence", {})[node] = {
            "original_authors": {author: pin}
        }
    return {author: pin}


def test_a5_packaged_handler_validation_missing_proof_limits_native_option(
    packaged_handler_validation,
):
    f = packaged_handler_validation
    validation_observe(f, "epic-goal-proof-decision")
    a5_native_recipes(
        f, "verify-achieved", "record-nonachievement", "boundary-conflict"
    )
    actual = f.consume()
    assert actual["handler_validation"]["option"] == "boundary-conflict"
    assert actual["guidance"]["allowed_option_ids"] == ["boundary-conflict"]
    assert [row["argv"][3] for row in actual["mutation_templates"]] == [
        "boundary-conflict"
    ]
    assert actual["guidance"]["allowed_actions"] == ["session.decide"]


@pytest.mark.parametrize(
    "mode",
    ["basis", "decision", "no-review", "delivery", "copied-artifact", "wrong-target"],
)
def test_a5_packaged_handler_validation_exact_ui_no_impact(
    packaged_handler_validation, mode
):
    f = packaged_handler_validation
    source = "epic-ui-basis"
    node = {
        "basis": source,
        "decision": "epic-ui-route",
        "no-review": "epic-ui-review",
        "delivery": "epic-delivery",
        "copied-artifact": "epic-ui-route",
        "wrong-target": source,
    }[mode]
    target = f.assignment["target"]["candidate"]
    validation_observe(f, node, verification_trace(5, source, f"{source}-attempt"))
    a5_authors(f, node)
    inputs = {
        "target": "unrelated" if mode == "wrong-target" else target,
        "basis_attempt": "current" if node == source else f"{source}-attempt",
        "slices": [],
        "no_impact_reason": "Exact scoped record changes have no covered UI interaction",
    }
    if node == source:
        select_validation_original(
            f, "epic-check-interpret", {"target": target, "conditional_ui": inputs}
        )
    else:
        f.select(source, "ui-route", "choice", "not-applicable")
        if node == "epic-ui-route":
            a5_validation_completed(
                f,
                source,
                {"route": "not-applicable", "inputs": inputs},
                "ui-basis",
                copied=mode == "copied-artifact",
            )
            a5_native_recipes(f, "review", "deliver-with-basis")
        else:
            select_validation_original(
                f, source, {"route": "not-applicable", "inputs": inputs}, "ui-basis"
            )
        if mode == "delivery":
            select_validation_original(f, "epic-check-interpret", {"target": target})
    if mode in {"copied-artifact", "wrong-target", "no-review"}:
        with pytest.raises(
            BundleError,
            match="native completion snapshot|different candidate|review was not selected",
        ):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["route"] == "not-applicable"
    if node == "epic-ui-route":
        assert result["handler_validation"]["option"] == "deliver-with-basis"
        assert [row["argv"][3] for row in result["mutation_templates"]] == [
            "deliver-with-basis"
        ]


def a5_ui_or_closeout_git(repository, base, tree):
    def inspect(current, *args):
        assert current == repository
        if args[:2] == ("rev-parse", "--verify"):
            return base.encode()
        if args[0] == "rev-parse":
            return tree.encode()
        assert args[0] == "status"
        return b""

    return inspect


def a5_clean_closeout(f, *, decision="accepted"):
    work = execution.work_identity(f.assignment)
    target = f.assignment["target"]["candidate"]
    base, tree = "a" * 40, "b" * 40
    proposal = {
        "closeout-effect": "no-change",
        "target": target,
        "base": base,
        "paths": [],
        "changes": {},
        "due_records": [],
        "pending_effects": [],
    }
    acceptance = {
        "source": "user",
        "decision": decision,
        "reference": "exact-master",
        "work": work,
        "target": target,
        "proposal_sha256": sha256(execution.canonical_json(proposal)),
    }
    f.assignment["authority"]["user_directions"] = [acceptance]
    return {
        "proposal": proposal,
        "acceptance": acceptance,
        "snapshot": {"target": target, "base": base, "changes": {}},
        "grant": None,
        "retained_commit": base,
        "retained_tree": tree,
    }


@pytest.mark.parametrize(
    "mode",
    ["accepted", "current", "declined", "forged-stop", "stopped", "different-original"],
)
def test_a5_packaged_handler_validation_exact_wrapped_closeout_producer(
    packaged_handler_validation, monkeypatch, mode
):
    f = packaged_handler_validation
    source = "epic-record-check" if mode == "current" else "epic-master-acceptance"
    decision_node = (
        "epic-record-decision" if mode == "current" else "epic-master-decision"
    )
    node = "epic-stopped-basis" if mode == "stopped" else decision_node
    option = {
        "accepted": "accepted",
        "current": "current",
        "different-original": "accepted",
    }.get(mode, "grant-blocked")
    cause = (
        "declined"
        if mode in {"declined", "stopped"}
        else "proof-blocked"
        if mode == "forged-stop"
        else "not-applicable"
    )
    reason = (
        "Master declined the exact proposal"
        if cause == "declined"
        else "Selected actual scoped evidence"
    )
    decision_attempt = f"{decision_node}-attempt"
    decision_row = {
        "graph_node_id": decision_node,
        "attempt_id": decision_attempt,
        "trace_sequence": 6,
        "option_id": option,
        "target_graph_node_id": node,
        "goal_revision": 1,
        "effect": "advance",
        "reason": reason,
        "references": [
            {
                "source_graph_node_id": source,
                "source_attempt_id": f"{source}-attempt",
                "state": "resolved",
            }
        ],
    }
    history = [verification_trace(5, source, f"{source}-attempt")]
    if node != decision_node:
        history.insert(0, verification_trace(6, decision_node, decision_attempt))
    validation_observe(
        f, node, *history, decisions=(decision_row,) if node != decision_node else ()
    )
    packet = a5_clean_closeout(
        f, decision="declined" if cause == "declined" else "accepted"
    )
    selected = [
        (
            "record-state" if mode == "current" else "master-state",
            "current"
            if mode == "current"
            else "declined"
            if cause == "declined"
            else "accepted",
        ),
        ("grant-kind", "none"),
        ("grant-status", "not-due"),
        ("closeout-effect", "no-change"),
    ]
    check = (
        "current-closeout-readiness"
        if mode == "current"
        else "accepted-closeout-readiness"
    )
    if node == decision_node:
        for item, value in selected:
            f.select(source, item, "choice", value)
        select_validation_check(
            f, source, check, "fail" if cause != "not-applicable" else "pass"
        )
        f.qualification["current_action_checkpoint"] = {
            "validation_decision": {
                "option": option,
                "stop-kind": cause,
                "reason": reason,
            }
        }
        extra = []
    else:
        f.select(decision_node, "stop-kind", "choice", cause)
        extra = [
            {"item_id": item, "type": "choice", "value": value}
            for item, value in selected
        ]
    a5_validation_completed(
        f,
        source,
        packet,
        copied=mode == "different-original",
        successor=decision_node if node != decision_node else None,
        extra=extra,
    )
    monkeypatch.setattr(
        execution,
        "handler_git",
        a5_ui_or_closeout_git(
            f.repository, packet["retained_commit"], packet["retained_tree"]
        ),
    )
    if mode in {"different-original", "forged-stop"}:
        with pytest.raises(
            BundleError,
            match="native completion snapshot|already establishes current closeout",
        ):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["status"] == (
        "verified-stop-cause" if node != decision_node else "checked-selection"
    )


def a6_check_records(f, target, name, *, fault=None):
    check = {
        "id": name,
        "argv": ["python3", "-m", "pytest", "test_affected.py::test_behavior"],
        "coverage": ["affected:whole"],
        "input_sha256": sha256(b"exact original input"),
    }
    stdout = a6_original(f.repository, f"{name}-stdout.json", {"actual": "test result"})
    receipt = a6_original(
        f.repository,
        f"{name}-receipt.json",
        {
            **check,
            "target": "foreign-candidate" if fault == "foreign-receipt" else target,
            "exit": 1 if fault == "failed-receipt" else 0,
            "stdout": stdout,
        },
    )
    return (
        {
            "work": execution.work_identity(f.assignment),
            "target": target,
            "due_checks": [check],
        },
        {} if fault == "missing-receipt" else {name: receipt},
    )


def a5_group_originals(f, target, fault=None):
    work = execution.work_identity(f.assignment)
    source = "epic-correction-assessment"
    due = [{"id": "precise-due", "outcome": "pass"}]
    scope = {"scope": "group-one", "target": target, "due_checks": due}
    plan, receipts = a6_check_records(f, target, "precise-due", fault=fault)
    if fault == "failed-receipt":
        # A passing independent result cannot borrow a genuinely failed check.
        assert receipts
    focused = {
        "target": {"candidate": target},
        "correction_group": scope,
        "check_plan": plan,
        "receipts": receipts,
    }
    golden = a5_validation_completed(
        f, "epic-focused-check", focused, revision=17, successor=source
    )
    check_evidence = {
        "focused_original": golden["artifact"],
        "check_plan_sha256": sha256(execution.canonical_json(plan)),
        "receipts": receipts,
    }
    if fault in {"different-command", "different-input", "different-receipt"}:
        # The same ID is kept and both the plan and replacement receipt validate
        # independently. Only the original issued check evidence distinguishes them.
        name = "precise-due"
        new_check = dict(plan["due_checks"][0])
        if fault == "different-command":
            new_check["argv"] = ["python3", "-m", "pytest", "replacement.py"]
        if fault == "different-input":
            new_check["input_sha256"] = sha256(b"different checked input")
        replacement = a6_original(
            f.repository,
            "replacement-receipt.json",
            {
                **new_check,
                "target": target,
                "exit": 0,
                "stdout": a6_original(
                    f.repository,
                    "replacement-stdout.json",
                    {"actual": "replacement passed"},
                ),
            },
        )
        checkpoint = f.qualification["current_action_checkpoint"]
        checkpoint["originals"].remove(golden)
        f.observation["guidance"]["readback"] = [
            row
            for row in f.observation["guidance"]["readback"]
            if row["source_graph_node_id"] != "epic-focused-check"
        ]
        a5_validation_completed(
            f,
            "epic-focused-check",
            {
                **focused,
                "check_plan": {**plan, "due_checks": [new_check]},
                "receipts": {name: replacement},
            },
            revision=17,
            successor=source,
        )
    issued = {**scope, "check_evidence": check_evidence}
    report = ordinary_original(
        {
            "placement": source,
            "scope": source,
            "producer": "independent-ee",
            "session_id": "workflow",
            "attempt_id": f"{source}-attempt",
            "work": work,
            "target": target,
        },
        evaluator=True,
    )
    report["native"].update(route="native", runtime_session="ee-original-session")
    report["findings"] = []
    report["criteria"].append(
        {
            "id": "unrelated",
            "state": "unmet",
            "basis": "Original unrelated due negative remains",
        }
    )
    report["assignment"]["success_criteria"].append("unrelated:whole")
    report.update(verdict="rework", checkpoint_result="fail")
    report["target"]["correction_group"] = issued
    report["assignment"]["target"]["correction_group"] = issued
    group = {
        "work": work,
        "scope": "group-one",
        "candidate": target,
        "outcome": "pass",
        "due_checks": due,
        "check_evidence": check_evidence,
    }
    report["group_result"] = {**group}
    if fault == "no-due-checks":
        report["group_result"]["due_checks"] = []
    if fault == "different-group":
        report["group_result"]["scope"] = "same-target-other-group"
    operation = next(
        row
        for row in f.document["node_definitions"][source]["items"]
        if row["id"] == "evaluator-group-result"
    )
    a5_validation_completed(
        f,
        source,
        report,
        "evaluator-assessment",
        producer="independent-ee",
        scope=source,
        revision=19,
        successor="epic-correction-basis",
        extra=[
            {
                "item_id": "evaluator-group-result",
                "type": "check_result",
                "value": {
                    "operation_id": operation["operation_id"],
                    "operation_digest": operation["operation_digest"],
                    "outcome": "pass",
                },
            }
        ],
    )
    return group


@pytest.mark.parametrize(
    "mode",
    [
        "new",
        "uncertain",
        "settled",
        "postcommit",
        "accepted-decision",
        "different-group",
        "no-due-checks",
        "different-grant",
        "missing-receipt",
        "failed-receipt",
        "foreign-receipt",
        "accepted-decision-missing-receipt",
        "accepted-decision-different-input",
        "different-command",
        "settled-different-receipt",
        "postcommit-different-receipt",
        "restore-decision",
        "restore-decision-copied",
    ],
)
def test_a5_packaged_handler_validation_correction_commit_single_use(
    packaged_handler_validation, monkeypatch, mode
):
    f = packaged_handler_validation
    restore = mode.startswith("restore-decision")
    postcommit = mode.startswith("postcommit")
    consumed = mode.startswith(("settled", "postcommit", "restore-decision"))
    accepted_decision = mode.startswith("accepted-decision")
    node = (
        "epic-correction-postcommit-decision"
        if restore
        else "epic-correction-postcommit"
        if postcommit
        else "epic-correction-decision"
        if accepted_decision
        else "epic-correction-commit"
    )
    owner = "epic-correction-basis"
    path = "record.md"
    base, commit, tree = "a" * 40, "c" * 40, "b" * 40
    target = f.assignment["target"]["candidate"]
    work = execution.work_identity(f.assignment)
    decision = validation_forward(
        f, "epic-correction-decision", "accepted", node, wrapped=True
    )
    validation_observe(
        f,
        node,
        verification_trace(
            6, "epic-correction-postcommit", "epic-correction-postcommit-attempt"
        )
        if restore
        else verification_trace(
            6, "epic-correction-decision", "epic-correction-decision-attempt"
        ),
        verification_trace(5, owner, f"{owner}-attempt"),
        verification_trace(
            4, "epic-correction-assessment", "epic-correction-assessment-attempt"
        ),
        verification_trace(3, "epic-focused-check", "epic-focused-check-attempt"),
        decisions=(decision,),
    )
    group = a5_group_originals(
        f,
        target,
        mode.removeprefix("accepted-decision-")
        .removeprefix("settled-")
        .removeprefix("postcommit-"),
    )
    changes = {
        path: {
            "before": sha256(b"old"),
            "after": sha256(b"new"),
            "before_mode": "100644",
            "after_mode": "100644",
        }
    }
    snap = {"target": target, "base": base, "changes": changes}
    accept = {
        "source": "epic-delegation",
        "work": work,
        "target": target,
        "group_result_sha256": sha256(execution.canonical_json(group)),
        "change_sha256": sha256(execution.canonical_json(changes)),
    }
    grant = {
        "id": "group-grant",
        "kind": "correction",
        "owner": work["workflow_owner"],
        "epic": work["epic"],
        "target": target,
        "paths": [path],
        "consumed": False,
    }
    used = {**grant, "consumed": True, "consumed_by": "commit-original"}
    f.assignment["authority"]["commit_grants"] = [
        used
        if consumed
        else {**grant, "paths": ["wrong.md"]}
        if mode == "different-grant"
        else grant
    ]
    f.assignment["authority"]["correction_acceptances"] = [accept]
    packet = {
        "snapshot": snap,
        "acceptance": accept,
        "grant": grant,
        "group_result": group,
    }
    grant_pin = select_validation_original(f, owner, grant, "grant-reference")
    if not accepted_decision:
        select_validation_original(f, owner, packet)
    f.select(owner, "assessment-state", "choice", "available")
    f.select(owner, "grant-kind", "choice", "correction")
    f.select(owner, "grant-status", "choice", "unused-applicable")
    select_validation_check(f, owner, "epic-correction-group-current")
    if accepted_decision:
        f.select(owner, "group-state", "choice", "accepted")
        f.select(owner, "candidate-state", "choice", "candidate")
        a5_validation_completed(f, owner, packet, revision=24)
        f.qualification["current_action_checkpoint"]["validation_decision"] = {
            "option": "accepted",
            "stop-kind": "not-applicable",
            "reason": "Current independent group passes",
        }
        assert (
            grant_pin["sha256"]
            == f.pages[owner, "grant-reference", None]["page"]["data"]["sha256_digest"]
        )

    state = (
        "settled-verified"
        if consumed
        else "uncertain"
        if mode == "uncertain"
        else "not-submitted"
    )
    operation = {
        "kind": "commit",
        "subject": grant["id"],
        "placement": "epic-correction-commit" if postcommit or restore else node,
        "attempt_id": "earlier-commit" if postcommit or restore else "current",
        "observed_revision": 30,
        "session_id": "workflow",
        "goal_revision": 1,
        "state": state,
    }
    if consumed:
        request = a6_original(
            f.repository, "commit-request.json", {"reference": "commit-original"}
        )
        settled = {
            "grant": grant["id"],
            "operation": "commit-original",
            "commit": commit,
            "parent": base,
            "tree": tree,
            "paths": [path],
            "effect_verified": True,
            "acceptance_sha256": sha256(execution.canonical_json(accept)),
        }
        result = {
            **packet,
            "grant": used,
            "original_commit": settled,
            "snapshot": {
                **snap,
                "commit": commit,
                "tree": tree,
                "residue_sha256": sha256(b""),
            },
        }
        operation.update(
            operation="commit-original",
            request=request,
            result=a6_original(
                f.repository,
                "commit-original.json",
                {
                    "reference": "commit-original",
                    "request_sha256": request["sha256"],
                    "settled": True,
                    "commit_resolution": result,
                },
            ),
        )
    if postcommit:
        select_validation_original(f, "epic-correction-commit", result)
    f.qualification["current_action_checkpoint"]["handler_operations"] = [operation]
    if restore:
        source = "epic-correction-postcommit"
        f.select(source, "postcommit-state", "choice", "restore")
        if mode == "restore-decision-copied":
            result = {**result, "original_commit": {**settled, "commit": "f" * 40}}
        a5_validation_completed(f, source, result, revision=27)
        a5_native_recipes(f, "restore", "blocked")
    (f.repository / path).write_bytes(b"new")

    def inspect(repository, *args):
        assert repository == f.repository
        match args[0]:
            case "rev-parse":
                if args[-1].endswith("^{tree}"):
                    return tree.encode()
                return (commit if consumed else base).encode()
            case "status":
                return b"" if consumed else b" M record.md\0"
            case "rev-list":
                return f"{commit} {base}".encode()
            case "diff-tree":
                return b"record.md\0"
            case "--literal-pathspecs":
                return f"100644 blob {'old' if args[3] == base else 'new'}\trecord.md\0".encode()
            case "cat-file":
                return args[-1].encode()
            case _:
                pytest.fail(f"unexpected Git operation: {args}")

    monkeypatch.setattr(execution, "handler_git", inspect)
    if mode == "restore-decision-copied":
        with pytest.raises(BundleError, match="actual settled correction commit"):
            f.consume()
        return
    if mode == "restore-decision":
        response = f.consume()
        assert response["handler_validation"]["option"] == "restore"
        assert response["guidance"]["allowed_option_ids"] == ["restore"]
        assert response["phase_skills"] == []
        return
    if mode in {
        "different-group",
        "no-due-checks",
        "different-grant",
        "missing-receipt",
        "failed-receipt",
        "foreign-receipt",
        "accepted-decision-missing-receipt",
        "accepted-decision-different-input",
        "different-command",
        "settled-different-receipt",
        "postcommit-different-receipt",
    }:
        with pytest.raises(
            BundleError,
            match="substituted|omitted|immutable approval|exactly the due|original passing|different candidate|issued check plan|exact due-check scope",
        ):
            f.consume()
        return
    response = f.consume()
    assert (
        response["handler_validation"]["status"]
        == {
            "new": "new-commit",
            "uncertain": "recover-original",
            "settled": "verified-existing",
            "postcommit": "verified-existing",
            "accepted-decision": "checked-selection",
        }[mode]
    )
    assert response["phase_skills"] == (["task-commit"] if mode == "new" else [])


def a6_validation_predecessor(f, target, session, mode):
    repo = f.repository
    commit, parent, tree = "a" * 40, "b" * 40, "c" * 40
    terminal_session = {
        "id": session,
        "revision_before": 24,
        "revision_after": 25,
        "lifecycle": "completed",
        "title": "Actual predecessor",
    }
    workspace = {"uuid": "workspace", "latest_workspace_sequence": 80}
    terminal = a6_original(
        repo,
        "predecessor-terminal.json",
        {
            "schema": "podway.output/v4",
            "command": "session.complete",
            "session": terminal_session,
            "workspace": workspace,
            "result": {
                "schema": "podway.mutation-observation-result/v1",
                "workspace_sequence": 80,
                "mutation_result": {
                    "schema": "podway.stage-transition-result/v3",
                    "transition": "complete",
                    "from_graph_node_id": "epic-not-achieved"
                    if mode.startswith("stopped")
                    else "epic-completed",
                    "from_attempt_id": "terminal-attempt",
                    "session_state": "completed",
                    "revision": 25,
                },
                "observation": {
                    "schema": "podway.observation-result/v6",
                    "guidance": None,
                    "status": {
                        "session": {
                            "id": session,
                            "revision": 25,
                            "lifecycle": "completed",
                        },
                        "procedure": f.binding["procedure"],
                        "goal_revision": 1,
                        "current": None,
                        "latest_goal_outcome": "not_achieved"
                        if mode.startswith("stopped")
                        else "achieved",
                    },
                },
            },
        },
    )
    verified = a6_original(
        repo,
        "predecessor-verified.json",
        {
            "commit": commit,
            "parent": parent,
            "tree": tree,
            "epic": f.assignment["work"]["epic"],
            "reconciled_diff": True,
            "reconciled_identity": True,
        },
    )
    disposition = a6_original(
        repo,
        "predecessor-disposition.json",
        {
            "schema": "podway.output/v4",
            "command": "session.terminal_disposition",
            "session": {**terminal_session, "revision_before": 25},
            "workspace": {**workspace, "latest_workspace_sequence": 81},
            "result": {
                "schema": "podway.terminal-disposition-result/v2",
                "session_id": session,
                "session_revision": 25,
                "disposition": {
                    "kind": "handed_off",
                    "reference": verified["path"],
                    "session_revision": 25,
                },
            },
        },
    )
    return {
        "target": target,
        "terminal": None if mode == "missing-terminal" else terminal,
        "disposition": disposition,
        "verified_commit": verified,
        "attempt_numbers": {
            "epic-check-plan-attempt": 1,
            "epic-integration-assessment-attempt": 1,
        },
    }


@pytest.mark.parametrize(
    "mode",
    [
        "same-session",
        "promotion",
        "different-promotion",
        "retained",
        "foreign",
        "stale",
        "unrelated",
        "no-report",
        "failed-guard",
        "missing-ledger",
        "stopped-predecessor",
        "mixed-commit",
        "missing-terminal",
        "substitute-empty-plan",
        "omit-due-evidence",
        "stopped-promotion",
    ],
)
def test_a5_packaged_handler_validation_record_only_needs_original_independent_coverage(
    packaged_handler_validation, monkeypatch, mode
):
    f = packaged_handler_validation

    def git_identity(repository, *args):
        assert repository == f.repository
        assert args == ("rev-parse", "a" * 40 + "^", "a" * 40 + "^{tree}")
        return ("b" * 40 + "\n" + "c" * 40 + "\n").encode()

    monkeypatch.setattr(execution, "handler_git", git_identity)
    promotion = mode in {"promotion", "different-promotion", "stopped-promotion"}
    node = "epic-promotion-plan" if promotion else "epic-scope-decision"
    basis = "epic-scope-basis"
    source = "epic-integration-assessment"
    target = f.assignment["target"]["candidate"]
    work = execution.work_identity(f.assignment)
    validation_observe(
        f,
        node,
        verification_trace(5, basis, f"{basis}-attempt"),
        verification_trace(4, source, f"{source}-attempt"),
        verification_trace(3, "epic-check-plan", "epic-check-plan-attempt"),
        decisions=(
            {
                "graph_node_id": "epic-scope-decision",
                "attempt_id": "scope-decision-original",
                "trace_sequence": 6,
                "goal_revision": 1,
                "option_id": "record-only-closeout",
                "effect": "advance",
                "target_graph_node_id": "epic-promotion-plan",
                "references": [
                    {
                        "source_graph_node_id": basis,
                        "state": "resolved",
                        "source_attempt_id": "unrelated"
                        if mode == "different-promotion"
                        else f"{basis}-attempt",
                    }
                ],
            },
        )
        if promotion
        else (),
    )
    authors = a5_authors(f, node)
    original_scope = "epic-integration-assessment"
    old = mode in {
        "retained",
        "foreign",
        "stopped-predecessor",
        "mixed-commit",
        "missing-terminal",
        "stopped-promotion",
    }
    session = "retained-original-workflow" if old else "workflow"
    plan_body, checks = a6_check_records(f, target, "selected-integration-check")
    plan_original = a5_validation_completed(
        f,
        "epic-check-plan",
        plan_body,
        revision=15,
        successor="epic-check-route",
        session_id=session,
    )
    plan = plan_original["artifact"]
    if mode == "omit-due-evidence":
        checks = {}
    if mode == "substitute-empty-plan":
        plan = a6_original(
            f.repository,
            "substituted-empty-plan.json",
            {**plan_body, "due_checks": []},
        )
    report = ordinary_original(
        {
            "placement": source,
            "scope": original_scope,
            "producer": "effect-free-ee",
            "session_id": session,
            "attempt_id": f"{source}-attempt",
            "work": work,
            "target": target,
        },
        evaluator=True,
    )
    report["native"].update(route="native", runtime_session="independent-original")
    report["findings"] = []
    coverage = ["affected:whole"]
    report["target"]["integration_check_plan"] = plan
    report["assignment"]["target"]["integration_check_plan"] = plan
    report["integration_coverage"] = {
        "target": "unrelated" if mode == "stale" else target,
        "criteria": coverage,
        "checks": checks,
        "check_plan": plan,
        "commit": "d" * 40 if mode == "mixed-commit" else "a" * 40,
    }
    if mode == "unrelated":
        report = {}
    original = a5_validation_completed(
        f,
        source,
        report,
        revision=17,
        successor="epic-first-view-basis",
        producer="effect-free-ee",
        scope=original_scope,
        session_id=session,
    )
    predecessor = None
    if old:
        f.observation["guidance"]["readback"] = [
            row
            for row in f.observation["guidance"]["readback"]
            if row["source_graph_node_id"] not in {source, "epic-check-plan"}
        ]
    if old and mode != "foreign":
        predecessor = a6_validation_predecessor(f, target, session, mode)
        f.assignment["authority"]["validation_integration_originals"] = [
            {
                "source": original["source"],
                "artifact": original["artifact"],
                "check_plan": plan,
                "predecessor": predecessor,
            }
        ]
    review_basis, selected, _ = handler_review_case("prior", 1)
    review_basis["review_scope"].update(work=work, candidate=target)
    receipt = selected["technical_review"]
    receipt.update(
        work=work,
        checked_target=target,
        findings_sha256=sha256(execution.canonical_json([])),
    )
    receipt["counts"]["low"] = 0
    receipt["terminal_receipt"]["checked_target"] = target
    selected["findings"] = []
    selected["dispositions"] = {}
    checkpoint = f.qualification["current_action_checkpoint"]
    if mode != "missing-ledger":
        request = a6_original(
            f.repository,
            "original-review-request.json",
            {"reference": receipt["operation"]},
        )
        review_result = a6_original(
            f.repository,
            "original-review-result.json",
            {
                "reference": receipt["operation"],
                "request_sha256": request["sha256"],
                "settled": True,
                "technical_review": receipt,
            },
        )
        checkpoint["handler_operations"] = [
            {
                "kind": "review",
                "subject": receipt["operation"],
                "operation": receipt["operation"],
                "session_id": "workflow",
                "goal_revision": 1,
                "state": "settled-verified",
                "request": request,
                "result": review_result,
            }
        ]
    f.select(basis, "scope-route", "choice", "record-only-closeout")
    select_validation_check(
        f,
        basis,
        "record-only-basis-current",
        "fail" if mode == "failed-guard" else "pass",
    )
    a5_validation_completed(
        f,
        basis,
        {
            "first_coverage": "complete",
            "integration_artifact": None
            if mode == "no-report"
            else original["artifact"],
            "integration_authors": authors,
            "integration_checks": checks,
            "integration_predecessor": predecessor,
            "integration_check_plan": plan,
            "integration_criteria": coverage,
            "review_basis": review_basis,
            "record_only_review": selected,
        },
    )
    a5_native_recipes(f, "record-only-closeout", "blocked")
    if mode in {"different-promotion", "stopped-promotion"}:
        with pytest.raises(
            BundleError, match="different record-only scope basis|successful terminal"
        ):
            f.consume()
        return
    result = f.consume()
    if promotion:
        assert result["handler_validation"]["status"] == "promotion-basis-current"
        return
    expected = (
        "record-only-closeout" if mode in {"same-session", "retained"} else "blocked"
    )
    assert result["handler_validation"]["option"] == expected, result[
        "handler_validation"
    ]
    if expected == "blocked" and mode != "failed-guard":
        assert result["handler_validation"]["reason"]
    assert [row["argv"][3] for row in result["mutation_templates"]] == [expected]


@pytest.mark.parametrize(
    "fault", [None, "missing", "self-authored", "stale", "different-slice"]
)
def test_a5_packaged_handler_validation_reuses_current_independent_ui_receipt(
    packaged_handler_validation, fault
):
    f = packaged_handler_validation
    node = "epic-delivery"
    f.assignment["target"]["candidate"] = "candidate-b"
    validation_observe(f, node)
    a5_authors(f, node)
    row = ui_slice()
    prior = row["prior"]
    original = prior["original"]
    producer = (
        "original-ui-author" if fault == "self-authored" else "independent-ui-provider"
    )
    native = {
        "public_handle": producer,
        "runtime_session": "observer-runtime",
        "route": "native",
    }
    receipt = {
        "receipt_id": "actual-original-ui",
        "target": "unrelated" if fault == "stale" else original["target"],
        "native": native,
        "producer": producer,
        "verified": True,
        "outcome": "pass",
        "slices": [
            {
                **{key: original[key] for key in execution.UI_SLICE_FIELDS},
                "outcome": "pass",
            }
        ],
    }
    if fault == "different-slice":
        receipt["slices"][0]["coverage"] = "unrelated journey"
    pin = a6_original(f.repository, "actual-original-ui.json", receipt)
    original["receipt"] = {"id": receipt["receipt_id"], "sha256": pin["sha256"]}
    prior["association"]["receipt"] = original["receipt"]
    prior["unchanged"]["receipt"] = original["receipt"]
    if fault != "missing":
        prior["receipt"] = pin
    select_validation_original(f, "epic-check-interpret", {"target": "candidate-b"})
    f.select("epic-ui-basis", "ui-route", "choice", "reuse")
    inputs = {
        "target": "candidate-b",
        "basis_attempt": "epic-ui-basis-attempt",
        "slices": [row],
    }
    select_validation_original(
        f, "epic-ui-basis", {"route": "reuse", "inputs": inputs}, "ui-basis"
    )
    if fault:
        with pytest.raises(
            BundleError,
            match="Exact original JSON|missing, stale, mismatched or self-authored",
        ):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["route"] == "reuse"
    assert len(result["handler_validation"]["covered"]) == 1


@pytest.mark.parametrize(
    "mode", ["fresh", "exhausted", "pending", "copied", "consumed"]
)
def test_a5_packaged_handler_validation_one_shot_before_writer(
    packaged_handler_validation, mode
):
    f = packaged_handler_validation
    node = "epic-correction-writer"
    source = "epic-current-issues"
    work = execution.work_identity(f.assignment)
    target = f.assignment["target"]["candidate"]
    findings = sha256(b"original exact finding")
    direction_scope = {
        "work": work,
        "target": target,
        "findings_sha256": findings,
        "paths": ["owned.md"],
        "goal_revision": 1,
        "next_confirmation": {
            "work": work,
            "candidate": target,
            "ordinal": 5,
            "kind": "remediation-confirmation",
            "mode": "confirmation-only",
            "route": "herdr",
            "goal_revision": 1,
            "permitted_delta": ["owned.md"],
            "finding_digest": findings,
        },
    }
    grant = {"target": target, "paths": ["owned.md"], "id": "writer"}
    direction = {
        "source": "user",
        "decision": "fix-and-review",
        "reference": "one-shot",
        "scope": direction_scope,
        "consumed": mode == "consumed",
    }
    f.assignment["authority"].update(writer_grant=grant, user_directions=[direction])
    decision = validation_forward(
        f, "epic-issues-decision", "owned-correction", node, item=False
    )
    validation_observe(
        f,
        node,
        verification_trace(5, source, f"{source}-attempt"),
        decisions=(decision,),
    )
    a5_validation_completed(
        f,
        source,
        {
            "technical_review": {
                "ordinal": 4,
                "findings_sha256": findings,
                "checked_target": target,
            }
        },
        successor="epic-issues-decision",
    )
    checkpoint = f.qualification["current_action_checkpoint"]
    checkpoint["validation_correction"] = {
        "source_decision": "epic-issues-decision",
        "writer_attempt": "current",
        "scope": direction_scope,
        "grant": grant,
        "operation": "correct-once",
        "direction": None
        if mode == "exhausted"
        else {**direction, "reference": "copy"}
        if mode == "copied"
        else direction,
    }
    checkpoint["handler_operations"] = [
        {
            "kind": "correction",
            "authority": "one-shot",
            "operation": "correct-once",
            "scope": direction_scope,
            "writer_attempt": "current",
            "state": "uncertain" if mode == "pending" else "not-submitted",
        }
    ]
    if mode in {"copied", "consumed"}:
        with pytest.raises(BundleError, match="authority differs|one-shot direction"):
            f.consume()
        return
    response = f.consume()
    assert response["handler_validation"]["status"] == (
        "checked-writer-scope" if mode == "fresh" else "blocked"
    )
    assert "writer_grant" not in response["authority"]
    assert response["dispatch"] is None
    if mode == "pending":
        assert (
            response["handler_validation"]["operation"]["operation"] == "correct-once"
        )


@pytest.mark.parametrize("mode", ["handoff", "stopped", "foreign", "no-authority"])
def test_a5_packaged_handler_validation_reopen_stays_distinct(
    packaged_handler_validation, mode
):
    f = packaged_handler_validation
    stage = "epic-reopen-handoff"
    source = "epic-first-view-decision"
    target = f.assignment["target"]["candidate"]
    grant = {
        "kind": "task-reopen",
        "task": "TASK-012",
        "invalidation": "native-invalidation",
        "id": "fresh-task-authority",
        "consumed": False,
    }
    packet = {
        "work": execution.work_identity(f.assignment),
        "target": target,
        "goal_revision": 1,
        "source_decision": source,
        "invalidation": {
            "decision": "task-completion-invalidated",
            "task": "TASK-012",
            "reference": "native-invalidation",
        },
        "grant": grant,
    }
    f.assignment["authority"]["task_reopen"] = [packet]
    f.assignment["authority"]["task_reopen_grants"] = (
        [] if mode == "no-authority" else [grant]
    )
    attempt = f"{stage}-attempt" if mode == "stopped" else "current"
    decision = validation_forward(
        f, source, "task-reopen", stage, item=False, next_attempt=attempt
    )
    if mode == "stopped":
        validation_observe(
            f,
            "epic-stopped-basis",
            verification_trace(6, stage, attempt),
            decisions=(decision,),
        )
        pin = a6_original(f.repository, "reopen-handoff.json", packet)
        value = {
            "location_type": "path",
            "location": pin["path"],
            "media_type": pin["media_type"],
            "size_bytes": pin["bytes"],
            "sha256_digest": pin["sha256"],
        }
        recorded = {
            "item_id": "original-evidence",
            "expected_item_revision": 0,
            "record": {
                "type": "artifact",
                "path": pin["path"],
                "media_type": pin["media_type"],
            },
        }
        scope = {
            "session_id": "workflow",
            "attempt_id": attempt,
            "workspace_uuid": "workspace",
        }
        request = {
            **scope,
            "schema": "podway.item-record-many-input/v1",
            "idempotency_key": "last-reopen-record",
            "session_revision": 28,
            "operations": [recorded],
        }
        item = {
            "item_id": "original-evidence",
            "expected_item_revision": 0,
            "item_revision": 1,
            "changed": True,
            "value_digest": execution.native_value_digest("artifact", value),
        }
        saved = validation_native_receipt(
            f,
            "item.record_many",
            request,
            {"operations": [recorded]},
            {
                "schema": "podway.item-record-many-result/v2",
                "graph_node_id": stage,
                "attempt_id": attempt,
                "revision": 29,
                "items": [item],
                "changed": True,
            },
            "reopen-native-item",
            wrap=True,
        )
        complete = validation_native_receipt(
            f,
            "session.complete",
            {**scope, "idempotency_key": "reopen-completion", "session_revision": 29},
            {},
            {
                "schema": "podway.stage-transition-result/v3",
                "transition": "complete",
                "session_state": "running",
                "revision": 30,
                "from_graph_node_id": stage,
                "from_attempt_id": attempt,
                "to_graph_node_id": "epic-stopped-basis",
                "to_attempt_id": "current",
            },
            "reopen-native-complete",
            wrap=True,
        )
        f.qualification["current_action_checkpoint"]["validation_reopen_records"] = {
            attempt: {"artifact": pin, "record": saved, "completion": complete}
        }
    else:
        validation_observe(f, stage, decisions=(decision,))
        f.qualification["current_action_checkpoint"]["validation_reopen"] = (
            {**packet, "target": "different"} if mode == "foreign" else packet
        )
    if mode in {"foreign", "no-authority"}:
        with pytest.raises(BundleError, match="distinct continuation authority"):
            f.consume()
        return
    response = f.consume()
    assert response["handler_validation"]["status"] == (
        "verified-task-reopen-stop" if mode == "stopped" else "reopen-handoff-only"
    )
    assert response["dispatch"] is None and response["phase_skills"] == []


@pytest.mark.parametrize(
    "node", ["epic-apply-records", "epic-record-check", "epic-postcommit"]
)
def test_a5_packaged_handler_validation_no_change_through_record_actions(
    packaged_handler_validation, monkeypatch, node
):
    f = packaged_handler_validation
    packet = a5_clean_closeout(f)
    monkeypatch.setattr(
        execution,
        "handler_git",
        a5_ui_or_closeout_git(
            f.repository, packet["retained_commit"], packet["retained_tree"]
        ),
    )
    a5_authors(f, node)
    if node == "epic-apply-records":
        choice = validation_forward(
            f, "epic-master-decision", "accepted", node, wrapped=True
        )
        validation_observe(f, node, decisions=(choice,))
        f.select("epic-master-acceptance", "closeout-effect", "choice", "no-change")
        select_validation_check(
            f, "epic-master-acceptance", "accepted-closeout-readiness"
        )
    else:
        validation_observe(f, node)
    if node == "epic-record-check":
        select_validation_original(f, "epic-apply-records", packet)
    if node == "epic-postcommit":
        select_validation_original(f, "epic-closeout-commit", packet)
        select_validation_original(f, "epic-record-check", packet)
    else:
        select_validation_original(f, "epic-master-acceptance", packet)
        select_validation_original(f, "epic-promotion-plan", packet["proposal"])
    response = f.consume()
    assert (
        response["handler_validation"]["status"]
        == {
            "epic-apply-records": "no-change",
            "epic-record-check": "record-basis-current",
            "epic-postcommit": "verified-postcommit",
        }[node]
    )
    assert "commit_grants" not in response["authority"]
    if node != "epic-record-check":
        assert response["dispatch"] is None and response["phase_skills"] == []


@pytest.mark.parametrize("fault", [None, "changed"])
def test_a5_packaged_handler_validation_shared_assignment_pin(
    packaged_handler_validation, fault
):
    f = packaged_handler_validation
    f.assignment["work"]["task"] = None
    early_actor = packaged_early_entry(
        f, plan="approved-closeout-plan", handle="original-closeout-ee"
    )
    node = "epic-closeout-assessment"
    validation_observe(f, node)
    a5_authors(f, node)
    f.assignment["target"]["role_evidence"][node].update(
        early_ee_observation=early_actor, peer_views_withheld=True
    )
    first = a6_original(
        f.repository, "shared-original.json", {"original": "issued throughout"}
    )
    last = (
        a6_original(f.repository, "changed-original.json", {"original": "unrelated"})
        if fault
        else first
    )
    select_validation_original(
        f,
        "epic-promotion-plan",
        {"shared_original_assignment": {"task_goal": first, "epic_closeout": last}},
    )
    if fault:
        with pytest.raises(BundleError, match="one exact original assignment"):
            f.consume()
        return
    assert f.consume()["handler_validation"]["status"] == "assess-current"


@pytest.mark.parametrize("mode", ["review", "rendered", "missing", "stale"])
def test_a5_packaged_handler_validation_rendered_route_preserves_exact_receipt(
    packaged_handler_validation, mode
):
    f = packaged_handler_validation
    basis_node = "epic-ui-basis"
    review_node = "epic-ui-review"
    delivery = "epic-delivery"
    node = review_node if mode == "review" else delivery
    target = "candidate-b"
    f.assignment["target"]["candidate"] = target
    validation_observe(f, node)
    a5_authors(f, node, delivery)
    authored = execution.work_identity(f.assignment)

    def specialist(placement):
        context = ui_context(placement, f"{placement}-attempt", task=authored["task"])
        context.update(work=authored, session_id="workflow")
        reviewer = ui_reviewer("assign", context)
        reviewer.pop("author_keys")
        reviewer["assignment"]["work"]["repository"] = authored["repository"]
        for key in ("expected", "observation"):
            reviewer["claim"][key]["work_scope"]["repository"] = authored["repository"]
        return context, reviewer

    context, reviewer = specialist(basis_node)
    row = {key: value for key, value in ui_slice().items() if key != "prior"}
    row["impact"] = "changed"
    inputs = {
        "target": target,
        "basis_attempt": context["attempt_id"],
        "slices": [row],
        "browser_available": True,
        "reviewer": reviewer,
        "review_context": context,
    }
    f.select(basis_node, "ui-route", "choice", "review")
    select_validation_original(
        f, basis_node, {"route": "review", "inputs": inputs}, "ui-basis"
    )
    if node == delivery:
        select_validation_original(f, "epic-check-interpret", {"target": target})
    if mode in {"rendered", "stale"}:
        context, reviewer = specialist(review_node)
        actor = reviewer["claim"]["observation"]["public_handle"]
        context["producer"] = actor
        identity = {key: row[key] for key in execution.UI_SLICE_FIELDS}
        image = b"Bound rendered native capture"
        (f.repository / "ui-capture.png").write_bytes(image)
        capture = {
            "path": "ui-capture.png",
            "media_type": "image/png",
            "bytes": len(image),
            "sha256": sha256(image),
        }
        receipt = a6_original(
            f.repository,
            "rendered-epic-ui.json",
            {
                "receipt_id": "rendered",
                "target": target,
                "basis_attempt": inputs["basis_attempt"],
                "attempt": "earlier" if mode == "stale" else context["attempt_id"],
                "producer": actor,
                "verified": True,
                "outcome": "pass",
                "slices": [{**identity, "outcome": "pass", "evidence": [capture]}],
            },
        )
        select_validation_original(
            f,
            review_node,
            {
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
                            "target": target,
                            "item_id": "capture",
                            "value_digest": sha256(b"exact capture value"),
                        },
                    }
                ],
            },
            "ui-review",
            producer=actor,
            scope=context["scope"],
        )
    result = f.consume()["handler_validation"]
    assert result["route"] == (
        "blocked" if mode in {"missing", "stale"} else "review"
    ), result
    if mode == "rendered":
        assert not result["gaps"] and result["covered"][0]["source"] == "review"


@pytest.mark.parametrize("mode", ["records", "repair", "repair-no-readiness"])
def test_a5_packaged_handler_validation_record_apply_never_bypasses_actual_acceptance(
    packaged_handler_validation, monkeypatch, mode
):
    f = packaged_handler_validation
    node = "epic-apply-records"
    source = "epic-master-acceptance"
    repair = mode != "records"
    base = "a" * 40
    target = f.assignment["target"]["candidate"]
    work = execution.work_identity(f.assignment)
    path = "record.md"
    changes = {
        path: {
            "before": sha256(b"previous"),
            "before_mode": "100644",
            "after": sha256(b"approved"),
            "after_mode": "100644",
        }
    }
    proposal = {
        "closeout-effect": "records-due",
        "target": target,
        "base": base,
        "changes": changes,
        "paths": [path],
    }
    acceptance = {
        "source": "user",
        "reference": "actual-master",
        "decision": "accepted",
        "work": work,
        "target": target,
        "proposal_sha256": sha256(execution.canonical_json(proposal)),
    }
    grant = {
        "id": "conditional-closeout",
        "kind": "conditional-closeout",
        "target": target,
        "paths": [path],
        "consumed": False,
        "epic": work["epic"],
        "owner": work["workflow_owner"],
    }
    packet = {
        "proposal": proposal,
        "acceptance": acceptance,
        "grant": grant,
        "snapshot": {"target": target, "base": base, "changes": changes},
    }
    f.assignment["authority"].update(
        commit_grants=[grant],
        user_directions=[acceptance],
        writer_grant={"id": "writer", "target": target, "paths": [path]},
    )
    f.assignment["target"]["procedure_plan"]["effects"] = ["work"]
    f.assignment["authority"]["effects"] = ["work"]
    a5_authors(f, node)
    predecessor = "epic-record-decision" if repair else "epic-master-decision"
    choice = validation_forward(
        f,
        predecessor,
        "record-defect" if repair else "accepted",
        node,
        wrapped=True,
        effect="rework" if repair else "advance",
    )
    change = {
        "kind": "declared",
        "target_attempt_id": "current",
        "trace_sequence": 7,
        "from_graph_node_id": predecessor,
        "to_graph_node_id": node,
        "reactivated": False,
    }
    validation_observe(
        f, node, decisions=(choice,), reworks=(change,) if repair else ()
    )
    select_validation_original(f, source, packet)
    select_validation_original(f, "epic-promotion-plan", proposal)
    f.select(source, "closeout-effect", "choice", "records-due")
    select_validation_check(
        f,
        source,
        "accepted-closeout-readiness",
        "fail" if mode == "repair-no-readiness" else "pass",
    )
    (f.repository / path).write_bytes(b"approved" if repair else b"previous")

    def inspect(repo, *args):
        assert repo == f.repository
        if args[0] == "rev-parse":
            return base.encode()
        assert args[0] == "status"
        return b" M record.md\0" if repair else b""

    monkeypatch.setattr(execution, "handler_git", inspect)
    if mode == "repair-no-readiness":
        with pytest.raises(
            BundleError, match="selected closeout readiness did not pass"
        ):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["mode"] == "new-commit"
    assert result["phase_skills"] == [] and "commit_grants" not in result["authority"]


@pytest.mark.parametrize(
    "origin,fault",
    [
        ("issues", None),
        ("more-fix", None),
        ("issues", "missing-correction"),
        ("issues", "wrong-use"),
        ("issues", "spent-confirmation"),
        ("issues", "uncertain"),
        ("issues", "settled"),
        ("more-fix", "settled"),
        ("more-fix", "retained-session"),
        ("more-fix", "foreign-session"),
        ("more-fix", "missing-original-fence"),
        ("more-fix", "copied-transition"),
        ("more-fix", "mode-mismatch"),
        ("more-fix", "fresh-missing-link"),
        ("issues", "fresh-copied-link"),
        ("more-fix", "fresh-target"),
        ("more-fix", "fresh-mode"),
        ("first-view", None),
        ("issues", "member-author"),
        ("first-view", "retained-session"),
        ("issues", "fresh-duplicate"),
    ],
)
def test_a5_packaged_handler_validation_confirmation_is_separate_and_exact(
    packaged_handler_validation, origin, fault
):
    f = packaged_handler_validation
    if fault == "member-author":
        packaged_early_entry(
            f, plan="reviewed-member-origin", handle="member-succession-ee"
        )
    retained = fault in {
        "retained-session",
        "foreign-session",
        "missing-original-fence",
    }
    original_session = "earlier-validation" if retained else "workflow"
    consumed = retained or fault in {
        "settled",
        "copied-transition",
        "mode-mismatch",
        "member-author",
    }
    node = "epic-current-issues" if consumed else "epic-review-herdr"
    target = f.assignment["target"]["candidate"]
    work = execution.work_identity(f.assignment)
    scope = {
        "work": work,
        "candidate": target,
        "goal_revision": 1,
        "finding_digest": sha256(b"original findings"),
        "permitted_delta": ["owned.md"],
    }
    exact = {
        **scope,
        "route": "herdr",
        "ordinal": 5,
        "kind": "remediation-confirmation",
        "mode": "confirmation-only",
    }
    direction = {
        "source": "user",
        "decision": "fix-and-review",
        "reference": "confirmation-use",
        "scope": exact,
        "consumed": fault == "spent-confirmation",
    }
    corrected = {
        "source": "user",
        "decision": "fix-and-review",
        "reference": "correction-use",
        "scope": {
            "work": work,
            "target": target,
            "goal_revision": 1,
            "next_confirmation": exact,
        },
        "consumed": False,
    }
    f.assignment["authority"].setdefault("user_directions", []).extend(
        [direction, corrected]
    )
    audit = a6_original(
        f.repository,
        "current-frozen-audit.json",
        {
            "work": work,
            "candidate": target,
            "goal_revision": 1,
            "ordinal": 5,
            "mode": "confirmation-only",
            "coverage": "complete",
            "scope": scope,
        },
    )
    frozen = a6_original(
        f.repository,
        "current-frozen-finding.json",
        {
            "work": work,
            "candidate": target,
            "ordinal": 5,
            "scope": scope,
            "triggering_findings": ["original"],
            "permitted_delta": ["owned.md"],
            "affected_checks": ["exact original"],
        },
    )
    basis = {
        "review_scope": scope,
        "effective_route": "herdr",
        "prior_ordinal": 4,
        "next_ordinal": 5,
        "operation": "exact-review",
        "current_audit": audit,
        "frozen_correction": frozen,
        "confirmation_authority": direction,
        "original_correction_use": {
            "direction": corrected,
            "operation": "exact-correction",
        },
        "review_authority": f.assignment["authority"]["review"],
    }
    decision_node = {
        "issues": "epic-issues-decision",
        "first-view": "epic-first-view-decision",
        "more-fix": "epic-correction-decision",
    }[origin]
    option = "more-fix" if origin == "more-fix" else "owned-correction"
    decision = validation_forward(
        f,
        decision_node,
        option,
        "epic-correction-writer",
        item=origin == "more-fix",
        wrapped=origin == "more-fix",
        next_attempt="original-writer",
        revision=34 if retained else 23,
        effect="rework" if origin == "more-fix" else "advance",
        session_id=original_session,
    )
    route = {
        "graph_node_id": "epic-review-route",
        "attempt_id": "review-route-attempt",
        "trace_sequence": 6,
        "goal_revision": 1,
        "option_id": "prior-applies",
        "effect": "advance",
        "target_graph_node_id": node,
        "references": [
            {
                "source_graph_node_id": "epic-review-basis",
                "state": "resolved",
                "source_attempt_id": "epic-review-basis-attempt",
            }
        ],
    }
    validation_observe(
        f,
        node,
        *(
            (verification_trace(6, "epic-review-route", "review-route-attempt"),)
            if consumed
            else ()
        ),
        decisions=(route,)
        if retained
        else (route, decision)
        if consumed
        else (decision,),
    )
    checkpoint = f.qualification["current_action_checkpoint"]
    original_authority = checkpoint["validation_decisions"]["original-writer"]
    operation = basis["operation"]
    if consumed:
        _, selected, _ = handler_review_case("prior", 5)
        receipt = selected["technical_review"]
        receipt.update(
            work=work,
            checked_target=target,
            operation=operation,
            findings_sha256=sha256(execution.canonical_json([])),
        )
        provider = {
            "route": "native",
            "public_handle": "provider",
            "runtime_session": "provider-runtime",
        }
        receipt["terminal_receipt"].update(
            checked_target=target, operation=operation, instance=provider
        )
        receipt["counts"]["low"] = 0
        selected.update(findings=[], dispositions={}, authors=[provider])
        selected["confirmation_authority"] = {
            **direction,
            "consumed": True,
            "consumption": {
                "authority": direction["reference"],
                "scope": exact,
                "operation": operation,
                "reservation": "exact-reservation",
            },
        }
        if retained:
            selected["original_session"] = original_session
            if fault != "foreign-session":
                f.assignment["authority"]["validation_review_originals"] = [
                    {
                        "session_id": original_session,
                        "receipt_sha256": sha256(execution.canonical_json(receipt)),
                        "target": target,
                        "work": work,
                    }
                ]
        basis.update(prior_ordinal=5, prior_review=selected)
        authors = a5_authors(f, node)
        selected["authors"].append(
            {
                "route": "native",
                "public_handle": "original-ui-author",
                "runtime_session": "original-author-runtime",
            }
        )
        select_validation_original(
            f,
            "epic-first-view-basis",
            {
                "work_authors": {
                    "authors": list(authors),
                    "target": target,
                    "reports": authors,
                },
            },
        )
    select_validation_original(f, "epic-review-basis", basis)
    first = a6_original(
        f.repository, "original-correction.json", {"reference": "exact-correction"}
    )
    result = a6_original(
        f.repository,
        "settled-correction.json",
        {
            "reference": "exact-correction",
            "request_sha256": first["sha256"],
            "settled": True,
            "correction_resolution": {
                "direction": "another" if fault == "wrong-use" else "correction-use",
                "scope": corrected["scope"],
                "operation": "exact-correction",
                "execution_settled": True,
                "descendants_settled": True,
            },
        },
    )
    operations = [
        {
            "kind": "review",
            "subject": "exact-review",
            "operation": "exact-review",
            "route": "herdr",
            "target": target,
            "session_id": original_session,
            "goal_revision": 1,
            "attempt_id": "current",
            "observed_revision": None
            if fault == "missing-original-fence"
            else 41
            if retained
            else 30,
            "placement": node,
            "authority": "confirmation-use",
            "scope": exact,
            "state": "uncertain" if fault == "uncertain" else "not-submitted",
        }
    ]
    if fault != "missing-correction":
        operations.append(
            {
                "kind": "correction",
                "subject": "exact-correction",
                "operation": "exact-correction",
                "session_id": original_session,
                "goal_revision": 1,
                "state": "settled-verified",
                "writer_attempt": "original-writer",
                "authority": corrected["reference"],
                "scope": corrected["scope"],
                "request": first,
                "result": result,
            }
        )
    checkpoint["handler_operations"] = operations
    if not consumed:
        operations[0].update(
            reference="exact-reservation",
            authorizing_request=original_authority["request"],
            authorizing_target_attempt="original-writer",
            authorizing_with_observation=origin == "more-fix",
        )
        if fault == "fresh-missing-link":
            del operations[0]["authorizing_request"]
        elif fault == "fresh-copied-link":
            operations[0]["authorizing_request"] = a6_original(
                f.repository, "fresh-copied.json", {"attempt_id": "other"}
            )
        elif fault == "fresh-target":
            operations[0]["authorizing_target_attempt"] = "other"
        elif fault == "fresh-mode":
            operations[0]["authorizing_with_observation"] = False
        elif fault == "fresh-duplicate":
            operations.append(
                {
                    **operations[0],
                    "reference": "duplicate",
                    "subject": "other",
                    "operation": "other",
                }
            )
        if fault and fault.startswith("fresh-"):
            with pytest.raises(
                BundleError, match="original correction transition|one exact operation"
            ):
                f.consume()
            return
    if consumed:
        original_request = original_authority["request"]
        if fault == "copied-transition":
            original_request = a6_original(
                f.repository,
                "unrelated-decision.json",
                {
                    **execution.handler_pinned_body(f.repository, original_request),
                    "attempt_id": "unrelated",
                },
            )
        request = a6_original(
            f.repository, "confirmation-request.json", {"reference": operation}
        )
        original = a6_original(
            f.repository,
            "confirmation-result.json",
            {
                "reference": operation,
                "request_sha256": request["sha256"],
                "settled": True,
                "technical_review": receipt,
            },
        )
        operations[0].update(
            state="settled-verified",
            request=request,
            result=original,
            reference="exact-reservation",
            direction=selected["confirmation_authority"],
            user_direction=a6_original(
                f.repository, "unused-confirmation.json", direction
            ),
            authorizing_request=original_request,
            authorizing_target_attempt="original-writer",
            authorizing_with_observation=(
                origin == "more-fix" and fault != "mode-mismatch"
            ),
        )
        if fault not in {"settled", "retained-session", "member-author"}:
            with pytest.raises(
                BundleError,
                match="original correction transition|original confirmation transition|authorized original session|no original session revision",
            ):
                f.consume()
            return
        response = f.consume()
        if fault == "member-author":
            assert any("archive-author-task-delivery" in call for call in f.calls)
            assert any("archive-author-task-commit" in call for call in f.calls)
        assert response["handler_validation"]["technical_review"] == receipt
        assert response["handler_validation"]["status"] == "instance-required"
        assert response["dispatch"] is None and response["phase_skills"] == []
        return
    if fault in {"missing-correction", "wrong-use", "spent-confirmation"}:
        with pytest.raises(
            BundleError,
            match="observed operation|separately settled|confirmation authority",
        ):
            f.consume()
        return
    response = f.consume()
    assert response["handler_validation"]["status"] == (
        "recover-original" if fault else "ready"
    )
    assert bool(response["phase_skills"]) is (fault is None)
    assert response["dispatch"] is None


@pytest.mark.parametrize(
    "node,fault",
    [
        ("epic-first-view-basis", None),
        ("epic-first-view-basis", "foreign"),
        ("epic-project-review", None),
        ("epic-project-review", "foreign"),
    ],
)
def test_a5_packaged_handler_validation_independent_assessment_relay(
    packaged_handler_validation, node, fault
):
    f = packaged_handler_validation
    source = (
        "epic-integration-assessment"
        if node == "epic-first-view-basis"
        else "epic-closeout-assessment"
    )
    validation_observe(
        f,
        node,
        verification_trace(5, source, f"{source}-attempt"),
        verification_trace(4, "epic-promotion-plan", "epic-promotion-plan-attempt"),
    )
    report = ordinary_original(
        {
            "placement": source,
            "scope": source,
            "producer": "actual-ee",
            "session_id": "workflow",
            "attempt_id": f"{source}-attempt",
            "work": execution.work_identity(f.assignment),
            "target": "different" if fault else f.assignment["target"]["candidate"],
        },
        evaluator=True,
    )
    report["native"].update(route="native", runtime_session="independent-ee-instance")
    report["findings"] = []
    if node == "epic-project-review":
        proposal = a5_validation_completed(
            f,
            "epic-promotion-plan",
            {"target": f.assignment["target"]["candidate"]},
            revision=16,
            successor=source,
        )["artifact"]
        report["target"]["closeout_proposal"] = proposal
        report["assignment"]["target"]["closeout_proposal"] = proposal
        actual = a5_validation_completed(
            f,
            source,
            report,
            revision=20,
            producer="actual-ee",
            scope=source,
        )["artifact"]
    else:
        actual = select_validation_original(
            f, source, report, producer="actual-ee", scope=source
        )
    if fault:
        with pytest.raises(
            BundleError,
            match="selected producer|different candidate|exact independent closeout",
        ):
            f.consume()
        return
    assert f.consume()["handler_validation"]["assessment"] == actual


@pytest.mark.parametrize("mode", ["rendered", "grant", "effect", "paths", "descendant"])
def test_a6_packaged_handler_validation_exact_correction_writer_dispatch(
    packaged_handler_validation, mode
):
    from adaptive_roles import _writer_fence
    from test_adaptive_roles_unit import slot_claim

    f = packaged_handler_validation
    node, writer = "epic-correct", "epic-correction-writer"
    origin = "epic-first-view-decision"
    writer_attempt = f"{writer}-attempt"
    validation_observe(f, node)
    target = f.assignment["target"]
    _, reference = a8_first_view_original(
        f, target["candidate"], "initial-basis", "epic-first-view-decision-attempt", 19
    )
    decision = validation_forward(
        f,
        origin,
        "owned-correction",
        writer,
        next_attempt=writer_attempt,
        revision=23,
        item=False,
        references=(reference,),
        sequence=4,
    )
    validation_observe(
        f,
        node,
        verification_trace(5, writer, writer_attempt),
        verification_trace(3, "epic-first-view-basis", "initial-basis"),
        decisions=(decision,),
    )
    path = ["owned.md"]
    slot = f.binding["nodes"][node]["role_slots"][0]
    claim = slot_claim(f.assignment, slot, "exact-writer")
    target = f.assignment["target"]
    target.update(
        plan="correction-plan", writer_scope={"plan": "correction-plan", "paths": path}
    )
    target["role_evidence"] = {
        node: {
            "instances": {slot["selector"]: [claim]},
            "descendant": False,
            "modifying_descendants": [
                {"reference": "earlier", "settled": mode != "descendant"}
            ],
        }
    }
    scoped = copy.deepcopy(f.assignment)
    scoped["work"].update(assignment_scope=node, display_role=slot["role"])
    scoped["procedure"] = {"native": f.observation["status"], "node": node}
    grant = {
        **_writer_fence(
            scoped, claim["observation"], target["plan"], path, slot["selector"]
        ),
        "active": True,
        "reference": "exact-grant",
        "target": target["candidate"],
    }
    f.assignment["authority"].update(
        writer_grant=grant,
        writer_grants=[{**grant, "reference": "other-grant"}]
        if mode == "grant"
        else [grant],
        effects=["covered-work"] if mode == "effect" else ["work"],
    )
    if mode == "paths":
        target["writer_scope"]["paths"] = ["outside.md"]
    select_validation_original(
        f,
        writer,
        {
            "source_decision": origin,
            "writer_attempt": writer_attempt,
            "scope": {
                "target": target["candidate"],
                "paths": path,
                "work": execution.work_identity(f.assignment),
                "goal_revision": 1,
                "findings_sha256": sha256(execution.canonical_json(a8_findings())),
            },
            "operation": "correction-operation",
            "grant": grant,
        },
    )
    if mode != "rendered":
        with pytest.raises(BundleError, match="paths or effects|modifying descendants"):
            f.consume()
        return
    result = f.consume()
    assert result["status"] == "dispatch-ready"
    assert result["dispatch"]["authority"]["writer_grant"] == grant
    assert result["dispatch"]["authority"]["effects"] == ["work"]
    assert result["dispatch"]["target"]["writer_scope"]["paths"] == path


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


@pytest.mark.parametrize("mode", ["pass", "failed", "copied-proposal", "foreign-relay"])
@pytest.mark.parametrize("entry", ["decision", "acceptance"])
def test_a6_packaged_handler_validation_project_readiness(
    packaged_handler_validation, entry, mode
):
    f = packaged_handler_validation
    decision_node, relay, assessment, promotion = (
        "epic-project-decision",
        "epic-project-review",
        "epic-closeout-assessment",
        "epic-promotion-plan",
    )
    node = decision_node if entry == "decision" else "epic-master-acceptance"
    decisions = (
        ()
        if entry == "decision"
        else (
            validation_forward(
                f, decision_node, "ready", node, item=False, wrapped=True
            ),
        )
    )
    validation_observe(
        f,
        node,
        verification_trace(5, relay, f"{relay}-attempt"),
        verification_trace(4, assessment, f"{assessment}-attempt"),
        verification_trace(3, promotion, f"{promotion}-attempt"),
        decisions=decisions,
    )
    proposal, original, _ = a7_project_originals(f, mode)
    f.select(relay, "project-state", "choice", "ready")
    a5_validation_completed(
        f,
        relay,
        {
            "verdict": "pass",
            "assessment": proposal if mode == "foreign-relay" else original,
        },
        revision=25,
        successor=decision_node,
    )
    a5_native_recipes(f, "ready")
    if entry == "acceptance":
        if mode != "pass":
            with pytest.raises(BundleError, match="independent closeout assessment"):
                f.consume()
        else:
            assert (
                f.consume()["handler_validation"]["status"]
                == "ready-for-actual-acceptance"
            )
        return
    result = f.consume()
    if mode == "pass":
        assert result["handler_validation"]["option"] == "ready"
        assert [row["argv"][3] for row in result["mutation_templates"]] == ["ready"]
    else:
        assert (
            "independent closeout assessment" in result["handler_validation"]["reason"]
        )
        assert result["mutation_templates"] == []
        assert result["guidance"]["allowed_option_ids"] == []
    assert result["dispatch"] is None


@pytest.mark.parametrize("mode", ["unavailable", "available", "copied", "missing"])
@pytest.mark.parametrize("entry", ["decision", "stopped"])
def test_a6_packaged_handler_validation_stop_requires_actual_unavailable_assessment(
    packaged_handler_validation, mode, entry
):
    f = packaged_handler_validation
    candidate = "epic-correction-assessment"
    basis = "epic-correction-basis"
    decision = "epic-correction-decision"
    node = decision if entry == "decision" else "epic-stopped-basis"
    cause = "assessment-unavailable"
    reason = "The original correction assessment did not return a report"
    facts = {"state": "unavailable", "reason": reason, "report": None}
    selection = {"option": "blocked", "stop-kind": cause, "reason": reason}
    previous = {
        "graph_node_id": decision,
        "attempt_id": f"{decision}-attempt",
        "trace_sequence": 6,
        "target_graph_node_id": "epic-stopped-basis",
        "option_id": "blocked",
        "reason": reason,
        "references": [
            {
                "source_graph_node_id": basis,
                "source_attempt_id": f"{basis}-attempt",
                "state": "resolved",
            },
        ],
    }
    validation_observe(
        f,
        node,
        *(
            (verification_trace(6, decision, f"{decision}-attempt"),)
            if entry == "stopped"
            else ()
        ),
        verification_trace(5, basis, f"{basis}-attempt"),
        verification_trace(4, candidate, f"{candidate}-attempt"),
        decisions=(previous,) if entry == "stopped" else (),
    )
    if mode != "missing":
        f.select(candidate, "candidate-state", "choice", "candidate")
        f.select(
            candidate,
            "assessment-state",
            "choice",
            "available" if mode == "available" else "unavailable",
        )
        if mode == "available":
            # The original producer still has a real selected evaluator result.
            select_validation_original(
                f, candidate, {"actual": "available report"}, "evaluator-assessment"
            )
            select_validation_check(f, candidate, "evaluator-group-result", "fail")
        a5_validation_completed(
            f,
            candidate,
            {
                "assessment": {**facts, "reason": "Another attempt failed"}
                if mode == "copied"
                else facts,
            },
            revision=21,
            successor=basis,
        )
    for item, value in (
        ("group-state", "blocked"),
        ("grant-kind", "none"),
        ("grant-status", "blocked"),
        ("assessment-state", "unavailable"),
        ("candidate-state", "candidate"),
    ):
        f.select(basis, item, "choice", value)
    select_validation_check(f, basis, "epic-correction-group-current", "inconclusive")
    a5_validation_completed(
        f, basis, {"assessment": facts}, revision=24, successor=decision
    )
    if entry == "decision":
        f.qualification["current_action_checkpoint"]["validation_decision"] = selection
        a5_native_recipes(f, "blocked")
    else:
        f.select(decision, "stop-kind", "choice", cause)
    if mode != "unavailable":
        with pytest.raises(
            BundleError, match="contradicts the actual|exact original producer"
        ):
            f.consume()
        return
    control = f.consume()["handler_validation"]
    if entry == "stopped":
        assert control == {"status": "verified-stop-cause", "cause": cause}
    else:
        assert control["status"] == "checked-selection"
        assert control["option"] == "blocked"


@pytest.mark.parametrize("phase", ["integration", "closeout"])
def test_a6_packaged_handler_validation_assessment_dispatch_binds_original(
    packaged_handler_validation, phase
):
    f = packaged_handler_validation
    f.assignment["work"]["task"] = None
    early_actor = packaged_early_entry(
        f, plan="approved-validation-plan", handle="independent-ee"
    )
    node = f"epic-{phase}-assessment"
    placement = "epic-check-plan" if phase == "integration" else "epic-promotion-plan"
    validation_observe(
        f, node, verification_trace(3, placement, f"{placement}-attempt")
    )
    target = f.assignment["target"]["candidate"]
    if phase == "integration":
        check_plan, _ = a6_check_records(f, target, "original-due")
        original = a5_validation_completed(
            f, placement, check_plan, revision=17, successor="epic-check-route"
        )
        for upstream in ("epic-delivery", "epic-context"):
            select_validation_original(f, upstream, {"target": target})
        field = "integration_check_plan"
    else:
        original = a5_validation_completed(
            f, placement, {"target": target}, revision=17
        )
        field = "closeout_proposal"
    a5_authors(f, node)
    evidence = f.assignment["target"]["role_evidence"][node]
    evidence.update(
        early_ee_observation=early_actor,
        peer_views_withheld=True,
    )
    result = f.consume()
    assert result["status"] == "dispatch-ready"
    assert result["dispatch"]["target"][field] == original["artifact"]
    assert result["dispatch"]["authority"]["effects"] == []


def a7_artifact_value(pin):
    return {
        "location_type": "path",
        "location": pin["path"],
        "size_bytes": pin["bytes"],
        "sha256_digest": pin["sha256"],
        "media_type": pin["media_type"],
    }


def a7_block_template(f, *, stale=False, pending=False):
    current = f.observation["status"]["current"]
    current["blockers_total"] = int(pending)
    f.native_reads["status", "--verbose"][1]["current"] = copy.deepcopy(current)
    fences = {
        "workspace_uuid": "workspace",
        "session_id": "workflow",
        "session_revision": 29 if stale else 30,
        "attempt_id": "current",
    }
    template = {
        "command": "session.block",
        "argv": [
            "podway",
            "block",
            "--reason",
            "<reason>",
            "--if-workspace-uuid",
            "workspace",
            "--if-session-id",
            "workflow",
            "--if-session-revision",
            str(fences["session_revision"]),
            "--if-attempt",
            "current",
            "--idempotency-key",
            "<idempotency-key>",
        ],
        "preconditions": fences,
        "authority": "optimistic_concurrency_only",
        "idempotency_key_required": True,
        "requires_explicit_authorization": False,
    }
    f.observation["mutation_templates"] += [
        template,
        {"command": "session.cancel"},
        {"command": "session.retry"},
        {"command": "session.reset"},
    ]
    f.observation["guidance"]["allowed_actions"] += [
        "session.block",
        "session.cancel",
        "session.retry",
        "session.reset",
    ]
    return template


@pytest.mark.parametrize(
    "option,assessment_mode,expected",
    [
        ("ready", "pass", True),
        ("ready", "failed", False),
        ("ready", "foreign-relay", False),
        ("record-revision", "failed", True),
        ("integration-gap", "failed", True),
        ("blocked", "failed", True),
        (None, "pass", False),
    ],
)
def test_a7_packaged_handler_validation_fences_active_project_relay(
    packaged_handler_validation, option, assessment_mode, expected
):
    f = packaged_handler_validation
    relay, assessment, promotion = (
        "epic-project-review",
        "epic-closeout-assessment",
        "epic-promotion-plan",
    )
    validation_observe(
        f,
        relay,
        verification_trace(5, assessment, f"{assessment}-attempt"),
        verification_trace(3, promotion, f"{promotion}-attempt"),
    )
    proposal, report, verdict = a7_project_originals(f, assessment_mode)
    active_report = a6_original(
        f.repository,
        "active-project.json",
        {
            "assessment": proposal if assessment_mode == "foreign-relay" else report,
            "verdict": verdict,
        },
    )
    f.observation.update(
        active_items=[
            {
                "item_id": "project-state",
                "type": "choice",
                "revision": int(option is not None),
                "value": option,
                "satisfied": option is not None,
                "value_truncated": False,
            },
            {
                "item_id": "original-evidence",
                "type": "artifact",
                "revision": 1,
                "value": a7_artifact_value(active_report),
                "satisfied": True,
                "value_truncated": False,
            },
        ],
        active_items_total=2,
        active_items_truncated=False,
        mutation_templates=[
            {"command": "session.complete", "argv": ["podway", "complete"]},
            {
                "command": "item.set",
                "argv": ["podway", "set", "project-state", "<choice>"],
            },
        ],
    )
    f.observation["guidance"].update(
        allowed_actions=["session.complete", "item.set"],
        suggestions=f.observation["mutation_templates"],
    )
    response = f.consume()
    assert response["dispatch"] is None
    assert ("session.complete" in response["guidance"]["allowed_actions"]) is expected
    assert (
        "session.complete" in {t["command"] for t in response["mutation_templates"]}
    ) is expected
    assert "item.set" in response["guidance"]["allowed_actions"]
    if expected:
        assert response["handler_validation"]["option"] == option


@pytest.mark.parametrize(
    "mode",
    [
        "ready",
        "ready-conflict",
        "foreign-nonready",
        "invalid-ee",
        "invalid-ee-origin",
        "invalid-ee-herdr",
        "invalid-relay",
        "unknown-ee-assignment",
        "unknown-ee-receipt",
        "unknown-relay-receipt",
        "stale",
        "open",
        "record-revision",
        "integration-gap",
        "blocked",
    ],
)
def test_a7_packaged_handler_validation_settled_project_conflict_has_only_fenced_block(
    packaged_handler_validation, mode
):
    f = packaged_handler_validation
    node, relay, assessment, promotion = (
        "epic-project-decision",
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
    proposal, report, verdict = a7_project_originals(
        f,
        "pass"
        if mode == "ready"
        else mode
        if mode
        in {
            "invalid-ee",
            "invalid-ee-origin",
            "invalid-ee-herdr",
            "unknown-ee-assignment",
        }
        else "failed",
    )
    allowed = mode in {"ready", "record-revision", "integration-gap", "blocked"}
    native_choice = {
        "foreign-nonready": "integration-gap",
        "invalid-ee": "record-revision",
        "invalid-ee-origin": "integration-gap",
        "invalid-ee-herdr": "blocked",
        "invalid-relay": "blocked",
        "unknown-ee-assignment": "record-revision",
        "unknown-ee-receipt": "integration-gap",
        "unknown-relay-receipt": "blocked",
    }.get(mode, mode if allowed else "ready")
    f.select(relay, "project-state", "choice", native_choice)
    a5_validation_completed(
        f,
        relay,
        ["malformed original relay"]
        if mode == "invalid-relay"
        else {
            "assessment": proposal if mode == "foreign-nonready" else report,
            "verdict": verdict,
        },
    )
    a5_native_recipes(f, native_choice)
    raw = a7_block_template(f, stale=mode == "stale", pending=mode == "open")
    if mode == "unknown-ee-assignment":
        with pytest.raises(
            BundleError, match="Complete original assignment is required"
        ) as error:
            f.consume()
        assert error.value.code != "project-relay-conflict"
        return
    if mode in {"unknown-ee-receipt", "unknown-relay-receipt"}:
        missing = assessment if mode == "unknown-ee-receipt" else relay
        lookup = (
            "outcome",
            "lookup",
            "--idempotency-key",
            f"completed-{missing}",
            "--if-workspace-uuid",
            "workspace",
        )
        f.native_reads[lookup][1]["found"] = False
        with pytest.raises(
            BundleError, match="native completion was not verified"
        ) as error:
            f.consume()
        assert error.value.code != "project-relay-conflict"
        return
    result = f.consume()
    assert result["dispatch"] is None and result["phase_skills"] == []
    assert result["procedure"]["session"]["lifecycle"] == "running"
    assert result["procedure"]["current"]["node"]["graph_node_id"] == node
    if allowed:
        assert result["handler_validation"]["option"] == native_choice
        assert result["guidance"]["allowed_option_ids"] == [native_choice]
        return
    assert result["handler_validation"]["status"] == "project-relay-conflict"
    assert result["guidance"]["allowed_option_ids"] == []
    if mode in {
        "ready-conflict",
        "foreign-nonready",
        "invalid-ee",
        "invalid-ee-origin",
        "invalid-ee-herdr",
        "invalid-relay",
    }:
        [block] = result["mutation_templates"]
        assert result["guidance"]["allowed_actions"] == ["session.block"]
        assert block["preconditions"] == raw["preconditions"]
        assert block["argv"][3] == result["handler_validation"]["reason"]
        assert block["argv"][4:] == raw["argv"][4:]
    else:
        assert result["mutation_templates"] == []
        assert result["guidance"]["allowed_actions"] == []


def a7_completed_history(
    f,
    node,
    body,
    attempt,
    revision,
    successor,
    successor_attempt,
    *,
    extra=(),
    attempt_number=1,
):
    current = f.observation["guidance"]["readback"]
    f.observation["guidance"]["readback"] = []
    try:
        return a5_validation_completed(
            f,
            node,
            body,
            revision=revision,
            successor=successor,
            extra=extra,
            attempt_id=attempt,
            successor_attempt=successor_attempt,
            attempt_number=attempt_number,
        )
    finally:
        f.observation["guidance"]["readback"] = current


def a7_review_history(f, attempt, work, target, successor):
    basis, selected, _ = handler_review_case("prior", 4)
    scope = basis["review_scope"]
    scope.update(work=work, candidate=target)
    receipt = selected["technical_review"]
    receipt.update(
        work=work,
        checked_target=target,
        findings_sha256=sha256(execution.canonical_json([])),
    )
    receipt["terminal_receipt"]["checked_target"] = target
    receipt["counts"]["low"] = 0
    selected.update(findings=[], dispositions={})
    operation = receipt["operation"]
    request = a6_original(
        f.repository, "historic-review-request.json", {"reference": operation}
    )
    result = a6_original(
        f.repository,
        "historic-review-result.json",
        {
            "reference": operation,
            "request_sha256": request["sha256"],
            "settled": True,
            "technical_review": receipt,
        },
    )
    checkpoint = f.qualification["current_action_checkpoint"]
    checkpoint["handler_operations"].append(
        {
            "kind": "review",
            "subject": operation,
            "operation": operation,
            "session_id": "workflow",
            "goal_revision": 1,
            "state": "settled-verified",
            "request": request,
            "result": result,
        }
    )
    a7_completed_history(
        f,
        "epic-current-issues",
        {
            "technical_review": receipt,
            "review_original": {"basis": basis, "selected": selected, "path": "prior"},
        },
        attempt,
        7,
        "epic-issues-decision",
        successor,
    )
    return receipt


def a8_findings():
    return [{"id": "original-scope", "summary": "Actual original scoped finding"}]


def a8_first_view_original(
    f,
    target,
    attempt,
    decision,
    revision,
    *,
    number=1,
    visible=False,
    route="owned-correction",
):
    node = "epic-first-view-basis"
    body = {"target": target, "findings": a8_findings()}
    successor = "epic-first-view-decision"
    if visible:
        original = a5_validation_completed(
            f,
            node,
            body,
            revision=revision,
            successor=successor,
            attempt_id=attempt,
            successor_attempt=decision,
            attempt_number=number,
            extra=({"item_id": "first-view-route", "type": "choice", "value": route},),
        )
    else:
        original = a7_completed_history(
            f,
            node,
            body,
            attempt,
            revision,
            successor,
            decision,
            attempt_number=number,
            extra=({"item_id": "first-view-route", "type": "choice", "value": route},),
        )
    original["source"]["target"] = target
    lookup = (
        "outcome",
        "lookup",
        "--idempotency-key",
        f"completed-{attempt}",
        "--if-workspace-uuid",
        "workspace",
    )
    reference = f.native_reads[lookup][1]["outcome"]["response"]["result"][
        "observation"
    ]["guidance"]["readback"][0]
    return original, {key: value for key, value in reference.items() if key != "items"}


def a7_direction(f, work, target, name):
    findings = sha256(execution.canonical_json(a8_findings()))
    scope = {
        "work": work,
        "target": target,
        "paths": ["owned.md"],
        "goal_revision": 1,
        "findings_sha256": findings,
        "next_confirmation": {
            "work": work,
            "goal_revision": 1,
            "candidate": target,
            "route": "herdr",
            "ordinal": 5,
            "kind": "remediation-confirmation",
            "mode": "confirmation-only",
            "permitted_delta": ["owned.md"],
            "finding_digest": findings,
        },
    }
    return {
        "source": "user",
        "decision": "fix-and-review",
        "reference": name,
        "scope": scope,
        "consumed": False,
    }


def a7_restored_trip(
    f, work, index, writer_target, committed_target, parent, commit, tree
):
    checkpoint = f.qualification["current_action_checkpoint"]
    seq = index * 20
    base_revision = 10 + 25 * (index - 1)
    ids = {
        name: f"{name}-{index}"
        for name in (
            "writer",
            "correct",
            "focus",
            "assessment",
            "basis",
            "accepted",
            "commit",
            "postcommit",
            "restore",
            "evidence",
            "origin",
        )
    }
    owner = "epic-issues-decision" if index == 1 else "epic-first-view-decision"
    direction = a7_direction(f, work, writer_target, f"historical-one-shot-{index}")
    f.assignment["authority"]["user_directions"].append(direction)
    writer_packet = {
        "source_decision": owner,
        "writer_attempt": ids["writer"],
        "scope": direction["scope"],
        "grant": {
            "target": writer_target,
            "paths": ["owned.md"],
            "reference": f"writer-grant-{index}",
        },
        "operation": f"writer-operation-{index}",
        "direction": direction,
    }
    references = ()
    if index > 1:
        _, reference = a8_first_view_original(
            f,
            writer_target,
            f"historic-first-view-{index}",
            ids["origin"],
            base_revision - 2,
            number=index,
        )
        references = (reference,)
    origin = validation_forward(
        f,
        owner,
        "owned-correction",
        "epic-correction-writer",
        attempt_id=ids["origin"],
        next_attempt=ids["writer"],
        revision=base_revision,
        sequence=seq - 10,
        item=False,
        references=references,
    )
    a7_completed_history(
        f,
        "epic-correction-writer",
        writer_packet,
        ids["writer"],
        base_revision + 2,
        "epic-correct",
        ids["correct"],
        attempt_number=index,
    )
    a7_completed_history(
        f,
        "epic-correct",
        {
            "target": {"candidate": committed_target},
            "results": [{"candidate-state": "candidate"}],
            "settlement": {"execution_settled": True, "descendants_settled": True},
        },
        ids["correct"],
        base_revision + 4,
        "epic-focused-check",
        ids["focus"],
        attempt_number=index,
    )
    operation = writer_packet["operation"]
    request = a6_original(
        f.repository, f"{operation}-request.json", {"reference": operation}
    )
    result = a6_original(
        f.repository,
        f"{operation}-result.json",
        {
            "reference": operation,
            "request_sha256": request["sha256"],
            "settled": True,
            "correction_resolution": {
                "direction": direction["reference"],
                "scope": direction["scope"],
                "operation": operation,
                "execution_settled": True,
                "descendants_settled": True,
            },
        },
    )
    checkpoint["handler_operations"].append(
        {
            "kind": "correction",
            "subject": operation,
            "operation": operation,
            "session_id": "workflow",
            "goal_revision": 1,
            "state": "settled-verified",
            "request": request,
            "result": result,
            "scope": direction["scope"],
            "authority": direction["reference"],
            "writer_attempt": ids["writer"],
        }
    )
    path = "owned.md"
    changes = {
        path: {
            "before": sha256(parent.encode()),
            "after": sha256(commit.encode()),
            "before_mode": "100644",
            "after_mode": "100644",
        }
    }
    observed_checks = [{"id": "actual-checked", "outcome": "pass"}]
    group = {
        "scope": f"group-{index}",
        "outcome": "pass",
        "candidate": committed_target,
        "work": work,
        "due_checks": observed_checks,
    }
    acceptance = {
        "source": "epic-delegation",
        "work": work,
        "target": committed_target,
        "group_result_sha256": sha256(execution.canonical_json(group)),
        "change_sha256": sha256(execution.canonical_json(changes)),
    }
    operation = f"historical-commit-op-{index}"
    grant = {
        "id": f"historical-commit-{index}",
        "kind": "correction",
        "owner": work["workflow_owner"],
        "epic": work["epic"],
        "target": committed_target,
        "paths": [path],
        "consumed": True,
        "consumed_by": operation,
    }
    f.assignment["authority"]["commit_grants"].append(grant)
    f.assignment["authority"]["correction_acceptances"].append(acceptance)
    postimage = {
        "target": committed_target,
        "base": parent,
        "tree": tree,
        "commit": commit,
        "changes": changes,
        "residue_sha256": sha256(b""),
    }
    receipt = {
        "grant": grant["id"],
        "operation": operation,
        "commit": commit,
        "parent": parent,
        "tree": tree,
        "paths": [path],
        "effect_verified": True,
        "acceptance_sha256": sha256(execution.canonical_json(acceptance)),
    }
    packet = {
        "group_result": group,
        "acceptance": acceptance,
        "grant": grant,
        "snapshot": postimage,
        "original_commit": receipt,
        "proposal": f"actual-accepted-{index}",
    }
    request = a6_original(
        f.repository, f"{operation}-request.json", {"reference": operation}
    )
    result = a6_original(
        f.repository,
        f"{operation}-result.json",
        {
            "reference": operation,
            "request_sha256": request["sha256"],
            "commit_resolution": packet,
            "settled": True,
        },
    )
    checkpoint["handler_operations"].append(
        {
            "kind": "commit",
            "subject": grant["id"],
            "operation": operation,
            "session_id": "workflow",
            "goal_revision": 1,
            "state": "settled-verified",
            "placement": "epic-correction-commit",
            "attempt_id": ids["commit"],
            "request": request,
            "result": result,
        }
    )
    a7_completed_history(
        f,
        "epic-correction-postcommit",
        packet,
        ids["postcommit"],
        base_revision + 16,
        "epic-correction-postcommit-decision",
        ids["restore"],
        extra=[{"item_id": "postcommit-state", "type": "choice", "value": "restore"}],
        attempt_number=index,
    )
    at = f"2026-11-23T01:00:0{index}Z"
    restore = validation_forward(
        f,
        "epic-correction-postcommit-decision",
        "restore",
        "epic-evidence",
        attempt_id=ids["restore"],
        next_attempt=ids["evidence"],
        revision=base_revision + 18,
        sequence=seq - 1,
        effect="rework",
        wrapped=True,
        item=False,
        recorded_at=at,
        references=(
            {
                "source_graph_node_id": "epic-correction-postcommit",
                "source_attempt_id": ids["postcommit"],
                "state": "resolved",
            },
        ),
    )
    route = {
        "trace_sequence": seq,
        "kind": "declared",
        "from_graph_node_id": restore["graph_node_id"],
        "to_graph_node_id": "epic-evidence",
        "target_attempt_id": ids["evidence"],
        "reason": restore["reason"],
        "recorded_at": at,
        "reactivated": False,
    }
    stale = [
        verification_trace(
            seq - offset,
            node,
            ids[name],
            validity="stale",
            number=index if name != "origin" else 1,
        )
        for offset, node, name in (
            (10, owner, "origin"),
            (9, "epic-correction-writer", "writer"),
            (8, "epic-correct", "correct"),
            (7, "epic-focused-check", "focus"),
            (6, "epic-correction-assessment", "assessment"),
            (5, "epic-correction-basis", "basis"),
            (4, "epic-correction-decision", "accepted"),
            (3, "epic-correction-commit", "commit"),
            (2, "epic-correction-postcommit", "postcommit"),
            (1, "epic-correction-postcommit-decision", "restore"),
        )
    ]
    if index > 1:
        stale.append(
            verification_trace(
                seq - 11,
                "epic-first-view-basis",
                f"historic-first-view-{index}",
                validity="stale",
                number=index,
            )
        )
    return ids, (origin, restore), route, stale


def a7_page_restore_history(f, verbose):
    limits = {
        "current_trace_history": 32,
        "stale_attempt_history": 1,
        "decision_history": 1,
        "rework_history": 6,
    }
    timelines = {key: verbose[key]["entries"] for key in limits}

    def page(before):
        output = copy.deepcopy(verbose)
        for key, rows in timelines.items():
            available = [
                row for row in rows if before is None or row["trace_sequence"] < before
            ]
            output[key] = verification_window(
                *available[: limits[key]], truncated=len(available) > limits[key]
            )
        return output

    schema = "podway.status-result/v5"
    f.native_reads["status", "--verbose"] = schema, page(None)
    for seq in {row["trace_sequence"] for rows in timelines.values() for row in rows}:
        argv = (
            "status",
            "--verbose",
            "--history-before",
            str(seq),
            "--if-session-id",
            "workflow",
        )
        f.native_reads[argv] = schema, page(seq)


@pytest.mark.parametrize(
    "case",
    [
        "first",
        "missing-direction",
        "consumed-direction",
        "fresh",
        "copied-restore",
        "missing-use",
        "consecutive",
        "restored-evidence",
        "first-view-writer",
        "different-live-selection",
        "missing-basis",
        "stale-basis",
        "foreign-basis",
        "wrong-route",
        "wrong-basis-digest",
        "finding-substitution",
        "consecutive-finding-substitution",
    ],
)
def test_a7_packaged_handler_validation_restores_before_first_view_writer(
    packaged_handler_validation, monkeypatch, case
):
    from adaptive_roles import _writer_fence
    from test_adaptive_roles_unit import slot_claim

    f = packaged_handler_validation
    node = (
        "epic-evidence"
        if case == "restored-evidence"
        else "epic-correction-writer"
        if case in {"first-view-writer", "different-live-selection"}
        else "epic-correct"
    )
    writer = "epic-correction-writer"
    work = execution.work_identity(f.assignment)
    target = f.assignment["target"]["candidate"]
    validation_observe(f, node, revision=90)
    f.assignment["authority"].update(
        commit_grants=[], correction_acceptances=[], user_directions=[]
    )
    checkpoint = f.qualification.setdefault("current_action_checkpoint", {})
    checkpoint["handler_operations"] = []
    stale, decisions, reworks = [], [], []
    ancestry = {}
    for index in range(
        1,
        3
        if case.startswith("consecutive")
        else 1
        if case in {"first", "first-view-writer", "different-live-selection"}
        else 2,
    ):
        parent = "a" * 40 if index == 1 else "b" * 40
        commit = "b" * 40 if index == 1 else "c" * 40
        tree = "d" * 40 if index == 1 else "e" * 40
        ancestry[commit] = (parent, tree)
        ids, decision_rows, rewrite, attempts = a7_restored_trip(
            f,
            work,
            index,
            f"prior-candidate-{index - 1}",
            f"prior-candidate-{index}",
            parent,
            commit,
            tree,
        )
        decisions.extend(decision_rows)
        reworks.append(rewrite)
        stale.extend(attempts)
    past = bool(reworks)
    if past:
        a7_review_history(f, "original-issues", work, "prior-candidate-0", "origin-1")
        stale.append(
            verification_trace(
                9, "epic-current-issues", "original-issues", validity="stale"
            )
        )
    if case.startswith("consecutive"):
        stale.append(
            verification_trace(20, "epic-evidence", "evidence-1", validity="stale")
        )
    if case == "copied-restore":
        reworks[-1] = {**reworks[-1], "reason": "another rework"}
    if case == "missing-use":
        checkpoint["handler_operations"] = [
            row
            for row in checkpoint["handler_operations"]
            if row.get("kind") != "correction"
        ]

    head = next(reversed(ancestry)) if ancestry else "a" * 40

    def git(repository, *args):
        assert repository == f.repository
        match args[0]:
            case "rev-parse":
                return (
                    ancestry[args[-1].split("^")[0]][1]
                    if args[-1].endswith("^{tree}")
                    else head
                ).encode()
            case "status" | "merge-base":
                return b""
            case "rev-list":
                return f"{args[-1]} {ancestry[args[-1]][0]}".encode()
            case "diff-tree":
                return b"owned.md\0"
            case "--literal-pathspecs":
                return f"100644 blob {args[3]}\towned.md\0".encode()
            case "cat-file":
                return args[-1].split(":")[0].encode()
            case _:
                pytest.fail(f"Unexpected Git read: {args}")

    monkeypatch.setattr(execution, "handler_git", git)

    seq = 20 * len(reworks)
    if node == "epic-evidence":
        arrived = f.observation["status"]["current"]["attempt"]
        arrived.update(attempt_id=ids["evidence"], attempt_number=2)
        active = verification_trace(
            seq, node, ids["evidence"], lifecycle="active", number=2
        )
        select_validation_original(f, "epic-context", {"target": target})
        a5_authors(f, node)
        slot = f.binding["nodes"][node]["role_slots"][0]
        f.assignment["target"]["role_evidence"][node].update(
            instances={
                slot["selector"]: [
                    slot_claim(f.assignment, slot, "restored-evidence-operator")
                ]
            },
            peer_views_withheld=True,
        )
        history = (active,)
    else:
        writer_attempt = "current" if node == writer else "new-current-writer"
        _, reference = a8_first_view_original(
            f,
            "foreign-candidate" if case == "foreign-basis" else target,
            "current-first-view-basis",
            "new-first-view",
            76,
            visible=node == writer and case != "different-live-selection",
            route="review-ready" if case == "wrong-route" else "owned-correction",
        )
        if case == "different-live-selection":
            a8_first_view_original(
                f,
                target,
                "other-first-view-basis",
                "different-first-view",
                75,
                visible=True,
            )
        if case == "wrong-basis-digest":
            reference["items_digest"] = sha256(b"another source digest")
        origin = validation_forward(
            f,
            "epic-first-view-decision",
            "owned-correction",
            writer,
            next_attempt=writer_attempt,
            revision=80,
            sequence=seq + 8 if past else 2,
            item=False,
            attempt_id="new-first-view",
            references=() if case == "missing-basis" else (reference,),
        )
        decisions.append(origin)
        active = verification_trace(
            origin["trace_sequence"] + (1 if node == writer else 2),
            node,
            "current",
            lifecycle="active",
        )
        history = [active]
        if node != writer:
            history.append(
                verification_trace(active["trace_sequence"] - 1, writer, writer_attempt)
            )
        view = verification_trace(
            origin["trace_sequence"] - 1,
            "epic-first-view-basis",
            "current-first-view-basis",
            validity="stale" if case == "stale-basis" else "valid",
        )
        (stale if case == "stale-basis" else history).append(view)
        if past:
            history.append(
                verification_trace(
                    seq, "epic-evidence", ids["evidence"], number=len(reworks) + 1
                )
            )
        direction = a7_direction(f, work, target, "new-one-shot")
        if case.endswith("finding-substitution"):
            substituted = sha256(
                execution.canonical_json([{"id": "different-finding"}])
            )
            direction["scope"]["findings_sha256"] = substituted
            direction["scope"]["next_confirmation"]["finding_digest"] = substituted
        path = direction["scope"]["paths"]
        grant = {"target": target, "paths": path, "reference": "current-write"}
        if node != writer:
            slot = f.binding["nodes"][node]["role_slots"][0]
            claim = slot_claim(f.assignment, slot, "current-exact-writer")
            f.assignment["target"].update(
                plan="exact-current-plan",
                writer_scope={"plan": "exact-current-plan", "paths": path},
            )
            f.assignment["target"]["role_evidence"] = {
                node: {
                    "instances": {slot["selector"]: [claim]},
                    "descendant": False,
                    "modifying_descendants": [],
                },
            }
            scoped = copy.deepcopy(f.assignment)
            scoped["work"].update(assignment_scope=node, display_role=slot["role"])
            scoped["procedure"] = {"native": f.observation["status"], "node": node}
            grant = {
                **_writer_fence(
                    scoped,
                    claim["observation"],
                    "exact-current-plan",
                    path,
                    slot["selector"],
                ),
                "target": target,
                "active": True,
                "reference": "current-write",
            }
            f.assignment["authority"].update(
                writer_grant=grant, writer_grants=[grant], effects=["work"]
            )
        else:
            f.assignment["authority"]["writer_grant"] = grant
        f.assignment["authority"]["user_directions"].append(direction)
        checkpoint["handler_operations"].append(
            {
                "kind": "correction",
                "authority": direction["reference"],
                "operation": "new-operation",
                "writer_attempt": writer_attempt,
                "scope": direction["scope"],
                "state": "settled-verified"
                if case == "consumed-direction"
                else "not-submitted",
            }
        )
        packet = {
            "source_decision": "epic-first-view-decision",
            "writer_attempt": writer_attempt,
            "scope": direction["scope"],
            "operation": "new-operation",
            "grant": grant,
            "direction": None
            if case
            in {
                "first",
                "missing-direction",
                "first-view-writer",
                "different-live-selection",
            }
            else direction,
        }
        if node == writer:
            checkpoint["validation_correction"] = packet
        else:
            select_validation_original(f, writer, packet, attempt_id=writer_attempt)
    verbose = f.native_reads["status", "--verbose"][1]
    verbose.update(
        trace_length=active["trace_sequence"],
        current=f.observation["status"]["current"],
        current_trace_history=verification_window(*history),
        stale_attempt_history=verification_window(
            *sorted(stale, key=lambda row: -row["trace_sequence"])
        ),
        decision_history=verification_window(
            *sorted(decisions, key=lambda row: -row["trace_sequence"])
        ),
        rework_history=verification_window(*reversed(reworks)),
    )
    if case.startswith("consecutive"):
        a7_page_restore_history(f, verbose)
    if case in {
        "copied-restore",
        "missing-use",
        "missing-basis",
        "stale-basis",
        "foreign-basis",
        "wrong-route",
        "wrong-basis-digest",
        "finding-substitution",
        "consecutive-finding-substitution",
        "different-live-selection",
    }:
        with pytest.raises(
            BundleError,
            match="restore Decision differs|observed operation|first-view|native item snapshot",
        ):
            f.consume()
        return
    result = f.consume()
    if node == "epic-evidence":
        assert result["handler_validation"]["status"] == "restored-correction"
        assert result["handler_validation"]["review_ordinal"] == 4
        assert result["dispatch"]["authority"]["effects"] == []
        assert result["phase_skills"] == []
    elif node == writer:
        assert result["handler_validation"]["status"] == "checked-writer-scope"
        assert (
            result["handler_validation"]["first_view_basis"]["path"]
            == "current-first-view-basis.original-evidence.json"
        )
        assert result["dispatch"] is None
    elif case in {"missing-direction", "consumed-direction"}:
        assert result["handler_validation"]["status"] == "blocked"
        assert result["dispatch"] is None and "writer_grants" not in result["authority"]
    else:
        assert result["status"] == "dispatch-ready"
        assert result["dispatch"]["authority"]["writer_grant"] == grant
        assert result["dispatch"]["authority"]["effects"] == ["work"]
        assert (
            result["dispatch"]["target"]["handler_validation"]["first_view_basis"][
                "path"
            ]
            == "current-first-view-basis.original-evidence.json"
        )


@pytest.mark.parametrize(
    "mode", ["exact", "same-id-receipt", "same-id-result", "negative"]
)
def test_a7_packaged_handler_validation_group_receipts_from_dispatch_to_readiness(
    packaged_handler_validation, mode
):
    f = packaged_handler_validation
    f.assignment["work"]["task"] = None
    early_actor = packaged_early_entry(
        f, plan="approved-correction-plan", handle="scoped-ee"
    )
    node, focused, correct, basis = (
        "epic-correction-assessment",
        "epic-focused-check",
        "epic-correct",
        "epic-correction-basis",
    )
    target = f.assignment["target"]["candidate"]
    work = execution.work_identity(f.assignment)
    affected = mode != "negative"
    f.assignment["success_criteria"] = ["affected:whole", "unrelated:whole"]
    validation_observe(
        f,
        node,
        verification_trace(5, focused, f"{focused}-attempt"),
        verification_trace(4, correct, f"{correct}-attempt"),
    )
    correct_report = ordinary_original(
        {
            "placement": correct,
            "scope": correct,
            "producer": "original-writer",
            "session_id": "workflow",
            "attempt_id": f"{correct}-attempt",
            "work": work,
            "target": target,
        }
    )
    correct_report["results"] = [{"candidate-state": "candidate"}]
    correct_pin = select_validation_original(
        f, correct, correct_report, scope=correct, producer="original-writer"
    )
    plan, receipts = a6_check_records(
        f, target, "same-id", fault=None if affected else "failed-receipt"
    )
    due = [{"id": "same-id", "outcome": "pass" if affected else "fail"}]
    focused_report = ordinary_original(
        {
            "placement": focused,
            "scope": focused,
            "producer": "original-checker",
            "session_id": "workflow",
            "attempt_id": f"{focused}-attempt",
            "work": work,
            "target": target,
        }
    )
    focused_report.update(
        correction_group={"target": target, "scope": "actual-group", "due_checks": due},
        check_plan=plan,
        receipts=receipts,
    )
    f.select(focused, "candidate-state", "choice", "candidate")
    f.select(focused, "check-state", "choice", "executed")
    focus = a5_validation_completed(
        f,
        focused,
        focused_report,
        revision=21,
        successor=node,
        scope=focused,
        producer="original-checker",
    )
    a5_authors(f, node)
    f.assignment["target"]["role_evidence"][node].update(
        early_ee_observation=early_actor,
        peer_views_withheld=True,
    )
    dispatch = f.consume()["dispatch"]
    expected = {
        "focused_original": focus["artifact"],
        "check_plan_sha256": sha256(execution.canonical_json(plan)),
        "receipts": receipts,
    }
    assert dispatch["target"]["correction_group"]["check_evidence"] == expected
    assert dispatch["authority"]["effects"] == []
    publish = ordinary_original(
        {
            "placement": node,
            "scope": node,
            "producer": "scoped-ee",
            "session_id": "workflow",
            "attempt_id": "current",
            "work": work,
            "target": target,
        },
        evaluator=True,
    )
    publish.update(
        {
            key: copy.deepcopy(dispatch[key])
            for key in ("target", "work", "procedure", "authority")
        }
    )
    publish.update(
        assignment=dispatch, verdict="rework", checkpoint_result="fail", findings=[]
    )
    publish["native"].update(route="native", runtime_session="actual-scoped-ee-session")
    publish["criteria"][0]["state"] = "met" if affected else "unmet"
    publish["criteria"].append(
        {
            "id": "unrelated",
            "state": "unmet",
            "basis": "Existing unrelated original negative",
        }
    )
    publish["group_result"] = {
        "work": work,
        "scope": "actual-group",
        "candidate": target,
        "due_checks": due,
        "outcome": "pass" if affected else "fail",
        "check_evidence": expected,
    }
    if mode == "same-id-result":
        wrong = {**expected, "check_plan_sha256": sha256(b"other valid plan")}
        publish["group_result"]["check_evidence"] = wrong

    validation_observe(
        f,
        basis,
        verification_trace(6, node, "current"),
        verification_trace(5, focused, f"{focused}-attempt"),
        verification_trace(4, correct, f"{correct}-attempt"),
        revision=31,
    )
    # In this fixture the EE attempt ID was literally current during dispatch.
    # The successor has a distinct ID, including in its readback fences.
    f.observation["status"]["current"]["attempt"]["attempt_id"] = "basis-current"
    f.observation["guidance"]["attempt"]["attempt_id"] = "basis-current"
    verbose = f.native_reads["status", "--verbose"][1]
    verbose["current"] = f.observation["status"]["current"]
    verbose["current_trace_history"]["entries"][0]["attempt_id"] = "basis-current"
    f.select(correct, "original-evidence", "artifact", a7_artifact_value(correct_pin))
    if mode == "same-id-receipt":
        f.qualification["current_action_checkpoint"]["originals"].remove(focus)
        original_result = execution.handler_pinned_body(
            f.repository, receipts["same-id"]
        )
        alternative = a6_original(
            f.repository, "same-id-other-receipt.json", original_result
        )
        a5_validation_completed(
            f,
            focused,
            {**focused_report, "receipts": {"same-id": alternative}},
            revision=21,
            successor=node,
            scope=focused,
            producer="original-checker",
        )
    else:
        f.select(
            focused,
            "original-evidence",
            "artifact",
            a7_artifact_value(focus["artifact"]),
        )
    f.select(node, "candidate-state", "choice", "candidate")
    f.select(node, "assessment-state", "choice", "available")
    select_validation_original(f, node, {"assessment": mode}, attempt_id="current")
    select_validation_check(
        f, node, "evaluator-group-result", "pass" if affected else "fail"
    )
    a5_validation_completed(
        f,
        node,
        publish,
        "evaluator-assessment",
        revision=29,
        successor=basis,
        successor_attempt="basis-current",
        producer="scoped-ee",
        scope=node,
        attempt_id="current",
    )
    if mode.startswith("same-id"):
        with pytest.raises(BundleError, match="exact issued check plan or receipts"):
            f.consume()
        return
    result = f.consume()
    assert result["handler_validation"]["group_result"] == publish["group_result"]
    assert publish["verdict"] == "rework"
    assert result["dispatch"] is None


@pytest.mark.parametrize("selected", ["support", "direct", "foreign"])
def test_handler_selected_native_support_branch(packaged_handler_validation, selected):
    from types import SimpleNamespace

    f = packaged_handler_validation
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


def test_handler_validation_epic_worker_scope(packaged_handler_validation):
    f = packaged_handler_validation
    packaged_early_entry(
        f, plan="approved-validation-plan", handle="validation-worker-ee"
    )
    assert f.assignment["work"]["task"] is None
    f.assignment["target"].pop("member_scope", None)
    f.assignment["target"]["procedure_plan"].pop("member_scope", None)
    a5_authors(f, "epic-check-plan")
    validation_observe(f, "epic-check-plan")
    select_validation_original(f, "epic-scope-basis", {"scope": "full-integration"})
    report = f.consume()
    assert report["dispatch"] is None
    assert any("archive-author-disposition" in call for call in f.calls)
    assert any("archive-author-task-delivery" in call for call in f.calls)
    assert any("archive-author-task-commit" in call for call in f.calls)
    initial = report["role_initializations"][0]["brief"]
    assert initial["display_role"] == "Task Operator"
    assert initial["work_scope"]["assignment_scope"] == "epic-check-plan"
    assert initial["work_scope"]["epic"] == f.assignment["work"]["epic"]
    assert "task" not in initial["work_scope"]


@pytest.mark.parametrize("fault", [None, "wrong-decision", "wrong-producer"])
@pytest.mark.parametrize("entrypoint", ["epic-handler", "epic-squad"])
def test_handler_goal_selected_support_reads_fenced_verbose(
    current_action, fault, entrypoint
):
    import yaml
    from adaptive_definitions import ASSETS
    from test_adaptive_roles_unit import slot_claim

    f = current_action
    f.assignment["target"]["candidate"] = "current-goal-candidate"
    package = ASSETS / "adaptive/reusable"
    f.binding.clear()
    f.binding.update(
        json.loads((package / f"{entrypoint}-goal.binding.json").read_bytes())
    )
    f.document.clear()
    f.document.update(
        yaml.safe_load((package / f"{entrypoint}-goal.yaml").read_bytes())
    )
    f.assignment["work"]["workflow_owner"] = f"aquarium:{entrypoint}"
    f.assignment["target"]["procedure_plan"]["entrypoint"] = entrypoint
    if entrypoint == "epic-squad":
        f.assignment["target"]["squad"] = {"profiles": {}}
    node, source = "task-verify-support", "task-verification-basis"
    decision = {
        "graph_node_id": "foreign-decision"
        if fault == "wrong-decision"
        else "task-verification-route",
        "trace_sequence": 6,
        "goal_revision": 1,
        "option_id": "support",
        "effect": "advance",
        "target_graph_node_id": node,
        "references": [
            {
                "source_graph_node_id": source,
                "source_attempt_id": "foreign"
                if fault == "wrong-producer"
                else f"{source}-attempt",
                "state": "resolved",
            }
        ],
    }
    validation_observe(f, node, decisions=(decision,))
    select_validation_original(f, source, {"fact": "exact scoped readback"})
    assert "decision_history" not in f.observation["status"]
    if fault:
        with pytest.raises(BundleError, match="exact selected native route"):
            f.consume()
    else:
        result = f.consume()
        assert (
            result["role_initializations"][0]["brief"]["display_role"]
            == "Support Operator"
        )
        (slot,) = f.binding["nodes"][node]["role_slots"]
        f.assignment["target"]["role_evidence"] = {
            node: {
                "instances": {
                    slot["selector"]: [slot_claim(f.assignment, slot, "actual-so")]
                }
            }
        }
        ready = f.consume()
        dispatch = (
            ready["dispatch"]
            if entrypoint == "epic-handler"
            else ready["dispatches"][0]
        )
        assert dispatch["work"]["display_role"] == "Support Operator"
        assert dispatch["authority"]["effects"] == []
    assert ("status", "--verbose") in f.calls


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "coverage",
        "citation",
        "foreign-receipt",
        "stale-packet",
        "foreign-co",
        "wrong-proof",
        "pending-record",
        "pending-complete",
        "semantic-mismatch",
    ],
)
def test_handler_roadmap_postimage_reuses_original_ee(
    packaged_handler_validation, monkeypatch, fault
):
    """Drive final Action and proof using a controlled read of its earlier EE origin."""
    f = packaged_handler_validation
    f.assignment["target"]["coordinator_identity"] = {
        "route": "native",
        "public_handle": "coordinator",
        "runtime_session": "issued-coordinator",
    }
    basis_node = "epic-goal-basis"
    action = "epic-goal-assessment"
    proof = "epic-goal-proof-decision"
    history = verification_trace(4, "epic-postcommit-decision", "postcommit-boundary")
    earlier = {
        "graph_node_id": "epic-postcommit-decision",
        "attempt_id": "postcommit-boundary",
        "option_id": "applicable",
        "effect": "advance",
        "goal_revision": 1,
        "trace_sequence": 4,
        "target_graph_node_id": basis_node,
        "references": [
            {
                "source_graph_node_id": "epic-postcommit",
                "state": "resolved",
                "source_attempt_id": "postcommit-orig",
            }
        ],
    }
    target = f.assignment["target"]["candidate"]
    work = execution.work_identity(f.assignment)
    basis = {
        "target": target,
        "boundary": "completed",
        "work": work,
        "goal_revision": 1,
        "closeout": {},
        "commit": {"commit": "b" * 40, "paths": ["roadmap.md"]},
        "criterion_groups": {"delivery": [["affected", "whole"]]},
    }
    report = {
        "schema": "aquarium.evaluator-assessment/v3",
        "verdict": "pass",
        "work": {"display_role": "Epic Evaluator"},
        "authority": {"effects": []},
        "target": {"candidate": "before-record-application"},
        "criteria": [
            {
                "id": "other" if fault == "coverage" else "affected",
                "state": "met",
                "basis": "verified original scope",
            }
        ],
    }
    report_pin = a6_original(f.repository, "earlier-ee.json", report)
    raw = (f.repository / report_pin["path"]).read_bytes()
    selection = {
        "coordinator": "foreign" if fault == "foreign-co" else "coordinator",
        "scope": {"attempt": "scope-basis"},
        "scope_decision": "earlier-scope",
        "proposal": sha256(b"accepted roadmap records"),
        "proposal_attempt": "proposal",
        "assessment_attempt": "prior-ee",
        "relay_attempt": "relay",
        "ee_settlement": {"status": "settled"},
        "approved_sources": {"fixture": "covered separately by closeout input test"},
        "original_target": "before-record-application",
    }
    f.qualification["current_action_checkpoint"] = {"validation_final_reuse": selection}
    monkeypatch.setattr(
        execution,
        "validation_reuse_original",
        lambda *args, **kwargs: (report, report_pin),
    )
    monkeypatch.setattr(execution, "validation_verified_boundary", lambda *args: None)
    validation_observe(f, action, history, decisions=(earlier,))
    f.observation["status"]["current"]["attempt"]["attempt_id"] = f"{action}-attempt"
    active = f.native_reads["status", "--verbose"][1]["current_trace_history"][
        "entries"
    ][0]
    active["attempt_id"] = f"{action}-attempt"
    selection["recording_context"] = a6_original(
        f.repository,
        "issued-coordinator-recording.json",
        {
            "schema": "aquarium.orchestration-checkpoint/v3",
            "work": work,
            "target": target,
            "coordinator_identity": f.assignment["target"]["coordinator_identity"],
            "procedure": {"native": f.observation["status"]},
        },
    )
    basis_pin = select_validation_original(
        f, basis_node, basis, "terminal-candidate-basis"
    )
    select_validation_original(f, basis_node, basis)
    f.select(basis_node, "completion-boundary", "choice", "completed")
    f.observation["guidance"]["references"] = [
        {
            "source_graph_node_id": basis_node,
            "state": "stale" if fault == "citation" else "resolved",
        }
    ]
    if fault in {"coverage", "citation", "foreign-co"}:
        with pytest.raises(
            BundleError,
            match="original EE does not cover|resolved current basis citation|attributed Coordinator",
        ):
            f.consume()
        return
    action_result = f.consume()
    assert action_result["status"] == "coordinator-owned"
    assert action_result["dispatch"] is None and action_result["dispatches"] == []
    assert action_result["phase_skills"] == [] and not action_result.get(
        "role_initializations"
    )
    control = action_result["handler_validation"]
    assert control["report"] == report_pin
    assert control["packet"]["basis"] == basis_pin
    packet = control["packet"]

    f.qualification["current_action_checkpoint"]["originals"] = []
    validation_observe(f, proof, history, decisions=(earlier,), revision=33)
    select_validation_original(f, basis_node, basis, "terminal-candidate-basis")
    select_validation_original(f, basis_node, basis)
    f.select(basis_node, "completion-boundary", "choice", "completed")
    packet_pin = select_validation_original(f, action, packet)
    if fault == "stale-packet":
        stale = dict(packet, attempt="foreign-assessment")
        # The fixture publishes the altered packet as a new authentic selected value.
        path = f.repository / packet_pin["path"]
        path.unlink()
        f.qualification["current_action_checkpoint"]["originals"].pop()
        row = next(
            r
            for r in f.observation["guidance"]["readback"]
            if r["source_graph_node_id"] == action
        )
        f.observation["guidance"]["readback"].remove(row)
        packet_pin = select_validation_original(f, action, stale)
    values = execution.validation_reuse_item_values(packet, report_pin, packet_pin)
    if fault == "semantic-mismatch":
        values["evaluator-applicability"]["output_digest"] = sha256(
            b"wrong semantic result"
        )
    for name, record in values.items():
        if name != "original-evidence":
            f.select(
                action,
                name,
                record["type"],
                execution.validation_reuse_value(record, packet_pin, report_pin, name),
            )
    f.observation["guidance"]["references"] = [
        {"source_graph_node_id": basis_node, "state": "resolved"}
    ]
    request = {
        "schema": "podway.item-record-many-input/v1",
        "workspace_uuid": "workspace",
        "session_id": "workflow",
        "attempt_id": f"{action}-attempt",
        "session_revision": 30,
        "idempotency_key": "final-reused-record",
        "operations": [
            {"item_id": name, "expected_item_revision": 0, "record": record}
            for name, record in values.items()
        ],
    }
    receipt = {
        "schema": "podway.item-record-many-result/v2",
        "graph_node_id": action,
        "attempt_id": "foreign"
        if fault == "foreign-receipt"
        else request["attempt_id"],
        "revision": 31,
        "items": [
            {
                "item_id": name,
                "expected_item_revision": 0,
                "item_revision": 1,
                "value_digest": execution.native_value_digest(
                    record["type"],
                    execution.validation_reuse_value(
                        record, packet_pin, report_pin, name
                    ),
                ),
            }
            for name, record in values.items()
        ],
    }
    selection["record"] = validation_native_receipt(
        f,
        "item.record_many",
        request,
        {"operations": sorted(request["operations"], key=lambda r: r["item_id"])},
        receipt,
        "final-reused-record",
        wrap=True,
    )
    complete_request = {
        "workspace_uuid": "workspace",
        "session_id": "workflow",
        "session_revision": 31,
        "attempt_id": request["attempt_id"],
        "idempotency_key": "final-reused-complete",
    }
    selection["complete"] = validation_native_receipt(
        f,
        "session.complete",
        complete_request,
        {},
        {
            "schema": "podway.stage-transition-result/v3",
            "transition": "complete",
            "revision": 32,
            "from_attempt_id": request["attempt_id"],
            "from_graph_node_id": action,
            "to_graph_node_id": proof,
            "to_attempt_id": "supplied-but-foreign"
            if fault == "wrong-proof"
            else "current",
        },
        "final-reused-complete",
        wrap=True,
    )
    selection["proof_attempt"] = "supplied-but-foreign"
    if fault in {"pending-record", "pending-complete"}:
        operation = "record" if fault == "pending-record" else "complete"
        original_key = f"final-reused-{operation}"
        f.native_reads[
            "outcome",
            "lookup",
            "--idempotency-key",
            original_key,
            "--if-workspace-uuid",
            "workspace",
        ] = (
            "podway.outcome-lookup-result/v1",
            {
                "schema": "podway.outcome-lookup-result/v1",
                "found": False,
                "idempotency_key": original_key,
            },
        )
        selection["packet"] = packet_pin
        if operation == "record":
            selection.pop("complete")
        validation_observe(
            f,
            action,
            history,
            decisions=(earlier,),
            revision=30 if operation == "record" else 31,
        )
        f.qualification["current_action_checkpoint"]["originals"] = []
        f.observation["status"]["current"]["attempt"]["attempt_id"] = (
            f"{action}-attempt"
        )
        f.native_reads["status", "--verbose"][1]["current_trace_history"]["entries"][0][
            "attempt_id"
        ] = f"{action}-attempt"
        select_validation_original(f, basis_node, basis, "terminal-candidate-basis")
        select_validation_original(f, basis_node, basis)
        f.select(basis_node, "completion-boundary", "choice", "completed")
        f.observation["guidance"]["references"] = [
            {"source_graph_node_id": basis_node, "state": "resolved"}
        ]
        f.observation["active_items"] = [
            {
                "item_id": name,
                "revision": int(operation == "complete"),
                "satisfied": operation == "complete",
                "value_truncated": False,
                "value": execution.validation_reuse_value(
                    record, packet_pin, report_pin, name
                )
                if operation == "complete"
                else None,
            }
            for name, record in values.items()
        ]
        f.observation.update(
            active_items_total=len(values), active_items_truncated=False
        )
        pending = f.consume()
        assert pending["handler_validation"]["recovery"] == (
            "item.record_many" if operation == "record" else "session.complete"
        )
        assert pending["dispatch"] is None and not pending["mutation_templates"]
        assert (
            "outcome",
            "lookup",
            "--idempotency-key",
            original_key,
            "--if-workspace-uuid",
            "workspace",
        ) in f.calls
        return
    # The Action's simulated current attempt matches the actual selected completed producer.
    assert request["attempt_id"] == f"{action}-attempt"
    out = f.consume()
    assert out["dispatch"] is None
    assert out["handler_validation"]["option"] == (
        "verify-achieved" if fault is None else "boundary-conflict"
    )
    assert (f.repository / report_pin["path"]).read_bytes() == raw
    if fault not in {None, "semantic-mismatch"}:
        return
    # Re-enter the common proof verifier using only the captured pre-rework selection.
    from types import SimpleNamespace

    captured = copy.deepcopy(f.observation)
    captured["status"] = copy.deepcopy(f.native_reads["status", "--verbose"][1])
    proof_items = {
        basis_node: [
            {
                "item_id": "terminal-candidate-basis",
                "type": "artifact",
                "value": a7_artifact_value(basis_pin),
            },
            {"item_id": "completion-boundary", "type": "choice", "value": "completed"},
        ],
        action: [
            {
                "item_id": name,
                "type": record["type"],
                "value": execution.validation_reuse_value(
                    record, packet_pin, report_pin, name
                ),
            }
            for name, record in values.items()
        ],
        proof: [
            {
                "item_id": "root-proof-current",
                "type": "check_result",
                "value": {"outcome": "pass"},
            }
        ],
    }
    snapshots = []
    # The two readbacks are separate objects in the real released contract.
    for node, entries in proof_items.items():
        attempt_id = f"{node}-attempt"
        digest = sha256(
            execution.canonical_json(
                [
                    {
                        "id": row["item_id"],
                        "value": execution.native_recorded_value(
                            row["type"], row["value"]
                        ),
                    }
                    for row in entries
                ]
            )
        )
        snapshots.append(
            {
                "source_graph_node_id": node,
                "source_attempt_id": attempt_id,
                "source_attempt_number": 1,
                "items_digest": digest,
                "state": "resolved",
                "items_total": len(entries),
                "items_truncated": False,
            }
        )
    captured["guidance"]["readback"] = snapshots
    original = {
        "observation": captured,
        "proof_items": a6_original(
            f.repository, "captured-final-reuse.json", proof_items
        ),
        "final_reuse": a6_original(
            f.repository, "captured-reuse-operations.json", selection
        ),
    }
    from_companion = {
        "graph_node_id": "epic-goal-commit-proof",
        "references": [{**row, "state": "stale"} for row in snapshots],
    }
    lookups = []

    def read_captured(argv, *_):
        lookups.append(argv[3])
        return f.native_reads[tuple(argv)][1]

    client = SimpleNamespace(read=read_captured)
    checkpoint = f.qualification["current_action_checkpoint"]
    checkpoint["validation_final_reuse"] = {
        "assessment_attempt": "new-unrelated-attempt"
    }
    context = (checkpoint, [])
    assert execution.validation_native_proof_defect(
        f.repository,
        f.assignment,
        original,
        from_companion,
        historical=True,
        live=captured,
        context=context,
        client=client,
    ) == ("earlier-proof-invalid" if fault == "semantic-mismatch" else None)
    assert lookups == ["final-reused-record", "final-reused-complete"]
    tampered = copy.deepcopy(from_companion)
    tampered["references"][0]["items_digest"] = sha256(b"different original proof")
    with pytest.raises(BundleError, match="stale native references"):
        execution.validation_native_proof_defect(
            f.repository,
            f.assignment,
            original,
            tampered,
            historical=True,
            live=captured,
            context=context,
            client=client,
        )
    assert (f.repository / report_pin["path"]).read_bytes() == raw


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
    packaged_handler_validation, fault
):
    from types import SimpleNamespace

    f = packaged_handler_validation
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


def handler_linked_scope(f, target, missing):
    work = execution.work_identity(f.assignment)
    plan, checks = a6_check_records(f, target, "original-integration")
    plan_pin = a5_validation_completed(
        f, "epic-check-plan", plan, revision=3, successor="epic-check-route"
    )["artifact"]
    node = "epic-integration-assessment"
    report = ordinary_original(
        {
            "placement": node,
            "scope": node,
            "producer": "first-independent-ee",
            "session_id": "workflow",
            "attempt_id": f"{node}-attempt",
            "work": work,
            "target": target,
        },
        evaluator=True,
    )
    report["native"].update(route="native", runtime_session="runtime-first-ee")
    report["findings"] = []
    report["assignment"]["target"]["integration_check_plan"] = plan_pin
    report["target"]["integration_check_plan"] = plan_pin
    report["integration_coverage"] = {
        "target": target,
        "criteria": report["assignment"]["success_criteria"],
        "checks": checks,
        "check_plan": plan_pin,
    }
    integration = None
    if not missing:
        integration = a5_validation_completed(
            f,
            node,
            report,
            revision=5,
            successor="epic-first-view-basis",
            producer="first-independent-ee",
            scope=node,
        )["artifact"]
    review_basis, selected, _ = handler_review_case("prior", 1)
    review_basis["review_scope"].update(work=work, candidate=target)
    operation = selected["technical_review"]
    operation.update(
        work=work,
        checked_target=target,
        findings_sha256=sha256(execution.canonical_json([])),
    )
    operation["counts"]["low"] = 0
    operation["terminal_receipt"]["checked_target"] = target
    selected.update(findings=[], dispositions={})
    request = a6_original(
        f.repository,
        "linked-review-request.json",
        {"reference": operation["operation"]},
    )
    checkpoint = f.qualification["current_action_checkpoint"]
    checkpoint["handler_operations"].append(
        {
            "kind": "review",
            "subject": operation["operation"],
            "operation": operation["operation"],
            "session_id": "workflow",
            "goal_revision": 1,
            "state": "settled-verified",
            "request": request,
            "result": a6_original(
                f.repository,
                "linked-review-result.json",
                {
                    "reference": operation["operation"],
                    "request_sha256": request["sha256"],
                    "settled": True,
                    "technical_review": operation,
                },
            ),
        }
    )
    a5_validation_completed(
        f,
        "epic-scope-basis",
        {
            "first_coverage": "missing" if missing else "complete",
            "integration_artifact": integration,
            "integration_authors": a5_authors(f),
            "integration_checks": checks,
            "integration_check_plan": plan_pin,
            "integration_criteria": report["assignment"]["success_criteria"],
            "review_basis": review_basis,
            "record_only_review": selected,
        },
        revision=7,
        successor="epic-scope-decision",
    )


def handler_linked_ee_reservation(f, node, early_actor):
    from types import SimpleNamespace

    from adaptive_roles import reserve

    authors = a5_authors(f, node)
    [slot] = f.binding["nodes"][node]["role_slots"]
    f.assignment["target"]["role_evidence"][node].update(
        early_ee_observation=early_actor, peer_views_withheld=True
    )
    dispatched = f.consume()
    assert dispatched["status"] == "dispatch-ready"
    issued = dispatched["dispatch"]
    [instance] = dispatched.get("role_instances", {}).get(slot["selector"], []) or [
        execution.handler_early_ee(
            f.repository,
            f.assignment,
            f.qualification["current_action_checkpoint"],
            f.observation["status"],
            SimpleNamespace(read=lambda args, *_: f.native_reads[tuple(args)][1]),
            f.assignment["target"]["role_evidence"][node],
            bundle_id=f.bundle_id,
        )
    ]
    handle = early_actor["public_handle"]
    request = {"reference": f"{handle}-send", "bytes": json.dumps(issued)}
    context = {
        **dispatched,
        "observation_basis": "fresh-observe",
        "original_authors": [
            execution.handler_pinned_body(f.repository, pin)["native"]
            for pin in authors.values()
        ],
    }
    reserved = reserve(issued, context, instance, request)
    assert reserved["status"] == "reserved", reserved
    reservation = reserved["reservation"]
    assert reservation["instance"]["public_handle"] == handle
    return dispatched, reservation


def handler_linked_closeout_ee(f, proposal, target, early_actor):
    from adaptive_roles import intake, settle

    node = "epic-closeout-assessment"
    validation_observe(
        f,
        node,
        verification_trace(5, "epic-promotion-plan", "epic-promotion-plan-attempt"),
        revision=14,
    )
    attempt = f"{node}-attempt"
    f.observation["status"]["current"]["attempt"]["attempt_id"] = attempt
    f.native_reads["status", "--verbose"][1]["current_trace_history"]["entries"][0][
        "attempt_id"
    ] = attempt
    proposal_pin = a5_validation_completed(
        f, "epic-promotion-plan", proposal, revision=11, successor=node
    )["artifact"]
    dispatched, reservation = handler_linked_ee_reservation(f, node, early_actor)
    issued = dispatched["dispatch"]
    assert issued["target"]["candidate"] == target
    assert issued["target"]["closeout_proposal"] == proposal_pin
    request = reservation["request"]
    actor = reservation["instance"]
    report = ordinary_original(
        {
            "placement": node,
            "scope": node,
            "producer": actor["public_handle"],
            "session_id": "workflow",
            "attempt_id": attempt,
            "work": issued["work"],
            "target": target,
        },
        evaluator=True,
    )
    report.update(
        {key: issued[key] for key in ("work", "procedure", "authority", "target")}
    )
    report.update(
        assignment=issued,
        native=actor,
        findings=[],
        criteria=[
            {"id": "roadmap", "state": "met", "basis": "Original pinned roadmap"}
        ],
    )
    original = {
        "status": "complete",
        "mode": "body",
        "media_type": "application/json",
        "request": request,
        "instance": actor,
        "receipt": {"reference": request["reference"]},
        "body": json.dumps(report),
    }
    intaken = intake(reservation, original)
    assert intaken["status"] == "intaken", intaken
    settled = settle(
        intaken["reservation"],
        {
            "basis": "current-observation",
            "instance": actor,
            "request": request,
            "operation": {
                "reference": request["reference"],
                "settled": True,
                "status": "completed",
            },
            "ready": True,
            "modifying_descendants": [],
            "outputs": [],
        },
    )
    assert settled["status"] == "settled", settled
    reservation_pin = a6_original(f.repository, "linked-ee-settlement.json", settled)
    report_pin = a5_validation_completed(
        f,
        node,
        report,
        revision=15,
        successor="epic-project-review",
        producer=actor["public_handle"],
        scope=node,
        attempt_id=attempt,
    )["artifact"]
    a5_validation_completed(
        f,
        "epic-project-review",
        {"assessment": report_pin, "verdict": "pass"},
        revision=17,
        successor="epic-project-decision",
    )
    return report_pin, reservation_pin


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "missing-first",
        "source-drift",
        "foreign-proof",
        "uncertain-complete",
        "fresh-due",
    ],
)
def test_handler_linked_roadmap_original_reuse(packaged_handler_validation, fault):
    f = packaged_handler_validation
    f.assignment["work"]["task"] = None
    basis, selection, native_nodes, postcommit = handler_final_reuse_git(f)
    with (f.repository / ".git/info/exclude").open("a") as ignore:
        ignore.write("/definitions/\n")
    early_actor = packaged_early_entry(
        f,
        plan="linked-approved-plan",
        handle="closeout-ee",
        member_commit=basis["closeout"]["snapshot"]["base"],
    )
    basis.update(
        work=execution.work_identity(f.assignment),
        goal_revision=1,
        criterion_groups={"delivery": [["roadmap", "whole"]]},
    )
    final_target = basis["target"]
    original_target = basis["closeout"]["snapshot"]["base"]
    f.assignment["target"]["candidate"] = original_target
    handler_linked_scope(f, original_target, fault == "missing-first")
    report, settlement = handler_linked_closeout_ee(
        f, basis["closeout"]["proposal"], original_target, early_actor
    )
    f.assignment["target"]["candidate"] = final_target
    coordinator = {
        "route": "native",
        "public_handle": "coordinator",
        "runtime_session": "issued-coordinator",
    }
    f.assignment["target"]["coordinator_identity"] = coordinator
    action, basis_node = "epic-goal-assessment", "epic-goal-basis"
    trace = [(node, attempt, seq + 8) for node, attempt, seq in native_nodes] + [
        (basis_node, f"{basis_node}-attempt", 15),
        ("epic-project-decision", "linked-project-ready", 9),
        ("epic-project-review", "epic-project-review-attempt", 8),
        ("epic-closeout-assessment", "epic-closeout-assessment-attempt", 7),
        ("epic-promotion-plan", "epic-promotion-plan-attempt", 6),
        ("epic-scope-decision", "linked-record-only", 5),
        ("epic-scope-basis", "epic-scope-basis-attempt", 4),
        ("epic-integration-assessment", "epic-integration-assessment-attempt", 3),
        ("epic-check-plan", "epic-check-plan-attempt", 2),
    ]

    def chosen(node, attempt, option, successor, sequence, source, original):
        return {
            "graph_node_id": node,
            "attempt_id": attempt,
            "option_id": option,
            "effect": "advance",
            "target_graph_node_id": successor,
            "goal_revision": 1,
            "trace_sequence": sequence,
            "references": [
                {
                    "source_graph_node_id": source,
                    "source_attempt_id": original,
                    "state": "resolved",
                }
            ],
        }

    decisions = (
        {**postcommit, "trace_sequence": postcommit["trace_sequence"] + 8},
        chosen(
            "epic-project-decision",
            "linked-project-ready",
            "ready",
            "epic-master-acceptance",
            9,
            "epic-project-review",
            "epic-project-review-attempt",
        ),
        chosen(
            "epic-scope-decision",
            "linked-record-only",
            "record-only-closeout",
            "epic-promotion-plan",
            5,
            "epic-scope-basis",
            "epic-scope-basis-attempt",
        ),
    )

    def observe(node, revision=30, extra=(), decisions=decisions, *, attempt="current"):
        checkpoint["originals"] = originals[:]

        completed = sorted([*trace, *extra], key=lambda row: -row[2])
        validation_observe(
            f,
            node,
            *(
                verification_trace(seq, placement, attempt)
                for placement, attempt, seq in completed
            ),
            decisions=decisions,
            revision=revision,
        )
        verbose = f.native_reads["status", "--verbose"][1]
        window = verbose["current_trace_history"]
        seq = completed[0][2] + 1
        verbose["trace_length"] = window["trace_window"]["last_sequence"] = seq
        window["entries"][0].update(trace_sequence=seq, attempt_id=attempt)
        f.observation["status"]["current"]["attempt"]["attempt_id"] = attempt
        select_validation_original(f, basis_node, basis, "terminal-candidate-basis")
        select_validation_original(f, basis_node, basis)
        f.select(basis_node, "completion-boundary", "choice", "completed")
        f.observation["guidance"]["references"] = [
            {"source_graph_node_id": basis_node, "state": "resolved"}
        ]

    # Distinct Action attempts are enforced by the released client.
    checkpoint = f.qualification["current_action_checkpoint"]
    checkpoint["original_authors"] = a5_authors(f)
    originals = checkpoint["originals"][:]
    observe(action, attempt=f"{action}-attempt")
    recording = {
        "schema": "aquarium.orchestration-checkpoint/v3",
        "work": basis["work"],
        "target": final_target,
        "coordinator_identity": coordinator,
        "procedure": {"native": f.observation["status"]},
    }
    source_proof = execution.handler_pinned_body(
        f.repository, selection["approved_sources"]
    )
    source_proof["checkpoint"] = recording
    selection.update(
        coordinator="coordinator",
        scope={"attempt": "epic-scope-basis-attempt"},
        scope_decision="linked-record-only",
        proposal=sha256(execution.canonical_json(basis["closeout"]["proposal"])),
        proposal_attempt="epic-promotion-plan-attempt",
        assessment_attempt="epic-closeout-assessment-attempt",
        relay_attempt="epic-project-review-attempt",
        report=report,
        ee_settlement=settlement,
        original_target=original_target,
        recording_context=a6_original(f.repository, "linked-recording.json", recording),
        approved_sources=a6_original(
            f.repository, "linked-source-approval.json", source_proof
        ),
    )
    checkpoint["validation_final_reuse"] = selection
    frozen = {
        pin["path"]: (f.repository / pin["path"]).read_bytes()
        for pin in [report, settlement, *(item["artifact"] for item in originals)]
    }

    if fault == "source-drift":
        with (f.repository / "roadmap.md").open("ab") as roadmap:
            roadmap.write(b"Unapproved postimage.\n")

    def assert_unchanged():
        assert all(
            (f.repository / name).read_bytes() == raw for name, raw in frozen.items()
        )

    def consume_without_ee():
        result = f.consume()
        assert result["status"] == "coordinator-owned"
        assert result["dispatch"] is None and not result.get("dispatches")
        assert not result.get("role_initializations") and result["phase_skills"] == []
        return result

    if fault in {"missing-first", "source-drift"}:
        with pytest.raises(
            BundleError,
            match="first integration coverage"
            if fault == "missing-first"
            else "accepted|changed|not current",
        ):
            f.consume()
        assert_unchanged()
        return

    if fault == "fresh-due":
        checkpoint.pop("validation_final_reuse")
        dispatched, reservation = handler_linked_ee_reservation(f, action, early_actor)
        assert dispatched["handler_validation"]["status"] == "assess-current"
        assert (
            reservation["instance"]["public_handle"]
            == execution.handler_pinned_body(f.repository, settlement)["reservation"][
                "instance"
            ]["public_handle"]
            and reservation
            != execution.handler_pinned_body(f.repository, settlement)["reservation"]
        )
        assert dispatched["dispatch"]["authority"]["effects"] == []
        assert_unchanged()
        return

    action_result = consume_without_ee()["handler_validation"]
    assert action_result["report"] == report
    packet_pin = a6_original(
        f.repository, f"{action}.original-evidence.json", action_result["packet"]
    )
    selection["packet"] = packet_pin
    proof, companion, outcome = (
        "epic-goal-proof-decision",
        "epic-goal-commit-proof",
        "epic-goal-outcome",
    )
    complete = "session.complete"
    with (f.repository / ".git/info/exclude").open("a") as ignore:
        ignore.write(f"/{proof}-attempt\n")
    attempt = f"{action}-attempt"
    fences = {
        "workspace_uuid": "workspace",
        "session_id": "workflow",
        "attempt_id": attempt,
    }
    native_items = []
    for item in f.document["node_definitions"][action]["items"]:
        constraints = {}
        if item["type"] == "choice":
            choices = item["choices"]
            constraints.update(
                choices=choices, choices_total=len(choices), choices_truncated=False
            )
        if item["type"] == "check_result":
            constraints.update(
                operation_id=item["operation_id"],
                operation_digest=item["operation_digest"],
            )
        native_items.append(
            {
                "item_id": item["id"],
                "type": item["type"],
                "revision": 0,
                "satisfied": False,
                "value_truncated": False,
                "value": None,
                "constraints": constraints,
            }
        )

    def record_observation(revision, items, command):
        observe(action, revision=revision, attempt=attempt)
        f.observation.update(
            active_items=items,
            active_items_total=len(items),
            active_items_truncated=False,
        )
        f.observation["mutation_templates"] = [
            {
                "command": command,
                "preconditions": {**fences, "session_revision": revision},
            }
        ]

    record_observation(30, native_items, "item.record_many")
    record_result = consume_without_ee()
    control = record_result["handler_validation"]
    assert control["allow"] == "item.record_many"
    assert record_result["guidance"]["allowed_actions"] == ["item.record_many"]
    request = {**control["record_request"], "idempotency_key": "linked-item-record"}
    values = control["values"]
    assert len(values) == len(request["operations"]) == 9
    resolved = {
        name: execution.validation_reuse_value(record, packet_pin, report, name)
        for name, record in values.items()
    }
    selection["record"] = validation_native_receipt(
        f,
        "item.record_many",
        request,
        {"operations": sorted(request["operations"], key=lambda row: row["item_id"])},
        {
            "schema": "podway.item-record-many-result/v2",
            "graph_node_id": action,
            "attempt_id": attempt,
            "revision": 31,
            "items": [
                {
                    "item_id": name,
                    "expected_item_revision": 0,
                    "item_revision": 1,
                    "value_digest": execution.native_value_digest(
                        record["type"], resolved[name]
                    ),
                }
                for name, record in values.items()
            ],
        },
        request["idempotency_key"] + ".json",
        wrap=True,
    )
    record_observation(
        31,
        [
            {
                **item,
                "revision": 1,
                "satisfied": True,
                "value": resolved[item["item_id"]],
            }
            for item in native_items
        ],
        complete,
    )
    completed = consume_without_ee()
    assert completed["handler_validation"]["allow"] == complete
    assert completed["guidance"]["allowed_actions"] == [complete]

    proof_attempt = f"{proof}-attempt"
    request = {
        **fences,
        "session_revision": 31,
        "idempotency_key": "linked-final-complete",
    }
    selection["complete"] = validation_native_receipt(
        f,
        complete,
        request,
        {},
        {
            "schema": "podway.stage-transition-result/v3",
            "transition": "complete",
            "revision": 32,
            "from_graph_node_id": action,
            "from_attempt_id": attempt,
            "to_graph_node_id": proof,
            "to_attempt_id": "foreign-proof"
            if fault == "foreign-proof"
            else proof_attempt,
        },
        request["idempotency_key"] + ".json",
        wrap=True,
    )
    if fault == "uncertain-complete":
        key = (
            "outcome",
            "lookup",
            "--idempotency-key",
            request["idempotency_key"],
            "--if-workspace-uuid",
            "workspace",
        )
        f.native_reads[key][1].update(found=False, outcome=None)
        pending = consume_without_ee()
        assert pending["handler_validation"]["recovery"] == complete
        assert (
            pending["handler_validation"]["original_request"]
            == selection["complete"]["request"]
        )
        assert not pending["mutation_templates"]
        assert_unchanged()
        return

    def selected_proof(node, revision, extra, history):
        observe(node, revision, extra, history, attempt=f"{node}-attempt")
        selected = select_validation_original(f, action, action_result["packet"])
        assert selected == packet_pin
        for name, record in values.items():
            if name != "original-evidence":
                f.select(action, name, record["type"], resolved[name])
        if node != proof:
            select_validation_check(f, proof, "root-proof-current")
            select_validation_check(f, proof, "disposition-authority")
            f.select(proof, "disposition-kind", "choice", "not-applicable")
            select_validation_original(
                f,
                proof,
                {"disposition": "not-applicable"},
                "disposition-authority-reference",
            )
            f.observation["guidance"]["references"].append(
                {
                    "source_graph_node_id": proof,
                    "source_attempt_id": proof_attempt,
                    "state": "resolved",
                }
            )

    action_trace = (action, attempt, 16)
    # The stored packet keeps its emitted bytes and the same selected path.
    proof_trace = (proof, proof_attempt, 17)
    selected_proof(proof, 32, (action_trace,), decisions)
    a5_native_recipes(f, "verify-achieved", "boundary-conflict")
    result = consume_without_ee()
    if fault == "foreign-proof":
        assert result["handler_validation"]["option"] == "boundary-conflict"
        assert "did not enter this proof" in result["handler_validation"]["reason"]
        assert result["guidance"]["allowed_option_ids"] == ["boundary-conflict"]
        assert_unchanged()
        return
    verified = result["handler_validation"]
    assert verified["option"] == "verify-achieved"
    assert verified["report_sha256"] == report["sha256"]
    assert verified["preserved_commit"] == basis["commit"]
    assert result["guidance"]["allowed_option_ids"] == ["verify-achieved"]

    proof_decision = validation_forward(
        f,
        proof,
        "verify-achieved",
        companion,
        item=False,
        wrapped=True,
        revision=32,
        next_attempt=f"{companion}-attempt",
        sequence=17,
    )
    settled_history = (proof_decision, *decisions)
    extra = (action_trace, proof_trace)
    selected_proof(companion, 33, extra, settled_history)
    verified = consume_without_ee()["handler_validation"]
    assert verified["status"] == "verified"

    def outcome_observation(revision, assessed):
        selected_proof(
            outcome,
            revision,
            (*extra, (companion, f"{companion}-attempt", 18)),
            settled_history,
        )
        select_validation_original(f, companion, verified, "verified-commit-proof")
        f.observation["guidance"].update(
            allowed_actions=["goal.assess_criterion", "session.decide"],
            goal={
                "revision": 1,
                "criteria": [
                    {
                        "criterion_id": "delivery",
                        "status": "satisfied" if assessed else "unassessed",
                    }
                ],
                **({"determined_outcome": "achieved"} if assessed else {}),
            },
        )
        f.observation["mutation_templates"] = [
            {
                "command": "goal.assess_criterion",
                "preconditions": {
                    **fences,
                    "session_revision": revision,
                    "attempt_id": f"{outcome}-attempt",
                    "goal_revision": 1,
                },
            }
        ]

    outcome_observation(34, False)
    result = consume_without_ee()
    [batch] = result["mutation_templates"]
    assert batch["command"] == "goal.assess_criteria"
    criteria = result["handler_validation"]
    assert criteria["status"] == "criteria-ready"
    rows = action_result["rows"]
    assert criteria["next_batch"] == rows == verified["criteria"]
    record = json.loads(batch["stdin_template"])
    assert record["assessments"] == rows
    record["idempotency_key"] = "linked-criterion-batch"
    checkpoint["native_record_original"] = validation_native_receipt(
        f,
        "goal.assess_criteria",
        record,
        {"actor": None, "assessments": rows},
        {
            "schema": "podway.criterion-assessment-many-result/v1",
            "graph_node_id": outcome,
            "attempt_id": f"{outcome}-attempt",
            "goal_revision": 1,
            "revision": 35,
            "mode": "assessment",
            "complete": True,
            "determined_outcome": "achieved",
            "results": [
                {
                    **{
                        key: value
                        for key, value in row.items()
                        if key not in {"evidence", "items"}
                    },
                    "citations": [
                        {"reference_graph_node_id": name} for name in row["evidence"]
                    ],
                }
                for row in rows
            ],
        },
        record["idempotency_key"] + ".json",
        wrap=True,
    )
    outcome_observation(35, True)
    decided = consume_without_ee()["handler_validation"]
    assert decided["status"] == "outcome-ready" and decided["option"] == "achieved"
    assert (
        decided["preserved_commit"] == basis["commit"] and decided["criteria"] == rows
    )
    assert_unchanged()


def test_handler_early_ee_rejects_unbound_origin(current_action):
    f = current_action
    status = f.observe("baseline")["status"]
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
            status,
            None,
            {},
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


@pytest.mark.parametrize(
    "case", ["distinct", "nested-brief", "diagnostic-author", "writer-author"]
)
def test_packaged_handler_correction_keeps_actual_authors_outside_evaluation(
    current_action, case
):
    import yaml
    from adaptive_definitions import ASSETS
    from test_adaptive_roles_unit import slot_claim

    f = current_action
    package = ASSETS / "adaptive/reusable"
    f.binding.clear()
    f.binding.update(
        json.loads((package / "epic-handler-goal.binding.json").read_bytes())
    )
    f.document.clear()
    f.document.update(yaml.safe_load((package / "epic-handler-goal.yaml").read_bytes()))
    assignment = f.assignment
    target = assignment["target"]
    node = "task-correct"
    assessment_node = "task-result-assessment"
    target.update(
        plan="approved-correction-plan",
        candidate="exact-correction-target",
        coordinator_identity={
            "public_handle": "coordinator",
            "route": "native",
            "runtime_session": "original-coordinator-runtime",
        },
        writer_scope={"plan": "approved-correction-plan", "paths": ["roadmap.md"]},
    )
    early_actor = packaged_early_entry(
        f, plan=target["plan"], handle="approved-epic-evaluator", family="goal"
    )
    f.observation = f.observe(node)
    a5_validation_completed(
        f,
        "task-verification-basis",
        {
            "schema": "aquarium.executor-handoff/v3",
            "work": {**assignment["work"], "display_role": "Task Operator"},
            "native": {
                "public_handle": "diagnosing-to",
                "route": "native",
                "runtime_session": "runtime-diagnosing-to",
            },
            "findings": [{"id": "F1", "facts": "Reproduced scope mismatch"}],
        },
        producer="diagnosing-to",
        successor="task-verification-route",
    )
    checkpoint = f.qualification["current_action_checkpoint"]
    diagnostic = checkpoint["originals"][-1]
    f.observation["guidance"]["readback"].clear()
    (writer_slot,) = f.binding["nodes"][node]["role_slots"]
    writer = slot_claim(assignment, writer_slot, "repair-writer")
    actor = writer["observation"]
    scope = target["writer_scope"]
    grant = {
        "active": True,
        "source": "coordinator",
        "decision": "approved",
        "reference": "exact-correction-grant",
        "workflow_session": "workflow",
        "revision": 30,
        "node": node,
        "attempt": "current",
        "selector": writer_slot["selector"],
        "assignment_scope": writer_slot["scope"],
        "work_scope": writer["expected"]["work_scope"],
        **scope,
        **{
            key: actor[key]
            for key in (
                "public_handle",
                "runtime_session",
                "herdr_session",
                "pane",
                "occupant",
            )
            if key in actor
        },
    }
    assignment["authority"].update(writer_grant=grant, writer_grants=[grant])
    brief = {
        "findings": [{"id": "F1", "report": diagnostic["artifact"]}],
        "paths": scope["paths"],
        "outcome": "resolve-scoped-findings",
        "judgments": ["affected-result"],
        "checks": ["original-check"],
        "grant": grant["reference"],
    }
    if case == "nested-brief":
        brief["findings"][0]["scope"] = {"instructions": {"apply": "Coordinator patch"}}
    target["role_evidence"] = {
        node: {
            "instances": {writer_slot["selector"]: [writer]},
            "descendant": False,
            "modifying_descendants": [],
            "correction_brief": brief,
        },
    }
    select_validation_original(
        f, "task-correction-writer", {"scoped-reservation": grant["reference"]}
    )
    f.select(
        "task-correction-writer",
        "writer-grant-current",
        "check_result",
        {"outcome": "pass"},
    )
    if case == "nested-brief":
        with pytest.raises(BundleError, match="without prescriptions"):
            f.consume()
        return
    dispatched = f.consume()["dispatch"]
    assert dispatched["authority"]["writer_grant"] == grant
    assert dispatched["authority"]["effects"] == ["work"]
    assert dispatched["target"]["correction_brief"] == brief
    assert dispatched["target"]["role_execution"]["display_role"] == "Task Operator"

    f.observation = f.observe(assessment_node, revision=36, attempt="evaluation-1")
    statement = {
        "original-report": diagnostic["artifact"],
        "writer": grant["reference"],
    }
    select_validation_original(f, "task-delivery", statement)
    (assessment_slot,) = f.binding["nodes"][assessment_node]["role_slots"]
    reviewer = {
        "diagnostic-author": "diagnosing-to",
        "writer-author": "repair-writer",
    }.get(case, "independent-te")
    claim = slot_claim(assignment, assessment_slot, reviewer)
    assignment["authority"].pop("writer_grants")
    assignment["authority"].pop("writer_grant")
    target.pop("writer_scope")
    target["authors"] = ["diagnosing-to", "repair-writer"]
    writer_report = a6_original(
        f.repository,
        "original-correction-delivery.json",
        {
            "schema": "aquarium.executor-handoff/v3",
            "work": dispatched["work"],
            "assignment": dispatched,
            "correction_brief": dispatched["target"]["correction_brief"],
            "native": {
                key: actor[key] for key in ("public_handle", "runtime_session", "route")
            },
        },
    )
    target["role_evidence"][assessment_node] = {
        "instances": {assessment_slot["selector"]: [claim]},
        "peer_views_withheld": True,
        "early_ee_observation": early_actor,
        "original_authors": {
            "diagnosing-to": diagnostic["artifact"],
            "repair-writer": writer_report,
        },
    }
    if case != "distinct":
        with pytest.raises(BundleError, match="independent|author"):
            f.consume()
        return
    checked = f.consume()["dispatch"]
    assert checked["work"]["display_role"] == "Task Evaluator"
    assert checked["authority"]["effects"] == []
    assert "writer_grant" not in checked["authority"]


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_handler_retain_before_start(current_action, family):
    import subprocess
    from types import SimpleNamespace

    import adaptive_admission
    import adaptive_bundles
    from adaptive_definitions import ASSETS, definition_id

    f = current_action
    subprocess.run(["git", "init", "-q", str(f.repository)], check=True)
    package = ASSETS / "adaptive/reusable"
    source = (package / f"epic-handler-{family}.yaml").read_bytes()
    binding = json.loads((package / f"epic-handler-{family}.binding.json").read_bytes())
    key = adaptive_bundles.native_key(binding)

    def identity(path):
        raw = adaptive_bundles.read_regular(f.repository, Path(path))
        assert raw == source
        return key

    client = SimpleNamespace(identity=identity, repository=f.repository)
    roots = ["owned-definitions"]
    assert (
        adaptive_bundles.resolve_bundle(
            f.repository, roots, key, native_identity=identity
        )["status"]
        == "missing"
    )
    preview = dict(zip(("procedure_id", "procedure_version", "procedure_digest"), key))
    retained = adaptive_bundles.publish_bundle(
        f.repository,
        roots,
        roots[0],
        source,
        binding,
        qualify=lambda data, mapping: adaptive_admission.qualify_known(
            data, mapping, preview
        ),
        native_identity=client.identity,
    )
    assert retained["bundle_id"] == definition_id(binding)
    assert (
        adaptive_bundles.resolve_bundle(
            f.repository,
            roots,
            key,
            native_identity=identity,
            bundle_id=definition_id(binding),
        )["binding"]
        == binding
    )
    assert not f.calls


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


@pytest.mark.parametrize("form", ["versioned", "legacy-inline", "legacy-reference"])
def test_packaged_readonly_investigation_selects_only_settled_original(
    current_action, form
):
    import adaptive_roles as roles
    import yaml
    from adaptive_definitions import ASSETS
    from test_adaptive_roles_unit import slot_claim, with_producer_proof

    f = current_action
    package = ASSETS / "adaptive/reusable"
    f.binding.clear()
    f.binding.update(
        json.loads((package / "epic-handler-goal.binding.json").read_bytes())
    )
    f.document.clear()
    f.document.update(yaml.safe_load((package / "epic-handler-goal.yaml").read_bytes()))
    target = f.assignment["target"]
    target["procedure_plan"].update(
        entrypoint="epic-handler", family="goal", due_operations={}
    )
    target.update(candidate="exact-candidate", plan="exact-plan")
    f.observation = f.observe("task-investigate", attempt="task-investigate-attempt")
    select_validation_original(f, "task-context", {"context": "Original task context"})
    (slot,) = f.binding["nodes"]["task-investigate"]["role_slots"]
    claim = slot_claim(f.assignment, slot, "actual-investigator")
    target["role_evidence"] = {
        "task-investigate": {"instances": {slot["selector"]: [claim]}}
    }
    dispatch = f.consume()
    assert dispatch["status"] == "dispatch-ready"
    assignment = dispatch["dispatch"]
    prepared, report = issue_readonly_investigation(
        f.repository, assignment, claim["observation"]
    )
    capture = prepared["issued_assignment"]
    legacy_reference = {
        key: value
        for key, value in capture["reference"].items()
        if key != "investigation_protocol"
    }
    if form != "versioned":
        capture = {**capture, "reference": legacy_reference}
        report.update({field: assignment[field] for field in roles.ISSUED_FIELDS})
        prepared["request"]["bytes"] = "Complete the original investigation."
        if form == "legacy-inline":
            report["assignment"] = assignment
        else:
            report["assignment"] = legacy_reference
            prepared["request"]["bytes"] = json.dumps(
                {
                    "operation": prepared["request"]["reference"],
                    "issued_assignment": legacy_reference,
                }
            )
    reserved = roles.reserve(
        assignment,
        {**dispatch, "observation_basis": "fresh-observe"},
        claim,
        prepared["request"],
    )
    assert reserved["status"] == "reserved"
    reservation = reserved["reservation"]
    actor = reservation["instance"]
    report["native"] = actor
    intaken, observation, original = intake_readonly_investigation(
        reservation, capture, report
    )
    assert intaken["status"] == "intaken"

    if form == "versioned":
        full_fields = {key: assignment[key] for key in roles.ISSUED_FIELDS}
        inline = {
            **original,
            "body": json.dumps({**report, **full_fields, "assignment": assignment}),
        }
        stripped = {
            **original,
            "body": json.dumps(
                {**report, **full_fields, "assignment": legacy_reference}
            ),
            "issued_assignment": {**capture, "reference": legacy_reference},
        }
        markdown = with_producer_proof(
            {
                **original,
                "media_type": "text/markdown",
                "assignment": assignment,
                "body": "# Original investigation",
            }
        )
        for downgrade in (inline, stripped, markdown):
            assert (
                roles.intake(reservation, downgrade)["reason"]
                == "original-report-unverified"
            )
        failed = {
            **observation,
            "operation": {**observation["operation"], "status": "failed"},
        }
        old_intake = {**intaken["reservation"], "original": inline}
        assert (
            roles.settle(old_intake, failed)["reason"] == "original-intake-unverified"
        )

    changed = {**report, "changed_artifacts": [{"path": "modified.md"}]}
    invalid = {**original, "body": json.dumps(changed)}
    assert roles.intake(reservation, invalid)["reason"] == "original-report-unverified"
    nonempty = {**intaken["reservation"], "original": invalid}
    assert roles.settle(nonempty, observation)["reason"] == "original-intake-unverified"
    settled = roles.settle(intaken["reservation"], observation)
    assert settled["status"] == "settled"

    f.observation = f.observe("task-team")
    a5_validation_completed(
        f,
        "task-investigate",
        report,
        producer=actor["public_handle"],
        scope="task-investigation",
        attempt_id="task-investigate-attempt",
    )
    selected = f.qualification["current_action_checkpoint"]["originals"][-1]
    original_pin = selected["artifact"]
    selected["source"]["target"] = roles._assigned_target(assignment)
    selected.pop("assignment")
    completion = selected.pop("native_completion")
    if form == "versioned":
        with pytest.raises(BundleError, match="incomplete origin fields"):
            f.consume()
    selected["role_reservation"] = settled["reservation"]
    if form == "versioned":
        with pytest.raises(BundleError, match="lacks settlement or native completion"):
            f.consume()
    selected["native_completion"] = completion
    evidence = f.consume()["current_evidence"]
    [original] = evidence["originals"]
    assert original["artifact"] == original_pin
    assert original["body"] == json.dumps(report)
    if form == "versioned":
        proof = evidence["investigation_author_proof"]
        assert proof["artifact"] == original_pin
        assert proof["source"] == selected["source"]
        assert proof["role_reservation"] == settled["reservation"]
        assert proof["native_completion"] == completion
        assert (
            proof["investigation_protocol"]
            == report["assignment"]["investigation_protocol"]
        )

        node = "task-result-assessment"
        assessment = copy.deepcopy(f.assignment)
        assessment["checkpoint"] = node
        assessment["procedure"] = {"node": node, "native": f.observe(node)["status"]}
        handle = actor["public_handle"]
        assessment["target"]["authors"] = [handle]
        declaration = f.binding["nodes"][node]
        slot = next(
            row for row in declaration["role_slots"] if row["role"] == "Task Evaluator"
        )
        seat = {
            "instances": {
                slot["selector"]: [slot_claim(assessment, slot, "independent-te")]
            },
            "peer_views_withheld": True,
        }
        assessment["target"]["role_evidence"] = {node: seat}

        def apply_author(reference):
            seat["original_authors"] = {handle: reference}
            scoped = copy.deepcopy(assessment)
            scoped["work"].update(
                display_role=slot["role"], assignment_scope=slot["scope"]
            )
            return execution.apply_current_role_slots(
                assessment, [scoped], [slot], declaration
            )

        echoed = {
            **report,
            **{field: assignment[field] for field in roles.ISSUED_FIELDS},
        }
        echoed_pin = a6_original(f.repository, "echoed-investigator.json", echoed)
        for pin in (original_pin, echoed_pin):
            with pytest.raises(
                BundleError, match="lacks matching settled author proof"
            ):
                apply_author(pin)
        assert (
            apply_author({**original_pin, "role_reservation": settled["reservation"]})
            == {}
        )
        with pytest.raises(
            BundleError, match="Settled role result does not bind the raw report"
        ):
            apply_author({**original_pin, "role_reservation": intaken["reservation"]})
    else:
        assert "investigation_author_proof" not in evidence

    f.observation = f.observe("task-plan")
    select_validation_original(f, "task-team", {"outcome": "Selected investigation"})
    planned = f.consume()
    assert planned["node"] == "task-plan"
    assert planned["status"] in {"initialization-required", "dispatch-ready"}


def test_readonly_investigation_citation_settlement_contract(current_action):
    import adaptive_roles as roles
    import yaml
    from adaptive_definitions import ASSETS
    from test_adaptive_roles_unit import slot_claim

    f = current_action
    package = ASSETS / "adaptive/reusable"
    f.binding.clear()
    f.binding.update(
        json.loads((package / "epic-handler-goal.binding.json").read_bytes())
    )
    f.document.clear()
    f.document.update(yaml.safe_load((package / "epic-handler-goal.yaml").read_bytes()))
    target = f.assignment["target"]
    target["procedure_plan"].update(
        entrypoint="epic-handler", family="goal", due_operations={}
    )
    target.update(candidate="exact-candidate", plan="exact-plan")
    f.observation = f.observe("task-investigate", attempt="task-investigate-attempt")
    select_validation_original(f, "task-context", {"context": "Original task context"})
    (slot,) = f.binding["nodes"]["task-investigate"]["role_slots"]
    claim = slot_claim(f.assignment, slot, "actual-investigator")
    target["role_evidence"] = {
        "task-investigate": {"instances": {slot["selector"]: [claim]}}
    }
    dispatch = f.consume()
    assert dispatch["status"] == "dispatch-ready"
    assignment = dispatch["dispatch"]
    prepared, base_report = issue_readonly_investigation(
        f.repository, assignment, claim["observation"]
    )
    reserved = roles.reserve(
        assignment,
        {**dispatch, "observation_basis": "fresh-observe"},
        claim,
        prepared["request"],
    )
    assert reserved["status"] == "reserved"
    reservation = reserved["reservation"]
    actor = reservation["instance"]
    handle = actor["public_handle"]
    base_report["native"] = actor
    capture = prepared["issued_assignment"]

    def check_report(report_body, *, observed_outputs=None):
        intaken, observation, _ = intake_readonly_investigation(
            reservation, capture, report_body
        )
        assert intaken["status"] == "intaken"
        if observed_outputs is not None:
            observation["outputs"] = observed_outputs
        return roles.settle(intaken["reservation"], observation)

    def disposed_row(path, *, creator=handle, extra=None, disposition="retained"):
        row = {
            "path": path,
            "creator": creator,
            "creator_settled": True,
            "consumers_settled": True,
            "disposition": disposition,
        }
        if disposition == "retained":
            row.update(
                consumer="Coordinator",
                reason="Investigation review",
                retention_end="task-team settled",
            )
        if extra:
            row.update(extra)
        return row

    # Realistic read-only citations settle cleanly with empty outputs.
    settled = check_report(base_report)
    assert settled["status"] == "settled"

    # Exact lease-69 failure shape: 5 pre-existing inputs cited with path/bytes/sha256
    # and no creator, including an escaping ../../ custody path.
    digest_a = "sha256:" + "a" * 64
    digest_b = "sha256:" + "b" * 64
    digest_c = "sha256:" + "c" * 64
    digest_d = "sha256:" + "d" * 64
    digest_e = "sha256:" + "e" * 64
    contained_inputs = [
        {
            "path": ".podway/runtime/epic043-task001-investigation-assignment.json",
            "bytes": 51915,
            "sha256": digest_a,
            "basis": "Firsthand byte verification of the exact issued assignment.",
        },
        {
            "path": ".podway/runtime/epic043-task001-context.json",
            "bytes": 4795,
            "sha256": digest_b,
            "basis": "Selected Coordinator original.",
        },
        {
            "path": ".podway/procedures/.candidates/cand/procedure.yaml",
            "bytes": 125505,
            "sha256": digest_c,
        },
        {
            "path": ".podway/procedures/.candidates/cand/binding.json",
            "bytes": 33967,
            "sha256": digest_d,
        },
    ]
    escape_input = {
        "path": "../../epic043-custody-private/lease69-epic-handler/P07-prepared-assignment.original.json",
        "bytes": 142121,
        "sha256": digest_e,
        "basis": "Supplied preparation observations.",
    }
    lease69_entries = [*contained_inputs, escape_input]
    lease69_report = {
        **base_report,
        "evidence": [*lease69_entries, "docs/roadmap/README.md", "AGENTS.md"],
        "changed_artifacts": [],
        "outputs": [],
    }
    lease69_attempt = [
        disposed_row(
            entry["path"],
            extra={"bytes": entry["bytes"], "sha256": entry["sha256"]},
        )
        for entry in lease69_entries
    ]
    for observed in ([], lease69_attempt):
        result = check_report(lease69_report, observed_outputs=observed)
        assert (result["status"], result["reason"]) == (
            "held",
            "owned-outputs-unsettled",
        )

    # Contained path-bearing pre-existing input objects lacking creator cannot be cured.
    contained_only = {**base_report, "evidence": contained_inputs}
    contained_attempt = [
        disposed_row(
            entry["path"],
            extra={"bytes": entry["bytes"], "sha256": entry["sha256"]},
        )
        for entry in contained_inputs
    ]
    for observed in ([], contained_attempt):
        result = check_report(contained_only, observed_outputs=observed)
        assert (result["status"], result["reason"]) == (
            "held",
            "owned-outputs-unsettled",
        )

    # Escape ../../ path dict cannot be cured even when creator is provided.
    for entry in (escape_input, {**escape_input, "creator": handle}):
        escaped = {**base_report, "evidence": [entry]}
        escaped_attempt = [
            disposed_row(
                entry["path"],
                extra={"bytes": entry["bytes"], "sha256": entry["sha256"]},
            )
        ]
        for observed in ([], escaped_attempt):
            result = check_report(escaped, observed_outputs=observed)
            assert (result["status"], result["reason"]) == (
                "held",
                "owned-outputs-unsettled",
            )

    # Leading-'/' path string without creator in top-level or results[].evidence is held.
    for leading_path in (f"{f.repository}/README.md", "/private/tmp/preexisting.json"):
        top_level = {**base_report, "evidence": [leading_path]}
        in_result = copy.deepcopy(base_report)
        in_result["results"][0]["evidence"] = [leading_path]
        for report_variant in (top_level, in_result):
            for observed in ([], [disposed_row(leading_path)]):
                result = check_report(report_variant, observed_outputs=observed)
                assert (result["status"], result["reason"]) == (
                    "held",
                    "owned-outputs-unsettled",
                )

    # Actual created output in outputs or evidence requires corroborated disposition.
    for created_path in ("notes/scratch.md", "/tmp/created-note.txt"):
        created = {"path": created_path, "creator": handle}
        variants = [
            {**base_report, "outputs": [created]},
            {**base_report, "settlement": {"outputs": [created]}},
            {**base_report, "evidence": [*base_report["evidence"], created]},
        ]
        in_result_created = copy.deepcopy(base_report)
        in_result_created["results"][0]["evidence"].append(created)
        variants.append(in_result_created)
        for report_variant in variants:
            assert (
                check_report(report_variant, observed_outputs=[])["reason"]
                == "owned-outputs-unsettled"
            )
            wrong_creator = [disposed_row(created_path, creator="other-actor")]
            unsettled_creator = [
                disposed_row(created_path, extra={"creator_settled": False})
            ]
            for bad_observed in (wrong_creator, unsettled_creator):
                result = check_report(report_variant, observed_outputs=bad_observed)
                assert (result["status"], result["reason"]) == (
                    "held",
                    "owned-outputs-unsettled",
                )
            for disposition in ("removed", "retained"):
                good = check_report(
                    report_variant,
                    observed_outputs=[
                        disposed_row(created_path, disposition=disposition)
                    ],
                )
                assert good["status"] == "settled"

    # Non-path strings in outputs are rejected at settlement.
    non_path_output = {**base_report, "outputs": ["docs/roadmap/README.md"]}
    result = check_report(non_path_output, observed_outputs=[])
    assert (result["status"], result["reason"]) == ("held", "owned-outputs-unsettled")


@pytest.mark.parametrize(
    "case",
    [
        "accepted",
        "partial-echo-accepted",
        "echoed-accepted",
        "legacy-inline",
        "legacy-reference-missing-issued",
        "legacy-reference-external-issued",
        "missing-proof",
        "echoed-missing-proof",
        "foreign-session",
        "removed-current-issued",
        "missing-proof-protocol",
        "wrong-proof-protocol",
        "unsettled",
        "foreign-native-selection",
        "echoed-mismatch",
    ],
)
def test_validation_archived_compact_author_bare_pin(current_action, monkeypatch, case):
    import adaptive_roles as roles

    read_member = member_author_receipts

    def member_with_investigator(
        f, member, task_work, terminal, disposition, commit, outcomes
    ):
        status = copy.deepcopy(terminal["result"]["status"])
        status["session"].update(lifecycle="running", revision=3)
        if case == "foreign-session":
            status["session"]["id"] = "foreign-archive"
        status["current"] = {
            "node": {
                "node_type": "action",
                "graph_node_id": "task-investigate",
                "node_definition_id": "task-investigate",
            },
            "attempt": {
                "attempt_id": "task-investigate-original",
                "attempt_number": 1,
            },
        }
        actor = {
            "route": "native",
            "public_handle": "original-ui-author",
            "runtime_session": "original-author-runtime",
        }
        assignment = {
            "schema": "aquarium.assignment/v3",
            "checkpoint": "task-investigate",
            "role": "executor",
            "procedure": {"node": "task-investigate", "native": status},
            "work": {
                **task_work,
                "display_role": "Task Operator",
                "assignment_scope": "task-investigation",
            },
            "authority": {"effects": []},
            "native": actor,
            "target": {
                "active_operation": {"type": "action"},
                "base": "original-base",
                "role_duty": "investigation",
                "role_execution": {"route": "native"},
                "procedure_plan": {"entrypoint": "epic-handler", "family": "goal"},
            },
        }
        if case.startswith("legacy-reference"):
            node = "task-implement"
            assignment["checkpoint"] = assignment["procedure"]["node"] = node
            status["current"]["node"].update(
                graph_node_id=node, node_definition_id=node
            )
            status["current"]["attempt"]["attempt_id"] = "original-implement"
            status["session"]["id"] = "earlier-assignment-session"
            assignment["work"]["assignment_scope"] = "task-implementation"
            assignment["target"]["role_duty"] = "delivery"
            assignment["authority"]["effects"] = ["work"]
            root = f.repository
            if case == "legacy-reference-external-issued":
                root = f.repository.parent
            path = root / f"{f.repository.name}-issued-implement.json"
            issued = a6_original(root, path.name, assignment)
            issued["path"] = str(path)
            issued.pop("media_type")
            if case == "legacy-reference-missing-issued":
                path.unlink()
            report = {
                "schema": "aquarium.executor-handoff/v3",
                "assignment": issued,
                "native": actor,
                **{key: assignment[key] for key in roles.ISSUED_FIELDS},
            }
            return read_member(
                f,
                member,
                task_work,
                terminal,
                disposition,
                commit,
                outcomes,
                author_report=report,
            )
        prepared, report = issue_readonly_investigation(f.repository, assignment, actor)
        if case.startswith("echoed-") or case == "legacy-inline":
            report.update({key: assignment[key] for key in roles.ISSUED_FIELDS})
        if case == "partial-echo-accepted":
            report["work"] = assignment["work"]
        if case == "legacy-inline":
            report["assignment"] = assignment
        reservation = {
            "instance": actor,
            "request": prepared["request"],
            "assignment": assignment,
        }
        issued = prepared["issued_assignment"]
        if case == "legacy-inline":
            tagged, _, _ = intake_readonly_investigation(reservation, issued, report)
            assert (tagged["status"], tagged["reason"]) == (
                "held",
                "original-report-unverified",
            )
            reservation["request"] = {
                **reservation["request"],
                "bytes": "Complete the original investigation.",
            }
            issued = {
                **issued,
                "reference": {
                    key: value
                    for key, value in issued["reference"].items()
                    if key != "investigation_protocol"
                },
            }
        intaken, observation, _ = intake_readonly_investigation(
            reservation, issued, report
        )
        assert intaken["status"] == "intaken"
        settled = roles.settle(intaken["reservation"], observation)
        assert settled["status"] == "settled"
        retained = settled["reservation"]
        if case == "unsettled":
            retained = intaken["reservation"]
        if case == "echoed-mismatch":
            report = {
                **report,
                "target": {**report["target"], "base": "different-base"},
            }
            retained = copy.deepcopy(retained)
            retained["original"]["body"] = json.dumps(report)
            issued = retained["original"]["issued_assignment"]
            assert roles._matches_issued_assignment(
                report["assignment"], assignment, issued
            )
            assert report["target"] != assignment["target"]
            assert (
                roles.settle(retained, observation)["reason"]
                == "original-intake-unverified"
            )
        reports = read_member(
            f,
            member,
            task_work,
            terminal,
            disposition,
            commit,
            outcomes,
            investigation=(report, retained, case),
        )
        assert set(reports[actor["public_handle"]]) == {
            "path",
            "bytes",
            "sha256",
            "media_type",
        }
        if case == "echoed-mismatch":
            pin = reports[actor["public_handle"]]
            raw = (f.repository / pin["path"]).read_bytes()
            assert raw == retained["original"]["body"].encode()
            assert sha256(raw) == pin["sha256"]
            assert len(raw) == pin["bytes"]
        if case == "removed-current-issued":
            (f.repository / "issued-investigation.json").unlink()
        return reports

    monkeypatch.setattr(
        sys.modules[__name__], "member_author_receipts", member_with_investigator
    )
    if case in {
        "accepted",
        "partial-echo-accepted",
        "echoed-accepted",
        "legacy-inline",
        "legacy-reference-missing-issued",
        "legacy-reference-external-issued",
        "removed-current-issued",
    }:
        test_handler_early_ee_continuity(
            current_action, monkeypatch, "entry-validation"
        )
    else:
        with pytest.raises(
            BundleError,
            match=(
                "investigator|investigation|assignment bytes changed|selected producer"
                "|Settled role result|native completion"
            ),
        ):
            test_handler_early_ee_continuity(
                current_action, monkeypatch, "entry-validation"
            )


def member_author_receipts(
    f,
    member,
    task_work,
    terminal,
    disposition,
    commit,
    outcomes,
    *,
    investigation=None,
    author_report=None,
):
    """Build the original Handler Task's actual-shaped archived native records."""
    work = {
        key: task_work[key] for key in ("repository", "workflow_owner", "epic", "task")
    }
    author = "original-ui-author"
    reports = {
        author: a6_original(
            f.repository,
            "member-author-original.json",
            {
                "schema": "aquarium.executor-handoff/v3",
                "work": work,
                "native": {
                    "route": "native",
                    "public_handle": author,
                    "runtime_session": "original-author-runtime",
                },
            },
        )
    }
    if investigation is not None:
        author_report, reservation, case = investigation
    if author_report is not None:
        reports[author] = a6_original(
            f.repository, "member-author-original.json", author_report
        )
    status = terminal["result"]["status"]
    sid = status["session"]["id"]
    handoff = disposition["result"]["disposition"]
    identity = {
        "protocol_major": 1,
        "command": "session.terminal_disposition",
        "workspace_id": "workspace",
        "preconditions": {"session_id": sid, "session_revision": 12},
        "payload": {
            "disposition": {
                key: handoff[key] for key in ("kind", "summary", "reference")
            },
            "actor": None,
        },
    }
    key = "archive-author-disposition"
    request_digest = sha256(execution.canonical_json(identity))
    origin = {
        "disposition_request": a6_original(
            f.repository,
            f"{key}.json",
            {
                "idempotency_key": key,
                "canonical_identity": identity,
                "request_digest": request_digest,
            },
        )
    }
    outcomes[key] = {
        "found": True,
        "idempotency_key": key,
        "outcome": {
            "scope": "session",
            "request_digest": request_digest,
            "response": disposition,
        },
    }
    acceptance = {"decision": "approved", "target": "accepted-member-image"}
    records = [
        (
            "task-delivery",
            "task-result-assessment",
            4,
            {
                "work_authors": {
                    "authors": [author],
                    "reports": reports,
                    "target": acceptance["target"],
                }
            },
        ),
        (
            "task-commit",
            "task-postcommit",
            8,
            {
                "acceptance": acceptance,
                "snapshot": {"target": acceptance["target"]},
                "context": {
                    "authors": [author],
                    "candidate": acceptance["target"],
                    "work_unit_kind": "member-task",
                },
                "change_origin": {
                    "repository": work["repository"],
                    "workflow-owner": work["workflow_owner"],
                    "epic": work["epic"],
                    "task": work["task"],
                    "candidate": acceptance["target"],
                },
                "grant": {
                    "id": "original-member-grant",
                    "consumed_by": "original-member-commit",
                },
                "original_commit": {
                    **{key: commit[key] for key in ("commit", "parent", "tree")},
                    "effect_verified": True,
                    "grant": "original-member-grant",
                    "operation": "original-member-commit",
                    "acceptance_sha256": sha256(execution.canonical_json(acceptance)),
                },
            },
        ),
    ]
    if investigation is not None:
        records.insert(0, ("task-investigate", "task-team", 3, None))
    for node, next_node, revision, body in records:
        attempt, next_attempt = f"{node}-original", f"{next_node}-original"
        ref = (
            reports[author]
            if node == "task-investigate"
            else a6_original(f.repository, f"member-{node}-worker.json", body)
        )
        if node == "task-investigate" and case == "foreign-native-selection":
            ref = a6_original(
                f.repository, "foreign-investigator-original.json", {"different": True}
            )
        typed = {
            "location_type": "path",
            "location": ref["path"],
            "media_type": ref["media_type"],
            "sha256_digest": ref["sha256"],
            "size_bytes": ref["bytes"],
        }
        items = [{"item_id": "original-evidence", "type": "artifact", "value": typed}]
        if node == "task-commit":
            pin = a6_original(
                f.repository,
                "native-verified-member-reference.json",
                {
                    **body["original_commit"],
                    "snapshot": body["snapshot"],
                },
            )
            items.append(
                {
                    "item_id": "verified-commit-reference",
                    "type": "artifact",
                    "value": {
                        **typed,
                        "location": pin["path"],
                        "sha256_digest": pin["sha256"],
                        "size_bytes": pin["bytes"],
                    },
                }
            )
        key = f"archive-author-{node}"
        request = {
            "session_id": sid,
            "session_revision": revision,
            "attempt_id": attempt,
            "workspace_uuid": "workspace",
            "idempotency_key": key,
        }
        digest = sha256(
            execution.canonical_json(
                {
                    "command": "session.complete",
                    "protocol_major": 1,
                    "workspace_id": "workspace",
                    "preconditions": {
                        key: request[key]
                        for key in ("session_id", "session_revision", "attempt_id")
                    },
                    "payload": {},
                    "return_observation": True,
                }
            )
        )
        wire = {
            "schema": "podway.output/v4",
            "command": "session.complete",
            "workspace": {
                "uuid": "workspace",
                "latest_workspace_sequence": revision + 1,
            },
            "session": {
                "id": sid,
                "revision_before": revision,
                "revision_after": revision + 1,
            },
            "result": {
                "schema": "podway.mutation-observation-result/v1",
                "workspace_sequence": revision + 1,
                "mutation_result": {
                    "schema": "podway.stage-transition-result/v3",
                    "transition": "complete",
                    "session_state": "running",
                    "revision": revision + 1,
                    "from_graph_node_id": node,
                    "from_attempt_id": attempt,
                    "to_graph_node_id": next_node,
                    "to_attempt_id": next_attempt,
                },
                "observation": {
                    "schema": "podway.observation-result/v6",
                    "status": {
                        "session": {
                            "id": sid,
                            "revision": revision + 1,
                            "lifecycle": "running",
                        },
                        "goal_revision": 1,
                        "current": {
                            "node": {"graph_node_id": next_node},
                            "attempt": {"attempt_id": next_attempt},
                        },
                    },
                    "guidance": {
                        "revision": revision + 1,
                        "procedure_digest": status["procedure"]["digest"],
                        "readback": [
                            {
                                "source_graph_node_id": node,
                                "source_attempt_id": attempt,
                                "source_attempt_number": 1,
                                "state": "resolved",
                                "items_digest": sha256(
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
                                ),
                            }
                        ],
                    },
                },
            },
        }
        outcomes[key] = {
            "found": True,
            "idempotency_key": key,
            "outcome": {"scope": "session", "request_digest": digest, "response": wire},
        }
        origin[node] = {
            "attempt_id": attempt,
            "attempt_number": 1,
            "native_completion": a6_original(
                f.repository, f"{key}.json", {"request": request, "items": items}
            ),
        }
        if node == "task-investigate":
            completion = origin.pop(node)
            if case not in {"missing-proof", "echoed-missing-proof", "legacy-inline"}:
                records[1][3]["work_authors"]["investigation_proofs"] = {
                    author: {
                        "source": {
                            "session_id": sid,
                            "placement": node,
                            "attempt_id": attempt,
                            "item_id": "original-evidence",
                            "value_digest": execution.native_value_digest(
                                "artifact", typed
                            ),
                            "work": work,
                            "producer": author,
                            "scope": "task-investigation",
                            "target": "original-base",
                        },
                        "artifact": reports[author],
                        "attempt_number": completion["attempt_number"],
                        "team_attempt_id": next_attempt,
                        "native_completion": completion["native_completion"],
                        "role_reservation": reservation,
                        **(
                            {}
                            if case == "missing-proof-protocol"
                            else {
                                "investigation_protocol": (
                                    "foreign-protocol"
                                    if case == "wrong-proof-protocol"
                                    else author_report["assignment"][
                                        "investigation_protocol"
                                    ]
                                )
                            }
                        ),
                    }
                }
    member["author_origin"] = origin
    f.member_authors = reports
    return reports


def handler_entry_originals(
    f,
    foreign=None,
    *,
    plan="approved-early-plan",
    handle="observed-ee-handle",
    first_session="workflow",
    successor_session="successor-workflow",
    member_commit=None,
):
    import subprocess
    from types import SimpleNamespace

    import adaptive_admission
    import adaptive_bundles
    from adaptive_definitions import ASSETS
    from adaptive_roles import role_slot_profile
    from adaptive_suitability import retention_scope
    from test_adaptive_roles_unit import observations

    if not (f.repository / ".git").exists():
        subprocess.run(["git", "init", "-q", str(f.repository)], check=True)
    packaged = isinstance(foreign, str) and foreign.startswith("entry-")
    validation_entry = packaged and foreign not in {
        "entry-goal",
        "entry-uncertain",
        "entry-missing",
        "entry-missing-both",
        "entry-task-evaluator",
        "entry-wrong-root",
    }
    roots = ["definitions"]
    f.assignment["authority"]["preparation"] = {
        "native_authoring": True,
        "roots": roots,
        "write_root": roots[0],
    }
    operation = "native-planning-ee"
    entry = "task-context"
    work = execution.work_identity(f.assignment)
    assignment = f.assignment
    assignment["target"].update(
        plan=plan,
        coordinator_identity=f.assignment["target"].get(
            "coordinator_identity",
            {
                "route": "native",
                "public_handle": "co",
                "runtime_session": "co-runtime",
            },
        ),
    )
    report = ordinary_original(
        {
            "work": work,
            "scope": "epic-plan",
            "placement": "prepare-plan",
            "producer": handle,
            "session_id": None,
            "attempt_id": None,
            "target": plan,
        },
        evaluator=True,
    )
    report["findings"] = []
    report["target"] = {"plan": plan}
    report["native"].update(route="native", runtime_session="actual-ee-runtime")
    report["assignment"]["target"] = report["target"]
    report["assignment"]["procedure"] = None
    report["assignment"] = execution.ordinary(report["assignment"])
    profile = role_slot_profile(assignment, "Epic Evaluator", "epic-plan")
    brief = {
        "display_role": "Epic Evaluator",
        "work_scope": {key: work[key] for key in ("repository", "epic")},
        "workflow_session": first_session,
        "profile": profile,
    }
    expected, current = observations(brief)
    for row in (expected, current):
        row.update(
            route="native", public_handle=handle, runtime_session="actual-ee-runtime"
        )
    expected["workflow_session"] = None
    current["operation"] = {"reference": operation, "settled": True}
    if foreign is True:
        current["runtime_session"] = "foreign-ee"
    report_pin = a6_original(f.repository, "early-ee-report.json", report)
    request = a6_original(
        f.repository, "early-ee-request.json", {"reference": operation}
    )
    settled = a6_original(
        f.repository,
        "early-ee-host-result.json",
        {
            "reference": operation,
            "request_sha256": request["sha256"],
            "instance": expected,
            "report": report_pin,
            "settled": True,
        },
    )
    package = ASSETS / "adaptive/reusable"
    package_keys = {}

    def native_identity(path):
        raw = adaptive_bundles.read_regular(f.repository, Path(path))
        return package_keys[sha256(raw)]

    def preview(path):
        return dict(
            zip(
                ("procedure_id", "procedure_version", "procedure_digest"),
                native_identity(path),
            )
        )

    def retain_family(family):
        source = (package / f"epic-handler-{family}.yaml").read_bytes()
        binding = json.loads(
            (package / f"epic-handler-{family}.binding.json").read_bytes()
        )
        native = {key: binding["procedure"][key] for key in ("id", "version", "digest")}
        native["schema"] = "podway.procedure/v2"
        key = adaptive_bundles.native_key(binding)
        package_keys[sha256(source)] = key
        profile = dict(
            zip(("procedure_id", "procedure_version", "procedure_digest"), key)
        )
        local = SimpleNamespace(repository=f.repository)
        retention_scope(
            f.repository, assignment, local, roots=roots, write_root=roots[0]
        )
        assert (
            adaptive_bundles.resolve_bundle(
                f.repository, roots, key, native_identity=native_identity
            )["status"]
            == "missing"
        )
        retained = adaptive_bundles.publish_bundle(
            f.repository,
            roots,
            roots[0],
            source,
            binding,
            qualify=lambda raw, mapping: adaptive_admission.qualify_known(
                raw, mapping, profile
            ),
            native_identity=native_identity,
        )
        return source, binding, native, retained

    source, binding, native, retained = retain_family("goal")
    active_source, active_binding, active_native, active_retained = (
        source,
        binding,
        native,
        retained,
    )
    bundle = Path(retained["path"]).relative_to(f.repository)
    binding_raw = (f.repository / bundle / "binding.json").read_bytes()
    source_name = (bundle / "procedure.yaml").as_posix()
    initial_goal = {
        "goal": "Approved Handler context",
        "criteria": [
            {
                "criterion_id": "approved-context",
                "statement": "Verify the exact bound Handler context.",
            }
        ],
        "actor": "Coordinator",
    }
    subject = a6_original(
        f.repository,
        "handler-entry-subject.json",
        {
            "work": {**work, "epic": "EPIC-FOREIGN"}
            if foreign == "foreign-work"
            else work,
            "plan": plan,
            "entrypoint": "epic-handler",
            "root": roots[0],
            "task_title": "Approved Handler context",
            "native": native,
            "bundle_id": retained["bundle_id"],
            "binding": {
                "path": (bundle / "binding.json").as_posix(),
                "media_type": "application/json",
                "sha256": sha256(binding_raw),
                "bytes": len(binding_raw),
            },
            "source": {
                "path": source_name,
                "sha256": sha256(source),
                "bytes": len(source),
            },
            "initial_goal": initial_goal,
        },
    )
    authority = {
        "source": "user",
        "decision": "approved",
        "plan": plan,
        "procedure": native,
        "early_ee_operation": operation,
        "early_ee_report": report_pin,
        "handler_subject": subject,
    }
    if foreign in {
        "entry-validation",
        "entry-validation-foreign-author",
        "entry-validation-missing-author",
        "entry-validation-lost-origin",
    }:
        authority.update(
            reference="original-approved-plan",
            work={**work, "task": None},
            members=[
                {"task": work["task"], "scope": "substantive"},
                {"task": "TASK-003", "scope": "record-only-closeout"},
            ],
        )
    assignment["authority"].setdefault("user_directions", []).append(authority)
    attempt = {"attempt_id": "begin-attempt", "attempt_number": 1}
    running = {
        "session": {"id": first_session, "revision": 1, "lifecycle": "running"},
        "procedure": native,
        "goal_revision": 1,
        "current": {"attempt": attempt, "node": {"graph_node_id": entry}},
    }
    first = {
        "subject": subject,
        "observation": a6_original(
            f.repository,
            "first-observe.json",
            {
                "schema": "podway.output/v4",
                "command": "session.observe",
                "workspace": {"uuid": "workspace"},
                "result": {"schema": "podway.observation-result/v6", "status": running},
            },
        ),
    }
    outcomes = {}
    for name, mutation in (
        (
            "start",
            {
                "schema": "podway.session-start-result/v4",
                "session_state": "prepared",
                "revision": 0,
                "goal_defined": False,
            },
        ),
        (
            "begin",
            {
                "schema": "podway.session-begin-result/v2",
                "session_state": "running",
                "revision": 1,
                "goal_defined": True,
                "goal_revision": 1,
                "entry_graph_node_id": entry,
                "attempt": attempt,
            },
        ),
    ):
        command = f"session.{name}"
        response = {
            "schema": "podway.output/v4",
            "command": command,
            "workspace": {"uuid": "workspace"},
            "result": {
                **mutation,
                "session_id": first_session,
                "procedure_digest": native["digest"],
            },
        }
        identity = {
            "command": command,
            "protocol_major": 1,
            "workspace_id": "workspace",
        }
        if packaged:
            frame = (
                running
                if name == "begin"
                else {
                    "session": {
                        "id": first_session,
                        "lifecycle": "prepared",
                        "revision": 0,
                    },
                    "procedure": native,
                    "current": None,
                    "goal_revision": None,
                }
            )
            response["session"] = {
                "id": first_session,
                "lifecycle": frame["session"]["lifecycle"],
                "revision_before": 0 if name == "begin" else None,
                "revision_after": frame["session"]["revision"],
            }
            response["workspace"]["latest_workspace_sequence"] = (
                12 if name == "begin" else 11
            )
            response["result"] = {
                "schema": "podway.mutation-observation-result/v1",
                "workspace_sequence": response["workspace"][
                    "latest_workspace_sequence"
                ],
                "mutation_result": response["result"],
                "observation": {
                    "schema": "podway.observation-result/v6",
                    "status": frame,
                },
            }
            identity["return_observation"] = True
        if name == "start":
            identity["preconditions"] = {
                "procedure_digest": native["digest"],
                "expected_procedure_digest": native["digest"],
            }
            identity["payload"] = {
                "source": {
                    "procedure": "wrong.yaml"
                    if foreign == "foreign-start"
                    else source_name
                },
                "task_title": "Approved Handler context",
            }
        else:
            identity["preconditions"] = {
                "session_id": first_session,
                "session_revision": 0,
            }
            identity["payload"] = {
                "initial_goal": (
                    {**initial_goal, "goal": "Different goal"}
                    if foreign == "foreign-begin"
                    else initial_goal
                )
            }
        digest = sha256(execution.canonical_json(identity))
        first[name] = a6_original(f.repository, f"first-{name}.json", response)
        first[f"{name}_request"] = a6_original(
            f.repository,
            f"first-{name}-request.json",
            {
                "idempotency_key": name,
                "canonical_identity": identity,
                "request_digest": digest,
            },
        )
        outcomes[name] = {
            "found": True,
            "idempotency_key": name,
            "outcome": {"request_digest": digest, "response": response},
        }
    if foreign in {"uncertain-begin", "entry-uncertain"}:
        outcomes["begin"] = {"idempotency_key": "begin", "found": False}
    facts = {
        "handler_early_ee": {
            "approval": a6_original(f.repository, "early-approval.json", authority),
            "result": settled,
            "request": request,
            "report": report_pin,
            "assignment": a6_original(
                f.repository, "early-issued.json", report["assignment"]
            ),
            "first": first,
        }
    }
    successor_case = foreign in {"successor", "foreign-successor"} or validation_entry
    current_status = running
    if successor_case:
        next_id = successor_session
        next_work = {**work, "task": None if validation_entry else "TASK-002"}
        next_subject = json.loads((f.repository / subject["path"]).read_bytes())
        next_subject["work"] = (
            {**next_work, "epic": "EPIC-FOREIGN"}
            if foreign == "foreign-successor"
            else next_work
        )
        next_entry = entry
        if validation_entry:
            active_source, active_binding, active_native, active_retained = (
                retain_family("validation")
            )
            next_entry = "epic-context"
            next_bundle = Path(active_retained["path"]).relative_to(f.repository)
            next_binding = (f.repository / next_bundle / "binding.json").read_bytes()
            next_subject.update(
                native=active_native,
                bundle_id=active_retained["bundle_id"],
                source={
                    "path": (next_bundle / "procedure.yaml").as_posix(),
                    "bytes": len(active_source),
                    "sha256": sha256(active_source),
                },
                binding={
                    "path": (next_bundle / "binding.json").as_posix(),
                    "media_type": "application/json",
                    "bytes": len(next_binding),
                    "sha256": sha256(next_binding),
                },
            )
        entry_pin = a6_original(f.repository, "successor-subject.json", next_subject)
        terminal = a6_original(
            f.repository,
            "disposed-predecessor.json",
            {
                "schema": "podway.output/v4",
                "command": "session.observe",
                "workspace": {"uuid": "workspace"},
                "result": {
                    "schema": "podway.observation-result/v6",
                    "status": {
                        "session": {
                            "id": "alien-workflow"
                            if foreign == "entry-foreign-predecessor"
                            else first_session,
                            "revision": 12,
                            "lifecycle": "completed",
                        },
                        "procedure": native,
                        "current": None,
                        "goal_revision": 1,
                        "latest_goal_outcome": "achieved",
                    },
                    "guidance": None,
                },
            },
        )
        commit = None
        if validation_entry:
            git = [
                "git",
                "-C",
                str(f.repository),
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
            ]
            if subprocess.run(
                [*git, "rev-parse", "--verify", "HEAD^"],
                capture_output=True,
                check=False,
            ).returncode:
                subprocess.run(
                    [*git, "commit", "--allow-empty", "-qm", "base"],
                    check=True,
                )
                subprocess.run(
                    [
                        *git,
                        "commit",
                        "--allow-empty",
                        "-qm",
                        "member",
                        "-m",
                        f"Aquarium-Workflow: {work['workflow_owner']}\nAquarium-Epic: {work['epic']}\nAquarium-Task: {work['task']}",
                    ],
                    check=True,
                )
            selected_commit = member_commit or "HEAD"
            head, parent, tree = subprocess.check_output(
                [
                    *git,
                    "rev-parse",
                    selected_commit,
                    f"{selected_commit}^",
                    f"{selected_commit}^{{tree}}",
                ],
                text=True,
            ).splitlines()
            if foreign != "entry-existing-validation":
                (f.repository / ".git/info/exclude").write_text("/*\n")
            commit = a6_original(
                f.repository,
                "verified-member.json",
                {
                    "task": work["task"],
                    "epic": work["epic"],
                    "workflow": work["workflow_owner"],
                    "commit": head,
                    "parent": parent,
                    "tree": tree,
                    "reconciled_diff": True,
                    "reconciled_identity": True,
                },
            )
        disposition = a6_original(
            f.repository,
            "predecessor-disposition.json",
            {
                "schema": "podway.output/v4",
                "command": "session.terminal_disposition",
                "workspace": {"uuid": "workspace"},
                "result": {
                    "schema": "podway.terminal-disposition-result/v2",
                    "session_id": "alien-workflow"
                    if foreign == "entry-foreign-predecessor"
                    else first_session,
                    "session_revision": 12,
                    "disposition": {
                        "kind": "handed_off",
                        **({"reference": commit["path"]} if commit else {}),
                    },
                },
            },
        )
        if validation_entry:
            members = [
                {
                    "task": work["task"],
                    "scope": "substantive",
                    "terminal": terminal,
                    "commit": commit,
                    "disposition": disposition,
                },
                {"task": "TASK-003", "scope": "record-only-closeout"},
            ]
            if foreign == "entry-mixed":
                members.append(
                    {
                        **members[0],
                        "task": "TASK-002",
                        "scope": "mixed",
                        "open_correction": True,
                    }
                )
            if foreign == "entry-start-foreign-position":
                terminal_body = json.loads(
                    (f.repository / terminal["path"]).read_bytes()
                )
                terminal_body["result"]["status"]["session"]["id"] = "next-member"
                commit_body = json.loads((f.repository / commit["path"]).read_bytes())
                commit_body["task"] = "TASK-002"
                subprocess.run(
                    [
                        *git,
                        "commit",
                        "--allow-empty",
                        "-qm",
                        "later member",
                        "-m",
                        f"Aquarium-Workflow: {work['workflow_owner']}\nAquarium-Epic: {work['epic']}\nAquarium-Task: TASK-002",
                    ],
                    check=True,
                )
                head, parent, tree = subprocess.check_output(
                    [*git, "rev-parse", "HEAD", "HEAD^", "HEAD^{tree}"],
                    text=True,
                ).splitlines()
                commit_body.update(commit=head, parent=parent, tree=tree)
                second_commit = a6_original(
                    f.repository, "later-member-commit.json", commit_body
                )
                disposition_body = json.loads(
                    (f.repository / disposition["path"]).read_bytes()
                )
                disposition_body["result"]["session_id"] = "next-member"
                disposition_body["result"]["disposition"]["reference"] = second_commit[
                    "path"
                ]
                members.append(
                    {
                        "task": "TASK-002",
                        "scope": "substantive",
                        "commit": second_commit,
                        "terminal": a6_original(
                            f.repository, "later-member-terminal.json", terminal_body
                        ),
                        "disposition": a6_original(
                            f.repository,
                            "later-member-disposition.json",
                            disposition_body,
                        ),
                    }
                )
            if foreign not in {
                "entry-foreign-predecessor",
                "entry-start-foreign-position",
            }:
                disposition_body = json.loads(
                    (f.repository / disposition["path"]).read_bytes()
                )
                disposition_body["result"]["disposition"].update(
                    summary="Validated member handed off", session_revision=12
                )
                disposition = a6_original(
                    f.repository, "member-archive-disposition.json", disposition_body
                )
                members[0]["disposition"] = disposition
                member_author_receipts(
                    f,
                    members[0],
                    work,
                    json.loads((f.repository / terminal["path"]).read_bytes()),
                    disposition_body,
                    json.loads((f.repository / commit["path"]).read_bytes()),
                    outcomes,
                )
            facts["handler_member_roster"] = a6_original(
                f.repository,
                "member-roster.json",
                {"work": next_work, "plan": plan, "members": members},
            )
        assignment["work"]["task"] = next_work["task"]
        assignment["authority"]["user_directions"].append(
            {
                "source": "user",
                "decision": "approved",
                "plan": plan,
                "work": next_subject["work"],
                "handler_subject": entry_pin,
                "predecessor_disposition": disposition,
            }
        )
        if validation_entry:
            if foreign != "entry-existing-validation":
                assignment["target"]["base"] = head
            assignment["authority"]["user_directions"][-1].update(
                reference="actual-approved-successor",
                base=head,
                members=[
                    {"task": member["task"], "scope": member["scope"]}
                    for member in members
                ],
            )
        current["workflow_session"] = next_id
        current_status = {
            **running,
            "session": {**running["session"], "id": next_id},
            "procedure": active_native,
            "current": {"attempt": attempt, "node": {"graph_node_id": next_entry}},
        }
        successor = {
            "subject": entry_pin,
            "terminal": terminal,
            "disposition": disposition,
            "observation": a6_original(
                f.repository,
                "successor-observation.json",
                {
                    "schema": "podway.output/v4",
                    "command": "session.observe",
                    "workspace": {"uuid": "workspace"},
                    "result": {
                        "schema": "podway.observation-result/v6",
                        "status": current_status,
                    },
                },
            ),
        }
        for name in ("start", "begin"):
            original_entry = json.loads(
                (f.repository / first[f"{name}_request"]["path"]).read_bytes()
            )
            identity = original_entry["canonical_identity"]
            response = copy.deepcopy(outcomes[name]["outcome"]["response"])
            wire = response["result"].get("mutation_result", response["result"])
            wire["session_id"] = next_id
            wire["procedure_digest"] = active_native["digest"]
            if packaged:
                response["session"]["id"] = next_id
                observed = response["result"]["observation"]["status"]
                observed["session"]["id"] = next_id
                observed["procedure"] = active_native
                if name == "begin":
                    observed["current"]["node"]["graph_node_id"] = next_entry
            if name == "start":
                identity["preconditions"].update(
                    session_id=first_session,
                    session_revision=12,
                    procedure_digest=active_native["digest"],
                    expected_procedure_digest=active_native["digest"],
                )
                identity["payload"]["source"]["procedure"] = next_subject["source"][
                    "path"
                ]
                wire["existing_session"] = {
                    "action": "archive",
                    "lifecycle": "completed",
                    "session_id": first_session,
                    "session_revision": 12,
                }
            else:
                identity["preconditions"]["session_id"] = next_id
                wire["entry_graph_node_id"] = next_entry
            request_key = f"successor-{name}"
            digest = sha256(execution.canonical_json(identity))
            successor[name] = a6_original(
                f.repository, f"{request_key}-result.json", response
            )
            successor[f"{name}_request"] = a6_original(
                f.repository,
                f"{request_key}-request.json",
                {
                    "idempotency_key": request_key,
                    "canonical_identity": identity,
                    "request_digest": digest,
                },
            )
            outcomes[request_key] = {
                "found": True,
                "idempotency_key": request_key,
                "outcome": {"request_digest": digest, "response": response},
            }
        facts["handler_early_ee"]["successors"] = [successor]
    return SimpleNamespace(
        packaged=packaged,
        validation=validation_entry,
        current=current,
        current_status=current_status,
        outcomes=outcomes,
        facts=facts,
        source=active_source,
        binding=active_binding,
        native=active_native,
        retained=active_retained,
        roots=roots,
        preview=preview,
        identity=native_identity,
        work=work,
        operation=operation,
        expected=expected,
        successor_case=successor_case,
        disposition=disposition if successor_case else None,
        terminal=terminal if successor_case else None,
        members=members if validation_entry else None,
        next_subject=next_subject if successor_case else None,
    )


def packaged_early_entry(f, *, plan, handle, family="validation", member_commit=None):
    # Supply native outcome lookup and retained bytes at the mocked transport
    # boundary. Production still verifies the entire early EE association.
    if family == "validation":
        f.assignment["work"].update(task="TASK-001")
    entry = handler_entry_originals(
        f,
        "entry-existing-validation" if family == "validation" else "entry-goal",
        plan=plan,
        handle=handle,
        first_session="earlier-handler-goal" if family == "validation" else "workflow",
        successor_session="workflow",
        member_commit=member_commit,
    )
    f.bundle_id = entry.retained["bundle_id"]
    f.native_procedure = entry.native
    f.qualification.setdefault("current_action_checkpoint", {}).update(entry.facts)
    for key, outcome in entry.outcomes.items():
        schema = "podway.outcome-lookup-result/v1"
        f.native_reads[
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            "workspace",
        ] = (
            schema,
            {"schema": schema, **outcome},
        )
    return entry.current


@pytest.mark.parametrize(
    "foreign",
    [
        False,
        True,
        "foreign-work",
        "foreign-start",
        "foreign-begin",
        "uncertain-begin",
        "successor",
        "foreign-successor",
        "entry-goal",
        "entry-goal-pinned-plan",
        "entry-validation",
        "entry-validation-pinned-plan",
        "entry-validation-support-independent",
        "entry-validation-support-author-alias",
        "entry-validation-support-missing-origin",
        "entry-validation-foreign-author",
        "entry-validation-missing-author",
        "entry-validation-lost-origin",
        "entry-mixed",
        "entry-foreign-predecessor",
        "entry-uncertain",
        "entry-missing",
        "entry-missing-both",
        "entry-task-evaluator",
        "entry-start-uncertain",
        "entry-start-missing-disposition",
        "entry-start-foreign-position",
        "entry-start-no-authority",
        "entry-start-reused-key",
        "entry-wrong-root",
    ],
)
def test_handler_early_ee_continuity(current_action, monkeypatch, foreign):
    from types import SimpleNamespace

    import adaptive_admission
    import yaml
    from adaptive_preparation import requirements, source_authority
    from test_adaptive_roles_unit import slot_claim

    f = current_action
    assignment = f.assignment
    support_case = None
    if isinstance(foreign, str) and foreign.startswith("entry-validation-support-"):
        support_case = foreign.removeprefix("entry-validation-support-")
        foreign = "entry-validation"
    plan = "approved-early-plan"
    if foreign in {"entry-goal-pinned-plan", "entry-validation-pinned-plan"}:
        foreign = foreign.removesuffix("-pinned-plan")
        raw = b"# Exact P06 approved Epic plan\n"
        (f.repository / "approved-plan.md").write_bytes(raw)
        plan = {"path": "approved-plan.md", "sha256": sha256(raw), "bytes": len(raw)}
    prepared_entry = handler_entry_originals(f, foreign, plan=plan)
    packaged, validation_entry = prepared_entry.packaged, prepared_entry.validation
    active_source, active_binding = prepared_entry.source, prepared_entry.binding
    active_native, active_retained = prepared_entry.native, prepared_entry.retained
    roots, preview, native_identity = (
        prepared_entry.roots,
        prepared_entry.preview,
        prepared_entry.identity,
    )
    current, current_status = prepared_entry.current, prepared_entry.current_status
    facts, outcomes, work = (
        prepared_entry.facts,
        prepared_entry.outcomes,
        prepared_entry.work,
    )
    if packaged:
        effects = sorted(
            {
                effect
                for mapped in active_binding["nodes"].values()
                for effect in mapped["effects"]
                if effect != "covered-work"
            }
        )
        assignment["target"]["procedure_plan"].update(
            family=active_binding["family"],
            effects=effects,
            review=assignment["authority"]["review"],
            discovery_roots=roots,
        )
        assignment["authority"]["effects"] = effects
        assignment["target"]["candidate"] = "exact-entry-candidate"
        if validation_entry:
            assignment["target"].pop("member_scope", None)
            assignment["target"]["procedure_plan"].pop("member_scope", None)
        f.binding.clear()
        f.binding.update(active_binding)
        f.document.clear()
        f.document.update(yaml.safe_load(active_source))
        f.qualification["current_action_checkpoint"] = facts
        retained_root = Path(active_retained["path"])
        criteria = requirements(f.repository, assignment)
        obligation = "validation-integration" if validation_entry else "task-epic-plan"
        assignment["target"]["prepared_definition"] = {
            "kind": "reuse",
            "bundle_id": active_retained["bundle_id"],
            "procedure": active_binding["procedure"],
            "source_path": str(retained_root / "procedure.yaml"),
            "binding_path": str(retained_root / "binding.json"),
            "coverage_plan": {
                "criteria": criteria,
                "source_authority": source_authority(f.repository, assignment),
                "coverage": [
                    {
                        "criterion": name,
                        "part": part["id"],
                        "obligation": obligation,
                        "reason": part["text"],
                    }
                    for name, criterion in criteria.items()
                    for part in criterion["parts"]
                ],
            },
        }

        def resume(
            repository, selected_roots, procedure, *, client, qualification, **kwargs
        ):
            client.identity, client.preview = native_identity, preview
            return adaptive_admission.resume_selected(
                repository,
                selected_roots,
                procedure,
                client=client,
                qualification=qualification,
                **kwargs,
            )

        monkeypatch.setattr(execution, "resume_selected", resume)
        for lookup_key, payload in outcomes.items():
            f.native_reads[
                "outcome",
                "lookup",
                "--idempotency-key",
                lookup_key,
                "--if-workspace-uuid",
                "workspace",
            ] = (
                "podway.outcome-lookup-result/v1",
                {**payload, "schema": "podway.outcome-lookup-result/v1"},
            )
        selected_session = current_status["session"]["id"]
        if validation_entry:
            disposition = prepared_entry.disposition
            members = prepared_entry.members
            terminal = prepared_entry.terminal
            disposition_body = json.loads(
                (f.repository / disposition["path"]).read_bytes()
            )
            handoff = disposition_body["result"]["disposition"]
            handoff.update(summary="Validated member handed off", session_revision=12)
            # Bind the released receipt and its original key, without changing
            # the already pinned roster used for the running tests.
            member = members[0]
            if foreign != "entry-start-foreign-position":
                start_disposition = a6_original(
                    f.repository, "start-disposition.json", disposition_body
                )
                member["disposition"] = start_disposition
                assignment["authority"]["user_directions"][-1][
                    "predecessor_disposition"
                ] = start_disposition
                facts["handler_early_ee"]["successors"][0]["disposition"] = (
                    start_disposition
                )
            facts["handler_member_roster"] = a6_original(
                f.repository,
                "member-roster.json",
                {
                    "work": execution.work_identity(assignment),
                    "plan": plan,
                    "members": members,
                },
            )
            fences = {"session_id": "workflow", "session_revision": 12}
            assignment["authority"]["user_directions"][-1]["member_roster"] = facts[
                "handler_member_roster"
            ]
            identity = {
                "protocol_major": 1,
                "command": "session.terminal_disposition",
                "workspace_id": "workspace",
                "preconditions": fences,
                "payload": {
                    "disposition": {
                        name: handoff[name] for name in ("kind", "summary", "reference")
                    },
                    "actor": None,
                },
            }
            request_digest = sha256(execution.canonical_json(identity))
            facts["handler_validation_start"] = {
                "state": "uncertain"
                if foreign == "entry-start-uncertain"
                else "not-submitted",
                "idempotency_key": "new-validation",
                "approval": a6_original(
                    f.repository,
                    "approved-validation-start.json",
                    assignment["authority"]["user_directions"][-1],
                ),
                "disposition_request": a6_original(
                    f.repository,
                    "original-disposition-request.json",
                    {
                        "idempotency_key": "original-disposition",
                        "canonical_identity": identity,
                        "request_digest": request_digest,
                    },
                ),
            }
            if foreign in {
                "entry-validation",
                "entry-validation-foreign-author",
                "entry-validation-missing-author",
                "entry-validation-lost-origin",
            }:
                entry = facts["handler_early_ee"]
                execution_basis = facts["handler_validation_start"]
                entry["successors"][0]["disposition_request"] = execution_basis[
                    "disposition_request"
                ]
                execution_basis.update(
                    approval=entry["approval"],
                    handler_subject=entry["successors"][0]["subject"],
                    base=assignment["target"]["base"],
                )
                assignment["authority"]["user_directions"].pop()
                if foreign != "entry-validation-missing-author":
                    member["original_authors"] = f.member_authors
                facts["handler_member_roster"] = a6_original(
                    f.repository,
                    "final-approved-members.json",
                    {
                        "work": execution.work_identity(assignment),
                        "plan": plan,
                        "members": members,
                    },
                )
            if foreign == "entry-start-no-authority":
                assignment["authority"]["user_directions"].pop()
            for key in ("original-disposition", "new-validation"):
                found = (
                    key == "original-disposition"
                    and foreign != "entry-start-missing-disposition"
                )
                data = {
                    "schema": "podway.outcome-lookup-result/v1",
                    "idempotency_key": key,
                    "found": found,
                }
                if found:
                    data["outcome"] = {
                        "scope": "session",
                        "request_digest": request_digest,
                        "response": disposition_body,
                    }
                if key == "new-validation" and foreign == "entry-start-reused-key":
                    data.update(found=True, outcome={"scope": "session"})
                f.native_reads[
                    "outcome",
                    "lookup",
                    "--idempotency-key",
                    key,
                    "--if-workspace-uuid",
                    "workspace",
                ] = (
                    data["schema"],
                    data,
                )
            status = json.loads((f.repository / terminal["path"]).read_bytes())[
                "result"
            ]["status"]
            status["session"]["id"] = "workflow"
            start_template = {
                "argv": [
                    "podway",
                    "start",
                    "--procedure",
                    "<procedure-file>",
                    "--expect-procedure-digest",
                    "<procedure-digest>",
                    "--task",
                    "<task>",
                    "--if-workspace-uuid",
                    "workspace",
                    "--if-session-id",
                    "workflow",
                    "--if-session-revision",
                    "12",
                    "--idempotency-key",
                    "<idempotency-key>",
                ],
                "command": "session.start",
                "authority": "optimistic_concurrency_only",
                "preconditions": {**fences, "workspace_uuid": "workspace"},
                "idempotency_key_required": True,
                "requires_explicit_authorization": True,
            }
            start_observation = {
                "status": status,
                "guidance": None,
                "mutation_templates": [start_template],
                "mutation_templates_truncated": False,
            }

            def startup_read(args, command, schemas):
                assert command == "outcome.lookup"
                f.calls.append(tuple(args))
                schema, result = f.native_reads[tuple(args)]
                assert schema in schemas
                return copy.deepcopy(result)

            def startup():
                return execution.execution_context(
                    f.repository,
                    roots=roots,
                    entrypoint="epic-handler",
                    qualification=f.qualification,
                    client=SimpleNamespace(
                        repository=f.repository,
                        health=lambda: copy.deepcopy(start_observation),
                        read=startup_read,
                        preview=preview,
                        identity=native_identity,
                    ),
                )

            failures = {
                "entry-mixed": "substantive member is unfinished",
                "entry-foreign-predecessor": "predecessor differs",
                "entry-start-uncertain": "Recover the original Validation start",
                "entry-start-missing-disposition": "verified original disposition receipt",
                "entry-start-foreign-position": "last substantive member",
                "entry-start-no-authority": "authority differs",
                "entry-start-reused-key": "requires original outcome recovery",
            }
            if foreign in failures:
                with pytest.raises(BundleError, match=failures[foreign]):
                    startup()
                assert not any(call[0] == "start" for call in f.calls)
                return
            offer = startup()
            assert (
                offer["status"] == "validation-start-ready"
                and offer["dispatch"] is None
            )
            assert offer["predecessor"]["task"] == work["task"]
            [template] = offer["mutation_templates"]
            assert template["preconditions"] == start_template["preconditions"]
            assert template["argv"][3] == prepared_entry.next_subject["source"]["path"]
            assert template["argv"][5] == active_native["digest"]
            assert template["argv"][-1] == "new-validation"
            if isinstance(plan, dict):
                plan_path = f.repository / plan["path"]
                approved_bytes = plan_path.read_bytes()
                try:
                    plan_path.write_bytes(b"Different bytes at the approved plan path")
                    with pytest.raises(BundleError, match="Approved plan bytes differ"):
                        startup()
                finally:
                    plan_path.write_bytes(approved_bytes)
            facts.pop("handler_validation_start")

        prepared_status = {
            "session": {"id": selected_session, "revision": 0, "lifecycle": "prepared"},
            "procedure": active_native,
            "goal_revision": None,
            "current": None,
        }
        f.observation = {
            "status": prepared_status,
            "guidance": None,
            "active_items": [],
            "mutation_templates": [start_template] if validation_entry else [],
        }
        f.native_reads["status", "--verbose"] = (
            "podway.status-result/v5",
            {
                **prepared_status,
                "schema": "podway.status-result/v5",
                "current_trace_history": verification_window(),
            },
        )
        if foreign == "entry-wrong-root":
            assignment["authority"]["preparation"]["roots"] = ["other-approved-root"]
            with pytest.raises(BundleError, match="omits a disclosed definition root"):
                f.consume()
            assert f.calls == [("observe",)]
            return
        prepared = f.consume()
        assert (
            prepared["status"] == "prepared-resolved" and prepared["dispatch"] is None
        )
        assert prepared["bundle_id"] == active_retained["bundle_id"]
        if validation_entry:
            assert prepared["mutation_templates"] == []

        if validation_entry:
            validation_observe(f, "epic-context")
            f.observation["status"]["session"]["id"] = selected_session
            f.native_reads["status", "--verbose"][1]["session"]["id"] = selected_session
            if foreign == "entry-mixed":
                with pytest.raises(BundleError, match="substantive member"):
                    f.consume()
                return
            coupled = f.consume()
            assert coupled["handler_validation"]["status"] == "verified-member-roster"
            assert coupled["dispatch"] is None
            node = "epic-integration-assessment"
            validation_observe(
                f,
                node,
                verification_trace(6, "epic-check-plan", "epic-check-plan-attempt"),
            )
            f.observation["status"]["session"]["id"] = selected_session
            f.native_reads["status", "--verbose"][1]["session"]["id"] = selected_session
            plan_body, _ = a6_check_records(
                f, "exact-entry-candidate", "named-original-check"
            )
            a5_validation_completed(
                f, "epic-check-plan", plan_body, session_id=selected_session
            )
            f.observation["guidance"]["readback"].clear()
            select_validation_original(
                f, "epic-delivery", {"candidate": "exact-entry-candidate"}
            )
            select_validation_original(
                f, "epic-context", {"member_roster": facts["handler_member_roster"]}
            )
            for original in facts["originals"][-2:]:
                original["source"]["session_id"] = selected_session
        else:
            node = (
                "task-plan-assessment"
                if foreign == "entry-task-evaluator"
                else "task-epic-plan-assessment"
            )
            f.observation = f.observe(node)
            select_validation_original(f, "task-plan", {"plan": plan})
        if not validation_entry and foreign != "entry-task-evaluator":
            select_validation_original(
                f, "task-plan-assessment", {"verdict": "pass", "target": plan}
            )
            report = ordinary_original(
                {
                    "placement": "task-plan-assessment",
                    "scope": "task-plan",
                    "producer": "independent-te",
                    "session_id": "workflow",
                    "attempt_id": "task-plan-assessment-attempt",
                    "work": work,
                    "target": "exact-entry-candidate",
                },
                evaluator=True,
            )
            report["work"]["display_role"] = "Task Evaluator"
            select_validation_original(
                f,
                "task-plan-assessment",
                report,
                "evaluator-assessment",
                scope="task-plan",
                producer="independent-te",
            )
        f.observation["status"]["procedure"] = active_native
        if validation_entry:
            f.native_reads["status", "--verbose"][1]["procedure"] = active_native
        if foreign in {
            "entry-validation",
            "entry-validation-foreign-author",
            "entry-validation-missing-author",
            "entry-validation-lost-origin",
        }:
            authors = f.member_authors
            assignment["target"]["authors"] = list(authors)
            if foreign == "entry-validation-foreign-author":
                handle, original = next(iter(authors.items()))
                body = json.loads((f.repository / original["path"]).read_bytes())
                body["work"]["task"] = "TASK-FOREIGN"
                authors = {
                    handle: a6_original(
                        f.repository, "foreign-member-author.json", body
                    )
                }
            elif foreign == "entry-validation-missing-author":
                local = "epic-local-author"
                assignment["target"]["authors"] = [local]
                authors = {
                    local: a6_original(
                        f.repository,
                        "epic-local-author.json",
                        {
                            "schema": "aquarium.executor-handoff/v3",
                            "work": execution.work_identity(assignment),
                            "native": {
                                "route": "native",
                                "public_handle": local,
                                "runtime_session": "local-runtime",
                            },
                        },
                    )
                }
            assignment["target"]["role_evidence"] = {
                node: {"original_authors": authors}
            }
        else:
            a5_authors(f, node)
        roles = f.assignment["target"]["role_evidence"][node]
        roles.update(early_ee_observation=current, peer_views_withheld=True)
        if foreign == "entry-task-evaluator":
            [slot] = f.binding["nodes"][node]["role_slots"]
            roles["instances"] = {
                slot["selector"]: [slot_claim(f.assignment, slot, "independent-te")]
            }
        if foreign == "entry-missing":
            facts.pop("handler_early_ee")
            assignment["authority"]["user_directions"][0].pop("early_ee_operation")
            assignment["authority"]["user_directions"][0].pop("early_ee_report")
        if foreign == "entry-missing-both":
            facts.pop("handler_early_ee")
            assignment["authority"].pop("user_directions")

            def refuse_role_preparation(*args, **kwargs):
                pytest.fail("Unapproved evaluator reached the role-preparation gate")

            monkeypatch.setattr(
                execution, "apply_current_role_slots", refuse_role_preparation
            )
        if support_case is not None:
            [slot] = f.binding["nodes"][node]["role_slots"]
            consumer = execution.current_consumer(
                assignment, f.observation, slot["scope"]
            )
            source = {
                **consumer,
                "scope": "facts",
                "producer": "support-to",
                "item_id": "executor-handoff",
                "value_digest": sha256(b"same Action fact report"),
                "work": execution.work_identity(assignment),
                "target": execution.approved_work_target(assignment, slot["scope"]),
            }
            assert source["work"]["task"] is None
            author = execution.handler_pinned_body(
                f.repository, next(iter(f.member_authors.values()))
            )
            assert author["work"]["task"] == work["task"]
            report = ordinary_original(source)
            report["work"]["display_role"] = "Task Operator"
            report["assignment"]["work"] = copy.deepcopy(report["work"])
            report["native"].update(
                route="native",
                runtime_session=author["native"]["runtime_session"]
                if support_case == "author-alias"
                else "independent-support-runtime",
            )
            report["results"] = [
                {
                    "fact": "Observed the exact assembled file",
                    "evidence": ["factual-original"],
                }
            ]
            report["settlement"].update(
                execution_settled=True, descendants_settled=True
            )
            facts["originals"].append(
                {
                    "source": source,
                    "support_for": consumer,
                    "assignment": copy.deepcopy(report["assignment"]),
                    "artifact": a6_original(
                        f.repository, "packaged-factual-support.json", report
                    ),
                }
            )
            if support_case == "missing-origin":
                lookup = (
                    "outcome",
                    "lookup",
                    "--idempotency-key",
                    "archive-author-task-delivery",
                    "--if-workspace-uuid",
                    "workspace",
                )
                f.native_reads[lookup][1].update(found=False, outcome=None)
            if support_case != "independent":
                reason = (
                    "Evaluator support original is from an author"
                    if support_case == "author-alias"
                    else "original native completion was not verified"
                )
                with pytest.raises(BundleError, match=reason) as error:
                    f.consume()
                assert any(
                    entry.name == "current_factual_originals"
                    for entry in error.traceback
                )
                return
        if foreign == "entry-validation-lost-origin":
            read_key = (
                "outcome",
                "lookup",
                "--idempotency-key",
                "archive-author-task-delivery",
                "--if-workspace-uuid",
                "workspace",
            )
            f.native_reads[read_key][1].update(found=False, outcome=None)
            with pytest.raises(
                BundleError, match="original native completion was not verified"
            ):
                f.consume()
            return
        if foreign in {
            "entry-uncertain",
            "entry-foreign-predecessor",
            "entry-missing",
            "entry-missing-both",
        }:
            with pytest.raises(
                BundleError,
                match="entry operation is unresolved|disposed Handler lineage|needs its original independent EE association|needs its original approved Epic plan",
            ):
                f.consume()
        else:
            if foreign in {
                "entry-validation-foreign-author",
                "entry-validation-missing-author",
            }:
                with pytest.raises(BundleError, match="(?i)original author"):
                    f.consume()
                return
            ready = f.consume()
            role = (
                "Task Evaluator"
                if foreign == "entry-task-evaluator"
                else "Epic Evaluator"
            )
            assert ready["dispatch"]["work"]["display_role"] == role
            assert ready["dispatch"]["authority"]["effects"] == []
            assert not ready.get("role_initializations")
            if support_case == "independent":
                [original] = ready["dispatch"]["target"]["current_evidence"][
                    "factual_originals"
                ]
                assert original["source"] == source
                assert json.loads(original["body"]) == report
        assert not any(
            call[0] in {"start", "begin", "record", "complete"} for call in f.calls
        )
        return
    client = SimpleNamespace(read=lambda args, *_: outcomes[args[3]])
    if foreign and foreign != "successor":
        with pytest.raises(
            BundleError,
            match="early EE native actor|differs from retained entry receipts|entry operation is unresolved",
        ):
            execution.handler_early_ee(
                f.repository,
                assignment,
                facts,
                current_status,
                client,
                {"early_ee_observation": current},
            )
        return
    association = execution.handler_early_ee(
        f.repository,
        assignment,
        facts,
        current_status,
        client,
        {"early_ee_observation": current},
    )
    assert association["expected"]["workflow_session"] == "workflow"
    assert association["original_operation"] == prepared_entry.operation
    assert association["eligible_successor"] is prepared_entry.successor_case
    assert prepared_entry.expected["workflow_session"] is None


@pytest.mark.parametrize("entrypoint", ["epic-handler", "epic-squad"])
def test_task211_owner_bound_packaged_final_reuse(entrypoint):
    binding = execution.installed_package(
        f"adaptive/reusable/{entrypoint}-validation.yaml"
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
    pin = {
        "path": "report.json",
        "sha256": "sha256:" + "0" * 64,
        "bytes": 10,
        "media_type": "application/json",
    }
    values = execution.validation_reuse_item_values({}, pin, binding=binding)
    checks = [value for value in values.values() if value["type"] == "check_result"]
    assert checks
    assert all(
        value["executor"]
        == {"name": entrypoint.replace("epic-", "aquarium-"), "version": "1"}
        for value in checks
    )
    if entrypoint == "epic-handler":
        assert execution.canonical_json(values) == execution.canonical_json(
            execution.validation_reuse_item_values({}, pin)
        )


def test_task211_pending_channel_holds_before_native_reads(tmp_path, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Unsettled Channel must hold before any native or retained read")

    checkpoint = {
        "procedure": {"session": "disposed-predecessor"},
        "native": {
            "squad_channel": {"invocation": {"id": "original"}},
            "squad_channel_pending": {"operation": "ack"},
        },
        "pending_operations": [{"canonical_identity": {"command": "session.start"}}],
    }
    assignment = {
        "work": {"workflow_owner": "aquarium:epic-squad"},
        "target": {
            "procedure_plan": {"entrypoint": "epic-squad", "family": "validation"}
        },
        "authority": {"review": {"route": "not-required"}},
    }
    monkeypatch.setattr(execution, "invocation_assignment", lambda _: assignment)
    monkeypatch.setattr(execution, "recover_squad_start", unexpected)
    monkeypatch.setattr(execution, "resume_selected", unexpected)

    class Client:
        health = unexpected

    result = execution.execution_context(
        tmp_path,
        roots=[],
        entrypoint="epic-squad",
        client=Client(),
        qualification={"current_action_checkpoint": checkpoint},
        session="disposed-predecessor",
    )
    assert result == {"status": "hold-start", "checkpoint": checkpoint}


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


@pytest.mark.parametrize(
    "successor, wrapped", [(False, False), (True, False), (True, True)]
)
@pytest.mark.parametrize("fault", [None, "receipt", "fresh-readback"])
def test_task211_start_receipt_and_fresh_prepared_observation(
    successor, wrapped, fault
):
    from unittest.mock import Mock

    family = "validation" if successor else "goal"
    binding = execution.installed_package(
        f"adaptive/reusable/epic-squad-{family}.yaml"
    )["binding"]
    native = {key: binding["procedure"][key] for key in ("id", "version", "digest")}
    previous = {
        "workspace_uuid": "workspace",
        "session_id": "prior",
        "session_revision": 27,
    }
    identity = {
        "command": "session.start",
        "protocol_major": 1,
        "workspace_id": "workspace",
        "preconditions": {
            "expected_procedure_digest": native["digest"],
            "procedure_digest": native["digest"],
        },
    }
    prior = None
    archived = None
    if successor:
        identity["preconditions"].update(session_id="prior", session_revision=27)
        prior = {"session": "prior", "id": "aquarium-epic-squad-goal"}
        archived = {
            "session_id": "prior",
            "session_revision": 27,
            "action": "archive",
            "lifecycle": "completed",
        }
    if wrapped:
        identity["return_observation"] = True
    request = {
        "idempotency_key": "original",
        "canonical_identity": identity,
        "request_digest": sha256(execution.canonical_json(identity)),
    }
    receipt = {
        "schema": "podway.output/v4",
        "command": "session.start",
        "workspace": {"uuid": "workspace"},
        "result": {
            "schema": "podway.session-start-result/v4",
            "session_id": "new",
            "revision": 0,
            "session_state": "prepared",
            "goal_defined": False,
            "procedure_digest": "foreign" if fault == "receipt" else native["digest"],
            "existing_session": archived,
        },
    }
    if wrapped:
        receipt["result"] = {
            "schema": "podway.mutation-observation-result/v1",
            "workspace_sequence": 37,
            "mutation_result": receipt["result"],
            "observation": {
                "schema": "podway.observation-result/v6",
                "status": {
                    "session": {"id": "new", "lifecycle": "prepared", "revision": 0},
                    "procedure": native,
                    "goal_revision": None,
                    "current": None,
                },
            },
        }
    checkpoint = {
        "procedure": prior,
        "native": {
            "squad_channel": {"channel": {"id": "original-channel"}},
            "squad_channel_pending": None,
        },
        "pending_operations": [request, {"reference": "unrelated"}],
    }
    original = copy.deepcopy(checkpoint)
    client = Mock()
    client.read.side_effect = [
        {
            "found": True,
            "idempotency_key": "original",
            "outcome": {
                "request_digest": request["request_digest"],
                "response": receipt,
            },
        },
        {
            "schema": "podway.output/v4",
            "command": "session.observe",
            "workspace": {"uuid": "workspace"},
            "result": {
                "schema": "podway.observation-result/v6",
                "status": {
                    "session": {
                        "id": "unmatched" if fault == "fresh-readback" else "new",
                        "revision": 0,
                        "lifecycle": "prepared",
                    },
                    "procedure": native,
                    "goal_revision": None,
                    "current": None,
                },
            },
        },
    ]
    result = execution.recover_squad_start(
        client,
        binding,
        checkpoint,
        request,
        predecessor=previous if successor else None,
    )
    assert checkpoint == original
    assert result["checkpoint"]["native"] == original["native"]
    assert client.read.call_count == (1 if fault == "receipt" else 2)
    if fault:
        assert result == {"status": "hold-start", "checkpoint": original}
    else:
        assert result["status"] == "begin-due"
        assert result["checkpoint"]["procedure"] == {"session": "new", **native}
        assert result["checkpoint"]["pending_operations"] == [
            {"reference": "unrelated"}
        ]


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


def test_task211_validation_review_readback_gap_retains_unguarded_blocked(monkeypatch):
    def unavailable(*args, **kwargs):
        raise BundleError("source-drift", "Original review evidence is unavailable")

    status = {
        "session": {"id": "validation-session", "lifecycle": "running", "revision": 8},
        "current": {
            "node": {"graph_node_id": "epic-review-route", "node_type": "decision"},
            "attempt": {"attempt_id": "decision-attempt"},
        },
    }
    monkeypatch.setattr(execution, "handler_control_inputs", unavailable)
    binding = execution.installed_package(
        "adaptive/reusable/epic-squad-validation.yaml"
    )["binding"]
    status["procedure"] = binding["procedure"]
    observation = {
        "status": status,
        "guidance": {
            **status["current"],
            "revision": status["session"]["revision"],
            "procedure_digest": status["procedure"]["digest"],
        },
    }
    result = execution.validation_control(
        Path("/fixture"),
        {},
        binding,
        {},
        observation,
        ({}, []),
        [],
        None,
    )
    assert result["status"] == "checked-selection"
    assert result["option"] == "blocked"


def packaged_squad_action(f, family):
    import yaml
    from adaptive_definitions import ASSETS

    package = f"adaptive/reusable/epic-squad-{family}.yaml"
    f.binding.clear()
    f.binding.update(execution.installed_package(package)["binding"])
    f.document.clear()
    f.document.update(yaml.safe_load((ASSETS / package).read_bytes()))
    f.assignment["work"]["workflow_owner"] = "aquarium:epic-squad"
    f.assignment["target"]["procedure_plan"].update(
        entrypoint="epic-squad", family=family
    )
    f.assignment["target"]["squad"] = {"profiles": {}}
    f.assignment["target"]["candidate"] = "current-squad-candidate"
    return f


def test_packaged_squad_validation_dispatches_the_selected_support_slot(
    current_action, monkeypatch
):
    from test_adaptive_roles_unit import slot_claim

    f = packaged_squad_action(current_action, "validation")
    node, source = "epic-check-support", "epic-check-plan"
    validation_observe(
        f,
        node,
        decisions=[
            {
                "graph_node_id": "epic-check-route",
                "trace_sequence": 6,
                "goal_revision": 1,
                "option_id": "support",
                "effect": "advance",
                "target_graph_node_id": node,
                "references": [
                    {
                        "source_graph_node_id": source,
                        "source_attempt_id": f"{source}-attempt",
                        "state": "resolved",
                    }
                ],
            }
        ],
    )
    select_validation_original(f, source, {"route": "support"})
    # The selected check plan and its original transition are exercised separately.
    monkeypatch.setattr(
        execution, "validation_forward_receipt", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        execution, "validation_due_checks", lambda *args: {"focused": {}}
    )
    result = f.consume()
    [initialization] = result["role_initializations"]
    assert initialization["brief"]["display_role"] == "Support Operator"
    [slot] = f.binding["nodes"][node]["role_slots"]
    f.assignment["target"]["role_evidence"] = {
        node: {
            "instances": {
                slot["selector"]: [slot_claim(f.assignment, slot, "actual-so")]
            },
        }
    }
    [dispatch] = f.consume()["dispatches"]
    assert dispatch["work"]["display_role"] == "Support Operator"
    assert dispatch["authority"]["effects"] == []


@pytest.mark.parametrize("scope", [None, [], {}, "unreadable", {"goal_revision": 1}])
def test_squad_validation_context_keeps_blocked_for_invalid_review_evidence(
    current_action, monkeypatch, scope
):
    f = packaged_squad_action(current_action, "validation")
    f.assignment["authority"]["review"]["route"] = "not-required"
    node = "epic-review-route"
    validation_observe(f, node)
    choices = [
        {"command": "session.decide", "argv": ["decide", "--option", option]}
        for option in ("not-required", "blocked")
    ]
    f.observation["mutation_templates"] = choices
    f.observation["guidance"].update(
        allowed_actions=["session.decide"],
        allowed_option_ids=["not-required", "blocked"],
        suggestions=choices,
    )

    if scope == "unreadable":

        def unreadable(*args):
            raise BundleError("source-drift", "Original review evidence is unreadable")

        monkeypatch.setattr(execution, "read_current_values", unreadable)
    else:
        source = "epic-review-basis"
        f.select(source, "review-route", "choice", "not-required")
        select_validation_check(f, source, "review-admission-current")
        monkeypatch.setattr(
            execution,
            "validation_prior_original",
            lambda *args: (
                {"effective_route": "not-required", "review_scope": scope},
                {},
            ),
        )
    resolved = f.consume()
    assert resolved["handler_validation"]["option"] == "blocked"
    reason = resolved["handler_validation"]["reason"]
    if scope == "unreadable":
        assert "unreadable" in reason
    elif isinstance(scope, dict):
        assert "approved Squad policy" in reason
    else:
        assert "review scope" in reason
    assert resolved["guidance"]["allowed_option_ids"] == ["blocked"]
    assert resolved["mutation_templates"] == [choices[1]]
    assert resolved["dispatch"] is None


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
            f.consume()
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
            control = f.consume()["handler_goal"]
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
            assert f.consume()["handler_goal"]["issue-route"] == "accept"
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


@pytest.mark.parametrize(
    "proof", ["missing", "unacknowledged", "local-only", "settled"]
)
def test_t232_action_requires_settled_wrapper_support_channel(
    t232_wrapper_support_action, proof
):
    from adaptive_roles import settle
    from test_adaptive_roles_unit import channel_settlement, observation_for

    state, dispatch, slot, claim, report, received = t232_wrapper_support_action
    invocation = copy.deepcopy(dispatch)
    evidence = {
        "instances": {"support": [claim]},
        "support_reports": {"support": report},
    }
    invocation["target"]["role_evidence"] = {dispatch["checkpoint"]: evidence}
    if proof == "local-only":
        received = {
            key: value
            for key, value in received.items()
            if key not in {"channel_delivery", "channel_intake"}
        }
    if proof != "missing":
        observation = (
            channel_settlement(state, received)
            if proof == "settled"
            else observation_for(received)
        )
        observation["outputs"][0]["bytes"] = 1
        if proof in {"local-only", "settled"}:
            assert settle(received, observation)["status"] == "settled"
        evidence["support_originals"] = {
            "support": {"role_reservation": {**received, "settlement": observation}}
        }
    if proof == "settled":
        result = execution.apply_current_role_slots(invocation, [dispatch], [slot], {})
        handoff = result["support_handoffs"]["support"]
        assert handoff["status"] == "settled" and handoff["report"] == report
    else:
        reason = (
            "settled original support operation"
            if proof == "unacknowledged"
            else "settled Channel reservation"
        )
        with pytest.raises(BundleError, match=reason):
            execution.apply_current_role_slots(invocation, [dispatch], [slot], {})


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
            scoped, herdr_actor("herdr-tui"), report, proof
        )
    foreign = {**proof, "request": {**proof["request"], "reference": "foreign"}}
    with pytest.raises(BundleError, match="settled original support operation"):
        execution.settled_support_reservation(scoped, actor, report, foreign)
