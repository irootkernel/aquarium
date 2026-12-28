"""Synthetic observations for the pure role initialization and reuse helpers."""

import builtins
import json
import os
import socket
import subprocess
import sys
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError
from adaptive_roles import (
    correlate_role_instance,
    intake,
    prepare_role_initialization,
    reserve,
    settle,
    writer_assignment,
)
from adaptive_squad import execution_profile

HERDR = {"cli": "codex", "model": "opaque/model"}
OPERATION = {"reference": "original-operation", "settled": True}


@pytest.fixture(scope="module")
def archived_assets(tmp_path_factory):
    from test_procedure_alignment_contracts import materialize_historical_assets

    return materialize_historical_assets(tmp_path_factory.mktemp("roles-v2"))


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


def herdr_actor(
    adapter,
    *,
    handle="public-agent-1",
    runtime="runtime-1",
    namespace="herdr-1",
    location="pane-1",
    occupant="occupant-1",
):
    fields = (
        {"endpoint": namespace, "terminal": location}
        if adapter == "herdr-core"
        else {"herdr_session": namespace, "pane": location}
    )
    return {
        "route": "herdr",
        **({"adapter": adapter} if adapter else {}),
        "public_handle": handle,
        "runtime_session": runtime,
        "occupant": occupant,
        **fields,
    }


def observations(brief, adapter="herdr-core"):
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
        identity.update(herdr_actor(adapter))
        if adapter is None:
            identity.pop("route")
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
            {"endpoint": "herdr-2"},
            ("mismatch", "endpoint"),
            id="wrong-herdr-endpoint",
        ),
        pytest.param(
            "herdr",
            "Task Operator",
            {},
            {"terminal": "pane-2"},
            ("mismatch", "terminal"),
            id="wrong-herdr-terminal",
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
        identity.update(terminal="pane-" + handle, occupant="occupant-" + handle)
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


def role_evidence_case(repository):
    """Exercise ordinary role evidence with synthetic Actions and no Procedure lookup."""
    from adaptive_execution import squad_role_seats
    from adaptive_roles import (
        actor_keys,
        actual_slot_instance,
        current_role_evidence,
        factual_support_handoff,
        original_author_keys,
        scoped_role_instance,
        slot_assignment,
        validate_duty_evidence,
        validate_independent_seats,
        validate_role_slots,
    )
    from test_adaptive_squad_unit import basis

    _, invocation, _ = basis.__wrapped__(repository)
    invocation["work"]["workflow_owner"] = "aquarium:epic-squad"
    invocation["target"]["procedure_plan"]["generation"] = 3
    active = {"attempt_id": "current", "attempt_number": 1}
    status = {
        "session": {"id": "workflow", "revision": 30, "lifecycle": "running"},
        "goal_revision": 1,
        "current": {"attempt": active, "node": {}},
    }
    declarations = {
        "schema": "aquarium.procedure-binding/v2",
        "nodes": {
            name: {"kind": "action", "role": role, "effects": effects}
            for name, role, effects in (
                ("deliver-work", "executor", ["work"]),
                ("local-correction", "executor", ["work"]),
                ("prepare-plan", "executor", []),
                ("assess-candidate", "evaluator", []),
                ("assess-affected", "evaluator", []),
            )
        },
    }

    def consume(node="deliver-work"):
        status["current"]["node"] = {"graph_node_id": node}
        declaration = declarations["nodes"][node]
        slots = validate_role_slots(declarations, invocation)[node]
        seats, retained = squad_role_seats(invocation, status, node, declaration, slots)
        if not seats:
            return {"status": "coordinator-owned", "dispatches": []}
        evidence = current_role_evidence(invocation, node)
        selected = {(slot["role"], slot["scope"]): slot for slot in slots}
        reports = evidence.get("support_reports", {})
        dispatches, first_view, collaborators, pending = [], [], [], []
        handoffs = {}
        for role, scope, instance in seats:
            slot = selected[role, scope]
            duty, selector = slot["duty"], slot["selector"]
            scoped = deepcopy(invocation)
            scoped.update(
                checkpoint=node,
                role="evaluator" if role.endswith("Evaluator") else "executor",
                procedure={
                    "node": node,
                    "native": deepcopy(status),
                    "phase_skills": [],
                },
            )
            scoped["target"]["active_operation"] = {"type": "action"}
            slot_assignment(
                scoped, slot, execution_profile(invocation, role, scope, instance)
            )
            claim = scoped_role_instance(evidence, slot, instance)
            actor = actual_slot_instance(scoped, claim)
            if actor is None:
                if claim is not None or selector in reports:
                    raise BundleError(
                        "not-established",
                        "Current role needs a ready correlated instance",
                    )
                scoped["authority"]["excluded"].append("Node work")
                pending.append(
                    {"selector": selector, "brief": brief_for(scoped, "workflow")}
                )
                continue
            validate_duty_evidence(scoped, evidence, claim, actor)
            (first_view if duty == "verification" else collaborators).append(actor)
            writer_assignment(invocation, scoped, slot, declaration, evidence, actor)
            if selector in reports:
                handoffs[selector] = factual_support_handoff(
                    scoped, actor, reports[selector]
                )
            dispatches.append(scoped)
        if first_view:
            if evidence.get("peer_views_withheld") is not True:
                raise BundleError(
                    "not-established", "Preserve independent first-view conditions"
                )
            authors = original_author_keys(
                invocation["work"],
                invocation["target"]["squad"]["authors"],
                evidence.get("original_authors"),
            )
        else:
            authors = set()
        validate_independent_seats(authors, first_view, collaborators)
        if any(actor_keys(actor) & retained for actor in first_view):
            raise BundleError(
                "not-established",
                "Returning seat overlaps a retained original assessor",
            )
        if pending:
            return {
                "status": "initialization-required",
                "dispatch": None,
                "dispatches": [],
                "role_initializations": pending,
            }
        return {
            "status": "dispatch-ready",
            "dispatches": dispatches,
            "support_handoffs": handoffs,
        }

    return declarations, invocation, {"status": status}, consume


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
    from test_adaptive_execution_unit import role_slot
    from test_adaptive_squad_unit import delta_report

    binding, value, observation, consume = role_evidence_case(tmp_path)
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
                    "adapter": actual["adapter"],
                    "endpoint": actual["endpoint"],
                    "terminal": actual["terminal"],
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
    from test_adaptive_execution_unit import role_slot
    from test_adaptive_squad_unit import write_artifact

    binding, value, observation, consume = role_evidence_case(tmp_path)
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
            "adapter",
            "endpoint",
            "terminal",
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
        "former-pane-different-occupant": "terminal",
    }.get(case)
    if shared_field:
        for record in ("expected", "observation"):
            returning[record][shared_field] = observed["peer-0"][shared_field]
    first_returning = {"unavailable": "original operation stays untouched"}
    if case == "simultaneous-returning-pane":
        first_returning = slot_claim(value, peer, "peer-0", 0)
        for record in ("expected", "observation"):
            returning[record]["terminal"] = first_returning[record]["terminal"]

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


def reservation_case(route="herdr", *, writer=False, adapter="herdr-core"):
    value = assignment(profiles={"Task Operator": HERDR} if route == "herdr" else {})
    value["work"]["workflow_owner"] = "aquarium:epic-squad"
    status = {
        "session": {"id": "workflow-1", "lifecycle": "running", "revision": 19},
        "goal_revision": 1,
        "procedure": {"id": "goal", "version": "1", "digest": "sha256:definition"},
        "current": {
            "node": {
                "graph_node_id": "deliver-work",
                "node_definition_id": "deliver-definition",
                "node_type": "action",
            },
            "attempt": {"attempt_id": "attempt-1", "attempt_number": 1},
        },
    }
    value.update(
        role="executor",
        checkpoint="deliver-work",
        procedure={"node": "deliver-work", "native": status},
    )
    value["target"].update(
        active_operation={"type": "action"},
        role_execution=execution_profile(value, "Task Operator", "deliver-work"),
        plan="sha256:plan",
    )
    expected, observed = observations(brief_for(value), adapter)
    claim = {
        "expected": expected,
        "observation": observed,
        "original_operation": OPERATION["reference"],
    }
    if writer:
        scope = {"plan": "sha256:plan", "paths": ["delivery.txt"]}
        value["target"].update(role_duty="delivery", writer_scope=scope)
        value["authority"].update(
            effects=["work"],
            writer_grant={
                "active": True,
                "source": "coordinator",
                "decision": "approved",
                "reference": "actual-writer-grant",
                "workflow_session": "workflow-1",
                "revision": 19,
                "node": "deliver-work",
                "attempt": "attempt-1",
                "assignment_scope": "deliver-work",
                "selector": "delivery",
                "work_scope": expected["work_scope"],
                **scope,
                **{
                    field: observed[field]
                    for field in (
                        "public_handle",
                        "runtime_session",
                        "adapter",
                        "herdr_session",
                        "pane",
                        "endpoint",
                        "terminal",
                        "occupant",
                    )
                    if field in observed
                },
            },
        )
    fences = {
        "workspace_uuid": "workspace",
        "session_id": "workflow-1",
        "session_revision": 19,
        "attempt_id": "attempt-1",
        "item_revision": 0,
    }
    return {
        "assignment": value,
        "context": {
            "status": "dispatch-ready",
            "role": "executor",
            "observation_basis": "fresh-observe",
            "procedure": deepcopy(status),
            "guidance": {
                **status["current"],
                "revision": 19,
                "procedure_digest": "sha256:definition",
            },
            "dispatch": None,
            "dispatches": [deepcopy(value)],
            "pending_operations": [],
            "mutation_templates": [
                {"command": "item.set", "preconditions": deepcopy(fences)}
            ],
        },
        "instance": claim,
        "request": {
            "reference": "issued-operation",
            "bytes": '{ "value": "original" }\n',
            "command": "item.set",
            "idempotency_key": "exact-key",
            "fences": fences,
            "response_mode": "plain",
        },
    }


def make_original(reservation, *, status="complete"):
    issued = reservation["assignment"]
    actor = reservation["instance"]
    output = {"path": "/original-result.txt", "creator": actor["public_handle"]}
    receipt = {
        "schema": "aquarium.executor-handoff/v3",
        "assignment": issued,
        "native": actor,
        **{key: issued[key] for key in ("authority", "procedure", "work", "target")},
        "evidence": [output],
        "deliverables": ["Original result"],
        "changed_artifacts": [],
        "results": [{"outcome": "fail", "reason": "Observed original failure"}],
        "gaps": ["Finding stays open"],
        "settlement": {"outputs": [output]},
        "next_owner": "Coordinator",
    }
    return {
        "status": status,
        "mode": "body",
        "media_type": "application/json",
        "body": json.dumps(receipt),
        "instance": actor,
        "request": reservation["request"],
        "receipt": {
            "reference": reservation["request"]["reference"],
            "outcome": "fail",
        },
        "summary": "Caller summary",
    }


def pin(body, path):
    raw = body.encode("utf-8")
    return {
        "path": path,
        "bytes": len(raw),
        "sha256": "sha256:" + sha256(raw).hexdigest(),
    }


@pytest.mark.parametrize("file_state", ["contained", "external", "symlink", "changed"])
def test_prepare_role_dispatch_checks_issued_file(
    tmp_path, monkeypatch, capsys, file_state
):
    from adaptive_roles import INVESTIGATION_REFERENCE_PROTOCOL, main

    repository = tmp_path / "worktree"
    repository.mkdir()
    issued = reservation_case("native")["assignment"]
    issued.update(checkpoint="task-investigate")
    issued["procedure"]["node"] = "task-investigate"
    issued["procedure"]["native"]["current"]["node"].update(
        graph_node_id="task-investigate", node_definition_id="task-investigate"
    )
    issued["work"].update(
        repository=str(repository),
        workflow_owner="aquarium:epic-handler",
        display_role="Task Operator",
        assignment_scope="task-investigation",
    )
    issued["authority"]["effects"] = []
    issued["target"].update(
        role_duty="investigation",
        role_execution={"route": "native"},
        procedure_plan={"entrypoint": "epic-handler", "family": "goal"},
    )
    body = json.dumps(issued)
    path = (tmp_path if file_state == "external" else repository) / "issued.json"
    if file_state == "symlink":
        original = repository / "regular.json"
        original.write_text(body)
        path.symlink_to(original)
    else:
        path.write_text(body + " " if file_state == "changed" else body)
    reference = pin(body, str(path))
    capture = {"reference": reference, "body": body}
    monkeypatch.setattr(sys, "argv", ["adaptive_roles.py", "prepare-role-dispatch"])
    monkeypatch.setattr(
        sys,
        "stdin",
        StringIO(
            json.dumps(
                {
                    "assignment": issued,
                    "operation": "native-investigation",
                    "issued_assignment": capture,
                }
            )
        ),
    )
    exit_code = main()
    result = json.loads(capsys.readouterr().out)
    if file_state == "contained":
        assert exit_code == 0
        marked = {
            **reference,
            "investigation_protocol": INVESTIGATION_REFERENCE_PROTOCOL,
        }
        assert result["issued_assignment"] == {"reference": marked, "body": body}
        request = result["request"]
        assert request["reference"] == "native-investigation"
        assert json.loads(request["bytes"].splitlines()[0]) == {
            "operation": "native-investigation",
            "issued_assignment": marked,
        }
    else:
        assert exit_code == 2
        assert result["status"] == "invalid-input"
        assert "request" not in result


