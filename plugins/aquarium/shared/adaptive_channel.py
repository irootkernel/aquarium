"""Plan and reconcile Squad Channel operations from caller-owned observations."""

import json
import math
import sys
from copy import deepcopy
from hashlib import sha256
from posixpath import isabs
from unicodedata import category
from uuid import UUID

MAX_SAFE_INTEGER = (1 << 53) - 1
ROLES = {
    "Coordinator": "main",
    "Epic Evaluator": "judge",
    "Task Evaluator": "judge",
    "Release Evaluator": "judge",
    "Task Operator": "worker",
    "Release Executor": "worker",
    "Support Operator": "worker",
}
TUI_ADDRESS = ("herdr_session", "pane", "occupant")
ACTOR_FIELDS = ("public_handle", "runtime_session", *TUI_ADDRESS)
MESSAGE_KINDS = ("report", "question", "relay_request")
TOOL_OPTIONS = {
    "channel_create": ("name",),
    "channel_show": ("channel",),
    "channel_add": ("channel", "handle"),
    "channel_remove": ("channel", "handle"),
    "channel_messages": ("channel",),
    "channel_close": ("channel",),
}
OPERATION_FIELDS = {
    "ref",
    "invocation_id",
    "installation",
    "actor",
    "cwd",
    "transport",
    "tool",
    "arguments",
    "argv",
    "subject",
}
RECOVERY_REASON = "outcome-unknown"
NATIVE_REFUSAL_EXITS = {
    "CHN_INVALID_INPUT": 64,
    "CHN_TOO_LARGE": 65,
    "CHN_CLOSED": 65,
    "CHN_NOT_FOUND": 66,
    "CHN_MESSAGE_NOT_FOUND": 66,
    "CHN_PARTICIPANT_NOT_FOUND": 66,
    "STORAGE_INSPECTION_UNAVAILABLE": 75,
    "SERVICE_PAUSED": 75,
    "CONFIG_CONFLICT": 75,
    "VAULT_INTEGRITY_ERROR": 73,
    "NOT_INITIALIZED": 78,
    "CONFIG_INVALID": 78,
    "STORAGE_MIGRATION_REQUIRED": 78,
    "STORAGE_SCHEMA_UNSUPPORTED": 78,
    "VAULT_SCHEMA_UNSUPPORTED": 78,
}
READ_REFUSAL_EXITS = {
    "STORAGE_INTEGRITY_ERROR": 73,
    "CONTENT_CORRUPTED": 73,
    "CONTENT_MATERIALIZING": 75,
}


def _record(value, label):
    if not isinstance(value, dict):
        raise TypeError(f"{label} must be an object")
    return value


def _choice(value, choices, label):
    if value not in choices:
        raise ValueError(f"Unsupported {label}")
    return value


def _known(value):
    return isinstance(value, str) and value.strip().casefold() not in ("", "unknown")


def _bounded_integer(value, minimum=0, maximum=MAX_SAFE_INTEGER):
    return type(value) is int and minimum <= value <= maximum


def _valid_handle(value):
    # Sorage v0.1.4 counts Unicode scalars and preserves the exact handle.
    return (
        isinstance(value, str)
        and 1 <= len(value) <= 64
        and all(category(char) not in ("Cc", "Cs", "Zl", "Zp") for char in value)
        and len(value.encode("utf-8")) <= 256
    )


def _handle(value):
    if not _valid_handle(value):
        raise ValueError("Expected a Sorage participant handle")
    return value


