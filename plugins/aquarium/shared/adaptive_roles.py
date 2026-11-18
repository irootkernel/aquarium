"""Prepare role initialization and correlate observations without runtime effects."""

from copy import deepcopy

from adaptive_bundles import BundleError
from adaptive_squad import execution_profile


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
    profile = execution_profile(assignment, role, work["assignment_scope"], instance)
    if selection is not None and selection != profile:
        raise BundleError(
            "not-established", "Role selection differs from the scoped assignment"
        )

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
