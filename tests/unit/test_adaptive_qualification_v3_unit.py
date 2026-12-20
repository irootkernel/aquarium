"""Joined proof contracts for the ten shipped pairs and targeted bypasses."""

import copy
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import source_records
from adaptive_bundles import BundleError, sha256
from adaptive_definitions import canonical_json, operation_contracts
from adaptive_predicates import evaluate_v3, rework_trace, scoped_endpoint
from adaptive_preparation import fit_pair, requirements
from adaptive_qualification import (
    PairQualification,
    local_settlement_rework_allowed,
    qualify,
)
from adaptive_suitability import add_pair_bootstrap
from test_adaptive_admission_v3_unit import documents
from test_adaptive_preparation_v3_unit import pair_assignment


def placement(document, identifier):
    return next(row for row in document["graph"]["nodes"] if row["id"] == identifier)


def indexed_pair(name="aquarium-task-v3"):
    base, group, binding = documents(name)
    checker = PairQualification(base, group, binding, {}, None, None, {}, 200000)
    checker.index()
    for key in checker.placements:
        checker.inspect_node(key)
    return checker


def add_group_operation(group, binding, node, definition, effect):
    key = node["id"]
    group["graph"]["nodes"].append(node | {"use": key})
    group["node_definitions"][key] = definition
    binding["nodes"]["group"][key] = {
        "role": "coordinator",
        "kind": definition["type"],
        "effects": [effect],
        "capabilities": [],
    }
    digest = sha256(canonical_json(definition))
    return {
        digest: {
            "roles": ["coordinator"],
            "effect": effect,
            "basis": {
                "native_id": group["id"],
                "native_version": group["version"],
                "definition": key,
                "authority": "Fixture independent qualification",
            },
        }
    }


def test_fit_rejects_parallel_evidence_that_never_reaches_assessor(tmp_path):
    assignment = pair_assignment(tmp_path)
    base, group, binding = documents()
    coverage = assignment["target"]["procedure_plan"]["drafts"][0]["coverage"]
    criteria = requirements(tmp_path, assignment)
    decision = placement(base, "task-proof-decision")
    assert fit_pair(assignment, criteria, base, group, binding, coverage)["coverage"]
    assert any(
        ref.get("scope") == "execution_result" for ref in decision["evidence_from"]
    )
    assert any(
        ref.get("node") == "task-assessment" for ref in decision["evidence_from"]
    )
    placement(base, "task-assessment").pop("evidence_from")
    with pytest.raises(BundleError) as error:
        fit_pair(assignment, criteria, base, group, binding, coverage)
    assert error.value.details["property"] == "obligation-assessor-input"


def test_fit_requires_selected_relay_output_for_plan_evidence(tmp_path):
    assignment = pair_assignment(tmp_path)
    base, group, binding = documents()
    coverage = assignment["target"]["procedure_plan"]["drafts"][0]["coverage"]
    name = "group-decide-review-review-control"
    authority = {"scope": "plan", "item": "remaining-review-authority"}
    binding["obligations"][name]["producers"] = [authority]
    binding["obligations"][name]["evidence"] = [authority]
    for row in coverage:
        row["obligation"] = name
    criteria = requirements(tmp_path, assignment)
    assert fit_pair(assignment, criteria, base, group, binding, coverage)["coverage"]
    # The producer still reads remaining-review-authority, but this selection
    # omits its faithful relay and takes only the ordinal.
    placement(group, "assess-review")["evidence_from"][0]["items"] = ["review-ordinal"]
    with pytest.raises(BundleError) as error:
        fit_pair(assignment, criteria, base, group, binding, coverage)
    assert error.value.details["property"] == "obligation-assessor-input"
    assert error.value.details["location"] == (
        name,
        ("group", "assess-review"),
        ("plan", "remaining-review-authority"),
    )


@pytest.mark.parametrize("name", ["aquarium-task-v3", "aquarium-task-goal-control-v3"])
def test_completed_result_cannot_satisfy_obligation_with_stopped_only_item(name):
    base, group, binding = documents(name)
    obligation = binding["obligations"]["base-task-proof-decision-completion-proof"]
    stopped = {"scope": "execution_result", "item": "stop-evidence"}
    obligation["evidence"] = obligation["producers"] = [stopped]
    result = qualify(base, binding, group=group)
    issue = result["issues"][0]
    assert issue["property"] == "obligation-result-presence", result
    assert issue["location"] == (
        "base-task-proof-decision-completion-proof",
        ("base", "task-proof-decision"),
        "verify-achieved",
        ("execution_result", "stop-evidence"),
    )


