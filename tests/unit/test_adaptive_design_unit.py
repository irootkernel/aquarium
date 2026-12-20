"""Design consumers and current ordinary evidence; synthetic agents are not execution proof."""

import copy
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, sha256
from adaptive_definitions import canonical_json
from adaptive_design import application, quality
from adaptive_execution import execution_context, phase_skills
from adaptive_preparation import prepare
from adaptive_suitability import qualify_prepared
from test_adaptive_preparation_unit import assignment


@pytest.fixture
def design(tmp_path):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, value, state, retained = retained_pair_case(
        tmp_path, "design", "design", "new-feature"
    )
    return tmp_path, value, client, state, retained


@pytest.fixture
def design_preparation(tmp_path):
    from adaptive_definitions import pair_key
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    value = pair_assignment(tmp_path, reuse=True)
    base, group, binding = package("aquarium-design-v3")
    keys = pair_key(binding)
    effects = sorted(
        {
            effect
            for part in binding["nodes"].values()
            for row in part.values()
            for effect in row["effects"]
        }
    )
    value["authority"]["effects"] = effects
    plan = value["target"]["procedure_plan"]
    draft = plan["candidates"][0]
    plan.update(
        family="design",
        entrypoint="new-feature",
        effects=effects,
        source_dispositions={},
    )
    draft.pop("installed")
    for row in draft["coverage"]:
        row["obligation"] = next(iter(binding["obligations"]))
    for part, name, raw in (
        ("base", "design source with spaces.yaml", base),
        ("group", "design group with spaces.yaml", group),
        ("binding", "design binding.json", canonical_json(binding)),
    ):
        (tmp_path / name).write_bytes(raw)
        draft[part] = {"path": name, "sha256": sha256(raw)}
    plan["source_dispositions"]["podway/procedures/aquarium-design-v3.yaml"] = (
        "Verify the same exact pair from explicitly approved worktree sources."
    )

    class DesignAuthor(PairOracle):
        def preview_pair(self, base_path, group_path, *, installed=False):
            result = super().preview_pair(base_path, group_path, installed=installed)
            for index, (part, raw) in enumerate((("base", base), ("group", group))):
                if result[part]["source_sha256"] == sha256(raw):
                    result[part + "_key"] = result[part]["key"] = keys[index]
            return result

    return tmp_path, value, DesignAuthor(tmp_path)


def consume(design, entrypoint="new-feature", **kwargs):
    return execution_context(
        design[0],
        roots=["definitions"],
        entrypoint=entrypoint,
        qualification=design[1],
        client=design[2],
        **kwargs,
    )


def historical_design_document():
    from test_adaptive_qualification_unit import known

    return known("design")[0]


def design_runtime(repository, entrypoint="new-feature"):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, qualification, state, retained = retained_pair_case(
        repository, "design", "design", entrypoint
    )

    def inspect(*, session=None):
        return execution_context(
            repository,
            roots=["definitions"],
            entrypoint=entrypoint,
            qualification=qualification,
            client=client,
            session=session,
        )

    return inspect, qualification, state, retained