def _uuid(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = UUID(value)
    except ValueError:
        return False
    return str(parsed) == value and parsed.version in (1, 2, 3, 4, 5)


def _result(state, status, reason, *, operation=None, native=None):
    return deepcopy(
        {
            **state,
            "status": status,
            "reason": reason,
            "operation": operation,
            "native": native,
        }
    )


def _context(invocation, channel, pending):
    _record(invocation, "Invocation")
    if not _known(invocation.get("id")):
        raise ValueError("Invocation needs its original ID")
    _choice(invocation.get("contract"), ("channel", "retained"), "Channel contract")
    _choice(
        invocation.get("history"), ("never-created", "retained", "unknown"), "history"
    )
    _choice(
        invocation.get("disposition"),
        ("active", "stopped-resumable", "terminal"),
        "invocation disposition",
    )
    if channel is not None:
        _record(channel, "Channel")
        if (
            not _uuid(channel.get("id"))
            or not all(
                _known(channel.get(key)) for key in ("name", "installation", "actor")
            )
            or not _valid_handle(channel.get("main"))
        ):
            raise ValueError("Channel needs its native identity")
        _choice(channel.get("state"), ("open", "missing", "closed"), "Channel state")
        participants = _record(channel.get("participants"), "Channel participants")
        for handle, participant in participants.items():
            _handle(handle)
            _record(participant, "Channel participant")
            if participant.keys() != {"role", "runtime", "status"}:
                raise ValueError("Channel participant needs role, runtime and status")
            _choice(
                participant.get("role"), ("main", "judge", "worker"), "Channel role"
            )
            _choice(
                participant.get("status"), ("active", "removed"), "participant state"
            )
            if (participant["role"] == "main") != (handle == channel["main"]):
                raise ValueError("Channel must have exactly one main participant")
        if participants.get(channel["main"]) != {
            "role": "main",
            "runtime": None,
            "status": "active",
        }:
            raise ValueError("Channel needs its active main participant")
    if pending is not None:
        _record(pending, "Pending Channel call")
        if pending.get("kind") != "sorage-channel":
            raise ValueError("Expected a pending Sorage Channel call")
        _operation(pending.get("operation"))
    return {"invocation": invocation, "channel": channel, "pending": pending}


def _operation(value):
    operation = _record(value, "Channel call")
    if operation.keys() != OPERATION_FIELDS or not all(
        _known(operation[key])
        for key in ("ref", "invocation_id", "installation", "actor", "cwd", "tool")
    ):
        raise ValueError("Channel call needs its exact descriptor")
    _choice(operation["tool"], TOOL_OPTIONS, "Sorage Channel tool")
    _choice(operation["transport"], ("mcp", "cli"), "transport")
    _record(operation["arguments"], "Native arguments")
    _record(operation["subject"], "Call subject")
    return operation


def _channel_scope(state):
    invocation = state["invocation"]["id"]
    channel, pending = state["channel"], state["pending"]
    return (
        (channel is None or channel.get("invocation_id") == invocation)
        and (pending is None or pending["operation"]["invocation_id"] == invocation)
        and (
            channel is None
            or pending is None
            or all(
                pending["operation"][key] == channel[key]
                for key in ("installation", "actor")
            )
        )
    )


def _cli_argv(executable, tool, arguments):
    positionals = TOOL_OPTIONS[tool]
    options = []
    for key, value in arguments.items():
        if key in positionals:
            continue
        if value is True:
            options.append(f"--{key}")
        elif value is not False:
            options.append(f"--{key}={value}")
    return [
        executable,
        "channel",
        tool.removeprefix("channel_"),
        *options,
        "--json",
        "--",
        *(arguments[key] for key in positionals),
    ]


def _transport(admission):
    if admission["authorized"] is False:
        return None, "not-authorized"

    mcp = _record(admission.get("mcp"), "MCP capability")
    if mcp.get("status") == "denied":
        return None, "permission-denied"
    if not _known(mcp.get("evidence")):
        return None, "transport-unavailable"
    if mcp.get("status") == "available":
        return "mcp", None
    if mcp.get("status") != "unavailable":
        return None, "transport-unavailable"

    cli = _record(admission.get("cli", {}), "CLI capability")
    if cli.get("status") == "denied":
        return None, "permission-denied"
    executable = cli.get("executable")
    if (
        cli.get("status") == "available"
        and _known(cli.get("evidence"))
        and isinstance(executable, str)
        and isabs(executable)
    ):
        return "cli", None
    return None, "transport-unavailable"


def _same_acting_identity(owner, context):
    return isinstance(context, dict) and all(
        owner[key] == context.get(key) for key in ("installation", "actor")
    )


def _intent(state, admission, ref, tool, arguments, subject):
    _record(admission, "Channel admission")
    _choice(admission.get("mode"), ("plan", "execute"), "host mode")
    if type(admission.get("authorized")) is not bool:
        raise ValueError("Admission needs an explicit authorized boolean")
    transport, refusal = _transport(admission)
    if refusal is not None:
        return _result(state, "blocked", refusal)

    installation, actor, cwd = (
        admission.get(key) for key in ("installation", "actor", "cwd")
    )
    if not all(_known(value) for value in (ref, installation, actor, cwd)) or not isabs(
        cwd
    ):
        raise ValueError("Channel intent needs a dispatch reference and acting context")
    owner = state["channel"]
    pending = state["pending"]
    if pending is not None:
        original = pending["operation"]
        if ref == original["ref"]:
            raise ValueError("Recovery read needs a distinct dispatch reference")
        if cwd != original["cwd"]:
            return _result(state, "blocked", "identity-mismatch")
        owner = original
    if owner is not None and not _same_acting_identity(owner, admission):
        return _result(state, "blocked", "identity-mismatch")

    argv = None
    if transport == "cli":
        argv = _cli_argv(admission["cli"]["executable"], tool, arguments)
    else:
        arguments = {**arguments, "cwd": cwd}

    operation = {
        "ref": ref,
        "invocation_id": state["invocation"]["id"],
        "installation": installation,
        "actor": actor,
        "cwd": cwd,
        "transport": transport,
        "tool": tool,
        "arguments": arguments,
        "argv": argv,
        "subject": subject,
    }
    return _result(state, "intent", tool, operation=operation)


def _subject(channel):
    return {
        "channel_id": channel["id"],
        "name": channel["name"],
        "main": channel["main"],
    }


def _creation_identity(operation, uuid, evidence):
    return (
        _uuid(uuid)
        and isinstance(evidence, dict)
        and evidence.get("uuid") == uuid
        and evidence.get("invocation_id") == operation["invocation_id"]
        and evidence.get("operation_ref") == operation["ref"]
        and _known(evidence.get("reference"))
    )


def _plan_show(state, admission, request):
    channel, pending = state["channel"], state["pending"]
    recovery = request.get("recovery")
    if recovery is not None:
        _record(recovery, "Create recovery")
        original = pending["operation"] if pending is not None else None
        uuid, evidence = recovery.get("uuid"), recovery.get("identity_evidence")
        if (
            original is None
            or original["tool"] != "channel_create"
            or not _creation_identity(original, uuid, evidence)
            or (channel is not None and channel["id"] != uuid)
        ):
            return _result(state, "recover-original", "creation-identity-unverified")
        subject = {
            **original["subject"],
            "channel_id": uuid,
            "identity_evidence": evidence,
        }
    elif channel is not None:
        subject = _subject(channel)
    else:
        return _result(state, "recover-original", "creation-identity-unverified")
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_show",
        {"channel": subject["channel_id"]},
        subject,
    )


