"""Closed definitions and necessary signatures, without admission/runtime claims."""

import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from test_procedure_alignment_contracts import historical_package_file

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins/aquarium"
spec = importlib.util.spec_from_file_location(
    "adaptive_definitions", PLUGIN / "shared/adaptive_definitions.py"
)
adaptive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adaptive)
FIXTURES = ROOT / "tests/fixtures/adaptive"


def example(name="documentation.binding.json"):
    return adaptive.parse_definition((FIXTURES / name).read_bytes())


def archived_source(family):
    """Read the released definitions used by the flat v2 signature tests."""
    return yaml.safe_load(
        historical_package_file(f"podway/procedures/aquarium-{family}-v2.yaml")
    )


def test_schemas_and_canonical_examples():
    for schema in adaptive.SCHEMAS.values():
        Draft202012Validator.check_schema(
            json.loads((PLUGIN / "assets/schemas" / schema).read_text())
        )
    for path in FIXTURES.glob("*.json"):
        value = adaptive.parse_definition(path.read_bytes())
        assert adaptive.canonical_json(value) == path.read_bytes()


@pytest.mark.parametrize(
    "name", ["documentation.binding.json", "documentation.fragment.json"]
)
def test_retained_definitions_preserve_identity_and_reject_mixed_role_domains(name):
    path = ROOT / "tests/fixtures/adaptive-v1" / name
    legacy = adaptive.parse_definition(path.read_bytes())
    assert adaptive.canonical_json(legacy) == path.read_bytes()
    current = example(name)
    if "nodes" in legacy:
        assert adaptive.native_key(legacy) == tuple(
            legacy["procedure"][key] for key in ("id", "version", "digest")
        )
        legacy["nodes"]["write"]["role"] = "executor"
        current["nodes"]["write"]["role"] = "worker"
        for value in (legacy, current):
            with pytest.raises(adaptive.DefinitionError):
                adaptive.validate_definition(value)
    else:
        assert legacy["schema"] == "aquarium.procedure-fragment/v1"
        assert current["schema"] == "aquarium.procedure-fragment/v2"


def test_current_qualification_keeps_retained_bindings_on_their_original_contract(
    monkeypatch,
):
    monkeypatch.syspath_prepend(str(PLUGIN / "shared"))
    from adaptive_qualification import qualify

    raw = (ROOT / "tests/fixtures/adaptive-v1/documentation.binding.json").read_bytes()
    binding = adaptive.parse_definition(raw)
    result = qualify({}, binding)
    assert result["status"] == "incompatible"
    assert {issue["property"] for issue in result["issues"]} == {"retained-contract"}
    assert adaptive.canonical_json(binding) == raw


def test_canonical_identity_preserves_unicode_and_array_order():
    assert adaptive.canonical_json({"z": "한글", "a": [2, 1]}) == (
        '{"a":[2,1],"z":"한글"}'.encode()
    )
    value = example()
    reordered = copy.deepcopy(dict(reversed(list(value.items()))))
    assert adaptive.definition_id(value) == adaptive.definition_id(reordered)
    value["procedure"]["source_sha256"] = "sha256:" + "c" * 64
    assert adaptive.definition_id(value) != adaptive.definition_id(reordered)


@pytest.mark.parametrize(
    "payload",
    [b'{"schema":"one","schema":"two"}', b'{"a":NaN}', b'{"a":1e999}', b"\xff"],
)
def test_unsafe_json_rejects(payload):
    with pytest.raises(adaptive.DefinitionError):
        adaptive.parse_definition(payload)


@pytest.mark.parametrize(
    "field", ["session_id", "approval", "bundle_id", "path", "results"]
)
def test_binding_has_no_runtime_or_self_identity_fields(field):
    value = example()
    value[field] = "not-definition-data"
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


def test_binding_exact_tuple_and_source_bytes_are_distinct():
    value = example()
    key = adaptive.native_key(value)
    value["procedure"]["source_sha256"] = "sha256:" + "c" * 64
    assert adaptive.native_key(value) == key
    value["procedure"]["digest"] = "sha256:" + "d" * 64
    assert adaptive.native_key(value) != key


