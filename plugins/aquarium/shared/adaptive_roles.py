"""Prepare roles and correlate assignment observations without runtime effects."""

import json
import os
import re
import stat
import sys
from contextlib import ExitStack
from copy import deepcopy
from hashlib import file_digest, sha256
from pathlib import Path, PurePosixPath
from uuid import UUID

if __name__ != "__main__":
    import adaptive_channel as _channel
    from adaptive_bundles import BundleError
    from adaptive_squad import artifact, execution_profile

    _assigned_target = _channel._assigned_target

WRITE_EFFECTS = {"work", "covered-work"}
SUPPORT_DECISIONS = {
    "verdict",
    "checkpoint_result",
    "finding_closure",
    "acceptance",
    "decision",
    "routing",
}
SLOT_FIELDS = {"role", "scope", "duty", "selector"}
ROLE_DUTIES = {
    "Task Operator": {"delivery", "investigation", "verification"},
    "Task Evaluator": {"verification"},
    "Epic Evaluator": {"verification"},
    "Support Operator": {"factual-support"},
}


def _known(value):
    return isinstance(value, str) and value.strip().casefold() not in ("", "unknown")


def is_zcode_cli(cli):
    return isinstance(cli, str) and PurePosixPath(
        cli.strip()
    ).name.strip().casefold() in ("zcode", "herdr-zcode")


def _wrapper_profile(profile):
    cli = profile.get("cli")
    return cli == "herdr-zcode" or (
        profile.get("route") == "herdr" and is_zcode_cli(cli)
    )


def _valid_wrapper_profile(profile, role):
    return (
        role == "Support Operator"
        and profile.get("route") == "herdr"
        and profile.get("cli") == "herdr-zcode"
        and all(
            _known(value) and value == value.strip()
            for value in (profile.get("model"), profile.get("effort"))
        )
    )


def _wrapper_assignment_allowed(assignment, profile):
    if not isinstance(profile, dict) or not _wrapper_profile(profile):
        return True
    target, work, authority = (
        assignment[key] for key in ("target", "work", "authority")
    )
    scope, instance, index = (
        profile.get(key) for key in ("scope", "instance", "profile_index")
    )
    requested = profile.get("requested")
    if (
        not _valid_wrapper_profile(profile, work.get("display_role"))
        or target.get("procedure_plan", {}).get("entrypoint") != "epic-squad"
        or work.get("workflow_owner", "aquarium:epic-squad") != "aquarium:epic-squad"
        or assignment.get("role") != "executor"
        or target.get("role_duty") != "factual-support"
        or authority.get("effects") != []
        or "writer_grant" in authority
        or any(
            authority.get(key)
            for key in ("writer_grants", "commit_grants", "document_write")
        )
        or "writer_scope" in target
        or profile.get("display_role") != "Support Operator"
        or not _known(scope)
        or scope != work.get("assignment_scope")
        or type(instance) is not int
        or instance < 0
        or type(index) is not int
        or index < 0
        or not isinstance(requested, dict)
        or requested != {key: profile[key] for key in ("cli", "model", "effort")}
    ):
        return False

    # The isolated reserve and intake CLI also validates the approved pool.
    squad = target.get("squad", {})
    profiles = squad.get("profiles", {}) if isinstance(squad, dict) else None
    pool = profiles.get("Support Operators") if isinstance(profiles, dict) else None
    if not isinstance(pool, list) or index >= len(pool) or pool[index] != requested:
        return False
    selections = squad.get("profile_selections", {})
    scopes = (
        selections.get("Support Operator", {}) if isinstance(selections, dict) else None
    )
    if not isinstance(scopes, dict):
        return False
    chosen = scopes.get(scope)
    if chosen is None and len(pool) == 1:
        return index == 0
    return (
        isinstance(chosen, list)
        and instance < len(chosen)
        and type(chosen[instance]) is int
        and chosen[instance] == index
    )


def _epic_integration_operator(assignment):
    target = assignment["target"]
    plan = target.get("procedure_plan", {})
    procedure = assignment.get("procedure")
    return (
        assignment.get("schema") == "aquarium.assignment/v3"
        and assignment.get("role") == "executor"
        and assignment.get("checkpoint") == "assess-integration"
        and isinstance(procedure, dict)
        and procedure.get("node") == assignment["checkpoint"]
        and assignment["work"]["assignment_scope"] == "integration"
        and plan.get("entrypoint") == "epic-squad"
        and plan.get("family") == "validation"
        and target["squad"].get("work_unit_kind")
        not in ("member-task", "pre-validation-remediation")
        and target.get("member_scope") is None
        and plan.get("member_scope") is None
        and assignment["authority"].get("effects") == []
    )


def _handler_epic_worker(assignment):
    work = assignment["work"]
    target = assignment["target"]
    plan = target.get("procedure_plan", {})
    procedure = assignment.get("procedure") or {}
    native = procedure.get("native") or {}
    active = native.get("current") or {}
    node = assignment.get("checkpoint")
    role = work.get("display_role")
    entrypoint = plan.get("entrypoint")
    if (
        assignment.get("role") != "executor"
        or work.get("workflow_owner") != f"aquarium:{entrypoint}"
        or work.get("task") is not None
        or role not in {"Task Operator", "Support Operator"}
        or entrypoint not in {"epic-handler", "epic-squad"}
        or plan.get("family") != "validation"
        or target.get("member_scope") is not None
        or plan.get("member_scope") is not None
        or procedure.get("node") != node
        or active.get("node", {}).get("graph_node_id") != node
        or active.get("node", {}).get("node_type") != "action"
        or not _known(active.get("attempt", {}).get("attempt_id"))
        or not _known(native.get("session", {}).get("id"))
        or type(native.get("goal_revision")) is not int
    ):
        return False

    binding = epic_assignment_binding(assignment)
    if binding is None:
        return False
    slots = binding["nodes"].get(node, {}).get("role_slots", [])
    if any(
        (slot["role"], slot["scope"], slot["duty"])
        == (role, work["assignment_scope"], target.get("role_duty"))
        for slot in slots
    ):
        return True
    auxiliary = target.get("auxiliary_support")
    return (
        role == "Support Operator"
        and target.get("role_duty") == "factual-support"
        and isinstance(auxiliary, dict)
        and auxiliary.get("source") == "coordinator"
        and auxiliary.get("node") == node
        and auxiliary.get("session") == native["session"]["id"]
        and auxiliary.get("attempt") == active["attempt"]["attempt_id"]
        and assignment["authority"].get("effects") == []
        and any(
            slot["scope"] == work["assignment_scope"]
            and slot["duty"] in {"delivery", "verification"}
            for slot in slots
        )
    )


EPIC_PACKAGE_IDS = frozenset(
    f"aquarium-{owner}-{family}"
    for owner in ("epic-handler", "epic-squad")
    for family in ("goal", "validation")
)


def claims_epic_package(assignment, *, entrypoint=None):
    procedure = assignment.get("procedure") or {}
    return any(
        (record or {}).get("id") in EPIC_PACKAGE_IDS
        and (entrypoint is None or record["id"].startswith(f"aquarium-{entrypoint}-"))
        for record in (
            procedure.get("binding"),
            (procedure.get("native") or {}).get("procedure"),
        )
    )


