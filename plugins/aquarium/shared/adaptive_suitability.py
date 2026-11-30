"""Exact pre-start Evaluator targets and bootstrap import using ordinary v3 evidence."""

import copy
import json
from pathlib import Path

import yaml
from adaptive_admission import known_source
from adaptive_bundles import (
    BundleError,
    contained,
    publish_bundle,
    read_regular,
    roots_for,
    sha256,
)
from adaptive_definitions import (
    BASE_V3,
    BINDING_V3,
    GROUP_V1,
    canonical_json,
    capability_signatures,
    definition_id,
    native_document,
    native_key,
    pair_key,
    parse_definition,
)
from adaptive_preparation import (
    fit_pair,
    object_value,
    requirements,
    source_authority,
)
from adaptive_qualification import guarantee_minima, qualify

BOOTSTRAP_SIGNATURE = "aquarium.shared.suitability-bootstrap/v2"
BOOTSTRAP_OPERATION = "aquarium-adaptive-suitability-applicability"
BOOTSTRAP_MEANING = (
    "For a new or changed definition verify the actual independent pre-start ordinary Evaluator assessment covers the exact candidate bundle, native tuple, source bytes and complete current original requirement and approved plan basis, with passing due phase criteria. "
    "For adequate unchanged established reuse verify the exact retained qualified definition and its actual prior independent evidence plus current original-source fit; record established-reuse timing and preserve normal first-due checkpoints, without presenting prior evidence as a current assessment. "
    "Material in-session definition or plan changes require affected reassessment. Recording authenticates no agent or authority."
)

BOOTSTRAP_DIGEST = sha256(BOOTSTRAP_MEANING.encode())
BOOTSTRAP_SIGNATURE_V3 = "aquarium.shared.suitability-bootstrap/v3"
BOOTSTRAP_OPERATION_V3 = "aquarium-v3-suitability-applicability"
BOOTSTRAP_MEANING_V3 = (
    "Verify that the actual independent suitability report covers the exact Procedure v3 "
    "Base and Execution Group v1 pair and the current original requirement and approved "
    "plan basis, or verify exact unchanged established reuse against its prior evidence "
    "and current fit. Record only the applicable current checkpoint outcome and preserve "
    "future obligations."
)
BOOTSTRAP_DIGEST_V3 = sha256(BOOTSTRAP_MEANING_V3.encode())


def add_bootstrap(document, mapping):
    """Add recording and applicability before work, without embedding invocation values."""
    document, mapping = copy.deepcopy(document), copy.deepcopy(mapping)
    names = {node["id"] for node in document["graph"]["nodes"]} | set(
        document["node_definitions"]
    )
    record, decision = "suitability-bootstrap", "suitability-applicability"
    if names.intersection({record, decision}):
        raise BundleError("incompatible", "Bootstrap placement identity collides")
    fields = {
        "suitability-assessment": {
            "type": "artifact",
            "required": True,
            "allowed_media_types": ["application/json"],
        },
        "suitability-target": {
            "type": "text",
            "required": True,
            "min_length": 1,
            "max_length": 8000,
            "multiline": True,
        },
        "suitability-timing": {
            "type": "choice",
            "required": True,
            "choices": ["pre-start", "established-reuse", "not-established"],
        },
        "suitability-verdict": {
            "type": "choice",
            "required": True,
            "choices": ["pass", "rework", "evidence-needed"],
        },
        "suitability-unmet": {"type": "integer", "required": True, "minimum": 0},
        "suitability-unverified": {"type": "integer", "required": True, "minimum": 0},
        "suitability-current": {
            "type": "check_result",
            "required": True,
            "help": BOOTSTRAP_MEANING,
            "operation_id": BOOTSTRAP_OPERATION,
            "operation_digest": BOOTSTRAP_DIGEST,
            "accepted_outcomes": ["pass", "fail", "inconclusive"],
        },
    }
    document["node_definitions"][record] = {
        "type": "action",
        "title": "Record definition suitability or established reuse",
        "intent": "Retain actual definition evidence and current applicability before original work.",
        "items": [
            {"id": name, "prompt": name.replace("-", " "), **spec}
            for name, spec in fields.items()
        ],
    }
    guards = [
        {
            "evidence": {"node": record, "item": field},
            **({"field": "outcome"} if field == "suitability-current" else {}),
            "equals": value,
        }
        for field, value in [
            ("suitability-verdict", "pass"),
            ("suitability-unmet", 0),
            ("suitability-unverified", 0),
            ("suitability-current", "pass"),
        ]
    ]
    document["node_definitions"][decision] = {
        "type": "decision",
        "title": "Check current suitability applicability",
        "objective": "Check exact definition evidence and current applicability",
        "prompt": "Does actual suitability or established-reuse evidence cover this exact definition and current work?",
        "reason": {
            "required": True,
            "prompt": "Cite actual definition evidence, current target and applicability gaps.",
        },
        "options": [
            {
                "id": "current",
                "label": "Current pass",
                "criteria": "All due suitability facts pass.",
                "guards": guards,
            },
            {
                "id": "reassess",
                "label": "Reassess",
                "criteria": "The target or basis is stale, incomplete or negative.",
            },
        ],
    }
    entry = document["graph"]["entry"]
    document["graph"]["entry"] = record
    document["graph"]["nodes"][0:0] = [
        {"id": record, "use": record, "next": decision},
        {
            "id": decision,
            "use": decision,
            "evidence_from": [
                {"node": record, "required": True, "items": list(fields)}
            ],
            "routes": {
                "current": {"to": entry, "effect": "advance"},
                "reassess": {"to": record, "effect": "rework"},
            },
        },
    ]
    mapping["nodes"][record] = {
        "kind": "action",
        "role": "coordinator",
        "effects": [],
        "capabilities": [{"signature": BOOTSTRAP_SIGNATURE, "fields": {}}],
    }
    mapping["nodes"][decision] = {
        "kind": "decision",
        "role": "coordinator",
        "effects": [],
        "capabilities": [],
    }
    return document, mapping