@pytest.mark.parametrize("version", ["0", "-1", "01", 1, "1\n"])
def test_native_version_requires_positive_decimal_string(version):
    value = example()
    value["procedure"]["version"] = version
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


V2_FAMILY_ENTRYPOINTS = {
    family: entrypoints
    for family, entrypoints in adaptive.FAMILY_ENTRYPOINTS.items()
    if family != "initiative"
}


@pytest.mark.parametrize("family,entrypoints", V2_FAMILY_ENTRYPOINTS.items())
def test_family_overlays_share_definition(family, entrypoints):
    value = example()
    value.update(family=family, entrypoints=sorted(entrypoints))
    value["procedure"]["id"] = f"aquarium-adapt-{family}-documentation-example"
    adaptive.validate_definition(value)
    value["entrypoints"].append("war-room" if family != "diagnosis" else "task-handler")
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


def test_fragments_exclude_parent_goal_and_require_local_boundaries():
    value = example("documentation.fragment.json")
    value["node_definitions"]["assess"]["assessment"] = {
        "target": "session_goal",
        "outcomes": {"pass": "achieved"},
    }
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)
    value = example("documentation.fragment.json")
    value["internal_rework"].append({"from": "assess", "to": "other/private-node"})
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


@pytest.mark.parametrize("family", ["task", "goal", "validation", "design", "war-room"])
def test_archived_flat_final_assessment_signature_preserves_released_type_semantics(
    family,
):
    definition = archived_source(family)["node_definitions"][
        "final-evaluator-assessment-record"
    ]
    signature = (
        "aquarium."
        + ("diagnosis" if family == "war-room" else family)
        + ".final-assessment/v2"
    )
    assert adaptive.check_capability(definition, signature)["status"] == "compatible"
    wrong = copy.deepcopy(definition)
    next(i for i in wrong["items"] if i["id"] == "evaluator-verdict")["type"] = "text"
    assert adaptive.check_capability(wrong, signature)["status"] == "incompatible"


def test_namespaces_typed_aliases_and_extra_bookkeeping_are_supported():
    definition = archived_source("task")["node_definitions"][
        "final-evaluator-assessment-record"
    ]
    aliases = {item["id"]: "typed-" + item["id"] for item in definition["items"]}
    for item in definition["items"]:
        item["id"] = aliases[item["id"]]
    definition["items"].append(
        {"id": "unrelated-note", "type": "text", "required": False}
    )
    result = adaptive.check_capability(
        definition, "aquarium.task.final-assessment/v2", aliases
    )
    assert result["status"] == "compatible"
    aliases["evaluator-verdict"] = aliases["evaluator-assessment"]
    assert (
        adaptive.check_capability(
            definition, "aquarium.task.final-assessment/v2", aliases
        )["status"]
        == "incompatible"
    )


def test_negative_results_record_but_unrelated_pass_only_checks_are_allowed():
    definition = archived_source("task")["node_definitions"][
        "final-evaluator-assessment-record"
    ]
    applicability = next(
        i for i in definition["items"] if i["id"] == "evaluator-applicability"
    )
    applicability["accepted_outcomes"] = ["pass"]
    assert (
        adaptive.check_capability(definition, "aquarium.task.final-assessment/v2")[
            "status"
        ]
        == "incompatible"
    )
    applicability["accepted_outcomes"] += ["fail", "inconclusive"]
    definition["items"].append(
        {"id": "unrelated-check", "type": "check_result", "accepted_outcomes": ["pass"]}
    )
    assert (
        adaptive.check_capability(definition, "aquarium.task.final-assessment/v2")[
            "status"
        ]
        == "compatible"
    )


def test_unknown_operations_are_not_established_and_explicit_extensions_work():
    definition = archived_source("task")["node_definitions"][
        "final-evaluator-assessment-record"
    ]
    signature = "aquarium.example.changed-assessment/v1"
    assert (
        adaptive.check_capability(definition, signature)["status"] == "not-established"
    )
    registry = {
        signature: adaptive.capability_signatures()["aquarium.task.final-assessment/v2"]
    }
    assert (
        adaptive.check_capability(definition, signature, signatures=registry)["status"]
        == "compatible"
    )
    applicability = next(
        i for i in definition["items"] if i["id"] == "evaluator-applicability"
    )
    applicability["operation_digest"] = "sha256:" + "0" * 64
    assert (
        adaptive.check_capability(definition, signature, signatures=registry)["status"]
        == "incompatible"
    )


