"""Diagnostic activation and honest evidence; all oracle roles/results are synthetic."""

import copy
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/aquarium/shared"))
from adaptive_bundles import BundleError, sha256
from adaptive_diagnosis import conclusion, context, diagnostic_quality
from adaptive_execution import execution_context
from adaptive_preparation import prepare
from adaptive_suitability import qualify_prepared
from test_adaptive_preparation_unit import assignment


@pytest.fixture
def diagnosis(tmp_path):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, invocation, observation, retained = retained_pair_case(
        tmp_path, "diagnosis", "war-room", "war-room"
    )
    return tmp_path, invocation, client, observation, retained


def consume(fixture):
    return execution_context(
        fixture[0],
        roots=["definitions"],
        entrypoint="war-room",
        qualification=fixture[1],
        client=fixture[2],
    )


@pytest.mark.parametrize(
    "part,node,role",
    [
        ("base", "capture-baseline", "coordinator"),
        ("group", "investigate", "executor"),
        ("group", "draft-proposal", "executor"),
        ("group", "quality", "executor"),
        ("group", "assess-investigation", "evaluator"),
        ("base", "evaluator-diagnosis", "evaluator"),
        ("group", "decide-cause-and-scope", "coordinator"),
    ],
)
def test_exact_known_diagnosis_current_operation(tmp_path, part, node, role):
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    client, qualification, state, retained = retained_pair_case(
        tmp_path, "diagnosis", "war-room", "war-room"
    )
    observe_placement(state, retained, part, node)
    result = execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="war-room",
        qualification=qualification,
        client=client,
    )
    assert result["expected"]["operation"]["node"] == f"{part}/{node}"
    assert result["operation"]["role"] == role
    assert "work" not in retained["binding"]["nodes"][part][node]["effects"]
    assert all("effect" not in row for row in result["affordances"])


@pytest.mark.parametrize("lifecycle", ["prepared", "completed", "cancelled"])
def test_prepared_and_terminal_recovery(tmp_path, lifecycle):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, qualification, state, retained = retained_pair_case(
        tmp_path, "diagnosis", "war-room", "war-room"
    )
    state.update(lifecycle=lifecycle, lifecycle_guidance={})
    result = execution_context(
        tmp_path,
        roots=["definitions"],
        entrypoint="war-room",
        qualification=qualification,
        client=client,
    )
    assert result["status"] == lifecycle
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["operation"] is None and result["affordances"] == []


@pytest.mark.parametrize("raw", ["FAIL", "REVISE", "PASS"])
@pytest.mark.parametrize(
    "owner,route",
    [
        ("baseline", "baseline"),
        ("investigation", "investigation"),
        ("proposal", "investigation"),
    ],
)
def test_raw_qa_is_not_operation_failure(raw, owner, route):
    evidence = {
        "operation_outcome": "pass",
        "raw_verdict": raw,
        "draft_sha256": "sha256:" + "a" * 64,
        "findings": [
            {
                "id": "Q1",
                "owner": owner,
                "disposition": "unresolved",
                "basis": "Original source evidence remains unresolved.",
            }
        ],
    }
    result = diagnostic_quality(evidence)
    assert result["operation_outcome"] == "pass" and result["raw_verdict"] == raw
    assert result["owner"] == route
    assert result["findings"] == evidence["findings"]


@pytest.mark.parametrize(
    "cause,scope,expected",
    [
        ("no-work", "no-work", True),
        ("blocked", "incomplete", False),
        ("investigate-more", "incomplete", False),
        ("established", "task", False),
        ("established", "epic", False),
    ],
)
def test_truthful_conclusions(cause, scope, expected):
    value = {
        "cause": cause,
        "scope": scope,
        "expected_behavior_established": expected,
        "causal_mechanism_established": cause == "established",
        "evidence": ["Original isolated fixture and counter-evidence."],
    }
    assert conclusion(value) == value


