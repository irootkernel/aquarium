"""Synthetic observations for the pure role initialization and reuse helpers."""

import builtins
import os
import socket
import subprocess
import sys
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError
from adaptive_roles import correlate_role_instance, prepare_role_initialization
from adaptive_squad import execution_profile

HERDR = {"cli": "codex", "model": "opaque/model"}
OPERATION = {"reference": "original-operation", "settled": True}


@pytest.fixture
def without_external_calls(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Role helper attempted external I/O")

    @contextmanager
    def guard():
        with monkeypatch.context() as patch:
            patch.setattr(builtins, "open", forbidden)
            patch.setattr(Path, "open", forbidden)
            patch.setattr(os, "open", forbidden)
            patch.setattr(os, "system", forbidden)
            patch.setattr(socket, "socket", forbidden)
            patch.setattr(subprocess, "Popen", forbidden)
            yield

    return guard


def assignment(
    role="Task Operator",
    profiles=None,
    *,
    task="TASK-203",
    scope="deliver-work",
    epic="EPIC-042",
):
    return {
        "schema": "aquarium.assignment/v3",
        "work": {
            "display_role": role,
            "assignment_scope": scope,
            "repository": "/repository",
            "epic": epic,
            "task": task,
            "requirement_sources": [{"id": "role-initialization", "path": "roles.md"}],
        },
        "authority": {
            "allowed": ["assigned work"],
            "effects": [],
            "excluded": ["dispatch"],
        },
        "target": {"squad": {"profiles": {} if profiles is None else profiles}},
        "instructions": "Exact node instructions belong to a later assignment.",
    }


def integration_assignment(profiles=None):
    value = assignment(profiles=profiles, task=None, scope="integration")
    value.update(
        role="executor",
        checkpoint="assess-integration",
        procedure={"node": "assess-integration"},
    )
    value["authority"]["allowed"] = [
        "Independent scoped assessment; explicitly assigned non-mutating checks or supported native assistance only"
    ]
    value["authority"]["excluded"] += ["Product mutation", "Writer transfer", "Commit"]
    value["target"]["procedure_plan"] = {
        "entrypoint": "epic-squad",
        "family": "validation",
    }
    value["target"]["squad"]["work_unit_kind"] = "epic-closeout"
    value["target"]["role_execution"] = execution_profile(
        value, "Task Operator", "integration"
    )
    return value


def brief_for(value, workflow_session="workflow-1"):
    return prepare_role_initialization(
        value,
        workflow_session=workflow_session,
        responsibilities=["Return scoped evidence"],
        independence=["Withhold other assessments"],
        reporting={"channel": "original assignment result"},
        recovery={"instruction": "Recover the original operation"},
    )


def observations(brief):
    profile = brief["profile"]
    route = profile["route"]
    identity = {
        "display_role": brief["display_role"],
        "work_scope": deepcopy(brief["work_scope"]),
        "public_handle": "public-agent-1",
        "runtime_session": "runtime-1",
    }
    if route == "herdr":
        applied = {key: profile[key] for key in ("cli", "model", "effort")}
        identity.update(herdr_session="herdr-1", pane="pane-1", occupant="occupant-1")
    else:
        applied = {"configuration": "current-coordinator"}
    return (
        {
            **deepcopy(identity),
            "workflow_session": brief["workflow_session"],
            "profile": deepcopy(profile),
        },
        {
            **identity,
            "route": route,
            "operation": OPERATION.copy(),
            "initialization_settled": True,
            "ready": True,
            "settings": {
                "requested": deepcopy(profile),
                "applied": {**applied, "permission": "assignment-read-only"},
                "observed": {"cli": "codex", "model": None},
                "unconfirmed": ["private model telemetry"],
                "profile_status": "unconfirmed",
                "required_control_gaps": [],
                "basis": "Public launch controls or supported native inheritance",
            },
        },
    )


@pytest.mark.parametrize(
    ("profiles", "selections", "route", "error", "variant"),
    [
        pytest.param({}, {}, "native", None, None, id="omitted-native-default"),
        pytest.param(
            {"Task Operator": HERDR}, {}, "herdr", None, None, id="explicit-herdr"
        ),
        pytest.param(
            {"Task Operator": {"model": "model"}},
            {},
            None,
            "invalid-input",
            None,
            id="missing-cli",
        ),
        pytest.param(
            {"Task Operator": {"cli": "codex"}},
            {},
            None,
            "invalid-input",
            None,
            id="missing-model",
        ),
        pytest.param(
            {"Task Operators": [HERDR, HERDR]},
            {},
            None,
            "not-established",
            None,
            id="pool-selection-required",
        ),
        pytest.param(
            {"Task Operators": [HERDR, HERDR]},
            {"Task Operator": {"deliver-work": [2]}},
            None,
            "invalid-input",
            None,
            id="pool-index-out-of-range",
        ),
        pytest.param(
            {"Task Operators": [HERDR, {**HERDR, "effort": "medium"}]},
            {"Task Operator": {"deliver-work": [1]}},
            "herdr",
            None,
            None,
            id="selected-pool-effort",
        ),
        pytest.param(
            {},
            {},
            "native",
            None,
            "integration-absent",
            id="epic-validation-to-task-absent",
        ),
        pytest.param(
            {"Task Operator": HERDR},
            {},
            "herdr",
            None,
            "integration-null",
            id="epic-validation-to-task-null",
        ),
        pytest.param(
            {}, {}, None, "invalid-input", "member-absent", id="member-task-absent"
        ),
        pytest.param(
            {},
            {},
            None,
            "invalid-input",
            "integration-member",
            id="integration-label-does-not-waive-member-task",
        ),
        pytest.param(
            {},
            {},
            None,
            "invalid-input",
            "integration-effects",
            id="taskless-integration-must-be-report-only",
        ),
        pytest.param(
            {},
            {},
            None,
            "invalid-input",
            "integration-wrong-checkpoint",
            id="taskless-integration-checkpoint-fence",
        ),
        pytest.param(
            {"Task Operator": HERDR},
            {},
            None,
            "invalid-input",
            "integration-wrong-procedure-node",
            id="taskless-integration-procedure-node-fence",
        ),
    ],
)
def test_initialization_preserves_profile_and_observation_boundaries(
    profiles, selections, route, error, variant, without_external_calls
):
    if variant and variant.startswith("integration"):
        value = integration_assignment(profiles)
    else:
        value = assignment(profiles=profiles)
    if variant in ("integration-absent", "member-absent"):
        del value["work"]["task"]
    if variant == "integration-member":
        value["target"]["squad"]["work_unit_kind"] = "member-task"
    if variant == "integration-effects":
        value["authority"]["effects"] = ["work"]
    if variant == "integration-wrong-checkpoint":
        value["checkpoint"] = "assess-task-result"
    if variant == "integration-wrong-procedure-node":
        value["procedure"]["node"] = "deliver-work"
    value["target"]["squad"]["profile_selections"] = selections
    original = deepcopy(value)
    with without_external_calls():
        if error:
            with pytest.raises(BundleError) as caught:
                brief_for(value)
            assert caught.value.code == error
            assert value == original
            return
        brief = brief_for(value)
    profile = brief["profile"]
    assert profile["route"] == route
    assert brief["requirement_sources"] == value["work"]["requirement_sources"]
    assert brief["effect_limits"] == value["authority"]
    if variant in ("integration-absent", "integration-null"):
        assert brief["work_scope"] == {
            "repository": "/repository",
            "epic": "EPIC-042",
            "assignment_scope": "integration",
        }
        assert brief["display_role"] == "Task Operator"
        assert brief["profile"]["scope"] == "integration"
        assert brief["effect_limits"]["effects"] == []
    assert brief["responsibilities"] == ["Return scoped evidence"]
    assert brief["independence"] == ["Withhold other assessments"]
    assert brief["reporting"] == {"channel": "original assignment result"}
    assert brief["recovery"] == {"instruction": "Recover the original operation"}
    assert brief.keys() == {
        "display_role",
        "work_scope",
        "workflow_session",
        "responsibilities",
        "requirement_sources",
        "profile",
        "effect_limits",
        "independence",
        "reporting",
        "recovery",
    }
    if route == "native":
        assert profile["configuration"] == "current-coordinator"
        assert profile["requested"] is None
        assert "cli" not in profile
    else:
        index = selections.get("Task Operator", {}).get("deliver-work", [0])[0]
        requested = profiles.get("Task Operator") or profiles["Task Operators"][index]
        assert profile["requested"] == requested
        assert profile["model"] == "opaque/model"
        assert profile["effort"] == requested.get("effort", "high")
        scoped = deepcopy(value)
        scoped["target"]["role_execution"] = deepcopy(profile)
        with without_external_calls():
            assert brief_for(scoped) == brief

    expected, observed = observations(brief)
    original_observed = deepcopy(observed)
    with without_external_calls():
        result = correlate_role_instance(
            brief, expected, observed, original_operation=OPERATION["reference"]
        )
    assert result["status"] == "reusable"
    for field in ("requested", "applied", "observed", "unconfirmed"):
        assert result["settings"][field] == original_observed["settings"][field]
    result["settings"]["unconfirmed"].clear()
    brief["requirement_sources"][0]["path"] = "changed"
    assert observed == original_observed
    assert value == original


@pytest.mark.parametrize(
    ("route", "role", "next_work", "observed_changes", "outcome"),
    [
        pytest.param(
            "native",
            "Task Operator",
            {},
            {},
            ("reusable", "same-instance"),
            id="same-native",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {},
            ("reusable", "same-instance"),
            id="same-herdr",
        ),
        pytest.param(
            "herdr",
            "Epic Evaluator",
            {"workflow_session": "workflow-2", "eligible_successor": True},
            {},
            ("reusable", "same-instance"),
            id="ee-eligible-successor",
        ),
        pytest.param(
            "native",
            "Epic Evaluator",
            {"task": "TASK-204"},
            {},
            ("reusable", "same-instance"),
            id="ee-task-transition",
        ),
        pytest.param(
            "herdr",
            "Epic Evaluator",
            {
                "workflow_session": "workflow-2",
                "task": "TASK-204",
                "eligible_successor": True,
            },
            {},
            ("reusable", "same-instance"),
            id="ee-successor-task-transition",
        ),
        pytest.param(
            "herdr",
            "Epic Evaluator",
            {"workflow_session": "workflow-2"},
            {},
            ("mismatch", "workflow-session"),
            id="ee-unconfirmed-successor",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"runtime_session": "runtime-2"},
            ("mismatch", "runtime_session"),
            id="wrong-runtime-session",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"herdr_session": "herdr-2"},
            ("mismatch", "herdr_session"),
            id="wrong-herdr-session",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"pane": "pane-2"},
            ("mismatch", "pane"),
            id="wrong-herdr-pane",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"occupant": "occupant-2"},
            ("mismatch", "occupant"),
            id="same-pane-replacement",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"public_handle": "public-agent-2"},
            ("mismatch", "public_handle"),
            id="wrong-instance",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"public_handle": "unknown"},
            ("unresolved", "public_handle"),
            id="missing-public-handle",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"occupant": None},
            ("unresolved", "occupant"),
            id="missing-occupant",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"display_role": "Task Evaluator"},
            ("mismatch", "display_role"),
            id="wrong-role",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"work_scope": {"task": "TASK-204"}},
            ("mismatch", "work_scope"),
            id="wrong-work-scope",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {"task": "TASK-204"},
            {},
            ("mismatch", "work_scope"),
            id="to-task-transition-refused",
        ),
        pytest.param(
            "herdr",
            "Task Evaluator",
            {"task": "TASK-204"},
            {},
            ("mismatch", "work_scope"),
            id="te-task-transition-refused",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {"scope": "correction"},
            {},
            ("reusable", "same-instance"),
            id="to-same-task-correction",
        ),
        pytest.param(
            "herdr",
            "Task Evaluator",
            {"scope": "affected-result"},
            {},
            ("reusable", "same-instance"),
            id="te-same-task-correction",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {"profile": {**HERDR, "effort": "max"}},
            {},
            ("mismatch", "profile"),
            id="changed-configuration",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"profile_status": "mismatch"},
            ("mismatch", "settings"),
            id="observed-configuration-mismatch",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"required_control_gaps": ["read-only"]},
            ("mismatch", "settings"),
            id="required-control-gap",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"initialization_settled": None},
            ("unresolved", "initialization"),
            id="unresolved-initialization",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"ready": False},
            ("unresolved", "readiness"),
            id="unready-instance",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"operation": None},
            ("recover-original", "operation-unsettled"),
            id="uncertain-submission",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"operation": {**OPERATION, "settled": False}, "idle": True},
            ("recover-original", "operation-unsettled"),
            id="idle-without-settlement",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"operation": {**OPERATION, "reference": "stale-operation"}},
            ("recover-original", "operation-unsettled"),
            id="stale-settlement",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {"prior_integration": True, "next_integration": True},
            {},
            ("reusable", "same-instance"),
            id="same-epic-integration-to",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {"prior_integration": True},
            {},
            ("mismatch", "work_scope"),
            id="epic-integration-cannot-become-member",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {"next_integration": True},
            {},
            ("mismatch", "work_scope"),
            id="member-cannot-become-epic-integration",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {
                "prior_integration": True,
                "next_integration": True,
                "workflow_session": "workflow-2",
                "eligible_successor": True,
            },
            {},
            ("mismatch", "workflow-session"),
            id="epic-integration-to-successor-is-not-same-task",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {
                "workflow_session": "workflow-2",
                "eligible_successor": True,
                "scope": "correction",
            },
            {},
            ("reusable", "same-instance"),
            id="to-eligible-same-task-successor",
        ),
        pytest.param(
            "native",
            "Task Evaluator",
            {
                "workflow_session": "workflow-2",
                "eligible_successor": True,
                "scope": "affected-result",
            },
            {},
            ("reusable", "same-instance"),
            id="te-eligible-same-task-successor",
        ),
        pytest.param(
            "native",
            "Task Evaluator",
            {"workflow_session": "workflow-2"},
            {},
            ("mismatch", "workflow-session"),
            id="te-successor-requires-eligibility",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {"workflow_session": "workflow-2", "eligible_successor": True},
            {"occupant": "occupant-2"},
            ("mismatch", "occupant"),
            id="to-successor-wrong-occupant",
        ),
        pytest.param(
            "native",
            "Task Evaluator",
            {"workflow_session": "workflow-2", "eligible_successor": True},
            {"runtime_session": "runtime-2"},
            ("mismatch", "runtime_session"),
            id="te-successor-wrong-runtime",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {"workflow_session": "workflow-2", "eligible_successor": True},
            {"display_role": "Task Evaluator"},
            ("mismatch", "display_role"),
            id="to-successor-wrong-role",
        ),
        pytest.param(
            "herdr",
            "Task Evaluator",
            {
                "workflow_session": "workflow-2",
                "eligible_successor": True,
                "task": "TASK-204",
            },
            {},
            ("mismatch", "work_scope"),
            id="te-successor-other-task",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {"workflow_session": "workflow-2", "eligible_successor": True},
            {"operation": None},
            ("recover-original", "operation-unsettled"),
            id="to-successor-uncertain-operation",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {
                "settings": {
                    "profile_status": "matched",
                    "applied": {
                        "cli": "codex",
                        "model": "opaque/model",
                        "effort": "low",
                    },
                    "observed": {"effort": "high"},
                }
            },
            ("mismatch", "settings"),
            id="applied-contradiction",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"settings": {"profile_status": "matched", "observed": {"effort": "low"}}},
            ("mismatch", "settings"),
            id="observed-contradiction",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {
                "settings": {
                    "applied": {"cli": "codex", "model": "opaque/model"},
                    "observed": {"effort": "unknown"},
                }
            },
            ("unresolved", "settings"),
            id="unknown-without-effort-control",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"settings": {"observed": {"cli": "codex", "model": None, "effort": None}}},
            ("reusable", "same-instance"),
            id="private-telemetry-unknown-with-applied-controls",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"settings": {"applied": {}, "observed": {}, "profile_status": "matched"}},
            ("unresolved", "settings"),
            id="summary-without-control-evidence",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {
                "settings": {
                    "observed": {"model": "documented/model-id"},
                    "model_resolution": {
                        "requested": "opaque/model",
                        "actual": "documented/model-id",
                        "basis": "Producer checked the CLI's public model mapping",
                    },
                }
            },
            ("reusable", "same-instance"),
            id="producer-verified-model-alias",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"settings": {"observed": {"model": "other/model"}}},
            ("mismatch", "settings"),
            id="model-difference-without-alias-evidence",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {"settings": {"applied": {}, "observed": {}}},
            ("unresolved", "settings"),
            id="unconfirmed-native-inheritance",
        ),
        pytest.param(
            "native",
            "Task Operator",
            {},
            {
                "settings": {
                    "applied": {"configuration": "current-coordinator", "cli": "codex"},
                    "observed": {"cli": "claude"},
                }
            },
            ("mismatch", "settings"),
            id="native-inherited-control-contradiction",
        ),
    ],
)
def test_instance_reuse_requires_actual_identity_or_recovers_original(
    route, role, next_work, observed_changes, outcome, without_external_calls
):
    profiles = {role: HERDR} if route == "herdr" else {}
    next_profile = {role: next_work["profile"]} if "profile" in next_work else profiles
    initial = (
        integration_assignment(profiles)
        if next_work.get("prior_integration")
        else assignment(role, profiles)
    )
    successor = (
        integration_assignment(next_profile)
        if next_work.get("next_integration")
        else assignment(
            role,
            next_profile,
            task=next_work.get("task", "TASK-203"),
            scope=next_work.get("scope", "deliver-work"),
        )
    )
    original = deepcopy((initial, successor))
    with without_external_calls():
        prior = brief_for(initial)
        current = brief_for(successor, next_work.get("workflow_session", "workflow-1"))
    expected, observed = observations(prior)
    for field, value in observed_changes.items():
        if field == "settings":
            observed["settings"].update(value)
        elif field in observed["settings"]:
            observed["settings"][field] = value
        else:
            observed[field] = value
    original_operation = {"id": OPERATION["reference"]}
    if (
        observed.get("operation")
        and observed["operation"]["reference"] == OPERATION["reference"]
    ):
        observed["operation"]["reference"] = deepcopy(original_operation)
    inputs = deepcopy((current, expected, observed, original_operation))
    with without_external_calls():
        result = correlate_role_instance(
            current,
            expected,
            observed,
            original_operation=original_operation,
            eligible_successor=next_work.get("eligible_successor", False),
        )
    assert (result["status"], result["reason"]) == outcome
    assert result["original_operation"] == original_operation
    result["original_operation"]["id"] = "changed"
    assert (current, expected, observed, original_operation) == inputs
    assert (initial, successor) == original