def epic_assignment_binding(assignment):
    """Resolve a packaged assignment from its issued binding and native tuple."""
    plan = assignment["target"].get("procedure_plan", {})
    entrypoint, family = plan.get("entrypoint"), plan.get("family")
    if (
        entrypoint not in {"epic-handler", "epic-squad"}
        or family not in {"goal", "validation"}
        or assignment["work"].get("workflow_owner", f"aquarium:{entrypoint}")
        != f"aquarium:{entrypoint}"
    ):
        return None
    procedure = assignment.get("procedure") or {}
    native = (procedure.get("native") or {}).get("procedure") or {}
    declared = procedure.get("binding") or {}
    expected_id = f"aquarium-{entrypoint}-{family}"
    if declared.get("id") != expected_id or native.get("id") != expected_id:
        return None
    assets = Path(__file__).resolve().parents[1] / "assets"
    package = f"adaptive/reusable/{entrypoint}-{family}.yaml"
    registry = json.loads((assets / "adaptive/known-sources-v2.json").read_bytes())
    records = [
        record
        for record in registry["sources"]
        if record["id"] == expected_id
        and (record.get("package") or {}).get("source") == package
    ]
    if len(records) != 1:
        return None
    record = records[0]
    binding = record["binding"]
    canonical = json.dumps(
        binding,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    if (
        binding["entrypoints"] == [entrypoint]
        and binding["family"] == record["family"] == family
        and declared == binding["procedure"]
        and declared["source_sha256"] == record["source_sha256"]
        and procedure.get("bundle_id") == sha256(canonical).hexdigest()
        and all(native.get(key) == declared[key] for key in ("id", "version", "digest"))
    ):
        return binding
    return None


def _work_scope(assignment):
    work = assignment["work"]
    role = work["display_role"]
    scope = {key: work.get(key) for key in ("repository", "epic")}
    if _handler_epic_worker(assignment):
        scope.update(
            workflow_owner=work["workflow_owner"],
            bundle_id=assignment["procedure"]["bundle_id"],
            assignment_scope=work["assignment_scope"],
        )
    elif (
        role == "Task Operator"
        and work.get("task") is None
        and _epic_integration_operator(assignment)
    ):
        scope["assignment_scope"] = work["assignment_scope"]
    elif role != "Epic Evaluator":
        scope["task"] = work.get("task")
    if role == "Support Operator":
        scope["assignment_scope"] = work["assignment_scope"]
    return scope


def prepare_role_initialization(
    assignment, *, workflow_session, responsibilities, independence, reporting, recovery
):
    """Extract a role brief from an ordinary scoped assignment and its profile."""
    work = assignment["work"]
    role = work["display_role"]
    selection = assignment["target"].get("role_execution")
    if selection is not None and not isinstance(selection, dict):
        raise BundleError("invalid-input", "Role selection must be an object")
    instance = 0 if selection is None else selection.get("instance")
    if type(instance) is not int or instance < 0:
        raise BundleError(
            "invalid-input", "Role initialization needs a valid profile instance"
        )
    resolver = (
        role_slot_profile if "role_duty" in assignment["target"] else execution_profile
    )
    profile = resolver(assignment, role, work["assignment_scope"], instance)
    if selection is not None and selection != profile:
        raise BundleError(
            "not-established", "Role selection differs from the scoped assignment"
        )
    if not _wrapper_assignment_allowed(assignment, profile):
        raise BundleError(
            "incompatible",
            "herdr-zcode needs an approved factual Support Operator assignment",
        )

    scope = _work_scope(assignment)
    if not all(_known(value) for value in (*scope.values(), workflow_session)):
        raise BundleError(
            "invalid-input",
            "Role initialization needs an exact work and workflow scope",
        )

    authority = assignment["authority"]
    return deepcopy(
        {
            "display_role": role,
            "work_scope": scope,
            "workflow_session": workflow_session,
            "responsibilities": responsibilities,
            "requirement_sources": work["requirement_sources"],
            "profile": profile,
            "effect_limits": {
                key: authority[key] for key in ("allowed", "effects", "excluded")
            },
            "independence": independence,
            "reporting": reporting,
            "recovery": recovery,
        }
    )


def _configuration(profile):
    return tuple(
        profile.get(key) for key in ("route", "configuration", "cli", "model", "effort")
    )


def _settings_outcome(settings, profile):
    if not isinstance(settings, dict):
        return "unresolved"
    if settings.get("profile_status") == "mismatch" or settings.get(
        "required_control_gaps"
    ):
        return "mismatch"
    if (
        settings.get("requested") != profile
        or settings.get("profile_status") not in ("matched", "unconfirmed")
        or settings.get("required_control_gaps") != []
        or not _known(settings.get("basis"))
    ):
        return "unresolved"

    applied = settings.get("applied", {})
    observed = settings.get("observed", {})
    if not isinstance(applied, dict) or not isinstance(observed, dict):
        return "unresolved"
    controls = ("cli", "model", "effort")
    if profile["route"] == "native":
        # The native producer records supported inheritance as a control.
        required = {"configuration": profile["configuration"]}
        required.update(
            {key: applied[key] for key in controls if _known(applied.get(key))}
        )
    else:
        required = {key: profile[key] for key in controls}

    resolution = settings.get("model_resolution")
    missing = _wrapper_profile(profile) and not all(
        _known(observed.get(key)) for key in ("model", "effort")
    )
    for key, requested in required.items():
        compatible = {requested}
        if (
            key == "model"
            and isinstance(resolution, dict)
            and resolution.get("requested") == requested
            and _known(resolution.get("actual"))
            and _known(resolution.get("basis"))
        ):
            compatible.add(resolution["actual"])
        actual = {
            record[key] for record in (applied, observed) if _known(record.get(key))
        }
        if actual - compatible:
            return "mismatch"
        missing |= not actual
    return "unresolved" if missing else None


def correlate_role_instance(
    brief, expected, observation, *, original_operation, eligible_successor=False
):
    """Compare a prior actual instance with a new role brief and current observations.

    The expected record carries the prior brief's role, work scope, workflow
    session and profile plus its actual handles. The observation supplies the
    actual identity, initialization, readiness, same-operation settlement and
    the runtime's documented profile and required-control assessment. Its
    applied and observed controls use the profile's field names. Native
    inheritance uses the selected configuration value. A producer-documented
    model_resolution binds requested and actual IDs with its evidence basis.
    """
    settings = observation.get("settings", {})
    operation = observation.get("operation", {})
    outcome = {"settings": settings, "original_operation": original_operation}

    def result(status, reason):
        return deepcopy({**outcome, "status": status, "reason": reason})

    if not original_operation:
        return result("unresolved", "missing-original-operation")
    if (
        not isinstance(operation, dict)
        or operation.get("reference") != original_operation
        or operation.get("settled") is not True
    ):
        return result("recover-original", "operation-unsettled")

    role = brief["display_role"]
    for field in ("display_role", "work_scope"):
        if field not in expected or field not in observation:
            return result("unresolved", field)
        if expected[field] != brief[field] or observation[field] != expected[field]:
            return result("mismatch", field)
    prior_workflow = expected.get("workflow_session")
    if not _known(prior_workflow):
        return result("unresolved", "workflow-session")
    task_role = role in ("Task Operator", "Task Evaluator") and _known(
        brief["work_scope"].get("task")
    )
    if prior_workflow != brief["workflow_session"] and not (
        eligible_successor is True and (role == "Epic Evaluator" or task_role)
    ):
        return result("mismatch", "workflow-session")

    profile = brief["profile"]
    prior_profile = expected.get("profile")
    if not prior_profile:
        return result("unresolved", "profile")
    if _wrapper_profile(profile) and not _valid_wrapper_profile(profile, role):
        return result("mismatch", "profile")
    if _configuration(profile) != _configuration(prior_profile):
        return result("mismatch", "profile")
    route = profile["route"]
    observed_route = _channel.actor_route(observation)
    if observed_route is None:
        return result("unresolved", "route")
    if (
        observed_route != route
        or _channel.actor_route(expected, default=route) != route
    ):
        return result("mismatch", "route")
    identity = _channel.ACTOR_FIELDS
    if route == "herdr":
        adapter = _channel._herdr_adapter(expected)
        observed_adapter = _channel._herdr_adapter(observation)
        if adapter is None or observed_adapter is None:
            return result("unresolved", "adapter")
        if adapter != observed_adapter:
            return result("mismatch", "adapter")
        identity += _channel.HERDR_ADDRESSES[adapter]
    for field in identity:
        if not _known(expected.get(field)) or not _known(observation.get(field)):
            return result("unresolved", field)
        if expected[field] != observation[field]:
            return result("mismatch", field)
    if not same_actor_identity(expected, observation, default_route=route):
        return result("unresolved", "identity")

    settings_outcome = _settings_outcome(settings, prior_profile)
    if settings_outcome is not None:
        return result(settings_outcome, "settings")
    if observation.get("initialization_settled") is not True:
        return result("unresolved", "initialization")
    if observation.get("ready") is not True:
        return result("unresolved", "readiness")
    return result("reusable", "same-instance")


def has_role_slots(binding):
    return binding.get("schema") == "aquarium.procedure-binding/v2" and any(
        "role_slots" in declaration for declaration in binding["nodes"].values()
    )


def validate_role_slots(binding, assignment):
    """Resolve approved invocation overrides against the exact per-placement defaults."""
    if not has_role_slots(binding):
        return {}
    plan = assignment["target"]["procedure_plan"]
    overrides = plan.get("role_nodes", {})
    mapped = {
        node: row for node, row in binding["nodes"].items() if "role_slots" in row
    }
    if not isinstance(overrides, dict) or overrides.keys() - mapped.keys():
        raise BundleError(
            "incompatible", "Role overrides require an opted-in placement"
        )
    resolved = {}
    for node, declaration in mapped.items():
        defaults = declaration["role_slots"]
        if (
            not isinstance(defaults, list)
            or not defaults
            or any(
                not isinstance(slot, dict)
                or slot.keys() != SLOT_FIELDS
                or not all(_known(value) for value in slot.values())
                for slot in defaults
            )
        ):
            raise BundleError(
                "invalid-input",
                f"Role slots at {node} need role, scope, duty and selector",
            )
        primary = {
            "executor": {"Task Operator", "Support Operator"},
            "evaluator": {"Task Evaluator", "Epic Evaluator"},
            "coordinator": set(),
        }[declaration["role"]]
        if (
            declaration["kind"] != "action"
            or not any(slot["role"] in primary for slot in defaults)
            or len({slot["selector"] for slot in defaults}) != len(defaults)
            or len({(slot["role"], slot["scope"]) for slot in defaults})
            != len(defaults)
            or any(
                slot["duty"] not in ROLE_DUTIES.get(slot["role"], ())
                or (slot["role"] not in primary and declaration["role"] != "evaluator")
                or (
                    declaration["role"] == "evaluator"
                    and slot["duty"] not in {"verification", "factual-support"}
                )
                for slot in defaults
            )
            or (
                set(declaration["effects"]) & WRITE_EFFECTS
                and not any(slot["duty"] == "delivery" for slot in defaults)
            )
        ):
            raise BundleError(
                "incompatible", f"Invalid or missing required role slots at {node}"
            )
        selected = overrides.get(node, defaults)
        if not isinstance(selected, list):
            raise BundleError(
                "invalid-input", f"Role overrides at {node} must be a list"
            )
        pinned = {slot["selector"]: slot for slot in defaults}
        seen = set()
        for slot in selected:
            if not isinstance(slot, dict) or not _known(slot.get("selector")):
                raise BundleError("invalid-input", f"Invalid role override at {node}")
            selector = slot["selector"]
            if (
                selector in seen
                or {key: slot.get(key) for key in SLOT_FIELDS} != pinned.get(selector)
                or slot.keys() - (SLOT_FIELDS | {"profile", "writable"})
            ):
                raise BundleError(
                    "incompatible",
                    f"Role override disagrees with the pinned slot at {node}",
                )
            seen.add(selector)
            if "writable" in slot and (
                type(slot["writable"]) is not bool
                or (
                    slot["writable"]
                    and (
                        slot["duty"] != "delivery"
                        or not WRITE_EFFECTS.intersection(declaration["effects"])
                    )
                )
            ):
                raise BundleError(
                    "incompatible", f"Writable intent is invalid at {node}"
                )
        required = {
            slot["selector"] for slot in defaults if slot["role"] != "Support Operator"
        }
        if not required <= seen or not any(
            slot["role"] in primary for slot in selected
        ):
            raise BundleError("not-established", f"Missing required role at {node}")
        # Keep binding order even if the invocation supplies its overrides out of order.
        rows = {slot["selector"]: slot for slot in selected}
        resolved[node] = [deepcopy(rows[key]) for key in pinned if key in rows]
    return resolved


def role_slot_profile(assignment, role, scope, instance=0):
    if assignment["target"]["procedure_plan"]["entrypoint"] == "epic-squad":
        return execution_profile(assignment, role, scope, instance)
    return {
        "display_role": role,
        "scope": scope,
        "instance": instance,
        "route": "native",
        "configuration": "current-coordinator",
        "requested": None,
    }


def validate_slot_profiles(assignment, slots, *, due=None):
    for slot in slots:
        if "profile" not in slot:
            continue
        profile = slot["profile"]
        instance = profile.get("instance") if isinstance(profile, dict) else None
        if (
            type(instance) is not int
            or instance < 0
            or (due is not None and (slot["role"], slot["scope"], instance) not in due)
            or profile
            != role_slot_profile(assignment, slot["role"], slot["scope"], instance)
        ):
            raise BundleError(
                "incompatible",
                "Profile override differs from the approved profile for an actual due seat",
            )


def slot_assignment(assignment, slot, profile):
    """Apply the selected duty without authorizing writes or authenticating an actor."""
    assignment["work"].update(display_role=slot["role"], assignment_scope=slot["scope"])
    assignment["target"].update(role_execution=profile, role_duty=slot["duty"])
    authority = assignment["authority"]
    for grant in ("writer_grants", "writer_grant", "commit_grants", "document_write"):
        authority.pop(grant, None)
    assignment["target"].pop("writer_scope", None)
    assignment["target"].pop("role_evidence", None)
    authority["effects"] = []
    if slot["duty"] != "delivery":
        authority["allowed"] = [
            "Scoped factual support"
            if slot["duty"] == "factual-support"
            else "Scoped read-only investigation or assessment"
        ]
        authority["excluded"].append("Product mutation")
    for effect in ("Index changes", "Native progression", "Acceptance", "Commit"):
        if effect not in authority["excluded"]:
            authority["excluded"].append(effect)


def current_role_evidence(invocation, node):
    evidence = invocation["target"].get("role_evidence", {})
    if not isinstance(evidence, dict) or not isinstance(evidence.get(node, {}), dict):
        raise BundleError("invalid-input", "Current role evidence must be an object")
    return evidence.get(node, {})


def actual_slot_instance(scoped, claim):
    """Use the accepted TASK-203 correlation on the exact current scoped brief."""
    if (
        not isinstance(claim, dict)
        or not isinstance(claim.get("expected"), dict)
        or not isinstance(claim["expected"].get("profile"), dict)
        or not isinstance(claim.get("observation"), dict)
    ):
        return None
    session = scoped["procedure"]["native"]["session"]["id"]
    scope = _work_scope(scoped)
    if not all(_known(value) for value in (*scope.values(), session)):
        return None
    brief = {
        "display_role": scoped["work"]["display_role"],
        "work_scope": scope,
        "workflow_session": session,
        "profile": scoped["target"]["role_execution"],
    }
    if not _wrapper_assignment_allowed(scoped, brief["profile"]):
        return None
    result = correlate_role_instance(
        brief,
        claim["expected"],
        claim["observation"],
        original_operation=claim.get("original_operation"),
        eligible_successor=claim.get("eligible_successor") is True,
    )
    if result["status"] == "reusable":
        return claim["observation"]
    return None


def scoped_role_instance(evidence, slot, instance):
    instances = evidence.get("instances", {})
    rows = instances.get(slot["selector"], []) if isinstance(instances, dict) else None
    if not isinstance(rows, list):
        raise BundleError(
            "invalid-input", "Role instance observations must be a list by selector"
        )
    return rows[instance] if instance < len(rows) else None


def validate_duty_evidence(scoped, evidence, claim, actor):
    duty = scoped["target"]["role_duty"]
    if duty == "investigation" and "analysis_merge" in evidence:
        merge = evidence["analysis_merge"]
        if (
            actor is None
            or not isinstance(merge, dict)
            or merge.get("small_task") is not True
            or merge.get("decision") != "approved"
            or merge.get("source") != "coordinator"
            or not _known(merge.get("reference"))
            or not _known(merge.get("reason"))
            or merge.get("work_scope") != _work_scope(scoped)
            or merge.get("delivery_handle") != actor["public_handle"]
        ):
            raise BundleError(
                "not-established",
                "Analysis merge needs an approved small-Task reason and its delivery instance",
            )
    if isinstance(claim, dict) and "specialist" in claim:
        specialist = claim["specialist"]
        if (
            duty != "verification"
            or scoped["work"]["display_role"] != "Task Operator"
            or actor is None
            or not isinstance(specialist, dict)
            or not all(
                _known(specialist.get(key))
                for key in ("trigger", "expected_output", "qualification")
            )
            or specialist.get("independent") is not True
            or specialist.get("permission") != "read-only"
            or specialist.get("selection") != "reuse"
        ):
            raise BundleError(
                "not-established",
                "Specialist reuse needs a ready qualified independent TO and a scoped output",
            )


def actor_keys(actor):
    identity = _actor_identity(actor, occupant_only=True)
    if identity is None:
        raise ValueError("Missing or invalid actual actor identity")
    keys = {
        ("public", identity["public_handle"]),
        ("runtime", identity["runtime_session"]),
    }
    if identity["route"] == "herdr":
        keys.add(_channel._herdr_key(identity, "occupant"))
    return keys


def retained_assessment_actor_keys(native, expected_route=None):
    """Read observed identity from a pinned original assessment."""
    identity = _actor_identity(native, occupant_only=True)
    if identity is None or expected_route not in (None, identity["route"]):
        raise BundleError(
            "not-established",
            "Omitted re-entry seat lacks its observed original identity",
        )
    return actor_keys(identity)


def original_author_keys(work, authors, references, *, member_reports=None):
    """Bind the original author set to its ordinary reports and observed identities."""
    if (
        not isinstance(authors, list)
        or not authors
        or not all(map(_known, authors))
        or not isinstance(references, dict)
        or references.keys() != set(authors)
        or (
            member_reports is not None
            and (
                work.get("task") is not None
                or not member_reports.keys() <= references.keys()
            )
        )
    ):
        raise BundleError(
            "not-established",
            "Independent seats need complete original author evidence",
        )

    def checked(handle, reference, member_task=None, verified_report=None):
        repository = work["repository"]
        report = (
            role_artifact(repository, reference)
            if verified_report is None
            else verified_report
        )
        issued = report.get("assignment")
        if verified_report is None and isinstance(issued, dict):
            versioned = "investigation_protocol" in issued
            if member_task is not None and (
                versioned
                or (
                    _pinned_path(issued)
                    and not all(
                        isinstance(report.get(key), dict) for key in ISSUED_FIELDS
                    )
                )
            ):
                raise BundleError(
                    "not-established",
                    "Archived investigator lacks settled original proof",
                )
            # role_artifact verifies any supplied reservation against the raw report.
            if versioned and "role_reservation" not in reference:
                raise BundleError(
                    "not-established",
                    "Versioned investigator lacks matching settled author proof",
                )
        native, original = report.get("native"), report.get("work")
        task = original.get("task") if isinstance(original, dict) else None
        if (
            report.get("schema") != "aquarium.executor-handoff/v3"
            or not isinstance(original, dict)
            or any(
                original.get(field) != work.get(field)
                for field in ("repository", "epic")
            )
            or (
                task != member_task
                if member_task is not None
                else task not in (None, work.get("task"))
            )
            or (
                member_task is not None
                and original.get("workflow_owner") != work.get("workflow_owner")
            )
            or (
                work.get("workflow_owner")
                in {"aquarium:epic-handler", "aquarium:epic-squad"}
                and original.get("workflow_owner") not in (None, work["workflow_owner"])
            )
            or not isinstance(native, dict)
            or native.get("public_handle") != handle
            or _actor_identity(native) is None
        ):
            raise BundleError(
                "not-established",
                "Original author report lacks its scoped actual identity",
            )
        return actor_keys(native)

    keys = set()
    for handle, reference in references.items():
        origins = (member_reports or {}).get(handle)
        if origins is None:
            keys.update(checked(handle, reference))
            continue
        if not any(ref == reference for _, ref, _ in origins):
            raise BundleError(
                "not-established",
                "Original author report lacks its scoped actual identity",
            )
        for task, ref, verified_report in origins:
            keys.update(checked(handle, ref, task, verified_report))
    return keys


def archived_investigator_report(report, pin, reservation, *, protocol):
    """Read the report against its selected, settled investigation reservation."""
    try:
        reference = report["assignment"]
        original = reservation["original"]
        issued = original["issued_assignment"]
        fields = {"path", "bytes", "sha256"}
        if protocol is not None:
            fields.add("investigation_protocol")
        if (
            not _pinned_path(reference)
            or reference.keys() != fields
            or investigation_reference_protocol(reference) != protocol
            or issued["reference"] != reference
            or not _published_investigation(
                reservation["assignment"], reservation["request"], reference
            )
        ):
            raise ValueError(
                "Archived report lacks the published investigation request"
            )
        return settled_role_report(report, reservation, pin=pin)
    except (KeyError, TypeError, ValueError) as error:
        raise BundleError("not-established", str(error)) from error


def validate_independent_seats(author_keys, actors, other_actors):
    """Check first-view and affected seats using actual, original identities."""
    seen = set()
    for index, actor in enumerate([*actors, *other_actors]):
        independent = index < len(actors)
        if actor is None and not independent:
            continue
        identity = _actor_identity(actor)
        if identity is None or (independent and actor_keys(identity) & author_keys):
            raise BundleError(
                "not-established", "Independent seat lacks a ready non-author instance"
            )
        keys = actor_keys(identity)
        if identity["route"] == "herdr":
            keys.add(_channel._herdr_key(identity, "location"))
        if seen & keys:
            raise BundleError(
                "not-established",
                "Current seats must have distinct actual instances",
            )
        seen.update(keys)


def _writer_fence(scoped, actor, plan, paths, selector):
    status = scoped["procedure"]["native"]
    identity = _actor_identity(actor) or {}
    return {
        "source": "coordinator",
        "decision": "approved",
        "workflow_session": status["session"]["id"],
        "revision": status["session"].get("revision"),
        "node": scoped["procedure"]["node"],
        "attempt": status["current"]["attempt"]["attempt_id"],
        "plan": plan,
        "selector": selector,
        "work_scope": _work_scope(scoped),
        "assignment_scope": scoped["work"]["assignment_scope"],
        "paths": paths,
        **{
            key: value
            for key, value in identity.items()
            if key != "route" and (key != "adapter" or "adapter" in actor)
        },
    }


def _matches_writer(grant, expected, scope, *, actor):
    paths = expected["paths"]
    identity_fields = set(_channel.ACTOR_FIELDS) | _channel.HERDR_FIELDS
    return (
        same_actor_identity(grant, expected, default_route=_channel.actor_route(actor))
        and _known(grant.get("reference"))
        and _channel.valid_plan_reference(expected["plan"])
        and scope.get("plan") == expected["plan"]
        and _known(expected["attempt"])
        and type(expected["revision"]) is int
        and isinstance(paths, list)
        and bool(paths)
        and all(_project_path(path) for path in paths)
        and len(set(paths)) == len(paths)
        and _same_fences(
            grant,
            {
                key: value
                for key, value in expected.items()
                if key not in identity_fields
            },
        )
    )


def writer_assignment(invocation, scoped, slot, declaration, evidence, actor):
    """Project only the sole matching current Coordinator grant into delivery."""
    grants = invocation["authority"].get("writer_grants", [])
    if not isinstance(grants, list) or not all(isinstance(row, dict) for row in grants):
        raise BundleError("invalid-input", "Writer grants must be an array of records")
    active = [row for row in grants if row.get("active") is True]
    if len(active) > 1:
        raise BundleError("authority-required", "More than one current Writer grant")
    if scoped["target"]["role_duty"] != "delivery":
        return
    if (
        not active
        or actor is None
        or slot.get("writable") is False
        or evidence.get("descendant") is not False
        or "Product mutation" in invocation["authority"]["excluded"]
    ):
        scoped["authority"]["allowed"] = [
            "Scoped delivery preparation without product writes"
        ]
        scoped["authority"]["excluded"].append("Product mutation")
        return
    status = scoped["procedure"]["native"]
    current = status["current"]
    node = scoped["procedure"]["node"]
    target = invocation["target"]
    scope = target.get("writer_scope", {})
    if not isinstance(scope, dict):
        scope = {}
    paths = scope.get("paths")
    plan = _channel._target_alias(target, "plan")
    grant = active[0]
    expected = _writer_fence(scoped, actor, plan, paths, slot["selector"])
    effects = [
        effect
        for effect in invocation["authority"]["effects"]
        if effect in WRITE_EFFECTS and effect in declaration["effects"]
    ]
    if (
        not effects
        or (current.get("node") or {}).get("graph_node_id") != node
        or not _matches_writer(grant, expected, scope, actor=actor)
    ):
        scoped["authority"]["allowed"] = [
            "Scoped delivery preparation without product writes"
        ]
        scoped["authority"]["excluded"].append("Product mutation")
        return
    descendants = evidence.get("modifying_descendants")
    if not _descendants_settled(descendants):
        raise BundleError(
            "authority-required", "Settle modifying descendants before granting Writer"
        )
    scoped["authority"]["effects"].extend(effects)
    scoped["authority"]["writer_grant"] = deepcopy(grant)
    scoped["target"]["writer_scope"] = deepcopy({"plan": plan, "paths": paths})


def _project_path(value):
    if not _known(value):
        return False
    path = PurePosixPath(value)
    return (
        bool(path.parts)
        and not path.is_absolute()
        and value == str(path)
        and not {"..", ".git"} & set(path.parts)
        and not any(char in value for char in ("\\", "\x00", "\r", "\n"))
    )


def _descendants_settled(descendants):
    return isinstance(descendants, list) and all(
        isinstance(row, dict)
        and _known(row.get("reference"))
        and row.get("settled") is True
        for row in descendants
    )


def _output_disposed(row):
    return (
        row.get("creator_settled") is True
        and row.get("consumers_settled") is True
        and (
            row.get("disposition") == "removed"
            or (
                row.get("disposition") == "retained"
                and all(
                    _known(row.get(key))
                    for key in ("consumer", "reason", "retention_end")
                )
            )
        )
    )


def factual_support_handoff(scoped, actor, report, *, settled_reservation=None):
    """Preserve the complete ordinary SO report and creator-owned output disposition."""
    if (
        scoped.get("role") != "executor"
        or scoped["work"]["display_role"] != "Support Operator"
        or scoped["authority"]["effects"] != []
        or "writer_grant" in scoped["authority"]
        or scoped["target"].get("active_operation", {}).get("type") != "action"
        or not isinstance(actor, dict)
        or not _known(actor.get("public_handle"))
        or not isinstance(report, dict)
        or report.get("schema") != "aquarium.executor-handoff/v3"
        or report.get("assignment") != scoped
        or report.get("work") != scoped["work"]
        or report.get("procedure") != scoped["procedure"]
        or report.get("target") != scoped["target"]
        or report.get("authority") != scoped["authority"]
        or report.get("changed_artifacts") != []
        or SUPPORT_DECISIONS & report.keys()
    ):
        raise BundleError(
            "incompatible", "Support may return scoped factual Action outputs only"
        )
    native = report.get("native")
    attributed = (
        isinstance(native, dict)
        and native.get("public_handle") == actor["public_handle"]
        and native.get("runtime_session") == actor.get("runtime_session")
    )
    profile = scoped["target"].get("role_execution", {})
    if isinstance(profile, dict) and _wrapper_profile(profile):
        if not (
            isinstance(settled_reservation, dict)
            and settled_reservation.get("channel_delivery")
            and settled_reservation.get("settlement")
        ):
            raise BundleError(
                "not-established",
                "herdr-zcode support requires a settled Channel reservation",
            )
        identity = _actor_identity(actor)
        attributed = (
            _wrapper_assignment_allowed(scoped, profile)
            and identity is not None
            and _report_matches_actor(
                native,
                identity,
                settled_reservation["original"],
                settled_reservation["request"],
            )
        )
    results = report.get("results")
    if (
        not attributed
        or not isinstance(results, list)
        or not all(
            isinstance(row, dict)
            and row.keys() == {"fact", "evidence"}
            and _known(row.get("fact"))
            and isinstance(row["evidence"], list)
            and row["evidence"]
            for row in results
        )
        or not isinstance(report.get("gaps"), list)
        or not isinstance(report.get("evidence"), list)
        or not isinstance(report.get("deliverables"), list)
        or not _known(report.get("next_owner"))
    ):
        raise BundleError(
            "not-established", "Complete attributed factual support output is required"
        )
    settlement = report.get("settlement")
    outputs = settlement.get("outputs") if isinstance(settlement, dict) else None
    if not isinstance(outputs, list):
        raise BundleError("not-established", "Support output disposition is required")
    evidence_paths = {}
    for item in report["evidence"] + [
        item for row in results for item in row["evidence"]
    ]:
        path = item.get("path") if isinstance(item, dict) else item
        if not _known(path) or (
            not isinstance(item, dict) and not path.startswith("/")
        ):
            continue
        owners = evidence_paths.setdefault(path, set())
        if isinstance(item, dict) and _known(item.get("creator")):
            owners.add(item["creator"])
    if any(len(owners) > 1 for owners in evidence_paths.values()):
        raise BundleError(
            "not-established", "Support evidence has conflicting output ownership"
        )
    creator = actor["public_handle"]
    borrowed = {
        path
        for path, owners in evidence_paths.items()
        if owners and creator not in owners
    }
    open_paths = set(evidence_paths) - borrowed
    seen = set()
    for row in outputs:
        if (
            not isinstance(row, dict)
            or not _known(row.get("path"))
            or row["path"] in seen
            or row.get("creator") != creator
            or row["path"] in borrowed
        ):
            raise BundleError(
                "not-established",
                "Support disposition needs distinct creator-owned paths",
            )
        seen.add(row["path"])
        if _output_disposed(row):
            open_paths.discard(row["path"])
        else:
            open_paths.add(row["path"])
    return {
        "status": "open" if open_paths or report["gaps"] or not results else "settled",
        "open_outputs": sorted(open_paths),
        "report": deepcopy(report),
    }


def _record(value, label):
    if not isinstance(value, dict):
        raise TypeError(f"{label} must be an object")
    return value


def _records(value, label):
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError(f"{label} must be an array of objects")
    return value


def _optional_record(container, key):
    return _record(container[key], key) if key in container else {}


def _assignment_records(assignment):
    work = _record(assignment.get("work"), "Assignment work")
    if not all(
        _known(work.get(key))
        for key in (
            "repository",
            "workflow_owner",
            "epic",
            "display_role",
            "assignment_scope",
        )
    ):
        raise ValueError("Assignment needs exact work scope")
    target = _record(assignment.get("target"), "Assignment target")
    plan = _optional_record(target, "procedure_plan")
    _optional_record(plan, "squad_phases")
    squad = _optional_record(target, "squad")
    _optional_record(squad, "correction")
    for key in ("role_execution", "writer_scope"):
        _optional_record(target, key)
    for record in (target, squad):
        for key in ("base", "candidate"):
            if record.get(key) is not None and not isinstance(record[key], str):
                raise TypeError(f"Assignment {key} must be a string")
        if record.get("plan") is not None and not _channel.valid_plan_reference(
            record["plan"]
        ):
            raise ValueError("Assignment plan needs a string or an exact file pin")
    direct, owned = target.get("plan"), squad.get("plan")
    if direct is not None and owned is not None and direct != owned:
        raise ValueError("Assignment plan aliases differ")
    authority = _record(assignment.get("authority"), "Assignment authority")
    _optional_record(authority, "writer_grant")
    for key in ("effects", "allowed", "excluded"):
        value = authority.get(key, [])
        if not isinstance(value, list) or not all(
            isinstance(item, str) for item in value
        ):
            raise TypeError(f"Assignment {key} must be an array of strings")
    _records(authority.get("writer_grants", []), "Writer grants")
    return target, authority


def _instance_records(instance):
    expected = _optional_record(instance, "expected")
    _optional_record(expected, "profile")
    observed = _optional_record(instance, "observation")
    _optional_record(observed, "operation")
    settings = _optional_record(observed, "settings")
    for key in ("applied", "observed"):
        _optional_record(settings, key)
    return observed


def _reservation_records(reservation):
    assignment = _record(reservation.get("assignment"), "Reserved assignment")
    _assignment_records(assignment)
    _optional_record(reservation, "instance")
    _optional_record(reservation, "original")
    if reservation.get("selection") is not None:
        _record(reservation["selection"], "Stored selection")
    return assignment


def _actor_identity(actor, *, default_route=None, occupant_only=False):
    route = _channel.actor_route(actor, default=default_route)
    if route is None or not all(
        _known(actor.get(key)) for key in _channel.ACTOR_FIELDS
    ):
        return None
    identity = {"route": route, **{key: actor[key] for key in _channel.ACTOR_FIELDS}}
    if route == "herdr":
        address = _channel._herdr_address(actor, occupant_only=occupant_only)
        return None if address is None else {**identity, **address}
    if any(actor.get(key) is not None for key in _channel.HERDR_FIELDS):
        return None
    return identity


def same_actor_identity(left, right, *, default_route=None):
    prior = _actor_identity(left, default_route=default_route)
    return prior is not None and prior == _actor_identity(
        right, default_route=default_route
    )


def same_role_claim(left, right):
    """Compare full claims while interpreting an omitted TUI adapter in memory."""
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False
    for field in ("expected", "observation"):
        old, new = left.get(field), right.get(field)
        profile = (
            new.get("profile")
            if isinstance(new, dict) and field == "expected"
            else None
        )
        route = profile.get("route") if isinstance(profile, dict) else None
        if not same_actor_identity(old, new, default_route=route) or {
            key: value for key, value in old.items() if key != "adapter"
        } != {key: value for key, value in new.items() if key != "adapter"}:
            return False
    return {
        key: value
        for key, value in left.items()
        if key not in ("expected", "observation")
    } == {
        key: value
        for key, value in right.items()
        if key not in ("expected", "observation")
    }


def _same_occupancy(actor, other):
    actor, other = _actor_identity(actor), _actor_identity(other)
    if actor is None or other is None:
        return True
    if actor_keys(actor) & actor_keys(other):
        return True
    return actor["route"] == other["route"] == "herdr" and _channel._herdr_key(
        actor, "location"
    ) == _channel._herdr_key(other, "location")


def _frame(status):
    status = _record(status, "Native status")
    session = _record(status.get("session"), "Session")
    current = _record(status.get("current"), "Current placement")
    node = _record(current.get("node"), "Node")
    attempt = _record(current.get("attempt"), "Attempt")
    procedure = _record(status.get("procedure"), "Procedure")
    if (
        session.get("lifecycle") != "running"
        or node.get("node_type") != "action"
        or not all(
            _known(value)
            for value in (
                session.get("id"),
                node.get("graph_node_id"),
                node.get("node_definition_id"),
                attempt.get("attempt_id"),
                *(procedure.get(key) for key in ("id", "version", "digest")),
            )
        )
        or type(session.get("revision")) is not int
        or type(attempt.get("attempt_number")) is not int
        or (
            status.get("goal_revision") is not None
            and type(status["goal_revision"]) is not int
        )
    ):
        raise ValueError("Expected a running Action with exact native identities")
    return {
        "session_id": session["id"],
        "revision": session["revision"],
        "goal_revision": status.get("goal_revision"),
        "node": node,
        "attempt": attempt,
        "procedure": procedure,
    }


def _assignment_frame(assignment):
    if assignment.get("schema") != "aquarium.assignment/v3" or assignment.get(
        "role"
    ) not in ("executor", "evaluator"):
        raise ValueError("Expected an ordinary worker assignment")
    procedure = _record(assignment.get("procedure"), "Assignment procedure")
    target = _record(assignment.get("target"), "Assignment target")
    definition = _record(target.get("active_operation"), "Assignment operation")
    frame = _frame(procedure.get("native"))
    if (
        assignment.get("checkpoint") != procedure.get("node")
        or procedure.get("node") != frame["node"]["graph_node_id"]
        or definition.get("type") != "action"
    ):
        raise ValueError("Assignment placement differs from its native frame")
    return frame


def _request_record(request):
    request = _record(request, "Original request")
    if not _known(request.get("reference")) or not _known(request.get("bytes")):
        raise ValueError("Original request needs a reference and its exact bytes")
    _optional_record(request, "fences")
    if "argv" in request and (
        not isinstance(request["argv"], list)
        or not all(isinstance(arg, str) for arg in request["argv"])
    ):
        raise TypeError("Request argv must be an array of strings")
    return request


def _same_request(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
        right, sort_keys=True, allow_nan=False
    )


def _reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON member")
    return result


def _loads(body):
    return json.loads(
        body, parse_constant=_reject_constant, object_pairs_hook=_unique_object
    )


def _same_fences(left, right):
    return all(
        key in left and type(left[key]) is type(value) and left[key] == value
        for key, value in right.items()
    )


def _batch_argv(request, repository, criteria):
    expected = ["goal", "assess-criteria"] if criteria else ["record"]
    if request["response_mode"] == "successor-observation":
        expected_flags = {"--stdin", "--with-observation"}
    elif request["response_mode"] != "plain":
        return False
    else:
        expected_flags = {"--stdin"}
    argv = request.get("argv", [])
    if (
        not argv
        or PurePosixPath(argv[0]).name != "podway"
        or not PurePosixPath(repository).is_absolute()
        or ".." in PurePosixPath(repository).parts
        or any("\x00" in word for word in argv)
    ):
        return False
    options = {}
    words = []
    args = iter(argv[1:])
    for arg in args:
        option, equal, value = arg.partition("=")
        if option in (
            "--workspace",
            "--worktree",
            "--contract-generation",
            "--timeout",
        ):
            if option in options:
                return False
            options[option] = value if equal else next(args, None)
        elif arg in {"--json", "--no-color", "--quiet"} | expected_flags:
            if arg in options or (arg in expected_flags and words != expected):
                return False
            options[arg] = True
        else:
            words.append(arg)
    if "--workspace" in options and "--worktree" in options:
        return False
    timeout = options.get("--timeout")
    if "--timeout" in options:
        duration = re.fullmatch(r"([0-9]{1,20})(ms|s|m)", timeout or "")
        if (
            not duration
            or int(duration[1]) * {"ms": 1, "s": 1000, "m": 60000}[duration[2]]
            > 3600000
        ):
            return False
    target = options.get("--workspace", options.get("--worktree"))
    return (
        words == expected
        and options.keys() >= expected_flags | {"--json"}
        and target == repository
        and options.get("--contract-generation") == "2"
    )


def _u64(value):
    return type(value) is int and 0 <= value < 2**64


def _uuid(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value
    except ValueError:
        return False


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value)


def _wire_text(value, limit, *, nonblank=True):
    return (
        isinstance(value, str)
        and len(value) <= limit
        and (not nonblank or bool(value.strip()))
    )


def _batch_request(request, context, frame, templates, repository):
    criteria = request["command"] == "goal.assess_criteria"
    if not _batch_argv(request, repository, criteria):
        return False
    try:
        if (
            len(request["bytes"].encode("utf-8")) > 1048576
            or len(request["idempotency_key"].encode("utf-8")) > 256
        ):
            return False
        payload = _loads(request["bytes"])
        # The CLI's JSON decoder rejects lone surrogates even in escaped values.
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError):
        return False
    if not isinstance(payload, dict):
        return False

    workspaces = [
        template.get("preconditions", {}).get("workspace_uuid")
        for template in templates
        if "workspace_uuid" in template.get("preconditions", {})
    ]
    workspace = _optional_record(context, "workspace")
    if workspace:
        workspaces.append(workspace.get("uuid"))
    if not workspaces or not all(
        _uuid(value) and value == workspaces[0] for value in workspaces
    ):
        return False
    identity = {
        "workspace_uuid": workspaces[0],
        "session_id": frame["session_id"],
        "session_revision": frame["revision"],
        "attempt_id": frame["attempt"]["attempt_id"],
    }
    if not (
        _uuid(identity["session_id"])
        and _uuid(identity["attempt_id"])
        and _u64(identity["session_revision"])
    ):
        return False
    if criteria:
        identity["goal_revision"] = frame["goal_revision"]
        if not _u64(identity["goal_revision"]) or not identity["goal_revision"]:
            return False
    fences = request["fences"]
    native = {**identity, "idempotency_key": request["idempotency_key"]}
    if not _same_fences(fences, identity) or not _same_fences(payload, native):
        return False

    if criteria:
        if fences.keys() != identity.keys() or payload.keys() - native.keys() - {
            "schema",
            "assessments",
            "actor",
        }:
            return False
        return _criterion_batch(payload, context, identity, templates)
    if payload.get(
        "schema"
    ) != "podway.item-record-many-input/v1" or payload.keys() != native.keys() | {
        "schema",
        "operations",
    }:
        return False
    operations = payload.get("operations")
    if not isinstance(operations, list) or not 1 <= len(operations) <= 128:
        return False
    if fences.keys() != identity.keys() and (
        fences.keys() - identity.keys() != {"item_revision"}
        or not _u64(fences["item_revision"])
        or not any(_literal_record(row, fences, operations) for row in templates)
    ):
        return False
    return _item_batch(operations, context)


