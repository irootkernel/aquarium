"""Squad assignment scopes and consumption of original collaboration evidence."""

import copy
import json
from pathlib import Path

from adaptive_bundles import BundleError, read_approved_plan, sha256
from adaptive_channel import selected_plan_reference, valid_plan_reference
from adaptive_preparation import (
    VALIDATION_STAGES,
    member_scope,
    requirements,
    validation_scope,
)

ASSESSMENT_PHASES = {
    "assess-task-plan": "task-plan",
    "assess-epic-plan": "epic-plan",
    "assess-candidate": "task-result",
    "assess-integration": "integration",
    "assess-affected": "affected-result",
}
PACKAGED_CLOSEOUT_SCOPE = "epic-closeout-assessment"
PACKAGED_ASSESSMENT_PHASES = {
    "goal": {
        "task-plan-assessment": "task-plan",
        "task-epic-plan-assessment": "epic-plan",
        "task-result-assessment": "task-result",
        "task-epic-contribution": "epic-contribution",
        "task-goal-assessment": "task-goal",
    },
    "validation": {
        "epic-integration-assessment": "integration",
        "epic-correction-assessment": "epic-correction-assessment",
        "epic-closeout-assessment": PACKAGED_CLOSEOUT_SCOPE,
        "epic-goal-assessment": "epic-goal-assessment",
    },
}
GLOBAL_REMAINING = "global-remaining::"


def resolve_profiles(profiles):
    """Resolve supplied role configuration without inspecting or launching a CLI."""
    from adaptive_roles import is_zcode_cli

    profiles = object_value(profiles, "Squad profiles")
    keys = {
        "Evaluator",
        "Epic Evaluator",
        "Task Evaluator",
        "Task Operator",
        "Task Operators",
        "Support Operators",
    }
    if set(profiles) - keys:
        raise BundleError("invalid-input", "Unknown Squad profile role")
    if "Evaluator" in profiles and any(
        key in profiles for key in ("Epic Evaluator", "Task Evaluator")
    ):
        raise BundleError(
            "invalid-input", "Common and scoped Evaluator profiles conflict"
        )
    if "Task Operator" in profiles and "Task Operators" in profiles:
        raise BundleError(
            "invalid-input", "Singular and plural Task Operator profiles conflict"
        )

    def explicit(key, value):
        value = object_value(value, "Explicit Squad profile")
        cli = value.get("cli")
        if is_zcode_cli(cli):
            if key != "Support Operators":
                raise BundleError(
                    "invalid-input",
                    'Only Support Operators may select exact CLI "herdr-zcode"',
                )
            if cli != "herdr-zcode":
                raise BundleError(
                    "invalid-input",
                    'Support Operators wrapper profiles must use exact CLI "herdr-zcode"',
                )
            if any(
                not isinstance(value.get(field), str) or not value[field].strip()
                for field in ("model", "effort")
            ):
                raise BundleError(
                    "invalid-input", "herdr-zcode requires explicit model and effort"
                )
        if set(value) - {"cli", "model", "effort"} or any(
            not isinstance(value.get(key), str) or not value[key].strip()
            for key in ("cli", "model")
        ):
            raise BundleError("invalid-input", "Explicit profiles need CLI and model")
        if "effort" in value and (
            not isinstance(value["effort"], str) or not value["effort"].strip()
        ):
            raise BundleError("invalid-input", "Explicit effort must be nonempty text")
        if any(field != field.strip() for field in value.values()):
            raise BundleError(
                "invalid-input",
                "Explicit Squad profile fields must not have leading or trailing whitespace",
            )
        return {
            "route": "herdr",
            **copy.deepcopy(value),
            "effort": value.get("effort", "high"),
        }

    def native():
        return {"route": "native", "configuration": "current-coordinator"}

    def pool(key):
        values = profiles[key]
        if not isinstance(values, list) or (key == "Task Operators" and not values):
            raise BundleError(
                "invalid-input", "A Task Operator pool needs at least one profile"
            )
        return [explicit(key, value) for value in values]

    roles = {}
    for role in ("Epic Evaluator", "Task Evaluator"):
        key = "Evaluator" if "Evaluator" in profiles else role
        roles[role] = explicit(key, profiles[key]) if key in profiles else native()
    roles["Task Operators"] = (
        pool("Task Operators")
        if "Task Operators" in profiles
        else [explicit("Task Operator", profiles["Task Operator"])]
        if "Task Operator" in profiles
        else [native()]
    )
    roles["Support Operators"] = (
        pool("Support Operators") if "Support Operators" in profiles else []
    )
    return {"requested": copy.deepcopy(profiles), "roles": roles}


def execution_profile(assignment, display_role, scope, instance=0):
    """Bind requested configuration to one direct assignment, without a launch."""
    squad = object_value(assignment["target"].get("squad"), "target.squad")
    profiles = squad.get("profiles", {})
    resolved = resolve_profiles(profiles)["roles"]
    result = {"display_role": display_role, "scope": scope, "instance": instance}
    if display_role in {"Epic Evaluator", "Task Evaluator"}:
        key = "Evaluator" if "Evaluator" in profiles else display_role
        return {
            **result,
            **resolved[display_role],
            "requested": copy.deepcopy(profiles.get(key)),
        }
    if display_role not in {"Task Operator", "Support Operator"}:
        raise BundleError("invalid-input", "Unknown Squad assignment role")
    pool = resolved[display_role + "s"]
    if not pool:
        # An omitted/empty support pool permits an optional native factual helper.
        return {
            **result,
            "route": "native",
            "configuration": "current-coordinator",
            "requested": None,
        }
    selections = object_value(
        squad.get("profile_selections", {}), "Squad profile selections"
    )
    scopes = object_value(selections.get(display_role, {}), "Operator profile scopes")
    chosen = scopes.get(scope)
    if chosen is None and len(pool) == 1:
        index = 0
    elif not isinstance(chosen, list) or instance >= len(chosen):
        raise BundleError(
            "not-established",
            "The Coordinator must select an approved Operator profile for each assignment instance",
        )
    else:
        index = chosen[instance]
    if type(index) is not int or index < 0 or index >= len(pool):
        raise BundleError(
            "invalid-input", "Operator selection is outside its approved profile pool"
        )
    selected = pool[index]
    if selected.get("cli") == "herdr-zcode" and (
        display_role != "Support Operator"
        or assignment["target"].get("procedure_plan", {}).get("entrypoint")
        != "epic-squad"
        or assignment.get("work", {}).get("workflow_owner", "aquarium:epic-squad")
        != "aquarium:epic-squad"
    ):
        raise BundleError(
            "incompatible", "herdr-zcode is limited to Epic Squad Support Operators"
        )
    key = display_role + "s"
    requested = profiles.get(key)
    if display_role == "Task Operator" and "Task Operator" in profiles:
        requested = [profiles["Task Operator"]]
    return {
        **result,
        **copy.deepcopy(selected),
        "profile_index": index if requested is not None else None,
        "requested": copy.deepcopy(requested[index]) if requested is not None else None,
    }


def assessment_execution(repository, assignment, report, reference, phase):
    """Bind mixed evidence to its original assignment and declared observations."""
    profiles = assignment["target"]["squad"].get("profiles", {})
    mixed = any(
        value["route"] == "herdr"
        for role in resolve_profiles(profiles)["roles"].values()
        for value in (role if isinstance(role, list) else [role])
    )
    report_target = object_value(report.get("target"), "Original report target")
    requested_hint = report_target.get("role_execution")
    if (
        not mixed
        and (
            requested_hint is None
            or (
                isinstance(requested_hint, dict)
                and requested_hint.get("route") == "native"
            )
        )
        and report["native"].get("execution") is None
    ):
        available = original_assignment(repository, report.get("assignment"))
        available_target = (
            available.get("target") if isinstance(available, dict) else None
        )
        external = False
        if isinstance(available_target, dict):
            available_request = available_target.get("role_execution")
            external = (
                isinstance(available_request, dict)
                and available_request.get("route") == "herdr"
            )
            available_squad = available_target.get("squad")
            if isinstance(available_squad, dict):
                external = external or any(
                    value["route"] == "herdr"
                    for role in resolve_profiles(available_squad.get("profiles", {}))[
                        "roles"
                    ].values()
                    for value in (role if isinstance(role, list) else [role])
                )
        if not external:
            return None
    original = object_value(report.get("assignment"), "Original mixed assignment")
    if original.get("schema") != "aquarium.assignment/v3":
        original = artifact(repository, original)
    work = object_value(original.get("work"), "Original assignment work")
    target = object_value(original.get("target"), "Original assignment target")
    original_squad = object_value(target.get("squad"), "Original Squad assignment")
    original_profiles = resolve_profiles(original_squad.get("profiles", {}))
    legacy_native = (
        not any(
            value["route"] == "herdr"
            for role in original_profiles["roles"].values()
            for value in (role if isinstance(role, list) else [role])
        )
        and target.get("role_execution") is None
        and report_target.get("role_execution") is None
        and report["native"].get("execution") is None
    )
    requested = object_value(
        {} if legacy_native else target.get("role_execution"),
        "Original role configuration",
    )
    original_authority = object_value(
        original.get("authority"), "Original assignment authority"
    )
    report_work = object_value(report.get("work"), "Original report work")
    plan = phase.endswith("-plan")
    issued_target = (
        selected_plan_reference(target) if plan else original_squad.get("candidate")
    )
    reported_target = (
        selected_plan_reference(report_target)
        if plan
        else report_target.get("candidate")
    )
    if (
        original.get("schema") != "aquarium.assignment/v3"
        or object_value(target.get("procedure_plan"), "Original assignment owner").get(
            "entrypoint"
        )
        != "epic-squad"
        or original.get("role")
        != ("executor" if reference["role"] == "Task Operator" else "evaluator")
        or work.get("display_role") != reference["role"]
        or work.get("assignment_scope") != reference["scope"]
        or any(
            work.get(key) != report_work.get(key)
            for key in ("repository", "roadmap", "epic", "task")
        )
        or work.get("repository") != assignment["work"].get("repository")
        or work.get("epic") != assignment["work"].get("epic")
        or (plan and issued_target is None)
        or issued_target != reported_target
        or original_authority.get("effects") != []
        or (
            not legacy_native
            and (
                type(requested.get("instance")) is not int
                or requested["instance"] < 0
                or requested
                != execution_profile(
                    original,
                    reference["role"],
                    reference["scope"],
                    requested["instance"],
                )
                or report_target.get("role_execution") != requested
            )
        )
    ):
        raise BundleError(
            "not-established",
            "Mixed assessment configuration differs from its original scoped assignment",
        )
    if legacy_native:
        return None
    observed = object_value(
        report["native"].get("execution"), "Original execution observations"
    )
    if (
        observed.get("route") != requested["route"]
        or observed.get("requested") != requested
        or not isinstance(observed.get("profile_status"), str)
        or observed.get("profile_status") not in {"matched", "unconfirmed"}
        or observed.get("required_control_gaps") != []
        or not isinstance(observed.get("basis"), str)
        or not observed["basis"].strip()
    ):
        raise BundleError(
            "not-established",
            "Mixed assessment route, profile or required controls are unresolved",
        )
    return copy.deepcopy(observed)