def slot_claim(invocation, slot, handle, instance=0):
    """Build distinct observations in the accepted TASK-203 evidence shape."""
    from adaptive_roles import role_slot_profile

    role, scope = slot["role"], slot["scope"]
    value = deepcopy(invocation)
    value["work"].update(display_role=role, assignment_scope=scope)
    value["target"]["role_duty"] = slot["duty"]
    value["target"]["role_execution"] = role_slot_profile(value, role, scope, instance)
    expected, observation = observations(brief_for(value, "workflow"))
    identity = {"public_handle": handle, "runtime_session": "runtime-" + handle}
    if observation["route"] == "herdr":
        identity.update(pane="pane-" + handle, occupant="occupant-" + handle)
    expected.update(identity)
    observation.update(identity)
    return {
        "expected": expected,
        "observation": observation,
        "original_operation": OPERATION["reference"],
    }


def author_references(repository, value, **identities):
    from test_adaptive_squad_unit import write_artifact

    return {
        handle: write_artifact(
            repository,
            f"original-author-{handle}",
            {
                "schema": "aquarium.executor-handoff/v3",
                "work": value["work"],
                "native": {
                    "public_handle": handle,
                    "runtime_session": "runtime-" + handle,
                    "route": "native",
                    **identities.get(handle, {}),
                },
            },
        )
        for handle in value["target"]["squad"]["authors"]
    }


