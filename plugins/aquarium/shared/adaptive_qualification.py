"""Source-level obligation qualification; actual agents and authority stay runtime evidence."""

import copy
import json
from collections import defaultdict, deque

from adaptive_admission import (
    check_pair_interface,
    explicit_binding,
    handler_goal_binding,
    handler_validation_binding,
    source_records,
    squad_package_binding,
)
from adaptive_bundles import BundleError, sha256
from adaptive_composition import check_graph, check_shapes, derived_pair_contract
from adaptive_definitions import (
    ASSETS,
    BINDING_V3,
    DefinitionError,
    canonical_json,
    capability_signatures,
    check_capability,
    native_document,
    validate_definition,
)
from adaptive_definitions import (
    operation_contracts as load_operation_contracts,
)
from adaptive_predicates import (
    ABSENT,
    AnalysisLimit,
    Decisions,
    check_domain,
    evaluate_v3,
    item_domain,
    rework_trace,
    scoped_endpoint,
    validate_predicate,
)


def issue(status, property_name, location, **details):
    return {
        "status": status,
        "property": property_name,
        "location": location,
        **details,
    }


def guarantee(signature):
    # Existing reference names identify their versioned meanings. A verified new
    # operation declares its guarantee explicitly in the supplied registry.
    return signature.get("guarantee")


def guarantee_minima(signature):
    """Independent structural floors; custom operations cannot define these away."""
    kind = guarantee(signature)
    assessment = {
        "final-assessment": ["evaluator-goal-outcome"],
        "phase-assessment": ["evaluator-checkpoint-result"],
        "audit-assessment": ["audit-result", "evaluator-checkpoint-result"],
        "confirmation-audit-assessment": [
            "audit-result",
            "evaluator-checkpoint-result",
        ],
        "correction-group-assessment": ["evaluator-group-result"],
        "quality-assessment": ["evaluator-checkpoint-result"],
        "application-assessment": ["evaluator-checkpoint-result"],
        "documentation-assessment": ["evaluator-checkpoint-result"],
    }
    fields, counts = {}, []
    if kind in assessment or (isinstance(kind, str) and "assessment" in kind):
        fields = {
            "evaluator-assessment": {
                "type": "artifact",
                "required": True,
                "allowed_media_types": ["application/json"],
            },
            "evaluator-verdict": {
                "type": "choice",
                "required": True,
                "choices": ["pass", "rework", "evidence-needed"],
            },
            "evaluator-applicability": {"type": "check_result", "required": True},
        }
        counts = ["evaluator-unmet-criteria", "evaluator-unverified-criteria"]
        fields.update(
            {
                name: {"type": "integer", "required": True, "minimum": 0}
                for name in counts
            }
        )
        for name in assessment.get(kind, []):
            fields[name] = (
                {
                    "type": "choice",
                    "required": True,
                    "choices": ["achieved", "not-achieved"],
                }
                if name == "evaluator-goal-outcome"
                else {"type": "check_result", "required": True}
            )
    elif kind in {"current-composition", "plan-composition"}:
        fields = {
            "composition-basis": {
                "type": "artifact",
                "required": True,
                "allowed_media_types": ["application/json"],
            },
            "composition-current": {"type": "check_result", "required": True},
            "composition-scope": {"type": "choice", "required": True},
            "composition-goal-outcome": {"type": "choice", "required": True},
        }
        counts = [
            "composition-unmet",
            "composition-unverified",
            "pending-local",
            "pending-low",
            "current-blockers",
            "pending-judgment",
        ]
        fields.update({name: {"type": "integer", "minimum": 0} for name in counts})
    elif kind == "approval":
        return [{"kind": "decision", "options": ["approved", "changes-requested"]}]
    elif kind == "review-control":
        # Applicable path proof determines native-review presence; waiver/closeout
        # variants may legitimately make these records conditional.
        fields = {
            "review-operation": {"type": "choice"},
            "assessment-ordinal": {"type": "integer", "minimum": 0},
            "assessment-ordinal-continuity": {"type": "check_result"},
            "review-mode": {"type": "choice", "required": True},
            "assessment-kind": {"type": "choice", "required": True},
        }
    elif kind == "review-routing":
        fields = {}
    elif kind == "acceptance":
        fields = {
            "acceptance-source": {"type": "choice", "required": True},
            "acceptance-authority": {"type": "text", "required": True},
            "accepted-target": {"type": "text", "required": True},
        }
    elif kind == "application-approval":
        fields = {
            "application-approval-result": {"type": "check_result", "required": True}
        }
    elif kind == "upstream-quality":
        fields = {
            "quality-result": {"type": "check_result", "required": True},
            "executor-handoff": {
                "type": "artifact",
                "required": True,
                "allowed_media_types": ["application/json"],
            },
        }
    elif kind == "closeout":
        fields = {"closeout-summary": {"type": "text", "required": True}}
    elif kind == "suitability-bootstrap":
        fields = {
            "suitability-assessment": {
                "type": "artifact",
                "required": True,
                "allowed_media_types": ["application/json"],
            },
            "suitability-target": {"type": "text", "required": True},
            "suitability-timing": {
                "type": "choice",
                "required": True,
                "choices": ["pre-start"],
            },
            "suitability-verdict": {
                "type": "choice",
                "required": True,
                "choices": ["pass", "rework", "evidence-needed"],
            },
            "suitability-current": {"type": "check_result", "required": True},
        }
        counts = ["suitability-unmet", "suitability-unverified"]
        fields.update(
            {
                name: {"type": "integer", "required": True, "minimum": 0}
                for name in counts
            }
        )
    else:
        return []
    variants = [fields]
    if kind == "review-routing":
        variants = [
            {name: {"type": "check_result"}}
            for name in ["route-binding-result", "route-direction-continuity"]
        ]
    result = []
    for variant in variants:
        for name, minimum in variant.items():
            if minimum["type"] == "check_result":
                minimum["accepted_outcomes"] = ["pass", "fail", "inconclusive"]
        result.append({"kind": "action", "fields": variant, "criterion_counts": counts})
    return result