def add_pair_bootstrap(base, binding):
    """Derive the Base prefix while preserving the Anchor and its continuation."""
    base, binding = copy.deepcopy(base), copy.deepcopy(binding)
    base, mapping = add_bootstrap(base, {"nodes": binding["nodes"]["base"]})
    record, decision = "suitability-bootstrap", "suitability-applicability"
    definitions = base["node_definitions"]
    items = definitions[record]["items"]
    item = next(row for row in items if row["id"] == "suitability-current")
    item.update(
        operation_id=BOOTSTRAP_OPERATION_V3,
        operation_digest=BOOTSTRAP_DIGEST_V3,
        help=BOOTSTRAP_MEANING_V3,
    )
    for option in definitions[decision]["options"]:
        for guard in option.get("guards", []):
            guard["evidence"]["scope"] = "local"
    placement = base["graph"]["nodes"][1]
    for evidence in placement["evidence_from"]:
        evidence["scope"] = "local"
    binding["nodes"]["base"] = mapping["nodes"]
    declaration = binding["nodes"]["base"][record]
    declaration["effects"] = ["evidence"]
    declaration["capabilities"] = [
        {
            "signature": BOOTSTRAP_SIGNATURE_V3,
            "fields": {
                row["id"]: {
                    "scope": "local",
                    "document": "base",
                    "node": record,
                    "item": row["id"],
                }
                for row in items
            },
        }
    ]
    binding["nodes"]["base"][decision]["effects"] = ["control"]
    signature = capability_signatures(3)[BOOTSTRAP_SIGNATURE_V3]
    binding.setdefault("capability_definitions", {})[BOOTSTRAP_SIGNATURE_V3] = signature
    binding.setdefault("semantic_contracts", {}).update(
        bootstrap_contracts({name: definitions[name] for name in (record, decision)})
    )
    return base, binding


def bootstrap_contracts(definitions=None):
    if definitions is None:
        base, _ = add_pair_bootstrap(
            {"graph": {"nodes": [], "entry": "original"}, "node_definitions": {}},
            {"nodes": {"base": {}}},
        )
        definitions = base["node_definitions"]
    return {
        sha256(canonical_json(definition)): {
            "roles": ["coordinator"],
            "effect": "evidence" if definition["type"] == "action" else "control",
            "basis": {
                "native_id": "aquarium-suitability-v3",
                "native_version": "1",
                "definition": name,
                "authority": "adaptive_suitability.add_pair_bootstrap",
            },
        }
        for name, definition in definitions.items()
    }


def current_basis(
    repository, assignment, *, in_session=False, source_reader=None, generation=3
):
    """Original sources and current ordinary plan remain the requirements authority."""
    if source_reader is not None and not in_session:
        raise BundleError("invalid-input", "Source recovery is in-session only")
    criteria = requirements(
        repository,
        assignment,
        verify_sources=not in_session,
        source_reader=source_reader,
    )
    if in_session:
        approved = assignment["target"]["prepared_definition"]["coverage_plan"][
            "criteria"
        ]
        if criteria != approved:
            raise BundleError(
                "reassessment-required",
                "Current extracted original requirements differ from the approved basis",
            )
    if not in_session:
        prepared = assignment["target"]["prepared_definition"]
        if (
            source_authority(repository, assignment, generation=generation)
            != prepared["coverage_plan"]["source_authority"]
        ):
            raise BundleError(
                "reassessment-required",
                "Managed source authority changed after preparation",
            )
    plan = assignment["target"]["procedure_plan"]
    qualification = object_value(
        assignment["target"].get("qualification_context", {}), "qualification_context"
    )
    review = object_value(assignment["authority"].get("review", {}), "authority.review")
    live = {
        "consumed",
        "remaining",
        "assessment_ordinal",
        "review_ordinal",
        "pending_operation",
        "session",
        "native",
        "consumed_review_authority",
        "remaining_review_authority",
        "last_operation",
    }
    static_authority = {
        key: copy.deepcopy(assignment["authority"][key])
        for key in ("allowed", "excluded", "effects")
        if key in assignment["authority"]
    }
    static_authority["review"] = {
        key: copy.deepcopy(value) for key, value in review.items() if key not in live
    }
    return {
        "work": copy.deepcopy(assignment["work"]),
        "criteria": criteria,
        "success_criteria": copy.deepcopy(assignment["success_criteria"]),
        "plan": copy.deepcopy(plan),
        "authority": static_authority,
        "base": copy.deepcopy(assignment["target"].get("base")),
        "qualification_context": {
            key: copy.deepcopy(value)
            for key, value in qualification.items()
            if key
            in {
                "operation_contracts",
                "signatures",
                "goal_kind",
                "workflow_owner",
                "due_capabilities",
                "required_endpoints",
                "criterion_capacity",
                "review_required",
                "expected_outcome",
            }
        },
    }


def suitability_target(binding, basis, *, combined_task_plan=False, coverage_plan=None):
    identity = (
        {part: copy.deepcopy(binding[part]) for part in ("base", "group")}
        if binding["schema"] == BINDING_V3
        else {"procedure": copy.deepcopy(binding["procedure"])}
    )
    return {
        "candidate": {
            "bundle_id": definition_id(binding),
            **identity,
        },
        "basis": basis,
        "coverage_plan": copy.deepcopy(coverage_plan),
        "timing": "pre-start",
        "scopes": [
            "procedure-suitability",
            *(["task-plan"] if combined_task_plan else []),
        ],
    }