def validate_mappings(binding, assignment, *, role_slots=None):
    """Check custom placement scopes before source preparation or dispatch."""
    from adaptive_admission import squad_package_binding
    from adaptive_roles import validate_role_slots, validate_slot_profiles

    if role_slots is None:
        role_slots = validate_role_slots(binding, assignment)
    for slots in role_slots.values():
        validate_slot_profiles(assignment, slots)
    resolve_profiles(assignment["target"].get("squad", {}).get("profiles", {}))
    configured = assignment["target"]["procedure_plan"].get("squad_phases", {})
    packaged = squad_package_binding(binding)
    defaults = (
        PACKAGED_ASSESSMENT_PHASES[binding["family"]] if packaged else ASSESSMENT_PHASES
    )
    scopes = set(defaults.values())
    if not isinstance(configured, dict) or any(
        node not in binding["nodes"]
        or binding["nodes"][node]["role"] != "evaluator"
        or not isinstance(scope, str)
        or scope not in scopes
        or (packaged and defaults.get(node) != scope)
        for node, scope in configured.items()
    ):
        raise BundleError(
            "incompatible",
            "Squad assessment scopes must map actual evaluator placements",
        )
    if any(
        row["role"] == "evaluator" and node not in defaults and node not in configured
        for node, row in binding["nodes"].items()
    ):
        raise BundleError(
            "not-established",
            "A custom Squad evaluator placement needs its actual scope mapping",
        )
    phases = {**defaults, **configured}
    if packaged and not defaults.keys() <= role_slots.keys():
        raise BundleError(
            "not-established", "Packaged Squad assessment slots are incomplete"
        )
    for node, slots in role_slots.items():
        scope = phases.get(node)
        if binding["nodes"][node]["role"] == "evaluator" and scope != "affected-result":
            selected = {(slot["role"], slot["scope"]) for slot in slots}
            required = set(_panel_scopes(scope, "standard", packaged=packaged))
            if not required <= selected or (packaged and required != selected):
                raise BundleError(
                    "not-established",
                    "Slots must preserve all original assessment scopes",
                )
    support = assignment["target"].get("squad", {}).get("support_assignments", {})
    if not isinstance(support, dict) or any(
        node not in binding["nodes"]
        or binding["nodes"][node]["role"] != "executor"
        or set(binding["nodes"][node]["effects"]) & {"work", "covered-work"}
        or not isinstance(scope, str)
        or not scope.strip()
        for node, scope in support.items()
    ):
        raise BundleError(
            "incompatible", "Support maps only explicit non-writing executor placements"
        )
    for node, scope in support.items():
        if node in role_slots and [
            (slot["role"], slot["scope"]) for slot in role_slots[node]
        ] != [("Support Operator", scope)]:
            raise BundleError(
                "incompatible", "Role slots conflict with the original support scope"
            )


def object_value(value, name):
    if not isinstance(value, dict):
        raise BundleError("invalid-input", name + " must be an object")
    return value


def artifact(repository, reference):
    reference = object_value(reference, "Squad artifact reference")
    if (
        not isinstance(reference.get("path"), str)
        or not reference["path"]
        or not isinstance(reference.get("sha256"), str)
        or type(reference.get("bytes")) is not int
        or reference["bytes"] < 0
    ):
        raise BundleError(
            "invalid-input", "Squad artifact reference needs path, sha256 and byte size"
        )
    path = Path(reference["path"])
    if not path.is_absolute():
        path = Path(repository) / path
    if path.is_symlink() or not path.is_file():
        raise BundleError(
            "not-established", "Squad evidence is not a readable regular file"
        )
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise BundleError("not-established", "Squad evidence is unreadable") from error
    if sha256(raw) != reference["sha256"] or len(raw) != reference["bytes"]:
        raise BundleError("source-drift", "Squad evidence identity changed")
    try:
        value = json.loads(raw)
    except (UnicodeError, ValueError) as error:
        raise BundleError("not-established", "Squad evidence is unreadable") from error
    return object_value(value, "Squad original artifact")


def correction_scope(role, *, packaged=False):
    if role == "Epic Evaluator":
        return "epic-plan" if packaged else "affected-epic"
    return "task-plan" if packaged else "affected-result"


def correction_roles(classification, repository, *, packaged=False):
    classification = object_value(classification, "Current correction classification")
    depth = classification.get("depth")
    phase = classification.get("phase")
    if (
        not isinstance(depth, str)
        or depth not in {"primary-only", "bounded", "elevated"}
        or not isinstance(phase, str)
        or phase
        not in {
            "task-plan",
            "epic-plan",
            "task-result",
            "integration",
            "epic-closeout",
            "correction-group",
        }
        or type(classification.get("epic_scope_changed")) is not bool
        or not classification.get("id")
        or not classification.get("basis")
    ):
        raise BundleError(
            "not-established", "Actual correction depth and impact are required"
        )
    epic = phase in {"integration", "epic-closeout", "correction-group", "epic-plan"}
    plan = packaged and phase in {"task-plan", "epic-plan"}
    roles = ["Epic Evaluator" if epic else "Task Evaluator"]
    if not (plan and epic):
        roles += ["Task Operator"] * {"primary-only": 0, "bounded": 1, "elevated": 2}[
            depth
        ]
    if not epic and classification["epic_scope_changed"]:
        roles.append("Epic Evaluator")
    originals = classification.get("original_assessments")
    if not isinstance(originals, list) or not originals:
        raise BundleError(
            "not-established",
            "Affected judgment needs its original assessment references",
        )
    identifiers = set()
    for reference in originals:
        reference = object_value(reference, "Original correction assessment")
        role, producer = reference.get("role"), reference.get("producer")
        identifier = reference.get("id")
        if (
            not isinstance(role, str)
            or role not in {"Task Evaluator", "Epic Evaluator", "Task Operator"}
            or not isinstance(producer, str)
            or not producer
            or not isinstance(identifier, str)
            or not identifier
            or identifier in identifiers
        ):
            raise BundleError(
                "not-established", "Original judgment owner is missing or ambiguous"
            )
        identifiers.add(identifier)
        report = artifact(repository, reference)
        native = object_value(
            report.get("native"), "Original assessment native identity"
        )
        if (
            native.get("public_handle") != reference["producer"]
            or object_value(report.get("work"), "Original assessment work").get(
                "display_role"
            )
            != reference["role"]
        ):
            raise BundleError(
                "not-established", "Original judgment owner is not established"
            )
        if role not in roles:
            roles.append(role)
    return [(role, correction_scope(role, packaged=plan)) for role in roles]


def owns_original(current, original, originals):
    """Follow only the supplied same-role reports for this unresolved owner."""
    if current["reference"]["role"] != original["role"]:
        return False
    if current["reference"]["producer"] == original["producer"]:
        return True
    visited, covered = set(), False
    while True:
        replacement = current["native"].get("replaces")
        if replacement is None:
            return covered
        if not isinstance(replacement, dict):
            return covered
        assessment = replacement.get("assessment")
        if not isinstance(assessment, str) or not assessment:
            raise BundleError(
                "invalid-input", "Replacement assessment must name its original report"
            )
        previous = originals.get(assessment)
        if (
            previous is None
            or previous["reference"]["role"] != original["role"]
            or replacement.get("public_handle") != previous["reference"]["producer"]
            or not isinstance(replacement.get("basis"), str)
            or not replacement["basis"].strip()
        ):
            return covered
        identifier = previous["reference"]["id"]
        if identifier in visited:
            return False
        visited.add(identifier)
        covered |= identifier == original["id"]
        current = previous


def finding_states(report, reference, *, projected=None):
    findings = report.get("findings", [])
    if not isinstance(findings, list):
        raise BundleError(
            "not-established", "Original finding rows must remain readable"
        )
    result = {}
    future = reference.get("future_findings", [])
    if not isinstance(future, list) or any(
        not isinstance(identifier, str) for identifier in future
    ):
        raise BundleError(
            "not-established", "Future findings need original identifiers"
        )
    for finding in findings:
        finding = object_value(finding, "Original assessment finding")
        identifier = finding.get("id")
        if not isinstance(identifier, str) or not identifier or identifier in result:
            raise BundleError(
                "not-established", "Original findings need unique identifiers"
            )
        status = finding.get("state", finding.get("disposition"))
        if status is not None and not isinstance(status, str):
            raise BundleError(
                "invalid-input", "Original finding state must be a string"
            )
        if identifier in future and (
            projected is None or finding_later_obligations(finding, projected)
        ):
            applicability = finding.get("applicability")
            if not (
                isinstance(applicability, str)
                and applicability.strip()
                or finding.get("scope") == "future"
                and (finding.get("basis") or finding.get("reason"))
            ):
                raise BundleError(
                    "not-established", "Future findings need original applicability"
                )
            result[identifier] = "future"
        elif (
            (
                finding.get("blocking") is False
                or finding.get("priority") == "optional"
                or status in {"optional", "nonblocking"}
            )
            and finding.get("required") is not True
            and finding.get("blocking") is not True
        ):
            result[identifier] = "informational"
        elif status in {"met", "resolved", "rejected", "not-applicable"}:
            if not (finding.get("basis") or finding.get("reason")):
                raise BundleError(
                    "not-established", "Finding settlement needs its original basis"
                )
            result[identifier] = "met"
        else:
            result[identifier] = "unmet"
    if not set(future) <= set(result):
        raise BundleError(
            "not-established", "Future finding attribution lacks original IDs"
        )
    return result


def criterion_rows(rows):
    if not isinstance(rows, list) or not rows:
        raise BundleError("not-established", "Original criterion rows are required")
    result = {}
    for row in rows:
        row = object_value(row, "Squad criterion")
        if not isinstance(row.get("id"), str) or not row["id"]:
            raise BundleError("invalid-input", "Squad criterion needs its original ID")
        if row.get("parts") is not None and not isinstance(row["parts"], list):
            raise BundleError("invalid-input", "Squad criterion parts must be a list")
        parts = row.get("parts") or [
            {"id": "whole", "state": row.get("state"), "basis": row.get("basis")}
        ]
        parts = [object_value(part, "Squad criterion part") for part in parts]
        if (row.get("state") is not None and not isinstance(row["state"], str)) or any(
            not isinstance(part.get("state"), str) for part in parts
        ):
            raise BundleError("invalid-input", "Squad criterion states must be strings")
        if row.get("state") in {"unmet", "unverified"} and all(
            part.get("state") in {"met", "not-applicable"} for part in parts
        ):
            raise BundleError(
                "not-established",
                "Compound criterion summary conflicts with its part states",
            )
        for part in parts:
            if (
                not isinstance(part.get("id"), str)
                or not part["id"]
                or not isinstance(part.get("state"), str)
            ):
                raise BundleError(
                    "invalid-input", "Squad criterion part needs ID and state"
                )
            key = (row["id"], part["id"])
            if key in result or part.get("state") not in {
                "met",
                "unmet",
                "unverified",
                "not-applicable",
            }:
                raise BundleError(
                    "not-established", "Criterion state is missing or ambiguous"
                )
            if part["state"] == "not-applicable" and not any(
                isinstance(reason, str) and reason.strip()
                for reason in (
                    part.get("basis"),
                    part.get("reason"),
                    row.get("basis"),
                    row.get("reason"),
                )
            ):
                raise BundleError(
                    "not-established",
                    "Not-applicable parts need their original applicability reason",
                )
            result[key] = part["state"]
    return result


