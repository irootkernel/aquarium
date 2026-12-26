"""Flatten explicit definition imports; no execution or runtime library imports."""

import copy
import json
import re

import yaml
from adaptive_bundles import BundleError, contained, read_regular, sha256
from adaptive_definitions import (
    ASSETS,
    BASE_V3,
    BINDING_V3,
    FRAGMENT_V3,
    GROUP_V1,
    YAML_SAFE_LOADER,
    canonical_json,
    definition_id,
    native_document,
    operation_contracts,
    parse_definition,
    validate_definition,
    yaml_safe_load,
)

NATIVE_ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


# Podway reads YAML 1.2 scalars. PyYAML's defaults also coerce YAML 1.1
# words, sexagesimal numbers and dates, which can change predicate values.
class _NativeYamlLoader(YAML_SAFE_LOADER):
    pass


_NativeYamlLoader.yaml_implicit_resolvers = {
    key: [
        (tag, pattern)
        for tag, pattern in resolvers
        if tag.rsplit(":", 1)[-1] not in {"bool", "int", "float", "timestamp"}
    ]
    for key, resolvers in YAML_SAFE_LOADER.yaml_implicit_resolvers.items()
}

for _kind, _pattern, _initial in (
    ("bool", r"^(?:true|True|TRUE|false|False|FALSE)$", "tTfF"),
    (
        "int",
        r"^[-+]?(?:0|[1-9][0-9]*|0x[0-9a-fA-F]+|0o[0-7]+|0b[01]+)$",
        "-+0123456789",
    ),
    (
        "float",
        r"^[-+]?(?:(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)[eE][-+]?[0-9]+|[0-9]+\.[0-9]*|\.[0-9]+)$",
        "-+.0123456789",
    ),
):
    _NativeYamlLoader.add_implicit_resolver(
        f"tag:yaml.org,2002:{_kind}", re.compile(_pattern), _initial
    )


def fail(message, code="incompatible"):
    raise BundleError(code, message)


def obj(value, name):
    if not isinstance(value, dict):
        fail(name + " must be an object", "invalid-input")
    return value


def rows(value, name):
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        fail(name + " must be a list of objects", "invalid-input")
    return value


def source_bytes(repository, reference):
    obj(reference, "Composition source reference")
    if "asset" in reference:
        path = contained(ASSETS, reference["asset"])
        raw = read_regular(ASSETS, path)
    else:
        path = contained(repository, reference["path"])
        raw = read_regular(repository, path)
    if sha256(raw) != reference["sha256"]:
        fail("Composition source changed", "source-drift")
    return raw


def endpoint_item(document, endpoint):
    obj(endpoint, "Item endpoint")
    nodes = {node["id"]: node for node in document["graph"]["nodes"]}
    node = nodes.get(endpoint["node"])
    if node is None:
        fail("Evidence endpoint names an unknown placement")
    definition = document["node_definitions"][node["use"]]
    items = {item["id"]: item for item in definition.get("items", [])}
    if endpoint.get("item") not in items:
        fail("Evidence endpoint names an unknown Action item")
    return items[endpoint["item"]]


def merge(target, values, name):
    if target.keys() & values.keys():
        fail("Composition " + name + " identities collide")
    target.update(values)


def scoped(namespace, identifier):
    result = namespace + "-" + identifier
    if len(result) > 64 or NATIVE_ID.fullmatch(result) is None:
        fail("Expanded identity violates the native identifier contract")
    return result


def check_shapes(document, mapping):
    if "manual_rework" in document:
        targets = obj(document["manual_rework"], "Manual rework").get(
            "allowed_targets", []
        )
        if not isinstance(targets, list) or any(
            not isinstance(target, str) for target in targets
        ):
            fail("Manual rework targets must be a list of placements", "invalid-input")
    obj(mapping.get("parameters", {}), "Binding parameters")
    rows(mapping.get("origins", []), "Binding origins")
    for definition in obj(document["node_definitions"], "node_definitions").values():
        obj(definition, "Native definition")
        for item in rows(definition.get("items", []), "Native items"):
            rows(item.get("required_when", []), "Native item conditions")
        for option in rows(definition.get("options", []), "Native options"):
            for guard in rows(option.get("guards", []), "Native guards"):
                obj(guard["evidence"], "Guard evidence")
    for node in rows(obj(document["graph"], "graph")["nodes"], "Placements"):
        rows(node.get("evidence_from", []), "Native evidence selectors")
        for route in obj(node.get("routes", {}), "Native routes").values():
            obj(route, "Native route")
    for node in obj(mapping["nodes"], "Binding nodes").values():
        obj(node, "Binding node")
        for capability in rows(node["capabilities"], "Capabilities"):
            obj(capability["fields"], "Capability aliases")
    for obligation in obj(mapping.get("obligations", {}), "Obligations").values():
        obj(obligation, "Obligation")
        rows(obligation["producers"], "Obligation producers")
        rows(obligation["evidence"], "Obligation evidence")
    rows(mapping.get("goal_assessments", []), "Goal boundaries")
    rows(mapping.get("closeout", []), "Closeout boundaries")


def graph_document(source):
    try:
        document = yaml.load(source, Loader=_NativeYamlLoader)
        canonical_json(document)
    except (yaml.YAMLError, TypeError, ValueError, RecursionError) as error:
        raise BundleError(
            "native-invalid", "Cannot project the native source as JSON data"
        ) from error
    return obj(document, "Native Procedure")


