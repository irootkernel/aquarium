"""Exact ordinary suitability evidence and source-only preparation boundaries."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))
from adaptive_admission import selected_source
from adaptive_bundles import BundleError, sha256
from adaptive_preparation import prepare
from adaptive_qualification import qualify
from adaptive_suitability import (
    add_bootstrap,
    qualify_prepared,
)
from test_adaptive_preparation_unit import Oracle as PreparationOracle
from test_adaptive_preparation_unit import assignment as preparation_assignment
from test_adaptive_qualification_unit import adaptive, bound


def assignment(repository, **options):
    value = preparation_assignment(repository, **options)
    for owner in (value["authority"], value["target"]["procedure_plan"]):
        owner["review"]["route"] = "herdr"
    return value


class Oracle(PreparationOracle):
    """Synthetic validation identity, never actual released-native evidence."""

    def _read(self, argv, command, schemas):
        result = super()._read(argv, command, schemas)
        if command == "procedure.validate":
            result["digest"] = self.preview(self.repository / argv[-1])[
                "procedure_digest"
            ]
        return result


@pytest.fixture
def repository(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def prepared(
    repository,
    performance=False,
    *,
    customization_disposition=None,
    privileged=False,
    criterion_maximum=None,
):
    value = assignment(repository, mode="prepare", performance=performance)
    if customization_disposition is not None:
        value["target"]["procedure_plan"]["customization_disposition"] = (
            customization_disposition
        )
    document, binding, context = adaptive(performance=performance)
    if criterion_maximum is not None:
        for item in document["node_definitions"]["assess"]["items"]:
            if item["id"] in {
                "evaluator-unmet-criteria",
                "evaluator-unverified-criteria",
            }:
                item["maximum"] = criterion_maximum
    if privileged:
        document["node_definitions"]["sketch-plan"] = {
            "type": "action",
            "title": "Sketch the actual document plan",
            "intent": "Produce planning material only, before approved product work.",
            "items": [
                {
                    "id": "plan-summary",
                    "type": "text",
                    "prompt": "Explain the proposed document plan",
                    "required": True,
                    "min_length": 1,
                    "max_length": 2000,
                },
                {
                    "id": "plan-artifact",
                    "type": "artifact",
                    "prompt": "Attach the approved plan",
                    "required": True,
                    "allowed_media_types": ["text/markdown"],
                },
            ],
        }
        document["graph"]["nodes"].insert(
            0,
            {
                "id": "sketch-plan",
                "use": "sketch-plan",
                "next": document["graph"]["entry"],
            },
        )
        document["graph"]["entry"] = "sketch-plan"
        next(node for node in document["graph"]["nodes"] if node["id"] == "deliver")[
            "evidence_from"
        ] = [
            {
                "node": "sketch-plan",
                "required": True,
                "items": ["plan-summary", "plan-artifact"],
            }
        ]
        next(node for node in document["graph"]["nodes"] if node["id"] == "assess")[
            "evidence_from"
        ].append(
            {
                "node": "sketch-plan",
                "required": True,
                "items": ["plan-summary", "plan-artifact"],
            }
        )
        binding["obligations"]["preparation-plan"] = copy.deepcopy(
            binding["obligations"]["original-goal"]
        )
        binding["obligations"]["preparation-plan"]["producers"] = [
            {"node": "sketch-plan", "item": "plan-summary"}
        ]
        binding["nodes"]["sketch-plan"] = {
            "kind": "action",
            "role": "executor",
            "effects": ["work"],
            "capabilities": [],
        }
        from adaptive_bundles import sha256
        from adaptive_definitions import canonical_json

        binding.setdefault("semantic_contracts", {})[
            sha256(canonical_json(document["node_definitions"]["sketch-plan"]))
        ] = {
            "roles": ["executor"],
            "effect": "work",
            "basis": "Work-specific planning-only output, independently assessed with exact original scope.",
            "output_scopes": {"plan-summary": "task-plan"},
        }
        value["target"]["procedure_plan"]["plan_handoff"] = {
            "attachment": {"node": "sketch-plan", "item": "plan-artifact"},
            "first_work": ["deliver"],
        }
    for owner in (value["authority"], value["target"]["procedure_plan"]):
        owner["review"]["route"] = "herdr"
    mapping = {key: val for key, val in binding.items() if key != "procedure"}
    draft = value["target"]["procedure_plan"]["drafts"][0]
    draft.update(document=document, mapping=mapping)
    for row in draft["coverage"]:
        row["obligation"] = "original-goal"
    value["target"]["qualification_context"] = context
    result = prepare(repository, value, client=Oracle(repository), bootstrap=True)
    return result["assignment"]


def report_for(target):
    return {
        "schema": "aquarium.evaluator-assessment/v3",
        "work": target["basis"]["work"],
        "target": {"procedure_suitability": copy.deepcopy(target)},
        "authority": {"allowed": ["Independent report only"], "excluded": ["Mutation"]},
        "procedure": None,
        "native": {"harness": "Codex", "public_handle": "synthetic-evaluator"},
        "assignment": "synthetic ordinary Evaluator assignment",
        "checkpoint": "pre-start-procedure-suitability",
        "evidence": ["synthetic original-source observation"],
        "gaps": [],
        "applicability": {
            "status": "pass",
            "basis": "Exact current candidate and original sources",
        },
        "criteria": [
            {
                "id": identifier,
                "status": "met",
                "evidence": [criterion["source"]],
                "parts": [
                    {
                        "id": part["id"],
                        "status": "met",
                        "evidence": [criterion["source"]],
                    }
                    for part in criterion["parts"]
                ],
            }
            for identifier, criterion in target["basis"]["criteria"].items()
        ],
        "verdict": "pass",
    }


def prove_operations(report, binding):
    report["applicability"]["operation_contracts"] = {
        digest: {
            "contract": copy.deepcopy(contract),
            "evidence": [
                "Synthetic exact-operation semantic assessment; no actual agent execution claim."
            ],
        }
        for digest, contract in binding.get("semantic_contracts", {}).items()
        if contract.get("discriminators") or contract.get("output_scopes")
    }
    return report


def semantic_pair(repository, *, family="task", executor=True, maximum=3):
    """Build a prepared v3 fixture with one new, independently provable Group operation."""
    from adaptive_definitions import canonical_json, definition_id
    from test_adaptive_admission_v3_unit import documents
    from test_adaptive_preparation_unit import package_preparation
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
    from test_adaptive_qualification_v3_unit import add_group_operation

    native = PairOracle(repository)
    if family == "task":
        value = pair_assignment(repository)
        entrypoint = "task-handler"
    else:
        entrypoint = "epic-handler"
        value, record = package_preparation(repository, entrypoint, family)
        plan = value["target"]["procedure_plan"]
        choice = plan["candidates"].pop()
        _, group, _ = documents(record["binding"]["base"]["id"])
        group["purpose"] = (
            "Verify original work scope through a bounded evidence Action."
        )
        choice.update(kind="author", group_document=group)
        plan["drafts"] = [choice]
        plan["source_dispositions"][choice["installed"]] = (
            "The existing Group needs its own scope evidence."
        )
    value["work"].update(
        repository=str(repository), workflow_owner=f"aquarium:{entrypoint}"
    )
    review = {"route": "herdr", "team": [], "transmission": []}
    value["authority"]["review"] = copy.deepcopy(review)
    value["target"]["procedure_plan"]["review"] = review
    prepared = prepare(repository, value, client=native)
    value = prepared["assignment"]
    paths = value["target"]["prepared_definition"]
    group_path = Path(paths["group_path"])
    group = yaml.safe_load(group_path.read_bytes())
    binding = prepared["binding"]
    prior_entry = group["graph"]["entry"]
    name = "record-original-scope"
    role = "executor" if executor else "coordinator"
    node = {
        "type": "action",
        "title": "Record scoped planning evidence",
        "intent": "Cover only the approved original criteria with independent evidence.",
        "items": [
            {"id": "scope-summary", "type": "text", "required": True},
            {
                "id": "scope-capacity",
                "type": "integer",
                "minimum": 0,
                "maximum": maximum,
                "required": True,
            },
        ],
    }
    contracts = add_group_operation(
        group, binding, {"id": name, "next": prior_entry}, node, "evidence"
    )
    digest, contract = next(iter(contracts.items()))
    contract.update(roles=[role], output_scopes={"scope-summary": "task-plan"})
    binding["nodes"]["group"][name]["role"] = role
    binding["semantic_contracts"].update(contracts)
    group["graph"]["entry"] = name
    raw = canonical_json(group)
    group_path.write_bytes(raw)
    binding["group"].update(digest=sha256(raw), source_sha256=sha256(raw))
    paths.update(
        group=copy.deepcopy(binding["group"]), bundle_id=definition_id(binding)
    )
    Path(paths["binding_path"]).write_bytes(canonical_json(binding))
    return native, value, binding, digest


def semantic_report(request, value, binding):
    from test_adaptive_suitability_v3_unit import record_dispatch
    from test_adaptive_suitability_v3_unit import report_for as pair_report

    report = pair_report(record_dispatch(request, value))
    contracts = request["assignment"]["target"]["assessment_requirements"][
        "operation_contracts"
    ]
    report["applicability"]["operation_contracts"] = {
        digest: {
            "contract": copy.deepcopy(contract),
            "evidence": ["Independent fixture scope proof"],
        }
        for digest, contract in contracts.items()
        if digest in binding["semantic_contracts"]
    }
    return report


@pytest.mark.parametrize("executor", [False, True])
def test_new_goal_discriminator_uses_exact_ordinary_report_and_original_scope(
    repository, executor
):
    native, current, binding, digest = semantic_pair(
        repository, family="goal", executor=executor
    )
    due = qualify_prepared(repository, current, client=native)
    assert due["status"] == "assessment-required"
    assert due["structural"]["issues"][0]["property"] == "operation-proof"
    report = semantic_report(due, current, binding)
    result = qualify_prepared(
        repository, current, client=native, assessment=report, retain=True
    )
    assert result["status"] == "qualified"
    operation = result["structural"]["operations"]["group/record-original-scope"]
    assert operation["role"] == ("executor" if executor else "coordinator")
    assert operation["digest"] == digest
    assert result["retention"]["binding"] == binding
    assert result["target"]["basis"]["work"] == report["work"]


@pytest.mark.parametrize("change", ["gate", "unknown-effect"])
def test_pending_semantics_do_not_relax_an_independent_structural_violation(
    repository, change
):
    from adaptive_definitions import canonical_json, definition_id

    native, value, binding, digest = semantic_pair(repository)
    exact = value["target"]["prepared_definition"]
    assert (
        qualify_prepared(repository, value, client=native)["status"]
        == "assessment-required"
    )
    if change == "gate":
        value["target"]["qualification_context"] = {
            "required_obligations": ["missing-proof"]
        }
        # Qualification accepts this direct context contract even when suitability requests
        # are narrowed to their supported ordinary assignment fields.
        base, group = [
            yaml.safe_load(Path(exact[field]).read_bytes())
            for field in ("source_path", "group_path")
        ]
        proof = qualify(
            base,
            binding,
            group=group,
            context=value["target"]["qualification_context"],
            verified_operation_contracts={
                digest: binding["semantic_contracts"][digest]
            },
        )
        assert proof["status"] == "not-established"
        assert proof["issues"][0]["property"] == "required-obligation"
    else:
        binding["semantic_contracts"].pop(digest)
        exact["bundle_id"] = definition_id(binding)
        Path(exact["binding_path"]).write_bytes(canonical_json(binding))
        with pytest.raises(
            BundleError, match="Pair suitability structure failed"
        ) as error:
            qualify_prepared(repository, value, client=native)
        assert error.value.code == "not-established"
        assert error.value.details["issues"][0]["property"] == "operation-contract"
    assert not (repository / "definitions/.local").exists()


def test_one_assessment_covers_pending_semantics_and_exact_capacity(repository):
    native, value, binding, digest = semantic_pair(repository)
    due = qualify_prepared(repository, value, client=native)
    report = semantic_report(due, value, binding)
    assert due["structural"]["issues"][0]["property"] == "operation-proof"
    assert set(report["applicability"]["operation_contracts"]) >= {digest}
    assert sum(len(row["parts"]) for row in report["criteria"]) == 3
    answer = qualify_prepared(repository, value, client=native, assessment=report)
    assert answer["status"] == "qualified"
    assert answer["bootstrap"]["artifact_evidence"]["suitability-assessment"] == report


def test_new_compact_plan_operation_uses_same_exact_suitability_and_handoff(repository):
    from adaptive_definitions import pair_key
    from adaptive_execution import execution_context
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    native, value, binding, digest = semantic_pair(repository)
    client, invocation, state, _ = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    due = qualify_prepared(repository, value, client=native)
    report = semantic_report(due, value, binding)
    verdict = qualify_prepared(
        repository, value, client=native, assessment=report, retain=True
    )
    retained = verdict["retention"]
    base_key, group_key = pair_key(binding)
    pair_id = retained["bundle_id"]
    invocation.update(assignment=value, assessment=report)
    invocation["v3_runtime"].update(
        bundle_id=pair_id,
        pairs={pair_id: {"base_key": base_key, "group_key": group_key}},
    )
    client.preview_pair, client.pair_identity = (
        native.preview_pair,
        native.pair_identity,
    )
    state["base"] = dict(zip(("id", "version", "digest"), base_key, strict=True))
    observe_placement(state, retained, "group", "record-original-scope")
    result = execution_context(
        repository,
        roots=["definitions"],
        entrypoint="task-handler",
        qualification=invocation,
        client=client,
    )
    assert result["expected"]["operation"] == {
        "node": "group/record-original-scope",
        "digest": digest,
    }
    assert retained["binding"]["nodes"]["group"]["record-original-scope"][
        "effects"
    ] == ["evidence"]


@pytest.mark.parametrize(
    "damage",
    ["missing", "digest", "contract", "evidence", "target", "independent-violation"],
)
def test_operation_labels_and_noncurrent_proofs_cannot_authorize_adoption(
    repository, damage
):
    native, value, binding, digest = semantic_pair(repository)
    due = qualify_prepared(repository, value, client=native)
    report = semantic_report(due, value, binding)
    proofs = report["applicability"]["operation_contracts"]
    if damage == "missing":
        del proofs[digest]
    elif damage == "digest":
        proofs[sha256(b"Foreign operation")] = proofs.pop(digest)
    elif damage == "contract":
        proofs[digest]["contract"]["basis"]["definition"] = "foreign-operation"
    elif damage == "evidence":
        proofs[digest]["evidence"] = [" ", {}]
    elif damage == "target":
        report["assignment"]["target"]["procedure_suitability"]["candidate"][
            "bundle_id"
        ] = "0" * 64
    else:
        value["authority"]["review"]["route"] = "waived"
    with pytest.raises(BundleError) as error:
        qualify_prepared(
            repository, value, client=native, assessment=report, retain=True
        )
    assert error.value.code == (
        "authority-required" if damage == "independent-violation" else "not-established"
    )
    assert not (repository / "definitions/.local").exists()


@pytest.mark.parametrize("performance", [False, True])
def test_qualification_cli_reports_success_after_initial_and_repeated_retention(
    repository, performance, monkeypatch, capsys
):
    import adaptive_admission
    import qualify_adaptive_procedure

    client, value, _, report = pair_assessment(repository)
    if performance:
        value["native"]["observed_lifecycle"] = "working"
        from test_adaptive_suitability_v3_unit import record_dispatch
        from test_adaptive_suitability_v3_unit import report_for as pair_report

        report = pair_report(
            record_dispatch(qualify_prepared(repository, value, client=client), value)
        )
    assignment_path = repository / "assignment.json"
    assessment_path = repository / "assessment.json"
    assignment_path.write_text(json.dumps(value))
    assessment_path.write_text(json.dumps(report))
    monkeypatch.setattr(
        adaptive_admission, "NativeClient", lambda root, binary, *, generation: client
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "qualify_adaptive_procedure.py",
            "--repository",
            str(repository),
            "--assignment",
            str(assignment_path),
            "--assessment",
            str(assessment_path),
            "--podway",
            "synthetic-native-oracle",
            "--retain",
        ],
    )
    results = []
    for _ in range(2):
        assert qualify_adaptive_procedure.main() == 0
        result = json.loads(capsys.readouterr().out)
        assert result["status"] == "qualified"
        retained = result["retention"]
        for member, filename, descriptor, schema in (
            ("base", "procedure.yaml", "source", "podway.procedure/v3"),
            ("group", "group.yaml", "group_source", "podway.execution-group/v1"),
        ):
            raw = (Path(retained["path"]) / filename).read_bytes()
            assert retained[descriptor] == {
                "sha256": result["binding"][member]["source_sha256"],
                "byte_size": len(raw),
            }
            assert yaml.safe_load(raw)["schema"] == schema
        results.append(retained)
    assert results[0] == results[1]


@pytest.mark.parametrize("lost_member", ["source_path", "group_path"])
def test_public_preparation_to_exact_suitability_import_and_retained_recovery(
    repository, lost_member
):
    client, value, request, assessment = pair_assessment(
        repository, review_route="herdr"
    )
    assert request["assignment"]["role"] == "evaluator"
    assert request["assignment"]["procedure"] is None
    candidate = request["target"]["candidate"]
    assert candidate["base"]["digest"] != candidate["base"]["source_sha256"]
    result = qualify_prepared(
        repository, value, client=client, assessment=assessment, retain=True
    )
    assert result["status"] == "qualified"
    assert result["bootstrap"]["items"]["suitability-timing"] == "pre-start"
    path = Path(result["retention"]["path"])
    qualification = {"assignment": value, "assessment": assessment}
    proof = selected_source(
        repository,
        path / "procedure.yaml",
        group_path=path / "group.yaml",
        binding_path=path / "binding.json",
        roots=["definitions"],
        entrypoint="task-handler",
        runtime_ready=True,
        client=client,
        qualification=qualification,
    )
    assert proof["status"] == "qualified-graph"
    assert proof["review_route"]["route"] == "herdr"
    Path(value["target"]["prepared_definition"][lost_member]).unlink()
    resumed = qualify_prepared(
        repository,
        value,
        client=client,
        assessment=assessment,
        source_path=path / "procedure.yaml",
        group_path=path / "group.yaml",
        binding_path=path / "binding.json",
        in_session=True,
    )
    assert resumed["status"] == "qualified"
    assert resumed["binding"] == result["binding"]
    assert not (repository / ".podway").exists()


def pair_assessment(repository, *, review_route=None, **options):
    from test_adaptive_suitability_v3_unit import (
        current_prepared,
        record_dispatch,
    )
    from test_adaptive_suitability_v3_unit import (
        report_for as pair_report,
    )

    if review_route is None:
        repository, client, value = current_prepared(repository)
    else:
        from test_adaptive_bundles_v3_unit import initialize
        from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

        repository = initialize(repository)
        client = PairOracle(repository)
        value = pair_assignment(repository)
        value["authority"]["review"]["route"] = review_route
        value["target"]["procedure_plan"]["review"]["route"] = review_route
        value = prepare(repository, value, client=client)["assignment"]
    request = record_dispatch(
        qualify_prepared(repository, value, client=client, **options), value
    )
    return client, value, request, pair_report(request)


@pytest.mark.parametrize(
    "change",
    [
        "candidate",
        "basis",
        "timing",
        "criteria",
        "compound",
        "applicability",
        "verdict",
    ],
)
def test_stale_or_incomplete_suitability_never_imports(repository, change):
    client, value, _, assessment = pair_assessment(repository)
    if change == "candidate":
        assessment["target"]["procedure_suitability"]["candidate"]["bundle_id"] = (
            "0" * 64
        )
    elif change == "basis":
        assessment["target"]["procedure_suitability"]["basis"]["authority"][
            "effects"
        ] = []
    elif change == "timing":
        assessment["target"]["procedure_suitability"]["timing"] = "in-session"
    elif change == "criteria":
        assessment["criteria"].pop()
    elif change == "compound":
        assessment["criteria"][0]["parts"].pop()
    elif change == "applicability":
        assessment["applicability"]["status"] = "unknown"
    else:
        assessment["verdict"] = "evidence-needed"
    with pytest.raises(BundleError) as error:
        qualify_prepared(
            repository,
            value,
            client=client,
            assessment=assessment,
            retain=True,
        )
    assert error.value.code in {"reassessment-required", "not-established"}
    assert not (repository / "definitions/.local").exists()


def test_changed_original_source_and_plan_basis_need_reassessment(repository):
    client, value, _, assessment = pair_assessment(repository)
    value["authority"]["allowed"].append("Another current permitted execution effect")
    with pytest.raises(BundleError) as error:
        qualify_prepared(repository, value, client=client, assessment=assessment)
    assert error.value.code in {"not-established", "reassessment-required"}
    path = repository / "requirements.json"
    path.write_text(path.read_text() + "\n")
    with pytest.raises(BundleError) as error:
        qualify_prepared(repository, value, client=client, assessment=assessment)
    assert error.value.code == "source-drift"


def test_compatible_due_task_plan_shares_one_exact_evaluator_scope(repository):
    client, value, request, report = pair_assessment(
        repository, combined_task_plan=True
    )
    assert request["target"]["scopes"] == ["procedure-suitability", "task-plan"]
    result = qualify_prepared(
        repository,
        value,
        client=client,
        assessment=report,
        combined_task_plan=True,
    )
    assert result["status"] == "qualified"
    with pytest.raises(BundleError):
        qualify_prepared(repository, value, client=client, assessment=report)


def test_known_unchanged_reuse_preserves_original_bytes_and_checkpoint(repository):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, reuse=True)
    client = PairOracle(repository)
    selected = prepare(repository, value, client=client, bootstrap=True)["assignment"]
    exact = selected["target"]["prepared_definition"]
    base, group, _ = package()
    assert Path(exact["source_path"]).read_bytes() == base
    assert Path(exact["group_path"]).read_bytes() == group
    assert selected["checkpoint"] == value["checkpoint"]
    document = yaml.safe_load(base)
    assert document["graph"]["entry"] != "suitability-bootstrap"
    qualified = qualify_prepared(repository, selected, client=client)
    assert qualified["status"] == "qualified-known"
    assert qualified["bootstrap"] is None


@pytest.mark.parametrize("known_reuse", [False, True])
@pytest.mark.parametrize("during_publication", [False, True])
def test_managed_authority_changes_require_reassessment_before_adoption(
    repository, monkeypatch, known_reuse, during_publication
):
    import adaptive_suitability
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
    from test_adaptive_suitability_v3_unit import record_dispatch
    from test_adaptive_suitability_v3_unit import report_for as pair_report

    _, group, _ = package()
    managed = repository / ".podway/procedures/aquarium-task-default-v3.yaml"
    managed.parent.mkdir(parents=True)
    managed.write_bytes(group + b"\n# Preserve local API guarantee\n")
    value = pair_assignment(repository, reuse=known_reuse)
    value["target"]["procedure_plan"]["customization_disposition"] = (
        "Preserve the actual managed API guarantee in the original work."
    )
    client = PairOracle(repository)
    value = prepare(repository, value, client=client)["assignment"]
    assessment = None
    if not known_reuse:
        request = qualify_prepared(repository, value, client=client)
        assessment = pair_report(record_dispatch(request, value))

    def change_authority():
        managed.write_bytes(managed.read_bytes() + b"\n# New adopted requirement\n")

    if during_publication:
        publisher = adaptive_suitability.publish_bundle

        def publish(*args, **kwargs):
            change_authority()
            return publisher(*args, **kwargs)

        monkeypatch.setattr(adaptive_suitability, "publish_bundle", publish)
    else:
        change_authority()
    before = {path.relative_to(repository) for path in repository.rglob("*")}
    with pytest.raises(BundleError) as error:
        qualify_prepared(
            repository, value, client=client, assessment=assessment, retain=True
        )
    assert error.value.code == "reassessment-required"
    assert {path.relative_to(repository) for path in repository.rglob("*")} == before


def test_intact_admitted_definition_does_not_depend_on_changed_managed_origin(
    repository,
):
    from adaptive_execution import execution_context
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    client, qualification, state, result = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    managed = repository / ".podway/procedures/aquarium-task-default-v3.yaml"
    managed.parent.mkdir(parents=True)
    managed.write_bytes(result["group_source"] + b"\n# Local managed source changed\n")
    observe_placement(state, result, "group", "implement")
    resumed = execution_context(
        repository,
        roots=["definitions"],
        entrypoint="task-handler",
        client=client,
        qualification=qualification,
        session=state["cursor"]["session"],
    )
    assert resumed["status"] == "active"
    assert resumed["expected"]["bundle_id"] == result["bundle_id"]
    assert resumed["expected"]["operation"]["node"] == "group/implement"
    assert managed.read_bytes() != result["group_source"]


@pytest.mark.parametrize("action", ["inspect", "retain", "resume"])
def test_qualification_cannot_hide_conflicting_bundle_by_narrowing_disclosed_roots(
    repository, action
):
    from adaptive_definitions import canonical_json, definition_id
    from adaptive_execution import execution_context, scoped_retain
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    roots = ["definitions", "other flows 한글"]
    client, qualification, state, admitted = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    value = qualification["assignment"]
    value["authority"]["preparation"] = {
        "roots": roots,
        "write_root": roots[0],
        "native_authoring": True,
    }
    changed = copy.deepcopy(admitted["binding"])
    changed["parameters"]["extra"] = {
        "type": "text",
        "required": False,
        "description": "Conflicting exact-key mapping",
    }
    other = repository / roots[1] / ".local" / definition_id(changed)
    other.mkdir(parents=True)
    (other.parent / ".gitignore").write_text("*\n")
    (other / "procedure.yaml").write_bytes(admitted["source"])
    (other / "group.yaml").write_bytes(admitted["group_source"])
    (other / "binding.json").write_bytes(canonical_json(changed))
    retained = Path(admitted["path"])
    before = {
        path: path.read_bytes() for path in repository.rglob("*") if path.is_file()
    }

    def resume(where):
        return execution_context(
            repository,
            roots=where,
            entrypoint="task-handler",
            client=client,
            qualification=qualification,
            session=state["cursor"]["session"],
        )

    if action == "inspect":
        selected = selected_source(
            repository,
            retained / "procedure.yaml",
            group_path=retained / "group.yaml",
            binding_path=retained / "binding.json",
            roots=[roots[0]],
            entrypoint="task-handler",
            client=client,
            qualification=qualification,
        )
        assert selected["status"] == "qualified-graph"
        assert selected["activation"] == "not-performed"
    else:
        with pytest.raises(
            BundleError, match="omits a disclosed definition root"
        ) as omitted:
            if action == "resume":
                resume([roots[0]])
            else:
                scoped_retain(
                    repository,
                    [roots[0]],
                    "task-handler",
                    client,
                    qualification,
                    source=retained / "procedure.yaml",
                    group=retained / "group.yaml",
                    binding=retained / "binding.json",
                    write_root=roots[0],
                )
        assert omitted.value.code == "not-established"
    assert client.health_calls == 0
    with pytest.raises(BundleError) as conflict:
        resume(roots)
    assert conflict.value.code == "ambiguous"
    assert {
        path: path.read_bytes() for path in repository.rglob("*") if path.is_file()
    } == before


def test_full_disclosed_custom_domain_resumes_without_write_authority(repository):
    import shutil

    from adaptive_execution import execution_context
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, qualification, state, admitted = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    roots = ["definitions", "-custom flows 한글"]
    qualification["assignment"]["authority"]["preparation"] = {
        "roots": roots,
        "native_authoring": False,
    }
    retained = Path(admitted["path"])
    alias = repository / roots[1] / ".local" / retained.name
    alias.parent.mkdir(parents=True)
    (alias.parent / ".gitignore").write_text("*\n")
    shutil.move(retained, alias)
    resumed = execution_context(
        repository,
        roots=[*roots, "-custom flows 한글/./"],
        entrypoint="task-handler",
        client=client,
        qualification=qualification,
        session=state["cursor"]["session"],
    )
    assert resumed["status"] == "prepared"
    assert resumed["expected"]["bundle_id"] == admitted["bundle_id"]
    assert (alias / "group.yaml").read_bytes() == admitted["group_source"]


def test_bootstrap_requires_actual_current_pass_and_dominates_work():
    document, binding, context = adaptive()
    mapping = {key: value for key, value in binding.items() if key != "procedure"}
    document, mapping = add_bootstrap(document, mapping)
    binding = bound(document, mapping)
    assert qualify(document, binding, context=context)["status"] == "compatible"
    decision = document["node_definitions"]["suitability-applicability"]
    decision["options"][0]["guards"] = []
    assert qualify(document, binding, context=context)["status"] == "incompatible"


def test_unqualified_new_pair_remains_unretained(repository):
    from test_adaptive_suitability_v3_unit import current_prepared

    repository, client, value = current_prepared(repository)
    result = qualify_prepared(repository, value, client=client, retain=True)
    assert result["status"] == "assessment-required"
    assert "retention" not in result
    assert not (repository / "definitions/.local").exists()


def test_plan_only_with_bootstrap_never_writes_or_runs_native(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    before = sorted(
        (
            str(path.relative_to(repository)),
            path.read_bytes() if path.is_file() else None,
        )
        for path in repository.rglob("*")
    )
    client = PairOracle(repository)
    result = prepare(repository, value, client=client, bootstrap=True)
    after = sorted(
        (
            str(path.relative_to(repository)),
            path.read_bytes() if path.is_file() else None,
        )
        for path in repository.rglob("*")
    )
    assert result["status"] == "planned"
    assert before == after
    assert client.calls == []


@pytest.mark.parametrize(
    "rendering", ["state", "not-applicable", "future-product-gaps"]
)
def test_actual_ordinary_renderings_and_phase_scope_are_preserved(
    repository, rendering
):
    client, value, _, report = pair_assessment(repository)
    if rendering == "future-product-gaps":
        report["gaps"] = [
            {
                "scope": "product-delivery",
                "reason": "Actual product work has not started",
            }
        ]
    else:
        for row in report["criteria"]:
            row["state"] = row.pop("status")
            for part in row["parts"]:
                part["state"] = part.pop("status")
        if rendering == "not-applicable":
            row = report["criteria"][-1]
            row["state"] = "not-applicable"
            row["reason"] = (
                "The exact scope preserves this existing behavior without executing an optional phase"
            )
            for part in row["parts"]:
                part["state"] = "not-applicable"
                part["reason"] = row["reason"]
    assert (
        qualify_prepared(repository, value, client=client, assessment=report)["status"]
        == "qualified"
    )


@pytest.mark.parametrize(
    "damage", ["duplicate", "contradiction", "unjustified-na", "fake-evidence"]
)
def test_ordinary_criterion_ambiguity_or_missing_due_evidence_cannot_pass(
    repository, damage
):
    from adaptive_suitability import assess_pair_report

    _, _, request, report = pair_assessment(repository)
    row = report["criteria"][0]
    if damage == "duplicate":
        report["criteria"].append(copy.deepcopy(row))
    elif damage == "contradiction":
        row["state"] = "unverified"
    elif damage == "unjustified-na":
        row["status"] = "not-applicable"
    else:
        row["evidence"] = True
    with pytest.raises(BundleError) as error:
        assess_pair_report(
            report, request["target"], expected_assignment=request["assignment"]
        )
    assert error.value.code in {"invalid-input", "not-established"}


def test_same_operation_live_progress_does_not_change_static_suitability_target(
    repository,
):
    client, value, request, report = pair_assessment(repository)
    value["authority"]["consumed_review_authority"] = 2
    value["authority"]["remaining_review_authority"] = 1
    value["native"]["available_handle"] = "reconnected-public-handle"
    value["procedure"] = {"lifecycle": "running", "attempt": 3}
    current = qualify_prepared(repository, value, client=client)
    assert current["target"] == request["target"]
    with pytest.raises(BundleError, match="Current independent Evaluator dispatch"):
        qualify_prepared(repository, value, client=client, assessment=report)


def test_missing_or_stale_running_assessment_never_produces_new_pre_start_dispatch(
    repository,
):
    from test_adaptive_suitability_v3_unit import current_prepared, record_dispatch
    from test_adaptive_suitability_v3_unit import report_for as pair_report

    _, client, value = current_prepared(repository)
    request = qualify_prepared(repository, value, client=client)
    report = pair_report(record_dispatch(request, value))
    with pytest.raises(BundleError) as missing:
        qualify_prepared(repository, value, client=client, in_session=True)
    assert missing.value.code == "reassessment-required"
    assert "assignment" not in missing.value.details
    value["target"]["base"] = "materially-new-approved-plan-basis"
    with pytest.raises(BundleError) as stale:
        qualify_prepared(
            repository, value, client=client, assessment=report, in_session=True
        )
    assert stale.value.code == "not-established"
    assert "dispatch differs" in str(stale.value)
    assert "assignment" not in stale.value.details


def test_actual_selected_route_cannot_differ_from_qualified_authority(repository):
    from test_adaptive_suitability_v3_unit import current_prepared

    _, client, value = current_prepared(repository)
    qualification = {"assignment": value}
    with pytest.raises(BundleError) as error:
        selected_source(
            repository,
            Path(value["target"]["prepared_definition"]["source_path"]),
            binding_path=Path(value["target"]["prepared_definition"]["binding_path"]),
            group_path=Path(value["target"]["prepared_definition"]["group_path"]),
            roots=["definitions"],
            entrypoint="task-handler",
            route="mulgae",
            runtime_ready=True,
            client=client,
            qualification=qualification,
        )
    assert error.value.code == "route-unavailable"


@pytest.mark.parametrize(
    "value", [[], {"target": []}, {"target": {"prepared_definition": []}}]
)
def test_public_qualifier_returns_typed_invalid_input_without_native_work(
    repository, value
):
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(
                Path(__file__).resolve().parents[2]
                / "plugins/aquarium/shared/qualify_adaptive_procedure.py"
            ),
            "--repository",
            str(repository),
            "--assignment",
            "-",
            "--podway",
            "/absent-native-must-not-run",
        ],
        input=json.dumps(value),
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "invalid-input"
    assert result.stderr == ""


def test_existing_actual_task_planning_evaluator_is_a_reassessment_route():
    from adaptive_suitability import reassessment_route
    from test_adaptive_qualification_unit import known

    document, binding = known("task")
    result = reassessment_route(document, binding)
    assert result["status"] == "existing-planning-evaluator"
    assert result["nodes"] == ["evaluator-plan"]
    document, binding = known("goal")
    assert reassessment_route(document, binding)["status"] == "missing-topology"


def test_combined_phase_pass_keeps_global_future_product_gaps(repository):
    from test_adaptive_suitability_v3_unit import current_prepared, record_dispatch
    from test_adaptive_suitability_v3_unit import report_for as pair_report

    _, client, value = current_prepared(repository)
    request = qualify_prepared(
        repository, value, client=client, combined_task_plan=True
    )
    report = pair_report(record_dispatch(request, value))
    report["verdict"] = "evidence-needed"
    report["checkpoint_result"] = "pass"
    report["gaps"] = [
        {"scope": "product-delivery", "reason": "Actual approved work has not started"}
    ]
    for row in report["criteria"]:
        row["state"] = row.pop("status")
        row["state"] = "unverified"
        row["reason"] = (
            "Future product delivery remains unverified; current definition/plan coverage is assessed at this checkpoint"
        )
        for part in row["parts"]:
            part["state"] = "unverified"
            part.pop("status")
            part["reason"] = row["reason"]
    result = qualify_prepared(
        repository,
        value,
        client=client,
        assessment=report,
        combined_task_plan=True,
    )
    assert result["status"] == "qualified"
    assert result["bootstrap"]["items"]["suitability-verdict"] == "pass"
    report["checkpoint_criteria"] = [
        {
            "id": "actual-plan-suitability",
            "state": "unmet",
            "evidence": ["Missing required original-source coverage"],
        }
    ]
    with pytest.raises(BundleError) as error:
        qualify_prepared(
            repository,
            value,
            client=client,
            assessment=report,
            combined_task_plan=True,
        )
    assert error.value.code == "not-established"


@pytest.mark.parametrize("damage", ["missing", "revoked", "write-root", "client"])
def test_retention_requires_current_disclosed_preparation_authority(repository, damage):
    from test_adaptive_suitability_v3_unit import (
        current_prepared,
        record_dispatch,
    )
    from test_adaptive_suitability_v3_unit import (
        report_for as pair_report,
    )

    repository, client, value = current_prepared(repository)
    request = record_dispatch(qualify_prepared(repository, value, client=client), value)
    report = pair_report(request)
    if damage == "missing":
        value["authority"].pop("preparation")
    elif damage == "revoked":
        value["authority"]["preparation"]["native_authoring"] = False
    elif damage == "write-root":
        value["authority"]["preparation"]["write_root"] = "another-root"
    else:
        client.repository = repository / "another-worktree"
    with pytest.raises(BundleError) as error:
        qualify_prepared(
            repository, value, client=client, assessment=report, retain=True
        )
    assert error.value.code in {"authority-required", "unsafe"}
    assert not (repository / "definitions/.local").exists()
    assert not (repository / "another-root").exists()


@pytest.mark.parametrize("maximum", [0, 3])
def test_bounded_gap_capacity_requires_exact_independent_original_basis(
    repository, maximum
):
    native, value, binding, digest = semantic_pair(repository, maximum=maximum)
    due = qualify_prepared(repository, value, client=native)
    report = semantic_report(due, value, binding)
    assert (
        digest
        in due["assignment"]["target"]["assessment_requirements"]["operation_contracts"]
    )
    full = copy.deepcopy(report)
    assert sum(len(row["parts"]) for row in full["criteria"]) == 3
    assert (
        max(
            item["maximum"]
            for item in yaml.safe_load(
                Path(value["target"]["prepared_definition"]["group_path"]).read_bytes()
            )["node_definitions"]["record-original-scope"]["items"]
            if item["type"] == "integer"
        )
        == maximum
    )
    if maximum == 0:
        next(row for row in report["criteria"] if len(row["parts"]) == 2)["parts"].pop()
        with pytest.raises(BundleError) as error:
            qualify_prepared(
                repository, value, client=native, assessment=report, retain=True
            )
        assert error.value.code == "not-established"
        assert not (repository / "definitions/.local").exists()
    result = qualify_prepared(
        repository, value, client=native, assessment=full, retain=True
    )
    assert result["status"] == "qualified"
    assert result["target"]["basis"]["criteria"] == due["target"]["basis"]["criteria"]
    assert result["bootstrap"]["artifact_evidence"]["suitability-assessment"] == full


@pytest.mark.parametrize("semantic_change", [False, True])
def test_formatter_contract_materialization_requires_native_semantic_identity(
    repository, semantic_change
):
    from adaptive_definitions import GROUP_V1, native_document
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    marker = "# Formatter retained the native document semantics"

    class Formatter(PairOracle):
        def author_v3(self, path, verb, *flags, schema=None):
            response = super().author_v3(path, verb, *flags, schema=schema)
            if schema == GROUP_V1 and verb == "format" and "--check" not in flags:
                response["document"] = marker + "\n" + response["document"]
            if schema == GROUP_V1 and verb == "validate" and semantic_change:
                response["digest"] = sha256(
                    b"Native validation observed a different Group"
                )
            return response

    client = Formatter(repository)
    if semantic_change:
        with pytest.raises(BundleError, match="Formatter and checks disagree") as error:
            prepare(repository, value, client=client)
        assert error.value.code == "source-drift"
        local = repository / "definitions/.candidates"
        assert list(local.glob("*/binding.json")) == []
        assert list(local.glob(".prepare-*")) == []
        return

    result = prepare(repository, value, client=client)
    prepared = result["assignment"]
    target = prepared["target"]["prepared_definition"]
    raw = Path(target["group_path"]).read_bytes()
    assert raw.decode().startswith(marker)
    assert sha256(raw) == result["binding"]["group"]["source_sha256"]
    group = native_document(raw, GROUP_V1)
    assert group["id"] == result["binding"]["group"]["id"]
    assert (
        qualify_prepared(repository, prepared, client=client)["status"]
        == "assessment-required"
    )


def existing_adaptive(repository, *, privileged=False):
    if privileged:
        native, value, binding, _ = semantic_pair(repository)
        due = qualify_prepared(repository, value, client=native)
        prior = semantic_report(due, value, binding)
    else:
        native, value, _, prior = pair_assessment(repository)
    retained = qualify_prepared(
        repository, value, client=native, assessment=prior, retain=True
    )
    exact = value["target"].pop("prepared_definition")
    subject = Path(retained["retention"]["path"]).relative_to(repository)
    plan = value["target"]["procedure_plan"]
    plan["drafts"] = []
    plan["candidates"] = [
        {
            "bundle": str(subject),
            "coverage": exact["coverage_plan"]["coverage"],
            "prior_suitability": prior,
            "reason": "Reuse the exact independently assessed Base and Group.",
        }
    ]
    return native, value, prior, retained


def test_equivalent_privileged_operation_reuse_keeps_prior_proof_and_first_due_boundary(
    repository,
):
    native, value, prior, original = existing_adaptive(repository, privileged=True)
    prepared = prepare(repository, value, client=native)
    current = prepared["assignment"]
    assert current["target"]["prepared_definition"]["kind"] == "reuse"
    result = qualify_prepared(repository, current, client=native, retain=True)
    assert result["status"] == "qualified-known"
    assert "assignment" not in result
    stable = "group/record-original-scope"
    assert (
        result["structural"]["operations"][stable]
        == original["structural"]["operations"][stable]
    )
    assert result["bootstrap"]["document"] == "base"
    assert result["bootstrap"]["items"]["suitability-timing"] == "established-reuse"
    assert result["bootstrap"]["artifact_evidence"]["suitability-assessment"] == prior
    assert result["retention"]["path"] == original["retention"]["path"]


def test_exact_retained_adaptive_reuse_preserves_first_due_assessment(repository):
    native, value, prior, original = existing_adaptive(repository)
    value["instructions"] += " Preserve current recovery and verification obligations."
    prepared = prepare(repository, value, client=native)
    current = prepared["assignment"]
    assert prepared["binding"] == original["binding"]
    result = qualify_prepared(repository, current, client=native, retain=True)
    assert result["status"] == "qualified-known"
    imported = result["bootstrap"]
    assert imported["items"]["suitability-timing"] == "established-reuse"
    assert imported["artifact_evidence"]["suitability-assessment"] == prior
    current["target"]["prepared_definition"]["reuse_basis"] = result["target"]["basis"]
    assert (
        qualify_prepared(repository, current, client=native, in_session=True)["status"]
        == "qualified-known"
    )
    current["target"]["procedure_plan"]["effects"].append("covered-work")
    current["authority"]["effects"].append("covered-work")
    with pytest.raises(BundleError, match="Established reuse basis changed") as caught:
        qualify_prepared(repository, current, client=native, in_session=True)
    assert caught.value.code == "reassessment-required"
    assert "assignment" not in caught.value.details


@pytest.mark.parametrize("mode", ["plan-only", "no-native-authority", "wrong-client"])
def test_existing_adaptive_reuse_obeys_read_only_and_current_native_scope(
    repository, mode
):
    native, value, _, _ = existing_adaptive(repository)
    plan = value["target"]["procedure_plan"]
    if mode == "plan-only":
        plan["mode"] = "plan-only"
    elif mode == "no-native-authority":
        value["authority"]["preparation"]["native_authoring"] = False
    else:
        native.repository = repository / "elsewhere"
    before = {
        path: path.read_bytes() for path in repository.rglob("*") if path.is_file()
    }
    calls = native.calls[:]
    if mode == "plan-only":
        answer = prepare(repository, value, client=native)
        assert answer["status"] == "planned"
        assert answer["selection"]["kind"] == "reuse"
        assert answer["writes"] == []
    else:
        with pytest.raises(BundleError) as caught:
            prepare(repository, value, client=native)
        assert caught.value.code == (
            "unsafe" if mode == "wrong-client" else "authority-required"
        )
    assert {
        path: path.read_bytes() for path in repository.rglob("*") if path.is_file()
    } == before
    assert native.calls == calls


def test_pre_start_evaluator_assignment_does_not_impersonate_preparing_executor(
    repository,
):
    sys.path.insert(
        0,
        str(
            Path(__file__).resolve().parents[2]
            / "plugins/aquarium/skills/goal-evaluator/scripts"
        ),
    )
    from ordinary_assignment import render_dispatch
    from test_adaptive_suitability_v3_unit import current_prepared

    _, client, value = current_prepared(repository)
    value["native"] = {
        "harness": "Codex",
        "available_handle": "preparing-executor",
        "observed_lifecycle": "working",
    }
    result = qualify_prepared(repository, value, client=client)
    evaluated = result["assignment"]
    assert evaluated["native"] == {
        "harness": "Codex",
        "assigned_agent": "unknown",
        "lifecycle": "not-dispatched",
    }
    assert evaluated["target"]["preparation_native_context"] == value["native"]
    rendered = render_dispatch(evaluated)
    actual = json.loads(
        rendered["dispatch_text"][rendered["dispatch_text"].index("{") :]
    )
    assert actual["native"] == evaluated["native"]
    assert actual["target"]["preparation_native_context"] == value["native"]


def test_valid_exact_semantic_proof_does_not_waive_assessed_structural_violation(
    repository,
):
    from adaptive_suitability import (
        current_basis,
        evaluator_assignment,
        suitability_target,
        v3_assessment_requirements,
    )

    native, value, binding, digest = semantic_pair(repository)
    exact = value["target"]["prepared_definition"]
    base, group = [
        yaml.safe_load(Path(exact[field]).read_bytes())
        for field in ("source_path", "group_path")
    ]
    value["target"]["qualification_context"] = {
        "due_capabilities": ["aquarium.design.application-approval/v3"]
    }
    basis = current_basis(repository, value)
    target = suitability_target(binding, basis, coverage_plan=exact["coverage_plan"])
    structural = qualify(
        base, binding, group=group, context=basis["qualification_context"]
    )
    assert structural["issues"][0]["property"] == "operation-proof"
    issued = evaluator_assignment(
        value, target, v3_assessment_requirements(base, group, binding, structural)
    )
    report = semantic_report({"assignment": issued, "target": target}, value, binding)
    assert (
        report["applicability"]["operation_contracts"][digest]["contract"]
        == binding["semantic_contracts"][digest]
    )
    with pytest.raises(BundleError, match="Pair suitability structure failed") as error:
        qualify_prepared(
            repository, value, client=native, assessment=report, retain=True
        )
    assert error.value.details["issues"][0]["property"] == "due-capability"
    assert not (repository / "definitions/.local").exists()


def test_same_due_in_session_assessment_receives_exact_semantic_and_capacity_inputs(
    repository,
):
    native, value, binding, digest = semantic_pair(repository)
    request = qualify_prepared(repository, value, client=native)
    demands = request["assignment"]["target"]["assessment_requirements"]
    assert (
        demands["operation_contracts"][digest] == binding["semantic_contracts"][digest]
    )
    assert demands["scope"] == ["procedure-suitability"]
    assert (
        sum(
            len(row["parts"]) for row in request["target"]["basis"]["criteria"].values()
        )
        == 3
    )
    with pytest.raises(BundleError) as error:
        qualify_prepared(repository, value, client=native, in_session=True)
    assert error.value.code == "reassessment-required"
    assert error.value.details["next_owner"] == "Coordinator"
    assert error.value.details["required_scope"] == [
        "affected-planning",
        "procedure-suitability",
    ]
    assert (
        "assignment" not in error.value.details
        and "bootstrap" not in error.value.details
    )


def test_existing_mapped_planning_evaluator_gets_current_equivalent_operation_inputs():
    from adaptive_bundles import sha256
    from adaptive_definitions import ASSETS, canonical_json
    from adaptive_suitability import reassessment_route
    from test_adaptive_qualification_unit import known

    document, binding = known("task")
    definition = document["node_definitions"]["plan-record"]
    operations = json.loads(
        (ASSETS / "adaptive/operation-contracts-v2.json").read_text()
    )
    contract = operations[sha256(canonical_json(definition))]
    definition["title"] = "Record the actual revised documentation plan"
    digest = sha256(canonical_json(definition))
    binding.setdefault("semantic_contracts", {})[digest] = contract
    evaluator = next(
        row for row in document["graph"]["nodes"] if row["id"] == "evaluator-plan"
    )
    evaluator_definition = document["node_definitions"][evaluator["use"]]
    evaluator_contract = operations[sha256(canonical_json(evaluator_definition))]
    for item in document["node_definitions"][evaluator["use"]]["items"]:
        if item["id"] in {"evaluator-unmet-criteria", "evaluator-unverified-criteria"}:
            item["maximum"] = 3
    binding["semantic_contracts"][sha256(canonical_json(evaluator_definition))] = (
        evaluator_contract
    )
    route = reassessment_route(document, binding)
    assert route["status"] == "existing-planning-evaluator"
    assert route["nodes"] == ["evaluator-plan"]
    requirements = route["assessment_requirements"]
    assert requirements["operation_contracts"][digest] == contract
    planning_counts = [
        row
        for row in requirements["criterion_capacity"]["bounded_fields"]
        if row["node"] == "evaluator-plan"
    ]
    assert {row["item"] for row in planning_counts} == {
        "evaluator-unmet-criteria",
        "evaluator-unverified-criteria",
    }
    assert {row["maximum"] for row in planning_counts} == {3}
    assert "assignment" not in route
    assert "bootstrap" not in route


def test_current_in_session_report_covers_semantics_and_capacity_without_new_cycle(
    repository,
):
    native, value, binding, digest = semantic_pair(repository)
    due = qualify_prepared(repository, value, client=native)
    original_report = semantic_report(due, value, binding)
    original = qualify_prepared(
        repository, value, client=native, assessment=original_report, retain=True
    )
    path = Path(original["retention"]["path"])
    value["target"]["procedure_plan"]["source_dispositions"][
        "podway/procedures/aquarium-task-v3.yaml"
    ] += " Preserve the revised plan."
    options = {
        "client": native,
        "source_path": path / "procedure.yaml",
        "group_path": path / "group.yaml",
        "binding_path": path / "binding.json",
    }
    before = {
        file: file.read_bytes() for file in repository.rglob("*") if file.is_file()
    }
    with pytest.raises(BundleError, match="dispatch differs"):
        qualify_prepared(
            repository, value, assessment=original_report, in_session=True, **options
        )
    current = qualify_prepared(repository, value, **options)
    report = semantic_report(current, value, binding)
    for fault in ("missing-operation", "missing-part"):
        incomplete = copy.deepcopy(report)
        if fault == "missing-operation":
            incomplete["applicability"]["operation_contracts"].pop(digest)
        else:
            next(row for row in incomplete["criteria"] if len(row["parts"]) == 2)[
                "parts"
            ].pop()
        with pytest.raises(BundleError) as error:
            qualify_prepared(
                repository, value, assessment=incomplete, in_session=True, **options
            )
        assert error.value.code == "not-established"
    result = qualify_prepared(
        repository, value, assessment=report, in_session=True, **options
    )
    assert result["status"] == "qualified"
    assert result["binding"] == binding
    assert result["target"] == current["target"]
    assert result["bootstrap"]["node"] == original["bootstrap"]["node"]
    assert result["retention"] is None
    assert "assignment" not in result and "dispatch" not in result
    assert {
        file: file.read_bytes() for file in repository.rglob("*") if file.is_file()
    } == before


def retained_phase_mapping(repository, family):
    from test_adaptive_qualification_unit import known

    value = assignment(repository)
    document, binding = known("war-room" if family == "diagnosis" else family)
    value["target"]["procedure_plan"].update(
        family=family,
        entrypoint={
            "task": "task-handler",
            "goal": "epic-handler",
            "design": "new-feature",
            "diagnosis": "war-room",
        }[family],
    )
    return value, document, binding


@pytest.mark.parametrize(
    "family,changes,code",
    [
        ("diagnosis", {"phase_skills": 5}, "invalid-input"),
        ("diagnosis", {"phase_skills": {"missing-placement": ["qa"]}}, "incompatible"),
        ("diagnosis", {"phase_skills": {"investigate": ["auto"]}}, "invalid-input"),
        ("design", {"design_phases": 5}, "invalid-input"),
        ("design", {"design_phases": {"missing-placement": "draft"}}, "invalid-input"),
        (
            "design",
            {
                "design_phases": {"apply-documents": "discovery"},
                "phase_skills": {"apply-documents": ["qa"]},
            },
            "incompatible",
        ),
        ("diagnosis", {"diagnosis_phases": False}, "invalid-input"),
        ("diagnosis", {"diagnosis_phases": {"document": "baseline"}}, "incompatible"),
        ("diagnosis", {"diagnosis_phases": {"document": []}}, "invalid-input"),
        ("task", {"phase_skills": {"document": ["qa"]}}, "invalid-input"),
    ],
)
def test_invalid_retained_phase_maps_are_refused_without_reopening(
    repository, family, changes, code
):
    from adaptive_execution import validate_phase_mappings

    value, document, binding = retained_phase_mapping(repository, family)
    value["target"]["procedure_plan"].update(changes)
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    with pytest.raises(BundleError) as error:
        validate_phase_mappings(document, binding, value)
    assert error.value.code == code
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("family", ["task", "goal", "design", "diagnosis"])
def test_retained_phase_maps_preserve_family_defaults_and_inert_other_maps(
    repository, family
):
    from adaptive_execution import validate_phase_mappings

    value, document, binding = retained_phase_mapping(repository, family)
    plan = value["target"]["procedure_plan"]
    if family == "task":
        plan.update(phase_skills={"document": ["task-document"]}, design_phases=5)
    elif family == "goal":
        plan.update(phase_skills=5, design_phases=5, diagnosis_phases=5)
    elif family == "design":
        plan.update(
            phase_skills={"discover": ["interview", "pm"], "draft": ["seed"]},
            design_phases={"discover": "discovery", "apply-documents": "application"},
            diagnosis_phases=5,
        )
    else:
        plan.update(
            phase_skills={"capture-baseline": ["interview"], "quality": ["qa"]},
            diagnosis_phases={
                "investigate": "investigation",
                "document": "documentation",
            },
            design_phases=5,
        )
    original = copy.deepcopy(binding)
    assert validate_phase_mappings(document, binding, value) == {}
    assert binding == original
    assert not (repository / "definitions/.local").exists()


def test_prestart_accepts_noncanonical_grouped_task_phase_owners(repository):
    from test_adaptive_suitability_v3_unit import current_prepared, record_dispatch
    from test_adaptive_suitability_v3_unit import report_for as pair_report

    _, client, value = current_prepared(repository)
    value["target"]["procedure_plan"]["phase_skills"] = {
        "deliver": ["task-document", "task-verify"]
    }
    requested = qualify_prepared(repository, value, client=client)
    assert requested["status"] == "assessment-required"
    original = Path(value["target"]["prepared_definition"]["group_path"]).read_bytes()
    result = qualify_prepared(
        repository,
        value,
        client=client,
        assessment=pair_report(record_dispatch(requested, value)),
        retain=True,
    )
    assert result["status"] == "qualified"
    assert result["retention"]["group_source"] == original
    assert (
        result["retention"]["binding"]["nodes"]["group"]["implement"]["role"]
        == "executor"
    )


@pytest.mark.parametrize(
    "family,changes",
    [
        ("diagnosis", {"phase_skills": 5}),
        ("diagnosis", {"diagnosis_phases": {"document": "baseline"}}),
        ("design", {"design_phases": {"apply-documents": "discovery"}}),
    ],
)
def test_legacy_phase_ownership_cannot_enter_v3_preparation(
    repository, family, changes
):
    from unittest.mock import Mock

    from adaptive_entrypoint import EntryPointError

    value, _, _ = retained_phase_mapping(repository, family)
    value["target"]["procedure_plan"].update(changes, generation=2)
    client = Mock()
    before = {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()}
    with pytest.raises(EntryPointError, match="Declared Aquarium generation differs"):
        prepare(repository, value, client=client)
    assert client.mock_calls == []
    assert {p: p.read_bytes() for p in repository.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("family", ["goal", "validation"])
@pytest.mark.parametrize(
    "fault", [None, "mapping", "binding-bytes", "failed-structure"]
)
def test_qualify_prepared_uses_full_registered_squad_binding(
    repository, monkeypatch, family, fault
):
    import adaptive_suitability
    from adaptive_admission import read_pair_package
    from adaptive_definitions import canonical_json, definition_id
    from test_adaptive_preparation_unit import package_oracle, squad_package_assignment

    value, record = squad_package_assignment(repository, family)
    base, group, binding = read_pair_package(record)
    oracle = package_oracle(repository, record)
    prepared = prepare(repository, value, client=oracle)["assignment"]
    definition = prepared["target"]["prepared_definition"]
    path = Path(definition["binding_path"])
    assert (
        Path(definition["source_path"]).read_bytes(),
        Path(definition["group_path"]).read_bytes(),
        path.read_bytes(),
    ) == (base, group, canonical_json(binding))
    if fault == "mapping":
        changed = copy.deepcopy(binding)
        changed["entrypoints"] = [*changed["entrypoints"], "epic-handler"]
        path.write_bytes(canonical_json(changed))
    elif fault == "binding-bytes":
        changed = copy.deepcopy(binding)
        changed["group"]["source_sha256"] = sha256(b"foreign group bytes")
        path.write_bytes(canonical_json(changed))
    elif fault == "failed-structure":
        monkeypatch.setattr(
            adaptive_suitability,
            "qualify",
            lambda *args, **kwargs: {
                "status": "incompatible",
                "issues": [{"property": "fixture-proof"}],
            },
        )
    if fault:
        before = list(oracle.calls)
        with pytest.raises(BundleError) as caught:
            qualify_prepared(repository, prepared, client=oracle, retain=True)
        assert caught.value.code == (
            "incompatible" if fault == "failed-structure" else "source-drift"
        )
        if fault != "failed-structure":
            assert oracle.calls == before
        assert not (repository / "definitions/.local").exists()
    else:
        result = qualify_prepared(repository, prepared, client=oracle, retain=True)
        assert result["binding"] == binding
        assert result["status"] == "qualified-known"
        assert result["structural"]["status"] == "compatible"
        assert result["retention"]["bundle_id"] == definition_id(binding)
        assert result["retention"]["group_source"] == group
        assert result["retention"]["source"] == base


def squad_p06_approval(plan, route, plan_raw):
    from adaptive_admission import installed_package, read_pair_package
    from adaptive_definitions import canonical_json, definition_id

    bases = {}
    for family in ("goal", "validation"):
        record = installed_package(f"adaptive/reusable/epic-squad-{family}-v3.yaml")
        base, group, binding = read_pair_package(record)
        bases[family] = {
            "family": family,
            "source_sha256": sha256(base),
            "group_source_sha256": sha256(group),
            "binding_sha256": sha256(canonical_json(binding)),
            "bundle_id": definition_id(binding),
            "native": {part: binding[part] for part in ("base", "group")},
            "review_route": route,
        }
    return {
        "source": "user",
        "decision": "approved",
        "plan": plan,
        "plan_sha256": sha256(plan_raw),
        "plan_bytes": len(plan_raw),
        "planning_basis": bases,
    }


@pytest.mark.parametrize("family", ["goal", "validation"])
@pytest.mark.parametrize(
    "fault",
    [
        None,
        "inline-plan",
        "missing-approval",
        "missing-sibling",
        "wrong-sibling",
        "changed-plan-content",
        "plan_sha256",
        "plan_bytes",
        "source_sha256",
        "group_source_sha256",
        "binding_sha256",
        "bundle_id",
        "native",
        "review_route",
        "due_capabilities",
        "required_endpoints",
    ],
)
def test_squad_p07_pair_proof_and_start_preserve_exact_p06_basis(
    repository, family, fault
):
    from adaptive_squad import scoped_squad_planning_approval
    from test_adaptive_preparation_unit import package_oracle, squad_package_assignment

    value, record = squad_package_assignment(repository, family)
    oracle = package_oracle(repository, record)
    current = prepare(repository, value, client=oracle)["assignment"]
    plan_raw = (
        "# Epic plan\n\nConfirm scope and validation for café delivery.\n".encode()
    )
    plan_path = repository / "epic-plan.md"
    plan_path.write_bytes(plan_raw)
    plan = {"path": plan_path.name, "sha256": sha256(plan_raw), "bytes": len(plan_raw)}
    if fault == "inline-plan":
        plan = plan_raw.decode()
    current["target"]["plan"] = plan
    approval = squad_p06_approval(plan, "not-required", plan_raw)
    basis = approval["planning_basis"][family]
    sibling = "validation" if family == "goal" else "goal"
    if fault != "missing-approval":
        current["authority"]["user_directions"] = [approval]
    if fault in basis:
        basis[fault] = "foreign"
    elif fault == "missing-sibling":
        del approval["planning_basis"][sibling]
    elif fault == "wrong-sibling":
        approval["planning_basis"][sibling]["native"] = basis["native"]
    elif fault == "changed-plan-content":
        plan_path.write_bytes(plan_raw.replace(b"delivery", b"decision"))
    elif fault == "plan_sha256":
        approval[fault] = sha256(b"Different approved plan")
    elif fault == "plan_bytes":
        approval[fault] = len(plan_raw) - 1
    elif fault == "due_capabilities":
        current["target"]["qualification_context"] = {
            "due_capabilities": ["aquarium.design.application-approval/v3"]
        }
    elif fault == "required_endpoints":
        current["target"]["qualification_context"] = {
            "required_endpoints": [
                {"document": "base", "node": "missing", "item": "original-evidence"}
            ]
        }
    if fault in {"due_capabilities", "required_endpoints"}:
        with pytest.raises(BundleError, match="Pair suitability structure failed"):
            qualify_prepared(repository, current, client=oracle, retain=True)
        assert not (repository / "definitions/.local").exists()
        return

    before = list(oracle.calls)
    if fault in {None, "inline-plan"}:
        qualified = qualify_prepared(repository, current, client=oracle, retain=True)
        assert qualified["activation"] == "not-performed"
        assert qualified["retention"]["bundle_id"] == basis["bundle_id"]
        before = list(oracle.calls)
        assert (
            scoped_squad_planning_approval(repository, current, qualified["binding"])
            == approval
        )
    else:
        with pytest.raises(BundleError) as caught:
            scoped_squad_planning_approval(repository, current, record["binding"])
        assert caught.value.code == (
            "authority-required" if fault == "missing-approval" else "source-drift"
        )
    assert oracle.calls == before
    assert not (repository / ".podway/runtime").exists()