@pytest.mark.parametrize("entrypoint", ["new-feature", "new-project", "refactor"])
def test_known_design_recovers_discovery_without_a_new_suitability_report(
    tmp_path, entrypoint
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    inspect, qualification, state, retained = design_runtime(tmp_path, entrypoint)
    observe_placement(state, retained, "group", "discover")
    before = copy.deepcopy(qualification)
    result = inspect()
    assert result["status"] == "active"
    assert result["expected"]["operation"]["node"] == "group/discover"
    assert result["operation"]["role"] == "executor"
    assert result["selection"] == state["selection"]
    assert "work" not in retained["binding"]["nodes"]["group"]["discover"]["effects"]
    assert qualification == before


@pytest.mark.parametrize(
    "part,node,role",
    [
        ("group", "assess-discovery", "evaluator"),
        ("group", "quality", "executor"),
        ("group", "decide-quality", "coordinator"),
        ("base", "approve-diff", "coordinator"),
        ("base", "closeout", "coordinator"),
    ],
)
def test_nonselecting_recovery_preserves_actual_role_and_primary_decisions(
    tmp_path, part, node, role
):
    from test_adaptive_recovery_matrix_unit import observe_placement

    inspect, _, state, retained = design_runtime(tmp_path)
    observe_placement(state, retained, part, node)
    result = inspect()
    assert result["operation"]["role"] == role
    assert result["expected"]["operation"]["node"] == f"{part}/{node}"
    if role == "evaluator":
        assert retained["binding"]["nodes"][part][node]["effects"] == ["assessment"]
    if node == "closeout":
        assert all("effect" not in row for row in result["affordances"])


@pytest.mark.parametrize("lifecycle", ["prepared", "completed", "cancelled"])
def test_design_prepared_and_terminal_tuple_recovery_does_not_claim_success(
    tmp_path, lifecycle
):
    inspect, _, state, retained = design_runtime(tmp_path)
    state.update(lifecycle=lifecycle, lifecycle_guidance={})
    result = inspect()
    assert result["status"] == lifecycle
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["operation"] is None and result["affordances"] == []


def test_same_definition_successor_uses_actual_new_session_and_retained_pending_commit(
    tmp_path,
):
    from adaptive_native_runtime import stdin_context

    inspect, qualification, state, _ = design_runtime(tmp_path)
    old = state["cursor"]["session"]
    state["cursor"]["session"] = str(uuid.uuid4())
    state["mutation_templates"] = [
        {
            "command": "session.begin",
            "authority": "optimistic_concurrency_only",
            "preconditions": stdin_context(state["workspace"], state["cursor"], "")[
                "cursor"
            ],
        }
    ]
    data = qualification["v3_runtime"]
    assert {
        "command": "session.begin",
        "options": [],
        "requires_authority": True,
    } in inspect()["affordances"]
    pending = [{"kind": "verified-commit", "commit": "a" * 40}]
    data["pending_operations"] = copy.deepcopy(pending)
    result = inspect()
    assert result["expected"]["cursor"]["session"] == state["cursor"]["session"] != old
    assert data["pending_operations"] == pending
    assert result["affordances"] == []
    with pytest.raises(BundleError) as error:
        inspect(session=old)
    assert error.value.code == "stale-observation"


@pytest.mark.parametrize("entrypoint", ["new-feature", "new-project", "refactor"])
def test_explicit_optout_precedes_health_and_invalid_qualification(
    tmp_path, entrypoint
):
    class NoNative:
        def health(self):
            pytest.fail("Opt-out inspected Podway")

    result = execution_context(
        tmp_path,
        roots=[],
        entrypoint=entrypoint,
        qualification=None,
        client=NoNative(),
        opt_out=True,
    )
    assert result["status"] == "podway-inapplicable"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("optout", [False, True])
def test_public_non_git_branch_needs_no_native_binary_roots_or_definitions(
    tmp_path, optout
):
    cli = ROOT / "plugins/aquarium/shared/manage_adaptive_procedure.py"
    argv = [
        sys.executable,
        "-S",
        str(cli),
        "context",
        "--repository",
        str(tmp_path),
        "--entrypoint",
        "new-project",
        "--podway",
        str(tmp_path / "must-not-run"),
        "--qualification",
        str(tmp_path / "must-not-read"),
    ]
    if optout:
        argv.append("--podway-opt-out")
    result = subprocess.run(argv, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["status"] == "podway-inapplicable"
    assert result.stderr == ""
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("raw", ["PASS", "REVISE", "FAIL"])
@pytest.mark.parametrize("owner", ["discovery", "draft", None])
def test_adjudicable_raw_qa_keeps_operation_pass_and_original_owner(raw, owner):
    findings = (
        []
        if owner is None
        else [
            {
                "id": "M1",
                "owner": owner,
                "disposition": "unresolved",
                "basis": "Original artifact contradicts the requested contract.",
            }
        ]
    )
    result = quality(
        {
            "operation_outcome": "pass",
            "raw_verdict": raw,
            "draft_sha256": sha256(b"draft"),
            "findings": findings,
        }
    )
    assert result["operation_outcome"] == "pass"
    assert result["raw_verdict"] == raw
    assert result["owner"] == (owner or "approval")
    assert result["findings"] == findings


@pytest.mark.parametrize("outcome", ["fail", "inconclusive"])
def test_missing_or_failed_qa_returns_operation_recovery_not_content_owner(outcome):
    assert quality({"operation_outcome": outcome})["owner"] == "quality"


@pytest.mark.parametrize(
    "row,code",
    [
        ({"id": "M1", "disposition": "rejected"}, "not-established"),
        (
            {
                "id": "M1",
                "owner": "quality",
                "disposition": "unresolved",
                "basis": "Actual content issue",
            },
            "incompatible",
        ),
    ],
)
def test_qa_does_not_erase_findings_or_assign_content_to_invocation_retry(row, code):
    with pytest.raises(BundleError) as error:
        quality(
            {
                "operation_outcome": "pass",
                "raw_verdict": "FAIL",
                "draft_sha256": sha256(b"draft"),
                "findings": [row],
            }
        )
    assert error.value.code == code


def proposal(tmp_path):
    (tmp_path / "README.md").write_text("Original\n")
    value = {
        "diff": (
            "--- a/README.md\n+++ b/README.md\n@@ -1 +1 @@\n-Original\n+Approved\n"
        ),
        "targets": {
            "README.md": {
                "before": sha256(b"Original\n"),
                "after": sha256(b"Approved\n"),
            }
        },
    }
    approval = {
        "source": "user",
        "decision": "approved",
        "proposal": copy.deepcopy(value),
    }
    return value, approval


def test_application_verifies_exact_approval_before_writes_and_applied_bytes(tmp_path):
    value, approval = proposal(tmp_path)
    assert application(tmp_path, value, approval)["status"] == "approved-current"
    assert (tmp_path / "README.md").read_text() == "Original\n"
    (tmp_path / "README.md").write_text("Approved\n")
    assert (
        application(tmp_path, value, approval, applied=True)["status"]
        == "verified-applied"
    )
    assert application(tmp_path, value, approval)["status"] == "reapproval-required"


@pytest.mark.parametrize("change", ["diff", "target", "before", "after", "authority"])
def test_changed_proposal_or_target_requires_actual_reapproval(tmp_path, change):
    value, approval = proposal(tmp_path)
    if change == "diff":
        value["diff"] += " changed"
    elif change == "target":
        (tmp_path / "README.md").write_text("Concurrent change\n")
    elif change in {"before", "after"}:
        value["targets"]["README.md"][change] = sha256(b"different")
    else:
        approval["source"] = "evaluator"
    assert application(tmp_path, value, approval)["status"] in {
        "reapproval-required",
        "approval-required",
    }


def test_application_executor_waits_for_actual_exact_diff_authority(design):
    from adaptive_design import context, scoped_diff_approval
    from test_adaptive_recovery_matrix_unit import observe_placement

    root, data, _, state, retained = design
    assignment = data["assignment"]
    observe_placement(state, retained, "base", "apply-documents")
    observed = consume(design)
    assert observed["expected"]["operation"]["node"] == "base/apply-documents"
    assert observed["operation"]["role"] == "coordinator"
    assert (
        context(root, assignment, "application")["application"]["status"]
        == "approval-required"
    )
    value, approval = proposal(root)
    assignment["target"]["design"] = {"proposal": value}
    assignment["authority"]["document_approval"] = approval
    digest = sha256(value["diff"].encode())
    scoped_diff_approval(root, assignment, "design", digest)
    assert (
        context(root, assignment, "application")["delivery_commit"]
        == "separate-authority"
    )
    (root / "README.md").write_text("Changed after approval\n")
    with pytest.raises(BundleError) as error:
        scoped_diff_approval(root, assignment, "design", digest)
    assert error.value.code == "source-drift"
    (root / "README.md").write_text("Approved\n")
    assignment["target"]["design"]["applied"] = True
    recovered = context(root, assignment, "application")
    assert recovered["application"]["status"] == "verified-applied"


def test_approved_upstream_leaf_mapping_preserves_entrypoint_specific_pm_or_seed(
    design,
):
    from test_adaptive_qualification_unit import known

    document, mapping = known("design")
    value = design[1]["assignment"]
    value["target"]["procedure_plan"]["phase_skills"] = {
        "discover": ["interview", "pm"],
        "draft": ["seed"],
    }
    assert phase_skills(document, mapping, value, "discover") == ["interview", "pm"]
    assert phase_skills(document, mapping, value, "draft") == ["seed"]
    value["target"]["procedure_plan"]["phase_skills"]["draft"] = ["auto"]
    with pytest.raises(BundleError) as error:
        phase_skills(document, mapping, value, "draft")
    assert error.value.code == "invalid-input"


def test_namespaced_design_owner_survives_native_reference_rewriting():
    from adaptive_composition import expand
    from test_adaptive_qualification_unit import known

    document, binding = known("design")
    expanded, mapping, _, _ = expand(
        document,
        {key: value for key, value in binding.items() if key != "procedure"},
        "shaped",
        {},
    )
    value = {"target": {"procedure_plan": {}}}
    assert phase_skills(expanded, mapping, value, "shaped-quality") == ["qa"]
    assert phase_skills(expanded, mapping, value, "shaped-discover") == ["interview"]


def adaptive_design(*, conditional=False):
    """Consolidate context/discovery, with optional original-source research."""
    from test_adaptive_qualification_unit import known

    document, mapping = known("design")
    mapping.pop("procedure")
    document["id"] = "aquarium-adapt-design-" + (
        "research" if conditional else "grouped"
    )
    document["version"] = "1"
    definitions = document["node_definitions"]
    discover = definitions["discovery-record"]
    discover["items"].insert(
        0, copy.deepcopy(definitions["context-record"]["items"][0])
    )
    discover["intent"] = (
        "Reconcile original repository authority and requirements together."
    )
    definitions.pop("context-record")
    document["graph"]["entry"] = "discover"
    document["graph"]["nodes"] = [
        row for row in document["graph"]["nodes"] if row["id"] != "capture-context"
    ]
    mapping["nodes"].pop("capture-context")
    for row in document["graph"]["nodes"]:
        for selector in row.get("evidence_from", []):
            if selector["node"] == "capture-context":
                selector["node"] = "discover"
        for route in row.get("routes", {}).values():
            if route["to"] == "capture-context":
                route["to"] = "discover"
    for row in document["graph"]["nodes"]:
        if row["id"] == "discover":
            row.pop("evidence_from", None)
    for row in document["graph"]["nodes"]:
        if row["id"] == "confirm-discovery-evidence-needed-authority":
            row["routes"].pop("capture-context")
            definitions[row["use"]]["options"] = [
                option
                for option in definitions[row["use"]]["options"]
                if option["id"] != "capture-context"
            ]
    for obligation in mapping["obligations"].values():
        for producer in obligation["producers"]:
            if producer["node"] == "capture-context":
                producer["node"] = "discover"
    if "manual_rework" in document:
        document["manual_rework"]["allowed_targets"] = list(
            dict.fromkeys(
                "discover" if node == "capture-context" else node
                for node in document["manual_rework"]["allowed_targets"]
            )
        )
    if conditional:
        discover["items"].append(
            {
                "id": "depth",
                "type": "choice",
                "prompt": "Which actual requirements need original-source research?",
                "required": True,
                "choices": ["bounded", "research"],
            }
        )
        definitions["scope-choice"] = {
            "type": "decision",
            "title": "Resolve requirements depth",
            "objective": "Route current source uncertainty",
            "prompt": "Is further source research due?",
            "reason": {"required": True, "prompt": "Cite original source uncertainty."},
            "options": [
                {
                    "id": value,
                    "label": value,
                    "criteria": "Current original source uncertainty requires further research."
                    if value == "research"
                    else "Original authority and requirements are bounded without further research.",
                    "guards": [
                        {
                            "evidence": {"node": "discover", "item": "depth"},
                            "equals": value,
                        }
                    ],
                }
                for value in ["bounded", "research"]
            ],
        }
        definitions["research-work"] = {
            "type": "action",
            "title": "Research source ambiguity",
            "intent": "Read the approved original source and deliver resolved constraints.",
            "items": [
                {
                    "id": "constraints",
                    "type": "text",
                    "prompt": "Record original source and resolved constraints.",
                    "required": True,
                    "min_length": 1,
                    "max_length": 3000,
                    "multiline": True,
                }
            ],
        }
        for row in document["graph"]["nodes"]:
            if row["id"] == "discover":
                row["next"] = "scope-choice"
            if row["id"] in {"evaluator-discovery", "prepare-design-assessment"}:
                row["evidence_from"].append(
                    {
                        "node": "research-work",
                        "required": False,
                        "items": ["constraints"],
                    }
                )
        document["graph"]["nodes"] += [
            {
                "id": "scope-choice",
                "use": "scope-choice",
                "evidence_from": [
                    {"node": "discover", "required": True, "items": ["depth"]}
                ],
                "routes": {
                    "bounded": {"to": "evaluator-discovery", "effect": "advance"},
                    "research": {"to": "research-work", "effect": "advance"},
                },
            },
            {
                "id": "research-work",
                "use": "research-work",
                "next": "evaluator-discovery",
            },
        ]
        mapping["nodes"]["scope-choice"] = {
            "kind": "decision",
            "role": "coordinator",
            "effects": [],
            "capabilities": [],
        }
        mapping["nodes"]["research-work"] = {
            "kind": "action",
            "role": "executor",
            "effects": ["work"],
            "capabilities": [],
        }
        mapping["obligations"]["evaluator-discovery"]["producers"].append(
            {"node": "research-work", "item": "constraints"}
        )
        mapping.setdefault("semantic_contracts", {})[
            sha256(canonical_json(definitions["research-work"]))
        ] = {
            "roles": ["executor"],
            "effect": "work",
            "basis": "Read scoped original sources and deliver independently assessed constraints.",
            "delivery_items": ["constraints"],
        }
    mapping.setdefault("semantic_contracts", {})[sha256(canonical_json(discover))] = {
        "roles": ["executor"],
        "effect": "work",
        "basis": "Reconcile original authority and discovery in one independently assessed work unit.",
        "delivery_items": [item["id"] for item in discover["items"]],
    }
    return document, mapping


@pytest.mark.parametrize("conditional", [False, True])
def test_real_grouped_and_conditional_design_changes_preserve_obligations(conditional):
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import bound

    document, mapping = adaptive_design(conditional=conditional)
    result = qualify(document, bound(document, mapping))
    assert result["status"] == "compatible", result["issues"]
    assert document["graph"]["entry"] == "discover"
    assert "capture-context" not in mapping["nodes"]
    assert {
        row["node"]
        for row in mapping["obligations"]["evaluator-discovery"]["producers"]
    } == ({"discover", "research-work"} if conditional else {"discover"})
    if conditional:
        routes = next(
            row["routes"]
            for row in document["graph"]["nodes"]
            if row["id"] == "scope-choice"
        )
        assert {route["to"] for route in routes.values()} == {
            "research-work",
            "evaluator-discovery",
        }


def test_conditional_research_requires_actual_selected_producer_evidence():
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import bound

    document, mapping = adaptive_design(conditional=True)
    evaluator = next(
        row for row in document["graph"]["nodes"] if row["id"] == "evaluator-discovery"
    )
    evaluator["evidence_from"] = [
        row for row in evaluator["evidence_from"] if row["node"] != "research-work"
    ]
    assert qualify(document, bound(document, mapping))["status"] == "incompatible"


@pytest.mark.parametrize(
    "focus",
    [
        "Record the original Design scope and combined discovery in one Group.",
        "Retain the approved branch for optional additional source research.",
        "Preserve the independent review of current Design quality evidence.",
    ],
)
def test_adaptive_design_prepare_qualify_retain_and_running_consumer(tmp_path, focus):
    from adaptive_definitions import pair_key
    from test_adaptive_admission_v3_unit import documents
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case
    from test_adaptive_suitability_v3_unit import record_dispatch, report_for

    client, invocation, state, original = retained_pair_case(
        tmp_path, "design", "design", "refactor"
    )
    value = pair_assignment(tmp_path)
    value["work"].update(repository=str(tmp_path), workflow_owner="aquarium:refactor")
    _, group, known_binding = documents("aquarium-design-v3")
    group["purpose"] = focus
    effects = sorted(
        {
            effect
            for members in known_binding["nodes"].values()
            for node in members.values()
            for effect in node["effects"]
        }
    )
    review = {"route": "not-applicable"}
    plan = value["target"]["procedure_plan"]
    locator = "podway/procedures/aquarium-design-v3.yaml"
    plan.update(
        family="design",
        entrypoint="refactor",
        effects=effects,
        review=review,
        source_dispositions={
            locator: focus,
            Path(original["path"]).relative_to(tmp_path).as_posix(): focus,
        },
    )
    value["authority"].update(effects=effects, review=review)
    draft = plan["drafts"][0]
    draft.pop("composition")
    draft.update(kind="author", installed=locator, group_document=group, reason=focus)
    for row in draft["coverage"]:
        row["obligation"] = next(iter(known_binding["obligations"]))
    native = PairOracle(tmp_path)
    value = prepare(tmp_path, value, client=native)["assignment"]
    due = qualify_prepared(tmp_path, value, client=native)
    assert due["status"] == "assessment-required"
    assert not (tmp_path / ".podway").exists()
    report = report_for(record_dispatch(due, value))
    qualified = qualify_prepared(
        tmp_path, value, client=native, assessment=report, retain=True
    )
    assert qualified["status"] == "qualified"
    assert qualified["activation"] == "not-performed"
    retained = qualified["retention"]
    identifier = retained["bundle_id"]
    base_key, group_key = pair_key(retained["binding"])
    assert identifier != original["bundle_id"]
    invocation.update(assignment=value, assessment=report)
    invocation["v3_runtime"].update(
        bundle_id=identifier,
        pairs={identifier: {"base_key": base_key, "group_key": group_key}},
    )
    client.preview_pair = native.preview_pair
    client.pair_identity = native.pair_identity
    state["base"] = dict(zip(("id", "version", "digest"), base_key, strict=True))
    observe_placement(state, retained, "group", "discover")
    result = consume(
        (tmp_path, invocation, client, state, retained), entrypoint="refactor"
    )
    assert result["status"] == "active"
    assert result["expected"]["bundle_id"] == identifier
    assert result["expected"]["operation"]["node"] == "group/discover"
    assert result["operation"]["role"] == "executor"
    assert state["selection"]["definition_digest"] == group_key[2]


def test_semantic_application_capability_cannot_be_hidden_by_phase_map(design):
    from adaptive_execution import design_phase
    from test_adaptive_qualification_unit import known

    document, mapping = known("design")
    value = design[1]["assignment"]
    value["target"]["procedure_plan"]["design_phases"] = {
        "apply-documents": "discovery"
    }
    with pytest.raises(BundleError) as error:
        design_phase(document, mapping, value, "apply-documents")
    assert error.value.code == "incompatible"


def test_explicit_selected_technical_route_is_preserved_and_mismatch_stops(design):
    client = design[2]
    for route in ("herdr", "waived"):
        with pytest.raises(BundleError) as error:
            consume(design, route=route)
        assert error.value.code == "incompatible"
    assert client.health_calls == 0
    assert consume(design, route="not-applicable")["status"] == "prepared"


def review_design():
    from test_adaptive_qualification_unit import with_review

    document, mapping = adaptive_design()
    body = {
        "type": "action",
        "title": "Retain selected review handoff",
        "intent": "Index complete selected review results without changing product or documents.",
        "items": [
            {
                "id": "review-summary",
                "type": "text",
                "prompt": "Reference complete selected review and retained original findings.",
                "required": True,
                "min_length": 1,
                "max_length": 3000,
                "multiline": True,
            }
        ],
    }
    document["node_definitions"]["assess"] = body
    for row in document["graph"]["nodes"]:
        if row.get("next") == "evaluator-design":
            row["next"] = "assess"
    document["graph"]["nodes"].append(
        {"id": "assess", "use": "assess", "next": "evaluator-design"}
    )
    mapping["nodes"]["assess"] = {
        "kind": "action",
        "role": "coordinator",
        "effects": [],
        "capabilities": [],
    }
    contracts = {
        sha256(canonical_json(body)): {
            "roles": ["coordinator"],
            "effect": "evidence",
            "basis": "Bounded selected-review index; no product mutation or authority is granted.",
            "delivery_items": ["review-summary"],
        }
    }
    document, mapping, context = with_review(
        document, mapping, {"operation_contracts": contracts}
    )
    mapping.setdefault("semantic_contracts", {}).update(
        context.pop("operation_contracts")
    )
    context["review_required"] = True
    return document, mapping, context


def test_genuinely_review_capable_design_preserves_route_result_and_recovery():
    from adaptive_qualification import qualify
    from test_adaptive_qualification_unit import bound

    document, mapping, context = review_design()
    binding = bound(document, mapping)
    assert qualify(document, binding, context=context)["status"] == "compatible"
    selected = next(
        row for row in document["graph"]["nodes"] if row["id"] == "check-review"
    )
    selected["evidence_from"][0]["items"].remove("route-binding-result")
    assert (
        qualify(document, bound(document, mapping), context=context)["status"]
        == "incompatible"
    )


def test_git_backed_project_subdirectory_does_not_silently_opt_out(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    child = tmp_path / "project"
    child.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            str(ROOT / "plugins/aquarium/shared/manage_adaptive_procedure.py"),
            "context",
            "--repository",
            str(child),
            "--root",
            "definitions",
            "--entrypoint",
            "new-project",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "missing-prerequisite"
    assert list(child.iterdir()) == []


@pytest.mark.parametrize(
    "entrypoint,optout",
    [
        ("new-project", False),
        ("new-project", True),
        ("new-feature", True),
        ("refactor", True),
    ],
)
@pytest.mark.parametrize("mode", ["plan-only", "prepare"])
def test_preparation_api_and_public_cli_branch_before_source_selection(
    tmp_path, monkeypatch, entrypoint, optout, mode
):
    import adaptive_preparation

    value = assignment(tmp_path, mode=mode)
    value["target"]["procedure_plan"].update(family="design", entrypoint=entrypoint)
    snapshot = {
        str(path.relative_to(tmp_path)): path.read_bytes() if path.is_file() else None
        for path in tmp_path.rglob("*")
    }

    def no_selection(*args, **kwargs):
        pytest.fail("Inapplicable Design reached source selection/rendering")

    monkeypatch.setattr(adaptive_preparation, "select", no_selection)
    result = prepare(tmp_path, value, client=object(), bootstrap=True, opt_out=optout)
    assert result["status"] == "podway-inapplicable"
    argv = [
        sys.executable,
        "-S",
        str(ROOT / "plugins/aquarium/shared/prepare_adaptive_procedure.py"),
        "--repository",
        str(tmp_path),
        "--assignment",
        "-",
        "--bootstrap",
        "--podway",
        str(tmp_path / "must-not-run"),
    ]
    if optout:
        argv.append("--podway-opt-out")
    public = subprocess.run(
        argv, input=json.dumps(value), capture_output=True, text=True, check=False
    )
    assert public.returncode == 0, public.stderr
    assert json.loads(public.stdout)["status"] == "podway-inapplicable"
    assert public.stderr == ""
    assert snapshot == {
        str(path.relative_to(tmp_path)): path.read_bytes() if path.is_file() else None
        for path in tmp_path.rglob("*")
    }


@pytest.mark.parametrize(
    "case",
    ["relative-git", "relative-nongit", "linked-git", "linked-nongit", "home-git"],
)
def test_repository_applicability_normalizes_actual_scope_before_any_native_or_source_work(
    tmp_path, monkeypatch, case
):
    import adaptive_preparation

    git_root, nongit = tmp_path / "git", tmp_path / "nongit"
    subprocess.run(["git", "init", "-q", str(git_root)], check=True)
    child = git_root / "nested"
    child.mkdir()
    nongit.mkdir()
    value = assignment(git_root)
    value["target"]["procedure_plan"].update(family="design", entrypoint="new-project")
    value["work"]["repository"] = str(git_root)
    git_backed = case in {"relative-git", "linked-git", "home-git"}
    cwd = child if case == "relative-git" else git_root
    if case == "relative-git":
        scope = "."
    elif case == "relative-nongit":
        scope = "../nongit"
    elif case == "home-git":
        scope = "~/" + os.path.relpath(child, Path.home())
    else:
        link = tmp_path / "linked" if git_backed else git_root / "linked"
        link.symlink_to(child if git_backed else nongit, target_is_directory=True)
        scope = str(link)
    snapshot = {
        str(path.relative_to(tmp_path)): path.read_bytes() if path.is_file() else None
        for path in tmp_path.rglob("*")
    }
    for script in ["manage_adaptive_procedure.py", "prepare_adaptive_procedure.py"]:
        argv = [sys.executable, "-S", str(ROOT / "plugins/aquarium/shared" / script)]
        if script.startswith("manage"):
            argv += [
                "context",
                "--repository",
                scope,
                "--root",
                "definitions",
                "--entrypoint",
                "new-project",
            ]
        else:
            argv += ["--repository", scope, "--assignment", "-"]
        result = subprocess.run(
            argv,
            cwd=cwd,
            input=json.dumps(value),
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == (2 if git_backed else 0), result.stderr
        assert json.loads(result.stdout)["status"] == (
            "missing-prerequisite" if git_backed else "podway-inapplicable"
        )
        assert result.stderr == ""

    class BoundaryReached(Exception):
        pass

    def selected(*args, **kwargs):
        raise BoundaryReached

    class Native:
        generation = 3

        def health(self):
            raise BoundaryReached

    monkeypatch.setattr(adaptive_preparation, "select", selected)
    monkeypatch.chdir(cwd)
    if git_backed:
        with pytest.raises(BoundaryReached):
            prepare(scope, value)
        with pytest.raises(BundleError, match="Scoped invocation differs|requirement"):
            execution_context(
                scope,
                roots=[],
                entrypoint="new-project",
                qualification={"assignment": value},
                client=Native(),
            )
    else:
        assert prepare(scope, value)["status"] == "podway-inapplicable"
        assert (
            execution_context(
                scope,
                roots=[],
                entrypoint="new-project",
                qualification={"assignment": value},
                client=Native(),
            )["status"]
            == "podway-inapplicable"
        )
    assert snapshot == {
        str(path.relative_to(tmp_path)): path.read_bytes() if path.is_file() else None
        for path in tmp_path.rglob("*")
    }


@pytest.mark.parametrize(
    "entrypoint", [None, "task-handler", "war-room", "unsupported"]
)
def test_design_only_optout_rejects_invalid_or_missing_entrypoints_before_calls(
    tmp_path, monkeypatch, entrypoint
):
    import adaptive_preparation

    value = assignment(tmp_path)
    plan = value["target"]["procedure_plan"]
    if entrypoint is None:
        plan.pop("entrypoint")
    else:
        plan["entrypoint"] = entrypoint

    def no_source(*args, **kwargs):
        pytest.fail("Invalid Design opt-out reached source selection")

    class NoNative:
        def health(self):
            pytest.fail("Invalid Design opt-out reached native health")

    monkeypatch.setattr(adaptive_preparation, "select", no_source)
    with pytest.raises(BundleError) as preparation:
        prepare(tmp_path, value, client=NoNative(), opt_out=True)
    assert preparation.value.code == "invalid-arguments"
    with pytest.raises(BundleError) as execution:
        execution_context(
            tmp_path,
            roots=[],
            entrypoint=entrypoint,
            qualification=None,
            client=NoNative(),
            opt_out=True,
        )
    assert execution.value.code == "invalid-arguments"
    for script in ["manage_adaptive_procedure.py", "prepare_adaptive_procedure.py"]:
        argv = [sys.executable, "-S", str(ROOT / "plugins/aquarium/shared" / script)]
        if script.startswith("manage"):
            argv += ["context", "--repository", str(tmp_path)]
            if entrypoint is not None:
                argv += ["--entrypoint", entrypoint]
        else:
            argv += ["--repository", str(tmp_path), "--assignment", "-"]
        argv += ["--podway-opt-out"]
        result = subprocess.run(
            argv, input=json.dumps(value), capture_output=True, text=True, check=False
        )
        assert result.returncode == 2
        assert json.loads(result.stdout)["status"] == "invalid-arguments"
        assert result.stderr == ""


@pytest.mark.parametrize("applied", [False, True])
@pytest.mark.parametrize("symlink", [False, True])
def test_absent_approved_targets_validate_existing_parent_chain_without_creating_directories(
    tmp_path, applied, symlink
):
    repo, outside = tmp_path / "repo", tmp_path / "outside"
    repo.mkdir()
    outside.mkdir()
    if symlink:
        (repo / "docs").symlink_to(outside, target_is_directory=True)
    target = {
        "before": sha256(b"old") if applied else None,
        "after": None if applied else sha256(b"new"),
    }
    proposed = {
        "diff": "Complete approved document change",
        "targets": {"docs/plans/new.md": target},
    }
    approval = {
        "source": "user",
        "decision": "approved",
        "proposal": copy.deepcopy(proposed),
    }
    if symlink:
        with pytest.raises(BundleError) as error:
            application(repo, proposed, approval, applied=applied)
        assert error.value.code == "unsafe"
    else:
        assert application(repo, proposed, approval, applied=applied)["status"] == (
            "verified-applied" if applied else "approved-current"
        )
        assert not (repo / "docs").exists()
    assert list(outside.iterdir()) == []


def test_tilde_plan_only_reads_actual_requirement_and_source_bytes_in_api_and_cli(
    design_preparation,
):
    repository, original, _ = design_preparation
    value = copy.deepcopy(original)
    value["target"]["procedure_plan"]["mode"] = "plan-only"
    scope = "~/" + os.path.relpath(repository, Path.home())
    snapshot = {
        str(path.relative_to(repository)): path.read_bytes() if path.is_file() else None
        for path in repository.rglob("*")
    }
    direct = prepare(scope, value)
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "plugins/aquarium/shared/prepare_adaptive_procedure.py"),
            "--repository",
            scope,
            "--assignment",
            "-",
        ],
        input=json.dumps(value),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    actual = json.loads(result.stdout)
    for observed in [direct, actual]:
        assert observed["status"] == "planned"
        assert observed["selection"]["kind"] == "reuse"
        assert set(observed["selection"]["coverage_plan"]["criteria"]) == {
            "original:delivery",
            "original:omitted",
        }
        assert observed["writes"] == []
    assert snapshot == {
        str(path.relative_to(repository)): path.read_bytes() if path.is_file() else None
        for path in repository.rglob("*")
    }


def test_tilde_prepared_api_uses_the_actual_source_scope_and_matching_client(
    design_preparation,
):
    repository, value, client = design_preparation
    scope = "~/" + os.path.relpath(repository, Path.home())
    result = prepare(scope, copy.deepcopy(value), client=client)
    assert result["status"] == "prepared"
    target = result["assignment"]["target"]["prepared_definition"]
    for field, name in (
        ("source_path", "design source with spaces.yaml"),
        ("group_path", "design group with spaces.yaml"),
    ):
        path = Path(target[field])
        assert path.is_relative_to(repository)
        assert path.read_bytes() == (repository / name).read_bytes()
    assert result["binding"]["base"]["id"] == "aquarium-design-v3"


@pytest.mark.parametrize("lifecycle", ["prepared", "running"])
def test_tilde_execution_resolves_the_actual_retained_bundle_beyond_health(
    design, lifecycle, monkeypatch, capsys
):
    import adaptive_admission
    import manage_adaptive_procedure
    from test_adaptive_recovery_matrix_unit import observe_placement

    repository, qualification, client, observation, retained = design
    scope = "~/" + os.path.relpath(repository, Path.home())
    if lifecycle == "running":
        observe_placement(observation, retained, "group", "discover")
    path = repository / "invocation.json"
    path.write_text(json.dumps(qualification))
    monkeypatch.setattr(
        adaptive_admission, "NativeClient", lambda *_args, **_kwargs: client
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure",
            "context",
            "--repository",
            scope,
            "--root",
            "definitions",
            "--entrypoint",
            "new-feature",
            "--qualification",
            str(path),
        ],
    )
    assert manage_adaptive_procedure.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == ("prepared" if lifecycle == "prepared" else "active")
    assert result["expected"]["bundle_id"] == retained["bundle_id"]
    assert result["expected"]["cursor"] == observation["cursor"]


def test_preparation_cli_constructs_client_with_expanded_target_before_actual_preparation(
    design_preparation, monkeypatch, capsys
):
    import io

    import adaptive_admission
    import prepare_adaptive_procedure

    repository, value, client = design_preparation
    scope = "~/" + os.path.relpath(repository, Path.home())
    constructed = []

    def factory(actual_repository, executable, *, generation):
        constructed.append((actual_repository, executable, generation))
        assert Path(actual_repository) == repository
        return client

    monkeypatch.setattr(adaptive_admission, "NativeClient", factory)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(value)))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prepare_adaptive_procedure.py",
            "--repository",
            scope,
            "--assignment",
            "-",
            "--podway",
            "synthetic-source-only-client",
        ],
    )
    assert prepare_adaptive_procedure.main() == 0
    actual = json.loads(capsys.readouterr().out)
    assert constructed == [(str(repository), "synthetic-source-only-client", 3)]
    assert actual["status"] == "prepared"
    assert Path(
        actual["assignment"]["target"]["prepared_definition"]["source_path"]
    ).is_relative_to(repository)