@pytest.mark.parametrize(
    "case",
    [
        "default-duties",
        "approved-analysis-merge",
        "unapproved-analysis-merge",
        "qualified-specialist",
        "unqualified-specialist",
        "guiding-author",
        "repair-designer",
        "duplicate-runtime",
        "missing-first-view",
        "author-runtime-alias",
        "author-occupant-alias",
        "distinct-herdr-replacement",
        "incomplete-authors",
        "pending-review-operation",
        "malformed-actual-profile",
        "peers-visible",
        "affected-required",
        "missing-affected",
        "missing-reentry-original",
    ],
)
def test_role_slot_duties_preserve_independent_required_seats(
    tmp_path, monkeypatch, case
):
    from test_adaptive_execution_unit import role_slot, slotted_execution
    from test_adaptive_squad_unit import delta_report

    binding, value, observation, consume = slotted_execution(tmp_path, monkeypatch)
    target = value["target"]
    target["squad"].update(risk="elevated", authors=["plan-author", "repair-designer"])
    evidence = target["role_evidence"] = {}
    delivery = role_slot("delivery", "Task Operator", "deliver-work", "delivery")
    investigation = role_slot(
        "analysis", "Task Operator", "investigation", "investigation"
    )
    binding["nodes"]["deliver-work"]["role_slots"] = [delivery]
    binding["nodes"]["prepare-plan"].update(effects=[], role_slots=[investigation])

    if case == "default-duties":
        for node, slot in (("deliver-work", delivery), ("prepare-plan", investigation)):
            evidence[node] = {
                "instances": {slot["selector"]: [slot_claim(value, slot, "delivery")]}
            }
        assert consume()["dispatches"][0]["target"]["role_duty"] == "delivery"
        row = consume("prepare-plan")["dispatches"][0]
        assert row["target"]["role_duty"] == "investigation"
        assert row["authority"]["effects"] == []
    if case.endswith("analysis-merge"):
        claim = slot_claim(value, investigation, "delivery")
        evidence["prepare-plan"] = {
            "instances": {"analysis": [claim]},
            "analysis_merge": {
                "small_task": True,
                "source": "coordinator",
                "decision": "approved",
                "reason": "One impacted module and an independent verification panel",
                "reference": "approved plan merge",
                "delivery_handle": "delivery",
                "work_scope": claim["expected"]["work_scope"],
            },
        }
        if case == "unapproved-analysis-merge":
            evidence["prepare-plan"]["analysis_merge"]["decision"] = "proposed"
            with pytest.raises(BundleError, match="approved small-Task"):
                consume("prepare-plan")
            return
        row = consume("prepare-plan")["dispatches"][0]
        assert row["target"]["role_duty"] == "investigation"
        assert row["authority"]["effects"] == []

    affected = case.endswith("affected") or case == "affected-required"
    node = "assess-affected" if affected else "assess-candidate"
    scope = "affected-result" if affected else "task-result"
    te = role_slot("te", "Task Evaluator", scope, "verification")
    reviewer = role_slot("peer", "Task Operator", scope, "verification")
    ee = role_slot("ee", "Epic Evaluator", "epic-contribution", "verification")
    seats = [te, reviewer]
    counts = [1, 2]
    if affected:
        target["squad"]["correction"] = {
            "id": "affected",
            "phase": "task-result",
            "depth": "elevated",
            "epic_scope_changed": False,
            "basis": "Material Task repair",
            "original_assessments": [
                delta_report(tmp_path, "Task Evaluator", "te-0", "task-result"),
            ],
        }
    else:
        seats.append(ee)
        counts.append(1)
    binding["nodes"][node]["role_slots"] = seats
    if case in {"author-occupant-alias", "distinct-herdr-replacement"}:
        target["squad"]["profiles"] = {"Task Operator": HERDR}
    claims = {
        slot["selector"]: [
            slot_claim(value, slot, f"{slot['selector']}-{index}", index)
            for index in range(count)
        ]
        for slot, count in zip(seats, counts, strict=True)
    }
    authors = author_references(tmp_path, value)
    evidence[node] = {
        "instances": claims,
        "peer_views_withheld": True,
        "original_authors": authors,
    }
    expected_error = None
    if case in {"qualified-specialist", "unqualified-specialist"}:
        claims["peer"][1]["specialist"] = {
            "trigger": "Changed public data format",
            "qualification": "Prior schema work",
            "expected_output": "Compatibility findings",
            "independent": True,
            "permission": "read-only",
            "selection": "reuse",
        }
        if case == "unqualified-specialist":
            claims["peer"][1]["specialist"]["qualification"] = ""
            expected_error = "qualified independent TO"
    elif case in {"guiding-author", "repair-designer"}:
        handle = "plan-author" if case == "guiding-author" else case
        claims["peer"][1] = slot_claim(value, reviewer, handle, 1)
        expected_error = "non-author instance"
    elif case == "duplicate-runtime":
        for part in ("expected", "observation"):
            claims["peer"][1][part]["runtime_session"] = claims["peer"][0][part][
                "runtime_session"
            ]
        expected_error = "distinct actual instances"
    elif case == "missing-first-view":
        claims["peer"].pop()
        output = consume(node)
        assert output["status"] == "initialization-required"
        assert output["dispatch"] is None and output["dispatches"] == []
        [pending] = output["role_initializations"]
        assert pending["selector"] == "peer"
        assert pending["brief"]["profile"]["instance"] == 1
        assert pending["brief"]["effect_limits"]["effects"] == []
        assert "Node work" in pending["brief"]["effect_limits"]["excluded"]
        return
    elif case == "pending-review-operation":
        claims["peer"][1]["observation"]["operation"] = {
            "reference": OPERATION["reference"],
            "settled": False,
        }
        expected_error = "ready correlated instance"
    elif case == "incomplete-authors":
        del authors["repair-designer"]
        expected_error = "complete original author evidence"
    elif case == "author-runtime-alias":
        for key in ("expected", "observation"):
            claims["peer"][1][key]["runtime_session"] = "runtime-plan-author"
        expected_error = "non-author instance"
    elif case in {"author-occupant-alias", "distinct-herdr-replacement"}:
        actual = claims["peer"][1]["observation"]
        old_occupant = (
            actual["occupant"] if case == "author-occupant-alias" else "prior-occupant"
        )
        from test_adaptive_squad_unit import write_artifact

        authors["plan-author"] = write_artifact(
            tmp_path,
            "original-herdr-author",
            {
                "schema": "aquarium.executor-handoff/v3",
                "work": value["work"],
                "native": {
                    "public_handle": "plan-author",
                    "runtime_session": "prior-runtime",
                    "route": "herdr",
                    "herdr_session": actual["herdr_session"],
                    "pane": actual["pane"],
                    "occupant": old_occupant,
                },
            },
        )
        if case == "author-occupant-alias":
            expected_error = "non-author instance"
    elif case == "malformed-actual-profile":
        claims["peer"][1]["expected"]["profile"] = 1
        expected_error = "ready correlated instance"
    elif case == "peers-visible":
        evidence[node]["peer_views_withheld"] = False
        expected_error = "independent first-view conditions"
    elif case == "missing-affected":
        seats.remove(reviewer)
        expected_error = "preserve all original assessment scopes"
    elif case == "missing-reentry-original":
        attempt = observation["status"]["current"]["attempt"]
        attempt["attempt_number"] = 2
        target["squad"]["reentry"] = {
            "attempt_id": attempt["attempt_id"],
            "basis": "Current re-entry",
            "assessments": [["Task Evaluator", scope]],
        }
        expected_error = "Omitted re-entry seats"

    if expected_error:
        with pytest.raises(BundleError, match=expected_error):
            consume(node)
    else:
        output = consume(node)["dispatches"]
        assert [
            (row["work"]["display_role"], row["work"]["assignment_scope"])
            for row in output
        ] == [
            (slot["role"], slot["scope"])
            for slot, count in zip(seats, counts, strict=True)
            for _ in range(count)
        ]
        assert all(row["target"]["role_duty"] == "verification" for row in output)
        assert all(row["authority"]["effects"] == [] for row in output)