def _literal_record(template, fences, operations):
    if (
        template.get("command") != "item.record_many"
        or template.get("argv") != ["podway", "record", "--stdin"]
        or not _same_fences(template.get("preconditions", {}), fences)
        or not isinstance(template.get("stdin_template"), str)
    ):
        return False
    try:
        example = _loads(template["stdin_template"])
        (anchor,) = example["operations"]
        spec = anchor["record"]
        item = anchor["item_id"]
        if (
            example.get("schema") != "podway.item-record-many-input/v1"
            or not _same_fences(
                example,
                {key: value for key, value in fences.items() if key != "item_revision"},
            )
            or not _same_fences(
                anchor, {"expected_item_revision": fences["item_revision"]}
            )
            or spec["type"] != "check_result"
            or not _digest(spec["operation_digest"])
            or not _known(spec["operation_id"])
        ):
            return False
        expected = {
            key: spec[key] for key in ("type", "operation_id", "operation_digest")
        }
    except (KeyError, TypeError, ValueError, RecursionError):
        return False
    return any(
        isinstance(operation, dict)
        and operation.get("item_id") == item
        and _same_fences(operation, {"expected_item_revision": fences["item_revision"]})
        and isinstance(operation.get("record"), dict)
        and _same_fences(operation["record"], expected)
        for operation in operations
    )