def test_binding_rejects_unknown_boundary_without_inventing_goal_success():
    value = example()
    value["goal_assessments"][0]["node"] = "missing"
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)
    value = example()
    value["goal_assessments"][0]["outcomes"]["done"] = "completed"
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


def test_retained_reference_registry_matches_historical_operation_declarations(
    monkeypatch,
):
    monkeypatch.syspath_prepend(str(PLUGIN / "shared"))
    families = {"diagnosis": "war-room"}
    for name in adaptive.capability_signatures():
        family = name.split(".")[1]
        if family == "shared":
            from adaptive_suitability import add_bootstrap

            native = yaml.safe_load(
                historical_package_file("adaptive/reusable/task-goal-control.yaml")
            )
            mapping = json.loads(
                historical_package_file(
                    "adaptive/reusable/task-goal-control.binding.json"
                )
            )
            definitions = add_bootstrap(native, mapping)[0]["node_definitions"]
        else:
            definitions = archived_source(families.get(family, family))[
                "node_definitions"
            ]
        if family == "design" and name in {
            "aquarium.design.approval/v2",
            "aquarium.design.application-approval/v2",
        }:
            definitions = yaml.safe_load(
                (ROOT / "tests/fixtures/aquarium-design-v12.yaml").read_bytes()
            )["node_definitions"]
        assert any(
            adaptive.check_capability(definition, name)["status"] == "compatible"
            for definition in definitions.values()
        ), name


def test_genuine_work_and_evidence_structures_share_the_definition_interface():
    documents = example()
    performance = example("performance.binding.json")
    assert len(performance["nodes"]) > len(documents["nodes"])
    docs_obligation = documents["obligations"]["documentation"]
    perf_obligation = performance["obligations"]["performance"]
    assert len(perf_obligation["producers"]) == 2
    assert len(perf_obligation["evidence"]) > len(docs_obligation["evidence"])
    assert perf_obligation["decision"] != performance["goal_assessments"][0]["node"]
    assert docs_obligation["decision"] == documents["goal_assessments"][0]["node"]


def test_unchanged_foreign_native_versions_are_preserved():
    value = example()
    value["procedure"].update(id="foreign-definition", version="release-a")
    adaptive.validate_definition(value)
    assert adaptive.native_key(value)[1] == "release-a"


def test_executor_handoff_label_cannot_supply_assessment_signature():
    executor = archived_source("goal")["node_definitions"]["work-record"]
    assert (
        adaptive.check_capability(executor, "aquarium.goal.final-assessment/v2")[
            "status"
        ]
        == "incompatible"
    )


@pytest.mark.parametrize("family", ["task", "goal", "validation", "design", "war-room"])
def test_native_goal_mapping_and_shared_closeout_are_representable(family):
    from test_adaptive_admission_v3_unit import documents

    base, group, binding = documents(f"aquarium-{family}-v3")
    adaptive.validate_definition(binding)
    [assessment] = binding["goal_assessments"]
    assert base["goal_tracking"] is True
    assert (
        base["node_definitions"]["assess-goal"]["assessment"]["outcomes"]
        == assessment["outcomes"]
    )
    assert set(assessment["outcomes"].values()) == {
        "achieved",
        "not_achieved",
        "superseded",
    }
    assert {row["kind"] for row in binding["closeout"]} == {"accepted", "stopped"}
    assert all(
        row["node"]["document"] == "base" and assessment["node"] in row["requires"]
        for row in binding["closeout"]
    )
    assert all("assessment" not in item for item in group["node_definitions"].values())


