"""Map admitted native work to ordinary assignments without executing transitions."""

import copy
import importlib.util
import json
import os
import re
import stat
import subprocess
import uuid
from contextlib import ExitStack, contextmanager
from itertools import pairwise
from pathlib import Path, PurePosixPath

import yaml
from adaptive_admission import (
    epic_package_binding,
    installed_package,
    read_package,
    recover_squad_start,
    resume_selected,
    selection_contract,
)
from adaptive_bundles import (
    BundleError,
    contained,
    directory,
    read_approved_plan,
    read_regular,
    sha256,
)
from adaptive_channel import selected_plan_reference, valid_plan_reference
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
DUE_OPERATION_OWNERS = {
    "goal-evaluator": {"coordinator", "evaluator"},
    "task-commit": {"coordinator"},
    "technical-review": {"coordinator"},
    "release-qa": {"coordinator"},
    "document-update": {"executor"},
}
SOURCE_IDENTITY = {
    "session_id",
    "placement",
    "attempt_id",
    "item_id",
    "value_digest",
    "producer",
    "work",
    "target",
    "scope",
}
ARTIFACT_IDENTITY = {"path", "media_type", "sha256", "bytes"}
CONSUMER_IDENTITY = {"session_id", "placement", "attempt_id", "scope"}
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


def epic_entrypoint(assignment):
    entrypoint = assignment["target"]["procedure_plan"]["entrypoint"]
    if (
        entrypoint not in {"epic-handler", "epic-squad"}
        or assignment["work"].get("workflow_owner", f"aquarium:{entrypoint}")
        != f"aquarium:{entrypoint}"
    ):
        raise BundleError(
            "incompatible", "Epic invocation has a different workflow owner"
        )
    return entrypoint


def packaged_epic(assignment, binding, family):
    entrypoint = assignment["target"]["procedure_plan"]["entrypoint"]
    return assignment["work"].get(
        "workflow_owner"
    ) == f"aquarium:{entrypoint}" and epic_package_binding(binding, entrypoint, family)


def evidence_applicability(original, obligation, *, unchanged=None):
    """Compare one coverage slice using proofs already verified by its owner."""
    key = ("criterion", "part", "coverage")
    requested = {field: obligation.get(field) for field in key}
    covered = None
    original = original if isinstance(original, dict) else None
    source = original or {}
    receipt = source.get("receipt")
    before, after = source.get("target"), obligation.get("target")
    policy = source.get("policy")
    current_policy = obligation.get("policy")
    reuse = policy.get("reuse") if isinstance(policy, dict) else None
    scope = obligation.get("attribution")
    plan_scope = isinstance(scope, dict) and scope.get("scope") in (
        "task-plan",
        "epic-plan",
    )
    determinants = {
        "command": list,
        "inputs": dict,
        "dependencies": dict,
        "environment": dict,
        "attribution": dict,
    }
    missing, changed = [], []
    for field, kind in determinants.items():
        old, new = source.get(field), obligation.get(field)
        if any(
            not isinstance(value, kind) or not _evidence_context_known(field, value)
            for value in (old, new)
        ):
            missing.append(field)
        elif canonical_json(old) != canonical_json(new):
            changed.append(field)
    if not all(_evidence_identity(value) for value in (before, after)):
        missing.append("target")
    if plan_scope and not all(
        _evidence_identity(record.get("plan")) for record in (source, obligation)
    ):
        missing.append("plan")
    exit_code = source.get("exit_code")
    passing = source.get("outcome") == "pass"

    if (
        source.get("verified") is not True
        or not isinstance(receipt, dict)
        or not _evidence_labels(receipt.get("id"), source.get("execution_id"))
        or not isinstance(receipt.get("sha256"), str)
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", receipt["sha256"])
        or not _evidence_labels(source.get("outcome"))
    ):
        reason = "original-unverified"
    elif not _evidence_labels(*requested.values()) or any(
        source.get(field) != requested[field] for field in key
    ):
        reason = "coverage-mismatch"
    elif obligation.get("impact") != "unchanged":
        reason = (
            "changed-impact"
            if obligation.get("impact") == "changed"
            else "unknown-impact"
        )
    elif (
        reuse not in ("exact", "slice", "fresh")
        or not isinstance(current_policy, dict)
        or type(policy.get("mandatory")) is not bool
        or canonical_json(policy) != canonical_json(current_policy)
    ):
        reason = "policy-unestablished"
    elif reuse == "fresh":
        reason = "mandatory-freshness"
    elif (
        missing
        or not source["command"]
        or not all(isinstance(arg, str) for arg in source["command"])
        or not _evidence_labels(source["command"][0])
    ):
        reason = "context-incomplete"
    elif (
        passing
        and "exit_code" in source
        and (type(exit_code) is not int or exit_code != 0)
    ):
        reason = "original-outcome-conflict"
    elif plan_scope and source["plan"] != obligation["plan"]:
        reason = "plan-changed"
    elif changed:
        reason = "context-changed"
    elif unchanged is not None and (
        not isinstance(unchanged, dict)
        or unchanged.get("verified") is not True
        or not _evidence_labels(unchanged.get("basis"))
        or unchanged.get("receipt") != receipt
        or unchanged.get("before") != before
        or unchanged.get("after") != after
        or any(unchanged.get(field) != requested[field] for field in key)
    ):
        reason = "scope-proof-conflict"
    elif before != after and (reuse != "slice" or unchanged is None):
        reason = "target-mismatch"
    else:
        covered = requested
        reason = "same-target" if before == after else "verified-unchanged-slice"

    return {
        "original": copy.deepcopy(original),
        "target": after,
        "applicable": covered is not None,
        "covered": covered,
        "due": None if covered is not None and passing else requested,
        "reason": reason,
        "missing_context": sorted(missing),
        "changed_context": sorted(changed),
    }


UI_SLICE_FIELDS = ("criterion", "part", "coverage")


def _ui_reuse(row, target):
    prior = row.get("prior")
    if not isinstance(prior, dict):
        return None
    original = prior.get("original")
    comparison = prior.get("comparison")
    if (
        prior.get("independent") is not True
        or not isinstance(original, dict)
        or not isinstance(comparison, dict)
        or comparison.get("target") != target
        or comparison.get("coverage") != row["coverage"]
    ):
        return {
            "original": copy.deepcopy(original),
            "reason": "original-ui-evidence-unestablished",
        }
    current_slice = {field: row[field] for field in UI_SLICE_FIELDS}
    original_slice = {field: original.get(field) for field in UI_SLICE_FIELDS}
    association = prior.get("association")
    if current_slice != original_slice and (
        not isinstance(association, dict)
        or association.get("verified") is not True
        or not _evidence_identity(association.get("basis"))
        or association.get("current") != current_slice
        or association.get("original") != original_slice
        or association.get("target") != target
        or association.get("receipt") != original.get("receipt")
    ):
        return {
            "original": copy.deepcopy(original),
            "reason": "ui-slice-association-unverified",
        }
    proof = prior.get("unchanged")
    result = evidence_applicability(
        original, {**comparison, "impact": row.get("impact")}, unchanged=proof
    )
    if proof is not None:
        result["unchanged"] = copy.deepcopy(proof)
    if current_slice != original_slice:
        result["association"] = copy.deepcopy(association)
    return result


def _ui_reviewer(reviewer, context, target):
    from adaptive_roles import (
        correlate_role_instance,
        validate_duty_evidence,
        validate_independent_seats,
    )

    if (
        not exact_fields(context, CONSUMER_IDENTITY | {"work", "producer"})
        or not isinstance(reviewer, dict)
        or reviewer.get("qualification_verified") is not True
        or not reviewer.get("author_keys")
    ):
        return None
    scoped, claim, basis = (
        reviewer.get("assignment"),
        reviewer.get("claim"),
        reviewer.get("basis"),
    )
    if (
        not isinstance(scoped, dict)
        or not isinstance(basis, dict)
        or not isinstance(claim, dict)
        or not isinstance(claim.get("expected"), dict)
        or not isinstance(claim.get("observation"), dict)
    ):
        return None
    actor = claim["observation"]
    try:
        work, procedure = scoped["work"], scoped["procedure"]
        frame = procedure["native"]
        current = frame["current"]
        profile = scoped["target"]["role_execution"]
        scope = context["scope"]
        identity = work_identity(scoped)
        if (
            scoped["schema"] != "aquarium.assignment/v3"
            or work["display_role"] != "Task Operator"
            or scoped["target"]["role_duty"] != "verification"
            or scoped["authority"]["effects"] != []
            or not _evidence_identity(scope)
            or work["assignment_scope"] != scope
            or profile["scope"] != scope
            or context["work"] != identity
            or not all(
                _evidence_identity(identity[key])
                for key in ("repository", "workflow_owner", "epic")
            )
            or frame["session"]["id"] != context["session_id"]
            or not _evidence_identity(context["session_id"])
            or procedure["node"] != context["placement"]
            or current["node"]["graph_node_id"] != context["placement"]
            or current["node"]["node_type"] != "action"
            or not _evidence_identity(context["placement"])
            or current["attempt"]["attempt_id"] != context["attempt_id"]
            or approved_work_target(scoped, scope) != target
            or (
                context["producer"] is not None
                and actor.get("public_handle") != context["producer"]
            )
        ):
            return None
        scope_field = "task" if work.get("task") is not None else "assignment_scope"
        work_scope = {key: work[key] for key in ("repository", "epic", scope_field)}
        if not _evidence_identity(work_scope[scope_field]):
            return None
        correlation = correlate_role_instance(
            {
                "display_role": work["display_role"],
                "work_scope": work_scope,
                "workflow_session": context["session_id"],
                "profile": profile,
            },
            claim["expected"],
            actor,
            original_operation=claim.get("original_operation"),
        )
        if correlation["status"] != "reusable":
            return None
        if basis.get("selection") == "reuse" and basis == claim.get("specialist"):
            validate_duty_evidence(scoped, {}, claim, actor)
        elif not (
            basis.get("selection") == "assign"
            and basis.get("source") == "coordinator"
            and "specialist" not in claim
            and basis.get("permission") == "read-only"
            and all(
                _evidence_identity(basis.get(field))
                for field in ("trigger", "qualification", "scope", "expected_output")
            )
        ):
            return None
        validate_independent_seats(
            reviewer["author_keys"], [actor], reviewer.get("other_actors", [])
        )
    except (BundleError, KeyError, TypeError, AttributeError):
        return None
    return actor["public_handle"]


def _ui_resolved_observation(row, identity, resolved, context, target, producer):
    references = row.get("evidence")
    if (
        not isinstance(references, list)
        or not references
        or not isinstance(resolved, (list, tuple))
    ):
        return False
    current_slice = dict(zip(UI_SLICE_FIELDS, identity, strict=True))
    matching = []
    for evidence in resolved:
        if (
            not isinstance(evidence, dict)
            or evidence.get("state") != "resolved"
            or evidence.get("slice") != current_slice
            or not source_identity(source := evidence.get("source"))
            or not artifact_identity(artifact := evidence.get("artifact"))
        ):
            continue
        if (
            all(source[key] == context[key] for key in CONSUMER_IDENTITY | {"work"})
            and source["target"] == target
            and source["producer"] == producer
        ):
            matching.append(artifact)
    return all(
        artifact_identity(ref) and matching.count(ref) == 1 for ref in references
    )


def conditional_ui_review(
    *,
    target,
    basis_attempt,
    slices,
    no_impact_reason=None,
    browser_available=False,
    reviewer=None,
    review_context=None,
    review_selected=False,
    review_attempt=None,
    review=None,
    resolved_evidence=(),
):
    """Propose a UI route and retain evidence and gaps for each due slice."""
    if not all(map(_evidence_identity, (target, basis_attempt))):
        raise BundleError("invalid-input", "UI basis needs an exact target and attempt")

    result = {
        "target": target,
        "basis_attempt": basis_attempt,
        "covered": [],
        "gaps": [],
        "review": copy.deepcopy(review),
    }
    if not slices:
        if not review_selected and _evidence_identity(no_impact_reason):
            return {**result, "route": "not-applicable", "reason": no_impact_reason}
        result["gaps"].append(
            {"state": "unverified", "reason": "ui-scope-unestablished"}
        )
        return {**result, "route": "blocked"}
    if no_impact_reason is not None:
        raise BundleError("invalid-input", "No-impact reason conflicts with UI slices")

    due, seen = [], set()
    for row in slices:
        identity = tuple(row.get(field) for field in UI_SLICE_FIELDS)
        if not all(map(_evidence_identity, identity)) or identity in seen:
            raise BundleError(
                "invalid-input", "UI slice identities must be known and unique"
            )
        seen.add(identity)
        reuse = _ui_reuse(row, target)
        entry = {**dict(zip(UI_SLICE_FIELDS, identity, strict=True)), "reuse": reuse}
        if reuse and reuse.get("applicable") and reuse["due"] is None:
            result["covered"].append({**entry, "source": "reuse"})
        else:
            due.append((identity, entry))
    if not due and not review_selected:
        return {**result, "route": "reuse"}

    expected_attempt = review_attempt if review_selected else basis_attempt
    producer = None
    if (
        (browser_available is True or review_selected)
        and isinstance(review_context, dict)
        and _evidence_identity(expected_attempt)
        and review_context.get("attempt_id") == expected_attempt
        and (not review_selected or _evidence_identity(review_context.get("producer")))
    ):
        producer = _ui_reviewer(reviewer, review_context, target)
    if browser_available is not True:
        reason = "rendered-browser-unavailable"
    elif producer is None:
        reason = "independent-ui-reviewer-unavailable"
    elif not review_selected:
        reason = "rendered-observation-due"
    else:
        reason = "current-rendered-observation-unestablished"
    observed = {}
    review_failed = False
    if (
        review_selected
        and producer is not None
        and _evidence_identity(review_attempt)
        and isinstance(review, dict)
        and review.get("target") == target
        and review.get("basis_attempt") == basis_attempt
        and review.get("attempt") == review_attempt
        and review.get("producer") == producer
        and review.get("verified") is True
        and review.get("outcome") in ("pass", "fail")
        and isinstance(review.get("receipt"), dict)
        and _evidence_identity(review["receipt"].get("id"))
        and digest_value(review["receipt"].get("sha256"))
    ):
        review_failed = review["outcome"] == "fail"
        rows = review.get("slices")
        for row in rows if isinstance(rows, list) else ():
            if not isinstance(row, dict):
                observed.clear()
                break
            identity = tuple(row.get(field) for field in UI_SLICE_FIELDS)
            if not all(map(_evidence_identity, identity)) or identity in observed:
                observed.clear()
                break
            observed[identity] = row
    for identity, entry in due:
        row = observed.get(identity, {})
        gap_reason = reason
        if row.get("outcome") == "fail":
            gap_reason = "rendered-observation-failed"
        elif browser_available is True and row.get("outcome") == "pass":
            if _ui_resolved_observation(
                row, identity, resolved_evidence, review_context, target, producer
            ):
                result["covered"].append({**entry, "source": "review"})
                continue
            gap_reason = "rendered-evidence-unresolved"
        result["gaps"].append({**entry, "state": "unverified", "reason": gap_reason})
    if not due:
        result["gaps"].append({"state": "unverified", "reason": "review-scope-missing"})
    if review_failed or (result["gaps"] and reason != "rendered-observation-due"):
        return {**result, "route": "blocked"}
    return {**result, "route": "review"}


def _evidence_labels(*values):
    return all(isinstance(value, str) and value.strip() for value in values)


def _evidence_identity(value):
    return _evidence_labels(value) and value.strip().casefold() != "unknown"


def _evidence_identity_tree_known(value):
    if isinstance(value, dict):
        return all(_evidence_identity_tree_known(item) for item in value.values())
    if isinstance(value, list):
        return all(_evidence_identity_tree_known(item) for item in value)
    if isinstance(value, str):
        return _evidence_identity(value)
    return value is not None


def _evidence_context_known(field, record):
    if field == "attribution":
        return all(
            _evidence_identity(label)
            for label in (record.get("producer"), record.get("scope"))
        )
    if field == "dependencies":
        if "overrides" in record and _evidence_identity(record.get("ruby")):
            overrides = record["overrides"]
            if not isinstance(overrides, dict):
                return False
            # A known Ruby runtime can record these two overrides as explicitly unset.
            overrides = {
                name: value
                for name, value in overrides.items()
                if value is not None or name not in ("RUBYOPT", "RUBYLIB")
            }
            record = {**record, "overrides": overrides}
        return _evidence_identity_tree_known(record)
    if field == "environment":
        return all(
            isinstance(value, dict)
            if name in ("variables", "vars")
            else _evidence_identity_tree_known(value)
            for name, value in record.items()
        )
    return True


def require_exact_acceptance_grant(
    acceptance,
    grant,
    grants,
    *,
    target,
    owner,
    epic,
    task,
    kind,
    closeout=False,
    verified_existing=False,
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
        or grant.get("consumed") is not verified_existing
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
    repository,
    context,
    *,
    change_origin,
    assessments,
    acceptance,
    grant,
    verified_existing=False,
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
        verified_existing=verified_existing,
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
    plan = assignment["target"]["procedure_plan"]
    due = plan.get("due_operations", {})
    if not isinstance(due, dict):
        raise BundleError(
            "invalid-input", "due_operations must map exact Action placements"
        )
    definitions = (
        {
            row["id"]: document["node_definitions"][row["use"]]
            for row in document["graph"]["nodes"]
        }
        if due
        else {}
    )
    for node, operations in due.items():
        declaration = binding["nodes"].get(node, {})
        if (
            definitions.get(node, {}).get("type") != "action"
            or declaration.get("kind") != "action"
            or (declaration.get("role") != "coordinator" and node not in role_slots)
        ):
            raise BundleError(
                "incompatible", "Due operations need a Coordinator or slotted Action"
            )
        if (
            not isinstance(operations, list)
            or any(
                not isinstance(name, str) or name not in DUE_OPERATION_OWNERS
                for name in operations
            )
            or len(set(operations)) != len(operations)
        ):
            raise BundleError(
                "invalid-input",
                "Due operations must name distinct supported operations",
            )
        role = declaration["role"]
        if (
            any(role not in DUE_OPERATION_OWNERS[name] for name in operations)
            or (
                role == "executor"
                and capability_skills(
                    definitions[node], capabilities=declaration["capabilities"]
                )
            )
            or (
                "document-update" in operations
                and not any(slot["duty"] == "delivery" for slot in role_slots[node])
            )
        ):
            raise BundleError(
                "incompatible", "Due capability has no eligible Action owner"
            )
    validate_external_authority(assignment)
    if plan["entrypoint"] == "epic-squad":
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
    for field, check in checks:
        configured = plan.get(field, {})
        if not isinstance(configured, dict):
            check(document, binding, assignment, None)
        for node in configured:
            check(document, binding, assignment, node)
    return role_slots


def exact_fields(value, fields):
    return isinstance(value, dict) and value.keys() == fields


def known(value):
    return isinstance(value, str) and bool(value.strip()) and value != "unknown"


def digest_value(value):
    return isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value)


def canonical_path(value, *, absolute=False):
    if not known(value) or "\0" in value:
        return False
    path = PurePosixPath(value)
    return (
        str(path) == value
        and ".." not in path.parts
        and value not in {"/", ".", "//"}
        and not value.startswith("//")
        and (not absolute or path.is_absolute())
    )


def artifact_identity(artifact):
    return (
        exact_fields(artifact, ARTIFACT_IDENTITY)
        and canonical_path(artifact["path"])
        and known(artifact["media_type"])
        and digest_value(artifact["sha256"])
        and type(artifact["bytes"]) is int
        and artifact["bytes"] >= 0
    )


def source_identity(source):
    return (
        exact_fields(source, SOURCE_IDENTITY)
        and all(known(source[key]) for key in SOURCE_IDENTITY - {"work", "target"})
        and (
            known(source["target"])
            or source["scope"] in {"task-plan", "epic-plan"}
            and valid_plan_reference(source["target"])
        )
        and digest_value(source["value_digest"])
        and exact_fields(
            source["work"], {"repository", "workflow_owner", "epic", "task"}
        )
        and known(source["work"]["repository"])
        and known(source["work"]["workflow_owner"])
    )


def validate_external_authority(assignment):
    entries = assignment["authority"].get("external_evidence", [])
    if not isinstance(entries, list):
        raise BundleError("invalid-input", "External evidence authority must be a list")
    for entry in entries:
        if not exact_fields(
            entry,
            {"approval_reference", "root", "artifact", "modes", "source", "consumer"},
        ):
            raise BundleError(
                "invalid-input",
                "External evidence needs exact approval, source and consumer",
            )
        root, modes, consumer = entry["root"], entry["modes"], entry["consumer"]
        if (
            not known(entry["approval_reference"])
            or not exact_fields(root, {"path", "device", "inode"})
            or not canonical_path(root["path"], absolute=True)
            or not all(
                type(root[key]) is int and root[key] >= 0 for key in ("device", "inode")
            )
            or not artifact_identity(entry["artifact"])
            or not canonical_path(entry["artifact"]["path"], absolute=True)
            or not isinstance(modes, list)
            or not modes
            or any(mode not in ("reference", "body") for mode in modes)
            or len(set(modes)) != len(modes)
            or not source_identity(entry["source"])
            or not exact_fields(consumer, CONSUMER_IDENTITY)
            or not all(known(value) for value in consumer.values())
        ):
            raise BundleError(
                "invalid-input", "External evidence authority is malformed"
            )
    return entries


def current_checkpoint(qualification):
    checkpoint = qualification.get("current_action_checkpoint", {})
    originals = qualification.get("selected_originals", [])
    if (
        not isinstance(checkpoint, dict)
        or not isinstance(checkpoint.get("external_evidence", []), list)
        or not isinstance(checkpoint.get("originals", []), list)
        or not isinstance(originals, list)
    ):
        raise BundleError(
            "invalid-input", "Current Action evidence checkpoint is malformed"
        )
    for original in checkpoint.get("originals", []):
        if (
            not isinstance(original, dict)
            or original.keys()
            - {
                "source",
                "artifact",
                "safe_capture",
                "readable_by",
                "support_for",
                "assignment",
                "applicability",
                "native_completion",
                "role_reservation",
            }
            or not source_identity(original.get("source"))
            or not artifact_identity(original.get("artifact"))
            or (
                "native_completion" in original
                and not artifact_identity(original["native_completion"])
            )
            or (
                "support_for" in original
                and not exact_fields(original["support_for"], CONSUMER_IDENTITY)
            )
        ):
            raise BundleError(
                "invalid-input", "Checkpoint needs exact original evidence identities"
            )
    for original in originals:
        if (
            not isinstance(original, dict)
            or original.get("mode") not in ("body", "reference")
            or not exact_fields(
                original,
                {"source", "artifact", "mode"}
                | ({"body"} if original["mode"] == "body" else set()),
            )
            or not source_identity(original.get("source"))
            or not artifact_identity(original.get("artifact"))
            or (original["mode"] == "body" and not isinstance(original["body"], str))
        ):
            raise BundleError(
                "invalid-input", "Selected original has an invalid identity or mode"
            )
    return checkpoint, originals


@contextmanager
def external_evidence_directory(root, artifact, *, allow_missing=False):
    """Walk from the filesystem root without resolving aliases."""
    root_path = PurePosixPath(root["path"])
    path = PurePosixPath(artifact["path"])
    if root_path not in path.parents:
        raise BundleError("unsafe", "External original leaves its approved root")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    uid = os.geteuid()
    with ExitStack() as stack:
        directory = os.open("/", flags)
        stack.callback(os.close, directory)
        private = False
        for depth, part in enumerate(path.parent.parts[1:], start=2):
            try:
                directory = os.open(part, flags, dir_fd=directory)
            except FileNotFoundError:
                if allow_missing and depth > len(root_path.parts):
                    yield directory, path.parts[depth - 1 :]
                    return
                raise
            stack.callback(os.close, directory)
            info = os.fstat(directory)
            within_root = depth >= len(root_path.parts)
            if info.st_uid not in ({uid} if within_root else {0, uid}) or (
                info.st_mode & 0o022
                and (within_root or not info.st_mode & stat.S_ISVTX)
            ):
                raise BundleError(
                    "unsafe", "External evidence directory has unsafe ownership or mode"
                )
            private |= info.st_uid == uid and not info.st_mode & 0o077
            if depth == len(root_path.parts) and (
                not private
                or (info.st_dev, info.st_ino) != (root["device"], root["inode"])
            ):
                raise BundleError(
                    "unsafe",
                    "Opened external evidence root differs from its private approval",
                )
        yield (directory, (path.name,)) if allow_missing else directory


def read_external_original(root, artifact):
    try:
        with external_evidence_directory(root, artifact) as directory:
            fd = os.open(
                PurePosixPath(artifact["path"]).name,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=directory,
            )
            with os.fdopen(fd, "rb") as stream:
                before = os.fstat(fd)
                if not safe_original_file(
                    before.st_uid, before.st_mode, before.st_nlink
                ):
                    raise BundleError(
                        "unsafe",
                        "External original has unsafe type, alias, owner or mode",
                    )
                if before.st_size != artifact["bytes"]:
                    raise BundleError(
                        "source-drift", "External original byte count changed"
                    )
                raw = stream.read(artifact["bytes"] + 1)
                after = os.stat(
                    PurePosixPath(artifact["path"]).name,
                    dir_fd=directory,
                    follow_symlinks=False,
                )
                if (
                    before.st_dev,
                    before.st_ino,
                    before.st_mode,
                    before.st_uid,
                    before.st_nlink,
                    before.st_size,
                    before.st_mtime_ns,
                    before.st_ctime_ns,
                ) != (
                    after.st_dev,
                    after.st_ino,
                    after.st_mode,
                    after.st_uid,
                    after.st_nlink,
                    after.st_size,
                    after.st_mtime_ns,
                    after.st_ctime_ns,
                ):
                    raise BundleError(
                        "source-drift", "External original changed during read"
                    )
                return raw
    except OSError as error:
        raise BundleError(
            "unsafe", "External original path is unsafe or unreadable"
        ) from error


def safe_original_file(uid, mode, links):
    return (
        uid == os.geteuid()
        and type(mode) is int
        and stat.S_ISREG(mode)
        and not mode & 0o022
        and links == 1
    )


def native_frame(observation):
    status, guidance = observation["status"], observation["guidance"]
    current = status["current"]
    if (
        guidance["node"] != current["node"]
        or guidance.get("attempt") != current["attempt"]
        or guidance.get("revision") != status["session"]["revision"]
        or guidance.get("procedure_digest") != status["procedure"]["digest"]
    ):
        raise BundleError(
            "not-established", "Current native placement, attempt or revision disagrees"
        )
    return status["session"], current["node"], current["attempt"]


def same_native_frame(observation, prior):
    return (
        observation is not None
        and native_frame(observation) == native_frame(prior)
        and observation["status"]["procedure"] == prior["status"]["procedure"]
        and observation["status"].get("goal_revision")
        == prior["status"].get("goal_revision")
    )


def same_evidence_readback(observation, prior):
    return (
        same_native_frame(observation, prior)
        and (
            all(
                observation.get(key) == prior.get(key)
                for key in (
                    "active_items",
                    "active_items_total",
                    "active_items_truncated",
                )
            )
        )
        and all(
            observation["guidance"].get(key) == prior["guidance"].get(key)
            for key in (
                "readback",
                "readback_items_truncated",
                "allowed_actions",
                "allowed_manual_rework_targets",
            )
        )
    )


def native_recorded_value(kind, value):
    typed = {"kind": kind}
    if kind == "artifact":
        typed.update(
            location_kind={"path": "local_path", "reference": "external_reference"}.get(
                value.get("location_type")
            ),
            location=value.get("location"),
            digest=value.get("sha256_digest"),
            size_bytes=value.get("size_bytes"),
            media_type=value.get("media_type"),
        )
    elif kind == "check_result":
        typed = {**value, "kind": "check_result"}
    elif kind != "confirm":
        typed["value"] = value
    return typed


def native_value_digest(kind, value):
    return sha256(canonical_json(native_recorded_value(kind, value)))


def read_selected_value(client, observation, reference, item):
    session, node, attempt = native_frame(observation)
    source = reference["source_graph_node_id"]
    item_id, kind = item["item_id"], item["type"]
    expected_consumer = {"graph_node_id": node["graph_node_id"], **attempt}
    source_fields = {
        "graph_node_id": source,
        "attempt_id": reference["source_attempt_id"],
        "attempt_number": reference["source_attempt_number"],
        "items_digest": reference["items_digest"],
    }
    arguments = [
        "evidence",
        "read",
        "--source",
        source,
        "--item",
        item_id,
        "--if-session-id",
        session["id"],
    ]
    token = None
    offset = 0
    chunks = []
    while True:
        reply = client.read(
            arguments + (["--page-token", token] if token else []),
            "evidence.read",
            {"podway.evidence-read-result/v1"},
        )
        page = reply.get("page", {})
        unit, total = item["size_unit"], item["total_size"]
        size, data = page.get("size"), page.get("data")
        next_token = reply.get("next_page_token")
        if (
            reply.get("procedure_schema") != "podway.procedure/v2"
            or reply.get("consumer") != expected_consumer
            or any(
                reply.get("source", {}).get(key) != value
                for key, value in source_fields.items()
            )
            or reply.get("item")
            != {"item_id": item_id, "type": kind, "revision": item["revision"]}
            or reply.get("value_digest") != item["value_digest"]
            or reply.get("size_unit") != unit
            or reply.get("total_size") != total
            or page.get("offset") != offset
            or type(size) is not int
            or size < 0
            or offset + size > total
            or reply.get("truncated") is not (offset + size < total)
            or (
                offset + size < total
                and (not size or not known(next_token) or next_token == token)
            )
            or (offset + size == total and next_token is not None)
        ):
            raise BundleError(
                "not-established",
                "Native evidence page does not match the selected value",
            )
        if (
            unit == "scalars"
            and kind == "text"
            and isinstance(data, str)
            and len(data) == size
        ):
            chunks.append(data)
        elif (
            unit == "entries"
            and kind == "list"
            and isinstance(data, list)
            and len(data) == size
            and all(isinstance(entry, str) for entry in data)
        ):
            chunks.extend(data)
        elif (
            not offset
            and not next_token
            and (
                (
                    unit == "value"
                    and size == 1
                    and (
                        (kind == "confirm" and data is True)
                        or (kind == "choice" and isinstance(data, str))
                        or (kind == "integer" and type(data) is int)
                        or (kind == "artifact" and isinstance(data, dict))
                    )
                )
                or (
                    unit == "bytes"
                    and kind == "check_result"
                    and isinstance(data, dict)
                    and len(canonical_json(data)) == size
                )
            )
        ):
            chunks.append(data)
        else:
            raise BundleError(
                "not-established", "Native evidence page has the wrong typed data"
            )
        if next_token is None:
            break
        token = next_token
        offset += size
    value = (
        "".join(chunks) if kind == "text" else chunks if kind == "list" else chunks[0]
    )
    if native_value_digest(kind, value) != item["value_digest"]:
        raise BundleError(
            "source-drift", "Complete native evidence differs from its value digest"
        )
    return value


def selected_values(document, placement, observation, client):
    guidance = observation["guidance"]
    rows = guidance.get("readback", [])
    if (
        not isinstance(rows, list)
        or guidance.get("readback_items_truncated") is not False
    ):
        raise BundleError(
            "not-established", "Complete current native evidence selection is required"
        )
    definitions = {
        row["id"]: document["node_definitions"][row["use"]]
        for row in document["graph"]["nodes"]
    }
    selected = {}
    for selector in placement.get("evidence_from", []):
        node = selector["node"]
        source_items = {item["id"]: item for item in definitions[node].get("items", [])}
        names = set(selector.get("items", source_items))
        candidates = [row for row in rows if row.get("source_graph_node_id") == node]
        if len(candidates) > 1:
            raise BundleError(
                "not-established", "Selected native evidence origin is ambiguous"
            )
        row = candidates[0] if candidates else {}
        if row.get("state") != "resolved":
            if selector.get("required", True):
                raise BundleError(
                    "not-established", "Required native evidence source is unresolved"
                )
            continue
        items = row.get("items")
        if (
            not isinstance(items, list)
            or row.get("items_truncated") is not False
            or row.get("items_total") != len(items)
            or not digest_value(row.get("items_digest"))
            or not known(row.get("source_attempt_id"))
            or type(row.get("source_attempt_number")) is not int
        ):
            raise BundleError(
                "not-established", "Selected native evidence metadata is incomplete"
            )
        for item in items:
            name = item.get("item_id")
            if name not in names:
                continue
            if (
                (node, name) in selected
                or item.get("type") != source_items[name]["type"]
                or not digest_value(item.get("value_digest"))
                or type(item.get("total_size")) is not int
                or item["total_size"] < 0
                or type(item.get("revision")) is not int
            ):
                raise BundleError(
                    "not-established", "Selected native item identity is invalid"
                )
            selected[node, name] = {
                "placement": node,
                "attempt_id": row["source_attempt_id"],
                "attempt_number": row["source_attempt_number"],
                "item_id": name,
                "type": item["type"],
                "value_digest": item["value_digest"],
                "value": read_selected_value(client, observation, row, item),
            }
        if selector.get("required", True) and any(
            source_items[name].get("required", True) and (node, name) not in selected
            for name in names
        ):
            raise BundleError("not-established", "A required selected item is missing")
    return list(selected.values())


def read_current_values(document, placement, observation, client):
    try:
        values = selected_values(document, placement, observation, client)
    except BundleError as error:
        if error.code != "EVIDENCE_PAGE_TOKEN_STALE":
            raise
        renewed = client.health()
        if not same_evidence_readback(renewed, observation):
            raise BundleError(
                "source-drift", "Current native attempt moved during evidence paging"
            ) from error
        values = selected_values(document, placement, renewed, client)
    return values


def recorded_artifact(value):
    if not isinstance(value, dict) or value.get("location_type") not in (
        "path",
        "reference",
    ):
        return None
    if value["location_type"] == "reference" and not canonical_path(
        value.get("location"), absolute=True
    ):
        return None
    artifact = {
        "path": value.get("location"),
        "media_type": value.get("media_type"),
        "sha256": value.get("sha256_digest"),
        "bytes": value.get("size_bytes"),
    }
    return artifact if artifact_identity(artifact) else None


def original_for_item(assignment, checkpoint, session, row):
    artifact = recorded_artifact(row["value"])
    if artifact is None:
        raise BundleError(
            "not-established", "Selected artifact requires an exact local original"
        )
    identity = {
        **{
            key: row[key]
            for key in ("placement", "attempt_id", "item_id", "value_digest")
        },
        "session_id": session["id"],
    }
    matches = [
        original
        for original in checkpoint.get("originals", [])
        if original["artifact"] == artifact
        and all(original["source"][key] == field for key, field in identity.items())
        and original["source"]["work"] == work_identity(assignment)
    ]
    if len(matches) != 1:
        raise BundleError(
            "not-established", "Selected artifact lacks one attributed original"
        )
    return matches[0]


def work_identity(assignment):
    return {
        key: assignment["work"].get(key)
        for key in ("repository", "workflow_owner", "epic", "task")
    }


def materialize_original(
    repository,
    original,
    consumer,
    authority,
    checkpoint,
    supplied,
    *,
    invalid_report_code=None,
):
    source, artifact = original["source"], original["artifact"]
    matches = [row for row in supplied if row["source"] == source]
    if len(matches) > 1 or (matches and matches[0]["artifact"] != artifact):
        raise BundleError(
            "not-established", "Supplied original conflicts with the selected artifact"
        )
    selected = matches[0] if matches else {}
    path = Path(artifact["path"])
    external = path.is_absolute() and not path.is_relative_to(repository)
    mode = selected.get("mode", "reference" if external else "body")
    if external:
        grants = [
            grant
            for grant in authority
            if grant in checkpoint.get("external_evidence", [])
            and grant["source"] == source
            and grant["artifact"] == artifact
            and grant["consumer"] == consumer
            and mode in grant["modes"]
        ]
        if not selected or len(grants) != 1:
            raise BundleError(
                "authority-required",
                "Current consumer lacks exact external original authority",
            )
        root = grants[0]["root"]
        if mode == "body":
            capture = original.get("safe_capture")
            if (
                not exact_fields(capture, {"root", "artifact", "producer", "file"})
                or capture["root"] != root
                or capture["artifact"] != artifact
                or capture["producer"] != source["producer"]
                or not exact_fields(capture["file"], {"uid", "mode", "links"})
                or not safe_original_file(**capture["file"])
            ):
                raise BundleError(
                    "not-established", "External body lacks an attributed safe capture"
                )
            # Reopen the approved directory chain, not the source file, for a captured body.
            try:
                with external_evidence_directory(root, artifact):
                    raw = selected["body"].encode("utf-8")
            except (OSError, UnicodeError) as error:
                raise BundleError(
                    "unsafe", "External body origin is unsafe or unreadable"
                ) from error
        else:
            raw = read_external_original(root, artifact)
    else:
        raw = read_regular(repository, path)
    if len(raw) != artifact["bytes"] or sha256(raw) != artifact["sha256"]:
        raise BundleError("source-drift", "Original artifact byte identity changed")
    if mode != "body" and original.get("readable_by") != consumer:
        raise BundleError(
            "not-established",
            "Original reference is unreadable by its scoped recipient",
        )
    try:
        rendered = {"body": raw.decode("utf-8")} if mode == "body" else {}
        report = (
            json.loads(raw) if artifact["media_type"] == "application/json" else None
        )
    except (UnicodeError, ValueError) as error:
        raise BundleError(
            invalid_report_code or "not-established", "Original evidence is unreadable"
        ) from error
    if mode == "body" and selected and rendered["body"] != selected["body"]:
        raise BundleError("source-drift", "Supplied body differs from the original")
    if report is not None or invalid_report_code is not None:
        try:
            report = role_report_view(report, original, artifact)
            validate_report_origin(source, report)
        except BundleError as error:
            if invalid_report_code is None:
                raise
            raise BundleError(invalid_report_code, str(error)) from error
    return {"source": source, "artifact": artifact, "mode": mode, **rendered}, report


def role_report_view(report, original, artifact=None):
    if "role_reservation" not in original:
        return report
    from adaptive_roles import settled_role_report

    try:
        return settled_role_report(report, original["role_reservation"], pin=artifact)
    except (KeyError, TypeError, ValueError) as error:
        raise BundleError("not-established", str(error)) from error


def validate_report_origin(source, report):
    if not isinstance(report, dict):
        raise BundleError("not-established", "Original JSON artifact must be an object")
    if report.get("schema") in (
        "aquarium.executor-handoff/v3",
        "aquarium.evaluator-assessment/v3",
    ):
        procedure, native, work, target = (
            report.get(key) for key in ("procedure", "native", "work", "target")
        )
        if not all(
            isinstance(field, dict) for field in (procedure, native, work, target)
        ):
            raise BundleError(
                "not-established", "Ordinary report has incomplete origin fields"
            )
        scope = work.get("assignment_scope")
        frame = procedure.get("native") or {}
        if not isinstance(frame, dict) or not isinstance(
            frame.get("current", {}), dict
        ):
            raise BundleError(
                "not-established", "Ordinary report has invalid native origin"
            )
        session = frame.get("session", procedure.get("session", {}))
        attempt = frame.get("current", {}).get("attempt", procedure.get("attempt", {}))
        if (
            not isinstance(session, dict)
            or not isinstance(attempt, dict)
            or native.get("public_handle") != source["producer"]
            or any(work.get(key) != value for key, value in source["work"].items())
            or scope != source["scope"]
            or source["target"]
            not in (target.get("candidate"), target.get("plan"), target.get("base"))
            or session.get("id") != source["session_id"]
            or procedure.get("node") != source["placement"]
            or attempt.get("attempt_id") != source["attempt_id"]
        ):
            raise BundleError(
                "not-established",
                "Ordinary report differs from the selected producer and scope",
            )
    elif "observed_producer" in report:
        if (
            not isinstance(report["observed_producer"], dict)
            or report.get("author") != source["producer"]
            or report.get("observed_producer", {}).get("name") != source["producer"]
            or report.get("task") != source["work"]["task"]
            or report.get("target") != source["target"]
        ):
            raise BundleError(
                "not-established",
                "Original plan differs from the selected producer and target",
            )


def complete_original_assignment(original, report, *, invalid_report_code=None):
    """Validate the original issued brief without an independent filesystem read."""
    checkpoint = original.get("assignment")
    supplied = report.get("assignment")
    reservation = original.get("role_reservation")
    if isinstance(reservation, dict):
        reserved = reservation.get("assignment")
        captured = (
            reserved
            if supplied == reserved
            else reservation.get("original", {}).get("issued_assignment")
        )
        if checkpoint is not None and checkpoint != captured:
            raise BundleError("not-established", "Captured issued assignments differ")
        checkpoint = captured
    if not isinstance(checkpoint, dict):
        raise BundleError("not-established", "Complete original assignment is required")
    if exact_fields(checkpoint, {"reference", "body"}):
        reference, body = checkpoint["reference"], checkpoint["body"]
        if (
            not isinstance(reference, dict)
            or not canonical_path(reference.get("path"))
            or not isinstance(body, str)
            or not digest_value(reference.get("sha256"))
            or type(reference.get("bytes")) is not int
            or len(body.encode()) != reference["bytes"]
            or sha256(body.encode()) != reference["sha256"]
        ):
            raise BundleError(
                "not-established",
                "Original assignment capture has invalid pinned bytes",
            )
        try:
            issued = json.loads(body)
        except ValueError as error:
            raise BundleError(
                "not-established", "Original assignment capture is unreadable"
            ) from error
    else:
        reference = checkpoint
        issued = checkpoint
    assigned = ordinary(issued)
    if supplied != reference:
        raise BundleError(
            invalid_report_code or "not-established",
            "Report does not match its original assignment",
        )
    if (
        any(
            report.get(key) != assigned[key]
            for key in ("work", "procedure", "authority")
        )
        or not isinstance(report.get("evidence"), list)
        or not report["evidence"]
        or not isinstance(report.get("gaps"), list)
        or not isinstance(report.get("target"), dict)
        or any(
            report["target"].get(key) != value
            for key, value in assigned["target"].items()
        )
    ):
        raise BundleError(
            invalid_report_code or "not-established",
            "Ordinary original differs from its issued scope or authority",
        )
    return assigned


def complete_executor_original(original, report):
    assigned = complete_original_assignment(original, report)
    if (
        report.get("schema") != "aquarium.executor-handoff/v3"
        or assigned["role"] != "executor"
        or not isinstance(report.get("deliverables"), list)
        or not isinstance(report.get("changed_artifacts"), list)
        or not isinstance(report.get("results"), list)
        or not report["results"]
        or not isinstance(report.get("settlement"), dict)
        or not known(report.get("next_owner"))
    ):
        raise BundleError(
            "not-established", "Complete ordinary Executor original is required"
        )
    return assigned


def factual_path_identity(repository, path, external_roots):
    local = path.is_relative_to(repository)
    with ExitStack() as stack:
        if local:
            path = contained(repository, path)
            parent = path.parent
            tail = (path.name,)
            while True:
                fd = stack.enter_context(
                    directory(repository, parent, allow_missing=True)
                )
                if fd is not None:
                    break
                stack.close()
                tail = (parent.name, *tail)
                parent = parent.parent
        else:
            root = max(
                (root for root in external_roots if Path(root["path"]) in path.parents),
                default=None,
                key=lambda root: len(Path(root["path"]).parts),
            )
            if root is None:
                raise BundleError(
                    "unsafe", "Factual path has no approved physical root"
                )
            fd, tail = stack.enter_context(
                external_evidence_directory(
                    root, {"path": str(path)}, allow_missing=True
                )
            )
        if len(tail) == 1:
            try:
                info = os.stat(tail[0], dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                if not stat.S_ISREG(info.st_mode):
                    raise BundleError("unsafe", "Factual path is not a regular file")
                return info.st_dev, info.st_ino
        ancestor = os.fstat(fd)
        return ancestor.st_dev, ancestor.st_ino, tail


def settled_factual_outputs(repository, report, source, checkpoint, external_roots):
    settlement = report["settlement"]
    outputs = settlement.get("outputs")
    if not isinstance(outputs, list) or any(
        field in settlement and settlement[field] is not True
        for field in ("execution_settled", "descendants_settled")
    ):
        return False
    identities = {}

    def identity(spelling):
        if not canonical_path(spelling):
            raise BundleError("unsafe", "Factual support path is not canonical")
        path = repository / spelling
        if path not in identities:
            try:
                identities[path] = factual_path_identity(
                    repository, path, external_roots
                )
            except (BundleError, OSError) as error:
                raise BundleError(
                    "not-established", "Factual support path has no safe identity"
                ) from error
        return identities[path]

    producer = source["producer"]
    borrowed = {}
    for pinned in checkpoint.get("originals", []):
        if (
            pinned["source"]["producer"] != producer
            and pinned["source"]["work"] == source["work"]
            and pinned["source"]["target"] == source["target"]
        ):
            borrowed.setdefault(identity(pinned["artifact"]["path"]), []).append(pinned)
    closed = set()
    for row in outputs:
        if (
            not isinstance(row, dict)
            or not known(row.get("path"))
            or row.get("creator") != producer
            or row.get("creator_settled") is not True
            or row.get("consumers_settled") is not True
            or (
                row.get("disposition") != "removed"
                and (
                    row.get("disposition") != "retained"
                    or not all(
                        known(row.get(field))
                        for field in ("consumer", "reason", "retention_end")
                    )
                )
            )
        ):
            return False
        key = identity(row["path"])
        if key in closed or key in borrowed:
            return False
        closed.add(key)
    paths = {}
    occurrences = [
        *report["evidence"],
        *(item for row in report["results"] for item in row["evidence"]),
    ]
    for item in occurrences:
        if isinstance(item, dict) and "path" in item:
            paths.setdefault(identity(item["path"]), []).append(item)
    known_paths = frozenset(identities)
    known_identities = frozenset(identities.values())
    for item in occurrences:
        if not isinstance(item, str):
            continue
        if (
            item.startswith("/")
            or Path(os.path.normpath(repository / item)) in known_paths
        ):
            key = identity(item)
        elif known_identities and canonical_path(item):
            try:
                key = identity(item)
            except BundleError:
                continue
            if key not in known_identities:
                continue
        else:
            continue
        paths.setdefault(key, []).append(item)
    for key, entries in paths.items():
        owners = {
            row["creator"]
            for row in entries
            if isinstance(row, dict) and known(row.get("creator"))
        }
        if len(owners) != 1:
            return False
        owner = next(iter(owners))
        if owner == producer:
            if key not in closed:
                return False
        elif key in closed or not any(
            pinned["source"]["producer"] == owner
            and all(
                isinstance(row, dict)
                and row.get("creator") == owner
                and row.get("sha256") == pinned["artifact"]["sha256"]
                and type(row.get("bytes")) is int
                and row["bytes"] == pinned["artifact"]["bytes"]
                for row in entries
            )
            for pinned in borrowed.get(key, ())
        ):
            return False
    return True


def approved_work_target(assignment, scope):
    from adaptive_squad import ASSESSMENT_PHASES

    target = assignment["target"]
    squad = target.get("squad", {})
    node = (assignment.get("procedure") or {}).get("node")
    phase = (
        target.get("procedure_plan", {})
        .get("squad_phases", {})
        .get(node, ASSESSMENT_PHASES.get(node))
    )
    if scope.startswith("affected-") or phase == "affected-result":
        phase = squad.get("correction", {}).get("phase") or phase
    field = (
        "plan"
        if scope.endswith("-plan") or phase in ("task-plan", "epic-plan")
        else "candidate"
    )
    if field == "plan":
        return selected_plan_reference(target)
    top, owned = target.get(field), squad.get(field)
    return (top or owned) if not (top and owned and top != owned) else None


def coherent_affected_epic_criteria(report, assigned):
    from adaptive_squad import assessment_rows, criterion_rows

    expected = set(assigned["success_criteria"])
    checkpoint = report.get("checkpoint_assessment")
    try:
        criteria = criterion_rows(report.get("criteria"))
        due = {
            (criterion, part)
            for criterion, part in criteria
            if f"{criterion}:{part}" in expected
            or (part == "whole" and criterion in expected)
        }
        covered = {f"{criterion}:{part}" for criterion, part in due}
        covered.update(criterion for criterion, part in due if part == "whole")
        _, scoped = assessment_rows(report, "affected-epic", due)
    except BundleError:
        return False
    if not due or not expected <= covered:
        return False
    for rows in [report["criteria"]] + (
        [checkpoint["criteria"]] if checkpoint is not None else []
    ):
        if not _handler_criterion_evidence(rows) or any(
            "state" in row
            and (
                row["state"] not in ("met", "unmet", "unverified", "not-applicable")
                or (
                    row["state"] in ("met", "not-applicable")
                    and any(
                        part["state"] in ("unmet", "unverified")
                        for part in row.get("parts") or []
                    )
                )
            )
            for row in rows
        ):
            return False
    negative = {"unmet", "unverified"}
    due_states = set(scoped.values())
    result = report["checkpoint_result"]
    return (
        (result == "pass") == due_states.isdisjoint(negative)
        and (result != "inconclusive" or "unverified" in due_states)
        and (result != "fail" or "unmet" in due_states)
        and all(
            state not in negative or criteria[key] == state
            for key, state in scoped.items()
        )
        and (
            report["verdict"] != "pass"
            or (result == "pass" and negative.isdisjoint(criteria.values()))
        )
        and (
            checkpoint is None
            or (
                checkpoint["state"]
                == {"pass": "met", "fail": "unmet", "inconclusive": "unverified"}[
                    result
                ]
                and all(
                    field not in checkpoint
                    or (
                        type(checkpoint[field]) is int
                        and checkpoint[field] == list(scoped.values()).count(state)
                    )
                    for field, state in (
                        ("due_unmet", "unmet"),
                        ("due_unverified", "unverified"),
                    )
                )
            )
        )
    )


def affected_epic_original(original, report, current_target):
    source = original["source"]
    if (
        not known(current_target)
        or source["scope"] != "affected-epic"
        or source["target"] != current_target
    ):
        return False
    assigned = complete_original_assignment(original, report)
    if (
        assigned["role"] != "evaluator"
        or assigned["checkpoint"] != source["placement"]
        or approved_work_target(assigned, source["scope"]) != current_target
        or report["work"].get("display_role") != "Epic Evaluator"
        or report.get("checkpoint") != assigned["checkpoint"]
        or report["authority"].get("effects") != []
        or report.get("verdict") not in ("pass", "rework", "evidence-needed")
        or report.get("checkpoint_result") not in ("pass", "fail", "inconclusive")
        or not isinstance(report.get("technical_review"), dict)
        or not isinstance(report.get("executor_result_references"), list)
        or not report["executor_result_references"]
    ):
        return False
    if not coherent_affected_epic_criteria(report, assigned):
        return False
    identity = {key: source[key] for key in ("target", "producer", "scope")}
    direct = report.get("applicability")
    pinned = original.get("applicability")
    if pinned is not None and (
        not isinstance(pinned, dict)
        or pinned.get("report_sha256") != original["artifact"]["sha256"]
        or not coherent_applicability(pinned, identity, frozen=True)
    ):
        return False
    if isinstance(direct, dict) and "status" in direct:
        return coherent_applicability(direct, identity)
    return pinned is not None and (direct in (None, [], {}) or direct == identity)


def coherent_applicability(proof, identity, *, frozen=False):
    allowed = identity.keys() | {"status", "basis", "unknown_impact"}
    if frozen:
        allowed.add("report_sha256")
    return (
        proof.keys() <= allowed
        and proof.get("status") in ("pass", "current", "applicable")
        and proof.get("unknown_impact", False) is False
        and known(proof.get("basis"))
        and all(proof.get(key) == value for key, value in identity.items())
    )


FAILURE_CONTENT = {
    "symptoms",
    "reproduction",
    "confirmed_facts",
    "attempted_actions",
    "unknowns",
    "requested_support",
    "expected_impact",
    "resumption_conditions",
}


def no_candidate_rows(report):
    results = report.get("results")
    if not isinstance(results, list):
        return []
    return [
        row
        for row in results
        if isinstance(row, dict) and row.get("candidate-state") == "no-candidate"
    ]


def failure_details(report):
    if (
        not isinstance(report, dict)
        or report.get("schema") != "aquarium.executor-handoff/v3"
        or not isinstance(report.get("results"), list)
        or not isinstance(report.get("evidence"), list)
        or not report["evidence"]
        or not isinstance(report.get("gaps"), list)
    ):
        return None
    rows = no_candidate_rows(report)
    if len(rows) != 1:
        return None
    row = rows[0]
    settlement = report.get("settlement")
    if (
        not FAILURE_CONTENT <= row.keys()
        or any(
            not row[key] for key in FAILURE_CONTENT - {"unknowns", "requested_support"}
        )
        or row.get("unsettled_operations") != []
        or not known(row.get("original_operation"))
        or not isinstance(settlement, dict)
        or settlement.get("original_operation") != row["original_operation"]
        or settlement.get("execution_settled") is not True
        or settlement.get("descendants_settled") is not True
    ):
        return None
    return row


def current_consumer(assignment, observation, scope=None):
    session, node, attempt = native_frame(observation)
    return {
        "session_id": session["id"],
        "placement": node["graph_node_id"],
        "attempt_id": attempt["attempt_id"],
        "scope": scope
        or assignment["work"].get("assignment_scope")
        or node["graph_node_id"],
    }


def active_failure_original(document, observation, original):
    """Use the complete native value on the failure's own active Action."""
    source = original["source"]
    node = observation["status"]["current"]["node"]
    definition_id = node["node_definition_id"]
    if node.get("node_type") != "action" or not any(
        placement["id"] == source["placement"] and placement["use"] == definition_id
        for placement in document["graph"]["nodes"]
    ):
        return False
    if not any(
        item["id"] == source["item_id"] and item["type"] == "artifact"
        for item in document["node_definitions"].get(definition_id, {}).get("items", [])
    ):
        return False
    items = observation.get("active_items")
    if (
        not isinstance(items, list)
        or observation.get("active_items_truncated") is not False
        or observation.get("active_items_total") != len(items)
    ):
        return False
    matched = [item for item in items if item.get("item_id") == source["item_id"]]
    if len(matched) != 1:
        return False
    item = matched[0]
    value = item.get("value")
    return (
        item.get("satisfied") is True
        and item.get("type") == "artifact"
        and item.get("value_truncated") is False
        and type(item.get("revision")) is int
        and item["revision"] > 0
        and recorded_artifact(value) == original["artifact"]
        and native_value_digest("artifact", value) == source["value_digest"]
    )


def manual_rework_context(
    repository,
    document,
    binding,
    assignment,
    observation,
    checkpoint,
    supplied,
    consumer,
):
    recovery = checkpoint.get("rework")
    if recovery is None:
        return None
    blocked = {
        "status": "blocked",
        "reason": "Unproved current original or manual rework authority",
    }
    mapping = assignment["target"]["procedure_plan"].get("manual_rework")
    if (
        binding["family"] != "goal"
        or not exact_fields(mapping, {"task-implement", "task-correct", "task-plan"})
        or not all(known(node) for node in mapping.values())
        or len(set(mapping.values())) != len(mapping)
        or any(
            binding["nodes"].get(node, {}).get("role") != "executor"
            or binding["nodes"][node].get("kind") != "action"
            for node in mapping.values()
        )
        or mapping["task-plan"]
        not in document.get("manual_rework", {}).get("allowed_targets", [])
        or not isinstance(recovery, dict)
    ):
        return blocked
    source = recovery.get("source")
    originals = [
        row for row in checkpoint.get("originals", []) if row["source"] == source
    ]
    if len(originals) != 1 or source["work"] != work_identity(assignment):
        return blocked
    original = originals[0]
    target = mapping["task-plan"]
    placements = {mapping["task-implement"], mapping["task-correct"]}
    actual_session, actual_node, actual_attempt = native_frame(observation)
    historical = consumer["placement"] == target
    predecessor = recovery.get("observation") if historical else observation
    if not isinstance(predecessor, dict):
        return blocked
    prior_session, prior_node, prior_attempt = native_frame(predecessor)
    prior = predecessor["guidance"]
    prior_rev = prior_session["revision"]
    if (
        prior_session["id"] != actual_session["id"]
        or source["session_id"] != prior_session["id"]
        or predecessor["status"]["procedure"] != observation["status"]["procedure"]
        or predecessor["status"].get("goal_revision")
        != observation["status"].get("goal_revision")
        or source["placement"] != prior_node["graph_node_id"]
        or source["placement"] not in placements
        or source["attempt_id"] != prior_attempt["attempt_id"]
        or "session.rework" not in prior.get("allowed_actions", [])
        or target not in prior.get("allowed_manual_rework_targets", [])
        or not active_failure_original(document, predecessor, original)
    ):
        return blocked
    prior_consumer = {
        "session_id": prior_session["id"],
        "placement": source["placement"],
        "attempt_id": source["attempt_id"],
        "scope": source["scope"],
    }
    grant = assignment["authority"].get("plan_change")
    if (
        not isinstance(grant, dict)
        or grant != recovery.get("plan_change")
        or grant.get("source") != "coordinator"
        or grant.get("decision") != "approved"
        or not known(grant.get("reference"))
        or not known(grant.get("plan_change_scope"))
        or grant.get("work") != source["work"]
        or grant.get("source_target") != source["target"]
        or grant.get("source_attempt") != prior_consumer
        or grant.get("revision") != prior_rev
        or grant.get("target") != target
    ):
        return blocked
    if historical:
        transition = recovery.get("transition")
        successor = recovery.get("successor_observation")
        if not isinstance(transition, dict) or not isinstance(successor, dict):
            return blocked
        mutation, transaction = transition.get("result"), transition.get("session")
        successor_session, successor_node, successor_attempt = native_frame(successor)
        if (
            transition.get("schema") != "podway.output/v4"
            or transition.get("command") != "session.rework"
            or not isinstance(mutation, dict)
            or not isinstance(transaction, dict)
            or mutation.get("schema") != "podway.rework-result/v2"
            or mutation.get("reactivated") is not False
            or not known(mutation.get("reason"))
            or transaction.get("id") != actual_session["id"]
            or transaction.get("revision_before") != prior_rev
            or mutation.get("from_graph_node_id") != source["placement"]
            or mutation.get("to_graph_node_id") != actual_node["graph_node_id"]
            or mutation.get("target_attempt_id") != actual_attempt["attempt_id"]
            or type(mutation.get("revision")) is not int
            or not prior_rev < mutation["revision"] <= actual_session["revision"]
            or transaction.get("revision_after") != mutation["revision"]
            or successor_attempt != actual_attempt
            or successor_node != actual_node
            or successor_session["id"] != actual_session["id"]
            or successor_session["revision"] != mutation["revision"]
            or successor["status"]["procedure"] != observation["status"]["procedure"]
            or successor["status"].get("goal_revision")
            != observation["status"].get("goal_revision")
        ):
            return blocked
    elif prior_consumer != consumer:
        return blocked
    rendered, report = materialize_original(
        repository,
        original,
        consumer,
        assignment["authority"].get("external_evidence", []),
        checkpoint,
        supplied,
    )
    if not isinstance(report, dict):
        return blocked
    complete_executor_original(original, report)
    failure = failure_details(report)
    settlement = recovery.get("settlement")
    if failure is None or settlement != {
        "original_operation": failure["original_operation"],
        "source": source,
        "execution_settled": True,
        "descendants_settled": True,
    }:
        return blocked
    return {
        "status": "historical-original" if historical else "eligible",
        "target": target,
        "original": rendered,
        "reason": failure["symptoms"],
    }


def current_failure(
    values,
    reports,
    observation,
    assignment,
    *,
    live_failure=None,
    available_candidate="available",
    verified_candidate=None,
):
    """Carry typed negatives only when the selected original supports them."""
    state_items = {"candidate-state", "assessment-state"}
    observed = [
        (row["item_id"], row["value"], row["placement"])
        for row in values
        if row["item_id"] in state_items
    ]
    active = [
        (row["item_id"], row["value"], None)
        for row in observation.get("active_items", [])
        if row.get("item_id") in state_items and row.get("value") is not None
    ]
    if live_failure is not None and any(
        row.get("type") != "choice"
        or row.get("satisfied") is not True
        or row.get("value_truncated") is not False
        for row in observation["active_items"]
        if row.get("item_id") in state_items
        and (row.get("value") is not None or row.get("required_now") is True)
    ):
        return {"status": "blocked", "reason": "Recorded current state is incomplete"}
    states = {name: value for name, value, _ in (*observed, *active)}
    originals = [
        (original, report) for original, report in reports if isinstance(report, dict)
    ]
    if (
        live_failure is None
        and not states
        and not any(no_candidate_rows(report) for _, report in originals)
    ):
        return None
    current_target = approved_work_target(assignment, "affected-epic")
    candidates = [(live_failure, "no-candidate")] if live_failure is not None else []
    if verified_candidate is not None:
        candidates.append((verified_candidate, "available"))
    for original, report in originals:
        source = original["source"]
        if report.get("schema") != "aquarium.executor-handoff/v3":
            continue
        if no_candidate_rows(report):
            if not failure_details(report):
                return {
                    "status": "blocked",
                    "reason": "Original no-candidate report is incomplete",
                }
            complete_executor_original(original, report)
            candidates.append((source, "no-candidate"))
        elif (
            verified_candidate is None
            and known(current_target)
            and report["target"].get("candidate") == source["target"] == current_target
        ):
            complete_executor_original(original, report)
            candidates.append((source, "available"))
    assessments = [
        original["source"]
        for original, report in originals
        if report.get("schema") == "aquarium.evaluator-assessment/v3"
        and affected_epic_original(original, report, current_target)
        and any(
            value == "available" and candidate["target"] == current_target
            for candidate, value in candidates
        )
    ]
    has_failure = any(value == "no-candidate" for _, value in candidates)
    if live_failure is not None and any(
        value == "available" for _, value in candidates
    ):
        return {
            "status": "blocked",
            "reason": "Selected candidate contradicts the active failure",
        }
    for name, value, node in (*observed, *active):
        if name == "candidate-state":
            supported = any(
                value == (available_candidate if actual == "available" else actual)
                and (node is None or source["placement"] == node)
                for source, actual in candidates
            )
        else:
            supported = (
                value == "available"
                and any(
                    node is None or source["placement"] == node
                    for source in assessments
                )
            ) or (value == "unavailable" and has_failure and not assessments)
        if not supported or value != states[name]:
            return {
                "status": "blocked",
                "reason": "Copied state disagrees with its current original producer",
            }
    if live_failure is not None:
        return None
    if has_failure or states.get("assessment-state") == "unavailable":
        return {
            "status": "blocked",
            "candidate-state": "no-candidate",
            **states,
            "check-state": "not-designed-not-run",
        }
    return None


def current_factual_originals(
    repository,
    assignment,
    checkpoint,
    supplied,
    consumer,
    *,
    handler_validation,
    client,
):
    """Join an attributed non-author TO/EX fact report from this Action only."""
    from adaptive_roles import (
        SUPPORT_DECISIONS,
        current_role_evidence,
        original_author_keys,
        retained_assessment_actor_keys,
    )

    selected = []
    for original in checkpoint.get("originals", []):
        if original.get("support_for") != consumer:
            continue
        source = original["source"]
        if (
            source["work"] != work_identity(assignment)
            or any(
                source[key] != consumer[key]
                for key in ("session_id", "placement", "attempt_id")
            )
            or source["target"] != approved_work_target(assignment, consumer["scope"])
        ):
            raise BundleError(
                "not-established",
                "Factual support needs the same original Action and current target",
            )
        evidence, report = materialize_original(
            repository,
            original,
            consumer,
            assignment["authority"].get("external_evidence", []),
            checkpoint,
            supplied,
        )
        if (
            not isinstance(report, dict)
            or report.get("schema") != "aquarium.executor-handoff/v3"
            or report["work"].get("display_role")
            not in ("Task Operator", "Release Executor")
            or report.get("changed_artifacts") != []
            or report.get("authority", {}).get("effects") != []
            or SUPPORT_DECISIONS & report.keys()
            or not isinstance(report.get("results"), list)
            or not report["results"]
            or not all(
                exact_fields(row, {"fact", "evidence"})
                and known(row["fact"])
                and isinstance(row["evidence"], list)
                and row["evidence"]
                for row in report["results"]
            )
        ):
            raise BundleError(
                "not-established",
                "Evaluator support original must contain only attributed facts",
            )
        original_assignment = complete_executor_original(original, report)
        external_roots = [
            grant["root"]
            for grant in assignment["authority"].get("external_evidence", [])
            if grant in checkpoint.get("external_evidence", [])
            and grant["consumer"] == consumer
            and grant["source"]["work"] == source["work"]
            and grant["source"]["target"] == source["target"]
        ]
        if (
            original_assignment["authority"].get("effects") != []
            or approved_work_target(original_assignment, consumer["scope"])
            != source["target"]
            or not settled_factual_outputs(
                repository, report, source, checkpoint, external_roots
            )
        ):
            raise BundleError(
                "not-established",
                "Factual support needs scoped original authority and output settlement",
            )
        node_evidence = current_role_evidence(assignment, consumer["placement"])
        references = node_evidence.get("original_authors")
        if handler_validation and assignment["work"].get("task") is None:
            author_keys = validation_author_keys(
                repository, assignment, checkpoint, references, client
            )
        else:
            target = assignment["target"]
            author_keys = original_author_keys(
                assignment["work"],
                target.get("squad", {}).get("authors", target.get("authors")),
                references,
            )
        native = report["native"]
        if author_keys & retained_assessment_actor_keys(native):
            raise BundleError(
                "not-established", "Evaluator support original is from an author"
            )
        selected.append(evidence)
    return selected


def compose_current_action(
    repository,
    document,
    binding,
    assignment,
    observation,
    checkpoint,
    supplied,
    values,
    *,
    scope=None,
    retained_candidate=None,
    client,
):
    consumer = current_consumer(assignment, observation, scope)
    originals, reports = [], []
    for row in values:
        if row["type"] == "artifact":
            original = original_for_item(
                assignment, checkpoint, observation["status"]["session"], row
            )
            selected, report = materialize_original(
                repository,
                original,
                consumer,
                assignment["authority"].get("external_evidence", []),
                checkpoint,
                supplied,
            )
            originals.append(selected)
            reports.append((original, report))
    evidence = {"values": values, "originals": originals}
    if consumer["placement"] == "task-team":
        from adaptive_roles import investigation_reference_protocol

        for original, report in reports:
            source = original["source"]
            if source["placement"] != "task-investigate" or not isinstance(
                report, dict
            ):
                continue
            try:
                protocol = investigation_reference_protocol(report.get("assignment"))
            except ValueError as error:
                raise BundleError(
                    "not-established", "Invalid investigation original"
                ) from error
            if protocol is None:
                continue
            if not {"role_reservation", "native_completion"} <= original.keys():
                raise BundleError(
                    "not-established",
                    "Current investigation original lacks settlement or native completion",
                )
            row = next(
                (
                    value
                    for value in values
                    if value["placement"] == source["placement"]
                    and value["item_id"] == source["item_id"]
                ),
                None,
            )
            if row is None:
                raise BundleError(
                    "not-established",
                    "Investigation original lacks its selected native item",
                )
            evidence["investigation_author_proof"] = {
                **{
                    key: original[key]
                    for key in (
                        "source",
                        "artifact",
                        "native_completion",
                        "role_reservation",
                    )
                },
                "attempt_number": row["attempt_number"],
                "team_attempt_id": consumer["attempt_id"],
                "investigation_protocol": protocol,
            }
    verified_candidate = None
    current_values = values
    if retained_candidate is not None:
        verified_candidate = retained_candidate["original"]["source"]
        if verified_candidate["target"] != approved_work_target(
            assignment, consumer["scope"]
        ):
            raise BundleError(
                "source-drift",
                "Retained candidate differs from the approved verification target",
            )
        evidence["retained_candidate"] = retained_candidate
        if verified_candidate["placement"] != "task-implement":
            # Keep the required native implementation port intact in evidence.
            # Its choice belongs to the original attempt, outside the current verdict.
            prior = [
                (original, report)
                for original, report in reports
                if original["source"]["placement"] == "task-implement"
                and original["source"]["item_id"] == "original-evidence"
            ]
            if len(prior) != 1:
                raise BundleError(
                    "not-established",
                    "Verification needs its historical implementation original",
                )
            historical, report = prior[0]
            complete_executor_original(historical, report)
            historical_choices = [
                row
                for row in values
                if row["placement"] == "task-implement"
                and row["item_id"] == "candidate-state"
            ]
            if (
                len(historical_choices) != 1
                or historical_choices[0]["attempt_id"]
                != historical["source"]["attempt_id"]
                or historical_choices[0]["value"] != "candidate"
            ):
                raise BundleError(
                    "source-drift",
                    "Historical implementation choice differs from its original",
                )
            handler_check_candidate_state(report, "candidate")
            current_values = [row for row in values if row != historical_choices[0]]
            reports = [
                (original, body) for original, body in reports if original != historical
            ]
    if checkpoint.get("rework") is not None:
        evidence["rework"] = manual_rework_context(
            repository,
            document,
            binding,
            assignment,
            observation,
            checkpoint,
            supplied,
            consumer,
        )
    rework = evidence.get("rework") or {}
    live_failure = (
        rework["original"]["source"] if rework.get("status") == "eligible" else None
    )
    failure = current_failure(
        current_values,
        reports,
        observation,
        assignment,
        live_failure=live_failure,
        verified_candidate=verified_candidate,
        available_candidate=(
            "candidate"
            if (
                consumer["placement"]
                in {"task-verification-basis", "task-focused-check"}
                and packaged_epic(assignment, binding, "goal")
            )
            or (
                consumer["placement"]
                in {
                    "epic-focused-check",
                    "epic-correction-assessment",
                    "epic-correction-basis",
                }
                and packaged_epic(assignment, binding, "validation")
            )
            else "available"
        ),
    )
    if failure:
        evidence["failure"] = failure
        if live_failure is not None:
            rework.update(status="blocked", reason=failure["reason"])
    if binding["nodes"][consumer["placement"]]["role"] == "evaluator":
        factual = current_factual_originals(
            repository,
            assignment,
            checkpoint,
            supplied,
            consumer,
            handler_validation=packaged_epic(assignment, binding, "validation"),
            client=client,
        )
        if factual:
            evidence["factual_originals"] = factual
    return evidence


def handler_object(value, label):
    if not isinstance(value, dict):
        raise BundleError("not-established", f"Handler Goal needs {label}")
    return value


def handler_original(originals, source, item="original-evidence"):
    return handler_object(
        originals.get((source, item)), f"the exact original {source}/{item}"
    )


def handler_user_record(assignment, proposal):
    """Resolve one exact original user record in the approved invocation."""
    if not isinstance(proposal, dict) or not known(proposal.get("reference")):
        raise BundleError(
            "authority-required", "An exact original user decision is required"
        )
    rows = assignment["authority"].get("user_directions", [])
    if not isinstance(rows, list) or [
        row
        for row in rows
        if isinstance(row, dict) and row.get("reference") == proposal["reference"]
    ] != [proposal]:
        raise BundleError(
            "authority-required",
            "Original user authority differs from the approved invocation",
        )
    return proposal


def handler_review_authority(direction, exact, *, used, operation=None):
    """Separate an unused exact direction from its historically lawful use."""
    if (
        not isinstance(direction, dict)
        or direction.get("source") != "user"
        or direction.get("decision") != "fix-and-review"
        or not known(direction.get("reference"))
        or direction.get("scope") != exact
        or direction.get("consumed") is not used
    ):
        raise BundleError(
            "authority-required", "Exact user confirmation authority is missing"
        )
    if used:
        consumption = handler_object(
            direction.get("consumption"), "original authority consumption"
        )
        if (
            consumption.get("authority") != direction["reference"]
            or consumption.get("operation") != operation
            or consumption.get("scope") != exact
            or not known(consumption.get("reservation"))
            or not known(operation)
        ):
            raise BundleError(
                "authority-required",
                "Confirmation consumption belongs to different work",
            )
    elif direction.get("consumption") is not None:
        raise BundleError(
            "authority-required", "Spent confirmation authority cannot be admitted"
        )
    return direction["reference"]


def handler_native_receipt(response, wrapped):
    """Unwrap the released response form chosen by the original request."""
    if not isinstance(response, dict):
        return None
    result = response.get("result")
    if not isinstance(result, dict):
        return None
    envelope = result.get("schema") == "podway.mutation-observation-result/v1"
    if envelope != wrapped:
        return None
    if not envelope:
        return result
    observation = result.get("observation")
    mutation = result.get("mutation_result")
    session = response.get("session", {})
    sequence = result.get("workspace_sequence")
    if (
        not isinstance(observation, dict)
        or observation.get("schema") != "podway.observation-result/v6"
        or not isinstance(mutation, dict)
        or type(sequence) is not int
        or sequence != response.get("workspace", {}).get("latest_workspace_sequence")
    ):
        return None
    observed = observation.get("status")
    if not isinstance(observed, dict):
        return None
    observed_session = observed.get("session", {})
    current = observed.get("current") or {}
    if mutation.get("schema") == "podway.stage-transition-result/v3":
        node, attempt = mutation.get("to_graph_node_id"), mutation.get("to_attempt_id")
    elif mutation.get("schema") == "podway.session-begin-result/v2":
        node = mutation.get("entry_graph_node_id")
        attempt = (mutation.get("attempt") or {}).get("attempt_id")
    elif mutation.get("schema") == "podway.rework-result/v2":
        node, attempt = (
            mutation.get("to_graph_node_id"),
            mutation.get("target_attempt_id"),
        )
    else:
        node = mutation.get("target_graph_node_id", mutation.get("graph_node_id"))
        attempt = mutation.get("target_attempt_id", mutation.get("attempt_id"))
    if (
        observed_session.get("id") != session.get("id")
        or observed_session.get("revision") != session.get("revision_after")
        or current.get("node", {}).get("graph_node_id") != node
        or current.get("attempt", {}).get("attempt_id") != attempt
    ):
        return None
    return mutation


def handler_confirmation_owner(
    repository, checkpoint, session, reservation, reference, transition
):
    """A user decision and a native authorizing attempt each belong to one operation."""

    def transition_identity(request):
        return tuple(request.get(key) for key in ("session_id", "attempt_id"))

    expected = transition_identity(transition)
    rows = checkpoint.get("handler_operations", [])
    if not isinstance(rows, list):
        raise BundleError(
            "authority-required", "Confirmation consumption inventory is unavailable"
        )
    matches = []
    for row in rows:
        if not isinstance(row, dict):
            raise BundleError(
                "authority-required", "Confirmation consumption inventory is malformed"
            )
        if row.get("kind") != "review" or row.get("session_id") != session:
            continue
        original = row.get("authorizing_request")
        direction = row.get("direction")
        if original is not None and not artifact_identity(original):
            raise BundleError(
                "authority-required", "Authorizing transition pin is malformed"
            )
        owns_transition = (
            original is not None
            and transition_identity(handler_pinned_body(repository, original))
            == expected
        )
        owns_direction = row.get("authority") == reference or (
            isinstance(direction, dict) and direction.get("reference") == reference
        )
        if (
            owns_transition
            or owns_direction
            or row.get("reference") == reservation.get("reference")
            or row.get("operation") == reservation.get("operation")
            or row.get("subject") == reservation.get("operation")
        ):
            matches.append(row)
    if matches != [reservation] or reservation.get("subject") != reservation.get(
        "operation"
    ):
        raise BundleError(
            "authority-required",
            "Confirmation consumption must belong to one exact operation",
        )


def handler_confirmation(
    repository,
    client,
    assignment,
    status,
    reservation,
    direction,
    exact,
    checkpoint,
    *,
    authorizing_node="task-issues-decision",
    authorizing_target="task-correction-writer",
    authorizing_option="owned-correction",
    authorizing_effect="advance",
):
    """Read the one-use user decision and its original native authorizing transition."""
    reference = handler_review_authority(
        direction, exact, used=True, operation=reservation.get("operation")
    )
    original = handler_pinned_body(repository, reservation.get("user_direction"))
    handler_user_record(assignment, original)
    handler_review_authority(original, exact, used=False)
    if (
        original["reference"] != reference
        or reservation.get("reference") != direction["consumption"]["reservation"]
        or reservation.get("authority") != reference
        or reservation.get("scope") != exact
        or reservation.get("direction") != direction
        or client is None
    ):
        raise BundleError(
            "authority-required",
            "Original confirmation direction and consumption differ",
        )
    transition = handler_pinned_body(repository, reservation.get("authorizing_request"))
    key, workspace = transition.get("idempotency_key"), transition.get("workspace_uuid")
    if (
        not known(key)
        or not known(workspace)
        or transition.get("session_id") != status["session"]["id"]
        or transition.get("goal_revision") != exact["goal_revision"]
        or transition.get("option_id") != authorizing_option
        or not known(transition.get("attempt_id"))
        or type(transition.get("session_revision")) is not int
        or not known(transition.get("reason"))
    ):
        raise BundleError(
            "authority-required", "Exact authorizing native request is unavailable"
        )
    handler_confirmation_owner(
        repository,
        checkpoint,
        status["session"]["id"],
        reservation,
        reference,
        transition,
    )
    requested_mode = reservation.get("authorizing_with_observation")
    if (
        "authorizing_with_observation" in reservation
        and type(requested_mode) is not bool
    ):
        raise BundleError(
            "authority-required", "Original Decision request mode is invalid"
        )
    identity = {
        "command": "session.decide",
        "protocol_major": 1,
        "workspace_id": workspace,
        "preconditions": {
            key: transition[key]
            for key in ("session_id", "session_revision", "attempt_id", "goal_revision")
        },
        "payload": {
            key: transition.get(key) for key in ("actor", "reason", "option_id")
        },
    }
    reply = client.read(
        [
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            workspace,
        ],
        "outcome.lookup",
        {"podway.outcome-lookup-result/v1"},
    )
    entry = reply.get("outcome") or {}
    response = entry.get("response", {})
    modes = [
        wrapped
        for wrapped in (False, True)
        if entry.get("request_digest")
        == sha256(
            canonical_json(
                {
                    **identity,
                    **({"return_observation": True} if wrapped else {}),
                }
            )
        )
    ]
    result = handler_native_receipt(response, modes[0]) if len(modes) == 1 else None
    record = result.get("record", {}) if result else {}
    if (
        reply.get("found") is not True
        or reply.get("idempotency_key") != key
        or entry.get("scope") != "session"
        or result is None
        or requested_mode is not None
        and modes != [requested_mode]
        or response.get("schema") != "podway.output/v4"
        or response.get("command") != "session.decide"
        or response.get("workspace", {}).get("uuid") != workspace
        or response.get("session", {}).get("id") != transition["session_id"]
        or response.get("session", {}).get("revision_before")
        != transition["session_revision"]
        or response.get("session", {}).get("revision_after")
        != transition["session_revision"] + 1
        or response["session"]["revision_after"] > status["session"]["revision"]
        or result.get("schema") != "podway.decision-result/v2"
        or result.get("revision") != response["session"]["revision_after"]
        or result.get("graph_node_id") != authorizing_node
        or result.get("attempt_id") != transition["attempt_id"]
        or result.get("option_id") != authorizing_option
        or result.get("effect") != authorizing_effect
        or result.get("target_graph_node_id") != authorizing_target
        or result.get("target_attempt_id")
        != reservation.get("authorizing_target_attempt")
        or not known(result.get("target_attempt_id"))
        or record.get("procedure_digest") != status["procedure"]["digest"]
        or record.get("goal_revision") != exact["goal_revision"]
        or record.get("session_id") != transition["session_id"]
        or record.get("session_revision") != result["revision"]
        or record.get("attempt_id") != transition["attempt_id"]
        or record.get("graph_node_id") != result["graph_node_id"]
        or record.get("option_id") != result["option_id"]
        or record.get("effect") != result["effect"]
        or record.get("target_graph_node_id") != result["target_graph_node_id"]
        or record.get("reason") != transition["reason"]
        or record.get("actor") != transition.get("actor")
    ):
        raise BundleError(
            "authority-required",
            "The original confirmation transition was not verified",
        )
    return reference


def handler_finding_closed(
    repository, authority, control, finding, resolution, hardening, *, inventory=None
):
    if not isinstance(resolution, dict):
        return False
    disposition = resolution.get("status")
    digest = sha256(canonical_json(finding))
    if resolution.get("finding_sha256") != digest:
        return False
    if disposition == "authorized-deferral":
        return hardening is not None and finding["id"] in hardening["finding_ids"]
    if disposition not in {"resolved", "verified-duplicate"}:
        return False
    try:
        proof = handler_pinned_body(repository, resolution.get("original"))
        verification = handler_pinned_body(repository, proof.get("verification"))
        check = handler_pinned_body(repository, verification.get("original_check"))
    except BundleError:
        return False
    receipt = control["receipt"]
    expected = {
        "finding": finding["id"],
        "finding_sha256": digest,
        "review_operation": receipt["operation"],
        "target": control["candidate"],
    }
    verified = (
        proof.get("decision") == disposition
        and proof.get("authority") in authority.get("finding_dispositions", [])
        and known(proof.get("authority"))
        and all(
            proof.get(k) == value and verification.get(k) == value
            for k, value in expected.items()
        )
        and verification.get("outcome") == "pass"
        and known(verification.get("producer"))
        and check.get("outcome") == "pass"
        and check.get("exit_code") == 0
        and check.get("target") == control["candidate"]
        and check.get("producer") == verification["producer"]
        and isinstance(check.get("command"), list)
        and bool(check["command"])
    )
    if not verified or disposition == "resolved":
        return verified
    target = proof.get("duplicate_of")
    if not known(target) or target == finding["id"] or inventory is None:
        return False
    canonical, original_resolution = inventory.get(target, (None, None))
    if canonical is None or not isinstance(original_resolution, dict):
        return False
    original_status = original_resolution.get("status")
    return (
        verification.get("duplicate_of") == target
        and verification.get("duplicate_finding_sha256")
        == sha256(canonical_json(canonical))
        and (
            original_status == "resolved"
            or original_status == "authorized-deferral"
            and finding["severity"] == canonical["severity"] == "low"
        )
        and handler_finding_closed(
            repository, authority, control, canonical, original_resolution, hardening
        )
    )


def handler_mulgae_read(repository, reference, command):
    envelope = handler_pinned_body(repository, reference)
    body = envelope.get("result")
    if (
        envelope.get("command") != command
        or not isinstance(envelope.get("exit"), dict)
        or envelope["exit"].get("code") != 0
        or envelope["exit"].get("kind") != "success"
        or not isinstance(body, dict)
    ):
        raise BundleError("not-established", "Original Mulgae read did not succeed")
    return body


def handler_manifest(repository, reference, work, preflight, inspected, finding_ids):
    from adaptive_definitions import ASSETS
    from jsonschema import ValidationError, validate

    manifest = handler_pinned_body(repository, reference)
    schema = json.loads(
        (ASSETS / "schemas/promoted-evidence-v2.schema.json").read_bytes()
    )
    try:
        validate(manifest, schema)
    except ValidationError as error:
        raise BundleError(
            "not-established", "Published Low manifest is invalid"
        ) from error
    identity = manifest["target"]["identity"]
    spec = importlib.util.spec_from_file_location(
        "aquarium_native_source_identity",
        ASSETS.parent / "skills/task-commit/scripts/source_identity_digest.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    digest = module.source_identity_digest(identity)
    consistency = (
        "caller_maintained"
        if identity["scope"] in {"workspace", "stage"}
        else "resolved_git_objects"
    )
    if (
        manifest["purpose"] != "hardening-deferral"
        or manifest["work_unit"] != {"kind": "task", "id": work["task"]}
        or identity != preflight.get("target")
        or any(
            value != digest
            for value in (
                preflight.get("source_identity_sha256"),
                inspected.get("source_identity_sha256"),
                manifest["target"]["source_identity_sha256"],
            )
        )
        or manifest["target"]["consistency"] != consistency
    ):
        raise BundleError(
            "source-drift", "Low manifest does not bind the inspected preflight source"
        )
    paths = set()
    promoted = set()
    parent = Path(reference["path"]).parent
    if parent.name != reference["sha256"].removeprefix("sha256:"):
        raise BundleError(
            "source-drift", "Low manifest path differs from its byte identity"
        )
    for payload in manifest["payloads"]:
        name = payload["path"]
        if name in paths or Path(name).name != name:
            raise BundleError("not-established", "Low manifest payload is ambiguous")
        paths.add(name)
        raw = read_regular(repository, parent / name)
        if sha256(raw) != payload["sha256"]:
            raise BundleError("source-drift", "Low manifest payload bytes differ")
        try:
            projection = json.loads(raw)
        except ValueError as error:
            raise BundleError(
                "not-established", "Low payload is not readable JSON"
            ) from error
        findings = (
            projection.get("findings", []) if isinstance(projection, dict) else []
        )
        if not isinstance(findings, list):
            raise BundleError(
                "not-established", "Low payload finding inventory is invalid"
            )
        for finding in findings:
            if (
                not isinstance(finding, dict)
                or not known(finding.get("id"))
                or finding["id"] in promoted
                or finding.get("severity") != "low"
            ):
                raise BundleError(
                    "not-established", "Low payload finding projection is ambiguous"
                )
            promoted.add(finding["id"])
    if promoted != set(finding_ids):
        raise BundleError(
            "source-drift", "Low manifest payload differs from the approved finding set"
        )
    return manifest


def handler_verified_low(repository, assignment, decision, selected, control):
    original = handler_object(
        selected.get("low_originals"), "original Low publication and query"
    )
    publication = handler_mulgae_read(repository, original.get("inspection"), "inspect")
    preflight = handler_pinned_body(repository, original.get("preflight"))
    observation = handler_pinned_body(repository, original.get("source_consistency"))
    receipt = decision["published_receipt"]
    run = decision["run"]
    if (
        decision["owner"] not in {"aquarium:epic-handler", "aquarium:epic-squad"}
        or assignment["work"].get("workflow_owner") != decision["owner"]
        or publication.get("run_id") != run
        or publication.get("publication_receipt") != receipt
        or publication.get("publication_state") != "committed"
        or publication.get("coverage_status") != "complete"
        or publication.get("ci_decision") != "pass"
        or observation.get("status") != "unchanged"
        or observation.get("target") != control["candidate"]
        or observation.get("run_id") != run
        or observation.get("publication_receipt") != receipt
        or original.get("manifest", {}).get("sha256") != decision["manifest"]
    ):
        raise BundleError(
            "not-established", "Original exact complete Low publication is unavailable"
        )
    pages = original.get("findings_pages")
    if (
        not isinstance(pages, list)
        or not pages
        or sha256(canonical_json(pages)) != decision["findings_query"]
    ):
        raise BundleError(
            "not-established", "Complete original Low findings query is required"
        )
    cursor = ""
    total = None
    members = {}
    for index, page in enumerate(pages):
        body = handler_mulgae_read(repository, page.get("response"), "findings")
        findings = body.get("findings")
        if (
            page.get("cursor") != cursor
            or (index and not cursor)
            or body.get("run_id") != run
            or body.get("publication_receipt") != receipt
            or body.get("minimum_severity") != "low"
            or not isinstance(findings, list)
            or body.get("returned_count") != len(findings)
            or type(body.get("finding_count")) is not int
            or (total is not None and total != body["finding_count"])
            or not isinstance(body.get("next_cursor"), str)
        ):
            raise BundleError(
                "not-established",
                "Low query does not cover one complete original publication",
            )
        total, cursor = body["finding_count"], body["next_cursor"]
        for row in findings:
            identifier = row.get("id") if isinstance(row, dict) else None
            if not known(identifier) or identifier in members:
                raise BundleError(
                    "not-established", "Low query membership is ambiguous"
                )
            members[identifier] = row.get("severity")
    if (
        cursor
        or total != len(members)
        or any(members.get(key) != "low" for key in decision["finding_ids"])
    ):
        raise BundleError(
            "not-established", "Original Low finding membership is not complete"
        )
    handler_manifest(
        repository,
        original["manifest"],
        assignment["work"],
        preflight,
        publication,
        decision["finding_ids"],
    )


def squad_review_policy(assignment, status, basis, first_view, producer):
    """Build the policy record from the exact approved route and native producers."""
    namespace = (
        "task" if assignment["target"]["procedure_plan"]["family"] == "goal" else "epic"
    )
    scope = handler_object(basis.get("review_scope"), "the current review scope")
    review = assignment["authority"]["review"]
    validation_require(
        epic_entrypoint(assignment) == "epic-squad"
        and review["route"] == basis.get("effective_route") == "not-required"
        and scope.get("work") == work_identity(assignment)
        and scope.get("goal_revision") == status["goal_revision"]
        and known(scope.get("candidate"))
        and artifact_identity(first_view)
        and known(producer),
        "Policy route needs the current approved Squad candidate and independent first view",
    )
    return {
        "route": "not-required",
        "work": scope["work"],
        "candidate": scope["candidate"],
        "goal_revision": scope["goal_revision"],
        "session": status["session"]["id"],
        "placement": f"{namespace}-review-not-required",
        "attempt": producer,
        "first_view": first_view,
        "authority": review,
    }


def review_route_selection(status, client, namespace, paths, values, *, option=None):
    current = next(handler_history(status, "current_trace_history", client), {})
    source, route_node = f"{namespace}-review-basis", f"{namespace}-review-route"
    routed = handler_prior_attempt(
        status,
        client,
        {route_node},
        current.get("trace_sequence", 0),
        include_current=True,
    )
    choices = [
        row
        for row in handler_history(status, "decision_history", client)
        if row.get("attempt_id") == routed["attempt_id"]
    ]
    validation_require(
        routed.get("validity") == "valid"
        and len(choices) == 1
        and choices[0].get("option_id") in paths
        and (option is None or choices[0]["option_id"] == option)
        and choices[0].get("target_graph_node_id") == paths[choices[0]["option_id"]]
        and choices[0].get("goal_revision") == status["goal_revision"],
        "Current Action lacks its actual native review choice",
    )
    references = [
        row
        for row in choices[0].get("references", [])
        if row.get("source_graph_node_id") == source and row.get("state") == "resolved"
    ]
    validation_require(
        len(references) == 1
        and any(
            row["placement"] == source
            and row["attempt_id"] == references[0]["source_attempt_id"]
            for row in values
        ),
        "Current Action selected a different review basis",
    )
    return choices[0]["option_id"]


def verified_squad_first_view(repository, assignment, first_view, basis, namespace):
    from adaptive_squad import composition

    result = composition(
        repository, assignment, first_view.get("composition"), packaged=True
    )
    validation_require(
        result["status"] == "ready"
        and result["phase"] == ("task-result" if namespace == "task" else "integration")
        and result["target"] == basis["review_scope"]["candidate"],
        "The not-required policy needs the exact independent first panel and all due original evidence",
    )


def squad_policy_action(
    repository, assignment, observation, context, values, client, basis, namespace
):
    status = observation["status"]
    node = f"{namespace}-review-not-required"
    review_route_selection(status, client, namespace, {"not-required": node}, values)
    first, _, pin = validation_latest_assessment(
        repository,
        assignment,
        observation,
        context,
        client,
        f"{namespace}-first-view-basis",
        item="original-evidence",
        with_pin=True,
    )
    verified_squad_first_view(repository, assignment, first, basis, namespace)
    return {
        "status": "policy-current",
        "policy-not-required": squad_review_policy(
            assignment, status, basis, pin, status["current"]["attempt"]["attempt_id"]
        ),
    }


def squad_policy_current(
    repository,
    assignment,
    status,
    client,
    basis,
    selected,
    values,
    originals,
    namespace,
):
    node = f"{namespace}-review-not-required"
    review_route_selection(status, client, namespace, {"not-required": node}, values)
    policy, first = (
        [
            row
            for row in values
            if (row["placement"], row["item_id"]) == (placement, item)
        ]
        for placement, item in (
            (node, "policy-not-required"),
            (f"{namespace}-first-view-basis", "original-evidence"),
        )
    )
    current = next(handler_history(status, "current_trace_history", client), {})
    producer = handler_prior_attempt(
        status,
        client,
        {node},
        current.get("trace_sequence", 0),
        include_current=True,
    )
    validation_require(
        len(policy) == len(first) == 1
        and producer.get("validity") == "valid"
        and policy[0]["attempt_id"] == producer["attempt_id"],
        "Policy selection needs its actual completed producer and first view",
    )
    verified_squad_first_view(
        repository,
        assignment,
        handler_original(originals, f"{namespace}-first-view-basis"),
        basis,
        namespace,
    )
    expected = squad_review_policy(
        assignment,
        status,
        basis,
        recorded_artifact(first[0]["value"]),
        producer["attempt_id"],
    )
    return handler_review_facts(
        basis, selected, "not-required", "policy-not-required", policy=expected
    )


def handler_review_facts(
    basis, selected, route, path, *, confirmation=None, policy=None
):
    """Read original selected review evidence and check its independent primitive facts."""
    if path == "policy-not-required":
        validation_require(
            route == "not-required"
            and policy is not None
            and selected == policy
            and basis.get("effective_route") == route
            and policy.get("work", {}).get("workflow_owner") == "aquarium:epic-squad",
            "The recorded not-required policy differs from its approved original",
        )
        return {
            "review-proof-path": path,
            "review-evidence-kind": "not-required",
            "review-mode": "not-applicable",
            "assessment-kind": "not-applicable",
            "prior-review-route": "not-applicable",
            "prior-review-operation": "not-applicable",
            "candidate": policy["candidate"],
            "policy-not-required": policy,
        }
    validation_require(
        route in {"herdr", "mulgae", "subagent-review", "waived"},
        "Technical review facts require a supported provider or authorized waiver",
    )
    receipt = handler_object(
        selected.get("technical_review"), "a technical review receipt"
    )
    scope = handler_object(basis.get("review_scope"), "the current review scope")
    required_scope = {
        "work",
        "goal_revision",
        "candidate",
        "finding_digest",
        "permitted_delta",
    }
    ordinal, previous = receipt.get("ordinal"), basis.get("prior_ordinal")
    operation = receipt.get("operation")
    outcome = "waived" if route == "waived" else "complete"
    valid_number = (
        type(ordinal) is int
        and type(previous) is int
        and ordinal >= 1
        and previous >= 0
    )
    is_confirmation = valid_number and ordinal >= 4
    kind = "remediation-confirmation" if is_confirmation else "work-unit"
    mode = "confirmation-only" if is_confirmation else "remediation-eligible"
    terminal = handler_object(
        receipt.get("terminal_receipt"), "the original terminal review readback"
    )
    directions = {
        "planned",
        "resume-current",
        "continue-current",
        "new-review-current-route",
        "switch-route",
        "waive",
    }
    if (
        not required_scope <= scope.keys()
        or not digest_value(scope["finding_digest"])
        or not known(scope["candidate"])
        or path not in {"fresh", "prior"}
        or basis.get("effective_route") != route
        or receipt.get("route") != route
        or receipt.get("state") != outcome
        or not known(operation)
        or not known(receipt.get("producer"))
        or not known(receipt.get("checked_target"))
        or receipt.get("direction") not in directions
        or receipt.get("direction") == "waive"
        and route != "waived"
        or terminal.get("operation") != operation
        or terminal.get("state") != outcome
        or terminal.get("settled") is not True
        or terminal.get("checked_target") != receipt["checked_target"]
        or not valid_number
        or ordinal != previous + (path == "fresh")
        or receipt.get("kind") != kind
        or receipt.get("mode") != mode
        or receipt.get("goal_revision") != scope["goal_revision"]
        or receipt.get("work") != scope["work"]
    ):
        raise BundleError(
            "incompatible",
            "Selected technical review branch or original control facts differ",
        )
    if route == "waived" and (
        receipt.get("provenance") != "coordinator-waiver"
        or receipt.get("checked_target") != scope["candidate"]
        or receipt.get("authority") != basis.get("waiver_authority")
        or not known(receipt.get("authority"))
    ):
        raise BundleError(
            "authority-required", "Exact current authorized waiver is required"
        )
    direction = receipt["direction"]
    if direction != "planned":
        previous_receipt = handler_object(
            selected.get("previous_review"), "the original route lineage"
        )
        if (
            previous_receipt.get("goal_revision") != scope["goal_revision"]
            or previous_receipt.get("work") != scope["work"]
            or previous_receipt.get("ordinal") != ordinal - 1
            or (
                direction
                in {"resume-current", "continue-current", "new-review-current-route"}
                and previous_receipt.get("route") != route
            )
            or (
                direction in {"switch-route", "waive"}
                and (
                    previous_receipt.get("settled") is not True
                    or not known(receipt.get("route_authority"))
                )
            )
        ):
            raise BundleError(
                "not-established", "Original review direction and route lineage differ"
            )
    receipt_digest = sha256(canonical_json(receipt))
    if receipt["checked_target"] != scope["candidate"] and not coherent_applicability(
        handler_object(
            selected.get("applicability"), "a current review applicability bridge"
        ),
        {
            "original_target": receipt["checked_target"],
            "current_target": scope["candidate"],
            "receipt_sha256": receipt_digest,
            "work": scope["work"],
        },
    ):
        raise BundleError(
            "not-established", "Retained review does not cover the current target"
        )
    authority = None
    if ordinal > 4:
        original_scope = {
            **scope,
            "candidate": receipt["checked_target"],
            "route": route,
            "ordinal": ordinal,
            "kind": kind,
            "mode": mode,
        }
        if confirmation is None:
            raise BundleError(
                "authority-required",
                "The historical confirmation original is unavailable",
            )
        authority = confirmation(
            selected.get("confirmation_authority"), original_scope, operation
        )
    return {
        "review-proof-path": path,
        "review-evidence-kind": "native-review",
        "review-route": route,
        "review-operation": outcome,
        "route-direction": receipt["direction"],
        "prior-assessment-ordinal": previous,
        "assessment-ordinal": ordinal,
        "assessment-kind": kind,
        "review-mode": mode,
        "extra-assessment-authority-reference": authority,
        "receipt": receipt,
        "receipt_sha256": receipt_digest,
        "candidate": scope["candidate"],
    }


def handler_findings(repository, assignment, selected, control, *, hardening=None):
    receipt = control["receipt"]
    rows = selected.get("findings")
    counts = receipt.get("counts")
    severities = {"critical", "high", "medium", "low", "info"}
    if (
        not isinstance(rows, list)
        or not all(
            isinstance(row, dict)
            and known(row.get("id"))
            and row.get("severity") in severities
            for row in rows
        )
        or len({row["id"] for row in rows}) != len(rows)
        or not exact_fields(counts, severities)
        or any(
            type(counts[k]) is not int
            or counts[k] != sum(row["severity"] == k for row in rows)
            for k in severities
        )
        or receipt.get("findings_sha256") != sha256(canonical_json(rows))
    ):
        raise BundleError(
            "not-established", "Original review finding set and counts disagree"
        )
    dispositions = handler_object(
        selected.get("dispositions"), "attributed finding dispositions"
    )
    expected_backend = (
        "verified" if control["review-route"] == "mulgae" else "not-provided"
    )
    clear = (
        receipt.get("backend") == expected_backend
        and selected.get("verification") == "pass"
    )
    inventory = {row["id"]: (row, dispositions.get(row["id"])) for row in rows}
    for row in rows:
        if not handler_finding_closed(
            repository,
            assignment["authority"],
            control,
            row,
            dispositions.get(row["id"]),
            hardening,
            inventory=inventory,
        ):
            clear = False
    return rows, clear


def handler_low_handoff(repository, assignment, control, selected, rows):
    decision = selected.get("low_hardening")
    if decision is None:
        return None
    receipt = control["receipt"]
    required = {
        "run",
        "scope",
        "published_receipt",
        "findings_query",
        "manifest",
        "owner",
        "finding_ids",
    }
    if (
        control["review-route"] != "mulgae"
        or control["assessment-ordinal"] != 2
        or control["assessment-kind"] != "work-unit"
        or receipt.get("independent_ordinal_two") is not True
        or not exact_fields(decision, required)
        or not isinstance(decision["finding_ids"], list)
        or not decision["finding_ids"]
        or len(set(decision["finding_ids"])) != len(decision["finding_ids"])
        or not set(decision["finding_ids"])
        <= {row["id"] for row in rows if row["severity"] == "low"}
        or any(
            not known(decision[key]) or decision[key] != receipt.get(key)
            for key in required - {"finding_ids"}
        )
        or not digest_value(decision["manifest"])
        or not digest_value(decision["published_receipt"])
    ):
        raise BundleError(
            "incompatible", "Low hardening lacks the exact applicable Mulgae handoff"
        )
    handler_verified_low(repository, assignment, decision, selected, control)
    return decision


def handler_work_author_records(
    assignment,
    delivery,
    control,
    selected,
    *,
    validation_checkpoint=None,
    task_author_context=None,
    client=None,
):
    """Keep the author inventory pinned by ordinary delivery and actual review."""
    from adaptive_roles import (
        _actor_identity,
        actor_keys,
        original_author_keys,
        same_actor_identity,
    )
    from adaptive_squad import artifact

    work = assignment["work"]
    authored = handler_object(
        delivery.get("work_authors"), "the original candidate author inventory"
    )
    handles = authored.get("authors")
    references = authored.get("reports")
    target = assignment["target"]
    if authored.get("target") != control["candidate"] or handles != target.get(
        "squad", {}
    ).get("authors", target.get("authors")):
        raise BundleError(
            "source-drift",
            "Original candidate author inventory differs from the approved target",
        )
    if task_author_context is not None and isinstance(references, dict):
        checkpoint, session = task_author_context
        references = dict(references)
        for handle, pin in references.items():
            matches = [
                original
                for original in checkpoint.get("originals", [])
                if "role_reservation" in original
                and original["artifact"] == pin
                and original["source"]["placement"] == "task-investigate"
                and original["source"]["session_id"] == session
                and original["source"]["producer"] == handle
                and original["source"]["work"] == work_identity(assignment)
            ]
            validation_require(
                len(matches) <= 1, "Original investigator settlement is ambiguous"
            )
            if matches:
                original = matches[0]
                report = role_report_view(
                    handler_pinned_body(work["repository"], pin), original, pin
                )
                validate_report_origin(original["source"], report)
                references[handle] = {
                    **pin,
                    "role_reservation": original["role_reservation"],
                }
            else:
                issued = artifact(work["repository"], pin).get("assignment")
                if isinstance(issued, dict) and "investigation_protocol" in issued:
                    raise BundleError(
                        "not-established",
                        "Versioned investigator lacks matching settled author proof",
                    )
    keys = (
        validation_author_keys(
            work["repository"], assignment, validation_checkpoint, references, client
        )
        if validation_checkpoint is not None
        else original_author_keys(work, handles, references)
    )
    actors = selected.get("authors")
    reviewer = _actor_identity(
        control["receipt"].get("terminal_receipt", {}).get("instance", {})
    )
    if (
        not isinstance(actors, list)
        or reviewer is None
        or reviewer["public_handle"] != control["receipt"]["producer"]
        or not all(isinstance(row, dict) for row in actors)
    ):
        raise BundleError(
            "not-established",
            "Verified review and work producer attribution is required",
        )
    identities = [_actor_identity(row) for row in actors]
    if (
        None in identities
        or len({row["public_handle"] for row in identities}) != len(identities)
        or {row["public_handle"] for row in identities}
        != set(handles) | {reviewer["public_handle"]}
        or not any(same_actor_identity(row, reviewer) for row in identities)
        or set().union(*(actor_keys(row) for row in identities))
        != keys | actor_keys(reviewer)
    ):
        raise BundleError(
            "not-established",
            "The submitted author list omits or changes an actual original author",
        )
    return identities


def handler_review_dispatch(
    assignment,
    status,
    definition,
    binding,
    control,
    selected,
    checkpoint,
    delivery,
    *,
    node="task-current-issues",
    client=None,
):
    """Project the ordinary EE duty hosted by the current CO Action."""
    from adaptive_definitions import definition_id
    from adaptive_roles import (
        _actor_identity,
        actor_keys,
        actual_slot_instance,
        intake,
        role_slot_profile,
        same_actor_identity,
        same_role_claim,
        settle,
        slot_assignment,
    )

    scope = "review-evidence"
    current = status["current"]
    target = selected["review_scope"]["candidate"]
    frame = {
        "procedure": binding["procedure"],
        "session": status["session"]["id"],
        "goal_revision": status["goal_revision"],
        "placement": node,
        "definition": sha256(canonical_json(definition)),
        "attempt": current["attempt"]["attempt_id"],
        "target": target,
        "review_operation": control["receipt"]["operation"],
        "receipt_sha256": control["receipt_sha256"],
        "scope": scope,
    }
    hosted = handler_object(
        checkpoint.get("hosted_review", {}), "hosted review evidence"
    )
    scoped = copy.deepcopy(assignment)
    for key in ("external_evidence", "plan_change", "review"):
        scoped["authority"].pop(key, None)
    for key in ("prepared_definition", "handler_goal", "role_evidence"):
        scoped["target"].pop(key, None)
    scoped["target"]["procedure_plan"]["due_operations"] = {node: ["goal-evaluator"]}
    scoped.update(
        role="evaluator",
        checkpoint=node,
        procedure={
            "native": copy.deepcopy(status),
            "node": node,
            "binding": binding["procedure"],
        },
        native={
            "harness": assignment["native"]["harness"],
            "status": "not-dispatched",
            "public_handle": "unknown",
        },
        purpose="Independently assess fidelity and completeness of the selected technical review evidence.",
        instructions="Read the exact selected original receipt and findings. Assess only their completeness, fidelity and current applicability. Return the original ordinary report.",
        success_criteria=["review-evidence"],
        deliverables=["Original independent review-evidence assessment"],
        evidence=[],
        gaps=[],
    )
    if epic_entrypoint(assignment) == "epic-squad":
        scoped["procedure"]["bundle_id"] = definition_id(binding)
    slot_assignment(
        scoped,
        {"role": "Epic Evaluator", "scope": scope, "duty": "verification"},
        role_slot_profile(assignment, "Epic Evaluator", scope),
    )
    scoped["authority"]["excluded"].extend(
        ["Check execution", "Nested dispatch", "Review provider execution"]
    )
    scoped["target"].update(
        candidate=target,
        original_review=frame,
        active_operation=definition,
        review_input={
            "receipt": control["receipt"],
            "findings": selected["findings"],
            "applicability": selected.get("applicability"),
        },
    )
    author_actors = handler_work_author_records(
        assignment,
        delivery,
        control,
        selected,
        validation_checkpoint=checkpoint if node == "epic-current-issues" else None,
        task_author_context=(checkpoint, status["session"]["id"])
        if node == "task-current-issues"
        else None,
        client=client,
    )
    claim = hosted.get("instance")
    if epic_entrypoint(assignment) == "epic-squad":
        from adaptive_roles import current_role_evidence

        handler_early_ee_required(assignment, checkpoint)
        ee = handler_early_ee(
            assignment["work"]["repository"],
            assignment,
            checkpoint,
            status,
            client,
            current_role_evidence(assignment, node),
        )
        validation_require(
            claim is None or same_role_claim(claim, ee),
            "Hosted review EE differs from the original continuous EE",
        )
        claim = ee
    actor = actual_slot_instance(scoped, claim)
    if actor is None:
        return {"status": "instance-required", "frame": frame}
    actor = _actor_identity(actor)
    if actor is None or any(
        actor_keys(actor) & actor_keys(author) for author in author_actors
    ):
        raise BundleError("incompatible", "Hosted EE is not independent")
    scoped["native"].update(actor)
    scoped["target"]["authors"] = [row["public_handle"] for row in author_actors]
    pending = hosted.get("reservation")
    operations = checkpoint.get("pending_operations", [])
    if not isinstance(operations, list) or any(
        not isinstance(row, dict) for row in operations
    ):
        raise BundleError(
            "invalid-input", "Pending hosted operations need exact reservation records"
        )
    matching = [
        row
        for row in operations
        if same_actor_identity(row.get("instance"), actor)
        or row.get("assignment", {}).get("target", {}).get("original_review") == frame
    ]
    if len(matching) > 1 or (
        matching and pending is not None and matching != [pending]
    ):
        raise BundleError(
            "not-established", "Conflicting original hosted operations remain unsettled"
        )
    if matching:
        pending = matching[0]
    if pending is None:
        if "original" in hosted or "settlement" in hosted:
            raise BundleError(
                "not-established", "Hosted original lacks its reservation"
            )
        if hosted.get("operation_state") != "not-submitted":
            return {"status": "readback-required", "frame": frame}
        return {
            "status": "dispatch-ready",
            "frame": frame,
            "dispatch": scoped,
            "authors": author_actors,
        }
    pending = handler_object(pending, "the original hosted reservation")
    issued = handler_object(pending.get("assignment"), "the issued hosted assignment")
    old_frame = handler_object(
        issued.get("target", {}).get("original_review"), "the original hosted target"
    )
    if not same_actor_identity(pending.get("instance"), actor):
        raise BundleError("not-established", "Hosted reservation producer differs")
    original = hosted.get("original")
    if original is not None and (
        not isinstance(original, dict) or not known(original.get("body"))
    ):
        raise BundleError(
            "not-established", "Hosted EE original receipt body is unavailable"
        )
    if old_frame != frame:
        if (
            control["review-proof-path"] != "prior"
            or original is None
            or any(old_frame.get(k) != frame[k] for k in frame.keys() - {"attempt"})
            or not coherent_applicability(
                handler_object(
                    hosted.get("applicability"), "the hosted EE applicability record"
                ),
                {
                    "issued": old_frame,
                    "current": frame,
                    "report_sha256": sha256(original["body"].encode()),
                },
                frozen=True,
            )
        ):
            raise BundleError(
                "not-established", "Hosted review attempt or original operation differs"
            )
    elif issued != scoped:
        # Session revisions may move while the original operation settles.
        for packet in (issued, scoped):
            if (
                packet.get("procedure", {})
                .get("native", {})
                .get("current", {})
                .get("attempt", {})
                .get("attempt_id")
                != frame["attempt"]
            ):
                raise BundleError(
                    "not-established", "Hosted assignment attempt differs"
                )
        if any(
            issued.get(key) != scoped[key]
            for key in ("work", "target", "checkpoint", "role", "authority")
        ):
            raise BundleError("not-established", "Hosted assignment changed")
    if original is None or hosted.get("settlement") is None:
        return {"status": "recover-original", "frame": frame, "reservation": pending}
    ingested = intake(pending, original, hosted.get("selection"))
    if ingested["status"] != "intaken":
        return {**ingested, "frame": frame}
    settlement = settle(ingested["reservation"], hosted["settlement"])
    if settlement["status"] != "settled":
        return {**settlement, "frame": frame}
    report = json.loads(original["body"])
    return {
        "status": "supported"
        if report.get("verdict") == "pass"
        else "assessed-negative",
        "frame": frame,
        "producer": actor["public_handle"],
        "report_sha256": sha256(original["body"].encode()),
        "original": settlement["reservation"],
    }


def handler_git(repository, *args, input=None):
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(repository), *args],
            input=input,
            capture_output=True,
            check=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise BundleError(
            "not-established", "Exact Handler Git readback failed"
        ) from error
    return result.stdout


def handler_tree_identity(repository, path, tree=None):
    if tree is None:
        if not (repository / path).exists() and not (repository / path).is_symlink():
            return None
        return sha256(read_regular(repository, Path(path)))
    entries = handler_git(
        repository, "--literal-pathspecs", "ls-tree", "-z", tree, "--", path
    )
    if not entries:
        return None
    if entries.count(b"\0") != 1:
        raise BundleError(
            "not-established", "Handler decision covers an ambiguous tree entry"
        )
    metadata, name = entries[:-1].split(b"\t", 1)
    mode, kind, oid = metadata.decode().split()
    if kind != "blob" or mode not in ("100644", "100755") or os.fsdecode(name) != path:
        raise BundleError(
            "not-established", "Handler decision needs an exact regular file"
        )
    return sha256(handler_git(repository, "cat-file", "blob", oid))


def handler_file_mode(repository, path, tree):
    if tree is None:
        try:
            mode = (repository / path).lstat().st_mode
        except FileNotFoundError:
            return None
        if not stat.S_ISREG(mode):
            raise BundleError(
                "not-established", "Approval requires a regular candidate file"
            )
        return "100755" if mode & stat.S_IXUSR else "100644"
    entry = handler_git(
        repository, "--literal-pathspecs", "ls-tree", "-z", tree, "--", path
    )
    return entry.decode().split(" ", 1)[0] if entry else None


def handler_candidate(repository, snapshot, paths, mode, *, historical=False):
    snapshot = handler_object(snapshot, "the approved exact candidate")
    changes = snapshot.get("changes")
    base = snapshot.get("base")
    if (
        not isinstance(changes, dict)
        or not isinstance(paths, list)
        or len(paths) != len(changes)
        or any(not canonical_path(path) or Path(path).is_absolute() for path in paths)
        or changes.keys() != set(paths)
        or not isinstance(base, str)
        or not re.fullmatch("[0-9a-f]{40}", base)
    ):
        raise BundleError("incompatible", "Exact candidate scope is invalid")
    head = handler_git(repository, "rev-parse", "--verify", "HEAD").decode().strip()
    status = handler_git(
        repository,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
        "--no-renames",
    )
    cached = mode == "verified-existing"
    if cached:
        commit = snapshot.get("commit")
        if historical:
            if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
                raise BundleError(
                    "not-established",
                    "Historical commit requires its immutable full ID",
                )
            handler_git(repository, "merge-base", "--is-ancestor", commit, head)
            head = commit
        tree = snapshot.get("tree")
        facts = (
            handler_git(repository, "rev-list", "--parents", "-n", "1", head)
            .decode()
            .split()
        )
        if (
            commit != head
            or facts != [commit, base]
            or handler_git(repository, "rev-parse", head + "^{tree}").decode().strip()
            != tree
            or (not historical and snapshot.get("residue_sha256") != sha256(status))
        ):
            raise BundleError(
                "source-drift", "Verified commit, parent, tree or residue changed"
            )
        names = handler_git(
            repository,
            "diff-tree",
            "-r",
            "--no-commit-id",
            "--name-only",
            "-z",
            "--no-renames",
            base,
            head,
        )
        actual_paths = {os.fsdecode(value) for value in names.split(b"\0") if value}
    else:
        if head != base or snapshot.get("commit") is not None:
            raise BundleError(
                "source-drift", "New commit basis is stale or already committed"
            )
        actual_paths = {
            os.fsdecode(value[3:]) for value in status.split(b"\0") if value
        }
    if set(paths) != actual_paths:
        raise BundleError(
            "source-drift", "Actual candidate differs from the approved path set"
        )
    for path, changed in changes.items():
        if (
            not exact_fields(changed, {"before", "after", "before_mode", "after_mode"})
            or changed["before_mode"] != handler_file_mode(repository, path, base)
            or changed["after_mode"]
            != handler_file_mode(repository, path, head if cached else None)
            or changed["before"] != handler_tree_identity(repository, path, base)
            or changed["after"]
            != handler_tree_identity(repository, path, head if cached else None)
        ):
            raise BundleError(
                "source-drift", f"Exact approved candidate bytes changed for {path}"
            )
    return base, head


def handler_decisions(repository, decisions, snapshot, base, head, *, existing):
    if not exact_fields(decisions, {"lifecycle", "record", "release_note"}):
        raise BundleError(
            "not-established", "Three exact Handler acceptance decisions are required"
        )
    changes = snapshot["changes"]
    for name, decision in decisions.items():
        allowed = (
            {"exact-edit", "no-edit"}
            if name != "release_note"
            else {
                "entry",
                "intentional-no-note",
                "not-enrolled",
            }
        )
        if (
            not isinstance(decision, dict)
            or decision.get("decision") not in allowed
            or not known(decision.get("authority"))
            or not known(decision.get("reason"))
        ):
            raise BundleError(
                "authority-required", f"Actual {name} authority is required"
            )
        path, option = decision.get("path"), decision["decision"]
        if option == "not-enrolled":
            if (
                decision.get("enrollment") != "absent"
                or "CHANGELOG.md" in changes
                or path != "CHANGELOG.md"
                or handler_tree_identity(repository, path, base) is not None
            ):
                raise BundleError(
                    "source-drift", "Release-note enrollment has not been shown absent"
                )
            continue
        if not canonical_path(path) or Path(path).is_absolute():
            raise BundleError("incompatible", f"Exact {name} decision path is required")
        before = handler_tree_identity(repository, path, base)
        after = handler_tree_identity(repository, path, head if existing else None)
        if before != decision.get("before") or after != decision.get("after"):
            raise BundleError(
                "source-drift", f"Actual state differs from the {name} decision"
            )
        if option in {"exact-edit", "entry"}:
            if (
                path not in changes
                or before == after
                or not known(decision.get("text"))
                or after is None
            ):
                raise BundleError("source-drift", f"Approved {name} edit is absent")
            content = (
                handler_git(repository, "show", f"{head}:{path}")
                if existing
                else read_regular(repository, Path(path))
            ).decode("utf-8")
            if decision["text"] not in content:
                raise BundleError("source-drift", f"Exact {name} bytes changed")
        elif before != after or path in changes:
            raise BundleError(
                "source-drift",
                f"Current candidate contradicts the {name} no-edit decision",
            )
        if name == "release_note":
            target = decision.get("open_target")
            if not known(target) or after is None:
                raise BundleError(
                    "not-established", "The exact open release-note target is missing"
                )
            content = (
                handler_git(repository, "show", f"{head}:{path}")
                if existing
                else read_regular(repository, Path(path))
            ).decode("utf-8")
            sections = re.split(r"(?m)^(?=## )", content)
            opened = [
                section
                for section in sections
                if section.splitlines() and section.splitlines()[0] == target
            ]
            if len(opened) != 1 or (
                option == "entry" and decision["text"] not in opened[0]
            ):
                raise BundleError(
                    "source-drift", "Exact open release-note content differs"
                )


def squad_commit_approval(repository, assignment, packet, paths, *, existing=False):
    from adaptive_squad import commit_handoff, verify_commit_basis

    supplied = handler_object(
        packet.get("squad_commit"), "the original Squad commit composition"
    )
    acceptance = packet["acceptance"]
    grant = packet["grant"]
    validation_require(
        grant.get("paths") == paths
        and acceptance.get("composition_sha256") == sha256(canonical_json(supplied))
        and (
            packet.get("proposal", {}).get("closeout-effect") != "records-due"
            or handler_user_record(assignment, acceptance) == acceptance
        ),
        "The exact approval must bind the original Squad completion composition and paths",
    )
    # Validation's native Master acceptance records the decision as 'accepted'.
    checked = (
        {**acceptance, "decision": "approved"}
        if acceptance.get("decision") == "accepted"
        and grant.get("kind") == "conditional-closeout"
        else acceptance
    )
    value = {
        **supplied,
        "assignment": assignment,
        "acceptance": checked,
        "grant": grant,
    }
    if existing:
        approval = verify_commit_basis(
            repository, value, verified_existing=True, packaged=True
        )
    else:
        approval = commit_handoff(repository, value, packaged=True)
    approval["acceptance"] = acceptance
    return approval


def handler_commit_resolution(
    repository, assignment, packet, mode, *, historical=False
):
    """Recheck exact approved acceptance before offering any commit-tool lookup."""
    packet = handler_object(packet, "the exact commit-resolution packet")
    context = handler_object(packet.get("context"), "the acceptance context")
    acceptance = handler_object(packet.get("acceptance"), "the approved acceptance")
    grant = handler_object(packet.get("grant"), "the scoped commit grant")
    snapshot = handler_object(packet.get("snapshot"), "the exact candidate snapshot")
    existing = mode == "verified-existing"
    if mode not in {"new-commit", "verified-existing"}:
        raise BundleError("authority-required", "Commit mode is blocked or absent")
    if (
        context.get("work_unit_kind")
        not in {"member-task", "pre-validation-remediation"}
        or context.get("candidate") != snapshot.get("target")
        or not known(context.get("candidate"))
        or grant.get("target") != context["candidate"]
        or grant.get("paths") != context.get("paths")
        or packet.get("submission_state")
        != ("settled-verified" if existing else "not-submitted")
        or packet.get("decisions") != acceptance.get("decisions")
        or acceptance.get("change_sha256")
        != sha256(canonical_json(snapshot.get("changes")))
    ):
        raise BundleError(
            "authority-required",
            "Exact target, scope, decisions and original submission must agree",
        )
    base, head = handler_candidate(
        repository, snapshot, context.get("paths"), mode, historical=historical
    )
    handler_decisions(
        repository, packet.get("decisions"), snapshot, base, head, existing=existing
    )
    if epic_entrypoint(assignment) == "epic-squad":
        work = assignment["work"]
        change = handler_object(
            packet.get("change_origin"), "the original Squad change origin"
        )
        expected = {
            **{key: work.get(key) for key in ("repository", "roadmap", "epic", "task")},
            "workflow-owner": work["workflow_owner"],
            "candidate": context["candidate"],
            "paths": context["paths"],
        }
        validation_require(
            all(change.get(key) == value for key, value in expected.items()),
            "The original Squad change origin differs from the accepted candidate",
        )
        approval = squad_commit_approval(
            repository, assignment, packet, context["paths"], existing=existing
        )
    else:
        approval = handler_acceptance(
            repository,
            {**context, "assignment": assignment},
            change_origin=handler_object(
                packet.get("change_origin"), "the original change origin"
            ),
            assessments=handler_object(
                packet.get("assessments"), "both independent original assessments"
            ),
            acceptance=acceptance,
            grant=grant,
            verified_existing=existing,
        )
    if existing:
        receipt = handler_object(
            packet.get("original_commit"), "the verified historical commit receipt"
        )
        if (
            receipt.get("grant") != grant["id"]
            or receipt.get("commit") != head
            or receipt.get("parent") != base
            or receipt.get("tree") != snapshot["tree"]
            or receipt.get("paths") != context["paths"]
            or receipt.get("acceptance_sha256") != sha256(canonical_json(acceptance))
            or receipt.get("effect_verified") is not True
            or grant.get("consumed_by") != receipt.get("operation")
            or not known(receipt.get("operation"))
        ):
            raise BundleError(
                "authority-required",
                "Historical consumed grant and commit receipt differ",
            )
        if epic_entrypoint(assignment) == "epic-squad":
            work = assignment["work"]
            handler_member_git_identity(repository, receipt, work, work["task"])
        approval["verified_commit"] = receipt
    return approval


HANDLER_REVIEW_LEAVES = {
    "task-review-mulgae": "mulgae",
    "task-review-herdr": "herdr",
    "task-review-subagent": "subagent-review",
    "task-review-waiver": "waived",
}
HANDLER_CRITERIA = {
    "plan-authority",
    "candidate-verification",
    "independent-judgments",
    "technical-review-disposition",
    "exact-acceptance-commit",
    "terminal-boundary",
}


def handler_control_inputs(
    repository, assignment, observation, evidence_context, values, scope
):
    checkpoint, supplied = evidence_context
    consumer = current_consumer(assignment, observation, scope)
    facts = {(value["placement"], value["item_id"]): value["value"] for value in values}
    originals = {}
    for row in sorted(
        values, key=lambda value: value["item_id"] == "evaluator-assessment"
    ):
        if row["type"] != "artifact":
            continue
        if (row["placement"], row["item_id"]) == (
            FINAL_ASSESSMENT,
            "evaluator-assessment",
        ) and originals.get((FINAL_ASSESSMENT, "original-evidence"), {}).get(
            "schema"
        ) == FINAL_REUSE_SCHEMA:
            continue  # The final proof resolver authenticates this earlier producer.
        original = original_for_item(
            assignment, checkpoint, observation["status"]["session"], row
        )
        _, report = materialize_original(
            repository,
            original,
            consumer,
            assignment["authority"].get("external_evidence", []),
            checkpoint,
            supplied,
        )
        if (
            row["placement"]
            in {
                "task-goal-assessment",
                "epic-goal-assessment",
                "epic-correction-assessment",
            }
            and row["item_id"] == "evaluator-assessment"
        ):
            from adaptive_roles import _complete_assessment

            issued = complete_original_assignment(original, report)
            if issued["role"] != "evaluator" or not _complete_assessment(
                report, issued
            ):
                raise BundleError(
                    "not-established", "Final EE original assessment is incomplete"
                )
        originals[row["placement"], row["item_id"]] = report
    return facts, originals


def handler_pinned_body(repository, reference):
    if (
        not artifact_identity(reference)
        or reference["media_type"] != "application/json"
    ):
        raise BundleError(
            "not-established", "Exact original JSON evidence pin is required"
        )
    raw = read_regular(repository, Path(reference["path"]))
    if len(raw) != reference["bytes"] or sha256(raw) != reference["sha256"]:
        raise BundleError("source-drift", "Handler original evidence bytes differ")
    try:
        value = json.loads(raw)
    except ValueError as error:
        raise BundleError(
            "not-established", "Handler original evidence is unreadable"
        ) from error
    return handler_object(value, "an exact original object")


def handler_operation(checkpoint, status, kind, subject, *, historical=False):
    """Resolve caller-observed operations separately from immutable planning records."""
    rows = checkpoint.get("handler_operations", [])
    session = status["session"]
    if not isinstance(rows, list):
        raise BundleError("not-established", "Current operation ledger is unavailable")
    matches = [
        row
        for row in rows
        if isinstance(row, dict)
        and row.get("kind") == kind
        and row.get("subject") == subject
        and row.get("session_id") == session["id"]
        and row.get("goal_revision") == status["goal_revision"]
    ]
    if not historical:
        current = handler_object(status.get("current"), "the current native attempt")
        placement, attempt = current["node"], current["attempt"]
        # An older unsettled operation still blocks a newer apparent first submit.
        if any(
            row.get("state") not in {"not-submitted", "settled-verified"}
            and row.get("attempt_id") != attempt["attempt_id"]
            for row in matches
        ):
            raise BundleError(
                "not-established", "An original operation remains unsettled"
            )
        matches = [
            row
            for row in matches
            if row.get("placement") == placement["graph_node_id"]
            and row.get("attempt_id") == attempt["attempt_id"]
            and row.get("observed_revision") == session["revision"]
        ]
    if len(matches) != 1 or matches[0].get("state") not in {
        "not-submitted",
        "pending",
        "uncertain",
        "unknown",
        "failed",
        "settled-verified",
    }:
        raise BundleError(
            "not-established", "One exact observed operation record is required"
        )
    return matches[0]


def handler_original_operation_result(repository, operation, item):
    request = handler_pinned_body(repository, operation.get("request"))
    result = handler_pinned_body(repository, operation.get("result"))
    identity = operation.get("operation")
    if (
        not known(identity)
        or request.get("reference") != identity
        or result.get("reference") != identity
        or result.get("request_sha256") != operation["request"]["sha256"]
        or result.get("settled") is not True
    ):
        raise BundleError(
            "not-established", "Original request and terminal receipt do not correlate"
        )
    return handler_object(
        result.get(item), "the settled result for the exact original operation"
    )


def handler_history(status, kind, client):
    """Walk one native history window with its own exclusive descending cursor."""
    page = status
    cursor = None
    while True:
        window = page.get(kind)
        rows = window.get("entries") if isinstance(window, dict) else None
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise BundleError("not-established", "Exact native history is unavailable")
        sequences = [row.get("trace_sequence") for row in rows]
        if (
            any(type(value) is not int or value < 1 for value in sequences)
            or any(newer <= older for newer, older in pairwise(sequences))
            or (cursor is not None and any(value >= cursor for value in sequences))
        ):
            raise BundleError(
                "source-drift", "Native history cursor and trace order disagree"
            )
        bounds = (
            {"first_sequence": sequences[-1], "last_sequence": sequences[0]}
            if sequences
            else None
        )
        truncated = window.get("trace_truncated")
        if (
            type(truncated) is not bool
            or window.get("trace_window") != bounds
            or (truncated and not sequences)
        ):
            raise BundleError(
                "not-established", "Native history page bounds are incomplete"
            )
        yield from rows
        if not truncated:
            return
        if client is None:
            raise BundleError(
                "not-established", "Native history continuation is unavailable"
            )
        cursor = sequences[-1]
        page = client.read(
            [
                "status",
                "--verbose",
                "--history-before",
                str(cursor),
                "--if-session-id",
                status["session"]["id"],
            ],
            "session.status",
            {"podway.status-result/v5"},
        )
        if page.get("tier") != "verbose" or any(
            page.get(key) != status.get(key)
            for key in (
                "session",
                "current",
                "procedure",
                "goal_revision",
                "trace_length",
            )
        ):
            raise BundleError(
                "reassessment-required", "Native history fence changed during recovery"
            )


def handler_prior_attempt(status, client, placements, before, *, include_current):
    windows = (
        ("stale_attempt_history", "current_trace_history")
        if include_current
        else ("stale_attempt_history",)
    )
    candidates = [
        row
        for kind in windows
        if (
            row := next(
                (
                    row
                    for row in handler_history(status, kind, client)
                    if row["trace_sequence"] < before
                    and row.get("graph_node_id") in placements
                    and row.get("goal_revision") == status["goal_revision"]
                ),
                None,
            )
        )
        is not None
    ]
    chosen = max(candidates, key=lambda row: row["trace_sequence"], default=None)
    if (
        chosen is None
        or chosen.get("lifecycle") != "completed"
        or chosen.get("validity")
        not in ({"valid", "stale"} if include_current else {"stale"})
        or not known(chosen.get("attempt_id"))
    ):
        raise BundleError(
            "not-established",
            "The latest applicable producer is not a completed native attempt",
        )
    return chosen


def handler_completed_artifact(
    repository,
    status,
    attempt,
    original,
    client,
    *,
    successor=None,
    expected_items_digest=None,
):
    """Join the retained native item values to the original wrapped completion."""
    if client is None or "native_completion" not in original:
        raise BundleError(
            "not-established", "Full native completion evidence is required"
        )
    capture = handler_pinned_body(repository, original["native_completion"])
    request = handler_object(
        capture.get("request"), "original native completion request"
    )
    workspace, key = request.get("workspace_uuid"), request.get("idempotency_key")
    session, revision = status["session"], request.get("session_revision")
    if (
        not known(workspace)
        or not known(key)
        or request.get("session_id") != session["id"]
        or request.get("attempt_id") != attempt["attempt_id"]
        or type(revision) is not int
        or revision >= session["revision"]
    ):
        raise BundleError(
            "source-drift", "Original completion request differs from the stale Action"
        )
    identity = {
        "command": "session.complete",
        "protocol_major": 1,
        "workspace_id": workspace,
        "preconditions": {
            "session_id": session["id"],
            "session_revision": revision,
            "attempt_id": attempt["attempt_id"],
        },
        "payload": {},
        "return_observation": True,
    }
    found = client.read(
        [
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            workspace,
        ],
        "outcome.lookup",
        {"podway.outcome-lookup-result/v1"},
    )
    entry = found.get("outcome") or {}
    response = entry.get("response", {})
    completion = handler_native_receipt(response, True)
    if (
        found.get("found") is not True
        or found.get("idempotency_key") != key
        or entry.get("scope") != "session"
        or entry.get("request_digest") != sha256(canonical_json(identity))
        or completion is None
        or response.get("schema") != "podway.output/v4"
        or response.get("command") != "session.complete"
        or response.get("workspace", {}).get("uuid") != workspace
        or response.get("session", {}).get("id") != session["id"]
        or response["session"].get("revision_before") != revision
        or response["session"].get("revision_after") != revision + 1
        or completion.get("schema") != "podway.stage-transition-result/v3"
        or completion.get("transition") != "complete"
        or completion.get("session_state") != "running"
        or completion.get("revision") != revision + 1
        or completion.get("from_graph_node_id") != attempt["graph_node_id"]
        or completion.get("from_attempt_id") != attempt["attempt_id"]
        or not known(completion.get("to_attempt_id"))
        or successor is not None
        and (
            completion.get("to_graph_node_id") != successor[0]
            or successor[1] is not None
            and completion.get("to_attempt_id") != successor[1]
        )
    ):
        raise BundleError(
            "not-established", "The original native completion was not verified"
        )
    observation = response["result"]["observation"]
    guidance = observation.get("guidance") or {}
    readback = guidance.get("readback")
    references = (
        [
            record
            for record in readback
            if record.get("source_graph_node_id") == attempt["graph_node_id"]
        ]
        if isinstance(readback, list)
        else []
    )
    if (
        observation["status"].get("goal_revision") != status["goal_revision"]
        or guidance.get("procedure_digest") != status["procedure"]["digest"]
        or guidance.get("revision") != revision + 1
        or len(references) != 1
        or references[0].get("state") != "resolved"
        or references[0].get("source_attempt_id") != attempt["attempt_id"]
        or references[0].get("source_attempt_number") != attempt["attempt_number"]
        or not digest_value(references[0].get("items_digest"))
        or expected_items_digest is not None
        and references[0]["items_digest"] != expected_items_digest
    ):
        raise BundleError(
            "source-drift", "Completion lacks the stale Action's native item snapshot"
        )

    # Podway digests the complete recorded set in author order, even if the
    # successor selects only a choice item and the artifact display is clipped.
    items = capture.get("items")
    if (
        not isinstance(items, list)
        or (
            attempt.get("items_total") is not None
            and len(items) != attempt["items_total"]
        )
        or not all(
            exact_fields(row, {"item_id", "type", "value"})
            and known(row["item_id"])
            and row["type"]
            in {
                "artifact",
                "check_result",
                "choice",
                "confirm",
                "integer",
                "list",
                "text",
            }
            and (
                row["type"] not in {"artifact", "check_result"}
                or isinstance(row["value"], dict)
            )
            for row in items
        )
        or len({row["item_id"] for row in items}) != len(items)
        or sha256(
            canonical_json(
                [
                    {
                        "id": row["item_id"],
                        "value": native_recorded_value(row["type"], row["value"]),
                    }
                    for row in items
                ]
            )
        )
        != references[0]["items_digest"]
    ):
        raise BundleError(
            "source-drift",
            "Full retained items differ from the native completion snapshot",
        )
    return next(
        (
            row["value"]
            for row in items
            if row["item_id"] == original["source"]["item_id"]
            and row["type"] == "artifact"
        ),
        None,
    )


def handler_original_artifact(repository, status, attempt, original, values, client):
    source = original["source"]
    if attempt["validity"] == "valid":
        matches = [
            row
            for row in values
            if row["placement"] == attempt["graph_node_id"]
            and row["item_id"] == source["item_id"]
        ]
        if (
            len(matches) != 1
            or matches[0]["type"] != "artifact"
            or matches[0]["attempt_id"] != attempt["attempt_id"]
            or matches[0]["attempt_number"] != attempt["attempt_number"]
            or matches[0]["value_digest"] != source["value_digest"]
        ):
            raise BundleError(
                "source-drift",
                "The retained original is not the selected native artifact",
            )
        value = matches[0]["value"]
    else:
        value = handler_stale_artifact(repository, status, attempt, original, client)
    if (
        recorded_artifact(value) != original["artifact"]
        or native_value_digest("artifact", value) != source["value_digest"]
    ):
        raise BundleError(
            "source-drift", "Native artifact differs from the retained original"
        )


def handler_stale_artifact(repository, status, attempt, original, client):
    items = attempt.get("items", [])
    matches = [
        item for item in items if item.get("item_id") == original["source"]["item_id"]
    ]
    if len(matches) != 1:
        raise BundleError(
            "not-established", "Stale attempt lacks its original artifact"
        )
    item = matches[0]
    if item.get("value_truncated") is True:
        return handler_completed_artifact(repository, status, attempt, original, client)
    try:
        if item.get("value_truncated") is False:
            return json.loads(item.get("value"))
    except (TypeError, ValueError):
        pass
    raise BundleError("source-drift", "Stale attempt artifact readback is malformed")


def handler_recovered_candidate(
    repository,
    assignment,
    observation,
    evidence_context,
    rework,
    attempt,
    original,
    values,
    client,
):
    """Bind the recovered-evidence Action to the same native recovered Decision."""
    status = observation["status"]
    checkpoint, supplied = evidence_context
    decision = next(
        (
            row
            for row in handler_history(status, "decision_history", client)
            if row["trace_sequence"] < rework["trace_sequence"]
        ),
        {},
    )
    if (
        decision.get("session_id") != status["session"]["id"]
        or decision.get("procedure_digest") != status["procedure"]["digest"]
        or decision.get("goal_revision") != status["goal_revision"]
        or decision.get("graph_node_id") != rework["from_graph_node_id"]
        or decision.get("option_id") != "recovered"
        or decision.get("effect") != "rework"
        or decision.get("target_graph_node_id") != rework["to_graph_node_id"]
        or not known(rework.get("recorded_at"))
        or decision.get("recorded_at") != rework["recorded_at"]
        or decision.get("reason") != rework.get("reason")
        or decision.get("actor") != rework.get("actor")
        or not known(decision.get("attempt_id"))
        or type(decision.get("session_revision")) is not int
        or decision["session_revision"] > status["session"]["revision"]
    ):
        raise BundleError(
            "not-established",
            "The original recovered Decision does not match this rework",
        )
    reference = [
        row
        for row in decision.get("references", [])
        if row.get("state") == "resolved"
        and row.get("source_graph_node_id") == "task-recover-evidence"
    ]
    if len(reference) != 1:
        raise BundleError(
            "not-established", "Recovered Decision lacks its actual Action reference"
        )
    recovery_attempt = handler_prior_attempt(
        status,
        client,
        {"task-recover-evidence"},
        decision["trace_sequence"],
        include_current=True,
    )
    if (
        recovery_attempt["attempt_id"] != reference[0].get("source_attempt_id")
        or recovery_attempt.get("attempt_number")
        != reference[0].get("source_attempt_number")
        or not digest_value(reference[0].get("items_digest"))
        or attempt["trace_sequence"] >= recovery_attempt["trace_sequence"]
    ):
        raise BundleError(
            "source-drift", "Recovered Decision references a different Action attempt"
        )
    consumer = current_consumer(assignment, observation, "task-verification-basis")
    matches = [
        row
        for row in checkpoint.get("originals", [])
        if row["source"]["placement"] == "task-recover-evidence"
        and row["source"]["attempt_id"] == recovery_attempt["attempt_id"]
        and row["source"]["item_id"] == "original-evidence"
        and row["source"]["session_id"] == consumer["session_id"]
        and row["source"]["work"] == work_identity(assignment)
        and row.get("support_for") == consumer
    ]
    if len(matches) != 1:
        raise BundleError(
            "not-established", "Recovered Action original evidence is unavailable"
        )
    handler_original_artifact(
        repository, status, recovery_attempt, matches[0], values, client
    )
    _, report = materialize_original(
        repository,
        matches[0],
        consumer,
        assignment["authority"].get("external_evidence", []),
        checkpoint,
        supplied,
    )
    if (
        not isinstance(report, dict)
        or matches[0]["source"]["target"] != original["source"]["target"]
        or report.get("candidate")
        != {"source": original["source"], "artifact": original["artifact"]}
    ):
        raise BundleError(
            "source-drift",
            "Recovered Action does not name the settled candidate original",
        )


def handler_retained_candidate(
    repository, assignment, observation, evidence_context, rework, values, client
):
    checkpoint, supplied = evidence_context
    status = observation["status"]
    consumer = current_consumer(assignment, observation, "task-verification-basis")
    origins = {
        "task-correction-decision": {"task-correct"},
        "task-postcommit-decision": {"task-postcommit"},
        "task-recovery-decision": {"task-implement", "task-correct", "task-postcommit"},
    }
    origin = rework.get("from_graph_node_id")
    if (
        origin not in origins
        or rework.get("kind") != "declared"
        or rework.get("reactivated") is not False
    ):
        raise BundleError(
            "not-established", "Verification reentry lacks its selected prior effect"
        )
    attempt = handler_prior_attempt(
        status,
        client,
        origins[origin],
        rework["trace_sequence"],
        include_current=origin == "task-recovery-decision",
    )
    placement = attempt["graph_node_id"]
    originals = [
        original
        for original in checkpoint.get("originals", [])
        if original["source"]["placement"] == placement
        and original["source"]["attempt_id"] == attempt["attempt_id"]
        and original["source"]["item_id"] == "original-evidence"
        and original.get("support_for") == consumer
        and original["source"]["work"] == work_identity(assignment)
        and original["source"]["session_id"] == consumer["session_id"]
    ]
    if len(originals) != 1:
        raise BundleError(
            "not-established", "Reentry requires the exact retained original candidate"
        )
    original = originals[0]
    source = original["source"]
    handler_original_artifact(repository, status, attempt, original, values, client)
    expected = {
        "source": source,
        "consumer": consumer,
        "artifact_sha256": original["artifact"]["sha256"],
        "target": source["target"],
        "rework_trace": rework["trace_sequence"],
    }
    proof = handler_object(
        original.get("applicability"), "retained candidate applicability"
    )
    if not coherent_applicability(proof, expected):
        raise BundleError(
            "not-established", "The retained candidate does not apply to this reentry"
        )
    if origin == "task-recovery-decision":
        handler_recovered_candidate(
            repository,
            assignment,
            observation,
            evidence_context,
            rework,
            attempt,
            original,
            values,
            client,
        )
    selected, body = materialize_original(
        repository,
        original,
        consumer,
        assignment["authority"].get("external_evidence", []),
        checkpoint,
        supplied,
    )
    if placement != "task-postcommit":
        complete_executor_original(original, body)
        settlement = body["settlement"]
        if (
            settlement.get("execution_settled") is not True
            or settlement.get("descendants_settled") is not True
            or not known(settlement.get("original_operation"))
        ):
            raise BundleError(
                "not-established", "The original candidate work is not settled"
            )
    else:
        approval = handler_commit_resolution(
            repository, assignment, body, "verified-existing", historical=True
        )
        if approval["accepted_target"] != source["target"]:
            raise BundleError(
                "source-drift", "Retained postcommit original covers another target"
            )
        body = {
            "results": [{"candidate-state": "candidate"}],
            "verified_commit": approval["verified_commit"],
        }
    return selected, proof, body


def handler_retained_commit(repository, assignment, status, checkpoint):
    grants = assignment["authority"].get("commit_grants", [])
    consumed = [
        row
        for row in grants
        if isinstance(row, dict)
        and row.get("consumed") is True
        and row.get("task") == assignment["work"]["task"]
        and row.get("epic") == assignment["work"]["epic"]
        and row.get("owner") == assignment["work"]["workflow_owner"]
    ]
    receipts = []
    for grant in consumed:
        operation = handler_operation(
            checkpoint, status, "commit", grant["id"], historical=True
        )
        if operation["state"] != "settled-verified":
            raise BundleError(
                "not-established",
                "Consumed commit must retain its actual settled operation",
            )
        packet = handler_original_operation_result(
            repository, operation, "commit_resolution"
        )
        approval = handler_commit_resolution(
            repository, assignment, packet, "verified-existing", historical=True
        )
        if approval["grant"] != grant or operation.get("operation") != grant.get(
            "consumed_by"
        ):
            raise BundleError(
                "source-drift",
                "Retained commit consumption differs from the exact grant",
            )
        receipts.append({**approval["verified_commit"], "snapshot": packet["snapshot"]})
    if not receipts:
        return None
    if len({row["commit"] for row in receipts}) != len(receipts):
        raise BundleError("not-established", "Retained commit identities are ambiguous")
    if len(receipts) == 1:
        return receipts[0]
    chain = (
        handler_git(repository, "rev-list", "--first-parent", "HEAD").decode().split()
    )
    by_commit = {row["commit"]: row for row in receipts}
    if not by_commit.keys() <= set(chain):
        raise BundleError(
            "not-established",
            "Retained commits are outside the verified first-parent history",
        )
    return next(by_commit[commit] for commit in chain if commit in by_commit)


def handler_ui_delivery(
    repository,
    assignment,
    observation,
    values,
    basis,
    route,
    reviewed,
    source,
    *,
    namespace="task",
    validation_checkpoint=None,
    client=None,
):
    """Use the resolved native attempts and receipt bytes for the rendered branch."""
    from adaptive_channel import ACTOR_FIELDS, HERDR_FIELDS
    from adaptive_roles import (
        current_role_evidence,
        original_author_keys,
        same_actor_identity,
    )

    if (
        not isinstance(basis, dict)
        or basis.get("route") != route
        or route not in {"reuse", "not-applicable", "review"}
    ):
        raise BundleError(
            "not-established", "Delivery lacks the applicable current UI basis"
        )
    if route == "not-applicable" or (route == "reuse" and namespace != "task"):
        return basis
    index = {(row["placement"], row["item_id"]): row for row in values}
    review_row = index.get((f"{namespace}-ui-review", "ui-review"))
    baseline = index.get((f"{namespace}-ui-basis", "ui-basis"))
    inputs = basis.get("inputs", {})
    if route == "reuse":
        validation_require(
            baseline is not None, "Task UI reuse lacks the exact native UI basis"
        )
        proof = validation_ui_basis(
            repository,
            assignment,
            inputs,
            baseline["attempt_id"],
            namespace="task",
        )
        validation_require(
            proof["route"] == "reuse",
            "Task UI reuse lacks the verified original rendered evidence",
        )
        return proof
    result_inputs = reviewed if isinstance(reviewed, dict) else {}
    receipt = result_inputs.get("receipt")
    missing = {
        "route": "blocked",
        "gaps": [
            {"state": "unverified", "reason": "current-rendered-receipt-unavailable"}
        ],
    }
    if (
        not review_row
        or not baseline
        or not artifact_identity(receipt)
        or not source_identity(source)
    ):
        return missing
    try:
        report = handler_pinned_body(repository, receipt)
        identity = report.get("receipt_id")
        if not known(identity) or identity != result_inputs.get("receipt_id"):
            return missing
        context = handler_object(
            result_inputs.get("review_context"), "the native UI review context"
        )
        if (
            context.get("placement") != review_row["placement"]
            or context.get("session_id") != observation["status"]["session"]["id"]
            or context.get("work") != work_identity(assignment)
            or context.get("attempt_id") != review_row["attempt_id"]
            or inputs.get("basis_attempt") != baseline["attempt_id"]
            or any(
                source.get(field) != context.get(field)
                for field in CONSUMER_IDENTITY | {"work", "producer"}
            )
            or source["target"] != inputs.get("target")
        ):
            return missing
        resolved = result_inputs.get("resolved_evidence", [])
        if not isinstance(resolved, list):
            return missing
        for entry in resolved:
            artifact = entry.get("artifact") if isinstance(entry, dict) else None
            if not artifact_identity(artifact):
                return missing
            raw = read_regular(repository, Path(artifact["path"]))
            if sha256(raw) != artifact["sha256"] or len(raw) != artifact["bytes"]:
                return missing
        replay = {
            key: inputs[key]
            for key in (
                "target",
                "basis_attempt",
                "slices",
                "no_impact_reason",
                "browser_available",
            )
            if key in inputs
        }
        reviewer = result_inputs.get("reviewer")
        scope = f"{namespace}-delivery"
        target = approved_work_target(assignment, scope)
        if (
            not isinstance(reviewer, dict)
            or not known(target)
            or target != inputs.get("target")
        ):
            return missing
        if "native" in report:
            native = report["native"]
            if not isinstance(native, dict):
                return missing
            route_evidence = native.get("execution")
            if native.keys() & ({"route", *ACTOR_FIELDS} | HERDR_FIELDS) or (
                isinstance(route_evidence, dict) and "route" in route_evidence
            ):
                claim = reviewer.get("claim")
                if not same_actor_identity(
                    native,
                    claim.get("observation") if isinstance(claim, dict) else None,
                ):
                    return missing
        references = current_role_evidence(assignment, scope).get("original_authors")
        author_keys = (
            validation_author_keys(
                repository, assignment, validation_checkpoint, references, client
            )
            if validation_checkpoint is not None
            else original_author_keys(
                assignment["work"], assignment["target"].get("authors"), references
            )
        )
        reviewer = {**reviewer, "author_keys": author_keys}
        return conditional_ui_review(
            **replay,
            review_selected=True,
            review_attempt=review_row["attempt_id"],
            review={**report, "receipt": {"id": identity, "sha256": receipt["sha256"]}},
            reviewer=reviewer,
            review_context=context,
            resolved_evidence=resolved,
        )
    except (BundleError, TypeError):
        return missing


def handler_pass(facts, node, *items):
    return all(
        isinstance(facts.get((node, item)), dict)
        and facts[node, item].get("outcome") == "pass"
        for item in items
    )


def handler_review_leaf(
    repository,
    client,
    assignment,
    status,
    route,
    basis,
    checkpoint,
    *,
    validation=False,
):
    scope = handler_object(basis.get("review_scope"), "exact leaf scope")
    ordinal = basis.get("next_ordinal")
    if (
        basis.get("effective_route") != route
        or assignment["authority"]["review"].get("route") != route
        or type(ordinal) is not int
        or ordinal < 1
        or type(basis.get("prior_ordinal")) is not int
        or ordinal != basis["prior_ordinal"] + 1
        or scope.get("work") != work_identity(assignment)
        or scope.get("goal_revision") != status["goal_revision"]
        or (route == "waived" and not known(basis.get("waiver_authority")))
    ):
        raise BundleError(
            "authority-required",
            "Review leaf does not match the exact due route and ordinal",
        )
    operation = basis.get("operation")
    if not known(operation):
        raise BundleError(
            "not-established", "The selected leaf lacks its original operation"
        )
    reservation = handler_operation(checkpoint, status, "review", operation)
    if validation:
        validation_review_scope(repository, assignment, basis, ordinal)
    if (
        reservation.get("operation") != operation
        or reservation.get("route") != route
        or reservation.get("target") != scope["candidate"]
    ):
        raise BundleError("not-established", "The leaf and actual reservation differ")
    if ordinal > 4:
        exact = {
            **scope,
            "route": route,
            "ordinal": ordinal,
            "kind": "remediation-confirmation",
            "mode": "confirmation-only",
        }
        if (
            validation
            and reservation["state"] == "not-submitted"
            and reservation.get("request") is None
        ):
            validation_confirmation_ready(
                repository,
                client,
                assignment,
                status,
                checkpoint,
                basis,
                reservation,
                exact,
            )
        elif not validation:
            handler_confirmation(
                repository,
                client,
                assignment,
                status,
                reservation,
                basis.get("confirmation_authority"),
                exact,
                checkpoint,
            )
    if (
        reservation["state"] != "not-submitted"
        or reservation.get("request") is not None
    ):
        return {"status": "recover-original", "reservation": reservation}
    if route != "waived" and (
        basis.get("review_authority") != assignment["authority"]["review"]
        or not known(basis.get("operation"))
    ):
        raise BundleError(
            "authority-required",
            "Fresh technical review lacks the selected operation authority",
        )
    ready = {"status": "ready", "route": route, "ordinal": ordinal}
    if route == "herdr" and epic_entrypoint(assignment) == "epic-squad":
        native = checkpoint.get("native") or {}
        carrier = native.get("squad_channel") or {}
        channel = carrier.get("channel")
        if (
            native.get("squad_channel_pending") is not None
            or not isinstance(channel, dict)
            or channel.get("state") != "open"
            or carrier.get("invocation", {}).get("contract") != "channel"
        ):
            return {
                "status": "channel-required",
                "route": route,
                "reservation": reservation,
            }
        ready["channel_id"] = channel["id"]
    return ready


def handler_assessment_boundary(
    assignment,
    observation,
    basis,
    report,
    facts,
    node,
    authority=None,
    *,
    artifact_pins=None,
):
    from adaptive_roles import _criterion_citations, _criterion_states

    basis = handler_object(basis, "the terminal candidate basis")
    report = handler_object(report, "the final EE original")
    status = observation["status"]
    assessor = "task-goal-assessment"
    outcome = facts.get((assessor, "evaluator-goal-outcome"))
    goal_revision = status["goal_revision"]
    basis_sha, report_sha = artifact_pins or (
        sha256(canonical_json(basis)),
        sha256(canonical_json(report)),
    )
    stopped = basis.get("boundary") == "stopped"
    if (
        report.get("schema") != "aquarium.evaluator-assessment/v3"
        or report.get("work", {}).get("display_role") != "Epic Evaluator"
        or report.get("authority", {}).get("effects") != []
        or report.get("target", {}).get("candidate") != basis.get("target")
        or basis.get("work") != work_identity(assignment)
        or not known(basis.get("target"))
        or basis.get("goal_revision") != goal_revision
        or basis.get("boundary")
        != facts.get(("task-goal-basis", "completion-boundary"))
        or basis.get("boundary") not in {"completed", "stopped"}
        or report.get("verdict") != facts.get((assessor, "evaluator-verdict"))
        or not handler_pass(
            facts, assessor, "evaluator-applicability", "native-criterion-projection"
        )
        or outcome not in {"achieved", "not-achieved"}
    ):
        raise BundleError(
            "not-established",
            "Exact current final EE facts and terminal basis disagree",
        )
    projected = handler_object(
        report.get("criterion_projection"), "an attributed native criterion projection"
    )
    if (
        projected.get("goal_revision") != goal_revision
        or projected.get("basis_sha256") != basis_sha
        or projected.get("outcome") not in {"achieved", "not-achieved", "superseded"}
        or (projected["outcome"] == "achieved") != (outcome == "achieved")
    ):
        raise BundleError(
            "not-established", "Final EE projection is stale or contradicts its outcome"
        )
    disposition = projected["outcome"]
    achieved, superseded = disposition == "achieved", disposition == "superseded"
    commit = basis.get("commit")
    if (not stopped or commit is not None) and (
        not isinstance(commit, dict)
        or commit.get("effect_verified") is not True
        or not known(commit.get("commit"))
    ):
        raise BundleError(
            "not-established",
            "The terminal basis must preserve the exact committed effect",
        )
    if achieved and (
        stopped
        or report.get("verdict") != "pass"
        or facts.get((assessor, "evaluator-unmet-criteria")) != 0
        or facts.get((assessor, "evaluator-unverified-criteria")) != 0
    ):
        raise BundleError(
            "incompatible",
            "Achieved requires completed basis and all five independent facts",
        )
    if not achieved:
        authority = handler_object(authority, "the original user disposition")
        if (
            authority.get("source") != "user"
            or authority.get("recorded_by") != "coordinator"
            or authority.get("decision")
            != ("superseded" if superseded else "assessed-stop-and-handoff")
            or not known(authority.get("reference"))
            or authority.get("basis_sha256") != projected["basis_sha256"]
            or authority.get("report_sha256") != report_sha
            or authority.get("goal_revision") != goal_revision
            or authority.get("work") != basis["work"]
            or authority.get("preserved_commit") != commit
        ):
            raise BundleError(
                "authority-required",
                "Final disposition lacks the matching actual user direction",
            )
    rows = projected.get("rows")
    if (
        not isinstance(rows, list)
        or len(rows) != len(HANDLER_CRITERIA)
        or any(
            not isinstance(row, dict) or not known(row.get("criterion_id"))
            for row in rows
        )
        or {row["criterion_id"] for row in rows} != HANDLER_CRITERIA
        or any(
            not known(row.get("reason"))
            or row.get("status")
            not in (
                {"not_applicable"}
                if superseded
                else {"satisfied"}
                if achieved
                else {"satisfied", "unsatisfied"}
            )
            for row in rows
        )
        or (
            not achieved
            and not superseded
            and not any(row["status"] == "unsatisfied" for row in rows)
        )
        or (
            stopped
            and not superseded
            and not any(
                row["criterion_id"] == "terminal-boundary"
                and row["status"] == "unsatisfied"
                for row in rows
            )
        )
    ):
        raise BundleError(
            "not-established",
            "A complete homogeneous final criterion projection is required",
        )
    groups = basis.get("criterion_groups")
    assessment = report.get("checkpoint_assessment", {})
    assessed = _criterion_states(assessment.get("criteria", report.get("criteria")))
    if (
        not exact_fields(groups, HANDLER_CRITERIA)
        or assessed is None
        or any(
            not isinstance(parts, list)
            or not parts
            or not all(
                isinstance(part, list) and len(part) == 2 and all(map(known, part))
                for part in parts
            )
            for parts in groups.values()
        )
        or {tuple(part) for parts in groups.values() for part in parts}
        != assessed.keys()
    ):
        raise BundleError(
            "not-established",
            "The six groups must cover the original due criterion parts",
        )
    if not superseded and any(
        (row["status"] == "satisfied")
        != all(
            assessed[tuple(part)][0] in {"met", "not-applicable"}
            for part in groups[row["criterion_id"]]
        )
        for row in rows
    ):
        raise BundleError(
            "not-established",
            "Native projection changes an actual current EE criterion state",
        )
    if node == "task-goal-outcome":
        guidance = observation["guidance"]
        if any(
            (not superseded and not (row.get("evidence") or row.get("items")))
            or not _criterion_citations(row, guidance, observation)
            for row in rows
        ):
            raise BundleError(
                "not-established",
                "Projected criteria lack exact current native citations",
            )
    return {
        "outcome": disposition,
        "criteria": rows,
        "basis_sha256": projected["basis_sha256"],
        "report_sha256": report_sha,
        "preserved_commit": commit,
    }


def handler_criterion_rows(rows):
    """Compare the released request and result spellings without losing citations."""
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        return None
    normalized = {}
    for row in rows:
        key = row.get("criterion_id")
        if not known(key) or key in normalized or not known(row.get("reason")):
            return None
        references, items = row.get("evidence", []), row.get("items", [])
        if not all(
            isinstance(values, list) and all(map(known, values))
            for values in (references, items)
        ):
            return None
        normalized[key] = {
            "criterion_id": key,
            "status": row.get("status"),
            "reason": row["reason"],
            "evidence": references,
            "items": items,
        }
    return normalized


def handler_criterion_request_digest(request, rows, *, wrapped=False):
    # Podway v0.2.17 canonical_goal_assess_criteria_identity_v1. The
    # idempotency key locates the receipt and is outside this digest.
    return sha256(
        canonical_json(
            {
                "protocol_major": 1,
                "command": "goal.assess_criteria",
                **({"return_observation": True} if wrapped else {}),
                "workspace_id": request["workspace_uuid"],
                "preconditions": {
                    field: request[field]
                    for field in (
                        "session_id",
                        "session_revision",
                        "attempt_id",
                        "goal_revision",
                    )
                },
                "payload": {
                    "actor": request.get("actor"),
                    "assessments": list(rows.values()),
                },
            }
        )
    )


def handler_criterion_receipt(
    repository, client, observation, original, actual, *, complete=True, partial=False
):
    if not isinstance(original, dict) or client is None:
        return None
    request = handler_pinned_body(repository, original.get("request"))
    session, node, attempt = native_frame(observation)
    revision = observation["status"]["goal_revision"]
    rows = handler_criterion_rows(request.get("assessments"))
    key, workspace = request.get("idempotency_key"), request.get("workspace_uuid")
    prior_revision = request.get("session_revision")
    if (
        request.get("schema") != "podway.criterion-assessment-many-input/v1"
        or not known(key)
        or not known(workspace)
        or request.get("session_id") != session["id"]
        or request.get("attempt_id") != attempt["attempt_id"]
        or request.get("goal_revision") != revision
        or type(prior_revision) is not int
        or prior_revision >= session["revision"]
        or rows is None
        or not 1 <= len(rows) <= 16
        or (
            not rows.keys() <= actual.keys()
            if partial
            else rows.keys() != actual.keys()
        )
        or any(row["status"] != actual[name] for name, row in rows.items())
    ):
        return None
    lookup = client.read(
        [
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            workspace,
        ],
        "outcome.lookup",
        {"podway.outcome-lookup-result/v1"},
    )
    entry = lookup.get("outcome")
    if (
        lookup.get("found") is not True
        or lookup.get("idempotency_key") != key
        or not isinstance(entry, dict)
        or entry.get("scope") != "session"
    ):
        return None
    # A retained native digest also establishes the original mode for older
    # request captures that preserved only the stdin body.
    modes = [
        wrapped
        for wrapped in (False, True)
        if entry.get("request_digest")
        == handler_criterion_request_digest(request, rows, wrapped=wrapped)
    ]
    if len(modes) != 1:
        return None
    wrapped = modes[0]
    if "with_observation" in original and original["with_observation"] is not wrapped:
        return None
    response = entry.get("response", {})
    readback = handler_native_receipt(response, wrapped)
    if readback is None:
        return None
    native_session = response.get("session", {})
    expected_results = {
        name: {
            "criterion_id": name,
            "status": row["status"],
            "reason": row["reason"],
            "citations": [
                *({"reference_graph_node_id": value} for value in row["evidence"]),
                *({"local_item_id": value} for value in row["items"]),
            ],
        }
        for name, row in rows.items()
    }
    results = readback.get("results")
    if (
        response.get("schema") != "podway.output/v4"
        or response.get("command") != "goal.assess_criteria"
        or response.get("workspace", {}).get("uuid") != workspace
        or native_session.get("id") != session["id"]
        or native_session.get("revision_before") != prior_revision
        or native_session.get("revision_after") != prior_revision + 1
        or readback.get("revision") != prior_revision + 1
        or readback.get("schema") != "podway.criterion-assessment-many-result/v1"
        or readback.get("graph_node_id") != node["graph_node_id"]
        or readback.get("attempt_id") != attempt["attempt_id"]
        or readback.get("goal_revision") != revision
        or readback.get("complete") is not complete
        or readback.get("mode")
        != (
            "applicability"
            if all(row["status"] == "not_applicable" for row in rows.values())
            else "assessment"
        )
        or not isinstance(results, list)
        or len(results) != len(expected_results)
        or any(
            not isinstance(row, dict)
            or expected_results.get(row.get("criterion_id")) != row
            for row in results
        )
        or len({row["criterion_id"] for row in results}) != len(expected_results)
        or readback.get("determined_outcome")
        != (
            observation["guidance"]["goal"].get("determined_outcome")
            if complete
            else None
        )
    ):
        return None
    return rows


def validation_criterion_batches(repository, client, observation, original, actual):
    batches = original.get("batches", [original])
    if not isinstance(batches, list) or not 1 <= len(batches) <= len(actual):
        return None
    recorded = {name: state for name, state in actual.items() if state != "unassessed"}
    complete = recorded.keys() == actual.keys()
    combined = {}
    keys = set()
    revision = None
    workspace = None
    applicability = all(state == "not_applicable" for state in recorded.values())
    for index, batch in enumerate(batches):
        if not isinstance(batch, dict):
            return None
        request = handler_pinned_body(repository, batch.get("request"))
        key = request.get("idempotency_key")
        prior = request.get("session_revision")
        if (
            key in keys
            or index
            and (prior != revision or request.get("workspace_uuid") != workspace)
        ):
            return None
        rows = handler_criterion_receipt(
            repository,
            client,
            observation,
            batch,
            actual,
            complete=complete and index == len(batches) - 1,
            partial=True,
        )
        if (
            rows is None
            or combined.keys() & rows.keys()
            or any(
                (row["status"] == "not_applicable") != applicability
                for row in rows.values()
            )
        ):
            return None
        keys.add(key)
        combined.update(rows)
        revision = prior + 1
        workspace = request["workspace_uuid"]
    if combined.keys() != recorded.keys() or (
        not complete and revision != observation["status"]["session"]["revision"]
    ):
        return None
    return combined


def handler_root_retry(repository, client, observation, control, original):
    """Require exact original request and native settlement before outcome or retry."""
    _, node, attempt = native_frame(observation)
    goal = observation["guidance"].get("goal", {})
    recorded = goal.get("criteria", [])
    projected = handler_criterion_rows(control["criteria"])
    if (
        not isinstance(recorded, list)
        or any(not isinstance(row, dict) for row in recorded)
        or projected is None
    ):
        raise BundleError(
            "not-established", "Exact native criterion readback is required"
        )
    actual = {row.get("criterion_id"): row.get("status") for row in recorded}
    if (
        len(actual) != len(recorded)
        or actual.keys() != projected.keys()
        or goal.get("criteria_truncated", False) is not False
        or goal.get("revision") != observation["status"]["goal_revision"]
    ):
        raise BundleError(
            "not-established", "Exact native criterion readback is required"
        )
    validation = node["graph_node_id"] == "epic-goal-outcome"

    def ready(remaining):
        return {
            "status": "criteria-ready",
            **({"next_batch": remaining[:16]} if validation else {}),
        }

    if all(value == "unassessed" for value in actual.values()) and original is None:
        return ready(list(projected.values()))
    settled = (
        validation_criterion_batches(repository, client, observation, original, actual)
        if validation and isinstance(original, dict)
        else handler_criterion_receipt(
            repository, client, observation, original, actual
        )
    )
    if settled is None:
        return {"status": "recover-original", "original": original}
    if (
        validation
        and settled.keys() < projected.keys()
        and all(projected[name] == row for name, row in settled.items())
    ):
        return ready([row for name, row in projected.items() if name not in settled])
    if settled == projected:
        command = {
            "achieved": "achieved",
            "not-achieved": "not_achieved",
            "superseded": "superseded",
        }[control["outcome"]]
        if goal.get("determined_outcome") != command:
            raise BundleError(
                "not-established",
                "Native determined outcome differs from the exact batch",
            )
        return {"status": "outcome-ready", "option": control["outcome"]}
    if not known(original.get("authority")):
        return {"status": "retry-fence-required", "original": original}
    session = observation["status"]["session"]
    templates = [
        row
        for row in observation.get("mutation_templates", [])
        if row.get("command") == "session.retry"
        and row.get("preconditions", {}).get("session_id") == session["id"]
        and row["preconditions"].get("session_revision") == session["revision"]
        and row["preconditions"].get("attempt_id") == attempt["attempt_id"]
        and node["graph_node_id"] in {"task-goal-outcome", "epic-goal-outcome"}
    ]
    if len(templates) != 1:
        return {"status": "retry-fence-required", "original": original}
    return {"status": "same-node-retry", "template": templates[0], "original": original}


def handler_check_candidate_state(report, state):
    rows = report.get("results")
    if (
        state not in {"candidate", "no-candidate"}
        or not isinstance(rows, list)
        or {
            row.get("candidate-state")
            for row in rows
            if isinstance(row, dict) and "candidate-state" in row
        }
        != {state}
    ):
        raise BundleError(
            "not-established", "Candidate state conflicts with its exact producer"
        )


def handler_control(
    repository,
    assignment,
    binding,
    definition,
    observation,
    evidence_context,
    values,
    client=None,
):
    status = observation["status"]
    node = status["current"]["node"]["graph_node_id"]
    checkpoint, _ = evidence_context
    slots = binding["nodes"][node].get("role_slots", [])
    facts, originals = handler_control_inputs(
        repository,
        assignment,
        observation,
        evidence_context,
        values,
        slots[0]["scope"] if slots else "coordinator",
    )
    if node in HANDLER_REVIEW_LEAVES:
        basis = handler_original(originals, "task-review-basis")
        return handler_review_leaf(
            repository,
            client,
            assignment,
            status,
            HANDLER_REVIEW_LEAVES[node],
            basis,
            checkpoint,
        )
    if node in {"task-verification-basis", "task-focused-check"}:
        # Verification can revisit after a correction. Use the exact original
        # selected for this checkpoint and keep the historical implement record.
        producer = (
            "task-correct"
            if (
                node == "task-focused-check"
                or ("task-correct", "candidate-state") in facts
            )
            else "task-implement"
        )
        rework = None
        if node == "task-verification-basis":
            active = next(handler_history(status, "current_trace_history", client), {})
            attempt = status["current"]["attempt"]["attempt_id"]
            if (
                active.get("attempt_id") != attempt
                or active.get("graph_node_id") != node
                or active.get("goal_revision") != status["goal_revision"]
                or active.get("lifecycle") != "active"
                or active.get("validity") != "valid"
            ):
                raise BundleError(
                    "not-established", "Current verification trace is unavailable"
                )
            latest = next(handler_history(status, "rework_history", client), {})
            if latest and (
                latest["trace_sequence"] >= active["trace_sequence"]
                or latest.get("target_attempt_id") == attempt
            ):
                if (
                    latest["trace_sequence"] != active["trace_sequence"]
                    or latest.get("target_attempt_id") != attempt
                    or latest.get("to_graph_node_id") != node
                ):
                    raise BundleError(
                        "source-drift",
                        "The rework and its actual verification attempt differ",
                    )
                rework = latest
        if rework:
            selected, applicability, original = handler_retained_candidate(
                repository,
                assignment,
                observation,
                evidence_context,
                rework,
                values,
                client,
            )
            producer = selected["source"]["placement"]
            if facts.get((producer, "candidate-state"), "candidate") != "candidate":
                raise BundleError(
                    "source-drift", "Live candidate contradicts retained correction"
                )
            state = "candidate"
        else:
            state = facts.get((producer, "candidate-state"))
            original = handler_original(originals, producer)
        handler_check_candidate_state(original, state)
        if state == "no-candidate":
            return {
                "status": "no-candidate",
                "candidate-state": state,
                "check-state": "not-designed-not-run",
                "producer": producer,
            }
        return {
            "status": "candidate-current",
            "candidate-state": state,
            "producer": producer,
            **(
                {
                    "target": selected["source"]["target"],
                    "retained_candidate": {
                        "original": selected,
                        "applicability": applicability,
                    },
                }
                if rework
                else {}
            ),
        }
    if node == "task-delivery":
        review_item = next(
            (
                row
                for row in values
                if row["placement"] == "task-ui-review"
                and row["item_id"] == "ui-review"
            ),
            None,
        )
        review_source = (
            original_for_item(assignment, checkpoint, status["session"], review_item)[
                "source"
            ]
            if review_item
            else None
        )
        return handler_ui_delivery(
            repository,
            assignment,
            observation,
            values,
            originals.get(("task-ui-basis", "ui-basis")),
            facts.get(("task-ui-basis", "ui-route")),
            originals.get(("task-ui-review", "ui-review")),
            review_source,
        )
    if node in {"task-ui-basis", "task-ui-route", "task-ui-review"}:
        if node == "task-ui-basis":
            interpretation = handler_original(originals, "task-verification-interpret")
            packet = handler_object(
                interpretation.get("conditional_ui"), "the exact UI basis"
            )
            if packet.get("target") != interpretation.get("target"):
                raise BundleError(
                    "source-drift", "UI basis target differs from current verification"
                )
            attempt = status["current"]["attempt"]["attempt_id"]
            prior = {
                row["attempt_id"]
                for row in values
                if row["placement"] == "task-verification-interpret"
            }
            validation_require(
                packet.get("basis_attempt") in {None, attempt, *prior},
                "the interpreted Task UI basis is for another native attempt",
            )
            return validation_ui_basis(
                repository,
                assignment,
                {**packet, "basis_attempt": attempt},
                attempt,
                namespace="task",
            )
        packet = handler_original(originals, "task-ui-basis", "ui-basis")
        if packet.get("route") != facts.get(("task-ui-basis", "ui-route")):
            raise BundleError(
                "source-drift", "UI route differs from its exact original basis"
            )
        if node == "task-ui-review" and packet["route"] != "review":
            raise BundleError("not-established", "Rendered review was not selected")
        return packet
    if node == "task-goal-basis":
        proposed = checkpoint.get("terminal_basis")
        if proposed is None:
            return None
        proposed = handler_object(proposed, "the exact proposed terminal basis")
        if (
            proposed.get("work") != work_identity(assignment)
            or proposed.get("goal_revision") != status["goal_revision"]
            or not known(proposed.get("target"))
        ):
            raise BundleError(
                "not-established",
                "The proposed terminal candidate or original work differs",
            )
        postcommit = originals.get(("task-postcommit", "verified-commit-reference"))
        if proposed.get("boundary") == "completed":
            if (
                facts.get(("task-postcommit", "postcommit-state")) != "applicable"
                or not handler_pass(
                    facts, "task-postcommit", "postcommit-basis-current"
                )
                or postcommit is None
                or postcommit != proposed.get("commit")
            ):
                raise BundleError(
                    "not-established",
                    "Completed basis needs the applicable postcommit readback",
                )
        elif proposed.get("boundary") == "stopped":
            direction = originals.get(
                ("task-stopped-basis", "stop-direction"), proposed.get("stop_direction")
            )
            handler_user_record(assignment, direction)
            retained = (
                postcommit
                if postcommit is not None
                else handler_retained_commit(repository, assignment, status, checkpoint)
            )
            if (
                direction.get("source") != "user"
                or direction.get("decision") != "stop"
                or direction.get("recorded_by") != "coordinator"
                or direction.get("work") != proposed["work"]
                or direction.get("target") != proposed["target"]
                or direction.get("goal_revision") != proposed["goal_revision"]
                or proposed.get("commit") != retained
            ):
                raise BundleError(
                    "authority-required",
                    "Stopped basis must preserve the actual direction and commit",
                )
        else:
            raise BundleError("not-established", "Unknown terminal basis boundary")
        return {"status": "verified", "basis": proposed}
    if node == "task-review-not-required":
        return squad_policy_action(
            repository,
            assignment,
            observation,
            evidence_context,
            values,
            client,
            handler_original(originals, "task-review-basis"),
            "task",
        )
    if node == "task-current-issues":
        basis = handler_original(originals, "task-review-basis")
        choice = facts["task-review-basis", "review-route"]
        route = assignment["authority"]["review"]["route"]
        if (
            packaged_epic(assignment, binding, "goal")
            and epic_entrypoint(assignment) == "epic-squad"
        ):
            if choice == "not-required":
                review = squad_policy_current(
                    repository,
                    assignment,
                    status,
                    client,
                    basis,
                    handler_original(
                        originals, "task-review-not-required", "policy-not-required"
                    ),
                    values,
                    originals,
                    "task",
                )
                return {
                    "status": "supported",
                    "review": review,
                    **{
                        key: value
                        for key, value in review.items()
                        if key not in {"candidate", "policy-not-required"}
                    },
                    "review-control-current": "pass",
                    "review-fidelity-current": "pass",
                    "finding-set-current": "pass",
                    "fresh-product-direction": "fail",
                    "correction-authority-current": "fail",
                    "issue-route": "accept",
                }
            review_route_selection(
                status,
                client,
                "task",
                {
                    "prior-applies": node,
                    **{kind: leaf for leaf, kind in HANDLER_REVIEW_LEAVES.items()},
                },
                values,
                option=choice,
            )
        path = "prior" if choice == "prior-applies" else "fresh"
        selected = (
            basis
            if path == "prior"
            else handler_original(originals, "task-review-findings")
        )
        if (
            route not in HANDLER_REVIEW_LEAVES.values()
            or path == "fresh"
            and choice != route
            or basis.get("review_scope", {}).get("goal_revision")
            != status["goal_revision"]
            or basis.get("review_scope", {}).get("work") != work_identity(assignment)
        ):
            raise BundleError(
                "incompatible", "Actual native review route or current work differs"
            )
        receipt = handler_object(
            selected.get("technical_review"), "the selected original technical review"
        )
        ledger = handler_operation(
            checkpoint, status, "review", receipt.get("operation"), historical=True
        )
        if (
            ledger.get("state") != "settled-verified"
            or handler_original_operation_result(repository, ledger, "technical_review")
            != receipt
        ):
            raise BundleError(
                "not-established",
                "Selected technical review lacks its matching settled original",
            )

        def confirmation(direction, exact, operation):
            if ledger.get("operation") != operation:
                raise BundleError(
                    "source-drift", "Historical confirmation operation differs"
                )
            return handler_confirmation(
                repository,
                client,
                assignment,
                status,
                ledger,
                direction,
                exact,
                checkpoint,
            )

        control = handler_review_facts(
            basis, selected, route, path, confirmation=confirmation
        )
        rows, clear = handler_findings(repository, assignment, selected, control)
        hardening = handler_low_handoff(repository, assignment, control, selected, rows)
        if hardening is not None:
            _, clear = handler_findings(
                repository, assignment, selected, control, hardening=hardening
            )
        hosted = handler_review_dispatch(
            assignment,
            status,
            definition,
            binding,
            control,
            {**selected, "review_scope": basis["review_scope"]},
            checkpoint,
            handler_original(originals, "task-delivery"),
            client=client,
        )
        if hosted["status"] != "supported":
            return hosted
        correction = selected.get("correction")
        can_correct = False
        fresh = False
        if isinstance(correction, dict) and rows and not clear:
            direction = correction.get("authority")
            scope = correction.get("scope")
            if (
                isinstance(scope, dict)
                and scope.get("work") == work_identity(assignment)
                and scope.get("target") == basis["review_scope"]["candidate"]
                and scope.get("goal_revision") == status["goal_revision"]
                and scope.get("findings_sha256")
                == control["receipt"]["findings_sha256"]
                and scope.get("paths") == basis["review_scope"]["permitted_delta"]
                and isinstance(direction, dict)
                and direction.get("scope") == scope
                and direction.get("consumed") is False
                and direction.get("decision") == "fix-and-review"
                and known(direction.get("reference"))
            ):
                fresh = direction.get("source") == "user"
                if fresh:
                    handler_user_record(assignment, direction)
                    if control["assessment-ordinal"] >= 4 and (
                        scope.get("route") != route
                        or scope.get("ordinal") != control["assessment-ordinal"] + 1
                        or scope.get("kind") != "remediation-confirmation"
                        or scope.get("mode") != "confirmation-only"
                        or not known(scope.get("corrected_target"))
                    ):
                        raise BundleError(
                            "authority-required",
                            "A later correction needs the exact unused next confirmation grant",
                        )
                can_correct = fresh or (
                    control["review-mode"] == "remediation-eligible"
                    and direction.get("source") == "epic-delegation"
                    and correction.get("whole_set_verified") is True
                )
        return {
            **hosted,
            "review": control,
            "findings": rows,
            "low_hardening": hardening,
            "review-control-current": "pass",
            "review-fidelity-current": "pass",
            "route-binding-result": "pass",
            "assessment-ordinal-continuity": "pass",
            "finding-set-current": "pass" if clear else "fail",
            "fresh-product-direction": "pass" if fresh else "fail",
            "correction-authority-current": "pass" if can_correct else "fail",
            "issue-route": "accept"
            if clear
            else "owned-correction"
            if can_correct
            else "blocked",
        }
    if node == "task-acceptance":
        if not handler_pass(
            facts,
            "task-current-issues",
            "review-control-current",
            "review-fidelity-current",
            "finding-set-current",
        ):
            raise BundleError(
                "not-established",
                "Acceptance requires verified current review and finding disposition",
            )
        proposed = checkpoint.get("commit_resolution")
        if proposed is None:
            return None
        proposed = handler_object(proposed, "the proposed exact resolution")
        mode = proposed.get("mode")
        verified = handler_commit_resolution(repository, assignment, proposed, mode)
        return {"status": "verified", "mode": mode, "approval": verified}
    if node in {"task-commit-decision", "task-commit", "task-postcommit"}:
        source = "task-commit" if node == "task-postcommit" else "task-acceptance"
        packet = handler_original(originals, source)
        mode = (
            "verified-existing"
            if node == "task-postcommit"
            else facts.get(("task-acceptance", "commit-resolution-mode"))
        )
        if node != "task-postcommit" and not handler_pass(
            facts,
            "task-acceptance",
            "acceptance-basis-current",
            "commit-resolution-current",
        ):
            raise BundleError(
                "authority-required",
                "Required current acceptance or commit check did not pass",
            )
        original_mode = mode
        approved_packet = packet
        if node == "task-commit":
            current = handler_operation(
                checkpoint, status, "commit", packet["grant"]["id"]
            )
            if current["state"] not in {"not-submitted", "settled-verified"} or (
                mode == "verified-existing" and current["state"] != "settled-verified"
            ):
                return {"status": "recover-original", "operation": current}
            if current["state"] == "settled-verified":
                packet = handler_original_operation_result(
                    repository, current, "commit_resolution"
                )
                if (
                    packet.get("acceptance") != approved_packet["acceptance"]
                    or packet.get("squad_commit") != approved_packet.get("squad_commit")
                    or packet.get("original_commit", {}).get("operation")
                    != current.get("operation")
                ):
                    raise BundleError(
                        "source-drift",
                        "Settled operation differs from its exact accepted commit",
                    )
                mode = "verified-existing"
            elif current.get("request") is not None:
                return {"status": "recover-original", "operation": current}
        verified = handler_commit_resolution(repository, assignment, packet, mode)
        if node != "task-postcommit":
            acceptance = verified["acceptance"]
            for name, value in {
                "acceptance-source": acceptance["source"],
                "accepted-target": acceptance["target"],
                "acceptance-authority": acceptance["authority"],
                "grant-kind": verified["grant"]["kind"],
                "grant-status": "verified-consumed"
                if original_mode == "verified-existing"
                else "unused-applicable",
                **{
                    f"{name.replace('_', '-')}-decision": body["decision"]
                    for name, body in packet["decisions"].items()
                },
            }.items():
                key = ("task-acceptance", name)
                if key not in facts or facts[key] != value:
                    raise BundleError(
                        "source-drift",
                        "Native acceptance choice and original resolution differ",
                    )
        return {
            "status": "verified",
            "mode": mode,
            "approval": verified,
            **(
                {
                    "verified-commit-reference": {
                        **verified["verified_commit"],
                        "snapshot": packet["snapshot"],
                    }
                }
                if mode == "verified-existing"
                else {}
            ),
        }
    if node == "task-review-basis":
        proposed = checkpoint.get("next_confirmation")
        if (
            proposed is not None
            and assignment["authority"]["review"]["route"] == "not-required"
        ):
            raise BundleError(
                "incompatible", "The policy route grants no review confirmation"
            )
        if proposed is None:
            return None
        proposed = handler_object(proposed, "the proposed next review")
        exact = handler_object(proposed.get("scope"), "exact next confirmation scope")
        if (
            exact.get("work") != work_identity(assignment)
            or exact.get("goal_revision") != status["goal_revision"]
            or exact.get("route") != assignment["authority"]["review"]["route"]
            or type(exact.get("ordinal")) is not int
            or exact["ordinal"] < 5
            or exact.get("kind") != "remediation-confirmation"
            or exact.get("mode") != "confirmation-only"
            or not known(exact.get("candidate"))
            or not digest_value(exact.get("finding_digest"))
            or not isinstance(exact.get("permitted_delta"), list)
            or not exact["permitted_delta"]
        ):
            raise BundleError("incompatible", "Next confirmation scope is not exact")
        reference = handler_review_authority(
            handler_user_record(assignment, proposed.get("authority")),
            exact,
            used=False,
        )
        return {
            "status": "unused-confirmation-verified",
            "authority": reference,
            "scope": exact,
        }
    if node in {
        "task-goal-proof-decision",
        "task-goal-commit-proof",
        "task-goal-outcome",
    }:
        basis = handler_original(
            originals, "task-goal-basis", "terminal-candidate-basis"
        )
        report = handler_original(
            originals, "task-goal-assessment", "evaluator-assessment"
        )
        proof_node = "task-goal-proof-decision"
        cleared = handler_pass(facts, proof_node, "root-proof-current")
        authority = None
        if node == proof_node:
            # Actual local user original can be recorded now. It only supports
            # the host's checked continuation, never a native self-guard.
            authority = checkpoint.get("root_user_authority")
        elif node == "task-goal-outcome":
            if not cleared:
                raise BundleError(
                    "not-established", "Current earlier root proof did not pass"
                )
            if (
                facts.get(("task-goal-assessment", "evaluator-goal-outcome"))
                != "achieved"
            ):
                kind = facts.get((proof_node, "disposition-kind"))
                if kind not in {"not-achieved", "superseded"} or not handler_pass(
                    facts, proof_node, "disposition-authority"
                ):
                    raise BundleError(
                        "authority-required",
                        "The actual settled CO disposition is not applicable",
                    )
                authority = handler_original(
                    originals,
                    proof_node,
                    (
                        "stop-authorization"
                        if kind == "not-achieved"
                        else "supersession-authorization"
                    ),
                )
                handler_user_record(assignment, authority)
        try:
            if authority is not None and node == proof_node:
                handler_user_record(assignment, authority)
            pins = tuple(
                recorded_artifact(facts[key])["sha256"]
                for key in (
                    ("task-goal-basis", "terminal-candidate-basis"),
                    ("task-goal-assessment", "evaluator-assessment"),
                )
            )
            verified = handler_assessment_boundary(
                assignment,
                observation,
                basis,
                report,
                facts,
                node,
                authority,
                artifact_pins=pins,
            )
        except BundleError as error:
            if node == proof_node:
                return {
                    "status": "boundary-conflict",
                    "option": "boundary-conflict",
                    "reason": str(error),
                    "retained_value_digests": [row["value_digest"] for row in values],
                }
            raise
        if (
            node == "task-goal-outcome"
            and verified["outcome"] != "achieved"
            and kind != verified["outcome"]
        ):
            raise BundleError(
                "incompatible",
                "Recorded disposition kind differs from the original projection",
            )
        if node == "task-goal-commit-proof" and not cleared:
            raise BundleError(
                "not-established", "Earlier root proof is no longer current"
            )
        if verified["preserved_commit"] is not None:
            commit = verified["preserved_commit"]
            snapshot = handler_object(
                commit.get("snapshot"), "the actual verified Git snapshot"
            )
            if (
                verified["outcome"] == "achieved"
                and snapshot.get("target") != basis["target"]
            ):
                raise BundleError(
                    "source-drift",
                    "Verified commit target differs from the terminal basis",
                )
            handler_candidate(
                repository,
                snapshot,
                commit.get("paths"),
                "verified-existing",
                historical=verified["outcome"] != "achieved",
            )
        if node == proof_node:
            return {
                **verified,
                "status": "verified",
                "option": "verify-achieved"
                if verified["outcome"] == "achieved"
                else "record-nonachievement",
            }
        if node == "task-goal-commit-proof" or verified["outcome"] == "achieved":
            if node == "task-goal-commit-proof":
                return {**verified, "status": "verified"}
            proof = handler_original(
                originals, "task-goal-commit-proof", "verified-commit-proof"
            )
            if any(
                proof.get(key) != verified[key]
                for key in ("basis_sha256", "report_sha256", "preserved_commit")
            ):
                raise BundleError(
                    "source-drift", "Retained commit-proof attachment differs"
                )
        return {
            **verified,
            **handler_root_retry(
                repository,
                client,
                observation,
                verified,
                checkpoint.get("native_record_original"),
            ),
        }
    return None


VALIDATION_ROOT = {
    "epic-goal-basis",
    "epic-goal-assessment",
    "epic-goal-proof-decision",
    "epic-goal-commit-proof",
    "epic-goal-outcome",
    "epic-completed",
    "epic-not-achieved",
    "epic-superseded",
}
VALIDATION_CORRECTION_ORIGINS = {
    "epic-issues-decision": ("owned-correction", "advance"),
    "epic-first-view-decision": ("owned-correction", "advance"),
    "epic-correction-decision": ("more-fix", "rework"),
}
VALIDATION_MANUAL_SOURCES = {"epic-goal-commit-proof", "epic-goal-outcome"}
VALIDATION_STOPS = {
    "epic-master-decision": ("grant-blocked", "epic-master-acceptance"),
    "epic-record-decision": ("blocked", "epic-record-check"),
    "epic-correction-decision": ("blocked", "epic-correction-basis"),
}
VALIDATION_REVIEW_LEAVES = {
    f"epic-review-{name}": route
    for name, route in {
        "mulgae": "mulgae",
        "herdr": "herdr",
        "subagent": "subagent-review",
        "waiver": "waived",
    }.items()
}


def validation_require(condition, description):
    if not condition:
        raise BundleError("not-established", f"Handler Validation: {description}")


def validation_boundary(status, client, before):
    """Select the last real still-valid parent of the terminal suffix."""
    lineage = handler_history(status, "current_trace_history", client)
    parent = next(
        (
            row
            for row in lineage
            if row["trace_sequence"] < before
            and row["graph_node_id"]
            in {"epic-postcommit-decision", "epic-stopped-basis"}
        ),
        None,
    )
    validation_require(
        parent is not None
        and parent["validity"] == "valid"
        and parent["lifecycle"] == "completed"
        and parent["goal_revision"] == status["goal_revision"],
        "the terminal suffix has no valid original parent",
    )
    if parent["graph_node_id"] == "epic-stopped-basis":
        return "stopped", parent
    choices = [
        row
        for row in handler_history(status, "decision_history", client)
        if row["attempt_id"] == parent["attempt_id"]
    ]
    validation_require(
        len(choices) == 1
        and choices[0]["graph_node_id"] == "epic-postcommit-decision"
        and choices[0]["option_id"] == "applicable"
        and choices[0]["effect"] == "advance"
        and choices[0]["target_graph_node_id"] == "epic-goal-basis"
        and choices[0]["goal_revision"] == status["goal_revision"],
        "the actual postcommit predecessor did not admit the completed basis",
    )
    original = [
        row
        for row in choices[0].get("references", [])
        if row.get("source_graph_node_id") == "epic-postcommit"
        and row.get("state") == "resolved"
    ]
    validation_require(
        len(original) == 1 and known(original[0].get("source_attempt_id")),
        "postcommit did not resolve its actual original producer",
    )
    parent = {**parent, "producer_attempt": original[0]["source_attempt_id"]}
    return "completed", parent


def validation_rework_request(repository, assignment, observation, record, trace):
    """Bind an exact host approval to the released rework request identity."""
    request = handler_pinned_body(repository, record.get("request"))
    approval = handler_pinned_body(repository, record.get("authority"))
    approved = assignment["authority"].get("validation_recoveries", [])
    status = observation["status"]
    session, source, attempt = native_frame(record["observation"])
    fields = ("session_id", "session_revision", "attempt_id")
    payload_fields = ("target_graph_node_id", "reason", "actor")
    validation_require(
        isinstance(approved, list)
        and approved.count(approval) == 1
        and approval.get("source") == "coordinator"
        and approval.get("decision") == "approved"
        and approval.get("work") == work_identity(assignment)
        and approval.get("candidate") == approved_work_target(assignment, "epic-goal")
        and known(approval.get("candidate"))
        and approval.get("request_sha256") == record["request"]["sha256"]
        and approval.get("procedure") == status["procedure"]
        and approval.get("goal_revision") == status["goal_revision"]
        and approval.get("source_node") == source["graph_node_id"]
        and approval.get("execution_settled") is True
        and approval.get("descendants_settled") is True
        and approval.get("earlier_proof_sha256")
        == sha256(canonical_json(record["observation"]["guidance"].get("readback")))
        and approval.get("defect")
        in {"earlier-proof-invalid", "earlier-proof-unavailable"}
        and session["lifecycle"] == "running"
        and session["id"] == status["session"]["id"]
        and record["observation"]["status"]["procedure"] == status["procedure"]
        and record["observation"]["status"]["goal_revision"] == status["goal_revision"]
        and source["graph_node_id"] in VALIDATION_MANUAL_SOURCES
        and request.get("session_id") == session["id"]
        and request.get("session_revision") == session["revision"]
        and request.get("attempt_id") == attempt["attempt_id"]
        and request.get("target_graph_node_id") == "epic-goal-basis"
        and known(request.get("reason"))
        and known(request.get("workspace_uuid"))
        and known(request.get("idempotency_key"))
        and "epic-goal-basis"
        in record["observation"]["guidance"].get("allowed_manual_rework_targets", [])
        and "session.rework"
        in record["observation"]["guidance"].get("allowed_actions", []),
        "manual recovery lacks its earlier exact CO approval and actual affordance",
    )
    validation_require(
        record.get("with_observation", False) is False
        and "return_observation" not in request
        and request.get("with_observation", False) is False
        and "--with-observation" not in request.get("argv", []),
        "manual recovery requires the bare rework response",
    )
    source_attempts = [
        row for row in trace if row["attempt_id"] == attempt["attempt_id"]
    ]
    validation_require(
        len(source_attempts) == 1
        and source_attempts[0]["graph_node_id"] == source["graph_node_id"]
        and source_attempts[0]["goal_revision"] == status["goal_revision"],
        "manual recovery original source is absent from the same native trace",
    )
    return (
        request,
        source_attempts[0],
        sha256(
            canonical_json(
                {
                    "protocol_major": 1,
                    "command": "session.rework",
                    "workspace_id": request["workspace_uuid"],
                    "preconditions": {key: request[key] for key in fields},
                    "payload": {key: request.get(key) for key in payload_fields},
                }
            )
        ),
    )


def validation_native_proof_defect(
    repository,
    assignment,
    record,
    source,
    *,
    historical,
    live=None,
    context=None,
    client=None,
):
    """Re-establish the earlier defect from native immutable evidence, never from a CO claim."""
    frame = record["observation"]
    guidance = frame["guidance"]
    basis, assessment, proof = (
        "epic-goal-basis",
        "epic-goal-assessment",
        "epic-goal-proof-decision",
    )
    required = {
        basis: {"completion-boundary", "terminal-candidate-basis"},
        assessment: {
            "evaluator-assessment",
            "goal-outcome",
            "native-criterion-projection",
            "boundary-authority-current",
            "evaluator-applicability",
        },
        proof: {"root-proof-current"},
    }
    names = {
        "source_graph_node_id",
        "source_attempt_id",
        "source_attempt_number",
        "items_digest",
    }
    snapshots = guidance.get("readback")
    validation_require(
        isinstance(snapshots, list)
        and not guidance.get("readback_items_truncated", False),
        "the earlier bounded native proof snapshot is incomplete",
    )
    if historical:
        stale = source.get("references")
        validation_require(
            isinstance(stale, list)
            and [{key: row.get(key) for key in names} for row in stale]
            == [{key: row.get(key) for key in names} for row in snapshots],
            "the earlier proof snapshot does not match the stale native references",
        )
    by_placement = {row["source_graph_node_id"]: row for row in snapshots}
    validation_require(
        len(by_placement) == len(snapshots), "earlier proof selection is ambiguous"
    )
    snapshots = by_placement
    capture = record.get("proof_items")
    full = handler_pinned_body(repository, capture) if capture is not None else {}
    by_source = {}
    for placement, row in snapshots.items():
        if placement not in full:
            continue
        items = full[placement]
        validation_require(
            isinstance(items, list)
            and all(exact_fields(item, {"item_id", "type", "value"}) for item in items)
            and len({item["item_id"] for item in items}) == len(items)
            and sha256(
                canonical_json(
                    [
                        {
                            "id": item["item_id"],
                            "value": native_recorded_value(item["type"], item["value"]),
                        }
                        for item in items
                    ]
                )
            )
            == row.get("items_digest"),
            "earlier proof items differ from the native digest",
        )
        by_source[placement] = {item["item_id"]: item["value"] for item in items}
    if (
        source["graph_node_id"] == "epic-goal-outcome"
        and by_source.get(assessment, {}).get("goal-outcome") == "achieved"
    ):
        required["epic-goal-commit-proof"] = {"verified-commit-proof"}
    actual = lambda place, item: by_source.get(place, {}).get(item)
    for placement, fields in required.items():
        row = snapshots.get(placement)
        if row is None or not known(row.get("source_attempt_id")):
            return "earlier-proof-unavailable"
        if placement in by_source and not fields <= by_source[placement].keys():
            return "earlier-proof-unavailable"
    packet_pin = recorded_artifact(actual(assessment, "original-evidence"))
    reuse = None
    if packet_pin is not None:
        try:
            packet = handler_pinned_body(repository, packet_pin)
        except BundleError:
            return None
        if packet.get("schema") == FINAL_REUSE_SCHEMA:
            if context is None or live is None or client is None:
                return None
            values = [
                {
                    "placement": placement,
                    "attempt_id": snapshots[placement]["source_attempt_id"],
                    "item_id": name,
                    "value": value,
                    "value_digest": native_value_digest(
                        next(
                            item["type"]
                            for item in full[placement]
                            if item["item_id"] == name
                        ),
                        value,
                    ),
                }
                for placement, items in by_source.items()
                for name, value in items.items()
            ]
            basis_pin = recorded_artifact(actual(basis, "terminal-candidate-basis"))
            try:
                # The new Action may have selected a different original after rework.
                selection = handler_pinned_body(repository, record.get("final_reuse"))
                basis_body = handler_pinned_body(repository, basis_pin)
                reuse = validation_final_reuse(
                    repository,
                    assignment,
                    frame,
                    live["status"],
                    context,
                    client,
                    basis_body,
                    basis_pin,
                    selection,
                    values,
                    recorded=True,
                )
            except ValidationReuseMismatch:
                return "earlier-proof-invalid"
            except BundleError:
                # Absent or unauthenticated records cannot establish a historical defect.
                return None
    if any(
        isinstance(value, dict) and value.get("outcome") in {"fail", "inconclusive"}
        for value in (
            actual(proof, "root-proof-current"),
            actual(assessment, "native-criterion-projection"),
            actual(assessment, "boundary-authority-current"),
            actual(assessment, "evaluator-applicability"),
        )
    ):
        return "earlier-proof-invalid"
    if (
        actual(basis, "completion-boundary") == "stopped"
        and actual(assessment, "goal-outcome") == "achieved"
    ):
        return "earlier-proof-invalid"
    basis_pin = recorded_artifact(actual(basis, "terminal-candidate-basis"))
    report_pin = recorded_artifact(actual(assessment, "evaluator-assessment"))
    authority_pin = recorded_artifact(actual(proof, "disposition-authority-reference"))
    companion_required = "epic-goal-commit-proof" in required
    attachment_pin = recorded_artifact(
        actual("epic-goal-commit-proof", "verified-commit-proof")
    )
    if not basis_pin or not report_pin or (companion_required and not attachment_pin):
        return None
    try:
        basis_body = handler_pinned_body(repository, basis_pin)
        report = (
            handler_pinned_body(repository, report_pin)
            if reuse is None
            else reuse["original_report"]
        )
        attachment = (
            handler_pinned_body(repository, attachment_pin)
            if companion_required
            else None
        )
        authority = (
            handler_pinned_body(repository, authority_pin) if authority_pin else None
        )
    except BundleError:
        # A file disappearing after the native transition proves no historical defect.
        return None
    facts = {
        (node, item): value
        for node, fields in by_source.items()
        for item, value in fields.items()
    }
    try:
        validation_require(
            basis_body.get("target") == approved_work_target(assignment, "epic-goal"),
            "the native earlier proof belongs to a different candidate",
        )
        verified = validation_projection(
            assignment,
            frame,
            basis_body,
            report,
            facts,
            "epic-goal-proof-decision",
            (basis_pin["sha256"], report_pin["sha256"]),
            authority,
            reuse=reuse,
        )
        if companion_required:
            validation_commit_attachment(attachment, verified)
    except BundleError:
        return "earlier-proof-invalid"
    return None


def validation_rework_fence(repository, assignment, observation, context, client):
    """Detect native bypass before exposing any operation and settle the original rework."""
    checkpoint, _ = context
    status = observation["status"]
    if status["session"]["lifecycle"] == "prepared" and status["goal_revision"] is None:
        validation_require(
            not checkpoint.get("validation_recoveries"),
            "prepared session cannot recover proof",
        )
        return None
    validation_require(
        status["goal_revision"] == 1,
        "native goal revision is outside the approved scope",
    )
    reworks = list(handler_history(status, "rework_history", client))
    manual = [
        row for row in reworks if row.get("kind") == "manual" or row.get("reactivated")
    ]
    recovery = checkpoint.get("validation_recoveries", [])
    if not manual and not recovery:
        return None
    validation_require(
        isinstance(recovery, list), "manual recovery ledger is malformed"
    )
    trace = [
        row
        for window in ("current_trace_history", "stale_attempt_history")
        for row in handler_history(status, window, client)
    ]
    verified = set()
    pending = None
    for record in recovery:
        request, source, digest = validation_rework_request(
            repository, assignment, observation, record, trace
        )
        approval = handler_pinned_body(repository, record["authority"])
        key, workspace = request["idempotency_key"], request["workspace_uuid"]
        lookup = client.read(
            [
                "outcome",
                "lookup",
                "--idempotency-key",
                key,
                "--if-workspace-uuid",
                workspace,
            ],
            "outcome.lookup",
            {"podway.outcome-lookup-result/v1"},
        )
        validation_require(
            lookup.get("idempotency_key") == key,
            "manual recovery lookup changed its key",
        )
        if lookup.get("found") is not True:
            validation_require(
                pending is None
                and same_evidence_readback(observation, record["observation"])
                and record.get("state") in {"not-submitted", "pending", "uncertain"},
                "unsettled manual recovery cannot advance a different native frame",
            )
            original_bases = [
                row
                for row in trace
                if row["graph_node_id"] == "epic-goal-basis"
                and row["validity"] == "valid"
                and row["trace_sequence"] < source["trace_sequence"]
            ]
            validation_require(
                bool(original_bases), "manual target was not visited on this trace"
            )
            validation_boundary(
                status, client, max(row["trace_sequence"] for row in original_bases)
            )
            validation_require(
                validation_native_proof_defect(
                    repository,
                    assignment,
                    record,
                    source,
                    historical=False,
                    live=observation,
                    context=context,
                    client=client,
                )
                == approval["defect"],
                "the current earlier proof defect is not established",
            )
            pending = {
                "status": "manual-rework-ready"
                if record["state"] == "not-submitted"
                else "recover-original",
                "request": request,
                "request_digest": digest,
            }
            continue
        entry = lookup.get("outcome") or {}
        response = entry.get("response") or {}
        receipt = handler_native_receipt(response, wrapped=False)
        fresh = client.health()
        validation_require(
            validation_rework_readback(fresh, observation),
            "manual recovery requires fresh matching native observation",
        )
        transaction = response.get("session", {})
        validation_require(
            entry.get("scope") == "session"
            and entry.get("request_digest") == digest
            and response.get("schema") == "podway.output/v4"
            and response.get("command") == "session.rework"
            and response.get("workspace", {}).get("uuid") == workspace
            and transaction.get("id") == request["session_id"]
            and transaction.get("revision_before") == request["session_revision"]
            and transaction.get("revision_after")
            == request["session_revision"] + 1
            <= status["session"]["revision"]
            and receipt is not None
            and receipt.get("schema") == "podway.rework-result/v2"
            and receipt.get("revision") == transaction["revision_after"]
            and receipt.get("reactivated") is False
            and receipt.get("reason") == request["reason"]
            and receipt.get("to_graph_node_id") == "epic-goal-basis"
            and receipt.get("from_graph_node_id") == source["graph_node_id"],
            "manual recovery does not match its settled released native receipt",
        )
        target = receipt.get("target_attempt_id")
        matching = [row for row in manual if row.get("target_attempt_id") == target]
        targets = [row for row in trace if row["attempt_id"] == target]
        validation_require(
            target not in verified
            and len(matching) == len(targets) == 1
            and matching[0].get("kind") == "manual"
            and matching[0].get("reactivated") is False
            and matching[0]["from_graph_node_id"] == source["graph_node_id"]
            and matching[0]["to_graph_node_id"]
            == targets[0]["graph_node_id"]
            == "epic-goal-basis"
            and matching[0]["trace_sequence"]
            == targets[0]["trace_sequence"]
            == source["trace_sequence"] + 1
            and targets[0]["goal_revision"] == status["goal_revision"],
            "manual recovery cannot be correlated to one native transition",
        )
        validation_boundary(status, client, targets[0]["trace_sequence"])
        validation_require(
            source["validity"] == "stale"
            and validation_native_proof_defect(
                repository,
                assignment,
                record,
                source,
                historical=True,
                live=observation,
                context=context,
                client=client,
            )
            == approval["defect"],
            "the settled rework has no verified earlier proof defect",
        )
        verified.add(target)
    validation_require(
        len(verified) == len(manual),
        "direct native rework or reactivation is not authorized",
    )
    return pending


def validation_rework_readback(fresh, observed):
    if fresh is None:
        return False
    status = observed["status"]
    if status["session"]["lifecycle"] == "running":
        return same_evidence_readback(fresh, observed)
    readback = fresh.get("status") or {}
    return (
        status["session"]["lifecycle"] in {"completed", "cancelled"}
        and all(
            key in readback and readback[key] == status.get(key)
            for key in ("session", "procedure", "goal_revision")
        )
        and "current" in status
        and status["current"] is None
        and "current" in readback
        and readback["current"] is None
        and "guidance" in observed
        and observed["guidance"] is None
        and "guidance" in fresh
        and fresh["guidance"] is None
    )


def validation_closeout(
    repository, assignment, packet, *, applied=False, existing=False, repair=False
):
    """Verify the original exclusive A4 zero-effect or exact record-commit lane."""
    packet = handler_object(packet, "the original Validation closeout evidence")
    proposal = handler_object(packet.get("proposal"), "the exact closeout proposal")
    if proposal.get("shared_original_assignment") is not None:
        validation_shared_assignment(repository, proposal["shared_original_assignment"])
    snapshot = handler_object(packet.get("snapshot"), "the exact closeout candidate")
    acceptance = handler_user_record(assignment, packet.get("acceptance"))
    proposal_digest = sha256(canonical_json(proposal))
    lane = proposal.get("closeout-effect")
    active_grant = packet.get("grant")
    scope = proposal.get("paths")
    validation_require(
        acceptance.get("source") == "user"
        and acceptance.get("decision") == "accepted"
        and approval_target(acceptance, assignment, snapshot["target"], proposal_digest)
        and snapshot.get("target") == approved_work_target(assignment, "epic-closeout")
        and proposal.get("target") == snapshot["target"]
        and proposal.get("base") == snapshot.get("base")
        and isinstance(scope, list)
        and isinstance(snapshot.get("changes"), dict)
        and proposal.get("changes") == snapshot["changes"]
        and set(scope) == snapshot["changes"].keys()
        and lane in {"records-due", "no-change"},
        "actual Master acceptance differs from the current proposal or selected target",
    )
    if lane == "no-change":
        validation_require(
            not scope
            and active_grant is None
            and proposal.get("due_records") == []
            and proposal.get("pending_effects") == []
            and not existing,
            "clean no-change has an outstanding record, grant or effect",
        )
        handler_candidate(repository, snapshot, [], "new-commit")
        head = snapshot["base"]
        validation_require(
            packet.get("retained_commit") == head
            and packet.get("retained_tree")
            == handler_git(repository, "rev-parse", head + "^{tree}").decode().strip(),
            "clean no-change lacks exact retained integration",
        )
        return {"mode": "no-change", "proposal_sha256": proposal_digest}
    grant = handler_object(active_grant, "the exact conditional closeout grant")
    approved = assignment["authority"].get("commit_grants", [])
    validation_require(
        bool(scope)
        and isinstance(approved, list)
        and approved.count(grant) == 1
        and grant.get("kind") == "conditional-closeout"
        and grant.get("target") == snapshot["target"]
        and grant.get("paths") == scope
        and grant.get("consumed") is existing
        and grant.get("epic") == assignment["work"]["epic"]
        and grant.get("owner") == assignment["work"]["workflow_owner"]
        and known(grant.get("id")),
        "no current original exact conditional closeout grant",
    )
    if applied or existing:
        handler_candidate(
            repository,
            snapshot,
            scope,
            "verified-existing" if existing else "new-commit",
        )
    elif repair:
        status = handler_git(
            repository,
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
            "--no-renames",
        )
        validation_require(
            handler_git(repository, "rev-parse", "HEAD").decode().strip()
            == snapshot["base"]
            and all(
                canonical_path(path) and not Path(path).is_absolute() for path in scope
            )
            and {os.fsdecode(row[3:]) for row in status.split(b"\0") if row}
            <= set(scope),
            "record repair differs from the accepted path scope",
        )
        for path in scope:
            change = snapshot["changes"][path]
            actual = (
                handler_tree_identity(repository, path),
                handler_file_mode(repository, path, None),
            )
            validation_require(
                actual
                in {
                    (change["before"], change["before_mode"]),
                    (change["after"], change["after_mode"]),
                },
                f"record repair finds a third postimage for {path}",
            )
    else:
        validation_require(
            all(canonical_path(path) and not Path(path).is_absolute() for path in scope)
            and handler_git(repository, "rev-parse", "HEAD").decode().strip()
            == snapshot["base"]
            and not handler_git(
                repository, "status", "--porcelain=v1", "-z", "--untracked-files=all"
            )
            and all(
                handler_tree_identity(repository, path)
                == snapshot["changes"][path]["before"]
                and handler_file_mode(repository, path, None)
                == snapshot["changes"][path]["before_mode"]
                for path in scope
            ),
            "unapplied record proposal differs from the exact original bytes",
        )
    return {
        "mode": "verified-existing" if existing else "new-commit",
        "grant": grant,
        "proposal_sha256": proposal_digest,
    }


def validation_closeout_selection(
    repository, facts, source, packet, *, grant_capture=False
):
    proposal, grant = packet["proposal"], packet.get("grant")
    kind = "none" if grant is None else "conditional-closeout"
    state = "not-due" if grant is None else "unused-applicable"
    expected = {
        "closeout-effect": proposal["closeout-effect"],
        "grant-kind": kind,
        "grant-status": state,
    }
    validation_require(
        all(
            facts.get((source, name), value) == value
            for name, value in expected.items()
        ),
        "the native mode or grant choice differs from the exact original closeout lane",
    )
    if grant_capture:
        reference = facts.get((source, "grant-reference"))
        validation_require(
            reference is None
            if grant is None
            else handler_pinned_body(repository, recorded_artifact(reference)) == grant,
            "native grant reference differs from the exact original closeout grant",
        )


def approval_target(record, assignment, target, digest):
    return (
        known(target)
        and record.get("work") == work_identity(assignment)
        and record.get("target") == target
        and record.get("proposal_sha256") == digest
    )


def validation_shared_assignment(repository, shared):
    validation_require(
        exact_fields(shared, {"task_goal", "epic_closeout"})
        and shared["task_goal"] == shared["epic_closeout"],
        "the dependent assessments do not use one exact original assignment",
    )
    handler_pinned_body(repository, shared["task_goal"])


def validation_correction_commit(
    repository,
    assignment,
    status,
    checkpoint,
    packet,
    *,
    verify_only=False,
    existing=False,
    historical_attempt=None,
):
    grant = handler_object(packet.get("grant"), "the distinct correction grant")
    snapshot = handler_object(packet.get("snapshot"), "the exact correction candidate")
    acceptance = handler_object(
        packet.get("acceptance"), "the delegated correction acceptance"
    )
    approvals = assignment["authority"].get("correction_acceptances", [])
    grants = assignment["authority"].get("commit_grants", [])

    def grant_identity(body):
        return {
            key: value
            for key, value in body.items()
            if key not in {"consumed", "consumed_by"}
        }

    current = (
        [
            row
            for row in grants
            if isinstance(row, dict) and row.get("id") == grant.get("id")
        ]
        if isinstance(grants, list)
        else []
    )
    validation_require(
        len(current) == 1 and grant_identity(current[0]) == grant_identity(grant),
        "current correction grant differs from the immutable approval",
    )
    current_grant = current[0]
    group = handler_object(
        packet.get("group_result"), "the current scoped independent group result"
    )
    target = (
        group.get("candidate")
        if historical_attempt is not None
        else approved_work_target(assignment, "affected-epic")
    )
    validation_require(
        (historical_attempt is None or (existing and not verify_only))
        and isinstance(approvals, list)
        and approvals.count(acceptance) == 1
        and acceptance.get("source") == "epic-delegation"
        and acceptance.get("work") == work_identity(assignment)
        and acceptance.get("target")
        == grant.get("target")
        == snapshot.get("target")
        == group.get("candidate")
        == target
        and known(target)
        and acceptance.get("group_result_sha256") == sha256(canonical_json(group))
        and acceptance.get("change_sha256")
        == sha256(canonical_json(snapshot.get("changes")))
        and grant.get("kind") == "correction"
        and grant.get("epic") == assignment["work"]["epic"]
        and grant.get("owner") == assignment["work"]["workflow_owner"]
        and isinstance(grant.get("paths"), list)
        and bool(grant["paths"])
        and known(grant.get("id"))
        and group.get("outcome") == "pass"
        and group.get("work") == work_identity(assignment)
        and isinstance(group.get("due_checks"), list)
        and all(
            isinstance(row, dict) and row.get("outcome") == "pass"
            for row in group["due_checks"]
        ),
        "distinct correction grant, actual delegated acceptance and independent passing group differ",
    )
    if verify_only:
        validation_require(
            grant == current_grant and grant.get("consumed") is False,
            "correction grant was already consumed",
        )
        handler_candidate(repository, snapshot, grant["paths"], "new-commit")
        return {"status": "checked-group-acceptance"}
    operation = handler_operation(
        checkpoint, status, "commit", grant["id"], historical=existing
    )
    if historical_attempt is not None:
        validation_require(
            operation.get("placement") == "epic-correction-commit"
            and operation.get("attempt_id") == historical_attempt,
            "the restored original commit operation belongs to another attempt",
        )
    if operation["state"] == "settled-verified":
        original = handler_original_operation_result(
            repository, operation, "commit_resolution"
        )
        receipt = handler_object(
            original.get("original_commit"), "the correction commit receipt"
        )
        validation_require(
            original.get("proposal") == packet.get("proposal")
            and original.get("acceptance") == acceptance
            and original.get("group_result") == group
            and original.get("squad_commit") == packet.get("squad_commit")
            and original.get("grant") == current_grant
            and current_grant.get("consumed") is True
            and current_grant.get("consumed_by")
            == operation.get("operation")
            == receipt.get("operation")
            and known(receipt.get("operation"))
            and receipt.get("effect_verified") is True,
            "correction grant did not settle this original operation",
        )
        original_snapshot = handler_object(
            original.get("snapshot"), "the correction post-hook snapshot"
        )
        _, commit = handler_candidate(
            repository,
            original_snapshot,
            grant["paths"],
            "verified-existing",
            historical=historical_attempt is not None,
        )
        validation_require(
            receipt.get("commit") == commit == original_snapshot.get("commit")
            and receipt.get("parent") == original_snapshot.get("base")
            and receipt.get("tree") == original_snapshot.get("tree")
            and receipt.get("paths") == grant["paths"]
            and receipt.get("acceptance_sha256") == sha256(canonical_json(acceptance))
            and receipt.get("grant") == grant["id"]
            and original_snapshot.get("target") == target
            and all(
                original_snapshot.get(key) == snapshot.get(key)
                for key in ("target", "base", "changes")
            ),
            "correction post-hook commit changed",
        )
        if epic_entrypoint(assignment) == "epic-squad":
            squad_commit_approval(
                repository, assignment, original, grant["paths"], existing=True
            )
            handler_member_git_identity(
                repository,
                receipt,
                assignment["work"],
                assignment["work"].get("task") or "none",
            )
        return {
            "status": "verified-existing",
            "mode": "verified-existing",
            "original": receipt,
        }
    if (
        existing
        or operation["state"] != "not-submitted"
        or operation.get("request") is not None
    ):
        return {"status": "recover-original", "operation": operation}
    validation_require(
        grant == current_grant and grant.get("consumed") is False,
        "consumed correction grant cannot expose another commit",
    )
    handler_candidate(repository, snapshot, grant["paths"], "new-commit")
    result = {"status": "new-commit", "mode": "new-commit", "grant": grant}
    if epic_entrypoint(assignment) == "epic-squad":
        result["approval"] = squad_commit_approval(
            repository, assignment, packet, grant["paths"]
        )
    return result


def validation_group_scope(repository, assignment, focused, pin):
    group = handler_object(
        focused.get("correction_group"), "the original focused group scope"
    )
    plan = handler_object(focused.get("check_plan"), "the original focused check plan")
    pins = handler_object(
        focused.get("receipts"), "the original focused check receipts"
    )
    receipts = validation_due_checks(
        repository, assignment, plan, results=pins, scope="affected-epic"
    )
    due = group.get("due_checks")
    validation_require(
        group.get("target") == approved_work_target(assignment, "affected-epic")
        and known(group.get("scope"))
        and isinstance(due, list)
        and bool(due)
        and all(isinstance(row, dict) and known(row.get("id")) for row in due),
        "the original focused correction has no exact due-check scope",
    )
    outcomes = {row["id"]: row.get("outcome") for row in due}
    validation_require(
        len(outcomes) == len(due)
        and outcomes.keys() == pins.keys()
        and all(
            outcomes[row["id"]] in {"pass", "fail", "inconclusive"}
            and (outcomes[row["id"]] == "pass") == (row["exit"] == 0)
            for row in receipts
        ),
        "focused due checks differ from the original passing or negative receipts",
    )
    return {
        **group,
        "check_evidence": {
            "focused_original": pin,
            "check_plan_sha256": sha256(canonical_json(plan)),
            "receipts": pins,
        },
    }


def validation_assessed_group(repository, assignment, observation, context, client):
    source = "epic-correction-assessment"
    report, facts, report_pin = validation_latest_assessment(
        repository,
        assignment,
        observation,
        context,
        client,
        source,
        item="evaluator-assessment",
        with_pin=True,
    )
    checked, _, pin = validation_latest_assessment(
        repository,
        assignment,
        observation,
        context,
        client,
        "epic-focused-check",
        item="original-evidence",
        with_pin=True,
    )
    issued = validation_group_scope(repository, assignment, checked, pin)
    original = validation_scoped_original(
        context[0],
        source,
        observation["status"]["session"]["id"],
        work_identity(assignment),
        report_pin,
        item_id="evaluator-assessment",
    )
    brief = complete_original_assignment(original, report)
    group = handler_object(
        report.get("group_result"), "the exact independent EE group result"
    )
    check = handler_object(
        facts.get((source, "evaluator-group-result")), "the typed scoped group result"
    )
    outcome = group.get("outcome")
    validation_require(
        brief["target"].get("correction_group")
        == report["target"].get("correction_group")
        == issued
        and group.get("scope") == issued["scope"]
        and group.get("candidate") == issued["target"]
        and group.get("work") == work_identity(assignment)
        and outcome == check.get("outcome")
        and outcome in {"pass", "fail", "inconclusive"}
        and group.get("check_evidence") == issued["check_evidence"]
        and group.get("due_checks") == issued["due_checks"]
        and (
            outcome != "pass"
            or all(row["outcome"] == "pass" for row in issued["due_checks"])
        ),
        "the independent correction group differs from the exact issued check plan or receipts",
    )
    return group


def validation_group_original(
    repository, assignment, observation, context, client, packet
):
    group = validation_assessed_group(
        repository, assignment, observation, context, client
    )
    validation_require(
        packet.get("group_result") == group and group["outcome"] == "pass",
        "the accepted correction substituted its independent scoped passing result",
    )


def validation_stop_cause(node, facts, option, cause, reason):
    stop, source = VALIDATION_STOPS[node]
    value = lambda item: facts.get((source, item))
    matches = {
        "declined": value("master-state") == "declined",
        "record-blocked": value("record-state") == "blocked",
        "correction-blocked": value("group-state") == "blocked",
        "no-candidate": value("candidate-state") == "no-candidate",
        "assessment-unavailable": value("assessment-state") == "unavailable",
        "grant-blocked": value("grant-status") == "blocked"
        and value("grant-kind") != "none",
        "no-grant": value("grant-kind") == "none"
        and value("grant-status") != "not-due"
        and (
            value("closeout-effect") == "records-due"
            or value("group-state") == "accepted"
        ),
    }
    check = {
        "epic-master-decision": "accepted-closeout-readiness",
        "epic-record-decision": "current-closeout-readiness",
        "epic-correction-decision": "epic-correction-group-current",
    }[node]
    failure = value(check)
    matches["proof-blocked"] = isinstance(failure, dict) and failure.get("outcome") in {
        "fail",
        "inconclusive",
    }
    validation_require(
        known(reason)
        and (
            (option != stop and cause == "not-applicable")
            or (option == stop and matches.get(cause) is True)
        ),
        "the typed stop cause does not substantiate the exact Decision",
    )
    return cause


def validation_decline(assignment, original):
    proposal = handler_object(
        original.get("proposal"), "the actual declined closeout proposal"
    )
    direction = handler_user_record(assignment, original.get("acceptance"))
    validation_require(
        direction.get("source") == "user"
        and direction.get("decision") == "declined"
        and approval_target(
            direction,
            assignment,
            proposal.get("target"),
            sha256(canonical_json(proposal)),
        ),
        "the stop has no actual scoped Master decline",
    )


def validation_stop_original(
    repository,
    assignment,
    observation,
    context,
    client,
    node,
    cause,
    original,
    *,
    before,
):
    """Reject a primitive stop token that contradicts its attributed producer."""
    if cause == "declined":
        validation_decline(assignment, original)
        return
    if (
        cause in {"grant-blocked", "no-grant", "proof-blocked", "record-blocked"}
        and node != "epic-correction-decision"
    ):
        proposal = handler_object(
            original.get("proposal"), "the original blocked closeout proposal"
        )
        if cause in {"grant-blocked", "no-grant"}:
            validation_require(
                proposal.get("closeout-effect") == "records-due"
                and bool(proposal.get("paths")),
                "a clean no-change lane has no grant deficiency",
            )
            grant = original.get("grant")
            active = assignment["authority"].get("commit_grants", [])
            validation_require(
                (grant is None)
                if cause == "no-grant"
                else isinstance(grant, dict)
                and (grant not in active or grant.get("consumed") is not False),
                "the original grant does not establish the selected stop",
            )
        else:
            try:
                validation_closeout(
                    repository,
                    assignment,
                    original,
                    applied=node == "epic-record-decision",
                )
            except BundleError:
                return
            raise BundleError(
                "not-established",
                "The original already establishes current closeout readiness",
            )
        return
    if cause == "no-candidate":
        failure = handler_object(
            original.get("original_failure"), "the actual correction candidate absence"
        )
        handler_check_candidate_state(failure, "no-candidate")
        validation_require(
            all(
                failure.get("settlement", {}).get(key) is True
                for key in ("execution_settled", "descendants_settled")
            ),
            "candidate absence does not have settled original work",
        )
    elif cause == "assessment-unavailable":
        status = handler_object(
            original.get("assessment"), "the original assessment availability"
        )
        source = "epic-correction-assessment"
        produced, facts = validation_latest_assessment(
            repository,
            assignment,
            observation,
            context,
            client,
            source,
            item="original-evidence",
            before=before,
        )
        validation_require(
            status.get("state")
            == facts.get((source, "assessment-state"))
            == "unavailable"
            and known(status.get("reason"))
            and status.get("report") is None
            and produced.get("assessment") == status
            and facts.get((source, "candidate-state")) in {"candidate", "no-candidate"}
            and (source, "evaluator-assessment") not in facts
            and (source, "evaluator-group-result") not in facts,
            "assessment unavailability contradicts the actual correction assessment",
        )
    elif node == "epic-correction-decision":
        if cause in {"grant-blocked", "no-grant"}:
            grant = original.get("grant")
            validation_require(
                grant is None
                if cause == "no-grant"
                else isinstance(grant, dict)
                and (
                    grant not in assignment["authority"].get("commit_grants", [])
                    or grant.get("consumed") is not False
                ),
                "the original correction grant does not substantiate the stop",
            )
        else:
            blocked = handler_object(
                original.get("group_result"),
                "the original non-passing correction group",
            )
            validation_require(
                blocked.get("outcome") in {"fail", "inconclusive"}
                and known(blocked.get("reason")),
                "a passing group cannot substantiate the selected stop",
            )


def validation_reopen(assignment, status, packet):
    reopen = handler_object(packet, "the actual Task reopen authority")
    authority = assignment["authority"].get("task_reopen", [])
    grant = handler_object(
        reopen.get("grant"), "the separately authorized Task continuation"
    )
    invalidation = handler_object(
        reopen.get("invalidation"), "the actual Task completion invalidation"
    )
    approvals = assignment["authority"].get("task_reopen_grants", [])
    validation_require(
        isinstance(authority, list)
        and authority.count(reopen) == 1
        and reopen.get("work") == work_identity(assignment)
        and reopen.get("goal_revision") == status["goal_revision"]
        and reopen.get("target") == approved_work_target(assignment, "epic-closeout")
        and invalidation.get("decision") == "task-completion-invalidated"
        and known(invalidation.get("reference"))
        and known(invalidation.get("task"))
        and isinstance(approvals, list)
        and approvals.count(grant) == 1
        and grant.get("kind") == "task-reopen"
        and grant.get("task") == invalidation["task"]
        and grant.get("invalidation") == invalidation["reference"]
        and grant.get("consumed") is False
        and known(grant.get("id")),
        "Task reopen lacks actual invalidation or distinct continuation authority",
    )
    return reopen


def validation_native_mutation(
    repository, client, status, original, command, fences, payload, *, pending=False
):
    request = handler_pinned_body(repository, original.get("request"))
    workspace, key = request.get("workspace_uuid"), request.get("idempotency_key")
    revision = request.get("session_revision")
    validation_require(
        known(workspace)
        and known(key)
        and request.get("session_id") == status["session"]["id"]
        and known(request.get("attempt_id"))
        and type(revision) is int
        and (
            revision < status["session"]["revision"]
            or pending
            and revision == status["session"]["revision"]
        )
        and (
            "goal_revision" not in fences
            or request.get("goal_revision") == status["goal_revision"]
        ),
        "the original native operation has different fences",
    )
    identity = {
        "protocol_major": 1,
        "command": command,
        "workspace_id": workspace,
        "preconditions": {key: request.get(key) for key in fences},
        "payload": payload(request),
    }
    lookup = client.read(
        [
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            workspace,
        ],
        "outcome.lookup",
        {"podway.outcome-lookup-result/v1"},
    )
    if (
        pending
        and lookup.get("idempotency_key") == key
        and lookup.get("found") is False
        and lookup.get("outcome") is None
    ):
        return request, None, None
    entry = lookup.get("outcome") or {}
    modes = [
        wrapped
        for wrapped in (False, True)
        if entry.get("request_digest")
        == sha256(
            canonical_json(
                {**identity, **({"return_observation": True} if wrapped else {})}
            )
        )
    ]
    response = entry.get("response") or {}
    result = handler_native_receipt(response, modes[0]) if len(modes) == 1 else None
    txn = response.get("session", {})
    validation_require(
        lookup.get("found") is True
        and lookup.get("idempotency_key") == key
        and entry.get("scope") == "session"
        and result is not None
        and (
            "with_observation" not in original
            or modes[0] is original["with_observation"]
        )
        and response.get("schema") == "podway.output/v4"
        and response.get("command") == command
        and response.get("workspace", {}).get("uuid") == workspace
        and txn.get("id") == request["session_id"]
        and txn.get("revision_before") == revision
        and txn.get("revision_after") == result.get("revision") == revision + 1,
        "the original native operation is unsettled or differs from its request",
    )
    return request, result, modes[0]


def validation_reopen_readback(
    repository, assignment, status, checkpoint, client, prior, current_attempt
):
    """Read the prior unselected handoff through its exact native record and completion."""
    inventory = handler_object(
        checkpoint.get("validation_reopen_records"),
        "the original reopen receipt ledger",
    )
    original = handler_object(
        inventory.get(prior["attempt_id"]), "the original settled reopen Action"
    )
    pin = original.get("artifact")
    packet = handler_pinned_body(repository, pin)
    fences = ("session_id", "session_revision", "attempt_id")
    record, saved, _ = validation_native_mutation(
        repository,
        client,
        status,
        original["record"],
        "item.record_many",
        fences,
        lambda body: {
            "operations": sorted(body["operations"], key=lambda row: row["item_id"])
        },
    )
    complete, transition, _ = validation_native_mutation(
        repository,
        client,
        status,
        original["completion"],
        "session.complete",
        fences,
        lambda body: {},
    )
    typed = {
        "location_type": "path",
        "location": pin["path"],
        "media_type": pin["media_type"],
        "sha256_digest": pin["sha256"],
        "size_bytes": pin["bytes"],
    }
    items = [
        row
        for row in saved.get("items", [])
        if row.get("item_id") == "original-evidence"
    ]
    operations = [
        row
        for row in record.get("operations", [])
        if row.get("item_id") == "original-evidence"
    ]
    validation_require(
        record.get("schema") == "podway.item-record-many-input/v1"
        and saved.get("schema") == "podway.item-record-many-result/v2"
        and saved.get("graph_node_id")
        == transition.get("from_graph_node_id")
        == "epic-reopen-handoff"
        and prior["validity"] == "valid"
        and prior["lifecycle"] == "completed"
        and prior["goal_revision"] == status["goal_revision"]
        and saved.get("attempt_id")
        == record["attempt_id"]
        == complete["attempt_id"]
        == transition.get("from_attempt_id")
        == prior["attempt_id"]
        and transition.get("schema") == "podway.stage-transition-result/v3"
        and transition.get("transition") == "complete"
        and transition.get("session_state") == "running"
        and transition.get("to_graph_node_id") == "epic-stopped-basis"
        and transition.get("to_attempt_id") == current_attempt
        and saved["revision"] == complete["session_revision"]
        and record["workspace_uuid"] == complete["workspace_uuid"]
        and len(items) == len(operations) == 1
        and operations[0].get("record")
        == {"type": "artifact", "path": pin["path"], "media_type": pin["media_type"]}
        and items[0].get("expected_item_revision")
        == operations[0].get("expected_item_revision")
        and items[0].get("value_digest") == native_value_digest("artifact", typed),
        "the stopped basis cannot prove the original unselected reopen handoff",
    )
    return validation_reopen(assignment, status, packet)


def validation_forward_receipt(
    repository,
    client,
    status,
    checkpoint,
    node,
    option,
    *,
    next_node,
    next_attempt,
    item=None,
    effect="advance",
    retained_session=False,
):
    reservations = checkpoint.get("validation_decisions", {})
    validation_require(
        isinstance(reservations, dict), "the original Decision ledger is required"
    )
    reservation = reservations.get(next_attempt)
    validation_require(
        isinstance(reservation, dict),
        "the exact checked Decision reservation is required",
    )
    decision, result, wrapped = validation_native_mutation(
        repository,
        client,
        status,
        reservation,
        "session.decide",
        ("session_id", "session_revision", "attempt_id", "goal_revision"),
        lambda request: {
            key: request.get(key) for key in ("actor", "reason", "option_id")
        },
    )
    record = handler_object(result.get("record"), "the exact native Decision record")
    if node is None:
        node = result.get("graph_node_id")
        validation_require(
            retained_session
            and node in VALIDATION_CORRECTION_ORIGINS
            and next_node == "epic-correction-writer",
            "the retained correction Decision route is unavailable",
        )
        option, effect = VALIDATION_CORRECTION_ORIGINS[node]
        if effect == "rework":
            item = ("stop-kind", "choice", "not-applicable")
    verified = {
        "node": node,
        "option": option,
        "effect": effect,
        "with_observation": wrapped,
        "record": record,
    }
    if not retained_session:
        rows = [
            row
            for row in handler_history(status, "decision_history", client)
            if row.get("graph_node_id") == node
            and row.get("target_graph_node_id") == next_node
            and row.get("attempt_id") == decision["attempt_id"]
        ]
        validation_require(
            len(rows) == 1
            and all(
                rows[0].get(key) == record.get(key)
                for key in (
                    "graph_node_id",
                    "attempt_id",
                    "goal_revision",
                    "option_id",
                    "effect",
                    "target_graph_node_id",
                    "reason",
                    "actor",
                )
            ),
            "native Decision history differs from the original receipt",
        )
        if node == "epic-first-view-decision":
            validation_require(
                all(
                    rows[0].get(key) == record.get(key)
                    for key in (
                        "trace_sequence",
                        "session_id",
                        "session_revision",
                        "procedure_digest",
                        "references",
                    )
                ),
                "first-view Decision history differs from its original evidence selection",
            )
    validation_require(
        result.get("schema") == "podway.decision-result/v2"
        and record.get("procedure_digest") == status["procedure"]["digest"]
        and record.get("goal_revision") == status["goal_revision"]
        and record.get("session_id") == decision["session_id"]
        and record.get("session_revision") == result["revision"]
        and result.get("graph_node_id") == record["graph_node_id"] == node
        and result.get("attempt_id") == record["attempt_id"] == decision["attempt_id"]
        and result.get("effect") == record["effect"] == effect
        and result.get("option_id")
        == record["option_id"]
        == decision.get("option_id")
        == option
        and result.get("target_graph_node_id")
        == record["target_graph_node_id"]
        == next_node
        and result.get("target_attempt_id") == next_attempt
        and record.get("reason") == decision.get("reason")
        and known(decision.get("reason"))
        and record.get("actor") == decision.get("actor"),
        "the actual checked Decision selected a different continuation",
    )
    if item is None:
        return verified
    record_request, recorded, _ = validation_native_mutation(
        repository,
        client,
        status,
        handler_object(reservation.get("items"), "the original local Decision records"),
        "item.record_many",
        ("session_id", "session_revision", "attempt_id"),
        lambda request: {
            "operations": sorted(request["operations"], key=lambda row: row["item_id"])
        },
    )
    name, kind, value = item
    operations = [
        row for row in record_request["operations"] if row.get("item_id") == name
    ]
    items = [row for row in recorded.get("items", []) if row.get("item_id") == name]
    validation_require(
        record_request.get("schema") == "podway.item-record-many-input/v1"
        and record_request["workspace_uuid"] == decision["workspace_uuid"]
        and recorded.get("schema") == "podway.item-record-many-result/v2"
        and recorded.get("attempt_id")
        == record_request["attempt_id"]
        == decision["attempt_id"]
        and recorded.get("graph_node_id") == node
        and recorded.get("revision") == decision["session_revision"]
        and len(operations) == len(items) == 1
        and operations[0].get("record") == {"type": kind, "value": value}
        and items[0].get("expected_item_revision")
        == operations[0].get("expected_item_revision")
        and items[0].get("value_digest") == native_value_digest(kind, value),
        "the settled predecessor lacks the exact local Decision record",
    )
    return verified


def validation_prior_original(
    repository,
    assignment,
    observation,
    context,
    values,
    source,
    client,
    attempt_id=None,
    *,
    item="original-evidence",
    historical_attempt=None,
    successor=None,
    expected_items_digest=None,
    invalid_report_code=None,
):
    """Recover an unselected item from the actual native completion and exact attempt."""
    checkpoint, supplied = context
    status = observation["status"]
    if attempt_id is None:
        attempts = {row["attempt_id"] for row in values if row["placement"] == source}
        validation_require(
            len(attempts) == 1, "the Decision lacks one actual producer attempt"
        )
        attempt_id = next(iter(attempts))
    attempts = (
        [historical_attempt]
        if historical_attempt is not None
        else [
            row
            for row in handler_history(status, "current_trace_history", client)
            if row.get("attempt_id") == attempt_id
            and row.get("graph_node_id") == source
        ]
    )
    validation_require(
        len(attempts) == 1
        and attempts[0]["attempt_id"] == attempt_id
        and attempts[0]["graph_node_id"] == source
        and (
            attempts[0]["validity"] == "valid"
            or historical_attempt is not None
            and attempts[0]["validity"] == "stale"
        )
        and attempts[0]["goal_revision"] == status["goal_revision"]
        and attempts[0]["lifecycle"] == "completed",
        "original producer is not current and settled",
    )
    candidates = [
        original
        for original in checkpoint.get("originals", [])
        if original["source"]["attempt_id"] == attempt_id
        and original["source"]["placement"] == source
        and original["source"]["item_id"] == item
        and original["source"]["session_id"] == status["session"]["id"]
        and original["source"]["work"] == work_identity(assignment)
    ]
    validation_require(
        len(candidates) == 1, "the exact original producer artifact is unavailable"
    )
    original = candidates[0]
    validation_completed_selection(
        repository,
        status,
        attempts[0],
        original,
        client,
        successor=successor,
        expected_items_digest=expected_items_digest,
    )
    capture = handler_pinned_body(repository, original["native_completion"])
    facts = {(source, item["item_id"]): item["value"] for item in capture["items"]}
    for row in values:
        if row["placement"] == source:
            validation_require(
                facts.get((source, row["item_id"])) == row["value"],
                "current selection differs from its exact producer",
            )
    _, report = materialize_original(
        repository,
        original,
        current_consumer(assignment, observation, "coordinator"),
        assignment["authority"].get("external_evidence", []),
        checkpoint,
        supplied,
        invalid_report_code=invalid_report_code,
    )
    if (
        source in {"epic-integration-assessment", "epic-closeout-assessment"}
        or item == "evaluator-assessment"
    ):
        issued, _ = validation_independent_assessment(
            original, report, invalid_report_code=invalid_report_code
        )
        if source == "epic-closeout-assessment" and not artifact_identity(
            issued["target"].get("closeout_proposal")
        ):
            raise BundleError(
                invalid_report_code or "not-established",
                "Handler Validation: the original independent closeout assessment lacks a pinned proposal",
            )
    return report, facts


def validation_completed_selection(
    repository,
    status,
    attempt,
    original,
    client,
    *,
    successor=None,
    expected_items_digest=None,
):
    value = handler_completed_artifact(
        repository,
        status,
        attempt,
        original,
        client,
        successor=successor,
        expected_items_digest=expected_items_digest,
    )
    validation_require(
        value is not None
        and recorded_artifact(value) == original["artifact"]
        and native_value_digest("artifact", value)
        == original["source"]["value_digest"],
        "the original native producer selected a different artifact",
    )


def validation_independent_assessment(original, report, *, invalid_report_code=None):
    from adaptive_roles import _actor_identity, _complete_assessment, actor_keys

    issued = complete_original_assignment(
        original, report, invalid_report_code=invalid_report_code
    )
    native = report.get("native")
    if not (
        isinstance(native, dict)
        and issued["role"] == "evaluator"
        and report["work"].get("display_role") == "Epic Evaluator"
        and report["authority"].get("effects") == []
        and _complete_assessment(report, issued)
        and _actor_identity(native, occupant_only=True) is not None
    ):
        raise BundleError(
            invalid_report_code or "not-established",
            "Handler Validation: the scoped original is not a complete independent EE assessment",
        )
    return issued, actor_keys(native)


def validation_predecessor(repository, predecessor, procedure, source):
    terminal = handler_pinned_body(repository, predecessor.get("terminal"))
    result = handler_object(terminal.get("result"), "the predecessor terminal envelope")
    native = handler_object(
        result.get("observation"), "the predecessor terminal observation"
    )
    status = handler_object(native.get("status"), "the predecessor terminal status")
    session = handler_object(status.get("session"), "the predecessor terminal session")
    transaction = handler_object(
        terminal.get("session"), "the predecessor terminal transaction"
    )
    workspace = handler_object(
        terminal.get("workspace"), "the predecessor terminal workspace"
    )
    mutation = handler_native_receipt(terminal, True)
    disposition = handler_pinned_body(repository, predecessor.get("disposition"))
    disposition_result = handler_object(
        disposition.get("result"), "the predecessor disposition result"
    )
    handed_off = handler_object(
        disposition_result.get("disposition"), "the original disposition"
    )
    disposed_workspace = handler_object(
        disposition.get("workspace"), "the disposition workspace"
    )
    verified = handler_pinned_body(repository, predecessor.get("verified_commit"))
    validation_require(
        terminal.get("schema") == disposition.get("schema") == "podway.output/v4"
        and terminal.get("command") == "session.complete"
        and mutation is not None
        and mutation.get("schema") == "podway.stage-transition-result/v3"
        and mutation.get("transition") == "complete"
        and mutation.get("from_graph_node_id") == "epic-completed"
        and mutation.get("session_state")
        == transaction.get("lifecycle")
        == session.get("lifecycle")
        == "completed"
        and status.get("latest_goal_outcome") == "achieved"
        and status.get("procedure") == procedure
        and session.get("id") == source["session_id"]
        and transaction.get("revision_after")
        == session.get("revision")
        == mutation.get("revision")
        and type(session.get("revision")) is int
        and transaction.get("revision_before") == session["revision"] - 1
        and disposition.get("command") == "session.terminal_disposition"
        and known(workspace.get("uuid"))
        and disposed_workspace.get("uuid") == workspace["uuid"]
        and disposition.get("session")
        == {**transaction, "revision_before": session["revision"]}
        and disposition_result.get("schema") == "podway.terminal-disposition-result/v2"
        and disposition_result.get("session_id") == session["id"]
        and disposition_result.get("session_revision")
        == handed_off.get("session_revision")
        == session["revision"]
        and handed_off.get("kind") == "handed_off"
        and handed_off.get("reference") == predecessor["verified_commit"]["path"]
        and verified.get("reconciled_diff") is True
        and verified.get("reconciled_identity") is True
        and verified.get("epic") == source["work"]["epic"]
        and predecessor.get("target") == source["target"]
        and all(
            isinstance(verified.get(key), str)
            and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", verified[key])
            for key in ("commit", "parent", "tree")
        ),
        "retained predecessor has no exact successful terminal, disposition and validated commit",
    )
    commit = verified["commit"]
    validation_require(
        handler_git(repository, "rev-parse", f"{commit}^", f"{commit}^{{tree}}")
        .decode()
        .splitlines()
        == [verified["parent"], verified["tree"]],
        "retained predecessor commit differs from its validated Git identity",
    )
    return status, verified, workspace["uuid"]


def validation_record_only(repository, assignment, observation, context, client, scope):
    checkpoint, supplied = context
    status = observation["status"]
    target = approved_work_target(assignment, "epic-closeout")
    pin = scope.get("integration_artifact")
    validation_require(
        artifact_identity(pin) and scope.get("first_coverage") == "complete",
        "record-only closeout lacks exact first integration coverage",
    )
    originals = [
        row
        for row in checkpoint.get("originals", [])
        if row["artifact"] == pin
        and row["source"]["placement"] == "epic-integration-assessment"
        and row["source"]["work"] == work_identity(assignment)
        and row["source"]["target"] == target
    ]
    validation_require(
        len(originals) == 1,
        "record-only closeout lacks its exact original integration assessment",
    )
    original = originals[0]
    source = original["source"]
    plan_pin = scope.get("integration_check_plan")
    validation_require(
        artifact_identity(plan_pin), "original integration check plan is unavailable"
    )
    plan_original = validation_scoped_original(
        checkpoint,
        "epic-check-plan",
        source["session_id"],
        work_identity(assignment),
        plan_pin,
        item_id="original-evidence",
    )
    current_session = source["session_id"] == status["session"]["id"]
    verified = None
    if current_session:
        report, _ = validation_prior_original(
            repository,
            assignment,
            observation,
            context,
            [],
            source["placement"],
            client,
            attempt_id=source["attempt_id"],
        )
        active = next(handler_history(status, "current_trace_history", client), {})
        report_attempt = next(
            row
            for row in handler_history(status, "current_trace_history", client)
            if row["attempt_id"] == source["attempt_id"]
        )
        validation_require(
            report_attempt["trace_sequence"] < active["trace_sequence"],
            "the assembled integration report is not earlier than current scope",
        )
        plan, _, selected_plan = validation_latest_assessment(
            repository,
            assignment,
            observation,
            context,
            client,
            "epic-check-plan",
            item="original-evidence",
            before=report_attempt["trace_sequence"],
            with_pin=True,
        )
        validation_require(
            selected_plan == plan_pin,
            "the check plan was not the original selected scope",
        )
    else:
        carried = assignment["authority"].get("validation_integration_originals", [])
        predecessor = scope.get("integration_predecessor")
        validation_require(
            isinstance(predecessor, dict)
            and isinstance(carried, list)
            and carried.count(
                {
                    "source": source,
                    "artifact": pin,
                    "check_plan": plan_pin,
                    "predecessor": predecessor,
                }
            )
            == 1,
            "retained integration report has no exact predecessor applicability authority",
        )
        previous, verified, workspace = validation_predecessor(
            repository, predecessor, status["procedure"], source
        )
        consumer = current_consumer(assignment, observation, "coordinator")
        numbers = handler_object(
            predecessor.get("attempt_numbers"), "the retained native producer attempts"
        )
        bodies = []
        for entry in (plan_original, original):
            selection = entry["source"]
            number = numbers.get(selection["attempt_id"])
            capture = handler_pinned_body(repository, entry.get("native_completion"))
            request = handler_object(
                capture.get("request"), "the retained native operation request"
            )
            validation_require(
                type(number) is int
                and number >= 1
                and request.get("workspace_uuid") == workspace,
                "retained native producer attempt or workspace differs",
            )
            validation_completed_selection(
                repository,
                previous,
                {
                    "attempt_id": selection["attempt_id"],
                    "graph_node_id": selection["placement"],
                    "attempt_number": number,
                },
                entry,
                client,
            )
            _, body = materialize_original(
                repository,
                entry,
                consumer,
                assignment["authority"].get("external_evidence", []),
                checkpoint,
                supplied,
            )
            bodies.append(body)
        plan, report = bodies
    issued, actor = validation_independent_assessment(original, report)
    if epic_entrypoint(assignment) == "epic-squad":
        from adaptive_squad import composition

        panel = composition(
            repository, assignment, scope.get("integration_composition"), packaged=True
        )
        validation_require(
            panel["phase"] == "integration"
            and panel["status"] == "ready"
            and panel["target"] == target
            and any(
                ref.get("role") == "Epic Evaluator"
                and ref.get("path") == pin["path"]
                and ref.get("sha256") == pin["sha256"]
                for ref in panel["assessments"]
            ),
            "Record-only closeout needs the original exact Squad integration panel",
        )
    authors = handler_object(
        scope.get("integration_authors"), "the original integration author evidence"
    )
    keys = validation_author_keys(repository, assignment, checkpoint, authors, client)
    coverage = handler_object(
        report.get("integration_coverage"), "the assessed original integration coverage"
    )
    validation_require(
        not (actor & keys)
        and report.get("verdict") == report.get("checkpoint_result") == "pass"
        and report["target"].get("candidate") == target
        and coverage.get("target") == target
        and coverage.get("criteria")
        == issued["success_criteria"]
        == scope.get("integration_criteria")
        and coverage.get("checks") == scope.get("integration_checks")
        and issued["target"].get("integration_check_plan") == plan_pin
        and coverage.get("check_plan") == plan_pin
        and (current_session or coverage.get("commit") == verified["commit"]),
        "record-only closeout lacks applicable independent criteria, selected check plan or commit",
    )
    checks = validation_due_checks(
        repository,
        assignment,
        plan,
        results=coverage["checks"],
    )
    validation_require(
        all(check["exit"] == 0 for check in checks), "integration check did not pass"
    )
    selected = handler_object(
        scope.get("record_only_review"), "the retained record-only review basis"
    )
    basis = handler_object(
        scope.get("review_basis"), "the actual approved review basis"
    )
    route = assignment["authority"]["review"]["route"]
    if route == "not-required":
        policy_status = status if current_session else previous
        producer = handler_object(
            scope.get("policy_producer"), "the original policy producer"
        )
        first_view = handler_object(
            scope.get("policy_first_view"), "the original first-view producer"
        )
        validation_require(
            producer.get("graph_node_id") == "epic-review-not-required"
            and first_view.get("graph_node_id") == "epic-first-view-basis"
            and first_view.get("trace_sequence", 0) < producer.get("trace_sequence", 0),
            "record-only closeout lacks the exact policy and first-view placements",
        )
        policy_context = {**observation, "status": policy_status}
        proof, _ = validation_prior_original(
            repository,
            assignment,
            policy_context,
            context,
            [],
            producer["graph_node_id"],
            client,
            producer["attempt_id"],
            item="policy-not-required",
            historical_attempt=None if current_session else producer,
            successor=("epic-current-issues", None),
        )
        first, _ = validation_prior_original(
            repository,
            assignment,
            policy_context,
            context,
            [],
            first_view["graph_node_id"],
            client,
            first_view["attempt_id"],
            historical_attempt=None if current_session else first_view,
        )
        pin = validation_scoped_original(
            checkpoint,
            first_view["graph_node_id"],
            policy_status["session"]["id"],
            work_identity(assignment),
            attempt_id=first_view["attempt_id"],
            item_id="original-evidence",
        )["artifact"]
        validation_require(
            first.get("composition") == scope["integration_composition"]
            and proof == selected
            and basis["review_scope"]["candidate"] == target,
            "record-only policy lacks the exact original first integration panel",
        )
        expected = squad_review_policy(
            assignment, policy_status, basis, pin, producer["attempt_id"]
        )
        handler_review_facts(
            basis, selected, route, "policy-not-required", policy=expected
        )
        return
    _, _, clear = validation_selected_review(
        repository,
        client,
        assignment,
        status,
        checkpoint,
        basis,
        selected,
        route,
        "prior",
    )
    validation_require(
        clear and basis["review_scope"]["candidate"] == target,
        "record-only review is stale or has unresolved findings",
    )


def validation_scoped_original(
    checkpoint, placement, session, work, pin=None, **fields
):
    matches = [
        row
        for row in checkpoint.get("originals", ())
        if row["source"]["placement"] == placement
        and row["source"]["session_id"] == session
        and row["source"]["work"] == work
        and (pin is None or row["artifact"] == pin)
        and all(row["source"][key] == value for key, value in fields.items())
    ]
    validation_require(
        len(matches) == 1, "the exact original producer artifact is unavailable"
    )
    return matches[0]


def validation_latest_assessment(
    repository,
    assignment,
    observation,
    context,
    client,
    placement,
    *,
    item,
    before=None,
    with_pin=False,
    invalid_report_code=None,
):
    status = observation["status"]
    active = next(handler_history(status, "current_trace_history", client), {})
    producer = handler_prior_attempt(
        status,
        client,
        {placement},
        active.get("trace_sequence", 0) if before is None else before,
        include_current=True,
    )
    body, facts = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        placement,
        client,
        attempt_id=producer["attempt_id"],
        item=item,
        invalid_report_code=invalid_report_code,
    )
    if with_pin:
        original = validation_scoped_original(
            context[0],
            placement,
            status["session"]["id"],
            work_identity(assignment),
            attempt_id=producer["attempt_id"],
            item_id=item,
        )
        return body, facts, original["artifact"]
    return body, facts


FINAL_REUSE_SCHEMA = "aquarium.handler-validation-final-reuse/v1"
FINAL_ASSESSMENT = "epic-goal-assessment"


def validation_reuse_projection(basis, report, observation):
    """Derive current rows from the original independent judgment."""
    from adaptive_roles import _criterion_citations, _criterion_states

    assessed = _criterion_states(
        report.get("checkpoint_assessment", {}).get("criteria", report.get("criteria"))
    )
    groups = basis.get("criterion_groups")
    validation_require(
        isinstance(groups, dict)
        and groups
        and assessed
        and all(
            isinstance(parts, list)
            and parts
            and all(
                isinstance(key, list) and len(key) == 2 and all(map(known, key))
                for key in parts
            )
            for parts in groups.values()
        )
        and {tuple(key) for parts in groups.values() for key in parts}
        == assessed.keys()
        and all(row[0] in {"met", "not-applicable"} for row in assessed.values()),
        "original EE does not cover all current criterion parts",
    )
    rows = [
        {
            "criterion_id": name,
            "status": "satisfied",
            "reason": "Original independent Validation judgment covers "
            + ", ".join(f"{part[0]}:{part[1]}" for part in parts)
            + " under the exact accepted records-only change.",
            "evidence": ["epic-goal-basis"],
            "items": [],
        }
        for name, parts in groups.items()
    ]
    validation_require(
        all(
            _criterion_citations(row, observation["guidance"], observation)
            for row in rows
        ),
        "record-only final projection lacks a resolved current basis citation",
    )
    return rows


def validation_reuse_original(
    repository,
    assignment,
    observation,
    status,
    context,
    client,
    basis,
    selection,
    *,
    source_observation=None,
):
    """Authenticate the early Validation producers and settled, record-only effects."""
    from adaptive_roles import retained_assessment_actor_keys, settle

    checkpoint, _ = context
    route = "epic-scope-decision"
    attempts = list(handler_history(status, "current_trace_history", client))
    decisions = list(handler_history(status, "decision_history", client))
    scope = handler_object(selection.get("scope"), "the selected record-only scope")
    accepted = basis["closeout"]["proposal"]
    roadmap = assignment["work"].get("roadmap")
    validation_require(
        basis.get("boundary") == "completed"
        and basis.get("commit")
        and accepted.get("closeout-effect") == "records-due"
        and accepted.get("paths") == [roadmap]
        and canonical_path(roadmap)
        and selection.get("proposal") == sha256(canonical_json(accepted)),
        "final reuse requires the exact accepted roadmap-only change",
    )
    scope_choices = [
        row
        for row in decisions
        if row.get("attempt_id") == selection.get("scope_decision")
        and row.get("graph_node_id") == route
        and row.get("option_id") == "record-only-closeout"
        and row.get("effect") == "advance"
        and row.get("goal_revision") == status["goal_revision"]
        and row.get("target_graph_node_id") == "epic-promotion-plan"
        and any(
            ref.get("source_graph_node_id") == "epic-scope-basis"
            and ref.get("source_attempt_id") == scope.get("attempt")
            and ref.get("state") == "resolved"
            for ref in row.get("references", [])
        )
    ]
    validation_require(
        len(scope_choices) == 1
        and any(
            row.get("attempt_id") == scope_choices[0]["attempt_id"]
            and row.get("validity") == "valid"
            and row.get("lifecycle") == "completed"
            for row in attempts
        ),
        "record-only scope was not selected by this Validation",
    )
    scope_body, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        "epic-scope-basis",
        client,
        attempt_id=scope["attempt"],
    )
    # The earlier approval bridge preserves its original candidate and criterion text.
    original_target = selection.get("original_target")
    validation_require(known(original_target), "missing original assessed target")
    original_assignment = copy.deepcopy(assignment)
    original_assignment["target"]["candidate"] = original_target
    squad = original_assignment["target"].get("squad")
    if isinstance(squad, dict) and "candidate" in squad:
        squad["candidate"] = original_target
    validation_record_only(
        repository, original_assignment, observation, context, client, scope_body
    )
    prior, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        "epic-closeout-assessment",
        client,
        attempt_id=selection.get("assessment_attempt"),
    )
    original = validation_scoped_original(
        checkpoint,
        "epic-closeout-assessment",
        status["session"]["id"],
        work_identity(assignment),
        selection.get("report"),
        attempt_id=selection.get("assessment_attempt"),
        item_id="original-evidence",
    )
    issued, actor = validation_independent_assessment(original, prior)
    proposal_pin = prior.get("target", {}).get("closeout_proposal")
    proposal, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        "epic-promotion-plan",
        client,
        attempt_id=selection.get("proposal_attempt"),
    )
    validation_scoped_original(
        checkpoint,
        "epic-promotion-plan",
        status["session"]["id"],
        work_identity(assignment),
        proposal_pin,
        attempt_id=selection.get("proposal_attempt"),
        item_id="original-evidence",
    )
    project, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        "epic-project-review",
        client,
        attempt_id=selection.get("relay_attempt"),
    )
    accepted_rows = [
        row
        for row in decisions
        if row.get("graph_node_id") == "epic-project-decision"
        and row.get("option_id") == "ready"
        and row.get("target_graph_node_id") == "epic-master-acceptance"
        and any(
            ref.get("source_graph_node_id") == "epic-project-review"
            and ref.get("source_attempt_id") == selection.get("relay_attempt")
            and ref.get("state") == "resolved"
            for ref in row.get("references", [])
        )
    ]
    validation_project_relay(
        (prior, original["artifact"], proposal_pin), project, "ready"
    )
    settled = handler_pinned_body(repository, selection.get("ee_settlement"))
    reservation = handler_object(settled.get("reservation"), "original EE reservation")
    raw_report = reservation.get("original", {}).get("body")
    validation_require(
        isinstance(raw_report, str)
        and sha256(raw_report.encode()) == original["artifact"]["sha256"]
        and len(raw_report.encode()) == original["artifact"]["bytes"]
        and reservation.get("assignment") == issued
        and settle(reservation, reservation.get("settlement", {}))["status"]
        == "settled",
        "independent closeout report lacks the original settled EE operation",
    )
    authors = validation_author_keys(
        repository, assignment, checkpoint, checkpoint.get("original_authors"), client
    )
    authors |= retained_assessment_actor_keys(
        assignment["target"]["coordinator_identity"]
    )
    validation_require(
        len(accepted_rows) == 1
        and not actor & authors
        and prior["verdict"] == prior["checkpoint_result"] == "pass"
        and issued["target"].get("candidate") == original_target
        and prior["target"].get("candidate") == original_target
        and proposal == accepted
        and issued["work"]["requirement_sources"]
        == assignment["work"]["requirement_sources"],
        "original independent closeout judgment differs from the accepted basis",
    )
    validation_verified_boundary(
        repository, assignment, basis, "completed", status, checkpoint
    )
    validation_reuse_closeout(
        repository,
        assignment,
        observation,
        status,
        context,
        client,
        basis,
        selection,
        attempts,
        source_observation or observation,
    )
    return prior, original["artifact"]


def validation_reuse_closeout(
    repository,
    assignment,
    observation,
    status,
    context,
    client,
    basis,
    selection,
    attempts,
    source_observation,
):
    from adaptive_finalization import approved_sources
    from adaptive_preparation import requirements

    source_proof = handler_pinned_body(repository, selection.get("approved_sources"))
    validation_require(
        source_proof.get("checkpoint")
        == handler_pinned_body(repository, selection.get("recording_context")),
        "approved sources must use the original recording context",
    )
    source_reader, _ = approved_sources(
        repository, assignment, source_proof, source_observation
    )
    source_rows = source_proof.get("sources", [])
    criteria = requirements(
        repository, assignment, verify_sources=False, source_reader=source_reader
    )
    prepared = (
        assignment["target"].get("prepared_definition", {}).get("coverage_plan", {})
    )
    closeout = basis["closeout"]
    images = closeout["snapshot"]["changes"]
    source_proposal = source_proof.get("proposal") or {}
    source_approval = source_proof.get("approval") or {}
    validation_require(
        bool(criteria)
        and criteria == prepared.get("criteria")
        and len(source_rows) == 1
        and source_rows[0].get("path") == assignment["work"]["roadmap"]
        and source_rows[0].get("commit") == closeout["snapshot"]["base"]
        and source_rows[0].get("capture") is None,
        "record-only reuse lacks the preserved approved Git requirement sections",
    )
    validation_require(
        source_proposal.get("targets")
        == {
            path: {name: image[name] for name in ("before", "after")}
            for path, image in images.items()
        }
        and known(source_approval.get("reference"))
        and source_approval["reference"] == closeout["acceptance"].get("reference"),
        "approved requirement recovery differs from the accepted record change",
    )
    parents = [
        row for row in attempts if row.get("attempt_id") == basis.get("parent_attempt")
    ]
    validation_require(
        len(parents) == 1, "record-only reuse lacks its actual postcommit Decision"
    )
    boundary, parent = validation_boundary(
        status, client, parents[0]["trace_sequence"] + 1
    )
    validation_require(
        boundary == "completed" and parent["attempt_id"] == basis["parent_attempt"],
        "record-only reuse has a different completed boundary",
    )
    postcommit, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        "epic-postcommit",
        client,
        attempt_id=parent["producer_attempt"],
        successor=("epic-postcommit-decision", parent["attempt_id"]),
    )
    validation_require(
        postcommit.get("target") == basis["target"]
        and postcommit.get("closeout") == basis["closeout"]
        and postcommit.get("commit") == basis["commit"],
        "completed basis differs from the actual post-hook original",
    )
    trace = next(
        row for row in attempts if row.get("attempt_id") == parent["producer_attempt"]
    )
    committed_attempt = handler_prior_attempt(
        status,
        client,
        {"epic-closeout-commit"},
        trace["trace_sequence"],
        include_current=True,
    )
    checked_attempt = handler_prior_attempt(
        status,
        client,
        {"epic-record-check"},
        committed_attempt["trace_sequence"],
        include_current=True,
    )
    committed, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        "epic-closeout-commit",
        client,
        attempt_id=committed_attempt["attempt_id"],
        successor=("epic-postcommit", parent["producer_attempt"]),
    )
    checked, facts = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        "epic-record-check",
        client,
        attempt_id=checked_attempt["attempt_id"],
        successor=("epic-record-decision", None),
    )
    validation_require(
        committed == basis["closeout"]
        and all(
            checked.get(key) == committed.get(key) for key in ("proposal", "acceptance")
        )
        and all(
            checked.get("snapshot", {}).get(key) == committed["snapshot"].get(key)
            for key in ("base", "changes", "target")
        )
        and handler_pass(facts, "epic-record-check", "current-closeout-readiness"),
        "record-only reuse lacks the exact applied and committed native proof",
    )


def validation_reuse_item_values(packet, report, packet_pin=None, *, binding=None):
    """Lower the final proof into the nine already-declared native items."""
    entrypoint = "epic-handler" if binding is None else binding["entrypoints"][0]
    record = installed_package(f"adaptive/reusable/{entrypoint}-validation.yaml")
    validation_require(
        binding is None or epic_package_binding(binding, entrypoint, "validation"),
        "final reuse requires the exact Validation package",
    )
    executor_name = (
        "aquarium-squad" if entrypoint == "epic-squad" else "aquarium-handler"
    )
    declarations = yaml.safe_load(read_package(record))["node_definitions"][
        FINAL_ASSESSMENT
    ]["items"]
    scalars = {
        "goal-outcome": "achieved",
        "evaluator-verdict": "pass",
        "evaluator-unmet-criteria": 0,
        "evaluator-unverified-criteria": 0,
    }
    artifacts = {"original-evidence": packet_pin, "evaluator-assessment": report}
    result = {}
    for item in declarations:
        name, kind = item["id"], item["type"]
        record = {"type": kind}
        if kind == "artifact":
            pin = artifacts[name]
            if pin is None:
                continue
            path = pin["path"]
            record.update(
                {"reference": path, "digest": pin["sha256"], "size_bytes": pin["bytes"]}
                if Path(path).is_absolute()
                else {"path": path}
            )
            record["media_type"] = pin["media_type"]
        elif kind == "check_result":
            record.update(
                operation_id=item["operation_id"],
                operation_digest=item["operation_digest"],
                input_basis={
                    "descriptor": "Exact record-only Validation closeout",
                    "digest": sha256(canonical_json(packet)),
                },
                executor={"name": executor_name, "version": "1"},
                outcome="pass",
                summary=item["prompt"],
                output_digest=sha256(canonical_json({"item": name, "packet": packet})),
            )
        else:
            record["value"] = scalars[name]
        result[name] = record
    return result


def validation_reuse_value(record, packet_pin, report_pin, name):
    kind = record["type"]
    if kind == "artifact":
        pin = packet_pin if name == "original-evidence" else report_pin
        return {
            "location_type": "reference" if "reference" in record else "path",
            "location": pin["path"],
            "sha256_digest": pin["sha256"],
            "size_bytes": pin["bytes"],
            "media_type": pin["media_type"],
        }
    return (
        {key: val for key, val in record.items() if key != "type"}
        if kind == "check_result"
        else record["value"]
    )


def validation_reuse_submission(
    repository, observation, client, status, selection, control, *, binding=None
):
    from adaptive_roles import _item_batch

    packet_pin = selection.get("packet")
    if packet_pin is None:
        return control
    validation_require(
        handler_pinned_body(repository, packet_pin) == control["packet"],
        "CO reuse packet differs from the current computed projection",
    )
    control["values"] = validation_reuse_item_values(
        control["packet"], control["report"], packet_pin, binding=binding
    )
    items = observation.get("active_items", [])
    current = {item["item_id"]: item for item in items}
    validation_require(
        observation.get("active_items_truncated") is False
        and observation.get("active_items_total") == len(items) == len(current)
        and current.keys() == control["values"].keys(),
        "native final Action item inventory differs",
    )
    attempt = status["current"]["attempt"]["attempt_id"]
    if selection.get("complete") is not None:
        validation_require(
            selection.get("record") is not None,
            "original completion lacks its prior recording",
        )
    if selection.get("record") is not None:
        settlement = validation_reuse_receipts(
            repository,
            status,
            client,
            selection,
            attempt,
            packet_pin,
            control["report"],
            control["values"],
            pending=True,
        )
        if settlement is None:
            control["recovery"] = "item.record_many"
            control["original_request"] = selection["record"]["request"]
            return control
        items, _ = settlement
        revisions = {row["item_id"]: row["item_revision"] for row in items}
        validation_require(
            all(
                item.get("satisfied") is True
                and item.get("value_truncated") is False
                and item.get("revision") == revisions.get(name)
                and item.get("value")
                == validation_reuse_value(
                    control["values"][name], packet_pin, control["report"], name
                )
                for name, item in current.items()
            ),
            "final reuse items do not match the settled recording",
        )
        if selection.get("complete") is not None:
            control["recovery"] = "session.complete"
            control["original_request"] = selection["complete"]["request"]
            return control
        control["allow"] = "session.complete"
    elif not any(item.get("value") is not None for item in items):
        operations = [
            {
                "item_id": name,
                "expected_item_revision": current[name]["revision"],
                "record": value,
            }
            for name, value in control["values"].items()
        ]
        validation_require(
            _item_batch(operations, observation),
            "native final record constraints differ",
        )
        fences = {
            "session_id": status["session"]["id"],
            "session_revision": status["session"]["revision"],
            "attempt_id": attempt,
        }
        workspaces = {
            anchor["workspace_uuid"]
            for item in observation.get("mutation_templates", [])
            if item.get("command", "").startswith("item.")
            and (anchor := item.get("preconditions", {})).get("session_id")
            == fences["session_id"]
            and anchor.get("attempt_id") == attempt
            and known(anchor.get("workspace_uuid"))
        }
        validation_require(
            len(workspaces) == 1, "final reuse lacks the current native workspace fence"
        )
        workspace = next(iter(workspaces))
        control.update(
            allow="item.record_many",
            operations=operations,
            record_request={
                "schema": "podway.item-record-many-input/v1",
                "workspace_uuid": workspace,
                **fences,
                "operations": operations,
            },
        )
    return control


def validation_reuse_receipts(
    repository,
    status,
    client,
    selection,
    attempt,
    packet_pin,
    report_pin,
    expected,
    *,
    proof_attempt=None,
    pending=False,
):
    """Verify the exact current records and original completion without replay."""
    record = selection.get("record")
    complete = selection.get("complete")
    req, readback, _ = validation_native_mutation(
        repository,
        client,
        status,
        handler_object(record, "the original final assessment item request"),
        "item.record_many",
        ("session_id", "session_revision", "attempt_id"),
        lambda request: {
            "operations": sorted(request["operations"], key=lambda row: row["item_id"])
        },
        pending=pending,
    )
    validation_require(
        req.get("attempt_id") == attempt, "foreign final reuse recording"
    )
    if readback is None:
        operations = req.get("operations")
        validation_require(
            complete is None
            and isinstance(operations, list)
            and len(operations) == len(expected)
            and {op.get("item_id") for op in operations if isinstance(op, dict)}
            == expected.keys()
            and all(op.get("record") == expected[op["item_id"]] for op in operations),
            "unsettled final recording differs from the checked Action request",
        )
        return None
    operations = req.get("operations", [])
    items = readback.get("items", [])
    validation_require(
        req.get("schema") == "podway.item-record-many-input/v1"
        and readback.get("schema") == "podway.item-record-many-result/v2"
        and readback.get("graph_node_id") == FINAL_ASSESSMENT
        and req.get("attempt_id") == readback.get("attempt_id") == attempt
        and len(operations) == len(items) == len(expected)
        and {op.get("item_id") for op in operations} == expected.keys()
        and all(
            isinstance(op.get("record"), dict)
            and op["record"].get("type") == expected[op["item_id"]]["type"]
            and (
                op["record"]["type"] != "artifact"
                or op["record"] == expected[op["item_id"]]
            )
            and (
                op["record"]["type"] != "check_result"
                or all(
                    op["record"].get(field) == expected[op["item_id"]][field]
                    for field in ("executor", "operation_id", "operation_digest")
                )
            )
            and any(
                item.get("item_id") == op.get("item_id")
                and item.get("expected_item_revision")
                == op.get("expected_item_revision")
                and type(item["expected_item_revision"]) is int
                and type(item.get("item_revision")) is int
                and item["item_revision"] >= item["expected_item_revision"]
                and item.get("value_digest")
                == native_value_digest(
                    op["record"]["type"],
                    validation_reuse_value(
                        op["record"], packet_pin, report_pin, op["item_id"]
                    ),
                )
                for item in items
            )
            for op in operations
        ),
        "final reuse recording differs from the exact original item request",
    )
    if complete is None:
        validation_require(
            all(op["record"] == expected[op["item_id"]] for op in operations),
            "current final reuse items differ from the computed projection",
        )
        return items, False
    request, outcome, _ = validation_native_mutation(
        repository,
        client,
        status,
        complete,
        "session.complete",
        ("session_id", "session_revision", "attempt_id"),
        lambda request: {},
        pending=pending,
    )
    validation_require(
        request.get("attempt_id") == attempt
        and request.get("workspace_uuid") == req.get("workspace_uuid")
        and request.get("session_revision") == readback.get("revision"),
        "original final reuse completion differs from the recorded Action",
    )
    if outcome is None:
        validation_require(
            all(op["record"] == expected[op["item_id"]] for op in operations),
            "current final reuse items differ from the computed projection",
        )
        return items, False
    validation_require(
        request.get("attempt_id") == outcome.get("from_attempt_id") == attempt
        and request.get("workspace_uuid") == req.get("workspace_uuid")
        and request.get("session_revision") == readback.get("revision")
        and outcome.get("schema") == "podway.stage-transition-result/v3"
        and outcome.get("transition") == "complete"
        and outcome.get("from_graph_node_id") == FINAL_ASSESSMENT
        and outcome.get("to_graph_node_id") == "epic-goal-proof-decision"
        and known(proof_attempt)
        and outcome.get("to_attempt_id") == proof_attempt,
        "original final reuse completion did not enter this proof",
    )
    return items, any(op["record"] != expected[op["item_id"]] for op in operations)


def validation_reuse_proof_attempt(observation):
    proof = "epic-goal-proof-decision"
    current = observation["status"].get("current") or {}
    if current.get("node", {}).get("graph_node_id") == proof:
        return current["attempt"]["attempt_id"]
    references = [
        row.get("source_attempt_id")
        for row in observation["guidance"].get("references", [])
        if row.get("source_graph_node_id") == proof and row.get("state") == "resolved"
    ]
    validation_require(
        len(references) == 1 and known(references[0]),
        "final reuse lacks the exact resolved proof attempt",
    )
    return references[0]


class ValidationReuseMismatch(BundleError):
    """An authenticated recording contains a different semantic value."""


def validation_final_reuse(
    repository,
    assignment,
    observation,
    status,
    context,
    client,
    basis,
    basis_pin,
    selection,
    values,
    *,
    recorded=False,
):
    from adaptive_roles import _actor_identity

    entrypoint = epic_entrypoint(assignment)
    binding = installed_package(f"adaptive/reusable/{entrypoint}-validation.yaml")[
        "binding"
    ]
    validation_require(
        native_key(binding)
        == tuple(
            status["procedure"].get(field) for field in ("id", "version", "digest")
        ),
        "final reuse belongs to a different Validation package",
    )
    selected = {(row["placement"], row["item_id"]): row for row in values}
    source = selected.get(("epic-goal-basis", "terminal-candidate-basis"), {})
    assessment = selected.get((FINAL_ASSESSMENT, "original-evidence"), {})
    attempt = (
        assessment.get("attempt_id")
        if recorded
        else status["current"]["attempt"]["attempt_id"]
    )
    coordinator = selection.get("coordinator")
    coordinator_identity = handler_object(
        assignment["target"].get("coordinator_identity"),
        "the issued Coordinator identity",
    )
    issued = handler_pinned_body(repository, selection.get("recording_context"))
    frame = issued.get("procedure", {}).get("native", {})
    expected_revision = (
        handler_pinned_body(repository, selection["record"]["request"])[
            "session_revision"
        ]
        if selection.get("record") is not None
        else status["session"]["revision"]
    )
    validation_require(
        known(attempt)
        and known(coordinator)
        and coordinator == coordinator_identity.get("public_handle")
        and _actor_identity(coordinator_identity, occupant_only=True) is not None
        and issued.get("schema") == "aquarium.orchestration-checkpoint/v3"
        and issued.get("work") == work_identity(assignment)
        and issued.get("target") == basis["target"]
        and issued.get("coordinator_identity") == coordinator_identity
        and frame.get("procedure") == status["procedure"]
        and frame.get("session")
        == {
            "id": status["session"]["id"],
            "revision": expected_revision,
            "lifecycle": "running",
        }
        and frame.get("goal_revision") == status["goal_revision"]
        and frame.get("current", {}).get("node", {}).get("graph_node_id")
        == FINAL_ASSESSMENT
        and frame.get("current", {}).get("attempt", {}).get("attempt_id") == attempt,
        "the final reuse packet needs the current attributed Coordinator recording context",
    )
    report, report_pin = validation_reuse_original(
        repository,
        assignment,
        observation,
        status,
        context,
        client,
        basis,
        selection,
        source_observation={"status": frame},
    )
    rows = validation_reuse_projection(basis, report, observation)
    packet = {
        "schema": FINAL_REUSE_SCHEMA,
        "coordinator": coordinator,
        "coordinator_identity": coordinator_identity,
        "recording_context": selection["recording_context"],
        "work": work_identity(assignment),
        "procedure": status["procedure"],
        "session": status["session"]["id"],
        "goal_revision": status["goal_revision"],
        "attempt": attempt,
        "target": basis["target"],
        "basis": basis_pin,
        "basis_attempt": source.get("attempt_id"),
        "basis_value_digest": source.get("value_digest"),
        "commit": basis["commit"],
        "report": report_pin,
        "original_target": selection["original_target"],
        "origin": {
            key: selection[key]
            for key in (
                "scope",
                "scope_decision",
                "proposal",
                "proposal_attempt",
                "assessment_attempt",
                "relay_attempt",
                "ee_settlement",
                "approved_sources",
            )
        },
        "rows": rows,
    }
    validation_require(
        known(packet["basis_attempt"]) and digest_value(packet["basis_value_digest"]),
        "final reuse lacks the selected terminal basis identity",
    )
    result = {
        "status": "record-reused-assessment",
        "packet": packet,
        "report": report_pin,
        "rows": rows,
        "values": validation_reuse_item_values(packet, report_pin, binding=binding),
    }
    if not recorded:
        return validation_reuse_submission(
            repository, observation, client, status, selection, result, binding=binding
        )
    packet_pin = recorded_artifact(assessment.get("value"))
    report_row = selected.get((FINAL_ASSESSMENT, "evaluator-assessment"), {})
    attribution = original_for_item(
        assignment, context[0], status["session"], assessment
    )
    validation_require(
        attribution["source"]["producer"] == coordinator
        and attribution["source"]["target"] == basis["target"],
        "the selected reuse packet is not the attributed current CO evidence",
    )
    validation_require(
        packet_pin
        and handler_pinned_body(repository, packet_pin) == packet
        and recorded_artifact(report_row.get("value")) == report_pin
        and report_row.get("attempt_id") == attempt
        and selection.get("complete") is not None,
        "the selected CO packet or unchanged EE reference differs from the computed projection",
    )
    items, mismatch = validation_reuse_receipts(
        repository,
        status,
        client,
        selection,
        attempt,
        packet_pin,
        report_pin,
        validation_reuse_item_values(packet, report_pin, packet_pin, binding=binding),
        proof_attempt=validation_reuse_proof_attempt(observation),
    )
    for item in items:
        row = selected.get((FINAL_ASSESSMENT, item["item_id"]), {})
        validation_require(
            row.get("attempt_id") == attempt
            and row.get("value_digest") == item["value_digest"],
            "the computed proof was not the exact recorded final selection",
        )
    if mismatch:
        raise ValidationReuseMismatch(
            "not-established",
            "authenticated final recording differs from current proof",
        )
    result["original_report"] = report
    return result


def validation_projection(
    assignment, observation, basis, report, facts, node, pins, authority, *, reuse=None
):
    from adaptive_roles import _criterion_citations, _criterion_states

    source = "epic-goal-assessment"
    outcome = facts.get((source, "goal-outcome"))
    verdict = facts.get((source, "evaluator-verdict"))
    projected = handler_object(
        report.get("criterion_projection")
        if reuse is None
        else {
            "basis_sha256": pins[0],
            "goal_revision": observation["status"]["goal_revision"],
            "outcome": "achieved",
            "rows": reuse["rows"],
        },
        "the scoped criterion projection",
    )
    assessed = _criterion_states(
        report.get("checkpoint_assessment", {}).get("criteria", report.get("criteria"))
    )
    groups = basis.get("criterion_groups")
    rows = handler_criterion_rows(projected.get("rows"))
    revision = observation["status"]["goal_revision"]
    validation_require(
        isinstance(groups, dict)
        and rows is not None
        and bool(rows)
        and rows.keys() == groups.keys()
        and assessed is not None
        and all(isinstance(parts, list) and parts for parts in groups.values())
        and all(
            isinstance(part, list) and len(part) == 2 and all(map(known, part))
            for parts in groups.values()
            for part in parts
        )
        and {tuple(part) for parts in groups.values() for part in parts}
        == assessed.keys()
        and projected.get("goal_revision") == basis.get("goal_revision") == revision
        and projected.get("basis_sha256") == pins[0]
        and projected.get("outcome") == outcome
        and outcome in {"achieved", "not_achieved", "superseded"}
        and report.get("schema") == "aquarium.evaluator-assessment/v3"
        and report.get("work", {}).get("display_role") == "Epic Evaluator"
        and report.get("authority", {}).get("effects") == []
        and report.get("target", {}).get("candidate")
        == (
            basis.get("target") if reuse is None else reuse["packet"]["original_target"]
        )
        and basis.get("work") == work_identity(assignment)
        and report.get("verdict") == verdict
        and handler_pass(
            facts, source, "evaluator-applicability", "native-criterion-projection"
        ),
        "exact independent report, original coverage and homogeneous projection disagree",
    )
    for item, state in (
        ("evaluator-unmet-criteria", "unmet"),
        ("evaluator-unverified-criteria", "unverified"),
    ):
        reported = facts.get((source, item))
        validation_require(
            type(reported) is int
            and reported == sum(v[0] == state for v in assessed.values()),
            "original EE counts differ from the selected assessment rows",
        )
    achieved = outcome == "achieved"
    superseded = outcome == "superseded"
    boundary = basis.get("boundary")
    validation_require(
        boundary in {"completed", "stopped"}
        and boundary == facts.get(("epic-goal-basis", "completion-boundary"))
        and (
            not achieved
            or boundary == "completed"
            and verdict == "pass"
            and facts[source, "evaluator-unmet-criteria"]
            == facts[source, "evaluator-unverified-criteria"]
            == 0
        ),
        "terminal boundary or achieved verdict and counts conflict",
    )
    if not achieved:
        validation_require(
            isinstance(authority, dict)
            and authority.get("recorded_by") == "coordinator"
            and authority.get("decision")
            == ("superseded" if superseded else "assessed-stop-and-handoff")
            and authority.get("work") == basis["work"]
            and authority.get("target") == basis.get("target")
            and authority.get("goal_revision") == revision
            and authority.get("basis_sha256") == pins[0]
            and authority.get("report_sha256") == pins[1]
            and authority.get("preserved_commit") == basis.get("commit"),
            "original actual disposition authority is missing or belongs to another assessment",
        )
        # Supersession always needs a user decision. Stops can also preserve a
        # previously authorized Coordinator disposition.
        if superseded or authority.get("source") == "user":
            handler_user_record(assignment, authority)
        else:
            originals = assignment["authority"].get("validation_dispositions", [])
            validation_require(
                isinstance(originals, list)
                and originals.count(authority) == 1
                and authority.get("source") == "coordinator",
                "stop authority is not original",
            )
    expected = (
        {"not_applicable"}
        if superseded
        else {"satisfied"}
        if achieved
        else {"satisfied", "unsatisfied"}
    )
    validation_require(
        all(row["status"] in expected for row in rows.values())
        and (
            achieved
            or superseded
            or any(row["status"] == "unsatisfied" for row in rows.values())
        ),
        "criterion mode does not determine the selected outcome",
    )
    for name, row in rows.items():
        cited = row["evidence"] + row["items"]
        validation_require(
            (not cited if superseded else bool(cited))
            and len(cited) <= 4
            and len(set(cited)) == len(cited)
            and (
                superseded
                or (row["status"] == "satisfied")
                == all(
                    assessed[tuple(part)][0] in {"met", "not-applicable"}
                    for part in groups[name]
                )
            )
            and (
                node != "epic-goal-outcome"
                or _criterion_citations(row, observation["guidance"], observation)
            ),
            "criterion citations or current evidence status do not match their original rows",
        )
    return {
        "outcome": outcome.replace("_", "-"),
        "criteria": list(rows.values()),
        "basis_sha256": pins[0],
        "report_sha256": pins[1],
        "preserved_commit": basis.get("commit"),
    }


def validation_verified_boundary(
    repository, assignment, basis, boundary, status=None, checkpoint=None
):
    validation_require(
        basis.get("boundary") == boundary,
        "manual entry cannot select or upgrade a boundary",
    )
    packet = basis.get("closeout")
    preserved = basis.get("commit")
    if boundary == "stopped" and preserved is None:
        return
    existing = preserved is not None
    control = validation_closeout(
        repository, assignment, packet, applied=True, existing=existing
    )
    if not existing:
        validation_require(
            control["mode"] == "no-change",
            "completed root lacks actual settled closeout",
        )
        return
    snapshot = packet["snapshot"]
    receipt = handler_object(
        packet.get("original_commit"), "the original verified closeout commit"
    )
    validation_require(
        preserved == receipt
        and receipt.get("commit") == snapshot["commit"]
        and receipt.get("parent") == snapshot["base"]
        and receipt.get("tree") == snapshot["tree"]
        and receipt.get("paths") == packet["proposal"]["paths"]
        and receipt.get("effect_verified") is True
        and receipt.get("grant") == control["grant"]["id"]
        and known(receipt.get("operation"))
        and receipt.get("operation") == control["grant"].get("consumed_by")
        and receipt.get("acceptance_sha256")
        == sha256(canonical_json(packet["acceptance"])),
        "post-hook original commit or consumption differs",
    )
    if epic_entrypoint(assignment) == "epic-squad":
        squad_commit_approval(
            repository, assignment, packet, packet["proposal"]["paths"], existing=True
        )
        handler_member_git_identity(repository, receipt, assignment["work"], "none")
    if status is not None:
        operation = handler_operation(
            checkpoint, status, "commit", control["grant"]["id"], historical=True
        )
        validation_require(
            operation.get("operation") == receipt["operation"]
            and operation["state"] == "settled-verified"
            and handler_original_operation_result(
                repository, operation, "commit_resolution"
            )
            == packet,
            "actual settled original closeout operation differs",
        )


def validation_review_scope(repository, assignment, basis, ordinal):
    if type(ordinal) is not int or ordinal < 1:
        raise BundleError(
            "not-established", "Exact Validation review ordinal is required"
        )
    scope = handler_object(basis.get("review_scope"), "the exact due review scope")
    review = assignment["authority"]["review"]
    audit = handler_pinned_body(repository, basis.get("current_audit"))
    validation_require(
        scope.get("work") == audit.get("work") == work_identity(assignment)
        and scope.get("candidate")
        == audit.get("candidate")
        == approved_work_target(assignment, "epic-review")
        and audit.get("goal_revision") == scope.get("goal_revision")
        and audit.get("ordinal") == ordinal
        and basis.get("effective_route") == review.get("route")
        and (
            review["route"] != "waived"
            or known(review.get("waiver_authority"))
            and basis.get("waiver_authority") == review["waiver_authority"]
        )
        and audit.get("mode") == ("full-audit" if ordinal <= 3 else "confirmation-only")
        and audit.get("coverage") == "complete"
        and audit.get("scope") == scope,
        "fresh review lacks its exact applicable whole or frozen audit",
    )
    if ordinal > 3:
        frozen = handler_pinned_body(repository, basis.get("frozen_correction"))
        validation_require(
            frozen.get("work") == scope["work"]
            and frozen.get("candidate") == scope["candidate"]
            and frozen.get("ordinal") == ordinal
            and frozen.get("scope") == scope
            and all(
                isinstance(frozen.get(key), list)
                for key in ("triggering_findings", "permitted_delta", "affected_checks")
            )
            and bool(frozen["triggering_findings"])
            and bool(frozen["permitted_delta"]),
            "confirmation lacks the original frozen findings, delta and affected checks",
        )


def validation_review_confirmation(
    repository,
    client,
    assignment,
    status,
    checkpoint,
    basis,
    selected,
    route,
    *,
    retained_session,
):
    receipt = handler_object(
        selected.get("technical_review"), "the settled selected technical review"
    )
    if type(receipt.get("ordinal")) is not int or receipt["ordinal"] <= 4:
        return None
    operation = handler_operation(
        checkpoint, status, "review", receipt["operation"], historical=True
    )
    scope = {
        **basis["review_scope"],
        "candidate": receipt["checked_target"],
        "route": route,
        "ordinal": receipt["ordinal"],
        "kind": receipt["kind"],
        "mode": receipt["mode"],
    }

    def verify(direction, requested_scope, requested_operation):
        validation_require(
            requested_scope == scope and requested_operation == receipt["operation"],
            "the retained confirmation changed its scope or operation",
        )
        native = validation_confirmation_correction(
            repository,
            client,
            assignment,
            status,
            checkpoint,
            basis,
            requested_scope,
            retained_session=retained_session,
        )
        validation_confirmation_link(
            repository, status, checkpoint, operation, direction, native
        )
        return handler_confirmation(
            repository,
            client,
            assignment,
            status,
            operation,
            direction,
            scope,
            checkpoint,
            authorizing_node=native["node"],
            authorizing_target="epic-correction-writer",
            authorizing_option=native["option"],
            authorizing_effect=native["effect"],
        )

    return verify


def validation_correction_origin(
    repository,
    client,
    status,
    checkpoint,
    attempt,
    origin=None,
    *,
    retained_session=False,
    with_record=False,
):
    reservations = handler_object(
        checkpoint.get("validation_decisions"), "the original Decision ledger"
    )
    reservation = handler_object(
        reservations.get(attempt), "the original correction Decision reservation"
    )
    if origin is None and not retained_session:
        request = handler_pinned_body(repository, reservation.get("request"))
        matches = [
            row.get("graph_node_id")
            for row in handler_history(status, "decision_history", client)
            if row.get("graph_node_id") in VALIDATION_CORRECTION_ORIGINS
            and row.get("attempt_id") == request.get("attempt_id")
        ]
        validation_require(
            len(matches) == 1, "the original correction Decision is unavailable"
        )
        origin = matches[0]
    option, effect = VALIDATION_CORRECTION_ORIGINS.get(origin, (None, None))
    native = validation_forward_receipt(
        repository,
        client,
        status,
        checkpoint,
        origin,
        option,
        next_node="epic-correction-writer",
        next_attempt=attempt,
        effect=effect,
        item=("stop-kind", "choice", "not-applicable") if effect == "rework" else None,
        retained_session=retained_session,
    )
    return {
        "node": native["node"],
        "option": native["option"],
        "effect": native["effect"],
        "authorizing_request": reservation["request"],
        "authorizing_target_attempt": attempt,
        "authorizing_with_observation": native["with_observation"],
        **({"record": native["record"]} if with_record else {}),
    }


def validation_confirmation_link(
    repository, status, checkpoint, reservation, direction, native
):
    mode = reservation.get("authorizing_with_observation")
    validation_require(
        known(reservation.get("reference"))
        and reservation.get("authorizing_request") == native["authorizing_request"]
        and reservation.get("authorizing_target_attempt")
        == native["authorizing_target_attempt"]
        and (
            "authorizing_with_observation" not in reservation
            or type(mode) is bool
            and (mode is native["authorizing_with_observation"])
        ),
        "the confirmation does not use the original correction transition or receipt mode",
    )
    request = handler_pinned_body(repository, native["authorizing_request"])
    handler_confirmation_owner(
        repository,
        checkpoint,
        status["session"]["id"],
        reservation,
        direction["reference"],
        request,
    )


def validation_settled_correction(repository, assignment, status, checkpoint, use):
    direction = handler_user_record(assignment, use.get("direction"))
    record = handler_operation(
        checkpoint, status, "correction", use.get("operation"), historical=True
    )
    result = handler_original_operation_result(
        repository, record, "correction_resolution"
    )
    owners = [
        row
        for row in checkpoint["handler_operations"]
        if row.get("kind") == "correction"
        and row.get("session_id") == status["session"]["id"]
        and row.get("goal_revision") == status["goal_revision"]
        and row.get("authority") == direction["reference"]
    ]
    scope = handler_object(
        direction.get("scope"), "the original one-shot correction scope"
    )
    validation_require(
        record["state"] == "settled-verified"
        and owners == [record]
        and record.get("scope") == scope
        and direction.get("decision") == "fix-and-review"
        and direction.get("source") == "user"
        and direction.get("consumed") is False
        and direction.get("consumption") is None
        and scope.get("work") == work_identity(assignment)
        and scope.get("goal_revision") == status["goal_revision"]
        and known(record.get("writer_attempt"))
        and use.get("operation") == record.get("operation")
        and known(use.get("operation"))
        and result
        == {
            "direction": direction["reference"],
            "scope": scope,
            "operation": use["operation"],
            "execution_settled": True,
            "descendants_settled": True,
        },
        "the next confirmation lacks its separately settled one-shot correction",
    )
    return record["writer_attempt"], scope


def validation_confirmation_correction(
    repository,
    client,
    assignment,
    status,
    checkpoint,
    basis,
    exact,
    *,
    retained_session=False,
):
    use = handler_object(
        basis.get("original_correction_use"), "the separate spent correction direction"
    )
    attempt, scope = validation_settled_correction(
        repository, assignment, status, checkpoint, use
    )
    validation_require(
        scope.get("next_confirmation") == exact,
        "the next confirmation lacks its separately settled one-shot correction",
    )
    return validation_correction_origin(
        repository,
        client,
        status,
        checkpoint,
        attempt,
        retained_session=retained_session,
    )


def validation_confirmation_ready(
    repository, client, assignment, status, checkpoint, basis, reservation, exact
):
    direction = handler_user_record(assignment, basis.get("confirmation_authority"))
    reference = handler_review_authority(direction, exact, used=False)
    native = validation_confirmation_correction(
        repository, client, assignment, status, checkpoint, basis, exact
    )
    validation_require(
        reservation.get("scope") == exact and reservation.get("authority") == reference,
        "the one-shot confirmation is reserved to a different operation",
    )
    validation_confirmation_link(
        repository, status, checkpoint, reservation, direction, native
    )


def validation_trace_original(
    repository, assignment, observation, context, client, attempt, *, successor=None
):
    return validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        attempt["graph_node_id"],
        client,
        attempt_id=attempt["attempt_id"],
        historical_attempt=attempt,
        successor=successor,
    )


def validation_history_policy(
    repository, assignment, observation, context, client, issue, before
):
    status = observation["status"]
    original = handler_object(
        issue.get("review_original"), "the original policy selection"
    )
    policy = handler_object(
        issue.get("policy-not-required"), "the original review policy"
    )
    trace = {
        row["attempt_id"]: row
        for window in ("stale_attempt_history", "current_trace_history")
        for row in handler_history(status, window, client)
        if row.get("lifecycle") == "completed"
        and row.get("goal_revision") == status["goal_revision"]
        and row["trace_sequence"] < before
    }
    producer = handler_object(
        trace.get(policy.get("attempt")), "the original policy producer"
    )
    validation_require(
        producer["graph_node_id"] == "epic-review-not-required",
        "Policy evidence belongs to a different native producer",
    )
    routes = [
        row
        for row in handler_history(status, "decision_history", client)
        if row.get("graph_node_id") == "epic-review-route"
        and row.get("goal_revision") == status["goal_revision"]
        and row["trace_sequence"] < producer["trace_sequence"]
    ]
    validation_require(
        bool(routes)
        and routes[0].get("option_id") == "not-required"
        and routes[0].get("target_graph_node_id") == producer["graph_node_id"],
        "Historical policy lacks its original native Decision",
    )
    selected, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        producer["graph_node_id"],
        client,
        producer["attempt_id"],
        item="policy-not-required",
        historical_attempt=producer,
        successor=("epic-current-issues", None),
    )
    first = [
        row
        for row in trace.values()
        if row["graph_node_id"] == "epic-first-view-basis"
        and row["trace_sequence"] < producer["trace_sequence"]
    ]
    validation_require(
        bool(first), "The original independent first view is unavailable"
    )
    first_view = max(first, key=lambda row: row["trace_sequence"])
    pin = validation_scoped_original(
        context[0],
        first_view["graph_node_id"],
        status["session"]["id"],
        work_identity(assignment),
        attempt_id=first_view["attempt_id"],
        item_id="original-evidence",
    )["artifact"]
    first, _ = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        [],
        first_view["graph_node_id"],
        client,
        first_view["attempt_id"],
        historical_attempt=first_view,
    )
    validation_require(
        first.get("composition", {}).get("target") == policy["candidate"],
        "Historical policy differs from its independent first-view candidate",
    )
    expected = squad_review_policy(
        assignment, status, original["basis"], pin, producer["attempt_id"]
    )
    validation_require(
        original.get("path") == "policy-not-required"
        and original.get("selected") == selected == policy
        and issue.get("technical_review") is None,
        "The restored policy differs from its original selection",
    )
    control, _, _ = validation_selected_review(
        repository,
        client,
        assignment,
        status,
        context[0],
        original["basis"],
        selected,
        "not-required",
        original["path"],
        policy=expected,
    )
    return control["policy-not-required"]


def validation_history_review(
    repository, assignment, observation, context, client, before
):
    status = observation["status"]
    # Use both windows. Declared restore invalidates the producer's native
    # selection, while its settled review and consumed direction remain facts.
    matches = [
        row
        for window in ("current_trace_history", "stale_attempt_history")
        for row in handler_history(status, window, client)
        if row.get("graph_node_id") == "epic-current-issues"
        and row["trace_sequence"] < before
        and row.get("goal_revision") == status["goal_revision"]
        and row.get("lifecycle") == "completed"
    ]
    if not matches:
        return None
    producer = max(matches, key=lambda row: row["trace_sequence"])
    issue, _ = validation_trace_original(
        repository,
        assignment,
        observation,
        context,
        client,
        producer,
    )
    if assignment["authority"]["review"]["route"] == "not-required":
        return validation_history_policy(
            repository,
            assignment,
            observation,
            context,
            client,
            issue,
            producer["trace_sequence"],
        )
    review = handler_object(
        issue.get("technical_review"), "the original technical review"
    )
    original = handler_object(
        issue.get("review_original"), "the original review basis and selection"
    )
    basis = handler_object(original.get("basis"), "the original review basis")
    selected = handler_object(
        original.get("selected"), "the original technical review selection"
    )
    control, _, _ = validation_selected_review(
        repository,
        client,
        assignment,
        status,
        context[0],
        basis,
        selected,
        review.get("route"),
        original.get("path"),
    )
    validation_require(
        control["receipt"] == review,
        "the restored review differs from its settled original",
    )
    return review


def validation_trace_producer(trace, node, lower, upper):
    rows = [
        row
        for seq, row in trace.items()
        if lower < seq < upper
        and row["graph_node_id"] == node
        and row["lifecycle"] == "completed"
    ]
    validation_require(bool(rows), f"restore lacks its original {node} attempt")
    return max(rows, key=lambda row: row["trace_sequence"])


def validation_first_view_scope(
    repository,
    assignment,
    observation,
    context,
    client,
    record,
    writer,
    scope,
    attempts,
    *,
    selected_values=None,
    restored_after=0,
):
    source = "epic-first-view-basis"
    decision = "epic-first-view-decision"
    references = record.get("references")
    validation_require(
        isinstance(references, list),
        "first-view Decision lacks its original basis reference",
    )
    rows = [
        row
        for row in references
        if isinstance(row, dict) and row.get("source_graph_node_id") == source
    ]
    validation_require(
        len(rows) == 1, "first-view Decision lacks one exact basis reference"
    )
    reference = rows[0]
    basis_attempt = next(
        (
            row
            for row in attempts
            if row["attempt_id"] == reference.get("source_attempt_id")
        ),
        None,
    )
    validation_require(
        basis_attempt is not None
        and basis_attempt["graph_node_id"] == source
        and reference.get("state") == "resolved"
        and type(reference.get("source_attempt_number")) is int
        and reference["source_attempt_number"] == basis_attempt["attempt_number"]
        and digest_value(reference.get("items_digest"))
        and type(record.get("trace_sequence")) is int
        and restored_after
        < basis_attempt["trace_sequence"]
        < record["trace_sequence"]
        < writer["trace_sequence"],
        "first-view Decision references a missing, stale or foreign basis attempt",
    )
    if selected_values is not None:
        choices = [row for row in selected_values if row["placement"] == source]
        validation_require(
            len(choices) == 1
            and choices[0]["item_id"] == "original-evidence"
            and choices[0]["type"] == "artifact"
            and choices[0]["attempt_id"] == basis_attempt["attempt_id"]
            and choices[0]["attempt_number"] == basis_attempt["attempt_number"],
            "the current Writer did not select the authorizing first-view basis",
        )
    status = observation["status"]
    body, facts = validation_prior_original(
        repository,
        assignment,
        observation,
        context,
        selected_values or [],
        source,
        client,
        attempt_id=basis_attempt["attempt_id"],
        historical_attempt=basis_attempt if writer["validity"] == "stale" else None,
        successor=(decision, None),
        expected_items_digest=reference["items_digest"],
    )
    original = validation_scoped_original(
        context[0],
        source,
        status["session"]["id"],
        work_identity(assignment),
        attempt_id=basis_attempt["attempt_id"],
        item_id="original-evidence",
    )
    findings = body.get("findings")
    validation_require(
        facts.get((source, "first-view-route")) == "owned-correction"
        and body.get("target") == original["source"]["target"] == scope["target"]
        and isinstance(findings, list)
        and bool(findings)
        and all(isinstance(row, dict) and known(row.get("id")) for row in findings)
        and len({row["id"] for row in findings}) == len(findings)
        and sha256(canonical_json(findings)) == scope["findings_sha256"],
        "the Writer reservation differs from the selected first-view candidate or findings",
    )
    return original["artifact"]


def validation_restore(repository, assignment, observation, context, client):
    status = observation["status"]
    decision_node = "epic-correction-postcommit-decision"
    restores = [
        row
        for row in handler_history(status, "rework_history", client)
        if row.get("from_graph_node_id") == decision_node
    ]
    decisions = [
        row
        for row in handler_history(status, "decision_history", client)
        if row.get("graph_node_id") == decision_node
        and row.get("option_id") == "restore"
        and row.get("goal_revision") == status["goal_revision"]
    ]
    if not restores and not decisions:
        return None
    attempts = [
        row
        for window in ("current_trace_history", "stale_attempt_history")
        for row in handler_history(status, window, client)
    ]
    trace = {row["trace_sequence"]: row for row in attempts}
    validation_require(
        len(trace) == len({row["attempt_id"] for row in attempts}) == len(attempts),
        "the historical correction trace contains overlapping attempts",
    )
    restored = None
    seen = set()
    for route in reversed(restores):
        seq = route["trace_sequence"]
        arrival, departure = trace.get(seq), trace.get(seq - 1)
        validation_require(
            arrival is not None
            and departure is not None
            and arrival.get("graph_node_id") == "epic-evidence"
            and arrival.get("attempt_id") == route.get("target_attempt_id")
            and departure.get("graph_node_id") == decision_node
            and departure.get("lifecycle") == "completed"
            and route.get("kind") == "declared"
            and route.get("reactivated") is False
            and route.get("to_graph_node_id") == "epic-evidence",
            "the original correction restore does not match the native trace",
        )
        if arrival["goal_revision"] != status["goal_revision"]:
            continue
        rows = [
            row
            for row in decisions
            if row.get("attempt_id") == departure["attempt_id"]
            and row["trace_sequence"] == seq - 1
        ]
        validation_require(
            len(rows) == 1
            and known(route.get("recorded_at"))
            and all(
                rows[0].get(key) == route.get(key)
                for key in ("reason", "actor", "recorded_at")
            ),
            "the original correction restore Decision differs from its rework record",
        )
        decision = rows[0]
        validation_forward_receipt(
            repository,
            client,
            status,
            context[0],
            decision_node,
            "restore",
            next_node="epic-evidence",
            next_attempt=arrival["attempt_id"],
            effect="rework",
        )
        boundary = restored["sequence"] if restored is not None else 0
        references = [
            row
            for row in decision.get("references", [])
            if row.get("source_graph_node_id") == "epic-correction-postcommit"
            and row.get("state") == "resolved"
        ]
        validation_require(
            len(references) == 1, "restore lacks its actual postcommit selection"
        )
        post = validation_trace_producer(
            trace, "epic-correction-postcommit", boundary, seq - 1
        )
        commit = validation_trace_producer(
            trace, "epic-correction-commit", boundary, post["trace_sequence"]
        )
        validation_require(
            post["attempt_id"] == references[0].get("source_attempt_id")
            and commit["goal_revision"] == status["goal_revision"],
            "the original restore lost its selected postcommit or commit attempt",
        )
        packet, facts = validation_trace_original(
            repository,
            assignment,
            observation,
            context,
            client,
            post,
            successor=(decision_node, None),
        )
        validation_require(
            facts.get(("epic-correction-postcommit", "postcommit-state")) == "restore",
            "the original postcommit producer did not establish restore",
        )
        verified = validation_correction_commit(
            repository,
            assignment,
            status,
            context[0],
            packet,
            existing=True,
            historical_attempt=commit["attempt_id"],
        )
        validation_require(
            verified["status"] == "verified-existing"
            and packet.get("original_commit") == verified["original"],
            "restore needs the actual settled correction commit",
        )
        writer = validation_trace_producer(
            trace, "epic-correction-writer", boundary, commit["trace_sequence"]
        )
        corrected = validation_trace_producer(
            trace, "epic-correct", writer["trace_sequence"], commit["trace_sequence"]
        )
        original, _ = validation_trace_original(
            repository,
            assignment,
            observation,
            context,
            client,
            writer,
            successor=("epic-correct", None),
        )
        delivered, _ = validation_trace_original(
            repository,
            assignment,
            observation,
            context,
            client,
            corrected,
            successor=("epic-focused-check", None),
        )
        handler_check_candidate_state(delivered, "candidate")
        validation_require(
            delivered.get("target", {}).get("candidate")
            == packet["group_result"]["candidate"],
            "the restored commit does not match the original Writer candidate",
        )
        origin = original.get("source_decision")
        scope = handler_object(original.get("scope"), "the historical Writer scope")
        grant = handler_object(original.get("grant"), "the historical Writer grant")
        validation_require(
            origin in VALIDATION_CORRECTION_ORIGINS
            and original.get("writer_attempt") == writer["attempt_id"]
            and scope.get("work") == work_identity(assignment)
            and scope.get("goal_revision") == status["goal_revision"]
            and known(scope.get("target"))
            and grant.get("target") == scope["target"]
            and isinstance(scope.get("paths"), list)
            and grant.get("paths") == scope["paths"]
            and set(verified["original"]["paths"]) <= set(scope["paths"])
            and digest_value(scope.get("findings_sha256"))
            and known(original.get("operation")),
            "the restored correction is outside its original Writer reservation",
        )
        native = validation_correction_origin(
            repository,
            client,
            status,
            context[0],
            writer["attempt_id"],
            origin,
            with_record=origin == "epic-first-view-decision",
        )
        if origin == "epic-first-view-decision":
            validation_first_view_scope(
                repository,
                assignment,
                observation,
                context,
                client,
                native["record"],
                writer,
                scope,
                trace.values(),
                restored_after=boundary,
            )
        review = validation_history_review(
            repository,
            assignment,
            observation,
            context,
            client,
            writer["trace_sequence"],
        )
        if review is not None and review["ordinal"] >= 4:
            used_attempt, used_scope = validation_settled_correction(
                repository, assignment, status, context[0], original
            )
            validation_require(
                used_attempt == writer["attempt_id"] and used_scope == scope,
                "the restored exhausted correction has a different consumed direction",
            )
        seen.add(departure["attempt_id"])
        restored = {
            "sequence": seq,
            "attempt": arrival["attempt_id"],
            "commit": verified["original"],
            "writer_attempt": writer["attempt_id"],
            "review_ordinal": review["ordinal"] if review else None,
        }
    validation_require(
        seen == {row["attempt_id"] for row in decisions}
        and len(seen) == len(decisions),
        "the original restore Decision and rework inventory differ",
    )
    return restored


def validation_writer_control(
    repository, assignment, observation, context, values, originals, client, node
):
    checkpoint, _ = context
    status = observation["status"]
    attempt = status["current"]["attempt"]["attempt_id"]
    if node == "epic-correction-writer":
        packet = checkpoint.get("validation_correction")
        writer_attempt = attempt
    else:
        packet = handler_original(originals, "epic-correction-writer")
        writer_attempt = next(
            row["attempt_id"]
            for row in values
            if row["placement"] == "epic-correction-writer"
        )
    waiting = {
        "status": "blocked",
        "reason": "Current correction authority or original direction is unavailable",
    }
    if packet is None:
        return waiting
    packet = handler_object(packet, "the exact reserved correction")
    scope = handler_object(packet.get("scope"), "the actual correction scope")
    origin = packet.get("source_decision")
    validation_require(
        origin in VALIDATION_CORRECTION_ORIGINS
        and packet.get("writer_attempt") == writer_attempt,
        "the correction reservation has a different native owner",
    )
    first_view = origin == "epic-first-view-decision"
    authorizing = validation_correction_origin(
        repository,
        client,
        status,
        checkpoint,
        writer_attempt,
        origin,
        with_record=first_view,
    )
    grant = handler_object(packet.get("grant"), "the actual scoped Writer grant")
    actual = assignment["authority"].get("writer_grant")
    validation_require(
        grant == actual
        and grant.get("target")
        == scope.get("target")
        == approved_work_target(assignment, "affected-epic")
        and grant.get("paths") == scope.get("paths")
        and bool(scope.get("paths"))
        and scope.get("work") == work_identity(assignment)
        and scope.get("goal_revision") == status["goal_revision"]
        and digest_value(scope.get("findings_sha256"))
        and known(packet.get("operation")),
        "the Writer grant is outside the exact findings, target or paths",
    )
    restored = validation_restore(repository, assignment, observation, context, client)
    reviewed = None
    current_trace = list(handler_history(status, "current_trace_history", client))
    writer = next(
        (row for row in current_trace if row["attempt_id"] == writer_attempt), None
    )
    basis_pin = None
    if (
        restored is not None
        or first_view
        or assignment["authority"]["review"]["route"] == "not-required"
    ):
        validation_require(
            writer is not None and writer["graph_node_id"] == "epic-correction-writer",
            "the current Writer attempt is absent from the native trace",
        )
        if first_view:
            basis_pin = validation_first_view_scope(
                repository,
                assignment,
                observation,
                context,
                client,
                authorizing.pop("record"),
                writer,
                scope,
                current_trace,
                selected_values=values if node == "epic-correction-writer" else None,
                restored_after=restored["sequence"] if restored is not None else 0,
            )
        reviewed = validation_history_review(
            repository,
            assignment,
            observation,
            context,
            client,
            writer["trace_sequence"],
        )
    elif origin == "epic-issues-decision" or any(
        row.get("graph_node_id") == "epic-current-issues"
        and row.get("lifecycle") == "completed"
        for row in current_trace
    ):
        issue, _ = validation_latest_assessment(
            repository,
            assignment,
            observation,
            context,
            client,
            "epic-current-issues",
            item="original-evidence",
        )
        reviewed = handler_object(
            issue.get("technical_review"),
            "the settled review authorizing the correction",
        )
    if reviewed is not None and reviewed.get("route") == "not-required":
        validation_require(
            origin != "epic-issues-decision"
            or reviewed.get("candidate") == scope["target"],
            "The original review policy no longer applies to the approved correction target",
        )
    elif reviewed is not None:
        ordinal = reviewed.get("ordinal")
        validation_require(
            type(ordinal) is int
            and ordinal >= 1
            and (
                origin == "epic-first-view-decision"
                or reviewed.get("findings_sha256") == scope["findings_sha256"]
                and reviewed.get("checked_target") == scope["target"]
            ),
            "the correction reservation has a different review or finding scope",
        )
        if ordinal >= 4:
            if packet.get("direction") is None:
                return waiting
            direction = handler_user_record(assignment, packet["direction"])
            next_review = handler_object(
                scope.get("next_confirmation"), "the exact next frozen confirmation"
            )
            validation_require(
                direction.get("source") == "user"
                and direction.get("decision") == "fix-and-review"
                and direction.get("scope") == scope
                and direction.get("consumed") is False
                and direction.get("consumption") is None
                and known(next_review.get("candidate"))
                and next_review.get("ordinal") == ordinal + 1
                and next_review.get("kind") == "remediation-confirmation"
                and next_review.get("mode") == "confirmation-only"
                and next_review.get("work") == scope["work"]
                and next_review.get("goal_revision") == scope["goal_revision"]
                and next_review.get("route")
                == assignment["authority"]["review"]["route"]
                and next_review.get("permitted_delta") == scope["paths"]
                and next_review.get("finding_digest") == scope["findings_sha256"],
                "the one-shot direction is copied, consumed or outside the next frozen confirmation",
            )
            rows = [
                row
                for row in checkpoint.get("handler_operations", [])
                if row.get("kind") == "correction"
                and row.get("authority") == direction["reference"]
            ]
            validation_require(
                len(rows) == 1
                and rows[0].get("operation") == packet["operation"]
                and rows[0].get("scope") == scope
                and rows[0].get("writer_attempt") == writer_attempt,
                "the one-shot direction has no unique original correction reservation",
            )
            if (
                rows[0].get("state") != "not-submitted"
                or rows[0].get("request") is not None
            ):
                return {
                    "status": "blocked",
                    "reason": "Recover the original one-shot correction",
                    "operation": rows[0],
                }
    if node == "epic-correct":
        grants = assignment["authority"].get("writer_grants")
        writer_scope = assignment["target"].get("writer_scope")
        validation_require(
            isinstance(grants, list)
            and all(isinstance(row, dict) for row in grants)
            and [row for row in grants if row.get("active") is True] == [grant]
            and isinstance(writer_scope, dict)
            and writer_scope.get("paths") == scope["paths"]
            and set(assignment["authority"]["effects"]) == {"work"},
            "the active Writer grant, paths or effects differ from the checked correction",
        )
    return {
        "status": "checked-writer-scope",
        "scope": scope,
        "operation": packet["operation"],
        "authorizing": authorizing,
        **({"first_view_basis": basis_pin} if basis_pin is not None else {}),
    }


def validation_selected_review(
    repository,
    client,
    assignment,
    status,
    checkpoint,
    basis,
    selected,
    route,
    path,
    *,
    policy=None,
):
    if path == "policy-not-required":
        return (
            handler_review_facts(basis, selected, route, path, policy=policy),
            [],
            True,
        )
    receipt = handler_object(
        selected.get("technical_review"), "the exact original settled review"
    )
    original_session = selected.get("original_session", status["session"]["id"])
    retained_session = original_session != status["session"]["id"]
    if retained_session:
        authorized = assignment["authority"].get("validation_review_originals", [])
        link = {
            "session_id": original_session,
            "receipt_sha256": sha256(canonical_json(receipt)),
            "target": basis["review_scope"]["candidate"],
            "work": work_identity(assignment),
        }
        validation_require(
            path == "prior"
            and known(original_session)
            and isinstance(authorized, list)
            and authorized.count(link) == 1,
            "retained review does not have an authorized original session",
        )
        status = {**status, "session": {**status["session"], "id": original_session}}
    ledger = handler_operation(
        checkpoint, status, "review", receipt.get("operation"), historical=True
    )
    validation_require(
        ledger["state"] == "settled-verified"
        and handler_original_operation_result(repository, ledger, "technical_review")
        == receipt,
        "the selected review lacks its exact original operation and result",
    )
    if (
        retained_session
        and type(receipt.get("ordinal")) is int
        and receipt["ordinal"] > 4
    ):
        revision = ledger.get("observed_revision")
        validation_require(
            type(revision) is int and revision >= 1,
            "the retained confirmation has no original session revision fence",
        )
        status = {**status, "session": {**status["session"], "revision": revision}}
    confirmation = validation_review_confirmation(
        repository,
        client,
        assignment,
        status,
        checkpoint,
        basis,
        selected,
        route,
        retained_session=retained_session,
    )
    control = handler_review_facts(
        basis, selected, route, path, confirmation=confirmation
    )
    validation_require(
        control["receipt"]["work"] == work_identity(assignment)
        and control["receipt"]["goal_revision"] == status["goal_revision"],
        "technical review belongs to another work unit",
    )
    rows, clear = handler_findings(repository, assignment, selected, control)
    hardening = handler_low_handoff(repository, assignment, control, selected, rows)
    if hardening is not None:
        _, clear = handler_findings(
            repository, assignment, selected, control, hardening=hardening
        )
    return control, rows, clear


def validation_issue_closeout(
    repository,
    assignment,
    status,
    checkpoint,
    client,
    issue,
    attempt,
    *,
    observation=None,
    context=None,
):
    from adaptive_roles import intake, settle

    if assignment["authority"]["review"]["route"] == "not-required":
        validation_require(
            observation is not None and context is not None,
            "The policy route needs its native closeout selection",
        )
        current = next(handler_history(status, "current_trace_history", client), {})
        validation_history_policy(
            repository,
            assignment,
            observation,
            context,
            client,
            issue,
            current["trace_sequence"],
        )
        return
    original = handler_object(
        issue.get("review_original"), "the exact selected current review"
    )
    basis = handler_object(original.get("basis"), "the selected review basis")
    selected = handler_object(
        original.get("selected"), "the settled selected review result"
    )
    route = assignment["authority"]["review"]["route"]
    control, _, clear = validation_selected_review(
        repository,
        client,
        assignment,
        status,
        checkpoint,
        basis,
        selected,
        route,
        original.get("path"),
    )
    hosted = handler_object(
        issue.get("hosted_assessment"), "the original independent hosted assessment"
    )
    invocation = handler_object(
        checkpoint.get("hosted_review"), "the retained hosted assessment operation"
    )
    report = handler_object(
        invocation.get("original"), "the retained hosted original report"
    )
    frame = handler_object(hosted.get("frame"), "the settled hosted assessment frame")
    validation_require(
        clear
        and hosted.get("status") == "supported"
        and frame.get("session") == status["session"]["id"]
        and frame.get("attempt") == attempt
        and frame.get("goal_revision") == status["goal_revision"]
        and frame.get("placement") == "epic-current-issues"
        and frame.get("target") == basis["review_scope"]["candidate"]
        and frame.get("review_operation") == control["receipt"]["operation"]
        and frame.get("receipt_sha256") == control["receipt_sha256"]
        and known(report.get("body"))
        and hosted.get("report_sha256") == sha256(report["body"].encode()),
        "closeout lacks settled current findings and the applicable independent hosted report",
    )
    reservation = handler_object(
        invocation.get("reservation"), "the issued hosted review operation"
    )
    old_frame = (
        reservation.get("assignment", {}).get("target", {}).get("original_review")
    )
    if old_frame != frame:
        applicability = handler_object(
            invocation.get("applicability"), "retained hosted report applicability"
        )
        validation_require(
            isinstance(old_frame, dict)
            and original.get("path") == "prior"
            and coherent_applicability(
                applicability,
                {
                    "issued": old_frame,
                    "current": frame,
                    "report_sha256": hosted["report_sha256"],
                },
                frozen=True,
            )
            and all(
                old_frame.get(key) == frame[key] for key in frame.keys() - {"attempt"}
            ),
            "the hosted original belongs to a different review attempt",
        )
    report_intake = intake(reservation, report, invocation.get("selection"))
    validation_require(
        report_intake.get("status") == "intaken",
        "hosted original assessment did not settle",
    )
    settled = settle(report_intake["reservation"], invocation.get("settlement"))
    validation_require(
        settled.get("status") == "settled"
        and settled.get("reservation") == hosted.get("original")
        and json.loads(report["body"]).get("verdict") == "pass",
        "hosted original assessment is incomplete or negative",
    )


def validation_due_checks(
    repository, assignment, plan, *, results=None, scope="epic-integration"
):
    candidate = approved_work_target(assignment, scope)
    checks = plan.get("due_checks")
    validation_require(
        known(candidate)
        and plan.get("target") == candidate
        and plan.get("work") == work_identity(assignment)
        and isinstance(checks, list),
        "the check plan does not cover the exact approved integration candidate",
    )
    due = {}
    for check in checks:
        validation_require(
            isinstance(check, dict)
            and known(check.get("id"))
            and check["id"] not in due
            and isinstance(check.get("argv"), list)
            and check["argv"]
            and all(map(known, check["argv"]))
            and isinstance(check.get("coverage"), list)
            and check["coverage"]
            and all(map(known, check["coverage"]))
            and digest_value(check.get("input_sha256")),
            "the due check lacks an exact original input, invocation or coverage",
        )
        due[check["id"]] = check
    if results is None:
        return checks
    validation_require(
        isinstance(results, dict) and results.keys() == due.keys(),
        "the actual check receipts do not cover exactly the due checks",
    )
    observed = []
    for check_id, reference in results.items():
        receipt = handler_pinned_body(repository, reference)
        check = due[check_id]
        validation_require(
            receipt.get("id") == check_id
            and receipt.get("target") == candidate
            and all(
                receipt.get(key) == check[key]
                for key in ("argv", "coverage", "input_sha256")
            )
            and type(receipt.get("exit")) is int
            and artifact_identity(receipt.get("stdout")),
            "the receipt is for a different candidate, invocation, input or coverage",
        )
        raw = receipt["stdout"]
        data = read_regular(repository, Path(raw["path"]))
        validation_require(
            len(data) == raw["bytes"] and sha256(data) == raw["sha256"],
            "check output bytes changed",
        )
        observed.append(receipt)
    return observed


def validation_ui_basis(
    repository,
    assignment,
    inputs,
    attempt,
    *,
    namespace="epic",
    validation_checkpoint=None,
    client=None,
):
    from adaptive_roles import (
        _actor_identity,
        actor_keys,
        current_role_evidence,
        original_author_keys,
    )

    scope = f"{namespace}-delivery"
    target = approved_work_target(assignment, scope)
    validation_require(
        isinstance(inputs, dict)
        and inputs.get("target") == target
        and known(target)
        and inputs.get("basis_attempt") == attempt
        and isinstance(inputs.get("slices"), list)
        and all(
            isinstance(row, dict) and isinstance(row.get("prior", {}), dict)
            for row in inputs["slices"]
        )
        and inputs.keys()
        <= {
            "target",
            "basis_attempt",
            "slices",
            "no_impact_reason",
            "browser_available",
            "reviewer",
            "review_context",
        }
        and ("reviewer" not in inputs or isinstance(inputs["reviewer"], dict)),
        "UI basis does not match the current candidate and native attempt",
    )
    author_keys = set()
    if inputs.get("reviewer") or any(row.get("prior") for row in inputs["slices"]):
        references = current_role_evidence(assignment, scope).get("original_authors")
        author_keys = (
            validation_author_keys(
                repository, assignment, validation_checkpoint, references, client
            )
            if validation_checkpoint is not None
            else original_author_keys(
                assignment["work"], assignment["target"].get("authors"), references
            )
        )
    for row in inputs["slices"]:
        prior = row.get("prior")
        if prior is None:
            continue
        original = handler_object(prior.get("original"), "the prior UI observation")
        reference = prior.get("receipt")
        receipt = handler_pinned_body(repository, reference)
        native = handler_object(
            receipt.get("native"), "the original independent rendered reviewer"
        )
        producer = receipt.get("producer")
        validation_require(
            known(producer)
            and native.get("public_handle") == producer
            and _actor_identity(native) is not None
            and not (actor_keys(native) & author_keys)
            and (
                namespace != "task"
                or known(assignment["work"].get("task"))
                and receipt.get("work") == work_identity(assignment)
            )
            and receipt.get("verified") is True
            and receipt.get("outcome") == "pass"
            and receipt.get("target") == original.get("target")
            and known(receipt.get("receipt_id"))
            and original.get("receipt")
            == {"id": receipt["receipt_id"], "sha256": reference["sha256"]}
            and any(
                all(s.get(key) == original.get(key) for key in UI_SLICE_FIELDS)
                and s.get("outcome") == "pass"
                for s in receipt.get("slices", [])
                if isinstance(s, dict)
            ),
            "prior UI receipt is missing, stale, mismatched or self-authored",
        )
    prepared = dict(inputs)
    if "reviewer" in prepared:
        prepared["reviewer"] = {**prepared["reviewer"], "author_keys": author_keys}
    proof = conditional_ui_review(**prepared)
    return {**proof, "inputs": inputs}


def validation_project_basis(repository, assignment, observation, context, client):
    source = "epic-closeout-assessment"
    report, _, report_pin = validation_latest_assessment(
        repository,
        assignment,
        observation,
        context,
        client,
        source,
        item="original-evidence",
        with_pin=True,
        invalid_report_code="project-relay-conflict",
    )
    _, _, proposal_pin = validation_latest_assessment(
        repository,
        assignment,
        observation,
        context,
        client,
        "epic-promotion-plan",
        item="original-evidence",
        with_pin=True,
    )
    if (
        report["target"].get("candidate")
        != approved_work_target(assignment, "epic-closeout")
        or report["target"].get("closeout_proposal") != proposal_pin
    ):
        raise BundleError(
            "project-relay-conflict",
            "project readiness conflicts with the exact independent closeout assessment",
        )
    return report, report_pin, proposal_pin


def validation_project_relay(basis, relay, option, selected_proposal=None):
    report, report_pin, proposal_pin = basis
    if not (
        (selected_proposal is None or selected_proposal == proposal_pin)
        and relay.get("assessment") == report_pin
        and relay.get("verdict") == report.get("verdict")
        and (
            option in {"record-revision", "integration-gap", "blocked"}
            or option == "ready"
            and report.get("verdict") == report.get("checkpoint_result") == "pass"
        )
    ):
        raise BundleError(
            "project-relay-conflict",
            "project readiness conflicts with the exact independent closeout assessment",
        )


def validation_project_action(repository, observation, basis):
    report, pin, _ = basis
    result = {
        "status": "assessed-original",
        "verdict": report["verdict"],
        "assessment": pin,
    }
    items = observation.get("active_items", [])
    if (
        observation.get("active_items_truncated") is not False
        or observation.get("active_items_total") != len(items)
        or {(item.get("item_id"), item.get("type")) for item in items}
        != {("project-state", "choice"), ("original-evidence", "artifact")}
        or len(items) != 2
        or any(
            item.get("value_truncated") is not False
            or item.get("satisfied") is not True
            or type(item.get("revision")) is not int
            or item["revision"] < 1
            for item in items
        )
    ):
        return result
    values = {item["item_id"]: item["value"] for item in items}
    try:
        relay = handler_pinned_body(
            repository, recorded_artifact(values["original-evidence"])
        )
        validation_project_relay(basis, relay, values["project-state"])
    except BundleError as error:
        return {**result, "reason": str(error)}
    return {
        **result,
        "status": "project-relay-current",
        "option": values["project-state"],
    }


def validation_project_block(observation, reason):
    status = observation["status"]
    current = status["current"]
    if (
        "session.block" not in observation["guidance"].get("allowed_actions", [])
        or current.get("blockers_total") != 0
    ):
        return None
    fences = {
        "session_id": status["session"]["id"],
        "session_revision": status["session"]["revision"],
        "attempt_id": current["attempt"]["attempt_id"],
    }
    recipes = []
    for template in observation.get("mutation_templates", ()):
        if template.get("command") != "session.block":
            continue
        preconditions = template.get("preconditions", {})
        workspace = preconditions.get("workspace_uuid")
        if not known(workspace) or preconditions != {
            **fences,
            "workspace_uuid": workspace,
        }:
            continue
        args = [
            "podway",
            "block",
            "--reason",
            "<reason>",
            "--if-workspace-uuid",
            workspace,
            "--if-session-id",
            fences["session_id"],
            "--if-session-revision",
            str(fences["session_revision"]),
            "--if-attempt",
            fences["attempt_id"],
            "--idempotency-key",
            "<idempotency-key>",
        ]
        if template.get("argv") == args:
            args[3] = reason
            recipes.append({**template, "argv": args})
    return recipes[0] if len(recipes) == 1 else None


def handler_envelope_members(approval, work, plan):
    """Check the approved ordered scope, independently of later execution facts."""
    members = approval.get("members")
    validation_require(
        approval.get("source") == "user"
        and approval.get("decision") == "approved"
        and approval.get("plan") == plan
        and approval.get("work") == {**work, "task": None}
        and isinstance(members, list)
        and bool(members)
        and all(
            isinstance(row, dict)
            and set(row) == {"task", "scope"}
            and known(row["task"])
            and row["scope"] in {"substantive", "mixed", "record-only-closeout"}
            for row in members
        )
        and len({row["task"] for row in members}) == len(members),
        "the original approved Epic plan lacks its exact ordered member scope",
    )
    return members


def handler_member_git_identity(repository, receipt, work, task):
    commit = receipt["commit"]
    validation_require(
        handler_git(repository, "rev-parse", f"{commit}^", f"{commit}^{{tree}}")
        .decode()
        .splitlines()
        == [receipt["parent"], receipt["tree"]],
        "substantive member handoff differs from the exact Git commit",
    )
    message = handler_git(repository, "show", "-s", "--format=%B", commit)
    trailers = (
        handler_git(repository, "interpret-trailers", "--parse", input=message)
        .decode()
        .splitlines()
    )
    for name, expected in (
        ("Aquarium-Workflow", work["workflow_owner"]),
        ("Aquarium-Epic", work["epic"]),
        ("Aquarium-Task", task),
    ):
        validation_require(
            [row for row in trailers if row.partition(":")[0].lower() == name.lower()]
            == [f"{name}: {expected}"],
            "substantive member Git trailers differ from the exact Task, Epic or workflow",
        )


def handler_member_author_origin(repository, member, work, terminal, receipt, client):
    """Read the complete accepted Task inventory from its settled native producers."""
    validation_require(
        client is not None, "member author origin needs native outcome lookup"
    )
    origin = handler_object(
        member.get("author_origin"), "the member's original author evidence"
    )
    status = terminal["result"]["status"]
    owner = work["workflow_owner"].removeprefix("aquarium:")
    goal = installed_package(f"adaptive/reusable/{owner}-goal.yaml")["binding"]
    validation_require(
        native_key(goal)
        == tuple(
            status["procedure"].get(field) for field in ("id", "version", "digest")
        ),
        "Member author origin belongs to a different packaged Goal",
    )
    fences = validation_start_predecessor(
        repository,
        terminal["result"],
        member,
        origin.get("disposition_request"),
        client,
    )

    def completed(node, successor):
        entry = handler_object(origin.get(node), "the completed Task producer")
        attempt = entry.get("attempt_id")
        number = entry.get("attempt_number")
        ref = entry.get("native_completion")
        capture = handler_pinned_body(repository, ref)
        request = handler_object(
            capture.get("request"), "the original completion request"
        )
        validation_require(
            known(attempt)
            and type(number) is int
            and number >= 1
            and request.get("workspace_uuid") == fences["workspace_uuid"],
            "member author producer has a foreign native origin",
        )
        value = handler_completed_artifact(
            repository,
            status,
            {"graph_node_id": node, "attempt_id": attempt, "attempt_number": number},
            {"source": {"item_id": "original-evidence"}, "native_completion": ref},
            client,
            successor=(successor, None),
        )
        return handler_pinned_body(repository, recorded_artifact(value))

    delivery = completed("task-delivery", "task-result-assessment")
    committed = completed("task-commit", "task-postcommit")
    context = handler_object(committed.get("context"), "the accepted member context")
    acceptance = handler_object(
        committed.get("acceptance"), "the original Task acceptance"
    )
    snapshot = handler_object(committed.get("snapshot"), "the accepted Task snapshot")
    verified = handler_object(
        committed.get("original_commit"), "the original committed effect"
    )
    grant = handler_object(committed.get("grant"), "the original consumed Task grant")
    change = handler_object(
        committed.get("change_origin"), "the original accepted Task work"
    )
    authors = handler_object(
        delivery.get("work_authors"), "the original Task delivery authors"
    )
    handles, reports = authors.get("authors"), authors.get("reports")
    accepted_handles = context.get("authors")
    task = member["task"]
    validation_require(
        known(context.get("candidate"))
        and authors.get("target")
        == context["candidate"]
        == acceptance.get("target")
        == snapshot.get("target")
        and acceptance.get("decision") == "approved"
        and context.get("work_unit_kind")
        in {"member-task", "pre-validation-remediation"}
        and change.get("repository") == work["repository"]
        and change.get("epic") == work["epic"]
        and change.get("task") == task
        and change.get("workflow-owner") == work["workflow_owner"]
        and change.get("candidate") == context["candidate"]
        and all(
            verified.get(key) == receipt[key] for key in ("commit", "parent", "tree")
        )
        and verified.get("effect_verified") is True
        and verified.get("acceptance_sha256") == sha256(canonical_json(acceptance))
        and known(verified.get("operation"))
        and known(grant.get("id"))
        and verified.get("grant") == grant["id"]
        and grant.get("consumed_by") == verified["operation"]
        and isinstance(handles, list)
        and bool(handles)
        and all(known(handle) for handle in handles)
        and len(set(handles)) == len(handles)
        and isinstance(accepted_handles, list)
        and all(known(handle) for handle in accepted_handles)
        and len(accepted_handles) == len(handles)
        and set(accepted_handles) == set(handles)
        and isinstance(reports, dict)
        and reports.keys() == set(handles)
        and all(artifact_identity(ref) for ref in reports.values()),
        "member author inventory differs from its original accepted Task delivery or commit",
    )
    proofs = authors.get("investigation_proofs", {})
    validation_require(
        isinstance(proofs, dict) and proofs.keys() <= reports.keys(),
        "Archived investigation proofs differ from the accepted author inventory",
    )
    investigations = {
        handle: handler_archived_investigation(
            repository,
            proof,
            reports[handle],
            handle,
            work,
            task,
            status,
            fences["workspace_uuid"],
            client,
        )
        for handle, proof in proofs.items()
    }
    return reports, investigations


def handler_archived_investigation(
    repository, proof, pin, handle, work, task, status, workspace, client
):
    from adaptive_roles import (
        INVESTIGATION_REFERENCE_PROTOCOL,
        archived_investigator_report,
    )

    fields = {
        "source",
        "artifact",
        "attempt_number",
        "team_attempt_id",
        "native_completion",
        "role_reservation",
    }
    protocol = None
    if isinstance(proof, dict) and "investigation_protocol" in proof:
        fields.add("investigation_protocol")
        protocol = proof["investigation_protocol"]
        validation_require(
            protocol == INVESTIGATION_REFERENCE_PROTOCOL,
            "Archived investigation proof has an invalid protocol",
        )
    validation_require(
        exact_fields(proof, fields)
        and proof["artifact"] == pin
        and source_identity(proof["source"])
        and artifact_identity(proof["native_completion"])
        and type(proof["attempt_number"]) is int
        and proof["attempt_number"] > 0
        and known(proof["team_attempt_id"]),
        "Archived investigator lacks exact selected original proof",
    )
    source = proof["source"]
    validation_require(
        source["work"] == {**work, "task": task}
        and source["producer"] == handle
        and source["session_id"] == status["session"]["id"]
        and source["placement"] == "task-investigate"
        and source["item_id"] == "original-evidence"
        and source["scope"] == "task-investigation",
        "Archived investigator selection is foreign to the accepted member",
    )
    capture = handler_pinned_body(repository, proof["native_completion"])
    request = handler_object(
        capture.get("request"), "the original investigation completion request"
    )
    validation_require(
        request.get("workspace_uuid") == workspace,
        "Archived investigation completion is outside the member workspace",
    )
    value = handler_completed_artifact(
        repository,
        status,
        {
            "graph_node_id": source["placement"],
            "attempt_id": source["attempt_id"],
            "attempt_number": proof["attempt_number"],
        },
        proof,
        client,
        successor=("task-team", proof["team_attempt_id"]),
    )
    validation_require(
        recorded_artifact(value) == pin
        and native_value_digest("artifact", value) == source["value_digest"],
        "Archived investigator report differs from the native selection",
    )
    reservation = proof["role_reservation"]
    report = archived_investigator_report(
        handler_pinned_body(repository, pin), pin, reservation, protocol=protocol
    )
    validate_report_origin(source, report)
    procedure = handler_object(
        report["procedure"]["native"].get("procedure"), "the investigator Procedure"
    )
    validation_require(
        all(
            procedure.get(key) == status["procedure"].get(key)
            for key in ("id", "version", "digest")
        ),
        "Archived investigation procedure differs from the accepted member",
    )
    return report


def validation_author_keys(repository, assignment, checkpoint, references, client=None):
    from adaptive_roles import original_author_keys

    authors = (
        assignment["target"]
        .get("squad", {})
        .get("authors", assignment["target"].get("authors"))
    )
    reports = None
    if assignment["work"].get("task") is None:
        reports = {}
        validation_member_roster(
            repository,
            assignment,
            checkpoint,
            author_reports=reports,
            client=client,
        )
    return original_author_keys(
        assignment["work"], authors, references, member_reports=reports
    )


def validation_member_roster(
    repository,
    assignment,
    checkpoint,
    *,
    predecessor=None,
    start_approval=None,
    base=None,
    author_reports=None,
    client=None,
):
    """Verify substantive member handoffs against the approved order."""
    work = work_identity(assignment)
    approvals = assignment["authority"].get("user_directions", [])
    roster = handler_pinned_body(repository, checkpoint.get("handler_member_roster"))
    members = roster.get("members")
    if not isinstance(members, list) or not all(
        isinstance(member, dict)
        and known(member.get("task"))
        and known(member.get("scope"))
        for member in members
    ):
        raise BundleError("not-established", "Validation member roster is malformed")
    validation_require(
        roster["work"] == work
        and roster.get("plan") == approved_work_target(assignment, "epic-plan")
        and members
        and any(
            entry.get("source") == "user"
            and entry.get("decision") == "approved"
            and entry.get("plan") == roster["plan"]
            and entry.get("work") == work
            and (start_approval is None or entry == start_approval)
            and entry.get("members")
            == [
                {"task": member["task"], "scope": member["scope"]} for member in members
            ]
            for entry in approvals
        )
        and len({member["task"] for member in members}) == len(members),
        "Validation lacks the original approved member roster",
    )
    predecessor_matches = 0
    last = None
    commits = set()
    ancestry = (
        base
        if base is not None
        else handler_git(repository, "rev-parse", "HEAD").decode().strip()
    )
    for member in members:
        if member["scope"] == "record-only-closeout":
            continue
        terminal = handler_pinned_body(repository, member.get("terminal"))
        disposition = handler_pinned_body(repository, member.get("disposition"))
        receipt = handler_pinned_body(repository, member.get("commit"))
        status = terminal["result"]["status"]
        lifecycle = status["session"]
        predecessor_matches += (
            predecessor is not None
            and (lifecycle["id"], member["disposition"]) == predecessor
        )
        validation_require(
            terminal.get("command") == "session.observe"
            and (
                work["workflow_owner"] != "aquarium:epic-squad"
                or native_key(
                    installed_package("adaptive/reusable/epic-squad-goal.yaml")[
                        "binding"
                    ]
                )
                == tuple(
                    status.get("procedure", {}).get(field)
                    for field in ("id", "version", "digest")
                )
            )
            and lifecycle.get("lifecycle") == "completed"
            and status.get("latest_goal_outcome") == "achieved"
            and disposition.get("command") == "session.terminal_disposition"
            and terminal["workspace"]["uuid"] == disposition["workspace"]["uuid"]
            and disposition["result"]["session_id"] == lifecycle["id"]
            and disposition["result"]["session_revision"] == lifecycle["revision"]
            and disposition["result"]["disposition"].get("kind") == "handed_off"
            and receipt.get("task") == member["task"]
            and receipt.get("epic") == work["epic"]
            and receipt.get("workflow") == work["workflow_owner"]
            and receipt.get("reconciled_diff") is True
            and receipt.get("reconciled_identity") is True
            and all(
                isinstance(receipt.get(key), str)
                and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", receipt[key])
                for key in ("commit", "parent", "tree")
            )
            and disposition["result"]["disposition"].get("reference")
            == member["commit"]["path"]
            and not member.get("open_correction"),
            "substantive member is unfinished or lacks its exact terminal handoff",
        )
        commit = receipt["commit"]
        validation_require(
            commit not in commits, "substantive members need distinct Git commits"
        )
        commits.add(commit)
        handler_member_git_identity(repository, receipt, work, member["task"])
        handler_git(repository, "merge-base", "--is-ancestor", commit, ancestry)
        last = member
        if author_reports is not None:
            reports, investigations = handler_member_author_origin(
                repository, member, work, terminal, receipt, client
            )
            if "original_authors" in member:
                validation_require(
                    member["original_authors"] == reports,
                    "member author projection omits or changes its original accepted inventory",
                )
            for handle, pin in reports.items():
                author_reports.setdefault(handle, []).append(
                    (member["task"], pin, investigations.get(handle))
                )
    validation_require(
        predecessor is None or predecessor_matches == 1,
        "Validation cannot archive a predecessor outside the terminal member roster",
    )
    if base is not None:
        validation_require(
            last is not None
            and (predecessor is None or last["disposition"] == predecessor[1]),
            "Validation start needs the last substantive member's disposition",
        )
        return last
    return {"status": "verified-member-roster"}


def validation_start_predecessor(
    repository, observation, member, original_request, client
):
    """Join the terminal slot, handed-off commit, and original native disposition."""
    terminal = handler_pinned_body(repository, member["terminal"])
    disposition = handler_pinned_body(repository, member["disposition"])
    request = handler_pinned_body(repository, original_request)
    status = observation["status"]
    captured = terminal.get("result", {}).get("status", {})
    session = status["session"]
    recorded = disposition["result"]
    handoff = recorded["disposition"]
    workspace = terminal.get("workspace", {}).get("uuid")
    key = request.get("idempotency_key")
    identity = request.get("canonical_identity") or {}
    payload = identity.get("payload") or {}
    fences = {"session_id": session["id"], "session_revision": session["revision"]}
    validation_require(
        known(workspace)
        and known(key)
        and known(handoff.get("summary"))
        and terminal.get("schema") == disposition.get("schema") == "podway.output/v4"
        and terminal["result"].get("schema") == "podway.observation-result/v6"
        and all(
            captured.get(field) == status.get(field)
            for field in (
                "session",
                "procedure",
                "goal_revision",
                "latest_goal_outcome",
            )
        )
        and captured.get("current") is None
        and status.get("current") is None
        and observation.get("guidance") is None
        and session["lifecycle"] == "completed"
        and status.get("latest_goal_outcome") == "achieved"
        and recorded.get("schema") == "podway.terminal-disposition-result/v2"
        and handoff.get("session_revision") == session["revision"]
        and disposition["workspace"]["uuid"] == workspace
        and identity
        == {
            "protocol_major": 1,
            "command": "session.terminal_disposition",
            "workspace_id": workspace,
            "preconditions": fences,
            "payload": {
                "disposition": {
                    name: handoff[name] for name in ("kind", "summary", "reference")
                },
                "actor": payload.get("actor"),
            },
        }
        and request.get("request_digest") == sha256(canonical_json(identity)),
        "Validation start predecessor differs from its original terminal disposition",
    )
    lookup = client.read(
        [
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            workspace,
        ],
        "outcome.lookup",
        {"podway.outcome-lookup-result/v1"},
    )
    outcome = lookup.get("outcome") or {}
    validation_require(
        lookup.get("found") is True
        and lookup.get("idempotency_key") == key
        and outcome.get("scope") == "session"
        and outcome.get("request_digest") == request["request_digest"]
        and outcome.get("response") == disposition,
        "Validation start needs the verified original disposition receipt",
    )
    return {**fences, "workspace_uuid": workspace}


def handler_validation_start(
    repository, roots, qualification, assignment, checkpoint, observation, client, route
):
    """Offer only the approved next Validation start, before archival can happen."""
    from adaptive_admission import selected_source
    from adaptive_suitability import retention_scope

    entrypoint = epic_entrypoint(assignment)
    start = handler_object(
        checkpoint["handler_validation_start"], "Validation start evidence"
    )
    key = start.get("idempotency_key")
    validation_require(
        start.get("state") == "not-submitted"
        and known(key)
        and not qualification.get("pending_operations")
        and not checkpoint.get("pending_operations"),
        "Recover the original Validation start or pending operation before requesting a start",
    )
    approval = handler_user_record(
        assignment, handler_pinned_body(repository, start.get("approval"))
    )
    work = work_identity(assignment)
    plan = approved_work_target(assignment, "epic-plan")
    handler_envelope_members(approval, work, plan)
    read_approved_plan(repository, plan)
    base = assignment["target"].get("base")
    subject_pin = start.get("handler_subject", approval.get("handler_subject"))
    validation_require(
        work["task"] is None
        and isinstance(base, str)
        and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", base)
        and ("base" not in start or start.get("base") == base),
        "Validation start needs the exact current Git base and approved Epic plan",
    )

    def checked_git_basis():
        validation_require(
            handler_git(repository, "rev-parse", "HEAD").decode().strip() == base
            and not handler_git(
                repository, "status", "--porcelain=v1", "-z", "--untracked-files=all"
            ),
            "Validation start needs the approved clean Git base",
        )

    checked_git_basis()
    member = validation_member_roster(
        repository, assignment, checkpoint, start_approval=approval, base=base
    )
    if "member_roster" in approval or "predecessor_disposition" in approval:
        validation_require(
            approval.get("member_roster") == checkpoint.get("handler_member_roster")
            and approval.get("predecessor_disposition") == member["disposition"]
            and approval.get("base") == base
            and approval.get("handler_subject") == subject_pin,
            "Validation start last substantive member or subject differs from the separate exact user approval",
        )
    else:
        validation_require(
            handler_pinned_body(repository, member["commit"])["commit"] == base,
            "Validation start has unexplained Git movement after the last approved member",
        )
    fences = validation_start_predecessor(
        repository, observation, member, start.get("disposition_request"), client
    )
    subject = handler_pinned_body(repository, subject_pin)
    validation_require(
        known(subject.get("root")), "Validation needs its approved retained root"
    )
    retention_scope(
        repository, assignment, client, roots=roots, write_root=subject["root"]
    )
    source_pin = handler_object(subject.get("source"), "the retained Validation source")
    binding_pin = handler_object(
        subject.get("binding"), "the retained Validation binding"
    )
    package = selected_source(
        repository,
        Path(source_pin["path"]),
        roots=roots,
        entrypoint=entrypoint,
        route=route,
        runtime_ready=True,
        client=client,
        binding_path=Path(binding_pin["path"]),
        qualification=qualification,
    )
    retained = package["retention"]
    validation_require(
        epic_package_binding(package["binding"], entrypoint, "validation")
        and retained["status"] == "resolved"
        and retained["bundle_id"] == subject.get("bundle_id")
        and subject.get("entrypoint") == entrypoint
        and subject.get("work") == work
        and subject.get("plan") == plan
        and known(subject.get("task_title"))
        and subject.get("native")
        == {
            "schema": "podway.procedure/v2",
            **{
                field: package["binding"]["procedure"][field]
                for field in ("id", "version", "digest")
            },
        },
        "Validation start subject is not the approved admitted retained package",
    )
    source_path = contained(repository, Path(source_pin["path"]))
    binding_path = contained(repository, Path(binding_pin["path"]))
    retained_path = Path(retained["path"])
    validation_require(
        retained_path
        == contained(repository, Path(subject["root"]))
        / ".local"
        / retained["bundle_id"]
        and source_path == retained_path / "procedure.yaml"
        and binding_path == retained_path / "binding.json",
        "Validation start must use the exact approved retained root",
    )

    def checked_retained_bytes():
        for path, pin, expected in (
            (source_path, source_pin, package["source"]),
            (binding_path, binding_pin, canonical_json(package["binding"])),
        ):
            raw = read_regular(repository, path)
            validation_require(
                raw == expected
                and len(raw) == pin.get("bytes")
                and sha256(raw) == pin.get("sha256"),
                "Validation start retained bytes differ from the approval",
            )

    unfixed = [
        "podway",
        "start",
        "--procedure",
        "<procedure-file>",
        "--expect-procedure-digest",
        "<procedure-digest>",
        "--task",
        "<task>",
        "--if-workspace-uuid",
        fences["workspace_uuid"],
        "--if-session-id",
        fences["session_id"],
        "--if-session-revision",
        str(fences["session_revision"]),
        "--idempotency-key",
        "<idempotency-key>",
    ]
    lookup = client.read(
        [
            "outcome",
            "lookup",
            "--idempotency-key",
            key,
            "--if-workspace-uuid",
            fences["workspace_uuid"],
        ],
        "outcome.lookup",
        {"podway.outcome-lookup-result/v1"},
    )
    validation_require(
        lookup.get("idempotency_key") == key
        and lookup.get("found") is False
        and lookup.get("outcome") is None,
        "Validation start key requires original outcome recovery",
    )
    fresh = client.health()
    validation_require(
        validation_rework_readback(fresh, observation)
        and fresh["status"].get("latest_goal_outcome") == "achieved",
        "Validation start native position changed",
    )
    templates = [
        template
        for template in fresh.get("mutation_templates", [])
        if template.get("command") == "session.start"
        and template.get("argv") == unfixed
        and template.get("preconditions") == fences
        and template.get("authority") == "optimistic_concurrency_only"
        and template.get("idempotency_key_required") is True
        and template.get("requires_explicit_authorization") is True
    ]
    validation_require(
        fresh.get("mutation_templates_truncated") is False and len(templates) == 1,
        "Validation start needs the current native plain-start template",
    )
    checked_retained_bytes()
    checked_git_basis()
    argv = unfixed.copy()
    argv[3], argv[5], argv[7], argv[-1] = (
        source_path.relative_to(repository).as_posix(),
        subject["native"]["digest"],
        subject["task_title"],
        key,
    )
    return {
        "status": "validation-start-ready",
        "bundle_id": retained["bundle_id"],
        "predecessor": {
            "task": member["task"],
            "terminal": member["terminal"],
            "disposition": member["disposition"],
            "commit": member["commit"],
        },
        "approval": start["approval"],
        "execution_binding": {
            "base": base,
            "subject": subject_pin,
            "member_roster": checkpoint["handler_member_roster"],
        },
        "mutation_templates": [{**templates[0], "argv": argv}],
        "dispatch": None,
        "phase_skills": [],
    }


def validation_control(
    repository,
    assignment,
    binding,
    definition,
    observation,
    context,
    values,
    client,
    *,
    read_error=None,
):
    checkpoint, _ = context
    status = observation["status"]
    _, current, _ = native_frame(observation)
    node = current["graph_node_id"]
    attempt_id = status["current"]["attempt"]["attempt_id"]
    slots = binding["nodes"][node].get("role_slots", [])
    if node == "epic-review-route" and read_error is not None:
        return {
            "status": "checked-selection",
            "option": "blocked",
            "reason": str(read_error),
        }
    try:
        facts, originals = handler_control_inputs(
            repository,
            assignment,
            observation,
            context,
            values,
            slots[0]["scope"] if slots else "coordinator",
        )
    except BundleError as error:
        if node == "epic-review-route":
            return {
                "status": "checked-selection",
                "option": "blocked",
                "reason": str(error),
            }
        if node == "epic-goal-proof-decision":
            return {
                "status": "boundary-conflict",
                "option": "boundary-conflict",
                "reason": str(error),
            }
        raise
    if node == "epic-context" and assignment["work"].get("task") is None:
        return validation_member_roster(repository, assignment, checkpoint)
    if node in {"epic-check-direct", "epic-check-support", "epic-check-interpret"}:
        plan = handler_original(originals, "epic-check-plan")
        if node != "epic-check-interpret":
            route = node.removeprefix("epic-check-")
            validation_require(
                plan.get("route") == route,
                "the actual check role differs from the selected plan",
            )
            validation_forward_receipt(
                repository,
                client,
                status,
                checkpoint,
                "epic-check-route",
                route,
                next_node=node,
                next_attempt=attempt_id,
            )
            return {
                "status": "due-factual-checks",
                "checks": validation_due_checks(repository, assignment, plan),
            }
        route = plan.get("route")
        validation_require(
            route in {"reuse", "direct", "support"},
            "the check plan has no verified original route",
        )
        produced = (
            plan
            if route == "reuse"
            else handler_original(originals, f"epic-check-{route}")
        )
        receipts = validation_due_checks(
            repository, assignment, plan, results=produced.get("receipts", {})
        )
        return {"status": "interpret-checks", "receipts": receipts}
    if node in VALIDATION_REVIEW_LEAVES:
        return handler_review_leaf(
            repository,
            client,
            assignment,
            status,
            VALIDATION_REVIEW_LEAVES[node],
            handler_original(originals, "epic-review-basis"),
            checkpoint,
            validation=True,
        )
    if node == "epic-evidence":
        restored = validation_restore(
            repository, assignment, observation, context, client
        )
        return (
            {"status": "restored-correction", **restored}
            if restored is not None
            else None
        )
    if node in {"epic-correction-writer", "epic-correct"}:
        return validation_writer_control(
            repository,
            assignment,
            observation,
            context,
            values,
            originals,
            client,
            node,
        )
    if node == "epic-review-not-required":
        return squad_policy_action(
            repository,
            assignment,
            observation,
            context,
            values,
            client,
            handler_original(originals, "epic-review-basis"),
            "epic",
        )
    if node == "epic-current-issues":
        basis = handler_original(originals, "epic-review-basis")
        route = assignment["authority"]["review"]["route"]
        if route == "not-required":
            selected = handler_original(
                originals, "epic-review-not-required", "policy-not-required"
            )
            control = squad_policy_current(
                repository,
                assignment,
                status,
                client,
                basis,
                selected,
                values,
                originals,
                "epic",
            )
            return {
                "status": "supported",
                "findings": [],
                "findings_clear": True,
                "review-findings-current": "pass",
                "issue-route": "closeout",
                "policy-not-required": control["policy-not-required"],
                "review_original": {
                    "basis": basis,
                    "selected": selected,
                    "path": "policy-not-required",
                },
            }
        if route not in VALIDATION_REVIEW_LEAVES.values():
            raise BundleError(
                "route-unavailable", "Unsupported Validation review route"
            )
        choice = review_route_selection(
            status,
            client,
            "epic",
            {
                "prior-applies": node,
                route: next(
                    leaf
                    for leaf, kind in VALIDATION_REVIEW_LEAVES.items()
                    if kind == route
                ),
            },
            values,
        )
        path = "prior" if choice == "prior-applies" else "fresh"
        selected = (
            handler_object(
                basis.get("prior_review"), "the exact retained review original"
            )
            if path == "prior"
            else handler_original(originals, "epic-review-findings")
        )
        control, findings, clear = validation_selected_review(
            repository,
            client,
            assignment,
            status,
            checkpoint,
            basis,
            selected,
            route,
            path,
        )
        work = handler_original(originals, "epic-first-view-basis")
        hosted = handler_review_dispatch(
            assignment,
            status,
            definition,
            binding,
            control,
            {**selected, "review_scope": basis["review_scope"]},
            checkpoint,
            work,
            node=node,
            client=client,
        )
        return {
            **hosted,
            "findings": findings,
            "findings_clear": clear,
            "technical_review": control["receipt"],
            "review_original": {"basis": basis, "selected": selected, "path": path},
            **(
                {"hosted_assessment": hosted} if hosted["status"] == "supported" else {}
            ),
        }
    if node == "epic-scope-decision":
        source = "epic-scope-basis"
        option = facts.get((source, "scope-route"))
        if option == "record-only-closeout":
            if not handler_pass(facts, source, "record-only-basis-current"):
                option = "blocked"
            else:
                try:
                    scope, _ = validation_prior_original(
                        repository,
                        assignment,
                        observation,
                        context,
                        values,
                        source,
                        client,
                    )
                    validation_record_only(
                        repository, assignment, observation, context, client, scope
                    )
                except BundleError as error:
                    return {
                        "status": "checked-selection",
                        "option": "blocked",
                        "reason": str(error),
                    }
        return {"status": "checked-selection", "option": option}
    if node == "epic-review-route":
        source = "epic-review-basis"
        route = facts.get((source, "review-route"))
        blocked = {"status": "checked-selection", "option": "blocked"}
        if route == "blocked" or not handler_pass(
            facts, source, "review-admission-current"
        ):
            return blocked
        approved_route = assignment["authority"]["review"]["route"]
        try:
            basis, _ = validation_prior_original(
                repository, assignment, observation, context, values, source, client
            )
            validation_require(
                route in {"prior-applies", approved_route},
                "review route differs from issued authority",
            )
            if route == "not-required":
                scope = handler_object(
                    basis.get("review_scope"), "current review scope"
                )
                validation_require(
                    packaged_epic(assignment, binding, "validation")
                    and epic_entrypoint(assignment) == "epic-squad"
                    and basis.get("effective_route") == "not-required"
                    and scope.get("work") == work_identity(assignment)
                    and type(scope.get("goal_revision")) is int
                    and scope["goal_revision"] == status["goal_revision"]
                    and known(scope.get("candidate"))
                    and scope["candidate"]
                    == approved_work_target(assignment, "epic-review"),
                    "Only the approved Squad policy permits not-required",
                )
            elif route == "prior-applies":
                validation_selected_review(
                    repository,
                    client,
                    assignment,
                    status,
                    checkpoint,
                    basis,
                    handler_object(
                        basis.get("prior_review"), "the retained review exact original"
                    ),
                    approved_route,
                    "prior",
                )
            else:
                validation_review_scope(
                    repository, assignment, basis, basis.get("next_ordinal")
                )
        except BundleError as error:
            return {**blocked, "reason": str(error)}
        return {"status": "checked-selection", "option": route}
    if node == "epic-issues-decision":
        source = "epic-current-issues"
        option = facts.get((source, "issue-route"))
        if option == "closeout":
            if not handler_pass(facts, source, "review-findings-current"):
                option = "blocked"
            else:
                issue, _ = validation_prior_original(
                    repository, assignment, observation, context, values, source, client
                )
                producer = next(
                    row["attempt_id"] for row in values if row["placement"] == source
                )
                validation_issue_closeout(
                    repository,
                    assignment,
                    status,
                    checkpoint,
                    client,
                    issue,
                    producer,
                    observation=observation,
                    context=context,
                )
        return {"status": "checked-selection", "option": option}
    if node == "epic-promotion-plan":
        review = originals.get(("epic-current-issues", "original-evidence"))
        scope = handler_original(originals, "epic-scope-basis")
        current = next(handler_history(status, "current_trace_history", client), {})
        routes = [
            row
            for row in handler_history(status, "decision_history", client)
            if row.get("target_graph_node_id") == node
            and row.get("trace_sequence", 0) < current.get("trace_sequence", 0)
            and row.get("goal_revision") == status["goal_revision"]
            and row.get("effect") == "advance"
        ]
        validation_require(
            bool(routes), "promotion lacks an actual native scope or findings decision"
        )
        if routes[0].get("option_id") == "record-only-closeout":
            validation_require(
                routes[0].get("graph_node_id") == "epic-scope-decision",
                "record-only promotion has a different native scope decision",
            )
            selected = next(
                row for row in values if row["placement"] == "epic-scope-basis"
            )
            references = [
                row
                for row in routes[0].get("references", [])
                if row.get("source_graph_node_id") == "epic-scope-basis"
                and row.get("state") == "resolved"
                and row.get("source_attempt_id") == selected["attempt_id"]
            ]
            validation_require(
                len(references) == 1,
                "promotion selected a different record-only scope basis",
            )
            validation_record_only(
                repository, assignment, observation, context, client, scope
            )
        else:
            validation_require(
                routes[0].get("graph_node_id") == "epic-issues-decision"
                and review is not None,
                "promotion has no actual selected review settlement",
            )
            source = "epic-current-issues"
            producer = next(
                row["attempt_id"] for row in values if row["placement"] == source
            )
            validation_issue_closeout(
                repository,
                assignment,
                status,
                checkpoint,
                client,
                review,
                producer,
                observation=observation,
                context=context,
            )
        return {"status": "promotion-basis-current"}
    if node == "epic-integration-assessment":
        plan, _, pin = validation_latest_assessment(
            repository,
            assignment,
            observation,
            context,
            client,
            "epic-check-plan",
            item="original-evidence",
            with_pin=True,
        )
        return {
            "status": "assess-current",
            "integration_check_plan": pin,
            "checks": validation_due_checks(repository, assignment, plan),
        }
    if node == "epic-closeout-assessment":
        source = "epic-promotion-plan"
        proposal = handler_original(originals, source)
        shared = proposal.get("shared_original_assignment")
        if shared is not None:
            validation_shared_assignment(repository, shared)
        selected = next(
            row
            for row in values
            if row["placement"] == source and row["item_id"] == "original-evidence"
        )
        return {
            "status": "assess-current",
            "closeout_proposal": recorded_artifact(selected["value"]),
        }
    if node in {
        "epic-project-review",
        "epic-project-decision",
        "epic-master-acceptance",
    }:
        source = "epic-project-review"
        if node == source:
            basis = validation_project_basis(
                repository, assignment, observation, context, client
            )
            pins = {
                row["placement"]: recorded_artifact(row["value"])
                for row in values
                if row["item_id"] == "original-evidence"
            }
            validation_require(
                pins.get("epic-closeout-assessment") == basis[1]
                and pins.get("epic-promotion-plan") == basis[2],
                "the active relay references another original assessment or proposal",
            )
            return validation_project_action(repository, observation, basis)
        option = facts.get((source, "project-state"))
        selected_proposal = None
        try:
            if node == "epic-project-decision":
                relay, _ = validation_prior_original(
                    repository,
                    assignment,
                    observation,
                    context,
                    values,
                    source,
                    client,
                    invalid_report_code="project-relay-conflict",
                )
            else:
                relay = handler_original(originals, source)
                selected_proposal = next(
                    recorded_artifact(row["value"])
                    for row in values
                    if row["placement"] == "epic-promotion-plan"
                    and row["item_id"] == "original-evidence"
                )
            basis = validation_project_basis(
                repository, assignment, observation, context, client
            )
            validation_project_relay(
                basis,
                relay,
                option if node == "epic-project-decision" else "ready",
                selected_proposal,
            )
        except BundleError as error:
            if (
                node == "epic-master-acceptance"
                or error.code != "project-relay-conflict"
            ):
                raise
            reason = (
                "Settled project relay conflicts with the original closeout evidence: "
                + str(error)
            )
            return {
                "status": "project-relay-conflict",
                "reason": reason,
                "block": validation_project_block(observation, reason),
            }
        if node == "epic-master-acceptance":
            validation_forward_receipt(
                repository,
                client,
                status,
                checkpoint,
                "epic-project-decision",
                "ready",
                next_node=node,
                next_attempt=attempt_id,
            )
            return {"status": "ready-for-actual-acceptance"}
        return {"status": "checked-selection", "option": option}
    if node == "epic-first-view-basis":
        source = "epic-integration-assessment"
        report = handler_original(originals, source)
        selected = next(
            row
            for row in values
            if row["placement"] == source and row["item_id"] == "original-evidence"
        )
        original = original_for_item(
            assignment, checkpoint, status["session"], selected
        )
        validation_independent_assessment(original, report)
        validation_require(
            report["target"].get("candidate")
            == approved_work_target(assignment, "epic-closeout"),
            "the independent current report belongs to a different candidate",
        )
        return {
            "status": "assessed-original",
            "verdict": report["verdict"],
            "assessment": original["artifact"],
        }
    if node == "epic-record-check":
        applied = handler_original(originals, "epic-apply-records")
        accepted = handler_original(originals, "epic-master-acceptance")
        proposal = handler_original(originals, "epic-promotion-plan")
        validation_require(
            applied.get("proposal") == accepted.get("proposal") == proposal
            and applied.get("acceptance") == accepted.get("acceptance"),
            "applied claim changed the exact accepted proposal or authority",
        )
        try:
            proof = validation_closeout(repository, assignment, applied, applied=True)
        except BundleError as error:
            if error.code != "source-drift":
                raise
            return {
                "status": "record-defect",
                "record-state": "record-defect",
                "reason": str(error),
            }
        return {"status": "record-basis-current", "record-state": "current", **proof}
    if node in {
        "epic-focused-check",
        "epic-correction-assessment",
        "epic-correction-basis",
    }:
        source = "epic-correct"
        original = handler_original(originals, source)
        choice_owner = {
            "epic-focused-check": source,
            "epic-correction-assessment": "epic-focused-check",
            "epic-correction-basis": "epic-correction-assessment",
        }[node]
        state = facts.get((choice_owner, "candidate-state"))
        handler_check_candidate_state(original, state)
        if state == "no-candidate":
            settlement = handler_object(
                original.get("settlement"), "the original correction settlement"
            )
            if (
                settlement.get("execution_settled") is not True
                or settlement.get("descendants_settled") is not True
            ):
                return {
                    "status": "blocked",
                    "original_failure": original,
                    "reason": "The original correction or its descendants remain unsettled",
                }
            validation_require(
                all(
                    value in {"no-candidate", "unavailable"}
                    for (_, name), value in facts.items()
                    if name in {"candidate-state", "assessment-state"}
                ),
                "copied candidate or assessment state contradicts the exact correction source",
            )
            return {
                "status": "no-candidate",
                "candidate-state": state,
                "assessment-state": "unavailable",
                "check-state": "not-designed-not-run",
                "original_failure": original,
            }
        target = approved_work_target(assignment, node)
        validation_require(
            known(target) and original.get("target", {}).get("candidate") == target,
            "the actual selected correction is for a different candidate",
        )
        if node == "epic-correction-assessment":
            checked = handler_original(originals, "epic-focused-check")
            validation_require(
                checked.get("target", {}).get("candidate") == target
                and facts.get(("epic-focused-check", "check-state"))
                in {"applicable-results", "executed"},
                "current correction assessment is missing the exact focused check",
            )
            focus = next(
                row
                for row in values
                if row["placement"] == "epic-focused-check"
                and row["item_id"] == "original-evidence"
            )
            group = validation_group_scope(
                repository, assignment, checked, recorded_artifact(focus["value"])
            )
            return {"status": "candidate-current", "correction_group": group}
        if node == "epic-correction-basis":
            available = facts.get(("epic-correction-assessment", "assessment-state"))
            if available == "unavailable":
                return {"status": "assessment-unavailable"}
            validation_require(
                available == "available", "independent affected report is unavailable"
            )
            result = validation_assessed_group(
                repository, assignment, observation, context, client
            )
            return {"status": "group-reviewed", "group_result": result}
        return {"status": "candidate-current"}
    if node in {"epic-apply-records", "epic-closeout-commit"}:
        owner, check = (
            ("epic-master-acceptance", "accepted-closeout-readiness")
            if node == "epic-apply-records"
            else ("epic-record-check", "current-closeout-readiness")
        )
        packet = handler_original(originals, owner)
        predecessor, option = (
            ("epic-master-decision", "accepted")
            if node == "epic-apply-records"
            else ("epic-record-decision", "current")
        )
        entry = next(handler_history(status, "current_trace_history", client), {})
        repair = node == "epic-apply-records" and any(
            row.get("target_attempt_id") == attempt_id
            and row.get("trace_sequence") == entry.get("trace_sequence")
            and row.get("from_graph_node_id") == "epic-record-decision"
            and row.get("to_graph_node_id") == node
            and row.get("kind") == "declared"
            and row.get("reactivated") is False
            for row in handler_history(status, "rework_history", client)
        )
        validation_forward_receipt(
            repository,
            client,
            status,
            checkpoint,
            "epic-record-decision" if repair else predecessor,
            "record-defect" if repair else option,
            next_node=node,
            next_attempt=attempt_id,
            item=("stop-kind", "choice", "not-applicable"),
            effect="rework" if repair else "advance",
        )
        if node == "epic-closeout-commit":
            accepted = handler_original(originals, "epic-master-acceptance")
            validation_require(
                packet["proposal"] == accepted["proposal"]
                and packet["acceptance"] == accepted["acceptance"],
                "record commit claim differs from Master accepted proposal",
            )
        validation_require(
            handler_pass(facts, owner, check),
            "selected closeout readiness did not pass",
        )
        validation_closeout_selection(
            repository,
            facts,
            owner,
            packet,
            grant_capture=node == "epic-closeout-commit",
        )
        if node == "epic-closeout-commit" and packet.get("grant") is not None:
            grant = packet["grant"]
            operation = handler_operation(checkpoint, status, "commit", grant["id"])
            if operation["state"] not in {"not-submitted", "settled-verified"} or (
                operation["state"] == "not-submitted"
                and operation.get("request") is not None
            ):
                return {"status": "recover-original", "operation": operation}
            if operation["state"] == "settled-verified":
                original = handler_original_operation_result(
                    repository, operation, "commit_resolution"
                )
                validation_require(
                    original["proposal"] == packet["proposal"]
                    and original["acceptance"] == packet["acceptance"]
                    and original.get("squad_commit") == packet.get("squad_commit")
                    and original["grant"].get("consumed_by")
                    == operation.get("operation"),
                    "settled claim changed the accepted proposal or operation",
                )
                validation_verified_boundary(
                    repository,
                    assignment,
                    {
                        "boundary": "completed",
                        "closeout": original,
                        "commit": original["original_commit"],
                    },
                    "completed",
                )
                return {
                    "status": "verified-existing",
                    "mode": "verified-existing",
                    "original": original["original_commit"],
                }
        if repair:
            validation_require(
                packet["proposal"]["closeout-effect"] == "records-due",
                "record repair must preserve the accepted nonempty proposal",
            )
            # An interrupted application can hold a mix of the exact approved
            # preimages and postimages. A third value stops at its current owner.
            control = validation_closeout(repository, assignment, packet, repair=True)
        else:
            control = validation_closeout(
                repository, assignment, packet, applied=node == "epic-closeout-commit"
            )
        validation_require(
            control["mode"]
            == (
                "no-change"
                if facts[owner, "closeout-effect"] == "no-change"
                else "new-commit"
            ),
            "selected closeout lane disagrees with the actual original proof",
        )
        if (
            node == "epic-closeout-commit"
            and control["mode"] == "new-commit"
            and epic_entrypoint(assignment) == "epic-squad"
        ):
            control["approval"] = squad_commit_approval(
                repository, assignment, packet, packet["proposal"]["paths"]
            )
        return {"status": control["mode"], **control}
    if node == "epic-postcommit":
        prior = handler_original(originals, "epic-closeout-commit")
        checked = handler_original(originals, "epic-record-check")
        validation_require(
            all(
                checked.get(key) == prior.get(key) for key in ("proposal", "acceptance")
            )
            and all(
                checked["snapshot"].get(key) == prior["snapshot"].get(key)
                for key in ("target", "base", "changes")
            ),
            "postcommit changed the exact original applied claim",
        )
        validation_verified_boundary(
            repository,
            assignment,
            {
                "boundary": "completed",
                "closeout": prior,
                "commit": prior.get("original_commit"),
            },
            "completed",
            status,
            checkpoint,
        )
        return {"status": "verified-postcommit", "commit": prior.get("original_commit")}
    if node == "epic-correction-commit":
        owner = "epic-correction-basis"
        validation_forward_receipt(
            repository,
            client,
            status,
            checkpoint,
            "epic-correction-decision",
            "accepted",
            next_node=node,
            next_attempt=attempt_id,
            item=("stop-kind", "choice", "not-applicable"),
        )
        validation_require(
            handler_pass(facts, owner, "epic-correction-group-current")
            and facts.get((owner, "assessment-state")) == "available",
            "exact independent scoped group proof is not current",
        )
        packet = handler_original(originals, owner)
        validation_require(
            originals.get((owner, "grant-reference")) == packet.get("grant"),
            "native grant reference differs from the exact correction grant",
        )
        validation_group_original(
            repository, assignment, observation, context, client, packet
        )
        return validation_correction_commit(
            repository,
            assignment,
            status,
            checkpoint,
            packet,
        )
    if node == "epic-correction-postcommit":
        packet = handler_original(originals, "epic-correction-commit")
        assessed = handler_original(originals, "epic-correction-basis")
        validation_require(
            all(
                packet.get(key) == assessed.get(key)
                for key in ("proposal", "acceptance", "group_result")
            ),
            "postcommit differs from the original accepted correction group",
        )
        validation_group_original(
            repository, assignment, observation, context, client, assessed
        )
        verified = validation_correction_commit(
            repository, assignment, status, checkpoint, packet, existing=True
        )
        if verified["status"] == "verified-existing":
            return {**verified, "postcommit_evidence": packet}
        return verified
    if node == "epic-correction-postcommit-decision":
        source = "epic-correction-postcommit"
        option = facts.get((source, "postcommit-state"))
        if option == "restore":
            packet, _ = validation_prior_original(
                repository,
                assignment,
                observation,
                context,
                values,
                source,
                client,
            )
            proof = validation_correction_commit(
                repository,
                assignment,
                status,
                checkpoint,
                packet,
                existing=True,
            )
            validation_require(
                proof["status"] == "verified-existing"
                and packet.get("original_commit") == proof["original"],
                "restore needs the actual settled correction commit",
            )
        return {"status": "checked-selection", "option": option}
    if node in VALIDATION_STOPS:
        selection = checkpoint.get("validation_decision")
        if selection is None:
            return {"status": "selection-required"}
        option = selection.get("option")
        validation_require(
            option in {row["id"] for row in definition["options"]},
            "unknown Validation option",
        )
        validation_stop_cause(
            node, facts, option, selection.get("stop-kind"), selection.get("reason")
        )
        if option == VALIDATION_STOPS[node][0]:
            original, original_facts = validation_prior_original(
                repository,
                assignment,
                observation,
                context,
                values,
                VALIDATION_STOPS[node][1],
                client,
            )
            validation_stop_cause(
                node,
                original_facts,
                option,
                selection["stop-kind"],
                selection["reason"],
            )
            validation_stop_original(
                repository,
                assignment,
                observation,
                context,
                client,
                node,
                selection["stop-kind"],
                original,
                before=next(
                    handler_history(status, "current_trace_history", client), {}
                )["trace_sequence"],
            )
        if node == "epic-correction-decision" and option == "accepted":
            packet, original_facts = validation_prior_original(
                repository,
                assignment,
                observation,
                context,
                values,
                "epic-correction-basis",
                client,
            )
            validation_require(
                handler_pass(
                    original_facts,
                    "epic-correction-basis",
                    "epic-correction-group-current",
                )
                and original_facts.get(("epic-correction-basis", "assessment-state"))
                == "available",
                "actual independent group proof did not pass",
            )
            reference = recorded_artifact(
                original_facts.get(("epic-correction-basis", "grant-reference"))
            )
            validation_require(
                reference is not None
                and handler_pinned_body(repository, reference) == packet.get("grant"),
                "accepted correction lost its exact distinct grant reference",
            )
            validation_group_original(
                repository, assignment, observation, context, client, packet
            )
            validation_correction_commit(
                repository, assignment, status, checkpoint, packet, verify_only=True
            )
        elif option in {"accepted", "current"}:
            owner = VALIDATION_STOPS[node][1]
            packet, original_facts = validation_prior_original(
                repository, assignment, observation, context, values, owner, client
            )
            check = (
                "accepted-closeout-readiness"
                if node == "epic-master-decision"
                else "current-closeout-readiness"
            )
            validation_require(
                handler_pass(facts, owner, check), "merged forward proof did not pass"
            )
            validation_closeout(
                repository, assignment, packet, applied=node == "epic-record-decision"
            )
            validation_closeout_selection(
                repository, original_facts, owner, packet, grant_capture=True
            )
        return {
            "status": "checked-selection",
            "option": option,
            "stop-kind": selection["stop-kind"],
        }
    if node == "epic-reopen-handoff":
        packet = validation_reopen(
            assignment, status, checkpoint.get("validation_reopen")
        )
        origin = packet.get("source_decision")
        validation_require(
            origin
            in {
                "epic-first-view-decision",
                "epic-issues-decision",
                "epic-correction-decision",
            },
            "Task reopen is outside the declared decision boundary",
        )
        validation_forward_receipt(
            repository,
            client,
            status,
            checkpoint,
            origin,
            "task-reopen",
            next_node=node,
            next_attempt=attempt_id,
        )
        return {"status": "reopen-handoff-only", "original": packet}
    if node == "epic-stopped-basis":
        active = next(handler_history(status, "current_trace_history", client), {})
        latest = next(
            (
                row
                for row in handler_history(status, "current_trace_history", client)
                if row["trace_sequence"] < active.get("trace_sequence", 0)
            ),
            {},
        )
        decision = latest.get("graph_node_id")
        if decision in VALIDATION_STOPS:
            matches = [
                row
                for row in handler_history(status, "decision_history", client)
                if row.get("attempt_id") == latest["attempt_id"]
            ]
            causes = [
                row
                for row in values
                if row["placement"] == decision and row["item_id"] == "stop-kind"
            ]
            validation_require(
                len(matches) == len(causes) == 1
                and latest["validity"] == "valid"
                and matches[0].get("target_graph_node_id") == node
                and matches[0].get("option_id") == VALIDATION_STOPS[decision][0]
                and causes[0]["attempt_id"] == latest["attempt_id"]
                and known(matches[0].get("reason"))
                and causes[0]["value"] != "not-applicable",
                "the actual settled predecessor did not carry a stop cause",
            )
            owner = VALIDATION_STOPS[decision][1]
            references = [
                row
                for row in matches[0].get("references", [])
                if row.get("source_graph_node_id") == owner
                and row.get("state") == "resolved"
            ]
            validation_require(
                len(references) == 1, "stop does not select its actual producer"
            )
            original, original_facts = validation_prior_original(
                repository,
                assignment,
                observation,
                context,
                [],
                owner,
                client,
                attempt_id=references[0]["source_attempt_id"],
            )
            validation_stop_cause(
                decision,
                original_facts,
                matches[0]["option_id"],
                causes[0]["value"],
                matches[0]["reason"],
            )
            validation_stop_original(
                repository,
                assignment,
                observation,
                context,
                client,
                decision,
                causes[0]["value"],
                original,
                before=latest["trace_sequence"],
            )
            return {"status": "verified-stop-cause", "cause": causes[0]["value"]}
        if decision == "epic-reopen-handoff":
            packet = validation_reopen_readback(
                repository, assignment, status, checkpoint, client, latest, attempt_id
            )
            validation_forward_receipt(
                repository,
                client,
                status,
                checkpoint,
                packet["source_decision"],
                "task-reopen",
                next_node=decision,
                next_attempt=latest["attempt_id"],
            )
            return {
                "status": "verified-task-reopen-stop",
                "boundary": "stopped",
                "original": packet,
            }
        return {"status": "settle-original-stop"}
    if node == "epic-ui-basis":
        interpreted = handler_original(originals, "epic-check-interpret")
        inputs = handler_object(
            interpreted.get("conditional_ui"), "the interpreted current UI basis"
        )
        validation_require(
            inputs.get("target") == interpreted.get("target"),
            "UI interpretation has a different candidate",
        )
        previous = {
            row["attempt_id"]
            for row in values
            if row["placement"] == "epic-check-interpret"
        }
        validation_require(
            inputs.get("basis_attempt") in {None, attempt_id, *previous},
            "the interpreted UI basis is for another native attempt",
        )
        return validation_ui_basis(
            repository,
            assignment,
            {**inputs, "basis_attempt": attempt_id},
            attempt_id,
            validation_checkpoint=checkpoint,
            client=client,
        )
    if node in {"epic-ui-route", "epic-ui-review", "epic-delivery"}:
        if node == "epic-ui-route":
            basis, _ = validation_prior_original(
                repository,
                assignment,
                observation,
                context,
                values,
                "epic-ui-basis",
                client,
                item="ui-basis",
            )
        else:
            basis = handler_original(originals, "epic-ui-basis", "ui-basis")
        route = facts.get(("epic-ui-basis", "ui-route"))
        validation_require(
            basis.get("route") == route,
            "actual UI choice differs from its exact original",
        )
        attempts = {
            row["attempt_id"] for row in values if row["placement"] == "epic-ui-basis"
        }
        validation_require(len(attempts) == 1, "UI basis has no exact native producer")
        inputs = handler_object(basis.get("inputs"), "the original checked UI inputs")
        proof = validation_ui_basis(
            repository,
            assignment,
            inputs,
            next(iter(attempts)),
            validation_checkpoint=checkpoint,
            client=client,
        )
        validation_require(
            proof["route"] == route,
            "the selected UI route has no verified current basis",
        )
        if node == "epic-ui-review":
            validation_require(route == "review", "rendered review was not selected")
        if node != "epic-delivery":
            return {
                "status": "verified-ui-route",
                "route": route,
                **(
                    {
                        "option": {
                            "review": "review",
                            "blocked": "blocked",
                            "reuse": "deliver-with-basis",
                            "not-applicable": "deliver-with-basis",
                        }[route]
                    }
                    if node == "epic-ui-route"
                    else {}
                ),
            }
        if route != "review":
            return proof
        reviewed = next(
            (
                row
                for row in values
                if row["placement"] == "epic-ui-review"
                and row["item_id"] == "ui-review"
            ),
            None,
        )
        source = (
            original_for_item(assignment, checkpoint, status["session"], reviewed)[
                "source"
            ]
            if reviewed
            else None
        )
        return handler_ui_delivery(
            repository,
            assignment,
            observation,
            values,
            basis,
            route,
            originals.get(("epic-ui-review", "ui-review")),
            source,
            namespace="epic",
            validation_checkpoint=checkpoint,
            client=client,
        )
    if node in VALIDATION_ROOT:
        active = next(handler_history(status, "current_trace_history", client), {})
        validation_require(
            active.get("graph_node_id") == node
            and active.get("attempt_id") == status["current"]["attempt"]["attempt_id"]
            and active.get("validity") == "valid",
            "terminal proof current attempt differs",
        )
        boundary, parent = validation_boundary(status, client, active["trace_sequence"])
        if node in {"epic-completed", "epic-not-achieved", "epic-superseded"}:
            terminal = handler_prior_attempt(
                status,
                client,
                {"epic-goal-outcome"},
                active["trace_sequence"],
                include_current=True,
            )
            decisions = [
                row
                for row in handler_history(status, "decision_history", client)
                if row["attempt_id"] == terminal["attempt_id"]
            ]
            validation_require(
                terminal["validity"] == "valid"
                and len(decisions) == 1
                and decisions[0].get("target_graph_node_id") == node
                and decisions[0].get("option_id")
                == node.removeprefix("epic-").replace("completed", "achieved")
                and decisions[0].get("goal_revision") == status["goal_revision"],
                "terminal bookkeeping has no exact current native outcome",
            )
            validation_forward_receipt(
                repository,
                client,
                status,
                checkpoint,
                "epic-goal-outcome",
                decisions[0]["option_id"],
                next_node=node,
                next_attempt=attempt_id,
            )
            return {"status": "settle-terminal-records", "boundary": boundary}
        if node == "epic-goal-basis":
            basis = checkpoint.get("terminal_basis")
            if basis is None:
                return {"status": "basis-required", "boundary": boundary}
            origin = (
                "epic-postcommit" if boundary == "completed" else "epic-stopped-basis"
            )
            selected = handler_original(originals, origin)
            validation_require(
                basis.get("work") == work_identity(assignment)
                and basis.get("goal_revision") == status["goal_revision"]
                and basis.get("target")
                == selected.get("target")
                == approved_work_target(assignment, "epic-goal")
                and basis.get("parent_attempt") == parent["attempt_id"]
                and any(
                    row["placement"] == origin
                    and row["attempt_id"]
                    == parent.get("producer_attempt", parent["attempt_id"])
                    for row in values
                )
                and basis.get("closeout") == selected.get("closeout")
                and basis.get("commit") == selected.get("commit"),
                "terminal basis differs from its actual on-trace original parent",
            )
            validation_verified_boundary(
                repository, assignment, basis, boundary, status, checkpoint
            )
            return {"status": "verified-basis", "basis": basis}
        if node == FINAL_ASSESSMENT:
            selection = checkpoint.get("validation_final_reuse")
            basis = handler_original(
                originals, "epic-goal-basis", "terminal-candidate-basis"
            )
            if selection is None:
                validation_verified_boundary(
                    repository, assignment, basis, boundary, status, checkpoint
                )
                return {"status": "assess-current", "boundary": boundary}
            pin = recorded_artifact(
                facts["epic-goal-basis", "terminal-candidate-basis"]
            )
            return validation_final_reuse(
                repository,
                assignment,
                observation,
                status,
                context,
                client,
                basis,
                pin,
                handler_object(selection, "scoped final reuse"),
                values,
            )
        basis = handler_original(
            originals, "epic-goal-basis", "terminal-candidate-basis"
        )
        report = originals.get((FINAL_ASSESSMENT, "evaluator-assessment"))
        proof = "epic-goal-proof-decision"
        authority = (
            checkpoint.get("root_user_authority")
            if node == proof
            else originals.get((proof, "disposition-authority-reference"))
        )

        def check_projection():
            validation_verified_boundary(
                repository, assignment, basis, boundary, status, checkpoint
            )
            validation_require(
                handler_pass(
                    facts, "epic-goal-assessment", "boundary-authority-current"
                ),
                "current earlier boundary authority did not pass",
            )
            pins = tuple(
                recorded_artifact(facts[key])["sha256"]
                for key in (
                    ("epic-goal-basis", "terminal-candidate-basis"),
                    ("epic-goal-assessment", "evaluator-assessment"),
                )
            )
            reuse = None
            original = report
            if original is None:
                selection = handler_object(
                    checkpoint.get("validation_final_reuse"), "scoped final reuse"
                )
                reuse = validation_final_reuse(
                    repository,
                    assignment,
                    observation,
                    status,
                    context,
                    client,
                    basis,
                    recorded_artifact(
                        facts["epic-goal-basis", "terminal-candidate-basis"]
                    ),
                    selection,
                    values,
                    recorded=True,
                )
                original = reuse["original_report"]
            return validation_projection(
                assignment,
                observation,
                basis,
                original,
                facts,
                node,
                pins,
                authority,
                reuse=reuse,
            )

        if node == proof:
            try:
                verified = check_projection()
            except BundleError as error:
                return {
                    "status": "boundary-conflict",
                    "option": "boundary-conflict",
                    "reason": str(error),
                }
            return {
                "status": "verified",
                **verified,
                "option": "verify-achieved"
                if verified["outcome"] == "achieved"
                else "record-nonachievement",
            }
        if node not in VALIDATION_MANUAL_SOURCES:
            return {"status": "settle-terminal-records"}
        verified = check_projection()
        validation_require(
            handler_pass(facts, proof, "root-proof-current"),
            "settled root proof is no longer current",
        )
        if verified["outcome"] != "achieved":
            validation_require(
                facts.get((proof, "disposition-kind")) == verified["outcome"]
                and handler_pass(facts, proof, "disposition-authority"),
                "actual disposition proof changed",
            )
        if node == "epic-goal-commit-proof" or verified["outcome"] != "achieved":
            validation_forward_receipt(
                repository,
                client,
                status,
                checkpoint,
                proof,
                "verify-achieved"
                if verified["outcome"] == "achieved"
                else "record-nonachievement",
                next_node=node,
                next_attempt=attempt_id,
            )
        if node == "epic-goal-commit-proof":
            return {"status": "verified", **verified}
        if verified["outcome"] == "achieved":
            attachment = handler_original(
                originals, "epic-goal-commit-proof", "verified-commit-proof"
            )
            validation_commit_attachment(attachment, verified)
        return {
            **verified,
            **handler_root_retry(
                repository,
                client,
                observation,
                verified,
                checkpoint.get("native_record_original"),
            ),
        }
    return None


def validation_commit_attachment(attachment, verified):
    validation_require(
        all(
            key in attachment and attachment[key] == verified[key]
            for key in ("basis_sha256", "report_sha256", "preserved_commit")
        ),
        "earlier read-only verified closeout proof differs",
    )


def validation_batch_template(result, rows):
    allowed = (result.get("guidance") or {}).get("allowed_actions", [])
    if not {"goal.assess_criterion", "goal.assess_criteria"}.intersection(allowed):
        return None
    status = result["procedure"]
    fences = {
        "session_id": status["session"]["id"],
        "session_revision": status["session"]["revision"],
        "attempt_id": status["current"]["attempt"]["attempt_id"],
        "goal_revision": status["goal_revision"],
    }
    workspaces = {
        template["preconditions"]["workspace_uuid"]
        for template in result["mutation_templates"]
        if template.get("command") in {"goal.assess_criterion", "goal.assess_criteria"}
        and isinstance(template.get("preconditions"), dict)
        and all(
            template["preconditions"].get(key) == value for key, value in fences.items()
        )
        and known(template["preconditions"].get("workspace_uuid"))
    }
    if len(workspaces) != 1:
        return None
    fences["workspace_uuid"] = next(iter(workspaces))
    return {
        "command": "goal.assess_criteria",
        "argv": ["podway", "goal", "assess-criteria", "--stdin", "--with-observation"],
        "preconditions": fences,
        "stdin_template": canonical_json(
            {
                "schema": "podway.criterion-assessment-many-input/v1",
                **fences,
                "idempotency_key": "<idempotency-key>",
                "assessments": rows,
            }
        ).decode(),
    }


def validation_affordances(
    result,
    *,
    controlled=False,
    option=None,
    retry=False,
    criteria=None,
    no_complete=False,
):
    """Filter both released recipes and their guidance to the checked host authority."""
    batch = validation_batch_template(result, criteria) if criteria else None
    denied = {"session.rework", "goal.revise"}
    if no_complete:
        denied.add("session.complete")
    if controlled:
        denied.update({"goal.assess_criterion", "goal.assess_criteria"})
        if option is None:
            denied.add("session.decide")
        if not retry:
            denied.add("session.retry")

    def eligible(row):
        command = row.get("command")
        if command in denied:
            return False
        if not controlled or command != "session.decide":
            return True
        argv = row.get("argv", [])
        return isinstance(argv, list) and any(
            flag == "--option" and value == option for flag, value in pairwise(argv)
        )

    result["mutation_templates"] = [
        row for row in result["mutation_templates"] if eligible(row)
    ]
    if batch is not None:
        result["mutation_templates"].append(batch)
    elif criteria:
        result["handler_validation"].update(
            status="criteria-fence-required",
            reason="Re-observe the current native criterion request fences",
        )
    guidance = result.get("guidance")
    if not isinstance(guidance, dict):
        return
    guidance = result["guidance"] = dict(guidance)
    if "allowed_actions" in guidance:
        guidance["allowed_actions"] = [
            action for action in guidance["allowed_actions"] if action not in denied
        ]
    if "suggestions" in guidance:
        guidance["suggestions"] = [
            row for row in guidance["suggestions"] if eligible(row)
        ]
    if batch is not None:
        guidance.setdefault("allowed_actions", []).append(batch["command"])
        guidance.setdefault("suggestions", []).append(
            {key: batch[key] for key in ("command", "argv")}
        )
    if controlled and "allowed_option_ids" in guidance:
        guidance["allowed_option_ids"] = [
            choice for choice in guidance["allowed_option_ids"] if choice == option
        ]
    if "allowed_manual_rework_targets" in guidance:
        guidance["allowed_manual_rework_targets"] = []


def carry_squad_channel(result, checkpoint):
    if "pending_operations" in checkpoint:
        pending = checkpoint["pending_operations"]
        validation_require(
            not result.get("pending_operations")
            or result["pending_operations"] == pending,
            "Conflicting original Squad operation inventories",
        )
        result["pending_operations"] = copy.deepcopy(pending)
    native = checkpoint.get("native") or {}
    channel = native.get("squad_channel")
    carried = {
        key: copy.deepcopy(native[key])
        for key in ("squad_channel", "squad_channel_pending")
        if key in native
    }
    if carried:
        result["native"] = carried
    if isinstance(channel, dict) and isinstance(channel.get("invocation"), dict):
        result["channel_invocation"] = copy.deepcopy(channel["invocation"])


def squad_pending_start(
    repository,
    roots,
    qualification,
    assignment,
    checkpoint,
    client,
    *,
    session,
    bootstrap,
    route,
):
    family = assignment["target"]["procedure_plan"]["family"]
    pending = [
        row
        for row in checkpoint.get("pending_operations", [])
        if isinstance(row, dict)
        and (row.get("canonical_identity") or {}).get("command") == "session.start"
    ]
    if not pending:
        return None
    hold = {"status": "hold-start", "checkpoint": checkpoint}
    if (checkpoint.get("native") or {}).get("squad_channel_pending") is not None:
        return hold
    if family not in {"goal", "validation"} or len(pending) != 1:
        return hold
    from adaptive_definitions import definition_id
    from adaptive_suitability import require_squad_planning_approval

    try:
        record = installed_package(f"adaptive/reusable/epic-squad-{family}.yaml")
        binding = record["binding"]
        resolved = resume_selected(
            repository,
            roots,
            binding["procedure"],
            client=client,
            bootstrap=bootstrap,
            qualification=qualification,
        )
        if resolved["binding"] != binding or resolved["source"] != read_package(record):
            return hold
        require_squad_planning_approval(
            repository,
            assignment,
            {
                "family": family,
                "source_sha256": record["source_sha256"],
                "binding_sha256": record["package"]["binding_sha256"],
                "bundle_id": definition_id(binding),
                "native": binding["procedure"],
                "review_route": route,
            },
        )
        original = pending[0]
        recovery = handler_object(
            checkpoint.get("squad_start"), "the approved Squad start subject"
        )
        approval = handler_user_record(
            assignment, handler_pinned_body(repository, recovery.get("approval"))
        )
        subject = handler_pinned_body(repository, recovery.get("subject"))
        work = work_identity(assignment)
        identity = original["canonical_identity"]
        payload = identity["payload"]
        plan = approved_work_target(assignment, "epic-plan")
        retained_path = Path(resolved["path"])
        validation_require(
            approval.get("source") == "user"
            and approval.get("decision") == "approved"
            and approval.get("plan") == plan == subject.get("plan")
            and (
                approval.get("handler_subject") == recovery["subject"]
                or approval.get("planning_basis", {}).get(family, {}).get("bundle_id")
                == resolved["bundle_id"]
            )
            and subject.get("entrypoint") == "epic-squad"
            and subject.get("work") == work
            and subject.get("bundle_id") == resolved["bundle_id"]
            and subject.get("native")
            == {
                "schema": "podway.procedure/v2",
                **dict(zip(("id", "version", "digest"), native_key(binding))),
            }
            and payload
            == {
                "source": {
                    "procedure": (retained_path / "procedure.yaml")
                    .relative_to(repository)
                    .as_posix()
                },
                "task_title": subject["task_title"],
            }
            and recovery.get("idempotency_key") == original.get("idempotency_key"),
            "Pending start differs from the exact approved Squad subject",
        )
        members = [
            row["task"]
            for row in handler_envelope_members(approval, work, plan)
            if row["scope"] != "record-only-closeout"
        ]
        previous = checkpoint.get("procedure")
        predecessor = None
        if previous is None:
            validation_require(
                family == "goal" and members and work["task"] == members[0],
                "Pending first start is outside the approved member order",
            )
        else:
            member = handler_object(
                recovery.get("predecessor"), "the approved predecessor"
            )
            terminal = handler_pinned_body(repository, member.get("terminal"))
            terminal_status = terminal["result"]["status"]
            previous_id = terminal_status["session"]["id"]
            task = member["task"]
            commit = handler_pinned_body(repository, member.get("commit"))
            disposition = handler_pinned_body(repository, member.get("disposition"))
            previous_binding = installed_package(
                "adaptive/reusable/epic-squad-goal.yaml"
            )["binding"]
            native = dict(
                zip(("id", "version", "digest"), native_key(previous_binding))
            )
            validation_require(
                (session is None or session == previous_id)
                and previous == {"session": previous_id, **native}
                and all(
                    terminal_status["procedure"].get(key) == value
                    for key, value in native.items()
                )
                and task in members
                and (
                    family == "validation"
                    and work["task"] is None
                    and task == members[-1]
                    or family == "goal"
                    and members.index(task) + 1 < len(members)
                    and work["task"] == members[members.index(task) + 1]
                )
                and disposition["result"]["disposition"].get("kind") == "handed_off"
                and disposition["result"]["disposition"].get("reference")
                == member["commit"]["path"]
                and commit.get("reconciled_identity") is True
                and commit.get("reconciled_diff") is True
                and commit.get("commit")
                == handler_git(repository, "rev-parse", "HEAD").decode().strip()
                and not handler_git(
                    repository,
                    "status",
                    "--porcelain=v1",
                    "-z",
                    "--untracked-files=all",
                ),
                "Pending successor lacks the approved terminal member and clean commit",
            )
            handler_member_git_identity(repository, commit, work, task)
            if family == "validation":
                validation_member_roster(
                    repository,
                    assignment,
                    checkpoint,
                    predecessor=(previous_id, member["disposition"]),
                    start_approval=approval,
                    base=commit["commit"],
                )
            predecessor = validation_start_predecessor(
                repository,
                terminal["result"],
                member,
                recovery.get("disposition_request"),
                client,
            )
        return recover_squad_start(
            client, binding, checkpoint, original, predecessor=predecessor
        )
    except (BundleError, KeyError, TypeError, ValueError):
        return hold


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
    from adaptive_finalization import finalization_observation

    try:
        skipped = branch(repository, entrypoint, opt_out=opt_out)
    except EntryPointError as error:
        raise BundleError(error.code, str(error)) from error
    if skipped is not None:
        return skipped
    if getattr(client, "generation", 2) == 3:
        return scoped_execution_context(
            repository,
            roots=roots,
            entrypoint=entrypoint,
            qualification=qualification,
            client=client,
            session=session,
            bootstrap=bootstrap,
            route=route,
        )
    if entrypoint not in ACTIVATED:
        raise BundleError(
            "not-established",
            "This family has no activated mapped consumer",
        )
    repository = Path(repository).expanduser().resolve()
    assignment = invocation_assignment(qualification)
    evidence_context = current_checkpoint(qualification)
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
    checkpoint = evidence_context[0]
    if (
        entrypoint in {"epic-handler", "epic-squad"}
        and epic_entrypoint(assignment) != entrypoint
    ):
        raise BundleError(
            "incompatible", "Invocation belongs to another Epic entrypoint"
        )
    if entrypoint == "epic-squad":
        start = squad_pending_start(
            repository,
            roots,
            qualification,
            assignment,
            checkpoint,
            client,
            session=session,
            bootstrap=bootstrap,
            route=approved_route,
        )
        if start is not None:
            return start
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
    if "handler_validation_start" in evidence_context[0]:
        validation_require(
            entrypoint in {"epic-handler", "epic-squad"}
            and assignment["target"]["procedure_plan"].get("family") == "validation",
            "Validation start requires the matching packaged Epic owner",
        )
        started = handler_validation_start(
            repository,
            roots,
            qualification,
            assignment,
            evidence_context[0],
            observation,
            client,
            approved_route,
        )
        if entrypoint == "epic-squad":
            carry_squad_channel(started, checkpoint)
        return started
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
        from adaptive_finalization import approved_sources

        recovery_observation = finalization_observation(client, observation)
        source_reader, source_context = approved_sources(
            repository,
            assignment,
            continuation,
            recovery_observation,
            continuation=True,
        )
    if recovery is not None:
        from adaptive_finalization import finalization_sources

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
    handler_validation = packaged_epic(assignment, binding, "validation")
    handler_goal = packaged_epic(assignment, binding, "goal")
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
        if entrypoint == "epic-squad"
        or has_role_slots(binding)
        or "due_operations" in plan
        or "external_evidence" in assignment["authority"]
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
    mutation_templates = observation.get("mutation_templates", [])
    guidance = observation.get("guidance")
    for owner in ("epic-handler", "epic-squad"):
        for family in ("goal", "validation"):
            if binding["procedure"]["id"] == f"aquarium-{owner}-{family}" and (
                entrypoint != owner or not packaged_epic(assignment, binding, family)
            ):
                raise BundleError("incompatible", "Exact retained Epic package differs")
    if handler_goal or handler_validation:
        # Only the checked pre-start request can name a Validation successor.
        mutation_templates = [
            row for row in mutation_templates if row.get("command") != "session.start"
        ]
        if isinstance(guidance, dict):
            guidance = copy.deepcopy(guidance)
            if "suggestions" in guidance:
                guidance["suggestions"] = [
                    row
                    for row in guidance["suggestions"]
                    if row.get("command") != "session.start"
                ]
            if "allowed_actions" in guidance:
                guidance["allowed_actions"] = [
                    action
                    for action in guidance["allowed_actions"]
                    if action != "session.start"
                ]
    result = {
        "status": "resolved",
        "bundle_id": resolved["bundle_id"],
        "source_path": str(Path(resolved["path"]) / "procedure.yaml"),
        "binding_path": str(Path(resolved["path"]) / "binding.json"),
        "procedure": copy.deepcopy(status),
        "work": assignment["work"],
        "authority": {
            key: value
            for key, value in assignment["authority"].items()
            if key != "external_evidence"
        },
        "qualification": resolved["qualification"],
        "mutation_templates": mutation_templates,
        "guidance": guidance,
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

    if entrypoint == "epic-squad":
        carry_squad_channel(result, checkpoint)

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

    current_action_checked = False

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
        if current_action_checked and not same_evidence_readback(
            client.health(), observation
        ):
            raise BundleError(
                "source-drift", "Current Action changed during evidence composition"
            )
        return value

    if handler_validation:
        observation = finalization_observation(client, observation)
        current_action_checked = status["session"]["lifecycle"] == "running"
        validation_affordances(result)
        result["authority"].pop("commit_grants", None)
        recovery_control = validation_rework_fence(
            repository, assignment, observation, evidence_context, client
        )
        if recovery_control is not None:
            validation_affordances(result, controlled=True)
            if recovery_control["status"] == "manual-rework-ready":
                source = status["current"]["node"]["graph_node_id"]
                source_placement = next(
                    row for row in document["graph"]["nodes"] if row["id"] == source
                )
                try:
                    proof_values = read_current_values(
                        document, source_placement, observation, client
                    )
                    validation_control(
                        repository,
                        assignment,
                        binding,
                        document["node_definitions"][source_placement["use"]],
                        observation,
                        evidence_context,
                        proof_values,
                        client,
                    )
                except BundleError as error:
                    if error.code not in {
                        "not-established",
                        "source-drift",
                        "authority-required",
                        "incompatible",
                    }:
                        raise
                    recovery_control["observed_proof_defect"] = str(error)
                else:
                    raise BundleError(
                        "incompatible",
                        "Handler Validation earlier proof is still current",
                    )
            for grant in ("writer_grant", "writer_grants", "commit_grants"):
                result["authority"].pop(grant, None)
            result.update(
                status="coordinator-owned", handler_validation=recovery_control
            )
            return checked(result)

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
                    packaged=handler_goal or handler_validation,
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
    operations = plan.get("due_operations", {}).get(node)
    definition = document["node_definitions"][placement["use"]]
    if (
        handler_goal
        and (declaration["role"] != "coordinator" or node == "task-team")
        and declaration["kind"] == "action"
    ):
        operations = ["goal-evaluator"] if declaration["role"] == "evaluator" else []
    if handler_validation:
        operations = (
            (["goal-evaluator"] if declaration["role"] == "evaluator" else [])
            if declaration["kind"] == "action"
            else None
        )

    def disallow_worker_grants():
        for grant in ("writer_grant", "writer_grants"):
            result["authority"].pop(grant, None)

    retained_candidate = None

    def attach_current(scoped=None, *, scope=None):
        evidence = compose_current_action(
            repository,
            document,
            binding,
            assignment,
            observation,
            *evidence_context,
            values,
            scope=scope,
            retained_candidate=retained_candidate,
            client=client,
        )
        rework = evidence.get("rework") or {}
        if evidence.get("failure") or rework.get("status") in {"eligible", "blocked"}:
            disallow_worker_grants()
            result.update(
                status="coordinator-owned", current_evidence=evidence, phase_skills=[]
            )
            return False
        if scoped is None:
            result["current_evidence"] = evidence
        else:
            scoped["target"]["current_evidence"] = evidence
        return True

    if handler_validation and node in {
        *VALIDATION_ROOT,
        *VALIDATION_STOPS,
        *VALIDATION_REVIEW_LEAVES,
        "epic-stopped-basis",
        "epic-reopen-handoff",
        "epic-context",
        "epic-evidence",
        "epic-apply-records",
        "epic-closeout-commit",
        "epic-current-issues",
        "epic-postcommit",
        "epic-closeout-assessment",
        "epic-first-view-basis",
        "epic-project-review",
        "epic-project-decision",
        "epic-master-acceptance",
        "epic-integration-assessment",
        "epic-record-check",
        "epic-check-direct",
        "epic-check-support",
        "epic-check-interpret",
        "epic-promotion-plan",
        "epic-scope-decision",
        "epic-review-route",
        "epic-review-not-required",
        "epic-issues-decision",
        "epic-correction-commit",
        "epic-correction-postcommit",
        "epic-correction-postcommit-decision",
        "epic-correction-writer",
        "epic-correct",
        "epic-focused-check",
        "epic-correction-assessment",
        "epic-correction-basis",
        "epic-ui-basis",
        "epic-ui-route",
        "epic-ui-review",
        "epic-delivery",
    }:
        read_error = None
        try:
            values = read_current_values(document, placement, observation, client)
        except BundleError as error:
            if node == "epic-review-route":
                values, read_error = [], error
            elif node != "epic-goal-proof-decision" or error.code not in {
                "not-established",
                "source-drift",
            }:
                raise
            else:
                disallow_worker_grants()
                result["authority"].pop("commit_grants", None)
                validation_affordances(
                    result, controlled=True, option="boundary-conflict"
                )
                result.update(
                    status="coordinator-owned",
                    phase_skills=[],
                    handler_validation={
                        "status": "boundary-conflict",
                        "option": "boundary-conflict",
                        "reason": str(error),
                    },
                )
                return checked(result)
        current_action_checked = True
        control = validation_control(
            repository,
            assignment,
            binding,
            definition,
            observation,
            evidence_context,
            values,
            client,
            read_error=read_error,
        )
        result.update(handler_validation=control, active_operation=definition)
        status_value = (control or {}).get("status")
        if node == "epic-project-review":
            validation_affordances(
                result, no_complete=status_value != "project-relay-current"
            )
        if node in {
            *VALIDATION_STOPS,
            "epic-goal-proof-decision",
            "epic-goal-outcome",
            "epic-ui-route",
            "epic-scope-decision",
            "epic-project-decision",
            "epic-correction-postcommit-decision",
            "epic-review-route",
            "epic-issues-decision",
        }:
            validation_affordances(
                result,
                controlled=True,
                option=control.get("option")
                if status_value
                in {
                    "checked-selection",
                    "verified",
                    "boundary-conflict",
                    "outcome-ready",
                    "verified-ui-route",
                }
                else None,
                retry=status_value == "same-node-retry",
                criteria=control["next_batch"]
                if status_value == "criteria-ready"
                else None,
            )
        if status_value == "project-relay-conflict":
            block = control["block"]
            result["mutation_templates"] = [block] if block else []
            guidance = result["guidance"]
            guidance["allowed_actions"] = ["session.block"] if block else []
            guidance["suggestions"] = (
                [{"command": block["command"], "argv": block["argv"]}] if block else []
            )
            guidance["allowed_option_ids"] = []
        if status_value == "record-reused-assessment":
            validation_affordances(result, controlled=True, no_complete=True)
            allowed = control.get("allow")
            if result["pending_operations"] and allowed in {
                "item.record_many",
                "session.complete",
            }:
                control.pop("allow")
                control.pop("record_request", None)
                allowed = None
            result["mutation_templates"] = [
                row
                for row in observation.get("mutation_templates", [])
                if row["command"] == allowed
            ]
            result["guidance"]["allowed_actions"] = [allowed] if allowed else []
            result["guidance"]["suggestions"] = [
                row
                for row in observation["guidance"].get("suggestions", [])
                if row["command"] == allowed
            ]
            disallow_worker_grants()
            if allowed == "item.record_many":
                template = {
                    "command": allowed,
                    "argv": [
                        "podway",
                        "--contract-generation",
                        "2",
                        "--worktree",
                        str(repository),
                        "--json",
                        "record",
                        "--stdin",
                        "--with-observation",
                    ],
                    "preconditions": {
                        key: control["record_request"][key]
                        for key in (
                            "workspace_uuid",
                            "session_id",
                            "session_revision",
                            "attempt_id",
                        )
                    },
                    "idempotency_key_required": True,
                }
                result["mutation_templates"] = [template]
                result["guidance"]["suggestions"] = [template]
            result.update(status="coordinator-owned", phase_skills=[], dispatches=[])
            return checked(result)
        if declaration["role"] == "coordinator" or status_value in {
            "no-candidate",
            "no-change",
            "blocked",
            "record-defect",
        }:
            disallow_worker_grants()
            result["authority"].pop("commit_grants", None)
            result.update(status="coordinator-owned", phase_skills=[])
            if status_value == "new-commit" and node in {
                "epic-closeout-commit",
                "epic-correction-commit",
            }:
                result["authority"]["commit_grants"] = [control["grant"]]
                result["phase_skills"] = capability_skills(
                    definition, due_operations=["task-commit"]
                )
            if status_value == "ready" and node in VALIDATION_REVIEW_LEAVES:
                result["phase_skills"] = capability_skills(
                    definition,
                    due_operations=["technical-review"],
                    review_route=approved_route,
                )
            if node == "epic-current-issues" and status_value == "dispatch-ready":
                result.update(
                    status="dispatch-ready",
                    dispatch=control["dispatch"],
                    original_authors=control["authors"],
                    phase_skills=["goal-evaluator"],
                )
            return checked(result)
        if node == "epic-apply-records" and status_value == "new-commit":
            effect = handler_object(
                assignment["authority"].get("writer_grant"),
                "the exact record application Writer grant",
            )
            validation_require(
                effect.get("paths") == control["grant"]["paths"]
                and effect.get("target") == control["grant"]["target"],
                "record application Writer scope differs from the exact accepted postimages",
            )

    if handler_goal and node in (
        *HANDLER_REVIEW_LEAVES,
        "task-review-basis",
        "task-review-not-required",
        "task-current-issues",
        "task-acceptance",
        "task-commit-decision",
        "task-commit",
        "task-postcommit",
        "task-goal-basis",
        "task-goal-proof-decision",
        "task-goal-commit-proof",
        "task-goal-outcome",
        "task-ui-route",
    ):
        disallow_worker_grants()
        result["phase_skills"] = []
        values = read_current_values(document, placement, observation, client)
        current_action_checked = True
        control = handler_control(
            repository,
            assignment,
            binding,
            definition,
            finalization_observation(client, observation)
            if node == "task-goal-basis"
            or entrypoint == "epic-squad"
            and node in {"task-review-not-required", "task-current-issues"}
            else observation,
            evidence_context,
            values,
            client,
        )
        result.update(
            status="coordinator-owned",
            handler_goal=control,
            active_operation=definition,
        )
        if node != "task-commit" or not control or control.get("mode") != "new-commit":
            result["authority"].pop("commit_grants", None)
        if control is not None:
            if node == "task-commit" and control.get("mode") == "new-commit":
                if entrypoint == "epic-squad":
                    result["authority"]["commit_grants"] = [
                        control["approval"]["grant"]
                    ]
                result["phase_skills"] = capability_skills(
                    definition, due_operations=["task-commit"]
                )
            elif node in HANDLER_REVIEW_LEAVES and control["status"] == "ready":
                result["phase_skills"] = capability_skills(
                    definition,
                    due_operations=["technical-review"],
                    review_route=approved_route,
                )
            elif node == "task-current-issues":
                result["pending_operations"] = evidence_context[0].get(
                    "pending_operations", []
                )
                if control["status"] == "dispatch-ready":
                    result.update(
                        status="dispatch-ready",
                        dispatch=control["dispatch"],
                        original_authors=control["authors"],
                        phase_skills=["goal-evaluator"],
                    )
        return checked(result)
    if operations is not None:
        _, observed_node, _ = native_frame(observation)
        if (
            observed_node.get("node_definition_id") != placement["use"]
            or observed_node.get("node_type") != "action"
        ):
            raise BundleError(
                "not-established",
                "Native current definition differs from the retained Action",
            )
        result["phase_skills"] = list(
            dict.fromkeys(
                [
                    *result["phase_skills"],
                    *capability_skills(
                        definition,
                        capabilities=declaration["capabilities"],
                        due_operations=operations,
                        review_route=approved_route,
                    ),
                ]
            )
        )
        values = read_current_values(document, placement, observation, client)
        current_action_checked = True
        if handler_goal and node in {
            "task-ui-basis",
            "task-ui-review",
            "task-delivery",
            "task-verification-basis",
            "task-focused-check",
        }:
            control = handler_control(
                repository,
                assignment,
                binding,
                definition,
                finalization_observation(client, observation)
                if node == "task-verification-basis"
                else observation,
                evidence_context,
                values,
                client,
            )
            if node == "task-verification-basis":
                retained_candidate = control.pop("retained_candidate", None)
            result["handler_goal"] = control
        if declaration["role"] == "coordinator":
            disallow_worker_grants()
            result["active_operation"] = definition
            attach_current(scope="coordinator")
    if declaration["role"] == "coordinator" or declaration["kind"] == "decision":
        result["status"] = "coordinator-owned"
        return checked(result)
    if slots is not None:
        required_selector = None
        if (handler_goal or handler_validation) and node in {
            "task-verify-support",
            "epic-check-support",
        }:
            route_observation = (
                finalization_observation(client, observation)
                if handler_goal
                else observation
            )
            handler_support_due(route_observation, client, node, values)
            (support_slot,) = [
                slot for slot in slots if slot["role"] == "Support Operator"
            ]
            required_selector = support_slot["selector"]
        if entrypoint == "epic-squad":
            seats, retained_keys = squad_role_seats(
                assignment,
                status,
                node,
                declaration,
                slots,
                binding=binding,
                required_selector=required_selector,
            )
        else:
            if not current_role_seats(
                assignment,
                node,
                slots,
                [(slots[0]["role"], slots[0]["scope"])],
                required_selector=required_selector,
            ):
                result["status"] = "coordinator-owned"
                return checked(result)
    dispatched = copy.deepcopy(assignment)
    dispatched["authority"].pop("external_evidence", None)
    if operations is not None:
        dispatched["authority"].pop("plan_change", None)
        dispatched["target"].pop("prepared_definition", None)
        dispatched["target"]["procedure_plan"]["due_operations"] = {node: operations}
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
    dispatched["target"]["active_operation"] = definition
    if source_context is not None:
        dispatched["target"]["applied_source_context"] = copy.deepcopy(source_context)
        dispatched["instructions"] += (
            "\nRead the original pinned requirement bytes through target.applied_source_context capture/Git references. The approved current images are deliverables; preserve every original criterion and all due checks."
        )
    if handler_goal and "handler_goal" in result:
        dispatched["target"]["handler_goal"] = copy.deepcopy(result["handler_goal"])
    if handler_validation and "handler_validation" in result:
        dispatched["target"]["handler_validation"] = copy.deepcopy(
            result["handler_validation"]
        )
        for name in ("correction_group", "integration_check_plan", "closeout_proposal"):
            if name in result["handler_validation"]:
                dispatched["target"][name] = copy.deepcopy(
                    result["handler_validation"][name]
                )
    if (
        handler_validation
        and entrypoint == "epic-handler"
        and node == "epic-integration-assessment"
    ):
        dispatched["instructions"] += (
            "\nAssess the exact assembled integration as this Handler's single independent Epic Evaluator. "
            "Retain the complete issued criteria and applicable original receipt coverage. "
            "The catalog's additional fresh Task Operator views apply to Squad."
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
        if handler_goal or handler_validation:
            from adaptive_roles import (
                _same_occupancy,
                current_role_evidence,
                same_role_claim,
                scoped_role_instance,
            )

            evidence = current_role_evidence(assignment, node)
            if (
                node in {"task-correct", "epic-correct"}
                and evidence.get("correction_brief") is not None
            ):
                dispatched["target"]["correction_brief"] = handler_correction_brief(
                    repository,
                    assignment,
                    checkpoint,
                    status,
                    evidence["correction_brief"],
                )
            if any(
                role in {"Epic Evaluator", "Task Evaluator"} for role, _, _ in seats
            ):
                handler_early_ee_required(assignment, checkpoint)
                ee = handler_early_ee(
                    repository,
                    assignment,
                    checkpoint,
                    status,
                    client,
                    evidence,
                    bundle_id=resolved["bundle_id"],
                )
                assignment = copy.deepcopy(assignment)
                evidence = current_role_evidence(assignment, node)
                for display_role, scope, instance in seats:
                    slot = next(
                        row
                        for row in slots
                        if (row["role"], row["scope"]) == (display_role, scope)
                    )
                    claim = scoped_role_instance(evidence, slot, instance)
                    if display_role == "Epic Evaluator":
                        validation_require(
                            claim is None or same_role_claim(claim, ee),
                            "Conflicting continuous EE claim",
                        )
                        evidence.setdefault("instances", {})[slot["selector"]] = [ee]
                    elif claim is not None:
                        validation_require(
                            not _same_occupancy(
                                ee["observation"], claim["observation"]
                            ),
                            "Task panel and continuous EE must have distinct actual instances",
                        )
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
            validation = plan.get("validation_scope")
            if validation is not None and scope in {
                "integration",
                "epic-closeout-assessment",
                "affected-epic",
                "affected-result",
            }:
                scoped["target"]["validation_scope"] = copy.deepcopy(validation)
                scoped["instructions"] += (
                    "\nUse the exact approved validation_scope. Preserve it in the assessment target and retain the originating assignment. Keep all issued original rows and their actual states. For each mapped checkpoint part, supply clause_evidence keyed by each clause due in this stage. Attribute an original negative to later_obligations only when every remaining clause is mapped to a later stage. See the Squad execution reference for the scoped report contract."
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
            if operations is not None and not attach_current(scoped, scope=scope):
                return checked(result)
            dispatches.append(scoped)
        if slots is not None:
            result.update(
                apply_current_role_slots(
                    assignment,
                    dispatches,
                    slots,
                    declaration,
                    retained_keys=retained_keys,
                    validation_checkpoint=evidence_context[0]
                    if handler_validation
                    else None,
                    client=client,
                )
            )
            if "role_initializations" in result:
                result.update(
                    dispatches=[], next_owner="Coordinator role initialization"
                )
                return checked(result)
            if operations is not None and result.get("support_handoffs"):
                reported = {
                    slot["scope"]
                    for slot in slots
                    if slot["selector"] in result["support_handoffs"]
                }
                dispatches = [
                    scoped
                    for scoped in dispatches
                    if scoped["work"]["display_role"] != "Support Operator"
                    or scoped["work"]["assignment_scope"] not in reported
                ]
                for scoped in dispatches:
                    if scoped["work"]["display_role"] != "Support Operator":
                        scoped["target"]["current_evidence"]["support"] = copy.deepcopy(
                            result["support_handoffs"]
                        )
        if handler_validation and node == "epic-correct":
            checked_scope = result["handler_validation"]
            for scoped in dispatches:
                if scoped["work"]["display_role"] == "Task Operator":
                    validation_require(
                        scoped["authority"].get("writer_grant")
                        == assignment["authority"].get("writer_grant")
                        and scoped["authority"].get("effects") == ["work"]
                        and scoped["target"].get("writer_scope", {}).get("paths")
                        == checked_scope["scope"]["paths"]
                        and approved_work_target(scoped, "affected-epic")
                        == checked_scope["scope"]["target"],
                        "Rendered Squad correction has no exact current Writer grant",
                    )
        result.update(
            status="dispatch-ready" if dispatches else "coordinator-owned",
            dispatch=None,
            dispatches=[ordinary(scoped) for scoped in dispatches],
            next_owner="Coordinator dispatch and evidence join",
        )
        return checked(result)
    if slots is not None:
        if handler_goal or handler_validation:
            from adaptive_roles import (
                actor_keys,
                current_role_evidence,
                retained_assessment_actor_keys,
                role_slot_profile,
                same_role_claim,
            )

            evidence = current_role_evidence(assignment, node)
            if node in {"task-correct", "epic-correct"}:
                brief = evidence.get("correction_brief")
                if brief is not None:
                    dispatched["target"]["correction_brief"] = handler_correction_brief(
                        repository, assignment, evidence_context[0], status, brief
                    )
            evaluator_due = slots[0]["role"] in {"Task Evaluator", "Epic Evaluator"}
            if evaluator_due:
                handler_early_ee_required(assignment, evidence_context[0])
                ee = handler_early_ee(
                    repository,
                    assignment,
                    evidence_context[0],
                    status,
                    client,
                    evidence,
                    bundle_id=resolved.get("bundle_id"),
                )
                assignment = copy.deepcopy(assignment)
                evidence = current_role_evidence(assignment, node)
                instances = evidence.setdefault("instances", {})
                selector = slots[0]["selector"]
                if slots[0]["role"] == "Epic Evaluator":
                    claims = instances.get(selector, [ee])
                    validation_require(
                        isinstance(claims, list)
                        and len(claims) == 1
                        and same_role_claim(claims[0], ee),
                        "conflicting current Epic Evaluator claims",
                    )
                    instances[selector] = [ee]
                else:
                    expected_route = role_slot_profile(
                        assignment, "Task Evaluator", slots[0]["scope"]
                    )["route"]
                    validation_require(
                        not any(
                            retained_assessment_actor_keys(
                                row.get("observation", {}), expected_route
                            )
                            & actor_keys(ee["observation"])
                            for row in instances.get(selector, [])
                        ),
                        "Task and Epic evaluators must have independent actual identities",
                    )
        dispatched["work"].update(
            display_role=slots[0]["role"], assignment_scope=slots[0]["scope"]
        )
        if operations is not None and not attach_current(
            dispatched, scope=slots[0]["scope"]
        ):
            return checked(result)
        result.update(
            apply_current_role_slots(
                assignment,
                [dispatched],
                slots,
                declaration,
                validation_checkpoint=evidence_context[0]
                if handler_validation
                else None,
                client=client,
            )
        )
        if "role_initializations" in result:
            result["next_owner"] = "Coordinator role initialization"
            return checked(result)
        if operations is not None and result.get("support_handoffs"):
            result["status"] = "coordinator-owned"
            return checked(result)
    if handler_validation and node == "epic-correct":
        checked_grant = assignment["authority"].get("writer_grant")
        writer_scope = dispatched["target"].get("writer_scope", {})
        checked_scope = result["handler_validation"]
        rendered_scope = dispatched["target"].get("handler_validation", {})
        validation_require(
            dispatched["authority"].get("writer_grant") == checked_grant
            and dispatched["authority"].get("effects") == ["work"]
            and writer_scope.get("paths") == checked_scope["scope"]["paths"]
            and rendered_scope == checked_scope
            and approved_work_target(dispatched, "affected-epic")
            == checked_scope["scope"]["target"],
            "rendered correction dispatch has no exact current Writer grant",
        )
    if (
        slots is not None
        and (handler_goal or handler_validation)
        and handler_auxiliary_support(
            assignment,
            dispatched,
            slots[0],
            current_role_evidence(assignment, node),
            result,
        )
    ):
        return checked(result)
    result.update(
        status="dispatch-ready",
        dispatch=ordinary(dispatched),
        next_owner=declaration["role"],
    )
    return checked(result)


def squad_role_seats(
    assignment,
    status,
    node,
    declaration,
    slots,
    *,
    binding=None,
    required_selector=None,
):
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
        binding=binding,
    )
    if slots is not None:
        seats = current_role_seats(
            assignment, node, slots, scopes, required_selector=required_selector
        )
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


def project_role_leaves(scoped, declaration, slot):
    if scoped["work"]["display_role"] == "Support Operator" or (
        declaration["role"] == "evaluator" and scoped["role"] != "evaluator"
    ):
        scoped["procedure"]["phase_skills"] = []
    elif scoped["role"] != "evaluator":
        scoped["procedure"]["phase_skills"] = [
            skill
            for skill in scoped["procedure"]["phase_skills"]
            if skill != "goal-evaluator"
            and (skill != "document-update" or slot["duty"] == "delivery")
        ]


def applicable_support_assignment(current, report, proof):
    """Restore an issued SO brief only for its same still-applicable Action."""
    if not isinstance(proof, dict) or not isinstance(report, dict):
        raise BundleError(
            "not-established", "Preserved support needs its actual original assignment"
        )
    original = complete_executor_original(proof, report)
    prior = original["procedure"]["native"]
    now = current["procedure"]["native"]
    scope = current["work"]["assignment_scope"]
    target = approved_work_target(current, scope)
    before, after = prior["session"]["revision"], now["session"]["revision"]
    if (
        not known(target)
        or approved_work_target(original, scope) != target
        or proof.get("applicability")
        != {
            "status": "preserved",
            "before_revision": before,
            "current_revision": after,
            "target": target,
            "report_sha256": sha256(canonical_json(report)),
        }
        or type(before) is not int
        or type(after) is not int
        or before >= after
        or original["work"] != current["work"]
        or original["authority"] != current["authority"]
        or original["checkpoint"] != current["checkpoint"]
        or original["target"].get("active_operation")
        != current["target"].get("active_operation")
        or original["target"].get("role_execution")
        != current["target"].get("role_execution")
        or prior["session"]["id"] != now["session"]["id"]
        or prior.get("procedure") != now.get("procedure")
        or prior.get("goal_revision") != now.get("goal_revision")
        or any(
            prior["current"].get(key) != now["current"].get(key)
            for key in ("node", "attempt")
        )
    ):
        raise BundleError(
            "not-established",
            "Preserved support differs from its current Action or target",
        )
    return original


def number_role_seats(scopes):
    instances = {}
    seats = []
    for pair in scopes:
        instance = instances.get(pair, 0)
        seats.append((*pair, instance))
        instances[pair] = instance + 1
    return seats


def handler_correction_brief(repository, assignment, checkpoint, status, brief):
    grant = assignment["authority"].get("writer_grant")
    validation_require(
        exact_fields(
            brief, {"findings", "paths", "outcome", "judgments", "checks", "grant"}
        )
        and isinstance(grant, dict)
        and known(brief["grant"])
        and brief["grant"] == grant.get("reference", grant.get("id"))
        and isinstance(brief["paths"], list)
        and bool(brief["paths"])
        and all(
            canonical_path(path) and not Path(path).is_absolute()
            for path in brief["paths"]
        )
        and len(set(brief["paths"])) == len(brief["paths"])
        and brief["paths"] == grant.get("paths")
        and brief["outcome"] == "resolve-scoped-findings"
        and all(
            isinstance(brief[key], list)
            and all(
                isinstance(value, str)
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]*", value)
                for value in brief[key]
            )
            for key in ("judgments", "checks")
        )
        and isinstance(brief["findings"], list)
        and bool(brief["findings"]),
        "a Coordinator correction brief can assign scope and checks only",
    )
    coordinator = assignment["target"].get("coordinator_identity") or {}
    validation_require(
        known(coordinator.get("public_handle")),
        "correction brief lacks a Coordinator identity for attribution",
    )
    attributed = []
    for reference in brief["findings"]:
        validation_require(
            exact_fields(reference, {"id", "report"})
            and known(reference["id"])
            and artifact_identity(reference["report"]),
            "correction brief must reference original findings without prescriptions",
        )
        originals = [
            row
            for row in checkpoint.get("originals", [])
            if row.get("artifact") == reference["report"]
            and row.get("source", {}).get("work") == work_identity(assignment)
            and row["source"].get("session_id") == status["session"]["id"]
        ]
        validation_require(
            len(originals) == 1, "correction finding lacks its attributed original"
        )
        original = originals[0]
        producer = original["source"].get("producer")
        report = handler_pinned_body(repository, reference["report"])
        if "role_reservation" in original:
            report = role_report_view(report, original, reference["report"])
            validate_report_origin(original["source"], report)
        native = report.get("native") or {}
        matches = [
            row
            for row in report.get("findings", [])
            if isinstance(row, dict) and row.get("id") == reference["id"]
        ]
        validation_require(
            len(matches) == 1
            and known(producer)
            and native.get("public_handle") == producer != coordinator["public_handle"]
            and report.get("work", {}).get("display_role")
            in {
                "Task Operator",
                "Support Operator",
                "Task Evaluator",
                "Epic Evaluator",
            }
            and (reference["report"]["sha256"], reference["id"]) not in attributed,
            "correction finding is duplicated, foreign or authored by the Coordinator",
        )
        attributed.append((reference["report"]["sha256"], reference["id"]))
    return copy.deepcopy(brief)


def handler_early_ee_required(assignment, checkpoint):
    plan = approved_work_target(assignment, "epic-plan")
    validation_require(
        plan is not None
        and any(
            isinstance(row, dict)
            and row.get("source") == "user"
            and row.get("decision") == "approved"
            and row.get("plan") == plan
            for row in assignment["authority"].get("user_directions", [])
        ),
        "Packaged Handler evaluation needs its original approved Epic plan",
    )
    validation_require(
        checkpoint.get("handler_early_ee") is not None,
        "the approved Handler plan needs its original independent EE association",
    )


def verify_squad_early_channel(
    repository, checkpoint, selected, issued, request, actor, original
):
    from adaptive_channel import inspect_upstream
    from adaptive_roles import (
        _channel_handled,
        _same_request,
        _settled_descendants,
        _terminal_operation,
        same_actor_identity,
    )

    current = (checkpoint.get("native") or {}).get("squad_channel", {}).get("channel")
    delivery = handler_object(
        original.get("delivery"), "the original P04 Channel result"
    )
    reservation = handler_object(delivery.get("reservation"), "the P04 reservation")
    raw = handler_object(delivery.get("original"), "the original upstream result")
    channel = raw["channel_observation"]
    observed = inspect_upstream(
        channel=channel["channel"],
        reservation=reservation,
        **{
            key: channel[key]
            for key in (
                "messages_observation",
                "seq",
                "body_readback",
                "assignment_evidence",
            )
        },
    )
    settlement = delivery["settlement"]
    decision = channel["decision"]
    validation_require(
        isinstance(current, dict)
        and current["id"] == channel["channel"]["id"]
        and current.get("state") in {"open", "closed"}
        and reservation.get("assignment") == issued
        and same_actor_identity(reservation.get("instance"), actor)
        and reservation.get("request") == request
        and observed["status"] == "matched"
        and observed["message"]["kind"] == "report"
        and observed["message"]["body"] == raw["body"]
        and isinstance(raw["body"], str)
        and raw["body"].encode()
        == read_regular(repository, Path(selected["report"]["path"]))
        and decision.get("kind") == "final-result"
        and decision.get("assignment") == issued
        and decision.get("candidate") == approved_work_target(issued, "epic-plan")
        and decision.get("original_operation") == request["reference"]
        and _channel_handled(
            {
                **reservation,
                "original": raw,
                "channel_intake": {**observed["receipt"], "decision": decision},
            },
            settlement.get("channel_handling"),
            observed["intake_evidence"],
        )
        and same_actor_identity(settlement.get("instance"), actor)
        and _same_request(settlement["request"], request)
        and settlement.get("basis") == "current-observation"
        and settlement.get("ready") is True
        and _terminal_operation(settlement.get("operation"))
        and settlement["operation"].get("reference") == request["reference"]
        and _settled_descendants(raw, settlement.get("modifying_descendants")),
        "Early EE's original P04 sender, body, acknowledgment or settlement differs",
    )


def handler_early_ee(
    repository,
    assignment,
    checkpoint,
    status,
    client,
    evidence,
    *,
    bundle_id=None,
    scoped_start=False,
):
    """Anchor continuity to the actual read-only planning result and begun session."""
    from adaptive_definitions import definition_id
    from adaptive_roles import (
        _actor_identity,
        _complete_assessment,
        actor_keys,
        correlate_role_instance,
        role_slot_profile,
        same_actor_identity,
    )

    selected = checkpoint.get("handler_early_ee")
    if selected is None:
        return None
    selected = handler_object(selected, "the original early EE association")
    authority = handler_pinned_body(repository, selected.get("approval"))
    original = handler_pinned_body(repository, selected.get("result"))
    request = handler_pinned_body(repository, selected.get("request"))
    report = handler_pinned_body(repository, selected.get("report"))
    issued = ordinary(handler_pinned_body(repository, selected.get("assignment")))
    expected = handler_object(original.get("instance"), "the native early EE instance")
    entrypoint = epic_entrypoint(assignment)
    squad = entrypoint == "epic-squad"
    role_route = role_slot_profile(assignment, "Epic Evaluator", "epic-plan")["route"]
    actor = _actor_identity(expected)
    operation = original.get("reference")
    work = work_identity(assignment)
    plan = approved_work_target(assignment, "epic-plan")
    validation_require(
        authority in assignment["authority"].get("user_directions", [])
        and authority.get("decision") == "approved"
        and authority.get("source") == "user"
        and authority.get("plan") == plan
        and authority.get("early_ee_operation") == operation == request.get("reference")
        and original.get("request_sha256") == selected["request"]["sha256"]
        and authority.get("early_ee_report") == selected["report"]
        and original.get("report") == selected["report"]
        and original.get("settled") is True
        and expected.get("workflow_session") is None
        and actor is not None
        and expected.get("route") == role_route
        and expected.get("display_role") == "Epic Evaluator"
        and issued.get("role") == "evaluator"
        and issued["work"].get("assignment_scope") == "epic-plan"
        and issued["work"].get("display_role") == "Epic Evaluator"
        and all(
            issued["work"].get(key) == work[key]
            for key in ("repository", "workflow_owner", "epic")
        )
        and approved_work_target(issued, "epic-plan") == authority["plan"]
        and issued["authority"]["effects"] == []
        and not (issued.get("procedure") or {}).get("native")
        and report.get("assignment") == issued
        and _complete_assessment(report, issued)
        and same_actor_identity(report.get("native"), actor),
        "early EE lacks its exact approved read-only operation and settled independent report",
    )
    read_approved_plan(repository, plan)

    if role_route == "herdr":
        verify_squad_early_channel(
            repository, checkpoint, selected, issued, request, actor, original
        )

    if scoped_start:
        # Gen2 start/begin lineage is verified by its own typed receipt path.
        return {
            "operation": operation,
            "report": selected["report"],
            "approval": authority,
        }

    def begun(entry):
        envelopes = {}
        identities = {}
        for command, name in (("session.start", "start"), ("session.begin", "begin")):
            packet = handler_pinned_body(repository, entry.get(name))
            if packet.get("command") != command:
                raise BundleError(
                    "not-established", "Original Handler entry command differs"
                )
            wrapped = (
                packet.get("result", {}).get("schema")
                == "podway.mutation-observation-result/v1"
            )
            wire = handler_native_receipt(packet, wrapped)
            validation_require(
                isinstance(wire, dict), "Original Handler entry result is missing"
            )
            envelopes[name] = (packet, wire)
            request = handler_pinned_body(repository, entry.get(f"{name}_request"))
            key = request.get("idempotency_key", request.get("key"))
            workspace = packet.get("workspace", {}).get("uuid")
            identity = handler_object(
                request.get("canonical_identity"), "original native entry request"
            )
            identities[name] = identity
            validation_require(
                known(key)
                and known(workspace)
                and identity.get("command") == command
                and identity.get("protocol_major") == 1
                and (identity.get("return_observation") is True) == wrapped
                and identity.get("workspace_id") == workspace
                and sha256(canonical_json(identity)) == request.get("request_digest"),
                "entry operation lacks its original request identity",
            )
            lookup = client.read(
                [
                    "outcome",
                    "lookup",
                    "--idempotency-key",
                    key,
                    "--if-workspace-uuid",
                    workspace,
                ],
                "outcome.lookup",
                {"podway.outcome-lookup-result/v1"},
            )
            outcome = lookup.get("outcome") or {}
            validation_require(
                lookup.get("found") is True
                and lookup.get("idempotency_key") == key
                and outcome.get("request_digest") == request["request_digest"]
                and outcome.get("response") == packet,
                "original Handler entry operation is unresolved or foreign",
            )
        start, prepared = envelopes["start"]
        begin, running = envelopes["begin"]
        observed = handler_pinned_body(repository, entry.get("observation"))
        after = observed["result"]["status"]
        subject = handler_pinned_body(repository, entry.get("subject"))
        binding_pin = subject.get("binding")
        blob = handler_pinned_body(repository, binding_pin)
        retained_binding = parse_definition(canonical_json(blob))
        source_pin = handler_object(subject.get("source"), "the retained source pin")
        source_path = Path(source_pin["path"])
        source_raw = read_regular(repository, source_path)
        root = subject.get("root")
        replaced = prepared.get("existing_session")
        start_pre = identities["start"].get("preconditions", {})
        begin_pre = identities["begin"].get("preconditions", {})
        start_payload = identities["start"].get("payload", {})
        begin_payload = identities["begin"].get("payload", {})
        validation_require(
            start.get("schema")
            == begin.get("schema")
            == observed.get("schema")
            == "podway.output/v4"
            and observed.get("command") == "session.observe"
            and isinstance(subject.get("work"), dict)
            and all(
                subject["work"].get(k) == work[k]
                for k in ("repository", "workflow_owner", "epic")
            )
            and subject.get("plan") == authority["plan"]
            and subject.get("entrypoint") == entrypoint
            and epic_package_binding(
                retained_binding, entrypoint, retained_binding["family"]
            )
            and subject.get("native") == after["procedure"]
            and subject.get("bundle_id") == definition_id(retained_binding)
            and native_key(retained_binding)
            == tuple(after["procedure"][key] for key in ("id", "version", "digest"))
            and len(source_raw) == source_pin.get("bytes")
            and sha256(source_raw) == source_pin.get("sha256")
            and source_pin["sha256"] == retained_binding["procedure"]["source_sha256"]
            and binding_pin["sha256"] == sha256(canonical_json(retained_binding))
            and source_path.name == "procedure.yaml"
            and known(root)
            and contained(repository, source_path).parent
            == contained(repository, Path(root)) / ".local" / subject["bundle_id"]
            and contained(repository, Path(binding_pin["path"])).parent
            == contained(repository, source_path).parent
            and start_payload.get("source") == {"procedure": source_pin["path"]}
            and known(subject.get("task_title"))
            and start_payload.get("task_title") == subject["task_title"]
            and start_pre.get("expected_procedure_digest")
            == start_pre.get("procedure_digest")
            == after["procedure"]["digest"]
            and (
                replaced is None
                or start_pre.get("session_id") == replaced["session_id"]
                and start_pre.get("session_revision") == replaced["session_revision"]
            )
            and begin_pre
            == {"session_id": after["session"]["id"], "session_revision": 0}
            and begin_payload.get("initial_goal") == subject.get("initial_goal")
            and isinstance(subject.get("initial_goal"), dict)
            and bool(subject["initial_goal"].get("criteria"))
            and observed["result"].get("schema") == "podway.observation-result/v6"
            and start["workspace"]["uuid"]
            == begin["workspace"]["uuid"]
            == observed["workspace"]["uuid"]
            and prepared.get("schema") == "podway.session-start-result/v4"
            and running.get("schema") == "podway.session-begin-result/v2"
            and prepared.get("session_state") == "prepared"
            and prepared.get("revision") == 0
            and prepared.get("goal_defined") is False
            and running.get("session_state") == "running"
            and running.get("revision") == 1
            and running.get("goal_defined") is True
            and prepared.get("session_id")
            == running.get("session_id")
            == after["session"]["id"]
            and after["session"]["revision"] == running["revision"]
            and after["session"].get("lifecycle") == "running"
            and running["attempt"] == after["current"]["attempt"]
            and running["goal_revision"] == after["goal_revision"]
            and running["procedure_digest"]
            == prepared["procedure_digest"]
            == after["procedure"]["digest"]
            and running["entry_graph_node_id"]
            == after["current"]["node"]["graph_node_id"],
            "first begun Handler snapshot differs from retained entry receipts",
        )
        return (
            after,
            prepared.get("existing_session"),
            observed["workspace"]["uuid"],
            subject,
        )

    first_entry = handler_object(selected.get("first"), "first Handler entry proof")
    first, _, workspace, first_subject = begun(first_entry)
    validation_require(
        first["procedure"]["id"] == f"aquarium-{entrypoint}-goal"
        and authority.get("procedure") == first["procedure"]
        and authority.get("handler_subject") == first_entry.get("subject"),
        "early EE original was not approved for this first Handler definition",
    )
    if squad:
        from adaptive_composition import graph_document, project_graph
        from adaptive_suitability import require_squad_planning_approval

        for family in ("goal", "validation"):
            package = installed_package(f"adaptive/reusable/epic-squad-{family}.yaml")
            pinned_binding = package["binding"]
            source, binding_raw = read_package(package, with_binding=True)
            basis = {
                "family": family,
                "source_sha256": sha256(source),
                "binding_sha256": sha256(binding_raw),
                "bundle_id": definition_id(pinned_binding),
                "native": pinned_binding["procedure"],
                "review_route": assignment["authority"]["review"]["route"],
            }
            require_squad_planning_approval(repository, assignment, basis)
            approved = authority.get("planning_basis", {}).get(family, {})
            validation_require(
                all(approved.get(field) == value for field, value in basis.items())
                and approved.get("graph_sha256")
                == sha256(
                    canonical_json(
                        project_graph(graph_document(source), pinned_binding)
                    )
                ),
                "Early EE belongs to a different approved Squad graph",
            )
    last = first
    last_subject = first_subject
    for link in selected.get("successors", []):
        following, replaced, current_workspace, subject = begun(link)
        disposition = handler_pinned_body(repository, link.get("disposition"))
        final = handler_pinned_body(repository, link.get("terminal"))
        previous = final["result"]["status"]
        validation_require(
            current_workspace
            == workspace
            == final["workspace"]["uuid"]
            == disposition["workspace"]["uuid"]
            and last["session"]["id"] == previous["session"]["id"]
            and previous["session"]["lifecycle"] == "completed"
            and previous["procedure"] == last["procedure"]
            and final.get("command") == "session.observe"
            and final.get("schema") == disposition.get("schema") == "podway.output/v4"
            and disposition.get("command") == "session.terminal_disposition"
            and disposition["result"].get("schema")
            == "podway.terminal-disposition-result/v2"
            and replaced
            == {
                "action": "archive",
                "lifecycle": "completed",
                "session_id": previous["session"]["id"],
                "session_revision": previous["session"]["revision"],
            }
            and disposition["result"].get("session_id") == previous["session"]["id"]
            and disposition["result"].get("session_revision")
            == previous["session"]["revision"]
            and disposition["result"]["disposition"].get("kind")
            in {"handed_off", "not_required"},
            "the early EE successor is not the exact disposed Handler lineage",
        )
        start_kind = following["procedure"]["id"]
        prior_task = last_subject["work"]["task"]
        next_task = subject["work"]["task"]
        separate = any(
            row.get("source") == "user"
            and row.get("decision") == "approved"
            and row.get("work") == subject["work"]
            and row.get("plan") == authority["plan"]
            and row.get("handler_subject") == link.get("subject")
            and row.get("predecessor_disposition") == link.get("disposition")
            for row in assignment["authority"].get("user_directions", [])
        )
        if not separate:
            from adaptive_suitability import retention_scope

            retention_scope(repository, assignment, client, write_root=subject["root"])
            ordered = [
                row["task"]
                for row in handler_envelope_members(authority, work, authority["plan"])
                if row["scope"] != "record-only-closeout"
            ]
            validation_require(
                previous.get("latest_goal_outcome") == "achieved"
                and disposition["result"]["disposition"]["kind"] == "handed_off"
                and last["procedure"]["id"] == f"aquarium-{entrypoint}-goal"
                and prior_task in ordered
                and (
                    start_kind == f"aquarium-{entrypoint}-goal"
                    and next_task in ordered
                    and ordered.index(next_task) == ordered.index(prior_task) + 1
                    and following["procedure"] == last["procedure"]
                    and subject["root"] == last_subject["root"]
                    or start_kind == f"aquarium-{entrypoint}-validation"
                    and next_task is None
                    and prior_task == ordered[-1]
                    and epic_package_binding(
                        parse_definition(
                            canonical_json(
                                handler_pinned_body(repository, subject["binding"])
                            )
                        ),
                        entrypoint,
                        "validation",
                    )
                    and subject["root"] == last_subject["root"]
                ),
                "the early EE successor falls outside the original approved execution envelope",
            )
        if squad or not separate:
            validation_start_predecessor(
                repository,
                final["result"],
                link,
                link.get("disposition_request"),
                client,
            )
        if (
            following["procedure"]["id"] == f"aquarium-{entrypoint}-validation"
            and last["procedure"]["id"] == f"aquarium-{entrypoint}-goal"
        ):
            validation_member_roster(
                repository,
                assignment,
                checkpoint,
                predecessor=(previous["session"]["id"], link["disposition"]),
                start_approval=None if separate else authority,
                base=handler_git(repository, "rev-parse", "HEAD").decode().strip(),
            )
        last = following
        last_subject = subject
    validation_require(
        last["session"]["id"] == status["session"]["id"]
        and last["procedure"] == status["procedure"]
        and last["goal_revision"] == status["goal_revision"]
        and last_subject["work"] == work
        and (bundle_id is None or last_subject["bundle_id"] == bundle_id)
        and known(operation)
        and expected.get("work_scope")
        == {key: assignment["work"][key] for key in ("repository", "epic")},
        "early EE association does not cover the current admitted Handler session",
    )
    current = handler_object(
        evidence.get("early_ee_observation"), "correlated current native EE readback"
    )
    claim = {
        "expected": {**expected, "workflow_session": first["session"]["id"]},
        "observation": current,
        "original_operation": operation,
        "eligible_successor": first["session"]["id"] != last["session"]["id"],
    }
    identity = handler_object(
        assignment["target"].get("coordinator_identity"),
        "original Coordinator identity",
    )
    validation_require(
        all(known(identity.get(key)) for key in ("public_handle", "runtime_session"))
        and _actor_identity(identity) is not None
        and (squad or identity.get("route") == "native")
        and not actor_keys(expected) & actor_keys(identity)
        and correlate_role_instance(
            {
                "display_role": "Epic Evaluator",
                "work_scope": expected["work_scope"],
                "workflow_session": last["session"]["id"],
                "profile": role_slot_profile(assignment, "Epic Evaluator", "epic-plan"),
            },
            claim["expected"],
            current,
            original_operation=operation,
            eligible_successor=claim["eligible_successor"],
        )["status"]
        == "reusable",
        "the early EE native actor is unavailable, foreign or not independent",
    )
    return claim


def settled_support_reservation(assignment, actor, report, reservation):
    from adaptive_roles import same_actor_identity, settle

    reservation = handler_object(reservation, "original SO reservation")
    body = handler_object(reservation.get("original"), "original SO result").get("body")
    validation_require(
        isinstance(body, str)
        and canonical_json(json.loads(body)) == canonical_json(report)
        and reservation.get("assignment") == assignment
        and same_actor_identity(reservation.get("instance"), actor),
        "Support output is not the original attributed result",
    )
    settled = settle(reservation, reservation.get("settlement", {}))
    validation_require(
        settled["status"] == "settled",
        "Support output is not the settled original support operation",
    )
    return settled["reservation"]


def handler_auxiliary_support(invocation, primary, slot, evidence, result):
    """Project a factual side assignment without adding a native role slot."""
    from adaptive_roles import (
        actor_keys,
        actual_slot_instance,
        factual_support_handoff,
        role_slot_profile,
        same_actor_identity,
        slot_assignment,
    )

    request = evidence.get("auxiliary_support")
    if request is None:
        return
    request = handler_object(request, "the selected current factual support")
    node = primary["checkpoint"]
    status = primary["procedure"]["native"]
    attempt = status["current"]["attempt"]["attempt_id"]
    scope = primary["work"]["assignment_scope"]
    primary_actor = actual_slot_instance(
        primary, evidence.get("instances", {}).get(slot["selector"], [None])[0]
    )
    pending = result["pending_operations"]
    reservation = [
        row
        for row in pending
        if row.get("assignment") == primary
        and row.get("request", {}).get("reference") == request.get("primary_operation")
    ]
    target = approved_work_target(primary, scope)
    action = primary["target"]["active_operation"]
    validation_require(
        request.get("authority") in invocation["authority"].get("handler_support", [])
        and request["authority"]
        == {
            "source": "coordinator",
            "session": status["session"]["id"],
            "attempt": attempt,
            "node": node,
            "primary": request.get("primary_operation"),
            "target": target,
            "facts": request.get("facts"),
            "commands": request.get("commands"),
        }
        and action.get("type") == "action"
        and (primary["role"] == "evaluator" or primary["authority"].get("writer_grant"))
        and known(target)
        and known(request.get("facts"))
        and isinstance(request.get("commands"), list)
        and all(
            isinstance(cmd, list) and cmd and all(map(known, cmd))
            for cmd in request["commands"]
        )
        and primary_actor
        and len(reservation) == 1
        and same_actor_identity(reservation[0].get("instance"), primary_actor),
        "auxiliary support lacks the exact current reserved primary and factual authority",
    )
    auxiliary = copy.deepcopy(primary)
    auxiliary["role"] = "executor"
    auxiliary["procedure"]["phase_skills"] = []
    support = {"role": "Support Operator", "scope": scope, "duty": "factual-support"}
    slot_assignment(
        auxiliary, support, role_slot_profile(invocation, "Support Operator", scope)
    )
    auxiliary["authority"]["allowed"] = [
        "Read-only facts under the exact selected support request"
    ]
    auxiliary["authority"]["excluded"].extend(
        ["Independent judgment", "Writer transfer", "Nested dispatch"]
    )
    auxiliary["target"]["auxiliary_support"] = request["authority"]
    auxiliary["instructions"] = (
        "Return the requested technical facts and original evidence. Do not judge or act on the primary assignment."
    )
    auxiliary = ordinary(auxiliary)
    actor = actual_slot_instance(auxiliary, request.get("instance"))
    validation_require(
        actor and not actor_keys(actor) & actor_keys(primary_actor),
        "auxiliary support requires its own ready SO instance",
    )
    report = request.get("report")
    if report is not None:
        reservation = handler_object(
            request.get("reservation"), "original SO reservation"
        )
        validation_require(
            reservation["request"]["reference"] == request.get("operation"),
            "Auxiliary output belongs to a different support operation",
        )
        settled = settled_support_reservation(auxiliary, actor, report, reservation)
        primary["target"].setdefault("current_evidence", {})["auxiliary_support"] = (
            factual_support_handoff(
                auxiliary, actor, report, settled_reservation=settled
            )
        )
    else:
        result.update(status="dispatch-ready", dispatch=None, dispatches=[auxiliary])
        result["next_owner"] = "Coordinator factual support"
        return True
    return False


def handler_support_due(observation, client, node, values):
    """Verify the native transition into a declared Handler support Action."""
    route, producer = {
        "task-verify-support": ("task-verification-route", "task-verification-basis"),
        "epic-check-support": ("epic-check-route", "epic-check-plan"),
    }[node]
    status = observation["status"]
    active = next(handler_history(status, "current_trace_history", client), {})
    validate = lambda condition: validation_require(
        condition, "Handler support lacks its exact selected native route"
    )
    validate(
        active.get("graph_node_id") == node
        and active.get("attempt_id") == status["current"]["attempt"]["attempt_id"]
        and active.get("validity") == "valid"
    )
    decisions = [
        row
        for row in handler_history(status, "decision_history", client)
        if row.get("trace_sequence") == active["trace_sequence"] - 1
    ]
    selected = {
        row["attempt_id"]
        for row in values
        if row["placement"] == producer and row["item_id"] == "original-evidence"
    }
    validate(
        len(decisions) == 1
        and decisions[0].get("graph_node_id") == route
        and decisions[0].get("option_id") == "support"
        and decisions[0].get("effect") == "advance"
        and decisions[0].get("target_graph_node_id") == node
        and decisions[0].get("goal_revision") == status["goal_revision"]
        and len(selected) == 1
        and [
            row.get("source_attempt_id")
            for row in decisions[0].get("references", [])
            if row.get("source_graph_node_id") == producer
            and row.get("state") == "resolved"
        ]
        == list(selected)
    )


def current_role_seats(invocation, node, slots, scopes, *, required_selector=None):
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
    if required_selector is not None:
        due_support.add(required_selector)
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
    invocation,
    dispatches,
    slots,
    declaration,
    *,
    retained_keys=frozenset(),
    validation_checkpoint=None,
    client=None,
):
    """Bind current roles or return initialization briefs before any node work."""
    from adaptive_roles import (
        actor_keys,
        actual_slot_instance,
        current_role_evidence,
        factual_support_handoff,
        native_role_report_instructions,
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
        if node in target["procedure_plan"].get("due_operations", {}):
            project_role_leaves(scoped, declaration, slot)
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
            report = reports[selector]
            proof = handler_object(
                evidence.get("support_originals", {}), "original support evidence"
            ).get(selector)
            original = scoped
            if (
                node in target["procedure_plan"].get("due_operations", {})
                and isinstance(report, dict)
                and report.get("assignment") != scoped
            ):
                original = applicable_support_assignment(scoped, report, proof)
            reservation = (
                settled_support_reservation(
                    original, actor, report, proof["role_reservation"]
                )
                if isinstance(proof, dict) and "role_reservation" in proof
                else None
            )
            handoffs[selector] = factual_support_handoff(
                original, actor, report, settled_reservation=reservation
            )
        writer_assignment(invocation, scoped, slot, declaration, evidence, actor)
        instructions = native_role_report_instructions(scoped)
        if instructions:
            scoped["instructions"] += "\n" + instructions
    author_keys = set()
    if verification_due:
        references = evidence.get("original_authors")
        work = invocation["work"]
        author_keys = (
            validation_author_keys(
                work["repository"],
                invocation,
                validation_checkpoint,
                references,
                client,
            )
            if validation_checkpoint is not None
            else original_author_keys(work, authors, references)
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


# Generation 3 uses the scoped native frame directly. The legacy projection above
# remains the only consumer of unscoped v2 observations.
def scoped_runtime_packet(repository, entrypoint, qualification, roots, route=None):
    from adaptive_native_runtime import bundle_id, require
    from adaptive_suitability import resolver_scope

    assignment = invocation_assignment(qualification)
    plan = assignment["target"].get("procedure_plan", {})
    review = assignment["authority"]["review"].get("route")
    require(
        plan.get("entrypoint") == entrypoint
        and plan.get("generation", 3) == 3
        and plan.get("family") in ACTIVATED.get(entrypoint, ())
        and assignment["work"].get("workflow_owner", f"aquarium:{entrypoint}")
        == f"aquarium:{entrypoint}"
        and Path(assignment["work"]["repository"]).resolve() == repository
        and (route is None or route == review),
        "Scoped invocation differs from its admitted workflow or worktree",
        "incompatible",
    )
    allowed_routes = {"mulgae", "herdr", "subagent-review", "waived"}
    if entrypoint == "epic-squad":
        allowed_routes.add("not-required")
    if plan["family"] in {"design", "diagnosis"}:
        allowed_routes = {"not-applicable"}
    require(
        review in allowed_routes, "Review route is unavailable", "route-unavailable"
    )
    resolver_scope(repository, assignment, roots)
    packet = qualification.get("v3_runtime")
    require(isinstance(packet, dict), "An exact retained v3 invocation is required")
    bundle_id(packet.get("bundle_id"))
    require(isinstance(packet.get("pairs"), dict), "Retained pair pins are missing")
    packet = dict(packet)
    packet.pop("_retained_settlement", None)
    packet.pop("_retained_roles", None)
    packet["_repository"] = str(repository)
    packet["_review_route"] = review
    ledgers = (assignment.get("native") or {}).get("settlement_ledgers")
    if ledgers is not None:
        require(
            isinstance(ledgers, dict)
            and set(ledgers) == {"admission", "dispatch", "channel", "continuation"},
            "Settlement ledger pins are incomplete",
        )
        originals = {
            key: handler_pinned_body(repository, pin) for key, pin in ledgers.items()
        }
        require(
            all(
                row.get("workspace") == packet.get("workspace")
                and row.get("work") == assignment["work"]
                for row in originals.values()
            ),
            "Settlement ledgers belong to another invocation",
        )
        packet["_retained_settlement"] = originals
    roles = (assignment.get("native") or {}).get("scoped_role_ledger")
    if roles is not None:
        packet["_retained_roles"] = handler_pinned_body(repository, roles)
    packet.pop("_retained_effect_grants", None)
    owner_grants = (assignment.get("native") or {}).get("scoped_effect_grants")
    if owner_grants is not None:
        retained = handler_pinned_body(repository, owner_grants)
        require(
            retained.get("workspace") == packet.get("workspace")
            and retained.get("work") == assignment["work"],
            "Effect grants belong to another invocation",
        )
        packet["_retained_effect_grants"] = retained.get("grants")
    return assignment, packet


def scoped_pair(
    repository,
    roots,
    client,
    qualification,
    assignment,
    packet,
    selected,
    *,
    bootstrap=None,
    source_reader=None,
):
    from adaptive_admission import known_source, read_pair_package
    from adaptive_bundles import resolve_bundle, roots_for, verified_bundle
    from adaptive_definitions import GROUP_V1, pair_key
    from adaptive_native_runtime import bundle_id, require
    from adaptive_suitability import qualify_prepared

    bundle_id(selected)
    pin = packet["pairs"].get(selected)
    require(
        isinstance(pin, dict) and set(pin) == {"base_key", "group_key"},
        "Selected pair has no original pin",
    )
    keys = tuple(tuple(pin[name]) for name in ("base_key", "group_key"))
    require(all(len(row) == 3 for row in keys), "Invalid native pair keys")
    candidates = roots_for(repository, roots)
    resolved = resolve_bundle(
        repository,
        candidates,
        keys,
        native_identity=client.pair_identity,
        generation=3,
        bundle_id=selected,
        bootstrap=bootstrap,
    )
    require(
        resolved["status"] == "resolved" and resolved["bundle_id"] == selected,
        "Exact retained pair is unavailable",
        resolved["status"],
    )
    binding = resolved["binding"]
    source_root = Path(resolved["path"])
    path, group = source_root / "procedure.yaml", source_root / "group.yaml"
    plan = assignment["target"]["procedure_plan"]
    require(
        pair_key(binding) == keys
        and plan["entrypoint"] in binding["entrypoints"]
        and binding["family"] == plan["family"],
        "Retained v3 pair differs from the admitted invocation",
        "incompatible",
    )
    graph = None
    prepared = assignment["target"].get("prepared_definition")
    if isinstance(prepared, dict) and prepared.get("bundle_id") == selected:
        graph = qualify_prepared(
            repository,
            assignment,
            client=client,
            assessment=qualification.get("assessment"),
            source_path=path,
            group_path=group,
            binding_path=source_root / "binding.json",
            combined_task_plan=qualification.get("combined_task_plan", False),
            in_session=True,
            source_reader=source_reader,
            generation=3,
        )
        require(
            graph["status"] in {"qualified", "qualified-known"},
            "Exact pair suitability remains due",
            "reassessment-required",
        )
    else:
        from adaptive_admission import selected_pair_graph

        record, _ = known_source(
            resolved["source"], group_source=resolved["group_source"], generation=3
        )
        _, _, binding_known = read_pair_package(record)
        require(
            binding_known == binding,
            "Unregistered binding needs original suitability approval",
            "reassessment-required",
        )
        graph = selected_pair_graph(
            repository,
            path,
            group,
            source_root / "binding.json",
            client=client,
            entrypoint=plan["entrypoint"],
            qualification=qualification,
        )
    raw = verified_bundle(repository, source_root, generation=3)
    require(
        raw["source"] == resolved["source"]
        and raw["group_source"] == resolved["group_source"]
        and raw["binding"] == binding,
        "Retained pair changed during admission",
        "source-drift",
    )
    if "documents" not in graph:
        from adaptive_definitions import BASE_V3, native_document

        graph["documents"] = {
            "base": native_document(resolved["source"], BASE_V3),
            "group": native_document(resolved["group_source"], GROUP_V1),
        }
    return resolved | {"graph": graph, "base_path": path, "group_path": group}


def scoped_live_pair(
    repository,
    roots,
    runtime,
    qualification,
    assignment,
    packet,
    pair,
    observation,
    source_reader,
):
    from adaptive_native_runtime import request_from_pending, require

    if observation is None or observation.get("selection") is None:
        return pair
    selection = observation["selection"]
    execution = observation["cursor"]["selected_group"]
    digest = selection["definition_digest"]
    activation = packet.get("activation_keys", {}).get(execution)
    if digest == pair["group_key"][2] and activation is None:
        return pair
    require(
        isinstance(activation, str),
        "Replacement Group needs its retained activation request",
    )
    journal, name = scoped_journal_location(
        repository, roots, assignment, packet, activation
    )
    pending = scoped_pending_record(repository, journal, name)
    require(isinstance(pending, dict), "Replacement Group activation is unavailable")
    fingerprint = pending["fingerprint"]
    request = fingerprint["request"]
    native = request_from_pending(pending["native"])
    require(
        fingerprint["work"] == assignment["work"]
        and fingerprint["native_identity"] == runtime.client.successor_identity()
        and native.command == request["command"] == "group.activate"
        and native.key == activation
        and request["expected"]["bundle_id"] == pair["bundle_id"]
        and native.workspace == observation["workspace"]
        and pending["before"]["cursor"]["session"] == observation["cursor"]["session"],
        "Replacement Group activation belongs to another invocation",
    )
    envelope = runtime.outcome(native)
    require(
        envelope is not None and envelope["result"]["execution_id"] == execution,
        "Replacement Group activation outcome differs",
    )
    replacement = scoped_pair(
        repository,
        roots,
        runtime.client,
        qualification,
        assignment,
        packet,
        request["input"]["group_bundle_id"],
        source_reader=source_reader,
    )
    require(
        replacement["base_key"] == pair["base_key"]
        and replacement["group_key"][2] == digest
        and json.loads(native.identity)["body"]["expected_definition"] == digest,
        "Replacement Group definition differs from its original activation",
    )
    return replacement


def scoped_original_sources(client, assignment, packet, observation):
    from adaptive_finalization import (
        approved_original_sources,
        scoped_finalization_observation,
    )
    from adaptive_native_runtime import require
    from adaptive_preparation import read_basis, requirements

    if not assignment["work"].get("requirement_sources"):
        return None
    recovery = packet.get("original_sources")
    if (
        recovery is None
        or observation is None
        or observation["lifecycle"] == "prepared"
    ):

        def reader(reference):
            return read_basis(client.repository, reference)
    else:
        scoped_finalization_observation(client, observation)
        history = scoped_history(client, observation)
        decisions = recovery.get("native_decisions")
        count = len(recovery.get("changes", [None]))
        require(
            isinstance(decisions, list) and len(decisions) == count,
            "Source recovery needs original native approval Decisions",
        )
        stamps = []
        for decision in decisions:
            rows = [
                row
                for row in history
                if row.get("attempt") == decision.get("attempt")
                and (row.get("decision") or {}).get("option") == decision.get("option")
                and row.get("validity") == "valid"
                and row.get("lifecycle") == "completed"
                and row["attempt"]["scope"] == {"kind": "base"}
                and row["attempt"]["node"]
                in {
                    "approve-diff",
                    "approve-documentation",
                    "approve-application",
                    "approve-closeout",
                    "epic-record-decision",
                }
                and decision.get("option") in {"approved", "delegated"}
            ]
            require(len(rows) == 1, "Original source approval is unverified")
            stamps.append(rows[0]["trace_sequence"])
        require(
            stamps == sorted(set(stamps)), "Original source approvals are out of order"
        )
        reader, _ = approved_original_sources(client.repository, assignment, recovery)
    requirements(
        client.repository, assignment, verify_sources=False, source_reader=reader
    )
    return reader


def scoped_retain(
    repository,
    roots,
    entrypoint,
    client,
    qualification,
    *,
    source,
    group,
    binding,
    write_root,
):
    from adaptive_admission import known_source, read_pair_package, selected_pair_graph
    from adaptive_bundles import publish_bundle
    from adaptive_native_runtime import require
    from adaptive_suitability import qualify_prepared, retention_scope

    assignment = invocation_assignment(qualification)
    plan = assignment["target"]["procedure_plan"]
    require(
        plan["entrypoint"] == entrypoint
        and Path(assignment["work"]["repository"]).resolve() == repository,
        "Retention invocation scope differs",
    )
    retention_scope(repository, assignment, client, roots=roots, write_root=write_root)
    if assignment["target"].get("prepared_definition"):
        result = qualify_prepared(
            repository,
            assignment,
            client=client,
            assessment=qualification.get("assessment"),
            source_path=source,
            group_path=group,
            binding_path=binding,
            combined_task_plan=qualification.get("combined_task_plan", False),
            retain=True,
            generation=3,
        )
        require(
            result["status"] in {"qualified", "qualified-known"}
            and result["retention"] is not None,
            "Prepared pair suitability remains due",
        )
        return {
            "status": "retained",
            "bundle_id": result["retention"]["bundle_id"],
            "path": result["retention"]["path"],
        }
    proof = selected_pair_graph(
        repository,
        source,
        group,
        binding,
        client=client,
        entrypoint=entrypoint,
        qualification=qualification,
    )
    raw = read_regular(repository, Path(source))
    group_raw = read_regular(repository, Path(group))
    record, _ = known_source(raw, group_source=group_raw, generation=3)
    _, _, known = read_pair_package(record)
    require(
        known == proof["binding"] and plan["family"] == known["family"],
        "Pair needs independently reviewed suitability",
    )

    def recheck(base_source, native_binding, *, group_source):
        check = selected_pair_graph(
            repository,
            source,
            group,
            binding,
            client=client,
            entrypoint=entrypoint,
            qualification=qualification,
        )
        require(
            check["bundle_id"] == proof["bundle_id"]
            and native_binding == known
            and sha256(base_source) == check["artifacts"]["base"]["sha256"]
            and sha256(group_source) == check["artifacts"]["group"]["sha256"],
            "Qualified pair changed during retention",
            "source-drift",
        )

    result = publish_bundle(
        repository,
        roots,
        write_root,
        raw,
        known,
        qualify=recheck,
        native_identity=client.pair_identity,
        generation=3,
        group_source=group_raw,
    )
    return {
        "status": "retained",
        "bundle_id": result["bundle_id"],
        "path": result["path"],
        "base_key": result["base_key"],
        "group_key": result["group_key"],
    }


def joined_pair_graph(proof):
    documents = proof["documents"]
    return {
        "nodes": {
            f"{scope}/{node['id']}": node
            for scope, document in documents.items()
            for node in document["graph"]["nodes"]
        },
        "boundary": documents["base"]["execution_group"],
        "group_entry": "group/" + documents["group"]["graph"]["entry"],
        "operations": proof["structural"]["operations"],
        "obligations": proof["structural"]["obligations"],
    }


def scoped_frame(observation, pair):
    from adaptive_admission import valid_digest
    from adaptive_native_runtime import require

    if observation is None:
        return None, None, None
    base = observation["base"]
    require(
        tuple(base[key] for key in ("id", "version", "digest"))
        == tuple(pair["base_key"]),
        "Native Base differs from retained identity",
        "session-conflict",
    )
    selection = observation.get("selection")
    if selection:
        require(
            selection.get("definition_digest") == pair["group_key"][2],
            "Selected Group differs from retained pair",
            "GROUP_SELECTION_STALE",
        )
    attempt = observation["cursor"]["attempt"]
    if attempt is None:
        return None, None, None
    scope = attempt["scope"]["kind"]
    key = f"{scope}/{attempt['node']}"
    graph = pair["graph"]
    operation = graph["structural"]["operations"].get(key)
    require(
        isinstance(operation, dict)
        and valid_digest(operation.get("digest"))
        and valid_digest(operation.get("origin_digest")),
        "Scoped operation is not qualified",
        "not-established",
    )
    document = graph["documents"][scope]
    placement = joined_pair_graph(graph)["nodes"][key]
    declaration = document["node_definitions"][placement["use"]]
    guidance = observation.get("guidance") or {}
    require(
        guidance.get("placement", {}).get("id") == placement["id"]
        and guidance["placement"].get("use") == placement["use"]
        and guidance.get("definition", {}).get("type") == declaration["type"]
        and sha256(canonical_json(declaration)) == operation["digest"],
        "Native current operation differs from qualified placement",
        "source-drift",
    )
    # The native renderer can fill declaration defaults. Semantic pins must agree.
    for field in ("items", "options"):
        live_items = {row["id"]: row for row in guidance["definition"].get(field, [])}
        expected_items = {row["id"]: row for row in declaration.get(field, [])}
        require(
            live_items.keys() == expected_items.keys()
            and all(
                all(
                    live_items[name].get(k) == v
                    for k, v in row.items()
                    if k not in {"prompt", "help", "label", "criteria"}
                )
                for name, row in expected_items.items()
            ),
            "Native operation declaration differs from the retained source",
            "source-drift",
        )
    return key, operation, placement


def scoped_pages(read, revision):
    from adaptive_native_runtime import require

    page, tokens = None, set()
    while True:
        previous = page
        page = read(
            **(
                {"page_token": page["next_page_token"], "previous": page}
                if page
                else {}
            )
        )
        require(
            page.get("session_revision") == revision,
            "Scoped read changed revision",
            "stale-observation",
        )
        if previous and "offset" in page:
            require(
                page["offset"] == previous["offset"] + previous["size"]
                and page["total"] == previous["total"]
                and page["unit"] == previous["unit"],
                "Scoped content pagination differs",
            )
        yield page
        token = page.get("next_page_token")
        if not token:
            require(page.get("truncated") is False, "Scoped read has no terminal page")
            return
        require(
            token not in tokens and page.get("truncated") is True,
            "Repeated scoped page token",
        )
        tokens.add(token)


def scoped_content(read, revision):
    from adaptive_native_runtime import require

    pages = list(scoped_pages(read, revision))
    first, last = pages[0], pages[-1]
    unit = first["unit"]
    require(
        first["offset"] == 0 and last["offset"] + last["size"] == first["total"],
        "Scoped content is incomplete",
    )
    if unit == "unicode_scalar":
        value = "".join(page["data"] for page in pages)
    elif unit == "list_entry":
        value = [value for page in pages for value in page["data"]]
    else:
        require(unit == "value" and len(pages) == 1, "Unexpected scoped scalar paging")
        value = first["data"]
    return {"detail": first["detail"], "value": value}


def scoped_evidence(client, observation, pair=None):
    from adaptive_native_runtime import require

    cursor = observation["cursor"]
    rows = []
    for row in (observation.get("guidance") or {}).get("evidence", []):
        declaration = row["declaration"]
        attempt = row.get("attempt")
        if attempt is None:
            require(
                not declaration.get("required"),
                "Required evidence producer attempt is missing",
                "not-established",
            )
            continue
        declared_scope = declaration["scope"]
        source = {"plan": "@plan", "execution_result": "@execution-result"}.get(
            declared_scope, declaration.get("node")
        )
        require(isinstance(source, str), "Unknown resolved evidence scope")
        for item in declaration.get("items", []):

            def read(item=item, source=source, attempt=attempt, **page):
                return client.evidence_read(
                    source,
                    item,
                    expected_consumer=cursor["attempt"],
                    expected_source_attempt=attempt,
                    if_workspace_uuid=observation["workspace"],
                    if_session_id=cursor["session"],
                    expected_session_revision=cursor["session_revision"],
                    **page,
                )

            try:
                rows.append(scoped_content(read, cursor["session_revision"]))
            except BundleError as error:
                if error.code != "EVIDENCE_NOT_AVAILABLE":
                    raise
                if declaration.get("required") and not scoped_optional_evidence(
                    client, observation, pair, attempt, item
                ):
                    raise
    return rows


def scoped_optional_evidence(client, observation, pair, attempt, name):
    from adaptive_predicates import ABSENT, evaluate_v3

    if pair is None:
        return False
    document = pair["graph"]["documents"][attempt["scope"]["kind"]]
    placement = next(
        row for row in document["graph"]["nodes"] if row["id"] == attempt["node"]
    )
    items = {
        row["id"]: row
        for row in document["node_definitions"][placement["use"]].get("items", [])
    }
    declaration = items.get(name)
    if not declaration or declaration.get("required"):
        return False
    if (
        scoped_item(client, observation, attempt, name)["detail"].get("recorded")
        is not False
    ):
        return False
    for guard in declaration.get("required_when", []):
        record = scoped_item(client, observation, attempt, guard["item"])
        value = (
            ABSENT
            if record["detail"].get("recorded") is False
            else scoped_scalar(record["value"])
        )
        if (
            evaluate_v3(
                items[guard["item"]],
                value,
                {key: value for key, value in guard.items() if key != "item"},
            )
            is False
        ):
            return True
    return not declaration.get("required_when")


def scoped_history(client, observation, execution=None, definition=None):
    cursor = observation["cursor"]
    digest = definition or observation["base"]["digest"]
    return [
        row
        for page in scoped_pages(
            lambda **page: client.history_attempts(
                cursor["session"],
                digest,
                group_execution=execution,
                if_workspace_uuid=observation["workspace"],
                **page,
            ),
            cursor["session_revision"],
        )
        for row in page["rows"]
    ]


def scoped_group_list(client, observation):
    cursor = observation["cursor"]
    return [
        row
        for page in scoped_pages(
            lambda **page: client.group_list(
                cursor["session"], if_workspace_uuid=observation["workspace"], **page
            ),
            cursor["session_revision"],
        )
        for row in page["rows"]
    ]


def scoped_item(client, observation, attempt, item):
    cursor = observation["cursor"]
    return scoped_content(
        lambda **page: client.history_item(
            cursor["session"],
            attempt,
            item,
            if_workspace_uuid=observation["workspace"],
            **page,
        ),
        cursor["session_revision"],
    )


def scoped_value(evidence, item, *, scope=None, node=None):
    values = [
        row["value"]
        for row in evidence
        if row["detail"]["item"] == item
        and (scope is None or row["detail"]["source"]["scope"] == scope)
        and (node is None or row["detail"]["source"].get("node") == node)
    ]
    if len(values) > 1 and any(value != values[0] for value in values):
        raise BundleError("not-established", "Scoped evidence is ambiguous")
    return scoped_scalar(values[0]) if values else None


def scoped_scalar(value):
    return (
        value["value"]
        if isinstance(value, dict) and "kind" in value and "value" in value
        else value
    )


def scoped_artifact(repository, value):
    """Reopen a native local JSON artifact by its recorded byte identity."""
    from adaptive_native_runtime import require, strict_json

    require(
        isinstance(value, dict)
        and value.get("kind") == "artifact"
        and value.get("location_kind") == "local_path"
        and value.get("media_type") == "application/json",
        "Original native JSON artifact is unavailable",
        "not-established",
    )
    raw = read_regular(repository, Path(value["location"]))
    require(
        sha256(raw) == value["digest"] and len(raw) == value["size_bytes"],
        "Native artifact bytes differ",
        "source-drift",
    )
    return handler_object(strict_json(raw), "native artifact payload")


def scoped_record_artifact(repository, value):
    from adaptive_native_runtime import strict_json

    if "path" in value:
        return handler_object(
            strict_json(read_regular(repository, Path(value["path"]))),
            "recorded artifact",
        )
    return scoped_artifact(repository, value)


def scoped_settlement(packet, observation):
    from adaptive_channel import scoped_reservation_surface
    from adaptive_native_runtime import require
    from adaptive_roles import (
        _valid_wrapper_profile,
        _wrapper_assignment_allowed,
        scoped_role_reservation,
        settle,
    )

    surfaces = {"native", "herdr-tui", "herdr-core", "herdr-zcode"}
    proof = packet.get("settlement")
    require(
        isinstance(proof, dict)
        and proof.get("cursor") == observation["cursor"]
        and proof.get("workspace") == observation["workspace"]
        and isinstance(proof.get("inventory"), dict)
        and set(proof["inventory"]) == surfaces
        and proof.get("pending_operations") == []
        and packet.get("pending_operations") == []
        and proof.get("active_writer") is None,
        "Four-surface settlement is incomplete",
        "not-established",
    )
    retained = packet.get("_retained_settlement")
    require(
        isinstance(retained, dict),
        "Retained settlement ledgers are absent",
        "not-established",
    )
    admission, dispatch, channel, continuation = (
        retained[name] for name in ("admission", "dispatch", "channel", "continuation")
    )
    admitted = set(admission["surfaces"])
    require(
        admitted <= surfaces
        and continuation.get("candidate")
        == packet.get("candidate")
        == proof.get("candidate")
        and continuation.get("working_copy_basis")
        == packet.get("working_copy_basis")
        == proof.get("working_copy_basis")
        and continuation.get("cursor") == observation["cursor"]
        and channel.get("pending") == continuation.get("pending") == []
        and "active_writer" in continuation
        and continuation["active_writer"] is None,
        "Retained settlement snapshot or active operation differs",
        "not-established",
    )
    expected = {}
    for ledger in (dispatch, channel, continuation):
        rows = ledger.get("operations")
        require(isinstance(rows, dict), "Retained operation inventory is missing")
        for ref, stamp in rows.items():
            require(
                ref not in expected or expected[ref] == stamp,
                "Retained operation identity conflicts",
            )
            expected[ref] = stamp
    require(
        proof.get("operations") == expected, "Settlement operation identities differ"
    )
    seen = set()
    reservations = packet.get("reservations")
    require(
        isinstance(reservations, dict) and reservations.keys() == expected.keys(),
        "Original reservation inventory is missing or incomplete",
    )
    for surface in sorted(surfaces):
        row = proof["inventory"][surface]
        references = row.get("reservations")
        required = {
            ref for ref, stamp in expected.items() if stamp["surface"] == surface
        }
        require(
            isinstance(row, dict)
            and isinstance(references, list)
            and set(references) == required
            and (bool(references) if surface in admitted else not references)
            and isinstance(row.get("reference"), str)
            and row["reference"].strip()
            and row.get("state") == ("settled" if references else "unused"),
            "Unknown surface inventory",
            "not-established",
        )
        for reference in references:
            require(
                reference not in seen and reference in reservations,
                "Reservation is missing or repeated",
            )
            seen.add(reference)
            reservation = reservations[reference]
            require(
                scoped_reservation_surface(reservation) == surface
                and expected[reference]
                == {
                    "surface": surface,
                    "request": reservation["request"]["reference"],
                    "assignment_digest": sha256(
                        canonical_json(reservation["assignment"])
                    ),
                    "actor_digest": sha256(canonical_json(reservation["instance"])),
                },
                "Reservation belongs to another transport",
            )
            if "scoped_frame" in reservation:
                scoped_role_reservation(reservation, completed=True)
            elif surface == "herdr-zcode":
                original = reservation["original"]
                report = json.loads(original["body"])
                assigned = reservation["assignment"]
                profile = assigned["target"].get(
                    "role_execution", reservation.get("profile", {})
                )
                require(
                    _valid_wrapper_profile(
                        profile, assigned["work"].get("display_role")
                    )
                    and _wrapper_assignment_allowed(assigned, profile),
                    "SO transport is not factual and read-only",
                )
                require(
                    not reservation.get("settlement", {}).get("modifying_descendants"),
                    "SO has modifying descendants",
                )
                settled = settled_support_reservation(
                    assigned, reservation["instance"], report, reservation
                )
                from adaptive_roles import factual_support_handoff

                factual_support_handoff(
                    assigned,
                    reservation["instance"],
                    report,
                    settled_reservation=settled,
                )
            else:
                require(
                    settle(reservation, reservation.get("settlement", {}))["status"]
                    == "settled",
                    "Original role request is unsettled",
                    "not-established",
                )
    require(
        seen == set(reservations), "Unreconciled reservations remain", "not-established"
    )
    return sha256(canonical_json({"proof": proof, "retained": retained}))


def scoped_authorization(packet, request, *, sources=("user", "coordinator")):
    from adaptive_native_runtime import require

    match = [
        row
        for row in packet.get("authorizations", [])
        if row.get("command") == request["command"]
        and row.get("expected") == request["expected"]
        and row.get("input_digest") == sha256(canonical_json(request["input"]))
        and row.get("source") in sources
        and isinstance(row.get("reference"), str)
        and row["reference"].strip()
        and row.get("consumed") is False
    ]
    require(
        len(match) == 1,
        "Operation needs its exact current authority",
        "authority-required",
    )
    return match[0]


def scoped_writer_authority(reservation):
    """A Writer is an original executor holding admitted repository-write effects."""
    assignment = reservation.get("assignment") or {}
    authority = assignment.get("authority") or {}
    effects = {"work", "covered-work", "document", "records", "commit", "stage"}
    return assignment.get("role") == "executor" and bool(
        effects.intersection(authority.get("effects") or ())
        or authority.get("writer_grant")
        or (assignment.get("target") or {}).get("writer_scope")
    )


def scoped_retained_writers(packet, observation):
    from adaptive_native_runtime import require

    workspace, session = observation["workspace"], observation["cursor"]["session"]
    ledger = packet.get("_retained_roles", {})
    reservations = ledger.get("reservations", {})
    require(
        not reservations or ledger.get("workspace") == workspace,
        "Retained Writer inventory is from another workspace",
        "not-established",
    )
    known = {}
    for reference, record in reservations.items():
        if not scoped_writer_authority(record):
            continue
        frame = record.get("scoped_frame") or {}
        native = (record["assignment"].get("procedure") or {}).get("native") or {}
        source_session = (frame.get("attempt") or {}).get("session") or (
            native.get("session") or {}
        ).get("id")
        require(
            source_session is not None,
            "Retained Writer has no original session",
            "not-established",
        )
        if source_session == session and frame.get("workspace", workspace) == workspace:
            require(
                record.get("request", {}).get("reference") == reference,
                "Retained Writer reservation has conflicting identity",
                "not-established",
            )
            known[reference] = record
    return known


def scoped_writer_transfer(packet, observation, operation, reservation):
    """Check the current replacement grant before offering an existing dispatch."""
    from adaptive_native_runtime import require
    from adaptive_roles import same_actor_identity

    repository = packet.get("_repository") or (
        reservation.get("scoped_frame") or {}
    ).get("repository")
    require(repository, "Original Writer worktree is unknown", "authority-required")
    scoped_check_owner_reservations(Path(repository), observation["workspace"])
    settlement = scoped_settlement(packet, observation)
    transfer = packet.get("writer_transfer")
    require(isinstance(transfer, dict), "Writer replacement grant is absent")
    previous = transfer.get("previous_reservation")
    grant = transfer.get("grant")
    current_ref = reservation["request"]["reference"]
    writers = scoped_retained_writers(packet, observation)
    require(
        all(
            packet.get("reservations", {}).get(reference) == writer
            for reference, writer in writers.items()
            if reference != current_ref
        ),
        "Settlement does not account for every prior Writer reservation",
        "authority-required",
    )
    writer = writers.get(previous)
    current = reservation["assignment"].get("authority", {}).get("writer_grant") or {}
    require(
        writer is not None
        and previous != reservation["request"]["reference"]
        and isinstance(grant, dict)
        and grant.get("source") in {"user", "coordinator"}
        and grant.get("id")
        and grant["id"] not in packet.get("consumed_grants", [])
        and grant.get("scope") == observation["cursor"]["attempt"]
        and grant.get("operation_digest") == operation["digest"]
        and grant.get("settlement") == settlement
        and grant.get("reservation") == reservation["request"]["reference"]
        and (
            current.get("id")
            or current.get("reference")
            or reservation["scoped_frame"].get("writer_grant")
        )
        == grant["id"]
        and same_actor_identity(grant.get("actor"), transfer.get("actor"))
        and same_actor_identity(grant.get("actor"), reservation["instance"]),
        "Writer replacement does not bind the settled predecessor and current grant",
        "authority-required",
    )


def scoped_role_dispatch(observation, packet, operation, reference, *, completed=False):
    from adaptive_native_runtime import require
    from adaptive_roles import scoped_role_reservation

    ledger = packet.get("_retained_roles", {})
    reservation = ledger.get("reservations", {}).get(reference)
    require(
        isinstance(reservation, dict)
        and ledger.get("workspace") == observation["workspace"]
        and reservation.get("request", {}).get("reference") == reference,
        "Original role reservation is missing or foreign",
        "authority-required",
    )
    frame = reservation["scoped_frame"]
    cursor = observation["cursor"]
    require(
        frame.get("workspace") == observation["workspace"]
        and frame.get("attempt") == cursor["attempt"]
        and frame.get("goal_revision") == cursor["goal_revision"]
        and frame.get("operation_digest") == operation["digest"]
        and frame.get("candidate") == packet.get("candidate"),
        "Original role reservation belongs to another action or candidate",
        "authority-required",
    )
    writing = scoped_writer_authority(reservation)
    if writing and not completed:
        require(
            packet.get("_repository"),
            "Original Writer worktree is unknown",
            "authority-required",
        )
        scoped_check_owner_reservations(
            Path(packet["_repository"]), observation["workspace"]
        )
        scoped_settlement(packet, observation)
    prior = scoped_retained_writers(packet, observation) if writing else {}
    if packet.get("writer_transfer_requested") is True or set(prior) - {reference}:
        scoped_writer_transfer(packet, observation, operation, reservation)
    return scoped_role_reservation(reservation, completed=completed)


def scoped_result_ready(observation, definition, current_values):
    from adaptive_native_runtime import require
    from adaptive_predicates import ABSENT, evaluate_v3

    guidance = observation["guidance"]
    current = {row["item"]: row for row in guidance["items"]}
    declared = {row["id"]: row for row in definition}
    require(
        guidance.get("ready") is True, "Group Terminal is not ready", "not-established"
    )
    # Native evaluated required_when against its current typed controller items.
    for name, item in declared.items():
        row = current.get(name)
        require(
            isinstance(row, dict) and type(row.get("required")) is bool,
            "Result item readiness is absent",
        )
        conditions = item.get("required_when", [])
        due = (
            bool(item.get("required"))
            or bool(conditions)
            and all(
                evaluate_v3(
                    declared[guard["item"]],
                    current_values.get(guard["item"], ABSENT),
                    {key: value for key, value in guard.items() if key != "item"},
                )
                is True
                for guard in conditions
            )
        )
        require(
            row["required"] == due, "Result readiness contradicts its typed conditions"
        )
        if due:
            require(
                row["satisfied"] is True,
                "An applicable Group result item is missing",
                "not-established",
            )


def scoped_basis(packet, settlement):
    from adaptive_admission import valid_digest
    from adaptive_native_runtime import bounded_text, closed, require

    basis = closed(packet.get("working_copy_basis"), "descriptor digest")
    bounded_text(basis["descriptor"], 400)
    require(valid_digest(basis["digest"]), "Missing exact working-copy digest")
    return {
        "descriptor": basis["descriptor"]
        + (" · settled proof " + settlement if settlement else ""),
        "digest": sha256(
            canonical_json({"working_copy": basis, "settlement": settlement})
        )
        if settlement
        else basis["digest"],
    }


def scoped_active_history(client, observation):
    attempt = observation["cursor"]["attempt"]
    scope = attempt["scope"]
    return scoped_history(
        client,
        observation,
        scope.get("group_execution_id"),
        scope.get("definition_digest"),
    )


def scoped_decision_entry(observation, history, pin):
    from adaptive_native_runtime import require

    active = observation["cursor"]["attempt"]
    current = [row for row in history if row["attempt"] == active]
    ordinal = observation.get("decision_entry")
    require(
        isinstance(pin, dict)
        and type(ordinal) is int
        and ordinal >= 1
        and len(current) == 1
        and current[0]["decision_entry"] == ordinal
        and pin.get("next_decision_entry") == ordinal
        and pin.get("node") == active["node"]
        and pin.get("scope") == active["scope"]
        and pin.get("session") == active["session"]
        and pin.get("goal_revision") == observation["cursor"]["goal_revision"],
        "Current and predicted Decision entry ordinals differ",
        "not-established",
    )
    return ordinal


def scoped_assessment_stage(stage, score, verdict, ordinal, report):
    from adaptive_native_runtime import require

    require(type(score) is int and 0 <= score <= 100, "Invalid independent score")
    if verdict == "success":
        require(
            stage == "not-scored" and score == 0,
            "Successful assessment must be unscored",
        )
    elif stage == "scored":
        components = report.get("components", {})
        require(
            isinstance(components, dict)
            and set(components) == {"structural", "correction", "progress"}
            and all(
                type(components[key]) is int and 0 <= components[key] <= limit
                for key, limit in (
                    ("structural", 50),
                    ("correction", 30),
                    ("progress", 20),
                )
            )
            and sum(components.values()) == score
            and (
                ordinal >= 3
                or isinstance(report.get("structural_defect"), str)
                and report["structural_defect"].strip()
            ),
            "Independent score or early structural basis differs",
        )
    else:
        require(
            score == 0
            and (
                (ordinal == 1 and stage == "not-scored")
                or (ordinal == 2 and stage == "lightweight")
            ),
            "Assessment stage does not match the Decision ordinal",
        )


def scoped_guard_status(observation, option):
    rows = [
        row
        for row in observation["guidance"].get("option_guard_statuses", [])
        if row["option_id"] == option
    ]
    if rows and rows[0]["state"] != "met":
        raise BundleError("authority-required", "Native Decision guard is not met")
    return rows[0].get("predicates", []) if len(rows) == 1 else []


def scoped_review_carryover(client, observation, groups, packet):
    """Reconcile consumed initial technical reviews with native retained attempts."""
    from adaptive_native_runtime import require

    reviews = packet.get("review_receipts", [])
    require(isinstance(reviews, list), "Missing technical review inventory")
    by_attempt = {}
    for row in reviews:
        require(
            isinstance(row, dict) and isinstance(row.get("attempt"), dict),
            "Technical review receipt is malformed",
        )
        key = row["attempt"].get("attempt")
        require(
            key not in by_attempt
            and isinstance(row.get("operation"), str)
            and bool(row["operation"]),
            "Duplicate technical review",
        )
        by_attempt[key] = row
    consumed = []
    used_operations = set()
    known = set()
    for group in sorted(groups, key=lambda row: row["activation_sequence"]):
        execution = group["execution"]
        cursor = observation["cursor"]
        shown = next(
            iter(
                scoped_pages(
                    lambda cursor=cursor, execution=execution, **page: (
                        client.group_show(
                            cursor["session"],
                            execution,
                            if_workspace_uuid=observation["workspace"],
                            **page,
                        )
                    ),
                    cursor["session_revision"],
                )
            )
        )
        require(
            shown["group"]["summary"]["definition_digest"]
            == group["definition_digest"],
            "Retained review Group definition changed",
        )
        plan = shown["group"]["plan"]
        design = next(
            (
                row["attempt"]
                for row in scoped_history(client, observation)
                if row["attempt"]["attempt"] == plan["design_attempt"]
            ),
            None,
        )
        require(design is not None, "Retained original Anchor is missing")
        carry = scoped_item(client, observation, design, "consumed-review-ordinals")
        require(
            scoped_scalar(carry["value"]) == min(len(consumed), 4)
            and any(
                row["item"] == "consumed-review-ordinals"
                and row["revision"] == carry["detail"]["item_revision"]
                and row["value_digest"] == carry["detail"]["value_digest"]
                for row in plan["items"]
            ),
            "Retained Anchor carryover differs from original review history",
        )
        for row in scoped_history(
            client, observation, execution, group["definition_digest"]
        ):
            stamps = {item["item"]: item for item in row.get("items", [])}
            ordinal_item = stamps.get("review-ordinal") or stamps.get(
                "assessment-ordinal"
            )
            if (
                not ordinal_item
                or not ordinal_item.get("recorded")
                or row["lifecycle"] != "completed"
            ):
                continue
            attempt = row["attempt"]
            name = attempt["attempt"]
            entry = by_attempt.get(name)
            value = scoped_item(client, observation, attempt, ordinal_item["item"])[
                "value"
            ]
            number = value.get("value") if isinstance(value, dict) else None
            require(
                entry is not None
                and entry["attempt"] == attempt
                and type(number) is int
                and entry.get("ordinal") == number
                and entry["operation"] not in used_operations,
                "Retained native review disagrees with original settlement",
                "not-established",
            )
            review = scoped_verified_review(
                client, observation, attempt, review_route=packet.get("_review_route")
            )
            require(
                all(
                    review.get(field) == entry.get(field)
                    for field in ("operation", "provider", "ordinal", "candidate")
                ),
                "Native review artifact differs from the retained receipt",
            )
            used_operations.add(entry["operation"])
            known.add(name)
            if review["provider"] != "not-required":
                consumed.append(number)
    require(
        known == set(by_attempt) and consumed == list(range(1, len(consumed) + 1)),
        "Review authority history is discontinuous",
        "not-established",
    )
    return min(len(consumed), 4)


def scoped_not_required_policy(client, observation, attempt, policy, candidate):
    """Reopen the selected policy and its original completed first-view basis."""
    from adaptive_admission import valid_digest
    from adaptive_native_runtime import require

    node, scope = attempt["node"], attempt["scope"]
    require(
        node in {"task-record", "epic-record"} and scope["kind"] == "group",
        "Not-required needs its qualified Squad policy path",
        "not-established",
    )
    namespace = node.split("-", 1)[0]
    history = scoped_history(
        client, observation, scope["group_execution_id"], scope["definition_digest"]
    )
    current = next((row for row in history if row["attempt"] == attempt), None)
    require(
        current is not None, "Original review attempt is missing", "not-established"
    )
    prior = {
        row["attempt"]["node"]: row
        for row in sorted(history, key=lambda item: item["trace_sequence"])
        if row["attempt"]["scope"] == scope
        and row["trace_sequence"] < current["trace_sequence"]
        and row["lifecycle"] == "completed"
        and row["validity"] == "valid"
    }
    decision = prior.get(f"{namespace}-review-policy", {})
    selected = prior.get(f"{namespace}-review-not-required", {})
    first = prior.get(f"{namespace}-first-view-basis", {})
    require(
        (decision.get("decision") or {}).get("option") == "not-required"
        and selected
        and first
        and first["trace_sequence"]
        < decision["trace_sequence"]
        < selected["trace_sequence"],
        "Original not-required policy decision or first panel is missing",
        "not-established",
    )
    native_policy = scoped_artifact(
        client.repository,
        scoped_item(client, observation, selected["attempt"], "policy-not-required")[
            "value"
        ],
    )
    basis = scoped_artifact(
        client.repository,
        scoped_item(client, observation, first["attempt"], "first-view-evidence")[
            "value"
        ],
    )
    panel = policy.get("first_panel")
    require(
        policy == native_policy
        and policy.get("additional_review") == "not-required"
        and policy.get("candidate") == basis.get("candidate") == candidate
        and policy.get("attempt") == selected["attempt"]
        and isinstance(panel, dict)
        and panel == basis.get("reports")
        and len(panel) == 3
        and all(valid_digest(pin) for pin in panel.values())
        and len(set(panel.values())) == 3,
        "Original not-required policy does not bind its qualified first panel",
        "not-established",
    )


def scoped_verified_review(client, observation, attempt, *, review_route=None):
    from adaptive_native_runtime import require

    value = scoped_item(client, observation, attempt, "review-evidence")["value"]
    review = scoped_artifact(client.repository, value)
    original = handler_pinned_body(client.repository, review.get("original"))
    check = scoped_item(client, observation, attempt, "review-route-binding-check")[
        "value"
    ]
    require(
        review.get("attempt") == attempt
        and review.get("provider")
        in {"mulgae", "herdr", "subagent-review", "waived", "not-required"}
        and isinstance(review.get("operation"), str)
        and review["operation"].strip()
        and all(
            review.get(key) == original.get(key)
            for key in ("provider", "operation", "candidate", "ordinal")
        )
        and (
            original.get("status") == "completed"
            if review["provider"] not in {"waived", "not-required"}
            else original.get("status") == "approved"
            and original.get("source") == "user"
        )
        and check.get("outcome") == "pass"
        and check.get("input_basis", {}).get("digest") == review["candidate"]
        and check.get("output_digest") == review["original"]["sha256"],
        "Original provider or waiver and native review check disagree",
        "not-established",
    )
    if review["provider"] == "not-required":
        require(
            review_route == "not-required" and review.get("ordinal") == 0,
            "Original not-required policy must use the admitted route without spending an ordinal",
            "not-established",
        )
        scoped_not_required_policy(
            client,
            observation,
            attempt,
            handler_pinned_body(client.repository, original.get("policy_basis")),
            review["candidate"],
        )
    elif review["provider"] == "mulgae":
        settlement = handler_pinned_body(
            client.repository, original.get("settlement_receipt")
        )
        publication = original.get("publication_receipt")
        require(
            settlement.get("schema") == "aquarium.technical-review-settlement/v1"
            and settlement.get("status") == "settled"
            and settlement.get("publication") == "committed"
            and isinstance(publication, str)
            and bool(publication.strip())
            and settlement.get("publication_receipt") == publication
            and settlement.get("attempt") == attempt
            and all(
                settlement.get(field) == review.get(field)
                for field in ("provider", "operation", "candidate", "ordinal")
            )
            and settlement.get("findings_digest")
            == sha256(canonical_json(original.get("findings", []))),
            "Original Mulgae publication settlement is unverified",
            "not-established",
        )
    return review | {"original_result": original}


def scoped_hardening_review(client, observation, evidence):
    from adaptive_native_runtime import require

    deferral = scoped_artifact(client.repository, evidence)
    group = observation.get("selection") or {}
    cursor = observation["cursor"]
    require(
        group.get("definition_digest") and cursor.get("selected_group"),
        "Hardening needs the selected completed Group",
    )
    trace = scoped_history(
        client, observation, cursor["selected_group"], group["definition_digest"]
    )
    terminals = [
        row["attempt"]
        for row in trace
        if row["lifecycle"] == "completed"
        and row["validity"] == "valid"
        and {"hardening-evidence", "candidate-digest"}
        <= {item["item"] for item in row.get("items", []) if item.get("recorded")}
    ]
    require(
        len(terminals) == 1
        and scoped_item(client, observation, terminals[0], "hardening-evidence")[
            "value"
        ]
        == evidence,
        "Hardening artifact does not belong to the selected native terminal",
    )
    selected_candidate = scoped_scalar(
        scoped_item(client, observation, terminals[0], "candidate-digest")["value"]
    )
    matches = []
    for row in trace:
        if row["lifecycle"] != "completed":
            continue
        for item in row.get("items", []):
            if (
                item["item"] == "review-ordinal"
                and item.get("recorded")
                and scoped_scalar(
                    scoped_item(client, observation, row["attempt"], "review-ordinal")[
                        "value"
                    ]
                )
                == 2
            ):
                matches.append(row["attempt"])
    require(
        len(matches) == 1 and deferral.get("review_attempt") == matches[0],
        "Hardening does not bind the selected Group's second Mulgae attempt",
    )
    review = scoped_verified_review(client, observation, matches[0])
    require(
        review["candidate"] == selected_candidate,
        "Second review belongs to a different selected candidate",
    )
    authority = handler_pinned_body(client.repository, deferral.get("approval"))
    return {"review": review, "authority": authority, "deferral": deferral}


def scoped_remaining_review_authority(count):
    return (
        "work-unit"
        if count < 3
        else "confirmation"
        if count == 3
        else "direction-required"
    )


def scoped_local_settle_route(
    obligation,
    evidence,
    count,
    packet,
    *,
    repository=None,
    choice=None,
    authorization=None,
    correction=None,
):
    from adaptive_native_runtime import require

    base = obligation["basis"]
    verdict = scoped_value(evidence, "assessment-verdict")
    producer, artifact = base[-2:]
    require(
        artifact == "local-settlement-authority-evidence",
        "Qualification settlement basis differs",
    )
    recorded = (
        choice
        if choice is not None
        else scoped_value(evidence, "local-settlement-authority", node=producer)
    )
    if authorization is None:
        value = scoped_value(evidence, artifact, node=producer)
        require(
            repository is not None,
            "Settlement authority artifact needs a verified repository",
        )
        authorization = scoped_artifact(repository, value)
    fresh = correction is not None
    expected = (
        "correction-authorized"
        if (fresh or scoped_remaining_review_authority(count) == "work-unit")
        else "direction-required"
    )
    require(
        recorded == expected
        and isinstance(authorization, dict)
        and authorization.get("candidate") == packet.get("candidate")
        and authorization.get("review_count") == count
        and authorization.get("authority") == expected
        and authorization.get("grant") == (correction["id"] if fresh else None),
        "Current Coordinator settlement authority must be refreshed",
        "authority-required",
    )
    if verdict == "success":
        return "settled"
    return "await-direction" if expected == "direction-required" else verdict


def scoped_correction_targets(pair, obligation):
    scope, node = obligation["decision"]
    graph = pair["graph"]["documents"][scope]["graph"]
    decision = next(row for row in graph["nodes"] if row["id"] == node)
    return {
        route["to"]
        for option, route in decision["routes"].items()
        if option in obligation["routes"] and route["effect"] == "rework"
    }


def scoped_local_correction(packet, observation, targets):
    from adaptive_native_runtime import require

    grant = packet.get("local_correction")
    if grant is None:
        return None
    cursor = observation["cursor"]
    target = grant.get("target") if isinstance(grant, dict) else None
    require(
        isinstance(grant, dict)
        and isinstance(grant.get("id"), str)
        and grant["id"].strip()
        and grant.get("source") == "user"
        and isinstance(grant.get("reference"), str)
        and grant["reference"].strip()
        and type(grant.get("consumed")) is bool
        and grant.get("candidate") == packet.get("candidate")
        and isinstance(target, dict)
        and target.get("node") in targets
        and target
        == {key: cursor[key] for key in ("session", "goal_revision", "selected_group")}
        | {"node": target["node"]},
        "Local correction grant needs an explicit ID and exact correction target",
        "authority-required",
    )
    return (
        None
        if grant["consumed"] or grant["id"] in packet.get("consumed_grants", [])
        else grant
    )


def scoped_current_values(client, observation, items):
    active = observation["cursor"]["attempt"]
    return {
        name: scoped_scalar(scoped_item(client, observation, active, name)["value"])
        for name in items
    }


def scoped_panel_proof(
    client, observation, packet, reports, sources, candidate, *, full_criteria=False
):
    from adaptive_native_runtime import require
    from adaptive_roles import scoped_role_reservation
    from adaptive_squad import scoped_squad_reports

    cursor = observation["cursor"]
    selection = observation.get("selection") or {}
    execution = cursor["selected_group"]
    definition = cursor["attempt"]["scope"].get("definition_digest") or selection.get(
        "definition_digest"
    )
    require(execution and definition, "Panel needs a selected Group")
    history = scoped_history(client, observation, execution, definition)
    ledger = packet.get("_retained_roles", {})
    require(
        ledger.get("workspace") == observation["workspace"],
        "Panel original reservations are missing",
    )
    writers = [
        row["instance"] for row in scoped_retained_writers(packet, observation).values()
    ]

    def verify(slot, row):
        selector = slot["selector"]
        _, node, item = sources[selector]
        reserved = ledger.get("reservations", {}).get(row.get("reservation"))
        require(
            isinstance(reserved, dict)
            and reserved["request"]["reference"] == row["reservation"],
            "Panel response has no original reservation",
        )
        original = scoped_role_reservation(reserved, completed=True)
        frame = original["issued"]["frame"]
        attempt = frame["attempt"]
        require(
            frame.get("candidate") == candidate
            and frame.get("role") == slot["role"]
            and frame.get("selector") == selector
            and frame.get("goal_revision") == cursor["goal_revision"]
            and attempt["scope"].get("group_execution_id") == execution
            and attempt["node"] == node
            and original["issued"]["actor"]["public_handle"] == row["actor"]
            and original["report_digest"] == row["original_digest"]
            and any(
                trace["attempt"] == attempt
                and trace["validity"] == "valid"
                and trace["lifecycle"] == "completed"
                for trace in history
            ),
            "Panel original role, scope or native attempt differs",
        )
        artifact = scoped_item(client, observation, attempt, item)["value"]
        native_report = scoped_artifact(client.repository, artifact)
        require(
            native_report == original["report"]
            or native_report.get("reports", {}).get(row["reservation"])
            == original["report_digest"],
            "Native panel item does not attest the original report",
        )
        criteria = frame.get("criteria")
        require(
            isinstance(criteria, list)
            and bool(criteria)
            and original["report"].get("criteria") == criteria
            and (
                not full_criteria
                or criteria == [row["id"] for row in observation["goal"]["criteria"]]
            ),
            "Panel report does not bind the applicable original criteria",
        )
        return original["issued"]["actor"], original["report_digest"]

    return scoped_squad_reports(
        [slot for slot, _, _ in sources.values()],
        reports,
        candidate,
        verify=verify,
        writers=writers,
    )


def scoped_scoring(client, observation, pair, packet, evidence, option):
    from adaptive_native_runtime import checked_observation, require

    active = observation["cursor"]["attempt"]
    history = scoped_active_history(client, observation)
    decision_pin = packet.get("decision_entry")
    ordinal = scoped_decision_entry(
        observation,
        history,
        decision_pin,
    )
    sources = scoped_guard_status(observation, option)
    items = {"assessment-verdict", "assessment-stage", "assessment-score"}
    typed = [guard for guard in sources if guard["item"] in items]
    if active["scope"]["kind"] != "group":
        return
    require(
        len(typed) == 3
        and {row["item"] for row in typed} == items
        and all(
            row["state"] == "met" and isinstance(row["source"], dict) for row in typed
        ),
        "Replan lacks three current technical predicates",
    )
    producer = typed[0]["source"]
    require(
        all(row["source"] == producer for row in typed), "Replan guard sources differ"
    )
    report = packet.get("phase_assessment", {})
    key = f"group/{producer['node']}"
    role = pair["graph"]["structural"]["operations"].get(key, {}).get("role")
    require(
        role == "evaluator"
        and report.get("producer") == producer
        and report.get("candidate") == packet.get("candidate")
        and report.get("original_digest"),
        "Technical basis is not independently attributed",
    )
    value = {
        field: scoped_value(evidence, field, node=producer["node"]) for field in items
    }
    if active["node"] == "task-first-view-decision":
        basis = checked_observation(
            decision_pin.get("basis_observation"),
            observation["workspace"],
            active["session"],
        )
        basis_cursor = basis["cursor"]
        current_cursor = observation["cursor"]
        current = next(row for row in history if row["attempt"] == active)
        preceding = [
            row for row in history if row["trace_sequence"] < current["trace_sequence"]
        ]
        prior = max(preceding, default=None, key=lambda row: row["trace_sequence"])
        require(
            producer["node"] == "task-result-assessment"
            and prior is not None
            and prior["attempt"] == basis_cursor["attempt"]
            and prior.get("lifecycle") == "completed"
            and prior.get("validity") == "valid"
            and basis_cursor["attempt"]["node"] == "task-first-view-basis"
            and basis_cursor["attempt"]["scope"] == active["scope"]
            and basis_cursor["selected_group"] == current_cursor["selected_group"]
            and basis_cursor["goal_revision"] == current_cursor["goal_revision"]
            and basis["next_decision_entry"] == ordinal
            and scoped_value(
                evidence, "first-view-evidence", node="task-first-view-basis"
            )
            is not None,
            "Squad first views are unresolved",
        )
        operations = pair["graph"]["structural"]["operations"]
        slots = (
            operations[key]["role_slots"]
            + operations["group/task-epic-contribution"]["role_slots"]
        )
        panel_sources = {
            "result-assessment": ("task-result-assessment", "task-result-te-report"),
            "result-assessment-operator": (
                "task-result-assessment",
                "task-result-to-reports",
            ),
            "epic-contribution": ("task-epic-contribution", "epic-contribution-report"),
        }
        views = scoped_panel_proof(
            client,
            observation,
            packet,
            packet.get("first_views"),
            {
                slot["selector"]: (slot, *panel_sources[slot["selector"]])
                for slot in slots
            },
            packet.get("candidate"),
        )
        bound_views = scoped_artifact(
            client.repository,
            scoped_value(evidence, "first-view-evidence", node="task-first-view-basis"),
        )
        require(
            bound_views.get("reports") == views
            and bound_views.get("candidate") == packet.get("candidate"),
            "Coordinator first-view basis does not bind all original assessments",
        )
    require(
        value["assessment-verdict"] == "failure"
        and value["assessment-stage"] == "scored"
        and type(value["assessment-score"]) is int
        and value["assessment-score"] >= 80,
        "Technical result does not authorize replan",
    )
    scoped_assessment_stage(
        value["assessment-stage"],
        value["assessment-score"],
        value["assessment-verdict"],
        ordinal,
        report,
    )


def scoped_activation(client, observation, pair, replacement, packet, input_value):
    from adaptive_bundles import read_regular
    from adaptive_definitions import GROUP_V1
    from adaptive_native_runtime import require

    cursor = observation["cursor"]
    plan = observation.get("plan")
    base = pair["graph"]["documents"]["base"]
    anchor = base["execution_group"]["anchor"]
    require(
        cursor["attempt"]["scope"]["kind"] == "base"
        and cursor["attempt"]["node"] == anchor
        and cursor["selected_group"] is None
        and observation.get("remaining_activations", 0) > 0
        and isinstance(plan, dict)
        and plan["design_attempt"] == cursor["attempt"]["attempt"]
        and replacement["base_key"] == pair["base_key"],
        "Activation must bind the current ready Base Anchor and retained pair",
    )
    groups = scoped_group_list(client, observation)
    previous = (
        max(groups, key=lambda row: row["activation_sequence"]) if groups else None
    )
    require(
        input_value["predecessor"] == (previous["execution"] if previous else None),
        "Activation predecessor differs",
        "GROUP_SELECTION_STALE",
    )
    by_id = {row["execution"]: row for row in groups}
    for row in input_value["prior_work"]:
        old = by_id.get(row["group_execution_id"])
        require(
            old is not None and old["outcome"] != "running",
            "Prior work does not name retained closed work",
        )
        if "attempt" in row or "item" in row:
            attempt_id = row["attempt"] if "attempt" in row else row["item"]["attempt"]
            attempts = scoped_history(
                client, observation, old["execution"], old["definition_digest"]
            )
            exact = [
                attempt["attempt"]
                for attempt in attempts
                if attempt["attempt"]["attempt"] == attempt_id
            ]
            require(len(exact) == 1, "Prior work attempt is unknown")
            if "item" in row:
                item = scoped_item(client, observation, exact[0], row["item"]["item"])
                require(
                    item["detail"]["value_digest"] == row["item"]["value_digest"],
                    "Prior-work item digest changed",
                )
    plan_inputs = set(base["execution_group"]["plan_inputs"])
    checks = {name for name in plan_inputs if name.endswith("plan-assessment-check")}
    fields = checks | (
        {"consumed-review-ordinals", "remaining-review-authority"} & plan_inputs
    )
    selected = scoped_current_values(client, observation, fields)
    for name in checks:
        check = selected[name]
        pin = packet.get("plan_assessments", {}).get(name, {})
        require(
            isinstance(check, dict)
            and check.get("outcome") == "pass"
            and pin.get("output_digest") == check.get("output_digest")
            and pin.get("design_attempt") == plan["design_attempt"]
            and pin.get("input_basis") == check.get("input_basis")
            and bool(pin.get("evaluator"))
            and pin.get("evaluator") not in packet.get("writers", []),
            "Current independent Anchor plan assessment is missing",
            "authority-required",
        )
    if "consumed-review-ordinals" in fields:
        count = scoped_review_carryover(client, observation, groups, packet)
        require(
            selected["consumed-review-ordinals"] == count
            and selected["remaining-review-authority"]
            == scoped_remaining_review_authority(count),
            "Anchor review carryover differs from retained history",
        )
    member = client.preview_member(replacement["group_path"], schema=GROUP_V1)
    require(
        member["key"] == replacement["group_key"],
        "Replacement Group changed",
        "source-drift",
    )
    source = read_regular(client.repository, replacement["group_path"])
    require(
        sha256(source) == member["source_sha256"], "Group changed before activation"
    )
    payload = {
        "schema": "podway.group-activate-input/v1",
        "source": {"kind": "document", "format": "yaml", "source": source.decode()},
        "expected_definition": member["key"][2],
        "plan": plan,
        "predecessor": input_value["predecessor"],
        "prior_work": input_value["prior_work"],
        "working_copy_basis": scoped_basis(packet, None),
    }
    body = {
        key: value for key, value in payload.items() if key not in {"schema", "source"}
    }
    body["group"] = member["document"]
    body["prior_work"] = [
        {
            "group": row["group_execution_id"],
            "item": row.get("item"),
            "choice": row["choice"],
            "rationale": row["rationale"],
        }
        for row in payload["prior_work"]
    ]
    return payload, body


def scoped_templates(observation):
    from adaptive_native_runtime import INPUT_FIELDS, require, stdin_context

    if observation is None:
        return {"session.start"}
    cursor = observation["cursor"]
    preconditions = stdin_context(observation["workspace"], cursor, "")["cursor"]
    active = set()
    for row in observation.get("mutation_templates", []):
        name = row.get("command")
        if name in INPUT_FIELDS:
            require(
                row.get("authority") == "optimistic_concurrency_only"
                and row.get("preconditions") == preconditions,
                "Native operation preconditions changed",
                "stale-observation",
            )
            active.add(name)
    lifecycle = observation["lifecycle"]
    # No running preserve template or revise template exists in the v8 contract.
    if lifecycle == "running":
        active.update({"session.start_replace", "goal.revise"})
    if lifecycle == "completed" and observation.get("goal"):
        active.add("goal.revise")
    return active


def scoped_approval_history(client, observation, approval, *, target_cursor=None):
    from adaptive_native_runtime import require

    require(
        isinstance(approval, dict),
        "Original Base effect approval is missing",
        "authority-required",
    )
    source = approval.get("decision_attempt")
    target = approval.get("active_attempt")
    cursor = target_cursor or observation["cursor"]
    retry = approval.get("option") == "retry-application"
    retry_targets = {
        "approve-application": "apply-documents",
        "approve-documentation": "document",
        "epic-record-decision": "epic-apply-records",
    }
    require(
        isinstance(source, dict)
        and source.get("scope") == {"kind": "base"}
        and source.get("node")
        in {
            "approve-closeout",
            "approve-diff",
            "approve-application",
            "approve-documentation",
            "task-commit-decision",
            "epic-master-decision",
            "epic-correction-commit-decision",
            "epic-record-decision",
        }
        and approval.get("option")
        in {
            "approved",
            "delegated",
            "accepted-no-new-commit",
            "accepted-verified-existing",
            "retry-application",
        }
        and target == cursor["attempt"]
        and (not retry or retry_targets.get(source["node"]) == target["node"]),
        "Approval and current Base transition are unbound",
        "authority-required",
    )
    history = scoped_history(client, observation)
    past = [
        row
        for row in history
        if row["attempt"] == source
        and (row.get("decision") or {}).get("option") == approval["option"]
    ]
    current = [row for row in history if row["attempt"] == target]
    require(
        len(past) == len(current) == 1
        and (past[0]["validity"] == "valid" or retry and past[0]["validity"] == "stale")
        and past[0]["lifecycle"] == "completed"
        and current[0]["trace_sequence"] > past[0]["trace_sequence"]
        and past[0]["selected_group"] == cursor["selected_group"],
        "Approval Decision and verified native history differ",
        "authority-required",
    )
    span = [
        row
        for row in history
        if past[0]["trace_sequence"]
        <= row["trace_sequence"]
        <= current[0]["trace_sequence"]
    ]
    lineage = [row["attempt"] for row in span]
    require(
        lineage[0] == source
        and lineage[-1] == target
        and all(row["validity"] == "valid" for row in (span[1:] if retry else span))
        and (not retry or len(span) == 2)
        and len({row["attempt"]["node"] for row in span}) == len(span)
        and approval.get("trace") == lineage,
        "Effect approval transition is stale",
        "authority-required",
    )


def scoped_owner_preflight(client, observation, packet, grant, *, kind, expected):
    """Existing effect owners call this while holding the Store lock."""
    from adaptive_finalization import (
        scoped_finalization_observation,
        scoped_git_images,
        scoped_staged_paths,
        scoped_staged_tree,
        scoped_worktree_fingerprint,
    )
    from adaptive_native_runtime import checked_observation, require

    scoped_finalization_observation(client, observation)
    fresh = checked_observation(
        client.observe(
            if_workspace_uuid=observation["workspace"],
            if_session_id=expected["session"],
        ),
        observation["workspace"],
        expected["session"],
    )
    require(
        fresh["cursor"] == expected == observation["cursor"],
        "Effect owner cursor changed",
        "stale-observation",
    )
    node = expected["attempt"]["node"]
    require(
        expected["attempt"]["scope"] == {"kind": "base"}
        and node in SCOPED_EFFECT_ACTIONS
        and (
            node != "closeout" or (fresh.get("goal") or {}).get("outcome") == "achieved"
        )
        and kind in {"document", "records", "stage", "commit"}
        and SCOPED_EFFECT_ACTIONS[node]
        in {kind, "closeout", "commit" if kind == "stage" else kind},
        "Current attempt grants no such external effect",
        "authority-required",
    )
    scoped_settlement(packet, fresh)
    approval = packet.get("effect_approval")
    scoped_approval_history(client, fresh, approval)
    require(
        isinstance(grant, dict)
        and isinstance(grant.get("id"), str)
        and grant["id"] not in packet.get("consumed_grants", [])
        and grant.get("consumed_by") is None
        and grant.get("target") == approval.get("candidate") == packet.get("candidate")
        and grant.get("attempt") == expected["attempt"]
        and grant.get("kind") == kind,
        "Effect grant is consumed, absent, or belongs to a different attempt",
        "authority-required",
    )
    require(
        packet.get("_retained_effect_grants", {}).get(grant["id"]) == grant,
        "Per-effect grant is absent from the admitted original owner record",
        "authority-required",
    )
    before = scoped_git_images(client.repository, grant["paths"])
    tree = scoped_staged_tree(client.repository) if kind == "commit" else None
    if node in {"epic-apply-records", "epic-closeout-commit"}:
        accepted = scoped_master_binding(client, fresh, packet, "new-commit")
        accepted_paths = set(accepted["paths"])
        require(
            grant["target"] == accepted["candidate"]
            and set(grant["paths"]) <= accepted_paths
            and (
                kind != "stage"
                or scoped_staged_paths(client.repository) <= accepted_paths
            ),
            "Closeout effect grant or staged paths differ from the native Master acceptance",
            "authority-required",
        )
    if kind == "commit" and node == "epic-closeout-commit":
        scoped_master_commit_scope(accepted, grant, tree)
        require(
            scoped_staged_paths(client.repository) == accepted_paths,
            "Staged paths differ from the native Master acceptance",
            "authority-required",
        )
    require(
        before == grant.get("before")
        and (
            kind != "commit"
            or (grant.get("parent") == before["head"] and grant.get("tree") == tree)
        ),
        "Effect preimages, index, or approved commit composition changed",
        "source-drift",
    )
    return {
        "cursor": expected,
        "grant": grant["id"],
        "approval": sha256(canonical_json(approval)),
        "paths": grant["paths"],
        "before": before,
        "kind": kind,
        "grant_digest": sha256(canonical_json(grant)),
        **(
            {
                "outside_scope": scoped_worktree_fingerprint(
                    client.repository,
                    grant["paths"],
                    scoped_owner_path(
                        client.repository, fresh["workspace"], grant["id"]
                    ),
                )
            }
            if kind in {"document", "records"}
            else {}
        ),
    }


def scoped_journal_entries(repository, journal, extension):
    with directory(repository, journal, allow_missing=True) as fd:
        if fd is None:
            return []
        return sorted(
            name
            for name in os.listdir(fd)
            if re.fullmatch(r"[0-9a-f]{64}\." + extension, name)
        )


def scoped_owner_path(repository, workspace, grant_id):
    journal = scoped_store_journal(repository, workspace, owner=True)
    return journal / (sha256(grant_id.encode()).split(":")[1] + ".owner")


def scoped_owner_ticket(repository, packet, grant_id):
    from adaptive_native_runtime import require

    path = scoped_owner_path(repository, packet["workspace"], grant_id)
    row = scoped_pending_record(repository, path.parent, path.name)
    require(
        row is not None,
        "Original effect owner authorization ticket is missing",
        "authority-required",
    )
    return row


def scoped_verify_owner_state(repository, packet, grant, receipt):
    from adaptive_native_runtime import require

    journal = scoped_store_journal(repository, packet["workspace"], owner=True)
    name = sha256(grant["id"].encode()).split(":")[1] + ".owner"
    proof = scoped_owner_ticket(repository, packet, grant["id"])
    state = scoped_pending_state(repository, journal, name, proof)
    require(
        proof == grant.get("preflight")
        and state is not None
        and state["status"] == "verified"
        and state.get("receipt_digest") == sha256(canonical_json(receipt)),
        "Effect receipt has no reconciled original owner reservation",
        "outcome-unknown",
    )


def scoped_reconcile_effect_owner(client, observation, packet, grant, *, receipt=None):
    """Called by the effect owner while holding the Store lock, never by apply."""
    from adaptive_finalization import (
        scoped_effect_receipt,
        scoped_git_images,
        scoped_worktree_fingerprint,
    )
    from adaptive_native_runtime import checked_observation, require

    repository, workspace = client.repository, observation["workspace"]
    cursor = observation["cursor"]
    current = checked_observation(
        client.observe(if_workspace_uuid=workspace, if_session_id=cursor["session"]),
        workspace,
        cursor["session"],
    )
    require(
        current["cursor"] == cursor,
        "Native state changed at effect reconciliation",
        "stale-observation",
    )
    approval = packet["effect_approval"]
    proof = scoped_owner_ticket(repository, packet, grant["id"])
    scoped_approval_history(client, current, approval)
    revisions = scoped_same_attempt_revisions(client, packet, current)
    require(
        proof.get("approval") == sha256(canonical_json(approval))
        and proof == grant.get("preflight")
        and proof.get("cursor") in (cursor, *revisions),
        "Effect reservation belongs to a different approval or attempt",
        "authority-required",
    )
    path = scoped_owner_path(repository, workspace, grant["id"])
    if proof["kind"] in {"records", "document"}:
        require(
            proof.get("outside_scope")
            == scoped_worktree_fingerprint(
                repository,
                proof["paths"],
                path,
            ),
            "Working tree changed outside the approved document or record paths",
            "source-drift",
        )
    if receipt is None:
        require(
            grant.get("consumed_by") is None
            and scoped_git_images(repository, grant["paths"]) == proof["before"],
            "The original effect is neither reconciled nor provably absent",
            "outcome-unknown",
        )
        resolution = {"resolution": "no-effect"}
    else:
        scoped_effect_receipt(
            repository, current, receipt, approval, grant, revisions=revisions
        )
        resolution = {"receipt_digest": sha256(canonical_json(receipt))}
    scoped_journal_state(
        repository, path.parent, path.name, proof, status="verified", **resolution
    )


def scoped_check_owner_reservations(repository, workspace):
    from adaptive_native_runtime import require

    journal = scoped_store_journal(repository, workspace, owner=True)
    for name in scoped_journal_entries(repository, journal, "owner"):
        reservation = scoped_pending_record(repository, journal, name)
        require(
            reservation is not None,
            "Original effect reservation disappeared",
            "outcome-unknown",
        )
        state = scoped_pending_state(repository, journal, name, reservation)
        require(
            state is not None and state["status"] == "verified",
            "An earlier effect owner reservation is unresolved",
            "outcome-unknown",
        )


@contextmanager
def scoped_effect_owner(client, observation, packet, grant, *, kind, expected):
    """Hold the Store lock until the separate effect owner completes or fails."""
    from adaptive_bundles import git
    from adaptive_native_runtime import require

    repository, workspace = client.repository, observation["workspace"]
    with scoped_store_lock(repository, workspace) as locked:
        scoped_check_journals(repository, workspace, None)
        scoped_check_owner_reservations(repository, workspace)
        proof = scoped_owner_preflight(
            client, observation, packet, grant, kind=kind, expected=expected
        )
        path = scoped_owner_path(repository, workspace, grant["id"])
        require(
            git(repository, "check-ignore", "--quiet", "--", str(path)).returncode == 0,
            "Owner authorization journal must be ignored",
        )
        require(
            scoped_pending_record(repository, path.parent, path.name) is None,
            "The one-time owner grant already has a reserved operation",
            "authority-required",
        )
        scoped_save_pending(repository, path.parent, path.name, proof)
        locked()
        yield proof


def scoped_verified_journals(repository, packet, workspace):
    path = scoped_store_journal(repository, workspace)
    for name in scoped_journal_entries(repository, path, "json"):
        pending = scoped_pending_record(repository, path, name)
        state = scoped_pending_state(repository, path, name, pending)
        if state and state["status"] == "verified":
            yield pending, state


def scoped_same_attempt_revisions(client, packet, observation):
    current = observation["cursor"]
    chain = {}
    for pending, state in scoped_verified_journals(
        client.repository, packet, observation["workspace"]
    ):
        before = (pending["before"] or {}).get("cursor")
        after = state["cursor"]
        if (
            pending["native"]["command"] in {"item.record_many", "goal.assess_criteria"}
            and before
            and all(
                before[k] == after[k] == current[k]
                for k in ("session", "attempt", "goal_revision", "selected_group")
            )
            and after["session_revision"] == before["session_revision"] + 1
        ):
            chain[after["session_revision"]] = before
    version = current["session_revision"]
    result = []
    while version in chain:
        result.append(chain[version])
        version -= 1
    return result


def scoped_effect_gate(client, observation, packet, *, required, kind=None):
    from adaptive_finalization import (
        scoped_effect_receipt,
        scoped_finalization_observation,
    )
    from adaptive_native_runtime import require

    scoped_settlement(packet, observation)
    scoped_finalization_observation(client, observation)
    receipts = packet.get("effect_receipts", [])
    require(isinstance(receipts, list), "Effect inventory is invalid")
    if not receipts and not required:
        return
    approval = packet.get("effect_approval")
    scoped_approval_history(client, observation, approval)
    if not receipts:
        require(
            kind is None,
            "Required external effect receipt is missing",
            "not-established",
        )
        no_effect = packet.get("no_effect")
        require(
            isinstance(no_effect, dict)
            and no_effect.get("approval") == approval
            and no_effect.get("candidate") == packet.get("candidate")
            and no_effect.get("reference")
            and no_effect.get("outstanding") == [],
            "Current external effect receipt is missing",
            "not-established",
        )
        return
    grants = packet.get("effect_grants")
    require(isinstance(grants, dict), "Original effect grants are missing")
    used = set()
    for receipt in receipts:
        gid = receipt.get("grant")
        require(
            gid not in used and gid in grants, "Missing or reused external effect grant"
        )
        used.add(gid)
        scoped_verify_owner_state(client.repository, packet, grants[gid], receipt)
        scoped_effect_receipt(
            client.repository,
            observation,
            receipt,
            approval,
            grants[gid],
            revisions=scoped_same_attempt_revisions(client, packet, observation),
        )
    require(
        used == set(grants)
        and (kind is None or kind in {r.get("kind") for r in receipts}),
        "Required effect kind or receipt inventory is unresolved",
    )


def scoped_prior_effect(
    client,
    observation,
    packet,
    receipt,
    approval,
    grant,
    *,
    node=None,
    allow_archived=False,
    cursor_pin=None,
):
    from adaptive_finalization import scoped_effect_receipt
    from adaptive_native_runtime import (
        NativeRuntimeClient,
        request_from_pending,
        require,
    )

    runtime = NativeRuntimeClient(client)
    target = approval.get("active_attempt") if isinstance(approval, dict) else None
    require(
        isinstance(target, dict) and (node is None or target.get("node") == node),
        "Original native commit attempt is unavailable",
    )
    original = observation
    if target["session"] != observation["cursor"]["session"]:
        require(allow_archived, "New commit belongs to another session")
        original = runtime.archive_show(observation["workspace"], target["session"])[
            "observation"
        ]
    rows = [row for row in scoped_history(client, original) if row["attempt"] == target]
    require(
        len(rows) == 1
        and rows[0]["lifecycle"] == "completed"
        and rows[0]["validity"] == "valid",
        "Native commit attempt is not completed and valid",
    )
    cursors = [
        (pending, state)
        for pending, state in scoped_verified_journals(
            client.repository, packet, original["workspace"]
        )
        if pending["native"]["command"] == "session.complete"
        and pending["before"]["cursor"]["attempt"] == target
    ]
    require(
        len(cursors) == 1, "Original native commit completion transaction is missing"
    )
    pending, state = cursors[0]
    before = pending["before"]
    native = request_from_pending(pending["native"])
    stored = runtime.outcome(native)
    require(
        stored is not None
        and stored["request_id"] == state["request_id"]
        and (cursor_pin is None or before["cursor"] == cursor_pin)
        and sha256(canonical_json(receipt))
        in pending["metadata"].get("owner_effect_digests", []),
        "Original commit cursor or native outcome is unverified",
    )
    scoped_approval_history(client, original, approval, target_cursor=before["cursor"])
    scoped_verify_owner_state(client.repository, packet, grant, receipt)
    scoped_effect_receipt(
        client.repository,
        before,
        receipt,
        approval,
        grant,
        revisions=scoped_same_attempt_revisions(client, packet, before),
    )


def scoped_master_native(client, observation):
    from adaptive_admission import valid_digest
    from adaptive_native_runtime import require

    cursor = observation["cursor"]
    current = cursor["attempt"]
    require(
        current and current["scope"] == {"kind": "base"},
        "Master acceptance requires the selected Base",
    )
    active = current["node"] == "epic-master-acceptance"
    if active:
        attempt = current
    else:
        history = scoped_history(client, observation)
        matches = [
            row
            for row in history
            if row["attempt"]["node"] == "epic-master-acceptance"
            and row["attempt"]["scope"] == {"kind": "base"}
            and row["lifecycle"] == "completed"
            and row["validity"] == "valid"
        ]
        require(
            len(matches) == 1,
            "Prior native Master acceptance is missing or ambiguous",
            "not-established",
        )
        attempt = matches[0]["attempt"]
    values = {
        item: scoped_scalar(scoped_item(client, observation, attempt, item)["value"])
        for item in (
            "master-state",
            "closeout-resolution",
            "closeout-resolution-evidence",
            "accepted-closeout-readiness",
        )
    }
    acceptance = scoped_artifact(
        client.repository, values["closeout-resolution-evidence"]
    )
    mode = values["closeout-resolution"]
    options = {
        "new-commit": "approved",
        "verified-existing": "accepted-verified-existing",
        "no-new-commit": "accepted-no-new-commit",
    }
    paths = acceptance.get("paths")
    tree = acceptance.get("tree")
    require(
        values["master-state"] == "accepted"
        and mode in options
        and acceptance.get("mode") == mode
        and values["accepted-closeout-readiness"].get("outcome") == "pass"
        and acceptance.get("session") == cursor["session"]
        and acceptance.get("goal_revision") == cursor["goal_revision"]
        and valid_digest(acceptance.get("candidate"))
        and isinstance(tree, str)
        and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", tree)
        and isinstance(paths, list)
        and all(
            isinstance(path, str)
            and path
            and not Path(path).is_absolute()
            and ".." not in Path(path).parts
            and path == Path(path).as_posix()
            for path in paths
        )
        and len(paths) == len(set(paths)),
        "Exact native Master candidate, tree, and paths are unavailable",
        "not-established",
    )
    if not active and current["node"] != "epic-master-decision":
        decisions = [
            row
            for row in history
            if row["attempt"]["node"] == "epic-master-decision"
            and row["lifecycle"] == "completed"
            and row["validity"] == "valid"
            and row["trace_sequence"] > matches[0]["trace_sequence"]
        ]
        require(
            len(decisions) == 1
            and (decisions[0].get("decision") or {}).get("option") == options[mode],
            "Original native decision did not select this closeout mode",
            "not-established",
        )
    return acceptance


def scoped_postcommit_master(client, observation, packet):
    from adaptive_native_runtime import (
        NativeRuntimeClient,
        request_from_pending,
        require,
    )

    acceptance = scoped_master_native(client, observation)
    cursor = observation["cursor"]
    history = scoped_history(client, observation)
    completed = [
        row["attempt"]
        for row in history
        if row["attempt"]["node"] == "epic-postcommit"
        and row["lifecycle"] == "completed"
        and row["validity"] == "valid"
    ]
    require(
        len(completed) == 1,
        "Original verified postcommit attempt is missing",
        "not-established",
    )
    records = [
        (original, state)
        for original, state in scoped_verified_journals(
            client.repository, packet, observation["workspace"]
        )
        if original["native"]["command"] == "session.complete"
        and original["before"]["cursor"]["attempt"] == completed[0]
        and state["cursor"]["attempt"] == cursor["attempt"]
    ]
    require(
        len(records) == 1,
        "Verified postcommit completion is not retained",
        "not-established",
    )
    original, state = records[0]
    saved = original["metadata"].get("master_closeout")
    outcome = NativeRuntimeClient(client).outcome(
        request_from_pending(original["native"])
    )
    require(
        saved
        == {
            "mode": acceptance["mode"],
            "acceptance_digest": sha256(canonical_json(acceptance)),
        }
        and outcome is not None
        and outcome["request_id"] == state["request_id"],
        "Postcommit mode or acceptance differs from the verified native completion",
        "not-established",
    )
    return acceptance


def scoped_master_binding(client, observation, packet, mode):
    from adaptive_native_runtime import require

    acceptance = scoped_master_native(client, observation)
    cursor = observation["cursor"]
    candidate = packet.get("candidate")
    require(
        packet.get("master_acceptance") == acceptance
        and mode in {"new-commit", "verified-existing", "no-new-commit"}
        and acceptance.get("source") == "user"
        and acceptance.get("decision") == "accepted"
        and acceptance.get("mode") == mode
        and acceptance.get("candidate") == candidate
        and acceptance.get("session") == cursor["session"]
        and acceptance.get("goal_revision") == cursor["goal_revision"],
        "Exact current Master acceptance is required",
    )
    return acceptance


def scoped_master_commit_scope(acceptance, grant, tree):
    from adaptive_native_runtime import require

    require(
        isinstance(grant, dict)
        and grant.get("target") == acceptance["candidate"]
        and grant.get("paths") == acceptance["paths"]
        and grant.get("tree") == tree == acceptance["tree"],
        "Closeout commit grant differs from the native Master candidate, tree or paths",
        "authority-required",
    )


def scoped_master_closeout(client, observation, packet, mode, *, postcommit=False):
    from adaptive_finalization import scoped_finalization_observation, scoped_git_images
    from adaptive_native_runtime import require
    from adaptive_squad import scoped_verified_existing

    acceptance = scoped_master_binding(client, observation, packet, mode)
    candidate = acceptance["candidate"]
    scoped_settlement(packet, observation)
    scoped_finalization_observation(client, observation)
    if mode == "verified-existing":
        receipt = packet.get("existing_commit")
        scoped_verified_existing(acceptance, receipt, candidate)
        original = packet.get("original_commit_grant")
        require(
            isinstance(original, dict)
            and original.get("reference") == receipt["original_authority"]
            and original.get("id") in packet.get("consumed_grants", [])
            and receipt.get("kind") == "commit"
            and packet.get("effect_receipts") == [],
            "Original commit grant is missing or unconsumed",
        )
        original_approval = original.get("native_approval")
        scoped_prior_effect(
            client,
            observation,
            packet,
            receipt,
            original_approval,
            original,
            allow_archived=True,
        )
    elif mode == "no-new-commit":
        no_effect = packet.get("no_effect", {})
        require(
            packet.get("effect_receipts") == []
            and no_effect.get("candidate") == candidate
            and no_effect.get("outstanding") == []
            and no_effect.get("reference"),
            "Read-only closeout needs verified proof of no outstanding effects",
        )
        require(
            scoped_git_images(client.repository, acceptance.get("paths"))
            == acceptance.get("zero_effect_basis")
            == no_effect.get("baseline"),
            "No-effect repository state changed",
        )
        from adaptive_bundles import git

        live_tree = git(client.repository, "rev-parse", "--verify", "HEAD^{tree}")
        require(
            live_tree.returncode == 0
            and live_tree.stdout.decode().strip() == acceptance["tree"],
            "No-effect acceptance tree does not match native HEAD",
        )
    elif postcommit:
        receipts = packet.get("effect_receipts", [])
        approval = packet.get("effect_approval")
        require(
            len(receipts) == 1
            and receipts[0].get("kind") == "commit"
            and isinstance(approval, dict)
            and approval.get("decision_attempt", {}).get("node")
            == "epic-record-decision",
            "New-commit requires the original approved closeout commit receipt",
        )
        grant = packet.get("effect_grants", {}).get(receipts[0].get("grant"))
        scoped_master_commit_scope(acceptance, grant, receipts[0].get("tree"))
        scoped_prior_effect(
            client,
            observation,
            packet,
            receipts[0],
            approval,
            grant,
            node="epic-closeout-commit",
        )
    return acceptance


def scoped_whole_epic_closeout(client, observation, packet, evidence, pair):
    from adaptive_native_runtime import require

    history = scoped_history(client, observation)
    names = (
        "epic-correction-postcommit-decision",
        "epic-restore-integration-basis",
        "epic-whole-epic-assessment",
        "epic-whole-epic-confirmation-decision",
    )
    rows = {
        row["attempt"]["node"]: row
        for row in history
        if row["attempt"]["node"] in names
        and row["validity"] == "valid"
        and row["lifecycle"] == "completed"
    }
    correction = rows.get(names[0])
    if correction is None or correction["decision"]["option"] != "verified":
        return
    require(
        set(rows) == set(names),
        "Verified correction needs a fresh whole-Epic basis and confirmation",
    )
    sequence = [rows[node]["trace_sequence"] for node in names]
    confirmation = packet.get("whole_epic_confirmation", {})
    require(
        sequence == sorted(set(sequence))
        and rows[names[-1]]["decision"]["option"] == "confirmed"
        and confirmation.get("status") == "confirmed"
        and confirmation.get("candidate") == packet.get("candidate")
        and confirmation.get("goal_revision") == observation["cursor"]["goal_revision"]
        and confirmation.get("assessment_attempt") == rows[names[2]]["attempt"]
        and confirmation.get("report") is not None
        and confirmation["report"]
        == scoped_value(evidence, "whole-epic-assessment-report", node=names[2])
        and confirmation.get("basis") is not None
        and confirmation["basis"]
        == scoped_value(evidence, "integration-basis", node=names[1])
        and scoped_value(
            evidence, "postcommit-evidence", node="epic-correction-postcommit"
        )
        is not None,
        "Post-correction confirmation does not bind the restored whole-Epic candidate",
    )
    correction_packet = packet.get("correction_effect", {})
    receipt = correction_packet.get("receipt")
    grant = correction_packet.get("grant")
    approval = correction_packet.get("approval")
    require(
        isinstance(receipt, dict)
        and receipt.get("kind") == "commit"
        and isinstance(grant, dict),
        "Current verified correction commit evidence is missing",
    )
    scoped_prior_effect(
        client,
        observation,
        packet,
        receipt,
        approval,
        grant,
        node="epic-correction-commit",
    )
    basis = scoped_artifact(client.repository, confirmation["basis"])
    report = scoped_artifact(client.repository, confirmation["report"])
    slots = pair["graph"]["structural"]["operations"][
        "group/epic-integration-assessment"
    ]["role_slots"]
    original_candidate = basis.get("original_candidate")
    panel = scoped_panel_proof(
        client,
        observation,
        packet,
        packet.get("integration_reports"),
        {
            slot["selector"]: (slot, "epic-integration-assessment", slot["items"][0])
            for slot in slots
        },
        original_candidate,
        full_criteria=True,
    )
    check = scoped_value(evidence, "evaluator-applicability", node=names[2])
    original_checks = basis.get("checks")
    current_criteria = [row["id"] for row in observation["goal"]["criteria"]]
    scoped_whole_epic_results(report, current_criteria)
    require(
        basis.get("candidate") == report.get("candidate") == packet["candidate"]
        and basis.get("correction_commit")
        == report.get("correction_commit")
        == receipt["commit"]
        and basis.get("tree") == report.get("tree") == receipt["tree"]
        and basis.get("panel") == report.get("panel") == panel
        and basis.get("criteria") == report.get("criteria") == current_criteria
        and isinstance(original_checks, dict)
        and original_checks
        and report.get("checks") == original_checks
        and isinstance(check, dict)
        and check.get("outcome") == "pass"
        and check.get("output_digest") == confirmation["report"].get("digest"),
        "Whole-Epic confirmation omits verified commit, original panel, checks or current criteria",
    )
    for name, pin in original_checks.items():
        proof = handler_pinned_body(client.repository, pin)
        require(
            proof.get("check") == name
            and proof.get("candidate") == packet["candidate"]
            and proof.get("outcome") == "pass",
            "Current whole-Epic check evidence is unverified",
        )


def scoped_whole_epic_results(report, criteria):
    from adaptive_native_runtime import require

    results = report.get("criterion_results")
    require(
        isinstance(results, list)
        and all(
            isinstance(row, dict) and row.get("status") == "satisfied"
            for row in results
        )
        and [row.get("id") for row in results] == criteria
        and type(report.get("unmet")) is int
        and report["unmet"] == 0
        and type(report.get("unverified")) is int
        and report["unverified"] == 0
        and report.get("unresolved_obligations") == [],
        "Whole-Epic assessment has unmet, unverified or unresolved obligations",
        "not-established",
    )


def scoped_decision_policy(
    client, observation, pair, packet, request, placement, evidence
):
    from adaptive_diagnosis import scoped_cause_route
    from adaptive_finalization import scoped_hardening
    from adaptive_native_runtime import require

    option = request["input"]["option"]
    node = observation["cursor"]["attempt"]["node"]
    route = placement.get("routes", {}).get(option)
    require(isinstance(route, dict), "Decision option is not in the retained route map")
    scoped_guard_status(observation, option)
    if node == "decide-investigation":
        refs = scoped_current_values(client, observation, ["cause-evidence-refs"])
        require(
            isinstance(refs["cause-evidence-refs"], list),
            "War Room must record the cause evidence list",
        )
    if node == "decide-cause-and-scope":
        refs = scoped_value(
            evidence, "cause-evidence-refs", node="decide-investigation"
        )
        verified = {}
        if isinstance(refs, list) and refs:
            scope = observation["cursor"]["attempt"]["scope"]
            trace = scoped_history(
                client,
                observation,
                scope["group_execution_id"],
                scope["definition_digest"],
            )
            research = [
                row["attempt"]
                for row in trace
                if row["attempt"]["node"] == "investigate"
                and row["validity"] == "valid"
                and row["lifecycle"] == "completed"
            ]
            require(len(research) == 1, "Current original investigation is unresolved")
            value = scoped_item(client, observation, research[0], "research-evidence")[
                "value"
            ]
            verified = scoped_artifact(client.repository, value).get("causes", {})
            require(
                isinstance(verified, dict),
                "Original cause evidence inventory is missing",
            )
            verified = {
                ref: handler_pinned_body(client.repository, pin)
                for ref, pin in verified.items()
                if ref in refs
            }
            require(
                all(
                    row.get("candidate") == packet.get("candidate")
                    and row.get("producer") == research[0]
                    for row in verified.values()
                ),
                "Original cause evidence is stale",
            )
        require(
            scoped_cause_route(
                scoped_value(evidence, "control-direction", node="investigate"),
                scoped_value(evidence, "control-scope", node="investigate"),
                refs,
                originals=verified,
            )
            == option,
            "War Room route disagrees with current cause and direction evidence",
        )
    if option == "verify-achieved":
        scoped_settlement(packet, observation)
        require(
            scoped_value(evidence, "execution-status", scope="execution_result")
            == "completed",
            "Stopped Group cannot prove achievement",
        )
        for name in ("completion-boundary", "review-route-binding-check"):
            check = scoped_value(evidence, name, scope="execution_result")
            require(
                isinstance(check, dict) and check.get("outcome") == "pass",
                "Selected completion basis does not pass",
            )
        disposition = scoped_value(
            evidence, "hardening-disposition", scope="execution_result"
        )
        if disposition is not None:
            hardening = scoped_value(
                evidence, "hardening-evidence", scope="execution_result"
            )
            candidate = scoped_value(
                evidence, "candidate-digest", scope="execution_result"
            ) or packet.get("candidate")
            original = (
                scoped_hardening_review(client, observation, hardening)
                if disposition == "deferred"
                else None
            )
            scoped_hardening(
                disposition,
                hardening,
                candidate,
                original,
            )
    if node == "approve-closeout" and option in {"approved", "delegated"}:
        approval = scoped_authorization(
            packet,
            request,
            sources=("user",) if option == "approved" else ("coordinator",),
        )
        require(
            (observation.get("goal") or {}).get("outcome") == "achieved",
            "Closeout requires current achieved native goal",
        )
        binding = scoped_value(evidence, "closeout-candidate-binding")
        require(
            isinstance(binding, dict)
            and binding.get("outcome") == "pass"
            and scoped_value(evidence, "accepted-target") == packet.get("candidate"),
            "Current closeout candidate is not bound",
        )
        if option == "delegated":
            family = pair["binding"]["family"]
            owner = packet.get("workflow_owner")
            require(
                family == "goal"
                or family == "validation"
                and owner == "aquarium:epic-handler",
                "Delegated closeout is unavailable",
            )
            require(
                approval.get("delegated_grant")
                and approval["delegated_grant"]
                not in packet.get("consumed_grants", []),
                "Delegated closeout grant is unavailable",
            )
        scoped_settlement(packet, observation)
    if node in {
        "approve-diff",
        "approve-application",
        "approve-documentation",
        "task-commit-decision",
        "epic-master-decision",
        "epic-correction-commit-decision",
        "epic-record-decision",
    } and option in {
        "approved",
        "accepted-verified-existing",
        "accepted-no-new-commit",
        "verified-existing",
        "retry-application",
    }:
        scoped_authorization(
            packet,
            request,
            sources=("user",)
            if node.startswith("approve-") or node == "epic-master-decision"
            else ("user", "coordinator"),
        )
        scoped_settlement(packet, observation)
    effect_source = {
        "approve-application": ("apply-documents", "document"),
        "approve-documentation": ("document", "document"),
        "epic-record-decision": ("epic-apply-records", "records"),
    }.get(node)
    if effect_source and option == "approved":
        effect_node, kind = effect_source
        receipts = packet.get("effect_receipts", [])
        require(
            len(receipts) == 1 and receipts[0].get("kind") == kind,
            "Decision needs its original application owner receipt",
            "not-established",
        )
        grant = packet.get("effect_grants", {}).get(receipts[0].get("grant"))
        require(
            isinstance(grant, dict), "Decision needs its original application grant"
        )
        scoped_prior_effect(
            client,
            observation,
            packet,
            receipts[0],
            packet.get("effect_approval"),
            grant,
            node=effect_node,
        )
    if node == "epic-integration-decision" and pair["binding"]["entrypoints"] == [
        "epic-squad"
    ]:
        slots = pair["graph"]["structural"]["operations"][
            "group/epic-integration-assessment"
        ]["role_slots"]
        scoped_panel_proof(
            client,
            observation,
            packet,
            packet.get("integration_reports"),
            {
                slot["selector"]: (
                    slot,
                    "epic-integration-assessment",
                    slot["items"][0],
                )
                for slot in slots
            },
            packet.get("candidate"),
            full_criteria=True,
        )
    if node == "epic-whole-epic-confirmation-decision" and option == "confirmed":
        confirmation = packet.get("whole_epic_confirmation", {})
        require(
            confirmation.get("status") == "confirmed"
            and confirmation.get("candidate") == packet.get("candidate")
            and confirmation.get("report")
            == scoped_value(evidence, "whole-epic-assessment-report"),
            "Post-correction whole-Epic basis is unconfirmed",
        )
    for obligation in pair["graph"]["structural"]["obligations"]:
        if (
            obligation.get("property") == "local-settlement-live-authority"
            and obligation["decision"]
            == [
                observation["cursor"]["attempt"]["scope"]["kind"],
                node,
            ]
            and option != "replan"
        ):
            count = scoped_review_carryover(
                client, observation, scoped_group_list(client, observation), packet
            )
            require(
                option
                == scoped_local_settle_route(
                    obligation,
                    evidence,
                    count,
                    packet,
                    repository=client.repository,
                    correction=scoped_local_correction(
                        packet, observation, scoped_correction_targets(pair, obligation)
                    ),
                ),
                "Local settlement would exceed current authority",
            )
    return route


def scoped_qualification_for_record(
    observation, pair, packet, operation, records, *, grant=None
):
    from adaptive_native_runtime import require
    from adaptive_roles import scoped_slot_items

    if operation["role"] == "coordinator":
        return None
    seat = packet.get("recording_assignment")
    require(
        isinstance(seat, dict)
        and seat.get("attempt") == observation["cursor"]["attempt"]
        and seat.get("operation_digest") == operation["digest"],
        "Role record has no current assigned attempt",
        "authority-required",
    )
    role = operation["role"]
    slots = operation.get("role_slots", [])
    node = observation["cursor"]["attempt"]["node"]
    definition = (observation.get("guidance") or {}).get("definition")
    eligible = [
        slot
        for slot in slots
        if slot["selector"] == seat.get("selector") and slot["role"] == seat.get("role")
    ]
    if eligible and eligible[0]["role"] == "Coordinator":
        require(
            len(eligible) == 1
            and isinstance(grant, dict)
            and grant.get("source") == "coordinator",
            "Secondary control items require exact Coordinator authority",
            "authority-required",
        )
        return scoped_slot_items(node, eligible[0], definition)
    primary = (
        role == "executor" and seat.get("selector") is None and seat.get("role") == role
    )
    if slots:
        require(
            len(eligible) == 1
            or primary
            and any(slot["role"] == "Coordinator" for slot in slots),
            "Scoped role slot is unqualified",
        )
    result = scoped_role_dispatch(
        observation, packet, operation, seat.get("reservation"), completed=True
    )
    frame = result["issued"]["frame"]
    require(
        frame.get("selector") == seat.get("selector")
        and frame.get("role") == seat.get("role")
        and result["report"].get("records") == records,
        "Recorded facts do not match the verified original role response",
        "authority-required",
    )
    if slots:
        if eligible:
            return scoped_slot_items(node, eligible[0], definition)
        delegated = set().union(
            *(scoped_slot_items(node, slot, definition) for slot in slots)
        )
        return {item["id"] for item in definition.get("items", [])} - delegated
    require(seat.get("role") == role, "Scoped recording role differs")
    declaration = pair["binding"]["nodes"][
        observation["cursor"]["attempt"]["scope"]["kind"]
    ][observation["cursor"]["attempt"]["node"]]
    require(declaration["role"] == role, "Native role binding changed")
    return None


def scoped_record_outcome(client, observation, packet, evidence, operations):
    """Reconcile the consequential candidate-binding assertion with live evidence."""
    from adaptive_native_runtime import require

    records = {row["item_id"]: row.get("record") or {} for row in operations}
    check = records.get("closeout-candidate-binding")
    if not check:
        return
    goal = (observation.get("goal") or {}).get("outcome")
    projected = {"not_achieved": "not-achieved"}.get(goal, goal)
    proof = [
        row
        for row in scoped_history(client, observation)
        if row["attempt"]["node"].endswith("-proof-decision")
        and row.get("validity") == "valid"
        and row.get("selected_group") == observation["cursor"]["selected_group"]
        and isinstance(row.get("decision"), dict)
    ]
    candidate = scoped_value(evidence, "candidate-digest", scope="execution_result")
    selected = scoped_value(evidence, "execution-status", scope="execution_result")
    passed = (
        goal == "achieved"
        and selected == "completed"
        and len(proof) == 1
        and proof[0]["decision"]["option"] == "verify-achieved"
        and isinstance(candidate, str)
        and candidate == packet.get("candidate")
        and records.get("accepted-target", {}).get("value") == candidate
        and scoped_value(evidence, "commit-proof") is not None
    )
    require(
        projected is not None
        and records.get("current-goal-outcome", {}).get("value") == projected
        and records.get("verify-achieved-status", {}).get("value")
        == ("passed" if passed else "not-passed")
        and (check["outcome"] == "pass") == passed,
        "Closeout candidate-binding result contradicts current selected proof",
        "authority-required",
    )


def scoped_read_context(client, observation, pair, packet):
    from adaptive_native_runtime import require

    if observation is None:
        expected = {
            "workspace_uuid": packet["workspace"],
            "cursor": None,
            "bundle_id": pair["bundle_id"],
            "operation": None,
        }
        return {
            "status": "start-required",
            "generation": 3,
            "expected": expected,
            "affordances": [{"command": "session.start", "requires_authority": True}],
        }
    if (
        observation["lifecycle"] in {"completed", "cancelled"}
        and observation["lifecycle_guidance"].get("current_terminal_disposition")
        is True
        and observation["base"]["digest"] != pair["base_key"][2]
    ):
        return {
            "status": "terminal-predecessor",
            "generation": 3,
            "expected": {
                "workspace_uuid": observation["workspace"],
                "cursor": observation["cursor"],
                "bundle_id": pair["bundle_id"],
                "operation": None,
            },
            "lifecycle": observation["lifecycle"],
            "affordances": [
                {
                    "command": "session.start",
                    "requires_authority": True,
                    "existing": "archive-disposed",
                }
            ],
        }
    key, operation, placement = scoped_frame(observation, pair)
    guidance = observation.get("guidance") or {}
    status = observation["lifecycle"]
    if placement:
        anchor = pair["graph"]["documents"]["base"]["execution_group"]["anchor"]
        status = (
            "group-activate"
            if key == f"base/{anchor}"
            else "group-return"
            if placement.get("terminal") and key.startswith("group/")
            else "group-replan"
            if guidance.get("replan_option_ids")
            else "active"
        )
    expected = {
        "workspace_uuid": observation["workspace"],
        "cursor": observation["cursor"],
        "bundle_id": packet["bundle_id"],
        "operation": None
        if operation is None
        else {"node": key, "digest": operation["digest"]},
    }
    boundary = scoped_escalation(packet, observation["cursor"])
    if boundary:
        status = "await-direction"
    operations = scoped_templates(observation)
    affordances = []
    settlement = None
    for command in sorted(operations):
        if boundary and command in {"group.activate", "group.replan", "session.rework"}:
            continue
        options = guidance.get(
            {
                "session.decide": "allowed_option_ids",
                "group.replan": "replan_option_ids",
            }.get(command, ""),
            [],
        )
        if command == "session.decide" and placement:
            options = [
                name
                for name in options
                if placement["routes"].get(name, {}).get("effect") != "replan"
            ]
        if command in {"session.decide", "group.replan"} and not options:
            continue
        row = {"command": command, "options": options, "requires_authority": True}
        if command in {
            "group.replan",
            "group.return",
            "goal.revise",
            "session.rework",
            "session.start_replace",
        }:
            if settlement is None:
                try:
                    scoped_settlement(packet, observation)
                    settlement = "settled"
                except BundleError:
                    settlement = "blocked"
            row.update(requires_settlement=True, settlement=settlement)
        affordances.append(row)
    if packet.get("pending_operations"):
        affordances = [
            row
            for row in affordances
            if row["command"] in {"session.block", "session.unblock"}
        ]
    if key in {f"base/{name}" for name in SCOPED_EFFECT_ACTIONS} and (
        key != "base/closeout"
        or (observation.get("goal") or {}).get("outcome") == "achieved"
    ):
        kind = SCOPED_EFFECT_ACTIONS[key.split("/", 1)[1]]
        affordances.append(
            {
                "effect": kind,
                "owner": "existing-writer-or-task-commit",
                "owner_entries": SCOPED_EFFECT_ENTRIES[kind],
                "requires_grant": True,
                "requires_settlement": True,
            }
        )
    if packet.get("writer_transfer_requested") is True:
        try:
            require(
                operation is not None, "Writer transfer needs a current role placement"
            )
            scoped_role_dispatch(
                observation, packet, operation, packet.get("dispatch_reservation")
            )
            writer_transfer = {"status": "settled"}
        except BundleError as error:
            affordances = [
                row
                for row in affordances
                if row.get("command") not in {"item.record_many", "session.complete"}
            ]
            writer_transfer = {"status": "blocked", "reason": str(error)}
    else:
        writer_transfer = None
    evidence = scoped_evidence(client, observation, pair) if placement else []
    require(isinstance(affordances, list), "Missing scoped affordances")
    return {
        "status": status,
        "generation": 3,
        "expected": expected,
        "lifecycle": observation["lifecycle"],
        "goal": observation["goal"],
        "selection": observation["selection"],
        "decision_entry": observation["decision_entry"],
        "next_decision_entry": observation["next_decision_entry"],
        "operation": operation,
        "plan": observation.get("plan"),
        "items": observation["items"],
        "evidence": evidence,
        "affordances": affordances,
        "writer_transfer": writer_transfer,
        **({"escalation": boundary} if boundary else {}),
    }


SCOPED_EFFECT_ACTIONS = {
    "apply-documents": "document",
    "document": "document",
    "closeout": "closeout",
    "task-apply-records": "records",
    "epic-apply-records": "records",
    "epic-correction-apply-records": "records",
    "task-commit": "commit",
    "epic-correction-commit": "commit",
    "epic-closeout-commit": "commit",
}

SCOPED_EFFECT_ENTRIES = {
    "document": ["adaptive_design.application"],
    "records": ["adaptive_finalization.apply_owner_effect"],
    "commit": ["adaptive_finalization.apply_owner_effect"],
    "closeout": ["adaptive_finalization.apply_owner_effect"],
}


def scoped_escalation(packet, cursor):
    change = packet.get("scope_change")
    if (
        isinstance(change, dict)
        and change.get("scope") == "out-of-scope"
        and change.get("source") in {"user", "coordinator"}
        and change.get("cursor") == cursor
        and change.get("candidate") == packet.get("candidate")
        and isinstance(change.get("reference"), str)
        and change["reference"].strip()
    ):
        return {
            "owner": "user",
            "routes": ["goal.revise", "new-feature", "refactor"],
            "reference": change["reference"],
        }
    return None


def scoped_build_request(
    client, observation, pair, other_pair, assignment, packet, request, consent
):
    from adaptive_design import scoped_diff_approval, scoped_manual_target
    from adaptive_native_runtime import (
        disposition_request,
        require,
        scoped_request,
        start_request,
    )
    from adaptive_roles import scoped_criterion_rows, scoped_record_operations
    from adaptive_squad import scoped_squad_planning_approval

    command, data, key = (
        request["command"],
        request["input"],
        request["idempotency_key"],
    )
    expected = request["expected"]
    workspace, cursor = expected["workspace_uuid"], expected["cursor"]
    if observation is not None and cursor is not None:
        live = observation["cursor"]
        if live["session"] == cursor["session"]:
            require(
                live["selected_group"] == cursor["selected_group"],
                "The selected execution Group changed",
                "GROUP_SELECTION_STALE",
            )
            if live["session_revision"] == cursor["session_revision"]:
                require(
                    live["attempt"] == cursor["attempt"],
                    "The scoped attempt is no longer current",
                    "ATTEMPT_NOT_CURRENT",
                )
    require(
        cursor == (observation["cursor"] if observation else None),
        "Apply cursor differs from the current native cursor",
        "stale-observation",
    )
    node, operation, placement = scoped_frame(
        None if command == "session.start" else observation, pair
    )
    require(
        expected["operation"]
        == (
            None
            if command == "goal.revise"
            and data["reactivate"]
            or operation is None
            or command
            in {
                "session.start",
                "session.start_replace",
                "session.begin",
                "session.terminal_disposition",
            }
            else {"node": node, "digest": operation["digest"]}
        ),
        "Scoped operation digest differs",
        "stale-observation",
    )
    sources = (
        ("user",)
        if command in {"session.start", "session.start_replace", "goal.revise"}
        else ("coordinator", "user", "evaluator", "executor")
    )
    grant = scoped_authorization(packet, request, sources=sources)
    if scoped_escalation(packet, cursor):
        require(
            command not in {"group.activate", "group.replan", "session.rework"},
            "Scope expansion needs approved goal revision or Design escalation",
            "scope-escalation-required",
        )
    if command in {"session.start", "session.start_replace"}:
        starts_absent = cursor is None
        require(
            command in scoped_templates(observation),
            "Native start disposition is unavailable",
        )
        if not starts_absent:
            require(
                command == "session.start_replace"
                and observation["lifecycle"] == "running"
                or command == "session.start"
                and data["existing"] == "archive-disposed"
                and observation["lifecycle"] in {"completed", "cancelled"}
                and observation.get("lifecycle_guidance", {}).get(
                    "current_terminal_disposition"
                )
                is True,
                "Existing session cannot take the requested start route",
                "authority-required",
            )
            require(
                consent
                == {
                    "reference": grant["reference"],
                    "expected": expected,
                    "input_digest": grant["input_digest"],
                    "source": "user",
                },
                "Separate exact start consent is missing",
                "authority-required",
            )
            scoped_settlement(packet, observation)
        selected = other_pair if command == "session.start_replace" else pair
        selected_id = selected["binding"]["base"]["id"]
        if selected_id in {
            "aquarium-epic-squad-goal-v3",
            "aquarium-epic-squad-validation-v3",
        }:
            p06 = scoped_squad_planning_approval(
                client.repository, assignment, selected["binding"]
            )
            early = handler_early_ee(
                client.repository,
                assignment,
                packet,
                None,
                client,
                None,
                scoped_start=True,
            )
            require(
                early is not None and early["approval"] == p06,
                "Squad start needs the original P04 independent EE report admitted at P06",
                "authority-required",
            )
        if selected_id in {
            "aquarium-epic-handler-validation-v3",
            "aquarium-epic-squad-validation-v3",
        }:
            from adaptive_native_runtime import (
                NativeRuntimeClient,
                request_from_pending,
            )

            predecessor = packet.get("validation_predecessor", {})
            require(
                observation is not None
                and observation["lifecycle"] == "completed"
                and (observation.get("goal") or {}).get("outcome") == "achieved"
                and predecessor.get("cursor") == cursor
                and predecessor.get("approval") == grant["reference"]
                and predecessor.get("task")
                and grant.get("members", [])[-1:] == [predecessor["task"]],
                "Validation needs the last approved substantive member's terminal proof",
            )
            original = request_from_pending(predecessor.get("disposition_request"))
            outcome = NativeRuntimeClient(client).outcome(original)
            require(
                original.command == "session.terminal_disposition"
                and original.workspace == workspace
                and outcome is not None
                and outcome["result"].get("session_id") == cursor["session"]
                and outcome["result"].get("session_revision")
                == cursor["session_revision"]
                and outcome["result"].get("disposition", {}).get("kind")
                == "handed_off",
                "Validation predecessor disposition is not the original settled handoff",
            )
        source = selected["base_path"].relative_to(client.repository).as_posix()
        return start_request(
            command, workspace, key, cursor, source, selected["base_key"][2], data
        ), {}
    require(
        observation is not None
        and observation["workspace"] == workspace
        and command in scoped_templates(observation),
        "Native operation is unavailable",
        "not-established",
    )
    evidence = scoped_evidence(client, observation, pair) if placement else []
    guidance = observation["guidance"] or {}
    metadata = {}
    if command in {"session.decide", "group.replan"}:
        route = scoped_decision_policy(
            client, observation, pair, packet, request, placement, evidence
        )
        option = data["option"]
        if node == "base/approve-diff" and option == "approved":
            scoped_diff_approval(
                client.repository,
                assignment,
                pair["binding"]["family"],
                scoped_value(evidence, "approved-diff-digest"),
            )
        require(
            (route["effect"] == "replan") == (command == "group.replan"),
            "Replan must use the distinct native Group operation",
        )
        allowed = (
            "replan_option_ids" if command == "group.replan" else "allowed_option_ids"
        )
        require(
            option in guidance.get(allowed, []), "Selected native option is unavailable"
        )
        if route["effect"] == "rework":
            require(
                not scoped_escalation(packet, cursor),
                "Scope expansion cannot take a declarative rework route",
                "scope-escalation-required",
            )
            require(
                grant["source"] in {"user", "coordinator"}
                and grant.get("scope") == "in-scope",
                "Rework target or authority is out of scope",
                "authority-required",
            )
            require(
                isinstance(grant.get("id"), str) and grant["id"].strip(),
                "Declared rework needs a one-time authority ID",
                "authority-required",
            )
            correction = None
            if any(
                obligation.get("property") == "local-settlement-live-authority"
                and obligation["decision"]
                == [cursor["attempt"]["scope"]["kind"], cursor["attempt"]["node"]]
                for obligation in pair["graph"]["structural"]["obligations"]
            ):
                correction = scoped_local_correction(packet, observation, {route["to"]})
                require(
                    correction is None or grant["id"] == correction["id"],
                    "The rework request must consume the exact local correction grant",
                    "authority-required",
                )
            metadata["one_time_grant"] = (correction or grant)["id"]
            settled = scoped_settlement(packet, observation)
            data = data | {
                "reason": data["reason"]
                + " · authority "
                + grant["reference"]
                + " · "
                + settled
            }
        if command == "group.replan":
            require(
                grant["source"] in {"user", "coordinator"}
                and grant.get("scope") == "in-scope"
                and observation["remaining_activations"] > 0,
                "Scope expansion requires goal revision or design escalation",
                "authority-required",
            )
            settled = scoped_settlement(packet, observation)
            scoped_scoring(client, observation, pair, packet, evidence, option)
            if (
                "consumed-review-ordinals"
                in pair["graph"]["documents"]["base"]["execution_group"]["plan_inputs"]
            ):
                metadata["consumed"] = scoped_review_carryover(
                    client, observation, scoped_group_list(client, observation), packet
                )
            basis = scoped_basis(packet, settled)
            feedback = "Settlement " + settled + " · " + grant["reference"]
            data = {
                "schema": "podway.group-replan-input/v1",
                **data,
                "working_copy_basis": basis,
                "feedback": feedback,
            }
            native = {
                "decision": cursor["attempt"],
                **{name: value for name, value in data.items() if name != "schema"},
            }
            metadata["guards"] = scoped_guard_status(observation, option)
            return scoped_request(
                command, workspace, key, cursor, data, native_body=native
            ), metadata
        if node == "base/epic-postcommit-decision" and option == "verified":
            restored = scoped_postcommit_master(client, observation, packet)
            scoped_master_closeout(
                client,
                observation,
                packet,
                restored["mode"],
                postcommit=True,
            )
        if (
            packet.get("effect_receipts")
            and packet.get("effect_approval", {}).get("active_attempt")
            == cursor["attempt"]
            and option
            in {
                "approved",
                "verified",
                "achieved",
                "confirmed",
            }
        ):
            scoped_effect_gate(client, observation, packet, required=False)
    if command == "session.begin":
        require(
            observation["lifecycle"] == "prepared"
            and bool(data) == observation["base"]["goal_tracking"],
            "Prepared start needs the approved initial goal",
        )
    if command == "session.rework":
        require(
            grant["source"] in {"user", "coordinator"}
            and grant.get("scope") == "in-scope",
            "Manual rework exceeds current authority",
        )
        require(
            isinstance(grant.get("id"), str) and grant["id"].strip(),
            "Manual rework needs a one-time authority ID",
            "authority-required",
        )
        if packet.get("local_correction") is not None:
            correction = scoped_local_correction(packet, observation, {data["target"]})
            require(
                correction is not None and correction["id"] == grant["id"],
                "The rework request must consume the exact local correction grant",
                "authority-required",
            )
        metadata["one_time_grant"] = grant["id"]
        attempt = cursor["attempt"]
        scoped_manual_target(
            observation,
            pair["graph"]["documents"][attempt["scope"]["kind"]],
            scoped_active_history(client, observation),
            data["target"],
        )
        settled = scoped_settlement(packet, observation)
        data = data | {
            "reason": data["reason"]
            + " · authority "
            + grant["reference"]
            + " · "
            + settled
        }
    if command == "goal.revise":
        lifecycle = "completed" if data["reactivate"] else "running"
        require(
            observation["lifecycle"] == lifecycle
            and bool(observation["retained_group_count"])
            and observation.get("goal", {}).get("statement") != data["goal"],
            "Authorized new goal must return this eligible session to its Base Anchor",
        )
        if data["reactivate"]:
            old_grants = packet.get("consumed_grants")
            new_grants = grant.get("fresh_commit_grants", [])
            require(
                isinstance(old_grants, list)
                and isinstance(new_grants, list)
                and not set(old_grants).intersection(new_grants)
                and grant.get("historical_effects_reconciled") is True
                and (new_grants or grant.get("no_new_commit_effect") is True),
                "Reactivation cannot revive consumed grants or unresolved effects",
            )
        settled = scoped_settlement(packet, observation)
        data = data | {
            "target": pair["graph"]["documents"]["base"]["execution_group"]["anchor"],
            "working_copy_basis": scoped_basis(packet, settled),
            "feedback": "Settlement " + settled + " · " + grant["reference"],
        }
    if command == "group.activate":
        require(
            other_pair["group_key"] != pair["group_key"]
            or other_pair["bundle_id"] == pair["bundle_id"],
            "An unchanged Group cannot replace its original governance binding",
        )
        data, native = scoped_activation(
            client, observation, pair, other_pair, packet, data
        )
        return scoped_request(
            command, workspace, key, cursor, data, native_body=native
        ), metadata
    if command == "group.return":
        require(
            node.startswith("group/") and placement.get("terminal") is True,
            "Group return needs its Terminal",
        )
        declared = pair["graph"]["documents"]["base"]["execution_group"]["result_items"]
        controllers = {
            condition["item"]
            for row in declared
            for condition in row.get("required_when", [])
        }
        values = scoped_current_values(client, observation, controllers)
        scoped_result_ready(observation, declared, values)
        scoped_settlement(packet, observation)
        metadata["execution_status"] = values.get("execution-status")
    if command == "session.complete":
        require(
            placement is not None
            and guidance.get("definition", {}).get("type") == "action"
            and guidance.get("ready") is True
            and not (node.startswith("group/") and placement.get("terminal")),
            "Current Action cannot complete directly",
        )
        name = cursor["attempt"]["node"]
        if node.startswith("base/") and name in SCOPED_EFFECT_ACTIONS:
            outcome = (observation.get("goal") or {}).get("outcome")
            if name == "closeout" and outcome != "achieved":
                require(
                    not packet.get("effect_receipts")
                    and not packet.get("effect_grants"),
                    "Stopped closeout permits zero effects",
                )
            scoped_effect_gate(
                client,
                observation,
                packet,
                required=name != "closeout"
                or outcome == "achieved"
                and pair["binding"]["family"] not in {"design", "diagnosis"},
                kind="commit" if SCOPED_EFFECT_ACTIONS[name] == "commit" else None,
            )
            metadata["owner_effect_digests"] = [
                sha256(canonical_json(receipt))
                for receipt in packet.get("effect_receipts", [])
            ]
        if node == "base/epic-master-acceptance":
            state = scoped_current_values(
                client, observation, ("master-state", "closeout-resolution")
            )
            if state["master-state"] == "accepted":
                mode = state["closeout-resolution"]
                require(
                    mode in {"new-commit", "verified-existing", "no-new-commit"},
                    "Unknown closeout resolution",
                )
                if pair["binding"]["entrypoints"] == ["epic-squad"]:
                    scoped_whole_epic_closeout(
                        client, observation, packet, evidence, pair
                    )
                scoped_master_closeout(client, observation, packet, mode)
        if node == "base/epic-postcommit":
            mode = scoped_value(
                evidence, "closeout-resolution", node="epic-master-acceptance"
            )
            require(
                mode in {"new-commit", "verified-existing", "no-new-commit"},
                "Unknown closeout resolution",
            )
            acceptance = scoped_master_closeout(
                client, observation, packet, mode, postcommit=True
            )
            if (
                scoped_current_values(client, observation, ("postcommit-state",))[
                    "postcommit-state"
                ]
                == "verified"
            ):
                metadata["master_closeout"] = {
                    "mode": acceptance["mode"],
                    "acceptance_digest": sha256(canonical_json(acceptance)),
                }
    if command == "item.record_many":
        authorized = scoped_qualification_for_record(
            observation, pair, packet, operation, data["operations"], grant=grant
        )
        operations = scoped_record_operations(
            observation, data["operations"], authorized_items=authorized
        )
        if node == "base/record-outcome":
            scoped_record_outcome(client, observation, packet, evidence, operations)
        for obligation in pair["graph"]["structural"]["obligations"]:
            if obligation.get("property") != "local-settlement-live-authority":
                continue
            if cursor["attempt"]["node"] != obligation["basis"][-2]:
                continue
            authority_item = obligation["basis"][-1]
            records = {row["item_id"]: row.get("record") for row in operations}
            if (
                authority_item not in records
                and "local-settlement-authority" not in records
            ):
                continue

            def live_item(name, records=records):
                return (
                    records[name]
                    if name in records
                    else scoped_item(client, observation, cursor["attempt"], name)[
                        "value"
                    ]
                )

            count = scoped_review_carryover(
                client, observation, scoped_group_list(client, observation), packet
            )
            scoped_local_settle_route(
                obligation,
                evidence,
                count,
                packet,
                repository=client.repository,
                choice=live_item("local-settlement-authority")["value"],
                authorization=scoped_record_artifact(
                    client.repository, live_item(authority_item)
                ),
                correction=scoped_local_correction(
                    packet, observation, scoped_correction_targets(pair, obligation)
                ),
            )
        for row in operations:
            record = row.get("record", {})
            if "path" in record:
                read_regular(client.repository, Path(record["path"]))
        data = {
            "schema": "podway.scoped-item-record-many-input/v1",
            "operations": operations,
        }
        return scoped_request(
            command, workspace, key, cursor, data, native_body=operations
        ), metadata
    if command == "goal.assess_criteria":
        require(
            grant["source"] in {"evaluator", "coordinator"},
            "Assessments need current assessment authority",
        )
        metadata["citations"] = scoped_criterion_rows(
            observation,
            data["assessments"],
            evidence,
            read_local=lambda item: scoped_item(
                client, observation, cursor["attempt"], item
            ),
        )
        native = {"actor": data.get("actor"), "entries": data["assessments"]}
        data = {"schema": "podway.scoped-criterion-assessment-input/v1", **data}
        return scoped_request(
            command, workspace, key, cursor, data, native_body=native
        ), metadata
    if command == "session.terminal_disposition":
        return disposition_request(command, workspace, key, cursor, data), metadata
    return scoped_request(command, workspace, key, cursor, data), metadata


def scoped_store_journal(repository, workspace, *, owner=False):
    """Use one ignored journal for each native Store, independently of bundle roots."""
    from adaptive_native_runtime import uuid_argument

    folder = "runtime-effect-owners-v3" if owner else "runtime-requests-v3"
    return contained(
        repository,
        Path(".podway/procedures/.local") / folder / uuid_argument(workspace),
    )


@contextmanager
def scoped_store_lock(repository, workspace):
    """Serialize v3 Aquarium writers for this Store through final readback."""
    import fcntl

    from adaptive_bundles import git
    from adaptive_native_runtime import require

    root = Path(repository).resolve(strict=True)
    folder = scoped_store_journal(root, workspace)
    lock = folder / ".lock"
    require(
        git(root, "check-ignore", "--quiet", "--", str(lock)).returncode == 0,
        "Store lock must be ignored",
        "unsafe",
    )
    with directory(root, folder, create=True) as parent:
        fd = os.open(
            lock.name,
            os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
            dir_fd=parent,
        )
        try:
            identity = os.fstat(fd)
            require(
                stat.S_ISREG(identity.st_mode) and identity.st_nlink == 1,
                "Store lock is not a unique regular file",
                "unsafe",
            )
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise BundleError(
                    "workspace-busy", "Another Aquarium writer holds the Store lock"
                ) from error

            def verify():
                with directory(root, folder) as current:
                    require(
                        os.path.samestat(
                            identity,
                            os.stat(lock.name, dir_fd=current, follow_symlinks=False),
                        ),
                        "Store lock identity changed",
                        "unsafe",
                    )

            verify()
            yield verify
            verify()
        finally:
            os.close(fd)


def scoped_journal_location(repository, roots, assignment, packet, key):
    from adaptive_bundles import git, roots_for
    from adaptive_native_runtime import require

    approved = assignment["authority"].get("preparation", {}).get("write_root")
    require(
        isinstance(approved, str)
        and contained(repository, Path(approved)) in roots_for(repository, roots),
        "Original recovery journal is not authorized",
        "authority-required",
    )
    path = scoped_store_journal(repository, packet["workspace"])
    name = sha256(key.encode()).split(":")[1] + ".json"
    require(
        git(repository, "check-ignore", "--quiet", "--", str(path / name)).returncode
        == 0,
        "Recovery journal must be ignored",
        "unsafe",
    )
    return path, name


def scoped_pending_record(repository, journal, name):
    from adaptive_native_runtime import strict_json

    try:
        return strict_json(read_regular(repository, journal / name))
    except BundleError as error:
        if error.code != "missing":
            raise
        return None


def scoped_save_pending(repository, journal, name, record):
    from adaptive_native_runtime import require

    with directory(repository, journal, create=True) as parent:
        temp = "." + uuid.uuid4().hex
        descriptor = os.open(
            temp,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=parent,
        )
        try:
            with os.fdopen(descriptor, "wb") as output:
                output.write(canonical_json(record))
                output.flush()
                os.fsync(output.fileno())
            os.link(
                temp, name, src_dir_fd=parent, dst_dir_fd=parent, follow_symlinks=False
            )
            os.fsync(parent)
        finally:
            os.unlink(temp, dir_fd=parent)
    require(
        scoped_pending_record(repository, journal, name) == record,
        "Pre-submit recovery state was not retained",
        "outcome-unknown",
    )


def scoped_pending_state(repository, journal, name, original):
    from adaptive_native_runtime import require

    state = scoped_pending_record(repository, journal, name + ".state")
    if state is not None:
        require(
            state.get("original") == sha256(canonical_json(original))
            and state.get("status") in {"verified", "refused", "incident"},
            "Request journal state differs from the original",
            "outcome-unknown",
        )
    return state


def scoped_journal_state(repository, journal, name, original, **state):
    state["original"] = sha256(canonical_json(original))
    previous = scoped_pending_state(repository, journal, name, original)
    if previous is None:
        scoped_save_pending(repository, journal, name + ".state", state)
    elif previous != state:
        raise BundleError("outcome-unknown", "Original verified journal state differs")


def scoped_recover_start_incident(runtime, native, journal, name, state, consent):
    """A user can acknowledge an incident only after native replacement is verified."""
    from adaptive_native_runtime import (
        checked_observation,
        closed,
        mutation_result,
        require,
    )

    approval = closed(
        consent, "source reference request_digest archived_session successor_cursor"
    )
    client, workspace = runtime.client, native.workspace
    session = state["details"].get("prepared_session")
    require(
        session
        and approval["source"] == "user"
        and isinstance(approval["reference"], str)
        and approval["reference"].strip()
        and approval["request_digest"] == native.digest
        and approval["archived_session"] == session,
        "Recovery consent must bind the original interrupted start and prepared session",
        "authority-required",
    )
    envelope = runtime.outcome(native)
    require(
        envelope is not None, "Original incident outcome is missing", "outcome-unknown"
    )
    result, _ = mutation_result(native, envelope)
    require(
        result["session_id"] == session,
        "Incident successor identity changed",
        "outcome-unknown",
    )
    current = checked_observation(
        client.observe(if_workspace_uuid=workspace), workspace, None
    )
    cursor = current["cursor"]
    archived = runtime.archive_show(workspace, session)
    disposition = archived.get("disposition") or {}
    require(
        cursor["session"] != session
        and cursor == approval["successor_cursor"]
        and archived["observation"]["lifecycle"] in {"completed", "cancelled"}
        and disposition.get("kind") in {"not_required", "handed_off", "superseded"}
        and (
            disposition["kind"] != "superseded"
            or disposition.get("successor_session_id") == cursor["session"]
        ),
        "Incident session must be explicitly archived and replaced before recovery",
        "authority-required",
    )
    resolution = {"incident": sha256(canonical_json(state)), "consent": approval}
    previous = scoped_pending_record(client.repository, journal, name + ".resolved")
    if previous is None:
        scoped_save_pending(client.repository, journal, name + ".resolved", resolution)
    else:
        require(
            previous == resolution,
            "Original incident recovery differs",
            "outcome-unknown",
        )
    return {
        "status": "incident-recovered",
        "generation": 3,
        "cursor": cursor,
        "request_digest": native.digest,
    }


def scoped_check_journals(repository, workspace, current, grant_id=None):
    from adaptive_native_runtime import require

    journal = scoped_store_journal(repository, workspace)
    for name in scoped_journal_entries(repository, journal, "json"):
        original = scoped_pending_record(repository, journal, name)
        require(
            original is not None, "Request journal entry disappeared", "outcome-unknown"
        )
        state = scoped_pending_state(repository, journal, name, original)
        if state is not None and state["status"] == "incident":
            resolution = scoped_pending_record(repository, journal, name + ".resolved")
            if resolution is None or resolution.get("incident") != sha256(
                canonical_json(state)
            ):
                raise BundleError(
                    state["code"],
                    "First-start incident requires explicit recovery before another Store mutation",
                    state["details"],
                )
        if (journal, name) != current:
            require(
                state is not None,
                "An earlier scoped request still has an unresolved outcome",
                "outcome-unknown",
            )
            require(
                not grant_id
                or original["metadata"].get("one_time_grant") != grant_id
                or state["status"] == "refused",
                "One-time authority already belongs to a verified request",
                "authority-required",
            )


def scoped_prepared_receipt(
    runtime, observation, pair, repository, roots, assignment, packet
):
    from adaptive_native_runtime import mutation_result, request_from_pending, require
    from adaptive_supersede import verify_scoped_start

    key = packet.get("start_key")
    require(
        isinstance(key, str), "Packaged begin needs its original prepared start receipt"
    )
    journal, name = scoped_journal_location(repository, roots, assignment, packet, key)
    pending = scoped_pending_record(repository, journal, name)
    require(isinstance(pending, dict), "Original prepared start request is missing")
    native = request_from_pending(pending["native"])
    request = pending["fingerprint"]["request"]
    pinned = request["input"].get(
        "successor_bundle_id", request["expected"]["bundle_id"]
    )
    require(
        native.command in {"session.start", "session.start_replace"}
        and native.key == key
        and native.workspace == observation["workspace"]
        and pending["fingerprint"]["work"] == assignment["work"]
        and pinned == pair["bundle_id"],
        "Original prepared start belongs to another admitted pair or scope",
    )
    envelope = runtime.outcome(native)
    require(envelope is not None, "Original prepared start outcome is missing")
    result, _ = mutation_result(native, envelope)
    prior = pending["before"]
    original = prior | {"reason": request["input"].get("reason")} if prior else None
    verify_scoped_start(
        runtime, observation, result, original, pair["binding"]["base"], native.command
    )


def scoped_readback(
    runtime, native, envelope, before, pair, other_pair, requested, metadata
):
    from adaptive_native_runtime import (
        BOUNDARY_RESULT,
        CURSOR_RESULT,
        DISPOSITION_RESULT,
        REPLAN_RESULT,
        START_RESULT,
        checked_observation,
        mutation_result,
        require,
    )
    from adaptive_roles import verify_scoped_criterion_result
    from adaptive_supersede import verify_scoped_start

    client = runtime.client
    command = native.command
    result, wrapped = mutation_result(native, envelope)
    session = (
        result["session_id"]
        if result["schema"] == START_RESULT
        else before["cursor"]["session"]
    )
    fresh = checked_observation(
        client.observe(if_workspace_uuid=native.workspace, if_session_id=session),
        native.workspace,
        session,
    )
    cursor = fresh["cursor"]
    previous = before["cursor"] if before else None
    data = requested["input"]
    if result["schema"] == START_RESULT:
        selected = other_pair if command == "session.start_replace" else pair
        original = (
            before | {"reason": data.get("reason")} if before is not None else None
        )
        verify_scoped_start(
            runtime, fresh, result, original, selected["binding"]["base"], command
        )
        if wrapped is not None:
            require(
                wrapped["cursor"] == cursor,
                "Prepared receipt and fresh readback differ",
                "outcome-unknown",
            )
    elif result["schema"] in {BOUNDARY_RESULT, REPLAN_RESULT}:
        require(
            result.get("revision_before") == previous["session_revision"]
            and result.get("revision") == cursor["session_revision"]
            and result["revision"] > result["revision_before"]
            and result.get("closed_attempt") == previous["attempt"]
            and result.get("active_attempt") == cursor["attempt"],
            "Group boundary receipt and current cursor differ",
            "outcome-unknown",
        )
        execution = result["execution_id"]
        group_definition = (
            (other_pair or pair)["group_key"][2]
            if command == "group.activate"
            else pair["group_key"][2]
        )
        history = next(
            iter(
                scoped_pages(
                    lambda **page: client.group_show(
                        session, execution, if_workspace_uuid=native.workspace, **page
                    ),
                    cursor["session_revision"],
                )
            )
        )["group"]
        require(
            history["summary"]["definition_digest"] == group_definition
            and history["summary"]["outcome"] == result["group_outcome"],
            "Group history and boundary receipt differ",
        )
        if command == "group.activate":
            receipts = [
                row
                for page in scoped_pages(
                    lambda **page: client.group_prior_work(
                        session,
                        execution,
                        group_definition,
                        if_workspace_uuid=native.workspace,
                        **page,
                    ),
                    cursor["session_revision"],
                )
                for row in page["rows"]
            ]
            expected_rows = [
                {
                    name: row.get(name)
                    for name in (
                        "group_execution_id",
                        "choice",
                        "rationale",
                        "item",
                        "attempt",
                    )
                }
                for row in data["prior_work"]
            ]
            actual_rows = [
                {
                    "group_execution_id": row["source"]["group"]["execution"],
                    "choice": row["choice"],
                    "rationale": row["rationale"],
                    "item": (
                        {
                            "attempt": row["source"]["attempt"]["attempt"],
                            "item": row["source"]["item"]["item"],
                            "value_digest": row["source"]["item"]["value_digest"],
                        }
                        if row["source"]["item"] is not None
                        else None
                    ),
                    "attempt": (
                        row["source"]["attempt"]["attempt"]
                        if row["source"]["attempt"] is not None
                        and row["source"]["item"] is None
                        else None
                    ),
                }
                for row in receipts
            ]
            require(
                cursor["selected_group"] == execution
                and history["plan"] == before["plan"]
                and history["summary"]["predecessor"] == data["predecessor"]
                and cursor["attempt"]["node"]
                == (other_pair or pair)["graph"]["documents"]["group"]["graph"]["entry"]
                and fresh["remaining_activations"]
                == before["remaining_activations"] - 1
                and actual_rows == expected_rows,
                "Group activation differs from qualified plan or prior work",
                "outcome-unknown",
            )
        elif command == "group.return":
            require(
                execution == previous["selected_group"] == cursor["selected_group"]
                and history["terminal_attempt"] == previous["attempt"]["attempt"]
                and result["group_outcome"] == "completed"
                and cursor["attempt"]["node"]
                == pair["graph"]["documents"]["base"]["execution_group"][
                    "success_return"
                ],
                "Group return did not select the exact Base result",
                "outcome-unknown",
            )
            status = scoped_item(
                client, fresh, previous["attempt"], "execution-status"
            )["value"]
            require(
                status.get("value") == metadata["execution_status"],
                "Group result execution status differs",
            )
        else:
            identity = json.loads(native.identity)["body"]
            closure = result["closure"]
            guard_stamps = {
                (row["source"]["attempt"], row["item"])
                for row in result["decision"]["guard_values"]
            }
            expected_guards = {
                (row["source"]["attempt"], row["item"])
                for row in metadata["guards"]
                if row.get("source")
            }
            require(
                cursor["selected_group"] is None
                and cursor["attempt"]["node"]
                == pair["graph"]["documents"]["base"]["execution_group"]["anchor"]
                and execution == previous["selected_group"]
                and result["group_outcome"]
                == (
                    "abandoned"
                    if previous["attempt"]["scope"]["kind"] == "group"
                    else "completed"
                )
                and closure["cause"] == history["summary"]["closure_cause"] == "replan"
                and closure["source"] == previous["attempt"]
                and closure["working_copy_basis"] == identity["working_copy_basis"]
                and closure["feedback"] == identity["feedback"]
                and result["decision"]["option"] == data["option"]
                and guard_stamps == expected_guards,
                "Replan closure, guard stamps or Base Anchor differs",
                "outcome-unknown",
            )
    elif result["schema"] == CURSOR_RESULT:
        require(
            result["cursor"] == cursor and result["lifecycle"] == fresh["lifecycle"],
            "Mutation and fresh cursor differ",
            "outcome-unknown",
        )
        if command == "session.begin":
            require(
                cursor["attempt"]["node"]
                == pair["graph"]["documents"]["base"]["graph"]["entry"],
                "Begin entered another placement",
            )
        if command == "goal.assess_criteria":
            verify_scoped_criterion_result(
                before["goal"], result.get("goal"), data["assessments"]
            )
            require(
                result["goal"] == fresh["goal"],
                "Criterion receipt differs from current goal",
            )
        if command == "item.record_many":
            expected_items = {row["item_id"]: row for row in data["operations"]}
            items = result.get("items")
            require(
                isinstance(items, list)
                and len(items) == len(expected_items)
                and {row["item"] for row in items} == set(expected_items),
                "Native item receipt is incomplete",
            )
            current = {row["item"]: row for row in fresh["items"]}
            for row in items:
                requested_row = expected_items[row["item"]]
                require(
                    row["previous_revision"] == requested_row["expected_item_revision"]
                    and row["recorded"] == ("record" in requested_row)
                    and row["revision"] == current[row["item"]]["revision"]
                    and row["recorded"] == current[row["item"]]["recorded"],
                    "Scoped item write or revision differs",
                )
        if command == "goal.revise":
            require(
                fresh["lifecycle"] == "running"
                and cursor["goal_revision"] == previous["goal_revision"] + 1
                and cursor["selected_group"] is None
                and cursor["attempt"]["node"]
                == pair["graph"]["documents"]["base"]["execution_group"]["anchor"]
                and fresh["goal"]["statement"] == data["goal"]
                and fresh["goal"]["criteria"]
                == [row | {"status": None} for row in data["criteria"]],
                "Goal revision did not establish the exact new Anchor",
            )
            revisions = [
                row
                for page in scoped_pages(
                    lambda **page: client.history_goal_revisions(
                        session, if_workspace_uuid=native.workspace, **page
                    ),
                    cursor["session_revision"],
                )
                for row in page["rows"]
            ]
            require(
                any(
                    row.get("goal_revision") == cursor["goal_revision"]
                    and row.get("successor") == cursor["attempt"]
                    and row.get("closure", {}).get("cause")
                    == ("reactivation" if data["reactivate"] else "goal_revision")
                    for row in revisions
                ),
                "Original goal revision receipt is missing",
            )
            if (
                previous["selected_group"]
                and not data["reactivate"]
                and before["selection"]["outcome"] == "running"
            ):
                old = [
                    row
                    for row in scoped_group_list(client, fresh)
                    if row["execution"] == previous["selected_group"]
                ]
                require(
                    len(old) == 1 and old[0]["closure_cause"] == "goal_revision",
                    "Group goal-revision closure differs",
                )
        if command == "session.rework":
            require(
                cursor["attempt"]["node"] == data["target"]
                and cursor["attempt"]["scope"] == previous["attempt"]["scope"]
                and cursor["goal_revision"] == previous["goal_revision"]
                and cursor["attempt"] != previous["attempt"],
                "Rework crossed the admitted scope",
            )
    elif result["schema"] == DISPOSITION_RESULT:
        require(
            result.get("session_id") == session
            and result.get("session_revision") == cursor["session_revision"]
            and fresh.get("lifecycle_guidance", {}).get("current_terminal_disposition")
            is True
            and all(
                result["disposition"].get(key) == value for key, value in data.items()
            ),
            "Terminal disposition does not match the admitted request",
        )
    return fresh, result


def scoped_apply(
    repository,
    roots,
    entrypoint,
    qualification,
    client,
    value,
    *,
    consent=None,
    route=None,
    readback_only=False,
):
    from adaptive_native_runtime import (
        FirstStartIncident,
        NativeRuntimeClient,
        checked_apply,
        checked_observation,
        definitive_refusal,
        request_from_pending,
        require,
    )

    initial = client.health()
    request = checked_apply(value)
    repository = Path(repository).resolve()
    assignment, packet = scoped_runtime_packet(
        repository, entrypoint, qualification, roots, route
    )
    expected = request["expected"]
    runtime = NativeRuntimeClient(client)
    workspace = runtime.workspace(expected["workspace_uuid"])
    require(
        workspace == packet.get("workspace")
        and (initial is None or initial["workspace"] == workspace),
        "Invocation belongs to another Store",
    )
    require(
        expected["bundle_id"] == packet["bundle_id"],
        "Requested pair differs from the original runtime pin",
    )
    source_reader = scoped_original_sources(
        client,
        assignment,
        packet,
        None if request["command"] == "session.start" else initial,
    )
    pair = scoped_pair(
        repository,
        roots,
        client,
        qualification,
        assignment,
        packet,
        expected["bundle_id"],
        source_reader=source_reader,
    )
    extras = {
        "group.activate": "group_bundle_id",
        "session.start_replace": "successor_bundle_id",
    }
    selected = request["input"].get(extras.get(request["command"], ""))
    other_pair = (
        (
            pair
            if selected == expected["bundle_id"]
            else scoped_pair(
                repository,
                roots,
                client,
                qualification,
                assignment,
                packet,
                selected,
                source_reader=source_reader,
            )
        )
        if selected
        else None
    )
    journal, name = scoped_journal_location(
        repository, roots, assignment, packet, request["idempotency_key"]
    )
    identity = client.successor_identity()
    fingerprint = {
        "request": request,
        "work": assignment["work"],
        "native_identity": identity,
    }
    with scoped_store_lock(repository, workspace) as verify_store:
        verify_store()
        state = None
        pending = scoped_pending_record(repository, journal, name)
        if pending is not None:
            require(
                pending["fingerprint"] == fingerprint,
                "Idempotency key already belongs to another native request",
                "IDEMPOTENCY_KEY_REUSED",
            )
            native = request_from_pending(pending["native"])
            state = scoped_pending_state(repository, journal, name, pending)
            if (
                state is not None
                and state["status"] == "incident"
                and readback_only
                and consent
            ):
                return scoped_recover_start_incident(
                    runtime, native, journal, name, state, consent
                )
            if state is not None and state["status"] in {"refused", "incident"}:
                raise BundleError(state["code"], state["message"], state["details"])
            envelope = runtime.outcome(native)
            require(
                envelope is not None,
                "No retained outcome. Reconcile the original request before any new effect.",
                "outcome-unknown",
            )
            before, metadata = pending["before"], pending["metadata"]
            recovered = True
        else:
            require(
                not readback_only,
                "Original pending request is missing",
                "outcome-unknown",
            )
            if request["command"] not in {
                "item.record_many",
                "goal.assess_criteria",
            }:
                scoped_check_owner_reservations(repository, workspace)
            scoped_check_journals(repository, workspace, (journal, name))
            runtime.workspace(workspace)
            try:
                before = checked_observation(
                    client.observe(if_workspace_uuid=workspace), workspace, None
                )
            except BundleError as error:
                if error.code != "SESSION_NOT_FOUND":
                    raise
                before = None
            if request["command"] != "session.start":
                pair = scoped_live_pair(
                    repository,
                    roots,
                    runtime,
                    qualification,
                    assignment,
                    packet,
                    pair,
                    before,
                    source_reader,
                )
            if (
                request["command"] == "session.begin"
                and before is not None
                and before["lifecycle"] == "prepared"
                and pair["binding"]["base"]["id"]
                in {
                    "aquarium-epic-squad-goal-v3",
                    "aquarium-epic-squad-validation-v3",
                    "aquarium-epic-handler-validation-v3",
                }
            ):
                scoped_prepared_receipt(
                    runtime, before, pair, repository, roots, assignment, packet
                )
            native, metadata = scoped_build_request(
                client, before, pair, other_pair, assignment, packet, request, consent
            )
            scoped_check_journals(
                repository,
                workspace,
                (journal, name),
                metadata.get("one_time_grant"),
            )
            if native.command == "session.start" and before is None:
                metadata["first_start"] = runtime.first_start_snapshot(workspace)
            pending = {
                "fingerprint": fingerprint,
                "native": native.pending(),
                "before": before,
                "metadata": metadata,
            }
            scoped_save_pending(
                repository,
                journal,
                name,
                pending,
            )
            verify_store()
            try:
                envelope = runtime.execute(native)
            except BundleError as error:
                if definitive_refusal(error):
                    scoped_journal_state(
                        repository,
                        journal,
                        name,
                        pending,
                        status="refused",
                        code=error.code,
                        message=str(error),
                        details=error.details,
                    )
                    raise
                if error.code not in {
                    "outcome-unknown",
                    "runtime-failure",
                    "unsupported-runtime",
                    "invalid-input",
                    "MUTATION_OUTCOME_UNKNOWN",
                }:
                    raise
                envelope = runtime.outcome(native)
                require(
                    envelope is not None,
                    "Submission needs original outcome recovery",
                    "outcome-unknown",
                )
            recovered = False
        try:
            if "first_start" in metadata and state is None:
                runtime.verify_first_start(native, envelope, metadata["first_start"])
            current, result = scoped_readback(
                runtime, native, envelope, before, pair, other_pair, request, metadata
            )
        except FirstStartIncident as error:
            scoped_journal_state(
                repository,
                journal,
                name,
                pending,
                status="incident",
                code=error.code,
                message=str(error),
                details=error.details | {"request_digest": native.digest},
            )
            raise
        except (BundleError, KeyError, TypeError, OSError) as error:
            raise BundleError(
                "outcome-unknown",
                "Native transaction requires exact readback: " + str(error),
                {"request_digest": native.digest},
            ) from error
        scoped_journal_state(
            repository,
            journal,
            name,
            pending,
            status="verified",
            request_id=envelope["request_id"],
            cursor=current["cursor"],
        )
    return {
        "status": "recovered" if recovered else "applied",
        "generation": 3,
        "command": native.command,
        "request_id": envelope["request_id"],
        "request_digest": native.digest,
        "admission_scope": native.scope,
        "outcome_scope": native.outcome_scope,
        "cursor": current["cursor"],
        "lifecycle": current["lifecycle"],
        "decision_entry": current["decision_entry"],
        "next_decision_entry": current["next_decision_entry"],
        "receipt": {key: value for key, value in result.items() if key != "guidance"},
        **{
            key: metadata[key]
            for key in ("execution_status", "consumed")
            if key in metadata
        },
    }


def scoped_execution_context(
    repository,
    *,
    roots,
    entrypoint,
    qualification,
    client,
    session=None,
    bootstrap=None,
    route=None,
):
    from adaptive_native_runtime import (
        NativeRuntimeClient,
        checked_observation,
        require,
    )

    current = client.health()
    repository = Path(repository).resolve()
    assignment, packet = scoped_runtime_packet(
        repository, entrypoint, qualification, roots, route
    )
    workspace = NativeRuntimeClient(client).workspace(packet.get("workspace"))
    if current is None:
        require(
            session is None, "Requested native session is missing", "missing-session"
        )
    else:
        checked_observation(current, workspace, session)
    source_reader = scoped_original_sources(client, assignment, packet, current)
    pair = scoped_pair(
        repository,
        roots,
        client,
        qualification,
        assignment,
        packet,
        packet["bundle_id"],
        bootstrap=bootstrap,
        source_reader=source_reader,
    )
    pair = scoped_live_pair(
        repository,
        roots,
        NativeRuntimeClient(client),
        qualification,
        assignment,
        packet,
        pair,
        current,
        source_reader,
    )
    return scoped_read_context(client, current, pair, packet)
