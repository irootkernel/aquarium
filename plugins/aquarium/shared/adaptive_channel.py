"""Plan and reconcile Squad Channel operations from caller-owned observations."""

import json
import math
import re
import sys
from copy import deepcopy
from hashlib import sha256
from posixpath import commonpath, isabs, normpath
from unicodedata import category
from uuid import UUID

MAX_SAFE_INTEGER = (1 << 53) - 1
ROLES = {
    "Coordinator": "main",
    "Commander": "main",
    "Epic Evaluator": "judge",
    "Task Evaluator": "judge",
    "Release Evaluator": "judge",
    "Initiative Evaluator": "judge",
    "Task Operator": "worker",
    "Release Executor": "worker",
    "Support Operator": "worker",
    "Epic Coordinator": "worker",
}
TUI_ADDRESS = ("herdr_session", "pane", "occupant")
CORE_ADDRESS = ("endpoint", "terminal", "occupant")
HERDR_ADDRESSES = {"herdr-tui": TUI_ADDRESS, "herdr-core": CORE_ADDRESS}
HERDR_FIELDS = {"adapter", "address", *TUI_ADDRESS, *CORE_ADDRESS}
ACTOR_FIELDS = ("public_handle", "runtime_session")
MESSAGE_KINDS = ("report", "question", "relay_request")
INLINE_BYTES = 65_536
ACK_NOTE_BYTES = 8_000
# ECMAScript trim characters used by the native body and reference checks.
NATIVE_WHITESPACE = "\t\n\v\f\r \xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
DECISION_KINDS = {
    "report": ("final-result", "support-request"),
    "question": ("question",),
    "relay_request": ("relay-request",),
}
TOOL_OPTIONS = {
    "channel_create": ("name",),
    "channel_show": ("channel",),
    "channel_add": ("channel", "handle"),
    "channel_remove": ("channel", "handle"),
    "channel_messages": ("channel",),
    "channel_ack": ("channel", "seq"),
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
    # Sorage v0.1.6+ counts Unicode scalars and preserves the exact handle.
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


def _operation(value, *, participant=False):
    operation = _record(value, "Channel call")
    if operation.keys() != OPERATION_FIELDS or not all(
        _known(operation[key])
        for key in ("ref", "invocation_id", "installation", "actor", "cwd", "tool")
    ):
        raise ValueError("Channel call needs its exact descriptor")
    _choice(
        operation["tool"],
        ("channel_post", "channel_messages") if participant else TOOL_OPTIONS,
        "Sorage Channel tool",
    )
    _choice(operation["transport"], ("mcp", "cli"), "transport")
    arguments = _record(operation["arguments"], "Native arguments")
    _record(operation["subject"], "Call subject")
    if operation["transport"] == "cli":
        argv = operation["argv"]
        if (
            not isinstance(argv, list)
            or not argv
            or not all(isinstance(arg, str) for arg in argv)
            or not isabs(argv[0])
            or argv != _cli_argv(argv[0], operation["tool"], arguments)
        ):
            raise ValueError("CLI operation arguments must match its canonical argv")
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
    positionals = ("channel",) if tool == "channel_post" else TOOL_OPTIONS[tool]
    if any(key not in arguments for key in positionals):
        raise ValueError("CLI operation is missing positional arguments")
    options = []
    for key in sorted(arguments):
        if key in positionals:
            continue
        value = arguments[key]
        if value is True:
            options.append(f"--{key}")
        elif value is not False:
            flag = "body-file" if key == "bodyFile" else key
            options.append(f"--{flag}={value}")
    return [
        executable,
        "channel",
        tool.removeprefix("channel_"),
        *options,
        "--json",
        "--",
        *(arguments[key] for key in positionals if key != "seq"),
        *(str(seq) for seq in arguments.get("seq", ())),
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


def _intent(state, admission, ref, tool, arguments, subject, *, owner=None):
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
    owner = state["channel"] if owner is None else owner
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


def _herdr_adapter(actor):
    adapter = actor.get("adapter", "herdr-tui")
    fields = HERDR_ADDRESSES.get(adapter) if isinstance(adapter, str) else None
    if fields is None or actor.keys() & (HERDR_FIELDS - {"adapter", *fields}):
        return None
    return adapter


def _herdr_address(actor, *, occupant_only=False):
    adapter = _herdr_adapter(actor)
    if adapter is None:
        return None
    namespace, location, occupant = HERDR_ADDRESSES[adapter]
    fields = (
        (namespace, occupant)
        if occupant_only and location not in actor
        else (namespace, location, occupant)
    )
    if not all(_known(actor.get(key)) for key in fields):
        return None
    return {"adapter": adapter, **{key: actor[key] for key in fields}}


def _herdr_key(actor, field):
    adapter = actor["adapter"]
    namespace, location, occupant = HERDR_ADDRESSES[adapter]
    key = occupant if field == "occupant" else location
    return (field, adapter, actor[namespace], actor[key])


def actor_route(actor, *, default=None):
    if not isinstance(actor, dict):
        return None
    execution = actor.get("execution", {})
    if not isinstance(execution, dict):
        return None
    route = actor.get("route", execution.get("route", default))
    if route in ("native", "herdr") and execution.get("route", route) == route:
        return route
    return None


def _actor_runtime(actor):
    if actor_route(actor) != "herdr" or not all(
        _known(actor.get(key)) for key in ACTOR_FIELDS
    ):
        return None
    address = _herdr_address(actor)
    if address is None:
        return None
    return {
        "adapter": address.pop("adapter"),
        "public_handle": actor["public_handle"],
        "runtime_session": actor["runtime_session"],
        "address": address,
    }


def _runtime_actor(runtime):
    if not isinstance(runtime, dict) or runtime.keys() != {
        "adapter",
        "public_handle",
        "runtime_session",
        "address",
    }:
        return None
    adapter, address = runtime["adapter"], runtime["address"]
    fields = HERDR_ADDRESSES.get(adapter) if isinstance(adapter, str) else None
    if fields is None or not isinstance(address, dict) or address.keys() != set(fields):
        return None
    actor = {
        "route": "herdr",
        "adapter": adapter,
        "public_handle": runtime.get("public_handle"),
        "runtime_session": runtime.get("runtime_session"),
        **address,
    }
    return (
        actor if all(_known(actor[key]) for key in (*ACTOR_FIELDS, *fields)) else None
    )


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
        or _herdr_key(actor, "occupant") == _herdr_key(other, "occupant")
        or _herdr_key(actor, "location") == _herdr_key(other, "location")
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
        (
            "task-team-retired",
            "failed-participant-replaced",
            "stage-participant-retired",
        ),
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


def _plan_message_readback(state, admission, request, *, owner=None):
    original = state["pending"]["operation"]
    recovery = _record(request["recovery"], "Message recovery")
    if (
        recovery != {"original_ref": original["ref"]}
        or request.keys()
        - {
            "action",
            "ref",
            "recovery",
            "after",
            "limit",
            "all",
            "wait",
        }
        or request.get("all", True) is not True
        or request.get("wait", False) is not False
    ):
        return _result(state, "recover-original", "readback-request-mismatch")
    channel = state["channel"]
    options = _message_arguments({**request, "all": True})
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_messages",
        {"channel": channel["id"], **options},
        {**_subject(channel), "original_ref": original["ref"]},
        owner=owner,
    )


def _plan_ack(state, admission, request):
    channel = state["channel"]
    items = request["items"]
    note = request.get("note")
    if not isinstance(items, list) or not items:
        raise ValueError("Ack needs at least one observed message")
    if note is not None and (
        not isinstance(note, str) or len(note.encode("utf-8")) > ACK_NOTE_BYTES
    ):
        raise ValueError("Ack note must be at most 8000 UTF-8 bytes")
    if isinstance(note, str) and "\0" in note:
        raise ValueError("Ack note cannot contain NUL")
    records = {}
    for item in items:
        _record(item, "Ack item")
        decision = _record(item.get("decision"), "Handling decision")
        seq = decision.get("seq")
        messages = item.get("messages_observation")
        rows = _message_page(channel, messages)
        row = rows.get(seq) if rows is not None and _bounded_integer(seq, 1) else None
        if row is None or not _body_matches(
            channel["id"], row, item.get("body_readback")
        ):
            return _result(state, "held", "handling-decision-unverified")
        message = _message_identity(row)
        pin = _message_pin(channel["id"], message)
        if (
            not _decision_matches(decision, channel["id"], row)
            or not _assignment_evidence_matches(
                item.get("assignment_evidence"),
                decision["assignment"],
                decision["original_operation"],
                pin,
            )
            or not _handling_ready(item, row, decision, pin)
        ):
            return _result(state, "held", "handling-decision-unverified")
        record = {"decision": decision, "message": message}
        if decision["kind"] == "final-result":
            record["intake_evidence"] = item["intake_evidence"]
        if records.setdefault(seq, record) != record:
            return _result(state, "held", "handling-decision-conflict")
    arguments = {"channel": channel["id"], "seq": sorted(records)}
    if note is not None:
        arguments["note"] = note
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_ack",
        arguments,
        {**_subject(channel), "items": [records[seq] for seq in sorted(records)]},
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
        {
            "all",
            "after",
            "from",
            "kind",
            "limit",
            "wait",
            "timeout",
            "interval",
            "recovery",
        },
    ),
    "ack": (_plan_ack, {"items"}, {"note"}),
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
    if action == "messages" and "recovery" in request:
        if (
            pending is not None
            and pending["operation"]["tool"] == "channel_ack"
            and channel is not None
            and channel["state"] in ("open", "closed")
        ):
            return _plan_message_readback(state, admission, request)
        return _result(state, "held", "ack-readback-unavailable")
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