@pytest.mark.parametrize("name", ["aquarium-task-v3", "aquarium-task-goal-control-v3"])
def test_completed_only_verification_evidence_does_not_block_stopped_branch(name):
    base, group, binding = documents(name)
    obligation = binding["obligations"]["base-task-proof-decision-completion-proof"]
    verification = {"scope": "execution_result", "item": "verification-evidence"}
    obligation["evidence"].append(verification)
    obligation["producers"].append(verification)
    item = next(
        row
        for row in base["execution_group"]["result_items"]
        if row["id"] == verification["item"]
    )
    assert item["required_when"] == [
        {"item": "execution-status", "equals": "completed"}
    ]
    result = qualify(base, binding, group=group)
    assert result["status"] == "compatible", result


def test_intermediate_settlement_decision_cannot_rework_without_current_authority():
    base, group, binding = documents()
    middle = "route-settlement-diagnostics"
    placement(group, "assess-local-settle")["next"] = middle
    evidence = {"scope": "local", "node": "assess-local-settle"}
    guards = evidence | {"item": "assessment-verdict"}
    verified = add_group_operation(
        group,
        binding,
        {
            "id": middle,
            "evidence_from": [evidence | {"items": ["assessment-verdict"]}],
            "routes": {
                "correct": {"effect": "rework", "to": "implement"},
                "continue": {"effect": "advance", "to": "decide-local-settle"},
            },
        },
        {
            "type": "decision",
            "options": [
                {
                    "id": "correct",
                    "guards": [{"evidence": guards, "equals": "blocker-found"}],
                },
                {
                    "id": "continue",
                    "guards": [{"evidence": guards, "not_equals": "blocker-found"}],
                },
            ],
        },
        "control",
    )
    result = qualify(base, binding, group=group, verified_operation_contracts=verified)
    issue = result["issues"][0]
    assert issue["property"] == "local-settlement-live-authority", result
    assert issue["location"][:2] == (("group", middle), "correct")


def test_optional_failed_diagnostic_after_user_stop_preserves_fresh_base_replan():
    base, group, binding = documents()
    user_stop = placement(group, "decide-user-direction")["routes"]["stop"]
    terminal = user_stop["to"]
    user_stop["to"] = "stop-diagnostic"
    verified = add_group_operation(
        group,
        binding,
        {"id": "stop-diagnostic", "next": "record-diagnostic-disposition"},
        {
            "type": "action",
            "items": [
                {
                    "id": "diagnostic-check",
                    "type": "check_result",
                    "required": False,
                    "operation_id": "optional-stop-diagnostic",
                    "operation_digest": "sha256:" + "5" * 64,
                    "accepted_outcomes": ["pass"],
                }
            ],
        },
        "evidence",
    )
    ref = {"scope": "local", "node": "stop-diagnostic"}
    verified.update(
        add_group_operation(
            group,
            binding,
            {
                "id": "record-diagnostic-disposition",
                "evidence_from": [ref | {"items": ["diagnostic-check"]}],
                "routes": {"failure-recorded": {"effect": "advance", "to": terminal}},
            },
            {
                "type": "decision",
                "options": [
                    {
                        "id": "failure-recorded",
                        "guards": [
                            {
                                "evidence": ref | {"item": "diagnostic-check"},
                                "field": "outcome",
                                "equals": "fail",
                            }
                        ],
                    }
                ],
            },
            "control",
        )
    )
    assert (
        placement(base, "approve-closeout")["routes"]["replan-requested"]["effect"]
        == "replan"
    )
    result = qualify(base, binding, group=group, verified_operation_contracts=verified)
    assert result["status"] == "compatible", result["issues"]