def project_graph(document, binding):
    """Join a verified native source and its declarations without assessing it."""
    graph = obj(document["graph"], "Native graph")
    definitions = obj(document["node_definitions"], "Native node definitions")
    ordered = rows(graph["nodes"], "Native placements")
    placements = {node["id"]: node for node in ordered}
    entry = graph["entry"]
    if len(placements) != len(ordered) or entry not in placements:
        fail("Native placement identities or entry are unresolved")
    items = {
        name: {
            item["id"]: item
            for item in rows(definition.get("items", []), "Native items")
        }
        for name, definition in definitions.items()
    }
    projected, edges = [], []
    for node in ordered:
        identifier, definition_id = node["id"], node["use"]
        if definition_id not in definitions:
            fail("Placement names an unresolved native definition")
        definition = definitions[definition_id]
        for item in items[definition_id].values():
            for condition in rows(
                item.get("required_when", []), "Native item conditions"
            ):
                if condition.get("item") not in items[definition_id]:
                    fail("Item condition names an unresolved local item")
        selectors = []
        for selector in rows(
            node.get("evidence_from", []), "Native evidence selectors"
        ):
            producer = placements.get(selector["node"])
            if producer is None or producer["use"] not in items:
                fail("Evidence selector names an unresolved placement")
            declared = items[producer["use"]]
            selected = selector.get("items", list(declared))
            if not isinstance(selected, list) or any(
                name not in declared for name in selected
            ):
                fail("Evidence selector names an unresolved item")
            selectors.append(
                {
                    **selector,
                    "required": selector.get("required", True),
                    "selected_items": selected,
                }
            )
        routes = obj(node.get("routes", {}), "Native routes")
        options = {
            option["id"]: option
            for option in rows(definition.get("options", []), "Native options")
        }
        if routes.keys() != options.keys():
            fail("Decision routes and native options do not match")
        for option, route in routes.items():
            guards = rows(options[option].get("guards", []), "Native guards")
            for guard in guards:
                endpoint = guard.get("evidence")
                if endpoint is not None:
                    producer = placements.get(endpoint["node"])
                    if producer is None or endpoint["item"] not in items.get(
                        producer["use"], {}
                    ):
                        fail("Option guard names unresolved evidence")
            edges.append(
                {
                    "from": identifier,
                    **route,
                    "option_id": option,
                    "guards": guards,
                }
            )
        if "next" in node:
            edges.append({"from": identifier, "to": node["next"], "effect": "advance"})
        projected.append(
            {
                **node,
                "definition": definition,
                "evidence": selectors,
                "binding": binding["nodes"].get(identifier),
            }
        )
    if any(edge["to"] not in placements for edge in edges):
        fail("Native route names an unresolved placement")
    manual = document.get("manual_rework", {})
    if any(target not in placements for target in manual.get("allowed_targets", [])):
        fail("Manual rework names an unresolved placement")
    return {
        "entry": entry,
        "placements": projected,
        "edges": edges,
        "manual_rework": manual,
        "goal_tracking": document.get("goal_tracking"),
        "goal_assessments": binding.get("goal_assessments", []),
        "closeout": binding.get("closeout", []),
        "family": binding["family"],
        "entrypoints": binding["entrypoints"],
    }


def expand(document, mapping, namespace, fields):
    """Rewrite only grammar-owned references, never narrative/operation identities."""
    check_shapes(document, mapping)
    document, mapping = copy.deepcopy(document), copy.deepcopy(mapping)
    original_definitions = copy.deepcopy(document["node_definitions"])
    definitions = obj(document["node_definitions"], "node_definitions")
    placements = rows(obj(document["graph"], "graph")["nodes"], "graph.nodes")
    node_ids = {node["id"]: scoped(namespace, node["id"]) for node in placements}
    definition_ids = {key: scoped(namespace, key) for key in definitions}
    aliases, definition_aliases = {}, {}
    for node in placements:
        renamed = obj(fields.get(node["id"], {}), "Item aliases")
        items = definitions[node["use"]].get("items", [])
        known = {item["id"] for item in items}
        if renamed.keys() - known:
            fail("Alias names an unknown item")
        if any(
            not isinstance(v, str) or NATIVE_ID.fullmatch(v) is None or len(v) > 64
            for v in renamed.values()
        ):
            fail("Item alias violates the native identifier contract")
        all_names = [renamed.get(item["id"], item["id"]) for item in items]
        if len(set(all_names)) != len(all_names):
            fail("Item aliases collapse distinct fields")
        if (
            node["use"] in definition_aliases
            and definition_aliases[node["use"]] != renamed
        ):
            fail("Shared definition has conflicting placement aliases")
        definition_aliases[node["use"]] = renamed
        aliases[node["id"]] = renamed
    if fields.keys() - node_ids.keys():
        fail("Alias names an unknown placement")

    def ep(value):
        old = value["node"]
        if old not in node_ids:
            fail("Imported evidence reference escapes its closed subgraph")
        if "item" in value:
            value["item"] = aliases[old].get(value["item"], value["item"])
        value["node"] = node_ids[old]

    for key, definition in definitions.items():
        renamed = definition_aliases.get(key, {})
        for item in definition.get("items", []):
            item["id"] = renamed.get(item["id"], item["id"])
            for condition in item.get("required_when", []):
                condition["item"] = renamed.get(condition["item"], condition["item"])
        for option in definition.get("options", []):
            for guard in option.get("guards", []):
                ep(guard["evidence"])
    for node in placements:
        old = node["id"]
        node["id"], node["use"] = node_ids[old], definition_ids[node["use"]]
        if "next" in node:
            if node["next"] not in node_ids:
                fail("Imported advance reference escapes its closed subgraph")
            node["next"] = node_ids[node["next"]]
        for route in node.get("routes", {}).values():
            if route["to"] in node_ids:
                route["to"] = node_ids[route["to"]]
            elif route["effect"] != "rework":
                fail("Imported advance route escapes its closed subgraph")
        for evidence in node.get("evidence_from", []):
            old_source = evidence["node"]
            if "items" in evidence:
                evidence["items"] = [
                    aliases.get(old_source, {}).get(item, item)
                    for item in evidence["items"]
                ]
            ep(evidence)
    materialized = {}
    references = json.loads(
        (ASSETS / "adaptive/operation-contracts-v2.json").read_text()
    )
    explicit_contracts = mapping.get("semantic_contracts", {})
    if any(
        key in references and references[key] != value
        for key, value in explicit_contracts.items()
    ):
        fail("An established operation contract cannot be overwritten")
    references.update(explicit_contracts)
    for key, original in original_definitions.items():
        identity = sha256(canonical_json(original))
        contract = references.get(identity)
        if contract is None:
            continue
        contract = copy.deepcopy(contract)
        renamed = definition_aliases.get(key, {})
        prior = contract.get("derivation")
        if prior:
            derivation = copy.deepcopy(prior)
            derivation["nodes"] = {
                old: node_ids.get(current, current)
                for old, current in prior["nodes"].items()
            }
            derivation["fields"] = {
                old: {
                    field: aliases.get(prior["nodes"].get(old, old), {}).get(
                        current, current
                    )
                    for field, current in values.items()
                }
                for old, values in prior["fields"].items()
            }
            derivation["local_fields"] = {
                old: renamed.get(current, current)
                for old, current in prior["local_fields"].items()
            }
        else:
            references_used = {
                guard["evidence"]["node"]
                for option in original.get("options", [])
                for guard in option.get("guards", [])
            }
            derivation = {
                "definition": copy.deepcopy(original),
                "nodes": {node: node_ids[node] for node in references_used},
                "fields": {node: aliases[node] for node in references_used},
                "local_fields": {
                    item["id"]: renamed.get(item["id"], item["id"])
                    for item in original.get("items", [])
                },
            }
        if identity != sha256(canonical_json(definitions[key])):
            contract["derivation"] = derivation
        for field in ("relay_outputs", "delivery_items"):
            if field in contract:
                contract[field] = [renamed.get(item, item) for item in contract[field]]
        for field in ("discriminators", "output_scopes"):
            if field not in contract:
                continue
            contract[field] = {
                renamed.get(item, item): value
                for item, value in contract[field].items()
            }
        expanded_identity = sha256(canonical_json(definitions[key]))
        if identity != expanded_identity or identity in explicit_contracts:
            materialized[expanded_identity] = contract
    if materialized:
        mapping["semantic_contracts"] = materialized
    document["node_definitions"] = {
        definition_ids[key]: value for key, value in definitions.items()
    }
    document["graph"]["entry"] = node_ids[document["graph"]["entry"]]
    if "manual_rework" in document:
        document["manual_rework"]["allowed_targets"] = [
            node_ids[node] for node in document["manual_rework"]["allowed_targets"]
        ]
    mapped = {}
    for key, value in obj(mapping["nodes"], "mapping.nodes").items():
        if key not in node_ids:
            fail("Imported binding names an unknown placement")
        for capability in value["capabilities"]:
            original = capability["fields"]
            capability["fields"] = {
                name: aliases[key].get(item, item) for name, item in original.items()
            }
            # A missing logical alias means the original item name, including
            # for explicitly defined operations whose signature is not bundled.
            for item, renamed in aliases[key].items():
                if item not in original:
                    capability["fields"][item] = renamed
        mapped[node_ids[key]] = value
    if set(mapping["nodes"]) != set(node_ids):
        fail("Imported binding does not map every placement")
    mapping["nodes"] = mapped
    obligations = {}
    for key, obligation in mapping.get("obligations", {}).items():
        for endpoint in obligation["producers"] + obligation["evidence"]:
            ep(endpoint)
        for field in ("assessor", "decision"):
            if obligation[field] is not None:
                obligation[field] = node_ids[obligation[field]]
        obligations[namespace + "-" + key] = obligation
    mapping["obligations"] = obligations
    for value in mapping.get("goal_assessments", []) + mapping.get("closeout", []):
        value["node"] = node_ids[value["node"]]
        if "requires" in value:
            value["requires"] = [node_ids[node] for node in value["requires"]]
    mapping["parameters"] = {
        namespace + "-" + key: value
        for key, value in mapping.get("parameters", {}).items()
    }
    return document, mapping, node_ids, aliases