def assessment_rows(report, scope, expected, *, member=None, validation=False):
    """Retain global states while consuming an actual scoped per-part judgment."""
    original = criterion_rows(report.get("criteria"))
    rows = {key: state for key, state in original.items() if key in expected}
    checkpoint = report.get("checkpoint_assessment")
    if checkpoint is None:
        if member is not None:
            raise BundleError(
                "not-established",
                "Member assessment needs its actual current checkpoint",
            )
        return original, rows
    checkpoint = object_value(checkpoint, "Original scoped checkpoint assessment")
    if (
        scope
        not in {
            "task-plan",
            "epic-plan",
            "epic-contribution",
            "affected-result",
            "affected-epic",
            PACKAGED_CLOSEOUT_SCOPE,
            "task-result",
            "integration",
        }
        or checkpoint.get("phase") != scope
        or not isinstance(checkpoint.get("basis"), str)
        or not checkpoint["basis"].strip()
        or not isinstance(checkpoint.get("state"), str)
        or checkpoint.get("state") not in {"met", "unmet", "unverified"}
        or not isinstance(report.get("checkpoint_result"), str)
        or report.get("checkpoint_result") not in {"pass", "fail", "inconclusive"}
    ):
        raise BundleError(
            "not-established", "Scoped assessment lacks its actual phase and judgment"
        )
    checkpoint_rows = criterion_rows(checkpoint.get("criteria"))
    if set(checkpoint_rows) != expected or not expected <= set(original):
        raise BundleError(
            "not-established", "Scoped assessment omits original due criterion parts"
        )
    if (
        validation
        or scope in {"task-result", "integration"}
        or (member is not None and scope == "epic-contribution")
    ):
        counts = {
            "due_unmet": sum(state == "unmet" for state in checkpoint_rows.values()),
            "due_unverified": sum(
                state == "unverified" for state in checkpoint_rows.values()
            ),
        }
        negative_states = {
            state
            for state in checkpoint_rows.values()
            if state in {"unmet", "unverified"}
        }
        if (
            (report["checkpoint_result"] == "pass") != (not negative_states)
            or (checkpoint["state"] == "met") != (not negative_states)
            or (negative_states and checkpoint["state"] not in negative_states)
            or (
                report["checkpoint_result"] == "inconclusive"
                and "unverified" not in negative_states
            )
            or (
                validation
                and report["checkpoint_result"] == "fail"
                and "unmet" not in negative_states
            )
            or any(
                status in {"unmet", "unverified"} and rows[key] != status
                for key, status in checkpoint_rows.items()
            )
            or any(
                field in checkpoint
                and (type(checkpoint[field]) is not int or checkpoint[field] != count)
                for field, count in counts.items()
            )
        ):
            raise BundleError(
                "not-established",
                "Checkpoint gaps are contradictory or absent from original obligations",
            )
        if member is None or scope == "integration":
            return original, rows
        applicable = {
            (row["criterion"], row["part"]): bool(row["later"] or row["gates"])
            for row in member["criteria"]
        }
        reasons = {
            (row["id"], part["id"]): part.get("applicability") or part.get("reason")
            for row in report["criteria"]
            for part in row.get("parts") or [{**row, "id": "whole"}]
        }
        for key, status in rows.items():
            if status == "unverified" and checkpoint_rows[key] in {
                "met",
                "not-applicable",
            }:
                if (
                    not applicable[key]
                    or not isinstance(reasons.get(key), str)
                    or not reasons[key].strip()
                ):
                    raise BundleError(
                        "not-established",
                        "Member passage lacks original future applicability",
                    )
                rows[key] = checkpoint_rows[key]
        return original, rows
    rows = checkpoint_rows
    applicability = {
        (row["id"], part["id"]): part.get("applicability") or part.get("reason")
        for row in report["criteria"]
        for part in row.get("parts") or [{**row, "id": "whole"}]
    }
    if any(
        original[key] in {"unmet", "unverified"}
        and state in {"met", "not-applicable"}
        and not (isinstance(applicability.get(key), str) and applicability[key].strip())
        for key, state in rows.items()
    ):
        raise BundleError(
            "not-established",
            "Future global parts lack their original scoped applicability",
        )
    if (
        report["checkpoint_result"] != "pass"
        or checkpoint.get("state") in {"unmet", "unverified"}
        or any(
            checkpoint.get(field, 0) != 0 for field in ("due_unmet", "due_unverified")
        )
    ) and all(state in {"met", "not-applicable"} for state in rows.values()):
        raise BundleError(
            "not-established", "Scoped checkpoint judgment remains unresolved"
        )
    return original, rows


def later_obligations(value, allowed):
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and item in allowed for item in value)
        and len(set(value)) == len(value)
    )


def finding_later_obligations(finding, projected):
    criterion, part = finding.get("criterion"), finding.get("part")
    return (
        isinstance(criterion, str)
        and isinstance(part, str)
        and later_obligations(
            finding.get("later_obligations"), projected.get((criterion, part), ())
        )
    )


def validation_report_basis(repository, assignment, report, ref, validation):
    assigned = original_assignment(repository, report.get("assignment"))
    if (
        not isinstance(assigned, dict)
        or assigned.get("schema") != "aquarium.assignment/v3"
        or report["target"].get("validation_scope") != validation
    ):
        return False
    work = object_value(assigned.get("work"), "Original scoped work")
    target = object_value(assigned.get("target"), "Original scoped target")
    plan = object_value(target.get("procedure_plan"), "Original scoped plan")
    squad = object_value(target.get("squad"), "Original scoped Squad target")
    return (
        assigned.get("role")
        == ("executor" if ref["role"] == "Task Operator" else "evaluator")
        and work.get("epic") == validation["epic"] == report["work"].get("epic")
        and work.get("repository")
        == assignment["work"].get("repository")
        == report["work"].get("repository")
        and work.get("display_role") == ref["role"]
        and work.get("assignment_scope")
        == report["work"].get("assignment_scope")
        == ref["scope"]
        and plan.get("entrypoint") == "epic-squad"
        and plan.get("family") == "validation"
        and plan.get("validation_scope") == validation
        and target.get("validation_scope") == validation
        and target.get("candidate", squad.get("candidate")) == ref["target"]
        and squad.get("candidate", ref["target"]) == ref["target"]
    )


def project_validation_rows(report, stage, validation, rows):
    """Use a scoped judgment only for an explicitly identified later obligation."""
    checkpoint = report.get("checkpoint_assessment")
    if checkpoint is None:
        return {}, set()
    scoped = {
        (row["id"], part["id"] if row.get("parts") else "whole"): part
        for row in checkpoint["criteria"]
        for part in row.get("parts") or [row]
    }
    stages = VALIDATION_STAGES[: VALIDATION_STAGES.index(stage) + 1]
    original = {
        (row["id"], part["id"] if row.get("parts") else "whole"): part
        for row in report["criteria"]
        for part in row.get("parts") or [row]
    }
    projected = {}
    covered = set()
    for row in validation["criteria"]:
        key = (row["criterion"], row["part"])
        if scoped[key]["state"] in {"unmet", "unverified"}:
            covered.add(key)
            continue
        due, allowed = validation_clause_ids(row, stages)
        evidence = scoped[key].get("clause_evidence")
        if (
            scoped[key]["state"] != "met"
            or not isinstance(evidence, dict)
            or set(evidence) != due
            or not all(
                isinstance(item, str) and item.strip() for item in evidence.values()
            )
        ):
            continue
        covered.add(key)
        remainder = original.get((GLOBAL_REMAINING + key[0], key[1]))
        if remainder is not None and (
            rows[key] != "met" or remainder["state"] not in {"unmet", "unverified"}
        ):
            continue
        part = original[key] if remainder is None else remainder
        reason = part.get("applicability") or part.get("reason")
        obligations = part.get("later_obligations")
        if (
            part["state"] in {"unmet", "unverified"}
            and report["verdict"] != "pass"
            and later_obligations(obligations, allowed)
            and set(obligations) == allowed
            and isinstance(reason, str)
            and reason.strip()
        ):
            rows[key] = "met"
            projected[key] = obligations
    return projected, covered


def validation_clause_ids(row, stages):
    due, later = set(), set()
    for item in row["due"] + row["later"]:
        (due if item["stage"] in stages else later).add(item["id"])
    return due, later


def original_assignment(repository, assigned):
    """Read available ordinary assignment provenance without requiring new fields."""
    if (
        isinstance(assigned, dict)
        and assigned.get("schema") != "aquarium.assignment/v3"
    ):
        reference = assigned
        assigned = None
        if isinstance(reference.get("path"), str) and isinstance(
            reference.get("sha256"), str
        ):
            path = Path(reference["path"])
            if not path.is_absolute():
                path = Path(repository) / path
            # This optional ordinary provenance is not a required Squad artifact.
            # If available, its declared identity must still agree with its bytes.
            if path.is_symlink():
                raise BundleError(
                    "not-established", "Original assignment is not a regular file"
                )
            if path.is_file():
                try:
                    raw = path.read_bytes()
                except OSError:
                    raw = None
                if raw is not None:
                    digest = reference["sha256"]
                    if not digest.startswith("sha256:"):
                        digest = "sha256:" + digest
                    if sha256(raw) != digest or (
                        "bytes" in reference and reference["bytes"] != len(raw)
                    ):
                        raise BundleError(
                            "source-drift", "Original assignment identity changed"
                        )
                    try:
                        assigned = json.loads(raw)
                    except (UnicodeError, ValueError) as error:
                        raise BundleError(
                            "not-established", "Original assignment is unreadable"
                        ) from error
                    assigned = object_value(assigned, "Original ordinary assignment")
    return assigned