def evaluator_assignment(assignment, target, assessment_requirements=None):
    result = copy.deepcopy(assignment)
    result.update(
        role="evaluator",
        purpose="Assess exact Procedure suitability before native start",
        checkpoint="pre-start-procedure-suitability",
        instructions="Report only. Reconcile complete original sources and compound criteria with the exact candidate and selected reviews/effects. Assess the execution definition, not future product completion. Preserve independent role and authority. Return aquarium.evaluator-assessment/v3 with this exact target; unknown evidence cannot pass. If a new discriminator or planning-output semantic contract needs establishment, include applicability.operation_contracts keyed by its exact operation-definition digest, with the exact retained contract and readable supporting evidence. This is part of the same due assessment, never proof that an agent executed.",
        deliverables=["Exact current independent suitability assessment"],
    )
    result["target"]["preparation_native_context"] = copy.deepcopy(result["native"])
    if "group" in target["candidate"]:
        result["target"].pop("suitability_assignment", None)
    result["native"] = {
        "harness": result["native"].get("harness", "unknown"),
        "assigned_agent": "unknown",
        "lifecycle": "not-dispatched",
    }
    result["target"]["procedure_suitability"] = target
    result["target"]["assessment_requirements"] = copy.deepcopy(
        assessment_requirements or {}
    )
    result["authority"]["allowed"] = [
        "Read approved original sources and exact execution-definition bytes",
        "Return independent report-only suitability assessment",
    ]
    result["authority"]["excluded"] = list(
        dict.fromkeys(
            result["authority"].get("excluded", [])
            + ["Mutation", "Native start or advance", "Authority changes"]
        )
    )
    # Keep available pre-session context truthful; do not invent a future node,
    # attempt, actor identity or successful execution.
    result["evidence"] = list(result.get("evidence", [])) + [copy.deepcopy(target)]
    return result


def assess_current(report, target):
    if (
        not isinstance(report, dict)
        or report.get("schema") != "aquarium.evaluator-assessment/v3"
    ):
        raise BundleError(
            "not-established",
            "Actual ordinary independent Evaluator assessment is required",
        )
    report_target = object_value(report.get("target"), "Evaluator target")
    if report_target.get("procedure_suitability") != target:
        raise BundleError(
            "reassessment-required", "Suitability target or original basis changed"
        )
    phase_pass = report.get("checkpoint_result") == "pass"
    if report.get("checkpoint_result") not in (None, "pass") or (
        not phase_pass and report.get("verdict") != "pass"
    ):
        raise BundleError(
            "not-established", "Due suitability checkpoint has not passed"
        )
    gaps = report.get("gaps")
    if not isinstance(gaps, list):
        raise BundleError("invalid-input", "Ordinary Evaluator gaps must be a list")
    if any(
        isinstance(gap, dict) and gap.get("scope") in target["scopes"] for gap in gaps
    ):
        raise BundleError("not-established", "Due suitability gaps remain")
    # Ordinary applicability may be prose or structured evidence. Exact target
    # equality and current source reconciliation establish its mechanical basis;
    # no private report dialect or completed product is required at this phase.
    applicability = report.get("applicability")
    if not isinstance(applicability, (dict, str, list)) or not applicability:
        raise BundleError(
            "not-established", "Current assessment applicability is unestablished"
        )
    if isinstance(applicability, dict) and applicability.get("status", "pass") not in (
        "pass",
        "current",
        "applicable",
    ):
        raise BundleError(
            "not-established", "Assessment explicitly lacks current applicability"
        )
    rows = report.get("criteria")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise BundleError(
            "invalid-input", "Evaluator criteria must be ordinary criterion rows"
        )

    def indexed(values):
        result = {}
        for row in values:
            identifier = row.get("id", row.get("criterion"))
            if not isinstance(identifier, str) or identifier in result:
                raise BundleError(
                    "invalid-input", "Criterion identities must be unambiguous"
                )
            if "state" in row and "status" in row and row["state"] != row["status"]:
                raise BundleError(
                    "invalid-input", "Criterion state renderings contradict"
                )
            result[identifier] = row
        return result

    def established(row, *, global_row=True):
        if not row:
            return False
        evidence = isinstance(row.get("evidence"), (str, list, dict)) and bool(
            row["evidence"]
        )
        state = row.get("state", row.get("status"))
        if state == "met":
            return evidence
        if state == "not-applicable":
            return (
                evidence
                and isinstance(row.get("reason"), str)
                and bool(row["reason"].strip())
            )
        # A nonfinal scoped pass preserves truthful global future gaps. The
        # Evaluator's phase result covers definition/plan fit, not product delivery.
        return (
            global_row
            and phase_pass
            and state in ("unmet", "unverified")
            and bool(evidence or row.get("reason") or row.get("gap"))
        )

    by_id = indexed(rows)
    if "checkpoint_criteria" in report:
        checkpoint_rows = report["checkpoint_criteria"]
        if not isinstance(checkpoint_rows, list) or any(
            not isinstance(row, dict) for row in checkpoint_rows
        ):
            raise BundleError(
                "invalid-input", "Scoped checkpoint criteria must be ordinary rows"
            )
        for row in indexed(checkpoint_rows).values():
            if not established(row, global_row=False):
                raise BundleError(
                    "not-established", "A due checkpoint criterion lacks passage"
                )
    for identifier, criterion in target["basis"]["criteria"].items():
        row = by_id.get(identifier)
        if not established(row):
            raise BundleError(
                "not-established",
                "An original suitability criterion lacks current evidence",
                {"criterion": identifier},
            )
        parts = row.get("parts", [])
        if not isinstance(parts, list) or any(
            not isinstance(part, dict) for part in parts
        ):
            raise BundleError(
                "invalid-input", "Compound Evaluator criteria must be rows"
            )
        supplied = indexed(parts)
        for part in criterion["parts"]:
            actual = supplied.get(part["id"])
            if (
                actual is None
                and len(criterion["parts"]) == 1
                and part["id"] == "whole"
            ):
                actual = row
            if not established(actual):
                raise BundleError(
                    "not-established",
                    "A compound suitability obligation lacks evidence",
                    {"criterion": identifier, "part": part["id"]},
                )
    return report