def check_graph(document):
    """Check resolved references and evidence dominance independently of control wiring."""
    definitions = document["node_definitions"]
    nodes = {node["id"]: node for node in document["graph"]["nodes"]}
    if len(nodes) != len(document["graph"]["nodes"]):
        fail("Placement identities collide")
    entry = document["graph"]["entry"]
    if entry not in nodes:
        fail("Composed entry is unresolved")
    predecessors = {key: set() for key in nodes}
    forward = {key: set() for key in nodes}
    for node in nodes.values():
        if node["use"] not in definitions:
            fail("Composed definition reference is unresolved")
        routes = list(node.get("routes", {}).values())
        if "next" in node:
            routes.append({"to": node["next"], "effect": "advance"})
        for route in routes:
            if route["to"] not in nodes:
                fail("Composed control/rework target is unresolved")
            if route["effect"] == "advance":
                forward[node["id"]].add(route["to"])
                predecessors[route["to"]].add(node["id"])
    visited = {entry}
    postorder = []
    stack = [(entry, iter(forward[entry]))]
    while stack:
        current, children = stack[-1]
        for nxt in children:
            if nxt not in visited:
                visited.add(nxt)
                stack.append((nxt, iter(forward[nxt])))
                break
        else:
            postorder.append(current)
            stack.pop()
    if visited != nodes.keys():
        fail("Composed graph contains unreachable placements")
    rpo = list(reversed(postorder))
    rpo_index = {node: idx for idx, node in enumerate(rpo)}
    idom = {entry: entry}

    def intersect(left, right):
        while left != right:
            while rpo_index[left] > rpo_index[right]:
                left = idom[left]
            while rpo_index[right] > rpo_index[left]:
                right = idom[right]
        return left

    changed = True
    while changed:
        changed = False
        for node in rpo[1:]:
            processed = [parent for parent in predecessors[node] if parent in idom]
            new_idom = processed[0]
            for parent in processed[1:]:
                new_idom = intersect(new_idom, parent)
            if idom.get(node) != new_idom:
                idom[node] = new_idom
                changed = True

    dom_children = {node: [] for node in nodes}
    for node, parent in idom.items():
        if node != entry:
            dom_children[parent].append(node)
    tin = {}
    tout = {}
    timer = 0
    dom_stack = [(entry, True)]
    while dom_stack:
        current, entering = dom_stack.pop()
        if entering:
            tin[current] = timer
            timer += 1
            dom_stack.append((current, False))
            for child in dom_children[current]:
                dom_stack.append((child, True))
        else:
            tout[current] = timer - 1
    for node in nodes.values():
        selected = node.get("evidence_from", [])
        for evidence in selected:
            producer = evidence["node"]
            if producer not in nodes:
                fail("Dangling evidence producer")
            source = definitions[nodes[producer]["use"]]
            items = {item["id"] for item in source.get("items", [])}
            if set(evidence.get("items", [])) - items:
                fail("Evidence selector names an unknown item")
            if evidence.get("required", True) and (
                not (tin[producer] <= tin[node["id"]] <= tout[producer])
                or producer == node["id"]
                or "skip" in nodes[producer]
            ):
                fail("Required evidence is not available on every consumer path")
        definition = definitions[node["use"]]
        for option in definition.get("options", []):
            for guard in option.get("guards", []):
                endpoint = guard["evidence"]
                endpoint_item(document, endpoint)
                if not any(
                    evidence["node"] == endpoint["node"]
                    and evidence.get("required", True)
                    and endpoint["item"] in evidence.get("items", [])
                    for evidence in selected
                ):
                    fail("Guard evidence is not required and explicitly selected")
    for target in document.get("manual_rework", {}).get("allowed_targets", []):
        if target not in nodes:
            fail("Manual rework target is unresolved")


def assignable(producer, consumer):
    """Prove supported native value bounds; unresolved constraints stay explicit."""
    if producer["type"] != consumer["type"]:
        fail("Evidence item types differ")
    ignored = {"id", "prompt", "help", "required", "required_when"}
    handled = {"type"} | ignored
    for lower, upper in [
        ("minimum", "maximum"),
        ("min_length", "max_length"),
        ("min_items", "max_items"),
        ("min_item_length", "max_item_length"),
        ("min_total_length", "max_total_length"),
    ]:
        handled.update({lower, upper})
        for key, lower_bound in [(lower, True), (upper, False)]:
            if key not in consumer:
                continue
            if key not in producer:
                fail(
                    "Producer bounds do not establish input compatibility",
                    "not-established",
                )
            if (
                (producer[key] < consumer[key])
                if lower_bound
                else (producer[key] > consumer[key])
            ):
                fail("Producer bounds exceed the input contract")
    for key in ["choices", "accepted_outcomes", "allowed_media_types"]:
        handled.add(key)
        if key in consumer:
            if key not in producer:
                fail(
                    "Producer values do not establish input compatibility",
                    "not-established",
                )
            if not set(producer[key]) <= set(consumer[key]):
                fail("Producer values exceed the input contract")
    for key in ["operation_id", "operation_digest"]:
        handled.add(key)
        if producer.get(key) != consumer.get(key):
            fail("Evidence semantic operation identities differ")
    for key in (producer.keys() | consumer.keys()) - handled:
        if producer.get(key) != consumer.get(key):
            fail(
                "Additional item constraints need an explicit compatibility proof",
                "not-established",
            )