@pytest.mark.parametrize(
    "name", [r["base"]["id"] for _, r in source_records(generation=3)]
)
def test_every_committed_pair_proves_its_owned_governance(name):
    base, group, binding = documents(name)
    result = qualify(base, binding, group=group)
    assert result["status"] == "compatible", result["issues"]
    assert result["analysis"]["live_trace_states"] > len(group["graph"]["nodes"])
    assert len(result["operations"]) == sum(map(len, binding["nodes"].values()))


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        ("anchor-skip", "anchor-skip"),
        ("replan-two-guards", "replan-triple"),
        ("writer-as-evaluator", "operation-role-or-effect"),
        ("base-stop-bypass", "base-governance-proof"),
        ("budget-local", "capability-scope"),
        ("result-slot", "capability-guard"),
        ("bootstrap-bypass", "pre-anchor-suitability"),
        ("resource", "analysis-resource"),
    ],
)
def test_managed_task_refuses_mutated_governance(mutate, expected):
    base, group, binding = documents()
    settings = {}
    if mutate == "anchor-skip":
        placement(base, "record-plan")["skip"] = {"allowed": True}
    elif mutate == "replan-two-guards":
        options = group["node_definitions"]["decide-review"]["options"]
        next(option for option in options if option["id"] == "replan")["guards"].pop()
    elif mutate == "writer-as-evaluator":
        binding["nodes"]["group"]["assess-review"]["role"] = "executor"
    elif mutate == "base-stop-bypass":
        placement(base, "task-proof-decision")["routes"]["record-nonachievement"][
            "to"
        ] = "task-commit-proof"
    elif mutate == "budget-local":
        claim = binding["nodes"]["group"]["decide-review"]["capabilities"][0]
        claim["fields"]["consumed-review-ordinals"] = {
            "scope": "local",
            "document": "group",
            "node": "review",
            "item": "review-ordinal",
        }
    elif mutate == "result-slot":
        claim = binding["nodes"]["group"]["decide-review"]["capabilities"][0]
        claim["options"]["budget-exhausted"], claim["options"]["await-direction"] = (
            claim["options"]["await-direction"],
            claim["options"]["budget-exhausted"],
        )
    elif mutate == "bootstrap-bypass":
        base, binding = add_pair_bootstrap(base, binding)
        placement(base, "suitability-bootstrap")["next"] = "record-plan"
    else:
        settings["node_budget"] = 1
    result = qualify(base, binding, group=group, **settings)
    assert result["status"] != "compatible", result
    assert result["issues"][0]["property"] == expected, result


@pytest.mark.parametrize("name", ["aquarium-task-v3", "aquarium-task-goal-control-v3"])
def test_skipped_refine_cannot_supply_invalidated_refinement(name):
    base, group, binding = documents(name)
    check = placement(group, "verify")
    assert qualify(base, binding, group=group)["status"] == "compatible"
    ref = next(ref for ref in check["evidence_from"] if ref.get("node") == "refine")
    ref["required"] = True
    result = qualify(base, binding, group=group)
    assert result["issues"][0]["property"] == "required-live-evidence"


@pytest.mark.parametrize("name", ["aquarium-task-v3", "aquarium-task-goal-control-v3"])
def test_base_obligation_cannot_borrow_group_refinement_before_or_after_rework(name):
    checker = indexed_pair(name)
    obligation_name = next(
        key for key in checker.binding["obligations"] if "completion-proof" in key
    )
    obligation = checker.binding["obligations"][obligation_name]
    decision = ("base", obligation["decision"]["node"])
    endpoint = ("local", "group", "refine", "refinement-evidence")
    initial = ((("group", "implement"), "advance"), (endpoint[1:3], "advance"))
    retry = rework_trace(initial, ("group", "implement")) + (
        (("group", "implement"), "advance"),
        (endpoint[1:3], "skipped"),
    )
    group_verify = ("group", "verify")
    assert not checker.evidence_chain(decision, endpoint, dict(initial))
    verification = next(
        ref
        for ref in checker.placements[group_verify]["evidence_from"]
        if ref.get("node") == "refine"
    )
    verification["required"] = True
    assert checker.evidence_chain(group_verify, endpoint, dict(initial))
    assert not checker.evidence_chain(group_verify, endpoint, dict(retry))
    verification["required"] = False
    fake = {
        "scope": "local",
        "document": "group",
        "node": "refine",
        "item": "refinement-evidence",
    }
    obligation["evidence"] = obligation["producers"] = [fake]
    result = qualify(
        checker.documents["base"], checker.binding, group=checker.documents["group"]
    )
    assert result["issues"][0]["property"] == "obligation-evidence"


