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
from adaptive_admission import handler_goal_binding, resume_selected, selection_contract
from adaptive_bundles import BundleError, contained, directory, read_regular, sha256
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
        and all(known(source[key]) for key in SOURCE_IDENTITY - {"work"})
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
    repository, original, consumer, authority, checkpoint, supplied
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
    try:
        if mode == "body":
            rendered = {"body": raw.decode("utf-8")}
        elif original.get("readable_by") == consumer:
            rendered = {}
        else:
            raise BundleError(
                "not-established",
                "Original reference is unreadable by its scoped recipient",
            )
        report = (
            json.loads(raw) if artifact["media_type"] == "application/json" else None
        )
    except (UnicodeError, ValueError) as error:
        raise BundleError(
            "not-established", "Original evidence is unreadable"
        ) from error
    if mode == "body" and selected and rendered["body"] != selected["body"]:
        raise BundleError("source-drift", "Supplied body differs from the original")
    if report is not None:
        validate_report_origin(source, report)
    return {"source": source, "artifact": artifact, "mode": mode, **rendered}, report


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
        session = frame.get("session", procedure.get("session", {}))
        attempt = frame.get("current", {}).get("attempt", procedure.get("attempt", {}))
        if (
            native.get("public_handle") != source["producer"]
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
            report.get("author") != source["producer"]
            or report.get("observed_producer", {}).get("name") != source["producer"]
            or report.get("task") != source["work"]["task"]
            or report.get("target") != source["target"]
        ):
            raise BundleError(
                "not-established",
                "Original plan differs from the selected producer and target",
            )


def complete_original_assignment(original, report):
    """Validate the original issued brief without an independent filesystem read."""
    checkpoint = original.get("assignment")
    supplied = report.get("assignment")
    if not isinstance(checkpoint, dict):
        raise BundleError("not-established", "Complete original assignment is required")
    if exact_fields(checkpoint, {"reference", "body"}):
        reference, body = checkpoint["reference"], checkpoint["body"]
        if (
            not isinstance(reference, dict)
            or supplied != reference
            or not canonical_path(reference.get("path"))
            or not isinstance(body, str)
            or not digest_value(reference.get("sha256"))
            or type(reference.get("bytes")) is not int
            or len(body.encode()) != reference["bytes"]
            or sha256(body.encode()) != reference["sha256"]
        ):
            raise BundleError(
                "not-established",
                "Original assignment reference differs from captured bytes",
            )
        try:
            issued = json.loads(body)
        except ValueError as error:
            raise BundleError(
                "not-established", "Original assignment capture is unreadable"
            ) from error
    elif supplied == checkpoint:
        issued = checkpoint
    else:
        raise BundleError(
            "not-established", "Report does not match its original assignment"
        )
    assigned = ordinary(issued)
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
            "not-established",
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


def current_factual_originals(repository, assignment, checkpoint, supplied, consumer):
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
        target = assignment["target"]
        author_keys = original_author_keys(
            assignment["work"],
            target.get("squad", {}).get("authors", target.get("authors")),
            node_evidence.get("original_authors"),
        )
        native = report["native"]
        if author_keys & retained_assessment_actor_keys(native, native.get("route")):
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
            if consumer["placement"]
            in {"task-verification-basis", "task-focused-check"}
            and handler_goal_binding(binding)
            else "available"
        ),
    )
    if failure:
        evidence["failure"] = failure
        if live_failure is not None:
            rework.update(status="blocked", reason=failure["reason"])
    if binding["nodes"][consumer["placement"]]["role"] == "evaluator":
        factual = current_factual_originals(
            repository, assignment, checkpoint, supplied, consumer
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
    repository, client, assignment, status, reservation, direction, exact, checkpoint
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
        or transition.get("option_id") != "owned-correction"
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
        or result.get("graph_node_id") != "task-issues-decision"
        or result.get("attempt_id") != transition["attempt_id"]
        or result.get("option_id") != "owned-correction"
        or result.get("effect") != "advance"
        or result.get("target_graph_node_id") != "task-correction-writer"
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
        decision["owner"] != "aquarium:epic-handler"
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


def handler_review_facts(basis, selected, route, path, *, confirmation=None):
    """Read original selected review evidence and check its independent primitive facts."""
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


def handler_work_author_records(assignment, delivery, control, selected):
    """Keep the author inventory pinned by ordinary delivery and actual review."""
    from adaptive_roles import _actor_identity, actor_keys, original_author_keys

    work = assignment["work"]
    authored = handler_object(
        delivery.get("work_authors"), "the original candidate author inventory"
    )
    handles = authored.get("authors")
    references = authored.get("reports")
    if authored.get("target") != control["candidate"] or handles != assignment[
        "target"
    ].get("authors"):
        raise BundleError(
            "source-drift",
            "Original candidate author inventory differs from the approved target",
        )
    keys = original_author_keys(work, handles, references)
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
        or set().union(*(actor_keys(row) for row in identities))
        != keys | actor_keys(reviewer)
    ):
        raise BundleError(
            "not-established",
            "The submitted author list omits or changes an actual original author",
        )
    return identities