def parameter_values(declarations, values):
    obj(values, "Parameter values")
    if values.keys() - declarations.keys():
        fail("Undeclared parameter value")
    for key, declaration in declarations.items():
        if key not in values:
            if declaration["required"]:
                fail("Required composition parameter is unresolved", "not-established")
            continue
        value, kind = values[key], declaration["type"]
        valid = {
            "text": isinstance(value, str),
            "choice": isinstance(value, str),
            "integer": isinstance(value, int) and not isinstance(value, bool),
            "boolean": isinstance(value, bool),
            "artifact": isinstance(value, dict),
            "list": isinstance(value, list),
            "check_result": isinstance(value, dict),
        }[kind]
        if not valid:
            fail("Composition parameter type differs")


def _compose(repository, draft):
    """Return frozen source/mapping; origins remain provenance after preparation."""
    from adaptive_preparation import document

    specification = obj(draft.get("composition"), "composition")
    obj(specification.get("public_targets", {}), "Root public targets")
    result, mapping = copy.deepcopy(draft["document"]), copy.deepcopy(draft["mapping"])
    obj(result, "Composition root document")
    obj(mapping, "Composition root mapping")
    check_shapes(result, mapping)
    root_manual = set(result.get("manual_rework", {}).get("allowed_targets", []))
    root_definitions = set(result["node_definitions"])
    root_nodes = {node["id"] for node in result["graph"]["nodes"]}
    root_obligations = set(mapping["obligations"])
    parts, origins, bases, identities = {}, [], [], {}
    imported = rows(specification["components"], "composition.components")
    for component in imported:
        obj(component.get("public_targets", {}), "Component public targets")
        name = component["namespace"]
        if (
            not isinstance(name, str)
            or NATIVE_ID.fullmatch(name) is None
            or name == "root"
            or name in parts
        ):
            fail("Composition namespace is invalid or ambiguous")
        reference = component["source"]
        raw = source_bytes(repository, reference)
        if component["kind"] == "fragment":
            fragment = parse_definition(raw)
            if fragment["schema"] != "aquarium.procedure-fragment/v2":
                fail("Fragment import has the wrong definition kind")
            native = {
                "node_definitions": fragment["node_definitions"],
                "graph": {"entry": fragment["entry"], "nodes": fragment["placements"]},
            }
            bound = copy.deepcopy(obj(component["mapping"], "fragment mapping"))
            bound["parameters"] = copy.deepcopy(fragment["parameters"])
            check_shapes(native, bound)
            for assessor in fragment["assessors"]:
                if bound["nodes"][assessor["node"]]["role"] != "evaluator":
                    fail("Fragment assessor boundary does not map to an Evaluator")
                node = next(
                    node
                    for node in fragment["placements"]
                    if node["id"] == assessor["node"]
                )
                selected = {row["node"] for row in node.get("evidence_from", [])}
                if not set(assessor["covers"]) <= selected:
                    fail("Fragment assessor lacks declared original evidence")
            if bound.get("goal_assessments") or bound.get("closeout"):
                fail("Ordinary fragment mapping cannot claim session-level control")
            obj(bound["nodes"], "Fragment mapping nodes")
            for node in bound["nodes"].values():
                obj(node, "Fragment mapping node")
            if set(fragment["effects"]) - set().union(
                *(set(node["effects"]) for node in bound["nodes"].values())
            ):
                fail("Fragment effects are missing from its binding")
            parameter_values(fragment["parameters"], component.get("parameters", {}))
            identity = (fragment["id"], fragment["version"], sha256(raw))
            exits = fragment["exits"]
        elif component["kind"] == "whole":
            # document() preserves native YAML errors and approved source-byte checks.
            if "asset" in reference:
                try:
                    native = yaml_safe_load(raw)
                except (yaml.YAMLError, ValueError, RecursionError) as error:
                    raise BundleError(
                        "native-invalid", "Whole composition source is malformed"
                    ) from error
                obj(native, "Whole native document")
            else:
                _, native = document(repository, reference)
            bound = parse_definition(source_bytes(repository, component["binding"]))
            if (
                bound["schema"] != "aquarium.procedure-binding/v2"
                or bound["procedure"]["source_sha256"] != sha256(raw)
                or (native["id"], native["version"])
                != (bound["procedure"]["id"], bound["procedure"]["version"])
            ):
                fail("Whole source/binding identities differ")
            if bound["family"] != mapping["family"]:
                fail("Whole control family differs")
            fragment = None
            identity = (native["id"], native["version"], sha256(raw))
            parameter_values(bound["parameters"], component.get("parameters", {}))
            exits = obj(component.get("exits", {}), "Whole control exits")
        else:
            fail("Unknown composition input kind")
        semantic_identity = (
            bound["procedure"]["digest"]
            if fragment is None
            else definition_id(fragment)
        )
        if identities.get(identity[:2], semantic_identity) != semantic_identity:
            fail("Imported definition identity has conflicting source bytes")
        identities[identity[:2]] = semantic_identity
        if fragment is None and native.get("goal_tracking"):
            result["goal_tracking"] = True
        expanded, binding, identifiers, aliases = expand(
            native, bound, name, obj(component.get("fields", {}), "fields")
        )
        merge(result["node_definitions"], expanded["node_definitions"], "definition")
        result["graph"]["nodes"].extend(expanded["graph"]["nodes"])
        merge(mapping["nodes"], binding["nodes"], "binding placement")
        for retained in ("semantic_contracts", "capability_definitions"):
            if binding.get(retained):
                destination = mapping.setdefault(retained, {})
                for key, value in binding[retained].items():
                    if key in destination and destination[key] != value:
                        fail("Conflicting self-contained semantic definition")
                    destination[key] = copy.deepcopy(value)
        merge(mapping["obligations"], binding.get("obligations", {}), "obligation")
        merge(mapping["parameters"], binding.get("parameters", {}), "parameter")
        mapping["goal_assessments"].extend(binding.get("goal_assessments", []))
        mapping["closeout"].extend(binding.get("closeout", []))
        if "manual_rework" in expanded:
            targets = result.setdefault("manual_rework", {"allowed_targets": []})[
                "allowed_targets"
            ]
            targets.extend(
                target
                for target in expanded["manual_rework"]["allowed_targets"]
                if target not in targets
            )
        ports = {"inputs": {}, "outputs": {}}
        for kind, declared_ports in ports.items():
            for port, declaration in (
                fragment[kind]
                if fragment
                else obj(component.get(kind, {}), "Whole evidence ports")
            ).items():
                declaration = copy.deepcopy(obj(declaration, "Evidence port"))
                endpoint = obj(declaration["endpoint"], "Evidence port endpoint")
                old = endpoint["node"]
                endpoint["node"] = identifiers[old]
                endpoint["item"] = aliases[old].get(endpoint["item"], endpoint["item"])
                actual = endpoint_item(result, endpoint)
                if declaration["type"] != actual["type"]:
                    fail("Port declaration differs from its native item type")
                if (
                    kind == "outputs"
                    and declaration["required"]
                    and (not actual.get("required") or actual.get("required_when"))
                ):
                    fail(
                        "Required output port presence is not established: "
                        + name
                        + ".outputs."
                        + port,
                        "not-established",
                    )
                declared_ports[port] = declaration
        parts[name] = {
            "component": component,
            "fragment": fragment,
            "ids": identifiers,
            "ports": ports,
            "entry": expanded["graph"]["entry"],
            "exits": {key: identifiers[node] for key, node in exits.items()},
            "identity": identity,
            "aliases": aliases,
        }
        origin = {
            "id": identity[0],
            "version": identity[1],
            "sha256": identity[2],
            "source": reference.get("path", "asset:" + reference.get("asset", "")),
        }
        origins.append(origin)
        bases.append(
            {
                "reference": copy.deepcopy(reference),
                "sha256": sha256(raw),
                "binding": copy.deepcopy(component.get("binding")),
                "native_key": [
                    bound["procedure"][key] for key in ("id", "version", "digest")
                ]
                if fragment is None
                else None,
            }
        )
    qualified_aliases = {
        part["ids"][old]: aliases
        for part in parts.values()
        for old, aliases in part["aliases"].items()
    }

    def root_endpoint(endpoint):
        aliases = qualified_aliases.get(endpoint["node"], {})
        if "item" in endpoint:
            endpoint["item"] = aliases.get(endpoint["item"], endpoint["item"])

    for key in root_definitions:
        for option in result["node_definitions"][key].get("options", []):
            for guard in option.get("guards", []):
                root_endpoint(guard["evidence"])
    for node in result["graph"]["nodes"]:
        if node["id"] in root_nodes:
            for evidence in node.get("evidence_from", []):
                if "items" in evidence:
                    aliases = qualified_aliases.get(evidence["node"], {})
                    evidence["items"] = [
                        aliases.get(item, item) for item in evidence["items"]
                    ]
    for key in root_obligations:
        obligation = mapping["obligations"][key]
        for endpoint in obligation["producers"] + obligation["evidence"]:
            root_endpoint(endpoint)
    by_id = {node["id"]: node for node in result["graph"]["nodes"]}
    if len(by_id) != len(result["graph"]["nodes"]):
        fail("Expanded placement identities collide")

    def target(endpoint, *, public=False, source=False):
        obj(endpoint, "Control endpoint")
        if not isinstance(endpoint["component"], str):
            fail("Control component must be a string", "invalid-input")
        if public and any(key in endpoint for key in ("node", "exit", "option")):
            fail("Public rework endpoints require a declared target")
        if (
            not public
            and not source
            and any(key in endpoint for key in ("exit", "option", "target"))
        ):
            fail("Control destinations cannot select a source exit or option")
        if endpoint["component"] == "root":
            if public:
                node = specification.get("public_targets", {})[endpoint["target"]]
            else:
                if "exit" in endpoint or "target" in endpoint:
                    fail("Root control endpoints require a root placement")
                node = endpoint["node"]
            if not isinstance(node, str):
                fail("Root control placement must be a string", "invalid-input")
            if node not in root_nodes:
                fail("Root control endpoint does not belong to the root")
            return node
        part = parts[endpoint["component"]]
        if "node" in endpoint or (not public and "target" in endpoint):
            fail("Component control endpoints cannot select private placements")
        if public:
            declared = part["component"].get("public_targets", {})
            node = (
                part["ids"][declared[endpoint["target"]]]
                if endpoint["target"] != "entry"
                else part["entry"]
            )
        elif source:
            if "exit" not in endpoint:
                fail("Component control sources require a declared exit")
            if not isinstance(endpoint["exit"], str):
                fail("Control exit must be a string", "invalid-input")
            node = part["exits"][endpoint["exit"]]
        else:
            node = part["entry"]
        if node not in by_id:
            fail("Control port is dangling")
        return node

    wired_control = set()
    for edge in rows(specification.get("control", []), "control"):
        source, destination = target(edge["from"], source=True), target(edge["to"])
        node = by_id[source]
        kind = result["node_definitions"][node["use"]]["type"]
        if kind == "action":
            if "option" in edge["from"]:
                fail("Action control exits cannot select a Decision option")
            option = None
        elif kind == "decision":
            option = edge["from"]["option"]
            if not isinstance(option, str):
                fail("Decision control option must be a string", "invalid-input")
            options = {
                value["id"]
                for value in result["node_definitions"][node["use"]]["options"]
            }
            if option not in options or option not in node["routes"]:
                fail("Control port names an unknown Decision option")
        else:
            fail("Control source is not a native Action or Decision")
        control_key = (source, option)
        if control_key in wired_control:
            fail("Control port has ambiguous destinations")
        wired_control.add(control_key)
        if kind == "decision":
            node["routes"][option] = {"to": destination, "effect": "advance"}
        else:
            node.pop("terminal", None)
            node["next"] = destination
    if "entry" in specification:
        result["graph"]["entry"] = target(specification["entry"])
    used_inputs = set()
    for edge in rows(specification.get("evidence", []), "evidence"):
        producer, consumer = edge["from"], edge["to"]
        output = parts[producer["component"]]["ports"]["outputs"][producer["port"]]
        input_port = parts[consumer["component"]]["ports"]["inputs"][consumer["port"]]
        key = (consumer["component"], consumer["port"])
        if key in used_inputs:
            fail("Evidence input has ambiguous producers")
        used_inputs.add(key)
        actual = endpoint_item(result, output["endpoint"])
        expected = endpoint_item(result, input_port["endpoint"])
        if output["type"] != input_port["type"]:
            fail("Evidence port item types differ")
        assignable(actual, expected)
        if input_port["required"] and (
            not output["required"]
            or not actual.get("required")
            or actual.get("required_when")
        ):
            fail(
                "Required evidence input presence is not established: "
                + consumer["component"]
                + ".inputs."
                + consumer["port"],
                "not-established",
            )
        node = by_id[input_port["endpoint"]["node"]]
        evidence = node.setdefault("evidence_from", [])
        source = output["endpoint"]
        matching = [
            row
            for row in evidence
            if row["node"] == source["node"]
            and row.get("required", True) == input_port["required"]
        ]
        if any(
            "items" not in row or source["item"] in row["items"] for row in matching
        ):
            continue
        row = next((row for row in matching if len(row["items"]) < 16), None)
        if row is not None:
            row["items"].append(source["item"])
        elif len(evidence) < 8:
            evidence.append(
                {
                    "node": source["node"],
                    "required": input_port["required"],
                    "items": [source["item"]],
                }
            )
        else:
            fail("Evidence wiring exceeds the released native selector bounds")
    for name, part in parts.items():
        for key, port in part["ports"]["inputs"].items():
            if port["required"] and (name, key) not in used_inputs:
                fail("Required evidence port is unresolved", "not-established")
        fragment = part["fragment"]
        if fragment is None:
            continue
        declarations = fragment["external_rework"]
        supplied = obj(part["component"].get("rework", {}), "External rework bindings")
        if set(supplied) != {edge["port"] for edge in declarations.values()}:
            fail("External rework port is unresolved or undeclared")
        internal = {
            (part["ids"][edge["from"]], part["ids"][edge["to"]])
            for edge in fragment["internal_rework"]
        }
        actual_internal, actual_external = set(), set()
        for old, expanded_id in part["ids"].items():
            for route in by_id[expanded_id].get("routes", {}).values():
                if route["effect"] != "rework":
                    continue
                if route["to"] in part["ids"].values():
                    actual_internal.add((expanded_id, route["to"]))
                else:
                    port = route["to"]
                    if not any(
                        edge["from"] == old and edge["port"] == port
                        for edge in declarations.values()
                    ):
                        fail("Rework escapes a fragment's declared public contract")
                    route["to"] = target(supplied[port], public=True)
                    actual_external.add((old, port))
        if actual_internal != internal or actual_external != {
            (edge["from"], edge["port"]) for edge in declarations.values()
        }:
            fail("Fragment rework declarations differ from actual native routes")
        for dependency in fragment["dependencies"]:
            if not any(
                tuple(dependency[key] for key in ("id", "version", "sha256"))
                == value["identity"]
                for value in parts.values()
            ):
                fail("Exact fragment dependency is unresolved", "not-established")
    owners = {
        identifier: name
        for name, part in parts.items()
        for identifier in part["ids"].values()
    }
    for node in by_id.values():
        for route in node.get("routes", {}).values():
            destination = owners.get(route["to"])
            if (
                route["effect"] == "rework"
                and destination is not None
                and owners.get(node["id"]) != destination
            ):
                part = parts[destination]
                public = {part["entry"]} | {
                    part["ids"][value]
                    for value in part["component"].get("public_targets", {}).values()
                }
                if route["to"] not in public:
                    fail("Rework targets a private imported placement")
    for target_node in root_manual:
        owner = owners.get(target_node)
        if owner is not None:
            part = parts[owner]
            public = {part["entry"]} | {
                part["ids"][value]
                for value in part["component"].get("public_targets", {}).values()
            }
            if target_node not in public:
                fail("Manual rework targets a private imported placement")
    mapping["origins"].extend(origins)
    check_graph(result)
    return {
        "document": result,
        "mapping": mapping,
        "bases": bases,
        "origins": origins,
        "parameters": {
            part["component"]["namespace"]: copy.deepcopy(
                part["component"].get("parameters", {})
            )
            for part in parts.values()
        },
        "qualification": "TASK-141-exact-target-suitability-required",
    }