def _plan_ensure(state, admission, request):
    route = _choice(request.get("route"), ("native", "herdr"), "role route")
    continuity = _choice(
        request.get("continuity"), ("current", "successor", "resume"), "continuity"
    )
    if type(request.get("due")) is not bool:
        raise ValueError("Ensure needs an explicit due boolean")
    if (
        route == "native"
        or not request["due"]
        or state["invocation"]["contract"] == "retained"
    ):
        return _result(state, "omitted", "channel-not-due")
    if state["pending"] is not None:
        return _result(state, "recover-original", RECOVERY_REASON)
    if state["invocation"]["disposition"] != "active":
        return _result(state, "held", "invocation-inactive")

    channel = state["channel"]
    if channel is not None:
        if not _same_acting_identity(channel, admission):
            return _result(state, "blocked", "identity-mismatch")
        if channel["state"] == "closed":
            return _result(state, "blocked", "channel-closed")
        if channel["state"] == "missing":
            return _result(state, "blocked", "channel-not-found")
        if state["invocation"]["history"] != "retained":
            return _result(state, "recover-original", "creation-identity-unverified")
        if request.get("main") != channel["main"]:
            return _result(state, "blocked", "identity-mismatch")
        if continuity != "current":
            return _plan_show(state, admission, {"ref": request.get("ref")})
        return _result(state, "ready", "same-channel")

    if state["invocation"]["history"] != "never-created":
        return _result(state, "recover-original", "creation-identity-unverified")
    name = "aq-" + sha256(state["invocation"]["id"].encode("utf-8")).hexdigest()[:40]
    main = _handle(request.get("main"))
    arguments = {"name": name, "main": main}
    if "title" in request:
        if not isinstance(request["title"], str):
            raise ValueError("Channel title must be a string")
        arguments["title"] = request["title"]
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_create",
        arguments,
        {"name": name, "main": main},
    )


def _actor_runtime(actor):
    if (
        not isinstance(actor, dict)
        or actor.get("route") != "herdr"
        or not all(_known(actor.get(key)) for key in ACTOR_FIELDS)
    ):
        return None
    return {
        "adapter": "herdr-tui",
        "public_handle": actor["public_handle"],
        "runtime_session": actor["runtime_session"],
        "address": {key: actor[key] for key in TUI_ADDRESS},
    }


def _runtime_actor(runtime):
    if not isinstance(runtime, dict) or runtime.get("adapter") != "herdr-tui":
        return None
    address = runtime.get("address")
    if not isinstance(address, dict) or address.keys() != set(TUI_ADDRESS):
        return None
    actor = {
        "route": "herdr",
        "public_handle": runtime.get("public_handle"),
        "runtime_session": runtime.get("runtime_session"),
        **address,
    }
    if _actor_runtime(actor) != runtime:
        return None
    return actor


def _same_brief(brief, observation):
    return isinstance(observation, dict) and all(
        key in brief and observation.get(key) == brief[key]
        for key in ("display_role", "work_scope")
    )


def _allocation_matches(brief, runtime, evidence):
    if not isinstance(evidence, dict) or not _known(evidence.get("reference")):
        return False
    observed = evidence.get("observation")
    if (
        evidence.get("brief") != brief
        or not _same_brief(brief, observed)
        or _actor_runtime(observed) != runtime
    ):
        return False
    settings = observed.get("settings")
    return isinstance(settings, dict) and settings.get("requested") == brief["profile"]