def bootstrap_import(document, binding, target, report):
    assess_current(report, target)
    records = []
    for node, declaration in binding["nodes"].items():
        for cap in declaration["capabilities"]:
            if cap["signature"] == BOOTSTRAP_SIGNATURE:
                records.append((node, cap["fields"]))
    if len(records) != 1 or records[0][0] != document["graph"]["entry"]:
        raise BundleError(
            "not-established",
            "New definition lacks its initial suitability recording capability",
        )
    node, aliases = records[0]
    values = {
        "suitability-target": json.dumps(
            {
                "bundle_id": target["candidate"]["bundle_id"],
                "target_sha256": sha256(canonical_json(target)),
            },
            sort_keys=True,
        ),
        "suitability-timing": "pre-start",
        "suitability-verdict": "pass",
        "suitability-unmet": 0,
        "suitability-unverified": 0,
        "suitability-current": {
            "outcome": "pass",
            "operation_id": BOOTSTRAP_OPERATION,
            "operation_digest": BOOTSTRAP_DIGEST,
        },
    }
    return {
        "node": node,
        "artifact_evidence": {
            aliases.get("suitability-assessment", "suitability-assessment"): report
        },
        "native_attachment": "Use the actual ordinary delivery or its authorized projection through native item.attach; this output asserts no ArtifactValue or location.",
        "items": {aliases.get(key, key): value for key, value in values.items()},
        "limits": "Actual ordinary report import only; no agent execution or approval is attested by this helper.",
    }


def operation_proofs(report, document, binding, *, group=None):
    """Consume optional semantic evidence only after exact ordinary assessment."""
    applicability = report.get("applicability", {})
    proofs = (
        applicability.get("operation_contracts", {})
        if isinstance(applicability, dict)
        else {}
    )
    proofs = object_value(proofs, "Assessment operation contracts")
    definitions = {
        sha256(canonical_json(value))
        for member in ((document, group) if group is not None else (document,))
        for value in member["node_definitions"].values()
    }
    verified = {}
    for digest, row in proofs.items():
        contract = binding.get("semantic_contracts", {}).get(digest)
        evidence = row.get("evidence") if isinstance(row, dict) else None
        pending = [evidence]
        readable = False
        while pending:
            value = pending.pop()
            if isinstance(value, str) and value.strip():
                readable = True
                break
            if isinstance(value, list):
                pending.extend(value)
            elif isinstance(value, dict):
                pending.extend(value.values())
        if (
            digest not in definitions
            or contract is None
            or not isinstance(row, dict)
            or row.get("contract") != contract
            or not readable
        ):
            raise BundleError(
                "not-established",
                "Operation semantics lack exact retained contract and supporting evidence",
                {"operation": digest},
            )
        verified[digest] = copy.deepcopy(contract)
    return verified


def qualify_prepared(
    repository,
    assignment,
    *,
    client,
    assessment=None,
    retain=False,
    combined_task_plan=False,
    source_path=None,
    group_path=None,
    binding_path=None,
    in_session=False,
    source_reader=None,
    generation=3,
):
    from adaptive_entrypoint import generation_for

    assignment = object_value(assignment, "Ordinary assignment")
    target = object_value(assignment.get("target"), "Assignment target")
    plan = object_value(target.get("procedure_plan", {}), "Procedure plan")
    generation_for(generation, plan.get("generation"))
    return qualify_prepared_pair(
        repository,
        assignment,
        client=client,
        assessment=assessment,
        retain=retain,
        combined_task_plan=combined_task_plan,
        source_path=source_path,
        group_path=group_path,
        binding_path=binding_path,
        in_session=in_session,
        source_reader=source_reader,
    )


def check_evaluator_attribution(expected, report):
    """Use the Coordinator's dispatched identity, never the report's claimed identity."""
    expected_native = expected.get("native")
    observed = report.get("native")
    author = expected["target"].get("preparation_native_context")
    if not all(
        isinstance(value, dict) for value in (expected_native, observed, author)
    ):
        return False

    def concrete(value):
        return isinstance(value, str) and value.strip() and value != "unknown"

    def handle_field(field):
        return field in ("handle", "assigned_agent") or field.endswith("_handle")

    def handles(attribution):
        return {
            value
            for field, value in attribution.items()
            if handle_field(field) and concrete(value)
        }

    identity_fields = ("public_handle", "session_id", "session")
    pinned = {
        field: expected_native[field]
        for field in identity_fields
        if concrete(expected_native.get(field))
    }
    author_sessions = {
        author[field]
        for field in ("session_id", "session")
        if concrete(author.get(field))
    }
    dispatch_reference = expected_native.get("dispatch_reference")
    writer_dispatch = author.get("dispatch_reference")
    if handles(author) & handles(expected_native):
        return False
    for attribution in (report, observed):
        if "dispatch_reference" in attribution and (
            attribution["dispatch_reference"] != dispatch_reference
            or (concrete(writer_dispatch) and dispatch_reference == writer_dispatch)
        ):
            return False
        for field, value in attribution.items():
            if (
                handle_field(field)
                and value != expected_native.get(field)
                and (field in expected_native or value != "unknown")
            ):
                return False

    # Only the separately supplied Coordinator record can attest dispatch when IDs
    # are unavailable. An undispatched assignment or the report alone cannot.
    corroborated_unknown = (
        expected_native.get("lifecycle") == "dispatched"
        and concrete(dispatch_reference)
        and dispatch_reference != writer_dispatch
        and any(
            expected_native.get(field) == observed.get(field) == "unknown"
            for field in (*identity_fields, "assigned_agent")
        )
    )
    return bool(
        (pinned or corroborated_unknown)
        and concrete(expected_native.get("harness"))
        and observed.get("harness") == expected_native["harness"]
        and all(observed.get(field) == value for field, value in pinned.items())
        and all(
            not concrete(observed.get(field)) or observed[field] == pinned.get(field)
            for field in identity_fields
        )
        and (
            "public_handle" in pinned
            or not author_sessions.intersection(pinned.values())
        )
    )