@pytest.mark.parametrize("source", ["epic-delegation", None, "unknown"])
@pytest.mark.parametrize("applied", [False, True])
def test_design_default_application_preserves_user_only_approval(
    tmp_path, source, applied
):
    value, approval = proposal(tmp_path)
    if applied:
        (tmp_path / "README.md").write_text("Approved\n")
    if source is None:
        approval.pop("source")
    else:
        approval["source"] = source
    assert (
        application(tmp_path, value, approval, applied=applied)["status"]
        == "approval-required"
    )


@pytest.mark.parametrize("entrypoint", ["new-feature", "new-project", "refactor"])
def test_scoped_writes_need_feature_entrypoint_and_new_capability(design, entrypoint):
    from adaptive_design import context

    root, data, _, _, _ = design
    assignment = data["assignment"]
    assignment["target"]["procedure_plan"]["entrypoint"] = entrypoint
    value, _ = proposal(root)
    grant = {
        "source": "user",
        "decision": "approved",
        "reference": "actual request",
        "work": {
            key: assignment["work"].get(key)
            for key in ("repository", "roadmap", "epic")
        },
        "paths": {"README.md": ["update"]},
    }
    assignment["authority"]["document_write"] = grant
    assignment["target"]["design"] = {"targets": value["targets"]}
    if entrypoint != "new-feature":
        with pytest.raises(BundleError):
            context(root, assignment, "application", scoped=True)
        return
    assert (
        context(root, assignment, "application", scoped=False)["application"]["status"]
        == "approval-required"
    )
    current = context(root, assignment, "application", scoped=True)
    assert current["application"]["status"] == "approved-current"
    assert current["accepted"] is False
    (root / "README.md").write_text("Concurrent user edit")
    assert (
        context(root, assignment, "application", scoped=True)["application"]["status"]
        == "reconciliation-required"
    )
    assert (root / "README.md").read_text() == "Concurrent user edit"
    (root / "README.md").write_text("Approved\n")
    assignment["target"]["design"]["applied"] = True
    assert (
        context(root, assignment, "application", scoped=True)["application"]["status"]
        == "verified-applied"
    )
    assignment["authority"]["document_acceptance"] = {
        "source": "user",
        "decision": "accepted",
        "reference": "actual acceptance",
        "files": {"README.md": value["targets"]["README.md"]["after"]},
    }
    assert context(root, assignment, "application", scoped=True)["accepted"] is True
    assignment["authority"]["document_write"]["paths"] = {}
    with pytest.raises(BundleError):
        context(root, assignment, "application", scoped=True)