@pytest.mark.parametrize(
    "value,code",
    [
        ({"cause": "blocked", "scope": "no-work"}, "incompatible"),
        (
            {
                "cause": "no-work",
                "scope": "no-work",
                "expected_behavior_established": False,
            },
            "incompatible",
        ),
        ({"cause": "established", "scope": "task"}, "not-established"),
    ],
)
def test_unreproduced_or_unproved_is_not_fixed_or_no_work(value, code):
    with pytest.raises(BundleError) as error:
        conclusion({**value, "evidence": ["Symptom not reproduced."]})
    assert error.value.code == code


def test_no_change_still_requires_exact_actual_approval_and_final_evaluator(diagnosis):
    value = diagnosis[1]["assignment"]
    proposal = {
        "no_change": True,
        "diff": "",
        "targets": {},
        "reason": "Expected behavior is established and no durable document is owed.",
    }
    value["target"]["diagnosis"] = {"proposal": proposal}

    def documentation():
        return context(diagnosis[0], value, "documentation")["application"]

    assert documentation()["status"] == "approval-required"
    value["authority"]["document_approval"] = {
        "source": "user",
        "decision": "approved",
        "proposal": copy.deepcopy(proposal),
    }
    assert documentation()["status"] == "approved-current"
    value["target"]["diagnosis"]["applied"] = True
    assert documentation() == {"status": "verified-applied", "no_change": True}
    proposal["reason"] += " Changed."
    assert documentation()["status"] == "reapproval-required"

    from test_adaptive_recovery_matrix_unit import observe_placement

    observe_placement(diagnosis[3], diagnosis[4], "base", "evaluator-diagnosis")
    result = consume(diagnosis)
    assert result["operation"]["role"] == "evaluator"
    assert all("effect" not in row for row in result["affordances"])


def test_changed_document_target_returns_to_investigation(tmp_path):
    path = tmp_path / "spec.md"
    path.write_text("before")
    proposal = {
        "diff": "Exact displayed diff",
        "targets": {
            "spec.md": {"before": sha256(b"before"), "after": sha256(b"after")}
        },
    }
    value = {
        "target": {"diagnosis": {"proposal": proposal}},
        "authority": {
            "document_approval": {
                "source": "user",
                "decision": "approved",
                "proposal": copy.deepcopy(proposal),
            }
        },
    }
    assert (
        context(tmp_path, value, "documentation")["application"]["status"]
        == "approved-current"
    )
    path.write_text("concurrent change")
    result = context(tmp_path, value, "documentation")["application"]
    assert (
        result["status"] == "reapproval-required" and result["owner"] == "investigation"
    )


def adaptive_diagnosis():
    """One coherent baseline/hypothesis producer, assessed together without an extra phase."""
    from adaptive_definitions import canonical_json
    from test_adaptive_qualification_unit import known

    document, mapping = known("war-room")
    mapping.pop("procedure")
    document.update(id="aquarium-adapt-diagnosis-grouped", version="1")
    definitions = document["node_definitions"]
    body = definitions["investigation-record"]
    body["items"] = (
        copy.deepcopy(definitions["baseline-record"]["items"][:-1]) + body["items"]
    )
    body["intent"] = (
        "Capture the isolated symptom boundary and competing hypotheses in one coherent investigation."
    )
    definitions.pop("baseline-record")
    document["graph"]["entry"] = "investigate"
    document["graph"]["nodes"] = [
        row for row in document["graph"]["nodes"] if row["id"] != "capture-baseline"
    ]
    mapping["nodes"].pop("capture-baseline")

    def remap(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"node", "to"} and item == "capture-baseline":
                    value[key] = "investigate"
                else:
                    remap(item)
        elif isinstance(value, list):
            for item in value:
                remap(item)

    remap(document)
    for row in document["graph"]["nodes"]:
        if row["id"] == "investigate":
            row.pop("evidence_from", None)
    for obligation in mapping["obligations"].values():
        for endpoint in obligation["producers"]:
            if endpoint["node"] == "capture-baseline":
                endpoint["node"] = "investigate"
    if "manual_rework" in document:
        document["manual_rework"]["allowed_targets"] = list(
            dict.fromkeys(
                "investigate" if item == "capture-baseline" else item
                for item in document["manual_rework"]["allowed_targets"]
            )
        )
    mapping.setdefault("semantic_contracts", {})[sha256(canonical_json(body))] = {
        "roles": ["executor"],
        "effect": "work",
        "basis": "Safe original baseline and hypothesis evidence are grouped under one independent investigation assessment.",
        "delivery_items": [row["id"] for row in body["items"]],
    }
    return document, mapping


