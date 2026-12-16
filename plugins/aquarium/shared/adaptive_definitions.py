"""Definition identities and declaration signatures; not runtime admission."""

import functools
import hashlib
import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

YAML_SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def yaml_safe_load(data):
    return yaml.load(data, Loader=YAML_SAFE_LOADER)


@functools.lru_cache
def _definition_validator(assets_dir: Path, schema_name: str) -> Draft202012Validator:
    schema = json.loads((assets_dir / "schemas" / schema_name).read_text())
    return Draft202012Validator(schema)


clear_validator_cache = _definition_validator.cache_clear

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FAMILY_ENTRYPOINTS = {
    "task": {"task-handler"},
    "goal": {"epic-handler", "epic-squad"},
    "validation": {"epic-validator", "epic-handler", "epic-squad"},
    "design": {"new-feature", "new-project", "refactor"},
    "diagnosis": {"war-room"},
    "initiative": {"initiative-commander"},
}
BINDING_V3 = "aquarium.procedure-binding/v3"
FRAGMENT_V3 = "aquarium.procedure-fragment/v3"
BASE_V3 = "podway.procedure/v3"
GROUP_V1 = "podway.execution-group/v1"
SCHEMAS = {
    BINDING_V3: "procedure-binding-v3.schema.json",
    FRAGMENT_V3: "procedure-fragment-v3.schema.json",
    "aquarium.procedure-binding/v1": "procedure-binding-v1.schema.json",
    "aquarium.procedure-fragment/v1": "procedure-fragment-v1.schema.json",
    "aquarium.procedure-binding/v2": "procedure-binding-v2.schema.json",
    "aquarium.procedure-fragment/v2": "procedure-fragment-v2.schema.json",
}


class DefinitionError(ValueError):
    """Invalid Aquarium definition, distinct from native Procedure validity."""

    def __init__(self, message, code="invalid-definition"):
        super().__init__(message)
        self.code = code