def _reusable(brief, runtime, correlation):
    if not isinstance(correlation, dict) or not _known(correlation.get("evidence")):
        return False
    expected = correlation.get("expected")
    observed = correlation.get("observation")
    result = correlation.get("result")
    reference = correlation.get("original_operation")
    if (
        correlation.get("brief") != brief
        or not _same_brief(brief, expected)
        or not _same_brief(brief, observed)
        or not isinstance(result, dict)
        or result.get("status") != "reusable"
        or not _known(reference)
        or result.get("original_operation") != reference
    ):
        return False
    operation = observed.get("operation")
    prior = {"route": brief["profile"]["route"], **expected}
    return (
        isinstance(operation, dict)
        and operation.get("reference") == reference
        and operation.get("settled") is True
        and isinstance(observed.get("settings"), dict)
        and result.get("settings") == observed["settings"]
        and _actor_runtime(prior) == runtime == _actor_runtime(observed)
    )


def _same_occupancy(actor, other):
    return (
        actor["public_handle"] == other["public_handle"]
        or actor["runtime_session"] == other["runtime_session"]
        or (
            actor["herdr_session"] == other["herdr_session"]
            and (
                actor["pane"] == other["pane"] or actor["occupant"] == other["occupant"]
            )
        )
    )


def _plan_bind(state, admission, request):
    channel = state["channel"]
    handle = _handle(request.get("handle"))
    brief = _record(request.get("brief"), "Role brief")
    role = (
        ROLES.get(brief.get("display_role"))
        if _known(brief.get("display_role"))
        else None
    )
    if role not in ("judge", "worker") or handle == channel["main"]:
        return _result(state, "held", "participant-conflict")

    binding = channel["participants"].get(handle)
    if binding is not None and binding.get("status") == "removed":
        return _result(state, "held", "participant-conflict")
    runtime = request.get("runtime")
    actor = _runtime_actor(runtime)
    profile = brief.get("profile")
    if (
        actor is None
        or not isinstance(profile, dict)
        or profile.get("route") != "herdr"
    ):
        return _result(state, "held", "identity-mismatch")

    correlation = request.get("correlation")
    if binding is not None or correlation is not None:
        proven = _reusable(brief, runtime, correlation)
    else:
        proven = _allocation_matches(brief, runtime, request.get("evidence"))
    if not proven:
        return _result(state, "held", "identity-mismatch")

    participant = {"role": role, "runtime": runtime, "status": "active"}
    if binding is not None:
        if binding != participant:
            return _result(state, "held", "participant-conflict")
        if not _same_acting_identity(channel, admission):
            return _result(state, "blocked", "identity-mismatch")
        return _result(state, "ready", "same-participant")

    for existing in channel["participants"].values():
        if existing["status"] != "active" or existing["role"] == "main":
            continue
        other = _runtime_actor(existing["runtime"])
        if other is None or _same_occupancy(actor, other):
            return _result(state, "held", "participant-conflict")
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_add",
        {"channel": channel["id"], "handle": handle, "role": role},
        {**_subject(channel), "handle": handle, "participant": participant},
    )


def _settles_channel(channel, settlement, fields):
    if not isinstance(settlement, dict):
        return False
    evidence = settlement.get("evidence")
    return (
        settlement.get("invocation_id") == channel["invocation_id"]
        and settlement.get("channel_id") == channel["id"]
        and isinstance(evidence, list)
        and bool(evidence)
        and all(_known(reference) for reference in evidence)
        and all(settlement.get(field) is True for field in fields)
    )


def _plan_retire(state, admission, request):
    channel = state["channel"]
    handle = _handle(request.get("handle"))
    _choice(
        request.get("cause"),
        ("task-team-retired", "failed-participant-replaced"),
        "retirement cause",
    )
    participant = channel["participants"].get(handle)
    if participant is None or participant["role"] == "main":
        return _result(state, "held", "participant-conflict")
    if participant["status"] == "removed":
        return _result(state, "ready", "participant-removed")
    settlement = request.get("settlement")
    if (
        not _settles_channel(
            channel,
            settlement,
            (
                "intake_settled",
                "execution_settled",
                "descendants_settled",
                "outputs_settled",
                "communication_settled",
            ),
        )
        or settlement.get("handle") != handle
        or _runtime_actor(participant["runtime"]) is None
        or settlement.get("runtime") != participant["runtime"]
    ):
        return _result(state, "held", "settlement-unverified")
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_remove",
        {"channel": channel["id"], "handle": handle},
        {**_subject(channel), "handle": handle, "participant": participant},
    )


