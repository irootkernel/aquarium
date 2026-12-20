"""Typed Podway v3 runtime requests on the existing Gen2 transport."""

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from adaptive_admission import (
    NativeClient,
    resolve_podway_executable,
    uint,
    uuid_argument,
    valid_context_ref,
    valid_digest,
)
from adaptive_bundles import BundleError, read_regular, sha256
from adaptive_definitions import canonical_json, yaml_safe_load

OBSERVATION = "podway.observation-result/v8"
WRAPPED = "podway.mutation-observation-result/v2"
CURSOR_RESULT = "podway.successor-cursor-mutation-result/v1"
START_RESULT = "podway.successor-session-start-result/v1"
BOUNDARY_RESULT = "podway.successor-group-boundary-result/v1"
REPLAN_RESULT = "podway.successor-group-replan-result/v1"
DISPOSITION_RESULT = "podway.terminal-disposition-result/v2"
ARCHIVE_RESULT = "podway.successor-session-archive-show-result/v1"
LOOKUP_RESULT = "podway.outcome-lookup-result/v1"
CONTEXT_RESULT = "podway.session-context-result/v1"

STDIN_COMMANDS = {
    "item.record_many": (("record", "--stdin", "--with-observation"), WRAPPED),
    "goal.assess_criteria": (
        ("goal", "assess-criteria", "--stdin", "--with-observation"),
        WRAPPED,
    ),
    "group.activate": (("group", "activate", "--stdin"), BOUNDARY_RESULT),
    "group.replan": (("group", "replan", "--stdin"), REPLAN_RESULT),
}
CURSOR_COMMANDS = {
    "session.begin": ("begin",),
    "session.complete": ("complete",),
    "session.decide": ("decide",),
    "session.rework": ("rework",),
    "session.retry": ("retry",),
    "session.skip": ("skip",),
    "session.block": ("block",),
    "session.unblock": ("unblock",),
    "session.cancel": ("cancel",),
    "goal.define": ("goal", "define"),
    "goal.revise": ("goal", "revise"),
    "group.return": ("group", "return"),
}
WRAPPED_COMMANDS = {"session.begin", "session.complete", "session.decide"}

INPUT_FIELDS = {
    "session.start": ("title existing", "context_refs"),
    "session.start_replace": ("title reason successor_bundle_id", "actor context_refs"),
    "session.begin": ("", "goal criteria actor"),
    "session.complete": ("", ""),
    "session.decide": ("option reason", "actor"),
    "group.activate": ("group_bundle_id predecessor prior_work", ""),
    "group.return": ("", ""),
    "group.replan": ("option reason", ""),
    "item.record_many": ("operations", ""),
    "goal.assess_criteria": ("assessments", "actor"),
    "goal.define": ("goal criteria", "actor"),
    "goal.revise": ("goal criteria reason reactivate", "actor"),
    "session.rework": ("target reason", "actor"),
    "session.retry": ("reason", ""),
    "session.block": ("reason", ""),
    "session.cancel": ("reason", ""),
    "session.skip": ("", "reason"),
    "session.unblock": ("", "blocker_id all"),
    "session.terminal_disposition": ("kind", "summary reference reason actor"),
}
CURSOR_FIELDS = "session session_revision attempt goal_revision selected_group"
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]{0,63}")
MANIFEST = "sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804"


# Released Podway 0.2.20 error-codes.json. Internal, unreadable Store,
# migration and uncertain-COMMIT errors still require outcome reconciliation.
REFUSAL_CODES = {
    1: frozenset(
        {
            "ARTIFACT_CHANGED",
            "ARTIFACT_MEDIA_TYPE_NOT_ALLOWED",
            "ARTIFACT_NOT_FOUND",
            "ATTEMPT_CONTENT_LIMIT_EXCEEDED",
            "ATTEMPT_NOT_FOUND",
            "BLOCKERS_PRESENT",
            "BLOCKER_LIMIT_REACHED",
            "BLOCKER_NOT_FOUND",
            "CRITERION_CITATION_INVALID",
            "CRITERION_MODE_MIXED",
            "CRITERION_NOT_FOUND",
            "CRITERION_RESULT_MISSING",
            "DECISION_REASON_MISSING",
            "DELEGATION_ALREADY_ACCEPTED",
            "DELEGATION_BINDING_MISMATCH",
            "DELEGATION_NOT_APPLICABLE",
            "DELEGATION_RECEIPT_REQUIRED",
            "DELEGATION_RECEIPT_STALE",
            "EVIDENCE_NOT_AVAILABLE",
            "EVIDENCE_REFERENCE_UNRESOLVED",
            "FRESH_GOAL_ASSESSMENT_MISSING",
            "GOAL_ASSESSMENT_OUTCOME_NOT_ALLOWED",
            "GOAL_REVISION_TARGET_NOT_ALLOWED",
            "GOAL_REVISION_TARGET_NOT_REVISION_SAFE",
            "GOAL_TRACKING_NOT_ENABLED",
            "GRAPH_NODE_NOT_FOUND",
            "GRAPH_NODE_TYPE_MISMATCH",
            "ITEM_CONSTRAINT_FAILED",
            "ITEM_NOT_FOUND",
            "ITEM_TYPE_MISMATCH",
            "LIST_VALUE_DUPLICATE",
            "LIST_VALUE_NOT_FOUND",
            "MANUAL_REWORK_TARGET_NOT_ALLOWED",
            "MANUAL_REWORK_TARGET_NOT_ON_TRACE",
            "NODE_DEFINITION_NOT_FOUND",
            "OPTION_GUARD_UNSATISFIED",
            "OPTION_NOT_ALLOWED",
            "PRESET_NOT_FOUND",
            "PROCEDURE_INVALID",
            "PROCEDURE_NOT_FOUND",
            "PROCEDURE_SCHEMA_UNSUPPORTED",
            "PROCEDURE_V2_SCHEMA_INVALID",
            "REACTIVATION_FLAG_REQUIRED",
            "REQUIRED_ITEMS_MISSING",
            "ROUTE_NOT_ALLOWED",
            "SESSION_ALREADY_EXISTS",
            "SESSION_ARCHIVE_LIMIT_REACHED",
            "SESSION_ARCHIVE_NOT_ELIGIBLE",
            "SESSION_ARCHIVE_NOT_FOUND",
            "SESSION_CANCELLED",
            "SESSION_GOAL_ALREADY_DEFINED",
            "SESSION_GOAL_MISSING",
            "SESSION_NOT_FOUND",
            "SESSION_NOT_RUNNING",
            "SESSION_NOT_TERMINAL",
            "SESSION_RESET_NOT_ELIGIBLE",
            "STAGE_NOT_SKIPPABLE",
            "WORKSPACE_ALREADY_INITIALIZED",
            "GROUP_EXECUTION_NOT_FOUND",
            "OUTCOME_LOOKUP_BUDGET_EXCEEDED",
            "RESPONSE_BUDGET_EXCEEDED",
            "SESSION_TERMINAL_DISPOSITION_ALREADY_RECORDED",
            "GROUP_ACTIVATION_NOT_ALLOWED",
            "GROUP_RETURN_NOT_ALLOWED",
        }
    ),
    2: frozenset(
        {
            "COMMAND_RETIRED",
            "CONFIRMATION_REQUIRED",
            "DIGEST_CONFIRMATION_REQUIRED",
            "EVIDENCE_PAGE_TOKEN_EXHAUSTED",
            "IDEMPOTENCY_KEY_REUSED",
            "REQUEST_INVALID",
            "REQUEST_TOO_LARGE",
        }
    ),
    4: frozenset(
        {
            "ATTEMPT_NOT_CURRENT",
            "BLOCKER_NOT_CURRENT",
            "EVIDENCE_PAGE_TOKEN_STALE",
            "EVIDENCE_REFERENCE_STALE",
            "GOAL_REVISION_STALE",
            "ITEM_ALREADY_SET",
            "ITEM_REVISION_CONFLICT",
            "PROCEDURE_DIGEST_MISMATCH",
            "SESSION_ID_MISMATCH",
            "SESSION_REVISION_CONFLICT",
            "SESSION_START_STATE_CONFLICT",
            "WORKSPACE_BUSY",
            "WORKSPACE_MAINTENANCE",
            "WORKSPACE_UUID_MISMATCH",
            "GROUP_DEFINITION_MISMATCH",
            "GROUP_SELECTION_STALE",
            "HISTORY_PAGE_TOKEN_STALE",
            "GROUP_PLAN_STALE",
        }
    ),
    5: frozenset(
        {
            "ARTIFACT_UNREADABLE",
            "BARE_GIT_REPOSITORY",
            "LEGACY_RUNTIME_STATE_UNSUPPORTED",
            "NOT_A_GIT_WORKTREE",
            "PATH_OUTSIDE_WORKTREE",
            "SESSION_START_DECISION_REQUIRED",
            "USER_CONFIG_INVALID",
            "WORKSPACE_CONFIG_INVALID",
            "WORKSPACE_CONTRACT_MISMATCH",
            "WORKSPACE_ID_CONFLICT",
            "WORKSPACE_INIT_CONFLICT",
            "WORKSPACE_NOT_INITIALIZED",
            "WORKSPACE_PATH_UNSAFE",
            "WORKSPACE_SCHEMA_UNSUPPORTED",
            "WORKTREE_GONE",
        }
    ),
}