def rewrite_pair_definition(definition, derivation):
    definition = copy.deepcopy(definition)
    local = derivation["local_fields"]
    for item in definition.get("items", []):
        item["id"] = local.get(item["id"], item["id"])
        for condition in item.get("required_when", []):
            condition["item"] = local.get(condition["item"], condition["item"])
    for option in definition.get("options", []):
        for guard in option.get("guards", []):
            ref = guard["evidence"]
            old = ref["node"] if ref["scope"] == "local" else "@plan"
            ref["item"] = (
                derivation["fields"].get(old, {}).get(ref["item"], ref["item"])
            )
            if ref["scope"] == "local":
                ref["node"] = derivation["nodes"][old]["node"]
    return definition


def derived_pair_contract(definition, contract, registry):
    """Read a transformed operation only through a reproducible authorized projection."""
    derivation = contract.get("derivation")
    if not derivation:
        return False
    original = derivation["definition"]
    original_contract = registry.get(sha256(canonical_json(original)))
    if original_contract is None or "derivation" in original_contract:
        return False
    if rewrite_pair_definition(original, derivation) != definition:
        return False
    return project_pair_contract(original_contract, derivation) == contract


def project_pair_contract(contract, derivation):
    value = copy.deepcopy(contract)
    aliases = derivation["local_fields"]
    for field in ("relay_outputs", "delivery_items"):
        if field in value:
            value[field] = [aliases.get(item, item) for item in value[field]]
    for field in ("discriminators", "output_scopes", "user_directions"):
        if field in value:
            value[field] = {
                aliases.get(item, item): meaning
                for item, meaning in value[field].items()
            }
    value["derivation"] = copy.deepcopy(derivation)
    return value