def test_readonly_investigation_citation_and_output_provenance(
    tmp_path, without_external_calls
):
    from adaptive_roles import prepare_role_dispatch, role_slot_profile

    repository = tmp_path / "worktree"
    repository.mkdir()
    case = reservation_case("native")
    issued = case["assignment"]
    issued.update(checkpoint="task-investigate")
    issued["procedure"]["node"] = "task-investigate"
    issued["procedure"]["native"]["current"]["node"].update(
        graph_node_id="task-investigate", node_definition_id="task-investigate"
    )
    issued["work"].update(
        repository=str(repository),
        workflow_owner="aquarium:epic-handler",
        display_role="Task Operator",
        assignment_scope="task-investigation",
    )
    issued["authority"]["effects"] = []
    issued["target"].update(
        role_duty="investigation",
        procedure_plan={"entrypoint": "epic-handler", "family": "goal"},
    )
    issued["target"]["role_execution"] = role_slot_profile(
        issued, "Task Operator", "task-investigation"
    )
    case["context"]["procedure"] = deepcopy(issued["procedure"]["native"])
    case["context"]["guidance"] = {
        **issued["procedure"]["native"]["current"],
        "revision": 19,
        "procedure_digest": "sha256:definition",
    }
    case["context"]["dispatches"] = [deepcopy(issued)]
    expected, observed = observations(brief_for(issued))
    claim = {
        "expected": expected,
        "observation": observed,
        "original_operation": OPERATION["reference"],
    }
    body = json.dumps(issued)
    issued_path = repository / "issued-investigation.json"
    issued_path.write_text(body)
    capture = {"reference": pin(body, str(issued_path)), "body": body}
    prepared = prepare_role_dispatch(issued, "native-investigation", capture)

    with without_external_calls():
        reserved = reserve(issued, case["context"], claim, prepared["request"])
    assert reserved["status"] == "reserved"
    reservation = reserved["reservation"]
    actor = reservation["instance"]
    handle = actor["public_handle"]

    def make_report(**overrides):
        report = {
            "schema": "aquarium.executor-handoff/v3",
            "assignment": prepared["issued_assignment"]["reference"],
            "native": actor,
            "deliverables": ["Scoped read-only investigation"],
            "changed_artifacts": [],
            "outputs": [],
            "modifying_descendants": [],
            "results": [
                {
                    "id": "verified-inputs",
                    "fact": (
                        f"Verified issued assignment ({capture['reference']['bytes']} "
                        f"bytes, {capture['reference']['sha256']}) and scoped files."
                    ),
                    "evidence": [
                        ".podway/runtime/task-context.json",
                        ".podway/procedures/.candidates/cand/procedure.yaml",
                        ".podway/procedures/.candidates/cand/binding.json",
                        "../../custody/P07-prepared-assignment.original.json",
                        {
                            "reference": "../../custody/P04-assessment.json",
                            "basis": "Predecessor assessment.",
                        },
                        {"id": "original-requirements"},
                    ],
                }
            ],
            "evidence": [
                {
                    "reference": ".podway/runtime/issued-investigation.json",
                    "basis": "Issued assignment reference.",
                },
                ".podway/runtime/task-context.json",
                ".podway/procedures/.candidates/cand/procedure.yaml",
                ".podway/procedures/.candidates/cand/binding.json",
                "../../custody/P07-prepared-assignment.original.json",
                "docs/roadmap/README.md",
                {"id": "original-requirements"},
            ],
            "gaps": [],
            "settlement": {"outputs": []},
            "next_owner": "Coordinator",
        }
        report.update(overrides)
        return report

    def run_intake_settle(report, *, observed_outputs=None):
        original = {
            "status": "complete",
            "mode": "body",
            "media_type": "application/json",
            "instance": actor,
            "request": reservation["request"],
            "receipt": {"reference": reservation["request"]["reference"]},
            "issued_assignment": prepared["issued_assignment"],
            "body": json.dumps(report),
        }
        observation = {
            "basis": "current-observation",
            "instance": deepcopy(actor),
            "request": deepcopy(reservation["request"]),
            "operation": {
                "reference": reservation["request"]["reference"],
                "settled": True,
                "status": "completed",
            },
            "ready": True,
            "modifying_descendants": [],
            "outputs": [] if observed_outputs is None else observed_outputs,
        }
        with without_external_calls():
            intaken = intake(reservation, original)
            assert intaken["status"] == "intaken"
            return settle(intaken["reservation"], observation)

    def disposed(path, *, creator=handle, disposition="retained", extra=None):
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
                reason="Investigation evidence",
                retention_end="task-team settled",
            )
        if extra:
            row.update(extra)
        return row

    # Read-only citation-only entries settle with empty observed outputs.
    assert run_intake_settle(make_report())["status"] == "settled"

    # Non-empty changed_artifacts on a compact investigation is rejected at intake.
    nonempty_changed = {
        "status": "complete",
        "mode": "body",
        "media_type": "application/json",
        "instance": actor,
        "request": reservation["request"],
        "receipt": {"reference": reservation["request"]["reference"]},
        "issued_assignment": prepared["issued_assignment"],
        "body": json.dumps(make_report(changed_artifacts=["scratch/output.txt"])),
    }
    with without_external_calls():
        rejected = intake(reservation, nonempty_changed)
    assert (rejected["status"], rejected["reason"]) == (
        "held",
        "original-report-unverified",
    )

    # Pre-existing input objects carrying path without creator fail settlement
    # even when observation.outputs supplies matching disposed rows.
    input_pin = {
        "path": ".podway/runtime/task-context.json",
        "bytes": 4795,
        "sha256": "sha256:" + "1" * 64,
        "basis": "Pre-existing context file.",
    }
    escape_pin = {
        "path": "../../custody/P07-prepared-assignment.original.json",
        "bytes": 142121,
        "sha256": "sha256:" + "2" * 64,
    }
    for bad_entry in (input_pin, escape_pin, {**escape_pin, "creator": handle}):
        in_top = make_report(evidence=[bad_entry])
        in_result = make_report()
        in_result["results"][0]["evidence"] = [bad_entry]
        attempt = [
            disposed(
                bad_entry["path"],
                extra={"bytes": bad_entry["bytes"], "sha256": bad_entry["sha256"]},
            )
        ]
        for variant in (in_top, in_result):
            for obs_outputs in ([], attempt):
                result = run_intake_settle(variant, observed_outputs=obs_outputs)
                assert (result["status"], result["reason"]) == (
                    "held",
                    "owned-outputs-unsettled",
                )

    # Leading-'/' path strings in evidence without creator are held at settlement.
    for leading in (f"{repository}/README.md", "/tmp/external-input.json"):
        in_top = make_report(evidence=[leading])
        in_result = make_report()
        in_result["results"][0]["evidence"] = [leading]
        for variant in (in_top, in_result):
            for obs_outputs in ([], [disposed(leading)]):
                result = run_intake_settle(variant, observed_outputs=obs_outputs)
                assert (result["status"], result["reason"]) == (
                    "held",
                    "owned-outputs-unsettled",
                )

    # Actual created outputs require corroborated disposed observation.outputs.
    for created_path in ("scratch/output.txt", "/tmp/scratch-output.txt"):
        created = {"path": created_path, "creator": handle}
        in_result = make_report()
        in_result["results"][0]["evidence"].append(created)
        variants = [
            make_report(outputs=[created]),
            make_report(settlement={"outputs": [created]}),
            make_report(evidence=[{"id": "original-requirements"}, created]),
            in_result,
        ]
        for variant in variants:
            for bad_obs in (
                [],
                [disposed(created_path, creator="other-owner")],
                [disposed(created_path, extra={"consumers_settled": False})],
            ):
                result = run_intake_settle(variant, observed_outputs=bad_obs)
                assert (result["status"], result["reason"]) == (
                    "held",
                    "owned-outputs-unsettled",
                )
            for disposition in ("removed", "retained"):
                settled = run_intake_settle(
                    variant,
                    observed_outputs=[disposed(created_path, disposition=disposition)],
                )
                assert settled["status"] == "settled"

    # Non-path entries in outputs fail settlement.
    for invalid_output in ("docs/roadmap/README.md", {"reference": "doc-ref"}):
        result = run_intake_settle(make_report(outputs=[invalid_output]))
        assert (result["status"], result["reason"]) == (
            "held",
            "owned-outputs-unsettled",
        )


def with_producer_proof(original):
    return {
        **original,
        "producer_proof": {
            "instance": original["instance"],
            "operation": original["request"]["reference"],
            "report": pin(original["body"], "/captured/report"),
            "observation": pin(json.dumps(original["instance"]), "/captured/readback"),
        },
    }


def observation_for(reservation):
    return {
        "basis": "current-observation",
        "instance": deepcopy(reservation["instance"]),
        "request": deepcopy(reservation["request"]),
        "operation": {
            "reference": reservation["request"]["reference"],
            "settled": True,
            "status": "failed",
        },
        "ready": True,
        "modifying_descendants": [{"reference": "write-child", "settled": True}],
        "outputs": [
            {
                "path": "/original-result.txt",
                "creator": reservation["instance"]["public_handle"],
                "creator_settled": True,
                "consumers_settled": True,
                "disposition": "retained",
                "consumer": "Coordinator",
                "reason": "Original failure review",
                "retention_end": "review settled",
            }
        ],
    }


@pytest.mark.parametrize("route", ["native", "herdr"])
def test_reserve_serializes_actual_instance_without_resend(
    route, without_external_calls
):
    args = reservation_case(route)
    args["instance"]["observation"]["initialization_settled"] = False
    with without_external_calls():
        unavailable = reserve(**args)
    assert unavailable == {
        "status": "held",
        "reason": "initialization-unsettled",
        "pending_operations": [],
    }
    args["instance"]["observation"]["initialization_settled"] = True
    with without_external_calls():
        result = reserve(**args)
    assert result["status"] == "reserved"
    pending = [result["reservation"]]
    args["context"]["pending_operations"] = pending
    args["context"]["observation_basis"] = "lookup"
    with without_external_calls():
        assert reserve(**args) == {
            "status": "recover-original",
            "reservation": pending[0],
        }

    for field, value in (
        ("bytes", "changed"),
        ("idempotency_key", "new-key"),
        ("fences", {}),
        ("fences", {**args["request"]["fences"], "item_revision": False}),
        ("response_mode", "successor-observation"),
    ):
        changed = deepcopy(args)
        changed["request"][field] = value
        with without_external_calls():
            assert reserve(**changed) == {
                "status": "held",
                "reason": "conflicting-pending-operation",
                "pending_operations": pending,
            }

    for field in ("id", "revision"):
        moved = deepcopy(args)
        session = moved["assignment"]["procedure"]["native"]["session"]
        session[field] = "successor" if field == "id" else 22
        assert reserve(**moved)["reason"] == "conflicting-pending-operation"
    changed = deepcopy(args)
    changed["assignment"]["procedure"]["native"]["current"]["attempt"]["attempt_id"] = (
        "new-attempt"
    )
    assert reserve(**changed)["reason"] == "conflicting-pending-operation"

    other = reservation_case(route)
    for row in (other["instance"]["expected"], other["instance"]["observation"]):
        row.update(public_handle="peer", runtime_session="peer-runtime")
        if route == "herdr":
            row.update(terminal="peer-pane", occupant="peer-occupant")
    other["request"].update(reference="peer-operation", idempotency_key="peer-key")
    other["context"]["pending_operations"] = pending
    peer = reserve(**other)
    assert peer["status"] == "reserved"
    if route == "herdr":
        other["instance"]["observation"]["terminal"] = "pane-1"
        assert reserve(**other)["reason"] == "conflicting-pending-operation"

    co = reservation_case(route)
    co["context"].update(
        status="coordinator-owned", phase_skills=["task-commit"], dispatches=[]
    )
    assert reserve(**co)["reason"] == "worker-assignment-unavailable"

    for basis in ("lookup", "replay", "unknown"):
        stale = reservation_case(route)
        stale["context"]["observation_basis"] = basis
        assert reserve(**stale)["reason"] == "current-worker-assignment-unverified"
    stale = reservation_case(route)
    stale["request"]["fences"]["session_revision"] -= 1
    stale["context"]["mutation_templates"][0]["preconditions"]["session_revision"] -= 1
    assert reserve(**stale)["reason"] == "request-fence-unverified"
    fresh = reservation_case(route)
    fresh["context"]["observation_basis"] = "first-success"
    assert reserve(**fresh)["status"] == "reserved"

    independent = reservation_case(route)
    independent["assignment"]["target"]["role_duty"] = "verification"
    independent["context"]["dispatches"] = [deepcopy(independent["assignment"])]
    independent["context"]["original_authors"] = [pending[0]["instance"]]
    assert reserve(**independent)["reason"] == "author-is-not-independent"

    writer = reservation_case(route, writer=True)
    first_writer = reserve(**writer)
    assert first_writer["status"] == "reserved"
    writer["context"]["pending_operations"] = [
        {**peer["reservation"], "assignment": first_writer["reservation"]["assignment"]}
    ]
    assert reserve(**writer)["reason"] == "unsettled-writer"
    writer["context"]["pending_operations"] = []
    writer["assignment"]["authority"]["writer_grant"]["revision"] -= 1
    writer["context"]["dispatches"] = [deepcopy(writer["assignment"])]
    assert reserve(**writer)["reason"] == "writer-authority-unverified"


@pytest.mark.parametrize("route", ["native", "herdr"])
def test_intake_recovers_only_the_correlated_original(route, without_external_calls):
    reservation = reserve(**reservation_case(route))["reservation"]
    original = make_original(reservation)
    with without_external_calls():
        result = intake(reservation, original)
    assert result["status"] == "intaken"
    assert result["reservation"]["original"] == original
    assert (
        json.loads(result["reservation"]["original"]["body"])["results"][0]["outcome"]
        == "fail"
    )

    for changes in (
        {"status": "truncated"},
        {"status": "stale"},
        {"body": original["body"][:-1]},
        {"receipt": {"reference": "other-operation"}},
        {"instance": {**original["instance"], "runtime_session": "replacement"}},
    ):
        assert intake(reservation, {**original, **changes})["status"] == "held"
    for section, field, changed in (
        ("target", "plan", "other-plan"),
        ("work", "assignment_scope", "other-scope"),
        ("native", "public_handle", "wrong-producer"),
        ("procedure", "node", "other-attempt"),
    ):
        report = json.loads(original["body"])
        report[section][field] = changed
        assert (
            intake(reservation, {**original, "body": json.dumps(report)})["status"]
            == "held"
        )

    raw = original["body"].encode()
    producer = original["instance"]["public_handle"]
    pinned = {
        "source": {
            "session_id": "workflow-1",
            "placement": "deliver-work",
            "attempt_id": "attempt-1",
            "item_id": "executor-handoff",
            "value_digest": "sha256:native-value",
            "producer": producer,
            "target": "sha256:plan",
            "scope": "deliver-work",
            "work": {
                key: reservation["assignment"]["work"][key]
                for key in ("repository", "workflow_owner", "epic", "task")
            },
        },
        "artifact": {
            "path": "/unopened/original.json",
            "media_type": "application/json",
            "bytes": len(raw),
            "sha256": "sha256:" + sha256(raw).hexdigest(),
        },
        "consumer": {
            "session_id": "workflow-1",
            "placement": "assess-candidate",
            "attempt_id": "review-attempt",
            "scope": "coordinator",
        },
        "mode": "body",
    }
    body = {**original, **pinned}
    reference = {**body, "mode": "reference"}
    with without_external_calls():
        first = intake(reservation, body, pinned)
        assert first["status"] == "intaken"
        assert (
            intake(first["reservation"], reference, {**pinned, "mode": "reference"})
            == first
        )
        assert intake(reservation, reference)["status"] == "held"
    for section, field in (
        ("source", "value_digest"),
        ("source", "attempt_id"),
        ("consumer", "scope"),
        ("artifact", "sha256"),
    ):
        changed = deepcopy(body)
        changed[section][field] = "wrong"
        assert intake(reservation, changed, pinned)["status"] == "held"

    reentry = reservation_case(route)
    frame = reentry["assignment"]["procedure"]["native"]
    frame["current"]["attempt"] = {"attempt_id": "attempt-2", "attempt_number": 2}
    reentry["assignment"]["target"]["current_evidence"] = {
        "rework": {"status": "historical-original", "original": pinned}
    }
    reentry["context"].update(
        procedure=deepcopy(frame),
        dispatches=[deepcopy(reentry["assignment"])],
        guidance={**reentry["context"]["guidance"], **frame["current"]},
    )
    reentry["request"]["fences"]["attempt_id"] = "attempt-2"
    reentry["context"]["mutation_templates"][0]["preconditions"]["attempt_id"] = (
        "attempt-2"
    )
    current = reserve(**reentry)["reservation"]
    assert intake(current, body, pinned)["reason"] == "original-operation-mismatch"
    rebadged = {**body, "request": current["request"]}
    assert (
        intake(current, rebadged, pinned)["reason"] == "original-selection-unverified"
    )

    markdown = {
        **original,
        "media_type": "text/markdown",
        "body": "# Original\n\nComplete native report.\n",
        "assignment": reservation["assignment"],
    }
    with without_external_calls():
        assert intake(reservation, with_producer_proof(markdown))["status"] == "intaken"