def assess_pair_report(report, target, *, expected_assignment):
    """Check the independent attribution and exact issued v3 checkpoint."""
    checkpoint = "pre-start-procedure-suitability"
    if not isinstance(report, dict):
        raise BundleError("not-established", "Independent Evaluator report is missing")
    issued = report.get("assignment")
    native = report.get("native")
    if (
        report.get("role") != "evaluator"
        or not isinstance(native, dict)
        or native.get("role", "evaluator") != "evaluator"
        or not isinstance(issued, dict)
        or issued.get("schema") != "aquarium.assignment/v3"
        or issued.get("role") != "evaluator"
        or issued.get("checkpoint") != checkpoint
        or report.get("checkpoint") != checkpoint
        or not isinstance(issued.get("target"), dict)
        or issued["target"].get("procedure_suitability") != target
        or issued.get("work") != target["basis"]["work"]
        or report.get("work") != issued["work"]
        or not isinstance(expected_assignment, dict)
        or issued != expected_assignment
        or not check_evaluator_attribution(expected_assignment, report)
    ):
        raise BundleError(
            "not-established",
            "Report needs attribution to the current independent Evaluator assignment and checkpoint",
        )
    return assess_current(report, target)


def check_pair_assessment_target(binding, target):
    if target.get("candidate") != {
        "bundle_id": definition_id(binding),
        "base": binding["base"],
        "group": binding["group"],
    }:
        raise BundleError("source-drift", "Suitability assessment names another pair")


def pair_bootstrap_import(
    base, binding, target, report, *, expected_assignment, timing="pre-start"
):
    check_pair_assessment_target(binding, target)
    assess_pair_report(report, target, expected_assignment=expected_assignment)
    entry = base["graph"]["entry"]
    records = [
        (node, cap)
        for node, declaration in binding["nodes"]["base"].items()
        for cap in declaration["capabilities"]
        if cap["signature"] == BOOTSTRAP_SIGNATURE_V3
    ]
    if len(records) != 1 or records[0][0] != entry:
        raise BundleError(
            "not-established", "Changed pair lacks pre-Anchor suitability bootstrap"
        )
    aliases = {name: ref["item"] for name, ref in records[0][1]["fields"].items()}
    values = {
        "suitability-target": json.dumps(
            {
                "bundle_id": target["candidate"]["bundle_id"],
                "target_sha256": sha256(canonical_json(target)),
            },
            sort_keys=True,
        ),
        "suitability-timing": timing,
        "suitability-verdict": "pass",
        "suitability-unmet": 0,
        "suitability-unverified": 0,
        "suitability-current": {
            "outcome": "pass",
            "operation_id": BOOTSTRAP_OPERATION_V3,
            "operation_digest": BOOTSTRAP_DIGEST_V3,
        },
    }
    return {
        "document": "base",
        "node": entry,
        "items": {aliases[key]: value for key, value in values.items()},
        "artifact_evidence": {aliases["suitability-assessment"]: report},
    }


def v3_assessment_requirements(base, group, binding, structural):
    return {
        "operation_contracts": {
            sha256(canonical_json(definition)): binding["semantic_contracts"][
                sha256(canonical_json(definition))
            ]
            for document in (base, group)
            for definition in document["node_definitions"].values()
            if sha256(canonical_json(definition))
            in binding.get("semantic_contracts", {})
        },
        "scope": ["procedure-suitability"],
        "operations": structural.get("operations", {}),
        "obligations": structural.get("obligations", []),
    }