def _item_batch(operations, context):
    active_items = _records(context.get("active_items", []), "Active items")
    items = {
        row["item_id"]: row
        for row in active_items
        if _known(row.get("item_id")) and _u64(row.get("revision"))
    }
    if len(items) != len(active_items):
        return False
    seen = set()
    for operation in operations:
        if not isinstance(operation, dict) or not _known(operation.get("item_id")):
            return False
        item_id = operation["item_id"]
        item = items.get(item_id)
        fields = {"item_id", "expected_item_revision"}
        if (
            item is None
            or item_id in seen
            or not _same_fences(operation, {"expected_item_revision": item["revision"]})
            or item.get("type")
            not in (
                "confirm",
                "text",
                "choice",
                "integer",
                "list",
                "artifact",
                "check_result",
            )
        ):
            return False
        if operation.keys() == fields | {"clear"}:
            if operation["clear"] is not True:
                return False
        elif operation.keys() != fields | {"record"} or not _item_value(
            operation["record"], item["type"]
        ):
            return False
        elif item["type"] == "choice":
            constraints = _optional_record(item, "constraints")
            choices = constraints.get("choices")
            if (
                not isinstance(choices, list)
                or not all(_known(choice) for choice in choices)
                or not _same_fences(
                    constraints,
                    {"choices_truncated": False, "choices_total": len(choices)},
                )
                or operation["record"]["value"] not in choices
            ):
                return False
        elif item["type"] == "check_result":
            constraints = _optional_record(item, "constraints")
            if not _same_fences(
                operation["record"],
                {
                    key: constraints[key]
                    for key in ("operation_id", "operation_digest")
                    if key in constraints
                },
            ):
                return False
        seen.add(item_id)
    return True


def _item_value(record, kind):
    if not isinstance(record, dict) or record.get("type") != kind:
        return False
    if kind == "artifact":
        media = record.get("media_type")
        token = r"[a-z0-9][a-z0-9!#$&^_.+\-]*"
        if "media_type" in record and (
            not _wire_text(media, 255) or not re.fullmatch(f"{token}/{token}", media)
        ):
            return False
        if record.keys() - {"media_type"} == {"type", "path"}:
            path = record["path"]
            return (
                _wire_text(path, 4000, nonblank=False)
                and not re.match(r"[A-Za-z]:", path)
                and not {"", ".", ".."} & set(path.split("/"))
                and not any(char in path for char in ("\\", "\x00"))
            )
        return (
            record.keys() == {"type", "reference", "digest", "size_bytes", "media_type"}
            and _wire_text(record["reference"], 4000)
            and "\x00" not in record["reference"]
            and _digest(record["digest"])
            and _u64(record["size_bytes"])
        )
    if kind == "check_result":
        return _check_record(record)
    if record.keys() != {"type", "value"}:
        return False
    value = record["value"]
    if kind == "confirm":
        return type(value) is bool
    if kind == "integer":
        return type(value) is int and -(2**63) <= value < 2**63
    if kind == "list":
        return (
            isinstance(value, list)
            and len(value) <= 1000
            and all(
                _wire_text(entry, 8192, nonblank=False) and entry != ""
                for entry in value
            )
        )
    return _wire_text(value, 65536 if kind == "text" else 120, nonblank=False) and (
        kind == "text" or value != ""
    )


def _check_record(record):
    basis, executor = record.get("input_basis"), record.get("executor")
    return (
        record.keys()
        == {
            "type",
            "operation_id",
            "operation_digest",
            "input_basis",
            "executor",
            "outcome",
            "summary",
            "output_digest",
        }
        and _known(record["operation_id"])
        and _digest(record["operation_digest"])
        and isinstance(basis, dict)
        and basis.keys() == {"descriptor", "digest"}
        and _wire_text(basis["descriptor"], 512)
        and _digest(basis["digest"])
        and isinstance(executor, dict)
        and executor.keys() == {"name", "version"}
        and _wire_text(executor["name"], 128)
        and _wire_text(executor["version"], 64)
        and record["outcome"] in ("pass", "fail", "inconclusive")
        and _wire_text(record["summary"], 2000)
        and _digest(record["output_digest"])
    )


def _criterion_batch(payload, context, identity, templates):
    if payload.get("schema") != "podway.criterion-assessment-many-input/v1" or not any(
        row.get("command") == "goal.assess_criterion"
        and _same_fences(row.get("preconditions", {}), identity)
        for row in templates
    ):
        return False
    if "actor" in payload and not _wire_text(payload["actor"], 256):
        return False
    guidance = context.get("guidance") or {}
    goal = _optional_record(guidance, "goal")
    if "revision" in goal and not _same_fences(
        goal, {"revision": identity["goal_revision"]}
    ):
        return False
    due = {
        row["criterion_id"]
        for row in _records(goal.get("criteria", []), "Goal criteria")
        if _known(row.get("criterion_id")) and row.get("status") == "unassessed"
    }
    rows = payload.get("assessments")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 16:
        return False
    seen = set()
    mode = goal.get("assessment_mode")
    for row in rows:
        if not isinstance(row, dict) or not _known(row.get("criterion_id")):
            return False
        criterion = row["criterion_id"]
        status = row.get("status")
        if (
            criterion not in due
            or criterion in seen
            or row.keys() - {"criterion_id", "status", "reason", "evidence", "items"}
            or status not in ("satisfied", "unsatisfied", "not_applicable")
            or not _wire_text(row.get("reason"), 2000)
            or not _criterion_citations(row, guidance, context)
        ):
            return False
        entry_mode = "applicability" if status == "not_applicable" else "assessment"
        if mode is not None and mode != entry_mode:
            return False
        mode = entry_mode
        seen.add(criterion)
    return True


def _criterion_citations(row, guidance, context):
    evidence, items = row.get("evidence", []), row.get("items", [])
    if (
        not all(
            isinstance(values, list)
            and all(map(_known, values))
            and len(set(values)) == len(values)
            for values in (evidence, items)
        )
        or len(evidence) + len(items) > 4
    ):
        return False
    if row["status"] == "not_applicable":
        return not (evidence or items)
    return (
        not evidence
        or set(evidence)
        <= {
            reference.get("source_graph_node_id")
            for reference in _records(guidance.get("references", []), "Goal references")
            if reference.get("state") == "resolved"
        }
    ) and (
        not items
        or set(items)
        <= {
            item.get("item_id")
            for item in _records(context.get("active_items", []), "Active items")
            if item.get("value") is not None
        }
    )


def _fenced_request(request, context, frame, repository):
    native_fields = {"command", "idempotency_key", "fences", "response_mode"}
    if not request.keys() & native_fields:
        return True
    fences = request.get("fences")
    if (
        not isinstance(fences, dict)
        or not fences
        or not all(
            _known(request.get(key))
            for key in ("command", "idempotency_key", "response_mode")
        )
    ):
        return False
    expected = {
        "session_id": frame["session_id"],
        "session_revision": frame["revision"],
        "attempt_id": frame["attempt"]["attempt_id"],
        "goal_revision": frame["goal_revision"],
    }
    if any(
        key in fences and (type(fences[key]) is not type(value) or fences[key] != value)
        for key, value in expected.items()
    ):
        return False
    templates = _records(context.get("mutation_templates", []), "Mutation templates")
    if request["command"] in ("item.record_many", "goal.assess_criteria"):
        return _batch_request(request, context, frame, templates, repository)
    return any(
        row.get("command") == request["command"]
        and row.get("preconditions") == fences
        and all(type(fences[key]) is type(row["preconditions"][key]) for key in fences)
        for row in templates
    )


def _worker_is_current(assignment, context, frame, retained_grant):
    if context.get("observation_basis") not in ("fresh-observe", "first-success"):
        return False
    if _frame(context.get("procedure")) != frame:
        return False
    guidance = context.get("guidance")
    if guidance is not None and (
        not isinstance(guidance, dict)
        or not _same_fences(guidance, {"revision": frame["revision"]})
        or guidance.get("node") != frame["node"]
        or guidance.get("attempt") != frame["attempt"]
        or guidance.get("procedure_digest") != frame["procedure"]["digest"]
    ):
        return False
    dispatches = _records(context.get("dispatches", []), "Current dispatches")
    dispatch = context.get("dispatch")
    if dispatch is not None:
        dispatches = [_record(dispatch, "Current dispatch"), *dispatches]
    if _retained_writer(assignment):
        return any(
            _retained_writer_dispatch(assignment, row, retained_grant)
            for row in dispatches
        )
    return any(_same_issued_assignment(row, assignment) for row in dispatches)


def _retained_writer(assignment):
    return (
        assignment.get("role") == "executor"
        and assignment.get("checkpoint")
        in ("deliver-work", "local-correction", "affected-correction")
        and assignment.get("work", {}).get("display_role") == "Task Operator"
        and assignment["work"].get("assignment_scope") == assignment["checkpoint"]
        and "role_duty" not in assignment["target"]
        and "writer_scope" in assignment["target"]
        and "writer_grant" not in assignment["authority"]
        and bool(WRITE_EFFECTS.intersection(assignment["authority"].get("effects", [])))
    )


def _retained_writer_dispatch(assignment, dispatch, grant):
    if dispatch == assignment:
        return True
    target = _record(dispatch.get("target"), "Dispatch target")
    if (
        not grant
        or not {"authority", "scope"} <= grant.keys()
        or "writer_scope" in target
    ):
        return False
    authority = _record(dispatch.get("authority"), "Dispatch authority")
    issued = grant["authority"]
    return assignment == {
        **dispatch,
        "target": {**target, "writer_scope": grant["scope"]},
        "authority": {
            **authority,
            "allowed": issued.get("allowed"),
            "excluded": issued.get("excluded"),
        },
    }


def _is_writer(assignment):
    return "writer_grant" in assignment.get("authority", {}) or _retained_writer(
        assignment
    )


def _writer_before(assignment, scope):
    """Use the correction's separately selected source candidate."""
    if assignment["checkpoint"] not in ("local-correction", "affected-correction"):
        return {} if "before" not in scope else None
    before = _channel._target_alias(assignment["target"], "candidate")
    if not _known(before) or scope.get("before") != before:
        return None
    return {"before": before}


def _writer_is_current(assignment, active, revoked, actor):
    authority, target = assignment["authority"], assignment["target"]
    grant = authority.get("writer_grant")
    scope = target.get("writer_scope")
    before = {}
    if _retained_writer(assignment):
        if len(active) != 1:
            return False
        grant = active[0]
        if (
            grant.get("authority") != authority
            or grant.get("scope") != scope
            or not authority.get("allowed")
            or authority.get("writer_grants")
        ):
            return False
        selector = assignment["checkpoint"]
        before = _writer_before(assignment, scope)
    elif grant is None and scope is None:
        return not authority.get("writer_grants") and not (
            target.get("role_duty") == "delivery"
            and WRITE_EFFECTS.intersection(authority.get("effects", []))
        )
    else:
        if (
            target.get("role_duty") != "delivery"
            or (active and active != [grant])
            or not isinstance(scope, dict)
            or scope.keys() != {"plan", "paths"}
        ):
            return False
        selector = grant.get("selector") if isinstance(grant, dict) else None
    if (
        not isinstance(grant, dict)
        or not isinstance(scope, dict)
        or before is None
        or grant.get("active") is not True
        or any(grant.get("reference") == row.get("reference") for row in revoked)
        or grant.get("descendant") is True
        or assignment["role"] != "executor"
        or not _known(selector)
        or not WRITE_EFFECTS.intersection(authority.get("effects", []))
        or "Product mutation" in authority.get("excluded", [])
    ):
        return False
    expected = _writer_fence(
        assignment,
        actor,
        _channel._target_alias(target, "plan"),
        scope.get("paths"),
        selector,
    )
    return _matches_writer(grant, {**expected, **before}, scope, actor=actor)