def test_scoped_document_acceptance_tracks_applied_content_before_goal(design):
    from adaptive_design import context

    root, data, _, _, _ = design
    assignment = data["assignment"]
    value, _ = proposal(root)
    assignment["authority"]["document_write"] = feature_grant(
        assignment, {"README.md": ["update"]}
    )
    assignment["target"]["design"] = {"targets": value["targets"]}

    def current():
        return context(root, assignment, "application", scoped=True)

    assert current()["application"]["status"] == "approved-current"
    assert current()["accepted"] is False
    (root / "README.md").write_text("Approved\n")
    assignment["target"]["design"]["applied"] = True
    assert current()["application"]["status"] == "verified-applied"
    assert current()["accepted"] is False
    assignment["authority"]["document_acceptance"] = {
        "source": "user",
        "decision": "accepted",
        "reference": "actual content review",
        "files": {"README.md": value["targets"]["README.md"]["after"]},
    }
    assert current()["accepted"] is True
    assignment["target"]["design"].pop("applied")
    assert current()["application"]["status"] == "reconciliation-required"
    assignment["target"]["design"]["applied"] = True
    assignment["authority"]["document_acceptance"]["files"]["README.md"] = sha256(
        b"stale"
    )
    assert current()["accepted"] is False


def test_fresh_scoped_binding_does_not_fall_back_to_prior_diff_approval(design):
    from adaptive_design import context

    root, data, _, _, _ = design
    proposed, approved = proposal(root)
    assignment = data["assignment"]
    assignment["authority"]["document_approval"] = approved
    assignment["target"]["design"] = {
        "proposal": proposed,
        "targets": proposed["targets"],
    }
    observed = context(root, assignment, "application", scoped=True)
    assert observed["application"]["status"] == "approval-required"
    assert observed.get("accepted", False) is False
    assert (root / "README.md").read_text() == "Original\n"