@pytest.mark.parametrize("execution", ["library", "direct", "managed"])
def test_settle_requires_observed_readiness_and_descendant_settlement(
    execution, tmp_path, without_external_calls
):
    args = reservation_case()
    reservation = reserve(**args)["reservation"]
    original = make_original(reservation)
    intaken = intake(reservation, original)["reservation"]
    observed = observation_for(intaken)
    if execution == "library":
        with without_external_calls():
            settled = settle(intaken, observed)
        assert settled["status"] == "settled"
        assert settled["reservation"]["original"] == original
        assert settled["reservation"]["settlement"] == observed
        assert json.loads(settled["reservation"]["original"]["body"])["gaps"] == [
            "Finding stays open"
        ]
        assert settle(reservation, observed)["reason"] == "original-intake-unverified"
        for change in (
            {"ready": False},
            {"operation": {**observed["operation"], "status": "cancel-acknowledged"}},
            {"operation": {**observed["operation"], "status": "unknown"}},
            {"operation": {**observed["operation"], "status": "timeout"}},
            {"operation": {"reference": "support-operation", "settled": True}},
            {"basis": "lookup"},
            {"modifying_descendants": [{"reference": "write-child", "settled": False}]},
            {"outputs": []},
            {"outputs": [{**observed["outputs"][0], "consumers_settled": False}]},
            {"instance": {**observed["instance"], "occupant": "replacement"}},
        ):
            outcome = settle(intaken, {**observed, **change})
            assert outcome["status"] == "held"
            assert outcome["reservation"] == intaken

        replacement = reservation_case()
        for row in (
            replacement["instance"]["expected"],
            replacement["instance"]["observation"],
        ):
            row.update(
                public_handle="new-agent",
                runtime_session="new-runtime",
                occupant="new-occupant",
            )
        replacement["request"].update(
            reference="new-operation", idempotency_key="new-key"
        )
        replacement["context"]["pending_operations"] = [intaken]
        assert reserve(**replacement)["reason"] == "conflicting-pending-operation"
        replacement["context"]["pending_operations"] = []
        assert reserve(**replacement)["status"] == "reserved"
        return

    plugin = Path(__file__).resolve().parents[2] / "plugins/aquarium"
    direct = ["python3", "-I", "-S", "-B"]
    if execution == "direct":
        probe = subprocess.run(
            [
                *direct,
                "-c",
                "import importlib.util as u; assert all(u.find_spec(n) is None for n in ('jsonschema', 'yaml'))",
            ],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert (probe.returncode, probe.stdout, probe.stderr) == (0, "", "")
        command = [*direct, str(plugin / "shared/adaptive_roles.py")]
    else:
        command = [
            "python3",
            "-I",
            str(plugin / "tools/aquarium-python/runtime.py"),
            "run",
            "shared/adaptive_roles.py",
        ]

    def run(verb, payload):
        result = subprocess.run(
            [*command, verb],
            cwd=tmp_path,
            input=payload,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.stderr == ""
        assert len(result.stdout.splitlines()) == 1
        return result.returncode, json.loads(result.stdout)

    assert run("reserve", json.dumps(args)) == (0, reserve(**args))
    assert run(
        "intake", json.dumps({"reservation": reservation, "original": original})
    ) == (
        0,
        {"status": "intaken", "reservation": intaken},
    )
    assert run(
        "settle", json.dumps({"reservation": intaken, "observation": observed})
    ) == (
        0,
        settle(intaken, observed),
    )
    observed["ready"] = False
    code, refused = run(
        "settle", json.dumps({"reservation": intaken, "observation": observed})
    )
    assert (
        code == 0 and refused["status"] == "held" and refused["reservation"] == intaken
    )
    for verb in ("reserve", "intake", "settle", "unknown"):
        code, error = run(verb, "{")
        assert code == 2 and error["status"] == "invalid-input" and error["message"]
    assert list(tmp_path.iterdir()) == []


def retained_writer_case(*, correction=False):
    args = reservation_case(writer=True)
    issued = args["assignment"]
    issued["target"]["squad"]["plan"] = issued["target"].pop("plan")
    issued["target"].pop("role_duty")
    grant = issued["authority"].pop("writer_grant")
    if correction:
        status = issued["procedure"]["native"]
        node = status["current"]["node"]
        node.update(
            graph_node_id="affected-correction", node_definition_id="correction"
        )
        issued["procedure"]["node"] = issued["checkpoint"] = "affected-correction"
        issued["work"]["assignment_scope"] = "affected-correction"
        issued["target"]["role_execution"] = execution_profile(
            issued, "Task Operator", "affected-correction"
        )
        issued["target"]["squad"]["candidate"] = "sha256:approved-before"
        issued["target"]["writer_scope"]["before"] = "sha256:approved-before"
        args["context"]["procedure"] = deepcopy(status)
        args["context"]["guidance"]["node"] = deepcopy(node)
        expected, observed = observations(brief_for(issued))
        args["instance"].update(expected=expected, observation=observed)
        grant.update(
            node="affected-correction",
            selector="affected-correction",
            assignment_scope="affected-correction",
            before="sha256:approved-before",
        )
    ordinary = deepcopy(issued)
    ordinary["target"].pop("writer_scope")
    issued["authority"]["allowed"] = ["Apply the exact approved product paths"]
    issued["authority"]["excluded"] = ["Index, commit and native progression"]
    args["context"]["dispatches"] = [ordinary]
    args["context"]["authority"] = {
        "writer_grants": [
            {
                **grant,
                "selector": issued["checkpoint"],
                "scope": deepcopy(issued["target"]["writer_scope"]),
                "authority": deepcopy(issued["authority"]),
            }
        ]
    }
    return args


def assessment_case(role, scope=None):
    args = reservation_case()
    issued = args["assignment"]
    scope = scope or (
        "epic-contribution" if role == "Epic Evaluator" else "task-result"
    )
    node = f"assess-{scope}" if scope.endswith("-plan") else "assess-candidate"
    if scope in ("affected-epic", "affected-result"):
        node = "assess-affected"
    if scope == "integration":
        node = "assess-integration"
        integration = integration_assignment(issued["target"]["squad"]["profiles"])
        issued["work"].update(integration["work"])
        issued["authority"] = integration["authority"]
        issued["target"].update(
            procedure_plan=integration["target"]["procedure_plan"],
            squad=integration["target"]["squad"],
        )
    candidate = (
        "sha256:045da154bff9c9954696af5b265f2c9189374c72763d8ccccd067fa7f1cefe15"
    )
    plan = "sha256:133fd5cef480c6221287fa1b5b20973a3fc1a41dd5dceadf620ade2dbe78b3af"
    ids = ["task-219:whole", "reservation-and-intake:whole"]
    issued.update(
        role="executor" if role == "Task Operator" else "evaluator",
        checkpoint=node,
        success_criteria=ids,
    )
    issued["work"].update(display_role=role, assignment_scope=scope)
    issued["procedure"]["node"] = node
    status = issued["procedure"]["native"]
    status["current"]["node"].update(graph_node_id=node, node_definition_id=node)
    target = issued["target"]
    target.update(
        base="6b6ccf027e4d0a249b49e7b569be851793aab95c",
        member_scope={
            "task": issued["work"]["task"],
            "criteria": [
                {
                    "criterion": identifier,
                    "part": "whole",
                    "due": ["exact current scope"],
                }
                for identifier in ids
            ],
        },
        role_execution=execution_profile(issued, role, scope),
    )
    target.pop("plan")
    if scope == "integration":
        target.pop("member_scope")
    target["squad"].update(
        plan=plan, candidate=candidate, authors=["delivery", "delivery"]
    )
    expected, observed = observations(brief_for(issued))
    args["instance"].update(expected=expected, observation=observed)
    args["context"].update(
        role="evaluator",
        procedure=deepcopy(status),
        guidance={**args["context"]["guidance"], **status["current"]},
        dispatches=[deepcopy(issued)],
        original_authors=[
            {
                **observed,
                "public_handle": "delivery",
                "runtime_session": "delivery-runtime",
                **(
                    {"occupant": "delivery-occupant", "terminal": "delivery-pane"}
                    if observed["route"] == "herdr"
                    else {}
                ),
            }
        ],
    )
    return args


def assessment_original(reservation):
    issued = reservation["assignment"]
    target = issued["target"]
    inherited = make_original(reservation)
    body = json.loads(inherited["body"])
    rows = [
        {"id": item, "state": "unmet", "basis": "Original current failure"}
        for item in issued["success_criteria"]
    ]
    # assemble-result.py emits the assessment target projection and original assignment reference.
    issued_body = json.dumps(issued, ensure_ascii=False)
    field = "plan" if issued["checkpoint"].endswith("-plan") else "candidate"
    ref = {
        "path": "/captured/issued-assessment.json",
        "bytes": len(issued_body.encode()),
        "sha256": "sha256:" + sha256(issued_body.encode()).hexdigest(),
    }
    body.update(
        schema=(
            "aquarium.evaluator-assessment/v3"
            if issued["role"] == "evaluator"
            else "aquarium.executor-handoff/v3"
        ),
        assignment=ref,
        target={
            field: target["squad"][field],
            **(
                {"member_scope": target["member_scope"]}
                if "member_scope" in target
                else {}
            ),
            "role_execution": target["role_execution"],
        },
        native={
            "public_handle": reservation["instance"]["public_handle"],
            "execution": {"route": reservation["instance"]["route"]},
        },
        verdict="rework",
        checkpoint_result="fail",
        criteria=rows,
        findings=[],
        checkpoint_assessment={
            "state": "unmet",
            "phase": issued["work"]["assignment_scope"],
            "basis": "Exact original assessment",
            "criteria": deepcopy(rows),
        },
    )
    for key in (
        "deliverables",
        "changed_artifacts",
        "results",
        "gaps",
        "settlement",
        "next_owner",
    ):
        body.pop(key)
    inherited.update(
        body=json.dumps(body), issued_assignment={"reference": ref, "body": issued_body}
    )
    return with_producer_proof(inherited)


@pytest.mark.parametrize(
    ("role", "scope"), [("Task Operator", "task-plan"), ("Epic Evaluator", "epic-plan")]
)
def test_original_plan_pass_with_implementation_due(
    role, scope, without_external_calls
):
    args = assessment_case(role, scope)
    # Project the implementation and admission rows from the accepted A3 TO and EE
    # plans. The ordinary reports retain global negatives after a scoped pass.
    implementation, admission = (
        "operation-recovery:whole",
        "source-and-admission:whole",
    )
    roadmap = "roadmap-epic-042:whole"
    issued = args["assignment"]
    member_rows = issued["target"]["member_scope"]["criteria"]
    issued["success_criteria"] = [implementation, admission]
    for row, identifier in zip(member_rows, issued["success_criteria"]):
        row["criterion"] = identifier
    if scope == "epic-plan":
        issued["success_criteria"].append(roadmap)
        member_rows.append(
            {"criterion": roadmap, "part": "whole", "due": ["Epic plan coverage"]}
        )
    args["context"]["dispatches"] = [deepcopy(issued)]
    with without_external_calls():
        reservation = reserve(**args)["reservation"]
    original = assessment_original(reservation)
    body = json.loads(original["body"])
    body.update(verdict="evidence-needed", checkpoint_result="pass")
    body["criteria"] = [
        {
            "id": implementation,
            "state": "unverified",
            "applicability": "Fresh TASK-219 recovery evidence remains due.",
        },
        {
            "id": admission,
            "state": "unverified",
            "applicability": "Any later changed-source qualification remains due.",
        },
    ]
    scoped = [
        {"id": implementation, "state": "met"},
        {"id": admission, "state": "met"},
    ]
    if scope == "epic-plan":
        body["verdict"] = "rework"
        body["criteria"].append(
            {
                "id": roadmap,
                "state": "unmet",
                "reason": "TASK-193 and Epic Validation remain due.",
            }
        )
        scoped[-1].update(state="not-applicable", basis="No due plan clause.")
        scoped.append({"id": roadmap, "state": "met"})
    body["checkpoint_assessment"].update(state="met", criteria=scoped)
    original = with_producer_proof({**original, "body": json.dumps(body)})
    with without_external_calls():
        result = intake(reservation, original)
    assert result["status"] == "intaken"
    assert result["reservation"]["original"]["body"] == original["body"]


@pytest.mark.parametrize(
    ("role", "scope"),
    [
        ("Task Operator", "task-result"),
        ("Epic Evaluator", "epic-contribution"),
        ("Task Evaluator", "affected-result"),
        ("Epic Evaluator", "affected-epic"),
    ],
)
@pytest.mark.parametrize(
    ("outcome", "state"),
    [("pass", "met"), ("fail", "unmet"), ("inconclusive", "unverified")],
)
def test_original_member_result_applicability(
    role, scope, outcome, state, without_external_calls
):
    args = assessment_case(role, scope)
    issued = args["assignment"]
    issued["target"]["squad"].update(
        work_unit_kind="member-task", correction={"phase": "task-result"}
    )
    gate = issued["target"]["member_scope"]["criteria"][0]
    issued["success_criteria"][0] += ":delivery"
    issued["success_criteria"].append(gate["criterion"] + ":verification")
    gate.update(
        part="delivery", later=[{"clause": "TASK-193 prepares installed scenarios."}]
    )
    issued["target"]["member_scope"]["criteria"].extend(
        [
            {**gate, "part": "verification", "later": []},
            {
                **gate,
                "part": "installation",
                "later": [],
                "gates": [{"clause": "Run installed Validation."}],
            },
        ]
    )
    args["context"]["dispatches"] = [deepcopy(issued)]
    with without_external_calls():
        reservation = reserve(**args)["reservation"]
    original = assessment_original(reservation)
    body = json.loads(original["body"])
    verdict = "rework" if state == "unmet" else "evidence-needed"
    body.update(verdict=verdict, checkpoint_result=outcome)
    scoped = body["checkpoint_assessment"]
    scoped.update(
        state=state,
        due_unmet=int(state == "unmet"),
        due_unverified=int(state == "unverified"),
    )
    body["criteria"][1]["state"] = scoped["criteria"][1]["state"] = state
    reason = "The downstream Task still owns preparation of the installed checks."
    verification = {"id": "verification", "state": "met"}
    global_row = {
        "id": gate["criterion"],
        "parts": [
            {"id": "delivery", "state": "unverified", "reason": reason},
            verification,
        ],
    }
    body["criteria"][0] = global_row
    scoped_part = {"id": "delivery", "state": "met"}
    scoped["criteria"][0] = {
        "id": gate["criterion"],
        "parts": [scoped_part, deepcopy(verification)],
    }
    body["criteria"].pop()
    scoped["criteria"].pop()

    def assess(expected):
        supplied = with_producer_proof({**original, "body": json.dumps(body)})
        with without_external_calls():
            result = intake(reservation, supplied)
        assert result["status"] == expected
        if expected == "intaken":
            assert result["reservation"]["original"]["body"] == supplied["body"]
        else:
            assert result["reservation"] == reservation

    assess("intaken")
    scoped_part.update(
        state="not-applicable", basis="This checkpoint has no installed obligation."
    )
    assess("intaken")
    scoped_part.pop("basis")
    assess("held")
    scoped_part["state"] = "met"
    global_part = global_row["parts"][0]
    global_part.pop("reason")
    assess("held")
    global_part["reason"] = reason
    verification.update(state="unverified", reason=reason)
    assess("held")
    verification.update(state="met")
    verification.pop("reason")
    global_row["id"] = "global-remaining::" + gate["criterion"]
    global_row["parts"].pop()
    body["criteria"].insert(0, deepcopy(scoped["criteria"][0]))
    assess("intaken")
    global_part["id"] = "installation"
    assess("held")
    global_part["id"] = "delivery"
    scoped["phase"] = "integration"
    assess("held")


@pytest.mark.parametrize(
    ("role", "scope", "validation_phase"),
    [
        ("Epic Evaluator", "integration", None),
        ("Task Operator", "integration", None),
        ("Epic Evaluator", "affected-epic", "epic-closeout"),
        ("Task Operator", "affected-result", "correction-group"),
    ],
)
@pytest.mark.parametrize(
    ("outcome", "state"),
    [("pass", "met"), ("fail", "unmet"), ("inconclusive", "unverified")],
)
def test_original_nonmember_applicability(
    role, scope, validation_phase, outcome, state, without_external_calls
):
    args = assessment_case(role, scope)
    issued = args["assignment"]
    target = issued["target"]
    if validation_phase:
        target.pop("member_scope")
        if role == "Epic Evaluator":
            issued["work"]["task"] = None
        work_kind = (
            "epic-closeout"
            if validation_phase == "epic-closeout"
            else "validation-remediation"
        )
        target["squad"].update(
            work_unit_kind=work_kind, correction={"phase": validation_phase}
        )
        expected, observed = observations(brief_for(issued))
        args["instance"].update(expected=expected, observation=observed)
    else:
        assert issued["work"]["task"] is None
    issued["success_criteria"] = [
        "validation:installed",
        "validation:acceptance",
        "record:whole",
    ]
    args["context"]["dispatches"] = [deepcopy(issued)]
    with without_external_calls():
        reservation = reserve(**args)["reservation"]
    original = assessment_original(reservation)
    body = json.loads(original["body"])
    current = {"id": "record", "state": state}
    installed = {"id": "installed", "state": "met"}
    scoped_acceptance = {"id": "acceptance", "state": "met"}
    pending = {
        "id": "acceptance",
        "state": "unverified",
        "reason": "Master will decide acceptance after the validation result.",
    }
    verdict = "rework" if state == "unmet" else "evidence-needed"
    body.update(
        verdict=verdict,
        checkpoint_result=outcome,
        criteria=[{"id": "validation", "parts": [installed, pending]}, current],
    )
    body["checkpoint_assessment"].update(
        state=state,
        criteria=[
            {"id": "validation", "parts": [deepcopy(installed), scoped_acceptance]},
            deepcopy(current),
        ],
    )

    def assess(expected):
        supplied = with_producer_proof({**original, "body": json.dumps(body)})
        with without_external_calls():
            result = intake(reservation, supplied)
        assert result["status"] == expected
        if expected == "intaken":
            assert result["reservation"] == {
                **reservation,
                "original": supplied,
                "selection": None,
            }
        else:
            assert result["reservation"] == reservation

    assess("intaken")
    scoped_acceptance.update(
        state="not-applicable", basis="Acceptance is outside this checkpoint."
    )
    assess("intaken")
    reason = pending.pop("reason")
    installed["reason"] = reason
    assess("held")
    pending["applicability"] = installed.pop("reason")
    original_part = body["criteria"][0]["parts"]
    original_part[1] = deepcopy(scoped_acceptance)
    remainder = {"id": "global-remaining::validation", "parts": [pending]}
    body["criteria"].append(remainder)
    assess("intaken")
    pending["id"] = "unissued"
    assess("held")
    pending["id"] = "acceptance"
    remainder["id"] = "global-remaining::unissued"
    assess("held")
    remainder["id"] = "global-remaining::validation"
    if state != "met":
        # A cited global remainder cannot replace an original due negative.
        current["state"] = "met"
        body["verdict"] = "evidence-needed"
        assess("held")


@pytest.mark.parametrize(
    ("outcome", "state", "parts", "expected"),
    [
        ("pass", "met", ("met", "met"), "intaken"),
        ("pass", "met", ("met", "unverified"), "held"),
        ("pass", "unverified", ("met", "met"), "held"),
        ("fail", "unmet", ("unmet", "unverified"), "intaken"),
        ("fail", "unverified", ("unmet", "unverified"), "held"),
        ("fail", "unmet", ("met", "unverified"), "held"),
        ("inconclusive", "unverified", ("unmet", "unverified"), "intaken"),
        ("inconclusive", "unmet", ("unmet", "unverified"), "held"),
        ("inconclusive", "unverified", ("met", "unmet"), "held"),
    ],
)
def test_original_checkpoint_outcome(
    outcome, state, parts, expected, without_external_calls
):
    args = assessment_case("Epic Evaluator", "integration")
    with without_external_calls():
        reservation = reserve(**args)["reservation"]
    original = assessment_original(reservation)
    body = json.loads(original["body"])
    body["checkpoint_result"] = outcome
    body["verdict"] = (
        "rework"
        if "unmet" in parts
        else "evidence-needed"
        if "unverified" in parts
        else "pass"
    )
    body["checkpoint_assessment"]["state"] = state
    for rows in (body["criteria"], body["checkpoint_assessment"]["criteria"]):
        for row, part in zip(rows, parts, strict=True):
            row["state"] = part
    supplied = with_producer_proof({**original, "body": json.dumps(body)})
    with without_external_calls():
        assert intake(reservation, supplied)["status"] == expected
    if state == {"pass": "met", "fail": "unmet", "inconclusive": "unverified"}[outcome]:
        del body["checkpoint_assessment"]
        supplied = with_producer_proof({**original, "body": json.dumps(body)})
        with without_external_calls():
            assert intake(reservation, supplied)["status"] == expected


@pytest.mark.parametrize(
    "issued_reference", [False, True], ids=["inline", "issued-reference"]
)
@pytest.mark.parametrize("explicit", [False, True], ids=["compact", "checkpoint"])
@pytest.mark.parametrize(
    ("outcome", "state"), [("fail", "unmet"), ("inconclusive", "unverified")]
)
def test_original_compact_remainder_inventory(
    outcome, state, explicit, issued_reference, without_external_calls
):
    args = assessment_case("Epic Evaluator", "integration")
    issued = args["assignment"]
    issued["success_criteria"] = [
        "record",
        "validation:installed",
        "validation:recovery",
        "delivery:whole",
    ]
    args["context"]["dispatches"] = [deepcopy(issued)]
    with without_external_calls():
        reservation = reserve(**args)["reservation"]
    original = assessment_original(reservation)
    body = json.loads(original["body"])
    checkpoint = body.pop("checkpoint_assessment")
    body["checkpoint_result"] = outcome
    checkpoint.update(
        state=state,
        due_unmet=int(state == "unmet"),
        due_unverified=int(state == "unverified"),
    )
    if explicit:
        body["checkpoint_assessment"] = checkpoint
    if not issued_reference:
        body["assignment"] = issued
        original.pop("issued_assignment")

    record = {"id": "record", "state": state}
    validation = {
        "id": "validation",
        "parts": [
            {"id": "installed", "state": "met"},
            {"id": "recovery", "state": "met"},
        ],
    }
    outside = {
        "state": "not-applicable",
        "basis": "Delivery is outside this checkpoint.",
    }
    compound = {"id": "delivery", "parts": [{"id": "whole", **outside}]}
    direct = {"id": "delivery:whole", **outside}
    due = [record, validation, compound]
    scoped_due = [record, validation, direct]
    rationale = "Integration records delivery separately from the original review."
    installation = {
        "id": "global-remaining::validation",
        "parts": [{"id": "installed", "state": state, "reason": rationale}],
    }

    def assess(rows, expected, label, scoped_rows=None):
        body["criteria"] = rows
        states = {part["state"] for row in rows for part in row.get("parts", [row])}
        body["verdict"] = (
            "rework"
            if "unmet" in states
            else "evidence-needed"
            if "unverified" in states
            else "pass"
        )
        if explicit:
            checkpoint["criteria"] = scoped_due if scoped_rows is None else scoped_rows
        supplied = with_producer_proof({**original, "body": json.dumps(body)})
        with without_external_calls():
            result = intake(reservation, supplied)
        assert result["status"] == expected, label
        if expected == "intaken":
            assert result["reservation"]["original"] == supplied
        else:
            assert result["reason"] == "original-report-unverified"
            assert result["reservation"] == reservation
        return supplied

    retained_original = assess([*due, installation], "intaken", "non-whole remainder")
    for remainder_state in ("met", "not-applicable", "unmet", "unverified"):
        part = {"state": remainder_state, "basis": "Recorded in the wider review."}
        direct_remainder = {
            "id": "global-remaining::delivery:whole",
            **part,
            "applicability": rationale,
        }
        compound_remainder = {
            "id": "global-remaining::delivery",
            "parts": [{"id": "whole", **part, "reason": rationale}],
        }
        for original_row, scoped_row in ((direct, compound), (compound, direct)):
            for remainder in (direct_remainder, compound_remainder):
                assess(
                    [record, validation, original_row, remainder],
                    "intaken",
                    (original_row["id"], remainder["id"], remainder_state),
                    [record, validation, scoped_row],
                )

        for row, label in (
            ({"id": "global-remaining::delivery:whole", **part}, "no rationale"),
            ({**direct_remainder, "applicability": "unknown"}, "unknown rationale"),
            ({**direct_remainder, "id": "global-remaining::unissued"}, "unissued"),
            (
                {
                    **compound_remainder,
                    "parts": [{"id": "verification", **part, "reason": rationale}],
                },
                "wrong part",
            ),
        ):
            supplied = assess([*due, row], "held", (label, remainder_state))
            if remainder_state == "met" and label == "unissued":
                invalid_original = supplied
        assess(
            [*due, direct_remainder, compound_remainder],
            "held",
            ("duplicate remainder spellings", remainder_state),
        )

    for alias_state in (outside, {"state": "unmet"}):
        alias = {**direct, **alias_state}
        assess([*due, alias], "held", "duplicate original")
        if explicit:
            assess(due, "held", "duplicate checkpoint", [*due, alias])
        competing = {
            "id": "global-remaining::delivery",
            "state": state,
            "reason": rationale,
        }
        checkpoint["due_unmet"] += int(alias["state"] == "unmet")
        assess(
            [*due, alias, competing],
            "held",
            "a remainder cannot choose its counterpart",
            [*due, alias],
        )
        checkpoint["due_unmet"] -= int(alias["state"] == "unmet")

    for wider_state in ("met", "not-applicable", "unmet", "unverified", "unknown"):
        wider = {"id": "wider-review", **outside, "state": wider_state}
        expected = "intaken" if wider_state in ("met", "not-applicable") else "held"
        assess([*due, wider], expected, ("wider original", wider_state))

    positive = {"id": "global-remaining::record", "state": "met", "reason": rationale}
    assess([*due, positive], "intaken", "history beside a due negative")
    assess([validation, compound, positive], "held", "history cannot fill a due row")
    if explicit:
        assess(due, "held", "history is never a checkpoint row", [positive, *due[1:]])

    negative = {**positive, "state": state}
    assess([*due, negative], "held", "negative remainder requires a positive due row")
    met_record = {**record, "state": "met"}
    assess(
        [met_record, *due[1:], negative],
        "held",
        "history cannot supply a due negative",
    )

    if outcome == "fail" and issued_reference:
        retained = {**reservation, "original": invalid_original, "selection": None}
        with without_external_calls():
            result = settle(retained, observation_for(retained))
        assert result == {
            "status": "held",
            "reason": "original-intake-unverified",
            "reservation": retained,
        }
        retained = {**retained, "original": retained_original}
        with without_external_calls():
            assert settle(retained, observation_for(retained))["status"] == "settled"

    body["checkpoint_result"] = "pass"
    checkpoint.update(state="met", due_unmet=0, due_unverified=0)
    passing = [met_record, validation, compound]
    passing_scoped = [met_record, validation, direct]
    assess(
        [*passing, positive], "intaken", "historical positive on pass", passing_scoped
    )
    assess(
        [*passing, negative],
        "intaken" if explicit else "held",
        "a compact pass still requires a global pass",
        passing_scoped,
    )
    if explicit:
        delivery_history = {
            "id": "global-remaining::delivery",
            "state": "met",
            "reason": rationale,
        }
        for scoped_delivery in (direct, {"id": "delivery:whole", "state": "met"}):
            scoped_rows = [met_record, validation, scoped_delivery]
            for direct_state in ("unmet", "unverified"):
                direct_negative = {
                    "id": "delivery",
                    "parts": [
                        {"id": "whole", "state": direct_state, "reason": rationale}
                    ],
                }
                assess(
                    [met_record, validation, direct_negative],
                    "intaken",
                    "sole direct negative",
                    scoped_rows,
                )
                assess(
                    [met_record, validation, direct_negative, delivery_history],
                    "intaken",
                    "direct negative with attributed history",
                    scoped_rows,
                )
                for prefixed_state in ("unmet", "unverified"):
                    prefixed_negative = {**delivery_history, "state": prefixed_state}
                    for pair in (
                        (direct_negative, prefixed_negative),
                        (prefixed_negative, direct_negative),
                    ):
                        overlap = assess(
                            [met_record, validation, *pair],
                            "held",
                            (scoped_delivery["state"], direct_state, prefixed_state),
                            scoped_rows,
                        )
        retained = {**reservation, "original": overlap, "selection": None}
        with without_external_calls():
            result = settle(retained, observation_for(retained))
        assert result == {
            "status": "held",
            "reason": "original-intake-unverified",
            "reservation": retained,
        }
        direct_installation = deepcopy(validation)
        direct_installation["parts"][0].update(state="unmet", reason=rationale)
        recovery = {
            "id": "global-remaining::validation",
            "parts": [{"id": "recovery", "state": "unverified", "reason": rationale}],
        }
        assess(
            [met_record, direct_installation, compound, recovery],
            "intaken",
            "negative remainders for distinct parts of one criterion",
            passing_scoped,
        )
    if outcome == "fail" and issued_reference:
        issued["success_criteria"].append("delivery")
        args["context"]["dispatches"] = [deepcopy(issued)]
        with without_external_calls():
            reservation = reserve(**args)["reservation"]
        original = assessment_original(reservation)
        body["assignment"] = json.loads(original["body"])["assignment"]
        assess(
            [*passing, direct],
            "held",
            "one original row cannot identify two issued keys",
            [*passing, direct],
        )


def batch_case(command, *, emitted=False):
    args = reservation_case()
    ctx, req = args["context"], args["request"]
    request_fences = {
        key: value for key, value in req["fences"].items() if key != "item_revision"
    }
    request_fences.update(
        workspace_uuid="00000000-0000-4000-8000-000000000001",
        session_id="00000000-0000-4000-8000-000000000002",
        attempt_id="00000000-0000-4000-8000-000000000003",
    )
    issued = args["assignment"]
    status = issued["procedure"]["native"]
    status["session"]["id"] = request_fences["session_id"]
    status["current"]["attempt"]["attempt_id"] = request_fences["attempt_id"]
    expected, observed = observations(brief_for(issued, request_fences["session_id"]))
    args["instance"].update(expected=expected, observation=observed)
    ctx.update(
        procedure=deepcopy(status),
        dispatches=[deepcopy(issued)],
        mutation_templates=[],
        workspace={"uuid": request_fences["workspace_uuid"]},
    )
    ctx["guidance"]["attempt"] = deepcopy(status["current"]["attempt"])
    if command == "item.record_many":
        ctx["active_items"] = [
            {"item_id": "executor-handoff", "revision": 0, "type": "artifact"},
            {"item_id": "work-summary", "revision": 1, "type": "text"},
        ]
        native_body = {
            "schema": "podway.item-record-many-input/v1",
            **{
                key: value
                for key, value in request_fences.items()
                if key != "item_revision"
            },
            "idempotency_key": req["idempotency_key"],
            "operations": [
                {
                    "item_id": "executor-handoff",
                    "expected_item_revision": 0,
                    "record": {
                        "type": "artifact",
                        "reference": "/captured/executor-handoff.json",
                        "digest": "sha256:" + "a" * 64,
                        "size_bytes": 30,
                        "media_type": "application/json",
                    },
                },
                {
                    "item_id": "work-summary",
                    "expected_item_revision": 1,
                    "record": {
                        "type": "text",
                        "value": "Exact authorized Writer delivery.",
                    },
                },
            ],
        }
        if emitted:
            digest = "sha256:" + "b" * 64
            anchor = {
                "item_id": "check-result",
                "expected_item_revision": 0,
                "record": {
                    "type": "check_result",
                    "operation_id": "run-check",
                    "operation_digest": digest,
                    "input_basis": {
                        "descriptor": "Exact check inputs",
                        "digest": digest,
                    },
                    "executor": {"name": "test-runner", "version": "1"},
                    "outcome": "fail",
                    "summary": "Preserve the observed failure.",
                    "output_digest": digest,
                },
            }
            ctx["active_items"].append(
                {"item_id": "check-result", "revision": 0, "type": "check_result"}
            )
            native_body["operations"].insert(0, anchor)
            request_fences["item_revision"] = 0
            ctx["workspace"] = {}
            ctx["mutation_templates"].append(
                {
                    "command": command,
                    "preconditions": request_fences,
                    "argv": ["podway", "record", "--stdin"],
                    "stdin_template": json.dumps(
                        {
                            **native_body,
                            "idempotency_key": "<idempotency-key>",
                            "operations": [anchor],
                        }
                    ),
                }
            )
        body_argv = ["record", "--stdin"]
    else:
        request_fences["goal_revision"] = 1
        ctx["guidance"]["goal"] = {
            "criteria": [{"criterion_id": "complete-intake", "status": "unassessed"}]
        }
        ctx["mutation_templates"] = [
            {
                "command": "goal.assess_criterion",
                "preconditions": deepcopy(request_fences),
            }
        ]
        native_body = {
            "schema": "podway.criterion-assessment-many-input/v1",
            **request_fences,
            "idempotency_key": req["idempotency_key"],
            "assessments": [
                {
                    "criterion_id": "complete-intake",
                    "status": "satisfied",
                    "reason": "Exact input verified.",
                }
            ],
        }
        body_argv = ["goal", "assess-criteria", "--stdin"]
    req.update(
        command=command,
        fences=request_fences,
        response_mode="successor-observation",
        argv=[
            "podway",
            "--contract-generation",
            "2",
            "--json",
            "--worktree",
            issued["work"]["repository"],
            *body_argv,
            "--with-observation",
        ],
        bytes=json.dumps(native_body, indent=2) + "\n",
    )
    return args


@pytest.mark.parametrize("placement", ["local-correction", "affected-correction"])
def test_slotted_correction_preserves_task204_writer_contract(
    placement, without_external_calls
):
    args = reservation_case(writer=True)
    scoped, context, claim, request = (
        args["assignment"],
        args["context"],
        args["instance"],
        args["request"],
    )
    scoped["checkpoint"] = scoped["procedure"]["node"] = placement
    scoped["work"]["assignment_scope"] = placement
    status = scoped["procedure"]["native"]
    status["current"]["node"].update(
        graph_node_id=placement, node_definition_id=placement
    )
    context["procedure"] = deepcopy(status)
    context["guidance"].update(status["current"])
    target, authority = scoped["target"], scoped["authority"]
    target["procedure_plan"] = {"entrypoint": "epic-squad"}
    target["squad"].update(plan=target.pop("plan"), candidate="sha256:current")
    target["role_execution"] = execution_profile(scoped, "Task Operator", placement)
    expected, actor = observations(brief_for(scoped))
    claim.update(expected=expected, observation=actor)
    grant = authority.pop("writer_grant")
    grant.update(node=placement, assignment_scope=placement, selector=placement)
    invocation = deepcopy(scoped)
    invocation["authority"]["writer_grants"] = [grant]
    authority["effects"] = []
    target.pop("writer_scope")

    def project(source):
        projected = deepcopy(scoped)
        with without_external_calls():
            writer_assignment(
                source,
                projected,
                {"selector": placement},
                {"effects": ["work"]},
                {"descendant": False, "modifying_descendants": []},
                actor,
            )
        return projected

    def check(projected, status):
        with without_external_calls():
            result = reserve(projected, context, claim, request)
        assert result["status"] == status
        return result

    current = project(invocation)
    assert current["authority"]["effects"] == ["work"]
    assert current["target"]["writer_scope"] == {
        "plan": "sha256:plan",
        "paths": ["delivery.txt"],
    }
    context["dispatches"] = [deepcopy(current)]
    original = check(current, "reserved")["reservation"]
    stale = deepcopy(current)
    stale["target"]["squad"]["candidate"] = "sha256:prior"
    check(stale, "held")
    context["procedure"]["session"]["revision"] += 1
    check(current, "held")
    context["procedure"]["session"]["revision"] -= 1

    revoked = {**grant, "active": False}
    context["authority"] = {"writer_grants": [{**revoked, "reference": "unrelated"}]}
    check(current, "reserved")
    context["authority"]["writer_grants"].append(revoked)
    check(current, "held")
    context["pending_operations"] = [original]
    assert check(current, "recover-original")["reservation"] == original
    context["pending_operations"] = []
    context.pop("authority")

    stale = deepcopy(invocation)
    stale["target"]["writer_scope"]["plan"] = "sha256:prior"
    stale["authority"]["writer_grants"][0]["plan"] = "sha256:prior"
    assert project(stale)["authority"]["effects"] == []
    clash = deepcopy(invocation)
    clash["target"]["plan"] = "sha256:conflict"
    assert project(clash)["authority"]["effects"] == []
    current["target"]["writer_scope"]["plan"] = "sha256:prior"
    current["authority"]["writer_grant"]["plan"] = "sha256:prior"
    context["dispatches"] = [deepcopy(current)]
    check(current, "held")


@pytest.mark.parametrize("execution", ["library", "direct", "managed"])
def test_correction_a3_actual_role_boundaries(
    execution, tmp_path, without_external_calls
):
    commands = {"reserve": reserve, "intake": intake, "settle": settle}
    plugin = Path(__file__).resolve().parents[2] / "plugins/aquarium"
    if execution == "direct":
        command = [
            "python3",
            "-I",
            "-S",
            "-B",
            str(plugin / "shared/adaptive_roles.py"),
        ]
    else:
        command = [
            "python3",
            "-I",
            str(plugin / "tools/aquarium-python/runtime.py"),
            "run",
            "shared/adaptive_roles.py",
        ]

    def call(verb, args, status):
        if execution == "library":
            with without_external_calls():
                if status == "invalid-input":
                    with pytest.raises((ValueError, TypeError)):
                        commands[verb](**args)
                    return None
                result = commands[verb](**args)
        else:
            process = subprocess.run(
                [*command, verb],
                cwd=tmp_path,
                input=json.dumps(args),
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            assert (process.returncode, process.stderr) == (
                2 if status == "invalid-input" else 0,
                "",
            )
            assert len(process.stdout.splitlines()) == 1
            result = json.loads(process.stdout)
        assert result["status"] == status
        if status == "invalid-input":
            assert result["message"] and result["details"] == {}
        elif status == "held":
            key = "pending_operations" if verb == "reserve" else "reservation"
            expected = args["context"][key] if verb == "reserve" else args[key]
            assert result[key] == expected
        return result

    plain = reservation_case()
    delivery = call("reserve", plain, "reserved")["reservation"]
    retained = retained_writer_case(correction=True)
    retained_row = call("reserve", retained, "reserved")["reservation"]
    issued = deepcopy(retained)
    issued["context"]["dispatches"] = [deepcopy(issued["assignment"])]
    call("reserve", issued, "reserved")
    for form in (retained, issued):
        no_grant = deepcopy(form)
        no_grant["context"].pop("authority")
        call("reserve", no_grant, "held")
        for field, wrong in (
            ("plan", "other-plan"),
            ("before", "other-before"),
            ("paths", ["other.txt"]),
        ):
            forged = deepcopy(form)
            forged["assignment"]["target"]["writer_scope"][field] = wrong
            call("reserve", forged, "held")
    forged = deepcopy(retained)
    grant = forged["context"]["authority"]["writer_grants"][0]
    grant["scope"]["before"] = grant["before"] = "other-before"
    forged["assignment"]["target"]["writer_scope"]["before"] = "other-before"
    call("reserve", forged, "held")
    forged = deepcopy(retained)
    forged["assignment"]["authority"]["allowed"] = ["Edit an ungranted product"]
    call("reserve", forged, "held")
    for field, wrong in (
        ("reference", ""),
        ("runtime_session", "wrong-runtime"),
        ("attempt", "stale-attempt"),
        ("revision", 18),
        ("descendant", True),
    ):
        forged = deepcopy(retained)
        forged["context"]["authority"]["writer_grants"][0][field] = wrong
        call("reserve", forged, "held")
    unissued = deepcopy(retained)
    unissued["assignment"]["authority"] = unissued["context"]["dispatches"][0][
        "authority"
    ]
    call("reserve", unissued, "held")
    slotted = reservation_case(writer=True)
    for row in (slotted["instance"]["expected"], slotted["instance"]["observation"]):
        row.update(
            public_handle="peer",
            runtime_session="peer-runtime",
            terminal="peer-pane",
            occupant="peer-occupant",
        )
    slotted["assignment"]["authority"]["writer_grant"].update(
        public_handle="peer",
        runtime_session="peer-runtime",
        terminal="peer-pane",
        occupant="peer-occupant",
    )
    slotted["request"].update(reference="peer-request", idempotency_key="peer-key")
    slotted["context"]["dispatches"] = [deepcopy(slotted["assignment"])]
    slotted_row = call("reserve", slotted, "reserved")["reservation"]
    forged = deepcopy(slotted)
    forged["assignment"]["target"]["writer_scope"]["plan"] = "other-plan"
    forged["assignment"]["authority"]["writer_grant"]["plan"] = "other-plan"
    forged["context"]["dispatches"] = [deepcopy(forged["assignment"])]
    call("reserve", forged, "held")
    for requested, other in ((retained, slotted_row), (slotted, retained_row)):
        args = deepcopy(requested)
        args["context"]["pending_operations"] = [other]
        call("reserve", args, "held")

    for malformed in ([], {**retained_row["assignment"], "authority": []}):
        args = deepcopy(slotted)
        args["context"]["pending_operations"] = [
            {**retained_row, "assignment": malformed}
        ]
        call("reserve", args, "invalid-input")
    args = deepcopy(plain)
    args["assignment"]["target"]["procedure_plan"] = []
    call("reserve", args, "invalid-input")
    args = deepcopy(plain)
    args["context"]["pending_operations"] = [
        delivery,
        {
            **delivery,
            "request": {
                **delivery["request"],
                "reference": "conflicting-request",
            },
        },
    ]
    call("reserve", args, "held")

    actual = assessment_case("Task Evaluator")
    author = actual["context"]["original_authors"][0]
    repeated = deepcopy(actual)
    repeated["context"]["original_authors"].append(deepcopy(author))
    call("reserve", repeated, "reserved")
    for authors in (
        [],
        [{**author, "public_handle": "unrelated"}],
        [author, {**author, "runtime_session": "other-runtime"}],
    ):
        args = deepcopy(actual)
        args["context"]["original_authors"] = authors
        call("reserve", args, "held")
    args = deepcopy(actual)
    args["assignment"]["target"]["squad"]["authors"] = []
    args["context"]["dispatches"] = [deepcopy(args["assignment"])]
    call("reserve", args, "held")
    args = deepcopy(actual)
    args["context"]["original_authors"] = [
        {
            **author,
            "route": "herdr",
            "adapter": "herdr-core",
            "endpoint": "herdr-a",
            "terminal": "author-pane",
            "occupant": "expected-occupant",
        },
    ]
    args["context"]["original_authors"].append(
        {**args["context"]["original_authors"][0], "occupant": "different-occupant"}
    )
    call("reserve", args, "held")
    args = deepcopy(actual)
    args["assignment"]["target"]["candidate"] = "sha256:conflict"
    args["context"]["dispatches"] = [args["assignment"]]
    call("reserve", args, "held")

    for args in (actual, assessment_case("Task Operator")):
        reserved = call("reserve", args, "reserved")["reservation"]
        original = assessment_original(reserved)
        intaken = call(
            "intake", {"reservation": reserved, "original": original}, "intaken"
        )
        assert intaken["reservation"]["original"]["body"] == original["body"]
        inputs = {"reservation": reserved}
        thin = {
            key: value for key, value in original.items() if key != "producer_proof"
        }
        call("intake", {**inputs, "original": thin}, "held")
        with_identity = json.loads(original["body"])
        with_identity["native"].update(
            {
                key: value
                for key, value in reserved["instance"].items()
                if key != "route"
            }
        )
        call(
            "intake",
            {**inputs, "original": {**thin, "body": json.dumps(with_identity)}},
            "intaken",
        )
        for field, wrong in (
            ("operation", "different-operation"),
            ("instance", {**original["instance"], "runtime_session": "replacement"}),
            ("observation", {"path": "/unpinned"}),
        ):
            bad_proof = deepcopy(original)
            bad_proof["producer_proof"][field] = wrong
            call("intake", {**inputs, "original": bad_proof}, "held")
        call(
            "intake",
            {**inputs, "original": {**original, "body": original["body"] + "\n"}},
            "held",
        )
        body = json.loads(original["body"])
        body["native"]["runtime_session"] = "contradictory-runtime"
        call(
            "intake",
            {
                **inputs,
                "original": with_producer_proof({**original, "body": json.dumps(body)}),
            },
            "held",
        )
        bad_actor = deepcopy(original)
        bad_actor["instance"].pop("runtime_session")
        call("intake", {"reservation": reserved, "original": bad_actor}, "held")
        malformed = deepcopy(original)
        body = json.loads(malformed["body"])
        body["checkpoint_assessment"]["criteria"].pop()
        malformed["body"] = json.dumps(body)
        call(
            "intake",
            {"reservation": reserved, "original": with_producer_proof(malformed)},
            "held",
        )
        body = json.loads(original["body"])
        body["settlement"] = []
        call(
            "intake",
            {
                "reservation": reserved,
                "original": with_producer_proof({**original, "body": json.dumps(body)}),
            },
            "held",
        )

    affected = assessment_case("Task Evaluator")
    affected["assignment"]["work"]["assignment_scope"] = "affected-result"
    profile = execution_profile(
        affected["assignment"], "Task Evaluator", "affected-result"
    )
    affected["assignment"]["target"]["role_execution"] = profile
    later = "Complete installed Epic Validation."
    issued_later = affected["assignment"]["target"]["member_scope"]["criteria"][0]
    issued_later.update(
        criterion="roadmap-epic-042:whole",
        gates=[{"basis": "EPIC-042 Validation", "clause": later}],
    )
    affected["assignment"]["success_criteria"][0] = issued_later["criterion"]
    expected, observed = observations(brief_for(affected["assignment"]))
    affected["instance"].update(expected=expected, observation=observed)
    affected["context"]["dispatches"] = [deepcopy(affected["assignment"])]
    reserved = call("reserve", affected, "reserved")["reservation"]
    report = assessment_original(reserved)
    original_body = json.loads(report["body"])

    def assess(body, status):
        call(
            "intake",
            {
                "reservation": reserved,
                "original": with_producer_proof({**report, "body": json.dumps(body)}),
            },
            status,
        )

    for result, state in (("fail", "unmet"), ("inconclusive", "unverified")):
        body = deepcopy(original_body)
        body.update(verdict="pass", checkpoint_result=result)
        body["checkpoint_assessment"]["state"] = state
        for row in body["criteria"] + body["checkpoint_assessment"]["criteria"]:
            row["state"] = state
        assess(body, "held")
    assess({**original_body, "verdict": "evidence-needed"}, "held")
    body = deepcopy(original_body)
    body["criteria"][1]["state"] = "unverified"
    body["checkpoint_assessment"]["criteria"][1]["state"] = "unverified"
    assess(body, "intaken")
    assess({**body, "verdict": "evidence-needed"}, "held")
    body = deepcopy(original_body)
    body["checkpoint_result"] = "pass"
    body["checkpoint_assessment"]["state"] = "met"
    for row in body["checkpoint_assessment"]["criteria"]:
        row["state"] = "met"
    assess(body, "held")
    body["criteria"][0]["applicability"] = later
    body["criteria"][1]["applicability"] = later
    assess(body, "held")
    body["criteria"][1]["state"] = "met"
    assess(body, "intaken")
    assess({**body, "verdict": "pass"}, "held")
    body["criteria"][0]["applicability"] = "Future validation remains."
    assess(body, "intaken")
    body["criteria"][0].update(state="unverified", applicability=later)
    body["verdict"] = "evidence-needed"
    assess(body, "intaken")
    assess({**body, "verdict": "rework"}, "held")
    body["criteria"].append(
        {**body["criteria"][0], "id": "global-remaining::roadmap-epic-042:whole"}
    )
    body["criteria"][0]["state"] = "met"
    assess(body, "intaken")
    for summary, part in (("unmet", "met"), ("met", "unmet")):
        body = deepcopy(original_body)
        body["criteria"][0].update(
            state=summary, parts=[{"id": "whole", "state": part}]
        )
        assess(body, "held")

    original = make_original(delivery)
    call(
        "intake",
        {"reservation": {**delivery, "original": []}, "original": original},
        "invalid-input",
    )
    body = json.loads(original["body"])
    body["results"] = [None]
    call(
        "intake",
        {"reservation": delivery, "original": {**original, "body": json.dumps(body)}},
        "held",
    )
    body["results"] = [{"fact": "Original outcome"}]
    call(
        "intake",
        {"reservation": delivery, "original": {**original, "body": json.dumps(body)}},
        "intaken",
    )
    failure = {
        "candidate-state": "no-candidate",
        "original_operation": delivery["request"]["reference"],
        "symptoms": ["The original check failed"],
        "reproduction": ["Exact request"],
        "confirmed_facts": ["No candidate"],
        "attempted_actions": ["Original check"],
        "expected_impact": "Cannot deliver",
        "resumption_conditions": ["A current successful check"],
        "unsettled_operations": [],
        "requested_support": None,
        "unknowns": [],
    }
    operation = delivery["request"]["reference"]
    for result_operation, settled_operation, status in (
        (operation, operation, "intaken"),
        ("unrelated-operation", operation, "held"),
        (operation, "unrelated-operation", "held"),
    ):
        body["results"] = [{**failure, "original_operation": result_operation}]
        body["settlement"]["original_operation"] = settled_operation
        call(
            "intake",
            {
                "reservation": delivery,
                "original": {**original, "body": json.dumps(body)},
            },
            status,
        )
    body = json.loads(original["body"])
    body["settlement"]["modifying_descendants"] = [
        {"reference": "second-child", "settled": False}
    ]
    borrowed = {
        **pin("Original borrowed evidence", "reports/borrowed.json"),
        "creator": "other-owner",
        "consumers_settled": False,
    }
    body["results"][0]["evidence"] = [
        {"path": "/owned-result", "creator": delivery["instance"]["public_handle"]},
        borrowed,
        "opaque-result-id",
    ]
    original["body"] = json.dumps(body)
    intaken = call(
        "intake", {"reservation": delivery, "original": original}, "intaken"
    )["reservation"]
    obs = observation_for(intaken)
    call(
        "settle",
        {"reservation": intaken, "observation": {**obs, "operation": []}},
        "invalid-input",
    )
    call("settle", {"reservation": intaken, "observation": obs}, "held")
    obs["modifying_descendants"].append({"reference": "second-child", "settled": True})
    call("settle", {"reservation": intaken, "observation": obs}, "held")
    obs["outputs"].append({**obs["outputs"][0], "path": "/owned-result"})
    call("settle", {"reservation": intaken, "observation": obs}, "held")
    borrowed_disposition = {
        **obs["outputs"][0],
        **borrowed,
        "path": "/repository/reports/./work/../borrowed.json",
        "consumers_settled": True,
    }
    for update in (
        {"creator": delivery["instance"]["public_handle"]},
        {"sha256": "sha256:" + "0" * 64},
        {"consumers_settled": False},
        {"disposition": "removed"},
        {"path": "/external/reports/borrowed.json"},
    ):
        call(
            "settle",
            {
                "reservation": intaken,
                "observation": {
                    **obs,
                    "outputs": [*obs["outputs"], {**borrowed_disposition, **update}],
                },
            },
            "held",
        )
    obs["outputs"].append(borrowed_disposition)
    call("settle", {"reservation": intaken, "observation": obs}, "settled")
    for field in ("creator", "sha256"):
        incomplete = deepcopy(body)
        incomplete["results"][0]["evidence"][1].pop(field)
        intaken = call(
            "intake",
            {
                "reservation": delivery,
                "original": {**original, "body": json.dumps(incomplete)},
            },
            "intaken",
        )["reservation"]
        call("settle", {"reservation": intaken, "observation": obs}, "held")

    for command_id, emitted in (
        ("item.record_many", False),
        ("item.record_many", True),
        ("goal.assess_criteria", False),
    ):
        args = batch_case(command_id, emitted=emitted)
        result = call("reserve", args, "reserved")
        assert result["reservation"]["request"]["bytes"] == args["request"]["bytes"]
        stale = deepcopy(args)
        body = json.loads(stale["request"]["bytes"])
        body["attempt_id"] = "prior-attempt"
        stale["request"]["bytes"] = json.dumps(body)
        call("reserve", stale, "held")
        stale = deepcopy(args)
        stale["request"]["argv"].pop()
        call("reserve", stale, "held")
        for old, new in (("2", "1"), ("/repository", "/other"), ("--json", "--quiet")):
            stale = deepcopy(args)
            stale["request"]["argv"][stale["request"]["argv"].index(old)] = new
            call("reserve", stale, "held")
        for flag in ("--if-session-id", "--idempotency-key", "--unsupported"):
            stale = deepcopy(args)
            stale["request"]["argv"] += [flag, "value"]
            call("reserve", stale, "held")
        stale = deepcopy(args)
        stale["context"]["workspace"] = {"uuid": "00000000-0000-4000-8000-000000000004"}
        call("reserve", stale, "held")
        malformed = deepcopy(args)
        malformed["request"]["bytes"] = malformed["request"]["bytes"].replace(
            '"schema":', '"schema": "duplicate", "schema":'
        )
        call("reserve", malformed, "held")
        if command_id == "item.record_many":
            row_key = "operations"
            bad_rows = [
                {"extra": 1},
                {"expected_item_revision": True},
                {"record": {"type": "text", "value": 23}},
                {"record": {"type": "text", "value": "summary", "extra": 1}},
                {"clear": True},
                {"record": None},
            ]
        else:
            row_key = "assessments"
            bad_rows = [
                {"status": "green"},
                {"reason": " "},
                {"extra": 1},
                {"items": None},
                {"evidence": ["not-resolved"]},
                {"status": "not_applicable", "items": ["note"]},
            ]
        body = json.loads(args["request"]["bytes"])
        for update in bad_rows:
            invalid = deepcopy(body)
            invalid[row_key][-1].update(update)
            call(
                "reserve",
                {**args, "request": {**args["request"], "bytes": json.dumps(invalid)}},
                "held",
            )
        invalid = {**body, "unknown": 1}
        call(
            "reserve",
            {**args, "request": {**args["request"], "bytes": json.dumps(invalid)}},
            "held",
        )
        if command_id == "item.record_many":
            choice = deepcopy(args)
            choice["context"]["active_items"].append(
                {
                    "item_id": "evaluator-verdict",
                    "revision": 0,
                    "type": "choice",
                    "constraints": {
                        "choices": ["pass", "rework", "evidence-needed"],
                        "choices_total": 3,
                        "choices_truncated": False,
                    },
                }
            )
            transmitted = deepcopy(body)
            record = {"type": "choice", "value": "rework"}
            transmitted["operations"].append(
                {
                    "item_id": "evaluator-verdict",
                    "expected_item_revision": 0,
                    "record": record,
                }
            )
            choice["request"]["bytes"] = json.dumps(transmitted)
            call("reserve", choice, "reserved")
            stale = deepcopy(choice)
            stale["context"]["active_items"][-1]["constraints"]["choices_truncated"] = (
                True
            )
            call("reserve", stale, "held")
            stale = deepcopy(choice)
            stale["context"]["active_items"].pop()
            call("reserve", stale, "held")
            record["value"] = "unsupported-verdict"
            choice["request"]["bytes"] = json.dumps(transmitted)
            call("reserve", choice, "held")
        if command_id == "item.record_many" and not emitted:
            body[row_key][-1].pop("record")
            body[row_key][-1]["clear"] = True
            call(
                "reserve",
                {**args, "request": {**args["request"], "bytes": json.dumps(body)}},
                "reserved",
            )
            body[row_key][-1]["clear"] = False
            call(
                "reserve",
                {**args, "request": {**args["request"], "bytes": json.dumps(body)}},
                "held",
            )
            body[row_key][-1] = {
                "item_id": "work-summary",
                "expected_item_revision": 1,
                "record": {"type": "integer", "value": -(2**63)},
            }
            args["context"]["active_items"][-1]["type"] = "integer"
            for value, status in (
                (-(2**63), "reserved"),
                (True, "held"),
                (2**63, "held"),
                (1.0, "held"),
            ):
                body[row_key][-1]["record"]["value"] = value
                call(
                    "reserve",
                    {**args, "request": {**args["request"], "bytes": json.dumps(body)}},
                    status,
                )
        if emitted:
            stale = deepcopy(args)
            transmitted = json.loads(stale["request"]["bytes"])
            transmitted["operations"][0]["expected_item_revision"] = 1
            stale["context"]["active_items"][-1]["revision"] = 1
            stale["request"]["bytes"] = json.dumps(transmitted)
            call("reserve", stale, "held")
            stale = deepcopy(args)
            del stale["context"]["mutation_templates"][0]["stdin_template"]
            call("reserve", stale, "held")
            stale = deepcopy(args)
            body["operations"][0]["record"]["operation_digest"] = "sha256:" + "c" * 64
            stale["request"]["bytes"] = json.dumps(body)
            call("reserve", stale, "held")
        if command_id == "goal.assess_criteria":
            body["assessments"][0].update(
                status="unsatisfied", evidence=["work"], items=["note"]
            )
            args["context"]["guidance"]["references"] = [
                {"source_graph_node_id": "work", "state": "resolved"}
            ]
            args["context"]["active_items"] = [
                {"item_id": "note", "value": {"type": "text", "value": "Original"}}
            ]
            args["request"]["bytes"] = json.dumps(body)
            args["request"]["argv"].remove("--with-observation")
            args["request"]["response_mode"] = "plain"
            call("reserve", args, "reserved")
            stale = deepcopy(args)
            stale["context"]["guidance"]["goal"]["revision"] = 2
            call("reserve", stale, "held")
            stale = deepcopy(args)
            stale["context"]["guidance"]["goal"]["assessment_mode"] = "applicability"
            call("reserve", stale, "held")
            args["context"]["guidance"]["goal"]["criteria"][0]["status"] = "satisfied"
            call("reserve", args, "held")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "node,role,duty",
    [
        ("epic-check-plan", "Task Operator", "verification"),
        ("epic-record-check", "Task Operator", "verification"),
        ("epic-check-support", "Support Operator", "factual-support"),
    ],
)
def test_handler_epic_role_scope_and_anchor(node, role, duty, archived_assets):
    from adaptive_definitions import definition_id

    ASSETS = archived_assets
    from adaptive_roles import _work_scope

    binding = json.loads(
        (ASSETS / "adaptive/reusable/epic-handler-validation.binding.json").read_bytes()
    )
    work = {
        "repository": "/fixture",
        "workflow_owner": "aquarium:epic-handler",
        "epic": "EPIC-FIXTURE",
        "task": None,
        "assignment_scope": node,
        "display_role": role,
    }
    assignment = {
        "checkpoint": node,
        "role": "executor",
        "work": work,
        "target": {
            "procedure_plan": {"family": "validation", "entrypoint": "epic-handler"},
            "role_duty": duty,
        },
        "procedure": {
            "node": node,
            "binding": binding["procedure"],
            "bundle_id": definition_id(binding),
            "native": {
                "session": {"id": "current-session"},
                "procedure": binding["procedure"],
                "goal_revision": 1,
                "current": {
                    "node": {"graph_node_id": node, "node_type": "action"},
                    "attempt": {"attempt_id": "current-attempt"},
                },
            },
        },
    }
    scope = _work_scope(assignment)
    assert scope == {
        "repository": "/fixture",
        "workflow_owner": "aquarium:epic-handler",
        "epic": "EPIC-FIXTURE",
        "bundle_id": definition_id(binding),
        "assignment_scope": node,
    }
    assignment["procedure"]["bundle_id"] = "foreign"
    assert _work_scope(assignment)["task"] is None
    assignment["procedure"]["bundle_id"] = definition_id(binding)
    assignment["target"]["procedure_plan"]["family"] = "goal"
    assert _work_scope(assignment)["task"] is None


def channel_role_case(*, route="herdr", linked_review=None, adapter="herdr-core"):
    from test_adaptive_channel_unit import added, runtime_for

    state = added()
    case = reservation_case(route, adapter=adapter)
    actor = reserve(**case)["reservation"]["instance"]
    if route == "herdr":
        state["channel"]["participants"]["worker-1"]["runtime"] = runtime_for(actor)
    case["context"].update(
        channel_invocation=state["invocation"],
        channel_delivery={"channel": state["channel"], "handle": "worker-1"},
    )
    if linked_review is not None:
        assignment = case["assignment"]
        work = assignment["work"]
        assignment["authority"]["review"] = {"route": "herdr"}
        assignment["target"]["candidate"] = "exact-review-head"
        linked_review.update(
            route="herdr",
            ordinal=2,
            session="workflow-1",
            attempt="attempt-1",
            scope={
                "work": {
                    k: work[k] for k in ("repository", "workflow_owner", "epic", "task")
                },
                "goal_revision": 1,
                "candidate": "exact-review-head",
            },
        )
        assignment["target"]["linked_review"] = deepcopy(linked_review)
        case["context"]["dispatch"] = assignment
        case["context"]["channel_delivery"]["linked_review"] = linked_review
    return state, case


def original_channel_report(
    state, reservation, original=None, *, seq=17, kind="final-result"
):
    from test_adaptive_channel_unit import (
        upstream_decision,
        upstream_message,
        upstream_page,
        upstream_pin,
        upstream_readback,
    )

    original = make_original(reservation) if original is None else original
    row = upstream_message(original["body"], seq=seq)
    observation = {
        "channel": state["channel"],
        "messages_observation": upstream_page(state, row),
        "seq": seq,
        "body_readback": upstream_readback(state["channel"], row),
        "assignment_evidence": {
            **upstream_pin(state["channel"], row),
            "operation_ref": reservation["request"]["reference"],
            "assignment": reservation["assignment"],
            "evidence": "existing role handoff links this message",
        },
        "decision": upstream_decision(reservation, state["channel"], row, kind),
    }
    return {**original, "channel_observation": observation}


def channel_settlement(state, reservation, *, already=False):
    from test_adaptive_channel_unit import plan, response

    original = reservation["original"]["channel_observation"]
    intaken = intake(reservation, reservation["original"], reservation.get("selection"))
    ack = plan(
        "ack",
        state=state,
        items=[
            {
                **original,
                "intake_evidence": intaken["intake_evidence"],
            }
        ],
    )["operation"]
    seq = original["seq"]
    return {
        **observation_for(reservation),
        "channel_handling": {
            "channel": state["channel"],
            "operation": ack,
            "decision": original["decision"],
            "observation": response(
                ack,
                {
                    "handled": [] if already else [seq],
                    "alreadyHandled": [seq] if already else [],
                    "note": None,
                },
            ),
        },
    }


@pytest.mark.parametrize(
    "route,contract,condition,expected",
    [
        ("herdr", "channel", "no-delivery", "channel-delivery-required"),
        ("herdr", "channel", "closed", "channel-delivery-unverified"),
        ("herdr", "channel", "missing", "channel-delivery-unverified"),
        ("herdr", "retained", "open", "channel-delivery-inapplicable"),
        ("native", "channel", "open", "channel-delivery-inapplicable"),
        ("herdr", "channel", "no-invocation", "channel-invocation-unverified"),
    ],
)
def test_channel_reservation_requires_admitted_open_herdr_delivery(
    route, contract, condition, expected
):
    state, case = channel_role_case(route=route)
    case["context"]["channel_invocation"]["contract"] = contract
    if condition in ("closed", "missing"):
        state["channel"]["state"] = condition
    elif condition == "no-delivery":
        del case["context"]["channel_delivery"]
    elif condition == "no-invocation":
        del case["context"]["channel_invocation"]
    assert reserve(**case)["reason"] == expected


def test_channel_reservation_drains_after_close_and_still_checks_work_settlement(
    without_external_calls,
):
    state, case = channel_role_case()
    reservation = reserve(**case)["reservation"]
    state["channel"]["state"] = "closed"
    case["context"]["pending_operations"] = [reservation]
    assert reserve(**case) == {"status": "recover-original", "reservation": reservation}
    original = original_channel_report(state, reservation)
    with without_external_calls():
        result = intake(reservation, original)
    assert result["status"] == "intaken"
    reservation = result["reservation"]
    assert intake(reservation, original) == result
    assert (
        settle(reservation, observation_for(reservation))["reason"]
        == "channel-handling-unverified"
    )
    observed = channel_settlement(state, reservation, already=True)
    assert settle(reservation, observed)["reason"] == "channel-handling-unverified"
    delivery = observed["channel_handling"]
    delivery["observation"]["first_handling"] = [
        {
            "decision": {**delivery["decision"], "kind": "support-request"},
            "evidence": "wrong original decision",
        },
    ]
    assert settle(reservation, observed)["reason"] == "channel-handling-unverified"
    delivery["observation"]["first_handling"][0] = {
        "decision": delivery["decision"],
        "evidence": "original final ack",
    }
    with without_external_calls():
        assert settle(reservation, observed)["status"] == "settled"
    altered = deepcopy(observed)
    altered_handling = altered["channel_handling"]
    altered_handling["operation"]["subject"]["items"][0]["intake_evidence"][
        "evidence"
    ] = "different intake proof"
    assert settle(reservation, altered)["reason"] == "channel-handling-unverified"
    assert (
        settle(
            reservation,
            {
                **observed,
                "modifying_descendants": [
                    {"reference": "write-child", "settled": False}
                ],
            },
        )["reason"]
        == "modifying-descendants-unsettled"
    )
    assert (
        settle(reservation, {**observed, "outputs": []})["reason"]
        == "owned-outputs-unsettled"
    )
    for key in ("attempt", "candidate", "scope"):
        changed = deepcopy(original)
        changed["channel_observation"]["decision"][key] = "other"
        assert intake(reservation, changed)["status"] == "held"
    assert (
        intake(reservation, original_channel_report(state, reservation, seq=18))[
            "reason"
        ]
        == "channel-original-conflict"
    )


def test_acknowledged_support_report_retains_original_assignment():
    from test_adaptive_channel_unit import observe, plan, response

    state, case = channel_role_case()
    reservation = reserve(**case)["reservation"]
    original = make_original(reservation)
    raw = json.loads(original["body"])
    raw["results"][0].update(requested_support="Reproduce the observed failure")
    original["body"] = json.dumps(raw)
    original = original_channel_report(
        state, reservation, original, kind="support-request"
    )
    channel_observation = original["channel_observation"]
    intent = plan("ack", state=state, items=[channel_observation])
    assert (
        observe(
            intent,
            response(
                intent["operation"],
                {
                    "handled": [17],
                    "alreadyHandled": [],
                    "note": None,
                },
            ),
        )["status"]
        == "acknowledged"
    )
    result = intake(reservation, original)
    assert result == {
        "status": "held",
        "reason": "channel-final-result-unverified",
        "reservation": reservation,
    }
    assert settle(reservation, observation_for(reservation))["status"] == "held"


def test_linked_review_recovers_same_message_and_preserves_markdown_proof(
    without_external_calls,
):
    from test_adaptive_channel_unit import plan

    review = {
        "operation": "review-op-9",
        "target": {"revision": "exact-review-head"},
        "expected_children": {
            "code": "code reviewer",
            "requirements": "requirements reviewer",
        },
    }
    state, case = channel_role_case(linked_review=review)
    reservation = reserve(**case)["reservation"]
    assert reservation["channel_delivery"]["linked_review"] == review
    body = "# Result\n\nChecks passed.\n"
    original = with_producer_proof(
        {
            **make_original(reservation),
            "media_type": "text/markdown",
            "body": body,
            "assignment": reservation["assignment"],
        }
    )
    original = original_channel_report(state, reservation, original)
    held = intake(reservation, original)
    assert held["review_recovery"] == {
        "state": "pending",
        "missing": ["code", "requirements"],
    }
    retained = held["reservation"]
    assert (
        retained["channel_intake"]["body"] == body
        and retained["channel_intake"]["seq"] == 17
    )
    assert "original" not in retained
    observation = original["channel_observation"]
    assert "intake_evidence" not in held
    assert (
        plan("ack", state=state, items=[{**observation, "intake_evidence": held}])[
            "status"
        ]
        == "held"
    )
    child = {
        "seat": "code",
        "handle": "native-child-1",
        "role": "code reviewer",
        "status": "complete",
        "operation": review["operation"],
        "target": review["target"],
        "report": "Native report.",
        "evidence": "correlated child report",
    }
    second = {
        **child,
        "seat": "requirements",
        "handle": "native-child-2",
        "role": "requirements reviewer",
        "report": None,
        "native_reference": "native-report-2",
        "readable": False,
    }
    observation["review_children"] = [child, second]
    assert intake(retained, original)["review_recovery"]["missing"] == ["requirements"]
    observation["review_recovery"] = {
        "state": "unavailable",
        "operation": review["operation"],
        "target": review["target"],
        "missing": ["requirements"],
        "evidence": "same reviewer cannot recover the native child",
    }
    unavailable = intake(retained, original)
    assert unavailable["review_recovery"]["state"] == "unavailable"
    assert "original" not in unavailable["reservation"]
    del observation["review_recovery"]
    second["readable"] = True
    second["operation"] = "other-review"
    assert intake(retained, original)["status"] == "held"
    second["operation"] = review["operation"]
    second["target"] = {"revision": "other"}
    assert intake(retained, original)["status"] == "held"
    second["target"] = review["target"]
    with without_external_calls():
        done = intake(retained, original)
    assert done["status"] == "intaken" and done["reservation"]["original"] == original
    assert (
        plan(
            "ack",
            state=state,
            items=[{**observation, "intake_evidence": done["intake_evidence"]}],
        )["status"]
        == "intent"
    )


def test_t232_core_linked_squad_review_recovers_and_acknowledges_original():
    review = {
        "operation": "core-review-op",
        "target": {"revision": "exact-review-head"},
        "expected_children": {"code": "code reviewer"},
    }
    state, case = channel_role_case(linked_review=review, adapter="herdr-core")
    reserved = reserve(**case)
    assert reserved["status"] == "reserved", reserved
    reservation = reserved["reservation"]
    actor = reservation["instance"]
    assert actor == herdr_actor("herdr-core")

    body = "# Core review\n\nOriginal Channel result.\n"
    original = with_producer_proof(
        {
            **make_original(reservation),
            "media_type": "text/markdown",
            "body": body,
            "assignment": reservation["assignment"],
        }
    )
    seq = 29
    original = original_channel_report(state, reservation, original, seq=seq)
    held = intake(reservation, original)
    assert held["reason"] == "review-children-pending"
    assert held["review_recovery"]["missing"] == ["code"]
    assert "intake_evidence" not in held
    retained = held["reservation"]
    captured = retained["channel_intake"]
    assert (captured["body"], captured["seq"]) == (body, seq)
    case["context"]["pending_operations"] = [retained]
    assert reserve(**case) == {"status": "recover-original", "reservation": retained}

    original["channel_observation"]["review_children"] = [
        {
            "seat": "code",
            "handle": "core-code-child",
            "role": "code reviewer",
            "status": "complete",
            "operation": review["operation"],
            "target": review["target"],
            "native_reference": "core-child-readback",
            "readable": True,
            "evidence": "Child report recovered on the original Core operation",
        }
    ]
    changed = original_channel_report(state, reservation, original, seq=seq + 1)
    assert intake(retained, changed)["reason"] == "channel-original-conflict"
    admitted = intake(retained, original)
    assert admitted["status"] == "intaken", admitted
    assert admitted["intake_evidence"]["seq"] == seq
    intaken = admitted["reservation"]
    assert intaken["channel_intake"] == captured
    assert settle(intaken, observation_for(intaken))["reason"] == (
        "channel-handling-unverified"
    )
    settlement = channel_settlement(state, intaken)
    settlement["outputs"] = []
    settled = settle(intaken, settlement)
    assert settled["status"] == "settled", settled
    assert settled["reservation"]["instance"] == actor
    assert settled["reservation"]["channel_intake"] == captured
    assert settled["reservation"]["original"] == original


@pytest.mark.parametrize(
    "fault", ["operation", "ordinal", "route", "target", "work", "scope", "attempt"]
)
def test_linked_review_rejects_previous_brief_and_its_child(fault):
    from adaptive_channel import correlate_sender

    review = {
        "operation": "current-review",
        "target": {"revision": "exact-review-head"},
        "expected_children": {"code": "code reviewer"},
    }
    state, case = channel_role_case(linked_review=review)
    reservation = reserve(**case)["reservation"]
    earlier = deepcopy(review)
    if fault == "work":
        earlier["scope"]["work"]["task"] = "TASK-FOREIGN"
    elif fault == "scope":
        earlier["scope"]["goal_revision"] = 0
    else:
        earlier[fault] = 1 if fault == "ordinal" else "previous"
    case["context"]["channel_delivery"]["linked_review"] = earlier
    assert reserve(**case)["reason"] == "channel-delivery-unverified"

    original = original_channel_report(state, reservation)
    original["channel_observation"]["review_children"] = [
        {
            "seat": "code",
            "role": "code reviewer",
            "handle": "previous-child",
            "operation": earlier["operation"],
            "target": earlier["target"],
            "status": "complete",
            "evidence": "Read the previous child's output",
            "report": "Previous review passed",
        }
    ]
    reservation["channel_delivery"]["linked_review"] = earlier
    assert intake(reservation, original)["reason"] == "linked-review-mismatch"
    assert (
        correlate_sender(
            channel=state["channel"],
            reservation=reservation,
            receipt={
                "channel_id": state["channel"]["id"],
                "from": "worker-1",
                "seq": 17,
            },
        )["reason"]
        == "linked-review-mismatch"
    )


@pytest.mark.parametrize(
    "field,prior",
    [
        ("candidate", "prior-head"),
        ("revision", "prior-head"),
        ("commit", "prior-head"),
        ("head", "prior-head"),
        ("range", "current-base..prior-head"),
        ("base", "prior-base"),
        ("paths", ["prior.md"]),
        ("work", {"task": "TASK-PRIOR"}),
    ],
)
def test_linked_review_rejects_prior_target_inside_matching_brief(field, prior):
    declared = {
        "candidate": "exact-review-head",
        "head": "exact-review-head",
        "base": "current-base",
        "range": "current-base..exact-review-head",
        "paths": ["current.md"],
    }
    review = {
        "operation": "current-review",
        "target": {
            **declared,
            "commit": "exact-review-head",
            "revision": "exact-review-head",
        },
        "expected_children": {"code": "code reviewer"},
    }
    state, case = channel_role_case(linked_review=review)
    target = case["assignment"]["target"]
    target.update(declared)
    review["target"]["work"] = review["scope"]["work"]
    target["linked_review"] = deepcopy(review)
    result = reserve(**case)
    assert result["status"] == "reserved"

    review["target"][field] = prior
    target["linked_review"] = deepcopy(review)
    assert reserve(**case)["reason"] == "channel-delivery-unverified"
    stale = result["reservation"]
    stale["assignment"]["target"]["linked_review"] = deepcopy(review)
    stale["channel_delivery"]["linked_review"] = deepcopy(review)
    original = original_channel_report(state, stale)
    original["channel_observation"]["review_children"] = [
        {
            "seat": "code",
            "role": "code reviewer",
            "handle": "prior-child",
            "operation": review["operation"],
            "target": review["target"],
            "status": "complete",
            "evidence": "Observed original child",
            "report": "Prior review passed",
        }
    ]
    assert intake(stale, original)["reason"] == "linked-review-mismatch"


@pytest.mark.parametrize("after", ["Edited Epic plan\n", "Changed\n"])
def test_channel_role_rechecks_approved_plan_bytes_at_reserve_and_intake(
    tmp_path, after
):
    from test_adaptive_channel_unit import plan

    state, case = channel_role_case()
    issued = case["assignment"]
    issued["work"]["repository"] = str(tmp_path)
    approved = "Pinned Epic plan\n"
    path = tmp_path / "plan.md"
    path.write_text(approved)
    issued["target"]["plan"] = pin(approved, path.name)
    case["context"].update(repository=str(tmp_path), dispatch=deepcopy(issued))
    expected, observed = observations(brief_for(issued))
    case["instance"].update(expected=expected, observation=observed)
    result = reserve(**case)
    assert result["status"] == "reserved"
    reservation = result["reservation"]
    original = original_channel_report(state, reservation)
    intaken = intake(reservation, original)
    assert intaken["status"] == "intaken"
    without_root = {
        key: value for key, value in reservation.items() if key != "repository"
    }
    assert intake(without_root, original)["reason"] == "approved-plan-unverified"
    assert intake(without_root, original, repository=tmp_path)["status"] == "intaken"
    item = {
        **original["channel_observation"],
        "intake_evidence": intaken["intake_evidence"],
    }
    assert plan("ack", state=state, items=[item])["status"] == "intent"

    path.write_text(after)
    assert reserve(**case)["reason"] == "approved-plan-unverified"
    assert intake(reservation, original)["reason"] == "approved-plan-unverified"
    case["context"].update(repository=None, pending_operations=[reservation])
    assert reserve(**case)["reason"] == "approved-plan-unverified"
    assert (
        intake(without_root, original, repository=tmp_path)["reason"]
        == "approved-plan-unverified"
    )


def test_role_requires_repository_for_a_file_backed_plan(
    without_external_calls,
):
    case = reservation_case("native")
    assignment = case["assignment"]
    raw = b"Approved Epic plan\n"
    pin = {
        "path": "plan.md",
        "sha256": "sha256:" + sha256(raw).hexdigest(),
        "bytes": len(raw),
    }
    assignment["target"]["plan"] = pin
    case["context"]["dispatch"] = deepcopy(assignment)
    with without_external_calls():
        reserved = reserve(**case)
        assert reserved["status"] == "held"
        assert reserved["reason"] == "approved-plan-unverified"
        assignment["target"]["plan"] = {**pin, "sha256": "sha256:" + "0" * 64}
        assert reserve(**case)["reason"] == "current-worker-assignment-unverified"
        assignment["target"]["plan"] = {**pin, "bytes": True}
        with pytest.raises(ValueError, match="exact file pin"):
            reserve(**case)


@pytest.mark.parametrize("same_sequence", [True, False])
def test_earlier_markdown_message_cannot_use_current_assignment_evidence(same_sequence):
    state, case = channel_role_case()
    reservation = reserve(**case)["reservation"]

    def markdown(body, seq):
        original = with_producer_proof(
            {
                **make_original(reservation),
                "media_type": "text/markdown",
                "body": body,
                "assignment": reservation["assignment"],
            }
        )
        return original_channel_report(state, reservation, original, seq=seq)

    current = markdown("# Current result\n", 18)
    assert intake(reservation, current)["status"] == "intaken"
    # Even with the current envelope and producer proof, the original message's
    # bytes and sequence must match the current assignment evidence.
    earlier = markdown("# Previous attempt result\n", 18 if same_sequence else 17)
    earlier["channel_observation"]["assignment_evidence"] = current[
        "channel_observation"
    ]["assignment_evidence"]
    result = intake(reservation, earlier)
    assert result == {
        "status": "held",
        "reason": "assignment-mismatch",
        "reservation": reservation,
    }


def test_channel_role_direct_isolated_cli_matches_library():
    plugin = Path(__file__).resolve().parents[2] / "plugins/aquarium"
    state, case = channel_role_case()
    reservation = reserve(**case)["reservation"]
    original = original_channel_report(state, reservation)
    intaken = intake(reservation, original)["reservation"]
    observed = channel_settlement(state, intaken)
    for command, function, inputs in (
        ("reserve", reserve, case),
        ("intake", intake, {"reservation": reservation, "original": original}),
        ("settle", settle, {"reservation": intaken, "observation": observed}),
    ):
        run = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-B",
                str(plugin / "shared/adaptive_roles.py"),
                command,
            ],
            input=json.dumps(inputs),
            text=True,
            capture_output=True,
            check=True,
            timeout=10,
        )
        assert run.stderr == ""
        assert json.loads(run.stdout) == function(**inputs)


