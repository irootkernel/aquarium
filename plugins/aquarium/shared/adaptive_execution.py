"""Map admitted native work to ordinary assignments without executing transitions."""

import copy
import importlib.util
import uuid
from pathlib import Path

import yaml
from adaptive_admission import resume_selected, selection_contract
from adaptive_bundles import BundleError, read_regular, sha256
from adaptive_definitions import (
    canonical_json,
    capability_signatures,
    native_key,
    parse_definition,
)

ACTIVATED = {
    "task-handler": {"task"},
    "epic-handler": {"goal", "validation"},
    "epic-squad": {"goal", "validation"},
    "epic-validator": {"validation"},
    "new-feature": {"design"},
    "new-project": {"design"},
    "refactor": {"design"},
    "war-room": {"diagnosis"},
}
TASK_SKILLS = {
    "task-plan",
    "task-implement",
    "task-refine",
    "task-verify",
    "task-document",
    "task-review",
    "task-close",
}
EPIC_COMMIT_GRANT_KINDS = {
    "member-task": "member",
    "pre-validation-remediation": "correction",
    "validation-remediation": "correction",
    "epic-closeout": "conditional-closeout",
}
HANDLER_FUTURE_SCOPES = ("future", "future-gated", "future (gated)")
# Exact reference leaf ownership, independent of mutable origin source files.
REFERENCE_OPERATION_PHASES = {
    "sha256:6f92e3c26ea47b4e2ab99bbb0709df1f3ad4faa048715fa02cf42dedab2d425a": [
        "task-review"
    ],
    "sha256:0e353dfe8d9a4d25286d0235542649d4336b942bb29d8b486882f34c9d909604": [
        "task-plan"
    ],
    "sha256:652053b65846fea7e59961be6eefaee7f283edc98f83d7f26c66a62ad6b9dbb2": [
        "task-plan"
    ],
    "sha256:88562a5dc9e61f944614f110d2b36d2bd05cb7dfe1d821634aca30dfd330147a": [
        "task-implement"
    ],
    "sha256:ccb3fb0a1e778f9ee2fd62cb9b9a238f29fe1ad56c541b65bb2144c04c2cf7ad": [
        "task-refine"
    ],
    "sha256:b466695fa1366eb1d3d217b1592eb6818afbe42d943c07109e1b1ea8c843873a": [
        "task-verify"
    ],
    "sha256:98245f4d1520d2a8a99eb6c2baadb71d6e6c2b2f853202b5736427fcd2b8c6ff": [
        "task-document"
    ],
    "sha256:435045d71cd11c7f7f1143f5c5a3918864ebef810dcdac17b9000d2be9dbbb42": [
        "task-review"
    ],
}