class Qualification:
    def __init__(
        self,
        document,
        binding,
        context,
        signatures,
        operation_contracts,
        node_budget,
        verified_operation_contracts=None,
    ):
        self.document, self.binding, self.context = document, binding, context
        self.signatures = signatures
        self.nodes = {node["id"]: node for node in document["graph"]["nodes"]}
        self.definitions = {
            identifier: document["node_definitions"][node["use"]]
            for identifier, node in self.nodes.items()
        }
        self.items = {
            (node, item["id"]): item
            for node, definition in self.definitions.items()
            for item in definition.get("items", [])
        }
        self.capabilities = defaultdict(list)
        self.issues = []
        self.current_property = ("declarations", "nodes")
        self.operations = operation_contracts
        self.squad_package = squad_package_binding(binding)
        self.handler_goal = handler_goal_binding(binding) or (
            self.squad_package and binding["family"] == "goal"
        )
        self.handler_validation = handler_validation_binding(binding) or (
            self.squad_package and binding["family"] == "validation"
        )
        self.verified_operation_contracts = verified_operation_contracts or {}
        self.established_operations = json.loads(
            (ASSETS / "adaptive/operation-contracts-v2.json").read_text()
        )
        self.inspect_declarations()
        predicates = defaultdict(list)
        for definition in self.definitions.values():
            for option in definition.get("options", []):
                for guard in option.get("guards", []):
                    predicates[
                        (guard["evidence"]["node"], guard["evidence"]["item"])
                    ].append(guard)
        for node, definition in self.definitions.items():
            for item in definition.get("items", []):
                for condition in item.get("required_when", []):
                    predicates[(node, condition["item"])].append(
                        {
                            key: value
                            for key, value in condition.items()
                            if key != "item"
                        }
                    )
        needed = set(predicates)
        needed.update(
            (endpoint["node"], endpoint["item"])
            for obligation in binding["obligations"].values()
            for endpoint in obligation["producers"] + obligation["evidence"]
        )
        for rows in self.capabilities.values():
            for node, fields, signature in rows:
                needed.update(
                    (node, fields.get(name, name))
                    for name in set(signature.get("fields", {}))
                    | {
                        field
                        for floor in guarantee_minima(signature)
                        for field in floor.get("fields", {})
                    }
                )
        for key in self.items:
            if key[1] in {
                "goal-kind",
                "workflow-owner",
                "review-evidence-kind",
                "route-authorization-basis",
                "review-route",
                "extra-assessment-authority-reference",
                "local-correction-eligibility",
                "coverage-relationship",
                "fresh-product-direction",
                "completion-boundary",
            }:
                needed.add(key)
        pending = list(needed)
        while pending:
            key = pending.pop()
            for condition in self.items.get(key, {}).get("required_when", []):
                dependency = key[0], condition["item"]
                if dependency not in needed:
                    needed.add(dependency)
                    pending.append(dependency)
        self.order = self.topological_order()
        domains = {}
        for node in self.order:
            waiting = [key for key in self.items if key[0] == node and key in needed]
            while waiting:
                ready = [
                    key
                    for key in waiting
                    if all(
                        (node, condition["item"]) in domains
                        for condition in self.items[key].get("required_when", [])
                    )
                ]
                if not ready:
                    raise BundleError(
                        "not-established",
                        "Conditional evidence dependency cycle",
                        {"property": "conditional-presence", "location": node},
                    )
                for key in ready:
                    predicates[key].extend(
                        [
                            {"equals": 0},
                            {"at_least": 1},
                            {"at_most": 3},
                            {"at_least": 4},
                            {"at_least": 5},
                        ]
                    )
                    domains[key] = item_domain(self.items[key], predicates[key])
                    waiting.remove(key)
        for node in self.nodes:
            if self.nodes[node].get("skip", {}).get("allowed"):
                domains[(node, "@execute")] = [False, True]
            if self.definitions[node]["type"] == "decision":
                domains[(node, "@option")] = [
                    option["id"] for option in self.definitions[node]["options"]
                ]
        ordered = {
            key: domains[key]
            for node in self.order
            for key in domains
            if key[0] == node
        }
        self.logic = Decisions(
            dict(reversed(list(ordered.items()))),
            node_budget=node_budget,
            kinds={key: item["type"] for key, item in self.items.items()},
        )
        self.conditions, self.routes, self.last_goals = {}, {}, {}
        self.established_nodes = {}
        self.operation_cache = {node: self.operation(node) for node in self.nodes}
        self.inspect_context()
        self.analyze()

    def inspect_declarations(self):
        for node, declaration in self.binding["nodes"].items():
            definition = self.definitions[node]
            if declaration["kind"] != definition["type"]:
                self.issues.append(issue("incompatible", "native-kind", node))
            for capability in declaration["capabilities"]:
                signature = self.signatures.get(capability["signature"])
                checked = check_capability(
                    definition,
                    capability["signature"],
                    capability["fields"],
                    signatures=self.signatures,
                    criterion_capacity=self.context.get("criterion_capacity"),
                )
                if checked["status"] != "compatible":
                    self.issues.append(
                        issue(
                            checked["status"],
                            "capability",
                            node,
                            signature=capability["signature"],
                            gaps=checked["gaps"],
                            unknown_properties=checked.get("unknown_properties", []),
                        )
                    )
                    if checked["status"] == "incompatible" or signature is None:
                        continue
                kind = guarantee(signature)
                if kind in {"current-composition", "plan-composition"} and (
                    self.binding["entrypoints"] != ["epic-squad"]
                    or declaration["role"] != "coordinator"
                ):
                    self.issues.append(
                        issue("incompatible", "squad-composition-owner", node)
                    )
                floors = guarantee_minima(signature)
                floor_checks = [
                    check_capability(
                        definition,
                        "guarantee-minimum",
                        capability["fields"],
                        signatures={"guarantee-minimum": floor},
                        criterion_capacity=self.context.get("criterion_capacity"),
                    )
                    for floor in floors
                ]
                if floor_checks and not any(
                    row["status"] == "compatible" for row in floor_checks
                ):
                    floor_check = next(
                        (
                            row
                            for row in floor_checks
                            if row["status"] == "not-established"
                        ),
                        floor_checks[0],
                    )
                    self.issues.append(
                        issue(
                            floor_check["status"],
                            "guarantee-minimum",
                            node,
                            guarantee=kind,
                            gaps=floor_check["gaps"],
                            unknown_properties=floor_check.get(
                                "unknown_properties", []
                            ),
                        )
                    )
                    if floor_check["status"] == "incompatible":
                        continue
                if kind is None:
                    self.issues.append(
                        issue(
                            "not-established",
                            "operation-guarantee",
                            node,
                            signature=capability["signature"],
                        )
                    )
                    continue
                if (
                    "assessment" in kind
                    and kind != "upstream-quality"
                    and declaration["role"] != "evaluator"
                ):
                    self.issues.append(
                        issue("incompatible", "independent-assessment-role", node)
                    )
                effective = copy.deepcopy(signature)
                for floor in floors:
                    for name, specification in floor.get("fields", {}).items():
                        effective.setdefault("fields", {}).setdefault(
                            name, specification
                        )
                self.capabilities[kind].append((node, capability["fields"], effective))

    def inspect_context(self):
        domains = {
            "goal_kind": {"member-task", "pre-validation-remediation", "epic-closeout"},
            "workflow_owner": {"epic-handler", "epic-validator", "epic-squad"},
        }
        if self.squad_package:
            domains["workflow_owner"] = {"epic-squad"}
        for meaning, values in domains.items():
            if meaning in self.context and (
                not isinstance(self.context[meaning], str)
                or self.context[meaning] not in values
            ):
                self.issues.append(
                    issue(
                        "incompatible",
                        "context-discriminator",
                        meaning,
                        value=self.context[meaning],
                    )
                )
        for node, contract in self.operation_cache.items():
            for field, meaning in contract.get("discriminators", {}).items():
                if meaning not in self.context:
                    continue
                item = self.items.get((node, field), {})
                expected = self.context[meaning]
                if not isinstance(expected, str) or expected not in item.get(
                    "choices", []
                ):
                    self.issues.append(
                        issue(
                            "incompatible",
                            "context-discriminator",
                            node,
                            item=field,
                            value=expected,
                            discriminator=meaning,
                        )
                    )

    def continuity_established(self, node, fields):
        item = self.items.get(
            (
                node,
                fields.get(
                    "assessment-ordinal-continuity", "assessment-ordinal-continuity"
                ),
            ),
            {},
        )
        return any(
            item.get("operation_id") == specification.get("operation_id")
            and item.get("operation_digest") == specification.get("operation_digest")
            for signature in capability_signatures().values()
            if signature.get("guarantee") == "review-control"
            for logical, specification in signature.get("fields", {}).items()
            if logical == "assessment-ordinal-continuity"
        )

    def handler_operation(self, node):
        if not (
            self.handler_goal or self.handler_validation
        ) or not self.established_nodes.get(node):
            return False
        digest = sha256(canonical_json(self.definitions[node]))
        contract = self.operation_cache.get(node, {})
        basis = contract.get("basis", {})
        if self.established_operations.get(digest) != contract:
            return False
        if self.handler_validation and node in {"epic-ui-basis", "epic-ui-review"}:
            return (
                basis.get("native_id") == "aquarium-epic-handler-goal"
                and basis.get("native_version") == "1"
                and basis.get("definition") == node.replace("epic-", "task-", 1)
            )
        native_id = self.binding["procedure"]["id"]
        owners = {native_id}
        if self.squad_package:
            owners.add(native_id.replace("epic-squad", "epic-handler"))
        return (
            basis.get("native_id") in owners
            and basis.get("native_version") == self.binding["procedure"]["version"]
            and basis.get("definition") == self.nodes[node]["use"]
        )

    def handler_validation_condition(self, node, condition):
        if not self.handler_validation or not self.handler_operation(node):
            return condition
        logic = self.logic
        if (
            node == "epic-current-issues"
            and self.squad_package
            and self.context.get("review", {}).get("route") == "not-required"
        ):
            return logic.all(
                condition,
                logic.any(
                    logic.negate(
                        self.predicate(node, "review-findings-current", equals="pass")
                    ),
                    self.squad_not_required_proof("epic"),
                ),
            )
        if node == "epic-goal-basis":
            return logic.all(
                condition,
                logic.any(
                    self.predicate(node, "completion-boundary", equals="stopped"),
                    self.routes.get(("epic-postcommit-decision", "applicable"), 0),
                ),
            )
        if node != "epic-goal-assessment":
            return condition
        facts = [("evaluator-applicability", "pass")]
        achieved = [
            ("evaluator-verdict", "pass"),
            ("evaluator-unmet-criteria", 0),
            ("evaluator-unverified-criteria", 0),
        ]
        return logic.all(
            condition,
            logic.any(
                logic.negate(
                    self.predicate(node, "boundary-authority-current", equals="pass")
                ),
                logic.all(
                    *(self.predicate(node, key, equals=value) for key, value in facts),
                    logic.any(
                        self.predicate(node, "goal-outcome", not_equals="achieved"),
                        logic.all(
                            *(
                                self.predicate(node, key, equals=value)
                                for key, value in achieved
                            )
                        ),
                    ),
                ),
            ),
        )

    def handler_goal_condition(self, node, condition):
        if node not in {
            "task-current-issues",
            "task-goal-basis",
        } or not self.handler_operation(node):
            return condition
        logic = self.logic
        eq = lambda field, value: self.predicate(node, field, equals=value)
        if node == "task-goal-basis":
            # Completed is the verified postcommit continuation. A stopped
            # continuation can retain an actual commit without claiming completion.
            return logic.all(
                condition,
                logic.any(
                    logic.negate(eq("completion-boundary", "completed")),
                    self.routes.get(("task-postcommit-decision", "applicable"), 0),
                ),
            )

        ordinal = "assessment-ordinal"
        route = self.context.get("review", {}).get("route")
        complete = logic.any(
            logic.all(
                eq("review-operation", "complete"),
                logic.negate(eq("review-route", "waived")),
            ),
            logic.all(eq("review-operation", "waived"), eq("review-route", "waived")),
        )
        primitive = logic.all(
            eq("review-evidence-kind", "native-review"),
            logic.any(
                eq("review-proof-path", "fresh"), eq("review-proof-path", "prior")
            ),
            eq("assessment-ordinal-continuity", "pass"),
            eq("route-binding-result", "pass"),
            eq("review-route", route)
            if route in {"mulgae", "herdr", "subagent-review", "waived"}
            else 1,
            complete,
            logic.any(
                logic.all(
                    self.predicate(node, ordinal, at_least=1),
                    self.predicate(node, ordinal, at_most=3),
                    eq("assessment-kind", "work-unit"),
                    eq("review-mode", "remediation-eligible"),
                ),
                logic.all(
                    self.predicate(node, ordinal, at_least=4),
                    eq("assessment-kind", "remediation-confirmation"),
                    eq("review-mode", "confirmation-only"),
                ),
            ),
            logic.any(
                self.predicate(node, ordinal, at_most=4),
                self.predicate(
                    node, "extra-assessment-authority-reference", non_empty=True
                ),
            ),
        )
        if self.squad_package and route == "not-required":
            primitive = logic.all(
                self.squad_not_required_proof("task"),
                eq("review-evidence-kind", "not-required"),
                eq("review-proof-path", "policy-not-required"),
                eq("review-mode", "not-applicable"),
                eq("assessment-kind", "not-applicable"),
            )
        correction = logic.any(
            logic.negate(eq("review-mode", "confirmation-only")),
            eq("fresh-product-direction", "pass"),
        )
        return logic.all(
            condition,
            logic.any(logic.negate(eq("review-control-current", "pass")), primitive),
            logic.any(
                logic.negate(eq("correction-authority-current", "pass")), correction
            ),
        )

    def topological_order(self):
        degree = dict.fromkeys(self.nodes, 0)
        forward = defaultdict(list)
        for node, placement in self.nodes.items():
            edges = list(placement.get("routes", {}).values())
            if "next" in placement:
                edges.append({"to": placement["next"], "effect": "advance"})
            for edge in edges:
                if edge["effect"] == "advance":
                    forward[node].append(edge["to"])
                    degree[edge["to"]] += 1
        queue = deque(node for node, count in degree.items() if count == 0)
        order = []
        while queue:
            node = queue.popleft()
            order.append(node)
            for target in forward[node]:
                degree[target] -= 1
                if degree[target] == 0:
                    queue.append(target)
        if len(order) != len(self.nodes):
            raise BundleError(
                "not-established",
                "Native advance cycle needs a supported analysis contract",
                {"property": "advance-cycle"},
            )
        self.forward = forward
        return order

    def predicate(self, node, item, **predicate):
        return self.logic.predicate((node, item), predicate)

    def guards(self, guards):
        return self.logic.all(
            *(
                self.predicate(
                    guard["evidence"]["node"],
                    guard["evidence"]["item"],
                    **{key: value for key, value in guard.items() if key != "evidence"},
                )
                for guard in guards
            )
        )

    def analyze(self):
        logic = self.logic
        incoming = dict.fromkeys(self.nodes, 0)
        incoming[self.document["graph"]["entry"]] = 1
        goals = {node: {} for node in self.nodes}
        for identifier in self.order:
            node, definition = self.nodes[identifier], self.definitions[identifier]
            self.current_property = ("native-completion-and-path", identifier)
            condition = incoming[identifier]
            skipped = 0
            if node.get("skip", {}).get("allowed"):
                executes = self.predicate(identifier, "@execute", equals=True)
                skipped = logic.all(condition, logic.negate(executes))
                condition = logic.all(condition, executes)
            for item in definition.get("items", []):
                if (
                    item.get("required_when")
                    and (identifier, item["id"]) in logic.indices
                ):
                    when = logic.all(
                        *(
                            self.predicate(
                                identifier,
                                row["item"],
                                **{
                                    key: value
                                    for key, value in row.items()
                                    if key != "item"
                                },
                            )
                            for row in item["required_when"]
                        )
                    )
                    # The presence relation is native Action-completion behavior.
                    variable = self.logic.indices[(identifier, item["id"])]
                    present = logic.node(
                        variable,
                        [int(value is not ABSENT) for value in logic.domains[variable]],
                    )
                    condition = logic.all(
                        condition, logic.any(logic.negate(when), present)
                    )
            for item in definition.get("items", []):
                if (
                    item["type"] != "check_result"
                    or (identifier, item["id"]) not in logic.indices
                ):
                    continue
                required_now = (
                    1
                    if item.get("required")
                    else (
                        logic.all(
                            *(
                                self.predicate(
                                    identifier,
                                    row["item"],
                                    **{
                                        key: value
                                        for key, value in row.items()
                                        if key != "item"
                                    },
                                )
                                for row in item["required_when"]
                            )
                        )
                        if item.get("required_when")
                        else 0
                    )
                )
                accepted = logic.any(
                    *(
                        self.predicate(identifier, item["id"], equals=value)
                        for value in item["accepted_outcomes"]
                    )
                )
                condition = logic.all(
                    condition, logic.any(logic.negate(required_now), accepted)
                )
            for record, fields, _ in self.capabilities["review-control"]:
                if record != identifier or not self.continuity_established(
                    record, fields
                ):
                    continue
                field = fields.get(
                    "assessment-ordinal-continuity", "assessment-ordinal-continuity"
                )
                variable = logic.indices[(identifier, field)]
                present = logic.node(
                    variable,
                    [int(value is not ABSENT) for value in logic.domains[variable]],
                )
                passed = logic.all(
                    present,
                    self.equal(record, fields, "assessment-ordinal-continuity", "pass"),
                )
                completed = logic.any(
                    self.equal(record, fields, "review-operation", "complete"),
                    self.equal(record, fields, "review-operation", "waived"),
                )
                # The recognized operation verifies a completed assessment's
                # next ordinal. A faithful pass cannot describe an incomplete
                # operation consuming a completed ordinal.
                condition = logic.all(
                    condition, logic.any(logic.negate(passed), completed)
                )
            if self.operation_cache[identifier].get("owned_correction"):
                eligible = []
                for row in node.get("evidence_from", []):
                    field = "local-correction-eligibility"
                    if (row["node"], field) in self.items and (
                        "items" not in row or field in row["items"]
                    ):
                        eligible.append(
                            self.predicate(row["node"], field, equals="pass")
                        )
                if eligible:
                    # This exact verifier checks the frozen owned delta and its
                    # existing whole-set authority. A faithful pass cannot call
                    # an ineligible delta a locally verified correction.
                    condition = logic.all(
                        condition,
                        logic.any(
                            self.predicate(
                                identifier,
                                "coverage-relationship",
                                not_equals="review-predates-local-correction",
                            ),
                            self.predicate(
                                identifier,
                                "low-disposition-verification",
                                not_equals="pass",
                            ),
                            logic.any(*eligible),
                        ),
                    )
            for field, meaning in (
                self.operation_cache[identifier].get("discriminators", {}).items()
            ):
                if meaning in self.context:
                    condition = logic.all(
                        condition,
                        self.predicate(identifier, field, equals=self.context[meaning]),
                    )
            for record, fields, _ in self.capabilities["review-control"]:
                if record != identifier or not self.continuity_established(
                    record, fields
                ):
                    continue
                ordinal = fields.get("assessment-ordinal", "assessment-ordinal")
                current_limited = self.predicate(record, ordinal, at_most=4)
                prior_candidates = []
                for source, aliases, _ in [(record, fields, None)] + self.capabilities[
                    "review-routing"
                ]:
                    prior = aliases.get(
                        "prior-assessment-ordinal", "prior-assessment-ordinal"
                    )
                    if (source, prior) not in self.items:
                        continue
                    connected = (
                        1
                        if source == record
                        else self.conditions.get(source, 0)
                        if any(
                            row["node"] == source
                            and ("items" not in row or prior in row["items"])
                            for row in self.nodes[record].get("evidence_from", [])
                        )
                        else 0
                    )
                    prior_candidates.append(
                        logic.all(connected, self.predicate(source, prior, at_least=4))
                    )
                # The recognized continuity operation verifies the next ordinal.
                # Its passing result entails this threshold relation; the static
                # declaration does not establish that the operation actually ran.
                if prior_candidates:
                    passed = self.equal(
                        record, fields, "assessment-ordinal-continuity", "pass"
                    )
                    condition = logic.all(
                        condition,
                        logic.any(
                            logic.negate(passed),
                            current_limited,
                            logic.any(*prior_candidates),
                        ),
                    )
            condition = self.handler_goal_condition(identifier, condition)
            condition = self.handler_validation_condition(identifier, condition)
            self.conditions[identifier] = condition
            self.last_goals[identifier] = goals[identifier]
            choices = (
                definition.get("options", [])
                if definition["type"] == "decision"
                else [{"id": None}]
            )
            compiled = {
                option["id"]: logic.all(
                    condition, self.guards(option.get("guards", []))
                )
                for option in choices
            }
            forwards = [
                option["id"]
                for option in choices
                if definition["type"] == "decision"
                and node["routes"][option["id"]]["effect"] == "advance"
            ]
            event_needed = bool(definition.get("assessment")) or any(
                identifier == row[0] for row in self.capabilities["approval"]
            )
            if not event_needed:
                event_needed = any(
                    logic.all(compiled[left], compiled[right])
                    for index, left in enumerate(forwards)
                    for right in forwards[index + 1 :]
                )
            for option in choices:
                selected = compiled[option["id"]]
                if definition["type"] == "decision":
                    if event_needed:
                        selected = logic.all(
                            selected,
                            self.predicate(identifier, "@option", equals=option["id"]),
                        )
                    edge = node["routes"][option["id"]]
                    self.routes[(identifier, option["id"])] = selected
                elif "next" in node:
                    selected = logic.any(selected, skipped)
                    edge = {"to": node["next"], "effect": "advance"}
                else:
                    continue
                if edge["effect"] != "advance":
                    continue
                target = edge["to"]
                incoming[target] = logic.any(incoming[target], selected)
                assessment = definition.get("assessment")
                if assessment and assessment.get("target") == "session_goal":
                    key = identifier, option["id"], assessment["outcomes"][option["id"]]
                    goals[target][key] = logic.any(goals[target].get(key, 0), selected)
                else:
                    for key, value in goals[identifier].items():
                        goals[target][key] = logic.any(
                            goals[target].get(key, 0), logic.all(value, selected)
                        )

    def require(self, condition, expected, property_name, location):
        self.current_property = (property_name, location)
        bad = self.logic.all(condition, self.logic.negate(expected))
        if bad:
            certain = self.logic.certain(bad)
            status = "incompatible" if certain else "not-established"
            self.issues.append(
                issue(
                    status,
                    property_name,
                    location,
                    counterexample=self.logic.witness(certain or bad),
                )
            )
        return not bad

    def equal(self, node, fields, logical, value):
        return self.predicate(node, fields.get(logical, logical), equals=value)

    def approval_route(self, node, logical):
        aliases = next(
            (
                fields
                for owner, fields, _ in self.capabilities["approval"]
                if owner == node
            ),
            {},
        )
        return self.routes.get((node, aliases.get(logical, logical)), 0)

    def final_facts(self, node, fields):
        if any(
            owner == node for owner, _, _ in self.capabilities["current-composition"]
        ):
            return self.logic.all(
                self.conditions[node],
                self.equal(node, fields, "composition-current", "pass"),
                self.equal(node, fields, "composition-goal-outcome", "achieved"),
                self.logic.any(
                    *(
                        self.equal(node, fields, "composition-scope", scope)
                        for scope in ("task-result", "integration", "epic-closeout")
                    )
                ),
                *(
                    self.equal(node, fields, name, 0)
                    for name in (
                        "composition-unmet",
                        "composition-unverified",
                        "pending-local",
                        "pending-low",
                        "current-blockers",
                        "pending-judgment",
                    )
                ),
            )
        return self.logic.all(
            self.conditions[node],
            *(
                self.equal(node, fields, logical, value)
                for logical, value in [
                    ("evaluator-goal-outcome", "achieved"),
                    ("evaluator-verdict", "pass"),
                    ("evaluator-unmet-criteria", 0),
                    ("evaluator-unverified-criteria", 0),
                    ("evaluator-applicability", "pass"),
                ]
            ),
        )

    def present(self, node, item):
        if (node, item) not in self.logic.indices:
            return (
                1
                if self.items.get((node, item), {}).get("required")
                else self.logic.unknown((node, item, "presence"))
            )
        variable = self.logic.indices[(node, item)]
        return self.logic.node(
            variable,
            [int(value is not ABSENT) for value in self.logic.domains[variable]],
        )

    def delivery_items(self, node):
        declared = [
            endpoint["item"]
            for obligation in self.binding["obligations"].values()
            for endpoint in obligation["producers"]
            if endpoint["node"] == node
        ]
        assessment_fields = [
            fields.get(name, name)
            for kind, values in self.capabilities.items()
            if "assessment" in kind
            for owner, fields, signature in values
            if owner == node
            for name in signature["fields"]
            if name
            in {
                "evaluator-applicability",
                "evaluator-checkpoint-result",
                "evaluator-group-result",
                "evaluator-goal-outcome",
                "evaluator-assessment",
            }
        ]
        return (
            declared
            or assessment_fields
            or self.operation_cache.get(node, {}).get("delivery_items", [])
        )

    def evidence_reaches(self, producer, consumer, item=None):
        """Follow exact selected endpoints through established faithful relays."""
        items = [item] if item is not None else self.delivery_items(producer)
        tokens = {
            (producer, item): self.logic.all(
                self.conditions[producer], self.present(producer, item)
            )
            for item in items
        }
        reached = 0
        for current in self.order:
            if current == producer:
                continue
            selected = []
            for row in self.nodes[current].get("evidence_from", []):
                for (source, field), value in tokens.items():
                    if source == row["node"] and (
                        "items" not in row or field in row["items"]
                    ):
                        selected.append(value)
            reached = self.logic.all(
                self.conditions[current], self.logic.any(*selected)
            )
            if current == consumer:
                return reached
            outputs = list(
                self.operation_cache.get(current, {}).get("relay_outputs", [])
            )
            for kind, values in self.capabilities.items():
                if "assessment" in kind:
                    outputs += [
                        fields.get("evaluator-assessment", "evaluator-assessment")
                        for node, fields, _ in values
                        if node == current
                    ]
            for output in outputs:
                tokens[(current, output)] = self.logic.all(
                    reached, self.present(current, output)
                )
        return 0

    def established_derivation(self, definition, contract):
        proof = contract.get("derivation")
        if not proof:
            return False
        original = proof["definition"]
        inherited = self.established_operations.get(sha256(canonical_json(original)))
        if inherited is None:
            return False
        actual = copy.deepcopy(original)
        fields = proof["local_fields"]
        for item in actual.get("items", []):
            item["id"] = fields.get(item["id"], item["id"])
            for condition in item.get("required_when", []):
                condition["item"] = fields.get(condition["item"], condition["item"])
        for option in actual.get("options", []):
            for guard in option.get("guards", []):
                endpoint = guard["evidence"]
                node, item = endpoint["node"], endpoint["item"]
                endpoint["node"] = proof["nodes"].get(node, node)
                endpoint["item"] = proof["fields"].get(node, {}).get(item, item)
        expected = copy.deepcopy(inherited)
        for key in ("relay_outputs", "delivery_items"):
            if key in expected:
                expected[key] = [fields.get(field, field) for field in expected[key]]
        for key in ("discriminators", "output_scopes"):
            if key in expected:
                expected[key] = {
                    fields.get(field, field): value
                    for field, value in expected[key].items()
                }
        return actual == definition and all(
            value == expected.get(key)
            for key, value in contract.items()
            if key != "derivation"
        )

    def operation(self, node):
        declaration, definition = self.binding["nodes"][node], self.definitions[node]
        restored = copy.deepcopy(definition)
        aliases = {}
        for capability in declaration["capabilities"]:
            for logical, physical in capability["fields"].items():
                aliases[physical] = logical
        for item in restored.get("items", []):
            item["id"] = aliases.get(item["id"], item["id"])
            for condition in item.get("required_when", []):
                condition["item"] = aliases.get(condition["item"], condition["item"])
        direct = self.operations.get(sha256(canonical_json(definition)))
        contract = (
            direct
            if direct is not None
            else self.operations.get(sha256(canonical_json(restored)), {})
        )
        if declaration["role"] not in contract.get("roles", []):
            return {}
        contract = copy.deepcopy(contract)
        established = self.established_operations
        original_contract = established.get(sha256(canonical_json(restored)))
        derived = self.established_derivation(definition, contract)
        known = (
            sha256(canonical_json(definition)) in established
            or original_contract is not None
            or derived
        )
        if direct is not None and original_contract is not None and not derived:
            expected = copy.deepcopy(original_contract)
            reverse = {logical: physical for physical, logical in aliases.items()}
            for field in ("relay_outputs", "delivery_items"):
                if field in expected:
                    expected[field] = [
                        reverse.get(item, item) for item in expected[field]
                    ]
            for field in ("discriminators", "output_scopes"):
                if field in expected:
                    expected[field] = {
                        reverse.get(item, item): value
                        for item, value in expected[field].items()
                    }
            if any(
                value != expected.get(key)
                for key, value in contract.items()
                if key != "derivation"
            ):
                self.issues.append(
                    issue("incompatible", "operation-contract-conflict", node)
                )
                known = False
        self.established_nodes[node] = known
        if not known:
            for claim in ("discriminators", "output_scopes"):
                if contract.get(claim):
                    verified = (
                        self.verified_operation_contracts.get(
                            sha256(canonical_json(definition))
                        )
                        == contract
                    )
                    valid = self.privileged_declaration(definition, contract, claim)
                    if verified and valid:
                        continue
                    self.issues.append(
                        issue(
                            "incompatible" if verified else "not-established",
                            "operation-" + claim.replace("_", "-"),
                            node,
                        )
                    )
                    contract.pop(claim)
            if contract.get("review_recovery") and not (
                any(
                    owner == node for owner, _, _ in self.capabilities["review-control"]
                )
                and any(
                    owner == node for owner, _, _ in self.capabilities["review-routing"]
                )
            ):
                self.issues.append(
                    issue("not-established", "review-recovery-operation", node)
                )
                contract.pop("review_recovery", None)
            items = {item["id"]: item for item in definition.get("items", [])}
            if contract.get("owned_correction"):
                verified = any(
                    item.get("type") == "check_result"
                    and item.get("operation_id") == original.get("operation_id")
                    and item.get("operation_digest") == original.get("operation_digest")
                    for item in items.values()
                    for native in capability_signatures().values()
                    for name, original in native.get("fields", {}).items()
                    if name == "low-disposition-verification"
                )
                if not verified:
                    self.issues.append(
                        issue("not-established", "owned-correction-operation", node)
                    )
                    contract.pop("owned_correction", None)
            for output in list(contract.get("relay_outputs", [])):
                item = items.get(output, {})
                faithful_shape = (
                    item.get("type") == "artifact"
                    and item.get("required")
                    and "application/json" in item.get("allowed_media_types", [])
                    and any(
                        row.get("required", True)
                        for row in self.nodes[node].get("evidence_from", [])
                    )
                )
                if not faithful_shape:
                    self.issues.append(
                        issue(
                            "not-established",
                            "faithful-relay-operation",
                            node,
                            item=output,
                        )
                    )
                    contract["relay_outputs"].remove(output)
            if contract.get("user_directions"):
                # A custom direction must consume actual user acceptance evidence;
                # its option name or a contract map cannot itself grant effects.
                for option in list(contract["user_directions"]):
                    guards = next(
                        (
                            row.get("guards", [])
                            for row in definition.get("options", [])
                            if row["id"] == option
                        ),
                        [],
                    )
                    user = any(
                        guard.get("equals") == "user"
                        and any(
                            source == guard["evidence"]["node"]
                            and aliases.get("acceptance-source", "acceptance-source")
                            == guard["evidence"]["item"]
                            for source, aliases, _ in self.capabilities["acceptance"]
                        )
                        for guard in guards
                    )
                    if not user:
                        self.issues.append(
                            issue(
                                "not-established",
                                "user-direction-operation",
                                node,
                                option=option,
                            )
                        )
                        del contract["user_directions"][option]
        for key in ("relay_outputs", "delivery_items"):
            if direct is not None:
                continue
            reverse = {logical: physical for physical, logical in aliases.items()}
            contract[key] = [
                reverse.get(field, field) for field in contract.get(key, [])
            ]
        return contract

    @staticmethod
    def privileged_declaration(definition, contract, claim):
        if definition["type"] != "action":
            return False
        items = {item["id"]: item for item in definition.get("items", [])}
        if claim == "discriminators":
            domains = {
                "goal_kind": {
                    "member-task",
                    "pre-validation-remediation",
                    "epic-closeout",
                },
                "workflow_owner": {"epic-handler", "epic-validator", "epic-squad"},
            }
            return all(
                items.get(field, {}).get("type") == "choice"
                and bool(items[field].get("choices"))
                and set(items[field]["choices"]) <= domains[meaning]
                for field, meaning in contract[claim].items()
            )
        return all(
            items.get(field, {}).get("type") in {"text", "artifact"}
            for field in contract[claim]
        )

    def effect(self, node):
        declaration, definition = self.binding["nodes"][node], self.definitions[node]
        contract = self.operation_cache.get(node, {})
        established = self.established_nodes.get(node, False)
        if {"work", "covered-work"} & set(declaration["effects"]) and not established:
            return "work"
        if definition["type"] == "decision":
            return "control"
        if declaration["role"] == "evaluator" and any(
            node == value[0]
            for kind, values in self.capabilities.items()
            if "assessment" in kind
            for value in values
        ):
            return "assessment"
        contract = self.operation_cache.get(node, {})
        if contract:
            if declaration["role"] == "executor" and contract["effect"] != "work":
                slots = declaration.get("role_slots", [])
                if not (
                    self.handler_operation(node)
                    and contract["effect"] == "evidence"
                    and not declaration["effects"]
                    and len(slots) == 1
                    and slots[0]["duty"]
                    in {"investigation", "verification", "factual-support"}
                ):
                    return "unknown"
            return contract["effect"]
        return (
            "work"
            if "work" in declaration["effects"]
            or "covered-work" in declaration["effects"]
            else "unknown"
        )

    def inspect_goals(self):
        self.current_property = ("native-goal-mappings", "graph")
        native = {
            node: definition["assessment"]["outcomes"]
            for node, definition in self.definitions.items()
            if definition.get("assessment", {}).get("target") == "session_goal"
        }
        bound = {
            value["node"]: value["outcomes"]
            for value in self.binding["goal_assessments"]
        }
        if self.document.get("goal_tracking") is not True or native != bound:
            self.issues.append(issue("incompatible", "native-goal-mappings", "graph"))
        finals = (
            self.capabilities["final-assessment"]
            + self.capabilities["current-composition"]
        )
        if self.handler_validation and self.handler_operation("epic-goal-assessment"):
            finals = [
                *finals,
                (
                    "epic-goal-assessment",
                    {"evaluator-goal-outcome": "goal-outcome"},
                    {},
                ),
            ]
        final_conditions = {
            node: self.final_facts(node, fields) for node, fields, _ in finals
        }
        positions = {node: index for index, node in enumerate(self.order)}
        for terminal, placement in self.nodes.items():
            if not placement.get("terminal"):
                continue
            covered = self.logic.any(*self.last_goals[terminal].values())
            self.require(
                self.conditions[terminal],
                covered,
                "native-goal-before-terminal",
                terminal,
            )
            for (goal, option, outcome), condition in self.last_goals[terminal].items():
                if outcome != "achieved":
                    continue
                self.current_property = (
                    "current-final-assessment-and-forward-effects",
                    goal + "." + option,
                )
                qualified = []
                for assessor, _, _ in finals:
                    candidate = self.logic.all(condition, final_conditions[assessor])
                    if not candidate:
                        continue
                    valid = final_conditions[assessor]
                    for work in self.nodes:
                        if self.effect(work) not in {"work", "unknown"}:
                            continue
                        if positions[work] > positions[assessor]:
                            valid = self.logic.all(
                                valid,
                                self.logic.any(
                                    self.logic.negate(self.conditions[work]),
                                    self.logic.unknown((work, "harmless-effect"))
                                    if self.effect(work) == "unknown"
                                    else 0,
                                ),
                            )
                        else:
                            # A required original work producer needs an evidence
                            # connection, including grouped/conditional paths.
                            relay = (
                                "epic-postcommit"
                                if self.handler_validation
                                and work == "epic-apply-records"
                                else assessor
                            )
                            valid = self.logic.all(
                                valid,
                                self.logic.any(
                                    self.logic.negate(self.conditions[work]),
                                    self.evidence_reaches(work, relay),
                                    self.logic.unknown((work, "harmless-effect"))
                                    if self.effect(work) == "unknown"
                                    else 0,
                                ),
                            )
                    qualified.append(valid)
                proven = self.logic.any(*qualified)
                self.require(
                    condition,
                    proven,
                    "current-final-assessment-and-forward-effects",
                    goal + "." + option,
                )
                self.inspect_review(condition, goal)
        self.achieved = self.logic.any(
            *(
                condition
                for terminal, placement in self.nodes.items()
                if placement.get("terminal")
                for (_, _, outcome), condition in self.last_goals[terminal].items()
                if outcome == "achieved"
            )
        )
        expected_outcome = self.context.get("expected_outcome", "achieved")
        if not isinstance(expected_outcome, str) or expected_outcome not in {
            "achieved",
            "not_achieved",
            "superseded",
        }:
            self.issues.append(issue("incompatible", "context-goal-outcome", "graph"))
        if expected_outcome == "achieved" and not self.achieved:
            self.issues.append(
                issue("incompatible", "feasible-achieved-continuation", "graph")
            )
        expected = self.logic.any(
            *(
                condition
                for terminal, placement in self.nodes.items()
                if placement.get("terminal")
                for (_, _, outcome), condition in self.last_goals[terminal].items()
                if outcome == expected_outcome
            )
        )
        if expected_outcome != "achieved" and not expected:
            self.issues.append(
                issue("incompatible", "feasible-expected-continuation", "graph")
            )
        self.inspect_reentry()
        self.inspect_squad_plans()
        self.inspect_obligations()
        self.inspect_acceptance()
        self.inspect_application()
        self.inspect_finalization()
        self.inspect_bootstrap()
        self.inspect_review_recovery()
        for closeout in self.binding["closeout"]:
            for required in closeout["requires"]:
                self.require(
                    self.logic.all(self.conditions[closeout["node"]], self.achieved),
                    self.conditions[required],
                    "closeout-required-placement",
                    closeout["node"],
                )
        self.inspect_confirmation_scope()
        if self.handler_validation:
            self.inspect_handler_validation()
        for required in self.context.get("due_capabilities", []):
            if not self.capabilities.get(required):
                self.issues.append(issue("not-established", "due-capability", required))
            else:
                self.require(
                    self.achieved,
                    self.logic.any(
                        *(
                            self.conditions[node]
                            for node, _, _ in self.capabilities[required]
                        )
                    ),
                    "due-capability-execution-path",
                    required,
                )
        if self.squad_package:
            producers = {
                (endpoint["node"], endpoint["item"])
                for obligation in self.binding["obligations"].values()
                for endpoint in obligation["producers"]
            }
            for endpoint in self.context.get("required_endpoints", []):
                node, item = endpoint["node"], endpoint["item"]
                if (node, item) not in producers or (node, item) not in self.items:
                    self.issues.append(
                        issue("not-established", "required-endpoint", endpoint)
                    )
                    continue
                self.require(
                    self.achieved,
                    self.logic.all(self.conditions[node], self.present(node, item)),
                    "required-endpoint-execution-path",
                    endpoint,
                )

    def inspect_squad_plans(self):
        if (
            self.binding["entrypoints"] != ["epic-squad"]
            or self.binding["family"] != "goal"
        ):
            return
        for work in self.nodes:
            if (
                self.effect(work) != "work"
                or "task-plan"
                in self.operation_cache.get(work, {}).get("output_scopes", {}).values()
            ):
                continue
            for scope in ("task-plan", "epic-plan"):
                if self.squad_package:
                    prefix = "task-plan" if scope == "task-plan" else "task-epic-plan"
                    assessor = f"{prefix}-assessment"
                    decision = f"{prefix}-decision"
                    self.require(
                        self.conditions[work],
                        self.logic.all(
                            self.routes.get((decision, "ready"), 0),
                            self.predicate(
                                assessor, "evaluator-applicability", equals="pass"
                            ),
                            self.predicate(
                                assessor, "evaluator-checkpoint-result", equals="pass"
                            ),
                            self.evidence_reaches(
                                assessor, decision, "evaluator-assessment"
                            ),
                        ),
                        "squad-plan-before-work",
                        work + ":" + scope,
                    )
                    continue
                ready = []
                for node, fields, _ in self.capabilities["plan-composition"]:
                    ready.append(
                        self.logic.all(
                            self.conditions[node],
                            self.equal(node, fields, "composition-scope", scope),
                            self.equal(node, fields, "composition-current", "pass"),
                            *(
                                self.equal(node, fields, name, 0)
                                for name in (
                                    "composition-unmet",
                                    "composition-unverified",
                                    "pending-local",
                                    "pending-low",
                                    "current-blockers",
                                    "pending-judgment",
                                )
                            ),
                            self.evidence_reaches(
                                node,
                                work,
                                fields.get("composition-basis", "composition-basis"),
                            ),
                        )
                    )
                self.require(
                    self.conditions[work],
                    self.logic.any(*ready),
                    "squad-plan-before-work",
                    work + ":" + scope,
                )

    def inspect_reentry(self):
        """Check retained gates against actual native target-and-later invalidation."""
        logic = self.logic
        positions = {node: index for index, node in enumerate(self.order)}
        gates = [
            (node, "final-assessment")
            for node, _, _ in self.capabilities["final-assessment"]
        ]
        gates += [
            (node, "current-composition")
            for node, _, _ in self.capabilities["current-composition"]
        ]
        gates += [(node, "approval") for node, _, _ in self.capabilities["approval"]]
        gates += [
            (node, "application-approval")
            for node, _, _ in self.capabilities["application-approval"]
        ]
        reentries = [
            (node, edge["to"], self.routes[(node, option)])
            for node, placement in self.nodes.items()
            for option, edge in placement.get("routes", {}).items()
            if edge["effect"] == "rework"
        ]
        for target in self.document.get("manual_rework", {}).get("allowed_targets", []):
            reentries += [
                (source, target, self.conditions[source])
                for source in self.nodes
                if self.forward_reaches(target, source)
            ]
        for source, target, selected in reentries:
            self.current_property = ("native-reentry-gate", source)
            suffix = {node for node in self.nodes if self.forward_reaches(target, node)}
            reset = {key for key in logic.indices if key[0] in suffix}
            for gate, meaning in gates:
                if positions[gate] >= positions[target] or not self.forward_reaches(
                    gate, target
                ):
                    continue
                changes = [
                    node
                    for node in suffix
                    if positions[node] > positions[gate]
                    and self.forward_reaches(node, source)
                    and self.effect(node) in {"work", "unknown"}
                    and not (
                        meaning == "approval"
                        and any(
                            node == application
                            for application, _, _ in self.capabilities[
                                "application-approval"
                            ]
                        )
                    )
                ]
                dirty = logic.any(
                    *(
                        logic.all(
                            selected,
                            self.conditions[gate],
                            self.conditions[node],
                            logic.unknown((node, "product-changing-effect"))
                            if self.effect(node) == "unknown"
                            else 1,
                        )
                        for node in changes
                    )
                )
                if not dirty:
                    continue
                retained = logic.project(dirty, reset)
                incoming = dict.fromkeys(self.nodes, 0)
                incoming[target] = retained
                renewals = {node for node, _, _ in self.capabilities[meaning]}
                for node in self.order:
                    condition = incoming[node]
                    if not condition:
                        continue
                    if node in renewals:
                        connected = logic.all(
                            *(self.evidence_reaches(work, node) for work in changes)
                        )
                        basis_proofs = []
                        for original in self.binding["obligations"].values():
                            if original["assessor"] != gate:
                                continue
                            applicable = []
                            for endpoint in original["producers"]:
                                producer, item = endpoint["node"], endpoint["item"]
                                specification = self.items.get((producer, item), {})
                                required = (
                                    1
                                    if specification.get("required")
                                    else (
                                        logic.all(
                                            *(
                                                self.predicate(
                                                    producer,
                                                    row["item"],
                                                    **{
                                                        key: value
                                                        for key, value in row.items()
                                                        if key != "item"
                                                    },
                                                )
                                                for row in specification[
                                                    "required_when"
                                                ]
                                            )
                                        )
                                        if specification.get("required_when")
                                        else int(
                                            endpoint
                                            in self.context.get(
                                                "required_endpoints", []
                                            )
                                        )
                                    )
                                )
                                applicable.append(
                                    logic.all(self.conditions[producer], required)
                                )
                            alternatives = []
                            for row in self.binding["obligations"].values():
                                if (
                                    row["assessor"] != node
                                    or row["source"] != original["source"]
                                ):
                                    continue
                                current = [
                                    endpoint
                                    for endpoint in row["producers"]
                                    if positions[endpoint["node"]] >= positions[target]
                                ]
                                alternatives.append(
                                    logic.all(
                                        logic.any(
                                            *(
                                                logic.all(
                                                    self.conditions[endpoint["node"]],
                                                    self.present(
                                                        endpoint["node"],
                                                        endpoint["item"],
                                                    ),
                                                )
                                                for endpoint in current
                                            )
                                        ),
                                        *(
                                            logic.any(
                                                logic.negate(
                                                    logic.all(
                                                        self.conditions[
                                                            endpoint["node"]
                                                        ],
                                                        self.present(
                                                            endpoint["node"],
                                                            endpoint["item"],
                                                        ),
                                                    )
                                                ),
                                                self.evidence_reaches(
                                                    endpoint["node"],
                                                    node,
                                                    endpoint["item"],
                                                ),
                                            )
                                            for endpoint in current
                                        ),
                                    )
                                )
                            basis_proofs.append(
                                logic.any(
                                    logic.negate(logic.any(*applicable)),
                                    logic.any(*alternatives),
                                )
                            )
                        current_basis = logic.all(*basis_proofs) if basis_proofs else 0
                        condition = logic.all(
                            condition, logic.negate(logic.any(connected, current_basis))
                        )
                        if not condition:
                            continue
                    placement = self.nodes[node]
                    if placement.get("terminal"):
                        self.require(
                            logic.all(condition, self.achieved),
                            0,
                            "native-reentry-retained-gate",
                            source,
                        )
                    if "next" in placement:
                        incoming[placement["next"]] = logic.any(
                            incoming[placement["next"]], condition
                        )
                    for option, edge in placement.get("routes", {}).items():
                        if edge["effect"] == "advance":
                            advanced = logic.all(
                                condition, self.routes.get((node, option), 0)
                            )
                            incoming[edge["to"]] = logic.any(
                                incoming[edge["to"]], advanced
                            )

    def inspect_review_recovery(self):
        if self.binding["family"] not in {
            "task",
            "goal",
            "validation",
        } and not self.context.get("review_required"):
            return
        excluded = set(self.context.get("review", {}).get("excluded_recovery", []))
        for review, fields, _ in self.capabilities["review-control"]:
            states = self.items.get(
                (review, fields.get("review-operation", "review-operation")), {}
            ).get("choices", [])
            if not {"incomplete", "failed"} & set(states):
                continue
            available = set(self.operation_cache[review].get("review_recovery", []))
            for node, contract in self.operation_cache.items():
                if self.forward_reaches(review, node):
                    available.update(contract.get("review_recovery", []))
                    available.update(contract.get("user_directions", {}).values())
            for required in {
                "same-operation-recovery",
                "review-route-change",
            } - excluded:
                if required not in available:
                    self.issues.append(
                        issue(
                            "not-established",
                            "selected-review-recovery",
                            review,
                            capability=required,
                        )
                    )

    def inspect_obligations(self):
        for identifier, obligation in self.binding["obligations"].items():
            self.current_property = ("original-obligation-evidence", identifier)
            assessor = obligation["assessor"]
            hosted = (identifier, assessor, obligation["decision"]) in {
                ("review-evidence", "task-current-issues", "task-issues-decision"),
                ("validation-review", "epic-current-issues", "epic-issues-decision"),
            } and self.handler_operation(assessor)
            handler_assessor = (
                self.handler_validation
                and assessor is not None
                and self.binding["nodes"][assessor]["role"] == "evaluator"
                and self.effect(assessor) == "assessment"
                and self.handler_operation(assessor)
            )
            if (
                not hosted
                and not handler_assessor
                and (
                    assessor is None
                    or not any(
                        assessor == row[0]
                        for kind, values in self.capabilities.items()
                        if "assessment" in kind
                        or (
                            kind == "current-composition"
                            and self.binding["entrypoints"] == ["epic-squad"]
                        )
                        for row in values
                    )
                )
            ):
                self.issues.append(
                    issue("not-established", "original-obligation-assessor", identifier)
                )
                continue
            for endpoint in obligation["producers"] + obligation["evidence"]:
                if (endpoint["node"], endpoint["item"]) not in self.items:
                    self.issues.append(
                        issue(
                            "incompatible",
                            "original-obligation-endpoint",
                            identifier,
                            endpoint=endpoint,
                        )
                    )
            if identifier in self.context.get("required_obligations", []):
                applicable = self.conditions[assessor]
                if self.handler_validation and identifier in {
                    "validation-integration",
                    "validation-review",
                }:
                    applicable = self.logic.any(
                        applicable,
                        self.routes.get(
                            ("epic-scope-decision", "record-only-closeout"), 0
                        ),
                    )
                self.require(
                    self.achieved,
                    applicable,
                    "due-original-assessment-path",
                    identifier,
                )
            decision = obligation["decision"]
            if self.definitions[decision]["type"] != "decision":
                self.issues.append(
                    issue("incompatible", "original-obligation-decision", identifier)
                )
            for endpoint in obligation["producers"]:
                producer = endpoint["node"]
                item = self.items.get((producer, endpoint["item"]), {})
                applicable = self.conditions[assessor]
                if not item.get("required"):
                    when = item.get("required_when", [])
                    if when:
                        applicable = self.logic.all(
                            applicable,
                            self.logic.all(
                                *(
                                    self.predicate(
                                        producer,
                                        condition["item"],
                                        **{
                                            key: value
                                            for key, value in condition.items()
                                            if key != "item"
                                        },
                                    )
                                    for condition in when
                                )
                            ),
                        )
                    elif endpoint not in self.context.get("required_endpoints", []):
                        continue
                self.require(
                    self.logic.all(self.conditions[producer], applicable),
                    self.evidence_reaches(producer, assessor, endpoint["item"]),
                    "original-producer-evidence",
                    identifier,
                )
            required_producers = [
                endpoint
                for endpoint in obligation["producers"]
                if self.items.get((endpoint["node"], endpoint["item"]), {}).get(
                    "required"
                )
                or endpoint in self.context.get("required_endpoints", [])
            ]
            if required_producers:
                self.require(
                    self.logic.all(self.conditions[assessor], self.achieved),
                    self.logic.any(
                        *(
                            self.logic.all(
                                self.conditions[endpoint["node"]],
                                self.present(endpoint["node"], endpoint["item"]),
                            )
                            for endpoint in required_producers
                        )
                    ),
                    "applicable-original-producer",
                    identifier,
                )
            consuming = [
                candidate
                for candidate in self.nodes
                if self.definitions[candidate]["type"] == "decision"
                and any(
                    row["node"] == assessor and row.get("required", True)
                    for row in self.nodes[candidate].get("evidence_from", [])
                )
            ]
            if self.handler_validation and handler_assessor:
                # These ordinary issued reports traverse the registered faithful
                # CO relays declared by the approved Validation placements.
                consuming.append(decision)
            # A declared outgoing checkpoint may first check operational status;
            # the semantic result may be consumed by the following Decision.
            reachable, pending = set(), [decision]
            while pending:
                current = pending.pop()
                if current in reachable:
                    continue
                reachable.add(current)
                if self.effect(current) in {"control", "evidence"}:
                    pending.extend(self.forward[current])
            fields = (
                [row["item"] for row in obligation["evidence"]]
                if hosted or handler_assessor
                else [None]
            )
            projection = (
                {
                    "validation-integration": (
                        "epic-first-view-basis",
                        "first-view-route",
                    ),
                    "validation-closeout-assessment": (
                        "epic-project-review",
                        "project-state",
                    ),
                }.get(identifier)
                if handler_assessor
                else None
            )
            interpreted = 0
            if projection is not None:
                relay, choice = projection
                if (
                    self.handler_operation(relay)
                    and self.handler_operation(decision)
                    and any(
                        row["node"] == relay
                        and row.get("required", True)
                        and choice in row.get("items", [])
                        for row in self.nodes[decision].get("evidence_from", [])
                    )
                ):
                    interpreted = self.logic.all(
                        self.conditions[decision],
                        self.present(relay, choice),
                        self.logic.any(
                            *(
                                self.evidence_reaches(assessor, relay, field)
                                for field in fields
                            )
                        ),
                    )
            self.require(
                self.logic.all(self.conditions[assessor], self.achieved),
                self.logic.any(
                    interpreted,
                    *(
                        self.evidence_reaches(assessor, node, field)
                        for node in consuming
                        if node in reachable
                        for field in fields
                    ),
                ),
                "assessment-decision-evidence",
                identifier,
            )

    def squad_not_required_proof(self, namespace):
        basis = f"{namespace}-review-basis"
        decision = f"{namespace}-review-route"
        proof = f"{namespace}-review-not-required"
        issues = f"{namespace}-current-issues"
        receipt = "policy-not-required"
        fields = {
            "original-evidence",
            "review-route",
            "review-authority" if namespace == "task" else "review-admission-current",
        }
        if (
            not self.handler_operation(proof)
            or self.nodes[decision]["routes"].get("not-required")
            != {"to": proof, "effect": "advance"}
            or self.nodes[proof].get("next") != issues
            or not any(
                row["node"] == basis
                and row.get("required", True)
                and fields <= set(row.get("items", []))
                for row in self.nodes[proof].get("evidence_from", [])
            )
            or not any(
                row["node"] == proof and receipt in row.get("items", [])
                for row in self.nodes[issues].get("evidence_from", [])
            )
        ):
            return 0
        return self.logic.all(
            self.routes.get((decision, "not-required"), 0),
            self.predicate(basis, "review-route", equals="not-required"),
            self.predicate(basis, "review-admission-current", equals="pass")
            if namespace == "epic"
            else 1,
            self.conditions.get(proof, 0),
            self.present(proof, receipt),
        )

    def inspect_review(self, condition, location):
        if self.binding["family"] not in {
            "task",
            "goal",
            "validation",
        } and not self.context.get("review_required"):
            return
        route = self.context.get("review", {}).get("route")
        if route == "not-required" and self.squad_package:
            logic = self.logic
            namespace = "task" if self.handler_goal else "epic"
            issues = f"{namespace}-current-issues"
            first_view = f"{namespace}-first-view-basis"
            producers = (
                ("task-result-assessment", "task-epic-contribution")
                if self.handler_goal
                else ("epic-integration-assessment",)
            )
            decision = f"{namespace}-review-route"
            basis = f"{namespace}-review-basis"
            proof = self.squad_not_required_proof(namespace)
            offered = logic.all(
                self.conditions[decision],
                self.predicate(decision, "@option", equals="not-required"),
                self.predicate(basis, "review-route", equals="not-required"),
                self.predicate(basis, "review-admission-current", equals="pass")
                if self.handler_validation
                else 1,
            )
            # Record-only closeout can bypass integration, but it cannot qualify
            # an incomplete policy branch when integration is due.
            self.require(offered, proof, "squad-policy-receipt", decision)
            valid = logic.all(
                proof,
                *(
                    logic.all(
                        any(
                            row["node"] == producer
                            and row.get("required", True)
                            and "original-evidence" in row.get("items", [])
                            for row in self.nodes[first_view].get("evidence_from", [])
                        ),
                        self.evidence_reaches(
                            producer, first_view, "original-evidence"
                        ),
                    )
                    for producer in producers
                ),
                self.evidence_reaches(first_view, issues, "original-evidence"),
            )
            if self.handler_validation:
                valid = logic.any(
                    valid,
                    self.routes.get(("epic-scope-decision", "record-only-closeout"), 0),
                )
            self.require(
                condition,
                valid,
                "squad-collaboration-without-additional-review",
                location,
            )
            return
        if route == "not-required" and self.binding["entrypoints"] == ["epic-squad"]:
            valid = self.logic.any(
                *(
                    self.logic.all(
                        self.conditions[node],
                        self.equal(node, fields, "composition-current", "pass"),
                    )
                    for node, fields, _ in self.capabilities["current-composition"]
                )
            )
            self.require(
                condition,
                valid,
                "squad-collaboration-without-additional-review",
                location,
            )
            return
        if route is not None and route not in {
            "herdr",
            "mulgae",
            "subagent-review",
            "waived",
        }:
            self.issues.append(
                issue("incompatible", "selected-review-route", location, route=route)
            )
        if self.handler_validation:
            self.require(
                condition,
                self.logic.any(
                    self.routes.get(("epic-scope-decision", "record-only-closeout"), 0),
                    self.routes.get(("epic-issues-decision", "closeout"), 0),
                ),
                "handler-validation-selected-review",
                location,
            )
            return
        valid = []
        for node, fields, _ in self.capabilities["review-control"]:
            eq = lambda key, value, node=node, fields=fields: self.equal(
                node, fields, key, value
            )
            ordinal = fields.get("assessment-ordinal", "assessment-ordinal")
            completed = self.logic.any(
                eq("review-operation", "complete"), eq("review-operation", "waived")
            )
            mode = self.logic.any(
                self.logic.all(
                    self.predicate(node, ordinal, at_least=1),
                    self.predicate(node, ordinal, at_most=3),
                    eq("assessment-kind", "work-unit"),
                    eq("review-mode", "remediation-eligible"),
                ),
                self.logic.all(
                    self.predicate(node, ordinal, at_least=4),
                    eq("assessment-kind", "remediation-confirmation"),
                    eq("review-mode", "confirmation-only"),
                ),
            )
            native = self.logic.all(
                self.conditions[node],
                completed,
                mode,
                eq("assessment-ordinal-continuity", "pass"),
            )
            if self.binding["family"] == "goal":
                substitute = self.logic.all(
                    eq("goal-kind", "epic-closeout"),
                    eq("review-evidence-kind", "validated-closeout"),
                )
                valid.append(self.logic.any(native, substitute))
            else:
                valid.append(native)
        self.require(
            condition, self.logic.any(*valid), "selected-review-control", location
        )
        routing = []
        for node, fields, _ in self.capabilities["review-routing"]:
            if (
                node,
                fields.get("route-binding-result", "route-binding-result"),
            ) in self.items:
                proof = self.equal(node, fields, "route-binding-result", "pass")
            else:
                planned = self.logic.all(
                    self.equal(
                        node, fields, "route-authorization-basis", "approved-plan"
                    ),
                    self.equal(
                        node, fields, "prior-review-operation", "not-applicable"
                    ),
                    self.equal(node, fields, "prior-review-route", "not-applicable"),
                    self.equal(
                        node, fields, "prior-route-change-readiness", "not-applicable"
                    ),
                )
                continued = self.logic.all(
                    self.predicate(
                        node,
                        fields.get(
                            "route-authorization-basis", "route-authorization-basis"
                        ),
                        not_equals="approved-plan",
                    ),
                    self.equal(node, fields, "route-direction-continuity", "pass"),
                )
                proof = self.logic.any(planned, continued)
            if self.binding["family"] == "goal":
                proof = self.logic.any(
                    proof,
                    self.logic.all(
                        self.equal(node, fields, "goal-kind", "epic-closeout"),
                        self.equal(
                            node, fields, "review-evidence-kind", "validated-closeout"
                        ),
                    ),
                )
            routing.append(self.logic.all(self.conditions[node], proof))
        self.require(
            condition,
            self.logic.any(*routing),
            "review-route-result-continuity",
            location,
        )
        for node, fields, _ in self.capabilities["review-control"]:
            ordinal = fields.get("assessment-ordinal", "assessment-ordinal")
            extra = self.logic.all(
                condition,
                self.conditions[node],
                self.predicate(node, ordinal, at_least=5),
            )
            if (
                node,
                fields.get("review-evidence-kind", "review-evidence-kind"),
            ) in self.items:
                extra = self.logic.all(
                    extra,
                    self.equal(node, fields, "review-evidence-kind", "native-review"),
                )
            authority = fields.get(
                "extra-assessment-authority-reference",
                "extra-assessment-authority-reference",
            )
            if (node, authority) in self.items:
                self.require(
                    extra,
                    self.predicate(node, authority, non_empty=True),
                    "extra-confirmation-authority",
                    node,
                )
            elif extra:
                alternatives = []
                for routing_node, aliases, _ in self.capabilities["review-routing"]:
                    field = aliases.get(
                        "extra-assessment-authority-reference",
                        "extra-assessment-authority-reference",
                    )
                    if (routing_node, field) in self.items:
                        alternatives.append(
                            self.logic.all(
                                self.conditions[routing_node],
                                self.predicate(routing_node, field, non_empty=True),
                            )
                        )
                self.require(
                    extra,
                    self.logic.any(*alternatives),
                    "extra-confirmation-authority",
                    node,
                )

    def inspect_acceptance(self):
        family = self.binding["family"]
        if family not in {"goal", "validation"}:
            return
        logic = self.logic
        meaning = "goal_kind" if family == "goal" else "workflow_owner"
        for node, fields, _ in self.capabilities["approval"]:
            accepted = logic.any(
                *(
                    self.approval_route(node, option)
                    for option in ["approved", "delegated"]
                )
            )
            eligible = []
            for source, contract in self.operation_cache.items():
                for field, discriminator in contract.get("discriminators", {}).items():
                    if discriminator != meaning:
                        continue
                    expected = self.context.get(meaning)
                    value = (
                        self.predicate(source, field, equals=expected)
                        if expected is not None
                        else 1
                    )
                    policy = (
                        self.predicate(source, field, not_equals="epic-closeout")
                        if family == "goal"
                        else self.predicate(source, field, equals="epic-squad")
                        if self.squad_package
                        else logic.any(
                            self.predicate(source, field, equals="epic-handler"),
                            self.predicate(source, field, equals="epic-squad")
                            if self.binding["entrypoints"] == ["epic-squad"]
                            else 0,
                        )
                    )
                    eligible.append(
                        logic.all(
                            value, policy, self.evidence_reaches(source, node, field)
                        )
                    )
            # Native outcome identity, never a terminal or option spelling, owns
            # the stopped boundary. A new later assessment replaces old mappings.
            stopped = logic.any(
                *(
                    self.conditions[source]
                    for source, contract in self.operation_cache.items()
                    if contract.get("acceptance_policy") == "user-only-boundary"
                    and self.forward_reaches(source, node)
                )
            )
            not_stopped = logic.negate(stopped)
            candidates = []
            for record, aliases, _ in self.capabilities["acceptance"]:
                user = self.equal(record, aliases, "acceptance-source", "user")
                delegation = self.equal(
                    record, aliases, "acceptance-source", "epic-delegation"
                )
                candidates.append(
                    logic.all(
                        self.evidence_reaches(
                            record,
                            node,
                            aliases.get("acceptance-source", "acceptance-source"),
                        ),
                        logic.any(
                            user,
                            logic.all(delegation, logic.any(*eligible), not_stopped),
                        ),
                    )
                )
            self.require(
                accepted, logic.any(*candidates), "acceptance-provenance", node
            )

    def unchanged_between(self, start, end, *, exclude=()):
        valid = 1
        for node in self.order[self.order.index(start) + 1 : self.order.index(end)]:
            if node not in exclude and self.effect(node) in {"work", "unknown"}:
                harmless = (
                    self.logic.unknown((node, "harmless-effect"))
                    if self.effect(node) == "unknown"
                    else 0
                )
                valid = self.logic.all(
                    valid,
                    self.logic.any(self.logic.negate(self.conditions[node]), harmless),
                )
        return valid

    def inspect_application(self):
        logic = self.logic
        approvals = [
            (node, self.approval_route(node, "approved"))
            for node, _, _ in self.capabilities["approval"]
        ]
        for application, fields, _ in self.capabilities["application-approval"]:
            current_approval = logic.any(
                *(
                    logic.all(condition, self.unchanged_between(node, application))
                    for node, condition in approvals
                    if self.order.index(node) < self.order.index(application)
                )
            )
            self.require(
                self.conditions[application],
                current_approval,
                "exact-approval-before-current-application",
                application,
            )
            result = self.equal(
                application, fields, "application-approval-result", "pass"
            )
            for node, _, _ in self.capabilities["final-assessment"]:
                if self.order.index(node) > self.order.index(application):
                    # A later renewed approval and application can supersede this
                    # application, but an Evaluator alone cannot renew approved bytes.
                    alternatives = [
                        logic.all(result, self.unchanged_between(application, node))
                    ]
                    for later, later_fields, _ in self.capabilities[
                        "application-approval"
                    ]:
                        if (
                            self.order.index(application)
                            < self.order.index(later)
                            < self.order.index(node)
                        ):
                            alternatives.append(
                                logic.all(
                                    self.conditions[later],
                                    self.equal(
                                        later,
                                        later_fields,
                                        "application-approval-result",
                                        "pass",
                                    ),
                                    self.unchanged_between(later, node),
                                )
                            )
                    self.require(
                        logic.all(self.conditions[node], self.conditions[application]),
                        logic.any(*alternatives),
                        "current-application-verification",
                        node,
                    )

    def inspect_finalization(self):
        if self.binding["family"] not in {"task", "goal", "validation"}:
            return
        if self.handler_validation:
            return
        logic = self.logic
        for terminal, placement in self.nodes.items():
            if not placement.get("terminal"):
                continue
            achieved = logic.any(
                *(
                    condition
                    for (_, _, outcome), condition in self.last_goals[terminal].items()
                    if outcome == "achieved"
                )
            )
            approvals = []
            for approval, _, _ in self.capabilities["approval"]:
                accepted = logic.any(
                    *(
                        self.approval_route(approval, option)
                        for option in (
                            ("approved",)
                            if self.binding["family"] == "task"
                            else ("approved", "delegated")
                        )
                    )
                )
                if self.order.index(approval) >= self.order.index(terminal):
                    continue
                for node in self.order[self.order.index(approval) + 1 :]:
                    if self.effect(node) in {"work", "unknown"}:
                        accepted = logic.all(
                            accepted,
                            logic.any(
                                logic.negate(self.conditions[node]),
                                logic.unknown((node, "harmless-effect"))
                                if self.effect(node) == "unknown"
                                else 0,
                            ),
                        )
                approvals.append(accepted)
            self.require(
                achieved, logic.any(*approvals), "current-final-acceptance", terminal
            )

    def inspect_handler_validation(self):
        scope = "epic-goal-basis"
        expected = {
            scope,
            "epic-goal-assessment",
            "epic-goal-proof-decision",
            "epic-goal-commit-proof",
            "epic-goal-outcome",
            "epic-completed",
            "epic-not-achieved",
            "epic-superseded",
        }
        if (
            self.document.get("manual_rework", {}).get("allowed_targets") != [scope]
            or {node for node in self.nodes if self.forward_reaches(scope, node)}
            != expected
            or any(
                edge.get("effect") == "rework" and edge.get("to") not in expected
                for node in expected
                for edge in self.nodes[node].get("routes", {}).values()
            )
            or any(not self.handler_operation(node) for node in self.nodes)
        ):
            self.issues.append(
                issue("incompatible", "handler-validation-operation-boundary", scope)
            )
        for node, option in (
            ("epic-master-decision", "accepted"),
            ("epic-record-decision", "current"),
            ("epic-postcommit-decision", "applicable"),
            ("epic-goal-proof-decision", "verify-achieved"),
        ):
            self.require(
                self.achieved,
                self.routes.get((node, option), 0),
                "handler-validation-achieved-gate",
                node,
            )

    def forward_reaches(self, start, target):
        visited, pending = set(), [start]
        while pending:
            node = pending.pop()
            if node == target:
                return True
            if node not in visited:
                visited.add(node)
                pending.extend(self.forward[node])
        return False

    def inspect_confirmation_scope(self):
        logic = self.logic
        for review, fields, _ in self.capabilities["review-control"]:
            exhausted = self.equal(review, fields, "review-mode", "confirmation-only")
            local = 0
            local_field = fields.get(
                "local-correction-eligibility", "local-correction-eligibility"
            )
            item = self.items.get((review, local_field), {})
            if (
                item.get("operation_id") == "aquarium-local-correction-eligibility"
                and item.get("operation_digest")
                == "sha256:c5d1ce604e86d6768f498be4618d6d30935d0b3134ab5290ebbcd0ac82f11c13"
            ):
                local = self.predicate(review, local_field, equals="pass")

            def fresh_before(destination, review=review):
                return logic.any(
                    *(
                        self.routes.get((node, option), 0)
                        for node, contract in self.operation_cache.items()
                        if self.forward_reaches(review, node)
                        and self.order.index(node) <= self.order.index(destination)
                        for option, meaning in contract.get(
                            "user_directions", {}
                        ).items()
                        if meaning == "product-correction"
                    )
                )

            for node in self.nodes:
                if self.effect(node) in {"work", "unknown"} and self.forward_reaches(
                    review, node
                ):
                    owned = 0
                    if self.operation_cache[node].get("owned_correction"):
                        owned = logic.any(
                            local,
                            self.predicate(
                                node,
                                "coverage-relationship",
                                not_equals="review-predates-local-correction",
                            ),
                        )
                    permitted = logic.any(fresh_before(node), owned)
                    if (
                        review == "task-current-issues"
                        and node == "task-correct"
                        and self.handler_operation(review)
                    ):
                        permitted = logic.any(
                            permitted,
                            self.predicate(
                                review, "fresh-product-direction", equals="pass"
                            ),
                        )
                    applicable = self.logic.all(
                        self.conditions[node],
                        self.conditions[review],
                        exhausted,
                        self.achieved
                        if self.operation_cache[node].get("owned_correction")
                        else 1,
                    )
                    self.require(
                        applicable,
                        permitted,
                        "fresh-direction-after-confirmation",
                        node,
                    )
                for option, edge in self.nodes[node].get("routes", {}).items():
                    if edge["effect"] != "rework" or not self.forward_reaches(
                        review, node
                    ):
                        continue
                    # Ordinary declared goal/evidence/approval rework retains its
                    # original scope. This check concerns review-driven product
                    # remediation, identified through selected review-mode evidence.
                    mode_item = fields.get("review-mode", "review-mode")
                    review_driven = any(
                        row["node"] == review
                        and ("items" not in row or mode_item in row["items"])
                        for row in self.nodes[node].get("evidence_from", [])
                    )
                    final_sources = {
                        source for source, _, _ in self.capabilities["final-assessment"]
                    }
                    if any(
                        guard["evidence"]["node"] in final_sources
                        for choice in self.definitions[node].get("options", [])
                        for guard in choice.get("guards", [])
                    ):
                        review_driven = False
                    if not review_driven:
                        continue
                    direction = (
                        self.operation_cache[node]
                        .get("user_directions", {})
                        .get(option)
                    )
                    if direction in {
                        "same-operation-recovery",
                        "review-route-change",
                        "new-review-authority",
                    }:
                        continue
                    replayed_work = [
                        work
                        for work in self.nodes
                        if self.effect(work) in {"work", "unknown"}
                        and self.forward_reaches(edge["to"], work)
                        and self.forward_reaches(work, node)
                    ]
                    if replayed_work:
                        owned = all(
                            self.operation_cache[work].get("owned_correction")
                            for work in replayed_work
                        )
                        if owned:
                            # Native rework invalidates the verifier suffix. Its
                            # next attempt must establish whole-set authority
                            # again; prior attempt values cannot authorize it.
                            continue
                        owned_basis = (
                            logic.any(
                                local,
                                *(
                                    self.predicate(
                                        work,
                                        "coverage-relationship",
                                        not_equals="review-predates-local-correction",
                                    )
                                    for work in replayed_work
                                ),
                            )
                            if owned
                            else 0
                        )
                        permitted = logic.any(fresh_before(node), owned_basis)
                        self.require(
                            logic.all(self.routes[(node, option)], exhausted),
                            permitted,
                            "fresh-direction-before-product-rework",
                            node + "." + option,
                        )

    def inspect_bootstrap(self):
        for node, fields, _ in self.capabilities["suitability-bootstrap"]:
            if node != self.document["graph"]["entry"]:
                self.issues.append(issue("incompatible", "initial-bootstrap", node))
            passed = self.logic.all(
                self.conditions[node],
                *(
                    self.equal(node, fields, key, value)
                    for key, value in [
                        ("suitability-verdict", "pass"),
                        ("suitability-unmet", 0),
                        ("suitability-unverified", 0),
                        ("suitability-current", "pass"),
                    ]
                ),
            )
            for work in self.nodes:
                if self.effect(work) in {"work", "unknown"}:
                    self.require(
                        self.conditions[work], passed, "suitability-before-work", work
                    )

    def execution_frontier(self):
        """Find first product work, or assessment work for Validation."""
        before = dict.fromkeys(self.nodes, 0)
        before[self.document["graph"]["entry"]] = 1
        frontier, unknown = [], []
        for node in self.order:
            self.current_property = ("first-work-frontier", node)
            active = self.logic.all(before[node], self.conditions[node])
            contract = self.operation_cache[node]
            plan = "task-plan" in contract.get("output_scopes", {}).values()
            effect = self.effect(node)
            product = (effect == "work" and not plan) or (
                self.binding["family"] == "validation" and effect == "assessment"
            )
            if active and product:
                frontier.append(node)
            if active and effect == "unknown":
                unknown.append(node)
            remaining = (
                self.logic.all(before[node], self.logic.negate(self.conditions[node]))
                if product
                else before[node]
            )
            placement = self.nodes[node]
            if placement.get("next"):
                target = placement["next"]
                before[target] = self.logic.any(before[target], remaining)
            for option, edge in placement.get("routes", {}).items():
                if edge["effect"] == "advance":
                    before[edge["to"]] = self.logic.any(
                        before[edge["to"]],
                        self.logic.all(remaining, self.routes.get((node, option), 0)),
                    )
        after = []
        for node in self.nodes:
            self.current_property = ("after-first-work", node)
            if any(
                (first == node or self.forward_reaches(first, node))
                and self.logic.all(self.conditions[first], self.conditions[node])
                for first in frontier
            ):
                after.append(node)
        return {
            "first_work": frontier,
            "unknown_before_work": unknown,
            "after_first_work": after,
        }

    def result(self):
        status = (
            "incompatible"
            if any(row["status"] == "incompatible" for row in self.issues)
            else "not-established"
            if self.issues
            else "compatible"
        )
        return {
            "status": status,
            "issues": self.issues,
            "analysis": {
                "placements": len(self.nodes),
                "symbolic_nodes": len(self.logic.nodes),
            },
            "limits": [
                "Native validity is a separate exact-source check.",
                "Faithfully recorded caller evidence is assumed; declarations authenticate no agent or approval.",
                "Runtime evidence, independent suitability and remaining authority stay due.",
            ],
        }