def _channel_delivery(assignment, context, actor):
    invocation = context.get("channel_invocation")
    delivery = context.get("channel_delivery")
    if invocation is None and "channel_delivery" not in context:
        return None, None
    if not isinstance(invocation, dict) or invocation.get("contract") not in (
        "channel",
        "retained",
    ):
        return None, "channel-invocation-unverified"
    if invocation["contract"] == "retained" or actor["route"] != "herdr":
        return (
            None,
            "channel-delivery-inapplicable" if "channel_delivery" in context else None,
        )
    if not isinstance(delivery, dict):
        return None, "channel-delivery-required"
    channel = delivery.get("channel")
    handle = delivery.get("handle")
    try:
        state = _channel._context(invocation, channel, None)
        if (
            channel is None
            or channel["state"] != "open"
            or invocation["disposition"] != "active"
            or not _channel._channel_scope(state)
            or _channel.correlate_sender(
                channel=channel,
                reservation={
                    "instance": actor,
                    "assignment": assignment,
                    "channel_delivery": delivery,
                },
                receipt={"channel_id": channel["id"], "from": handle, "seq": 1},
            )["status"]
            != "matched"
        ):
            return None, "channel-delivery-unverified"
        binding = {
            "invocation_id": invocation["id"],
            "channel_id": channel["id"],
            "installation": channel["installation"],
            "actor": channel["actor"],
            "from": handle,
        }
        if "linked_review" in delivery:
            binding["linked_review"] = delivery["linked_review"]
        return binding, None
    except (KeyError, TypeError, ValueError):
        return None, "channel-delivery-unverified"


def reserve(assignment, context, instance, request, *, repository=None):
    """Compare a current dispatch with caller-owned pending operations."""
    assignment = _record(assignment, "Assignment")
    context = _record(context, "Execution context")
    if repository is None:
        repository = context.get("repository")
    instance = _record(instance, "Instance claim")
    request = _request_record(request)
    pending = _records(context.get("pending_operations"), "Pending operations")
    _records(context.get("dispatches", []), "Current dispatches")
    if context.get("dispatch") is not None:
        _record(context["dispatch"], "Current dispatch")
    if context.get("guidance") is not None:
        _record(context["guidance"], "Current guidance")
    authority_context = _optional_record(context, "authority")
    grants = _records(authority_context.get("writer_grants", []), "Writer grants")
    active_grants = [row for row in grants if row.get("active") is True]
    revoked_grants = [row for row in grants if row.get("active") is False]
    for grant in active_grants:
        _optional_record(grant, "authority")
        _optional_record(grant, "scope")
    for row in _records(context.get("mutation_templates", []), "Mutation templates"):
        _optional_record(row, "preconditions")

    def held(reason):
        return deepcopy(
            {"status": "held", "reason": reason, "pending_operations": pending}
        )

    if not pending and context.get("status") != "dispatch-ready":
        return held("worker-assignment-unavailable")

    frame = _assignment_frame(assignment)
    target, authority = _assignment_records(assignment)
    observed = _instance_records(instance)
    actor = _actor_identity(observed)
    if actor is None:
        return held("actual-instance-unavailable")
    if not _wrapper_assignment_allowed(assignment, target.get("role_execution")):
        return held("support-operator-profile-unverified")
    if _channel._assigned_target(assignment) is None:
        return held("assignment-target-unverified")
    native = _optional_record(assignment, "native")
    if not _matches_actor_fields(native, actor, allow_placeholders=True):
        return held("actual-instance-unverified")
    writer = authority.get("writer_grant") is not None or "writer_scope" in target
    duplicate = None
    another_writer = False
    for previous in pending:
        prior_actor = _actor_identity(_optional_record(previous, "instance"))
        prior_request = previous.get("request")
        if "request" in previous:
            _request_record(prior_request)
        prior_assignment = _optional_record(previous, "assignment")
        if prior_assignment:
            _assignment_records(prior_assignment)
        if (
            prior_actor is None
            or not isinstance(prior_request, dict)
            or not prior_assignment
        ):
            return held("pending-operation-unresolved")
        if (
            _same_occupancy(actor, prior_actor)
            or prior_request.get("reference") == request["reference"]
            or (
                "idempotency_key" in request
                and prior_request.get("idempotency_key") == request["idempotency_key"]
            )
        ):
            if (
                actor == prior_actor
                and previous.get("assignment") == assignment
                and _same_request(prior_request, request)
            ):
                if duplicate is not None:
                    return held("conflicting-pending-operation")
                duplicate = previous
            else:
                return held("conflicting-pending-operation")
        elif writer and _is_writer(prior_assignment):
            another_writer = True

    if another_writer:
        return held("unsettled-writer")
    if duplicate is not None:
        if not _channel.linked_review_matches(
            assignment, duplicate.get("channel_delivery", {})
        ):
            return held("linked-review-mismatch")
        if "channel_delivery" in context and (
            actor["route"] != "herdr"
            or not isinstance(context.get("channel_invocation"), dict)
            or context["channel_invocation"].get("contract") != "channel"
        ):
            return held("channel-delivery-inapplicable")
        checked_plan = _checked_plan_repository(
            assignment,
            repository if repository is not None else duplicate.get("repository"),
        )
        if checked_plan is None:
            return held("approved-plan-unverified")
        return deepcopy(
            {"status": "recover-original", "reservation": {**duplicate, **checked_plan}}
        )

    plan_owner = target.get("procedure_plan", {}).get("entrypoint")
    packaged_squad = claims_epic_package(assignment, entrypoint="epic-squad") or (
        plan_owner == "epic-squad" and claims_epic_package(assignment)
    )
    if packaged_squad and (
        plan_owner != "epic-squad" or epic_assignment_binding(assignment) is None
    ):
        return held("packaged-assignment-unverified")
    if actor["route"] == "herdr" and packaged_squad:
        native_context = context.get("native") or {}
        if native_context.get("squad_channel_pending") is not None:
            return held("channel-operation-unsettled")
        invocation = context.get("channel_invocation")
        if invocation is None:
            return held("channel-invocation-required")
        if not isinstance(invocation, dict) or invocation.get("contract") != "channel":
            return held("channel-invocation-unverified")
        carrier = native_context.get("squad_channel")
        channel = carrier.get("channel") if isinstance(carrier, dict) else None
        if not isinstance(channel, dict):
            return held("channel-delivery-required")
        if carrier.get("invocation") != context["channel_invocation"]:
            return held("channel-invocation-unverified")
        delivery = context.get("channel_delivery")
        if delivery is None:
            expected_role = _channel.assignment_participant_role(assignment)
            participants = channel.get("participants")
            if not isinstance(participants, dict):
                return held("channel-delivery-unverified")
            handles = [
                handle
                for handle, participant in participants.items()
                if isinstance(participant, dict)
                and same_actor_identity(
                    _channel._runtime_actor(participant.get("runtime")), actor
                )
                and participant.get("role") == expected_role
                and participant.get("status") == "active"
            ]
            if len(handles) != 1:
                return held("channel-delivery-required")
            context = {
                **context,
                "channel_delivery": {"channel": channel, "handle": handles[0]},
            }
        elif not isinstance(delivery, dict) or delivery.get("channel") != channel:
            return held("channel-delivery-unverified")
    channel_delivery, refusal = _channel_delivery(assignment, context, actor)
    if refusal is not None:
        return held(refusal)
    if channel_delivery is None and not _channel.linked_review_matches(assignment, {}):
        return held("linked-review-mismatch")
    retained_grant = (
        active_grants[0]
        if _retained_writer(assignment) and len(active_grants) == 1
        else None
    )
    if context.get("status") != "dispatch-ready" or not _worker_is_current(
        assignment, context, frame, retained_grant
    ):
        return held("current-worker-assignment-unverified")
    if not _fenced_request(request, context, frame, assignment["work"]["repository"]):
        return held("request-fence-unverified")
    if observed.get("initialization_settled") is not True:
        return held("initialization-unsettled")
    if observed.get("ready") is not True or not isinstance(
        observed.get("settings"), dict
    ):
        return held("instance-not-ready")
    if not _terminal_operation(observed.get("operation")):
        return held("actual-instance-unverified")
    profile = target.get("role_execution")
    if not isinstance(profile, dict) or profile.get("route") != actor["route"]:
        return held("actual-instance-unverified")
    if actual_slot_instance(assignment, instance) is None:
        return held("actual-instance-unverified")

    if (
        _channel._assessment_scope(assignment)
        or context.get("role") == "evaluator"
        or target.get("role_duty") == "verification"
    ):
        authors = context.get("original_authors")
        if authors is None:
            return held("original-authors-unverified")
        found = {}
        for author in _records(authors, "Original authors"):
            identity = _actor_identity(author)
            if identity is None:
                return held("original-authors-unverified")
            handle = identity["public_handle"]
            if found.setdefault(handle, identity) != identity:
                return held("original-authors-unverified")
            if actor_keys(identity) & actor_keys(actor):
                return held("author-is-not-independent")
        declared = _declared_authors(target)
        if not found or (declared is not None and found.keys() != declared):
            return held("original-authors-unverified")

    if not _writer_is_current(assignment, active_grants, revoked_grants, actor):
        return held("writer-authority-unverified")
    checked_plan = _checked_plan_repository(assignment, repository)
    if checked_plan is None:
        return held("approved-plan-unverified")
    return deepcopy(
        {
            "status": "reserved",
            "reservation": {
                "assignment": assignment,
                "instance": {
                    key: value
                    for key, value in actor.items()
                    if key != "adapter" or "adapter" in observed
                },
                "request": request,
                **checked_plan,
                **({"channel_delivery": channel_delivery} if channel_delivery else {}),
            },
        }
    )


def _declared_authors(target):
    top, owned = target.get("authors"), target.get("squad", {}).get("authors")
    sets = []
    for value in (top, owned):
        if value is not None:
            if not isinstance(value, list) or not all(map(_known, value)):
                raise TypeError("Declared authors must be an array of handles")
            sets.append(set(value))
    if len(sets) == 2 and sets[0] != sets[1]:
        return set()
    return sets[0] if sets else None


def _terminal_operation(operation):
    return (
        isinstance(operation, dict)
        and operation.get("settled") is True
        and operation.get("status", "settled") in ("settled", "completed", "failed")
    )


def _byte_identity(reference, body):
    raw = body.encode("utf-8")
    return (
        type(reference.get("bytes")) is int
        and reference["bytes"] == len(raw)
        and reference.get("sha256") == "sha256:" + sha256(raw).hexdigest()
    )


def _selected_original(original, selection, assignment, actor, frame):
    if selection is None:
        return original.get("mode") == "body" and not {
            "source",
            "artifact",
            "consumer",
        }.intersection(original)
    fields = {"source", "artifact", "consumer", "mode"}
    if selection.keys() != fields or any(
        original.get(key) != selection[key] for key in fields
    ):
        return False
    source, artifact, consumer = (
        selection[key] for key in ("source", "artifact", "consumer")
    )
    if not all(isinstance(row, dict) for row in (source, artifact, consumer)):
        return False
    return (
        source.get("session_id") == frame["session_id"]
        and source.get("placement") == frame["node"]["graph_node_id"]
        and source.get("attempt_id") == frame["attempt"]["attempt_id"]
        and _known(source.get("item_id"))
        and _known(source.get("value_digest"))
        and source.get("producer") == actor["public_handle"]
        and source.get("work")
        == {
            key: assignment["work"].get(key)
            for key in ("repository", "workflow_owner", "epic", "task")
        }
        and source.get("target") == _channel._assigned_target(assignment)
        and source.get("scope") == assignment["work"]["assignment_scope"]
        and all(
            _known(consumer.get(key))
            for key in ("session_id", "placement", "attempt_id", "scope")
        )
        and _known(artifact.get("path"))
        and artifact.get("media_type") == original.get("media_type")
        and _byte_identity(artifact, original["body"])
    )


def _checked_plan_repository(assignment, repository):
    """Verify a file-backed plan and carry its repository into intake."""
    plan = _channel.selected_plan_reference(assignment["target"])
    if not isinstance(plan, dict):
        return {}
    if repository is None:
        return None
    try:
        root = Path(repository).resolve(strict=True)
        if not Path(repository).is_absolute() or root != Path(
            assignment["work"]["repository"]
        ).resolve(strict=True):
            return None
        key = _output_key(root, plan["path"])
        if key is None or key[0] != "repository" or key[1] == ".git":
            return None
        *directories, name = key[1:]
        with ExitStack() as stack:
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
            parent = os.open(root, flags)
            stack.callback(os.close, parent)
            for directory in directories:
                parent = os.open(directory, flags, dir_fd=parent)
                stack.callback(os.close, parent)
            fd = os.open(
                name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent
            )
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size != plan["bytes"]:
                    return None
                if (
                    "sha256:" + file_digest(stream, "sha256").hexdigest()
                    != plan["sha256"]
                ):
                    return None
    except (OSError, RuntimeError, TypeError, ValueError):
        return None
    return {"repository": str(root)}


def _same_issued_assignment(reported, assignment):
    if reported != assignment:
        return False
    plan = _channel.selected_plan_reference(assignment["target"])
    return (
        not isinstance(plan, dict)
        or _channel.selected_plan_reference(reported["target"]) == plan
    )


def _matches_issued_assignment(reported, assignment, captured):
    if _same_issued_assignment(reported, assignment):
        return True
    if not isinstance(captured, dict):
        return False
    body, reference = captured.get("body"), captured.get("reference")
    return (
        isinstance(reference, dict)
        and reported == reference
        and isinstance(body, str)
        and _byte_identity(reference, body)
        and _same_issued_assignment(_loads(body), assignment)
    )


ISSUED_FIELDS = ("work", "target", "procedure", "authority")
INVESTIGATION_REFERENCE_PROTOCOL = "aquarium.task-investigation-reference/v1"


def investigation_reference_protocol(reference):
    if not isinstance(reference, dict) or "investigation_protocol" not in reference:
        return None
    if (
        reference["investigation_protocol"] != INVESTIGATION_REFERENCE_PROTOCOL
        or not _pinned_path(reference)
        or reference.keys() != {"path", "bytes", "sha256", "investigation_protocol"}
    ):
        raise ValueError("Invalid issued investigation reference protocol")
    return INVESTIGATION_REFERENCE_PROTOCOL


def _compact_investigation(assignment):
    work, target, authority = (
        assignment["work"],
        assignment["target"],
        assignment["authority"],
    )
    plan = target.get("procedure_plan", {})
    entrypoint = plan.get("entrypoint")
    return (
        assignment["role"] == "executor"
        and assignment["checkpoint"]
        == assignment["procedure"]["node"]
        == "task-investigate"
        and work.get("workflow_owner") == f"aquarium:{entrypoint}"
        and work.get("display_role") == "Task Operator"
        and work.get("assignment_scope") == "task-investigation"
        and entrypoint in {"epic-handler", "epic-squad"}
        and plan.get("family") == "goal"
        and target.get("role_execution", {}).get("route")
        in ({"native", "herdr"} if entrypoint == "epic-squad" else {"native"})
        and target.get("role_duty") == "investigation"
        and (
            entrypoint == "epic-handler"
            or epic_assignment_binding(assignment) is not None
        )
        and authority.get("effects") == []
        and "writer_grant" not in authority
        and "writer_scope" not in target
    )