def closeout_scope(repository, report, *, moved=False):
    """Resolve original purpose; generic affected-Epic metadata is not closeout."""
    target = object_value(report.get("target"), "Original assessment target")
    contexts = []
    if "squad" in target:
        contexts.append(target["squad"])
    assigned = original_assignment(repository, report.get("assignment"))
    if (
        isinstance(assigned, dict)
        and assigned.get("schema") == "aquarium.assignment/v3"
    ):
        original_target = object_value(
            assigned.get("target"), "Original closeout assignment target"
        )
        if "squad" in original_target:
            contexts.append(original_target["squad"])
    # Dispatch supplies semantic scope even when its copied work-unit metadata is
    # coarser. It cannot establish first closeout coverage across a later delta.
    work_contexts = (
        report.get("work"),
        assigned.get("work") if isinstance(assigned, dict) else None,
    )
    if moved and any(
        isinstance(work, dict)
        and work.get("assignment_scope")
        in {
            "integration",
            "epic-plan",
            "task-plan",
            "task-result",
            "epic-contribution",
            "affected-result",
        }
        for work in work_contexts
    ):
        return False
    purposes = []
    closeout_phase = False
    for context in contexts:
        if not isinstance(context, dict):
            return False
        if "candidate" in context and context["candidate"] != target.get("candidate"):
            return False
        if context.get("work_unit_kind") is not None:
            purposes.append(context["work_unit_kind"] == "epic-closeout")
        correction = context.get("correction")
        if correction is not None:
            if not isinstance(correction, dict):
                return False
            if correction.get("phase") is not None:
                purposes.append(correction["phase"] == "epic-closeout")
                closeout_phase = correction["phase"] == "epic-closeout"
    # Read all original provenance before accepting an affirmative report context.
    if False in purposes:
        return False
    if (
        moved
        and not closeout_phase
        and not any(
            isinstance(work, dict)
            and work.get("assignment_scope")
            in {"affected-epic", PACKAGED_CLOSEOUT_SCOPE}
            for work in work_contexts
        )
    ):
        return None
    return True if purposes else None


def original_reference(reference):
    return {
        key: value
        for key, value in reference.items()
        if key not in {"applicability", "applicability_evidence"}
    }