def feature_grant(assignment, paths):
    return {
        "source": "user",
        "decision": "approved",
        "reference": "Actual feature document request",
        "work": {
            key: assignment["work"].get(key)
            for key in ("repository", "roadmap", "epic")
        },
        "paths": paths,
    }


@pytest.mark.parametrize("entrypoint", ["new-feature", "new-project", "refactor"])
def test_opt_out_reports_the_entrypoints_document_contract(tmp_path, entrypoint):
    from adaptive_entrypoint import branch

    expected = "scoped-worktree" if entrypoint == "new-feature" else "exact-diff"
    assert branch(tmp_path, entrypoint, opt_out=True)["document_write_mode"] == expected
    value = assignment(tmp_path, mode="prepare")
    value["target"]["procedure_plan"].update(family="design", entrypoint=entrypoint)
    prepared = prepare(tmp_path, value, client=object(), opt_out=True)
    resolved = execution_context(
        tmp_path,
        roots=[],
        entrypoint=entrypoint,
        qualification={},
        client=object(),
        opt_out=True,
    )
    for result in (prepared, resolved):
        assert result["status"] == "podway-inapplicable"
        assert result["dispatch"] is None
        assert result["document_write_mode"] == expected


def test_created_document_can_be_corrected_under_its_original_scope(design):
    from adaptive_design import context

    root, data, _, _, _ = design
    value = data["assignment"]
    value["authority"]["document_write"] = feature_grant(
        value, {"dossier.md": ["create"]}
    )
    first = {"dossier.md": {"before": None, "after": sha256(b"First draft")}}
    value["target"]["design"] = {"targets": first}
    assert context(root, value, "application", scoped=True)["application"][
        "status"
    ] == ("approved-current")
    (root / "dossier.md").write_bytes(b"First draft")
    corrected = {
        "dossier.md": {"before": sha256(b"First draft"), "after": sha256(b"Corrected")}
    }
    value["target"]["design"] = {
        "targets": corrected,
        "changes": [
            {"document_write": value["authority"]["document_write"], "targets": first}
        ],
    }
    result = context(root, value, "application", scoped=True)
    assert result["application"]["status"] == "approved-current"
    assert result["accepted"] is False
    (root / "dossier.md").write_bytes(b"Concurrent user edit")
    assert context(root, value, "application", scoped=True)["application"][
        "status"
    ] == ("reconciliation-required")
    assert (root / "dossier.md").read_bytes() == b"Concurrent user edit"
    (root / "dossier.md").write_bytes(b"Corrected")
    value["target"]["design"]["applied"] = True
    assert context(root, value, "application", scoped=True)["application"][
        "status"
    ] == ("verified-applied")
    assert context(root, value, "application", scoped=True)["accepted"] is False