def native_role_report_instructions(assignment):
    if not _compact_investigation(assignment):
        return ""
    return (
        "Return one complete aquarium.executor-handoff/v3 JSON body. Preserve your actual "
        "producer identity, original operation and readable evidence. If the published request "
        "includes an issued assignment reference, use it unchanged. You may then omit work, "
        "target, procedure and authority. Any of those fields you include must match the "
        "issued value exactly. Use the full inline assignment and required fields only "
        "when the original request was issued without an assignment reference. If the "
        "published reference is missing from your evidence, report the gap. "
        "Return deliverables, changed_artifacts, gaps and results as arrays, a settlement "
        "object and the actual next_owner. Leave changed_artifacts empty. Leave outputs "
        "empty when no files were created; report any file actually created in outputs "
        "with path and your own creator (public handle) for corroborated disposition at "
        "settlement. Give each result a nonblank fact or a nonblank outcome and reason. "
        "Cite pre-existing sources in top-level evidence and results[].evidence as "
        "readable strings without a leading '/' or citation-only objects with reference or "
        "id and no path key. Do not use path objects or leading-'/' paths for pre-existing "
        "inputs because they declare outputs requiring creator provenance and settlement. "
        "Record verified byte or SHA-256 facts in results[].fact. Keep original gaps and "
        "negative evidence."
    )


def _issued_request_header(operation, reference):
    return {"operation": operation, "issued_assignment": reference}


def prepare_role_dispatch(assignment, operation, issued_assignment, *, scoped=None):
    """Render an investigation request from the exact issued assignment bytes."""
    if scoped is not None:
        return prepare_scoped_role_dispatch(
            scoped, assignment, operation, issued_assignment
        )
    assignment = _record(assignment, "Assignment")
    _assignment_records(assignment)
    _assignment_frame(assignment)
    instructions = native_role_report_instructions(assignment)
    if not instructions or not _known(operation):
        raise ValueError("Expected the packaged investigation assignment and operation")
    original = _record(issued_assignment, "Frozen issued assignment")
    reference = _record(original.get("reference"), "Issued assignment reference")
    if (
        original.keys() != {"reference", "body"}
        or reference.keys() != {"path", "bytes", "sha256"}
        or not _pinned_path(reference)
        or not _matches_issued_assignment(reference, assignment, original)
    ):
        raise ValueError("Frozen issued assignment differs from the current dispatch")
    try:
        from adaptive_bundles import read_regular
    except ModuleNotFoundError as error:
        raise ValueError(
            "Run prepare-role-dispatch with the Aquarium Python runner"
        ) from error
    raw = read_regular(Path(assignment["work"]["repository"]), Path(reference["path"]))
    if raw != original["body"].encode("utf-8"):
        raise ValueError("Issued assignment file differs from the captured bytes")

    reference = {
        **reference,
        "investigation_protocol": INVESTIGATION_REFERENCE_PROTOCOL,
    }
    header = _issued_request_header(operation, reference)
    text = (
        json.dumps(header, ensure_ascii=False, allow_nan=False, sort_keys=True)
        + "\nRead the issued assignment at that reference. Verify its byte count and SHA-256 "
        "before work. Follow the exact assigned scope and report unreadable inputs.\n"
        + instructions
        + "\n"
    )
    return {
        "request": {"reference": operation, "bytes": text},
        "issued_assignment": {**original, "reference": reference},
    }


def prepare_scoped_role_dispatch(scoped, assignment, operation, issued_assignment):
    """Bind the real existing dispatch entry point to the live v3 role and Writer gate."""
    from adaptive_admission import NativeClient
    from adaptive_bundles import read_regular
    from adaptive_definitions import canonical_json
    from adaptive_execution import (
        SCOPED_EFFECT_ACTIONS,
        scoped_execution_context,
        scoped_owner_preflight,
        scoped_role_dispatch,
        scoped_runtime_packet,
        scoped_store_lock,
        scoped_writer_authority,
    )
    from adaptive_native_runtime import checked_observation, closed, require

    request = closed(scoped, "repository roots entrypoint qualification podway")
    repository = Path(request["repository"]).resolve(strict=True)
    qualification = request["qualification"]
    client = NativeClient(repository, request["podway"], generation=3)
    view = scoped_execution_context(
        repository,
        roots=request["roots"],
        entrypoint=request["entrypoint"],
        qualification=qualification,
        client=client,
    )
    _, packet = scoped_runtime_packet(
        repository, request["entrypoint"], qualification, request["roots"]
    )
    expected = view.get("expected") or {}
    require(
        view.get("operation") is not None and expected.get("cursor") is not None,
        "Scoped role dispatch needs a live qualified Action",
    )
    cursor, workspace = expected["cursor"], expected["workspace_uuid"]
    with scoped_store_lock(repository, workspace):
        native = checked_observation(
            client.observe(
                if_workspace_uuid=workspace, if_session_id=cursor["session"]
            ),
            workspace,
            cursor["session"],
        )
        require(
            native["cursor"] == cursor,
            "Role dispatch cursor is stale",
            "stale-observation",
        )
        verified = scoped_role_dispatch(native, packet, view["operation"], operation)
        attempt = cursor["attempt"]
        effect = (
            SCOPED_EFFECT_ACTIONS.get(attempt["node"])
            if attempt["scope"] == {"kind": "base"}
            else None
        )
        if effect and scoped_writer_authority({"assignment": verified["assignment"]}):
            grant = (packet.get("_retained_effect_grants") or {}).get(
                verified["frame"].get("owner_effect_grant")
            )
            require(
                isinstance(grant, dict),
                "No current pre-write grant for the Base effect owner",
                "authority-required",
            )
            scoped_owner_preflight(
                client, native, packet, grant, kind=grant["kind"], expected=cursor
            )
    original = closed(issued_assignment, "reference body")
    reference = closed(original["reference"], "path bytes sha256")
    require(
        verified["assignment"] == assignment
        and _byte_identity(reference, original["body"])
        and _loads(original["body"]) == assignment
        and read_regular(repository, Path(reference["path"]))
        == original["body"].encode(),
        "Issued assignment differs from the verified v3 role reservation",
    )
    return {
        "request": {"reference": operation, "bytes": canonical_json(verified).decode()},
        "issued_assignment": original,
    }


def _issued_request(request):
    try:
        header = _loads(request["bytes"].split("\n", 1)[0])
    except ValueError:
        return {}
    return header if isinstance(header, dict) else {}


def _published_reference(request, reference):
    return _issued_request(request) == _issued_request_header(
        request["reference"], reference
    )


def _published_investigation(assignment, request, reference):
    return (
        _compact_investigation(assignment)
        and reference != assignment
        and _published_reference(request, reference)
    )


def _ordinary_report_fields(report, assignment, captured, request):
    reference = report.get("assignment")
    if not _compact_investigation(assignment):
        return report
    header = _issued_request(request)
    expected_protocol = investigation_reference_protocol(
        header.get("issued_assignment")
    )
    if reference == assignment and expected_protocol is None:
        return report
    published = header == _issued_request_header(request["reference"], reference)
    report_protocol = investigation_reference_protocol(reference)
    if (expected_protocol is not None or report_protocol is not None) and (
        not published or report_protocol != expected_protocol
    ):
        raise ValueError("Report differs from the published investigation protocol")
    if not published:
        return report
    if (
        not _pinned_path(reference)
        or not _matches_issued_assignment(reference, assignment, captured)
        or any(
            key in report and report[key] != assignment[key] for key in ISSUED_FIELDS
        )
    ):
        raise ValueError("Report differs from the published issued assignment")
    return {**report, **{key: assignment[key] for key in ISSUED_FIELDS}}


def settled_role_report(report, reservation, *, pin=None):
    """Return a derived report view after rechecking its actual settled original."""
    reservation = _record(reservation, "Original role reservation")
    assignment = _reservation_records(reservation)
    original = _record(reservation.get("original"), "Original role result")
    body = original.get("body")
    if (
        not _compact_investigation(assignment)
        or original.get("media_type") != "application/json"
        or not isinstance(body, str)
        or (pin is not None and not _byte_identity(pin, body))
        or _loads(body) != report
        or settle(reservation, reservation.get("settlement", {}))["status"] != "settled"
    ):
        raise ValueError("Settled role result does not bind the raw report")
    return deepcopy(
        _ordinary_report_fields(
            report,
            assignment,
            original.get("issued_assignment"),
            reservation["request"],
        )
    )


def role_artifact(repository, reference):
    """Read an existing artifact, using captured settlement for compact Handler reports."""
    report = artifact(repository, reference)
    if "role_reservation" in reference:
        try:
            return settled_role_report(
                report, reference["role_reservation"], pin=reference
            )
        except (KeyError, TypeError, ValueError) as error:
            raise BundleError("not-established", str(error)) from error
    return report


def _ordinary_report(body, original, assignment, actor, request):
    report = _loads(body)
    if not isinstance(report, dict) or not _matches_issued_assignment(
        report.get("assignment"), assignment, original.get("issued_assignment")
    ):
        return False
    report = _ordinary_report_fields(
        report, assignment, original.get("issued_assignment"), request
    )
    target = report.get("target")
    evidence = report.get("evidence")
    if (
        not isinstance(target, dict)
        or any(
            report.get(key) != assignment[key]
            for key in ("work", "procedure", "authority")
        )
        or not _report_matches_actor(report.get("native"), actor, original, request)
        or not _evidence_list(evidence)
        or ("settlement" in report and not isinstance(report["settlement"], dict))
    ):
        return False

    if _channel._assessment_scope(assignment):
        issued = assignment["target"]
        field = _channel._target_field(assignment)
        return (
            isinstance(target.get("squad", {}), dict)
            and _channel._assigned_target(assignment) is not None
            and _channel._target_alias(target, field)
            == _channel._assigned_target(assignment)
            and all(
                target.get(key) == issued[key]
                for key in ("member_scope", "role_execution")
                if key in issued
            )
            and all(
                value == issued[key]
                for key, value in target.items()
                if key in issued and key != "squad"
            )
            and _complete_assessment(report, assignment)
        )
    plan = _channel.selected_plan_reference(assignment["target"])
    if (
        any(target.get(key) != value for key, value in assignment["target"].items())
        or isinstance(plan, dict)
        and _channel.selected_plan_reference(target) != plan
    ):
        return False
    return (
        report.get("schema") == "aquarium.executor-handoff/v3"
        and all(
            isinstance(report.get(key), list)
            for key in ("deliverables", "changed_artifacts", "gaps", "results")
        )
        and bool(report["results"])
        and (
            not _compact_investigation(assignment) or report["changed_artifacts"] == []
        )
        and all(_executor_result(row, assignment, request) for row in report["results"])
        and isinstance(report.get("settlement"), dict)
        and (
            not any(
                row.get("candidate-state") == "no-candidate"
                for row in report["results"]
            )
            or report["settlement"].get("original_operation") == request["reference"]
        )
        and _known(report.get("next_owner"))
        and (
            assignment["work"]["display_role"] != "Support Operator"
            or (
                report["changed_artifacts"] == []
                and not SUPPORT_DECISIONS & report.keys()
            )
        )
    )


def _evidence_list(evidence):
    return (
        isinstance(evidence, list)
        and bool(evidence)
        and all(
            _known(item)
            or (
                isinstance(item, dict)
                and any(
                    _known(item.get(key))
                    for key in ("path", "reference", "id", "sha256")
                )
            )
            for item in evidence
        )
    )


def _executor_result(row, assignment, request):
    if not isinstance(row, dict):
        return False
    if assignment["work"]["display_role"] == "Support Operator":
        return (
            row.keys() == {"fact", "evidence"}
            and _known(row["fact"])
            and _evidence_list(row["evidence"])
        )
    if "evidence" in row and not _evidence_list(row["evidence"]):
        return False
    if row.get("candidate-state") == "no-candidate":
        required = (
            "symptoms",
            "reproduction",
            "confirmed_facts",
            "attempted_actions",
            "expected_impact",
            "resumption_conditions",
        )
        return (
            all(row.get(key) for key in required)
            and all(
                isinstance(row.get(key), list)
                for key in ("unsettled_operations", "unknowns")
            )
            and "requested_support" in row
            and row.get("original_operation") == request["reference"]
        )
    return _known(row.get("fact")) or (
        _known(row.get("outcome")) and _known(row.get("reason"))
    )


def _criterion_states(rows):
    if not isinstance(rows, list) or not rows:
        return None
    states = {}
    seen = set()
    valid = ("met", "unmet", "unverified", "not-applicable")
    for row in rows:
        if not isinstance(row, dict) or not _known(row.get("id")) or row["id"] in seen:
            return None
        seen.add(row["id"])
        parts = row.get("parts")
        if parts is None or parts == []:
            parts = [{**row, "id": "whole"}]
        if not isinstance(parts, list) or (
            "state" in row and row["state"] not in valid
        ):
            return None
        part_states = []
        for part in parts:
            if not isinstance(part, dict) or not _known(part.get("id")):
                return None
            key = (row["id"], part["id"])
            state = part.get("state")
            if (
                key in states
                or state not in valid
                or (
                    state == "not-applicable"
                    and not any(
                        _known(entry.get(field))
                        for entry in (part, row)
                        for field in ("basis", "reason", "applicability")
                    )
                )
            ):
                return None
            part_states.append(state)
            applicability = part.get("applicability")
            states[key] = (
                state,
                applicability if _known(applicability) else part.get("reason"),
            )
        summary = row.get("state")
        if summary is not None:
            aggregate = next(
                state
                for state in ("unmet", "unverified", "met", "not-applicable")
                if state in part_states
            )
            if summary != aggregate:
                return None
    return states


def _issued_criterion_keys(key, required):
    criterion, part = key
    spellings = {f"{criterion}:{part}"}
    if part == "whole":
        spellings.add(criterion)
    return required & spellings