def definitive_refusal(error):
    """Only a matching catalog code and native process exit prove rejection."""
    exit_status = error.details.get("native_exit_status")
    return type(exit_status) is int and error.code in REFUSAL_CODES.get(exit_status, ())


def require(condition, message, code="invalid-input"):
    if not condition:
        raise BundleError(code, message)


def closed(value, required, optional=""):
    fields = set(required.split())
    require(
        isinstance(value, dict)
        and fields <= value.keys() <= fields | set(optional.split()),
        "Missing or unknown fields in runtime object",
    )
    return value


def strict_json(raw):
    def pairs(entries):
        result = {}
        for key, value in entries:
            require(key not in result, "Duplicate runtime JSON field")
            result[key] = value
        return result

    def reject(_):
        raise BundleError("invalid-input", "Runtime JSON supports integers only")

    def integer(value):
        number = int(value)
        require(-(2**63) <= number <= 2**64 - 1, "Runtime integer is out of range")
        return number

    return json.loads(
        raw,
        object_pairs_hook=pairs,
        parse_float=reject,
        parse_constant=reject,
        parse_int=integer,
    )


def bounded_text(value, maximum, *, byte_bound=False):
    require(
        isinstance(value, str) and value.strip() and "\x00" not in value,
        "Expected nonblank text",
    )
    size = len(value.encode("utf-8")) if byte_bound else len(value)
    require(size <= maximum, "Runtime text exceeds its native bound")
    return value


def identifier(value):
    require(
        isinstance(value, str) and IDENTIFIER.fullmatch(value),
        "Invalid native identifier",
    )
    return value


def bundle_id(value):
    require(
        isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value),
        "Invalid bundle ID",
    )
    return value


def scoped_attempt(attempt, session):
    closed(attempt, "session base_digest scope node attempt")
    require(
        attempt["session"] == session and valid_digest(attempt["base_digest"]),
        "Invalid scoped attempt",
    )
    identifier(attempt["node"])
    uuid_argument(attempt["attempt"])
    scope = closed(attempt["scope"], "kind", "group_execution_id definition_digest")
    if scope["kind"] == "base":
        closed(scope, "kind")
    else:
        closed(scope, "kind group_execution_id definition_digest")
        require(
            scope["kind"] == "group" and valid_digest(scope["definition_digest"]),
            "Invalid Group scope",
        )
        uuid_argument(scope["group_execution_id"])
    return attempt


def checked_cursor(cursor):
    closed(cursor, CURSOR_FIELDS)
    session = uuid_argument(cursor["session"])
    require(uint(cursor["session_revision"]), "Invalid session revision")
    require(
        cursor["goal_revision"] is None or uint(cursor["goal_revision"], low=1),
        "Invalid goal revision",
    )
    if cursor["selected_group"] is not None:
        uuid_argument(cursor["selected_group"])
    if cursor["attempt"] is not None:
        scope = scoped_attempt(cursor["attempt"], session)["scope"]
        if scope["kind"] == "group":
            require(
                scope["group_execution_id"] == cursor["selected_group"],
                "Attempt selection differs",
            )
    return cursor


def checked_goal(value):
    goal = bounded_text(value["goal"], 1000)
    rows = value.get("criteria")
    require(
        isinstance(rows, list) and 1 <= len(rows) <= 16, "Expected 1–16 goal criteria"
    )
    ids = set()
    for row in rows:
        closed(row, "id statement")
        name = identifier(row["id"])
        require(name not in ids, "Duplicate goal criterion")
        ids.add(name)
        bounded_text(row["statement"], 300)
    return {"statement": goal, "criteria": rows}


def checked_context_refs(refs):
    require(
        isinstance(refs, list) and len(refs) <= 16,
        "Expected at most 16 correlation context refs",
    )
    seen = set()
    for ref in refs:
        require(valid_context_ref(ref), "Invalid correlation context ref")
        require(ref not in seen, "Duplicate correlation context ref")
        seen.add(ref)
    return tuple(refs)