def qualify_prepared_pair(
    repository,
    assignment,
    *,
    client,
    assessment,
    retain,
    combined_task_plan,
    source_path,
    group_path,
    binding_path,
    in_session,
    source_reader,
):
    from adaptive_bundles import resolve_bundle

    repository = Path(repository).resolve()
    if client.generation != 3 or Path(client.repository).resolve() != repository:
        raise BundleError(
            "unsafe", "Pair qualification requires the selected v3 worktree"
        )
    prepared = object_value(
        assignment["target"]["prepared_definition"], "prepared_definition"
    )
    if prepared.get("generation") != 3:
        raise BundleError("incompatible", "Prepared target is not a v3 pair")
    paths = (
        Path(source_path or prepared["source_path"]),
        Path(group_path or prepared["group_path"]),
        Path(binding_path or prepared["binding_path"]),
    )
    source, group_source, binding_bytes = (
        read_regular(repository, path) for path in paths
    )
    binding = parse_definition(binding_bytes)
    keys = pair_key(binding)
    if definition_id(binding) != prepared["bundle_id"] or any(
        binding[part] != prepared[part] or sha256(raw) != binding[part]["source_sha256"]
        for part, raw in (("base", source), ("group", group_source))
    ):
        raise BundleError("source-drift", "Exact prepared pair differs")
    if combined_task_plan and binding["family"] != "task":
        raise BundleError(
            "incompatible", "Only due Task planning can combine suitability"
        )
    grant = retention_scope(repository, assignment, client) if retain else None
    checked = client.preview_pair(*paths[:2])
    if (checked["base_key"], checked["group_key"]) != keys or any(
        checked[part]["source_sha256"] != binding[part]["source_sha256"]
        for part in ("base", "group")
    ):
        raise BundleError("source-drift", "Native pair differs from prepared selection")
    base, group = (
        native_document(source, BASE_V3),
        native_document(group_source, GROUP_V1),
    )
    normalized = checked["base"]["document"], checked["group"]["document"]
    basis = current_basis(
        repository,
        assignment,
        in_session=in_session,
        source_reader=source_reader,
        generation=3,
    )
    coverage = prepared["coverage_plan"]
    fit_pair(assignment, basis["criteria"], base, group, binding, coverage["coverage"])
    target = suitability_target(
        binding, basis, combined_task_plan=combined_task_plan, coverage_plan=coverage
    )
    known = False
    try:
        record, _ = known_source(source, group_source=group_source, generation=3)
        known = prepared["kind"] == "reuse" and record["binding"] == binding
    except BundleError as error:
        if error.code != "not-established":
            raise
    reused = False
    prior = prepared.get("prior_suitability")
    dispatched = assignment["target"].get("suitability_assignment")
    if (
        not known
        and prepared["kind"] == "reuse"
        and prior is not None
        and assessment is None
    ):
        roots = (
            assignment["authority"]
            .get("preparation", {})
            .get("roots", assignment["target"]["procedure_plan"]["discovery_roots"])
        )
        resolved = resolve_bundle(
            repository,
            roots,
            keys,
            native_identity=client.pair_identity,
            generation=3,
            bundle_id=definition_id(binding),
        )
        if (
            resolved["status"] != "resolved"
            or resolved["binding"] != binding
            or resolved["source"] != source
            or resolved["group_source"] != group_source
        ):
            raise BundleError(
                "not-established", "Prior report requires exact retained pair"
            )
        prior_target = object_value(
            object_value(dispatched, "Prior issued Evaluator assignment")["target"].get(
                "procedure_suitability"
            ),
            "Prior issued suitability target",
        )
        if prior_target["candidate"] != target["candidate"]:
            raise BundleError("reassessment-required", "Prior suitability pair differs")
        assess_pair_report(prior, prior_target, expected_assignment=dispatched)
        reused = True
        if in_session and prepared.get("reuse_basis") != basis:
            raise BundleError(
                "reassessment-required",
                "Established reuse basis changed",
                reassessment_route(base, binding, group=group),
            )
    if not (known or reused):
        bootstrap = binding["nodes"]["base"].get(base["graph"]["entry"], {})
        if not any(
            cap["signature"] == BOOTSTRAP_SIGNATURE_V3
            for cap in bootstrap.get("capabilities", [])
        ):
            raise BundleError(
                "not-established", "Changed pair lacks its v3 suitability bootstrap"
            )

    def prove(verified=None):
        return qualify(
            base,
            binding,
            group=group,
            normalized_pair=normalized,
            context=basis["qualification_context"],
            verified_operation_contracts=verified,
        )

    structural = prove()
    issued = evaluator_assignment(
        assignment, target, v3_assessment_requirements(base, group, binding, structural)
    )
    if assessment is not None:
        if not isinstance(dispatched, dict) or {
            name: value for name, value in dispatched.items() if name != "native"
        } != {name: value for name, value in issued.items() if name != "native"}:
            raise BundleError(
                "not-established",
                "Current independent Evaluator dispatch differs from the issued assignment",
            )
        assess_pair_report(assessment, target, expected_assignment=dispatched)
    proof_report = assessment or (prior if reused else None)
    verified = (
        operation_proofs(proof_report, base, binding, group=group)
        if proof_report is not None
        else {}
    )
    if verified:
        structural = prove(verified)
    pending = (
        structural["status"] == "not-established"
        and all(row["property"] == "operation-proof" for row in structural["issues"])
        and not (known or reused or assessment)
    )
    if structural["status"] != "compatible" and not pending:
        raise BundleError(
            structural["status"], "Pair suitability structure failed", structural
        )
    if not (known or reused or assessment):
        if in_session:
            raise BundleError(
                "reassessment-required",
                "Retrieve the due independent current report",
                reassessment_route(base, binding, group=group),
            )
        return {
            "status": "assessment-required",
            "structural": structural,
            "target": target,
            "assignment": issued,
        }
    bootstrap = None
    if not known:
        bootstrap = pair_bootstrap_import(
            base,
            binding,
            prior_target if reused else target,
            prior if reused else assessment,
            timing="established-reuse" if reused else "pre-start",
            expected_assignment=dispatched,
        )

    def recheck(raw, actual, *, group_source):
        if (
            (raw, group_source, actual) != (source, source_group, binding)
            or tuple(read_regular(repository, path) for path in paths)
            != (source, source_group, binding_bytes)
            or current_basis(
                repository,
                assignment,
                in_session=in_session,
                source_reader=source_reader,
                generation=3,
            )
            != basis
        ):
            raise BundleError(
                "reassessment-required", "Exact suitability pair or basis drifted"
            )
        if proof_report is not None:
            assess_pair_report(
                proof_report,
                prior_target if reused else target,
                expected_assignment=dispatched,
            )
            if operation_proofs(proof_report, base, binding, group=group) != verified:
                raise BundleError("reassessment-required", "Operation proof changed")

    source_group = group_source
    recheck(source, binding, group_source=source_group)
    retained = None
    if grant is not None:
        retained = publish_bundle(
            repository,
            grant["roots"],
            grant["write_root"],
            source,
            binding,
            group_source=source_group,
            qualify=recheck,
            native_identity=client.pair_identity,
            generation=3,
        )
    return {
        "status": "qualified-known" if known or reused else "qualified",
        "binding": binding,
        "structural": structural,
        "target": target,
        "bootstrap": bootstrap,
        "retention": retained,
        "activation": "not-performed",
    }