def test_grouped_diagnosis_qualifies_with_real_changed_producer_and_evidence():
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import bound

    document, mapping = adaptive_diagnosis()
    result = qualify(document, bound(document, mapping))
    assert result["status"] == "compatible", result["issues"]
    assert document["graph"]["entry"] == "investigate"
    assert "capture-baseline" not in mapping["nodes"]
    evaluator = next(
        row
        for row in document["graph"]["nodes"]
        if row["id"] == "evaluator-investigation"
    )
    assert {row["node"] for row in evaluator["evidence_from"]} == {"investigate"}
    evaluator["evidence_from"] = []
    assert qualify(document, bound(document, mapping))["status"] == "incompatible"


def test_grouped_diagnosis_prepare_qualify_retain_current_phase_and_recovery(tmp_path):
    from adaptive_definitions import pair_key
    from test_adaptive_admission_v3_unit import documents
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case
    from test_adaptive_suitability_v3_unit import record_dispatch, report_for

    client, invocation, observation, original = retained_pair_case(
        tmp_path, "diagnosis", "war-room", "war-room"
    )
    value = pair_assignment(tmp_path)
    value["work"].update(repository=str(tmp_path), workflow_owner="aquarium:war-room")
    _, group, binding = documents("aquarium-war-room-v3")
    group["purpose"] = "Use a bounded isolated hypothesis check for this incident."
    effects = sorted(
        {
            effect
            for scope in binding["nodes"].values()
            for row in scope.values()
            for effect in row["effects"]
        }
    )
    plan = value["target"]["procedure_plan"]
    review = {"route": "not-applicable"}
    plan.update(
        family="diagnosis", entrypoint="war-room", effects=effects, review=review
    )
    value["authority"].update(effects=effects, review=review)
    locator = "podway/procedures/aquarium-war-room-v3.yaml"
    plan["source_dispositions"] = {
        locator: "Tailor the investigation purpose to the observed symptom.",
        Path(original["path"])
        .relative_to(tmp_path)
        .as_posix(): "Tailor the retained Group to the observed symptom.",
    }
    draft = plan["drafts"][0]
    draft.pop("composition")
    draft.update(kind="author", installed=locator, group_document=group)
    for row in draft["coverage"]:
        row["obligation"] = next(iter(binding["obligations"]))
    native = PairOracle(tmp_path)
    value = prepare(tmp_path, value, client=native)["assignment"]
    due = qualify_prepared(tmp_path, value, client=native)
    assert due["status"] == "assessment-required"
    report = report_for(record_dispatch(due, value))
    result = qualify_prepared(
        tmp_path, value, client=native, assessment=report, retain=True
    )
    assert result["status"] == "qualified"
    pair = result["retention"]
    base_key, group_key = pair_key(pair["binding"])
    identifier = pair["bundle_id"]
    invocation.update(assignment=value, assessment=report)
    invocation["v3_runtime"].update(
        bundle_id=identifier,
        pairs={identifier: {"base_key": base_key, "group_key": group_key}},
    )
    client.preview_pair = native.preview_pair
    client.pair_identity = native.pair_identity
    observation["base"] = dict(zip(("id", "version", "digest"), base_key, strict=True))
    observe_placement(observation, pair, "group", "investigate")
    resumed = consume((tmp_path, invocation, client, observation, pair))
    assert resumed["status"] == "active"
    assert resumed["operation"]["role"] == "executor"
    assert resumed["expected"]["operation"]["node"] == "group/investigate"