def _complete_assessment(report, assignment):
    schema = (
        "aquarium.evaluator-assessment/v3"
        if assignment["role"] == "evaluator"
        else "aquarium.executor-handoff/v3"
    )
    result = report.get("checkpoint_result")
    original = _criterion_states(report.get("criteria"))
    required = assignment.get("success_criteria")
    if (
        report.get("schema") != schema
        or report.get("verdict") not in ("pass", "rework", "evidence-needed")
        or result not in ("pass", "fail", "inconclusive")
        or not isinstance(report.get("findings"), list)
        or not all(isinstance(row, dict) for row in report["findings"])
        or original is None
        or not isinstance(required, list)
        or not required
        or not all(map(_known, required))
        or len(set(required)) != len(required)
    ):
        return False
    required = set(required)
    prefix = "global-remaining::"
    original_due = {}
    original_remainders = {}
    wider_states = set()
    for (criterion, part), (state, rationale) in original.items():
        reserved = criterion.startswith(prefix)
        keys = _issued_criterion_keys((criterion.removeprefix(prefix), part), required)
        if reserved and (not keys or not _known(rationale)):
            return False
        if not keys:
            wider_states.add(state)
            continue
        if len(keys) != 1:
            return False
        key = next(iter(keys))
        inventory = original_remainders if reserved else original_due
        if key in inventory:
            return False
        inventory[key] = (state, rationale)
    negative_states = ("unmet", "unverified")
    if original_due.keys() != required or not wider_states.isdisjoint(negative_states):
        return False

    global_states = {state for state, _ in original.values()}
    verdict = (
        "rework"
        if "unmet" in global_states
        else "evidence-needed"
        if "unverified" in global_states
        else "pass"
    )
    if report["verdict"] != verdict or (verdict == "pass" and result != "pass"):
        return False
    checkpoint = report.get("checkpoint_assessment")
    if checkpoint is None:
        scoped = original_due
    elif isinstance(checkpoint, dict):
        checkpoint_rows = _criterion_states(checkpoint.get("criteria"))
        if checkpoint_rows is None:
            return False
        scoped = {}
        for (criterion, part), entry in checkpoint_rows.items():
            keys = _issued_criterion_keys((criterion, part), required)
            if criterion.startswith(prefix) or len(keys) != 1:
                return False
            key = next(iter(keys))
            if key in scoped:
                return False
            scoped[key] = entry
        if scoped.keys() != required:
            return False
    else:
        return False

    remainders = set()
    for key, (global_state, rationale) in original_due.items():
        current_state = scoped[key][0]
        if current_state in negative_states:
            if global_state != current_state:
                return False
        elif global_state in negative_states:
            if not _known(rationale):
                return False
            remainders.add(key)
    for key, (state, _) in original_remainders.items():
        if state in negative_states:
            if key in remainders or scoped[key][0] in negative_states:
                return False
            remainders.add(key)

    checkpoint_state = {"pass": "met", "fail": "unmet", "inconclusive": "unverified"}[
        result
    ]
    if checkpoint is None:
        due_states = {state for state, _ in scoped.values()}
        return assignment["target"].get("member_scope") is None and (
            due_states.isdisjoint(negative_states) and verdict == "pass"
            if result == "pass"
            else checkpoint_state in due_states
        )
    if (
        checkpoint.get("phase") != assignment["work"]["assignment_scope"]
        or checkpoint.get("state") != checkpoint_state
        or not _known(checkpoint.get("basis"))
    ):
        return False
    negatives = {state for state, _ in scoped.values() if state in negative_states}
    if (result == "pass" and negatives) or (
        result != "pass" and checkpoint_state not in negatives
    ):
        return False
    scope = assignment["work"]["assignment_scope"]
    target = assignment["target"]
    member = target.get("member_scope")
    squad = target.get("squad", {})
    member_result = isinstance(member, dict) and (
        scope in ("task-result", "epic-contribution")
        or (
            scope in ("affected-result", "affected-epic")
            and squad.get("work_unit_kind")
            in (None, "member-task", "pre-validation-remediation")
            and squad.get("correction", {}).get("phase") in (None, "task-result")
        )
    )
    if member_result:
        limited = set()
        for row in _records(member.get("criteria", []), "Member criteria"):
            identifier = (row.get("criterion"), row.get("part"))
            if all(map(_known, identifier)) and any(
                _known(text)
                for entry in (*row.get("later", []), *row.get("gates", []))
                for text in (
                    (entry.get("clause"), entry.get("basis"))
                    if isinstance(entry, dict)
                    else (entry,)
                )
            ):
                keys = _issued_criterion_keys(identifier, required)
                if len(keys) == 1:
                    limited.update(keys)
        if not remainders <= limited:
            return False
    for field, state in (("due_unmet", "unmet"), ("due_unverified", "unverified")):
        count = sum(value == state for value, _ in scoped.values())
        if field in checkpoint and not _same_fences(checkpoint, {field: count}):
            return False
    return True


def _producer_proof(original, actor, request):
    proof = original.get("producer_proof")
    return (
        isinstance(proof, dict)
        and proof.keys() == {"instance", "operation", "report", "observation"}
        and same_actor_identity(proof["instance"], actor)
        and proof["operation"] == request["reference"]
        and isinstance(proof["report"], dict)
        and _byte_identity(proof["report"], original["body"])
        and _pinned_path(proof["observation"])
    )


def _matches_actor_fields(claim, actor, *, allow_placeholders=False):
    fields = {"route", *_channel.ACTOR_FIELDS}
    supplied = {
        key: value
        for key, value in claim.items()
        if key in fields | _channel.HERDR_FIELDS | {"execution"}
        and (not allow_placeholders or key not in fields or _known(value))
    }
    return _actor_identity({**actor, **supplied}) == actor


def _report_matches_actor(native, actor, original, request):
    if not isinstance(native, dict) or not _matches_actor_fields(native, actor):
        return False
    if original is not None and "producer_proof" in original:
        return _producer_proof(original, actor, request)
    return same_actor_identity(native, actor)


def _matches_delivery(binding, channel):
    return (
        isinstance(binding, dict)
        and isinstance(channel, dict)
        and channel.get("state") in ("open", "closed")
        and all(
            binding.get(key) == channel.get(key)
            for key in ("invocation_id", "installation", "actor")
        )
        and binding.get("channel_id") == channel.get("id")
    )


def _channel_intake(reservation, original, assignment, frame, request):
    binding = reservation["channel_delivery"]
    observation = original.get("channel_observation")
    if not isinstance(observation, dict) or not _matches_delivery(
        binding, observation.get("channel")
    ):
        return None, "channel-delivery-unverified"
    observed = _channel.inspect_upstream(
        channel=observation["channel"],
        reservation=reservation,
        messages_observation=observation.get("messages_observation"),
        seq=observation.get("seq"),
        body_readback=observation.get("body_readback"),
        assignment_evidence=observation.get("assignment_evidence"),
    )
    if observed["status"] != "matched":
        return None, observed["reason"]
    receipt, message = observed["receipt"], observed["message"]
    decision = observation.get("decision")
    if (
        message["kind"] != "report"
        or message["body"] != original["body"]
        or not isinstance(decision, dict)
        or not _channel._decision_matches(decision, receipt["channel_id"], message)
        or any(
            decision.get(key) != value
            for key, value in {
                "kind": "final-result",
                "assignment": assignment,
                "node": frame["node"]["graph_node_id"],
                "attempt": frame["attempt"]["attempt_id"],
                "candidate": _channel._assigned_target(assignment),
                "scope": assignment["work"]["assignment_scope"],
                "original_operation": request["reference"],
            }.items()
        )
    ):
        return None, "channel-final-result-unverified"
    captured = {
        **receipt,
        "body": message["body"],
        "sha256": _channel._message_identity(message)["sha256"],
        "decision": decision,
    }
    previous = reservation.get("channel_intake")
    if previous is not None and any(
        previous.get(key) != captured[key]
        for key in ("channel_id", "from", "seq", "body", "decision")
    ):
        return None, "channel-original-conflict"
    return captured, None


def intake(reservation, original, selection=None, *, repository=None):
    """Retain a complete caller-observed original against its issued request."""
    reservation = _record(reservation, "Reservation")
    original = _record(original, "Original observation")
    if selection is not None:
        _record(selection, "Selected original")
    assignment = _reservation_records(reservation)
    frame = _assignment_frame(assignment)
    actor = _actor_identity(reservation.get("instance"))
    request = _request_record(reservation.get("request"))
    body = original.get("body")
    receipt = original.get("receipt")
    for key in (
        "instance",
        "request",
        "receipt",
        "issued_assignment",
        "producer_proof",
        "source",
        "artifact",
        "consumer",
    ):
        _optional_record(original, key)
    if selection is not None:
        for key in ("source", "artifact", "consumer"):
            _optional_record(selection, key)

    def held(reason):
        return deepcopy(
            {"status": "held", "reason": reason, "reservation": reservation}
        )

    if (
        actor is None
        or not same_actor_identity(original.get("instance"), actor)
        or not _same_request(original.get("request"), request)
        or not isinstance(receipt, dict)
        or receipt.get("reference") != request["reference"]
    ):
        return held("original-operation-mismatch")
    if not _wrapper_assignment_allowed(
        assignment, assignment["target"].get("role_execution")
    ):
        return held("support-operator-profile-unverified")
    if (
        original.get("status") != "complete"
        or original.get("mode") not in ("body", "reference")
        or not _known(body)
    ):
        return held("original-incomplete")
    try:
        if not _selected_original(original, selection, assignment, actor, frame):
            return held("original-selection-unverified")
        if original.get("media_type") == "application/json":
            complete = _ordinary_report(body, original, assignment, actor, request)
        else:
            complete = (
                original.get("media_type") == "text/markdown"
                and _same_issued_assignment(original.get("assignment"), assignment)
                and (
                    not _compact_investigation(assignment)
                    or investigation_reference_protocol(
                        _issued_request(request).get("issued_assignment")
                    )
                    is None
                )
                and _producer_proof(original, actor, request)
            )
    except (UnicodeError, ValueError):
        complete = False
    if not complete:
        return held("original-report-unverified")
    checked_plan = _checked_plan_repository(
        assignment,
        repository if repository is not None else reservation.get("repository"),
    )
    if checked_plan is None:
        return held("approved-plan-unverified")

    channel_intake = None
    if not _channel.linked_review_matches(
        assignment, reservation.get("channel_delivery", {})
    ):
        return held("linked-review-mismatch")
    if "channel_delivery" in reservation:
        try:
            channel_intake, refusal = _channel_intake(
                reservation, original, assignment, frame, request
            )
            if refusal is not None:
                return held(refusal)
            review = reservation["channel_delivery"].get("linked_review")
            if review is not None:
                observation = original["channel_observation"]
                recovery = observation.get("review_recovery")
                children = _channel.inspect_review_children(
                    review=review,
                    children=observation.get("review_children", []),
                    recovery=recovery,
                )
                if children["status"] != "complete":
                    unavailable = children["status"] == "unavailable"
                    report = held(
                        "review-children-unavailable"
                        if unavailable
                        else "review-children-pending"
                    )
                    report["reservation"]["channel_intake"] = deepcopy(channel_intake)
                    report["review_recovery"] = deepcopy(
                        {
                            "state": children["status"],
                            "missing": children["missing"],
                            **(
                                {"evidence": recovery["evidence"]}
                                if unavailable
                                else {}
                            ),
                        }
                    )
                    return report
        except (KeyError, TypeError, ValueError):
            return held("channel-observation-unverified")

    proof = {}
    if channel_intake is not None:
        proof["intake_evidence"] = {
            "status": "intaken",
            **{
                key: channel_intake[key]
                for key in ("channel_id", "from", "seq", "sha256")
            },
            "operation_ref": request["reference"],
            "evidence": channel_intake["decision"]["evidence"],
        }
    previous = reservation.get("original")
    prior_selection = reservation.get("selection")
    if previous is not None:
        if any(
            previous.get(key) != original.get(key)
            for key in (
                "body",
                "media_type",
                "receipt",
                "producer_proof",
                "source",
                "artifact",
                "consumer",
            )
        ) or (prior_selection is None) != (selection is None):
            return held("original-report-conflict")
        return deepcopy(
            {
                "status": "intaken",
                "reservation": {**reservation, **checked_plan},
                **proof,
            }
        )
    return deepcopy(
        {
            "status": "intaken",
            **proof,
            "reservation": {
                **reservation,
                **checked_plan,
                "original": original,
                "selection": selection,
                **(
                    {"channel_intake": channel_intake}
                    if channel_intake is not None
                    else {}
                ),
            },
        }
    )


def _pinned_path(reference):
    return (
        isinstance(reference, dict)
        and _known(reference.get("path"))
        and _digest(reference.get("sha256"))
        and _u64(reference.get("bytes"))
    )


def _output_key(repository, path):
    """Match contained path aliases without consulting the filesystem."""
    if not _known(path) or any(char in path for char in ("\x00", "\\", "\r", "\n")):
        return None
    value = PurePosixPath(path)
    if value.is_absolute():
        if not value.is_relative_to(repository):
            return ("external", path)
        value = value.relative_to(repository)
    parts = []
    for part in value.parts:
        if part == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(part)
    return ("repository", *parts) if parts else None


def _settled_outputs(original, actor, outputs, repository):
    if not isinstance(outputs, list):
        return False
    inventory = {}
    sources = _obligation_sources(original)
    if sources is None:
        return False
    for source in sources:
        for field in ("evidence", "outputs"):
            entries = source.get(field, [])
            if not isinstance(entries, list):
                return False
            for entry in entries:
                path = entry.get("path") if isinstance(entry, dict) else entry
                data = entry if isinstance(entry, dict) else {}
                if not _known(path) or (
                    isinstance(entry, str) and not path.startswith("/")
                ):
                    if field == "outputs":
                        return False
                    continue
                key = _output_key(repository, path)
                if key is None:
                    return False
                known = inventory.setdefault(key, {})
                metadata = {
                    field: data[field]
                    for field in ("creator", "sha256", "bytes")
                    if field in data
                }
                if not _same_fences({**metadata, **known}, metadata):
                    return False
                known.update(metadata)
                for flag in ("creator_settled", "consumers_settled"):
                    if flag in data and type(data[flag]) is not bool:
                        return False
                    if data.get(flag) is False:
                        known["open"] = True

    observed = set()
    for row in outputs:
        if not isinstance(row, dict):
            return False
        key = _output_key(repository, row.get("path"))
        entry = inventory.get(key)
        if key in observed or not entry or not _known(entry.get("creator")):
            return False
        pins = {field: entry[field] for field in ("sha256", "bytes") if field in entry}
        if (
            row.get("creator") != entry["creator"]
            or not _same_fences(row, pins)
            or not _output_disposed(row)
            or (
                row["creator"] != actor["public_handle"]
                and row["disposition"] != "retained"
            )
        ):
            return False
        observed.add(key)
    for key, entry in inventory.items():
        if not _known(entry.get("creator")):
            return False
        own = entry["creator"] == actor["public_handle"]
        if (own or entry.get("open")) and key not in observed:
            return False
        if not own and not (_digest(entry.get("sha256")) and _u64(entry.get("bytes"))):
            return False
    return True


def _obligation_sources(original):
    report = (
        _loads(original["body"])
        if original.get("media_type") == "application/json"
        else {}
    )
    results = report.get("results", [])
    if not isinstance(results, list) or not all(
        isinstance(row, dict) for row in results
    ):
        return None
    return (
        original,
        original["receipt"],
        report,
        report.get("settlement", {}),
        *results,
    )


def _settled_descendants(original, descendants):
    if not _descendants_settled(descendants):
        return False
    observed = {row["reference"] for row in descendants}
    if len(observed) != len(descendants):
        return False
    sources = _obligation_sources(original)
    if sources is None:
        return False
    for source in sources:
        declared = source.get("modifying_descendants", [])
        if not isinstance(declared, list) or (
            source.get("descendants_settled") is False and not declared
        ):
            return False
        for row in declared:
            if (
                not isinstance(row, dict)
                or not _known(row.get("reference"))
                or row["reference"] not in observed
            ):
                return False
    return True


def _channel_handled(reservation, handling, intake_evidence):
    if not isinstance(handling, dict) or not _matches_delivery(
        reservation["channel_delivery"], handling.get("channel")
    ):
        return False
    captured = reservation.get("channel_intake")
    if (
        not isinstance(captured, dict)
        or handling.get("decision") != captured["decision"]
    ):
        return False
    operation = _channel._operation(handling.get("operation"))
    if operation["tool"] != "channel_ack":
        return False
    items = _channel._ack_items(operation)
    item = items.get(captured["seq"]) if items is not None else None
    original = reservation["original"]["channel_observation"]
    rows = _channel._message_page(original["channel"], original["messages_observation"])
    if (
        item is None
        or rows is None
        or item
        != {
            "decision": captured["decision"],
            "message": _channel._message_identity(rows[captured["seq"]]),
            "intake_evidence": intake_evidence,
        }
    ):
        return False
    channel = handling["channel"]
    invocation = {
        "id": channel["invocation_id"],
        "contract": "channel",
        "history": "retained",
        "disposition": "active",
    }
    return (
        _channel.observe_channel(
            invocation=invocation,
            channel=channel,
            pending={"kind": "sorage-channel", "operation": operation},
            observation=handling.get("observation"),
        )["status"]
        == "acknowledged"
    )


