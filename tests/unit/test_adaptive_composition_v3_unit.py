"""Typed Group fragment imports preserve immutable Base governance."""

import copy
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, sha256
from adaptive_composition import compose, derived_pair_contract, expand_group_fragment
from adaptive_definitions import (
    ASSETS,
    FRAGMENT_V3,
    canonical_json,
    native_document,
    operation_contracts,
    validate_definition,
)
from adaptive_qualification import qualify
from test_adaptive_admission_v3_unit import documents


def doc_component():
    locator = "adaptive/reusable/documentation-v3.fragment.json"
    return {
        "namespace": "extra-doc",
        "kind": "fragment",
        "source": {"asset": locator, "sha256": sha256((ASSETS / locator).read_bytes())},
        "mapping": {
            "nodes": {
                "document-basis": {
                    "kind": "action",
                    "role": "coordinator",
                    "effects": ["evidence"],
                    "capabilities": [],
                }
            }
        },
    }


def doc_draft():
    return {
        "kind": "compose",
        "installed": "podway/procedures/aquarium-task-v3.yaml",
        "composition": {
            "components": [doc_component()],
            "entry": {"component": "extra-doc"},
            "control": [
                {
                    "from": {"component": "extra-doc", "exit": "prepared"},
                    "to": {"component": "root", "node": "implement"},
                }
            ],
        },
    }


def test_group_only_fragment_leaves_exact_base_and_ports(tmp_path):
    base, group, binding = documents()
    result = compose(tmp_path, doc_draft(), generation=3)
    assert result["base"] == base
    assert result["group"]["plan_inputs"] == group["plan_inputs"]
    assert result["mapping"]["nodes"]["base"] == binding["nodes"]["base"]
    assert result["group"]["graph"]["entry"] == "extra-doc-document-basis"
    assert (
        qualify(result["base"], result["mapping"], group=result["group"])["status"]
        == "compatible"
    )


@pytest.mark.parametrize(
    ("fragment_name", "pair"),
    [
        ("documentation-v3.fragment.json", "aquarium-task-v3"),
        ("conditional-ui-v3.fragment.json", "aquarium-task-v3"),
        ("technical-review-v3.fragment.json", "aquarium-task-v3"),
        ("common-epic-goal-v3.fragment.yaml", "aquarium-epic-handler-goal-v3"),
        (
            "common-epic-validation-v3.fragment.yaml",
            "aquarium-epic-handler-validation-v3",
        ),
    ],
)
def test_shipped_group_fragment_expansion_preserves_ports_and_private_routes(
    fragment_name, pair
):
    _, group, _ = documents(pair)
    fragment = native_document(
        (ASSETS / "adaptive/reusable" / fragment_name).read_bytes(), FRAGMENT_V3
    )
    validate_definition(fragment)
    registry = operation_contracts(3)
    nodes = {}
    for placement in fragment["placements"]:
        definition = fragment["node_definitions"][placement["use"]]
        contract = registry[sha256(canonical_json(definition))]
        nodes[placement["id"]] = {
            "kind": definition["type"],
            "role": contract["roles"][0],
            "effects": [contract["effect"]],
            "capabilities": [],
        }
    expanded = expand_group_fragment(
        fragment,
        {
            "namespace": "bounded",
            "mapping": {"nodes": nodes},
            "rework": {
                edge["port"]: group["graph"]["entry"]
                for edge in fragment["external_rework"].values()
            },
        },
        group,
        registry,
    )
    assert expanded["entry"] == "bounded-" + fragment["entry"]
    assert expanded["exits"] == {
        name: "bounded-" + node for name, node in fragment["exits"].items()
    }
    assert expanded["placements"].keys() == {
        "bounded-" + identifier for identifier in nodes
    }
    for name, port in fragment["outputs"].items():
        rewritten = expanded["ports"]["outputs"][name]["endpoint"]
        assert rewritten == port["endpoint"] | {
            "node": "bounded-" + port["endpoint"]["node"]
        }
    for edge in fragment["internal_rework"]:
        routes = expanded["placements"]["bounded-" + edge["from"]]["routes"].values()
        assert {"effect": "rework", "to": "bounded-" + edge["to"]} in routes
    assert not any(row.get("terminal") for row in expanded["placements"].values())


@pytest.mark.parametrize(
    "bad", ["wrong-plan", "non-group", "private-target", "missing-output", "effect"]
)
def test_fragment_refuses_unapproved_wiring(tmp_path, bad):
    draft = doc_draft()
    component = draft["composition"]["components"][0]
    if bad == "wrong-plan":
        component["plan"] = {"scope-evidence": "consumed-review-ordinals"}
    elif bad == "non-group":
        component["kind"] = "whole"
    elif bad == "private-target":
        draft["composition"]["entry"]["node"] = "document-basis"
    elif bad == "missing-output":
        draft["composition"]["control"][0]["from"]["exit"] = "wrong"
    else:
        component["mapping"]["closeout"] = []
    with pytest.raises(BundleError):
        compose(tmp_path, draft, generation=3)


def test_definition_derivation_is_recomputed_after_aliasing():
    _, group, _ = documents()
    component = doc_component()
    component["fields"] = {
        "document-basis": {"documentation-evidence": "extra-evidence"}
    }
    raw = (ASSETS / component["source"]["asset"]).read_bytes()
    fragment = native_document(raw, FRAGMENT_V3)
    registry = operation_contracts(3)
    expanded = expand_group_fragment(fragment, component, group, registry)
    contract = next(iter(expanded["contracts"].values()))
    definition = expanded["definitions"]["extra-doc-document-basis"]
    assert derived_pair_contract(definition, contract, registry)
    forged = copy.deepcopy(definition)
    forged["intent"] = "A different operation."
    assert not derived_pair_contract(forged, contract, registry)