def test_approved_optional_interview_leaf_is_preserved(tmp_path):
    from adaptive_execution import phase_skills
    from test_adaptive_qualification_unit import known

    document, binding = known("war-room")
    value = assignment(tmp_path)
    plan = value["target"]["procedure_plan"]
    plan.update(
        family="diagnosis",
        entrypoint="war-room",
        phase_skills={"capture-baseline": ["interview"], "quality": ["qa"]},
    )
    assert phase_skills(document, binding, value, "capture-baseline") == ["interview"]
    plan["phase_skills"]["capture-baseline"] = ["auto"]
    with pytest.raises(BundleError) as error:
        phase_skills(document, binding, value, "capture-baseline")
    assert error.value.code == "invalid-input"


def conditional_diagnosis():
    """Retain baseline and add a symptom-driven discriminating experiment branch."""
    from adaptive_definitions import canonical_json
    from test_adaptive_qualification_unit import known

    document, mapping = known("war-room")
    mapping.pop("procedure")
    document.update(id="aquarium-adapt-diagnosis-hypothesis", version="1")
    definitions = document["node_definitions"]
    body = definitions["investigation-record"]
    body["items"].append(
        {
            "id": "experiment-due",
            "type": "choice",
            "prompt": "Does the competing hypothesis require another isolated discriminating experiment?",
            "required": True,
            "choices": ["bounded", "experiment"],
        }
    )
    definitions["experiment-choice"] = {
        "type": "decision",
        "title": "Select discriminating investigation",
        "objective": "Use actual hypothesis uncertainty",
        "prompt": "Is an additional isolated experiment due?",
        "reason": {
            "required": True,
            "prompt": "Cite the current evidence and approved safe boundary.",
        },
        "options": [
            {
                "id": key,
                "label": key,
                "criteria": "Existing isolated evidence resolves the competing hypotheses without another experiment."
                if key == "bounded"
                else "Competing hypotheses remain distinguishable through the approved additional isolated experiment.",
                "guards": [
                    {
                        "evidence": {"node": "investigate", "item": "experiment-due"},
                        "equals": key,
                    }
                ],
            }
            for key in ["bounded", "experiment"]
        ],
    }
    definitions["experiment-work"] = {
        "type": "action",
        "title": "Test competing hypothesis in isolated fixture",
        "intent": "Perform only the authorized isolated discriminating experiment, preserving negative evidence.",
        "items": [
            {
                "id": "experiment-evidence",
                "type": "text",
                "prompt": "Record the competing hypotheses, isolated boundary, observation and remaining uncertainty.",
                "required": True,
                "min_length": 1,
                "max_length": 5000,
                "multiline": True,
            }
        ],
    }
    for row in document["graph"]["nodes"]:
        if row["id"] == "investigate":
            row["next"] = "experiment-choice"
        if row["id"] in {"evaluator-investigation", "prepare-diagnostic-assessment"}:
            row["evidence_from"].append(
                {
                    "node": "experiment-work",
                    "required": False,
                    "items": ["experiment-evidence"],
                }
            )
    document["graph"]["nodes"] += [
        {
            "id": "experiment-choice",
            "use": "experiment-choice",
            "evidence_from": [
                {"node": "investigate", "required": True, "items": ["experiment-due"]}
            ],
            "routes": {
                "bounded": {"to": "evaluator-investigation", "effect": "advance"},
                "experiment": {"to": "experiment-work", "effect": "advance"},
            },
        },
        {
            "id": "experiment-work",
            "use": "experiment-work",
            "next": "evaluator-investigation",
        },
    ]
    mapping["nodes"]["experiment-choice"] = {
        "kind": "decision",
        "role": "coordinator",
        "effects": [],
        "capabilities": [],
    }
    mapping["nodes"]["experiment-work"] = {
        "kind": "action",
        "role": "executor",
        "effects": ["work"],
        "capabilities": [],
    }
    mapping["obligations"]["evaluator-investigation"]["producers"].append(
        {"node": "experiment-work", "item": "experiment-evidence"}
    )
    for name in ["investigation-record", "experiment-work"]:
        definition = definitions[name]
        mapping.setdefault("semantic_contracts", {})[
            sha256(canonical_json(definition))
        ] = {
            "roles": ["executor"],
            "effect": "work",
            "basis": "Isolated baseline and competing hypothesis evidence are independently assessed before cause/scope decisions.",
            "delivery_items": [item["id"] for item in definition["items"]],
        }
    return document, mapping