def checked_apply(value):
    closed(value, "schema command expected idempotency_key input")
    command = value["command"]
    require(
        value["schema"] == "aquarium.adaptive-apply-input/v1"
        and isinstance(command, str)
        and command in INPUT_FIELDS,
        "Unknown native operation",
    )
    expected = closed(value["expected"], "workspace_uuid cursor bundle_id operation")
    uuid_argument(expected["workspace_uuid"])
    bundle_id(expected["bundle_id"])
    body = closed(value["input"], *INPUT_FIELDS[command])
    bounded_text(value["idempotency_key"], 256, byte_bound=True)
    cursor = expected["cursor"]
    no_session = command == "session.start" and body["existing"] == "absent"
    require((cursor is None) == no_session, "Start and cursor preconditions differ")
    if cursor is not None:
        checked_cursor(cursor)
    operation = expected["operation"]
    lifecycle = command in {
        "session.start",
        "session.start_replace",
        "session.begin",
        "session.terminal_disposition",
    }
    terminal_revise = command == "goal.revise" and body.get("reactivate") is True
    require(
        (operation is None) == (lifecycle or terminal_revise),
        "Expected operation and lifecycle differ",
    )
    if operation is not None:
        closed(operation, "node digest")
        require(
            isinstance(operation["node"], str)
            and re.fullmatch(r"(?:base|group)/[a-z][a-z0-9-]{0,63}", operation["node"])
            and valid_digest(operation["digest"]),
            "Invalid qualified operation pin",
        )
    if command == "session.start":
        require(
            body["existing"] in {"absent", "archive-disposed"}, "Unknown start policy"
        )
    for key, bound in (
        ("title", 500),
        ("reason", 2000),
        ("actor", 256),
        ("summary", 4000),
        ("reference", 4000),
    ):
        if key in body:
            bounded_text(body[key], bound)
    for key in ("option", "target"):
        if key in body:
            identifier(body[key])
    if command in {"goal.define", "goal.revise"} or command == "session.begin" and body:
        require("goal" in body and "criteria" in body, "Incomplete goal")
        checked_goal(body)
    if command == "goal.revise":
        require(type(body["reactivate"]) is bool, "Invalid reactivation flag")
    if command == "session.unblock":
        require(
            body == {"all": True}
            and body["all"] is True
            or set(body) == {"blocker_id"},
            "Choose an exact blocker or all",
        )
        if "blocker_id" in body:
            uuid_argument(body["blocker_id"])
    if command == "session.terminal_disposition":
        kind = body["kind"]
        require(kind in {"handed_off", "not_required"}, "Unknown disposition")
        closed(
            body,
            "kind summary reference" if kind == "handed_off" else "kind reason",
            "actor",
        )
    if command == "session.start_replace":
        bundle_id(body["successor_bundle_id"])
    if "context_refs" in body:
        checked_context_refs(body["context_refs"])
    if command == "group.activate":
        bundle_id(body["group_bundle_id"])
        checked_prior_work(body["predecessor"], body["prior_work"])
    return value


def checked_prior_work(predecessor, rows):
    require(
        isinstance(rows, list)
        and len(rows) <= 128
        and bool(rows) == (predecessor is not None),
        "Predecessor and prior work must agree",
    )
    if predecessor is not None:
        uuid_argument(predecessor)
    for row in rows:
        closed(row, "group_execution_id choice rationale", "item attempt")
        uuid_argument(row["group_execution_id"])
        require(
            row["choice"] in {"retain", "revalidate", "modify", "revert"}
            and not {"item", "attempt"} <= row.keys(),
            "Invalid prior-work disposition",
        )
        bounded_text(row["rationale"], 2000)
        if "attempt" in row:
            uuid_argument(row["attempt"])
        if "item" in row:
            item = closed(row["item"], "attempt item value_digest")
            uuid_argument(item["attempt"])
            identifier(item["item"])
            require(
                valid_digest(item["value_digest"]), "Invalid prior-work item digest"
            )


def checked_observation(value, workspace, session):
    require(
        isinstance(value, dict) and value.get("schema") == OBSERVATION,
        "Expected a v8 observation",
        "unsupported-runtime",
    )
    NativeClient._observation(value, workspace, session)
    cursor = checked_cursor(value["cursor"])
    selection = value.get("selection")
    require(
        (selection or {}).get("execution") == cursor["selected_group"],
        "Observation selection differs",
        "stale-observation",
    )
    for field in ("decision_entry", "next_decision_entry"):
        require(
            field in value and (value[field] is None or uint(value[field], low=1)),
            "Invalid Decision entry ordinal",
        )
    return value


def stdin_context(workspace, cursor, key):
    return {
        "workspace_uuid": workspace,
        "idempotency_key": key,
        "cursor": {name: value for name, value in cursor.items() if name != "session"},
    }


def direct_identity(command, workspace, preconditions, payload):
    return {
        "protocol_major": 1,
        "command": command,
        "workspace_id": workspace,
        "preconditions": preconditions,
        "payload": payload,
    }


@dataclass(frozen=True)
class NativeRequest:
    command: str
    argv: tuple
    schema: str
    key: str
    workspace: str
    scope: str
    identity: bytes
    stdin: bytes | None = None
    context_refs: tuple = ()

    @property
    def digest(self):
        return sha256(self.identity)

    @property
    def outcome_scope(self):
        # The v0.2.20 Store rebinds the initially workspace-scoped start
        # request to the session it creates before persisting its outcome.
        # See podway-store/direct_store/transaction.rs:897.
        if self.command in {"session.start", "session.start_replace"}:
            return "session"
        return self.scope

    def execution_argv(self):
        """Include repeatable --context-ref flags only at invocation time."""
        if not self.context_refs:
            return self.argv
        extra = []
        for ref in self.context_refs:
            extra.extend(("--context-ref", ref))
        return (*self.argv, *extra)

    def pending(self):
        return {
            "command": self.command,
            "argv": list(self.argv),
            "schema": self.schema,
            "key": self.key,
            "workspace": self.workspace,
            "scope": self.scope,
            "identity": self.identity.decode(),
            "request_digest": self.digest,
            "stdin": None if self.stdin is None else self.stdin.decode(),
        }


def start_request(command, workspace, key, cursor, source, digest, body):
    replace = command == "session.start_replace"
    wrap = cursor is None and not replace
    context_refs = (
        checked_context_refs(body["context_refs"]) if "context_refs" in body else ()
    )
    argv = [
        "start",
        "--procedure",
        source,
        "--expect-procedure-digest",
        digest,
        "--task",
        body["title"],
        "--if-workspace-uuid",
        workspace,
        "--idempotency-key",
        key,
    ]
    # Per Podway v0.2.20 XREFS, context refs never enter direct request identity,
    # idempotency, or persisted pending records; execution_argv() appends them.
    pre = {"procedure_digest": digest, "expected_procedure_digest": digest}
    payload = {"source": {"procedure": source}, "task_title": body["title"]}
    if cursor is not None:
        pre.update(
            session_id=cursor["session"], session_revision=cursor["session_revision"]
        )
        argv.extend(
            (
                "--if-session-id",
                cursor["session"],
                "--if-session-revision",
                str(cursor["session_revision"]),
            )
        )
    if replace:
        payload["deletion"] = {
            "mode": "supersede",
            "reason": body["reason"],
            "actor": body.get("actor"),
        }
        argv.extend(("--on-existing", "preserve", "--supersede-reason", body["reason"]))
        if "actor" in body:
            argv.extend(("--actor", body["actor"]))
    identity = direct_identity(command, workspace, pre, payload)
    if wrap:
        argv.append("--with-observation")
        identity["return_observation"] = True
    return NativeRequest(
        command,
        tuple(argv),
        WRAPPED if wrap else START_RESULT,
        key,
        workspace,
        "workspace",
        canonical_json(identity),
        context_refs=context_refs,
    )