@pytest.mark.parametrize(
    "change, expected",
    [
        ("skip-hardening", "hardening-current-review"),
        ("skip-local-settle", "local-settlement-live-authority"),
        ("swap-routes", "hardening-current-review"),
        ("drop-review", "group-return-review-evidence"),
        ("drop-hardening", "group-return-review-evidence"),
        ("use-review-as-authority", "local-settlement-live-authority"),
        ("redirect-await-direction", "local-settlement-live-authority"),
    ],
)
def test_managed_review_and_settlement_require_current_route_evidence(change, expected):
    base, group, binding = documents()
    review = placement(group, "decide-review")
    terminal = placement(group, "return-group-result")
    local = placement(group, "decide-local-settle")
    if change == "swap-routes":
        review["routes"]["hardening"], review["routes"]["settle-low"] = (
            review["routes"]["settle-low"],
            review["routes"]["hardening"],
        )
    elif change in {"skip-hardening", "skip-local-settle"}:
        placement(
            group, "record-hardening" if change == "skip-hardening" else "local-settle"
        )["skip"] = {"allowed": True}
    elif change.startswith("drop-"):
        node = "review" if change == "drop-review" else "record-hardening"
        terminal["evidence_from"] = [
            ref for ref in terminal["evidence_from"] if ref.get("node") != node
        ]
    elif change == "use-review-as-authority":
        declaration = binding["nodes"]["group"]["decide-local-settle"]
        declaration["capabilities"][0]["fields"][
            "local-settlement-authority-evidence"
        ] = {
            "scope": "local",
            "document": "group",
            "node": "review",
            "item": "review-evidence",
        }
        local["evidence_from"].append(
            {"scope": "local", "node": "review", "items": ["review-evidence"]}
        )
    else:
        local["routes"]["await-direction"]["to"] = "implement"
    proof = qualify(base, binding, group=group)
    if change.startswith("skip-"):
        # A required live ref can block the same path before the route-specific check.
        assert proof["issues"][0]["property"] in {
            expected,
            "required-live-evidence",
            "obligation-live-evidence",
            "advance-cycle",
        }
    else:
        assert proof["issues"][0]["property"] == expected, proof


def test_hardening_ordinal_must_be_two_on_the_current_review_path():
    checker = indexed_pair()
    _, _, terminal = checker.governance()
    guard = next(
        predicate
        for endpoint, predicate in checker.guards[
            ("group", "decide-review"), "hardening"
        ]
        if endpoint[-1] == "review-ordinal"
    )
    guard["equals"] = 1
    with pytest.raises(BundleError) as error:
        checker.inspect_managed_review(terminal)
    assert error.value.details["property"] == "hardening-current-review"


@pytest.mark.parametrize(
    ("name", "mutate", "expected"),
    [
        ("aquarium-design-v3", "add-check", "anchor-plan-gate"),
        ("aquarium-task-v3", "drop-check", "anchor-plan-gate"),
        ("aquarium-epic-squad-goal-v3", "drop-check", "anchor-plan-gate"),
        ("aquarium-task-v3", "group-goal", "session-goal-ownership"),
        ("aquarium-task-v3", "boundary", "base-replan-boundary"),
        ("aquarium-war-room-v3", "authorize-work", "read-only-group"),
    ],
)
def test_named_governance_checks_independent_of_contract_digest(name, mutate, expected):
    checker = indexed_pair(name)
    boundary = checker.documents["base"]["execution_group"]
    anchor = ("base", boundary["anchor"])
    if mutate == "add-check":
        checker.items[anchor]["unexpected-check"] = {"type": "check_result"}
        boundary["plan_inputs"].append("unexpected-check")
    elif mutate == "drop-check":
        checks = [
            i
            for i in boundary["plan_inputs"]
            if checker.items[anchor][i]["type"] == "check_result"
        ]
        boundary["plan_inputs"].remove(checks[0])
    elif mutate == "group-goal":
        next(
            d
            for key, d in checker.definitions.items()
            if key[0] == "group" and d["type"] == "action"
        )["assessment"] = {
            "target": "session_goal",
            "outcomes": ["success"],
        }
    elif mutate == "boundary":
        boundary["replan_decisions"].append("unbound-replan")
    else:
        checker.declarations["group", "investigate"]["effects"] = ["work"]
    with pytest.raises(BundleError) as error:
        checker.governance()
    assert error.value.details["property"] == expected