def load_pair_sources(repository, entry):
    """Load the exact two native members and their declared mapping."""
    if "installed" in entry:
        if {"base", "group", "binding", "mapping"} & entry.keys():
            fail("Installed pair cannot mix explicit sources or binding")
        from adaptive_admission import read_pair_package, source_records

        matches = [
            row
            for _, row in source_records(generation=3)
            if row["package"]["base"] == entry["installed"]
        ]
        if len(matches) != 1:
            fail("Select one installed v3 pair")
        source, group_source, binding = read_pair_package(matches[0])
        return source, group_source, copy.deepcopy(binding)
    source = source_bytes(repository, entry["base"])
    group_source = source_bytes(repository, entry["group"])
    binding = (
        parse_definition(source_bytes(repository, entry["binding"]))
        if "binding" in entry
        else copy.deepcopy(entry["mapping"])
    )
    validate_definition(binding)
    if binding["schema"] != BINDING_V3:
        fail("Pair selection requires a v3 binding")
    for case, raw, schema in (
        ("base", source, BASE_V3),
        ("group", group_source, GROUP_V1),
    ):
        native = native_document(raw, schema)
        if sha256(raw) != binding[case]["source_sha256"] or (
            native["id"],
            native["version"],
        ) != (binding[case]["id"], binding[case]["version"]):
            fail("Pair source identity differs from binding", "source-drift")
    return source, group_source, binding