def qualify_pair(
    base,
    group,
    binding,
    *,
    normalized_pair,
    context,
    signatures,
    operation_contracts,
    verified_operation_contracts,
    node_budget,
):
    try:
        validate_definition(binding)
        if not isinstance(base, dict) or not isinstance(group, dict):
            raise BundleError(
                "incompatible", "Qualification requires the Base and Group"
            )
        check_pair_interface(*(normalized_pair or (base, group)))
        checker = PairQualification(
            base,
            group,
            binding,
            context or {},
            signatures,
            operation_contracts,
            verified_operation_contracts or {},
            node_budget,
        )
        checker.inspect()
        return {
            "status": "compatible",
            "issues": [],
            "analysis": {"live_trace_states": checker.states},
            "obligations": checker.obligations,
            "operations": checker.operations,
        }
    except AnalysisLimit as error:
        status, property_name, location = (
            "not-established",
            "analysis-resource",
            str(error),
        )
    except BundleError as error:
        status = error.code
        property_name = error.details.get("property", "pair-interface")
        location = error.details.get("location", str(error))
    except (DefinitionError, KeyError, TypeError, ValueError) as error:
        status, property_name, location = "incompatible", "pair-shape", str(error)
    return {"status": status, "issues": [issue(status, property_name, location)]}