def _message_arguments(request):
    from_handle = request.get("from")
    arguments = {
        key: request[key]
        for key in (
            "all",
            "after",
            "from",
            "kind",
            "limit",
            "wait",
            "timeout",
            "interval",
        )
        if key in request
    }
    for key in ("wait", "all"):
        if key in arguments and type(arguments[key]) is not bool:
            raise ValueError(f"{key} must be a boolean")
    if arguments.get("wait"):
        if arguments.get("all"):
            raise ValueError("wait is only supported for unhandled messages")
    elif "timeout" in arguments or "interval" in arguments:
        raise ValueError("timeout and interval require wait")
    for key, minimum, maximum in (
        ("after", 0, MAX_SAFE_INTEGER),
        ("timeout", 0, MAX_SAFE_INTEGER),
        ("interval", 1, MAX_SAFE_INTEGER),
        ("limit", 1, 200),
    ):
        if key in arguments and not _bounded_integer(arguments[key], minimum, maximum):
            raise ValueError(f"{key} is out of range")
    if "from" in arguments:
        _handle(from_handle)
    if "kind" in arguments:
        _choice(arguments["kind"], MESSAGE_KINDS, "message kind")
    return arguments


def _plan_messages(state, admission, request):
    channel = state["channel"]
    arguments = {"channel": channel["id"], **_message_arguments(request)}
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_messages",
        arguments,
        _subject(channel),
    )


def _plan_close(state, admission, request):
    invocation, channel = state["invocation"], state["channel"]
    if invocation["disposition"] != "terminal":
        reason = (
            "resumable-stop"
            if invocation["disposition"] == "stopped-resumable"
            else "invocation-active"
        )
        return _result(state, "held", reason)
    roster = request.get("roster")
    if not _settles_channel(
        channel,
        request.get("settlement"),
        ("producers_settled", "communication_settled", "effects_settled"),
    ) or not _empty_roster(channel, roster):
        status = "blocked" if channel["state"] == "closed" else "held"
        return _result(state, status, "settlement-unverified")
    if channel["state"] == "closed":
        if not _same_acting_identity(channel, admission):
            return _result(state, "blocked", "identity-mismatch")
        return _result(state, "closed", "channel-closed")
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_close",
        {"channel": channel["id"]},
        _subject(channel),
    )


REQUESTS = {
    "ensure": (_plan_ensure, {"route", "due", "main", "continuity"}, {"title"}),
    "show": (_plan_show, set(), {"recovery"}),
    "bind": (_plan_bind, {"brief", "handle", "runtime", "evidence"}, {"correlation"}),
    "retire": (_plan_retire, {"handle", "cause", "settlement"}, set()),
    "messages": (
        _plan_messages,
        set(),
        {"all", "after", "from", "kind", "limit", "wait", "timeout", "interval"},
    ),
    "close": (_plan_close, {"settlement", "roster"}, set()),
}


def plan_channel(*, invocation, channel, pending, admission, request):
    """Return one authorized call descriptor or a decision without effects."""
    state = _context(invocation, channel, pending)
    _record(request, "Channel request")
    action = _choice(request.get("action"), REQUESTS, "Channel action")
    planner, required, optional = REQUESTS[action]
    if not required <= request.keys() or request.keys() - required - optional - {
        "action",
        "ref",
    }:
        raise ValueError(f"Invalid {action} request fields")
    if not _channel_scope(state):
        return _result(state, "blocked", "identity-mismatch")
    if action == "ensure":
        return planner(state, admission, request)
    if invocation["contract"] == "retained":
        return _result(state, "omitted", "channel-not-due")
    if action == "show":
        return planner(state, admission, request)
    if pending is not None:
        return _result(state, "recover-original", RECOVERY_REASON)
    if channel is None:
        if invocation["history"] == "never-created":
            status = "omitted" if action == "close" else "held"
            return _result(state, status, "channel-not-created")
        return _result(state, "recover-original", "creation-identity-unverified")
    if channel["state"] == "missing":
        return _result(state, "blocked", "channel-not-found")
    if action == "bind" and channel["state"] == "closed":
        return _result(state, "blocked", "channel-closed")
    if action == "bind" and invocation["disposition"] != "active":
        return _result(state, "held", "invocation-inactive")
    return planner(state, admission, request)


def _native_data(operation, observation):
    envelope = observation.get("envelope")
    if (
        observation.get("outcome") != "response"
        or observation.get("rpc_error") is not None
        or not isinstance(envelope, dict)
        or envelope.get("ok") is not True
        or (
            operation["transport"] == "cli"
            and not _bounded_integer(observation.get("exit_code"), 0, 0)
        )
    ):
        return None
    data = envelope.get("data")
    return data if isinstance(data, dict) else None


def _native_participant(value):
    if not isinstance(value, dict):
        return None
    handle, role = value.get("handle"), value.get("role")
    if not _valid_handle(handle) or role not in ("main", "worker", "judge"):
        return None
    if "removedAt" not in value:
        return None
    removed = value["removedAt"]
    if removed is not None and (not _known(removed) or role == "main"):
        return None
    return handle, {
        "role": role,
        "runtime": None,
        "status": "active" if removed is None else "removed",
    }