@pytest.mark.parametrize("owner", ["epic-handler", "epic-squad"])
def test_task211_task_null_validation_seat_rejects_foreign_owner_or_duty(owner):
    from adaptive_admission import installed_package
    from adaptive_definitions import definition_id
    from adaptive_roles import _handler_epic_worker

    node = "epic-check-support"
    binding = installed_package(
        f"adaptive/reusable/{owner}-validation.yaml", generation=2
    )["binding"]
    slot = binding["nodes"][node]["role_slots"][0]
    subject = {
        "role": "executor",
        "checkpoint": node,
        "work": {
            "workflow_owner": f"aquarium:{owner}",
            "task": None,
            "display_role": slot["role"],
            "assignment_scope": slot["scope"],
        },
        "target": {
            "procedure_plan": {"entrypoint": owner, "family": "validation"},
            "role_duty": slot["duty"],
        },
        "procedure": {
            "node": node,
            "binding": binding["procedure"],
            "bundle_id": definition_id(binding),
            "native": {
                "session": {"id": "original"},
                "goal_revision": 1,
                "procedure": {
                    key: binding["procedure"][key]
                    for key in ("id", "version", "digest")
                },
                "current": {
                    "node": {"graph_node_id": node, "node_type": "action"},
                    "attempt": {"attempt_id": "actual-attempt"},
                },
            },
        },
        "authority": {"effects": []},
    }
    assert _handler_epic_worker(subject)
    wrong = deepcopy(subject)
    wrong["target"]["role_duty"] = "delivery"
    assert not _handler_epic_worker(wrong)
    wrong = deepcopy(subject)
    wrong["work"]["assignment_scope"] = "other"
    assert not _handler_epic_worker(wrong)
    wrong = deepcopy(subject)
    wrong["work"]["workflow_owner"] = "aquarium:foreign"
    assert not _handler_epic_worker(wrong)