def disposition_request(command, workspace, key, cursor, body):
    kind = body["kind"]
    argv = ["disposition", kind.replace("_", "-")]
    fields = ("summary", "reference") if kind == "handed_off" else ("reason",)
    for field in fields:
        argv.extend(("--" + field, body[field]))
    if "actor" in body:
        argv.extend(("--actor", body["actor"]))
    pre = {
        "session_id": cursor["session"],
        "session_revision": cursor["session_revision"],
    }
    argv.extend(
        (
            "--if-workspace-uuid",
            workspace,
            "--if-session-id",
            cursor["session"],
            "--if-session-revision",
            str(cursor["session_revision"]),
            "--idempotency-key",
            key,
        )
    )
    payload = {
        "disposition": {field: body[field] for field in ("kind", *fields)},
        "actor": body.get("actor"),
    }
    return NativeRequest(
        command,
        tuple(argv),
        DISPOSITION_RESULT,
        key,
        workspace,
        "session",
        canonical_json(direct_identity(command, workspace, pre, payload)),
    )


def scoped_request(command, workspace, key, cursor, payload, *, native_body=None):
    if command in STDIN_COMMANDS:
        argv, schema = STDIN_COMMANDS[command]
        stdin = canonical_json(
            {"context": stdin_context(workspace, cursor, key), **payload}
        )
        wrap = schema == WRAPPED
    else:
        arguments, native_body = cursor_arguments(command, payload)
        wrap = command in WRAPPED_COMMANDS
        schema = (
            WRAPPED
            if wrap
            else BOUNDARY_RESULT
            if command == "group.return"
            else CURSOR_RESULT
        )
        argv = (
            *CURSOR_COMMANDS[command],
            *arguments,
            "--if-workspace-uuid",
            workspace,
            "--if-cursor",
            canonical_json(cursor).decode(),
            "--idempotency-key",
            key,
        )
        if wrap:
            argv = (*argv, "--with-observation")
        stdin = None
    identity = {
        "command": command,
        "workspace": workspace,
        "session": cursor["session"],
        "fences": cursor,
        "body": native_body,
        "return_observation": wrap,
    }
    return NativeRequest(
        command,
        argv,
        schema,
        key,
        workspace,
        "session",
        canonical_json(identity),
        stdin,
    )


def cursor_arguments(command, body):
    args = []
    native = {}
    if command in {"session.begin", "goal.define", "goal.revise"}:
        goal = checked_goal(body) if "goal" in body else None
        if goal:
            args.extend(("--goal", goal["statement"]))
            for row in goal["criteria"]:
                args.extend(("--criterion", row["id"] + "=" + row["statement"]))
        native = goal if command == "goal.define" else {"goal": goal}
        if command == "goal.revise":
            basis = body["working_copy_basis"]
            native.update(
                target=body["target"],
                reactivate=body["reactivate"],
                working_copy_basis=basis,
                feedback=body["feedback"],
            )
            args.extend(
                (
                    "--rework-to",
                    body["target"],
                    "--basis-description",
                    basis["descriptor"],
                    "--basis-digest",
                    basis["digest"],
                    "--feedback",
                    body["feedback"],
                )
            )
            if body["reactivate"]:
                args.append("--reactivate")
    if command == "session.unblock":
        native = {"all": True} if "all" in body else {"blocker": body["blocker_id"]}
        args.append("--all" if "all" in body else body["blocker_id"])
    if command == "session.skip":
        native["reason"] = body.get("reason")
    for field, flag in (
        ("option", "--option"),
        ("reason", "--reason"),
        ("actor", "--actor"),
    ):
        if field in body:
            args.extend((flag, body[field]))
            native[field] = body[field]
    if command == "session.rework":
        args.extend(("--to", body["target"]))
        native["target"] = body["target"]
    return args, native


def request_from_pending(value):
    closed(
        value, "command argv schema key workspace scope identity request_digest stdin"
    )
    require(
        value["command"] in INPUT_FIELDS and value["scope"] in {"workspace", "session"},
        "Invalid pending operation",
    )
    identity = value["identity"].encode()
    require(
        sha256(identity) == value["request_digest"], "Pending request digest differs"
    )
    return NativeRequest(
        value["command"],
        tuple(value["argv"]),
        value["schema"],
        value["key"],
        value["workspace"],
        value["scope"],
        identity,
        None if value["stdin"] is None else value["stdin"].encode(),
    )


def mutation_result(request, envelope):
    require(
        isinstance(envelope, dict)
        and envelope.get("schema") == "podway.output/v4"
        and envelope.get("command") == request.command,
        "Native receipt command differs",
        "unsupported-runtime",
    )
    require(
        envelope.get("workspace", {}).get("uuid") == request.workspace,
        "Native receipt workspace differs",
        "stale-observation",
    )
    result = envelope.get("result")
    require(
        isinstance(result, dict) and result.get("schema") == request.schema,
        "Wrong native result family",
        "unsupported-runtime",
    )
    observation = None
    if request.schema == WRAPPED:
        nested = START_RESULT if request.command == "session.start" else CURSOR_RESULT
        observation = checked_observation(
            result.get("observation"), request.workspace, None
        )
        require(
            result.get("workspace_sequence") == observation["workspace_sequence"],
            "Wrapped sequence differs",
        )
        result = result.get("mutation_result")
        require(
            isinstance(result, dict) and result.get("schema") == nested,
            "Wrong nested native result family",
        )
    if result["schema"] != DISPOSITION_RESULT:
        require(
            result.get("operation") == request.command,
            "Native receipt operation differs",
        )
    if result["schema"] == CURSOR_RESULT:
        cursor = checked_cursor(result.get("cursor"))
        fences = strict_json(request.identity)["fences"]
        require(
            cursor["session"] == fences["session"]
            and result.get("revision_before") == fences["session_revision"]
            and cursor["session_revision"] >= fences["session_revision"]
            and type(result.get("changed")) is bool,
            "Native cursor receipt differs",
        )
        if observation is not None:
            require(
                cursor == observation["cursor"]
                and result.get("lifecycle") == observation["lifecycle"],
                "Wrapped cursor differs",
            )
    return result, observation


class FirstStartIncident(BundleError):
    """A native first start committed outside its authorized absence window."""