def test_selected_provider_and_unused_outcome_specializations_are_supported():
    review = archived_source("goal")["node_definitions"]["evidence-record"]
    for item in review["items"]:
        if item["id"] == "review-route":
            item["choices"] = ["herdr"]
        elif item["id"] == "prior-review-route":
            item["choices"] = ["not-applicable", "herdr"]
    assert (
        adaptive.check_capability(review, "aquarium.goal.review-routing/v2")["status"]
        == "compatible"
    )
    final = archived_source("goal")["node_definitions"][
        "final-evaluator-assessment-record"
    ]
    next(i for i in final["items"] if i["id"] == "evaluator-goal-outcome")[
        "choices"
    ] = [
        "achieved",
        "not-achieved",
    ]
    assert (
        adaptive.check_capability(final, "aquarium.goal.final-assessment/v2")["status"]
        == "compatible"
    )
    approval = archived_source("goal")["node_definitions"]["approval-decision"]
    approval["options"] = [o for o in approval["options"] if o["id"] != "delegated"]
    assert (
        adaptive.check_capability(approval, "aquarium.goal.approval/v2")["status"]
        == "compatible"
    )


def test_changed_conditional_requirement_needs_proof_but_stronger_requirement_matches():
    review = archived_source("goal")["node_definitions"]["evidence-record"]
    item = next(
        i for i in review["items"] if i["id"] == "assessment-ordinal-continuity"
    )
    item["required_when"] = [{"item": "another-selector", "equals": "review"}]
    assert (
        adaptive.check_capability(review, "aquarium.goal.review-control/v2")["status"]
        == "not-established"
    )
    item["required"] = True
    item.pop("required_when")
    assert (
        adaptive.check_capability(review, "aquarium.goal.review-control/v2")["status"]
        == "compatible"
    )


def test_origin_versions_preserve_foreign_sources_and_parameters_exclude_run_values():
    value = example()
    value["origins"] = [
        {
            "id": "foreign-source",
            "version": "release-a",
            "sha256": "sha256:" + "e" * 64,
            "source": "reusable/foreign/procedure.yaml",
        }
    ]
    adaptive.validate_definition(value)
    value["parameters"]["document"]["value"] = "this-run-document.md"
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


@pytest.mark.parametrize("family", ["task", "goal", "validation", "design", "war-room"])
def test_every_required_canonical_evaluator_and_quality_operation_has_a_signature(
    family,
):
    from adaptive_qualification import qualify
    from test_adaptive_admission_v3_unit import documents

    base, group, binding = documents(f"aquarium-{family}-v3")
    result = qualify(base, binding, group=group)
    assert result["status"] == "compatible", result
    registry = adaptive.capability_signatures(3)
    placements = [
        (part, name, node)
        for part, nodes in binding["nodes"].items()
        for name, node in nodes.items()
        if node["kind"] == "action"
        and ("assessment" in node["effects"] or name == "quality")
    ]
    assert {part for part, _, _ in placements} == {"base", "group"}
    for part, name, node in placements:
        assert f"{part}/{name}" in result["operations"]
        assert node["capabilities"]
        assert all(row["signature"] in registry for row in node["capabilities"])


@pytest.mark.parametrize(
    "field", ["evaluator-unmet-criteria", "evaluator-unverified-criteria"]
)
@pytest.mark.parametrize("maximum", [0, 1, 7])
def test_mandatory_gap_capacity_needs_exact_proof(field, maximum):
    definition = archived_source("task")["node_definitions"][
        "final-evaluator-assessment-record"
    ]
    next(i for i in definition["items"] if i["id"] == field)["maximum"] = maximum
    signature = "aquarium.task.final-assessment/v2"
    assert (
        adaptive.check_capability(definition, signature)["status"] == "not-established"
    )
    assert (
        adaptive.check_capability(definition, signature, criterion_capacity=maximum)[
            "status"
        ]
        == "compatible"
    )
    assert (
        adaptive.check_capability(
            definition, signature, criterion_capacity=maximum + 1
        )["status"]
        == "incompatible"
    )
    definition["items"].append(
        {
            "id": "unrelated-count",
            "type": "integer",
            "required": True,
            "minimum": 0,
            "maximum": 0,
        }
    )
    assert (
        adaptive.check_capability(definition, signature, criterion_capacity=maximum)[
            "status"
        ]
        == "compatible"
    )