@pytest.mark.parametrize("route", ["native", "herdr"])
def test_task211_squad_compact_investigation_stays_read_only(route):
    from adaptive_admission import installed_package
    from adaptive_definitions import definition_id
    from adaptive_roles import native_role_report_instructions

    binding = installed_package("adaptive/reusable/epic-squad-goal.yaml", generation=2)[
        "binding"
    ]
    worker = assignment(scope="task-investigation")
    worker["role"] = "executor"
    worker["work"]["workflow_owner"] = "aquarium:epic-squad"
    worker["checkpoint"] = "task-investigate"
    worker["target"]["procedure_plan"] = {"entrypoint": "epic-squad", "family": "goal"}
    worker["target"]["role_execution"] = {"route": route}
    worker["target"]["role_duty"] = "investigation"
    worker["authority"]["effects"] = []
    worker["procedure"] = {
        "node": worker["checkpoint"],
        "binding": binding["procedure"],
        "bundle_id": definition_id(binding),
        "native": {"procedure": binding["procedure"]},
    }
    assert native_role_report_instructions(worker)
    worker["authority"]["effects"] = ["work"]
    assert native_role_report_instructions(worker) == ""
    worker["authority"]["effects"] = []
    worker["procedure"]["bundle_id"] = "foreign"
    assert native_role_report_instructions(worker) == ""