def test_packaged_review_budget_has_five_options_and_cutover_between_three_and_four():
    checker = indexed_pair("aquarium-epic-squad-goal-v3")
    signature = "aquarium.shared.packaged-review-control/v3"
    [(key, claim)] = checker.capabilities[signature]
    assert set(checker.options[key]) == {
        "reviewed",
        "correct",
        "await-direction",
        "budget-exhausted",
        "replan",
    }
    endpoint = scoped_endpoint(key[0], claim["fields"]["consumed-review-ordinals"])
    for option, expected in (
        ("await-direction", [True, False]),
        ("budget-exhausted", [False, True]),
    ):
        predicate = next(p for k, p in checker.guards[key, option] if k == endpoint)
        assert [
            evaluate_v3(checker.spec(endpoint), count, predicate) for count in (3, 4)
        ] == expected
    predicate["at_least"] = 5
    with pytest.raises(BundleError) as error:
        checker.capability(key, claim)
    assert error.value.details["property"] == "capability-guard"
    assert error.value.details["location"] == (
        key,
        "budget-exhausted",
        "consumed-review-ordinals",
    )


@pytest.mark.parametrize(
    ("name", "node", "index", "property_name"),
    [
        (
            "aquarium-epic-squad-goal-v3",
            "task-result-assessment",
            0,
            "profile-role-slots",
        ),
        (
            "aquarium-epic-squad-goal-v3",
            "task-result-assessment",
            1,
            "profile-role-slots",
        ),
        (
            "aquarium-epic-squad-goal-v3",
            "task-epic-contribution",
            0,
            "profile-role-slots",
        ),
        (
            "aquarium-epic-squad-validation-v3",
            "epic-integration-assessment",
            0,
            "integration-panel-slot",
        ),
        (
            "aquarium-epic-squad-validation-v3",
            "epic-integration-assessment",
            1,
            "integration-panel-slot",
        ),
        (
            "aquarium-epic-squad-validation-v3",
            "epic-integration-assessment",
            2,
            "integration-panel-slot",
        ),
    ],
)
def test_squad_required_role_slot_cannot_be_removed(name, node, index, property_name):
    base, group, binding = documents(name)
    declaration = binding["nodes"]["group"][node]
    declaration["role_slots"].pop(index)
    if not declaration["role_slots"]:
        declaration.pop("role_slots")
    result = qualify(base, binding, group=group)
    assert result["issues"][0]["property"] == property_name


def test_bootstrap_keeps_existing_pre_anchor_entry_and_dominates_anchor():
    base, group, binding = documents()
    original = base["graph"]["entry"]
    entry = "read-scope-before-anchor"
    definition = {"type": "action", "items": [{"id": "scope-read", "type": "confirm"}]}
    base["node_definitions"][entry] = definition
    base["graph"]["entry"] = entry
    base["graph"]["nodes"].insert(0, {"id": entry, "use": entry, "next": original})
    binding["nodes"]["base"][entry] = {
        "role": "coordinator",
        "kind": "action",
        "effects": ["evidence"],
        "capabilities": [],
    }
    contract = {
        "roles": ["coordinator"],
        "effect": "evidence",
        "basis": {
            "native_id": base["id"],
            "native_version": base["version"],
            "definition": entry,
            "authority": "Fixture evidence",
        },
    }
    verified = {sha256(canonical_json(definition)): contract}
    derived, mapping = add_pair_bootstrap(base, binding)
    assert (
        placement(derived, "suitability-applicability")["routes"]["current"]["to"]
        == entry
    )
    assert placement(derived, entry)["next"] == original
    assert derived["execution_group"] == base["execution_group"]
    assert (
        qualify(derived, mapping, group=group, verified_operation_contracts=verified)[
            "status"
        ]
        == "compatible"
    )