def handler_review_dispatch(
    assignment, status, definition, binding, control, selected, checkpoint, delivery
):
    """Project the ordinary EE duty hosted by the current CO Action."""
    from adaptive_roles import (
        _actor_identity,
        actor_keys,
        actual_slot_instance,
        intake,
        role_slot_profile,
        settle,
        slot_assignment,
    )

    scope = "review-evidence"
    node = "task-current-issues"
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
    author_actors = handler_work_author_records(assignment, delivery, control, selected)
    actor = actual_slot_instance(scoped, hosted.get("instance"))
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
        if row.get("instance") == actor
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
    if pending.get("instance") != actor:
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


def handler_git(repository, *args):
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(repository), *args],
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
    for row in values:
        if row["type"] != "artifact":
            continue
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
            row["placement"] == "task-goal-assessment"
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
    session, placement, attempt = (
        status["session"],
        status["current"]["node"],
        status["current"]["attempt"],
    )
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


def handler_completed_artifact(repository, status, attempt, original, client):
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
    ):
        raise BundleError(
            "source-drift", "Completion lacks the stale Action's native item snapshot"
        )

    # Podway digests the complete recorded set in author order, even if the
    # successor selects only a choice item and the artifact display is clipped.
    items = capture.get("items")
    if (
        not isinstance(items, list)
        or len(items) != attempt.get("items_total")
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
    repository, assignment, observation, values, basis, route, reviewed, source
):
    """Use the resolved native attempts and receipt bytes for the rendered branch."""
    from adaptive_roles import current_role_evidence, original_author_keys

    if (
        not isinstance(basis, dict)
        or basis.get("route") != route
        or route not in {"reuse", "not-applicable", "review"}
    ):
        raise BundleError(
            "not-established", "Delivery lacks the applicable current UI basis"
        )
    if route != "review":
        return basis
    index = {(row["placement"], row["item_id"]): row for row in values}
    review_row = index.get(("task-ui-review", "ui-review"))
    baseline = index.get(("task-ui-basis", "ui-basis"))
    inputs = basis.get("inputs", {})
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
        target = approved_work_target(assignment, "task-delivery")
        if (
            not isinstance(reviewer, dict)
            or not known(target)
            or target != inputs.get("target")
        ):
            return missing
        references = current_role_evidence(assignment, "task-delivery").get(
            "original_authors"
        )
        author_keys = original_author_keys(
            assignment["work"], assignment["target"].get("authors"), references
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
    repository, client, assignment, status, route, basis, checkpoint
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
    return {"status": "ready", "route": route, "ordinal": ordinal}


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


def handler_criterion_receipt(repository, client, observation, original, actual):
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
        or rows.keys() != actual.keys()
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
        or readback.get("complete") is not True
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
        != observation["guidance"]["goal"].get("determined_outcome")
    ):
        return None
    return rows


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
    if all(value == "unassessed" for value in actual.values()) and original is None:
        return {"status": "criteria-ready"}
    settled = handler_criterion_receipt(
        repository, client, observation, original, actual
    )
    if settled is None:
        return {"status": "recover-original", "original": original}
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
        and node["graph_node_id"] == "task-goal-outcome"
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
            return {**conditional_ui_review(**packet), "inputs": packet}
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
    if node == "task-current-issues":
        basis = handler_original(originals, "task-review-basis")
        path = (
            "prior"
            if facts["task-review-basis", "review-route"] == "prior-applies"
            else "fresh"
        )
        selected = (
            basis
            if path == "prior"
            else handler_original(originals, "task-review-findings")
        )
        route = assignment["authority"]["review"]["route"]
        if (
            route not in HANDLER_REVIEW_LEAVES.values()
            or path == "fresh"
            and facts["task-review-basis", "review-route"] != route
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
                if packet.get("acceptance") != approved_packet[
                    "acceptance"
                ] or packet.get("original_commit", {}).get("operation") != current.get(
                    "operation"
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
    operations = plan.get("due_operations", {}).get(node)
    definition = document["node_definitions"][placement["use"]]
    handler_goal = handler_goal_binding(binding)
    if (
        handler_goal
        and declaration["role"] != "coordinator"
        and declaration["kind"] == "action"
    ):
        operations = ["goal-evaluator"] if declaration["role"] == "evaluator" else []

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

    if handler_goal and node in (
        *HANDLER_REVIEW_LEAVES,
        "task-review-basis",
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
            validation = plan.get("validation_scope")
            if validation is not None and scope in {
                "integration",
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
        if operations is not None and not attach_current(
            dispatched, scope=slots[0]["scope"]
        ):
            return checked(result)
        result.update(
            apply_current_role_slots(assignment, [dispatched], slots, declaration)
        )
        if "role_initializations" in result:
            result["next_owner"] = "Coordinator role initialization"
            return checked(result)
        if operations is not None and result.get("support_handoffs"):
            result["status"] = "coordinator-owned"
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
            original = scoped
            if (
                node in target["procedure_plan"].get("due_operations", {})
                and isinstance(report, dict)
                and report.get("assignment") != scoped
            ):
                original = applicable_support_assignment(
                    scoped, report, evidence.get("support_originals", {}).get(selector)
                )
            handoffs[selector] = factual_support_handoff(original, actor, report)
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