def mutation_response_shape(load):
    """Fingerprint the complete output envelope and its reachable schema nodes."""
    prefix = "urn:podway:schema:"
    output = prefix + "output:v4"
    lookup_response = output + "#/$defs/mutationOutput"
    schemas, shapes = {}, {}

    def visit(reference):
        # The outcome reference loops back through the independently checked
        # mutationOutput wrapper to the output envelope.
        if reference in shapes or reference == lookup_response:
            return
        owner, _, pointer = reference.partition("#")
        name = owner.removeprefix(prefix)
        require(
            owner != name
            and re.fullmatch(r"[a-z0-9-]+:v[0-9]+", name)
            and (not pointer or pointer.startswith("/")),
            "Unresolved retained response schema reference",
        )
        if owner not in schemas:
            document = strict_json(
                load(f"schemas/{name.replace(':', '-')}.schema.json")
            )
            require(
                document["$id"] == owner
                and document["$schema"]
                == "https://json-schema.org/draft/2020-12/schema",
                "Retained response schema identity differs",
            )
            schemas[owner] = document
        node = schemas[owner]
        for token in pointer.split("/")[1:]:
            part = token.replace("~1", "/").replace("~0", "~")
            if isinstance(node, list):
                require(
                    re.fullmatch(r"0|[1-9][0-9]*", part) and int(part) < len(node),
                    "Unresolved response schema array reference",
                )
                part = int(part)
            node = node[part]
        shapes[reference] = None
        shapes[reference] = shape(node, owner)

    def shape(node, owner):
        if not isinstance(node, dict):
            return node
        reference = node.get("$ref")
        if reference is not None:
            require(
                isinstance(reference, str), "Invalid retained response schema reference"
            )
            visit(owner + reference if reference.startswith("#") else reference)
        result = {
            key: value
            for key, value in node.items()
            if key not in {"$defs", "$comment", "description", "title"}
        }
        # Keep every constraint in the fingerprint, including unfamiliar keywords.
        # Recurse through schema positions without treating literal values as schemas.
        for key in {
            "properties",
            "patternProperties",
            "dependentSchemas",
        } & result.keys():
            fields = result[key]
            require(isinstance(fields, dict), "Invalid retained response schema fields")
            result[key] = {name: shape(value, owner) for name, value in fields.items()}
        for key in {
            "items",
            "contains",
            "additionalProperties",
            "propertyNames",
            "if",
            "then",
            "else",
            "not",
        } & result.keys():
            result[key] = shape(result[key], owner)
        for key in {"allOf", "anyOf", "oneOf", "prefixItems"} & result.keys():
            result[key] = [shape(value, owner) for value in result[key]]
        return result

    visit(prefix + "outcome-lookup-result:v1")
    visit(output)
    return sha256(canonical_json(shapes))


def verify_mutation_output(load, commands):
    """Resolve the retained outcome response and its consumed Gen2 result branches."""
    output = closed(
        strict_json(load("schemas/output-v4.schema.json")),
        "$schema $id type additionalProperties required properties oneOf $defs",
        "$comment title description",
    )
    output_id = "urn:podway:schema:output:v4"
    components_id = "urn:podway:schema:v2-result-components:v4"
    fields = output["properties"]
    definitions = output["$defs"]
    parent, filter_ = closed(definitions["mutationOutput"], "allOf")["allOf"]
    command_filter = closed(filter_, "properties")["properties"]
    enum = closed(closed(command_filter, "command")["command"], "enum")["enum"]
    require(
        output["$id"] == output_id
        and output["type"] == "object"
        and output["additionalProperties"] is False
        and set(output["required"])
        == {"schema", "request_id", "command", "generated_at", "result", "warnings"}
        and set(output["required"]) <= fields.keys()
        and fields["schema"] == {"const": "podway.output/v4"}
        and fields["command"]["type"] == "string"
        and fields["result"] == {"type": "object"}
        and fields["workspace"] == {"$ref": components_id + "#/$defs/workspace"}
        and fields["session"] == {"$ref": components_id + "#/$defs/sessionOutput"}
        and parent == {"$ref": output_id}
        and isinstance(enum, list)
        and commands.keys() <= set(enum),
        "Native retained mutation envelope differs",
    )
    components = strict_json(load("schemas/v2-result-components-v4.schema.json"))
    require(
        components["$id"] == components_id
        and set(components["$defs"]["workspace"]["required"])
        == {"uuid", "root", "latest_workspace_sequence"}
        and set(components["$defs"]["sessionOutput"]["required"])
        == {"id", "title", "lifecycle", "revision_before", "revision_after"},
        "Native retained mutation fences differ",
    )
    boundary_fields = "schema operation revision_before revision closed_attempt active_attempt execution_id group_outcome group_terminal_attempt counters guidance"
    branches = (
        (
            "sessionStart",
            START_RESULT,
            "",
            "schema operation procedure_schema procedure_digest default_group_digest dry_run session_state goal_tracking goal_defined active_attempt goal_revision entry_graph_node_id",
        ),
        (
            "terminalDisposition",
            DISPOSITION_RESULT,
            "workspace",
            "schema session_id session_revision disposition",
        ),
        (
            "successorCursorMutation",
            CURSOR_RESULT,
            "workspace session",
            "schema operation revision_before cursor lifecycle changed",
        ),
        (
            "successorGroupBoundary",
            BOUNDARY_RESULT,
            "workspace session",
            boundary_fields,
        ),
        (
            "successorGroupReplan",
            REPLAN_RESULT,
            "workspace session",
            boundary_fields + " decision closure",
        ),
        (
            "successorMutationObservation",
            WRAPPED,
            "workspace session",
            "schema workspace_sequence mutation_result observation",
        ),
    )
    for name, schema, required, result_fields in branches:
        branch = definitions[name]
        properties = branch["properties"]
        command = properties["command"]
        due = {verb for verb, rule in commands.items() if schema in rule["results"]}
        accepted = set(command["enum"]) if "enum" in command else {command["const"]}
        native = schema.removeprefix("podway.")
        identity = "urn:podway:schema:" + native.replace("/", ":")
        payload = strict_json(
            load("schemas/" + native.replace("/", "-") + ".schema.json")
        )
        result = properties["result"]
        if name == "sessionStart":
            [dry_run] = branch["allOf"]
            require(
                dry_run
                == {
                    "if": {
                        "properties": {
                            "result": {
                                "properties": {"dry_run": {"const": False}},
                                "required": ["dry_run"],
                            }
                        },
                        "required": ["result"],
                    },
                    "then": {"required": ["workspace"]},
                }
                and payload["allOf"]
                == [
                    {
                        "if": {"properties": {"dry_run": {"const": True}}},
                        "then": {
                            "not": {
                                "anyOf": [
                                    {"required": ["session_id"]},
                                    {"required": ["revision"]},
                                ]
                            }
                        },
                        "else": {"required": ["session_id", "revision"]},
                    }
                ],
                "Native retained start fences differ",
            )
            result = next(
                (arm for arm in result["oneOf"] if arm == {"$ref": identity}), {}
            )
        if schema == WRAPPED:
            wrapped = payload["properties"]
            require(
                wrapped["observation"]
                == {"$ref": "urn:podway:schema:observation-result:v8"}
                and {"$ref": "urn:podway:schema:successor-cursor-mutation-result:v1"}
                in wrapped["mutation_result"]["oneOf"]
                and {"$ref": "urn:podway:schema:successor-session-start-result:v1"}
                in wrapped["mutation_result"]["oneOf"],
                "Native wrapped mutation receipt differs",
            )
        require(
            {"$ref": "#/$defs/" + name} in output["oneOf"]
            and due <= accepted
            and set(branch.get("required", [])) == set(required.split())
            and result == {"$ref": identity}
            and payload["$id"] == identity
            and payload["properties"]["schema"] == {"const": schema}
            and set(payload["required"]) == set(result_fields.split())
            and set(result_fields.split()) <= payload["properties"].keys(),
            f"Native retained mutation response differs: {schema}",
        )
    require(
        mutation_response_shape(load)
        in {
            # Official v0.2.20 output-v4 envelope and retained-mutation projections.
            "sha256:494b6ffb91a9ccb4e86d78e9414761630b58f7b0f6a48ab5b26cfc587e868fe8",
            "sha256:c9ef9a267d3f49e8580f45e3cd682292133de5b52ba5488f1955ffd9aa56d94e",
            "sha256:0f08ed06e9e25af9aafc1d790dd535f5ec3f98ad3c7d4ed533382633a008212b",
        },
        "Native retained mutation response field contract differs",
    )