def packaged_squad_channel_case(role="Task Operator"):
    from adaptive_admission import installed_package
    from adaptive_definitions import definition_id
    from test_adaptive_channel_unit import added, runtime_for

    args = reservation_case("herdr")
    issued = args["assignment"]
    evaluator = role == "Epic Evaluator"
    node = "task-epic-contribution" if evaluator else "task-investigate"
    binding = installed_package("adaptive/reusable/epic-squad-goal.yaml", generation=2)[
        "binding"
    ]
    slot = binding["nodes"][node]["role_slots"][0]
    status = issued["procedure"]["native"]
    status["procedure"] = {
        key: binding["procedure"][key] for key in ("id", "version", "digest")
    }
    status["current"]["node"].update(graph_node_id=node, node_definition_id=node)
    issued.update(checkpoint=node, role="evaluator" if evaluator else "executor")
    issued["procedure"].update(
        node=node, binding=binding["procedure"], bundle_id=definition_id(binding)
    )
    issued["work"].update(display_role=role, assignment_scope=slot["scope"])
    issued["target"].update(
        candidate="approved-target",
        procedure_plan={"entrypoint": "epic-squad", "family": "goal"},
        role_duty=slot["duty"],
    )
    profiles = issued["target"]["squad"].setdefault("profiles", {})
    profiles[role] = HERDR
    issued["target"]["role_execution"] = execution_profile(issued, role, slot["scope"])
    expected, observed = observations(brief_for(issued))
    args["instance"].update(expected=expected, observation=observed)
    state = added()
    participants = state["channel"]["participants"]
    participants["worker-1"]["runtime"] = runtime_for(observed)
    participants["judge-1"] = {**participants["worker-1"], "role": "judge"}
    args["context"].update(
        role=issued["role"],
        procedure=deepcopy(status),
        guidance={
            **status["current"],
            "revision": 19,
            "procedure_digest": status["procedure"]["digest"],
        },
        dispatches=[deepcopy(issued)],
        native={
            "squad_channel": {
                "invocation": state["invocation"],
                "channel": state["channel"],
            }
        },
        channel_invocation=state["invocation"],
        original_authors=[
            {
                "route": "native",
                "public_handle": "author",
                "runtime_session": "author-session",
            }
        ],
    )
    return state, args


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        ("pending", "channel-operation-unsettled"),
        ("invocation-absent", "channel-invocation-required"),
        ("invocation-invalid", "channel-invocation-unverified"),
        ("invocation-mismatch", "channel-invocation-unverified"),
        ("channel-absent", "channel-delivery-required"),
        ("ambiguous-worker", "channel-delivery-required"),
        ("foreign-delivery", "channel-delivery-unverified"),
        ("closed", "channel-delivery-unverified"),
    ],
)
def test_packaged_squad_channel_reserve_holds_on_unverified_delivery(fault, reason):
    state, args = packaged_squad_channel_case()
    context = args["context"]
    if fault == "pending":
        context["native"]["squad_channel_pending"] = {"operation": "original"}
    elif fault == "invocation-absent":
        del context["channel_invocation"]
    elif fault == "invocation-invalid":
        context["channel_invocation"] = {"contract": "retained"}
    elif fault == "invocation-mismatch":
        context["channel_invocation"] = {**state["invocation"], "id": "foreign"}
    elif fault == "channel-absent":
        context["native"]["squad_channel"]["channel"] = None
    elif fault == "ambiguous-worker":
        participants = state["channel"]["participants"]
        participants["worker-2"] = deepcopy(participants["worker-1"])
    elif fault == "foreign-delivery":
        context["channel_delivery"] = {
            "channel": {**state["channel"], "name": "foreign"},
            "handle": "worker-1",
        }
    else:
        state["channel"]["state"] = "closed"
    assert reserve(**args) == {
        "status": "held",
        "reason": reason,
        "pending_operations": [],
    }