def local_settlement_rework_allowed(candidate, carried, settled_ordinals, authority):
    """Check a Coordinator's exact live basis, independently of the native choice."""
    if (
        not isinstance(candidate, str)
        or not candidate
        or type(carried) is not int
        or not 0 <= carried <= 4
        or not isinstance(settled_ordinals, (tuple, list))
        or any(type(ordinal) is not int for ordinal in settled_ordinals)
        or list(settled_ordinals)
        != list(range(carried + 1, carried + 1 + len(settled_ordinals)))
        or carried + len(settled_ordinals) > 4
        or not isinstance(authority, dict)
        or authority.get("candidate") != candidate
        or authority.get("settled_ordinals") != list(settled_ordinals)
        or authority.get("carried") != carried
        or authority.get("history_current") is not True
        or authority.get("consumed") is not False
        or not authority.get("reference")
    ):
        return False
    if carried + len(settled_ordinals) == 4:
        return (
            authority.get("kind") == "one-shot"
            and authority.get("scope_current") is True
        )
    return (
        authority.get("kind") in {"initial", "one-shot"}
        and authority.get("scope_current") is True
    )


class PairQualification:
    """Prove closed declarations and live evidence across the two native scopes."""

    def __init__(
        self, base, group, binding, context, signatures, contracts, verified, budget
    ):
        self.documents = {"base": base, "group": group}
        self.binding = binding
        self.context = context
        self.declarations = {
            (part, name): declaration
            for part, nodes in binding["nodes"].items()
            for name, declaration in nodes.items()
        }
        self.signatures = capability_signatures(3)
        from adaptive_suitability import bootstrap_contracts

        self.trusted_contracts = {
            **load_operation_contracts(3),
            **bootstrap_contracts(),
        }
        self.contracts = dict(self.trusted_contracts)
        self.verified = verified
        self.budget = budget
        self.states = 0
        self.operations = {}
        self.obligations = []
        self.capabilities = defaultdict(list)
        self.placements = {}
        self.definitions = {}
        self.items = {}
        self.relay_outputs = {}
        self.options = {}
        self.edges = {}
        self.guards = {}
        self.domains = defaultdict(list)
        self.obligation_inputs = defaultdict(set)
        self.managed_reviews = {}
        self.settlement_routes = {}
        self.port_specs = {
            "plan": {row["id"]: row for row in group["plan_inputs"]},
            "execution_result": {
                row["id"]: row for row in base["execution_group"]["result_items"]
            },
        }
        for supplied in (signatures or {}, binding.get("capability_definitions", {})):
            self.merge(self.signatures, supplied, "capability-contract-conflict")
        for supplied in (
            contracts or {},
            binding.get("semantic_contracts", {}),
            verified,
        ):
            self.merge(self.contracts, supplied, "operation-contract-conflict")

    @staticmethod
    def require(condition, name, where, status="incompatible"):
        if not condition:
            raise BundleError(
                status, f"{name}: {where}", {"property": name, "location": where}
            )

    def merge(self, registry, supplied, name):
        for key, value in supplied.items():
            self.require(key not in registry or registry[key] == value, name, key)
            registry[key] = value

    def index(self):
        for part, document in self.documents.items():
            for row in document["graph"]["nodes"]:
                key = part, row["id"]
                self.require(key not in self.placements, "placement-identity", key)
                definition = document["node_definitions"][row["use"]]
                self.placements[key] = row
                self.definitions[key] = definition
                items = definition.get("items", [])
                self.items[key] = {item["id"]: item for item in items}
                self.require(len(self.items[key]) == len(items), "item-identity", key)
                digest = sha256(canonical_json(definition))
                contract = self.contracts.get(digest, {})
                relays = self.items[key].keys() & set(contract.get("relay_outputs", []))
                if relays and (
                    digest in self.trusted_contracts
                    or digest in self.verified
                    or derived_pair_contract(
                        definition, contract, self.trusted_contracts
                    )
                ):
                    self.relay_outputs[key] = relays
                options = definition.get("options", [])
                self.options[key] = {option["id"]: option for option in options}
                routes = row.get("routes", {})
                if definition["type"] == "decision":
                    self.require(
                        routes.keys() == self.options[key].keys()
                        and len(self.options[key]) == len(options)
                        and "next" not in row
                        and "terminal" not in row,
                        "decision-wiring",
                        key,
                    )
                    self.edges[key] = routes
                else:
                    self.require(
                        definition["type"] == "action"
                        and not routes
                        and (("next" in row) != (row.get("terminal") is True)),
                        "action-wiring",
                        key,
                    )
                    self.edges[key] = (
                        {"advance": {"effect": "advance", "to": row["next"]}}
                        if "next" in row
                        else {}
                    )
        self.require(
            self.placements.keys() == self.declarations.keys(),
            "placement-coverage",
            "pair",
        )

    def spec(self, key):
        if key[0] == "local":
            item = self.items.get(key[1:3], {}).get(key[3])
        else:
            item = self.port_specs.get(key[0], {}).get(key[1])
        self.require(item is not None, "missing-evidence-endpoint", key)
        return item

    def selected(self, consumer, endpoint, *, required):
        scope = endpoint[0]
        if (scope == "local" and endpoint[1] != consumer[0]) or (
            scope != "local"
            and (consumer[0], scope)
            not in {("base", "execution_result"), ("group", "plan")}
        ):
            return False
        for ref in self.placements[consumer].get("evidence_from", []):
            if ref["scope"] != endpoint[0] or (
                required and not ref.get("required", True)
            ):
                continue
            if endpoint[0] == "local" and ref["node"] != endpoint[2]:
                continue
            if endpoint[-1] in ref.get("items", []) or (
                not required and "items" not in ref and endpoint[0] == "local"
            ):
                return True
        return False

    def evidence_chain(self, consumer, endpoint, live=None):
        """Trace an exact item through required evidence interfaces in one scope."""
        visited, pending = set(), [consumer]
        while pending:
            key = pending.pop()
            if key in visited:
                continue
            visited.add(key)
            if self.selected(key, endpoint, required=True) and (
                live is None
                or endpoint[0] != "local"
                or live.get(endpoint[1:3], "skipped") != "skipped"
            ):
                return True
            for ref in self.placements[key].get("evidence_from", []):
                if ref["scope"] != "local" or not ref.get("required", True):
                    continue
                source = key[0], ref["node"]
                relays = self.relay_outputs.get(source, set())
                if relays.intersection(ref.get("items", relays)) and (
                    live is None or live.get(source, "skipped") != "skipped"
                ):
                    pending.append(source)
        return False

    def obligation_evidence_reaches(self, name, consumer, endpoint, live=None):
        if self.evidence_chain(consumer, endpoint, live):
            return True
        assessor = self.binding["obligations"][name]["assessor"]
        if assessor is None:
            return False
        key = assessor["document"], assessor["node"]
        # Evidence can also support a selected assessment output. The original
        # value reaches the Evaluator, and the Decision consumes the assessment.
        return (
            self.declarations.get(key, {}).get("role") == "evaluator"
            and self.evidence_chain(key, endpoint, live)
            and any(
                self.evidence_chain(consumer, ("local", *key, item), live)
                for item in self.items[key]
            )
        )

    def inspect_obligation(self, name, *, criterion=True):
        obligation = self.binding["obligations"][name]
        decision = obligation["decision"]
        consumer = decision["document"], decision["node"]
        self.require(
            self.definitions.get(consumer, {}).get("type") == "decision",
            "obligation-consumer",
            name,
        )
        producers, evidence = (
            {scoped_endpoint(consumer[0], endpoint) for endpoint in obligation[field]}
            for field in ("producers", "evidence")
        )
        for endpoint in producers | evidence:
            self.spec(endpoint)
            self.require(
                self.obligation_evidence_reaches(name, consumer, endpoint),
                "obligation-evidence",
                (name, consumer, endpoint),
            )
        for endpoint in evidence:
            self.require(
                endpoint in producers
                or (
                    endpoint[0] == "local"
                    and any(
                        self.evidence_chain(endpoint[1:3], producer)
                        for producer in producers
                    )
                ),
                "obligation-producer",
                (name, endpoint),
            )
        assessor = obligation["assessor"]
        if assessor is not None:
            key = assessor["document"], assessor["node"]
            connected = [
                ("local", *key, item)
                for item in self.items.get(key, {})
                if self.evidence_chain(consumer, ("local", *key, item))
            ]
            self.require(
                self.declarations.get(key, {}).get("role") == "evaluator" and connected,
                "obligation-assessor",
                (name, consumer, key),
            )
            if criterion:
                for endpoint in producers | evidence:
                    if endpoint[0] != "local" or endpoint[1:3] != key:
                        self.require(
                            self.evidence_chain(key, endpoint),
                            "obligation-assessor-input",
                            (name, key, endpoint),
                        )
            # The consuming path needs at least one current assessment output.
            self.obligation_inputs[consumer].add((name, connected[0]))
        self.obligation_inputs[consumer].update(
            (name, endpoint) for endpoint in producers | evidence
        )

    def capability(self, key, claim):
        name = claim["signature"]
        spec = self.signatures.get(name)
        self.require(spec is not None, "unknown-capability", name, "not-established")
        self.require(
            spec["kind"] == self.definitions[key]["type"], "capability-kind", key
        )
        fields, options = claim["fields"], claim.get("options", {})
        self.require(
            fields.keys() == spec["fields"].keys()
            and options.keys() == set(spec.get("options", []))
            and len(set(options.values())) == len(options)
            and set(options.values()) <= self.options[key].keys(),
            "capability-fields-or-options",
            key,
        )
        if name in {
            "aquarium.shared.review-control/v3",
            "aquarium.shared.packaged-review-control/v3",
        }:
            self.require(
                set(options.values()) == self.options[key].keys(),
                "review-option-set",
                key,
            )
        for field, expected in spec["fields"].items():
            endpoint = scoped_endpoint(key[0], fields[field])
            actual = self.spec(endpoint)
            self.require(
                endpoint[0] in expected["scopes"], "capability-scope", (key, field)
            )
            if expected["relation"] == "produced":
                self.require(
                    endpoint[:3] == ("local", *key), "capability-producer", (key, field)
                )
            else:
                self.require(
                    self.selected(key, endpoint, required=True),
                    "capability-evidence",
                    (key, field),
                )
            for constraint, wanted in expected.items():
                if constraint not in {"guard_uses", "scopes", "relation"}:
                    found = actual.get(
                        constraint, False if constraint == "required" else None
                    )
                    if constraint == "required_when":
                        wanted = [
                            {
                                **condition,
                                "item": scoped_endpoint(
                                    key[0], fields[condition["item"]]
                                )[-1]
                                if condition["item"] in fields
                                else condition["item"],
                            }
                            for condition in wanted
                        ]
                    self.require(
                        found == wanted,
                        "capability-item-contract",
                        (key, field, constraint),
                    )
            for guard in expected.get("guard_uses", []):
                option = options[guard["option"]]
                self.require(
                    (endpoint, guard["predicate"]) in self.guards[key, option],
                    "capability-guard",
                    (key, option, field),
                )
        self.capabilities[name].append((key, claim))

    def inspect_node(self, key):
        part, name = key
        placement, definition = self.placements[key], self.definitions[key]
        declaration = self.declarations[key]
        for item in self.items[key].values():
            order = list(self.items[key])
            for cond in item.get("required_when", []):
                host = self.items[key].get(cond["item"])
                self.require(
                    host
                    and host.get("required")
                    and order.index(host["id"]) < order.index(item["id"]),
                    "conditional-requiredness",
                    (key, item["id"]),
                )
                validate_predicate(host, cond)
        for ref in placement.get("evidence_from", []):
            scope = ref["scope"]
            self.require(
                scope == "local"
                or (part, scope) in {("base", "execution_result"), ("group", "plan")},
                "evidence-scope",
                key,
            )
            if scope == "local":
                self.require(
                    (part, ref["node"]) in self.items and ref["node"] != name,
                    "local-evidence",
                    key,
                )
            for item in ref.get("items", []):
                self.spec(scoped_endpoint(part, {**ref, "item": item}))
        for option, route in self.edges[key].items():
            effect = route["effect"]
            if effect == "replan":
                self.require("to" not in route, "replan-target", key)
            else:
                self.require(
                    effect in {"advance", "rework"}
                    and (part, route["to"]) in self.placements,
                    "route-target",
                    key,
                )
            guards = []
            for guard in self.options[key].get(option, {}).get("guards", []):
                endpoint = scoped_endpoint(part, guard["evidence"])
                self.require(
                    self.selected(key, endpoint, required=True),
                    "guard-source",
                    (key, option),
                )
                predicate = {k: v for k, v in guard.items() if k != "evidence"}
                validate_predicate(self.spec(endpoint), predicate)
                guards.append((endpoint, predicate))
                self.domains[endpoint].append(predicate)
            self.guards[key, option] = guards
            if effect == "replan" and part == "group":
                self.require(len(guards) == 3, "replan-triple", (key, option))
                sources = {ep[1:3] for ep, _ in guards if ep[0] == "local"}
                self.require(
                    len(sources) == 1
                    and all(ep[0] == "local" for ep, _ in guards)
                    and self.declarations[next(iter(sources))]["role"] == "evaluator"
                    and {ep[-1]: p for ep, p in guards}
                    == {
                        "assessment-verdict": {"equals": "failure"},
                        "assessment-stage": {"equals": "scored"},
                        "assessment-score": {"at_least": 80},
                    },
                    "replan-triple",
                    (key, option),
                )
            for endpoint, predicate in guards:
                if endpoint[-1] in {"assessment-verdict", "evaluator-final-outcome"}:
                    self.require(
                        endpoint[0] == "local"
                        and self.declarations[endpoint[1:3]]["role"] == "evaluator",
                        "independent-evaluator",
                        (key, option),
                    )
        digest = sha256(canonical_json(definition))
        contract = self.contracts.get(digest)
        self.require(
            contract is not None, "operation-contract", (key, digest), "not-established"
        )
        self.require(
            digest in self.trusted_contracts
            or digest in self.verified
            or derived_pair_contract(definition, contract, self.trusted_contracts),
            "operation-proof",
            (key, digest),
            "not-established",
        )
        self.require(
            declaration["kind"] == definition["type"]
            and declaration["role"] in contract["roles"]
            and declaration["effects"] == [contract["effect"]],
            "operation-role-or-effect",
            key,
        )
        self.require(
            declaration["role"] != "evaluator" or contract["effect"] == "assessment",
            "independent-evaluator",
            key,
        )
        self.operations["/".join(key)] = {
            "digest": digest,
            "origin_digest": (
                sha256(canonical_json(contract["derivation"]["definition"]))
                if contract.get("derivation")
                else digest
            ),
            "role": declaration["role"],
            "role_slots": declaration.get("role_slots", []),
            "user_directions": contract.get("user_directions", {}),
        }
        self.inspect_slots(key, contract)
        for claim in declaration["capabilities"]:
            self.capability(key, claim)

    def inspect_slots(self, key, contract):
        decl = self.declarations[key]
        assigned = {}
        for slot in decl.get("role_slots", []):
            role = {
                "Coordinator": "coordinator",
                "Epic Evaluator": "evaluator",
                "Task Evaluator": "evaluator",
                "Task Operator": "evaluator"
                if slot["duty"] == "verification"
                else "executor",
            }.get(slot["role"])
            self.require(role in contract["roles"], "role-slot-authority", key)
            for item in slot.get("items", []):
                self.require(
                    item in self.items[key] and item not in assigned,
                    "role-slot-item",
                    (key, item),
                )
                assigned[item] = role
        for item, direction in contract.get("user_directions", {}).items():
            self.require(
                item in self.items[key] or item in self.options[key],
                "user-direction",
                (key, item),
            )
            if direction == "coordinator-control" and item in self.items[key]:
                self.require(
                    assigned.get(item) == "coordinator",
                    "user-direction-owner",
                    (key, item),
                )
        if "local-settlement-authority" in self.items[key]:
            self.require(
                assigned.get("local-settlement-authority") == "coordinator"
                and assigned.get("local-settlement-authority-evidence") == "coordinator"
                and assigned.get("settlement-evidence") == "executor",
                "local-settlement-slot",
                key,
            )
        for item in (
            "integration-assessment-report",
            "integration-to-report-one",
            "integration-to-report-two",
        ):
            if (
                item not in self.items[key]
                or "integration-to-report-one" not in self.items[key]
            ):
                continue
            slots = [
                slot
                for slot in decl.get("role_slots", [])
                if item in slot.get("items", [])
            ]
            expected = (
                "Epic Evaluator"
                if item == "integration-assessment-report"
                else "Task Operator"
            )
            self.require(
                len(slots) == 1 and slots[0]["role"] == expected,
                "integration-panel-slot",
                key,
            )
            self.require(len(slots[0]["items"]) == 1, "integration-panel-distinct", key)

    def governance(self):
        base = self.documents["base"]
        boundary = base["execution_group"]
        anchor = "base", boundary["anchor"]
        suffix = "base", boundary["success_return"]
        family = self.binding["family"]
        group = self.documents["group"]
        packaged = any(
            claim["signature"] == "aquarium.shared.packaged-review-control/v3"
            for (part, _), declaration in self.declarations.items()
            if part == "group"
            for claim in declaration["capabilities"]
        )
        squad = packaged and self.binding["entrypoints"] == ["epic-squad"]
        expected = (
            0
            if family in {"design", "diagnosis", "initiative"}
            else 2
            if squad and family == "goal"
            else 1
        )
        checks = [
            item
            for item, spec in self.items[anchor].items()
            if spec["type"] == "check_result" and item in boundary["plan_inputs"]
        ]
        self.require(
            len(checks) == expected
            and all(
                self.items[anchor][item].get("required")
                and self.items[anchor][item].get("accepted_outcomes") == ["pass"]
                for item in checks
            ),
            "anchor-plan-gate",
            anchor,
        )
        gate = (
            "aquarium.goal.squad-plan-gate/v3"
            if expected == 2
            else "aquarium.shared.plan-gate/v3"
        )
        if expected:
            self.require(
                any(key == anchor for key, _ in self.capabilities[gate]),
                "anchor-plan-gate",
                anchor,
            )
        self.require(
            base.get("goal_tracking") is True, "session-goal-ownership", "base"
        )
        expected_goals = {
            ("base", row["node"]["node"]): row["outcomes"]
            for row in self.binding["goal_assessments"]
        }
        actual_goals = {
            key: row["assessment"]["outcomes"]
            for key, row in self.definitions.items()
            if row.get("assessment", {}).get("target") == "session_goal"
        }
        self.require(actual_goals == expected_goals, "session-goal-ownership", "pair")
        replans = {
            key[1]
            for key, routes in self.edges.items()
            if key[0] == "base"
            and any(r["effect"] == "replan" for r in routes.values())
        }
        self.require(
            replans == set(boundary["replan_decisions"]), "base-replan-boundary", "base"
        )
        suffix_nodes = self.advance_reachable(suffix)
        for key in self.definitions:
            declaration = self.declarations[key]
            governance = (
                any(
                    any(
                        word in cap["signature"]
                        for word in ("commit", "closeout", "approval", "acceptance")
                    )
                    for cap in declaration["capabilities"]
                )
                or "finalization" in declaration["effects"]
                or key in actual_goals
            )
            if governance:
                self.require(key in suffix_nodes, "immutable-base-governance", key)
            if key[0] == "group" and family in {"design", "diagnosis"}:
                self.require(
                    "work" not in declaration["effects"], "read-only-group", key
                )
            if key[0] == "base" and key in suffix_nodes:
                for route in self.edges[key].values():
                    if route["effect"] != "replan":
                        self.require(
                            ("base", route["to"]) in suffix_nodes,
                            "base-suffix-boundary",
                            key,
                        )
        self.profile_governance(family, packaged, suffix_nodes)
        for row in self.binding["closeout"]:
            key = ("base", row["node"]["node"])
            self.require(
                self.placements[key].get("terminal") is True, "base-closeout", key
            )
        group_terminal = next(
            ("group", row["id"])
            for row in group["graph"]["nodes"]
            if row.get("terminal")
        )
        return anchor, suffix, group_terminal

    def advance_reachable(self, entry):
        remaining, visited = [entry], set()
        while remaining:
            key = remaining.pop()
            if key in visited:
                continue
            visited.add(key)
            remaining.extend(
                (key[0], r["to"])
                for r in self.edges[key].values()
                if r["effect"] == "advance"
            )
        return visited

    def profile_governance(self, family, packaged, suffix):
        # The selected family shell owns its end-to-end governance. Match its retained
        # definitions and protected edges, while allowing a fresh prefix and Group work.
        candidates = [
            row
            for version, row in source_records(generation=3)
            if row["family"] == family
            and set(row["binding"]["entrypoints"]) == set(self.binding["entrypoints"])
        ]
        reference = None
        for row in candidates:
            origin = explicit_binding(3, row)
            policy = native_document(
                (ASSETS / row["package"]["base"]).read_bytes(), "podway.procedure/v3"
            )
            scope = policy["execution_group"]
            if scope["anchor"] == self.documents["base"]["execution_group"][
                "anchor"
            ] and (
                row["base"]["id"] == self.binding["base"]["id"] or reference is None
            ):
                reference = (row, origin, policy)
        self.require(
            reference is not None, "base-governance-profile", family, "not-established"
        )
        record, origin, policy = reference
        boundary = policy["execution_group"]
        self.require(
            self.documents["base"]["execution_group"] == boundary,
            "base-port-governance",
            family,
        )
        self.require(
            self.binding["goal_assessments"] == origin["goal_assessments"]
            and self.binding["closeout"] == origin["closeout"],
            "base-closeout-policy",
            family,
        )
        for row in policy["graph"]["nodes"]:
            key = "base", row["id"]
            self.require(
                (key in suffix or row["id"] == boundary["anchor"])
                and self.placements.get(key) == row
                and self.definitions[key] == policy["node_definitions"][row["use"]]
                and self.declarations[key] == origin["nodes"]["base"][row["id"]],
                "base-governance-proof",
                key,
            )
        self.return_frontier = self.reference_return_frontier(record)
        # Use the adopted obligation to identify the achievement option even when
        # a candidate changes which evidence it claims for that obligation.
        self.completion_options = {
            (key, name): claim["options"]["verify-achieved"]
            for key, claim in self.capabilities["aquarium.shared.completion-proof/v3"]
            for name, obligation in origin["obligations"].items()
            if obligation["decision"] == {"document": key[0], "node": key[1]}
            and all(ref in obligation["evidence"] for ref in claim["fields"].values())
        }
        self.inspect_profile_slots(origin)
        for protected in (
            "shared.completion-proof",
            "shared.hardening-proof-basis",
            "shared.local-settlement-control",
            "validation.squad-integration-panel",
            "validation.restored-integration-basis",
            "validation.whole-epic-assessment",
            "validation.whole-epic-confirmation",
            "shared.review-route-binding",
        ):
            signature = f"aquarium.{protected}/v3"
            required = sum(
                cap["signature"] == signature
                for nodes in origin["nodes"].values()
                for decl in nodes.values()
                for cap in decl["capabilities"]
            )
            self.require(
                len(self.capabilities[signature]) >= required,
                "required-governance-capability",
                signature,
            )
        if family not in {"design", "diagnosis", "initiative"}:
            name = "packaged-review-control" if packaged else "review-control"
            self.require(
                self.capabilities[f"aquarium.shared.{name}/v3"],
                "review-budget-control",
                family,
            )

    def inspect_profile_slots(self, origin):
        for part, nodes in origin["nodes"].items():
            for node, declaration in nodes.items():
                slots = declaration.get("role_slots")
                if slots:
                    actual = self.declarations.get((part, node), {}).get(
                        "role_slots", []
                    )
                    self.require(
                        len(slots) == len(actual)
                        and all(slot in actual for slot in slots),
                        "profile-role-slots",
                        (part, node),
                    )

    def inspect_managed_review(self, terminal):
        for key, claim in self.capabilities["aquarium.shared.review-control/v3"]:
            fields = {
                name: scoped_endpoint(key[0], ref)
                for name, ref in claim["fields"].items()
            }
            ordinal = fields["review-ordinal"]
            check = fields["review-route-binding-check"]
            route = claim["options"]["hardening"]
            destination = self.edges[key][route]
            recorder = key[0], destination.get("to")
            evidence = "local", *recorder, "hardening-evidence"
            self.require(
                ordinal[1:3] == check[1:3]
                and destination["effect"] == "advance"
                and self.items.get(recorder, {}).get(evidence[-1], {}).get("type")
                == "artifact"
                and self.selected(recorder, ordinal, required=True)
                and self.selected(recorder, check, required=True)
                and (ordinal, {"equals": 2}) in self.guards[key, route]
                and (check, {"field": "outcome", "equals": "pass"})
                in self.guards[key, route],
                "hardening-current-review",
                key,
            )
            self.managed_reviews[key] = (route, recorder, ordinal, check)
            self.require(
                self.selected(terminal, evidence, required=False)
                and all(
                    self.selected(terminal, item, required=False)
                    for item in (
                        ordinal,
                        check,
                        (*ordinal[:3], "review-evidence"),
                    )
                ),
                "group-return-review-evidence",
                (key, terminal),
            )

    def inspect_local_settlement(self):
        for key, claim in self.capabilities[
            "aquarium.shared.local-settlement-control/v3"
        ]:
            fields = {
                name: scoped_endpoint(key[0], ref)
                for name, ref in claim["fields"].items()
            }
            authority = fields["local-settlement-authority"]
            verdict = fields["assessment-verdict"]
            basis = fields["local-settlement-authority-evidence"]
            settle = authority[1:3]
            options = claim["options"]
            reviews = [
                (
                    review,
                    control["options"]["settle-low"],
                    data,
                    self.edges[review][control["options"]["await-direction"]],
                )
                for review, control in self.capabilities[
                    "aquarium.shared.review-control/v3"
                ]
                if (data := self.managed_reviews.get(review))
                and self.edges[review][control["options"]["settle-low"]]
                == {"effect": "advance", "to": settle[-1]}
            ]
            adverse = ("blocker-found", "incomplete")
            wait = self.edges[key][options["await-direction"]]
            slots = self.declarations.get(settle, {}).get("role_slots", [])
            self.require(
                authority == ("local", *settle, "local-settlement-authority")
                and basis == ("local", *settle, "local-settlement-authority-evidence")
                and self.selected(key, basis, required=True)
                and any(
                    slot["role"] == "Coordinator"
                    and slot["scope"] == "local-settlement-authority"
                    and {authority[-1], basis[-1]} <= set(slot.get("items", []))
                    for slot in slots
                )
                and len(reviews) == 1
                and all(
                    self.edges[key][options[name]]["effect"] == "rework"
                    for name in adverse
                )
                and wait["effect"] == "advance"
                and wait == reviews[0][3]
                and self.trusted_contracts.get(
                    self.operations[f"{key[0]}/{wait['to']}"]["origin_digest"], {}
                )
                .get("basis", {})
                .get("definition")
                == "await-user-direction",
                "local-settlement-live-authority",
                key,
            )
            review, settle_option, (_, _, ordinal, check), _ = reviews[0]
            self.require(
                self.selected(settle, (*ordinal[:3], "review-evidence"), required=True)
                and (check, {"field": "outcome", "equals": "pass"})
                in self.guards[review, settle_option],
                "local-settlement-live-authority",
                key,
            )
            self.settlement_routes[key] = (
                settle,
                review,
                settle_option,
                ordinal,
                verdict,
                authority,
                basis,
            )

            # The choice is a projection of the Coordinator's current authority basis.
            # Check the adopted guard partition where this Group consumes ordinal four.
            current = {
                "candidate": "current",
                "carried": 3,
                "settled_ordinals": [4],
                "kind": "one-shot",
                "history_current": True,
                "scope_current": True,
                "consumed": False,
                "reference": "current direction",
            }
            for evidence, expected in (
                (current, True),
                (current | {"settled_ordinals": []}, False),
                (current | {"consumed": True}, False),
                (current | {"kind": "initial"}, False),
            ):
                allowed = local_settlement_rework_allowed("current", 3, [4], evidence)
                for result in adverse:
                    facts = {
                        verdict: result,
                        authority: "correction-authorized"
                        if allowed
                        else "direction-required",
                    }
                    enabled = [
                        name
                        for name, option in options.items()
                        if all(
                            evaluate_v3(
                                self.spec(endpoint),
                                facts.get(endpoint, ABSENT),
                                predicate,
                            )
                            is True
                            for endpoint, predicate in self.guards[key, option]
                        )
                    ]
                    self.require(
                        allowed is expected
                        and enabled == [result if expected else "await-direction"],
                        "local-settlement-fourth-review",
                        (key, result, enabled),
                    )
            self.obligations.append(
                {
                    "property": "local-settlement-live-authority",
                    "decision": list(key),
                    "basis": list(basis),
                    "review_ordinal": list(ordinal),
                    "anchor_carryover": ["plan", "consumed-review-ordinals"],
                    "required": [
                        "current-candidate",
                        "retained-review-history",
                        "settled-ordinals-since-activation",
                        "unused-applicable-authority",
                    ],
                    "routes": [options[name] for name in adverse],
                    "otherwise": options["await-direction"],
                }
            )

    @staticmethod
    def reference_return_frontier(record):
        group = native_document(
            (ASSETS / record["package"]["group"]).read_bytes(),
            "podway.execution-group/v1",
        )
        placements = group["graph"]["nodes"]
        heads = {node["id"] for node in placements if node.get("terminal")}
        while True:
            earlier = {node["id"] for node in placements if node.get("next") in heads}
            if earlier <= heads:
                break
            heads.update(earlier)
        return {
            (
                sha256(canonical_json(group["node_definitions"][node["use"]])),
                option,
            ): "stopped"
            if option in {"stop", "escalate", "stop-with-direction"}
            else "completed"
            for node in placements
            for option, route in node.get("routes", {}).items()
            if route["effect"] == "advance" and route["to"] in heads
        }

    def return_disposition(self, trace, terminal):
        for key, option in reversed(trace):
            if "work" in self.declarations[key]["effects"]:
                break
            if self.definitions[key]["type"] != "decision":
                continue
            digest = self.operations["/".join(key)]["origin_digest"]
            if (digest, option) in self.return_frontier:
                return self.return_frontier[digest, option]
        self.require(False, "group-return-without-current-disposition", terminal)

    def inspect_review_attempts(self, key, live, terminal):
        for review, (hardening, recorder, ordinal, _) in self.managed_reviews.items():
            if key == recorder:
                self.require(
                    live.get(review) == hardening
                    and live.get(ordinal[1:3], "skipped") != "skipped",
                    "hardening-current-review",
                    key,
                )
            if key == terminal and live.get(review) == hardening:
                self.require(
                    live.get(recorder, "skipped") != "skipped"
                    and live.get(ordinal[1:3], "skipped") != "skipped",
                    "group-return-hardening-attempt",
                    key,
                )
        if key in self.settlement_routes:
            settle, review, option, ordinal, _, _, _ = self.settlement_routes[key]
            self.require(
                live.get(review) == option
                and live.get(settle, "skipped") != "skipped"
                and live.get(ordinal[1:3], "skipped") != "skipped",
                "local-settlement-live-authority",
                key,
            )

    def independently_authorized_correction(self, key, option, live, assessment):
        operation = self.operations["/".join(key)]
        trusted = self.trusted_contracts.get(operation["origin_digest"], {})
        if trusted.get("user_directions", {}).get(option) != "product-correction":
            return False
        order = list(live)
        return any(
            endpoint[0] == "local"
            and endpoint[-1] == "user-direction"
            and predicate == {"equals": option}
            and live.get(endpoint[1:3], "skipped") != "skipped"
            and order.index(endpoint[1:3]) > order.index(assessment)
            and self.selected(key, (*endpoint[:3], "direction-evidence"), required=True)
            and ((*endpoint[:3], "scope-unchanged"), {"equals": "in-scope"})
            in self.guards[key, option]
            and self.trusted_contracts.get(
                self.operations["/".join(endpoint[1:3])]["origin_digest"], {}
            )
            .get("basis", {})
            .get("definition")
            == "await-user-direction"
            for endpoint, predicate in self.guards[key, option]
        )

    def require_settlement_authority(self, key, option, live, reachable, logic):
        for (
            settle,
            review,
            selected,
            ordinal,
            verdict,
            authority,
            basis,
        ) in self.settlement_routes.values():
            assessment = verdict[1:3]
            if live.get(
                assessment, "skipped"
            ) == "skipped" or self.independently_authorized_correction(
                key, option, live, assessment
            ):
                continue
            authorized = logic.predicate(authority, {"equals": "correction-authorized"})
            self.require(
                live.get(settle, "skipped") != "skipped"
                and live.get(review) == selected
                and live.get(ordinal[1:3], "skipped") != "skipped"
                and self.selected(key, basis, required=True)
                and not logic.all(reachable, logic.negate(authorized)),
                "local-settlement-live-authority",
                (key, option, basis),
            )

    def analyze(self, anchor, suffix, terminal):
        """Follow live attempts across scoped cuts, with finite state deduplication."""
        entry = "base", self.documents["base"]["graph"]["entry"]
        ports = {"plan": anchor, "execution_result": terminal}

        def variable(endpoint):
            port = ports.get(endpoint[0])
            return ("local", *port, endpoint[-1]) if port is not None else endpoint

        guard_domains = defaultdict(list)
        for endpoint, predicates in self.domains.items():
            guard_domains[variable(endpoint)].extend(predicates)
        result_conditions = {}
        for obligations in self.obligation_inputs.values():
            for _, endpoint in obligations:
                if endpoint[0] != "execution_result" or self.spec(endpoint).get(
                    "required"
                ):
                    continue
                result_conditions[endpoint] = [
                    (
                        variable(("execution_result", condition["item"])),
                        {k: v for k, v in condition.items() if k != "item"},
                    )
                    for condition in self.spec(endpoint).get("required_when", [])
                ]
                for host, predicate in result_conditions[endpoint]:
                    guard_domains[host].append(predicate)
        guarded_checks = [
            key
            for key in guard_domains
            if self.spec(key)["type"] == "check_result"
            and not self.spec(key).get("required")
        ]
        for key in guarded_checks:
            for predicate in self.spec(key).get("required_when", []):
                guard_domains[(*key[:3], predicate["item"])].append(
                    {name: value for name, value in predicate.items() if name != "item"}
                )
        domains = {}
        for endpoint, predicates in guard_domains.items():
            item = self.spec(endpoint)
            if item["type"] == "check_result":
                domains[endpoint] = list(
                    dict.fromkeys(
                        value[0] if value is not ABSENT else ABSENT
                        for value in check_domain(item)
                    )
                )
            else:
                domains[endpoint] = item_domain(item, predicates)
        for key in guarded_checks:
            domains[("check-pin", key)] = [True, False]
        logic = Decisions(domains, node_budget=self.budget)
        proved_checks = {
            key: logic.all(
                logic.predicate(("check-pin", key), {"equals": True}),
                logic.any(
                    *(
                        logic.predicate(key, {"equals": value})
                        for value in self.spec(key)["accepted_outcomes"]
                    )
                ),
            )
            for key in guarded_checks
        }
        readiness = defaultdict(list)
        for key, proof in proved_checks.items():
            predicates = self.spec(key).get("required_when", [])
            if predicates:
                due = logic.all(
                    *(
                        logic.predicate(
                            (*key[:3], predicate["item"]),
                            {
                                name: value
                                for name, value in predicate.items()
                                if name != "item"
                            },
                        )
                        for predicate in predicates
                    )
                )
                readiness[key[1:3]].append(logic.any(logic.negate(due), proof))
        expressions = {
            edge: logic.all(
                *(
                    logic.predicate(variable(endpoint), predicate)
                    for endpoint, predicate in guards
                )
            )
            for edge, guards in self.guards.items()
        }
        result_availability = {
            endpoint: logic.all(
                *(logic.predicate(host, predicate) for host, predicate in conditions)
            )
            if conditions
            else 0
            for endpoint, conditions in result_conditions.items()
        }
        for endpoint, due in result_availability.items():
            index = logic.indices.get(variable(endpoint))
            if index is not None:
                recorded = logic.node(
                    index, (int(v is not ABSENT) for v in logic.domains[index])
                )
                result_availability[endpoint] = logic.any(due, recorded)

        # The adopted hardening proof pairs its artifact with the current disposition.
        conditional_basis = {}
        for consumer, claim in self.capabilities[
            "aquarium.shared.hardening-proof-basis/v3"
        ]:
            companion = scoped_endpoint(
                consumer[0], claim["fields"]["hardening-disposition"]
            )
            artifact = scoped_endpoint(
                consumer[0], claim["fields"]["hardening-evidence"]
            )
            if artifact in result_conditions:
                conditional_basis[consumer, artifact] = companion

        def invalidated_variables(trace, surviving):
            cut = {node for node, _ in trace[len(surviving) :]}
            return [
                variable
                for variable in domains
                if (variable[1] if variable[0] == "check-pin" else variable)[1:3] in cut
            ]

        def assert_proofs(pending_checks, effect):
            for route, endpoint, unsafe in pending_checks:
                self.require(
                    not unsafe,
                    "check-proof-applicability",
                    {
                        "route": [*route[0], route[1]],
                        "endpoint": endpoint,
                        "protected_effect": effect,
                        "witness": logic.witness(unsafe) if unsafe else None,
                    },
                )

        def transfer(pending_checks, reachable, invalidated=()):
            result = []
            for route, endpoint, unsafe in pending_checks:
                unsafe = logic.all(unsafe, reachable)
                if invalidated and unsafe:
                    unsafe = logic.project(unsafe, invalidated)
                if unsafe:
                    result.append((route, endpoint, unsafe))
            return tuple(dict.fromkeys(result))

        pending = [(entry, (), (), ())]
        seen = set()
        reached = set()
        while pending:
            key, base_trace, group_trace, pending_checks = pending.pop()
            state = (key, base_trace, group_trace, pending_checks)
            if state in seen:
                continue
            seen.add(state)
            self.states += 1
            if self.states > self.budget:
                raise AnalysisLimit("pair-trace-budget")
            part = key[0]
            trace = base_trace if part == "base" else group_trace
            live = dict(trace)
            placement = self.placements[key]
            self.inspect_review_attempts(key, live, terminal)
            for name, endpoint in sorted(self.obligation_inputs[key]):
                self.require(
                    self.obligation_evidence_reaches(name, key, endpoint, live)
                    and (endpoint[0] != "execution_result" or bool(group_trace)),
                    "obligation-live-evidence",
                    (name, key, endpoint),
                )
            if {"work", "finalization"} & set(self.declarations[key]["effects"]):
                assert_proofs(pending_checks, key)
            for ref in placement.get("evidence_from", []):
                if ref["scope"] == "local" and ref.get("required", True):
                    self.require(
                        (part, ref["node"]) in live
                        and live[part, ref["node"]] != "skipped",
                        "required-live-evidence",
                        (key, ref["node"]),
                    )
            reached.add(key)
            if key == anchor:
                if self.capabilities["aquarium.shared.suitability-bootstrap/v3"]:
                    self.require(
                        live.get(("base", "suitability-applicability")) == "current",
                        "pre-anchor-suitability",
                        key,
                    )
                pending.append(
                    (
                        ("group", self.documents["group"]["graph"]["entry"]),
                        (*base_trace, (key, "advance")),
                        (),
                        pending_checks,
                    )
                )
                continue
            if key == terminal:
                disposition = self.return_disposition(group_trace, terminal)
                if disposition == "completed" and self.managed_reviews:
                    self.require(
                        any(
                            review in live
                            and live.get(ordinal[1:3], "skipped") != "skipped"
                            for review, (
                                _,
                                _,
                                ordinal,
                                _,
                            ) in self.managed_reviews.items()
                        ),
                        "group-return-review-evidence",
                        terminal,
                    )
                if disposition == "stopped":
                    # A proved stop exports a stopped result, not Group success authority.
                    # Any Base route that uses a returned check still proves its own guard.
                    pending_checks = tuple(
                        proof for proof in pending_checks if proof[0][0][0] != "group"
                    )
                pending.append(
                    (
                        suffix,
                        base_trace,
                        (*group_trace, (key, "return")),
                        pending_checks,
                    )
                )
                continue
            if not self.edges[key] and part == "base":
                self.require(
                    any(
                        self.definitions[node].get("assessment", {}).get("target")
                        == "session_goal"
                        for node, _ in base_trace
                    ),
                    "goal-before-closeout",
                    key,
                )
            current_guards = [
                expressions.get((node, option), 1)
                for node, option in (*base_trace, *group_trace)
            ]
            current_guards.extend(
                condition
                for node, option in (*base_trace, *group_trace)
                if option != "skipped"
                for condition in readiness[node]
            )
            returned = variable(("execution_result", "execution-status"))
            if part == "base" and group_trace and returned in domains:
                current_guards.append(
                    logic.predicate(
                        returned,
                        {"equals": self.return_disposition(group_trace, terminal)},
                    )
                )
            # Removing live attempts discards exactly their guard contributions on re-entry.
            for option, route in self.edges[key].items():
                conditions = list(current_guards)
                for endpoint, predicate in self.guards[key, option]:
                    if endpoint[0] == "local" and (
                        endpoint[1:3] not in live or live[endpoint[1:3]] == "skipped"
                    ):
                        conditions.append(0)
                    else:
                        conditions.append(
                            logic.predicate(variable(endpoint), predicate)
                        )
                reachable = logic.all(*conditions)
                if not reachable:
                    continue
                for name, endpoint in sorted(self.obligation_inputs[key]):
                    if endpoint not in result_availability:
                        continue
                    if self.completion_options.get((key, name), option) != option:
                        continue
                    companion = conditional_basis.get((key, endpoint))
                    applicable = reachable
                    if (name, companion) in self.obligation_inputs[key]:
                        applicable = logic.all(
                            reachable,
                            *(
                                logic.predicate(host, predicate)
                                for host, predicate in result_conditions[endpoint]
                            ),
                        )
                    self.require(
                        not logic.all(
                            applicable, logic.negate(result_availability[endpoint])
                        ),
                        "obligation-result-presence",
                        (name, key, option, endpoint),
                    )
                effect = route["effect"]
                unproved = list(pending_checks)
                for endpoint, predicate in self.guards[key, option]:
                    native_key = variable(endpoint)
                    if native_key not in proved_checks:
                        continue
                    unsafe = logic.all(
                        reachable, logic.negate(proved_checks[native_key])
                    )
                    if unsafe:
                        proof = ((key, option), endpoint, unsafe)
                        if predicate.get("equals") == "pass":
                            assert_proofs((proof,), key)
                        unproved.append(proof)
                if effect == "replan":
                    assert_proofs(transfer(unproved, reachable), (key, "replan"))
                    pending.append((anchor, rework_trace(base_trace, anchor), (), ()))
                    continue
                next_key = part, route["to"]
                invalidated = ()
                if effect == "rework":
                    if part == "group":
                        self.require_settlement_authority(
                            key, option, live, reachable, logic
                        )
                    self.require(
                        next_key in live,
                        "visited-rework-target",
                        (key, option, next_key),
                    )
                    updated = rework_trace(trace, next_key)
                    invalidated = invalidated_variables(trace, updated)
                else:
                    self.require(next_key not in live, "advance-cycle", (key, option))
                    updated = (*trace, (key, option))
                pending.append(
                    (
                        next_key,
                        updated if part == "base" else base_trace,
                        group_trace if part == "base" else updated,
                        transfer(unproved, reachable, invalidated),
                    )
                )
                if placement.get("skip", {}).get("allowed") and effect == "advance":
                    skipped = (*trace, (key, "skipped"))
                    pending.append(
                        (
                            next_key,
                            skipped if part == "base" else base_trace,
                            group_trace if part == "base" else skipped,
                            pending_checks,
                        )
                    )
            for name in (
                self.documents[part].get("manual_rework", {}).get("allowed_targets", [])
            ):
                target = part, name
                if target in live:
                    if part == "base" and (target == anchor or not group_trace):
                        continue
                    updated = rework_trace(trace, target)
                    pending.append(
                        (
                            target,
                            updated if part == "base" else base_trace,
                            group_trace if part == "base" else updated,
                            transfer(
                                pending_checks, 1, invalidated_variables(trace, updated)
                            ),
                        )
                    )
        self.require(
            anchor in reached and terminal in reached, "reachable-pair-boundary", "pair"
        )

    def inspect(self):
        self.index()
        for key in self.placements:
            self.inspect_node(key)
        anchor, suffix, terminal = self.governance()
        self.inspect_bootstrap(anchor)
        for required in self.context.get("due_capabilities", []):
            self.require(
                self.capabilities.get(required),
                "due-capability",
                required,
                "not-established",
            )
        for required in self.context.get("required_obligations", []):
            self.require(
                required in self.binding["obligations"],
                "required-obligation",
                required,
                "not-established",
            )
        for required in self.context.get("required_endpoints", []):
            endpoint = scoped_endpoint(required.get("document"), required)
            self.spec(endpoint)
        for name in self.binding["obligations"]:
            self.inspect_obligation(name, criterion=False)
        self.inspect_managed_review(terminal)
        self.inspect_local_settlement()
        self.analyze(anchor, suffix, terminal)

    def inspect_bootstrap(self, anchor):
        signature = "aquarium.shared.suitability-bootstrap/v3"
        records = self.capabilities[signature]
        if not records:
            return
        key = ("base", "suitability-bootstrap")
        decision = ("base", "suitability-applicability")
        current = self.edges.get(decision, {}).get("current", {})
        continuation = ("base", current.get("to"))
        self.require(
            len(records) == 1
            and records[0][0] == key
            and self.documents["base"]["graph"]["entry"] == key[1]
            and self.edges[key] == {"advance": {"effect": "advance", "to": decision[1]}}
            and self.edges.get(decision, {}).keys() == {"current", "reassess"}
            and self.edges[decision]["reassess"] == {"effect": "rework", "to": key[1]}
            and current.get("effect") == "advance"
            and continuation in self.placements
            and anchor in self.advance_reachable(continuation),
            "pre-anchor-suitability",
            key,
        )
        self.require(
            self.binding.get("capability_definitions", {}).get(signature)
            == self.signatures[signature],
            "bootstrap-operation-pin",
            key,
        )