@pytest.mark.parametrize(
    "fault",
    [
        "no-history",
        "existing-file",
        "discontinuous",
        "wrong-work",
        "unapproved",
        "delete",
    ],
)
def test_create_revision_does_not_expand_scope(tmp_path, fault):
    from adaptive_design import scoped_targets

    value = assignment(tmp_path, mode="prepare")
    grant = feature_grant(value, {"dossier.md": ["create"]})
    initial = {"dossier.md": {"before": None, "after": sha256(b"First")}}
    history = [{"document_write": copy.deepcopy(grant), "targets": initial}]
    targets = {"dossier.md": {"before": sha256(b"First"), "after": sha256(b"Second")}}
    if fault == "no-history":
        history = []
    elif fault == "existing-file":
        initial["dossier.md"]["before"] = sha256(b"Existing user file")
    elif fault == "discontinuous":
        targets["dossier.md"]["before"] = sha256(b"Unrecorded edit")
    elif fault == "wrong-work":
        history[0]["document_write"]["work"]["epic"] = "EPIC-999"
    elif fault == "unapproved":
        history[0]["document_write"]["decision"] = "rejected"
    elif fault == "delete":
        targets["dossier.md"]["after"] = None
    with pytest.raises(BundleError):
        scoped_targets(value["work"], targets, grant, changes=history)