def _channel_view(data):
    view = data.get("channel") if data is not None else None
    if (
        not isinstance(view, dict)
        or not _uuid(view.get("id"))
        or view.get("state") not in ("open", "closed")
        or not _known(view.get("name"))
        or not _valid_handle(view.get("main"))
        or not isinstance(view.get("participants"), list)
    ):
        return None, None
    participants = {}
    for value in view["participants"]:
        row = _native_participant(value)
        if row is None:
            return None, None
        handle, participant = row
        if handle in participants or (participant["role"] == "main") != (
            handle == view["main"]
        ):
            return None, None
        participants[handle] = participant
    if view["main"] not in participants:
        return None, None
    return view, participants


def _matches_view(subject, view):
    return (
        view["name"] == subject.get("name")
        and view["main"] == subject.get("main")
        and ("channel_id" not in subject or view["id"] == subject["channel_id"])
    )


def _same_call_context(first, second):
    return all(
        first.get(key) == second.get(key)
        for key in ("invocation_id", "installation", "actor", "cwd")
    )


def _matches_channel(operation, channel):
    return (
        channel is not None
        and all(
            operation[key] == channel[key]
            for key in ("invocation_id", "installation", "actor")
        )
        and all(
            operation["subject"].get(key) == value
            for key, value in _subject(channel).items()
        )
        and operation["arguments"].get("channel") == channel["id"]
    )


def _merge_participants(prior, observed):
    if not prior.keys() <= observed.keys():
        return None
    merged = dict(observed)
    for handle, record in prior.items():
        current = observed[handle]
        if current["role"] != record["role"] or (
            record["status"] == "removed" and current["status"] != "removed"
        ):
            return None
        merged[handle] = {**current, "runtime": record["runtime"]}
    return merged


def _empty_roster(channel, roster):
    if not isinstance(roster, dict) or roster.get("basis") != "original-response":
        return False
    operation = roster.get("operation")
    if (
        not isinstance(operation, dict)
        or operation.get("tool") != "channel_show"
        or not _known(roster.get("evidence"))
        or not _matches_channel(_operation(operation), channel)
    ):
        return False
    view, participants = _channel_view(_native_data(operation, roster))
    return (
        view is not None
        and _matches_view(operation["subject"], view)
        and view["state"] == channel["state"]
        and _bounded_integer(view.get("unhandledCount"), 0, 0)
        and _merge_participants(channel["participants"], participants)
        == channel["participants"]
    )


def _unresolved(state, observation, reason=RECOVERY_REASON):
    return _result(state, "recover-original", reason, native=observation)


def _observed_roster(
    state, operation, view, participants, observation, *, closing=False
):
    prior = state["channel"]
    if prior is not None:
        if prior["state"] == "closed" and view["state"] != "closed":
            return _result(state, "blocked", "identity-mismatch", native=observation)
        merged = _merge_participants(prior["participants"], participants)
        if merged is None and view["state"] != "closed":
            return _result(
                {**state, "pending": None},
                "held",
                "participant-conflict",
                native=observation,
            )
        participants = prior["participants"] if merged is None else merged
    channel = {
        "invocation_id": operation["invocation_id"],
        "id": view["id"],
        "name": view["name"],
        "main": view["main"],
        "installation": operation["installation"],
        "actor": operation["actor"],
        "state": view["state"],
        "participants": participants,
    }
    settled = {
        "invocation": {**state["invocation"], "history": "retained"},
        "channel": channel,
        "pending": None,
    }
    if channel["state"] == "closed":
        if closing and _bounded_integer(view.get("unhandledCount"), 0, 0):
            return _result(settled, "closed", "channel-closed", native=observation)
        reason = "settlement-unverified" if closing else "channel-closed"
        return _result(settled, "blocked", reason, native=observation)
    return _result(settled, "ready", "same-channel", native=observation)


def _roster_result(state, operation, data, observation):
    tool = operation["tool"]
    view, participants = _channel_view(data)
    if view is None:
        return _unresolved(state, observation)
    if not _matches_view(operation["subject"], view):
        return _result(state, "blocked", "identity-mismatch", native=observation)
    if tool == "channel_create":
        prior = state["channel"]
        if type(data.get("existing")) is not bool or view["state"] != "open":
            return _unresolved(state, observation)
        if data["existing"] and (prior is None or view["id"] != prior["id"]):
            return _unresolved(state, observation, "creation-identity-unverified")
        if not data["existing"] and (prior is not None or len(participants) != 1):
            return _unresolved(state, observation, "creation-identity-unverified")
    if tool == "channel_close" and view["state"] != "closed":
        return _unresolved(state, observation)
    return _observed_roster(
        state,
        operation,
        view,
        participants,
        observation,
        closing=tool == "channel_close",
    )