def assessment_requirements(document, binding):
    """Describe exact proof inputs for the already due ordinary assessment."""
    contracts = binding.get("semantic_contracts", {})
    definitions = document["node_definitions"]
    operations = {
        sha256(canonical_json(definition)) for definition in definitions.values()
    }
    claims = {
        digest: copy.deepcopy(contract)
        for digest, contract in contracts.items()
        if digest in operations
        and (contract.get("discriminators") or contract.get("output_scopes"))
    }
    signatures = {
        **capability_signatures(),
        **binding.get("capability_definitions", {}),
    }
    bounded = []
    for placement in document["graph"]["nodes"]:
        node = placement["id"]
        items = {
            item["id"]: item for item in definitions[placement["use"]].get("items", [])
        }
        fields = set()
        for capability in binding["nodes"][node]["capabilities"]:
            signature = signatures.get(capability["signature"], {})
            for candidate in [signature, *guarantee_minima(signature)]:
                fields.update(
                    capability["fields"].get(item, item)
                    for item in candidate.get("criterion_counts", [])
                )
        for field in sorted(fields):
            if field in items and "maximum" in items[field]:
                bounded.append(
                    {"node": node, "item": field, "maximum": items[field]["maximum"]}
                )
    return {
        "operation_contracts": claims,
        "operation_contracts_report_field": "applicability.operation_contracts",
        "operation_contracts_scope": "Establish any unestablished claims using these exact retained contracts and current readable evidence; established native contracts and supported derivations need no new proof.",
        "criterion_capacity": {
            "bounded_fields": bounded,
            "report_field": "applicability.criterion_capacity",
            "basis": "Exact current original criteria, including all compound parts",
        },
        "evidence_scope": "Include any due proof in this same current affected ordinary report; this description supplies no proof or authority and requests no additional Evaluator or bootstrap.",
    }


def reassessment_route(document, binding, *, group=None):
    """Describe an existing source capability; never dispatch or replace a session."""
    from adaptive_definitions import ASSETS

    if binding["schema"] == BINDING_V3:
        from adaptive_definitions import operation_contracts

        operations = operation_contracts(3)
        available = []
        for part, member in (("base", document), ("group", group)):
            for row in member["graph"]["nodes"]:
                declaration = binding["nodes"][part][row["id"]]
                definition = member["node_definitions"][row["use"]]
                contract = operations.get(sha256(canonical_json(definition)), {})
                if declaration["role"] == "evaluator" and "task-plan" in contract.get(
                    "checkpoint_scopes", []
                ):
                    available.append({"document": part, "node": row["id"]})
        return {
            "status": "existing-planning-evaluator"
            if available
            else "missing-topology",
            "nodes": available,
            "next_owner": "Coordinator",
            "required_scope": ["affected-planning", "procedure-suitability"],
        }
    operations = json.loads(
        (ASSETS / "adaptive/operation-contracts-v2.json").read_text()
    )
    operations.update(binding.get("semantic_contracts", {}))
    available = []
    placements = {node["id"]: node for node in document["graph"]["nodes"]}
    contracts = {
        node: operations.get(
            sha256(canonical_json(document["node_definitions"][placement["use"]])), {}
        )
        for node, placement in placements.items()
    }
    for node, declaration in binding["nodes"].items():
        if declaration["role"] != "evaluator" or "task-plan" not in contracts[node].get(
            "checkpoint_scopes", []
        ):
            continue
        selected, other_work = False, False
        for row in placements[node].get("evidence_from", []):
            source = contracts[row["node"]]
            planning = [
                item
                for item, scope in source.get("output_scopes", {}).items()
                if scope == "task-plan" and ("items" not in row or item in row["items"])
            ]
            selected |= bool(planning) and row.get("required", True)
            other_work |= (
                row.get("required", True)
                and source.get("effect") == "work"
                and not planning
            )
        if selected and not other_work:
            available.append(node)
    return {
        "status": "existing-planning-evaluator" if available else "missing-topology",
        "nodes": available,
        "next_owner": "Coordinator",
        "required_scope": ["affected-planning", "procedure-suitability"],
        "assessment_requirements": assessment_requirements(document, binding),
        "same_operation_retrieval": "Recover a pending actual result before assigning replacement assessment",
        "replacement": "Not authorized by reassessment; use the shared consented atomic path only for missing topology.",
    }


def resolver_scope(repository, assignment, roots):
    """Keep a disclosed resolver domain complete without requiring write authority."""
    preparation = assignment.get("authority", {}).get("preparation", {})
    if not isinstance(preparation, dict) or "roots" not in preparation:
        return
    declared = roots_for(repository, preparation["roots"])
    searched = roots_for(repository, roots)
    if any(root not in searched for root in declared):
        raise BundleError(
            "not-established", "Resolver search omits a disclosed definition root"
        )


def retention_scope(repository, assignment, client, *, roots=None, write_root=None):
    grant = assignment["authority"].get("preparation")
    if not isinstance(grant, dict) or grant.get("native_authoring") is not True:
        raise BundleError(
            "authority-required",
            "Current envelope does not cover local execution-definition retention",
        )
    if Path(client.repository).resolve() != Path(repository).resolve():
        raise BundleError("unsafe", "Retention native proof uses another worktree")
    approved = roots_for(repository, grant["roots"])
    selected = roots_for(repository, roots if roots is not None else grant["roots"])
    resolver_scope(repository, assignment, selected)
    target = contained(
        repository, Path(write_root if write_root is not None else grant["write_root"])
    )
    if (
        target not in approved
        or target != contained(repository, Path(grant["write_root"]))
        or any(root not in approved for root in selected)
    ):
        raise BundleError(
            "authority-required", "Retention locations differ from the disclosed scope"
        )
    return grant