@pytest.mark.parametrize("discriminator", [[], {}, None, 1, True])
def test_non_string_schema_is_a_definition_error(discriminator):
    with pytest.raises(adaptive.DefinitionError):
        adaptive.parse_definition(json.dumps({"schema": discriminator}))


@pytest.mark.parametrize("family", V2_FAMILY_ENTRYPOINTS)
def test_adaptive_identity_requires_its_actual_family_and_nonempty_token(family):
    value = example()
    value.update(family=family, entrypoints=sorted(V2_FAMILY_ENTRYPOINTS[family]))
    value["procedure"]["id"] = f"aquarium-adapt-{family}-token"
    adaptive.validate_definition(value)
    other = "goal" if family != "goal" else "task"
    for identity in [
        f"aquarium-adapt-{other}-token",
        f"aquarium-adapt-{family}",
        f"aquarium-adapt-{family}-",
    ]:
        value["procedure"]["id"] = identity
        with pytest.raises(adaptive.DefinitionError):
            adaptive.validate_definition(value)
    value["procedure"].update(id="foreign-source", version="release-a")
    adaptive.validate_definition(value)


@pytest.mark.parametrize("mutation", ["missing-rejection", "optional-reason"])
def test_approval_negative_controls(mutation):
    definition = archived_source("goal")["node_definitions"]["approval-decision"]
    if mutation == "missing-rejection":
        definition["options"] = [
            option
            for option in definition["options"]
            if option["id"] != "changes-requested"
        ]
    else:
        definition["reason"]["required"] = False
    assert (
        adaptive.check_capability(definition, "aquarium.goal.approval/v2")["status"]
        == "incompatible"
    )


@pytest.mark.parametrize("mutation", ["closeout-prerequisite", "obligation-evidence"])
def test_binding_placement_reference_negative_controls(mutation):
    value = example()
    if mutation == "closeout-prerequisite":
        value["closeout"][0]["requires"].append("missing")
    else:
        value["obligations"]["documentation"]["evidence"][0]["node"] = "missing"
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


@pytest.mark.parametrize("mutation", ["port-item", "port-node", "exit"])
def test_fragment_port_and_exit_negative_controls(mutation):
    value = example("documentation.fragment.json")
    if mutation == "port-item":
        value["outputs"]["delivery"]["endpoint"]["item"] = "missing"
    elif mutation == "port-node":
        value["outputs"]["delivery"]["endpoint"]["node"] = "missing"
    else:
        value["exits"]["assessed"] = "missing"
    with pytest.raises(adaptive.DefinitionError):
        adaptive.validate_definition(value)


@pytest.mark.parametrize(
    "capability,definition,field",
    [
        ("acceptance", "outcome-record", "acceptance-source"),
        ("review-control", "evidence-record", "assessment-ordinal-continuity"),
    ],
)
def test_acceptance_and_review_declaration_negative_controls(
    capability, definition, field
):
    declaration = archived_source("goal")["node_definitions"][definition]
    declaration["items"] = [
        item for item in declaration["items"] if item["id"] != field
    ]
    assert (
        adaptive.check_capability(declaration, f"aquarium.goal.{capability}/v2")[
            "status"
        ]
        == "incompatible"
    )


def _load_definitions_without_csafeloader(monkeypatch):
    monkeypatch.delattr(yaml, "CSafeLoader", raising=False)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        fallback_spec = importlib.util.spec_from_file_location(
            "adaptive_definitions_fallback", PLUGIN / "shared/adaptive_definitions.py"
        )
        assert fallback_spec and fallback_spec.loader
        module = importlib.util.module_from_spec(fallback_spec)
        fallback_spec.loader.exec_module(module)
        return module
    finally:
        sys.dont_write_bytecode = previous