def _participant_result(state, operation, row, observation):
    channel, subject = state["channel"], operation["subject"]
    handle, participant = subject.get("handle"), subject.get("participant")
    if not isinstance(participant, dict) or row is None:
        return _unresolved(state, observation)

    status = "removed" if operation["tool"] == "channel_remove" else "active"
    seen = {"role": participant.get("role"), "runtime": None, "status": status}
    if row != (handle, seen):
        return _unresolved(state, observation, "participant-conflict")
    prior = channel["participants"].get(handle)
    if (
        participant.get("role") not in ("judge", "worker")
        or handle == channel["main"]
        or _runtime_actor(participant.get("runtime")) is None
        or participant.get("status") != "active"
        or (status == "active" and prior is not None)
        or (status == "removed" and prior != participant)
    ):
        return _unresolved(state, observation, "participant-conflict")
    channel = {
        **channel,
        "participants": {
            **channel["participants"],
            handle: {**participant, "status": status},
        },
    }
    reason = "participant-removed" if status == "removed" else "participant-active"
    return _result(
        {**state, "channel": channel, "pending": None},
        "ready",
        reason,
        native=observation,
    )


def _recover_readback(state, original, observation):
    readback = observation.get("readback")
    if not isinstance(readback, dict):
        return _unresolved(state, observation)
    lookup = _operation(readback.get("operation"))
    if (
        lookup["tool"] != "channel_show"
        or lookup["ref"] == original["ref"]
        or not _same_call_context(original, lookup)
        or readback.get("original_ref") != original["ref"]
        or readback.get("basis") != "original-response"
        or not _known(readback.get("evidence"))
    ):
        return _unresolved(state, observation)
    view, participants = _channel_view(_native_data(lookup, readback))
    if (
        view is None
        or not _matches_view(lookup["subject"], view)
        or not _matches_view(original["subject"], view)
        or lookup["arguments"].get("channel") != view["id"]
    ):
        return _unresolved(state, observation)

    tool = original["tool"]
    if tool == "channel_create":
        prior = state["channel"]
        if (prior is not None and prior["id"] != view["id"]) or not _creation_identity(
            original, view["id"], lookup["subject"].get("identity_evidence")
        ):
            return _unresolved(state, observation, "creation-identity-unverified")
        return _observed_roster(state, original, view, participants, observation)
    if tool == "channel_close" and view["state"] == "closed":
        return _observed_roster(
            state, original, view, participants, observation, closing=True
        )
    if tool in ("channel_add", "channel_remove"):
        channel = state["channel"]
        handle = original["subject"].get("handle")
        if handle not in participants or (
            tool == "channel_add" and view["state"] != "open"
        ):
            return _unresolved(state, observation)
        result = _participant_result(
            state, original, (handle, participants[handle]), observation
        )
        if result["pending"] is None:
            return _observed_roster(
                {
                    **state,
                    "channel": {
                        **channel,
                        "participants": result["channel"]["participants"],
                    },
                },
                original,
                view,
                participants,
                observation,
            )
        return result
    return _unresolved(state, observation)


def _refusal(state, operation, observation):
    outcome = observation["outcome"]
    settled = {**state, "pending": None}
    if outcome == "denied":
        return _result(settled, "blocked", "permission-denied", native=observation)
    if outcome == "not-dispatched":
        return _result(settled, "blocked", "not-dispatched", native=observation)
    if outcome != "response":
        return _unresolved(state, observation)

    envelope, rpc_error = observation.get("envelope"), observation.get("rpc_error")
    exit_code = observation.get("exit_code")
    if (
        operation["transport"] == "cli"
        and _bounded_integer(exit_code, 2, 2)
        and envelope is None
        and rpc_error is None
    ) or (
        operation["transport"] == "mcp"
        and isinstance(rpc_error, dict)
        and _bounded_integer(rpc_error.get("code"), -32602, -32602)
        and envelope is None
    ):
        return _result(settled, "blocked", "native-refused", native=observation)

    error = (
        envelope.get("error")
        if isinstance(envelope, dict) and envelope.get("ok") is False
        else None
    )
    if (
        not isinstance(error, dict)
        or not all(_known(error.get(key)) for key in ("code", "message"))
        or rpc_error is not None
    ):
        return _unresolved(state, observation)
    # A crash may arrive as an INTERNAL_ERROR envelope. Only known refusals
    # establish that this call produced no requested effect.
    code = error["code"]
    tool = operation["tool"]
    expected_exit = NATIVE_REFUSAL_EXITS.get(code)
    if expected_exit is None and tool in ("channel_show", "channel_messages"):
        expected_exit = READ_REFUSAL_EXITS.get(code)
    if tool == "channel_add" and code == "STORAGE_INTEGRITY_ERROR":
        # The native add checks the main row before modifying participants.
        expected_exit = 73
    if expected_exit is None or (
        operation["transport"] == "cli"
        and not _bounded_integer(exit_code, expected_exit, expected_exit)
    ):
        return _unresolved(state, observation)
    channel = state["channel"]
    if tool == "channel_create":
        if code == "CHN_CLOSED":
            settled["invocation"] = {**state["invocation"], "history": "unknown"}
    elif code == "CHN_CLOSED":
        settled["channel"] = {**channel, "state": "closed"}
    elif code == "CHN_NOT_FOUND" and channel["state"] != "closed":
        settled["channel"] = {**channel, "state": "missing"}
    return _result(settled, "blocked", "native-refused", native=observation)


