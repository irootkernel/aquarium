"""Prepare role initialization and correlate observations without runtime effects."""

from copy import deepcopy
from pathlib import PurePosixPath

from adaptive_bundles import BundleError
from adaptive_squad import artifact, execution_profile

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


def _work_scope(assignment):
    work = assignment["work"]
    role = work["display_role"]
    scope = {key: work.get(key) for key in ("repository", "epic")}
    if (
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
    missing = False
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
    if _configuration(profile) != _configuration(prior_profile):
        return result("mismatch", "profile")
    route = profile["route"]
    if not _known(observation.get("route")):
        return result("unresolved", "route")
    if observation["route"] != route:
        return result("mismatch", "route")
    identity = ("public_handle", "runtime_session")
    if route == "herdr":
        identity += ("herdr_session", "pane", "occupant")
    for field in identity:
        if not _known(expected.get(field)) or not _known(observation.get(field)):
            return result("unresolved", field)
        if expected[field] != observation[field]:
            return result("mismatch", field)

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
    keys = {("public", actor["public_handle"]), ("runtime", actor["runtime_session"])}
    if actor["route"] == "herdr":
        keys.add(("occupant", actor["herdr_session"], actor["occupant"]))
    return keys


def retained_assessment_actor_keys(native, expected_route):
    """Read observed identity from a pinned original assessment."""
    execution = native.get("execution")
    execution_route = execution.get("route") if isinstance(execution, dict) else None
    route = native.get("route", execution_route)
    if (
        route not in ("native", "herdr")
        or route != expected_route
        or execution_route not in (None, route)
        or not _known(native.get("public_handle"))
        or not _known(native.get("runtime_session"))
        or (
            route == "herdr"
            and not all(
                _known(native.get(field)) for field in ("herdr_session", "occupant")
            )
        )
    ):
        raise BundleError(
            "not-established",
            "Omitted re-entry seat lacks its observed original identity",
        )
    return actor_keys({**native, "route": route})


def original_author_keys(work, authors, references):
    """Bind the original author set to its ordinary reports and observed identities."""
    if (
        not isinstance(authors, list)
        or not authors
        or not all(map(_known, authors))
        or not isinstance(references, dict)
        or references.keys() != set(authors)
    ):
        raise BundleError(
            "not-established",
            "Independent seats need complete original author evidence",
        )
    keys = set()
    for handle, reference in references.items():
        report = artifact(work["repository"], reference)
        native, original = report.get("native"), report.get("work")
        if (
            report.get("schema") != "aquarium.executor-handoff/v3"
            or not isinstance(original, dict)
            or any(
                original.get(field) != work.get(field)
                for field in ("repository", "epic")
            )
            or original.get("task") not in (None, work.get("task"))
            or not isinstance(native, dict)
            or native.get("public_handle") != handle
            or not _known(native.get("runtime_session"))
            or native.get("route") not in ("native", "herdr")
            or (
                native.get("route") == "herdr"
                and not all(
                    _known(native.get(field))
                    for field in ("herdr_session", "pane", "occupant")
                )
            )
        ):
            raise BundleError(
                "not-established",
                "Original author report lacks its scoped actual identity",
            )
        keys.update(actor_keys(native))
    return keys


def validate_independent_seats(author_keys, actors, other_actors):
    """Check first-view and affected seats using actual, original identities."""
    if any(actor_keys(actor) & author_keys for actor in actors):
        raise BundleError(
            "not-established", "Independent seat lacks a ready non-author instance"
        )
    seen = set()
    for actor in [*actors, *other_actors]:
        if actor is None:
            continue
        keys = actor_keys(actor)
        if actor["route"] == "herdr":
            keys.add(("pane", actor["herdr_session"], actor["pane"]))
        if seen & keys:
            raise BundleError(
                "not-established",
                "Current seats must have distinct actual instances",
            )
        seen.update(keys)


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
    plan = target.get("squad", {}).get("plan", target.get("plan"))
    grant = active[0]
    expected = {
        "source": "coordinator",
        "decision": "approved",
        "workflow_session": status["session"]["id"],
        "revision": status["session"].get("revision"),
        "node": node,
        "attempt": current["attempt"]["attempt_id"],
        "plan": plan,
        "selector": slot["selector"],
        "work_scope": _work_scope(scoped),
        "assignment_scope": slot["scope"],
        "paths": paths,
        "public_handle": actor["public_handle"],
        "runtime_session": actor["runtime_session"],
    }
    if actor["route"] == "herdr":
        expected.update(
            {key: actor[key] for key in ("herdr_session", "pane", "occupant")}
        )
    effects = [
        effect
        for effect in invocation["authority"]["effects"]
        if effect in WRITE_EFFECTS and effect in declaration["effects"]
    ]
    if (
        not effects
        or (current.get("node") or {}).get("graph_node_id") != node
        or not _known(grant.get("reference"))
        or not _known(plan)
        or scope.get("plan") != plan
        or not _known(expected["attempt"])
        or type(expected["revision"]) is not int
        or not isinstance(paths, list)
        or not paths
        or not all(_project_path(path) for path in paths)
        or len(set(paths)) != len(paths)
        or any(grant.get(key) != value for key, value in expected.items())
    ):
        scoped["authority"]["allowed"] = [
            "Scoped delivery preparation without product writes"
        ]
        scoped["authority"]["excluded"].append("Product mutation")
        return
    descendants = evidence.get("modifying_descendants")
    if not isinstance(descendants, list) or any(
        not isinstance(row, dict)
        or not _known(row.get("reference"))
        or row.get("settled") is not True
        for row in descendants
    ):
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


def factual_support_handoff(scoped, actor, report):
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
    results = report.get("results")
    if (
        not isinstance(native, dict)
        or native.get("public_handle") != actor["public_handle"]
        or native.get("runtime_session") != actor.get("runtime_session")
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
        if (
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
        ):
            open_paths.discard(row["path"])
        else:
            open_paths.add(row["path"])
    return {
        "status": "open" if open_paths or report["gaps"] or not results else "settled",
        "open_outputs": sorted(open_paths),
        "report": deepcopy(report),
    }