def release_contract(executable, identity):
    """Verify a producer-declared request contract for a new manifest identity."""
    root = executable.parent.parent / "share" / "podway"
    manifest_path = Path("contracts/contract-manifest-v2.json")
    manifest = closed(
        strict_json(read_regular(root, manifest_path)),
        "schema_version product product_version assets digest",
    )
    digest = sha256(
        canonical_json(
            {key: value for key, value in manifest.items() if key != "digest"}
        )
    )
    require(
        manifest["schema_version"] == "podway.contract-manifest/v2"
        and manifest["product"] == "podway"
        and manifest["product_version"] == identity["version"].removeprefix("v")
        and manifest["digest"] == digest == identity["contract_manifest_digest"]
        and isinstance(manifest["assets"], list),
        "Release contract manifest differs from the executable",
    )
    assets = {}
    for value in manifest["assets"]:
        asset = closed(value, "kind path sha256")
        path = asset["path"]
        require(
            isinstance(path, str)
            and path
            and not Path(path).is_absolute()
            and ".." not in Path(path).parts
            and path not in assets
            and valid_digest(asset["sha256"]),
            "Invalid contract asset inventory",
        )
        assets[path] = asset["sha256"]

    def load(path):
        require(path in assets, f"Unproved release contract asset: {path}")
        raw = read_regular(root, Path(path))
        require(sha256(raw) == assets[path], f"Release contract asset changed: {path}")
        return raw

    generation = strict_json(load("spec/contract-generations.json"))
    selected = next(
        (value for value in generation["generations"] if value["generation"] == 2), {}
    )
    require(
        selected.get("status") == "supported"
        and selected.get("selections", {}).get("session.observe") == OBSERVATION,
        "Gen2 observation contract differs",
    )
    canonicalization = strict_json(load("spec/canonicalization-v1.json"))
    require(
        canonicalization.get("canonical_json")
        == {
            "identity": "podway.canonical-json/v1",
            "encoding": "utf-8",
            "object_keys": "unicode-scalar-lexicographic",
            "arrays": "preserve-order",
            "strings": "preserve-code-points",
            "numbers": "signed-and-unsigned-64-bit-integers",
            "whitespace": "none",
            "digest": "sha256-of-canonical-bytes",
        },
        "Native canonical JSON rules differ",
    )
    lookup = strict_json(load("schemas/outcome-lookup-result-v1.schema.json"))
    lookup_fields = lookup["properties"]
    missing, found = lookup_fields["outcome"]["oneOf"]
    saved = found["properties"]
    require(
        lookup_fields["schema"]["const"] == LOOKUP_RESULT
        and {"idempotency_key", "found", "outcome"} <= set(lookup["required"])
        and lookup_fields["idempotency_key"]["type"] == "string"
        and lookup_fields["found"]["type"] == "boolean"
        and missing["type"] == "null"
        and {"request_digest", "scope", "response"} <= set(found["required"])
        and saved["request_digest"]["pattern"] == "^sha256:[0-9a-f]{64}$"
        and set(saved["scope"]["enum"]) == {"session", "workspace"}
        and saved["response"]["$ref"]
        == "urn:podway:schema:output:v4#/$defs/mutationOutput",
        "Native outcome lookup contract differs",
    )
    # A generic JSON digest recipe does not prove which request fields are hashed.
    # Require the release to declare those fields and the persisted scopes.
    rules = strict_json(load("spec/request-identity-v1.json"))
    require(
        rules == supported_request_contract(),
        "Native request identity or stored outcome scope differs",
    )
    verify_mutation_output(load, rules["commands"])
    catalog = yaml_safe_load(load("spec/command-catalog.yaml"))
    routes = {entry["name"]: entry for entry in catalog["commands"]}
    require(
        len(routes) == len(catalog["commands"])
        and all(
            routes[name].get(
                "idempotency_scope",
                command["outcome_scope"] if name.startswith("group.") else None,
            )
            == command["outcome_scope"]
            and routes[name]["availability"] == "executable"
            and routes[name]["operation"] == "mutate"
            and routes[name]["session_mutation"] is True
            and set(command["results"]) <= set(routes[name]["result_schemas"])
            for name, command in rules["commands"].items()
        )
        and routes["outcome.lookup"]["operation"] == "query"
        and LOOKUP_RESULT in routes["outcome.lookup"]["result_schemas"],
        "Podway command catalog differs from the declared outcome scopes",
    )