def observe_channel(*, invocation, channel, pending, observation):
    """Apply the observation of one retained Sorage call."""
    state = _context(invocation, channel, pending)
    _record(observation, "Channel observation")
    operation = _operation(observation.get("operation"))
    basis = _choice(
        observation.get("basis"),
        ("original-response", "same-channel-readback", "later-observation"),
        "observation basis",
    )
    _choice(
        observation.get("outcome"),
        ("response", "denied", "unknown", "not-dispatched"),
        "observation outcome",
    )
    if not _channel_scope(state):
        return _result(state, "blocked", "identity-mismatch", native=observation)
    if (
        pending is None
        or json.dumps(pending["operation"], sort_keys=True, allow_nan=False)
        != json.dumps(operation, sort_keys=True, allow_nan=False)
        or basis == "later-observation"
        or not _known(observation.get("evidence"))
    ):
        return _unresolved(state, observation)

    tool = operation["tool"]
    if tool != "channel_create" and not _matches_channel(operation, channel):
        return _result(state, "blocked", "identity-mismatch", native=observation)
    if basis == "same-channel-readback":
        return _recover_readback(state, operation, observation)

    data = _native_data(operation, observation)
    if data is None:
        return _refusal(state, operation, observation)
    if tool in ("channel_create", "channel_show", "channel_close"):
        return _roster_result(state, operation, data, observation)
    if tool in ("channel_add", "channel_remove"):
        return _participant_result(
            state, operation, _native_participant(data.get("participant")), observation
        )

    items, meta = data.get("items"), observation["envelope"].get("meta", {})
    if not isinstance(items, list) or not isinstance(meta, dict):
        return _unresolved(state, observation)
    if meta.get("timedOut") is True:
        if items or operation["arguments"].get("wait") is not True:
            return _unresolved(state, observation)
        return _result(
            {**state, "pending": None}, "timed-out", "wait-expired", native=observation
        )
    return _result(
        {**state, "pending": None}, "messages", "messages-read", native=observation
    )


def correlate_sender(*, channel, reservation, receipt):
    """Match attribution with the existing role reservation."""
    _record(channel, "Channel")
    if not _uuid(channel.get("id")):
        raise ValueError("Retained Channel needs its UUID")
    _record(reservation, "Role reservation")
    _record(receipt, "Channel receipt")
    uuid = receipt.get("channel_id")
    if not _uuid(uuid) or not _bounded_integer(receipt.get("seq"), 1):
        raise ValueError(
            "Receipt needs its Channel UUID and a positive safe-integer sequence"
        )
    handle = _handle(receipt.get("from"))
    participants = _record(channel.get("participants"), "Channel participants")
    if uuid != channel["id"]:
        return {"status": "stale", "reason": "channel-mismatch"}
    participant = participants.get(handle)
    if participant is None:
        return {"status": "stale", "reason": "sender-unavailable"}
    _record(participant, "Channel participant")
    if participant.get("status") == "removed" or participant.get("role") == "main":
        return {"status": "stale", "reason": "sender-unavailable"}
    actor = _actor_runtime(reservation.get("instance"))
    runtime = participant.get("runtime")
    if (
        participant.get("status") != "active"
        or participant.get("role") not in ("judge", "worker")
        or actor is None
        or _runtime_actor(runtime) is None
    ):
        return {"status": "held", "reason": "identity-unverified"}
    if actor != runtime:
        return {"status": "stale", "reason": "identity-mismatch"}
    return {"status": "matched", "reason": "same-participant"}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"Non-finite JSON number: {value}")


def _parse_float(value):
    number = float(value)
    if not math.isfinite(number):
        _reject_constant(value)
    return number


def main():
    commands = {
        "plan": plan_channel,
        "observe": observe_channel,
        "correlate-sender": correlate_sender,
    }
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in commands:
            raise ValueError("Expected plan, observe, or correlate-sender")
        payload = json.loads(
            sys.stdin.read(),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=_parse_float,
        )
        result = commands[sys.argv[1]](**_record(payload, "Command input"))
        print(json.dumps(result, ensure_ascii=True, allow_nan=False))
        return 0
    except (KeyError, TypeError, ValueError) as error:
        print(
            json.dumps(
                {"status": "invalid-input", "message": str(error), "details": {}}
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