def test_yaml_safe_loader_and_unique_native_loader_parity(monkeypatch):
    if hasattr(yaml, "CSafeLoader"):
        assert adaptive.YAML_SAFE_LOADER is yaml.CSafeLoader
        assert issubclass(adaptive.UniqueNativeLoader, yaml.CSafeLoader)
    fallback = _load_definitions_without_csafeloader(monkeypatch)
    assert fallback.YAML_SAFE_LOADER is yaml.SafeLoader
    assert issubclass(fallback.UniqueNativeLoader, yaml.SafeLoader)

    valid_yaml = (
        f"schema: {adaptive.BASE_V3}\nid: sample\nversion: '1'\nnested:\n  a: 1\n"
    )
    assert adaptive.yaml_safe_load(valid_yaml) == fallback.yaml_safe_load(valid_yaml)
    assert adaptive.native_document(
        valid_yaml, adaptive.BASE_V3
    ) == fallback.native_document(valid_yaml, fallback.BASE_V3)

    for duplicate_yaml in (
        f"schema: {adaptive.BASE_V3}\na: 1\na: 2\n",
        f"schema: {adaptive.BASE_V3}\nnested:\n  key: first\n  key: second\n",
    ):
        with pytest.raises(adaptive.DefinitionError) as primary_err:
            adaptive.native_document(duplicate_yaml, adaptive.BASE_V3)
        with pytest.raises(fallback.DefinitionError) as fallback_err:
            fallback.native_document(duplicate_yaml, fallback.BASE_V3)
        assert primary_err.value.code == "invalid-definition"
        assert fallback_err.value.code == "invalid-definition"
        assert str(primary_err.value) == str(fallback_err.value)


@pytest.mark.parametrize(
    "payload",
    [
        "",
        b"",
        "# comment only\n",
        "a: [1, 2\n",
        "a: : b\n",
        b"\x80",
        f"schema: {adaptive.BASE_V3}\nvalue: .nan\n",
        "- item1\n- item2\n",
        "scalar\n",
        "schema: podway.procedure/v2\n",
    ],
)
def test_native_document_empty_malformed_and_invalid_structure_parity(
    monkeypatch, payload
):
    fallback = _load_definitions_without_csafeloader(monkeypatch)
    with pytest.raises(adaptive.DefinitionError) as primary_err:
        adaptive.native_document(payload, adaptive.BASE_V3)
    with pytest.raises(fallback.DefinitionError) as fallback_err:
        fallback.native_document(payload, fallback.BASE_V3)
    assert primary_err.value.code == fallback_err.value.code == "invalid-definition"
    assert str(primary_err.value) == str(fallback_err.value)


def test_validator_cache_reuse_assets_isolation_and_clear(tmp_path, monkeypatch):
    assert adaptive.clear_validator_cache == adaptive._definition_validator.cache_clear
    value = example()
    adaptive.clear_validator_cache()
    try:
        schema_name = adaptive.SCHEMAS[value["schema"]]
        adaptive.validate_definition(value)
        first_info = adaptive._definition_validator.cache_info()
        assert first_info.misses == 1
        assert first_info.hits == 0

        first_validator = adaptive._definition_validator(adaptive.ASSETS, schema_name)
        adaptive.validate_definition(value)
        second_validator = adaptive._definition_validator(adaptive.ASSETS, schema_name)
        assert first_validator is second_validator
        assert adaptive._definition_validator.cache_info().hits >= 2

        custom_schemas = tmp_path / "schemas"
        shutil.copytree(adaptive.ASSETS / "schemas", custom_schemas)
        custom_schema_path = custom_schemas / schema_name
        original_schema_text = custom_schema_path.read_text(encoding="utf-8")
        mutated_schema = json.loads(original_schema_text)
        mutated_schema["required"] = [
            *mutated_schema["required"],
            "custom_isolated_marker",
        ]
        custom_schema_path.write_text(json.dumps(mutated_schema), encoding="utf-8")

        monkeypatch.setattr(adaptive, "ASSETS", tmp_path)
        with pytest.raises(adaptive.DefinitionError, match="custom_isolated_marker"):
            adaptive.validate_definition(value)

        # Same-path mutation remains cached until cache_clear() is called.
        custom_schema_path.write_text(original_schema_text, encoding="utf-8")
        with pytest.raises(adaptive.DefinitionError, match="custom_isolated_marker"):
            adaptive.validate_definition(value)

        adaptive.clear_validator_cache()
        adaptive.validate_definition(value)
    finally:
        adaptive.clear_validator_cache()