def settle(reservation, observation):
    """Release only the matching original operation after attributable settlement."""
    reservation = _record(reservation, "Reservation")
    observation = _record(observation, "Settlement observation")
    assignment = _reservation_records(reservation)
    for field in ("instance", "request", "operation"):
        _optional_record(observation, field)
    for field in ("modifying_descendants", "outputs"):
        if field in observation:
            _records(observation[field], field)
    original = reservation.get("original")
    actor = _actor_identity(reservation.get("instance"))
    request = _request_record(reservation.get("request"))

    def held(reason):
        return deepcopy(
            {"status": "held", "reason": reason, "reservation": reservation}
        )

    if not isinstance(original, dict):
        return held("original-intake-unverified")
    intaken = intake(reservation, original, reservation.get("selection"))
    if intaken["status"] != "intaken":
        return held("original-intake-unverified")
    if "channel_delivery" in reservation:
        try:
            if not _channel_handled(
                reservation,
                observation.get("channel_handling"),
                intaken["intake_evidence"],
            ):
                return held("channel-handling-unverified")
        except (KeyError, TypeError, ValueError):
            return held("channel-handling-unverified")
    operation = observation.get("operation")
    if (
        not same_actor_identity(actor, observation.get("instance"))
        or not _same_request(observation.get("request"), request)
        or observation.get("basis") != "current-observation"
        or not _terminal_operation(operation)
        or operation.get("reference") != request["reference"]
        or observation.get("ready") is not True
    ):
        return held("execution-or-readiness-unverified")
    if (
        operation.get("status") == "failed"
        and original["media_type"] == "application/json"
        and _published_investigation(
            assignment, request, _loads(original["body"]).get("assignment")
        )
    ):
        return held("execution-or-readiness-unverified")
    if not _settled_descendants(original, observation.get("modifying_descendants")):
        return held("modifying-descendants-unsettled")
    if not _settled_outputs(
        original, actor, observation.get("outputs"), assignment["work"]["repository"]
    ):
        return held("owned-outputs-unsettled")
    return deepcopy(
        {"status": "settled", "reservation": {**reservation, "settlement": observation}}
    )


def main():
    commands = {
        "prepare-role-dispatch": prepare_role_dispatch,
        "reserve": reserve,
        "intake": intake,
        "settle": settle,
    }
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in commands:
            raise ValueError(f"Expected one command: {', '.join(commands)}")
        args = _record(_loads(sys.stdin.read()), "Command input")
        if __name__ == "__main__":
            from importlib.util import module_from_spec, spec_from_file_location

            global _channel
            spec = spec_from_file_location(
                "adaptive_channel", Path(__file__).with_name("adaptive_channel.py")
            )
            _channel = module_from_spec(spec)
            previous_bytecode = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            try:
                spec.loader.exec_module(_channel)
            finally:
                sys.dont_write_bytecode = previous_bytecode
        result = commands[sys.argv[1]](**args)
        payload = json.dumps(result, ensure_ascii=True, allow_nan=False)
        status = 0
    except (KeyError, TypeError, ValueError) as error:
        payload = json.dumps(
            {"status": "invalid-input", "message": str(error), "details": {}}
        )
        status = 2
    print(payload)
    return status


if __name__ == "__main__":
    raise SystemExit(main())


def scoped_role_reservation(reservation, *, completed):
    """Verify a v3 dispatch or settle its exact original under the same role fence."""
    from adaptive_bundles import sha256 as digest
    from adaptive_definitions import canonical_json
    from adaptive_native_runtime import require, strict_json

    assignment = reservation["assignment"]
    frame = reservation.get("scoped_frame")
    actor = _actor_identity(reservation.get("instance"))
    request = _request_record(reservation.get("request"))
    issued = strict_json(request["bytes"])
    require(
        isinstance(frame, dict)
        and actor is not None
        and issued
        == {
            "assignment": assignment,
            "frame": frame,
            "operation": request["reference"],
            "actor": actor,
        }
        and _wrapper_assignment_allowed(
            assignment, assignment["target"].get("role_execution")
        ),
        "Scoped role dispatch does not bind its original assignment, actor and request",
    )
    profile = assignment["target"].get("role_execution") or {}
    if _channel.scoped_zcode_claim(reservation):
        settings = reservation["instance"].get("settings") or {}
        approved = {key: profile.get(key) for key in ("cli", "model", "effort")}
        claims = (reservation.get("profile"), reservation["instance"])
        require(
            actor["route"] == "herdr"
            and _channel.scoped_reservation_surface(reservation) == "herdr-zcode"
            and _valid_wrapper_profile(profile, assignment["work"].get("display_role"))
            and settings.get("profile_status") == "matched"
            and settings.get("observed") == approved == profile.get("requested")
            and all(
                all(claim.get(key, value) == value for key, value in approved.items())
                for claim in claims
                if isinstance(claim, dict)
            ),
            "Observed herdr-zcode profile differs from the approved Support Operator",
        )
    if not completed:
        require(
            reservation.get("original") is None, "Role request already has a result"
        )
        return issued
    original = reservation.get("original")
    settlement = reservation.get("settlement")
    require(
        isinstance(original, dict) and isinstance(settlement, dict),
        "Scoped role original result or settlement is missing",
    )
    report = strict_json(original.get("body"))
    operation = settlement.get("operation")
    require(
        isinstance(report, dict)
        and original.get("media_type") == "application/json"
        and original.get("status") == "complete"
        and same_actor_identity(original.get("instance"), actor)
        and _same_request(original.get("request"), request)
        and original.get("receipt", {}).get("reference") == request["reference"]
        and original["receipt"].get("body_sha256") == digest(original["body"].encode())
        and report.get("issued") == issued
        and same_actor_identity(settlement.get("instance"), actor)
        and _same_request(settlement.get("request"), request)
        and settlement.get("basis") == "current-observation"
        and settlement.get("ready") is True
        and _terminal_operation(operation)
        and operation["reference"] == request["reference"]
        and _settled_descendants(original, settlement.get("modifying_descendants"))
        and _settled_outputs(
            original, actor, settlement.get("outputs"), frame["repository"]
        ),
        "Scoped original response, execution, descendants or outputs are unsettled",
    )
    if actor["route"] == "herdr" or "channel_delivery" in reservation:
        native_attempt = frame["attempt"]
        legacy_shape = {
            "node": {"graph_node_id": native_attempt["node"]},
            "attempt": {"attempt_id": native_attempt["attempt"]},
        }
        captured, reason = _channel_intake(
            reservation, original, assignment, legacy_shape, request
        )
        require(
            captured is not None, f"Scoped Channel original is unverified ({reason})"
        )
        intake_evidence = {
            "status": "intaken",
            **{key: captured[key] for key in ("channel_id", "from", "seq", "sha256")},
            "operation_ref": request["reference"],
            "evidence": captured["decision"]["evidence"],
        }
        handling = settlement.get("channel_handling")
        require(
            isinstance(handling, dict)
            and isinstance(handling.get("observation"), dict)
            and _channel_handled(
                {**reservation, "channel_intake": captured},
                handling,
                intake_evidence,
            ),
            "Scoped Channel acknowledgment is pending or conflicting",
        )
    if assignment["work"].get("display_role") == "Support Operator":
        require(
            not SUPPORT_DECISIONS & report.keys()
            and report.get("records") in (None, [])
            and report.get("changed_artifacts") == []
            and settlement["modifying_descendants"] == []
            and isinstance(report.get("results"), list)
            and report["results"]
            and all(
                isinstance(row, dict)
                and set(row) == {"fact", "evidence"}
                and _known(row["fact"])
                and isinstance(row["evidence"], list)
                and row["evidence"]
                for row in report["results"]
            ),
            "Support Operator result is not factual-only",
        )
    return {
        "issued": issued,
        "report": report,
        "report_digest": digest(original["body"].encode()),
        "canonical_report_digest": digest(canonical_json(report)),
    }


def scoped_record_operations(observation, rows, *, authorized_items=None):
    """Bind closed item operations to the current attempt and authorized item set."""
    from adaptive_admission import uint, valid_digest
    from adaptive_native_runtime import bounded_text, closed, require

    require(
        isinstance(rows, list) and 1 <= len(rows) <= 128,
        "Expected 1–128 scoped item operations",
    )
    definitions = {
        row["id"]: row for row in observation["guidance"]["definition"].get("items", [])
    }
    current = {row["item"]: row for row in observation["items"]}
    seen = set()
    for row in rows:
        closed(row, "item_id expected_item_revision", "record clear")
        name = row["item_id"]
        require(
            isinstance(name, str) and name in definitions and name not in seen,
            "Unknown or duplicate scoped item",
        )
        seen.add(name)
        require(
            authorized_items is None or name in authorized_items,
            "Item is outside the assigned role slot",
            "authority-required",
        )
        revision = row["expected_item_revision"]
        require(
            uint(revision) and revision == current.get(name, {}).get("revision"),
            "Item revision is stale",
            "stale-observation",
        )
        require(
            ("clear" in row) != ("record" in row), "Select one scoped item operation"
        )
        if "clear" in row:
            require(row["clear"] is True, "Invalid clear operation")
            continue
        record = row["record"]
        definition = definitions[name]
        kind = definition["type"]
        require(
            isinstance(record, dict) and record.get("type") == kind,
            "Item type differs from its qualified declaration",
        )
        if kind == "artifact":
            if "path" in record:
                closed(record, "type path", "media_type")
                bounded_text(record["path"], 4000)
            else:
                closed(record, "type reference digest size_bytes media_type")
                bounded_text(record["reference"], 4000)
                require(
                    valid_digest(record["digest"]) and uint(record["size_bytes"]),
                    "Invalid artifact reference",
                )
            if "media_type" in record:
                bounded_text(record["media_type"], 255)
        elif kind == "check_result":
            closed(
                record,
                "type operation_id operation_digest input_basis executor outcome summary output_digest",
            )
            basis = closed(record["input_basis"], "descriptor digest")
            executor = closed(record["executor"], "name version")
            bounded_text(basis["descriptor"], 512)
            bounded_text(executor["name"], 128)
            bounded_text(executor["version"], 64)
            bounded_text(record["summary"], 2000)
            require(
                all(
                    record[key] == definition[key]
                    for key in ("operation_id", "operation_digest")
                )
                and all(
                    valid_digest(digest)
                    for digest in (basis["digest"], record["output_digest"])
                )
                and record["outcome"] in {"pass", "fail", "inconclusive"},
                "Unpinned check result",
            )
        else:
            closed(record, "type value")
            value = record["value"]
            matches = {
                "confirm": type(value) is bool,
                "choice": isinstance(value, str)
                and value in definition.get("choices", ()),
                "text": isinstance(value, str),
                "integer": type(value) is int and -(2**63) <= value < 2**63,
                "list": isinstance(value, list)
                and all(isinstance(item, str) for item in value),
            }
            require(matches.get(kind), "Invalid scoped item value")
    return sorted(rows, key=lambda row: row["item_id"])


def scoped_criterion_rows(observation, assessments, evidence, *, read_local=None):
    """Resolve citations before submission and preserve the exact prior criteria."""
    from adaptive_native_runtime import bounded_text, closed, require

    goal = observation.get("goal")
    require(
        isinstance(goal, dict)
        and goal["revision"] == observation["cursor"]["goal_revision"],
        "Current goal is missing",
    )
    prior = {row["id"]: row for row in goal["criteria"]}
    require(
        isinstance(assessments, list) and 1 <= len(assessments) <= 16,
        "Expected 1–16 criteria",
    )
    recorded = {
        row["item"]: row for row in observation["items"] if row.get("recorded") is True
    }
    seen, pins = set(), []
    for row in assessments:
        closed(row, "criterion status reason citations")
        criterion = row["criterion"]
        require(
            isinstance(criterion, str)
            and criterion in prior
            and criterion not in seen
            and prior[criterion]["status"] is None,
            "Criterion is unavailable or repeated",
        )
        seen.add(criterion)
        status = row["status"]
        require(
            status in {"satisfied", "unsatisfied", "not_applicable"},
            "Unknown criterion status",
        )
        bounded_text(row["reason"], 2000)
        citations = row["citations"]
        require(
            isinstance(citations, list)
            and len(citations) <= 4
            and (status != "not_applicable" or not citations),
            "Criterion citation requirements differ",
        )
        unique = set()
        for citation in citations:
            require(isinstance(citation, dict), "Expected scoped citation")
            kind = citation.get("kind")
            require(
                kind in {"local", "plan", "execution_result", "item"},
                "Unknown citation scope",
            )
            field = {"local": "node", "item": "item"}.get(kind)
            closed(citation, "kind " + (field or ""))
            marker = (kind, citation.get(field))
            require(marker not in unique, "Duplicate criterion citation")
            unique.add(marker)
            if kind == "item":
                require(
                    citation["item"] in recorded, "Decision-local citation is absent"
                )
                require(
                    read_local is not None,
                    "Decision-local citation readback is missing",
                )
                current = recorded[citation["item"]]
                detail = read_local(citation["item"])["detail"]
                attempt = observation["cursor"]["attempt"]
                from adaptive_admission import valid_digest

                require(
                    detail.get("source_attempt", {}).get("attempt") == attempt
                    and detail.get("item") == citation["item"]
                    and detail.get("item_revision") == current["revision"]
                    and detail.get("recorded") is True
                    and valid_digest(detail.get("value_digest")),
                    "Decision-local citation readback changed",
                )
                selected = [
                    {
                        "attempt": attempt,
                        "revision": detail["item_revision"],
                        "value_digest": detail["value_digest"],
                    }
                ]
            else:
                selected = [
                    row["detail"]
                    for row in evidence
                    if row["detail"]["source"]
                    == {
                        "scope": kind,
                        **({"node": citation["node"]} if kind == "local" else {}),
                    }
                ]
                require(selected, "Scoped citation source is unresolved")
            pins.append(
                {"criterion": criterion, "citation": citation, "sources": selected}
            )
    return pins


def verify_scoped_criterion_result(prior, actual, assessments):
    from adaptive_native_runtime import require

    updates = {row["criterion"]: row["status"] for row in assessments}
    require(
        isinstance(actual, dict)
        and all(
            actual.get(field) == prior[field]
            for field in ("statement", "revision", "actor")
        )
        and actual.get("criteria")
        == [
            row | {"status": updates.get(row["id"], row["status"])}
            for row in prior["criteria"]
        ],
        "Native criterion receipt changed the approved goal or untouched criteria",
        "stale-observation",
    )


def scoped_slot_items(node, slot, definition):
    """Project the report owner and evaluator-owned assessment items."""
    from adaptive_native_runtime import require

    declared = {row["id"] for row in definition.get("items", [])}
    by_selector = {
        "result-assessment": {"task-result-te-report"},
        "result-assessment-operator": {"task-result-to-reports"},
        "epic-contribution": {"epic-contribution-report"},
        "integration-assessment": {"integration-assessment-report"},
    }
    items = set(slot.get("items", by_selector.get(slot["selector"], ())))
    if (
        node == "task-result-assessment"
        and slot["role"] == "Task Evaluator"
        or node == "epic-integration-assessment"
        and slot["role"] == "Epic Evaluator"
    ):
        items.update(("assessment-verdict", "assessment-stage", "assessment-score"))
    require(
        items and items <= declared, "Scoped role slot has no qualified item mapping"
    )
    return items