def test_conditional_hypothesis_changes_actual_work_evidence_and_decision():
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import bound

    document, mapping = conditional_diagnosis()
    result = qualify(document, bound(document, mapping))
    assert result["status"] == "compatible", result["issues"]
    choice = next(
        row for row in document["graph"]["nodes"] if row["id"] == "experiment-choice"
    )
    assert {row["to"] for row in choice["routes"].values()} == {
        "experiment-work",
        "evaluator-investigation",
    }
    evaluator = next(
        row
        for row in document["graph"]["nodes"]
        if row["id"] == "evaluator-investigation"
    )
    evaluator["evidence_from"] = [
        row for row in evaluator["evidence_from"] if row["node"] != "experiment-work"
    ]
    assert qualify(document, bound(document, mapping))["status"] == "incompatible"


@pytest.mark.parametrize("cause", ["blocked", "investigate-more"])
@pytest.mark.parametrize("scope", ["task", "epic"])
def test_unresolved_cause_cannot_become_implementation_scope(cause, scope):
    with pytest.raises(BundleError) as error:
        conclusion(
            {
                "cause": cause,
                "scope": scope,
                "evidence": ["The isolated investigation remains unresolved."],
            }
        )
    assert error.value.code == "incompatible"


@pytest.mark.parametrize("outcome", ["fail", "inconclusive"])
def test_failed_or_inconclusive_qa_returns_to_quality(outcome):
    result = diagnostic_quality({"operation_outcome": outcome})
    assert result["operation_outcome"] == outcome
    assert result["owner"] == "quality"
    assert result["raw_verdict"] is None


def test_missing_qa_outcome_is_invalid_input():
    with pytest.raises(BundleError) as error:
        diagnostic_quality({})
    assert error.value.code == "invalid-input"


def test_unknown_qa_correction_owner_is_incompatible():
    with pytest.raises(BundleError) as error:
        diagnostic_quality(
            {
                "operation_outcome": "pass",
                "raw_verdict": "FAIL",
                "draft_sha256": "sha256:" + "a" * 64,
                "findings": [
                    {
                        "id": "Q1",
                        "owner": "product-repair",
                        "disposition": "unresolved",
                        "basis": "Original unresolved source issue.",
                    }
                ],
            }
        )
    assert error.value.code == "incompatible"


@pytest.mark.parametrize(
    "source,decision", [("evaluator", "approved"), ("user", "changes-requested")]
)
def test_no_change_rejects_non_user_or_non_approved_authority_without_dispatch(
    diagnosis, source, decision
):
    value = diagnosis[1]["assignment"]
    proposal = {
        "no_change": True,
        "diff": "",
        "targets": {},
        "reason": "Expected behavior is established and no durable document is owed.",
    }
    value["target"]["diagnosis"] = {"proposal": proposal}
    value["authority"]["document_approval"] = {
        "source": source,
        "decision": decision,
        "proposal": copy.deepcopy(proposal),
    }
    result = context(diagnosis[0], value, "documentation")
    assert result["application"]["status"] == "approval-required"
    assert result["next_owner"] == "Coordinator"