def composition(
    repository,
    assignment,
    value,
    *,
    plan_compositions=None,
    source_reader=None,
    packaged=False,
):
    """Verify a current basis; never turn a source rework verdict into a new pass."""
    value = object_value(value, "Squad composition")
    if assignment["target"]["procedure_plan"][
        "entrypoint"
    ] != "epic-squad" or assignment["authority"]["review"].get("route") not in {
        "not-required",
        "herdr",
        "mulgae",
        "subagent-review",
        "waived",
    }:
        raise BundleError(
            "incompatible",
            "Current composition belongs only to the real Squad owner and selected route",
        )
    closeout_assignment_scope = PACKAGED_CLOSEOUT_SCOPE if packaged else "affected-epic"
    squad = object_value(assignment["target"].get("squad"), "target.squad")
    phase = value.get("phase")
    if not isinstance(phase, str) or phase not in {
        "task-plan",
        "epic-plan",
        "task-result",
        "integration",
        "epic-closeout",
        "correction-group",
    }:
        raise BundleError("invalid-input", "Unknown Squad composition scope")
    plan = phase.endswith("-plan")
    target = (
        selected_plan_reference(assignment["target"])
        if plan
        else squad.get("candidate")
    )
    if (
        not target
        or (not plan and not isinstance(target, str))
        or value.get("target") != target
    ):
        raise BundleError("source-drift", "Squad composition target is not current")
    if plan:
        read_approved_plan(repository, target)
    risk = squad.get("risk")
    if (not packaged or phase in {"task-plan", "task-result"}) and (
        not isinstance(risk, str) or risk not in {"standard", "elevated"}
    ):
        raise BundleError(
            "not-established", "The Task risk and its assessment scope are required"
        )
    prepared = (
        assignment["target"]
        .get("prepared_definition", {})
        .get("coverage_plan", {})
        .get("criteria")
    )
    original = requirements(
        repository,
        assignment,
        verify_sources=prepared is None and source_reader is None,
        source_reader=source_reader,
    )
    if prepared is not None and original != prepared:
        raise BundleError(
            "source-drift", "Original requirement meaning changed after qualification"
        )
    scoped = member_scope(assignment, original)
    if prepared is not None and (
        assignment["target"]["prepared_definition"]["coverage_plan"].get("member_scope")
        != scoped
    ):
        raise BundleError(
            "source-drift", "Assessed member scope changed after preparation"
        )
    member = (
        scoped
        if squad.get("work_unit_kind") in {"member-task", "pre-validation-remediation"}
        and assignment["target"]["procedure_plan"]["family"] == "goal"
        and phase in {"task-plan", "epic-plan", "task-result"}
        else None
    )
    if member is not None:
        if value.get("member_scope") != member:
            raise BundleError(
                "not-established", "Composition lacks its actual member basis"
            )
        if phase == "task-result":
            plans = (
                plan_compositions
                if plan_compositions is not None
                else squad.get("compositions", {})
            )
            plans = object_value(plans, "Actual independent member plan bases")
            for due in ("task-plan", "epic-plan"):
                matches = [
                    row
                    for row in plans.values()
                    if isinstance(row, dict) and row.get("phase") == due
                ]
                if (
                    len(matches) != 1
                    or composition(
                        repository,
                        assignment,
                        matches[0],
                        source_reader=source_reader,
                        packaged=packaged,
                    )["status"]
                    != "ready"
                ):
                    raise BundleError(
                        "not-established",
                        "Both actual independent member plans must be ready",
                    )
    expected = {
        (key, part["id"]) for key, row in original.items() for part in row["parts"]
    }
    current = criterion_rows(value.get("criteria"))
    if set(current) != expected:
        raise BundleError(
            "not-established", "Current composition omits original criterion parts"
        )
    refs = value.get("assessments")
    if not isinstance(refs, list) or not refs:
        raise BundleError(
            "not-established", "Actual independent first assessments are required"
        )
    author_rows = squad.get("authors", [])
    if not isinstance(author_rows, list) or any(
        not isinstance(author, str) for author in author_rows
    ):
        raise BundleError("invalid-input", "Original authors must be a list of handles")
    authors = set(author_rows)
    if not authors:
        raise BundleError(
            "not-established", "Original plan and implementation authors are required"
        )
    sources, producers, gaps = {}, {}, []
    execution_records = {}
    validation = validation_scope(assignment, original)
    if validation is not None and prepared is None:
        raise BundleError(
            "not-established", "Validation scope needs its prepared original basis"
        )
    validation_parts = (
        {(row["criterion"], row["part"]) for row in validation["criteria"]}
        if validation is not None
        else set()
    )
    later_by_assessment = {}
    for ref in refs:
        ref = object_value(ref, "Squad assessment")
        identity = ref.get("id")
        if not isinstance(identity, str) or not identity or identity in sources:
            raise BundleError(
                "invalid-input", "Assessment references need unique original IDs"
            )
        report = artifact(repository, ref)
        role = ref.get("role")
        producer = ref.get("producer")
        if (
            not isinstance(role, str)
            or role not in {"Task Evaluator", "Epic Evaluator", "Task Operator"}
            or not isinstance(producer, str)
            or not producer
            or (
                packaged
                and report.get("work", {}).get("workflow_owner")
                != "aquarium:epic-squad"
            )
            or producer in authors
            or object_value(report.get("work"), "Original assessment work").get(
                "display_role"
            )
            != role
            or object_value(
                report.get("native"), "Original assessment native identity"
            ).get("public_handle")
            != producer
            or report.get("schema")
            != (
                "aquarium.executor-handoff/v3"
                if role == "Task Operator"
                else "aquarium.evaluator-assessment/v3"
            )
        ):
            raise BundleError(
                "not-established",
                "Independent original producer and role are not established",
            )
        scope = ref.get("scope")
        ref_target = ref.get("target")
        if (
            not isinstance(scope, str)
            or not (
                valid_plan_reference(ref_target)
                if plan
                else isinstance(ref_target, str)
            )
            or not isinstance(ref.get("applicability"), str)
        ):
            raise BundleError(
                "invalid-input",
                "Assessment needs exact scope, target and applicability",
            )
        execution = assessment_execution(repository, assignment, report, ref, phase)
        if execution is not None:
            execution_records[identity] = execution
        report_target = object_value(report.get("target"), "Original assessment target")
        source_target = (
            selected_plan_reference(report_target)
            if plan
            else report_target.get("candidate")
        )
        if (
            source_target != ref.get("target")
            or ref.get("applicability") not in {"current", "preserved"}
            or not ref.get("basis")
        ):
            raise BundleError(
                "not-established",
                "Assessment target or current applicability is missing",
            )
        verdict = report.get("verdict")
        if not isinstance(verdict, str) or verdict not in {
            "pass",
            "rework",
            "evidence-needed",
        }:
            raise BundleError(
                "not-established", "Original assessment verdict is unavailable"
            )
        if (
            member is not None
            and object_value(report.get("target"), "Assessment target").get(
                "member_scope"
            )
            != member
        ):
            raise BundleError(
                "source-drift", "Assessment does not cover the current member basis"
            )
        validation_report = validation is not None and scope in {
            "integration",
            "affected-epic",
            closeout_assignment_scope,
            "affected-result",
        }
        first_closeout = (
            phase == "epic-closeout"
            and role == "Epic Evaluator"
            and scope == closeout_assignment_scope
        )
        original_scope = (
            closeout_scope(repository, report, moved=source_target != target)
            if first_closeout
            else None
        )
        all_rows, rows = assessment_rows(
            report, scope, expected, member=member, validation=validation_report
        )
        projected, covered_clauses = {}, set()
        if validation_report and validation_report_basis(
            repository, assignment, report, ref, validation
        ):
            stage = "epic-closeout" if original_scope is True else "integration"
            projected, covered_clauses = project_validation_rows(
                report, stage, validation, rows
            )
        if validation_report:
            gaps.extend(
                {
                    "assessment": identity,
                    "criterion": key[0],
                    "part": key[1],
                    "reason": "missing-validation-clause-evidence",
                }
                for key in rows
                if key in validation_parts - covered_clauses
                and rows[key] in {"met", "not-applicable"}
            )
        if projected:
            later_by_assessment[identity] = [
                {"criterion": key[0], "part": key[1], "later_obligations": obligations}
                for key, obligations in projected.items()
            ]
        future_rows = ref.get("future_criteria", [])
        if not isinstance(future_rows, list) or any(
            not isinstance(identifier, str) for identifier in future_rows
        ):
            raise BundleError(
                "invalid-input", "Future criteria must retain their original IDs"
            )
        future = set(future_rows)
        extra = set(all_rows) - expected
        if validation_report:
            supported = {(GLOBAL_REMAINING + key[0], key[1]) for key in projected}
            if extra - supported:
                raise BundleError(
                    "not-established",
                    "Extra Validation rows need verified later attribution on an issued part",
                )
        elif any(key[0] not in future for key in extra):
            raise BundleError(
                "incompatible",
                "Unassigned criterion rows need explicit future-scope attribution",
            )
        negative = [
            key for key, state in rows.items() if state in {"unmet", "unverified"}
        ]
        findings = finding_states(
            report, ref, projected=projected if validation else None
        )
        due_findings = {key for key, state in findings.items() if state == "unmet"}
        scoped_future = (
            bool(projected)
            or "future" in findings.values()
            or (
                not validation
                and any(
                    state in {"unmet", "unverified"}
                    and (
                        key not in expected
                        or rows.get(key) in {"met", "not-applicable"}
                    )
                    for key, state in all_rows.items()
                )
            )
        )
        if (
            verdict != "pass"
            and not negative
            and not due_findings
            and not (
                scoped_future
                and report.get("checkpoint_result") == "pass"
                and (
                    member is None
                    or verdict != "rework"
                    or "future" in findings.values()
                )
            )
        ):
            gaps.append(
                {"assessment": identity, "reason": "unresolved-negative-verdict"}
            )
        if source_target != target and ref["applicability"] != "preserved":
            raise BundleError(
                "source-drift",
                "Changed assessment target lacks preserved-scope evidence",
            )
        if source_target != target:
            applicability = artifact(repository, ref.get("applicability_evidence"))
            if (
                applicability.get("before") != source_target
                or applicability.get("after") != target
                or applicability.get("outcome") != "pass"
                or applicability.get("preserved_scope") != scope
                or not applicability.get("checks")
                or applicability.get("unknown_impact") is not False
            ):
                raise BundleError(
                    "not-established",
                    "Changed assessment basis lacks current preserved-scope proof",
                )
        closeout_applicable = source_target == target
        if first_closeout:
            if original_scope is False or (
                validation is not None
                and (
                    original_scope is not True
                    or not validation_parts <= covered_clauses
                )
            ):
                closeout_applicable = False
            elif source_target != target:
                closeout_applicable = (
                    original_scope is True
                    and applicability.get("source_assessment")
                    == original_reference(ref)
                    and applicability.get("local_eligible") is True
                    and applicability.get("record_only") is True
                    and applicability.get("meaning_preserved") is True
                    and applicability.get("unresolved_judgment") is False
                    and bool(applicability.get("delta"))
                    and bool(applicability.get("basis"))
                )
        sources[identity] = {
            "reference": ref,
            "closeout_applicable": closeout_applicable,
            "verdict": verdict,
            "rows": rows,
            "original_criteria": copy.deepcopy(report["criteria"]),
            "original_findings": copy.deepcopy(report.get("findings", [])),
            "findings": findings,
            "native": copy.deepcopy(report["native"]),
            "scoped_pass": report.get("checkpoint_result") == "pass"
            if report.get("checkpoint_assessment") is not None
            else verdict == "pass",
        }
        producers.setdefault((role, scope), set()).add(producer)
        gaps += [
            {"assessment": identity, "criterion": key[0], "part": key[1]}
            for key in negative
        ]
        gaps += [{"assessment": identity, "finding": key} for key in due_findings]
    reviewers = 2 if risk == "elevated" or phase == "integration" else 1
    required = {
        "task-plan": [
            ("Task Evaluator", "task-plan", 1),
            ("Task Operator", "task-plan", reviewers),
        ],
        "epic-plan": [("Epic Evaluator", "epic-plan", 1)],
        "task-result": [
            ("Task Evaluator", "task-result", 1),
            ("Task Operator", "task-result", reviewers),
            ("Epic Evaluator", "epic-contribution", 1),
        ],
        "integration": [
            ("Epic Evaluator", "integration", 1),
            ("Task Operator", "integration", 2),
        ],
        "epic-closeout": [
            ("Epic Evaluator", "integration", 1),
            ("Task Operator", "integration", 2),
            ("Epic Evaluator", closeout_assignment_scope, 1),
        ],
        "correction-group": [("Epic Evaluator", "integration", 1)],
    }[phase]
    if phase == "correction-group" and not any(
        source["reference"]["role"] == "Epic Evaluator"
        and source["reference"]["scope"] == "integration"
        and (
            any(state in {"unmet", "unverified"} for state in source["rows"].values())
            or "unmet" in source["findings"].values()
        )
        for source in sources.values()
    ):
        raise BundleError(
            "not-established",
            "Correction groups retain their original integration audit obligations",
        )
    required_producers = []
    for role, scope, count in required:
        handles = producers.get((role, scope), set())
        covered = set().union(
            *(
                set(source["rows"])
                for source in sources.values()
                if (source["reference"]["role"], source["reference"]["scope"])
                == (role, scope)
            )
        )
        if len(handles) < count or covered != expected:
            raise BundleError(
                "not-established",
                "Required independent Squad assessment scope is missing",
            )
        if phase == "epic-closeout" and scope == closeout_assignment_scope:
            if not any(
                source["reference"]["role"] == role
                and source["reference"]["scope"] == scope
                and source["closeout_applicable"]
                and set(source["rows"]) == expected
                for source in sources.values()
            ):
                if validation is None:
                    raise BundleError(
                        "not-established",
                        "Final closeout needs an actual applicable Epic assessment",
                    )
                gaps.append({"reason": "missing-first-closeout-validation-coverage"})
            # Only the same logical EE lane may coincide with the integration EE.
            # Fresh independent EEs remain distinct from all integration TOs.
            required_producers.extend(
                handles - producers.get(("Epic Evaluator", "integration"), set())
            )
        else:
            required_producers.extend(handles)
    if len(set(required_producers)) != len(required_producers):
        raise BundleError(
            "incompatible",
            "One report producer cannot fill distinct independent role instances",
        )
    closures = value.get("closures", [])
    if not isinstance(closures, list):
        raise BundleError("invalid-input", "Squad closures must be a list")
    settled = set()
    for closure in closures:
        closure = object_value(closure, "Squad closure")
        if any(
            closure.get(field) is not None and not isinstance(closure[field], str)
            for field in ("assessment", "criterion", "part", "finding", "disposition")
        ):
            raise BundleError(
                "invalid-input", "Closure obligation identifiers must be strings"
            )
        key = (
            closure.get("assessment"),
            closure.get("criterion"),
            closure.get("part"),
            closure.get("finding"),
        )
        source = sources.get(key[0])
        named = key[3] is not None
        obligation = source is not None and (
            source["findings"].get(key[3]) == "unmet" and key[1:3] == (None, None)
            if named
            else source["rows"].get(key[1:3]) in {"unmet", "unverified"}
        )
        if (
            key in settled
            or source is None
            or not obligation
            or closure.get("before") != source["reference"]["target"]
            or not (
                valid_plan_reference(closure.get("after"))
                if plan
                else isinstance(closure.get("after"), str)
            )
            or closure.get("disposition")
            not in {"local-verified-fix", "affected-assessment"}
            or not closure.get("basis")
            or not closure.get("owner")
        ):
            raise BundleError(
                "not-established",
                "Closure lacks an exact original obligation and eligible delta",
            )
        proof = artifact(repository, closure.get("verification"))
        if (
            proof.get("outcome") != "pass"
            or proof.get("before") != closure["before"]
            or proof.get("after") != closure["after"]
            or proof.get("unresolved_judgment") is not False
            or not proof.get("delta")
            or not proof.get("checks")
        ):
            raise BundleError(
                "not-established", "Current finite local verification is incomplete"
            )
        carry = None
        if closure["after"] != target:
            carry = artifact(repository, closure.get("applicability_evidence"))
            original_closure = original_reference(closure)
            contextual = "before_context" in carry or "after_context" in carry
            before_context = carry.get("before_context")
            preserved_context = (
                isinstance(before_context, dict)
                and set(before_context)
                == {"inputs", "coverage", "dependencies", "environment", "judgment"}
                and all(
                    item and (not isinstance(item, str) or item.strip())
                    for item in before_context.values()
                )
                and before_context == carry.get("after_context")
                and isinstance(carry.get("checks"), list)
                and isinstance(value.get("checks"), list)
                and all(
                    isinstance(check, str)
                    and any(
                        isinstance(row, dict) and row.get("id") == check
                        for row in value["checks"]
                    )
                    for check in carry["checks"]
                )
            )
            preserved_delta = (
                preserved_context
                if contextual
                else (
                    carry.get("local_eligible") is True
                    and carry.get("record_only") is True
                )
            )
            if (
                closure.get("applicability") != "preserved"
                or carry.get("source_closure") != original_closure
                or carry.get("before") != closure["after"]
                or carry.get("after") != target
                or carry.get("current_scope") != phase
                or carry.get("outcome") != "pass"
                or carry.get("unknown_impact") is not False
                or not preserved_delta
                or carry.get("meaning_preserved") is not True
                or carry.get("unresolved_judgment") is not False
                or not carry.get("delta")
                or not carry.get("checks")
                or not carry.get("basis")
            ):
                raise BundleError(
                    "not-established",
                    "Settled closure lacks exact current applicability",
                )
        if closure["disposition"] == "local-verified-fix":
            if proof.get("local_eligible") is not True:
                raise BundleError(
                    "not-established",
                    "Local closure cannot bypass required independent judgment",
                )
        else:
            classification = object_value(
                proof.get("correction"), "Original correction classification"
            )
            due = correction_roles(classification, repository, packaged=packaged)
            identity_fields = (
                "id",
                "role",
                "producer",
                "scope",
                "target",
                "path",
                "sha256",
                "bytes",
            )
            originals = {}
            for reference in classification["original_assessments"]:
                original = sources.get(reference["id"])
                if original is None or any(
                    reference.get(field) != original["reference"].get(field)
                    for field in identity_fields
                ):
                    raise BundleError(
                        "not-established",
                        "Affected classification lacks its exact original reports",
                    )
                originals[reference["id"]] = original
            if source["reference"]["id"] not in originals:
                raise BundleError(
                    "not-established",
                    "Affected classification does not identify the original obligation",
                )
            if classification["phase"] != phase and (
                classification["phase"],
                phase,
            ) not in {
                ("correction-group", "integration"),
                ("correction-group", "epic-closeout"),
                ("integration", "epic-closeout"),
            }:
                raise BundleError(
                    "not-established",
                    "Affected correction scope differs from the current composition",
                )
            assessment_ids = proof.get("assessments")
            if not isinstance(assessment_ids, list) or any(
                not isinstance(identifier, str) for identifier in assessment_ids
            ):
                raise BundleError(
                    "invalid-input",
                    "Affected confirmation must identify its original reports",
                )
            confirmation = [sources.get(identifier) for identifier in assessment_ids]
            if not confirmation or any(source is None for source in confirmation):
                raise BundleError(
                    "not-established",
                    "Affected closure lacks original independent delta reports",
                )
            if carry is not None and (
                carry.get("preserved_scope") != classification["phase"]
                or carry.get("confirmations")
                != [original_reference(source["reference"]) for source in confirmation]
            ):
                raise BundleError(
                    "not-established",
                    "Closure applicability lacks its exact original confirmation scope and reports",
                )
            covered = {}
            for current_source in confirmation:
                ref = current_source["reference"]
                if (
                    ref["target"] != closure["after"]
                    or not current_source["scoped_pass"]
                    or (
                        current_source["findings"].get(key[3]) != "met"
                        if named
                        else current_source["rows"].get(key[1:3])
                        not in {"met", "not-applicable"}
                    )
                ):
                    raise BundleError(
                        "not-established",
                        "Affected judgment does not cover the exact corrected obligation",
                    )
                covered.setdefault((ref["role"], ref["scope"]), set()).add(
                    ref["producer"]
                )
            if any(
                len(covered.get(pair, set())) < due.count(pair) for pair in set(due)
            ):
                raise BundleError(
                    "not-established",
                    "The required affected panel or EE scope is missing",
                )
            handles = [covered[pair] for pair in set(due)]
            if len(set().union(*handles)) != sum(len(group) for group in handles):
                raise BundleError(
                    "incompatible",
                    "Affected roles require distinct independent instances",
                )
            original = source["reference"]
            owner_scope = correction_scope(
                original["role"], packaged=packaged and phase.endswith("-plan")
            )
            owner_present = any(
                current_source["reference"]["scope"] == owner_scope
                and owns_original(current_source, original, originals)
                for current_source in confirmation
            )
            if not owner_present:
                raise BundleError(
                    "not-established",
                    "The unresolved original assessor or supported replacement is missing",
                )
        settled.add(key)
    gaps = [
        gap
        for gap in gaps
        if (
            gap.get("assessment"),
            gap.get("criterion"),
            gap.get("part"),
            gap.get("finding"),
        )
        not in settled
    ]
    required_checks = squad.get("required_checks")
    if isinstance(required_checks, dict):
        required_checks = required_checks.get(phase)
    checks = value.get("checks")
    if not isinstance(required_checks, list) or not isinstance(checks, list):
        raise BundleError(
            "not-established",
            "The due check inventory and actual receipts are required",
        )
    policies = {}
    for entry in required_checks:
        if isinstance(entry, str):
            identifier, policy = entry, {"execution": "current-target"}
        else:
            policy = object_value(entry, "Due check policy")
            identifier = policy.get("id")
            if (
                not isinstance(policy.get("execution"), str)
                or policy.get("execution")
                not in {
                    "current-target",
                    "reusable",
                }
                or not policy.get("basis")
            ):
                raise BundleError(
                    "not-established", "Due check reuse policy is unknown"
                )
        if not isinstance(identifier, str) or not identifier or identifier in policies:
            raise BundleError("not-established", "Due check identities are ambiguous")
        policies[identifier] = policy
    observed = set()
    for ref in checks:
        ref = object_value(ref, "Squad check reference")
        if not isinstance(ref.get("id"), str) or not ref["id"]:
            raise BundleError("invalid-input", "Squad check needs its original ID")
        check = artifact(repository, ref)
        if (
            not check.get("target")
            or not check.get("command")
            or check.get("outcome") != "pass"
        ):
            raise BundleError(
                "not-established", "A due check is stale, missing or negative"
            )
        if check["target"] != target:
            proof = artifact(repository, ref.get("applicability_evidence"))
            before_context = object_value(
                proof.get("before_context"), "Original check execution context"
            )
            after_context = object_value(
                proof.get("after_context"), "Current comparable check context"
            )
            original_ref = {
                key: value
                for key, value in ref.items()
                if key not in {"applicability", "applicability_evidence"}
            }
            if (
                policies.get(ref.get("id"), {}).get("execution") != "reusable"
                or ref.get("applicability") != "preserved"
                or proof.get("before") != check["target"]
                or proof.get("after") != target
                or proof.get("outcome") != "pass"
                or proof.get("unknown_impact") is not False
                or proof.get("check_id") != ref.get("id")
                or proof.get("preserved_scope") != phase
                or proof.get("source_check") != original_ref
                or not proof.get("basis")
                or set(before_context)
                != {"command", "coverage", "inputs", "dependencies", "environment"}
                or before_context != after_context
                or before_context["command"] != check["command"]
                or any(
                    value is None or isinstance(value, str) and not value.strip()
                    for value in before_context.values()
                )
            ):
                raise BundleError(
                    "not-established",
                    "Prior check lacks exact current applicability or needs current execution",
                )
        observed.add(ref.get("id"))
    if not set(policies) <= observed:
        raise BundleError("not-established", "A mandatory check has not executed")
    pending = object_value(value.get("pending"), "Squad pending obligations")
    if set(pending) != {"local", "low", "blocking", "judgment"} or any(
        type(count) is not int or count < 0 for count in pending.values()
    ):
        raise BundleError(
            "not-established", "Outstanding obligation counts are incomplete"
        )
    gaps += [
        {"criterion": key[0], "part": key[1]}
        for key, state in current.items()
        if state in {"unmet", "unverified"}
    ]
    ready = not gaps and not any(pending.values())
    pending_clauses = []
    if validation is not None:
        stages = (
            VALIDATION_STAGES[:2] if phase == "epic-closeout" else VALIDATION_STAGES[:1]
        )
        for row in validation["criteria"]:
            _, later = validation_clause_ids(row, stages)
            if later:
                pending_clauses.append(
                    {
                        "criterion": row["criterion"],
                        "part": row["part"],
                        "later_obligations": sorted(later),
                    }
                )
    return {
        "status": "ready" if ready else "unresolved",
        "phase": phase,
        "target": target,
        **({"member_scope": copy.deepcopy(member)} if member is not None else {}),
        "original_verdicts": {
            key: source["verdict"] for key, source in sources.items()
        },
        "original_criteria": {
            key: source["original_criteria"] for key, source in sources.items()
        },
        "original_findings": {
            key: source["original_findings"] for key, source in sources.items()
        },
        "whole_epic_confirmation": "pending"
        if phase == "correction-group" or pending_clauses
        else None,
        **(
            {"pending_validation_clauses": pending_clauses}
            if validation is not None
            else {}
        ),
        **(
            {"later_obligations": copy.deepcopy(later_by_assessment)}
            if later_by_assessment
            else {}
        ),
        "assessments": copy.deepcopy(refs),
        "closures": copy.deepcopy(closures),
        "checks": copy.deepcopy(checks),
        "current_criteria": copy.deepcopy(value["criteria"]),
        "pending": copy.deepcopy(pending),
        "gaps": gaps,
        "new_evaluator_verdict": None,
        "additional_review": assignment["authority"]["review"]["route"],
        "role_execution": execution_records,
        "native_values": {
            "composition-scope": phase,
            "composition-goal-outcome": "achieved"
            if ready and not phase.endswith("plan") and phase != "correction-group"
            else "not-achieved",
            "composition-unmet": sum(state == "unmet" for state in current.values()),
            "composition-unverified": sum(
                state == "unverified" for state in current.values()
            ),
            "pending-local": pending["local"],
            "pending-low": pending["low"],
            "current-blockers": pending["blocking"] + len(gaps),
            "pending-judgment": pending["judgment"],
            "composition-current": {"outcome": "pass" if ready else "fail"},
        },
    }


