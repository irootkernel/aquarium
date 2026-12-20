"""Closed v3 catalogue schemas and digest-keyed operation authority."""

import copy
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import read_pair_package, source_records
from adaptive_definitions import (
    ASSETS,
    FRAGMENT_V3,
    DefinitionError,
    capability_signatures,
    native_document,
    pair_key,
    parse_definition,
    validate_definition,
)
from adaptive_qualification import qualify
from adaptive_suitability import (
    BOOTSTRAP_DIGEST_V3,
    BOOTSTRAP_SIGNATURE_V3,
    add_pair_bootstrap,
)
from test_adaptive_admission_v3_unit import FIXTURES, documents


def test_each_explicit_binding_and_fragment_is_closed():
    records = list(source_records(generation=3))
    assert len(records) == 11
    for version, record in records:
        assert version == 3
        _, _, binding = read_pair_package(record)
        assert pair_key(binding)[0][2] == record["base"]["digest"]
    fragments = sorted((ASSETS / "adaptive/reusable").glob("*-v3.fragment.*"))
    assert len(fragments) == 5
    for path in fragments:
        fragment = native_document(path.read_bytes(), FRAGMENT_V3)
        assert validate_definition(fragment)["target"] == "group"


def test_format_fixture_binding_pins_two_sources():
    from adaptive_bundles import sha256

    binding = parse_definition((FIXTURES / "interface-binding.json").read_bytes())
    for part in ("base", "group"):
        assert binding[part]["source_sha256"] == sha256(
            (FIXTURES / f"interface-{part}.yaml").read_bytes()
        )


def test_registry_overlap_is_generation_specific():
    name = "aquarium.design.application-approval/v3"
    assert capability_signatures()[name]["kind"] == "action"
    assert capability_signatures(3)[name]["kind"] == "decision"
    base, group, binding = documents("aquarium-design-v3")
    result = qualify(
        base, binding, group=group, signatures={name: capability_signatures(2)[name]}
    )
    assert result["issues"][0]["property"] == "capability-contract-conflict"


def test_exact_definition_operation_can_originate_in_another_document():
    base, group, binding = documents("aquarium-task-goal-control-v3")
    assert any(
        contract["basis"]["native_id"] != base["id"]
        for contract in binding["semantic_contracts"].values()
    )
    assert qualify(base, binding, group=group)["status"] == "compatible"
    group["node_definitions"]["implement"]["intent"] = (
        "The operation content has changed."
    )
    assert (
        qualify(base, binding, group=group)["issues"][0]["property"]
        == "operation-contract"
    )


@pytest.mark.parametrize(
    "field", ["terminal", "execution_result", "session_goal", "base"]
)
def test_fragment_governance_escape_refused(field):
    path = ASSETS / "adaptive/reusable/documentation-v3.fragment.json"
    fragment = native_document(path.read_bytes(), FRAGMENT_V3)
    entry = fragment["placements"][0]
    if field == "terminal":
        entry["terminal"] = True
    elif field == "execution_result":
        entry["evidence_from"][0]["scope"] = "execution_result"
    elif field == "session_goal":
        fragment["node_definitions"][entry["use"]]["assessment"] = {
            "target": "session_goal"
        }
    else:
        fragment["target"] = "base"
    with pytest.raises(DefinitionError):
        validate_definition(fragment)


def test_closed_binding_rejects_dual_scope_shadow():
    _, _, binding = documents()
    modified = copy.deepcopy(binding)
    capability = modified["nodes"]["group"]["decide-review"]["capabilities"][0]
    capability["fields"]["consumed-review-ordinals"]["node"] = "review"
    with pytest.raises(DefinitionError):
        validate_definition(modified)


def test_bootstrap_pin_is_the_same_across_pairs():
    for name in ("aquarium-task-v3", "aquarium-design-v3"):
        base, _, binding = documents(name)
        derived, updated = add_pair_bootstrap(base, binding)
        validate_definition(updated)
        signature = updated["capability_definitions"][BOOTSTRAP_SIGNATURE_V3]
        check = next(
            i
            for i in derived["node_definitions"]["suitability-bootstrap"]["items"]
            if i["id"] == "suitability-current"
        )
        assert (
            signature["fields"]["suitability-current"]["operation_digest"]
            == check["operation_digest"]
            == BOOTSTRAP_DIGEST_V3
        )
        assert derived["execution_group"] == base["execution_group"]