def supported_request_contract():
    # Fields below describe the canonical body after argv/stdin decoding.
    # An absent option is distinct from a required null or a decoded rename.
    bodies = {
        "session.start": ("source.procedure task_title", {}, {}),
        "session.start_replace": (
            "source.procedure task_title deletion.mode deletion.reason deletion.actor",
            {"deletion.mode": "supersede", "deletion.actor": None},
            {},
        ),
        "session.terminal_disposition": (
            "actor disposition.kind disposition.reason|disposition.reference+disposition.summary",
            {"actor": None},
            {"disposition.kind": "hyphens-to-underscores"},
        ),
        "session.begin": (
            "goal actor?",
            {"goal": None},
            {"goal": "statement-and-ordered-id-statement-criteria"},
        ),
        "session.complete": ("", {}, {}),
        "session.decide": ("option reason actor?", {}, {}),
        "session.rework": ("target reason actor?", {}, {"to": "target"}),
        "session.retry": ("reason", {}, {}),
        "session.skip": ("reason", {"reason": None}, {}),
        "session.block": ("reason", {}, {}),
        "session.unblock": ("all|blocker", {}, {"blocker_id": "blocker"}),
        "session.cancel": ("reason", {}, {}),
        "goal.define": (
            "statement criteria actor?",
            {},
            {"goal": "statement", "criteria": "ordered-id-statement-criteria"},
        ),
        "goal.revise": (
            "goal target reactivate working_copy_basis feedback reason actor?",
            {"reactivate": False},
            {
                "rework-to": "target",
                "goal": "statement-and-ordered-id-statement-criteria",
                "basis-description,basis-digest": "working_copy_basis",
            },
        ),
        "goal.assess_criteria": (
            "actor entries",
            {"actor": None},
            {"assessments": "entries"},
        ),
        "item.record_many": ("operations[]", {}, {"operations": "body-array"}),
        "group.activate": (
            "group expected_definition plan predecessor prior_work working_copy_basis",
            {"predecessor": None, "prior_work[].item": None},
            {
                "source": "decoded-canonical-group-document",
                "prior_work[].group_execution_id": "prior_work[].group",
            },
        ),
        "group.return": ("", {}, {}),
        "group.replan": (
            "decision option reason working_copy_basis feedback",
            {},
            {"cursor.attempt": "decision"},
        ),
    }
    result_schemas = {
        "session.start": [START_RESULT, WRAPPED],
        "session.start_replace": [START_RESULT],
        "session.terminal_disposition": [DISPOSITION_RESULT],
        "group.activate": [BOUNDARY_RESULT],
        "group.return": [BOUNDARY_RESULT],
        "group.replan": [REPLAN_RESULT],
    }
    return {
        "schema": "podway.request-identity-rules/v1",
        "canonicalization": "podway.canonical-json/v1",
        "direct": {
            "protocol_major": 1,
            "fields": sorted(direct_identity("", "", {}, {})),
            "preconditions": {
                "session.start": ["expected_procedure_digest", "procedure_digest"],
                "session.start_fence": ["session_id", "session_revision"],
                "session.start_replace": [
                    "expected_procedure_digest",
                    "procedure_digest",
                    "session_id",
                    "session_revision",
                ],
                "session.terminal_disposition": ["session_id", "session_revision"],
            },
            "payload": {
                "session.start": ["source.procedure", "task_title"],
                "session.start_replace": [
                    "deletion.actor",
                    "deletion.mode",
                    "deletion.reason",
                    "source.procedure",
                    "task_title",
                ],
                "session.terminal_disposition": [
                    "actor",
                    "disposition.kind",
                    "disposition.reason|reference+summary",
                ],
            },
            "return_observation": "include-when-true",
            "body": "normalized-operation-arguments",
        },
        "scoped": {
            "fields": [
                "body",
                "command",
                "fences",
                "return_observation",
                "session",
                "workspace",
            ],
            "fences": sorted(CURSOR_FIELDS.split()),
            "return_observation": "always",
            "body": "normalized-operation-arguments-or-decoded-stdin",
        },
        "commands": {
            name: {
                "body_fields": fields.split(),
                "defaults": defaults,
                "conversions": conversions,
                "admission_scope": "workspace"
                if name in {"session.start", "session.start_replace"}
                else "session",
                "outcome_scope": "session",
                "return_observation": "unfenced-first-start"
                if name == "session.start"
                else name in WRAPPED_COMMANDS
                or name in {"item.record_many", "goal.assess_criteria"},
                "results": result_schemas.get(name)
                or (
                    [CURSOR_RESULT, WRAPPED]
                    if name in WRAPPED_COMMANDS or name in STDIN_COMMANDS
                    else [CURSOR_RESULT]
                ),
            }
            for name, (fields, defaults, conversions) in bodies.items()
        },
        "outcome_lookup": LOOKUP_RESULT,
    }