@pytest.mark.parametrize(
    ("role", "expected", "foreign"),
    [
        ("Epic Evaluator", "judge-1", "worker-1"),
        ("Task Operator", "worker-1", "judge-1"),
    ],
)
def test_packaged_squad_channel_selects_real_role_and_recovers_original(
    role, expected, foreign
):
    state, args = packaged_squad_channel_case(role)
    context = args["context"]
    reservation = reserve(**args)["reservation"]
    assert reservation["channel_delivery"]["from"] == expected
    context["channel_delivery"] = {"channel": state["channel"], "handle": foreign}
    assert reserve(**args)["reason"] == "channel-delivery-unverified"
    context["channel_delivery"]["handle"] = expected
    assert reserve(**args)["reservation"] == reservation
    state["channel"]["state"] = "closed"
    context["pending_operations"] = [reservation]
    assert reserve(**args) == {"status": "recover-original", "reservation": reservation}


def test_packaged_squad_channel_compact_investigation_settles_original_payload(
    tmp_path,
):
    from adaptive_roles import prepare_role_dispatch, settled_role_report

    state, args = packaged_squad_channel_case()
    issued = args["assignment"]
    issued["work"]["repository"] = str(tmp_path)
    args["context"]["dispatches"] = [deepcopy(issued)]
    expected, observed = observations(brief_for(issued))
    args["instance"].update(expected=expected, observation=observed)
    assignment_path = tmp_path / "issued.json"
    assignment_body = json.dumps(issued, ensure_ascii=False)
    assignment_path.write_text(assignment_body)
    prepared = prepare_role_dispatch(
        issued,
        "channel-investigation",
        {
            "reference": pin(assignment_body, str(assignment_path)),
            "body": assignment_body,
        },
    )
    args["request"] = prepared["request"]
    result = reserve(**args)
    assert result["status"] == "reserved", result
    reservation = result["reservation"]
    original = make_original(reservation)
    body = json.loads(original["body"])
    for field in ("work", "procedure", "target", "authority"):
        body.pop(field)
    body.update(
        assignment=prepared["issued_assignment"]["reference"],
        evidence=["docs/roadmap/README.md", {"id": "retained-source"}],
        results=[{"fact": "Read the approved investigation sources"}],
        settlement={"outputs": []},
        gaps=[],
    )
    original["body"] = json.dumps(body, ensure_ascii=False)
    original["issued_assignment"] = prepared["issued_assignment"]

    def capture(raw):
        captured = original_channel_report(state, reservation, raw)
        decision = captured["channel_observation"]["decision"]
        decision.update(candidate="approved-target", attempt="attempt-1")
        outcome = intake(reservation, captured)
        assert outcome["status"] == "intaken", outcome
        return captured, outcome["reservation"]

    original, intaken = capture(original)
    observed = channel_settlement(state, intaken)
    observed["operation"]["status"] = "completed"
    observed["outputs"] = []
    settled = settle(intaken, observed)["reservation"]
    assert settled["original"]["body"] == original["body"]
    assert settled_role_report(body, settled)["work"] == issued["work"]
    assert (
        settle(intaken, {**observed, "channel_handling": None})["reason"]
        == "channel-handling-unverified"
    )

    for unsafe in ("/preexisting.json", {"path": "preexisting.json"}):
        changed = deepcopy(original)
        changed["body"] = json.dumps({**body, "evidence": [unsafe]})
        _, intaken = capture(changed)
        observed = channel_settlement(state, intaken)
        observed["operation"]["status"] = "completed"
        observed["outputs"] = []
        assert settle(intaken, observed)["reason"] == "owned-outputs-unsettled"