@pytest.mark.parametrize("node", ["assess-goal", "closeout"])
@pytest.mark.parametrize("applied", [False, True])
def test_negative_design_path_does_not_claim_content_acceptance(design, node, applied):
    from adaptive_design import context
    from test_adaptive_recovery_matrix_unit import observe_placement

    root, data, _, state, retained = design
    value = data["assignment"]
    proposed, _ = proposal(root)
    value["authority"]["document_write"] = feature_grant(
        value, {"README.md": ["update"]}
    )
    value["target"]["design"] = {"targets": proposed["targets"], "applied": applied}
    if applied:
        (root / "README.md").write_text("Approved\n")
    evidence = context(root, value, "application", scoped=True)
    assert evidence["accepted"] is False
    assert evidence["application"]["status"] == (
        "verified-applied" if applied else "approved-current"
    )
    observe_placement(state, retained, "base", node)
    state["goal"] = {"outcome": "not-achieved"}
    result = consume(design)
    assert result["expected"]["operation"]["node"] == f"base/{node}"
    assert result["operation"]["role"] == "coordinator"
    assert result["goal"]["outcome"] == "not-achieved"
    assert not any(row.get("effect") == "commit" for row in result["affordances"])


def test_applied_acceptance_waits_for_a_current_positive_final_assessment():
    from test_procedure_alignment_contracts import (
        guards_match,
        nodes,
        options,
    )

    document = historical_design_document()
    graph = nodes(document)
    review = options(document, graph["review-applied"]["use"])
    final = {
        ("evaluator-design", "evaluator-goal-outcome"): "not-achieved",
        ("evaluator-design", "evaluator-verdict"): "evidence-needed",
        ("evaluator-design", "evaluator-unmet-criteria"): 0,
        ("evaluator-design", "evaluator-unverified-criteria"): 1,
    }
    assert not guards_match(review["accepted"], final)
    assert guards_match(review["reassess"], final)
    assert graph["review-applied"]["routes"]["reassess"] == {
        "to": "prepare-design-assessment",
        "effect": "rework",
    }
    final.update(
        {
            ("evaluator-design", "evaluator-goal-outcome"): "achieved",
            ("evaluator-design", "evaluator-verdict"): "pass",
            ("evaluator-design", "evaluator-unverified-criteria"): 0,
        }
    )
    assert guards_match(review["accepted"], final)
    assert graph["review-applied"]["routes"]["accepted"] == {
        "to": "assess-goal",
        "effect": "advance",
    }
    for field, value in (
        ("evaluator-verdict", "evidence-needed"),
        ("evaluator-goal-outcome", "not-achieved"),
        ("evaluator-unmet-criteria", 1),
        ("evaluator-unverified-criteria", 1),
    ):
        stale = {**final, ("evaluator-design", field): value}
        assert not guards_match(review["accepted"], stale)


def test_negative_path_has_no_success_option_and_preserves_native_negative_guards():
    from test_procedure_alignment_contracts import (
        guards_match,
        nodes,
        options,
    )

    document = historical_design_document()
    graph = nodes(document)
    assert (
        graph["review-applied"]["routes"]["not-accepted"]["to"]
        == "assess-unaccepted-goal"
    )
    assert graph["review-applied"]["routes"]["reassess"] == {
        "to": "prepare-design-assessment",
        "effect": "rework",
    }
    entry = options(document, graph["review-applied"]["use"])["not-accepted"]
    assert not guards_match(entry, {})
    assert not guards_match(
        entry, {("evaluator-design", "evaluator-goal-outcome"): "achieved"}
    )
    goal = options(document, graph["assess-unaccepted-goal"]["use"])
    assert set(goal) == {"achieved", "not-achieved", "superseded"}
    assert guards_match(
        goal["achieved"],
        {("evaluator-design", "evaluator-goal-outcome"): "achieved"},
    )
    assert graph["assess-unaccepted-goal"]["routes"]["achieved"] == {
        "to": "review-applied",
        "effect": "rework",
    }
    for outcome in ("not-achieved", "superseded"):
        assert guards_match(
            entry, {("evaluator-design", "evaluator-goal-outcome"): outcome}
        )
        assert not guards_match(goal[outcome], {})
        assert not guards_match(
            goal[outcome], {("evaluator-design", "evaluator-goal-outcome"): "achieved"}
        )
        assert guards_match(
            goal[outcome], {("evaluator-design", "evaluator-goal-outcome"): outcome}
        )
        assert (
            graph["assess-unaccepted-goal"]["routes"][outcome]["to"]
            == "closeout-unaccepted"
        )


@pytest.mark.parametrize("node", ["assess-goal", "closeout"])
def test_success_capable_paths_still_require_actual_acceptance(design, node):
    from adaptive_design import requires_content_acceptance
    from test_adaptive_qualification_unit import known

    document, mapping = known("design")
    assert requires_content_acceptance(document, mapping, node) is True
    assert design[2].health_calls == 0


@pytest.mark.parametrize("generation", [1, 2])
def test_retained_binding_rejects_scoped_authority_at_execution(design, generation):
    value = design[1]["assignment"]
    value["authority"]["document_write"] = feature_grant(
        value, {"README.md": ["update"]}
    )
    value["target"]["prepared_definition"] = {
        "generation": generation,
        "procedure": {"id": "aquarium-design-v2"},
    }
    with pytest.raises(BundleError, match="Legacy prepared definitions") as error:
        consume(design)
    assert error.value.code == "incompatible"
    assert design[2].health_calls == 0


def test_historical_application_phase_fallback_preserves_archived_evidence(design):
    from adaptive_design import OPERATIONS
    from adaptive_execution import design_phase
    from test_adaptive_qualification_unit import known

    document, binding = known("design")
    binding["nodes"]["apply-documents"]["capabilities"] = []
    assert (
        design_phase(document, binding, design[1]["assignment"], "apply-documents")
        == "application"
    )
    body = document["node_definitions"]["application-record"]
    assert OPERATIONS[sha256(canonical_json(body))] == "application"


@pytest.mark.parametrize("owner", ["aquarium:epic-handler", "aquarium:epic-squad"])
def test_scoped_caller_return_waits_for_applied_content_and_separate_commit(
    design, owner
):
    from adaptive_design import context

    root, data, _, _, _ = design
    value = data["assignment"]
    proposed, _ = proposal(root)
    (root / "README.md").write_text("Approved\n")
    value["authority"]["document_write"] = feature_grant(
        value, {"README.md": ["update"]}
    )
    value["target"]["design"] = {
        "targets": proposed["targets"],
        "applied": True,
        "commit_required": False,
        "caller": {
            "workflow_owner": owner,
            "mode": "execute",
            "profiles": {},
            **{
                key: value["work"].get(key) for key in ("repository", "roadmap", "epic")
            },
        },
    }
    current = context(root, value, "application", scoped=True)
    assert current["collaboration_return"]["status"] == "document-review-required"
    value["authority"]["document_acceptance"] = {
        "source": "user",
        "decision": "accepted",
        "reference": "Actual file review",
        "files": {"README.md": proposed["targets"]["README.md"]["after"]},
    }
    current = context(root, value, "application", scoped=True)
    assert current["collaboration_return"]["status"] == "new-conversation-required"
    value["target"]["design"]["commit_required"] = True
    current = context(root, value, "application", scoped=True)
    assert current["collaboration_return"]["status"] == "delivery-input-commit-required"