def composition_record(
    repository,
    assignment,
    value,
    *,
    availability=True,
    source_reader=None,
    packaged=False,
):
    """Expose failed consumption for native recording without inventing counts."""
    try:
        current = composition(
            repository,
            assignment,
            value,
            source_reader=source_reader,
            packaged=packaged,
        )
        if availability:
            current["native_values"]["composition-evidence"] = "established"
        return {"composition": current}
    except BundleError as error:
        if not availability:
            raise
        phase = value.get("phase") if isinstance(value, dict) else None
        native = {
            "composition-evidence": "unavailable",
            "composition-current": {"outcome": "inconclusive"},
            "composition-goal-outcome": "not-achieved",
        }
        if isinstance(phase, str) and phase in {
            "task-plan",
            "epic-plan",
            "task-result",
            "integration",
            "correction-group",
            "epic-closeout",
        }:
            native["composition-scope"] = phase
        return {
            "composition_error": {
                "code": error.code,
                "message": str(error),
                "details": copy.deepcopy(error.details),
                "phase": phase,
                "target": value.get("target") if isinstance(value, dict) else None,
                "basis": copy.deepcopy(value),
                "criterion_counts": None,
                "native_values": native,
            }
        }


def assignments(
    assignment, node, role, effects=(), *, reentry=False, role_slots=None, binding=None
):
    """Return direct assignment scopes; the Coordinator launches and joins them."""
    from adaptive_admission import squad_package_binding

    family = (
        binding["family"]
        if binding is not None and squad_package_binding(binding)
        else None
    )
    if role_slots is None:
        return _assignment_scopes(
            assignment, node, role, effects, reentry, family=family
        )
    selected = [(slot["role"], slot["scope"]) for slot in role_slots]
    if role == "executor":
        return selected
    due = _assignment_scopes(assignment, node, role, effects, reentry, family=family)
    if any(pair not in selected for pair in due):
        raise BundleError(
            "not-established", "Slots must preserve all original assessment scopes"
        )
    return due + [pair for pair in selected if pair[0] == "Support Operator"]


def select_reentry_seats(assignment, seats, reentry):
    """Restore explicit due seat numbers and prove each omitted assessment."""
    requested = reentry.get("assessments")
    if not isinstance(requested, list):
        raise BundleError("invalid-input", "Re-entry assessments must name exact seats")
    selected = set()
    for row in requested:
        matches = [
            seat
            for seat in seats
            if isinstance(row, list)
            and len(row) in (2, 3)
            and (len(row) == 2 or type(row[2]) is int)
            and tuple(row) == seat[: len(row)]
        ]
        if len(matches) != 1 or matches[0] in selected:
            raise BundleError(
                "incompatible", "Re-entry assessment needs one exact, distinct due seat"
            )
        selected.add(matches[0])
    omitted = set(seats) - selected
    retained_keys = set()
    if omitted:
        retained_keys = _require_reentry_originals(
            assignment,
            omitted,
            reentry.get("original_evidence"),
            partial=bool(selected),
        )
    return [seat for seat in seats if seat in selected], retained_keys