@pytest.mark.parametrize("name", ["aquarium-design-v3", "aquarium-war-room-v3"])
def test_only_coordinator_slot_carries_group_direction(name):
    base, group, binding = documents(name)
    binding["nodes"]["group"]["quality"].pop("role_slots")
    assert (
        qualify(base, binding, group=group)["issues"][0]["property"]
        == "user-direction-owner"
    )


def test_war_room_application_cannot_bypass_exact_diff():
    base, group, binding = documents("aquarium-war-room-v3")
    placement(base, "diagnosis-basis")["next"] = "document"
    assert (
        qualify(base, binding, group=group)["issues"][0]["property"]
        == "immutable-base-governance"
    )


@pytest.mark.parametrize("case", ["slots", "report", "confirmation", "restore"])
def test_squad_validation_requires_independent_panel_and_restoration(case):
    base, group, binding = documents("aquarium-epic-squad-validation-v3")
    if case == "slots":
        slots = binding["nodes"]["group"]["epic-integration-assessment"]["role_slots"]
        slots[2]["selector"] = slots[1]["selector"]
    if case == "report":
        binding["nodes"]["group"]["epic-integration-assessment"]["role_slots"].pop()
    if case == "confirmation":
        placement(base, "epic-whole-epic-confirmation-decision")["routes"][
            "refresh-required"
        ] = {
            "effect": "advance",
            "to": "epic-master-acceptance",
        }
    if case == "restore":
        placement(base, "epic-correction-postcommit-decision")["routes"]["verified"][
            "to"
        ] = "epic-master-acceptance"
    result = qualify(base, binding, group=group)
    assert result["status"] == "incompatible", result


@pytest.mark.parametrize("verdict", ["blocker-found", "incomplete"])
def test_same_group_fourth_review_requires_unused_current_authority(verdict):
    base, group, binding = documents()
    proof = qualify(base, binding, group=group)
    obligation = next(
        row
        for row in proof["obligations"]
        if row["property"] == "local-settlement-live-authority"
    )
    assert (
        verdict in obligation["routes"] and obligation["otherwise"] == "await-direction"
    )
    assert obligation["basis"] == [
        "local",
        "group",
        "local-settle",
        "local-settlement-authority-evidence",
    ]
    assert obligation["review_ordinal"] == [
        "local",
        "group",
        "review",
        "review-ordinal",
    ]
    authority = {
        "candidate": "candidate",
        "history_current": True,
        "scope_current": True,
        "carried": 3,
        "settled_ordinals": [4],
        "consumed": False,
        "reference": "Grant A",
    }
    assert not local_settlement_rework_allowed(
        "candidate", 3, [4], authority | {"settled_ordinals": [], "kind": "initial"}
    )
    assert not local_settlement_rework_allowed(
        "candidate", 3, [4], authority | {"kind": "initial"}
    )
    assert local_settlement_rework_allowed(
        "candidate", 3, [4], authority | {"kind": "one-shot"}
    )
    assert not local_settlement_rework_allowed(
        "candidate", 3, [4], authority | {"kind": "one-shot", "consumed": True}
    )
    assert not local_settlement_rework_allowed(
        "other", 3, [4], authority | {"kind": "one-shot"}
    )