def test_only_negative_boundaries_can_bypass_acceptance():
    from adaptive_design import requires_content_acceptance

    document = {
        "graph": {
            "nodes": [
                {"id": "negative", "routes": {"stop": {"to": "close"}}},
                {"id": "close", "terminal": True},
            ]
        }
    }
    binding = {
        "goal_assessments": [{"node": "negative", "outcomes": {"stop": "not_achieved"}}]
    }
    assert requires_content_acceptance(document, binding, "close") is False
    binding["goal_assessments"][0]["outcomes"]["done"] = "achieved"
    assert requires_content_acceptance(document, binding, "close") is True
    binding["goal_assessments"] = []
    assert requires_content_acceptance(document, binding, "close") is True


@pytest.mark.parametrize(
    "mutation",
    ["none", "entry", "manual", "unguarded", "reference", "optional", "extra-entry"],
)
def test_native_three_outcome_goal_requires_proven_negative_entry(mutation):
    from adaptive_design import requires_content_acceptance

    document = historical_design_document()
    placements = {row["id"]: row for row in document["graph"]["nodes"]}
    definitions = document["node_definitions"]
    binding = {
        "goal_assessments": [
            {
                "node": name,
                "outcomes": definitions[placements[name]["use"]]["assessment"][
                    "outcomes"
                ],
            }
            for name in ("assess-goal", "assess-unaccepted-goal")
        ]
    }
    boundary = "assess-unaccepted-goal"
    if mutation == "entry":
        document["graph"]["entry"] = boundary
    elif mutation == "manual":
        document["manual_rework"]["allowed_targets"].append(boundary)
    elif mutation == "unguarded":
        definitions[placements["review-applied"]["use"]]["options"][2]["guards"] = []
    elif mutation == "reference":
        definitions[placements[boundary]["use"]]["options"][0]["guards"][0]["evidence"][
            "item"
        ] = "another-outcome"
    elif mutation == "optional":
        placements[boundary]["evidence_from"][1]["required"] = False
    elif mutation == "extra-entry":
        document["graph"]["nodes"].append({"id": "unguarded-entry", "next": boundary})
    for node in (boundary, "closeout-unaccepted"):
        assert requires_content_acceptance(document, binding, node) is (
            mutation != "none"
        )
    for node in ("assess-goal", "closeout"):
        assert requires_content_acceptance(document, binding, node) is True


def test_create_revision_requires_the_current_grant_as_well_as_history(tmp_path):
    from adaptive_design import scoped_targets

    value = assignment(tmp_path, mode="prepare")
    grant = feature_grant(value, {"dossier.md": ["create"]})
    first = {"dossier.md": {"before": None, "after": sha256(b"First")}}
    second = {"dossier.md": {"before": sha256(b"First"), "after": sha256(b"Second")}}
    history = [{"document_write": grant, "targets": first}]
    denied = {**grant, "paths": {}}
    with pytest.raises(BundleError):
        scoped_targets(value["work"], second, denied, changes=history)
    assert (
        scoped_targets(value["work"], second, None, changes=history)["status"]
        == "approval-required"
    )


def test_final_acceptance_covers_every_applied_round_and_preserves_other_edits(design):
    from adaptive_design import context

    root, data, _, _, _ = design
    value = data["assignment"]
    first = {
        "one.md": {"before": None, "after": sha256(b"One")},
        "two.md": {"before": None, "after": sha256(b"Two")},
    }
    grant = feature_grant(value, {"one.md": ["create"], "two.md": ["create"]})
    value["authority"]["document_write"] = grant
    second = {"two.md": {"before": sha256(b"Two"), "after": sha256(b"Corrected")}}
    value["target"]["design"] = {
        "targets": second,
        "applied": True,
        "changes": [{"document_write": grant, "targets": first}],
    }
    (root / "one.md").write_bytes(b"One")
    (root / "two.md").write_bytes(b"Corrected")
    acceptance = {
        "source": "user",
        "decision": "accepted",
        "reference": "Actual file review",
        "files": {"two.md": sha256(b"Corrected")},
    }
    value["authority"]["document_acceptance"] = acceptance
    result = context(root, value, "application", scoped=True)
    assert result["application"]["status"] == "verified-applied"
    assert set(result["application"]["targets"]) == {"one.md", "two.md"}
    assert result["accepted"] is False
    acceptance["files"]["one.md"] = sha256(b"One")
    assert context(root, value, "application", scoped=True)["accepted"] is True
    (root / "one.md").write_bytes(b"Concurrent user edit")
    assert context(root, value, "application", scoped=True)["application"][
        "status"
    ] == ("reconciliation-required")
    assert (root / "one.md").read_bytes() == b"Concurrent user edit"


@pytest.mark.parametrize("existing", [False, True])
def test_observed_user_edit_is_preserved_while_the_session_continues(design, existing):
    from adaptive_design import context

    root, data, _, _, _ = design
    value = data["assignment"]
    path = root / "dossier.md"
    if existing:
        path.write_bytes(b"Original document")
    initial = sha256(path.read_bytes()) if existing else None
    grant = feature_grant(value, {"dossier.md": ["update" if existing else "create"]})
    value["authority"]["document_write"] = grant
    first = {"dossier.md": {"before": initial, "after": sha256(b"Draft A")}}
    value["target"]["design"] = {"targets": first}

    def current():
        return context(root, value, "application", scoped=True)

    assert current()["application"]["status"] == "approved-current"
    path.write_bytes(b"Draft A")
    value["target"]["design"]["changes"] = [{"document_write": grant, "targets": first}]
    value["target"]["design"]["targets"] = {
        "dossier.md": {"before": sha256(b"Draft A"), "after": sha256(b"Old correction")}
    }
    path.write_bytes(b"Draft A\nUser edit retained")
    assert current()["application"]["status"] == "reconciliation-required"
    user_image = sha256(path.read_bytes())
    value["target"]["design"]["changes"].append(
        {
            "document_write": grant,
            "targets": {
                "dossier.md": {"before": sha256(b"Draft A"), "after": user_image}
            },
            "origin": {"source": "user", "reference": "Observed fixture user edit"},
        }
    )
    final = path.read_bytes() + b"\nAgent correction"
    final_image = sha256(final)
    value["target"]["design"]["targets"] = {
        "dossier.md": {"before": user_image, "after": final_image}
    }
    assert current()["application"]["status"] == "approved-current"
    assert path.read_bytes() == b"Draft A\nUser edit retained"
    path.write_bytes(final)
    value["target"]["design"]["applied"] = True
    assert current()["application"]["status"] == "verified-applied"
    assert current()["accepted"] is False
    value["authority"]["document_acceptance"] = {
        "source": "user",
        "decision": "accepted",
        "reference": "Fixture final file review",
        "files": {"dossier.md": final_image},
    }
    assert current()["accepted"] is True
    assert b"User edit retained" in path.read_bytes()


@pytest.mark.parametrize("decision", ["rejected", "superseded"])
def test_final_evaluator_receives_the_original_user_review_decision(design, decision):
    from adaptive_design import context
    from test_adaptive_recovery_matrix_unit import observe_placement

    root, data, _, observation, retained = design
    value = data["assignment"]
    proposed, _ = proposal(root)
    (root / "README.md").write_text("Approved\n")
    value["authority"]["document_write"] = feature_grant(
        value, {"README.md": ["update"]}
    )
    review = {
        "source": "user",
        "decision": decision,
        "reference": "Fixture original user decision",
        "files": {"README.md": proposed["targets"]["README.md"]["after"]},
    }
    value["authority"]["document_acceptance"] = review
    value["target"]["design"] = {"targets": proposed["targets"], "applied": True}
    observe_placement(observation, retained, "base", "evaluator-design")
    result = consume(design)
    assert result["operation"]["role"] == "evaluator"
    assert result["expected"]["operation"]["node"] == "base/evaluator-design"
    assert retained["binding"]["nodes"]["base"]["evaluator-design"]["effects"] == [
        "assessment"
    ]
    assert context(root, value, "application", scoped=True)["accepted"] is False
    assert value["authority"]["document_acceptance"] == review