def _matches_channel(operation, channel, *, participant=False):
    return (
        channel is not None
        and all(
            operation[key] == channel[key] for key in ("invocation_id", "installation")
        )
        and (participant or operation["actor"] == channel["actor"])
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
    if original["tool"] == "channel_ack":
        records = _recovery_messages(state["channel"], original, observation)
        if records is None or not _handled_readback(original, records, observation):
            return _unresolved(state, observation)
        return _result(
            {**state, "pending": None},
            "acknowledged",
            "ack-readback",
            native=observation,
        )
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
    if tool == "channel_ack":
        if not _ack_result(operation, data, observation):
            return _unresolved(state, observation)
        return _result(
            {**state, "pending": None},
            "acknowledged",
            "ack-observed",
            native=observation,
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


def assignment_participant_role(assignment):
    display_role = assignment.get("work", {}).get("display_role")
    legacy = {"Evaluator": "judge", "Executor": "worker"}
    if isinstance(display_role, str) and (
        role := ROLES.get(display_role) or legacy.get(display_role)
    ):
        return role
    return {"evaluator": "judge", "executor": "worker"}.get(assignment.get("role"))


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
    expected = assignment_participant_role(reservation.get("assignment") or {})
    if expected is not None and participant["role"] != expected:
        return {"status": "stale", "reason": "participant-role-mismatch"}
    if not linked_review_matches(
        reservation.get("assignment") or {}, reservation.get("channel_delivery") or {}
    ):
        return {"status": "stale", "reason": "linked-review-mismatch"}
    return {"status": "matched", "reason": "same-participant"}


def _message_page(channel, observation, *, original=None, participant=False):
    if not isinstance(observation, dict):
        return None
    try:
        operation = _operation(observation.get("operation"), participant=participant)
    except (TypeError, ValueError):
        return None
    arguments = operation["arguments"]
    if (
        operation["tool"] != "channel_messages"
        or not _matches_channel(operation, channel, participant=participant)
        or (
            operation["transport"] == "mcp" and arguments.get("cwd") != operation["cwd"]
        )
        or observation.get("basis") != "original-response"
        or not _known(observation.get("evidence"))
    ):
        return None
    if original is not None and (
        operation["ref"] == original["ref"]
        or not _same_call_context(original, operation)
        or operation["subject"].get("original_ref") != original["ref"]
        or arguments.get("all") is not True
        or arguments.get("wait", False) is not False
        or {"from", "kind", "timeout", "interval"} & arguments.keys()
    ):
        return None
    data = _native_data(operation, observation)
    if data is None or not isinstance(data.get("items"), list):
        return None
    rows = {}
    after = operation["arguments"].get("after", 0)
    if not _bounded_integer(after):
        return None
    for row in data["items"]:
        if not _message_row(row) or row["seq"] <= after or row["seq"] in rows:
            return None
        rows[row["seq"]] = row
        after = row["seq"]
    return rows


def _message_row(row):
    return (
        isinstance(row, dict)
        and {"body", "bodyPath", "bodyPending", "handled", "handleNote", "to", "ref"}
        <= row.keys()
        and _bounded_integer(row.get("seq"), 1)
        and _valid_handle(row.get("from"))
        and row.get("kind") in MESSAGE_KINDS
        and (row["to"] is None or _valid_handle(row["to"]))
        and (row["ref"] is None or isinstance(row["ref"], str))
        and type(row["bodyPending"]) is bool
        and type(row["handled"]) is bool
        and (row["handleNote"] is None or isinstance(row["handleNote"], str))
    )


def _body_bytes(body):
    if not isinstance(body, str) or not body.strip(NATIVE_WHITESPACE) or "\0" in body:
        return None
    try:
        return body.encode("utf-8")
    except UnicodeError:
        return None


def _body_matches(channel_id, row, readback):
    raw = _body_bytes(row["body"])
    path = row["bodyPath"]
    if (
        row["bodyPending"]
        or raw is None
        or not _body_path_matches(path, len(raw))
        or not isinstance(readback, dict)
    ):
        return False
    return (
        _known(readback.get("evidence"))
        and all(
            readback.get(key) == value
            for key, value in {
                "channel_id": channel_id,
                "from": row["from"],
                "seq": row["seq"],
                "body": row["body"],
                "body_path": path,
            }.items()
        )
        and _bounded_integer(readback.get("seq"), 1)
    )


def _body_path_matches(path, size):
    if size <= INLINE_BYTES:
        return path is None
    return isinstance(path, str) and isabs(path)


def _message_identity(row):
    return {
        **{key: row[key] for key in ("seq", "from", "kind", "to", "ref")},
        "sha256": sha256(row["body"].encode("utf-8")).hexdigest(),
    }


def _message_pin(uuid, identity):
    return {
        "channel_id": uuid,
        **{key: identity[key] for key in ("from", "seq", "sha256")},
    }


def _matches_message_pin(evidence, pin):
    return _bounded_integer(evidence.get("seq"), 1) and all(
        evidence.get(key) == value for key, value in pin.items()
    )


def _assignment_evidence_matches(evidence, issued_assignment, operation, pin):
    return (
        isinstance(evidence, dict)
        and _known(evidence.get("evidence"))
        and evidence.get("assignment") == issued_assignment
        and evidence.get("operation_ref") == operation
        and _matches_message_pin(evidence, pin)
    )


def inspect_upstream(
    *,
    channel,
    reservation,
    messages_observation,
    seq,
    body_readback,
    assignment_evidence,
):
    """Read a verified native message against the original role assignment."""
    _record(channel, "Channel")
    _record(reservation, "Role reservation")
    _record(messages_observation, "Messages observation")
    _record(assignment_evidence, "Assignment evidence")
    if not _bounded_integer(seq, 1):
        raise ValueError("Expected a positive safe-integer sequence")
    if channel.get("state") not in ("open", "closed"):
        return {"status": "held", "reason": "channel-unavailable"}
    try:
        operation = _operation(messages_observation.get("operation"))
    except (TypeError, ValueError):
        return {"status": "held", "reason": "message-readback-unverified"}
    uuid = operation["arguments"].get("channel")
    subject = operation["subject"]
    if (
        operation["tool"] == "channel_messages"
        and _uuid(uuid)
        and uuid == subject.get("channel_id")
        and _known(subject.get("name"))
        and _valid_handle(subject.get("main"))
        and operation["installation"] == channel.get("installation")
        and uuid != channel["id"]
    ):
        # Read-only foreign channel view used solely to classify a disjoint Channel UUID observation as ("stale", "channel-mismatch").
        foreign = {
            **channel,
            "invocation_id": operation["invocation_id"],
            "id": uuid,
            "name": subject["name"],
            "main": subject["main"],
            "actor": operation["actor"],
        }
        rows = _message_page(foreign, messages_observation)
        if rows is not None and seq in rows:
            return {"status": "stale", "reason": "channel-mismatch"}
    rows = _message_page(channel, messages_observation)
    row = rows.get(seq) if rows is not None else None
    if row is None:
        return {"status": "held", "reason": "message-readback-unverified"}
    receipt = {"channel_id": uuid, "from": row["from"], "seq": row["seq"]}
    result = correlate_sender(channel=channel, reservation=reservation, receipt=receipt)
    proof = {}
    if not _body_matches(uuid, row, body_readback):
        result = {
            "status": "held",
            "reason": "body-pending" if row["bodyPending"] else "body-unverified",
        }
    elif result["status"] == "matched":
        binding = reservation.get("channel_delivery", {})
        assignment = reservation.get("assignment")
        operation_ref = reservation.get("request", {}).get("reference")
        pin = _message_pin(uuid, _message_identity(row))
        if binding and row["from"] != binding.get("from"):
            result = {"status": "stale", "reason": "sender-mismatch"}
        elif not _known(assignment_evidence.get("evidence")):
            result = {"status": "held", "reason": "assignment-evidence-unverified"}
        elif not _assignment_evidence_matches(
            assignment_evidence,
            assignment,
            operation_ref,
            pin,
        ):
            result = {"status": "stale", "reason": "assignment-mismatch"}
        elif (
            row["kind"] == "report"
            and isinstance(assignment, dict)
            and "procedure" in assignment
            and assignment["procedure"] is None
            and _known(assignment.get("checkpoint"))
            and _known(operation_ref)
        ):
            proof["intake_evidence"] = {
                "status": "intaken",
                **pin,
                "operation_ref": operation_ref,
                "evidence": assignment_evidence["evidence"],
            }
    return deepcopy(
        {
            **result,
            "receipt": receipt,
            "message": row,
            "body_readback": body_readback,
            **proof,
        }
    )


def _target_alias(target, field):
    if field == "plan":
        return selected_plan_reference(target)
    top, owned = target.get(field), target.get("squad", {}).get(field)
    return (top or owned) if not (top and owned and top != owned) else None


def valid_plan_reference(plan):
    """Accept inline plans and the exact P06/P07 file identity."""
    if _known(plan):
        return True
    if not isinstance(plan, dict) or plan.keys() != {"path", "sha256", "bytes"}:
        return False
    path, digest, size = plan["path"], plan["sha256"], plan["bytes"]
    return (
        _known(path)
        and "\0" not in path
        and normpath(path) == path
        and path not in (".", "/")
        and not path.startswith("//")
        and ".." not in path.split("/")
        and isinstance(digest, str)
        and re.fullmatch(r"sha256:[0-9a-f]{64}", digest) is not None
        and type(size) is int
        and size > 0
    )


def selected_plan_reference(target):
    top, owned = target.get("plan"), target.get("squad", {}).get("plan")
    if top is not None and owned is not None and top != owned:
        return None
    plan = top if top is not None else owned
    return plan if valid_plan_reference(plan) else None


def _target_field(assignment):
    target = assignment["target"]
    scope = assignment["work"]["assignment_scope"]
    procedure = assignment.get("procedure")
    node = assignment["checkpoint"] if procedure is None else procedure["node"]
    phase = target.get("procedure_plan", {}).get("squad_phases", {}).get(node)
    if (
        scope.startswith("affected-")
        or phase == "affected-result"
        or node == "assess-affected"
    ):
        phase = target.get("squad", {}).get("correction", {}).get("phase") or phase
    if (
        scope.endswith("-plan")
        or phase in ("task-plan", "epic-plan")
        or node in ("deliver-work", "assess-task-plan", "assess-epic-plan")
    ):
        return "plan"
    if _assessment_scope(assignment) or scope in (
        "affected-correction",
        "local-correction",
    ):
        return "candidate"
    return next(
        (
            field
            for field in ("candidate", "plan", "base")
            if field in target or field in target.get("squad", {})
        ),
        "base",
    )


def _assigned_target(assignment):
    field = _target_field(assignment)
    value = _target_alias(assignment["target"], field)
    return value if field == "plan" or _known(value) else None


def _assessment_scope(assignment):
    scope = assignment["work"]["assignment_scope"]
    return assignment["role"] == "evaluator" or scope in (
        "task-plan",
        "epic-plan",
        "task-result",
        "epic-contribution",
        "affected-result",
        "affected-epic",
        "integration",
    )


def _decision_matches(decision, uuid, row):
    assignment = decision.get("assignment")
    if not isinstance(assignment, dict):
        return False
    candidate = decision.get("candidate")
    try:
        procedure = assignment.get("procedure")
        if procedure is None:
            node = assignment.get("checkpoint")
            attempt = None
        else:
            native = procedure["native"]["current"]
            node = native["node"]["graph_node_id"]
            attempt = native["attempt"]["attempt_id"]
            if procedure["node"] != node or not _known(attempt):
                return False
        if (
            decision.get("node") != node
            or decision.get("attempt") != attempt
            or decision.get("scope") != assignment["work"]["assignment_scope"]
            or not valid_plan_reference(candidate)
            or candidate != _assigned_target(assignment)
        ):
            return False
    except (AttributeError, KeyError, TypeError):
        return False
    return (
        decision.get("kind") in (*DECISION_KINDS[row["kind"]], "stale-excluded")
        and decision.get("channel_id") == uuid
        and decision.get("from") == row["from"]
        and _bounded_integer(decision.get("seq"), 1)
        and decision["seq"] == row["seq"]
        and all(
            _known(decision.get(key))
            for key in (
                "node",
                "scope",
                "original_operation",
                "evidence",
            )
        )
    )


def _handling_ready(item, row, decision, pin):
    kind = decision["kind"]
    if kind == "final-result":
        intake = item.get("intake_evidence")
        return (
            isinstance(intake, dict)
            and intake.get("status") == "intaken"
            and _known(intake.get("evidence"))
            and intake.get("operation_ref") == decision["original_operation"]
            and _matches_message_pin(intake, pin)
        )
    if kind not in ("question", "relay-request"):
        return True
    effect = item.get("effect")
    if (
        not isinstance(effect, dict)
        or not _known(effect.get("evidence"))
        or effect.get("status") not in ("completed", "declined")
        or effect.get("original_operation") != decision["original_operation"]
        or not _bounded_integer(effect.get("seq"), 1)
        or effect["seq"] != row["seq"]
    ):
        return False
    if kind == "relay-request":
        return effect.get("target") == row["to"] and (
            effect["status"] == "declined" or effect.get("target_ready") is True
        )
    turn = item.get("turn_end")
    return (
        isinstance(turn, dict)
        and turn.get("ended") is True
        and turn.get("from") == row["from"]
        and turn.get("original_operation") == decision["original_operation"]
        and _bounded_integer(turn.get("seq"), 1)
        and turn["seq"] == row["seq"]
        and _known(turn.get("evidence"))
    )


def _recovery_messages(channel, original, observation, *, participant=False):
    readback = observation.get("readback")
    if (
        not isinstance(readback, dict)
        or readback.get("original_ref") != original["ref"]
    ):
        return None
    pages = readback.get("pages")
    if not isinstance(pages, list) or not pages:
        return None
    records, refs = {}, set()
    for page in pages:
        rows = _message_page(channel, page, original=original, participant=participant)
        if (
            rows is None
            or records.keys() & rows.keys()
            or page["operation"]["ref"] in refs
        ):
            return None
        records.update(rows)
        refs.add(page["operation"]["ref"])
    return records


def _ack_items(operation):
    sequences = operation["arguments"].get("seq")
    items = operation["subject"].get("items")
    if (
        not isinstance(sequences, list)
        or not sequences
        or not all(_bounded_integer(seq, 1) for seq in sequences)
        or sequences != sorted(set(sequences))
        or not isinstance(items, list)
        or len(items) != len(sequences)
    ):
        return None
    for seq, item in zip(sequences, items):
        if not isinstance(item, dict) or not all(
            isinstance(item.get(key), dict)
            and _bounded_integer(item[key].get("seq"), 1)
            and item[key]["seq"] == seq
            for key in ("message", "decision")
        ):
            return None
    return dict(zip(sequences, items))


def _first_handling(observation, item):
    proofs = observation.get("first_handling")
    if not isinstance(proofs, list):
        return None
    decision = item["decision"]
    matches = [
        proof
        for proof in proofs
        if isinstance(proof, dict)
        and isinstance(proof.get("decision"), dict)
        and proof["decision"].get("channel_id") == decision["channel_id"]
        and _bounded_integer(proof["decision"].get("seq"), 1)
        and proof["decision"].get("seq") == decision["seq"]
    ]
    if len(matches) != 1:
        return None
    proof = matches[0]
    if (
        proof["decision"] != decision
        or not _known(proof.get("evidence"))
        or (proof.get("note") is not None and not isinstance(proof["note"], str))
    ):
        return None
    return proof


def _ack_result(operation, data, observation):
    items = _ack_items(operation)
    handled, already = data.get("handled"), data.get("alreadyHandled")
    if (
        items is None
        or not all(
            isinstance(rows, list)
            and all(_bounded_integer(seq, 1) for seq in rows)
            and len(set(rows)) == len(rows)
            for rows in (handled, already)
        )
        or set(handled) & set(already)
        or set(handled) | set(already) != items.keys()
        or "note" not in data
        or data["note"] != operation["arguments"].get("note")
    ):
        return False
    return all(_first_handling(observation, items[seq]) is not None for seq in already)


def _handled_readback(operation, rows, observation):
    items = _ack_items(operation)
    if items is None:
        return False
    retry_note = operation["arguments"].get("note")
    for seq, item in items.items():
        row = rows.get(seq)
        proof = _first_handling(observation, item)
        if (
            row is None
            or proof is None
            or not row["handled"]
            or row["handleNote"] != proof.get("note", retry_note)
            or row["bodyPending"]
            or _body_bytes(row["body"]) is None
            or _message_identity(row) != item["message"]
        ):
            return False
    return True


def _participant_post_context(invocation, channel, participant, pending):
    state = _context(invocation, channel, None)
    _record(participant, "Posting participant")
    handle = _handle(participant.get("handle"))
    if pending is not None:
        _record(pending, "Pending participant post")
        if pending.get("kind") != "sorage-participant-post":
            raise ValueError("Expected a pending participant post")
        original = _operation(pending.get("operation"), participant=True)
        if original["tool"] != "channel_post":
            raise ValueError("Expected the original participant post descriptor")
    state["pending"] = pending
    if (
        channel is None
        or invocation["contract"] != "channel"
        or channel["invocation_id"] != invocation["id"]
        or channel["state"] not in ("open", "closed")
        or participant.get("installation") != channel["installation"]
        or not all(_known(participant.get(key)) for key in ("actor", "cwd", "evidence"))
        or not isabs(participant["cwd"])
        or participant["actor"] == channel["actor"]
        or handle == channel["main"]
        or _actor_runtime(participant.get("instance")) is None
    ):
        return state, False
    if pending is None:
        return state, True
    return state, (
        _matches_channel(original, channel, participant=True)
        and all(
            original[key] == participant[key]
            for key in ("installation", "actor", "cwd")
        )
        and original["arguments"].get("from") == handle
        and _actor_runtime(original["subject"].get("instance"))
        == _actor_runtime(participant["instance"])
    )


def _post_input(request, cwd):
    required = {"action", "ref", "original_operation"}
    native_fields = {"from", "kind", "to", "message_ref", "body", "bodyFile"}
    if request.keys() - required - native_fields - {"source"}:
        raise ValueError("Unexpected participant post fields")
    if not _known(request.get("original_operation")):
        raise ValueError("Post needs its original role operation")
    kind = _choice(request.get("kind"), MESSAGE_KINDS, "message kind")
    if (kind == "relay_request") != ("to" in request):
        raise ValueError("A relay request alone takes a target")
    if "to" in request:
        _handle(request["to"])
    if ("body" in request) == ("bodyFile" in request):
        raise ValueError("Post needs exactly one body source")
    arguments = {
        key: request[key]
        for key in ("from", "kind", "to", "body", "bodyFile")
        if key in request
    }
    if "message_ref" in request:
        reference = request["message_ref"]
        if not isinstance(reference, str) or any(
            category(char) in ("Cc", "Cs", "Zl", "Zp") for char in reference
        ):
            raise ValueError("Expected a single-line message reference")
        reference = reference.strip(NATIVE_WHITESPACE)
        if not 1 <= len(reference) <= 200 or len(reference.encode("utf-8")) > 800:
            raise ValueError("Message reference exceeds its bound")
        arguments["ref"] = reference
    body = arguments.get("body")
    if "bodyFile" in arguments:
        source = _record(request.get("source"), "Body file observation")
        root, path = source.get("resolved_cwd"), source.get("resolved_path")
        if (
            not _known(arguments["bodyFile"])
            or "\0" in arguments["bodyFile"]
            or source.get("path") != arguments["bodyFile"]
            or source.get("cwd") != cwd
            or not _known(source.get("evidence"))
            or not all(
                isinstance(part, str) and isabs(part) and normpath(part) == part
                for part in (root, path)
            )
        ):
            raise ValueError("Body file needs an attributable resolved path")
        if commonpath((root, path)) != root or path == root:
            return None, None
        body = source.get("body")
    raw = _body_bytes(body)
    if raw is None:
        raise ValueError("Expected a nonempty UTF-8 message body")
    return arguments, sha256(raw).hexdigest()


def plan_participant_post(
    *, invocation, channel, participant, pending, admission, request
):
    """Plan a new participant post or a read of its own unresolved post."""
    state, matched = _participant_post_context(
        invocation, channel, participant, pending
    )
    _record(request, "Participant post request")
    _record(admission, "Participant post admission")
    action = _choice(request.get("action"), ("post", "readback"), "participant action")
    if not matched or any(
        admission.get(key) != participant[key]
        for key in ("installation", "actor", "cwd")
    ):
        return _result(state, "blocked", "participant-identity-mismatch")
    if action == "readback":
        if pending is None:
            return _result(state, "held", "post-readback-unavailable")
        return _plan_message_readback(state, admission, request, owner=participant)
    if pending is not None:
        return _unresolved(state, None)
    handle = participant["handle"]
    roster = channel["participants"]
    sender = correlate_sender(
        channel=channel,
        reservation={"instance": participant["instance"]},
        receipt={"channel_id": channel["id"], "from": handle, "seq": 1},
    )
    if sender["status"] != "matched" or request.get("from") != handle:
        return _result(state, "blocked", "participant-unavailable")
    if channel["state"] != "open" or invocation["disposition"] != "active":
        return _result(state, "blocked", "channel-inactive")
    arguments, digest = _post_input(request, participant["cwd"])
    if arguments is None:
        return _result(state, "blocked", "source-outside-workspace")
    if "to" in arguments and roster.get(arguments["to"], {}).get("status") != "active":
        return _result(state, "blocked", "relay-target-unavailable")
    return _intent(
        state,
        admission,
        request.get("ref"),
        "channel_post",
        {"channel": channel["id"], **arguments},
        {
            **_subject(channel),
            "sha256": digest,
            "instance": participant["instance"],
            "original_operation": request["original_operation"],
        },
        owner=participant,
    )


def _post_metadata_matches(operation, row):
    arguments = operation["arguments"]
    return _message_row(row) and all(
        row[key] == arguments.get(key) for key in ("kind", "from", "to", "ref")
    )


def _post_body_status(operation, row):
    if row["bodyPending"]:
        return (
            "body-pending" if row["body"] is None and row["bodyPath"] is None else None
        )
    raw = _body_bytes(row["body"])
    if raw is None or not _body_path_matches(row["bodyPath"], len(raw)):
        return None
    if sha256(raw).hexdigest() != operation["subject"].get("sha256"):
        return "body-mismatch"
    return "post-observed"


def _recover_post(channel, operation, observation):
    rows = _recovery_messages(channel, operation, observation, participant=True)
    proof = observation.get("post_provenance")
    if rows is None or not isinstance(proof, dict) or not _known(proof.get("evidence")):
        return None
    seq = proof.get("seq")
    if not _bounded_integer(seq, 1) or any(
        proof.get(key) != value
        for key, value in {
            "original_ref": operation["ref"],
            "invocation_id": operation["invocation_id"],
            "installation": operation["installation"],
            "actor": operation["actor"],
            "cwd": operation["cwd"],
            "channel_id": channel["id"],
            "from": operation["arguments"]["from"],
        }.items()
    ):
        return None
    row = rows.get(seq)
    if (
        not _post_metadata_matches(operation, row)
        or _post_body_status(operation, row) != "post-observed"
        or not _body_matches(channel["id"], row, observation.get("body_readback"))
    ):
        return None
    return row


def observe_participant_post(*, invocation, channel, participant, pending, observation):
    """Observe the retained post without reapplying new-post roster admission."""
    state, matched = _participant_post_context(
        invocation, channel, participant, pending
    )
    _record(observation, "Participant post observation")
    if (
        not matched
        or pending is None
        or json.dumps(observation.get("operation"), sort_keys=True, allow_nan=False)
        != json.dumps(pending["operation"], sort_keys=True, allow_nan=False)
        or not _known(observation.get("evidence"))
    ):
        return _unresolved(state, observation)
    original = pending["operation"]
    basis = observation.get("basis")
    data = None
    reason = "post-observed"
    if basis == "same-channel-readback":
        row = _recover_post(channel, original, observation)
        if row is None:
            return _unresolved(state, observation)
    elif basis == "original-response":
        data = _native_data(original, observation)
        if data is None:
            envelope = observation.get("envelope")
            error = envelope.get("error") if isinstance(envelope, dict) else None
            if (
                original["transport"] == "mcp"
                and "bodyFile" in original["arguments"]
                and observation.get("outcome") == "response"
                and observation.get("rpc_error") is None
                and isinstance(error, dict)
                and envelope.get("ok") is False
                and error.get("code") == "SOURCE_OUTSIDE_WORKSPACE"
                and _known(error.get("message"))
            ):
                return _result(
                    {**state, "pending": None},
                    "blocked",
                    "source-outside-workspace",
                    native=observation,
                )
            # A participant refusal cannot change CO's Channel state.
            result = _refusal(state, original, observation)
            return {**result, "channel": deepcopy(channel)}
        row = data.get("message")
        if type(data.get("duplicate")) is not bool or not _post_metadata_matches(
            original, row
        ):
            return _unresolved(state, observation)
        reason = _post_body_status(original, row)
        if reason is None or (
            reason == "body-mismatch" and "bodyFile" not in original["arguments"]
        ):
            return _unresolved(state, observation)
    else:
        return _unresolved(state, observation)
    return {
        **_result(
            {**state, "pending": None},
            "blocked" if reason == "body-mismatch" else "posted",
            reason,
            native=observation,
        ),
        "receipt": {
            "channel_id": channel["id"],
            "from": row["from"],
            "seq": row["seq"],
        },
        "duplicate": data["duplicate"] if data is not None else None,
    }


def _linked_review_target_matches(observed, target, work, candidate):
    if isinstance(observed, str):
        return observed == candidate
    revision_fields = {"candidate", "revision", "commit", "head", "range"}
    if not any(observed.get(field) for field in revision_fields):
        return False
    owned = target.get("squad", {})
    identity = {**work, "work": work, "candidate": candidate}
    for field, value in observed.items():
        if field in identity:
            expected = identity[field]
        elif field in target and field in owned and target[field] != owned[field]:
            return False
        elif field in target or field in owned:
            expected = target.get(field, owned.get(field))
        elif field in revision_fields:
            expected = candidate
        else:
            return False
        if type(value) is not type(expected) or value != expected:
            return False
    return True


def linked_review_matches(assignment, delivery):
    """Bind a Review Brief to the issued Action before using its child results."""
    target = assignment.get("target", {})
    if "linked_review" not in target and "linked_review" not in delivery:
        return True
    review = delivery.get("linked_review")
    if not isinstance(review, dict) or review != target.get("linked_review"):
        return False
    try:
        inspect_review_children(review=review, children=[])
        native = assignment["procedure"]["native"]
        work = {
            key: assignment["work"][key]
            for key in ("repository", "workflow_owner", "epic", "task")
        }
        scope = _record(review.get("scope"), "Current review scope")
        candidate = _target_alias(target, "candidate")
        return (
            review.get("route") == "herdr"
            and assignment["authority"]["review"]["route"] == "herdr"
            and type(review.get("ordinal")) is int
            and review["ordinal"] > 0
            and review.get("session") == native["session"]["id"]
            and review.get("attempt") == native["current"]["attempt"]["attempt_id"]
            and scope.get("work") == work
            and type(scope.get("goal_revision")) is int
            and scope["goal_revision"] == native["goal_revision"]
            and _known(candidate)
            and scope.get("candidate") == candidate
            and _linked_review_target_matches(review["target"], target, work, candidate)
        )
    except (KeyError, TypeError, ValueError):
        return False


def inspect_review_children(*, review, children, recovery=None):
    """Check every required native child of the exact linked review."""
    _record(review, "Linked review")
    expected = review.get("expected_children")
    if (
        not _known(review.get("operation"))
        or not (isinstance(review.get("target"), dict) or _known(review.get("target")))
        or not isinstance(expected, dict)
        or not expected
        or not all(_known(seat) and _known(role) for seat, role in expected.items())
        or not isinstance(children, list)
    ):
        raise ValueError("Expected a review operation, target and required child seats")
    found, handles, references, invalid = set(), {}, {}, set()
    for child in children:
        _record(child, "Native review child")
        seat = child.get("seat")
        if not isinstance(seat, str) or seat not in expected:
            continue
        handle = child.get("handle")
        reference = child.get("native_reference")
        if seat in found or (
            child.get("operation") != review["operation"]
            or child.get("target") != review["target"]
            or child.get("role") != expected[seat]
            or not all(
                _known(child.get(key)) for key in ("status", "handle", "evidence")
            )
            or (reference is not None and not _known(reference))
        ):
            invalid.add(seat)
            continue
        for seen, identity in ((handles, handle), (references, reference)):
            if identity is not None:
                prior = seen.setdefault(identity, seat)
                if prior != seat:
                    invalid.update((seat, prior))
        if _known(child.get("report")) or (
            reference is not None and child.get("readable") is True
        ):
            found.add(seat)
        else:
            invalid.add(seat)
    missing = sorted(expected.keys() - found | invalid)
    if not missing:
        return {"status": "complete", "missing": []}
    unavailable = (
        isinstance(recovery, dict)
        and recovery.get("state") == "unavailable"
        and recovery.get("operation") == review["operation"]
        and recovery.get("target") == review["target"]
        and recovery.get("missing") == missing
        and _known(recovery.get("evidence"))
    )
    return {"status": "unavailable" if unavailable else "pending", "missing": missing}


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
        "inspect-upstream": inspect_upstream,
        "plan-participant-post": plan_participant_post,
        "observe-participant-post": observe_participant_post,
        "inspect-review-children": inspect_review_children,
    }
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in commands:
            raise ValueError(f"Expected one command: {', '.join(commands)}")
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


def scoped_zcode_claim(reservation):
    actor = reservation.get("instance") or {}
    assignment = reservation.get("assignment") or {}
    profiles = (
        actor,
        (actor.get("settings") or {}).get("observed"),
        assignment.get("target", {}).get("role_execution"),
        reservation.get("profile"),
        reservation,
    )
    return any(
        profile.get("surface") == "herdr-zcode"
        or profile.get("route") == "herdr-zcode"
        or isinstance(profile.get("cli"), str)
        and profile["cli"].strip().rsplit("/", 1)[-1].casefold()
        in {"herdr-zcode", "zcode"}
        for profile in profiles
        if isinstance(profile, dict)
    )


def scoped_reservation_surface(reservation):
    """Classify both transports and any retained ZCode claim fail-closed."""
    actor = reservation.get("instance") or {}
    wrapper = scoped_zcode_claim(reservation)
    if actor.get("route") == "native":
        return None if wrapper else "native"
    if actor.get("route") != "herdr":
        return None
    adapter = _herdr_adapter(actor)
    return "herdr-zcode" if adapter and wrapper else adapter