def test_packaged_squad_channel_reserve_refuses_a_foreign_assignment_owner():
    _, args = packaged_squad_channel_case()
    args["assignment"]["work"]["workflow_owner"] = "aquarium:epic-handler"
    assert reserve(**args)["reason"] == "packaged-assignment-unverified"


def test_t232_reserve_settle_and_reuse_with_exact_actor():
    from adaptive_roles import same_actor_identity, same_role_claim

    args = reservation_case(adapter="herdr-core")
    reserved = reserve(**args)
    assert reserved["status"] == "reserved"
    original = reserved["reservation"]
    assert original["instance"]["adapter"] == "herdr-core"
    args["context"]["pending_operations"] = [original]
    assert reserve(**args) == {"status": "recover-original", "reservation": original}
    record = make_original(original)
    accepted = intake(original, record)
    assert accepted["status"] == "intaken"
    observation = observation_for(accepted["reservation"])
    assert settle(accepted["reservation"], observation)["status"] == "settled"
    for rejected_adapter in (None, "herdr-tui"):
        assert not same_actor_identity(
            herdr_actor(rejected_adapter), original["instance"]
        )
        assert (
            settle(
                accepted["reservation"],
                {**observation, "instance": herdr_actor(rejected_adapter)},
            )["reason"]
            == "execution-or-readiness-unverified"
        )
        bad_args = reservation_case(adapter=rejected_adapter)
        assert reserve(**bad_args) == {
            "status": "held",
            "reason": "actual-instance-unavailable",
            "pending_operations": [],
        }
    brief = brief_for(args["assignment"])
    prior, current = args["instance"]["expected"], args["instance"]["observation"]
    assert (
        correlate_role_instance(
            brief, prior, current, original_operation=OPERATION["reference"]
        )["status"]
        == "reusable"
    )
    omitted_claim = deepcopy(args["instance"])
    for field in ("expected", "observation"):
        omitted_claim[field].pop("adapter")
    assert not same_role_claim(args["instance"], omitted_claim)


def test_t232_independence_binds_authors_and_locations_to_adapter(tmp_path):
    from adaptive_roles import (
        actor_keys,
        original_author_keys,
        validate_independent_seats,
    )

    adapter = "herdr-core"
    author = herdr_actor(adapter, handle="author", runtime="author-runtime")
    value = assignment()
    value["work"]["repository"] = str(tmp_path)
    value["target"]["squad"]["authors"] = ["author"]
    refs = author_references(tmp_path, value, author=author)
    authors = original_author_keys(value["work"], ["author"], refs)
    assert authors == actor_keys(author)
    same = herdr_actor(
        adapter, handle="same", runtime="same-runtime", location="different"
    )
    native = {
        "route": "native",
        "public_handle": "native",
        "runtime_session": "native-runtime",
    }
    co = herdr_actor(
        adapter,
        handle="co",
        runtime="co-runtime",
        location="co-pane",
        occupant="co-occupant",
    )
    validate_independent_seats(authors, [native], [co])
    for rejected_adapter in (None, "herdr-tui"):
        foreign = herdr_actor(
            rejected_adapter, handle="foreign", runtime="foreign-runtime"
        )
        with pytest.raises(BundleError, match="non-author"):
            validate_independent_seats(authors, [foreign], [])
    for field in ("public_handle", "runtime_session"):
        with pytest.raises(BundleError, match="non-author"):
            validate_independent_seats(authors, [{**native, field: author[field]}], [])
    with pytest.raises(BundleError, match="non-author"):
        validate_independent_seats(authors, [same], [])
    location = herdr_actor(
        adapter, handle="location", runtime="location-runtime", occupant="new-occupant"
    )
    with pytest.raises(BundleError, match="distinct actual instances"):
        validate_independent_seats(set(), [author, location], [])


@pytest.mark.parametrize("foreign_adapter", [None, "herdr-tui"])
def test_t232_flat_writer_fence_refuses_foreign_adapter(foreign_adapter):
    args = reservation_case(adapter="herdr-core", writer=True)
    assert reserve(**args)["status"] == "reserved"
    grant = args["assignment"]["authority"]["writer_grant"]
    for name in ("adapter", "endpoint", "terminal", "herdr_session", "pane"):
        grant.pop(name, None)
    foreign = herdr_actor(foreign_adapter)
    foreign.pop("route")
    grant.update(foreign)
    args["context"]["dispatches"] = [deepcopy(args["assignment"])]
    assert reserve(**args) == {
        "status": "held",
        "reason": "writer-authority-unverified",
        "pending_operations": [],
    }


def test_t232_pinned_assessment_keeps_occupant_only_handle():
    from adaptive_roles import (
        actor_keys,
        retained_assessment_actor_keys,
        same_actor_identity,
    )

    actor = herdr_actor("herdr-core")
    pinned = deepcopy(actor)
    pinned.pop("terminal")
    original = json.dumps(pinned)
    assert retained_assessment_actor_keys(pinned, "herdr") == actor_keys(actor)
    assert json.dumps(pinned) == original
    assert not same_actor_identity(actor, pinned)
    for broken in (
        {**pinned, "execution": {"route": "native"}},
        {**pinned, "occupant": ""},
        {**pinned, "pane": "mixed"},
    ):
        with pytest.raises(BundleError, match="original identity"):
            retained_assessment_actor_keys(broken)
    for rejected_adapter in (None, "herdr-tui"):
        legacy = herdr_actor(rejected_adapter)
        legacy.pop("pane")
        with pytest.raises(BundleError, match="original identity"):
            retained_assessment_actor_keys(legacy, "herdr")


WRAPPER_PROFILE = {"cli": "herdr-zcode", "model": "example/model", "effort": "high"}


def wrapper_assignment():
    value = assignment("Support Operator", {"Support Operators": [WRAPPER_PROFILE]})
    value["work"]["workflow_owner"] = "aquarium:epic-squad"
    value["role"] = "executor"
    value["target"].update(
        procedure_plan={"entrypoint": "epic-squad"},
        role_duty="factual-support",
        active_operation={"type": "action"},
    )
    value["target"]["role_execution"] = execution_profile(
        value, "Support Operator", "deliver-work"
    )
    return value


@pytest.mark.parametrize("adapter", ["herdr-core"])
def test_t232_wrapper_needs_observed_settings_for_reuse(adapter):
    value = wrapper_assignment()
    brief = brief_for(value)
    assert brief["profile"]["requested"] == WRAPPER_PROFILE
    assert brief["effect_limits"]["effects"] == []
    expected, observed = observations(brief, adapter)
    settings = observed["settings"]
    settings["observed"] = {"cli": WRAPPER_PROFILE["cli"]}
    for missing in ("model", "effort"):
        settings["observed"] = {
            key: item for key, item in WRAPPER_PROFILE.items() if key != missing
        }
        assert (
            correlate_role_instance(
                brief, expected, observed, original_operation=OPERATION["reference"]
            )["status"]
            == "unresolved"
        )
    settings["observed"] = WRAPPER_PROFILE.copy()
    settings["profile_status"] = "matched"
    assert (
        correlate_role_instance(
            brief, expected, observed, original_operation=OPERATION["reference"]
        )["status"]
        == "reusable"
    )


@pytest.mark.parametrize(
    ("field", "setting"),
    [
        ("cli", "zcode"),
        ("cli", "HERDR-ZCODE"),
        ("cli", "/path/herdr-zcode"),
        ("cli", " herdr-zcode "),
        ("model", " m "),
        ("effort", " high "),
        ("model", None),
        ("effort", None),
        ("effort", " "),
    ],
)
def test_t232_direct_reserve_refuses_unapproved_wrapper_settings(field, setting):
    args = reservation_case(adapter="herdr-core")
    value = args["assignment"]
    approved = wrapper_assignment()
    value["work"].update(approved["work"])
    value["target"].update(approved["target"])
    value["target"]["role_execution"][field] = setting
    assert reserve(**args)["reason"] == "support-operator-profile-unverified"


@pytest.mark.parametrize(
    "fault",
    [
        "evaluator",
        "panel-operator",
        "foreign-owner",
        "foreign-entrypoint",
        "duty",
        "pool",
        "effects",
        "writer",
        "writer-scope",
        "commit",
    ],
)
def test_t232_direct_reserve_rejects_wrapper_outside_factual_support(fault):
    args = reservation_case(adapter="herdr-core")
    value = args["assignment"]
    approved = wrapper_assignment()
    value["work"].update(approved["work"])
    value["target"].update(approved["target"])
    target = value["target"]
    if fault == "evaluator":
        value["role"] = "evaluator"
        value["work"]["display_role"] = "Task Evaluator"
    elif fault == "panel-operator":
        value["work"]["display_role"] = "Task Operator"
        target["role_duty"] = "verification"
    elif fault == "foreign-owner":
        value["work"]["workflow_owner"] = "aquarium:epic-handler"
    elif fault == "foreign-entrypoint":
        target["procedure_plan"]["entrypoint"] = "epic-handler"
    elif fault == "duty":
        target["role_duty"] = "delivery"
    elif fault == "pool":
        target["squad"]["profile_selections"] = {
            "Support Operator": {"deliver-work": [1]}
        }
    elif fault == "effects":
        value["authority"]["effects"] = ["work"]
    elif fault == "writer":
        value["authority"]["writer_grant"] = {"reference": "foreign"}
    elif fault == "writer-scope":
        target["writer_scope"] = {"paths": ["delivery.txt"]}
    else:
        value["authority"]["commit_grants"] = [{"reference": "foreign"}]
    assert reserve(**args)["reason"] == "support-operator-profile-unverified"


@pytest.mark.parametrize("adapter", ["herdr-core"])
def test_t232_settlement_requires_original_channel_ack(adapter):
    state, args = channel_role_case(adapter=adapter)
    original = reserve(**args)["reservation"]
    report = original_channel_report(state, original)
    assert original["channel_delivery"]["from"] == "worker-1"
    captured = intake(original, report)["reservation"]
    assert (
        settle(captured, observation_for(captured))["reason"]
        == "channel-handling-unverified"
    )
    assert settle(captured, channel_settlement(state, captured))["status"] == "settled"


def test_t232_reservation_refuses_partial_mixed_and_contradictory_actor():
    for defect in (
        "no-location",
        "foreign-field",
        "contradictory-routes",
        "legacy-tui",
        "omitted-adapter",
    ):
        adapter = (
            "herdr-tui"
            if defect == "legacy-tui"
            else None
            if defect == "omitted-adapter"
            else "herdr-core"
        )
        args = reservation_case(adapter=adapter)
        actor = args["instance"]["observation"]
        if defect == "no-location":
            del actor["terminal"]
        elif defect == "foreign-field":
            actor["pane"] = "foreign"
        elif defect == "contradictory-routes":
            actor["execution"] = {"route": "native"}
        assert reserve(**args) == {
            "status": "held",
            "reason": "actual-instance-unavailable",
            "pending_operations": [],
        }


def test_t232_native_and_core_runtime_reservations_coexist():
    native = reservation_case("native")
    pending = [reserve(**native)["reservation"]]
    args = reservation_case(adapter="herdr-core")
    for actor in args["instance"].values():
        if isinstance(actor, dict):
            actor.update(
                public_handle="herdr-core", runtime_session="runtime-herdr-core"
            )
    args["request"].update(reference="op-herdr-core", idempotency_key="key-herdr-core")
    args["context"]["pending_operations"] = pending
    outcome = reserve(**args)
    assert outcome["status"] == "reserved"
    pending.append(outcome["reservation"])
    collision = deepcopy(args)
    for name in ("expected", "observation"):
        collision["instance"][name].update(
            public_handle="different", runtime_session="different"
        )
        collision["instance"][name]["occupant"] = "different-occupant"
    collision["request"].update(reference="new-op", idempotency_key="new-key")
    assert reserve(**collision)["reason"] == "conflicting-pending-operation"
    for rejected_adapter in ("herdr-tui", None):
        rejected = reservation_case(adapter=rejected_adapter)
        rejected["context"]["pending_operations"] = pending
        assert reserve(**rejected)["reason"] == "actual-instance-unavailable"
    contaminated_native = reservation_case("native")
    for name in ("expected", "observation"):
        contaminated_native["instance"][name]["herdr_session"] = "legacy"
        contaminated_native["instance"][name]["pane"] = "legacy-pane"
    assert reserve(**contaminated_native)["reason"] == "actual-instance-unavailable"