def _require_reentry_originals(assignment, omitted, references, *, partial):
    from adaptive_roles import retained_assessment_actor_keys

    if not isinstance(references, list) or len(references) != len(omitted):
        raise BundleError(
            "not-established",
            "Omitted re-entry seats need applicable originals for each seat",
        )
    work = assignment["work"]
    squad = assignment["target"]["squad"]
    correction = squad.get("correction", {})
    original_ids = set()
    producers = set()
    retained_keys = set()
    for ref in references:
        report = artifact(work["repository"], ref)
        original = (
            original_assignment(work["repository"], report.get("assignment")) or {}
        )
        report_work = object_value(report.get("work"), "Original assessment work")
        orig_target = object_value(
            original.get("target"), "Original assessment assignment target"
        )
        original_profile = object_value(
            orig_target.get("role_execution"), "Original assessment seat profile"
        )
        report_target = object_value(report.get("target"), "Original assessment target")
        role, scope, instance = (
            report_work.get("display_role"),
            report_work.get("assignment_scope"),
            original_profile.get("instance"),
        )
        if (
            not isinstance(role, str)
            or not isinstance(scope, str)
            or type(instance) is not int
        ):
            raise BundleError(
                "not-established", "Original assessment lacks an exact seat"
            )
        native = object_value(report.get("native"), "Original assessment identity")
        producer = native.get("public_handle")
        plan = correction.get("phase", scope).endswith("-plan")
        if plan:
            current = selected_plan_reference(assignment["target"])
            source = selected_plan_reference(report_target)
            issued = selected_plan_reference(orig_target)
        else:
            current = squad.get("candidate")
            source = report_target.get("candidate")
            issued = orig_target.get("squad", {}).get("candidate")
        seat = role, scope, instance
        if seat not in omitted:
            affected = correction_scope(role)
            if any(
                original_reference(ref) == original_reference(row)
                for row in correction.get("original_assessments", [])
            ):
                seat = role, affected, instance
        if (
            seat not in omitted
            or not isinstance(ref.get("id"), str)
            or not ref["id"]
            or ref["id"] in original_ids
            or not isinstance(producer, str)
            or not producer
            or producer in producers
            or ref.get("producer") != producer
            or ref.get("role") != role
            or ref.get("scope") != scope
            or report.get("schema")
            != (
                "aquarium.executor-handoff/v3"
                if role == "Task Operator"
                else "aquarium.evaluator-assessment/v3"
            )
            or report.get("checkpoint_result", report.get("verdict")) != "pass"
            or any(
                original.get("work", {}).get(key) != report_work.get(key)
                for key in (
                    "repository",
                    "epic",
                    "task",
                    "display_role",
                    "assignment_scope",
                )
            )
            or any(
                report_work.get(key) != work.get(key)
                for key in ("repository", "epic", "task")
            )
            or original.get("authority", {}).get("effects") != []
            or report_target.get("role_execution") != original_profile
            or original_profile != execution_profile(original, role, scope, instance)
            or (not plan and not isinstance(current, str))
            or not current
            or (not plan and not isinstance(source, str))
            or not source
            or issued != source
            or ref.get("target") != source
            or ref.get("applicability") not in ("current", "preserved")
            or not ref.get("basis")
        ):
            raise BundleError(
                "not-established",
                "Omitted re-entry seat lacks its attributed applicable original",
            )
        if source != current:
            proof = artifact(work["repository"], ref.get("applicability_evidence"))
            if (
                ref["applicability"] != "preserved"
                or proof.get("before") != source
                or proof.get("after") != current
                or proof.get("outcome") != "pass"
                or proof.get("preserved_scope") != scope
                or proof.get("source_assessment") != original_reference(ref)
                or not proof.get("checks")
                or proof.get("unknown_impact") is not False
            ):
                raise BundleError(
                    "not-established",
                    "Omitted re-entry seat lacks preserved-scope proof",
                )
        omitted.remove(seat)
        original_ids.add(ref["id"])
        producers.add(producer)
        if partial:
            keys = retained_assessment_actor_keys(native, original_profile["route"])
            if retained_keys & keys:
                raise BundleError(
                    "not-established",
                    "Retained original assessors must have distinct actual instances",
                )
            retained_keys.update(keys)
    return retained_keys


def _assignment_scopes(assignment, node, role, effects, reentry, *, family=None):
    squad = object_value(assignment["target"].get("squad"), "target.squad")
    resolve_profiles(squad.get("profiles", {}))
    support = squad.get("support_assignments", {})
    if node in support:
        if (
            role != "executor"
            or set(effects) & {"work", "covered-work"}
            or not isinstance(support[node], str)
            or not support[node].strip()
        ):
            raise BundleError(
                "incompatible",
                "Support assignment must be an explicit factual execution scope without product writes",
            )
        return [("Support Operator", support[node])]
    phases = {
        **(PACKAGED_ASSESSMENT_PHASES[family] if family else ASSESSMENT_PHASES),
        **assignment["target"]["procedure_plan"].get("squad_phases", {}),
    }
    scope = phases.get(node)
    correction = squad.get("correction")
    if (
        reentry
        and scope in {"task-plan", "epic-plan"}
        and isinstance(correction, dict)
        and correction.get("phase") == scope
    ):
        due = correction_roles(
            correction, assignment["work"]["repository"], packaged=family == "goal"
        )
        if family == "goal":
            # Goal carries separate Task and Epic plan assessment Actions.
            return [pair for pair in due if pair[1] == scope]
        return due
    if scope == "affected-result":
        return correction_roles(
            squad.get("correction"), assignment["work"]["repository"]
        )
    if scope is None:
        if role == "evaluator":
            raise BundleError(
                "not-established", "The Squad evaluator's actual scope is not mapped"
            )
        return [("Task Operator", node)]
    risk_required = (
        scope in {"task-plan", "task-result"} if family else scope != "epic-plan"
    )
    risk = squad.get("risk")
    if risk_required and (
        not isinstance(risk, str) or risk not in {"standard", "elevated"}
    ):
        raise BundleError(
            "not-established", "Current Task risk is required before panel dispatch"
        )
    return _panel_scopes(scope, risk, packaged=family is not None)


def _panel_scopes(scope, risk, *, packaged=False):
    if scope == "epic-plan" or (
        packaged and scope not in {"task-plan", "task-result", "integration"}
    ):
        return [("Epic Evaluator", scope)]
    roles = [("Epic Evaluator" if scope == "integration" else "Task Evaluator", scope)]
    roles += [("Task Operator", scope)] * (
        2 if risk == "elevated" or scope == "integration" else 1
    )
    if scope == "task-result" and not packaged:
        roles.append(("Epic Evaluator", "epic-contribution"))
    return roles


def commit_handoff(repository, value, *, packaged=None):
    """Consume exact acceptance and an existing grant without executing a commit."""
    return verify_commit_basis(repository, value, packaged=packaged)


def verify_commit_basis(repository, value, *, verified_existing=False, packaged=None):
    """Read the exact composition under a fresh or already-consumed grant."""
    value = object_value(value, "Squad commit input")
    from adaptive_execution import (
        EPIC_COMMIT_GRANT_KINDS,
        ordinary,
        require_exact_acceptance_grant,
    )
    from adaptive_roles import claims_epic_package, epic_assignment_binding

    assignment = ordinary(object_value(value.get("assignment"), "Squad invocation"))
    if (
        assignment["target"]["procedure_plan"]["entrypoint"] != "epic-squad"
        or assignment["work"].get("workflow_owner", "aquarium:epic-squad")
        != "aquarium:epic-squad"
    ):
        raise BundleError(
            "incompatible", "Squad commit consumption requires its real owner"
        )
    if claims_epic_package(assignment):
        if epic_assignment_binding(assignment) is None:
            raise BundleError(
                "incompatible", "Squad commit has a different packaged binding"
            )
        packaged = True
    elif packaged is None:
        packaged = False
    recovery = assignment["target"].get("applied_source_context")
    source_reader = None
    if recovery is not None:
        from adaptive_finalization import approved_original_sources

        def recover():
            return approved_original_sources(
                Path(repository).resolve(), assignment, recovery
            )

        source_reader, source_context = recover()
    current = composition(
        repository,
        assignment,
        value.get("composition"),
        plan_compositions=value.get("plan_compositions"),
        source_reader=source_reader,
        packaged=packaged,
    )
    if current["status"] != "ready" or current["phase"].endswith("plan"):
        raise BundleError(
            "not-established", "Exact current completion composition is not ready"
        )
    work_kind = assignment["target"]["squad"].get("work_unit_kind")
    due_phase = {
        "member-task": "task-result",
        "pre-validation-remediation": "task-result",
        "validation-remediation": "correction-group",
        "epic-closeout": "epic-closeout",
    }.get(work_kind)
    if due_phase is None or current["phase"] != due_phase:
        raise BundleError(
            "not-established", "Completion scope does not match the current work unit"
        )
    acceptance = object_value(value.get("acceptance"), "Squad exact acceptance")
    grant = object_value(value.get("grant"), "Squad commit grant")
    closeout = work_kind == "epic-closeout"
    grant_acceptance = acceptance
    if (
        closeout
        and grant.get("kind") == "conditional-closeout"
        and acceptance.get("decision") == "accepted"
    ):
        grant_acceptance = {**acceptance, "decision": "approved"}
    require_exact_acceptance_grant(
        grant_acceptance,
        grant,
        assignment["authority"].get("commit_grants", []),
        target=current["target"],
        owner="aquarium:epic-squad",
        epic=assignment["work"].get("epic"),
        task=assignment["work"].get("task"),
        kind=EPIC_COMMIT_GRANT_KINDS.get(work_kind),
        closeout=closeout,
        verified_existing=verified_existing,
    )
    if work_kind in {"member-task", "pre-validation-remediation"}:
        plans = object_value(
            value.get("plan_compositions"), "Current independent plan bases"
        )
        for scope in ("task-plan", "epic-plan"):
            plan = composition(
                repository,
                assignment,
                plans.get(scope),
                source_reader=source_reader,
                packaged=packaged,
            )
            if plan["phase"] != scope or plan["status"] != "ready":
                raise BundleError(
                    "not-established",
                    "Both actual independent plan scopes remain due before commit",
                )
    review = artifact(repository, acceptance.get("product_review"))
    if (
        review.get("target") != current["target"]
        or review.get("actor") != "Coordinator"
        or review.get("verdict") != "pass"
        or not review.get("basis")
    ):
        raise BundleError(
            "not-established", "Current Coordinator product review is required"
        )
    for field in ("lifecycle_decision", "record_decision", "release_note_decision"):
        if not acceptance.get(field):
            raise BundleError(
                "not-established", "Exact closeout decisions must accompany acceptance"
            )
    route = current["additional_review"]
    review_due = True
    source_review = None
    if current["phase"] == "correction-group" and route != "not-required":
        boundary = artifact(repository, value.get("review_boundary"))
        if (
            boundary.get("target") != current["target"]
            or boundary.get("phase") != "correction-group"
            or boundary.get("route") != route
            or type(boundary.get("due")) is not bool
            or not boundary.get("authority")
            or not boundary.get("basis")
            or boundary.get("whole_epic_confirmation") != "pending"
        ):
            raise BundleError(
                "not-established",
                "The actual correction-group review boundary is unknown",
            )
        review_due = boundary["due"]
        if not review_due:
            if any(
                value.get(field) is not None
                for field in (
                    "technical_review",
                    "assessment_ordinal",
                    "assessment_kind",
                    "provider_operation",
                )
            ):
                raise BundleError(
                    "incompatible",
                    "A pending whole-Epic review has no current group operation",
                )
            source_review = value.get("source_review")
            if source_review is not None:
                source_review = object_value(source_review, "Original source review")
                if (
                    source_review.get("route") != route
                    or source_review.get("operation") not in {"complete", "waived"}
                    or type(source_review.get("ordinal")) is not int
                    or source_review["ordinal"] < 1
                    or not source_review.get("target")
                    or not source_review.get("original_verdict")
                    or not source_review.get("authority")
                ):
                    raise BundleError(
                        "not-established",
                        "Source review history lacks its original operation",
                    )
                artifact(repository, source_review.get("evidence"))
    if route == "not-required":
        if (
            value.get("assessment_ordinal") is not None
            or value.get("provider_operation") is not None
            or value.get("technical_review") is not None
        ):
            raise BundleError(
                "incompatible",
                "No additional technical review has no provider operation or ordinal",
            )
    elif review_due:
        technical = object_value(
            value.get("technical_review"), "Selected technical review"
        )
        ordinal = value.get("assessment_ordinal")
        if (
            technical.get("route") != route
            or not isinstance(technical.get("target"), str)
            or not technical["target"]
            or not technical.get("original_verdict")
            or value.get("provider_operation")
            != ("waived" if route == "waived" else "complete")
            or type(ordinal) is not int
            or ordinal < 1
            or value.get("assessment_kind")
            != ("work-unit" if ordinal <= 3 else "remediation-confirmation")
            or not technical.get("authority")
        ):
            raise BundleError(
                "not-established",
                "Selected technical review must retain its actual operation, target and ordinal",
            )
        artifact(repository, technical.get("evidence"))
        completion = object_value(
            technical.get("completion"), "Selected technical review current completion"
        )
        if set(completion) != {
            "unmet",
            "unverified",
            "blocking",
            "local",
            "low",
        } or any(type(count) is not int or count != 0 for count in completion.values()):
            raise BundleError(
                "not-established",
                "Selected technical review has unresolved current obligations",
            )
        if technical["target"] != current["target"]:
            bridge = artifact(repository, technical.get("local_settlement"))
            if (
                bridge.get("before_target") != technical["target"]
                or bridge.get("after_target") != current["target"]
                or bridge.get("coverage_relationship")
                != "review-predates-local-correction"
                or bridge.get("source_review") != technical["evidence"]
                or bridge.get("source_verdict") != technical["original_verdict"]
                or bridge.get("all_blocking_obligations_local") is not True
                or bridge.get("completion") != completion
                or not bridge.get("permitted_delta")
            ):
                raise BundleError(
                    "not-established",
                    "Older technical review lacks an exact eligible current settlement bridge",
                )
            verification = artifact(repository, bridge.get("verification"))
            if (
                verification.get("before") != technical["target"]
                or verification.get("after") != current["target"]
                or verification.get("outcome") != "pass"
                or not verification.get("checks")
            ):
                raise BundleError(
                    "not-established",
                    "Technical settlement verification is stale, missing or negative",
                )
    if recovery is not None and recover()[1] != source_context:
        raise BundleError(
            "source-drift",
            "Approved original source context changed during commit consumption",
        )
    return {
        **(
            {"applied_source_context": copy.deepcopy(source_context)}
            if recovery is not None
            else {}
        ),
        "workflow_owner": "aquarium:epic-squad",
        "work": copy.deepcopy(assignment["work"]),
        "accepted_target": current["target"],
        "acceptance": copy.deepcopy(acceptance),
        "grant": copy.deepcopy(grant),
        "current_composition": current,
        "role_profiles": copy.deepcopy(
            assignment["target"]["squad"].get("profiles", {})
        ),
        "role_execution": copy.deepcopy(current["role_execution"]),
        "review_route": assignment["authority"]["review"]["route"],
        "assessment_ordinal": None
        if route == "not-required" or not review_due
        else value.get("assessment_ordinal"),
        "provider_operation": "not-required"
        if route == "not-required"
        else value.get("provider_operation")
        if review_due
        else "not-due",
        "assessment_kind": value.get("assessment_kind")
        if route != "not-required" and review_due
        else None,
        "review_boundary": copy.deepcopy(value.get("review_boundary")),
        "source_review": copy.deepcopy(source_review),
        "technical_review": copy.deepcopy(value.get("technical_review")),
        "effects": [],
        "next_owner": "Coordinator task-commit",
    }