@pytest.mark.parametrize(
    "case",
    [
        "return-second",
        "override-for-omitted-seat",
        "override-outside-due",
        "ambiguous-pair",
        "unattributed-original",
        "wrong-omitted-seat",
        "wrong-original-producer",
        "stale-applicability",
        "same-public-handle",
        "runtime-alias",
        "same-herdr-occupant",
        "former-pane-different-occupant",
        "missing-original-identity",
        "requested-only-identity",
        "all-originals-handle-only",
        "simultaneous-returning-pane",
        "distinct-omitted-reviewers",
        "omitted-runtime-alias",
        "omitted-occupant-alias",
    ],
)
def test_affected_slot_reentry_keeps_original_seat_numbers(tmp_path, monkeypatch, case):
    from adaptive_squad import original_reference
    from test_adaptive_execution_unit import role_slot, slotted_execution
    from test_adaptive_squad_unit import write_artifact

    binding, value, observation, consume = slotted_execution(tmp_path, monkeypatch)
    node = "assess-affected"
    target = value["target"]
    squad = target["squad"]
    squad.update(
        authors=["plan-author", "repair-designer"],
        profiles={"Task Operators": [HERDR, {**HERDR, "model": "distinct/peer"}]},
        profile_selections={
            "Task Operator": {"task-result": [0, 1], "affected-result": [0, 1, 0]}
        },
    )
    overlaps = {"same-public-handle", "runtime-alias", "same-herdr-occupant"}
    omitted_overlap = {
        "omitted-runtime-alias": "runtime_session",
        "omitted-occupant-alias": "occupant",
    }
    return_te = case == "distinct-omitted-reviewers" or case in omitted_overlap
    if case in overlaps or case in omitted_overlap:
        squad["profiles"]["Task Operators"][1] = HERDR
    te = role_slot("te", "Task Evaluator", "affected-result", "verification")
    peer = role_slot("peer", "Task Operator", "affected-result", "verification")
    binding["nodes"][node]["role_slots"] = [te, peer]
    originals = []
    observed = {}
    for slot, instance, handle in (
        (te, 0, "te"),
        (peer, 0, "peer-0"),
        (peer, 1, "peer-1"),
    ):
        role = slot["role"]
        original = deepcopy(value)
        original["work"].update(display_role=role, assignment_scope="task-result")
        original["authority"]["effects"] = []
        profile = execution_profile(value, role, "task-result", instance)
        original["target"]["role_execution"] = profile
        prior_slot = {**slot, "scope": "task-result"}
        prior_actor = slot_claim(value, prior_slot, handle, instance)["observation"]
        identity_fields = (
            "public_handle",
            "runtime_session",
            "herdr_session",
            "pane",
            "occupant",
        )
        native = {
            key: prior_actor[key] for key in identity_fields if key in prior_actor
        }
        if slot is peer:
            native["execution"] = {"route": prior_actor["route"]}
        else:
            native["route"] = prior_actor["route"]
        observed[handle] = deepcopy(native)
        if handle == "peer-1" and case in omitted_overlap:
            field = omitted_overlap[case]
            native[field] = observed["peer-0"][field]
        if case == "all-originals-handle-only" or (
            handle == "peer-0" and case == "missing-original-identity"
        ):
            native = {"public_handle": handle}
        elif handle == "peer-0" and case == "requested-only-identity":
            native["execution"]["requested"] = {
                "runtime_session": native.pop("runtime_session")
            }
        ref = {
            **write_artifact(
                tmp_path,
                f"prior-{handle}",
                {
                    "schema": "aquarium.executor-handoff/v3"
                    if slot is peer
                    else "aquarium.evaluator-assessment/v3",
                    "assignment": original,
                    "work": original["work"],
                    "native": native,
                    "target": {"candidate": "candidate1", "role_execution": profile},
                    "checkpoint_result": "pass",
                },
            ),
            "id": handle,
            "role": role,
            "scope": "task-result",
            "producer": handle,
            "target": "candidate1",
            "applicability": "preserved",
            "basis": "Preserved unaffected seat",
        }
        ref["applicability_evidence"] = write_artifact(
            tmp_path,
            f"proof-{handle}",
            {
                "before": "candidate1",
                "after": "candidate2",
                "outcome": "pass",
                "preserved_scope": "task-result",
                "source_assessment": original_reference(ref),
                "checks": ["verified unaffected check"],
                "unknown_impact": False,
            },
        )
        originals.append(ref)
    squad.update(
        candidate="candidate2",
        correction={
            "phase": "task-result",
            "depth": "elevated",
            "id": "bounded-correction",
            "epic_scope_changed": False,
            "basis": "Original affected seats",
            "original_assessments": originals,
        },
    )
    attempt = observation["status"]["current"]["attempt"]
    attempt["attempt_number"] = 2
    remaining = [["Task Operator", "affected-result", 1]]
    preserved = deepcopy(originals[:2])
    if case == "all-originals-handle-only":
        remaining.clear()
        preserved = deepcopy(originals)
    elif case == "simultaneous-returning-pane":
        remaining.insert(0, ["Task Operator", "affected-result", 0])
        preserved.pop()
    elif return_te:
        remaining = [["Task Evaluator", "affected-result", 0]]
        preserved = deepcopy(originals[1:])
    returning = slot_claim(value, peer, "peer-1", 1)
    shared_field = {
        "same-public-handle": "public_handle",
        "runtime-alias": "runtime_session",
        "same-herdr-occupant": "occupant",
        "former-pane-different-occupant": "pane",
    }.get(case)
    if shared_field:
        for record in ("expected", "observation"):
            returning[record][shared_field] = observed["peer-0"][shared_field]
    first_returning = {"unavailable": "original operation stays untouched"}
    if case == "simultaneous-returning-pane":
        first_returning = slot_claim(value, peer, "peer-0", 0)
        for record in ("expected", "observation"):
            returning[record]["pane"] = first_returning[record]["pane"]

    squad["reentry"] = {
        "attempt_id": attempt["attempt_id"],
        "basis": "Return only the selected affected reviewers",
        "assessments": remaining,
        "original_evidence": preserved,
    }
    target["role_evidence"] = {
        node: {
            "instances": (
                {"te": [slot_claim(value, te, "te")]}
                if return_te
                else {"peer": [first_returning, returning]}
            ),
            "original_authors": author_references(tmp_path, value),
            "peer_views_withheld": True,
        }
    }
    error = None
    if case in {"return-second", "override-for-omitted-seat", "override-outside-due"}:
        index = {
            "return-second": 1,
            "override-for-omitted-seat": 0,
            "override-outside-due": 2,
        }[case]
        profile = execution_profile(value, "Task Operator", "affected-result", index)
        target["procedure_plan"]["role_nodes"] = {
            node: [te, {**peer, "profile": profile}]
        }
        if index == 2:
            error = "actual due seat"
    elif case == "ambiguous-pair":
        remaining[0].pop()
        error = "one exact, distinct due seat"
    elif case == "unattributed-original":
        preserved.pop()
        error = "applicable originals for each seat"
    elif case == "wrong-omitted-seat":
        preserved[1] = deepcopy(originals[2])
        error = "attributed applicable original"
    elif case == "wrong-original-producer":
        preserved[1]["producer"] = "another-observed-handle"
        error = "attributed applicable original"
    elif case == "stale-applicability":
        preserved[1]["applicability_evidence"] = write_artifact(
            tmp_path,
            "stale-proof",
            {
                "before": "candidate1",
                "after": "different-candidate",
                "outcome": "pass",
                "preserved_scope": "task-result",
                "source_assessment": original_reference(preserved[1]),
                "checks": ["verified unaffected check"],
                "unknown_impact": False,
            },
        )
        error = "preserved-scope proof"
    if case in overlaps:
        error = "overlaps a retained original assessor"
    elif case in {"missing-original-identity", "requested-only-identity"}:
        error = "lacks its observed original identity"
    elif case == "simultaneous-returning-pane":
        error = "Current seats must have distinct actual instances"
    elif case in omitted_overlap:
        error = "Retained original assessors must have distinct actual instances"
    if error:
        with pytest.raises(BundleError, match=error) as failure:
            consume(node)
        if case in overlaps | omitted_overlap.keys() | {
            "missing-original-identity",
            "requested-only-identity",
        }:
            assert failure.value.code == "not-established"
        return
    result = consume(node)
    if case == "all-originals-handle-only":
        assert result["status"] == "coordinator-owned"
        assert result["dispatches"] == []
        return
    assert result["status"] == "dispatch-ready"
    [row] = result["dispatches"]
    assert row["work"]["assignment_scope"] == "affected-result"
    role, instance = ("Task Evaluator", 0) if return_te else ("Task Operator", 1)
    assert row["work"]["display_role"] == role
    assert row["target"]["role_execution"] == execution_profile(
        value, role, "affected-result", instance
    )
    assert row["authority"]["effects"] == []