def ordinary(assignment):
    path = (
        Path(__file__).resolve().parents[1]
        / "skills/goal-evaluator/scripts/ordinary_assignment.py"
    )
    spec = importlib.util.spec_from_file_location("adaptive_ordinary_assignment", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.prepare(assignment)
    except module.AssignmentError as error:
        raise BundleError("invalid-input", str(error)) from error


def invocation_assignment(qualification):
    if not isinstance(qualification, dict) or not isinstance(
        qualification.get("assignment"), dict
    ):
        raise BundleError(
            "invalid-input", "Execution needs its ordinary invocation context"
        )
    assignment = ordinary(qualification["assignment"])
    if not isinstance(assignment["authority"].get("review"), dict):
        raise BundleError(
            "invalid-input", "Execution review authority must be an object"
        )
    return assignment


def require_exact_acceptance_grant(
    acceptance, grant, grants, *, target, owner, epic, task, kind, closeout=False
):
    """Check the acceptance and grant against the owner's established work."""
    grant_id = grant.get("id")
    if (
        acceptance.get("decision") != "approved"
        or acceptance.get("source") not in {"user", "epic-delegation"}
        or not acceptance.get("authority")
        or acceptance.get("target") != target
        or not isinstance(grants, list)
        or not isinstance(grant_id, str)
        or not grant_id.strip()
        or [
            row for row in grants if isinstance(row, dict) and row.get("id") == grant_id
        ]
        != [grant]
        or grant.get("consumed") is not False
        or grant.get("owner") != owner
        or grant.get("epic") != epic
        or grant.get("task") != task
        or kind is None
        or grant.get("kind") != kind
    ):
        raise BundleError(
            "authority-required",
            "Exact acceptance and distinct unconsumed scoped grant are required",
        )
    if grant["kind"] == "conditional-closeout" and (
        acceptance["source"] != "user" or not closeout
    ):
        raise BundleError(
            "authority-required", "Final Epic closeout needs actual user acceptance"
        )
    if closeout and grant["kind"] != "conditional-closeout":
        raise BundleError(
            "authority-required",
            "A member/correction grant cannot settle final Epic closeout",
        )


def handler_acceptance(
    repository, context, *, change_origin, assessments, acceptance, grant
):
    """Consume selected original Handler evidence before checking acceptance and grant."""
    from adaptive_squad import artifact, object_value

    invocation = ordinary(context["assignment"])
    work = invocation["work"]
    owner = "aquarium:epic-handler"
    work_kind = context["work_unit_kind"]
    kind = EPIC_COMMIT_GRANT_KINDS.get(work_kind)
    candidate = context["candidate"]
    paths = context["paths"]
    closeout = work_kind == "epic-closeout"
    identity = {key: work.get(key) for key in ("repository", "roadmap", "epic", "task")}
    expected_origin = {
        **identity,
        "workflow-owner": owner,
        "candidate": candidate,
        "paths": paths,
    }
    if (
        invocation["target"].get("procedure_plan", {}).get("entrypoint")
        != "epic-handler"
        or work.get("workflow_owner") != owner
        or kind is None
        or not isinstance(candidate, str)
        or not candidate.strip()
        or not isinstance(paths, list)
        or not paths
        or any(not isinstance(path, str) or not path.strip() for path in paths)
        or identity["repository"] != str(Path(repository).resolve())
        or not identity["roadmap"]
        or not identity["epic"]
        or "task" not in work
        or (closeout and identity["task"] is not None)
        or (
            work_kind in {"member-task", "pre-validation-remediation"}
            and not identity["task"]
        )
        or not isinstance(change_origin, dict)
        or any(
            key not in change_origin or change_origin[key] != expected
            for key, expected in expected_origin.items()
        )
    ):
        raise BundleError(
            "incompatible", "Handler work and verified change origin differ"
        )

    task_scopes = {
        "Task Evaluator": "task-result",
        "Epic Evaluator": "epic-contribution",
    }
    approved = object_value(
        context.get("assessment_basis"), "Approved Handler assessment basis"
    )
    if (
        approved.get("work_unit_kind") != work_kind
        or approved.get("candidate") != candidate
    ):
        raise BundleError(
            "not-established", "Handler assessment basis is for different work"
        )
    selected = object_value(approved.get("roles"), "Approved Handler role scopes")
    seats = object_value(
        context["assessment_assignments"], "Handler assessment assignments"
    )
    references = object_value(assessments, "Handler original assessment references")
    if any(rows.keys() != task_scopes.keys() for rows in (selected, seats, references)):
        raise BundleError(
            "not-established", "Both original Handler assessments are due"
        )
    authors = context["authors"]
    if (
        not isinstance(authors, list)
        or not authors
        or any(
            not isinstance(author, str) or not author.strip() or author == "unknown"
            for author in authors
        )
    ):
        raise BundleError(
            "not-established", "Handler assessment independence needs actual authors"
        )

    producers = set(authors)
    reports = {}
    for role, seat in seats.items():
        basis = object_value(selected[role], "Approved Handler role scope")
        assigned = ordinary(seat["assignment"])
        scope = basis.get("scope")
        checkpoint = basis.get("checkpoint")
        producer = seat["producer"]
        if (
            not isinstance(producer, str)
            or not producer.strip()
            or producer == "unknown"
            or producer in producers
            or assigned["role"] != "evaluator"
            or assigned["authority"].get("effects") != []
            or assigned["target"].get("candidate") != candidate
            or not isinstance(scope, str)
            or not scope.strip()
            or scope in {"task-plan", "epic-plan"}
            or not isinstance(checkpoint, str)
            or not checkpoint.strip()
            or assigned["checkpoint"] != checkpoint
            or assigned["work"].get("assignment_scope") != scope
            or assigned["work"].get("display_role") != role
            or (
                work_kind in {"member-task", "pre-validation-remediation"}
                and scope != task_scopes[role]
            )
            or any(
                key not in assigned["work"] or assigned["work"][key] != value
                for key, value in identity.items()
            )
            or assigned["work"].get("workflow_owner") != owner
            or not assigned["work"].get("requirement_sources")
        ):
            raise BundleError(
                "not-established",
                "Handler assessment assignments lack current independent scope",
            )
        reference = references[role]
        report = artifact(repository, reference)
        _require_handler_assessment(
            repository, report, reference, assigned, producer, basis, final=closeout
        )
        producers.add(producer)
        reports[role] = {"reference": copy.deepcopy(reference), "report": report}

    acceptance = object_value(acceptance, "Handler exact acceptance")
    grant = object_value(grant, "Handler commit grant")
    require_exact_acceptance_grant(
        acceptance,
        grant,
        invocation["authority"].get("commit_grants"),
        target=candidate,
        owner=owner,
        epic=identity["epic"],
        task=identity["task"],
        kind=kind,
        closeout=closeout,
    )
    return {
        "workflow_owner": owner,
        "work": copy.deepcopy(work),
        "accepted_target": candidate,
        "change-origin": copy.deepcopy(change_origin),
        "assessments": reports,
        "acceptance": copy.deepcopy(acceptance),
        "grant": copy.deepcopy(grant),
        "effects": [],
    }


def _require_handler_assessment(
    repository, report, reference, assigned, producer, basis, *, final
):
    from adaptive_preparation import usable_reason
    from adaptive_squad import (
        criterion_rows,
        finding_states,
        object_value,
        original_assignment,
    )

    report_target = object_value(report.get("target"), "Handler report target")
    if (
        report.get("schema") != "aquarium.evaluator-assessment/v3"
        or report.get("work") != assigned["work"]
        or object_value(report.get("native"), "Handler report native identity").get(
            "public_handle"
        )
        != producer
        or original_assignment(repository, report.get("assignment")) != assigned
        or any(
            report_target.get(key) != value for key, value in assigned["target"].items()
        )
        or report.get("checkpoint") != assigned["checkpoint"]
        or "procedure" not in report
        or report["procedure"] != assigned["procedure"]
        or object_value(report.get("authority"), "Handler report authority").get(
            "effects"
        )
        != []
    ):
        raise BundleError(
            "not-established",
            "Handler report does not match its original independent assignment",
        )

    _require_handler_applicability(repository, report, reference, assigned, producer)
    original_rows = report.get("criteria")
    original = criterion_rows(original_rows)
    expected, due, future, mixed_future = _handler_criterion_scope(basis)
    if (
        original.keys() != expected
        or not due
        or not isinstance(report.get("evidence"), list)
        or not report["evidence"]
        or not _handler_criterion_evidence(original_rows)
    ):
        raise BundleError(
            "not-established",
            "Handler report lacks complete original criterion evidence",
        )

    gaps = report.get("gaps")
    findings = report.get("findings", [])
    _require_handler_future_rows(gaps, basis.get("future_gaps", {}), future, gaps=True)
    future_findings = _require_handler_future_rows(
        findings, basis.get("future_findings", {}), future
    )
    unresolved_findings = {
        identifier
        for identifier, state in finding_states(report, {}).items()
        if state == "unmet"
    }
    if unresolved_findings - future_findings:
        raise BundleError("not-established", "Handler assessment has current findings")

    negative = {
        (row["id"], part["id"]): part
        for row in original_rows
        for part in row.get("parts") or [{**row, "id": "whole"}]
        if part["state"] in {"unmet", "unverified"}
    }
    verdict = report.get("verdict")
    checkpoint = report.get("checkpoint_assessment")
    remaining = bool(negative or gaps or unresolved_findings)
    if final and (verdict != "pass" or remaining or due != expected):
        raise BundleError(
            "not-established", "Handler closeout needs whole original passage"
        )
    if (
        checkpoint is None
        and final
        and report.get("checkpoint_result") in (None, "pass")
    ):
        return
    checkpoint = object_value(checkpoint, "Handler scoped checkpoint")
    scoped_rows = checkpoint.get("criteria")
    rows = criterion_rows(scoped_rows)
    if (
        verdict not in ("pass", "rework", "evidence-needed")
        or (verdict == "pass") == remaining
        or any(
            key not in future
            or ("scope" in part and part["scope"] not in HANDLER_FUTURE_SCOPES)
            or (
                key in due
                and (
                    "scope" not in part
                    or key not in mixed_future
                    or part.get("global_future_clause") != mixed_future[key]
                )
            )
            or not usable_reason(
                part.get("applicability") or part.get("reason") or part.get("basis")
            )
            for key, part in negative.items()
        )
        or report.get("checkpoint_result") != "pass"
        or checkpoint.get("phase") != basis["scope"]
        or checkpoint.get("state") != "met"
        or not usable_reason(checkpoint.get("basis"))
        or not _handler_criterion_evidence(scoped_rows)
        or rows.keys() != due
        or any(state not in {"met", "not-applicable"} for state in rows.values())
        or any(
            type(checkpoint.get(field, 0)) is not int or checkpoint.get(field, 0) != 0
            for field in ("due_unmet", "due_unverified")
        )
    ):
        raise BundleError(
            "not-established", "Handler assessment has unresolved due judgment"
        )


def _handler_criterion_evidence(rows):
    return all(
        part.get("evidence")
        or part.get("basis")
        or part.get("reason")
        or part.get("gap")
        for row in rows
        for part in row.get("parts") or [row]
    )


def _require_handler_applicability(repository, report, reference, assigned, producer):
    from adaptive_preparation import usable_reason
    from adaptive_squad import artifact

    target = assigned["target"]["candidate"]
    scope = assigned["work"]["assignment_scope"]
    applicability = report.get("applicability")
    affirmative = ("pass", "current", "applicable")
    identity = {"target": target, "producer": producer, "scope": scope}
    if isinstance(applicability, dict) and "status" in applicability:
        if (
            applicability.keys() <= identity.keys() | {"status", "basis"}
            and applicability["status"] in affirmative
            and applicability.get("target") == target
            and usable_reason(applicability.get("basis"))
            and all(
                applicability.get(field, expected) == expected
                for field, expected in identity.items()
            )
        ):
            return
        raise BundleError(
            "not-established",
            "Handler original does not support current applicability",
        )

    recorded = applicability if isinstance(applicability, list) else [applicability]
    for item in recorded:
        if item is None or (isinstance(item, str) and not item.strip()):
            continue
        if (
            not isinstance(item, dict)
            or not item.keys() <= identity.keys()
            or any(value != identity[field] for field, value in item.items())
        ):
            raise BundleError(
                "not-established",
                "Handler original does not support current applicability",
            )
    evidence_ref = reference.get("applicability_evidence")
    if evidence_ref is not None:
        evidence = artifact(repository, evidence_ref)
        if (
            evidence.get("status") in affirmative
            and evidence.get("target") == target
            and evidence.get("producer") == producer
            and evidence.get("scope") == scope
            and evidence.get("report_sha256") == reference["sha256"]
            and usable_reason(evidence.get("basis"))
        ):
            return
    raise BundleError(
        "not-established", "Handler report lacks exact current applicability"
    )


def _handler_criterion_scope(basis):
    from adaptive_preparation import object_rows, usable_reason

    original, due, future = set(), set(), set()
    mixed_future = {}
    for row in object_rows(basis.get("criteria"), "Approved Handler criterion parts"):
        key = (row.get("criterion"), row.get("part"))
        if not all(usable_reason(value) for value in key) or key in original:
            raise BundleError(
                "not-established", "Handler scope needs unique original parts"
            )
        original.add(key)
        due_clauses = set()
        future_clauses = set()
        for category, parts in (("due", due), ("later", future), ("gates", future)):
            clauses = object_rows(row.get(category, []), "Approved Handler clauses")
            if any(
                not usable_reason(clause.get("clause"))
                or not usable_reason(clause.get("basis"))
                for clause in clauses
            ):
                raise BundleError(
                    "not-established", "Handler scope needs original clause and basis"
                )
            if clauses:
                parts.add(key)
                clause_texts = due_clauses if category == "due" else future_clauses
                clause_texts.update(clause["clause"] for clause in clauses)
        if key not in due and key not in future:
            raise BundleError(
                "not-established", "Handler criterion part has no approved scope"
            )
        if "global_future_clause" in row:
            clause = row["global_future_clause"]
            if (
                not usable_reason(clause)
                or clause not in future_clauses
                or clause in due_clauses
                or key not in due
            ):
                raise BundleError(
                    "not-established",
                    "Handler global gap lacks its approved later clause",
                )
            mixed_future[key] = clause
    return original, due, future, mixed_future


def _require_handler_future_rows(rows, selected, future, *, gaps=False):
    from adaptive_preparation import object_rows, usable_reason

    if not isinstance(selected, dict):
        raise BundleError(
            "invalid-input", "Handler future attribution must map original IDs"
        )
    observed = set()
    for row in object_rows(rows, "Original Handler gaps or findings"):
        identifier = row.get("id")
        scope = row.get("scope")
        part = selected.get(identifier) if isinstance(identifier, str) else None
        if not gaps and scope not in HANDLER_FUTURE_SCOPES and part is None:
            continue
        if (
            scope not in HANDLER_FUTURE_SCOPES
            or not isinstance(part, list)
            or not all(usable_reason(value) for value in part)
            or tuple(part) not in future
            or identifier in observed
            or not usable_reason(
                row.get("applicability") or row.get("basis") or row.get("reason")
            )
            or any(
                row.get(field, value) != value
                for field, value in zip(("criterion", "part"), part, strict=True)
            )
        ):
            raise BundleError(
                "not-established",
                "Handler gap or finding lacks approved future attribution",
            )
        observed.add(identifier)
    if observed != selected.keys():
        raise BundleError(
            "not-established", "Handler future attribution lacks its original rows"
        )
    return observed


def phase_skills(document, binding, assignment, node):
    """Use approved work-specific phase ownership; keep original leaf contracts."""
    if binding["family"] not in {"task", "design", "diagnosis"}:
        return []
    from adaptive_design import LEAVES

    allowed = {"task": TASK_SKILLS, "design": LEAVES, "diagnosis": {"interview", "qa"}}[
        binding["family"]
    ]
    plan = assignment["target"]["procedure_plan"]
    configured = plan.get("phase_skills", {})
    if not isinstance(configured, dict):
        raise BundleError(
            "invalid-input", "phase_skills must map placements to due skills"
        )
    if any(key not in binding["nodes"] for key in configured):
        raise BundleError("incompatible", "A phase owner refers to an absent placement")
    for skills in configured.values():
        if not isinstance(skills, list) or any(
            not isinstance(skill, str) or skill not in allowed for skill in skills
        ):
            raise BundleError(
                "invalid-input", "Phase owners must name supported family leaf skills"
            )
    if node in configured:
        return configured[node]
    if binding["family"] == "diagnosis":
        return (
            ["qa"]
            if diagnosis_phase(document, binding, assignment, node) == "quality"
            else []
        )
    if binding["family"] == "design":
        phase = design_phase(document, binding, assignment, node)
        return {"discovery": ["interview"], "quality": ["qa"]}.get(phase, [])
    definition = next(
        row["use"] for row in document["graph"]["nodes"] if row["id"] == node
    )
    body = document["node_definitions"][definition]
    exact = REFERENCE_OPERATION_PHASES.get(sha256(canonical_json(body)))
    if exact is not None:
        return exact
    candidate = binding.get("semantic_contracts", {}).get(
        sha256(canonical_json(body)), {}
    )
    original = candidate.get("derivation", {}).get("definition")
    return REFERENCE_OPERATION_PHASES.get(sha256(canonical_json(original)), [])


def capability_skills(action, *, capabilities=(), due_operations=(), review_route=None):
    """Resolve leaves for an owner-selected current Action and its due operations."""
    if not isinstance(action, dict) or action.get("type") != "action":
        return []
    signatures = capability_signatures()
    assessment = any(
        signatures.get(cap["signature"], {}).get("guarantee")
        in {"phase-assessment", "final-assessment"}
        for cap in capabilities
    )
    skills = []
    if assessment or "goal-evaluator" in due_operations:
        skills.append("goal-evaluator")
    if "task-commit" in due_operations:
        skills.append("task-commit")
    if "technical-review" in due_operations and review_route not in (
        "waived",
        "not-required",
    ):
        review = (
            {
                "mulgae": "use-mulgae",
                "herdr": "herdr-review",
                "subagent-review": "subagent-review",
            }.get(review_route)
            if isinstance(review_route, str)
            else None
        )
        if review is None:
            raise BundleError(
                "route-unavailable", "A supported selected review route is required"
            )
        skills.append(review)
    if "release-qa" in due_operations:
        skills.append("release-qa")
    if "document-update" in due_operations:
        skills.append("document-update")
    return skills


def design_phase(document, binding, assignment, node):
    from adaptive_design import OPERATIONS

    configured = assignment["target"]["procedure_plan"].get("design_phases", {})
    if not isinstance(configured, dict) or any(
        key not in binding["nodes"]
        or not isinstance(value, str)
        or value
        not in {"context", "discovery", "draft", "challenge", "quality", "application"}
        for key, value in configured.items()
    ):
        raise BundleError(
            "invalid-input",
            "Design phases must map actual placements to supported work",
        )
    signatures = capability_signatures()
    signatures.update(binding.get("capability_definitions", {}))
    if any(
        signatures.get(cap["signature"], {}).get("guarantee") == "application-approval"
        for cap in binding["nodes"][node]["capabilities"]
    ):
        if node in configured and configured[node] != "application":
            raise BundleError(
                "incompatible",
                "A mapped application cannot be relabeled as another phase",
            )
        return "application"
    if node in configured:
        return configured[node]
    placement = next(row for row in document["graph"]["nodes"] if row["id"] == node)
    body = document["node_definitions"][placement["use"]]
    digest = sha256(canonical_json(body))
    if digest in OPERATIONS:
        return OPERATIONS[digest]
    contract = binding.get("semantic_contracts", {}).get(digest, {})
    original = contract.get("derivation", {}).get("definition")
    return OPERATIONS.get(sha256(canonical_json(original)))


def diagnosis_phase(document, binding, assignment, node):
    from adaptive_diagnosis import OPERATIONS, PHASES

    configured = assignment["target"]["procedure_plan"].get("diagnosis_phases", {})
    if not isinstance(configured, dict) or any(
        key not in binding["nodes"] or not isinstance(value, str) or value not in PHASES
        for key, value in configured.items()
    ):
        raise BundleError(
            "invalid-input",
            "Diagnosis phases must map actual placements to supported work",
        )
    signatures = capability_signatures()
    signatures.update(binding.get("capability_definitions", {}))
    if any(
        signatures.get(cap["signature"], {}).get("guarantee") == "application-approval"
        for cap in binding["nodes"][node]["capabilities"]
    ):
        if node in configured and configured[node] != "documentation":
            raise BundleError(
                "incompatible", "Documentation approval cannot be relabeled"
            )
        return "documentation"
    if node in configured:
        return configured[node]
    placement = next(row for row in document["graph"]["nodes"] if row["id"] == node)
    body = document["node_definitions"][placement["use"]]
    digest = sha256(canonical_json(body))
    if digest in OPERATIONS:
        return OPERATIONS[digest]
    original = (
        binding.get("semantic_contracts", {})
        .get(digest, {})
        .get("derivation", {})
        .get("definition")
    )
    return OPERATIONS.get(sha256(canonical_json(original)))


def validate_phase_mappings(document, binding, assignment):
    """Check every configured placement before admission, including future work."""
    from adaptive_roles import validate_role_slots, validate_slot_profiles

    role_slots = validate_role_slots(binding, assignment)
    if assignment["target"]["procedure_plan"]["entrypoint"] == "epic-squad":
        from adaptive_squad import validate_mappings

        validate_mappings(binding, assignment, role_slots=role_slots)
    else:
        for slots in role_slots.values():
            if len(slots) != 1:
                raise BundleError(
                    "incompatible", "This owner admits one direct slot per placement"
                )
            validate_slot_profiles(
                assignment, slots, due={(slots[0]["role"], slots[0]["scope"], 0)}
            )
    family = binding["family"]
    if family not in {"task", "design", "diagnosis"}:
        return role_slots
    checks = [("phase_skills", phase_skills)]
    if family == "design":
        checks.append(("design_phases", design_phase))
    elif family == "diagnosis":
        checks.append(("diagnosis_phases", diagnosis_phase))
    plan = assignment["target"]["procedure_plan"]
    for field, check in checks:
        configured = plan.get(field, {})
        if not isinstance(configured, dict):
            check(document, binding, assignment, None)
        for node in configured:
            check(document, binding, assignment, node)
    return role_slots


def execution_context(
    repository,
    *,
    roots,
    entrypoint,
    qualification,
    client,
    session=None,
    bootstrap=None,
    route=None,
    opt_out=False,
):
    """Resolve before begin/work and expose exact current native ownership/evidence."""
    from adaptive_entrypoint import EntryPointError, branch

    try:
        skipped = branch(repository, entrypoint, opt_out=opt_out)
    except EntryPointError as error:
        raise BundleError(error.code, str(error)) from error
    if skipped is not None:
        return skipped
    if entrypoint not in ACTIVATED:
        raise BundleError(
            "not-established",
            "This family has no activated mapped consumer",
        )
    repository = Path(repository).expanduser().resolve()
    assignment = invocation_assignment(qualification)
    review = assignment["authority"]["review"]
    approved_route = review.get("route")
    routes = {"herdr", "mulgae", "subagent-review", "waived"}
    if entrypoint == "epic-squad":
        routes.add("not-required")
    if entrypoint in {"new-feature", "new-project", "refactor", "war-room"}:
        routes.add("not-applicable")
    if approved_route not in routes or (route is not None and route != approved_route):
        raise BundleError(
            "route-unavailable",
            "Current selected review route differs from approved adaptive execution",
        )
    observation = client.health()
    if observation is None:
        raise BundleError(
            "missing-session",
            "Admission and retained source are required before starting",
        )
    status = observation["status"]
    if session is not None and status["session"]["id"] != session:
        raise BundleError(
            "session-conflict",
            "Observed session differs from the requested continuation",
        )
    recovery = qualification.get("finalization_recovery")
    continuation = qualification.get("applied_source_recovery")
    if recovery is not None and continuation is not None:
        raise BundleError(
            "invalid-input",
            "Choose applied continuation or settled finalization recovery",
        )
    source_reader = None
    source_context = None
    if continuation is not None:
        from adaptive_finalization import approved_sources, finalization_observation

        recovery_observation = finalization_observation(client, observation)
        source_reader, source_context = approved_sources(
            repository,
            assignment,
            continuation,
            recovery_observation,
            continuation=True,
        )
    if recovery is not None:
        from adaptive_finalization import finalization_observation, finalization_sources

        recovery_observation = finalization_observation(client, observation)
        source_reader, affected_assessment = finalization_sources(
            repository, assignment, recovery, recovery_observation
        )
    resolved = resume_selected(
        repository,
        roots,
        status["procedure"],
        client=client,
        bootstrap=bootstrap,
        qualification=qualification,
        source_reader=source_reader,
    )
    binding = resolved["binding"]
    signatures = capability_signatures()
    scoped_digest = signatures["aquarium.design.application-approval/v3"]["fields"][
        "application-approval-result"
    ]["operation_digest"]
    signatures.update(binding.get("capability_definitions", {}))
    scoped_capable = any(
        signatures.get(cap["signature"], {}).get("guarantee") == "application-approval"
        and signatures.get(cap["signature"], {})
        .get("fields", {})
        .get("application-approval-result", {})
        .get("operation_digest")
        == scoped_digest
        for row in binding["nodes"].values()
        for cap in row["capabilities"]
    )
    if (
        entrypoint == "new-feature"
        and "document_write" in assignment["authority"]
        and not scoped_capable
    ):
        raise BundleError(
            "retained-contract",
            "Scoped feature work needs a qualified scoped-capable source; retained bindings keep exact-diff approval",
        )
    if (
        any(
            "document_write" in change
            for change in (recovery or continuation or {}).get("changes", [])
        )
        and not scoped_capable
    ):
        raise BundleError(
            "retained-contract",
            "Scoped recovery requires a scoped-capable Design binding",
        )
    if binding["schema"] != "aquarium.procedure-binding/v2":
        raise BundleError(
            "retained-contract",
            "Continue the retained definition with its supported original release contract",
        )
    if (
        binding["family"] not in ACTIVATED[entrypoint]
        or entrypoint not in binding["entrypoints"]
    ):
        raise BundleError(
            "incompatible", "Admitted family does not belong to this entrypoint"
        )
    plan = assignment["target"]["procedure_plan"]
    if plan["family"] != binding["family"] or plan["entrypoint"] != entrypoint:
        raise BundleError(
            "incompatible",
            "Current invocation differs from the admitted family context",
        )
    if native_key(binding) != tuple(
        status["procedure"][key] for key in ("id", "version", "digest")
    ):
        raise BundleError("corrupt", "Native readback differs from retained definition")
    document = yaml.safe_load(resolved["source"])
    from adaptive_roles import has_role_slots

    role_slots = (
        validate_phase_mappings(document, binding, assignment)
        if entrypoint == "epic-squad" or has_role_slots(binding)
        else {}
    )
    selection_contract(
        resolved["source"],
        binding,
        entrypoint,
        approved_route,
        qualification,
        document=document,
    )
    result = {
        "status": "resolved",
        "bundle_id": resolved["bundle_id"],
        "source_path": str(Path(resolved["path"]) / "procedure.yaml"),
        "binding_path": str(Path(resolved["path"]) / "binding.json"),
        "procedure": copy.deepcopy(status),
        "work": assignment["work"],
        "authority": assignment["authority"],
        "qualification": resolved["qualification"],
        "mutation_templates": observation.get("mutation_templates", []),
        "guidance": observation.get("guidance"),
        "active_items": observation.get("active_items", []),
        "pending_operations": copy.deepcopy(
            qualification.get("pending_operations", [])
        ),
        "dispatch": None,
        "phase_skills": [],
        "next_owner": "Coordinator",
        "limits": [
            "Caller verifies actual work identity, pending effects and current authority before acting.",
            "Native declarations and records do not establish independent execution or actual approval.",
        ],
    }

    def checked_basis(reader):
        from adaptive_suitability import current_basis, reassessment_route

        try:
            current_basis(repository, assignment, in_session=True, source_reader=reader)
        except BundleError as error:
            if error.code == "reassessment-required":
                raise BundleError(
                    error.code, str(error), reassessment_route(document, binding)
                ) from error
            raise

    def checked(value):
        if continuation is not None:
            current = finalization_observation(client, observation)
            current_reader, current_sources = approved_sources(
                repository, assignment, continuation, current, continuation=True
            )
            if current_sources != source_context:
                raise BundleError(
                    "source-drift",
                    "Approved source context changed during continuation",
                )
            if (
                read_regular(repository, Path(resolved["path"]) / "procedure.yaml")
                != resolved["source"]
                or parse_definition(
                    read_regular(repository, Path(resolved["path"]) / "binding.json")
                )
                != binding
            ):
                raise BundleError(
                    "source-drift", "Admitted definition changed during continuation"
                )
            checked_basis(current_reader)
        return value

    if source_context is not None:
        result["applied_sources"] = copy.deepcopy(source_context)
    if recovery is not None:
        from adaptive_finalization import selected_assessment

        recovery_observation = finalization_observation(client, observation)
        current_reader, affected_assessment = finalization_sources(
            repository, assignment, recovery, recovery_observation
        )
        selected_assessment(binding, recovery, affected_assessment)
        checked_basis(current_reader)
        result["status"] = "finalization-resolved"
        result["next_owner"] = "Coordinator finalization/disposition"
        result["limits"].append(
            "Approved source retirement recovery permits no product dispatch and establishes no achievement."
        )
        return result
    lifecycle = status["session"]["lifecycle"]
    if lifecycle == "prepared":
        result["status"] = "prepared-resolved"
        return checked(result)
    if lifecycle in {"completed", "cancelled"}:
        result["status"] = "terminal-resolved"
        result["next_owner"] = (
            "Coordinator finalization/disposition or approved normal successor"
        )
        return checked(result)
    guidance = observation.get("guidance")
    if not isinstance(guidance, dict) or not isinstance(guidance.get("node"), dict):
        raise BundleError(
            "unsupported-runtime", "Running observation lacks current placement"
        )
    node = guidance["node"].get("graph_node_id")
    if not isinstance(node, str):
        raise BundleError(
            "unsupported-runtime", "Current native placement lacks its typed identity"
        )
    if node not in binding["nodes"]:
        raise BundleError(
            "missing-topology",
            "Current native placement has no admitted binding; preserve session",
        )
    placement = next(row for row in document["graph"]["nodes"] if row["id"] == node)
    declaration = binding["nodes"][node]
    slots = role_slots.get(node)
    result.update(
        node=node,
        role=declaration["role"],
        capabilities=declaration["capabilities"],
        selected_evidence=placement.get("evidence_from", []),
        phase_skills=phase_skills(document, binding, assignment, node),
    )
    if entrypoint == "epic-squad":
        from adaptive_squad import composition_record

        values = assignment["target"].get("squad", {}).get("compositions", {})
        if node in values:
            result.update(
                composition_record(
                    repository,
                    assignment,
                    values[node],
                    source_reader=source_reader,
                    availability=any(
                        capability["fields"].get(
                            "composition-evidence", "composition-evidence"
                        )
                        in {
                            item["id"]
                            for item in document["node_definitions"][
                                placement["use"]
                            ].get("items", [])
                        }
                        and "composition-evidence"
                        in binding.get("capability_definitions", {})
                        .get(capability["signature"], {})
                        .get("fields", {})
                        for capability in declaration["capabilities"]
                    ),
                )
            )
            record = result.get("composition", result.get("composition_error"))
            if record is not None:
                fields = next(
                    (
                        capability["fields"]
                        for capability in declaration["capabilities"]
                        if capability["signature"]
                        in {
                            "aquarium.squad.current-composition/v2",
                            "aquarium.squad.plan-composition/v2",
                        }
                    ),
                    {},
                )
                record["native_values"] = {
                    fields.get(name, name): value
                    for name, value in record["native_values"].items()
                }
        elif any(
            capability["signature"]
            in {
                "aquarium.squad.current-composition/v2",
                "aquarium.squad.plan-composition/v2",
            }
            for capability in declaration["capabilities"]
        ):
            result.update(
                status="composition-required",
                next_owner="Coordinator current original-evidence composition",
            )
            return checked(result)
    negative_finalization = False
    if binding["family"] == "design":
        from adaptive_design import context as design_context
        from adaptive_design import requires_content_acceptance

        result["design"] = design_context(
            repository,
            assignment,
            design_phase(document, binding, assignment, node),
            scoped=scoped_capable,
        )
        application = result["design"].get("application", {})
        goal_boundary = node in {
            row["node"] for row in binding["goal_assessments"] + binding["closeout"]
        }
        scoped_boundary = (
            result["design"].get("write_mode") == "scoped-worktree" and goal_boundary
        )
        negative_finalization = scoped_boundary and not requires_content_acceptance(
            document, binding, node
        )
        if (
            scoped_boundary
            and not negative_finalization
            and (
                not result["design"].get("accepted")
                or application.get("status") != "verified-applied"
            )
        ):
            result["status"] = "document-review-required"
            return checked(result)
        if not negative_finalization and application.get("status") in {
            "approval-required",
            "reapproval-required",
            "reconciliation-required",
        }:
            result["status"] = application["status"]
            return checked(result)
    if binding["family"] == "diagnosis":
        from adaptive_diagnosis import context as diagnosis_context

        result["diagnosis"] = diagnosis_context(
            repository, assignment, diagnosis_phase(document, binding, assignment, node)
        )
        application = result["diagnosis"].get("application", {})
        if application.get("status") in {
            "approval-required",
            "reapproval-required",
            "reconciliation-required",
        }:
            result["status"] = application["status"]
            return checked(result)
    handoff = handoff_context(
        repository,
        document,
        binding,
        assignment,
        observation,
        client,
        structural=resolved["qualification"].get("structural"),
    )
    result["handoff"] = handoff
    if handoff and handoff["status"] in {"attachment-required", "stop-before-work"}:
        result["status"] = handoff["status"]
        return checked(result)
    if declaration["role"] == "coordinator" or declaration["kind"] == "decision":
        result["status"] = "coordinator-owned"
        return checked(result)
    if slots is not None:
        if entrypoint == "epic-squad":
            seats, retained_keys = squad_role_seats(
                assignment, status, node, declaration, slots
            )
        elif not current_role_seats(
            assignment, node, slots, [(slots[0]["role"], slots[0]["scope"])]
        ):
            result["status"] = "coordinator-owned"
            return checked(result)
    dispatched = copy.deepcopy(assignment)
    dispatched.update(
        role=declaration["role"],
        procedure={
            "native": copy.deepcopy(status),
            "binding": binding["procedure"],
            "bundle_id": resolved["bundle_id"],
            "node": node,
            "selected_evidence": placement.get("evidence_from", []),
            "capabilities": declaration["capabilities"],
            "phase_skills": result["phase_skills"],
        },
        native={
            "harness": assignment["native"].get("harness", "unknown"),
            "public_handle": "unknown",
            "status": "not-dispatched",
        },
    )
    definition = document["node_definitions"][placement["use"]]
    dispatched["target"]["active_operation"] = definition
    if source_context is not None:
        dispatched["target"]["applied_source_context"] = copy.deepcopy(source_context)
        dispatched["instructions"] += (
            "\nRead the original pinned requirement bytes through target.applied_source_context capture/Git references. The approved current images are deliverables; preserve every original criterion and all due checks."
        )
    dispatched["checkpoint"] = node
    dispatched["instructions"] += (
        "\nRead the complete selected native evidence and original sources. Follow this exact active operation and load each named installed leaf skill completely. Return actual evidence; do not advance Podway or grant approval."
    )
    if entrypoint == "epic-handler" and slots is None:
        dispatched["work"]["display_role"] = (
            "Epic Evaluator" if declaration["role"] == "evaluator" else "Task Operator"
        )
        dispatched["instructions"] += (
            "\nUse work.display_role in current human-facing reports. Task Operator and Epic Evaluator name this Handler's existing executor and single retained evaluator; they add no roles, permissions or checkpoints. Preserve machine roles and report schemas."
        )
    if binding["family"] == "design":
        dispatched["target"]["design_context"] = copy.deepcopy(result["design"])
        dispatched["authority"]["excluded"] += [
            "Product implementation",
            "Ouroboros auto/run/ralph/evolve",
            "Unapproved document application",
            "Unapproved clipboard replacement",
        ]
        if (
            negative_finalization
            or result["design"].get("application", {}).get("status")
            == "verified-applied"
        ):
            dispatched["authority"]["effects"] = []
            dispatched["authority"]["excluded"].append("Document application")
            dispatched["instructions"] += (
                "\nReport the current document state and available original checks only. Do not apply documents. Negative finalization grants no content acceptance or delivery authority."
            )
    if binding["family"] == "diagnosis":
        dispatched["target"]["diagnosis_context"] = copy.deepcopy(result["diagnosis"])
        dispatched["authority"]["excluded"] += [
            "Product repair or implementation",
            "Production or shared-service mutation",
            "Ouroboros auto/run/ralph/evolve",
            "Unapproved diagnostic document application",
            "Publication",
        ]
        if (
            result["diagnosis"].get("application", {}).get("status")
            == "verified-applied"
        ):
            dispatched["authority"]["effects"] = []
            dispatched["authority"]["excluded"].append("Document application")
    if declaration["role"] == "evaluator" and entrypoint != "epic-squad":
        dispatched["authority"]["effects"] = []
        dispatched["authority"]["allowed"] = [
            "Independent report-only assessment of the assigned due checkpoint"
        ]
        dispatched["authority"]["excluded"] = [
            *dispatched["authority"]["excluded"],
            "Product mutation",
            "Check execution",
            "Native progression",
            "Acceptance",
            "Commit",
            "Nested dispatch",
        ]
    if entrypoint == "epic-squad":
        from adaptive_squad import execution_profile

        if slots is None:
            seats, _ = squad_role_seats(assignment, status, node, declaration, None)
        dispatches = []
        for display_role, scope, instance in seats:
            scoped = copy.deepcopy(dispatched)
            scoped["role"] = (
                "evaluator"
                if display_role in {"Task Evaluator", "Epic Evaluator"}
                else "executor"
            )
            scoped["work"].update(display_role=display_role, assignment_scope=scope)
            scoped["target"]["role_execution"] = execution_profile(
                assignment, display_role, scope, instance
            )
            member = assignment["target"]["procedure_plan"].get("member_scope")
            if member is not None:
                scoped["target"]["member_scope"] = copy.deepcopy(member)
                scoped["instructions"] += (
                    "\nReconcile the full original sources and exact member_scope with the actual plan. Preserve this member basis in the assessment target, all global future states and every current due negative. A core milestone is not member completion."
                )
            scoped["authority"]["effects"] = (
                []
                if display_role != "Task Operator" or declaration["role"] == "evaluator"
                else scoped["authority"]["effects"]
            )
            writer_limit = (
                " No assignment grants Writer, index, native progression, acceptance or commit authority."
                if slots is None
                else " Only a matching current Coordinator Writer grant permits scoped product writes."
            )
            scoped["instructions"] += (
                "\nUse this explicit Squad role/scope. Preserve machine/report IDs. Independent reviews keep project files read-only, retain original reports and withhold peer conclusions until first views form."
                + writer_limit
                + " Keep target.role_execution as requested configuration, not proof of a launch, applied controls or actual producer identity. Follow the Squad role-coordination contract for the selected route and original result intake."
                " Before launching, reconcile existing pending operations and public handles through the Coordinator. Resume an existing operation with its original assignment/configuration and retrieve its complete result before redispatch; a regenerated dispatch is not evidence of a new obligation. Preserve blocked UI requests and settle modifying descendants before Writer transfer or cleanup."
            )
            if scoped["role"] == "evaluator" or declaration["role"] == "evaluator":
                scoped["authority"]["allowed"] = [
                    "Independent scoped assessment; explicitly assigned non-mutating checks or supported native assistance only"
                ]
                scoped["authority"]["excluded"] += [
                    "Product mutation",
                    "Writer transfer",
                    "Index changes",
                    "Native progression",
                    "Acceptance",
                    "Commit",
                ]
            if display_role == "Support Operator":
                scoped["authority"]["allowed"] = [
                    "Assigned factual investigation, non-mutating checks or supported observation only"
                ]
                scoped["authority"]["excluded"] += [
                    "Product mutation",
                    "Verdicts",
                    "Finding closure",
                    "Writer transfer",
                    "Index changes",
                    "Native progression",
                    "Acceptance",
                    "Commit",
                ]
            dispatches.append(scoped)
        if slots is not None:
            result.update(
                apply_current_role_slots(
                    assignment,
                    dispatches,
                    slots,
                    declaration,
                    retained_keys=retained_keys,
                )
            )
            if "role_initializations" in result:
                result.update(
                    dispatches=[], next_owner="Coordinator role initialization"
                )
                return checked(result)
        result.update(
            status="dispatch-ready" if dispatches else "coordinator-owned",
            dispatch=None,
            dispatches=[ordinary(scoped) for scoped in dispatches],
            next_owner="Coordinator dispatch and evidence join",
        )
        return checked(result)
    if slots is not None:
        dispatched["work"].update(
            display_role=slots[0]["role"], assignment_scope=slots[0]["scope"]
        )
        result.update(
            apply_current_role_slots(assignment, [dispatched], slots, declaration)
        )
        if "role_initializations" in result:
            result["next_owner"] = "Coordinator role initialization"
            return checked(result)
    result.update(
        status="dispatch-ready",
        dispatch=ordinary(dispatched),
        next_owner=declaration["role"],
    )
    return checked(result)


def squad_role_seats(assignment, status, node, declaration, slots):
    from adaptive_squad import assignments, select_reentry_seats

    current = status["current"]["attempt"]
    retained_keys = set()
    scopes = assignments(
        assignment,
        node,
        declaration["role"],
        declaration["effects"],
        reentry=current["attempt_number"] > 1,
        role_slots=slots,
    )
    if slots is not None:
        seats = current_role_seats(assignment, node, slots, scopes)
    reentry = assignment["target"].get("squad", {}).get("reentry")
    if current["attempt_number"] > 1:
        if (
            not isinstance(reentry, dict)
            or reentry.get("attempt_id") != current["attempt_id"]
            or not reentry.get("basis")
        ):
            raise BundleError(
                "not-established",
                "Restore current invalidation and affected assignment scope before re-entry",
            )
        if slots is not None:
            support = [seat for seat in seats if seat[0] == "Support Operator"]
            seats, retained_keys = select_reentry_seats(
                assignment, [seat for seat in seats if seat not in support], reentry
            )
            seats += support
        else:
            requested = reentry.get("assessments")
            if not isinstance(requested, list) or any(
                tuple(row) not in scopes for row in requested
            ):
                raise BundleError(
                    "incompatible",
                    "Re-entry may request only due current assignment scopes",
                )
            scopes = [tuple(row) for row in requested]
            if not scopes and not reentry.get("original_evidence"):
                raise BundleError(
                    "not-established",
                    "Re-recording needs applicable original evidence, never an invented assessment",
                )
    if slots is None:
        seats = number_role_seats(scopes)
    return seats, retained_keys


def number_role_seats(scopes):
    instances = {}
    seats = []
    for pair in scopes:
        instance = instances.get(pair, 0)
        seats.append((*pair, instance))
        instances[pair] = instance + 1
    return seats


def current_role_seats(invocation, node, slots, scopes):
    from adaptive_roles import current_role_evidence, validate_slot_profiles

    evidence = current_role_evidence(invocation, node)
    required = evidence.get("required_support", [])
    reports = evidence.get("support_reports", {})
    if (
        not isinstance(required, list)
        or not all(isinstance(selector, str) and selector for selector in required)
        or not isinstance(reports, dict)
    ):
        raise BundleError(
            "invalid-input", "Current support needs selectors and original reports"
        )
    legacy_support = (
        invocation["target"].get("squad", {}).get("support_assignments", {}).get(node)
    )
    declared_support = {
        slot["selector"]: slot["scope"]
        for slot in slots
        if slot["role"] == "Support Operator"
    }
    due_support = set(required) | reports.keys()
    if due_support - declared_support.keys():
        raise BundleError(
            "not-established", "Required factual support has no selected slot"
        )
    support_scopes = {
        scope
        for selector, scope in declared_support.items()
        if selector in due_support or scope == legacy_support
    }
    seats = number_role_seats(
        [
            pair
            for pair in scopes
            if pair[0] != "Support Operator" or pair[1] in support_scopes
        ]
    )
    validate_slot_profiles(invocation, slots, due=set(seats))
    return seats


def apply_current_role_slots(
    invocation, dispatches, slots, declaration, *, retained_keys=frozenset()
):
    """Bind current roles or return initialization briefs before any node work."""
    from adaptive_roles import (
        actor_keys,
        actual_slot_instance,
        current_role_evidence,
        factual_support_handoff,
        original_author_keys,
        prepare_role_initialization,
        role_slot_profile,
        scoped_role_instance,
        slot_assignment,
        validate_duty_evidence,
        validate_independent_seats,
        writer_assignment,
    )

    if not dispatches:
        return {}
    node = dispatches[0]["checkpoint"]
    evidence = current_role_evidence(invocation, node)
    target = invocation["target"]
    authors = target.get("squad", {}).get("authors", target.get("authors"))
    reports = evidence.get("support_reports", {})
    slot_by_scope = {(slot["role"], slot["scope"]): slot for slot in slots}
    independent = []
    other_actors = []
    handoffs = {}
    initializations = []
    verification_due = False
    for scoped in dispatches:
        role = scoped["work"]["display_role"]
        scope = scoped["work"]["assignment_scope"]
        slot = slot_by_scope[role, scope]
        profile = scoped["target"].get("role_execution")
        if target["procedure_plan"]["entrypoint"] != "epic-squad":
            profile = role_slot_profile(invocation, role, scope)
        if slot.get("profile", {}).get("instance") == profile["instance"]:
            profile = slot["profile"]
        slot_assignment(scoped, slot, profile)
        claim = scoped_role_instance(evidence, slot, profile["instance"])
        actor = actual_slot_instance(scoped, claim)
        selector = slot["selector"]
        verification_due |= slot["duty"] == "verification"
        if actor is None:
            if claim is not None or selector in reports:
                raise BundleError(
                    "not-established", "Current role needs a ready correlated instance"
                )
            initial = copy.deepcopy(scoped)
            initial["authority"]["allowed"] = ["Initialize the assigned role"]
            initial["authority"]["excluded"].extend(["Node work", "Product mutation"])
            initializations.append(
                {
                    "selector": selector,
                    "brief": prepare_role_initialization(
                        initial,
                        workflow_session=scoped["procedure"]["native"]["session"]["id"],
                        responsibilities=[slot["duty"]],
                        independence=[
                            "Withhold peer judgments until independent first views form"
                        ],
                        reporting={"route": "original assignment result"},
                        recovery={
                            "instruction": "Recover the original operation before node work"
                        },
                    ),
                }
            )
            continue
        validate_duty_evidence(scoped, evidence, claim, actor)
        if slot["duty"] == "verification":
            independent.append(actor)
        else:
            other_actors.append(actor)
        if role == "Support Operator" and selector in reports:
            handoffs[selector] = factual_support_handoff(
                scoped, actor, reports[selector]
            )
        writer_assignment(invocation, scoped, slot, declaration, evidence, actor)
    author_keys = (
        original_author_keys(
            invocation["work"], authors, evidence.get("original_authors")
        )
        if verification_due
        else set()
    )
    if independent and evidence.get("peer_views_withheld") is not True:
        raise BundleError(
            "not-established", "Preserve independent first-view conditions"
        )
    validate_independent_seats(author_keys, independent, other_actors)
    if any(actor_keys(actor) & retained_keys for actor in independent):
        raise BundleError(
            "not-established", "Returning seat overlaps a retained original assessor"
        )
    if initializations:
        return {
            "status": "initialization-required",
            "role_initializations": initializations,
        }
    return {"support_handoffs": handoffs} if handoffs else {}


def handoff_context(
    repository, document, binding, assignment, observation, client, *, structural=None
):
    """Verify the approved mapped handoff before its first actual work boundary."""
    plan = assignment["target"]["procedure_plan"]
    mapping = plan.get("plan_handoff")
    runtime = assignment["target"].get("plan_handoff_runtime")
    if mapping is None and runtime is None:
        return None
    if not isinstance(mapping, dict) or not isinstance(runtime, dict):
        raise BundleError(
            "not-established",
            "Restore exact approved handoff mapping and session-bound plan context",
        )
    endpoint = mapping.get("attachment")
    boundaries = mapping.get("first_work")
    if (
        not isinstance(endpoint, dict)
        or not isinstance(endpoint.get("node"), str)
        or not isinstance(endpoint.get("item"), str)
        or not isinstance(boundaries, list)
        or not boundaries
        or any(not isinstance(node, str) for node in boundaries)
    ):
        raise BundleError(
            "invalid-input",
            "Handoff needs an attachment endpoint and actual first-work placements",
        )
    placements = {row["id"]: row for row in document["graph"]["nodes"]}
    if endpoint.get("node") not in placements or any(
        node not in placements for node in boundaries
    ):
        raise BundleError(
            "incompatible", "Handoff endpoint or actual work boundary is absent"
        )
    definition = document["node_definitions"][placements[endpoint["node"]]["use"]]
    item = next(
        (
            item
            for item in definition.get("items", [])
            if item["id"] == endpoint.get("item")
        ),
        None,
    )
    if (
        item is None
        or item["type"] != "artifact"
        or "text/markdown" not in item.get("allowed_media_types", [])
    ):
        raise BundleError(
            "incompatible", "Mapped plan attachment must admit Markdown artifacts"
        )
    from adaptive_qualification import qualify

    context = {
        **assignment["target"].get("qualification_context", {}),
        "review": assignment["authority"]["review"],
    }
    proof = (
        structural
        if structural is not None and "execution" in structural
        else qualify(document, binding, context=context, execution_info=True)
    )
    if proof["status"] != "compatible":
        raise BundleError(
            proof["status"], "Exact handoff work frontier is not established", proof
        )
    frontier = proof["execution"]
    if frontier["unknown_before_work"]:
        raise BundleError(
            "not-established",
            "An effect before the handoff boundary is unproved",
            frontier,
        )
    if set(boundaries) != set(frontier["first_work"]):
        raise BundleError(
            "incompatible",
            "Mapped handoff must stop at every actual feasible first-work placement",
            frontier,
        )

    initial = runtime.get("initial_session_id")
    try:
        if str(uuid.UUID(initial)) != initial:
            raise ValueError
    except (ValueError, AttributeError, TypeError) as error:
        raise BundleError(
            "invalid-input", "Handoff initial session must be its native UUID"
        ) from error
    if runtime.get("mode") not in {"plan-handoff", "resume"}:
        raise BundleError("invalid-input", "Handoff mode must be explicit")
    node = observation["guidance"]["node"]["graph_node_id"]
    result = {"attachment": endpoint, "first_work": boundaries, "verified": False}
    if node == endpoint["node"]:
        values = [
            row.get("value")
            for row in observation["active_items"]
            if row["item_id"] == endpoint["item"]
        ]
        if not values or values[0] is None:
            return {**result, "status": "attachment-required"}
        artifact = values[0]
        attempt = observation["status"]["current"]["attempt"]
        reference = {
            "session_id": observation["status"]["session"]["id"],
            "node": node,
            "attempt_id": attempt["attempt_id"],
            "attempt_number": attempt["attempt_number"],
        }
    elif node in boundaries and any(
        selected.get("node") == endpoint["node"]
        and ("items" not in selected or endpoint["item"] in selected["items"])
        for selected in placements[node].get("evidence_from", [])
    ):
        rows = {
            (
                row.get("source_attempt_id"),
                row.get("source_attempt_number"),
                item.get("value_digest"),
            ): (row, item)
            for row in observation["guidance"].get("readback", [])
            if row.get("source_graph_node_id") == endpoint["node"]
            and row.get("state") == "resolved"
            for item in row.get("items", [])
            if item.get("item_id") == endpoint["item"]
        }
        if len(rows) != 1:
            raise BundleError(
                "missing-topology",
                "Work boundary lacks one current mapped approved plan reference; preserve session",
            )
        selected, metadata = next(iter(rows.values()))
        if not isinstance(metadata.get("value_digest"), str):
            raise BundleError(
                "unsupported-runtime",
                "Selected plan reference lacks its native value identity",
            )
        reference = {
            "session_id": observation["status"]["session"]["id"],
            "node": endpoint["node"],
            "attempt_id": selected["source_attempt_id"],
            "attempt_number": selected["source_attempt_number"],
        }
        status = observation["status"]
        page = client.read(
            [
                "evidence",
                "read",
                "--source",
                endpoint["node"],
                "--item",
                endpoint["item"],
                "--if-workspace-uuid",
                next(
                    template["preconditions"]["workspace_uuid"]
                    for template in observation["mutation_templates"]
                    if "workspace_uuid" in template.get("preconditions", {})
                ),
                "--if-session-id",
                status["session"]["id"],
            ],
            "evidence.read",
            {"podway.evidence-read-result/v1"},
        )
        if (
            page.get("truncated") is not False
            or page.get("next_page_token") is not None
            or page.get("value_digest") != metadata["value_digest"]
        ):
            raise BundleError(
                "not-established",
                "Exact complete current handoff metadata is unavailable",
            )
        artifact = page["page"]["data"]
    elif node in boundaries or (
        node in frontier["after_first_work"]
        and binding["nodes"][node]["role"] in {"executor", "evaluator"}
    ):
        if runtime["mode"] == "plan-handoff" and node not in boundaries:
            raise BundleError(
                "not-established",
                "The requested no-work handoff boundary has already been passed; preserve session",
            )
        artifact = runtime.get("artifact")
        reference = runtime.get("artifact_reference")
        if not isinstance(artifact, dict) or not isinstance(reference, dict):
            raise BundleError(
                "not-established",
                "Restore the actual previously verified plan metadata from the ordinary checkpoint before work",
            )
    else:
        return {**result, "status": "before-boundary"}
    status = observation["status"]
    counters = [
        row
        for row in status.get("counters", [])
        if row.get("graph_node_id") == endpoint["node"]
    ]
    if (
        reference.get("session_id") != status["session"]["id"]
        or reference.get("node") != endpoint["node"]
        or not isinstance(reference.get("attempt_id"), str)
        or type(reference.get("attempt_number")) is not int
        or len(counters) != 1
        or counters[0].get("attempt_count") != reference["attempt_number"]
    ):
        raise BundleError(
            "not-established",
            "Native rework or session state invalidated the retained plan attachment; restore its actual current reference",
        )
    path = Path(".podway/runtime/handoffs") / initial / "plan.md"
    raw = read_regular(repository, path)
    expected = {
        "location": str(path),
        "location_type": "path",
        "media_type": "text/markdown",
        "sha256_digest": sha256(raw),
        "size_bytes": len(raw),
    }
    if len(raw) > 65536 or artifact != expected:
        raise BundleError(
            "source-drift",
            "Recorded approved plan does not match its exact session-bound bytes",
        )
    return {
        **result,
        "status": "stop-before-work"
        if node in boundaries and runtime["mode"] == "plan-handoff"
        else "verified",
        "verified": True,
        "artifact": artifact,
        "artifact_reference": reference,
    }