def established_reuse(
    repository,
    source,
    binding,
    *,
    client,
    roots,
    prior,
    context=None,
    criteria=None,
    execution_info=False,
):
    """Establish retained definition reuse, not current product/assessment success."""
    from adaptive_bundles import resolve_bundle

    if client is None:
        raise BundleError(
            "not-established",
            "Plan-only cannot run the native proof for retained adaptive reuse",
            {"candidate_reuse_pending": True},
        )
    if Path(client.repository).resolve() != Path(repository).resolve():
        raise BundleError("unsafe", "Reuse native proof uses another worktree")
    resolved = resolve_bundle(
        repository,
        roots,
        native_key(binding),
        native_identity=client.identity,
        bundle_id=definition_id(binding),
    )
    if resolved["status"] != "resolved":
        raise BundleError(
            resolved["status"],
            "Adaptive reuse needs an intact exact already-retained bundle",
            resolved,
        )
    if resolved["source"] != source or resolved["binding"] != binding:
        raise BundleError(
            "source-drift", "Adaptive reuse differs from retained exact bytes"
        )
    target = object_value(
        object_value(prior, "Prior ordinary assessment").get("target"),
        "Prior assessment target",
    ).get("procedure_suitability")
    target = object_value(target, "Prior suitability scope")
    if target.get("candidate") != {
        "bundle_id": definition_id(binding),
        "procedure": binding["procedure"],
    }:
        raise BundleError(
            "not-established",
            "Prior suitability does not establish this exact definition",
        )
    assess_current(prior, target)
    document = yaml.safe_load(source)
    verified = operation_proofs(prior, document, binding)
    context = {} if context is None else copy.deepcopy(context)
    context.pop("criterion_capacity", None)
    capacity = (
        prior.get("applicability", {}).get("criterion_capacity")
        if isinstance(prior.get("applicability"), dict)
        else None
    )
    if capacity is not None and (
        isinstance(capacity, dict)
        and type(capacity.get("value")) is int
        and criteria is not None
        and capacity.get("basis") == criteria
        and capacity["value"] >= sum(len(row["parts"]) for row in criteria.values())
        and capacity.get("evidence")
    ):
        context["criterion_capacity"] = capacity["value"]
    for invocation, retained in [
        ("operation_contracts", "semantic_contracts"),
        ("signatures", "capability_definitions"),
    ]:
        if any(
            binding.get(retained, {}).get(key) != value
            for key, value in context.get(invocation, {}).items()
        ):
            raise BundleError(
                "not-established", "Reuse semantic definitions are not retained"
            )
    result = qualify(
        document,
        binding,
        context=context,
        verified_operation_contracts=verified,
        execution_info=execution_info,
    )
    if result["status"] != "compatible":
        raise BundleError(
            result["status"], "Current reused structure is unqualified", result
        )
    if not any(
        cap["signature"] == BOOTSTRAP_SIGNATURE
        for node in binding["nodes"].values()
        for cap in node["capabilities"]
    ):
        raise BundleError(
            "not-established",
            "This retained source lacks a supported established-reuse bootstrap contract",
        )
    bootstrap = next(
        (node, cap)
        for node, declaration in binding["nodes"].items()
        for cap in declaration["capabilities"]
        if cap["signature"] == BOOTSTRAP_SIGNATURE
    )
    placement, capability = bootstrap
    native_node = next(
        node for node in document["graph"]["nodes"] if node["id"] == placement
    )
    timing_id = capability["fields"].get("suitability-timing", "suitability-timing")
    timing = next(
        item
        for item in document["node_definitions"][native_node["use"]]["items"]
        if item["id"] == timing_id
    )
    if "established-reuse" not in timing.get("choices", []):
        raise BundleError(
            "not-established",
            "This bootstrap cannot record truthful established-reuse timing",
        )
    return {**resolved, "structural": result, "verified_operation_contracts": verified}


def reuse_import(document, binding, assignment, basis, prior):
    record = next(
        node
        for node, declaration in binding["nodes"].items()
        if any(
            cap["signature"] == BOOTSTRAP_SIGNATURE
            for cap in declaration["capabilities"]
        )
    )
    aliases = next(
        cap["fields"]
        for cap in binding["nodes"][record]["capabilities"]
        if cap["signature"] == BOOTSTRAP_SIGNATURE
    )
    checkpoint = {
        key: copy.deepcopy(assignment.get(key))
        for key in (
            "work",
            "target",
            "authority",
            "procedure",
            "native",
            "evidence",
            "gaps",
        )
    }
    checkpoint.update(
        schema="aquarium.orchestration-checkpoint/v3",
        checkpoint="adequate-established-definition-reuse",
        current_basis=basis,
        prior_definition_assessment=prior,
        current_fit=assignment["target"]["prepared_definition"]["coverage_plan"],
        pending_operations=[],
        next_owner="Original first-due workflow checkpoint",
        limits="Prior independent evidence establishes the unchanged definition; this is current selection/fit evidence, not a new Evaluator or product pass.",
    )
    values = {
        "suitability-target": json.dumps(
            {
                "bundle_id": definition_id(binding),
                "basis_sha256": sha256(canonical_json(basis)),
            },
            sort_keys=True,
        ),
        "suitability-timing": "established-reuse",
        "suitability-verdict": "pass",
        "suitability-unmet": 0,
        "suitability-unverified": 0,
        "suitability-current": {
            "outcome": "pass",
            "operation_id": BOOTSTRAP_OPERATION,
            "operation_digest": BOOTSTRAP_DIGEST,
        },
    }
    return {
        "node": record,
        "artifact_evidence": {
            aliases.get("suitability-assessment", "suitability-assessment"): checkpoint
        },
        "items": {aliases.get(key, key): value for key, value in values.items()},
        "native_attachment": "Attach actual ordinary selection and prior assessment evidence through the supported native artifact contract; no location is asserted.",
    }