def qualify(
    document,
    binding,
    *,
    group=None,
    normalized_pair=None,
    context=None,
    signatures=None,
    operation_contracts=None,
    verified_operation_contracts=None,
    node_budget=200000,
    execution_info=False,
):
    """Qualify a natively checked exact source; no providers, files or sessions."""
    if binding.get("schema") == BINDING_V3:
        return qualify_pair(
            document,
            group,
            binding,
            normalized_pair=normalized_pair,
            context=context,
            signatures=signatures,
            operation_contracts=operation_contracts,
            verified_operation_contracts=verified_operation_contracts,
            node_budget=node_budget,
        )
    if group is not None or normalized_pair is not None:
        return {
            "status": "incompatible",
            "issues": [
                issue("incompatible", "binding-generation", "group"),
            ],
        }
    if binding.get("schema") == "aquarium.procedure-binding/v1":
        return {
            "status": "incompatible",
            "issues": [issue("incompatible", "retained-contract", "schema")],
        }
    context = {} if context is None else context
    registry = capability_signatures()
    supplied_signatures = {
        **(signatures or {}),
        **binding.get("capability_definitions", {}),
    }
    conflicts = [
        key
        for key, value in supplied_signatures.items()
        if key in registry and registry[key] != value
    ]
    if conflicts:
        return {
            "status": "incompatible",
            "issues": [
                issue("incompatible", "capability-contract-conflict", key)
                for key in conflicts
            ],
        }
    registry = {**registry, **supplied_signatures}
    contracts = json.loads(
        (ASSETS / "adaptive/operation-contracts-v2.json").read_text()
    )
    supplied = {
        **(operation_contracts or {}),
        **binding.get("semantic_contracts", {}),
        **context.get("operation_contracts", {}),
    }
    conflicting = [
        key
        for key, value in supplied.items()
        if key in contracts and contracts[key] != value
    ]
    if conflicting:
        return {
            "status": "incompatible",
            "issues": [
                issue("incompatible", "operation-contract-conflict", key)
                for key in conflicting
            ],
        }
    contracts = {**contracts, **supplied}
    analysis = None
    try:
        validate_definition(binding)
        check_shapes(document, binding)
        check_graph(document)
        if set(binding["nodes"]) != {node["id"] for node in document["graph"]["nodes"]}:
            return {
                "status": "incompatible",
                "issues": [
                    issue("incompatible", "binding-placement-coverage", "nodes")
                ],
            }
        analysis = Qualification.__new__(Qualification)
        analysis.__init__(
            document,
            binding,
            context,
            registry,
            contracts,
            node_budget,
            verified_operation_contracts=verified_operation_contracts,
        )
        analysis.inspect_goals()
        result = analysis.result()
        if execution_info and result["status"] == "compatible":
            result["execution"] = analysis.execution_frontier()
            result["analysis"]["symbolic_nodes"] = len(analysis.logic.nodes)
        return result
    except AnalysisLimit as error:
        issues = list(getattr(analysis, "issues", []))
        property_name, location = getattr(
            analysis, "current_property", ("initialization", "graph")
        )
        issues.append(
            issue(
                "not-established",
                "analysis-resource",
                location,
                resource=str(error),
                during=property_name,
            )
        )
        return {
            "status": "incompatible"
            if any(row["status"] == "incompatible" for row in issues)
            else "not-established",
            "issues": issues,
        }
    except DefinitionError as error:
        return {
            "status": "incompatible",
            "issues": [
                issue(
                    "incompatible", "binding-definition", "binding", detail=str(error)
                )
            ],
        }
    except BundleError as error:
        return {
            "status": error.code if error.code == "not-established" else "incompatible",
            "issues": [
                issue(error.code, "source-structure", "graph", detail=str(error))
            ],
        }