def expand_group_fragment(fragment, component, group, registry):
    """Expand a closed fragment with explicit Group Plan ports and scoped aliases."""
    namespace = component["namespace"]
    if namespace == "root":
        fail("Fragment namespace is reserved")
    placements = {row["id"]: copy.deepcopy(row) for row in fragment["placements"]}
    labels = {name: scoped(namespace, name) for name in placements}
    mapping = copy.deepcopy(component["mapping"])
    if set(mapping) - {"nodes", "obligations", "parameters", "semantic_contracts"}:
        fail("Fragment mapping claims non-Group authority")
    if placements.keys() != mapping["nodes"].keys():
        fail("Fragment placement coverage differs")
    parameter_values(fragment["parameters"], component.get("parameters", {}))
    aliases = component.get("fields", {})
    if aliases.keys() - placements.keys():
        fail("Fragment aliases name unknown placements")
    plan_ports = {
        name: port
        for name, port in fragment["inputs"].items()
        if port["endpoint"]["scope"] == "plan"
    }
    plan_mapping = component.get("plan", {})
    if plan_mapping.keys() - plan_ports.keys():
        fail("Unknown Plan port binding")
    target_plan = {item["id"]: item for item in group["plan_inputs"]}
    plan_fields = {}
    for name, port in plan_ports.items():
        item = target_plan[plan_mapping.get(name, port["endpoint"]["item"])]
        if item["type"] != port["type"] or (
            port["required"] and not item.get("required")
        ):
            fail("Fragment Plan port type or requiredness differs")
        original_item = port["endpoint"]["item"]
        if original_item in plan_fields and plan_fields[original_item] != item["id"]:
            fail("Fragment Plan bindings are ambiguous")
        plan_fields[original_item] = item["id"]

    def rewrite_endpoint(endpoint):
        if endpoint["scope"] == "plan":
            endpoint["item"] = plan_fields[endpoint["item"]]
        elif (
            endpoint["scope"] == "local"
            and endpoint.get("document", "group") == "group"
        ):
            old = endpoint["node"]
            if "item" in endpoint:
                endpoint["item"] = aliases.get(old, {}).get(
                    endpoint["item"], endpoint["item"]
                )
            endpoint["node"] = labels[old]
        else:
            fail("Fragment endpoint leaves the Group")

    definitions, expanded, declarations, contracts = {}, {}, {}, {}
    external = fragment["external_rework"]
    targets = component.get("rework", {})
    if set(targets) != {edge["port"] for edge in external.values()}:
        fail("Fragment external rework ports differ")
    for name, row in placements.items():
        original = fragment["node_definitions"][row["use"]]
        fields = [item["id"] for item in original.get("items", [])]
        local = aliases.get(name, {})
        if local.keys() - set(fields) or len(
            {local.get(item, item) for item in fields}
        ) != len(fields):
            fail("Fragment item aliases are invalid or collide")
        if any(
            not isinstance(item, str) or len(item) > 64 or not NATIVE_ID.fullmatch(item)
            for item in local.values()
        ):
            fail("Fragment item alias violates native grammar")
        derivation = {
            "definition": original,
            "nodes": {
                old: {"document": "group", "node": new} for old, new in labels.items()
            },
            "fields": {**aliases, "@plan": plan_fields},
            "local_fields": local,
        }
        definition = rewrite_pair_definition(original, derivation)
        digest = sha256(canonical_json(original))
        new_digest = sha256(canonical_json(definition))
        contract = registry.get(digest)
        if contract is None:
            contract = mapping.get("semantic_contracts", {}).get(digest)
            if contract is None:
                fail(
                    "Fragment operation has no content-addressed contract",
                    "not-established",
                )
        if new_digest != digest:
            contracts[new_digest] = project_pair_contract(contract, derivation)
        elif digest not in registry:
            contracts[digest] = contract
        key = labels[name]
        row["id"], row["use"] = key, key
        definitions[key] = definition
        expanded[key] = row
        if "next" in row:
            row["next"] = labels[row["next"]]
        for route in row.get("routes", {}).values():
            if route["effect"] == "replan":
                continue
            destination = route["to"]
            if destination in labels:
                route["to"] = labels[destination]
            elif route["effect"] != "rework" or not any(
                edge["from"] == name and edge["port"] == destination
                for edge in external.values()
            ):
                fail("Fragment has an undeclared external route")
        for evidence in row.get("evidence_from", []):
            names = (
                plan_fields
                if evidence["scope"] == "plan"
                else aliases.get(evidence.get("node"), {})
            )
            if "items" in evidence:
                evidence["items"] = [
                    names.get(item, item) for item in evidence["items"]
                ]
            if evidence["scope"] == "local":
                evidence["node"] = labels[evidence["node"]]
        declaration = mapping["nodes"][name]
        for slot in declaration.get("role_slots", []):
            if "items" in slot:
                slot["items"] = [local.get(item, item) for item in slot["items"]]
        for capability in declaration["capabilities"]:
            for endpoint in capability["fields"].values():
                rewrite_endpoint(endpoint)
        declarations[key] = declaration
    for row in fragment["assessors"]:
        key = labels[row["node"]]
        selected = {
            ref["node"]
            for ref in expanded[key].get("evidence_from", [])
            if ref["scope"] == "local" and ref.get("required", True)
        }
        if (
            declarations[key]["role"] != "evaluator"
            or not {labels[node] for node in row["covers"]} <= selected
        ):
            fail("Fragment assessor lacks original required evidence")
    effects = {
        effect
        for declaration in declarations.values()
        for effect in declaration["effects"]
    }
    if set(fragment["effects"]) - effects or "finalization" in effects:
        fail("Fragment effects differ from its mapping or claim Base authority")
    obligations = {}
    for name, obligation in mapping.get("obligations", {}).items():
        for endpoint in obligation["producers"] + obligation["evidence"]:
            rewrite_endpoint(endpoint)
        for role in ("assessor", "decision"):
            ref = obligation[role]
            if ref is not None:
                if ref["document"] != "group":
                    fail("Fragment obligation escapes its Group")
                ref["node"] = labels[ref["node"]]
        obligations[namespace + "-" + name] = obligation
    ports = {
        "inputs": copy.deepcopy(fragment["inputs"]),
        "outputs": copy.deepcopy(fragment["outputs"]),
    }
    for direction in ports.values():
        for port in direction.values():
            rewrite_endpoint(port["endpoint"])
    return {
        "placements": expanded,
        "definitions": definitions,
        "declarations": declarations,
        "contracts": contracts,
        "obligations": obligations,
        "ports": ports,
        "entry": labels[fragment["entry"]],
        "exits": {name: labels[node] for name, node in fragment["exits"].items()},
        "public": {
            name: labels[node]
            for name, node in component.get("public_targets", {}).items()
        },
        "external": [
            (labels[edge["from"]], edge["port"], targets[edge["port"]])
            for edge in external.values()
        ],
    }