class NativeRuntimeClient:
    """Only this client submits typed v3 runtime commands."""

    def __init__(self, client):
        require(client.generation == 3, "Runtime client requires explicit generation 3")
        self.client = client
        self._executable = None
        self._workspace_proof = None
        self._context_refs_supported = None

    def workspace(self, expected=None):
        previous = self._workspace_proof
        self._workspace_proof = None
        if expected is not None:
            uuid_argument(expected)
        try:
            executable = self.executable_identity()
        except (OSError, BundleError) as error:
            raise BundleError(
                "unsupported-runtime", "Unverified Podway executable"
            ) from error
        identity = self.client.successor_identity()
        value = identity.get("version")
        version = re.fullmatch(
            r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)",
            value if isinstance(value, str) else "",
        )
        require(
            version and (0, 2, 20) <= tuple(map(int, version.groups())) < (0, 3, 0),
            "Podway v0.2.20+ (0.2.x) identity required",
            "unsupported-runtime",
        )
        view = self.client.read(
            ["workspace", "show"], "workspace.show", None, include_envelope=True
        )
        stamp = view.get("workspace", {})
        result = view["result"]
        actual = uuid_argument(stamp.get("uuid"))
        expected_kind = getattr(self.client, "workspace_kind", "git_worktree")
        actual_kind = result.get("workspace_kind")
        kind_ok = (
            actual_kind == "directory"
            if expected_kind == "directory"
            else actual_kind in (None, "git_worktree")
        )
        require(
            stamp.get("root") == str(self.client.repository)
            and result.get("initialized") is True
            and result.get("schema_generation") == 18
            and result.get("root_rebind_required") is False
            and kind_ok
            and (expected is None or expected == actual),
            "Unbound Store 18 runtime",
            "runtime-unavailable",
        )
        digest = identity.get("contract_manifest_digest")
        require(
            valid_digest(digest) and digest == result.get("contract_manifest_digest"),
            "Native executable and Store contract identities differ",
            "unsupported-runtime",
        )
        try:
            proof = (actual, digest, executable)
            if previous != proof and (
                identity["version"].removeprefix("v") != "0.2.20" or digest != MANIFEST
            ):
                release_contract(executable[0], identity)
        except (
            OSError,
            BundleError,
            KeyError,
            TypeError,
            StopIteration,
            ValueError,
            yaml.YAMLError,
        ) as error:
            self._workspace_proof = None
            raise BundleError(
                "unsupported-runtime", "Unverified native request identity contract"
            ) from error
        self._workspace_proof = proof
        return actual

    def executable_identity(self):
        if self._executable is None:
            self._executable = resolve_podway_executable(
                self.client.repository,
                self.client.executable,
                getattr(self.client, "environment", None),
            )
            self.client.executable = str(self._executable)
        executable = self._executable
        require(
            self.client.executable == str(executable),
            "Podway executable changed after resolution",
            "unsupported-runtime",
        )
        stat = executable.stat()
        require(
            executable.is_file(), "Invalid Podway executable", "unsupported-runtime"
        )
        return executable, stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns

    def first_start_snapshot(self, workspace, *, prepared_session=None):
        """Read the current session, archive count and returned IDs under the Store lock."""
        fence = ["--if-workspace-uuid", uuid_argument(workspace)]
        archive = self.client.read(
            ["archive", "list", *fence],
            "session.archive_list",
            {"podway.session-archive-list-result/v2"},
            include_envelope=True,
        )
        stamp, result = archive["workspace"], archive["result"]
        sequence = stamp.get("latest_workspace_sequence")
        count, truncated, sessions = (
            result.get(key) for key in ("count", "truncated", "sessions")
        )
        require(
            stamp.get("uuid") == workspace
            and stamp.get("root") == str(self.client.repository)
            and uint(sequence, low=1)
            and uint(count)
            and type(truncated) is bool
            and isinstance(sessions, list)
            and (count > len(sessions) if truncated else count == len(sessions)),
            "Store identity or archive inventory is unavailable",
            "stale-observation",
        )
        archived = sorted(uuid_argument(row["session_id"]) for row in sessions)
        require(
            len(set(archived)) == len(archived), "Duplicate native archive identities"
        )
        try:
            view = self.client.read(
                ["status", *fence],
                "session.status",
                {
                    "podway.observation-result/v7",
                    "podway.scoped-compact-status-result/v1",
                },
                include_envelope=True,
            )
        except BundleError as error:
            if error.code != "SESSION_NOT_FOUND":
                raise
            view = None
        snapshot = {
            "workspace": workspace,
            "sequence": sequence,
            "archive_count": count,
            "archive_truncated": truncated,
            "archive_ids": archived,
        }
        if prepared_session is None:
            require(
                view is None,
                "First start requires no current session, including disposed terminal sessions",
                "stale-observation",
            )
        else:
            current = view["result"] if view is not None else {}
            cursor = current.get("cursor") or {}
            if (
                view is None
                or view["workspace"] != stamp
                or current.get("workspace") != workspace
                or current.get("workspace_sequence") != sequence
                or current.get("lifecycle") != "prepared"
                or cursor.get("session") != prepared_session
                or cursor.get("session_revision") != 0
            ):
                raise FirstStartIncident(
                    "stale-observation",
                    "First start did not leave its exact prepared session in Store",
                    {"post_start": snapshot, "observed_cursor": cursor},
                )
        return snapshot

    def verify_first_start(self, request, envelope, before):
        """Detect native auto-archive and intervening publications before progression."""
        result, _ = mutation_result(request, envelope)
        session = uuid_argument(result["session_id"])
        try:
            after = self.first_start_snapshot(
                request.workspace, prepared_session=session
            )
        except FirstStartIncident as error:
            error.details.update(
                pre_start=before,
                prepared_session=session,
                archived_predecessor=result.get("existing_session"),
            )
            raise
        except BundleError as error:
            if error.code not in {"WORKSPACE_UUID_MISMATCH", "stale-observation"}:
                raise
            raise FirstStartIncident(
                "stale-observation",
                str(error),
                {"pre_start": before, "prepared_session": session},
            ) from error
        expected_sequence = before["sequence"] + 1
        if (
            "existing_session" in result
            or before["workspace"] != after["workspace"]
            or before.get("archive_count", len(before["archive_ids"]))
            != after["archive_count"]
            or before.get("archive_truncated", False) != after["archive_truncated"]
            or before["archive_ids"] != after["archive_ids"]
            or after["sequence"] != expected_sequence
            or envelope.get("workspace", {}).get("uuid") != request.workspace
            or envelope.get("workspace", {}).get("root") != str(self.client.repository)
            or envelope.get("workspace", {}).get("latest_workspace_sequence")
            != expected_sequence
        ):
            raise FirstStartIncident(
                "stale-observation",
                "First start crossed an unexpected native publication or auto-archived a predecessor",
                {
                    "pre_start": before,
                    "post_start": after,
                    "prepared_session": session,
                    "archived_predecessor": result.get("existing_session"),
                },
            )

    def ensure_context_refs(self, workspace, context_refs):
        """Verify Store identity and XREFS capability before persisting or sending --context-ref."""
        if (
            self._workspace_proof is None
            or self._workspace_proof[2] != self.executable_identity()
        ):
            self.workspace(workspace)
        require(
            self._workspace_proof[0] == workspace,
            "Native request is outside the validated Store",
            "unsupported-runtime",
        )
        if context_refs and self._context_refs_supported != self._workspace_proof:
            require(
                self.client.supports_context_refs() is True,
                "Podway XREFS (session.context / context show) capability is required for --context-ref",
                "unsupported-runtime",
            )
            self._context_refs_supported = self._workspace_proof

    def execute(self, request):
        self.ensure_context_refs(request.workspace, request.context_refs)
        if request.stdin is None:
            result = self.client.read(
                request.execution_argv(),
                request.command,
                {request.schema},
                include_envelope=True,
            )
        else:
            result = self._stdin(request)
        mutation_result(request, result)
        return result

    def _stdin(self, request):
        require(
            STDIN_COMMANDS.get(request.command) == (request.argv, request.schema),
            "Unknown native stdin operation",
        )
        workspace_kind = getattr(self.client, "workspace_kind", "git_worktree")
        selector_flag = getattr(self.client, "selector_flag", "--worktree")
        try:
            worker = subprocess.run(
                [
                    sys.executable,
                    "-E",
                    "-s",
                    "-B",
                    str(Path(__file__).resolve()),
                    request.command,
                    str(self.client.repository),
                    self.client.executable,
                    str(self.client.timeout),
                    workspace_kind,
                    selector_flag,
                ],
                input=request.stdin,
                capture_output=True,
                timeout=self.client.timeout + 5,
                cwd=self.client.repository,
                env=self.client.environment,
                check=False,
            )
            reply = strict_json(worker.stdout)
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            raise BundleError(
                "outcome-unknown", "Native stdin response is unavailable"
            ) from error
        if (
            worker.returncode == 2
            and isinstance(reply, dict)
            and isinstance(reply.get("code"), str)
        ):
            raise BundleError(reply["code"], reply["message"], reply["details"])
        require(worker.returncode == 0, "Native stdin worker failed", "outcome-unknown")
        return reply

    def archive_show(self, workspace, session, *, history_before=None):
        args = [
            "archive",
            "show",
            "--session-id",
            uuid_argument(session),
            "--if-workspace-uuid",
            uuid_argument(workspace),
        ]
        if history_before is not None:
            require(uint(history_before, low=1), "Invalid archive history cursor")
            args.extend(("--verbose", "--history-before", str(history_before)))
        result = self.client.read(args, "session.archive_show", {ARCHIVE_RESULT})
        observation = checked_observation(result.get("observation"), workspace, session)
        require(
            result.get("archive", {}).get("session_id") == session
            and observation.get("lifecycle_guidance", {}).get("activity") == "archived"
            and isinstance(result.get("disposition"), dict),
            "Archived scope differs",
        )
        return result

    def context_show(self, workspace, *, session=None, archived=False):
        """Observer-only, write-free correlation ref read; never feed refs to model prompts."""
        return self.client.context_show(
            session=session,
            archived=archived,
            if_workspace_uuid=uuid_argument(workspace),
        )

    def outcome(self, request):
        result = self.client.read(
            [
                "outcome",
                "lookup",
                "--idempotency-key",
                request.key,
                "--if-workspace-uuid",
                request.workspace,
            ],
            "outcome.lookup",
            {LOOKUP_RESULT},
        )
        require(
            result.get("idempotency_key") == request.key
            and type(result.get("found")) is bool,
            "Lookup identity differs",
            "outcome-unknown",
        )
        outcome = result.get("outcome")
        if not result["found"]:
            require(outcome is None, "Malformed lookup miss", "outcome-unknown")
            return None
        require(
            isinstance(outcome, dict)
            and outcome.get("scope") == request.outcome_scope
            and outcome.get("request_digest") == request.digest,
            "Original native scope or digest differs",
            "outcome-unknown",
        )
        response = outcome.get("response")
        mutation_result(request, response)
        return response


def _worker():
    args = sys.argv[1:]
    command, repository, executable, timeout = args[:4]
    workspace_kind = args[4] if len(args) >= 5 else "git_worktree"
    selector_flag = args[5] if len(args) >= 6 else None
    argv, schema = STDIN_COMMANDS[command]
    client = NativeClient(
        repository,
        executable,
        float(timeout),
        generation=3,
        workspace_kind=workspace_kind,
        selector_flag=selector_flag,
    )
    try:
        print(json.dumps(client.read(argv, command, {schema}, include_envelope=True)))
    except BundleError as error:
        print(
            json.dumps(
                {"code": error.code, "message": str(error), "details": error.details}
            )
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(_worker())