def canonical_json(value):
    """Return the Aquarium UTF-8 definition bytes, without a trailing newline."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def definition_id(value):
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DefinitionError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise DefinitionError(f"Non-finite JSON number: {value}")


def parse_definition(data):
    """Parse a closed definition; byte canonicality is checked when retained."""
    try:
        value = json.loads(
            data.decode("utf-8") if isinstance(data, bytes) else data,
            object_pairs_hook=_unique_pairs,
            parse_constant=_invalid_constant,
        )
        canonical_json(value)
    except (UnicodeError, ValueError, TypeError) as exc:
        raise DefinitionError(str(exc)) from exc
    validate_definition(value)
    return value


def validate_definition(value):
    try:
        canonical_json(value)
    except (UnicodeError, ValueError, TypeError) as exc:
        raise DefinitionError(str(exc)) from exc
    discriminator = value.get("schema") if isinstance(value, dict) else None
    schema_name = SCHEMAS.get(discriminator) if isinstance(discriminator, str) else None
    if schema_name is None:
        raise DefinitionError(
            "Unsupported Aquarium definition schema",
            "unsupported-schema"
            if isinstance(discriminator, str)
            else "invalid-definition",
        )
    if (
        discriminator
        in {"aquarium.procedure-binding/v1", "aquarium.procedure-binding/v2"}
        and isinstance(value.get("compatibility"), str)
        and value["compatibility"]
        != (
            "aquarium.adaptive/v1"
            if discriminator == "aquarium.procedure-binding/v1"
            else "aquarium.adaptive/v2"
        )
    ):
        raise DefinitionError(
            "Unsupported Aquarium compatibility contract", "unsupported-compatibility"
        )
    errors = list(_definition_validator(ASSETS, schema_name).iter_errors(value))
    if errors:
        error = errors[0]
        location = "/".join(str(part) for part in error.absolute_path)
        raise DefinitionError(f"{location or '/'}: {error.message}")
    if discriminator == BINDING_V3:
        _validate_pair_binding(value)
        return value
    if discriminator == FRAGMENT_V3:
        _validate_fragment(value, scoped=True)
        return value
    if value["schema"] in {
        "aquarium.procedure-fragment/v1",
        "aquarium.procedure-fragment/v2",
    }:
        _validate_fragment(value)
    else:
        nodes = value["nodes"]
        if not nodes:
            raise DefinitionError("Binding requires native placements")
        for declaration in value["goal_assessments"] + value["closeout"]:
            if declaration["node"] not in nodes:
                raise DefinitionError(f"Unknown boundary: {declaration['node']}")
        for declaration in value["closeout"]:
            if any(node not in nodes for node in declaration["requires"]):
                raise DefinitionError("Closeout requires an unknown placement")
        for obligation in value["obligations"].values():
            endpoints = obligation["producers"] + obligation["evidence"]
            references = [e["node"] for e in endpoints] + [obligation["decision"]]
            if obligation["assessor"] is not None:
                references.append(obligation["assessor"])
            if any(node not in nodes for node in references):
                raise DefinitionError("Obligation references an unknown placement")
    return value


def _validate_fragment(value, *, scoped=False):
    definitions = value["node_definitions"]
    placements = value["placements"]
    ids = [node.get("id") for node in placements]
    if any(not isinstance(node, str) or not node for node in ids) or len(
        set(ids)
    ) != len(ids):
        raise DefinitionError("Fragment placement IDs must be unique nonempty strings")
    known = set(ids)
    by_id = dict(zip(ids, placements))
    if value["entry"] not in known or not value["exits"]:
        raise DefinitionError("Fragment requires one declared entry and named exits")
    if any(node not in known for node in value["exits"].values()):
        raise DefinitionError("Fragment exit references an unknown placement")
    for node in placements:
        if not isinstance(node.get("use"), str) or node["use"] not in definitions:
            raise DefinitionError("Fragment placement references an unknown definition")
    for definition in definitions.values():
        assessment = definition.get("assessment")
        if isinstance(assessment, dict) and assessment.get("target") == "session_goal":
            raise DefinitionError(
                "Ordinary work fragments cannot assess the session goal"
            )
    for port in list(value["inputs"].values()) + list(value["outputs"].values()):
        if scoped and port["endpoint"]["scope"] == "plan":
            continue
        if port["endpoint"]["node"] not in known:
            raise DefinitionError("Fragment port references an unknown placement")
        placement = by_id[port["endpoint"]["node"]]
        definition = definitions[placement["use"]]
        if scoped or definition.get("type") == "action":
            items = definition.get("items", [])
            if not isinstance(items, list) or not any(
                isinstance(item, dict) and item.get("id") == port["endpoint"]["item"]
                for item in items
            ):
                raise DefinitionError("Fragment port references an unknown Action item")
    for edge in value["internal_rework"]:
        if edge["from"] not in known or edge["to"] not in known:
            raise DefinitionError("Internal rework must stay inside its fragment")
    for edge in value["external_rework"].values():
        if edge["from"] not in known:
            raise DefinitionError("External rework references an unknown placement")
    for assessor in value["assessors"]:
        if assessor["node"] not in known or any(
            n not in known for n in assessor["covers"]
        ):
            raise DefinitionError("Assessor boundary references an unknown placement")
    if scoped:
        validate_fragment_links(value, by_id)


def validate_fragment_links(value, placements):
    plan_items = {
        port["endpoint"]["item"]
        for port in value["inputs"].values()
        if port["endpoint"]["scope"] == "plan"
    }
    exits = set(value["exits"].values())
    external = {edge["from"] for edge in value["external_rework"].values()}
    declared_rework = {(edge["from"], edge["to"]) for edge in value["internal_rework"]}
    nodes = value["node_definitions"]
    for name, port in {**value["inputs"], **value["outputs"]}.items():
        ref = port["endpoint"]
        if ref["scope"] == "local":
            item = next(
                row
                for row in nodes[placements[ref["node"]]["use"]].get("items", [])
                if row["id"] == ref["item"]
            )
            if item["type"] != port["type"] or (
                name in value["outputs"]
                and port["required"]
                and not item.get("required")
            ):
                raise DefinitionError(f"Fragment port contract differs: {name}")
    for name, row in placements.items():
        for ref in row.get("evidence_from", []):
            if ref["scope"] == "plan" and not set(ref["items"]) <= plan_items:
                raise DefinitionError("Undeclared fragment plan input")
            if ref["scope"] == "local" and ref["node"] not in placements:
                raise DefinitionError("Fragment reads outside its placements")
        if row.get("next") is not None and row["next"] not in placements:
            raise DefinitionError("Fragment Action target is external")
        for route in row.get("routes", {}).values():
            target = route.get("to")
            if route["effect"] == "advance" and target not in placements:
                raise DefinitionError("Fragment advance is external")
            if route["effect"] == "rework" and (
                (name, target) not in declared_rework and name not in external
            ):
                raise DefinitionError("Undeclared fragment rework")
        definition = nodes[row["use"]]
        selected = row.get("evidence_from", [])
        for option in definition.get("options", []):
            for guard in option.get("guards", []):
                ref = guard["evidence"]
                if not any(
                    evidence["scope"] == ref["scope"]
                    and evidence.get("node") == ref.get("node")
                    and evidence.get("required", True)
                    and ref["item"] in evidence.get("items", [])
                    for evidence in selected
                ):
                    raise DefinitionError("Fragment guard lacks declared evidence")
        if row.get("next") is None and not row.get("routes") and name not in exits:
            raise DefinitionError("Fragment has an undeclared exit")


def _validate_pair_binding(value):
    nodes = value["nodes"]

    def node_ref(ref):
        if ref["node"] not in nodes[ref["document"]]:
            raise DefinitionError(f"Unknown scoped placement: {ref}")

    for declaration in value["goal_assessments"] + value["closeout"]:
        node_ref(declaration["node"])
        for ref in declaration.get("requires", []):
            node_ref(ref)
    for obligation in value["obligations"].values():
        node_ref(obligation["decision"])
        if obligation["assessor"] is not None:
            node_ref(obligation["assessor"])
        for endpoint in obligation["producers"] + obligation["evidence"]:
            if endpoint["scope"] == "local":
                node_ref(endpoint)
    for declarations in nodes.values():
        for declaration in declarations.values():
            slots = declaration.get("role_slots", [])
            if len({slot["selector"] for slot in slots}) != len(slots):
                raise DefinitionError("Role slot selectors must be distinct")
            for capability in declaration["capabilities"]:
                for endpoint in capability["fields"].values():
                    if endpoint["scope"] == "local":
                        node_ref(endpoint)


class UniqueNativeLoader(YAML_SAFE_LOADER):
    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        return _unique_pairs(
            (
                self.construct_object(key, deep=deep),
                self.construct_object(value, deep=deep),
            )
            for key, value in node.value
        )


def native_document(data, schema):
    try:
        value = yaml.load(data, Loader=UniqueNativeLoader)
        canonical_json(value)
    except (yaml.YAMLError, ValueError, TypeError, RecursionError) as error:
        raise DefinitionError("Malformed native source") from error
    if not isinstance(value, dict) or value.get("schema") != schema:
        raise DefinitionError(f"Expected native source schema {schema}")
    return value


def member_key(member):
    return member["id"], member["version"], member["digest"]


def pair_key(binding):
    validate_definition(binding)
    if binding["schema"] != BINDING_V3:
        raise DefinitionError("Expected a v3 pair binding")
    return member_key(binding["base"]), member_key(binding["group"])


def operation_contracts(version):
    if version not in {2, 3}:
        raise DefinitionError("Unsupported operation contract generation")
    return json.loads(
        (ASSETS / "adaptive" / f"operation-contracts-v{version}.json").read_text()
    )


def native_key(binding):
    validate_definition(binding)
    if binding["schema"] not in {
        "aquarium.procedure-binding/v1",
        "aquarium.procedure-binding/v2",
    }:
        raise DefinitionError("Only bindings have a native recovery key")
    procedure = binding["procedure"]
    return procedure["id"], procedure["version"], procedure["digest"]


def capability_signatures(version=2):
    if version not in {1, 2, 3}:
        raise DefinitionError(
            "Unsupported capability signature contract", "unsupported-compatibility"
        )
    return json.loads(
        (ASSETS / "adaptive" / f"capability-signatures-v{version}.json").read_text()
    )


def check_capability(
    definition, signature_id, fields=None, *, signatures=None, criterion_capacity=None
):
    """Check necessary native declarations, leaving evidence/graph proof separate.

    Fields maps semantic signature names to native item aliases. Callers may supply
    an explicitly verified signature registry for a newly defined operation.
    A compatible result proves only this declaration slice, never independence,
    suitability, authority, complete native validity or whole-graph compatibility.
    criterion_capacity, when supplied, is a caller-established upper bound from
    this assessment's exact original criterion basis, not a graph label or digest.
    """
    registry = capability_signatures() if signatures is None else signatures
    signature = registry.get(signature_id)
    if signature is None:
        return {
            "status": "not-established",
            "gaps": [f"Unknown signature: {signature_id}"],
        }
    if definition.get("type") != signature["kind"]:
        return {"status": "incompatible", "gaps": ["Native declaration kind differs"]}
    fields = {} if fields is None else fields
    gaps = []
    unknowns = []
    unknown_properties = set()
    if signature["kind"] == "decision":
        options = {option["id"] for option in definition.get("options", [])}
        if (
            not {fields.get(option, option) for option in signature.get("options", [])}
            <= options
        ):
            gaps.append("Missing required approval options")
        if not definition.get("reason", {}).get("required"):
            gaps.append("Approval reason must be required")
    else:
        items = {item["id"]: item for item in definition.get("items", [])}
        aliases = [fields.get(name, name) for name in signature["fields"]]
        if len(set(aliases)) != len(aliases):
            gaps.append("Typed aliases collapse distinct signature fields")
        for name, expected in signature["fields"].items():
            actual = items.get(fields.get(name, name))
            if actual is None:
                gaps.append(f"Missing required field: {name}")
                continue
            if name in signature.get("criterion_counts", []) and "maximum" in actual:
                capacity_proven = (
                    isinstance(criterion_capacity, int)
                    and not isinstance(criterion_capacity, bool)
                    and criterion_capacity >= 0
                )
                maximum = actual["maximum"]
                if not capacity_proven:
                    unknowns.append(
                        f"{name}: bounded count needs exact criterion capacity"
                    )
                    unknown_properties.add("criterion-capacity")
                elif not isinstance(maximum, int) or isinstance(maximum, bool):
                    gaps.append(f"{name}: invalid maximum")
                elif maximum < criterion_capacity:
                    gaps.append(f"{name}: maximum cannot record all mandatory gaps")
            for key, wanted in expected.items():
                observed = actual.get(key)
                if key in {"choices", "accepted_outcomes", "allowed_media_types"}:
                    matches = isinstance(observed, list) and set(wanted) <= set(
                        observed
                    )
                elif actual.get("required") is True and (
                    key == "required_when"
                    or (key == "required" and "required_when" in expected)
                ):
                    matches = True
                elif key == "required_when":
                    wanted = [
                        {
                            **condition,
                            "item": fields.get(condition["item"], condition["item"]),
                        }
                        for condition in wanted
                    ]
                    matches = observed == wanted
                    if not matches and observed:
                        unknowns.append(f"{name}: changed conditional requiredness")
                        unknown_properties.add("conditional-requiredness")
                        continue
                else:
                    matches = observed == wanted
                if not matches:
                    gaps.append(f"{name}: incompatible {key}")
    status = "incompatible" if gaps else "not-established" if unknowns else "compatible"
    return {
        "status": status,
        "gaps": gaps + unknowns,
        "unknown_properties": sorted(unknown_properties),
    }
