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