def design_return(assignment, design, application):
    """Carry a bounded new-feature caller back to its original collaboration owner."""
    from adaptive_design import document_acceptance

    caller = object_value(design.get("caller"), "Design collaboration caller")
    if caller.get("workflow_owner") not in {
        "aquarium:epic-handler",
        "aquarium:epic-squad",
    }:
        raise BundleError(
            "incompatible", "Unknown collaboration owner in Design return"
        )
    work = assignment["work"]
    if any(
        caller.get(key) != work.get(key) for key in ("repository", "roadmap", "epic")
    ):
        raise BundleError(
            "incompatible",
            "Design return changed its original repository, roadmap or Epic",
        )
    if caller.get("mode") not in {"execute", "plan-only", "plan-handoff", "resume"}:
        raise BundleError("invalid-input", "Original collaboration mode is required")
    if not isinstance(caller.get("profiles", {}), dict):
        raise BundleError(
            "invalid-input",
            "Preserve supplied profile fields and omissions as an object",
        )
    if caller["workflow_owner"] == "aquarium:epic-squad":
        resolve_profiles(caller.get("profiles", {}))
    if application.get("status") != "verified-applied":
        state = "design-delivery-pending"
    elif "document_write" in assignment["authority"] and not document_acceptance(
        application.get("targets", {}),
        assignment["authority"].get("document_acceptance"),
    ):
        state = "document-review-required"
    elif type(design.get("commit_required")) is not bool:
        state = "delivery-input-commit-policy-required"
    elif design["commit_required"] and not design.get("delivery_commit"):
        state = "delivery-input-commit-required"
    else:
        state = "new-conversation-required"
    request = f"${caller['workflow_owner']} repository={caller['repository']} roadmap={caller['roadmap']} epic={caller['epic']} mode={caller['mode']}"
    if caller.get("profiles"):
        request += " profiles=" + json.dumps(
            caller["profiles"], ensure_ascii=False, sort_keys=True
        )
    return {
        "status": state,
        "caller": copy.deepcopy(caller),
        "profiles": copy.deepcopy(caller.get("profiles", {})),
        "delivery_commit": design.get("delivery_commit"),
        "request": request,
        "automatic_delivery": False,
        "delivery_input_commit_authority": "separate",
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Verify an ordinary Squad commit composition without native discovery or mutation."
    )
    parser.add_argument("--repository", required=True)
    parser.add_argument("--handoff", required=True)
    args = parser.parse_args()
    try:
        value = json.loads(Path(args.handoff).read_text())
        result = commit_handoff(args.repository, value)
    except (
        BundleError,
        OSError,
        UnicodeError,
        ValueError,
        KeyError,
        TypeError,
    ) as error:
        print(
            json.dumps(
                {
                    "status": getattr(error, "code", "invalid-input"),
                    "message": str(error),
                }
            )
        )
        return 2
    print(json.dumps({"status": "verified", **result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def scoped_squad_planning_approval(repository, assignment, binding):
    """Pin both packaged v3 choices to the original P06 plan approval."""
    from adaptive_admission import installed_package, read_pair_package
    from adaptive_bundles import canonical_json
    from adaptive_definitions import definition_id
    from adaptive_native_runtime import require

    plan = selected_plan_reference(assignment["target"])
    approvals = [
        row
        for row in assignment["authority"].get("user_directions", [])
        if row.get("source") == "user"
        and row.get("decision") == "approved"
        and plan is not None
        and row.get("plan") == plan
        and isinstance(row.get("planning_basis"), dict)
    ]
    require(
        len(approvals) == 1,
        "Original Squad P06 approval is missing",
        "authority-required",
    )
    approval = approvals[0]
    raw = read_approved_plan(repository, plan)
    require(
        approval.get("plan_sha256") == sha256(raw)
        and approval.get("plan_bytes") == len(raw),
        "Approved Squad P06 plan bytes changed",
        "source-drift",
    )
    for family in ("goal", "validation"):
        record = installed_package(
            f"adaptive/reusable/epic-squad-{family}-v3.yaml", generation=3
        )
        base, group, packaged = read_pair_package(record)
        expected = {
            "family": family,
            "source_sha256": sha256(base),
            "group_source_sha256": sha256(group),
            "binding_sha256": sha256(canonical_json(packaged)),
            "bundle_id": definition_id(packaged),
            "native": {key: packaged[key] for key in ("base", "group")},
            "review_route": assignment["authority"]["review"]["route"],
        }
        approved = approval["planning_basis"].get(family, {})
        require(
            all(approved.get(key) == value for key, value in expected.items())
            and (binding["family"] != family or binding == packaged),
            "Squad P06 did not approve the exact retained v3 pair",
            "source-drift",
        )
    return approval


def scoped_squad_reports(slots, reports, candidate, *, verify, writers=()):
    """Match each qualified independent seat to its exact original report."""
    from adaptive_native_runtime import require
    from adaptive_roles import actor_keys, validate_independent_seats

    require(
        isinstance(reports, dict)
        and set(reports) == {slot["selector"] for slot in slots},
        "Qualified Squad reports are missing",
    )
    actors = []
    originals = {}
    for slot in slots:
        row = reports[slot["selector"]]
        require(
            isinstance(row, dict)
            and row.get("candidate") == candidate
            and row.get("role") == slot["role"]
            and isinstance(row.get("actor"), str)
            and row["actor"].strip()
            and isinstance(row.get("original_digest"), str)
            and row["original_digest"].startswith("sha256:"),
            "Squad assessment is stale, incomplete or not independent",
            "not-established",
        )
        actor, original = verify(slot, row)
        require(
            isinstance(actor, dict) and actor.get("public_handle") == row["actor"],
            "Squad report does not name its original observed actor",
            "not-established",
        )
        actors.append(actor)
        originals[slot["selector"]] = original
    validate_independent_seats(set(), actors, [])
    for writer in writers:
        try:
            author_keys = actor_keys(writer)
        except ValueError as error:
            raise BundleError(
                "not-established", "Retained Writer identity is unavailable"
            ) from error
        validate_independent_seats(author_keys, actors, [writer])
    return originals


def scoped_verified_existing(acceptance, receipt, candidate):
    """Read-only resolution still needs current acceptance and original authority."""
    from adaptive_native_runtime import require

    require(
        isinstance(acceptance, dict)
        and acceptance.get("source") == "user"
        and acceptance.get("decision") == "accepted"
        and acceptance.get("mode") == "verified-existing"
        and acceptance.get("candidate") == candidate
        and isinstance(receipt, dict)
        and receipt.get("candidate") == candidate
        and receipt.get("tree") == acceptance.get("tree")
        and receipt.get("paths") == acceptance.get("paths")
        and isinstance(receipt.get("original_authority"), str)
        and bool(receipt["original_authority"].strip())
        and isinstance(receipt.get("commit"), str)
        and receipt.get("verified") is True,
        "Verified-existing needs current acceptance and the original authorized commit",
        "authority-required",
    )