@pytest.mark.parametrize("conditioned", [False, True])
@pytest.mark.parametrize("relay", [False, True, "disallowed-outcome"])
def test_optional_native_outcome_needs_applicable_proof_on_reachable_route(
    conditioned, relay
):
    base, group, binding = documents()
    original_entry = group["graph"]["entry"]
    marker = {
        "id": "review-needed",
        "type": "choice",
        "required": True,
        "choices": ["yes", "no"],
    }
    check = {
        "id": "check",
        "required": False,
        "type": "check_result",
        "operation_id": "current-research",
        "operation_digest": "sha256:" + "a" * 64,
        "accepted_outcomes": ["pass"],
    }
    controls = []
    outcome_source = {"scope": "local", "node": "extra-check", "item": "check"}
    if conditioned:
        check["required_when"] = [{"item": "review-needed", "equals": "yes"}]
        controls.append(
            {
                "evidence": {
                    "scope": "local",
                    "node": "extra-check",
                    "item": "review-needed",
                },
                "equals": "yes",
            }
        )
    if relay == "disallowed-outcome":
        controls.append(
            {"evidence": outcome_source, "field": "outcome", "not_equals": "pass"}
        )
    definitions = {
        "extra-check": {"type": "action", "items": [marker, check]},
        "select-extra": {
            "type": "decision",
            "options": [
                {
                    "id": "ready",
                    "guards": [
                        *controls,
                        {
                            "evidence": outcome_source,
                            "field": "outcome",
                            **({"not_equals": "fail"} if relay else {"equals": "pass"}),
                        },
                    ],
                },
                {
                    "id": "retry",
                    "guards": [
                        {
                            "evidence": {
                                "scope": "local",
                                "node": "extra-check",
                                "item": "review-needed",
                            },
                            "equals": "no",
                        }
                    ],
                },
            ],
        },
    }
    if relay:
        definitions["record-intermediate"] = {
            "type": "action",
            "items": [{"id": "intermediate", "type": "confirm"}],
        }
    group["node_definitions"].update(definitions)
    group["graph"]["entry"] = "extra-check"
    group["graph"]["nodes"][:0] = [
        {"id": "extra-check", "use": "extra-check", "next": "select-extra"},
        {
            "id": "select-extra",
            "use": "select-extra",
            "evidence_from": [
                {
                    "scope": "local",
                    "node": "extra-check",
                    "required": True,
                    "items": ["review-needed", "check"],
                }
            ],
            "routes": {
                "ready": {
                    "effect": "advance",
                    "to": "record-intermediate" if relay else original_entry,
                },
                "retry": {"effect": "rework", "to": "extra-check"},
            },
        },
    ]
    if relay:
        group["graph"]["nodes"].insert(
            2,
            {
                "id": "record-intermediate",
                "use": "record-intermediate",
                "next": original_entry,
            },
        )
    confirmed = {}
    for name, definition in definitions.items():
        digest = sha256(canonical_json(definition))
        effect = "control" if name == "select-extra" else "evidence"
        confirmed[digest] = {
            "roles": ["coordinator"],
            "effect": effect,
            "basis": {
                "native_id": group["id"],
                "native_version": group["version"],
                "definition": name,
                "authority": "Synthetic independent test proof",
            },
        }
        binding["nodes"]["group"][name] = {
            "role": "coordinator",
            "kind": definition["type"],
            "effects": [effect],
            "capabilities": [],
        }
    binding["semantic_contracts"].update(confirmed)
    proof = qualify(base, binding, group=group, verified_operation_contracts=confirmed)
    if conditioned and relay == "disallowed-outcome":
        assert proof["issues"][0]["property"] == "reachable-pair-boundary"
    elif conditioned:
        assert proof["status"] == "compatible", proof
    else:
        issue = proof["issues"][0]
        assert issue["property"] == "check-proof-applicability"
        assert issue["location"]["protected_effect"] == (
            ("group", original_entry) if relay else ("group", "select-extra")
        )
        assert (
            any(
                evidence["field"][0] == "check-pin" and evidence["value"] is False
                for evidence in issue["location"]["witness"]
            )
            or relay == "disallowed-outcome"
        )
        if relay == "disallowed-outcome":
            assert any(
                row["field"][-1] == "check" and row["value"] == "inconclusive"
                for row in issue["location"]["witness"]
            )


def test_group_return_needs_current_route_even_if_all_declared_controls_remain():
    base, group, binding = documents()
    placement(group, "implement")["next"] = "return-group-result"
    proof = qualify(base, binding, group=group)
    assert proof["issues"][0]["property"] == "group-return-without-current-disposition"


def test_basis_name_does_not_authorize_a_new_operation():
    base, group, binding = documents()
    definition = group["node_definitions"]["implement"]
    existing = operation_contracts(3)[sha256(canonical_json(definition))]
    forged = copy.deepcopy(definition)
    forged["intent"] += " Additional work is required."
    binding["semantic_contracts"][sha256(canonical_json(forged))] = existing
    group["node_definitions"]["implement"] = forged
    assert (
        qualify(base, binding, group=group)["issues"][0]["property"]
        == "operation-proof"
    )