def compose_pair(repository, draft):
    from adaptive_admission import check_pair_interface

    sources = load_pair_sources(repository, draft)
    base = native_document(sources[0], BASE_V3)
    group = native_document(sources[1], GROUP_V1)
    binding = sources[2]
    check_pair_interface(base, group)
    spec = obj(draft["composition"], "composition")
    native = {row["id"]: row for row in group["graph"]["nodes"]}
    group_ids = set(native)
    registry = operation_contracts(3)
    parts, bases, origins = {}, [], []
    for name in ("base", "group", "binding"):
        if name in draft:
            ref = draft[name]
            bases.append(
                {
                    "reference": copy.deepcopy(ref),
                    "sha256": ref["sha256"],
                    "binding": None,
                }
            )
    for component in rows(spec["components"], "components"):
        namespace = component["namespace"]
        if component["kind"] != "fragment" or namespace in parts:
            fail("Pair composition imports unique Group fragments only")
        ref = component["source"]
        raw = source_bytes(repository, ref)
        fragment = native_document(raw, FRAGMENT_V3)
        validate_definition(fragment)
        part = expand_group_fragment(fragment, component, group, registry)
        parts[namespace] = part
        merge(native, part["placements"], "placement")
        merge(group["node_definitions"], part["definitions"], "definition")
        merge(binding["nodes"]["group"], part["declarations"], "binding")
        merge(binding["obligations"], part["obligations"], "obligation")
        for digest, contract in part["contracts"].items():
            old = binding.setdefault("semantic_contracts", {}).setdefault(
                digest, contract
            )
            if old != contract:
                fail("Conflicting transformed operation digests")
        origin = {
            "id": fragment["id"],
            "version": fragment["version"],
            "sha256": sha256(raw),
            "source": ref.get("path", "asset:" + ref.get("asset", "")),
        }
        part["dependencies"] = fragment["dependencies"]
        origins.append(origin)
        bases.append(
            {
                "reference": copy.deepcopy(ref),
                "sha256": origin["sha256"],
                "binding": None,
            }
        )
    for part in parts.values():
        for dependency in part["dependencies"]:
            if not any(
                all(dependency[k] == origin[k] for k in ("id", "version", "sha256"))
                for origin in origins
            ):
                fail("Exact fragment dependency is unresolved", "not-established")

    def node(ref, *, exiting=False, public=False):
        owner = ref["component"]
        if owner == "root":
            name = spec["public_targets"][ref["target"]] if public else ref["node"]
            if name not in group_ids:
                fail("Root wiring leaves its Group")
            return name
        part = parts[owner]
        if "node" in ref:
            fail("A component's private placements are inaccessible")
        if public and ref["target"] != "entry":
            return part["public"][ref["target"]]
        return part["exits"][ref["exit"]] if exiting else part["entry"]

    wired = set()
    for edge in rows(spec.get("control", []), "control"):
        start, end = node(edge["from"], exiting=True), node(edge["to"])
        row = native[start]
        option = edge["from"].get("option")
        if (start, option) in wired or row.get("terminal"):
            fail("Duplicate control wiring or terminal replacement")
        wired.add((start, option))
        definition = group["node_definitions"][row["use"]]
        if definition["type"] == "action" and option is None:
            row["next"] = end
        elif (
            definition["type"] == "decision"
            and option in {value["id"] for value in definition["options"]}
            and row.get("routes", {}).get(option, {}).get("effect", "advance")
            == "advance"
        ):
            row.setdefault("routes", {})[option] = {"effect": "advance", "to": end}
        else:
            fail("Control wiring would replace a non-advance route")
    for part in parts.values():
        for location, port, ref in part["external"]:
            found = False
            for edge in native[location].get("routes", {}).values():
                if edge["effect"] == "rework" and edge["to"] == port:
                    edge["to"] = node(ref, public=True)
                    found = True
            if not found:
                fail("External rework port has no declared route")
    if "entry" in spec:
        group["graph"]["entry"] = node(spec["entry"])
    group["graph"]["nodes"] = list(native.values())
    wire_pair_evidence(spec, group, native, group_ids, parts)
    check_pair_interface(base, group)
    binding["origins"].extend(origins)
    validate_definition(binding)
    return {
        "base": base,
        "group": group,
        "source": sources[0],
        "group_source": sources[1],
        "mapping": binding,
        "bases": bases,
        "origins": origins,
    }


def wire_pair_evidence(spec, group, native, group_ids, parts):
    def port(reference, direction):
        owner = reference["component"]
        if owner == "root":
            value = spec["ports"][direction][reference["port"]]
            locator = value["endpoint"]
            if locator.get("scope") != "local" or locator["node"] not in group_ids:
                fail("Root evidence endpoint is outside its Group")
        else:
            value = parts[owner]["ports"][direction][reference["port"]]
        endpoint = value["endpoint"]
        if endpoint["scope"] != "local" or endpoint.get("document", "group") != "group":
            fail("Evidence wiring cannot replace a port outside local Group scope")
        item = endpoint_item(group, endpoint)
        if item["type"] != value["type"] or type(value["required"]) is not bool:
            fail("Evidence port declaration and native item differ")
        return value, item

    connected = set()
    for edge in rows(spec.get("evidence", []), "evidence"):
        source, produced = port(edge["from"], "outputs")
        target, received = port(edge["to"], "inputs")
        key = edge["to"]["component"], edge["to"]["port"]
        if key in connected:
            fail("Evidence port has multiple producers")
        connected.add(key)
        assignable(produced, received)
        if target["required"] and (
            not source["required"] or not produced.get("required")
        ):
            fail("Optional fragment output cannot satisfy required evidence")
        endpoint = source["endpoint"]
        evidence = native[target["endpoint"]["node"]].setdefault("evidence_from", [])
        evidence.append(
            {
                "scope": "local",
                "node": endpoint["node"],
                "items": [endpoint["item"]],
                "required": target["required"],
            }
        )
        if len(evidence) > 8:
            fail("Evidence wiring exceeds the released native selector bound")
    for owner, part in parts.items():
        for name, value in part["ports"]["inputs"].items():
            if (
                value["endpoint"]["scope"] == "local"
                and value["required"]
                and (owner, name) not in connected
            ):
                fail("Required fragment input is unresolved", "not-established")


def compose(repository, draft, *, generation=3):
    try:
        if type(generation) is not int or generation != 3:
            raise BundleError(
                "unsupported", "Composition requires Aquarium generation 3"
            )
        return compose_pair(repository, draft)
    except (KeyError, IndexError) as error:
        raise BundleError(
            "incompatible", "Composition contains an unresolved declaration or port"
        ) from error


def check_bases(repository, bases):
    """Recheck mutable preparation inputs, never origin libraries during resume."""
    for basis in bases:
        raw = source_bytes(repository, basis["reference"])
        if sha256(raw) != basis["sha256"]:
            fail("Composition input changed during preparation", "source-drift")
        if basis["binding"] is not None:
            source_bytes(repository, basis["binding"])


def verify_whole_sources(repository, bases, client, stage, descriptor):
    """Native tuple proof uses only the already authorized ignored stage."""
    import os

    from adaptive_preparation import write_new

    for basis in bases:
        if basis["native_key"] is None:
            continue
        raw = source_bytes(repository, basis["reference"])
        try:
            write_new(descriptor, "import.yaml", raw)
            if tuple(client.identity(stage / "import.yaml")) != tuple(
                basis["native_key"]
            ):
                fail("Imported whole source native tuple differs", "source-drift")
        finally:
            try:
                os.unlink("import.yaml", dir_fd=descriptor)
            except FileNotFoundError:
                pass
