"""Channel lifecycle tests use captured shapes without Sorage or Herdr calls."""

import json
import subprocess
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_channel import (
    correlate_sender,
    inspect_review_children,
    inspect_upstream,
    observe_channel,
    observe_participant_post,
    plan_channel,
    plan_participant_post,
)
from adaptive_roles import correlate_role_instance, reserve
from test_adaptive_roles_unit import (
    HERDR,
    assignment,
    brief_for,
    herdr_actor,
    observations,
    pin,
    reservation_case,
    without_external_calls,
)

channel_io_guard = without_external_calls

CHANNEL_ID = "dc8240a8-c15c-47de-9873-3db51b2f251d"
OTHER_ID = "e35be5ab-a11d-4bb6-9487-e6e61f972e5a"
STAMP = "2026-11-26T11:00:00.000Z"
INVOCATION = {
    "id": "original-epic-invocation",
    "contract": "channel",
    "history": "never-created",
    "disposition": "active",
}
ADMISSION = {
    "authorized": True,
    "mode": "plan",
    "installation": "original-installation",
    "actor": "coordinator",
    "cwd": "/workspace",
    "mcp": {"status": "available", "evidence": "exposed Channel schema"},
    "cli": {
        "status": "available",
        "evidence": "allowed equivalent CLI command in the original context",
        "executable": "/tools/sorage",
    },
}
ENSURE = {"route": "herdr", "due": True, "main": "Main", "continuity": "current"}


def plan(action, *, state=None, admission=ADMISSION, ref="request-1", **fields):
    if state is None:
        state = {"invocation": INVOCATION, "channel": None, "pending": None}
    return plan_channel(
        **{key: state[key] for key in ("invocation", "channel", "pending")},
        admission=admission,
        request={"action": action, "ref": ref, **fields},
    )


def outstanding(intent):
    assert intent["status"] == "intent"
    return {"kind": "sorage-channel", "operation": intent["operation"]}


def response(operation, data=None, *, exit_code=None, **fields):
    if exit_code is None and operation["transport"] == "cli":
        exit_code = 0
    return {
        "operation": operation,
        "basis": "original-response",
        "outcome": "response",
        "envelope": {"ok": True, "data": data, "meta": {"requestId": "native-request"}},
        "exit_code": exit_code,
        "rpc_error": None,
        "diagnostics": [],
        "evidence": "captured original call",
        **fields,
    }


def observe(state, observation, *, pending=None):
    if pending is None:
        pending = (
            outstanding(state) if state["status"] == "intent" else state["pending"]
        )
    return observe_channel(
        invocation=state["invocation"],
        channel=state["channel"],
        pending=pending,
        observation=observation,
    )


def participant(handle, role, removed=False):
    return {
        "handle": handle,
        "role": role,
        "addedAt": STAMP,
        "removedAt": STAMP if removed else None,
    }


def native_refusal(operation, code, *, exit_code=None):
    return response(
        operation,
        exit_code=exit_code,
        envelope={"ok": False, "error": {"code": code, "message": "native refusal"}},
    )


def native_channel(intent, *, channel_id=CHANNEL_ID, state="open", pending=0, extra=()):
    subject = intent["operation"]["subject"]
    roster = [participant(subject["main"], "main"), *extra]
    return {
        "id": channel_id,
        "name": subject["name"],
        "title": None,
        "state": state,
        "main": subject["main"],
        "participantCount": len(roster),
        "messageCount": pending,
        "unhandledCount": pending,
        "participants": roster,
        "createdAt": STAMP,
        "closedAt": STAMP if state == "closed" else None,
    }


def opened():
    create = plan("ensure", **ENSURE)
    return observe(
        create,
        response(
            create["operation"], {"channel": native_channel(create), "existing": False}
        ),
    )


def lookup(state, *, ref="show-1", recovery=None):
    return plan("show", state=state, ref=ref, recovery=recovery)


def show_response(state, *, channel_id=CHANNEL_ID, status="open", unhandled=0):
    extra = [
        participant(handle, row["role"], row["status"] == "removed")
        for handle, row in state["channel"]["participants"].items()
        if row["role"] != "main"
    ]
    show = lookup(state)
    return show, response(
        show["operation"],
        {
            "channel": native_channel(
                show,
                channel_id=channel_id,
                state=status,
                pending=unhandled,
                extra=extra,
            )
        },
    )


def recover(state, readback, *, original_ref=None):
    original = state["pending"]["operation"]
    return observe(
        state,
        response(
            original,
            basis="same-channel-readback",
            outcome="unknown",
            envelope=None,
            readback={
                **readback,
                "original_ref": original["ref"]
                if original_ref is None
                else original_ref,
            },
        ),
    )


@pytest.mark.parametrize(
    ("condition", "contract"),
    [({"route": "native"}, "channel"), ({"due": False}, "channel"), ({}, "retained")],
)
def test_lazy_native_and_retained_paths_omit_channel(condition, contract):
    state = {
        "invocation": {**INVOCATION, "contract": contract},
        "channel": None,
        "pending": None,
    }
    omitted = plan("ensure", state=state, admission=None, **{**ENSURE, **condition})
    assert (omitted["status"], omitted["channel"], omitted["operation"]) == (
        "omitted",
        None,
        None,
    )
    existing = opened()
    omitted = plan(
        "ensure", state=existing, admission=None, **{**ENSURE, "route": "native"}
    )
    assert omitted["channel"] == existing["channel"]


@pytest.mark.parametrize("mode", ["plan", "execute"])
def test_first_herdr_call_uses_one_stable_create_and_native_uuid(mode):
    first = plan(
        "ensure", admission={**ADMISSION, "mode": mode}, title="Visible title", **ENSURE
    )
    operation = first["operation"]
    assert operation["tool"] == "channel_create"
    assert operation["arguments"] == {
        "name": operation["subject"]["name"],
        "main": "Main",
        "title": "Visible title",
        "cwd": ADMISSION["cwd"],
    }
    assert operation["arguments"]["name"].startswith("aq-")
    assert len(operation["arguments"]["name"]) == 43
    observed = response(
        operation,
        {"channel": native_channel(first), "existing": False},
        diagnostics=["committed with warning"],
    )
    settled = observe(first, observed)
    assert settled["status"] == "ready"
    assert settled["channel"]["id"] == CHANNEL_ID
    assert settled["channel"]["participants"] == {
        "Main": {"role": "main", "runtime": None, "status": "active"}
    }
    assert settled["pending"] is None
    assert settled["native"] == observed
    ready = plan("ensure", state=settled, title="Changed title", **ENSURE)
    assert ready["status"] == "ready"
    assert ready["operation"] is None
    assert ready["channel"] == settled["channel"]


def role_claim(role="Task Operator"):
    brief = brief_for(assignment(role, profiles={role: HERDR}))
    prior, actual = observations(brief)
    reference = actual["operation"]["reference"]
    return {
        "brief": brief,
        "expected": prior,
        "observation": actual,
        "original_operation": reference,
        "eligible_successor": False,
        "result": correlate_role_instance(
            brief, prior, actual, original_operation=reference
        ),
        "evidence": "captured role correlation",
    }


def runtime_for(actor):
    adapter = actor.get("adapter")
    fields = (
        ("endpoint", "terminal", "occupant")
        if adapter == "herdr-core"
        else ("herdr_session", "pane", "occupant")
    )
    return {
        "adapter": adapter,
        "public_handle": actor["public_handle"],
        "runtime_session": actor["runtime_session"],
        "address": {key: actor[key] for key in fields},
    }


def bind_request(claim=None, handle="worker-1", *, reuse=False):
    if claim is None:
        claim = role_claim()
    observed = claim["observation"]
    return {
        "brief": claim["brief"],
        "handle": handle,
        "runtime": runtime_for(observed),
        "evidence": {
            "brief": claim["brief"],
            "observation": observed,
            "reference": "actual allocation",
        },
        **({"correlation": claim} if reuse else {}),
    }


def added(state=None, claim=None, handle="worker-1"):
    if state is None:
        state = opened()
    intent = plan("bind", state=state, ref="add-1", **bind_request(claim, handle))
    role = intent["operation"]["arguments"]["role"]
    return observe(
        intent,
        response(intent["operation"], {"participant": participant(handle, role)}),
    )


@pytest.mark.parametrize("continuity", ["current", "successor", "resume"])
def test_v3_checkpoint_round_trips_settled_roster_without_role_pending(continuity):
    state = added()
    checkpoint = {
        "schema": "aquarium.orchestration-checkpoint/v3",
        "procedure": {"session": continuity},
        "native": {
            "squad_channel": {
                "invocation": state["invocation"],
                "channel": state["channel"],
            }
        },
        "pending_operations": [],
    }
    qualification = {
        "current_action_checkpoint": json.loads(json.dumps(checkpoint)),
        "pending_operations": [],
    }
    carrier = qualification["current_action_checkpoint"]["native"]
    result = plan(
        "ensure",
        state={
            **carrier["squad_channel"],
            "pending": carrier.get("squad_channel_pending"),
        },
        **{**ENSURE, "continuity": continuity},
    )
    if continuity != "current":
        assert result["operation"]["arguments"]["channel"] == CHANNEL_ID
        assert result["operation"]["tool"] == "channel_show"
        row = participant("worker-1", "worker")
        result = observe(
            result,
            response(
                result["operation"], {"channel": native_channel(result, extra=(row,))}
            ),
        )
    assert result["status"] == "ready"
    assert result["channel"] == state["channel"]
    assert result["pending"] is None
    args = reservation_case()
    args["context"]["pending_operations"] = checkpoint["pending_operations"]
    assert reserve(**args)["status"] == "reserved"


@pytest.mark.parametrize(
    "field",
    [
        "invocation_id",
        "installation",
        "actor",
        "cwd",
        "tool",
        "ref",
        "arguments",
        "subject",
    ],
)
def test_unrelated_response_cannot_settle_lost_create(field):
    create = plan("ensure", **ENSURE)
    operation = create["operation"]
    unrelated = deepcopy(operation)
    unrelated[field] = {
        "tool": "channel_show",
        "arguments": {},
        "subject": {},
        "cwd": "/other",
    }.get(field, "unrelated")
    lost = observe(create, response(operation, outcome="unknown", envelope=None))
    assert lost["pending"] == outstanding(create)
    result = observe(
        lost,
        response(unrelated, {"channel": native_channel(create), "existing": False}),
    )
    assert result["status"] == "recover-original"
    assert result["pending"] == lost["pending"]
    assert result["channel"] is None


def test_unresolved_create_survives_successor_ensure_and_later_refusal():
    create = plan("ensure", **ENSURE)
    operation = create["operation"]
    holding = observe(create, response(operation, outcome="unknown", envelope=None))
    later = response(
        operation, basis="later-observation", outcome="denied", envelope=None
    )
    holding = observe(holding, later)
    assert holding["pending"] == outstanding(create)
    recovered = plan("ensure", state=holding, **{**ENSURE, "continuity": "successor"})
    assert recovered["status"] == "recover-original"
    assert recovered["operation"] is None
    assert recovered["pending"] == holding["pending"]
    result = observe(
        recovered,
        response(operation, {"channel": native_channel(create), "existing": False}),
    )
    assert result["channel"]["id"] == CHANNEL_ID
    assert result["pending"] is None


def test_call_match_keeps_json_types_distinct():
    intent = plan("messages", state=opened(), wait=True)
    altered = deepcopy(intent["operation"])
    altered["arguments"]["wait"] = 1
    outcome = observe(intent, response(altered, {"items": []}))
    assert outcome["status"] == "recover-original"
    assert outcome["pending"] == outstanding(intent)


@pytest.mark.parametrize("history", ["unknown", "retained"])
def test_missing_channel_history_never_authorizes_create(history):
    result = plan(
        "ensure",
        state={
            "invocation": {**INVOCATION, "history": history},
            "channel": None,
            "pending": None,
        },
        **ENSURE,
    )
    assert (result["status"], result["operation"]) == ("recover-original", None)


def test_never_created_channel_has_no_close_or_existing_role_work():
    for action, fields, status in (
        ("close", {"settlement": None, "roster": None}, "omitted"),
        ("bind", bind_request(), "held"),
        (
            "retire",
            {"handle": "worker-1", "cause": "task-team-retired", "settlement": None},
            "held",
        ),
        ("messages", {}, "held"),
    ):
        result = plan(action, admission=None, **fields)
        assert (result["status"], result["reason"], result["operation"]) == (
            status,
            "channel-not-created",
            None,
        )


def test_existing_create_requires_original_identity_and_linked_readback():
    create = plan("ensure", **ENSURE)
    operation = create["operation"]
    refused = observe(
        create,
        response(operation, {"channel": native_channel(create), "existing": True}),
    )
    assert (refused["status"], refused["channel"]) == ("recover-original", None)
    assert refused["pending"] == outstanding(create)
    identity = {
        "uuid": CHANNEL_ID,
        "invocation_id": INVOCATION["id"],
        "operation_ref": operation["ref"],
        "reference": "independent original UUID evidence",
    }
    show = lookup(refused, recovery={"uuid": CHANNEL_ID, "identity_evidence": identity})
    observed = response(show["operation"], {"channel": native_channel(show)})
    assert observe(refused, observed)["pending"] == refused["pending"]
    assert (
        recover(refused, observed, original_ref="other-call")["pending"]
        == refused["pending"]
    )
    resolved = recover(refused, observed)
    assert resolved["status"] == "ready"
    assert resolved["channel"]["id"] == CHANNEL_ID
    assert resolved["pending"] is None


@pytest.mark.parametrize("field", ["id", "main", "name"])
def test_show_validates_matching_uuid_and_main(field):
    state = opened()
    show, observed = show_response(
        state, channel_id=OTHER_ID if field == "id" else CHANNEL_ID
    )
    if field != "id":
        observed["envelope"]["data"]["channel"][field] = "Other"
        if field == "main":
            observed["envelope"]["data"]["channel"]["participants"][0]["handle"] = (
                "Other"
            )
    result = observe(show, observed)
    assert result["status"] == "blocked"
    assert result["channel"] == state["channel"]


def test_mismatched_invocation_and_installation_cannot_reconnect():
    state = opened()
    different = {
        **state,
        "invocation": {**state["invocation"], "id": "different-invocation"},
    }
    assert plan("ensure", state=different, **ENSURE)["reason"] == "identity-mismatch"
    for field in ("installation", "actor"):
        result = plan("show", state=state, admission={**ADMISSION, field: "different"})
        assert (result["status"], result["reason"]) == ("blocked", "identity-mismatch")


@pytest.mark.parametrize("field", ["installation", "actor"])
@pytest.mark.parametrize("action", ["ensure", "bind"])
def test_retained_ready_requires_same_installation_and_actor(field, action):
    claim = role_claim()
    state = added(claim=claim)
    fields = ENSURE if action == "ensure" else bind_request(claim, reuse=True)
    assert plan(action, state=state, **fields)["status"] == "ready"

    result = plan(
        action, state=state, admission={**ADMISSION, field: "other"}, **fields
    )
    assert (result["status"], result["reason"], result["operation"]) == (
        "blocked",
        "identity-mismatch",
        None,
    )


def test_closed_name_stays_refused_and_matching_closed_show_blocks_herdr():
    create = plan("ensure", **ENSURE)
    envelope = {"ok": False, "error": {"code": "CHN_CLOSED", "message": "closed name"}}
    result = observe(create, response(create["operation"], envelope=envelope))
    assert result["status"] == "blocked"
    assert result["native"]["envelope"] == envelope
    assert plan("ensure", state=result, **ENSURE)["operation"] is None

    show, observed = show_response(opened(), status="closed")
    result = observe(show, observed)
    assert (result["status"], result["reason"]) == ("blocked", "channel-closed")
    assert result["channel"]["state"] == "closed"
    assert plan("ensure", state=result, **ENSURE)["reason"] == "channel-closed"
    reopened, unexpected = show_response(result)
    assert observe(reopened, unexpected)["channel"]["state"] == "closed"
    assert (
        plan("messages", state=result)["operation"]["arguments"]["channel"]
        == CHANNEL_ID
    )


def test_closed_refusal_on_add_updates_original_uuid_and_blocks_reuse():
    state = opened()
    add = plan("bind", state=state, **bind_request())
    refusal = native_refusal(add["operation"], "CHN_CLOSED")
    result = observe(add, refusal)
    assert result["status"] == "blocked"
    assert result["native"] == refusal
    assert result["pending"] is None
    assert result["channel"] == {**state["channel"], "state": "closed"}
    for action, fields in (("ensure", ENSURE), ("bind", bind_request())):
        blocked = plan(action, state=result, **fields)
        assert (blocked["status"], blocked["reason"], blocked["operation"]) == (
            "blocked",
            "channel-closed",
            None,
        )


def test_missing_uuid_refusal_blocks_existing_work_until_matching_open_show():
    claim = role_claim()
    state = added(claim=claim)
    show = lookup(state)
    refusal = native_refusal(show["operation"], "CHN_NOT_FOUND")
    result = observe(show, refusal)
    assert result["native"] == refusal
    assert result["pending"] is None
    assert result["channel"] == {**state["channel"], "state": "missing"}
    for action, fields in (
        ("ensure", ENSURE),
        ("bind", bind_request(claim, reuse=True)),
        ("retire", retire_request(state)),
        ("messages", {}),
        ("close", close_request(None)),
    ):
        blocked = plan(action, state=result, **fields)
        assert (blocked["status"], blocked["reason"], blocked["operation"]) == (
            "blocked",
            "channel-not-found",
            None,
        )

    wrong, wrong_view = show_response(result, channel_id=OTHER_ID)
    assert observe(wrong, wrong_view)["channel"]["state"] == "missing"
    fresh, fresh_view = show_response(result)
    assert fresh["operation"]["arguments"]["channel"] == CHANNEL_ID
    refreshed = observe(fresh, fresh_view)
    assert refreshed["channel"] == state["channel"]
    assert plan("ensure", state=refreshed, **ENSURE)["status"] == "ready"


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("Epic Evaluator", "judge"),
        ("Task Evaluator", "judge"),
        ("Release Evaluator", "judge"),
        ("Task Operator", "worker"),
        ("Release Executor", "worker"),
        ("Support Operator", "worker"),
    ],
)
def test_bind_maps_each_herdr_role_from_a_scoped_brief(role, expected):
    template = bind_request()
    template["brief"] = {**template["brief"], "display_role": role}
    observed = {**template["evidence"]["observation"], "display_role": role}
    template["evidence"] = {
        **template["evidence"],
        "brief": template["brief"],
        "observation": observed,
    }
    outcome = plan("bind", state=opened(), **template)
    assert outcome["operation"]["arguments"]["role"] == expected


def test_exact_reuse_correlates_actor_with_real_role_judgment():
    claim = role_claim()
    assert claim["result"]["status"] == "reusable"
    state = added(claim=claim)
    reuse = plan("bind", state=state, **bind_request(claim, reuse=True))
    assert (reuse["status"], reuse["reason"]) == ("ready", "same-participant")
    assert reuse["operation"] is None
    different = deepcopy(bind_request(claim, reuse=True))
    different["runtime"]["public_handle"] = "other-runtime-handle"
    assert plan("bind", state=state, **different)["reason"] == "identity-mismatch"


@pytest.mark.parametrize("field", ["terminal", "occupant"])
def test_runtime_drift_holds_reuse_and_marks_old_sender_stale(field):
    claim = role_claim()
    state = added(claim=claim)
    changed = deepcopy(bind_request(claim, reuse=True))
    changed["runtime"]["address"][field] = "drift"
    assert plan("bind", state=state, **changed)["status"] == "held"
    reserved = reserve(**reservation_case())["reservation"]
    reserved["instance"][field] = "drift"
    assert correlate_sender(
        channel=state["channel"],
        reservation=reserved,
        receipt={"channel_id": CHANNEL_ID, "from": "worker-1", "seq": 1},
    ) == {"status": "stale", "reason": "identity-mismatch"}


def test_sender_matches_real_reservation_preserves_receipt_and_holds_unknown_adapter():
    state = added()
    channel = state["channel"]
    reserved = reserve(**reservation_case())["reservation"]
    receipt = {
        "channel_id": CHANNEL_ID,
        "from": "worker-1",
        "seq": 3,
        "body": " keep bytes \n",
    }
    before = deepcopy(receipt)
    assert (
        correlate_sender(channel=channel, reservation=reserved, receipt=receipt)[
            "status"
        ]
        == "matched"
    )
    assert receipt == before
    for change in ({"channel_id": OTHER_ID}, {"from": "WORKER-1"}, {"from": "Main"}):
        result = correlate_sender(
            channel=channel, reservation=reserved, receipt={**receipt, **change}
        )
        assert result["status"] == "stale"
    assert (
        correlate_sender(channel=channel, reservation={}, receipt=receipt)["status"]
        == "held"
    )
    channel["participants"]["worker-1"]["runtime"]["adapter"] = "herdr-tui"
    assert (
        correlate_sender(channel=channel, reservation=reserved, receipt=receipt)[
            "status"
        ]
        == "held"
    )


@pytest.mark.parametrize("seq", [0, -1, True, 1.0, 1 << 53])
def test_sender_requires_positive_safe_integer_sequence(seq):
    with pytest.raises(ValueError):
        correlate_sender(
            channel=added()["channel"],
            reservation={},
            receipt={"channel_id": CHANNEL_ID, "from": "worker-1", "seq": seq},
        )


@pytest.mark.parametrize(
    "handle",
    [
        "",
        "a" * 65,
        "🐬" * 65,
        "x\n",
        "\x00",
        "\x7f",
        "\u0085",
        "\u2028",
        "\u2029",
        "\ud800",
    ],
)
def test_bind_rejects_invalid_native_handles(handle):
    with pytest.raises(ValueError):
        plan("bind", state=opened(), **bind_request(handle=handle))


@pytest.mark.parametrize(
    "handle", ["🐬" * 64, " Main ", " ", "main", "\ufeff", "-leading"]
)
def test_bind_preserves_exact_native_handle_and_cli_positionals(handle):
    cli = {
        **ADMISSION,
        "mcp": {"status": "unavailable", "evidence": "tool not exposed"},
    }
    result = plan("bind", state=opened(), admission=cli, **bind_request(handle=handle))
    assert result["operation"]["arguments"]["handle"] == handle
    assert result["operation"]["argv"][-3:] == ["--", CHANNEL_ID, handle]


def test_never_add_main_or_conflicting_active_handle():
    state = added()
    for change in (
        bind_request(handle="Main"),
        bind_request(handle="fresh"),
        {**bind_request(), "brief": {"display_role": "Coordinator"}},
    ):
        result = plan("bind", state=state, **change)
        assert (result["status"], result["operation"]) == ("held", None)


def retire_request(state):
    return {
        "handle": "worker-1",
        "cause": "task-team-retired",
        "settlement": {
            "invocation_id": INVOCATION["id"],
            "channel_id": CHANNEL_ID,
            "handle": "worker-1",
            "runtime": state["channel"]["participants"]["worker-1"]["runtime"],
            "evidence": [
                "original intaken result",
                "original operation actually settled",
            ],
            "intake_settled": True,
            "execution_settled": True,
            "descendants_settled": True,
            "outputs_settled": True,
            "communication_settled": True,
        },
    }


@pytest.mark.parametrize("cause", ["task-team-retired", "failed-participant-replaced"])
def test_retire_after_settlement_removes_outgoing_handle_and_requires_fresh_registration(
    cause,
):
    state = added()
    request = {**retire_request(state), "cause": cause}
    for field in (
        "intake_settled",
        "execution_settled",
        "descendants_settled",
        "outputs_settled",
        "communication_settled",
    ):
        incomplete = {**request, "settlement": {**request["settlement"], field: False}}
        assert (
            plan("retire", state=state, **incomplete)["reason"]
            == "settlement-unverified"
        )
    intent = plan("retire", ref="remove-1", state=state, **request)
    assert intent["operation"]["arguments"] == {
        "channel": CHANNEL_ID,
        "handle": "worker-1",
        "cwd": "/workspace",
    }
    lost = observe(
        intent, response(intent["operation"], outcome="unknown", envelope=None)
    )
    assert lost["channel"]["participants"]["worker-1"]["status"] == "active"
    assert plan("bind", state=lost, **bind_request(handle="fresh"))["operation"] is None
    show = lookup(lost)
    removed = response(
        show["operation"],
        {
            "channel": native_channel(
                show, extra=(participant("worker-1", "worker", removed=True),)
            )
        },
    )
    result = recover(lost, removed)
    assert result["pending"] is None
    assert result["channel"]["participants"]["worker-1"]["status"] == "removed"
    assert plan("bind", state=result, **bind_request())["operation"] is None
    assert (
        plan("bind", state=result, **bind_request(handle="fresh"))["operation"]["tool"]
        == "channel_add"
    )
    assert (
        correlate_sender(
            channel=result["channel"],
            reservation=reserve(**reservation_case())["reservation"],
            receipt={"channel_id": CHANNEL_ID, "from": "worker-1", "seq": 8},
        )["status"]
        == "stale"
    )


def close_request(roster):
    return {
        "settlement": {
            "invocation_id": INVOCATION["id"],
            "channel_id": CHANNEL_ID,
            "evidence": ["settled producers"],
            "producers_settled": True,
            "communication_settled": True,
            "effects_settled": True,
        },
        "roster": roster,
    }


def test_create_then_actually_denied_ee_add_keeps_open_uuid_at_pcontinue():
    state = opened()
    claim = role_claim("Epic Evaluator")
    add = plan("bind", state=state, **bind_request(claim, handle="EE"))
    denial = response(
        add["operation"], outcome="denied", envelope=None, diagnostics=["host denied"]
    )
    blocked = observe(add, denial)
    assert (blocked["status"], blocked["reason"]) == ("blocked", "permission-denied")
    assert blocked["native"] == denial
    assert blocked["pending"] is None
    stopped = {
        **blocked,
        "invocation": {**blocked["invocation"], "disposition": "stopped-resumable"},
    }
    _, roster = show_response(stopped)
    close = plan("close", state=stopped, **close_request(roster))
    assert (close["status"], close["reason"], close["operation"]) == (
        "held",
        "resumable-stop",
        None,
    )
    assert close["channel"] == state["channel"]


def test_close_requires_terminal_and_complete_settlement_then_recovers_original_uuid():
    state = added()
    _, roster = show_response(state)
    request = close_request(roster)
    assert plan("close", state=state, **request)["reason"] == "invocation-active"
    state["invocation"]["disposition"] = "terminal"
    for field in ("communication_settled", "producers_settled", "effects_settled"):
        incomplete = {**request, "settlement": {**request["settlement"], field: False}}
        assert plan("close", state=state, **incomplete)["operation"] is None
    _, busy_roster = show_response(state, unhandled=1)
    assert (
        plan("close", state=state, **{**request, "roster": busy_roster})["operation"]
        is None
    )
    intent = plan("close", state=state, ref="close-1", **request)
    assert intent["operation"]["arguments"]["channel"] == CHANNEL_ID
    lost = observe(
        intent, response(intent["operation"], outcome="unknown", envelope=None)
    )
    assert plan("close", state=lost, **request)["status"] == "recover-original"
    show = lookup(lost)
    extra = (participant("worker-1", "worker"),)
    still_open = response(
        show["operation"], {"channel": native_channel(show, extra=extra)}
    )
    assert recover(lost, still_open)["pending"] == lost["pending"]
    closed_view = response(
        show["operation"],
        {"channel": native_channel(show, state="closed", extra=extra)},
    )
    settled = recover(lost, closed_view)
    assert (settled["status"], settled["pending"]) == ("closed", None)
    assert settled["channel"]["id"] == CHANNEL_ID
    assert settled["channel"]["state"] == "closed"


@pytest.mark.parametrize("lost_response", [False, True])
def test_physical_close_with_backlog_waits_for_terminal_settlement_and_empty_closed_show(
    lost_response,
):
    state = opened()
    state["invocation"]["disposition"] = "terminal"
    _, open_roster = show_response(state)
    request = close_request(open_roster)
    closing = plan("close", state=state, ref="close-1", **request)
    if lost_response:
        unknown = observe(
            closing, response(closing["operation"], outcome="unknown", envelope=None)
        )
        show = lookup(unknown)
        closed = recover(
            unknown,
            response(
                show["operation"],
                {"channel": native_channel(show, state="closed", pending=1)},
            ),
        )
    else:
        closed = observe(
            closing,
            response(
                closing["operation"],
                {"channel": native_channel(closing, state="closed", pending=1)},
            ),
        )

    assert (closed["status"], closed["reason"], closed["pending"]) == (
        "blocked",
        "settlement-unverified",
        None,
    )
    assert closed["channel"] == {**state["channel"], "state": "closed"}
    _, busy_roster = show_response(closed, status="closed", unhandled=1)
    _, empty_roster = show_response(closed, status="closed")
    incomplete = close_request(empty_roster)
    incomplete["settlement"]["communication_settled"] = False
    for unverified in (request, close_request(busy_roster), incomplete):
        blocked = plan("close", state=closed, **unverified)
        assert (blocked["status"], blocked["reason"], blocked["operation"]) == (
            "blocked",
            "settlement-unverified",
            None,
        )

    settled = plan("close", state=closed, **close_request(empty_roster))
    assert (settled["status"], settled["operation"], settled["channel"]["id"]) == (
        "closed",
        None,
        CHANNEL_ID,
    )


@pytest.mark.parametrize("action", ["ensure", "bind", "close"])
def test_mcp_internal_error_keeps_original_create_add_and_close_unresolved(action):
    if action == "ensure":
        intent = plan(action, **ENSURE)
    elif action == "bind":
        intent = plan(action, state=opened(), **bind_request())
    else:
        terminal = opened()
        terminal["invocation"]["disposition"] = "terminal"
        _, roster = show_response(terminal)
        intent = plan(action, state=terminal, **close_request(roster))
    refusal = native_refusal(intent["operation"], "INTERNAL_ERROR")
    unknown = observe(intent, refusal)
    assert (unknown["status"], unknown["reason"], unknown["pending"]) == (
        "recover-original",
        "outcome-unknown",
        outstanding(intent),
    )
    assert unknown["native"] == refusal
    assert unknown["channel"] == intent["channel"]
    retry = plan("ensure", state=unknown, **ENSURE)
    assert (retry["status"], retry["operation"], retry["pending"]) == (
        "recover-original",
        None,
        outstanding(intent),
    )


@pytest.mark.parametrize(
    ("code", "exit_code"),
    [
        (None, 1),
        (None, -9),
        ("INTERNAL_ERROR", 1),
        ("NEW_FAILURE", 64),
        ("CHN_INVALID_INPUT", 1),
    ],
)
def test_ambiguous_cli_failure_cannot_clear_pending_create(code, exit_code):
    cli = {**ADMISSION, "mcp": {"status": "unavailable", "evidence": "tool absent"}}
    intent = plan("ensure", admission=cli, **ENSURE)
    observed = (
        response(intent["operation"], envelope=None, exit_code=exit_code)
        if code is None
        else native_refusal(intent["operation"], code, exit_code=exit_code)
    )
    unknown = observe(intent, observed)
    assert unknown["status"] == "recover-original"
    assert unknown["pending"] == outstanding(intent)


@pytest.mark.parametrize(
    ("code", "exit_code"),
    [
        ("CHN_INVALID_INPUT", 64),
        ("CHN_CLOSED", 65),
        ("CHN_NOT_FOUND", 66),
        ("CHN_MESSAGE_NOT_FOUND", 66),
        ("CHN_PARTICIPANT_NOT_FOUND", 66),
        ("STORAGE_INTEGRITY_ERROR", 73),
    ],
)
def test_definitive_native_channel_refusals_settle_exact_call(code, exit_code):
    cli = {**ADMISSION, "mcp": {"status": "unavailable", "evidence": "tool absent"}}
    intent = plan("bind", state=opened(), admission=cli, **bind_request())
    original = native_refusal(intent["operation"], code, exit_code=exit_code)
    refused = observe(intent, original)
    assert (refused["status"], refused["reason"], refused["pending"]) == (
        "blocked",
        "native-refused",
        None,
    )
    assert refused["native"] == original


def test_removed_chn_too_large_stays_pending_for_recovery():
    cli = {**ADMISSION, "mcp": {"status": "unavailable", "evidence": "tool absent"}}
    intent = plan("bind", state=opened(), admission=cli, **bind_request())
    original = native_refusal(intent["operation"], "CHN_TOO_LARGE", exit_code=65)
    unknown = observe(intent, original)
    assert (unknown["status"], unknown["reason"], unknown["pending"]) == (
        "recover-original",
        "outcome-unknown",
        outstanding(intent),
    )
    assert unknown["native"] == original


def test_cli_internal_error_keeps_pending_channel_add():
    cli = {**ADMISSION, "mcp": {"status": "unavailable", "evidence": "tool absent"}}
    intent = plan("bind", state=opened(), admission=cli, **bind_request())
    original = native_refusal(intent["operation"], "INTERNAL_ERROR", exit_code=1)
    unknown = observe(intent, original)
    assert (unknown["status"], unknown["pending"]) == (
        "recover-original",
        outstanding(intent),
    )
    assert unknown["native"] == original


@pytest.mark.parametrize(
    ("mcp", "cli", "status", "reason"),
    [
        (
            {"status": "denied", "evidence": "host refusal"},
            ADMISSION["cli"],
            "blocked",
            "permission-denied",
        ),
        (
            {"status": "available", "version": "0.2.0"},
            ADMISSION["cli"],
            "blocked",
            "transport-unavailable",
        ),
        (
            {"status": "unknown", "evidence": "no observation"},
            ADMISSION["cli"],
            "blocked",
            "transport-unavailable",
        ),
        (
            {"status": "unavailable", "evidence": "tool absent"},
            {"status": "denied"},
            "blocked",
            "permission-denied",
        ),
        (
            {"status": "unavailable", "evidence": "tool absent"},
            ADMISSION["cli"],
            "intent",
            "channel_create",
        ),
    ],
)
def test_plan_mode_transport_requires_actual_context(mcp, cli, status, reason):
    result = plan("ensure", admission={**ADMISSION, "mcp": mcp, "cli": cli}, **ENSURE)
    assert (result["status"], result["reason"]) == (status, reason)
    if status == "intent":
        assert result["operation"]["transport"] == "cli"
        assert result["operation"]["cwd"] == ADMISSION["cwd"]
    else:
        assert result["operation"] is None


@pytest.mark.parametrize(
    "options",
    [
        {"wait": True, "all": True},
        {"interval": 1},
        {"timeout": 0},
        {"wait": True, "interval": 0},
        {"wait": 1},
        {"all": 1},
        {"wait": True, "timeout": -1},
        {"wait": True, "timeout": 1 << 53},
        {"wait": True, "interval": 1.0},
        {"limit": 0},
        {"limit": 1 << 53},
        {"after": True},
        {"kind": "unknown"},
    ],
)
def test_messages_rejects_invalid_wait_options(options):
    with pytest.raises(ValueError):
        plan("messages", state=opened(), **options)


@pytest.mark.parametrize("use_cli", [False, True])
def test_wait_forwards_native_defaults_and_explicit_safe_integer_limits(use_cli):
    admission = ADMISSION
    if use_cli:
        admission = {
            **ADMISSION,
            "mcp": {"status": "unavailable", "evidence": "tool absent"},
        }
    default = plan("messages", state=opened(), admission=admission, wait=True)[
        "operation"
    ]
    assert (
        "timeout" not in default["arguments"] and "interval" not in default["arguments"]
    )
    request = {
        "wait": True,
        "timeout": 0,
        "interval": 1,
        "after": (1 << 53) - 1,
        "limit": 200,
    }
    explicit = plan("messages", state=opened(), admission=admission, **request)[
        "operation"
    ]
    assert all(explicit["arguments"][key] == value for key, value in request.items())
    above_legacy = plan("messages", state=opened(), admission=admission, limit=201)
    assert (
        above_legacy["status"] == "intent"
        and above_legacy["operation"]["arguments"]["limit"] == 201
    )
    if use_cli:
        assert default["argv"] == [
            "/tools/sorage",
            "channel",
            "messages",
            "--wait",
            "--json",
            "--",
            CHANNEL_ID,
        ]
        assert "--timeout=0" in explicit["argv"]
    else:
        assert default["arguments"] == {
            "channel": CHANNEL_ID,
            "wait": True,
            "cwd": "/workspace",
        }


@pytest.mark.parametrize(
    ("items", "timed_out", "status"),
    [
        ([{"seq": 1, "body": "full original"}], False, "messages"),
        ([], False, "messages"),
        ([], True, "timed-out"),
    ],
)
def test_wait_success_preserves_native_results_and_does_not_handle(
    items, timed_out, status
):
    state = opened()
    intent = plan("messages", state=state, wait=True)
    original = response(
        intent["operation"],
        envelope={
            "ok": True,
            "data": {"items": items},
            "meta": {"timedOut": timed_out},
        },
    )
    observed = observe(intent, original)
    assert observed["status"] == status
    assert observed["native"] == original
    assert observed["channel"] == state["channel"]
    assert observed["pending"] is None


@pytest.mark.parametrize(
    ("native_code", "exit_code"),
    [
        ("STORAGE_INSPECTION_UNAVAILABLE", 75),
        ("CHN_PARTICIPANT_NOT_FOUND", 66),
        ("CONTENT_CORRUPTED", 73),
    ],
)
def test_wait_native_refusals_are_not_empty_timeouts(native_code, exit_code):
    cli = {**ADMISSION, "mcp": {"status": "unavailable", "evidence": "tool absent"}}
    filters = {"from": "retired"} if native_code == "CHN_PARTICIPANT_NOT_FOUND" else {}
    intent = plan("messages", state=opened(), admission=cli, wait=True, **filters)
    envelope = {
        "ok": False,
        "error": {
            "code": native_code,
            "message": "native refusal",
            "recovery": {"suggestedCommand": "original recovery"},
        },
    }
    original = response(intent["operation"], exit_code=exit_code, envelope=envelope)
    outcome = observe(intent, original)
    assert (outcome["status"], outcome["reason"], outcome["pending"]) == (
        "blocked",
        "native-refused",
        None,
    )
    assert outcome["native"] == original


def run_cli(command, payload):
    script = (
        Path(__file__).resolve().parents[2]
        / "plugins/aquarium/shared/adaptive_channel.py"
    )
    child = subprocess.run(
        [sys.executable, "-I", "-S", "-B", str(script), command],
        input=payload,
        text=True,
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert child.stderr == ""
    assert len(child.stdout.splitlines()) == 1
    return child.returncode, json.loads(child.stdout)


@pytest.mark.parametrize("retained_id", [None, "not-a-uuid", OTHER_ID])
def test_sender_rejects_missing_or_malformed_uuid_but_keeps_valid_mismatch_stale(
    retained_id,
):
    channel = added()["channel"]
    if retained_id is None:
        del channel["id"]
    else:
        channel["id"] = retained_id
    args = {
        "channel": channel,
        "reservation": reserve(**reservation_case())["reservation"],
        "receipt": {"channel_id": CHANNEL_ID, "from": "worker-1", "seq": 1},
    }
    exit_code, observed = run_cli("correlate-sender", json.dumps(args))
    if retained_id == OTHER_ID:
        expected = {"status": "stale", "reason": "channel-mismatch"}
        assert correlate_sender(**args) == expected
        assert (exit_code, observed) == (0, expected)
    else:
        with pytest.raises(ValueError, match="Retained Channel needs its UUID"):
            correlate_sender(**args)
        assert (exit_code, observed["status"]) == (2, "invalid-input")


def test_isolated_cli_matches_library_and_preserves_original_data(
    channel_io_guard,
):
    planned = {
        "invocation": INVOCATION,
        "channel": None,
        "pending": None,
        "admission": ADMISSION,
        "request": {"action": "ensure", "ref": "create-1", **ENSURE},
    }
    intent = plan_channel(**planned)
    observation = response(
        intent["operation"], {"channel": native_channel(intent), "existing": False}
    )
    observed = {
        "invocation": INVOCATION,
        "channel": None,
        "pending": outstanding(intent),
        "observation": observation,
    }
    associated = {
        "channel": added()["channel"],
        "reservation": reserve(**reservation_case())["reservation"],
        "receipt": {"channel_id": CHANNEL_ID, "from": "worker-1", "seq": 3},
    }
    for verb, function, inputs in (
        ("plan", plan_channel, planned),
        ("observe", observe_channel, observed),
        ("correlate-sender", correlate_sender, associated),
    ):
        before = deepcopy(inputs)
        with channel_io_guard():
            expected = function(**inputs)
        assert inputs == before
        assert run_cli(verb, json.dumps(inputs)) == (0, expected)


@pytest.mark.parametrize(
    ("verb", "payload"),
    [
        ("unknown", "{}"),
        ("plan", "{"),
        ("observe", '{"x": 1, "x": 2}'),
        ("plan", '{"x": NaN}'),
        ("plan", '{"x": 1e999}'),
        ("correlate-sender", "[]"),
    ],
)
def test_isolated_cli_local_invalid_input_exits_two(verb, payload):
    exit_code, error = run_cli(verb, payload)
    assert exit_code == 2 and error["status"] == "invalid-input" and error["message"]


@pytest.mark.parametrize("transport", ["mcp", "cli"])
def test_native_invalid_kind_usage_stays_in_observation(transport):
    admission = ADMISSION
    if transport == "cli":
        admission = {
            **ADMISSION,
            "mcp": {"status": "unavailable", "evidence": "tool absent"},
        }
    state = plan("messages", state=opened(), admission=admission, wait=True)
    observation = response(
        state["operation"],
        envelope=None,
        exit_code=2 if transport == "cli" else None,
        rpc_error={"code": -32602, "message": "invalid kind"}
        if transport == "mcp"
        else None,
    )
    payload = {
        "invocation": state["invocation"],
        "channel": state["channel"],
        "pending": outstanding(state),
        "observation": observation,
    }
    exit_code, result = run_cli("observe", json.dumps(payload))
    assert exit_code == 0 and result["status"] == "blocked"
    assert result["native"] == observation


def upstream_message(body="report\n", *, seq=17, **fields):
    return {
        "seq": seq,
        "from": "worker-1",
        "kind": "report",
        "to": None,
        "ref": None,
        "body": body,
        "bodyPath": None,
        "bodyPending": False,
        "handled": False,
        "handleNote": None,
        **fields,
    }


def upstream_readback(channel, row):
    return {
        "channel_id": channel["id"],
        "from": row["from"],
        "seq": row["seq"],
        "body": row["body"],
        "body_path": row["bodyPath"],
        "evidence": "captured full body",
    }


def upstream_pin(channel, row):
    return {
        "channel_id": channel["id"],
        "from": row["from"],
        "seq": row["seq"],
        "sha256": sha256(row["body"].encode("utf-8")).hexdigest(),
    }


def upstream_page(state, row):
    intent = plan("messages", state=state, ref="read")
    return response(intent["operation"], {"items": [row]})


def upstream_decision(reservation, channel, row, kind="final-result"):
    assignment = reservation["assignment"]
    return {
        "kind": kind,
        "assignment": assignment,
        "node": assignment["checkpoint"],
        "attempt": reservation["request"].get("fences", {}).get("attempt_id"),
        "candidate": assignment["target"].get("plan"),
        "scope": assignment["work"]["assignment_scope"],
        "original_operation": reservation["request"]["reference"],
        "channel_id": channel["id"],
        "from": row["from"],
        "seq": row["seq"],
        "evidence": "original Coordinator decision",
    }


def ack_item(state, row, kind="final-result", *, reservation=None):
    if reservation is None:
        reservation = reserve(**reservation_case())["reservation"]
    pin = upstream_pin(state["channel"], row)
    return {
        "decision": upstream_decision(reservation, state["channel"], row, kind),
        "messages_observation": upstream_page(state, row),
        "body_readback": upstream_readback(state["channel"], row),
        "assignment_evidence": {
            **pin,
            "assignment": reservation["assignment"],
            "operation_ref": reservation["request"]["reference"],
            "evidence": "observed original assignment",
        },
        "intake_evidence": {
            **pin,
            "status": "intaken",
            "operation_ref": reservation["request"]["reference"],
            "evidence": "verified final intake",
        },
    }


def participant_post_inputs(transport="mcp"):
    state = added()
    reservation = reserve(**reservation_case())["reservation"]
    state["channel"]["participants"]["worker-1"]["runtime"] = runtime_for(
        reservation["instance"]
    )
    return {
        "invocation": state["invocation"],
        "channel": state["channel"],
        "participant": {
            "handle": "worker-1",
            "instance": reservation["instance"],
            "installation": ADMISSION["installation"],
            "actor": "worker-actor",
            "cwd": "/sender/workspace",
            "evidence": "observed worker workspace",
        },
        "pending": None,
        "admission": {
            **ADMISSION,
            "actor": "worker-actor",
            "cwd": "/sender/workspace",
            "mcp": {
                **ADMISSION["mcp"],
                "status": "available" if transport == "mcp" else "unavailable",
            },
        },
        "request": {
            "action": "post",
            "ref": "participant-post",
            "from": "worker-1",
            "kind": "report",
            "body": "report\n",
            "original_operation": "issued-operation",
        },
    }


def post_observation(inputs, intent, observation):
    return observe_participant_post(
        **{key: inputs[key] for key in ("invocation", "channel", "participant")},
        pending={"kind": "sorage-participant-post", "operation": intent["operation"]},
        observation=observation,
    )


@pytest.mark.parametrize("transport", ["mcp", "cli"])
def test_post_and_ack_use_independent_actors_and_pending_records(
    transport, channel_io_guard
):
    inputs = participant_post_inputs(transport)
    with channel_io_guard():
        post = plan_participant_post(**inputs)
    assert run_cli("plan-participant-post", json.dumps(inputs)) == (0, post)
    operation = post["operation"]
    assert (
        operation["actor"] == "worker-actor" and operation["cwd"] == "/sender/workspace"
    )
    state = {**post, "pending": None}
    row = upstream_message()
    unknown = post_observation(inputs, post, response(operation, outcome="unknown"))
    assert unknown["status"] == "recover-original"
    ack = plan("ack", state=state, items=[ack_item(state, row)])
    assert ack["operation"]["actor"] == ADMISSION["actor"]
    assert ack["operation"]["cwd"] == ADMISSION["cwd"]
    assert (
        observe(
            ack,
            response(
                ack["operation"],
                {
                    "handled": [17],
                    "alreadyHandled": [],
                    "note": None,
                },
            ),
        )["status"]
        == "acknowledged"
    )
    assert unknown["pending"]["operation"] == operation
    with pytest.raises(ValueError):
        plan("messages", state=unknown)
    forbidden = deepcopy(inputs)
    forbidden["participant"]["actor"] = forbidden["admission"]["actor"] = ADMISSION[
        "actor"
    ]
    assert plan_participant_post(**forbidden)["status"] == "blocked"
    forbidden = deepcopy(inputs)
    forbidden["participant"]["handle"] = forbidden["request"]["from"] = inputs[
        "channel"
    ]["main"]
    assert plan_participant_post(**forbidden)["status"] == "blocked"


def test_lost_post_recovers_after_removal_but_new_post_is_blocked(channel_io_guard):
    inputs = participant_post_inputs()
    post = plan_participant_post(**inputs)
    operation = post["operation"]
    unknown = post_observation(inputs, post, response(operation, outcome="unknown"))
    inputs["channel"]["participants"]["worker-1"]["status"] = "removed"
    inputs["channel"]["participants"]["worker-1"]["runtime"] = None
    assert plan_participant_post(**inputs)["reason"] == "participant-unavailable"
    read = plan_participant_post(
        **{
            **inputs,
            "pending": unknown["pending"],
            "request": {
                "action": "readback",
                "ref": "post-read",
                "recovery": {"original_ref": operation["ref"]},
            },
        }
    )
    assert read["pending"] == unknown["pending"]
    assert read["operation"]["arguments"] == {
        "all": True,
        "channel": CHANNEL_ID,
        "cwd": "/sender/workspace",
    }
    row = upstream_message()
    page = response(read["operation"], {"items": [row]})
    recovery = response(
        operation,
        basis="same-channel-readback",
        outcome="unknown",
        readback={"original_ref": operation["ref"], "pages": [page]},
        body_readback=upstream_readback(inputs["channel"], row),
    )
    assert post_observation(inputs, post, recovery)["pending"] == unknown["pending"]
    recovery["post_provenance"] = {
        **{
            key: operation[key]
            for key in ("invocation_id", "installation", "actor", "cwd")
        },
        "original_ref": operation["ref"],
        "channel_id": CHANNEL_ID,
        "from": row["from"],
        "seq": row["seq"],
        "evidence": "recovered original transport result",
    }
    other = deepcopy(recovery)
    other_operation = other["readback"]["pages"][0]["operation"]
    other_operation["arguments"]["channel"] = other_operation["subject"][
        "channel_id"
    ] = OTHER_ID
    assert post_observation(inputs, post, other)["pending"] == unknown["pending"]
    with channel_io_guard():
        recovered = post_observation(inputs, post, recovery)
    assert recovered["status"] == "posted" and recovered["pending"] is None
    assert recovered["receipt"] == {
        "channel_id": CHANNEL_ID,
        "from": "worker-1",
        "seq": 17,
    }
    cli_inputs = {
        **{key: inputs[key] for key in ("invocation", "channel", "participant")},
        "pending": unknown["pending"],
        "observation": recovery,
    }
    assert run_cli("observe-participant-post", json.dumps(cli_inputs)) == (0, recovered)
    direct = post_observation(
        inputs, post, response(operation, {"message": row, "duplicate": False})
    )
    assert direct["status"] == "posted"


@pytest.mark.parametrize(
    "pending,duplicate", [(True, False), (False, False), (False, True)]
)
def test_warning_post_keeps_native_diagnostics_and_actual_sequence(pending, duplicate):
    inputs = participant_post_inputs()
    post = plan_participant_post(**inputs)
    if duplicate:
        inputs["channel"]["state"] = "closed"
    row = upstream_message(None if pending else "report\n", bodyPending=pending)
    result = post_observation(
        inputs,
        post,
        response(
            post["operation"],
            {"message": row, "duplicate": duplicate},
            diagnostics=["warning"],
        ),
    )
    assert result["status"] == "posted" and result["pending"] is None
    assert result["reason"] == ("body-pending" if pending else "post-observed")
    assert result["duplicate"] is duplicate and result["receipt"]["seq"] == 17
    assert result["native"]["diagnostics"] == ["warning"]


def test_post_body_file_is_bound_to_worker_workspace_and_native_refusal():
    for mode in ("cli", "mcp"):
        inputs = participant_post_inputs(mode)
        request = inputs["request"]
        del request["body"]
        request.update(
            bodyFile="body.md",
            source={
                "path": "body.md",
                "cwd": "/sender/workspace",
                "resolved_cwd": "/sender/workspace",
                "resolved_path": "/sender/workspace/body.md",
                "body": "report\n",
                "evidence": "file readback",
            },
        )
        post = plan_participant_post(**inputs)
        assert post["status"] == "intent"
        if mode == "cli":
            assert "--body-file=body.md" in post["operation"]["argv"]
        else:
            rejected = post_observation(
                inputs,
                post,
                native_refusal(post["operation"], "SOURCE_OUTSIDE_WORKSPACE"),
            )
            assert rejected["status"] == "blocked" and rejected["pending"] is None
            assert rejected["channel"] == inputs["channel"]
        for outside in ("/workspace/body.md", "/sender/workspace-sibling/body.md"):
            request["source"]["resolved_path"] = outside
            assert (
                plan_participant_post(**inputs)["reason"] == "source-outside-workspace"
            )


@pytest.mark.parametrize(
    ("size", "body_path"),
    [
        (16384, None),
        (16385, None),
        (16385, "/vault/channels/17"),
        (65536, None),
        (65536, "/vault/channels/17"),
        (65537, "/vault/channels/17"),
    ],
)
def test_body_readback_uses_exact_bytes_and_native_uuid(
    size, body_path, channel_io_guard
):
    state = added()
    reservation = reserve(**reservation_case())["reservation"]
    state["channel"]["participants"]["worker-1"]["runtime"] = runtime_for(
        reservation["instance"]
    )
    row = upstream_message(
        "x" * size,
        bodyPath=body_path,
    )
    inputs = {
        "channel": state["channel"],
        "reservation": reservation,
        "messages_observation": upstream_page(state, row),
        "seq": row["seq"],
        "body_readback": upstream_readback(state["channel"], row),
        "assignment_evidence": {
            **upstream_pin(state["channel"], row),
            "assignment": reservation["assignment"],
            "operation_ref": reservation["request"]["reference"],
            "evidence": "observed original assignment",
        },
    }
    with channel_io_guard():
        assert inspect_upstream(**inputs)["status"] == "matched"
    for field, value in (("body", "truncated"), ("body_path", "/other"), ("seq", 18)):
        changed = deepcopy(inputs)
        changed["body_readback"][field] = value
        assert inspect_upstream(**changed)["status"] == "held"
    foreign = deepcopy(inputs)
    operation = foreign["messages_observation"]["operation"]
    operation["arguments"]["channel"] = operation["subject"]["channel_id"] = OTHER_ID
    assert inspect_upstream(**foreign)["status"] == "stale"
    pending = deepcopy(inputs)
    pending["messages_observation"]["envelope"]["data"]["items"][0].update(
        body=None, bodyPath=None, bodyPending=True
    )
    assert inspect_upstream(**pending)["reason"] == "body-pending"


@pytest.mark.parametrize(
    ("size", "bad_body_path"),
    [
        (16384, "/vault/channels/17"),
        (65537, None),
        (16385, "relative/path"),
    ],
)
def test_body_readback_rejects_mismatched_v020_storage_layout(size, bad_body_path):
    state = added()
    reservation = reserve(**reservation_case())["reservation"]
    state["channel"]["participants"]["worker-1"]["runtime"] = runtime_for(
        reservation["instance"]
    )
    row = upstream_message("x" * size, bodyPath=bad_body_path)
    inputs = {
        "channel": state["channel"],
        "reservation": reservation,
        "messages_observation": upstream_page(state, row),
        "seq": row["seq"],
        "body_readback": upstream_readback(state["channel"], row),
        "assignment_evidence": {
            **upstream_pin(state["channel"], row),
            "assignment": reservation["assignment"],
            "operation_ref": reservation["request"]["reference"],
            "evidence": "observed original assignment",
        },
    }
    assert inspect_upstream(**inputs)["status"] == "held"


def test_closed_ack_batch_recovers_all_rows_and_preserves_state_on_refusal():
    state = added()
    state["channel"]["state"] = "closed"
    rows = [upstream_message(seq=17), upstream_message(seq=19)]
    items = [ack_item(state, row) for row in rows]
    admission = {**ADMISSION, "mcp": {**ADMISSION["mcp"], "status": "unavailable"}}
    note = "retry-note"
    intent = plan(
        "ack", state=state, ref="ack", admission=admission, items=items, note=note
    )
    operation = intent["operation"]
    assert operation["argv"][-3:] == [CHANNEL_ID, "17", "19"]
    assert plan("ack", state=state, items=items, note="é" * 4001)["status"] == "intent"
    with pytest.raises(ValueError, match="NUL"):
        plan("ack", state=state, items=items, note="bad\0note")
    refused = observe(
        intent, native_refusal(operation, "CHN_MESSAGE_NOT_FOUND", exit_code=66)
    )
    assert refused["status"] == "blocked" and refused["pending"] is None
    assert refused["channel"] == state["channel"]
    unknown = observe(intent, response(operation, outcome="unknown"))
    read = plan(
        "messages",
        state=unknown,
        admission=admission,
        ref="ack-read",
        recovery={"original_ref": "ack"},
    )
    assert read["pending"] == unknown["pending"]
    data = {"handled": [19], "alreadyHandled": [17], "note": note}
    proof = [
        {"decision": item["decision"], "evidence": "original handling"}
        for item in items
    ]
    proof[0]["note"] = "first-note"
    assert observe(intent, response(operation, data))["status"] == "recover-original"
    assert (
        observe(intent, response(operation, data, first_handling=proof))["status"]
        == "acknowledged"
    )
    for bad in ([17, 19], [17, 20], []):
        assert observe(
            intent, response(operation, {**data, "handled": bad}, first_handling=proof)
        )["pending"]
    handled = [
        {**rows[0], "handled": True, "handleNote": "first-note"},
        {**rows[1], "handled": True, "handleNote": note},
    ]
    recovery = response(
        operation,
        basis="same-channel-readback",
        outcome="unknown",
        first_handling=proof,
        readback={
            "original_ref": "ack",
            "pages": [response(read["operation"], {"items": handled[:1]})],
        },
    )
    assert observe(intent, recovery)["pending"] == unknown["pending"]
    second = plan(
        "messages",
        state=unknown,
        ref="ack-read-2",
        after=17,
        recovery={"original_ref": "ack"},
    )
    recovery["readback"]["pages"].append(
        response(second["operation"], {"items": handled[1:]})
    )
    assert observe(intent, recovery)["status"] == "acknowledged"
    for bad_note in ("wrong-first-note", None):
        incorrect = deepcopy(recovery)
        incorrect["first_handling"][0]["note"] = bad_note
        assert observe(intent, incorrect)["pending"] == unknown["pending"]
    ambiguous = deepcopy(recovery)
    ambiguous["first_handling"].append({**proof[0], "note": "another-note"})
    assert observe(intent, ambiguous)["pending"] == unknown["pending"]
    other_uuid = deepcopy(recovery)
    other_uuid["readback"]["pages"][0]["operation"]["argv"][-1] = OTHER_ID
    assert observe(intent, other_uuid)["pending"] == unknown["pending"]


@pytest.mark.parametrize(
    "kind,wire", [("question", "question"), ("relay-request", "relay_request")]
)
def test_question_turn_end_and_relay_readiness_before_ack(kind, wire):
    state = added()
    row = upstream_message(kind=wire, to="Main" if wire == "relay_request" else None)
    item = ack_item(state, row, kind)
    effect = {
        "status": "completed",
        "original_operation": item["decision"]["original_operation"],
        "seq": row["seq"],
        "evidence": "Herdr response",
        "target": row["to"],
    }
    item["effect"] = effect
    assert plan("ack", state=state, items=[item])["status"] == "held"
    if kind == "question":
        item["turn_end"] = {
            "ended": True,
            "from": row["from"],
            "original_operation": effect["original_operation"],
            "seq": row["seq"],
            "evidence": "same participant turn ended",
        }
    else:
        effect["status"] = "declined"
    assert plan("ack", state=state, items=[item])["status"] == "intent"


def test_child_inspection_cli_rejects_missing_and_reused_contributors():
    review = {
        "operation": "review",
        "target": "head",
        "expected_children": {"a": "code", "b": "requirements"},
    }
    child = {
        "seat": "a",
        "role": "code",
        "target": "head",
        "operation": "review",
        "status": "complete",
        "handle": "native-a",
        "native_reference": "result-a",
        "readable": True,
        "evidence": "child readback",
    }
    children = [child, {**child, "seat": "b", "role": "requirements"}]
    assert inspect_review_children(review=review, children=children)["missing"] == [
        "a",
        "b",
    ]
    children[1]["handle"] = "native-b"
    assert inspect_review_children(review=review, children=children) == {
        "status": "pending",
        "missing": ["a", "b"],
    }
    children[1]["readable"] = False
    assert inspect_review_children(review=review, children=children)["missing"] == [
        "a",
        "b",
    ]
    children[1]["readable"] = True
    children[1]["native_reference"] = "result-b"
    expected = {"status": "complete", "missing": []}
    assert run_cli(
        "inspect-review-children", json.dumps({"review": review, "children": children})
    ) == (0, expected)


@pytest.mark.parametrize(
    "checkpoint,scope,target,candidate",
    [
        (
            "P04",
            "epic-plan",
            {"plan": "approved-plan", "base": "earlier-base"},
            "approved-plan",
        ),
        (
            "P04",
            "epic-plan",
            {"plan": pin("x", "plan.md")},
            pin("x", "plan.md"),
        ),
        ("POPT", "delivery", {"base": "approved-base"}, "approved-base"),
    ],
)
def test_ack_for_assignment_without_delivery_session(
    checkpoint, scope, target, candidate
):
    state = added()
    reservation = reserve(**reservation_case())["reservation"]
    state["channel"]["participants"]["worker-1"]["runtime"] = runtime_for(
        reservation["instance"]
    )
    reservation["assignment"].update(
        procedure=None, checkpoint=checkpoint, target=target
    )
    if checkpoint == "P04":
        reservation["assignment"]["role"] = "evaluator"
    reservation["assignment"]["work"]["assignment_scope"] = scope
    reservation["request"].pop("fences")
    item = ack_item(state, upstream_message(), reservation=reservation)
    item["decision"]["candidate"] = candidate
    del item["intake_evidence"]
    assert plan("ack", state=state, items=[item])["status"] == "held"
    inspection = {
        "channel": state["channel"],
        "reservation": reservation,
        "seq": 17,
        **{
            key: item[key]
            for key in ("messages_observation", "body_readback", "assignment_evidence")
        },
    }
    received = inspect_upstream(**inspection)
    assert received["status"] == "matched"
    item["intake_evidence"] = received["intake_evidence"]
    if isinstance(candidate, dict):
        for wrong in (
            {**candidate, "path": "old-plan.md"},
            {**candidate, "bytes": True},
        ):
            changed = {**item, "decision": {**item["decision"], "candidate": wrong}}
            assert plan("ack", state=state, items=[changed])["status"] == "held"
    missing = deepcopy(inspection)
    missing["messages_observation"]["envelope"]["data"]["items"] = []
    assert "intake_evidence" not in inspect_upstream(**missing)
    unmatched = deepcopy(inspection)
    unmatched["assignment_evidence"]["operation_ref"] = "different-operation"
    stale = inspect_upstream(**unmatched)
    assert stale["status"] == "stale"
    assert "intake_evidence" not in stale
    intent = plan("ack", state=state, items=[item])
    assert intent["status"] == "intent"
    assert (
        observe(
            intent,
            response(
                intent["operation"],
                {
                    "handled": [17],
                    "alreadyHandled": [],
                    "note": None,
                },
            ),
        )["status"]
        == "acknowledged"
    )
    if checkpoint == "P04":
        operation = intent["operation"]
        unknown = observe(intent, response(operation, outcome="unknown"))
        assert unknown["status"] == "recover-original"
        assert unknown["pending"]["operation"] == operation
        assert unknown["pending"]["operation"]["arguments"]["seq"] == [17]
        continuation = json.loads(
            json.dumps(
                {
                    "native": {
                        "squad_channel": {
                            "invocation": unknown["invocation"],
                            "channel": unknown["channel"],
                        },
                        "squad_channel_pending": unknown["pending"],
                    },
                    "pending_operations": [reservation],
                }
            )
        )
        carried = continuation["native"]
        lookup = plan(
            "messages",
            state={
                **carried["squad_channel"],
                "pending": carried["squad_channel_pending"],
            },
            ref="p04-ack-readback",
            recovery={"original_ref": operation["ref"]},
        )
        assert continuation["pending_operations"] == [reservation]
        assert lookup["pending"] == unknown["pending"]
        assert lookup["channel"]["id"] == CHANNEL_ID
        handled = {**upstream_message(), "handled": True, "handleNote": None}
        recovered = observe(
            intent,
            response(
                operation,
                basis="same-channel-readback",
                outcome="unknown",
                first_handling=[
                    {
                        "decision": item["decision"],
                        "evidence": "original handling",
                        "note": None,
                    }
                ],
                readback={
                    "original_ref": operation["ref"],
                    "pages": [response(lookup["operation"], {"items": [handled]})],
                },
            ),
        )
        assert recovered["status"] == "acknowledged"
        assert recovered["pending"] is None
    for key, value in (("attempt", "attempt-1"), ("node", "foreign-checkpoint")):
        changed = deepcopy(item)
        changed["decision"][key] = value
        assert plan("ack", state=state, items=[changed])["status"] == "held"


@pytest.mark.parametrize(
    "scope,assigned,rejected",
    [
        ("epic-plan", "exact-plan", "earlier-base"),
        ("task-result", "exact-candidate", "exact-plan"),
    ],
)
def test_ack_requires_running_attempt_and_exact_assigned_target(
    scope, assigned, rejected
):
    state = added()
    reservation = reserve(**reservation_case())["reservation"]
    assignment = reservation["assignment"]
    assignment["work"]["assignment_scope"] = scope
    assignment["checkpoint"] = assignment["procedure"]["node"] = "test-placement"
    assignment["procedure"]["native"]["current"]["node"]["graph_node_id"] = (
        "test-placement"
    )
    assignment["target"].update(
        candidate="exact-candidate", plan="exact-plan", base="earlier-base"
    )
    item = ack_item(state, upstream_message(), reservation=reservation)
    item["decision"]["candidate"] = assigned
    assert plan("ack", state=state, items=[item])["status"] == "intent"
    for key, value in (("attempt", None), ("candidate", rejected)):
        changed = deepcopy(item)
        changed["decision"][key] = value
        assert plan("ack", state=state, items=[changed])["status"] == "held"


@pytest.mark.parametrize(
    "key,value",
    [
        ("status", "held"),
        ("seq", 18),
        ("sha256", "wrong-digest"),
        ("operation_ref", "foreign-operation"),
        ("channel_id", OTHER_ID),
        ("from", "other-worker"),
    ],
)
def test_final_ack_requires_message_bound_completed_intake(key, value):
    state = added()
    item = ack_item(state, upstream_message())
    item["intake_evidence"][key] = value
    assert plan("ack", state=state, items=[item])["status"] == "held"
    item["intake_evidence"] = "bare proof"
    assert plan("ack", state=state, items=[item])["status"] == "held"


def test_upstream_checks_cli_target_options_sender_and_assignment():
    state = added()
    reservation = reserve(**reservation_case())["reservation"]
    state["channel"]["participants"]["worker-1"]["runtime"] = runtime_for(
        reservation["instance"]
    )
    row = upstream_message()
    item = ack_item(state, row, reservation=reservation)
    cli = {**ADMISSION, "mcp": {**ADMISSION["mcp"], "status": "unavailable"}}
    read = plan("messages", state=state, admission=cli, ref="cli-read", after=16)
    inputs = {
        "channel": state["channel"],
        "reservation": reservation,
        "messages_observation": response(read["operation"], {"items": [row]}),
        "seq": row["seq"],
        "body_readback": item["body_readback"],
        "assignment_evidence": item["assignment_evidence"],
    }
    matched = inspect_upstream(**inputs)
    assert matched["status"] == "matched"
    assert "intake_evidence" not in matched
    for index, value in ((-1, OTHER_ID), (3, "--after=0"), (0, "relative-sorage")):
        changed = deepcopy(inputs)
        changed["messages_observation"]["operation"]["argv"][index] = value
        assert inspect_upstream(**changed)["reason"] == "message-readback-unverified"
    changed = deepcopy(inputs)
    changed["reservation"]["channel_delivery"] = {"from": "other-worker"}
    outcome = inspect_upstream(**changed)
    assert (outcome["status"], outcome["reason"]) == ("stale", "sender-mismatch")
    changed = deepcopy(inputs)
    changed["assignment_evidence"]["operation_ref"] = "other-operation"
    outcome = inspect_upstream(**changed)
    assert (outcome["status"], outcome["reason"]) == ("stale", "assignment-mismatch")
    item["assignment_evidence"]["sha256"] = "foreign-digest"
    assert plan("ack", state=state, items=[item])["status"] == "held"


def test_mutated_body_file_returns_committed_receipt_without_pending():
    inputs = participant_post_inputs()
    request = inputs["request"]
    body = request.pop("body")
    request.update(
        bodyFile="body.md",
        source={
            "path": "body.md",
            "cwd": "/sender/workspace",
            "resolved_cwd": "/sender/workspace",
            "resolved_path": "/sender/workspace/body.md",
            "body": body,
            "evidence": "captured source before dispatch",
        },
    )
    post = plan_participant_post(**inputs)
    observed = response(
        post["operation"],
        {"message": upstream_message("changed after plan"), "duplicate": False},
    )
    result = post_observation(inputs, post, observed)
    assert (result["status"], result["reason"], result["pending"]) == (
        "blocked",
        "body-mismatch",
        None,
    )
    assert result["receipt"] == {
        "channel_id": CHANNEL_ID,
        "from": "worker-1",
        "seq": 17,
    }
    assert result["duplicate"] is False and result["native"] == observed


def test_cli_messages_and_ack_survive_sorted_json_and_reject_foreign_argv():
    state = added()
    cli = {**ADMISSION, "mcp": {**ADMISSION["mcp"], "status": "unavailable"}}
    row = upstream_message()
    item = ack_item(state, row)
    messages = plan("messages", state=state, admission=cli, all=True, after=16)
    ack = plan("ack", state=state, admission=cli, items=[item], note="recorded")
    for intent, data, expected in (
        (messages, {"items": [row]}, "messages"),
        (
            ack,
            {"handled": [17], "alreadyHandled": [], "note": "recorded"},
            "acknowledged",
        ),
    ):
        restored = json.loads(json.dumps(intent, sort_keys=True))
        operation = restored["operation"]
        assert observe(restored, response(operation, data))["status"] == expected
        # Both copies name the same original descriptor. Structured fields still
        # point to our channel, while the actual command points elsewhere.
        operation["argv"][operation["argv"].index(CHANNEL_ID)] = OTHER_ID
        payload = {
            "invocation": restored["invocation"],
            "channel": restored["channel"],
            "pending": outstanding(restored),
            "observation": response(operation, data),
        }
        code, result = run_cli("observe", json.dumps(payload))
        assert (code, result["status"]) == (2, "invalid-input")


def test_cli_participant_post_survives_sorted_json_and_rejects_foreign_argv():
    inputs = participant_post_inputs(transport="cli")
    inputs["request"]["message_ref"] = "r" * 801
    long_ref = plan_participant_post(**inputs)
    assert long_ref["status"] == "intent"
    assert long_ref["operation"]["arguments"]["ref"] == "r" * 801
    for bad_ref in ("   ", "line1\nline2", "bad\0ref"):
        inputs["request"]["message_ref"] = bad_ref
        with pytest.raises(ValueError):
            plan_participant_post(**inputs)
    inputs["request"]["message_ref"] = "post-reference"
    intent = plan_participant_post(**inputs)
    restored = json.loads(json.dumps(intent, sort_keys=True))
    operation = restored["operation"]
    data = {"message": upstream_message(ref="post-reference"), "duplicate": False}
    result = post_observation(inputs, restored, response(operation, data))
    assert result["status"] == "posted"
    operation["argv"][-1] = OTHER_ID
    with pytest.raises(ValueError, match="canonical argv"):
        post_observation(inputs, restored, response(operation, data))


@pytest.mark.parametrize(
    ("display_role", "participant_role"),
    [
        ("Epic Evaluator", "worker"),
        ("Task Evaluator", "worker"),
        ("Evaluator", "worker"),
        ("Task Operator", "judge"),
        ("Executor", "judge"),
        ("Support Operator", "judge"),
    ],
)
def test_channel_sender_requires_the_assigned_role_even_on_the_same_instance(
    display_role, participant_role
):
    state = added()
    reservation = reserve(**reservation_case())["reservation"]
    reservation["assignment"]["work"]["display_role"] = display_role
    participant = state["channel"]["participants"]["worker-1"]
    participant.update(
        role=participant_role, runtime=runtime_for(reservation["instance"])
    )
    receipt = {"channel_id": CHANNEL_ID, "from": "worker-1", "seq": 1}
    assert correlate_sender(
        channel=state["channel"], reservation=reservation, receipt=receipt
    ) == {
        "status": "stale",
        "reason": "participant-role-mismatch",
    }


@pytest.mark.parametrize("adapter", ["herdr-core"])
@pytest.mark.parametrize(
    ("role", "wanted"),
    [
        ("Epic Evaluator", "judge"),
        ("Task Evaluator", "judge"),
        ("Task Operator", "worker"),
        ("Support Operator", "worker"),
        ("Release Evaluator", "judge"),
        ("Release Executor", "worker"),
    ],
)
def test_t232_bind_and_correlate_core_adapter_for_epic_and_release(
    adapter, role, wanted
):
    claim = role_claim()
    claim["brief"]["display_role"] = role
    for name in ("expected", "observation"):
        actor = claim[name]
        del actor["endpoint"], actor["terminal"]
        actor.update(herdr_actor(adapter), display_role=role)
    claim["result"] = correlate_role_instance(
        claim["brief"],
        claim["expected"],
        claim["observation"],
        original_operation=claim["original_operation"],
    )
    state = added(claim=claim)
    runtime = runtime_for(claim["observation"])
    assert state["channel"]["participants"]["worker-1"] == {
        "role": wanted,
        "runtime": runtime,
        "status": "active",
    }
    reused = plan("bind", state=state, **bind_request(claim, reuse=True))
    assert (reused["status"], reused["reason"], reused["operation"]) == (
        "ready",
        "same-participant",
        None,
    )
    reservation = reserve(**reservation_case(adapter=adapter))["reservation"]
    reservation["assignment"]["work"]["display_role"] = role
    receipt = {
        "channel_id": CHANNEL_ID,
        "from": "worker-1",
        "seq": 3,
        "body": " unchanged \n",
    }
    original = deepcopy(receipt)
    assert correlate_sender(
        channel=state["channel"], reservation=reservation, receipt=receipt
    ) == {
        "status": "matched",
        "reason": "same-participant",
    }
    assert receipt == original
    for rejected in ("herdr-tui", None):
        assert correlate_sender(
            channel=state["channel"],
            reservation={**reservation, "instance": herdr_actor(rejected)},
            receipt=receipt,
        ) == {"status": "held", "reason": "identity-unverified"}


def test_t232_roster_scopes_occupancy_to_core_endpoint_and_rejects_tui():
    def claim_for(identity):
        claim = role_claim()
        for name in ("expected", "observation"):
            claim[name].pop("adapter", None)
            del claim[name]["endpoint"], claim[name]["terminal"]
            claim[name].update(identity)
        return claim

    adapter = "herdr-core"
    active = added(claim=claim_for(herdr_actor(adapter)))
    peer = herdr_actor(
        adapter,
        handle="peer",
        runtime="peer-session",
        namespace="herdr-2",
    )
    state = added(state=active, claim=claim_for(peer), handle="worker-2")
    assert state["channel"]["participants"]["worker-2"]["runtime"] == runtime_for(peer)
    for rejected_adapter in ("herdr-tui", None):
        legacy = herdr_actor(
            rejected_adapter, handle="legacy", runtime="legacy-session"
        )
        rejected = plan(
            "bind", state=state, **bind_request(claim_for(legacy), "worker-3")
        )
        assert (rejected["status"], rejected["reason"], rejected["operation"]) == (
            "held",
            "identity-mismatch",
            None,
        )
        assert rejected["channel"] == state["channel"]
    for changed in ({"location": "different"}, {"occupant": "different"}):
        actor = herdr_actor(
            adapter, handle="candidate", runtime="candidate-session", **changed
        )
        rejected = plan(
            "bind", state=state, **bind_request(claim_for(actor), "worker-3")
        )
        assert (rejected["status"], rejected["reason"], rejected["operation"]) == (
            "held",
            "participant-conflict",
            None,
        )
        assert rejected["channel"] == state["channel"]


@pytest.mark.parametrize(
    ("adapter", "location", "foreign_field"),
    [("herdr-core", "terminal", "herdr_session")],
)
@pytest.mark.parametrize(
    "defect",
    [
        "missing-adapter",
        "unknown-adapter",
        "tui-adapter",
        "partial",
        "blank",
        "mixed",
        "type",
        "routes",
    ],
)
def test_t232_nested_channel_envelope_refuses_malformed_binding(
    adapter, location, foreign_field, defect
):
    claim = role_claim()
    observation = claim["observation"]
    del observation["endpoint"], observation["terminal"]
    observation.update(herdr_actor(adapter))
    request = bind_request(claim)
    runtime = request["runtime"]
    if defect == "missing-adapter":
        del runtime["adapter"]
    elif defect == "unknown-adapter":
        runtime["adapter"] = "unsupported"
    elif defect == "tui-adapter":
        runtime["adapter"] = "herdr-tui"
    elif defect == "partial":
        del runtime["address"][location]
    elif defect == "blank":
        runtime["address"][location] = " "
    elif defect == "mixed":
        runtime["address"][foreign_field] = "extra"
    elif defect == "type":
        runtime["address"]["occupant"] = True
    else:
        request["evidence"]["observation"]["execution"] = {"route": "native"}
    refused = plan("bind", state=opened(), **request)
    assert (refused["status"], refused["reason"], refused["operation"]) == (
        "held",
        "identity-mismatch",
        None,
    )


INITIATIVE_DIRWS = "/tmp/home/.aquarium/initiative_podways/INIT-001"
INITIATIVE_INVOCATION = {
    "id": "init-001-invocation",
    "contract": "channel",
    "history": "never-created",
    "disposition": "active",
}
COMMANDER_ADMISSION = {
    **ADMISSION,
    "installation": "shared-sorage-home",
    "actor": "commander",
    "cwd": INITIATIVE_DIRWS,
}
COMMANDER_ENSURE = {
    "route": "herdr",
    "due": True,
    "main": "Commander",
    "continuity": "current",
}


def _initiative_claim(
    role,
    *,
    public_handle,
    runtime_session,
    location,
    occupant,
    repository="/repos/repo-a",
    epic="EPIC-101",
    adapter="herdr-core",
):
    claim = role_claim()
    work_scope = {
        **claim["brief"]["work_scope"],
        "repository": repository,
        "epic": epic,
        "task": None,
    }
    claim["brief"] = {
        **claim["brief"],
        "display_role": role,
        "work_scope": work_scope,
    }
    actor = herdr_actor(
        adapter,
        handle=public_handle,
        runtime=runtime_session,
        location=location,
        occupant=occupant,
    )
    for key in ("expected", "observation"):
        del claim[key]["endpoint"], claim[key]["terminal"]
        claim[key].update(actor, display_role=role, work_scope=deepcopy(work_scope))
    claim["result"] = correlate_role_instance(
        claim["brief"],
        claim["expected"],
        claim["observation"],
        original_operation=claim["original_operation"],
    )
    return claim


def _open_initiative_channel():
    state = {"invocation": INITIATIVE_INVOCATION, "channel": None, "pending": None}
    create = plan(
        "ensure",
        state=state,
        admission=COMMANDER_ADMISSION,
        ref="init-create",
        **COMMANDER_ENSURE,
    )
    settled = observe(
        create,
        response(
            create["operation"],
            {
                "channel": native_channel(create, channel_id=CHANNEL_ID),
                "existing": False,
            },
        ),
    )
    return create, settled


def _bind_initiative_participant(state, claim, handle, *, ref):
    intent = plan(
        "bind",
        state=state,
        admission=COMMANDER_ADMISSION,
        ref=ref,
        **bind_request(claim, handle=handle),
    )
    role = intent["operation"]["arguments"]["role"]
    settled = observe(
        intent,
        response(intent["operation"], {"participant": participant(handle, role)}),
    )
    return intent, settled


def _participant_payload(
    state,
    *,
    handle,
    instance,
    actor,
    cwd,
    request,
    transport="mcp",
    pending=None,
):
    return {
        "invocation": state["invocation"],
        "channel": state["channel"],
        "participant": {
            "handle": handle,
            "instance": instance,
            "installation": COMMANDER_ADMISSION["installation"],
            "actor": actor,
            "cwd": cwd,
            "evidence": f"observed {handle} workspace",
        },
        "pending": pending,
        "admission": {
            **COMMANDER_ADMISSION,
            "actor": actor,
            "cwd": cwd,
            "mcp": {
                **COMMANDER_ADMISSION["mcp"],
                "status": "available" if transport == "mcp" else "unavailable",
            },
        },
        "request": request,
    }


def _initiative_reservation(instance, *, display_role, repository, epic):
    reservation = reserve(**reservation_case())["reservation"]
    reservation["instance"] = deepcopy(instance)
    reservation["assignment"]["work"].update(
        display_role=display_role,
        repository=repository,
        epic=epic,
    )
    return reservation


def test_initiative_commander_binds_cross_repo_epic_coordinators_and_evaluator(
    channel_io_guard,
):
    create, state = _open_initiative_channel()
    assert create["operation"]["tool"] == "channel_create"
    assert create["operation"]["cwd"] == INITIATIVE_DIRWS
    assert create["operation"]["arguments"]["main"] == "Commander"
    assert state["channel"]["participants"] == {
        "Commander": {"role": "main", "runtime": None, "status": "active"}
    }

    commander_claim = _initiative_claim(
        "Commander",
        public_handle="commander-pub",
        runtime_session="commander-rt",
        location="pane-cmd",
        occupant="occ-cmd",
        repository=INITIATIVE_DIRWS,
        epic="INIT-001",
    )
    rejected_main = plan(
        "bind",
        state=state,
        admission=COMMANDER_ADMISSION,
        ref="bind-commander",
        **bind_request(commander_claim, handle="Commander-2"),
    )
    assert (
        rejected_main["status"],
        rejected_main["reason"],
        rejected_main["operation"],
    ) == ("held", "participant-conflict", None)

    claim_a = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-a",
        runtime_session="rt-a",
        location="pane-a",
        occupant="occ-a",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    claim_b = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-b",
        runtime_session="rt-b",
        location="pane-b",
        occupant="occ-b",
        repository="/repos/repo-b",
        epic="EPIC-202",
    )
    claim_eval = _initiative_claim(
        "Initiative Evaluator",
        public_handle="init-eval",
        runtime_session="rt-eval",
        location="pane-eval",
        occupant="occ-eval",
        repository=INITIATIVE_DIRWS,
        epic="INIT-001",
    )

    bind_a_payload = {
        "invocation": state["invocation"],
        "channel": state["channel"],
        "pending": state["pending"],
        "admission": COMMANDER_ADMISSION,
        "request": {
            "action": "bind",
            "ref": "bind-a",
            **bind_request(claim_a, handle="repo-a:EPIC-101"),
        },
    }
    with channel_io_guard():
        bind_a_intent = plan_channel(**bind_a_payload)
    assert run_cli("plan", json.dumps(bind_a_payload)) == (0, bind_a_intent)
    assert bind_a_intent["operation"]["tool"] == "channel_add"
    assert bind_a_intent["operation"]["arguments"] == {
        "channel": CHANNEL_ID,
        "handle": "repo-a:EPIC-101",
        "role": "worker",
        "cwd": INITIATIVE_DIRWS,
    }
    state = observe(
        bind_a_intent,
        response(
            bind_a_intent["operation"],
            {"participant": participant("repo-a:EPIC-101", "worker")},
        ),
    )

    bind_b_intent, state = _bind_initiative_participant(
        state, claim_b, "repo-b:EPIC-202", ref="bind-b"
    )
    assert bind_b_intent["operation"]["arguments"]["role"] == "worker"

    bind_eval_intent, state = _bind_initiative_participant(
        state, claim_eval, "init-eval-1", ref="bind-eval"
    )
    assert bind_eval_intent["operation"]["arguments"]["role"] == "judge"

    assert {
        handle: row["role"] for handle, row in state["channel"]["participants"].items()
    } == {
        "Commander": "main",
        "repo-a:EPIC-101": "worker",
        "repo-b:EPIC-202": "worker",
        "init-eval-1": "judge",
    }

    for handle, claim, role, repo, epic in (
        ("repo-a:EPIC-101", claim_a, "Epic Coordinator", "/repos/repo-a", "EPIC-101"),
        ("repo-b:EPIC-202", claim_b, "Epic Coordinator", "/repos/repo-b", "EPIC-202"),
        (
            "init-eval-1",
            claim_eval,
            "Initiative Evaluator",
            INITIATIVE_DIRWS,
            "INIT-001",
        ),
    ):
        reservation = _initiative_reservation(
            claim["observation"], display_role=role, repository=repo, epic=epic
        )
        assert correlate_sender(
            channel=state["channel"],
            reservation=reservation,
            receipt={"channel_id": CHANNEL_ID, "from": handle, "seq": 1},
        ) == {"status": "matched", "reason": "same-participant"}

    wrong_role_res = _initiative_reservation(
        claim_a["observation"],
        display_role="Initiative Evaluator",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    assert correlate_sender(
        channel=state["channel"],
        reservation=wrong_role_res,
        receipt={"channel_id": CHANNEL_ID, "from": "repo-a:EPIC-101", "seq": 1},
    ) == {"status": "stale", "reason": "participant-role-mismatch"}

    commander_role_res = _initiative_reservation(
        claim_a["observation"],
        display_role="Commander",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    assert correlate_sender(
        channel=state["channel"],
        reservation=commander_role_res,
        receipt={"channel_id": CHANNEL_ID, "from": "repo-a:EPIC-101", "seq": 1},
    ) == {"status": "stale", "reason": "participant-role-mismatch"}


@pytest.mark.parametrize("transport", ["mcp", "cli"])
def test_cross_repo_channel_posts_enforce_per_participant_cwd_body_file_confinement(
    transport, channel_io_guard
):
    _, state = _open_initiative_channel()
    claim_a = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-a",
        runtime_session="rt-a",
        location="pane-a",
        occupant="occ-a",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    claim_b = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-b",
        runtime_session="rt-b",
        location="pane-b",
        occupant="occ-b",
        repository="/repos/repo-b",
        epic="EPIC-202",
    )
    _, state = _bind_initiative_participant(
        state, claim_a, "repo-a:EPIC-101", ref="bind-a"
    )
    _, state = _bind_initiative_participant(
        state, claim_b, "repo-b:EPIC-202", ref="bind-b"
    )

    repo_a_report = _participant_payload(
        state,
        handle="repo-a:EPIC-101",
        instance=claim_a["observation"],
        actor="epic-co-a-actor",
        cwd="/repos/repo-a",
        transport=transport,
        request={
            "action": "post",
            "ref": "post-report-a",
            "from": "repo-a:EPIC-101",
            "kind": "report",
            "bodyFile": "reports/epic-101.md",
            "source": {
                "path": "reports/epic-101.md",
                "cwd": "/repos/repo-a",
                "resolved_cwd": "/repos/repo-a",
                "resolved_path": "/repos/repo-a/reports/epic-101.md",
                "body": "repo-a report\n",
                "evidence": "repo-a file readback",
            },
            "original_operation": "stage-1-repo-a",
        },
    )
    with channel_io_guard():
        planned_report = plan_participant_post(**repo_a_report)
    assert planned_report["status"] == "intent"
    assert planned_report["operation"]["cwd"] == "/repos/repo-a"
    assert planned_report["operation"]["arguments"]["kind"] == "report"
    assert planned_report["operation"]["arguments"]["bodyFile"] == "reports/epic-101.md"

    repo_b_question = _participant_payload(
        state,
        handle="repo-b:EPIC-202",
        instance=claim_b["observation"],
        actor="epic-co-b-actor",
        cwd="/repos/repo-b",
        transport=transport,
        request={
            "action": "post",
            "ref": "post-question-b",
            "from": "repo-b:EPIC-202",
            "kind": "question",
            "bodyFile": "notes/question.md",
            "source": {
                "path": "notes/question.md",
                "cwd": "/repos/repo-b",
                "resolved_cwd": "/repos/repo-b",
                "resolved_path": "/repos/repo-b/notes/question.md",
                "body": "repo-b question?\n",
                "evidence": "repo-b file readback",
            },
            "original_operation": "stage-1-repo-b",
        },
    )
    planned_question = plan_participant_post(**repo_b_question)
    assert planned_question["status"] == "intent"
    assert planned_question["operation"]["cwd"] == "/repos/repo-b"
    assert planned_question["operation"]["arguments"]["kind"] == "question"

    repo_a_relay = _participant_payload(
        state,
        handle="repo-a:EPIC-101",
        instance=claim_a["observation"],
        actor="epic-co-a-actor",
        cwd="/repos/repo-a",
        transport=transport,
        request={
            "action": "post",
            "ref": "post-relay-a-to-b",
            "from": "repo-a:EPIC-101",
            "kind": "relay_request",
            "to": "repo-b:EPIC-202",
            "bodyFile": "relays/schema-update.md",
            "source": {
                "path": "relays/schema-update.md",
                "cwd": "/repos/repo-a",
                "resolved_cwd": "/repos/repo-a",
                "resolved_path": "/repos/repo-a/relays/schema-update.md",
                "body": "relay payload for repo-b\n",
                "evidence": "repo-a relay readback",
            },
            "original_operation": "stage-1-relay",
        },
    )
    planned_relay = plan_participant_post(**repo_a_relay)
    assert planned_relay["status"] == "intent"
    assert planned_relay["operation"]["arguments"]["kind"] == "relay_request"
    assert planned_relay["operation"]["arguments"]["to"] == "repo-b:EPIC-202"

    for body_file, resolved_path in (
        ("../repo-b/secret.md", "/repos/repo-b/secret.md"),
        ("/repos/repo-b/secret.md", "/repos/repo-b/secret.md"),
        (f"{INITIATIVE_DIRWS}/plan.md", f"{INITIATIVE_DIRWS}/plan.md"),
    ):
        escape = deepcopy(repo_a_report)
        escape["request"]["bodyFile"] = body_file
        escape["request"]["source"]["path"] = body_file
        escape["request"]["source"]["resolved_path"] = resolved_path
        blocked = plan_participant_post(**escape)
        assert (blocked["status"], blocked["reason"], blocked["operation"]) == (
            "blocked",
            "source-outside-workspace",
            None,
        )

    escape_b = deepcopy(repo_b_question)
    escape_b["request"]["bodyFile"] = "../repo-a/secret.md"
    escape_b["request"]["source"]["path"] = "../repo-a/secret.md"
    escape_b["request"]["source"]["resolved_path"] = "/repos/repo-a/secret.md"
    assert plan_participant_post(**escape_b)["reason"] == "source-outside-workspace"

    unnormalized = deepcopy(repo_a_report)
    unnormalized["request"]["source"]["resolved_path"] = "/repos/repo-a/../repo-b/x.md"
    with pytest.raises(ValueError, match="resolved path"):
        plan_participant_post(**unnormalized)

    if transport == "mcp":
        native_rejected = post_observation(
            repo_a_report,
            planned_report,
            native_refusal(planned_report["operation"], "SOURCE_OUTSIDE_WORKSPACE"),
        )
        assert (
            native_rejected["status"],
            native_rejected["reason"],
            native_rejected["pending"],
        ) == ("blocked", "source-outside-workspace", None)
        assert native_rejected["channel"] == state["channel"]


def test_level1_initiative_and_level2_squad_channels_fail_closed_on_cross_correlation(
    channel_io_guard,
):
    _, l1_state = _open_initiative_channel()
    l1_claim = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-a",
        runtime_session="rt-l1-a",
        location="pane-l1-a",
        occupant="occ-l1-a",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    _, l1_state = _bind_initiative_participant(
        l1_state, l1_claim, "repo-a:EPIC-101", ref="l1-bind-a"
    )
    l1_reservation = _initiative_reservation(
        l1_claim["observation"],
        display_role="Epic Coordinator",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )

    l2_invocation = {
        "id": "repo-a-epic-101-squad-invocation",
        "contract": "channel",
        "history": "never-created",
        "disposition": "active",
    }
    l2_admission = {
        **COMMANDER_ADMISSION,
        "actor": "epic-co-a-actor",
        "cwd": "/repos/repo-a",
    }
    l2_create = plan(
        "ensure",
        state={"invocation": l2_invocation, "channel": None, "pending": None},
        admission=l2_admission,
        ref="l2-create",
        route="herdr",
        due=True,
        main="Epic-CO-A",
        continuity="current",
    )
    l2_state = observe(
        l2_create,
        response(
            l2_create["operation"],
            {
                "channel": native_channel(l2_create, channel_id=OTHER_ID),
                "existing": False,
            },
        ),
    )
    l2_claim = _initiative_claim(
        "Task Operator",
        public_handle="task-op-1",
        runtime_session="rt-l2-to1",
        location="pane-l2-to1",
        occupant="occ-l2-to1",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    l2_bind = plan(
        "bind",
        state=l2_state,
        admission=l2_admission,
        ref="l2-bind-to1",
        **bind_request(l2_claim, handle="to-task-1"),
    )
    l2_state = observe(
        l2_bind,
        response(
            l2_bind["operation"], {"participant": participant("to-task-1", "worker")}
        ),
    )
    l2_reservation = _initiative_reservation(
        l2_claim["observation"],
        display_role="Task Operator",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )

    assert l1_state["channel"]["id"] != l2_state["channel"]["id"]
    assert l1_state["channel"]["name"] != l2_state["channel"]["name"]
    assert l1_state["channel"]["invocation_id"] != l2_state["channel"]["invocation_id"]

    assert correlate_sender(
        channel=l1_state["channel"],
        reservation=l1_reservation,
        receipt={"channel_id": OTHER_ID, "from": "repo-a:EPIC-101", "seq": 1},
    ) == {"status": "stale", "reason": "channel-mismatch"}
    assert correlate_sender(
        channel=l2_state["channel"],
        reservation=l2_reservation,
        receipt={"channel_id": CHANNEL_ID, "from": "to-task-1", "seq": 1},
    ) == {"status": "stale", "reason": "channel-mismatch"}

    l1_row = upstream_message("l1 report\n", **{"from": "repo-a:EPIC-101"})
    l2_row = upstream_message("l2 report\n", **{"from": "to-task-1"})
    l1_read = plan(
        "messages", state=l1_state, admission=COMMANDER_ADMISSION, ref="l1-read"
    )
    l2_read = plan("messages", state=l2_state, admission=l2_admission, ref="l2-read")
    l1_obs = response(l1_read["operation"], {"items": [l1_row]})
    l2_obs = response(l2_read["operation"], {"items": [l2_row]})

    l1_assign_ev = {
        **upstream_pin(l1_state["channel"], l1_row),
        "assignment": l1_reservation["assignment"],
        "operation_ref": l1_reservation["request"]["reference"],
        "evidence": "l1 assignment",
    }
    l2_assign_ev = {
        **upstream_pin(l2_state["channel"], l2_row),
        "assignment": l2_reservation["assignment"],
        "operation_ref": l2_reservation["request"]["reference"],
        "evidence": "l2 assignment",
    }

    with channel_io_guard():
        assert (
            inspect_upstream(
                channel=l1_state["channel"],
                reservation=l1_reservation,
                messages_observation=l1_obs,
                seq=17,
                body_readback=upstream_readback(l1_state["channel"], l1_row),
                assignment_evidence=l1_assign_ev,
            )["status"]
            == "matched"
        )
        assert (
            inspect_upstream(
                channel=l2_state["channel"],
                reservation=l2_reservation,
                messages_observation=l2_obs,
                seq=17,
                body_readback=upstream_readback(l2_state["channel"], l2_row),
                assignment_evidence=l2_assign_ev,
            )["status"]
            == "matched"
        )

        l2_against_l1 = inspect_upstream(
            channel=l1_state["channel"],
            reservation=l1_reservation,
            messages_observation=l2_obs,
            seq=17,
            body_readback=upstream_readback(l1_state["channel"], l1_row),
            assignment_evidence=l1_assign_ev,
        )
        assert (l2_against_l1["status"], l2_against_l1["reason"]) == (
            "stale",
            "channel-mismatch",
        )

        l1_against_l2 = inspect_upstream(
            channel=l2_state["channel"],
            reservation=l2_reservation,
            messages_observation=l1_obs,
            seq=17,
            body_readback=upstream_readback(l2_state["channel"], l2_row),
            assignment_evidence=l2_assign_ev,
        )
        assert (l1_against_l2["status"], l1_against_l2["reason"]) == (
            "stale",
            "channel-mismatch",
        )

        same_uuid_wrong_invocation = deepcopy(l1_obs)
        same_uuid_wrong_invocation["operation"]["invocation_id"] = l2_invocation["id"]
        mismatch_inv = inspect_upstream(
            channel=l1_state["channel"],
            reservation=l1_reservation,
            messages_observation=same_uuid_wrong_invocation,
            seq=17,
            body_readback=upstream_readback(l1_state["channel"], l1_row),
            assignment_evidence=l1_assign_ev,
        )
        assert (mismatch_inv["status"], mismatch_inv["reason"]) == (
            "held",
            "message-readback-unverified",
        )

    cross_scope = plan(
        "messages",
        state={
            "invocation": l1_state["invocation"],
            "channel": l2_state["channel"],
            "pending": None,
        },
        admission=COMMANDER_ADMISSION,
        ref="cross-scope",
    )
    assert (cross_scope["status"], cross_scope["reason"]) == (
        "blocked",
        "identity-mismatch",
    )


def test_commander_ack_before_worker_post_recovery_and_duplicate_ack_idempotency(
    channel_io_guard,
):
    _, state = _open_initiative_channel()
    claim_a = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-a",
        runtime_session="rt-a",
        location="pane-a",
        occupant="occ-a",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    _, state = _bind_initiative_participant(
        state, claim_a, "repo-a:EPIC-101", ref="bind-a"
    )
    reservation = _initiative_reservation(
        claim_a["observation"],
        display_role="Epic Coordinator",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )

    worker_inputs = _participant_payload(
        state,
        handle="repo-a:EPIC-101",
        instance=claim_a["observation"],
        actor="epic-co-a-actor",
        cwd="/repos/repo-a",
        request={
            "action": "post",
            "ref": "worker-post-1",
            "from": "repo-a:EPIC-101",
            "kind": "report",
            "body": "epic-101 completed\n",
            "original_operation": reservation["request"]["reference"],
        },
    )
    post_intent = plan_participant_post(**worker_inputs)
    post_op = post_intent["operation"]
    unknown_post = post_observation(
        worker_inputs, post_intent, response(post_op, outcome="unknown", envelope=None)
    )
    assert unknown_post["status"] == "recover-original"
    assert unknown_post["pending"] == {
        "kind": "sorage-participant-post",
        "operation": post_op,
    }

    blind_resend = plan_participant_post(
        **{**worker_inputs, "pending": unknown_post["pending"]}
    )
    assert (blind_resend["status"], blind_resend["operation"]) == (
        "recover-original",
        None,
    )

    unhandled_row = upstream_message(
        "epic-101 completed\n", **{"from": "repo-a:EPIC-101"}
    )
    cmd_read = plan(
        "messages", state=state, admission=COMMANDER_ADMISSION, ref="cmd-read-1"
    )
    cmd_page = response(cmd_read["operation"], {"items": [unhandled_row]})
    pin = upstream_pin(state["channel"], unhandled_row)
    ack_payload = {
        "decision": upstream_decision(
            reservation, state["channel"], unhandled_row, "final-result"
        ),
        "messages_observation": cmd_page,
        "body_readback": upstream_readback(state["channel"], unhandled_row),
        "assignment_evidence": {
            **pin,
            "assignment": reservation["assignment"],
            "operation_ref": reservation["request"]["reference"],
            "evidence": "observed original assignment",
        },
        "intake_evidence": {
            **pin,
            "status": "intaken",
            "operation_ref": reservation["request"]["reference"],
            "evidence": "verified final intake",
        },
    }
    first_ack = plan(
        "ack",
        state=state,
        admission=COMMANDER_ADMISSION,
        ref="cmd-ack-1",
        items=[ack_payload],
        note="commander-first-ack",
    )
    first_ack_done = observe(
        first_ack,
        response(
            first_ack["operation"],
            {"handled": [17], "alreadyHandled": [], "note": "commander-first-ack"},
        ),
    )
    assert (first_ack_done["status"], first_ack_done["pending"]) == (
        "acknowledged",
        None,
    )

    for bad_readback in (
        {
            "action": "readback",
            "ref": "bad-sender-filter",
            "from": "repo-a:EPIC-101",
            "recovery": {"original_ref": post_op["ref"]},
        },
        {
            "action": "readback",
            "ref": "bad-all-false",
            "all": False,
            "recovery": {"original_ref": post_op["ref"]},
        },
    ):
        rejected = plan_participant_post(
            **{
                **worker_inputs,
                "pending": unknown_post["pending"],
                "request": bad_readback,
            }
        )
        assert (rejected["status"], rejected["reason"], rejected["operation"]) == (
            "recover-original",
            "readback-request-mismatch",
            None,
        )

    worker_readback = plan_participant_post(
        **{
            **worker_inputs,
            "pending": unknown_post["pending"],
            "request": {
                "action": "readback",
                "ref": "worker-readback-all",
                "recovery": {"original_ref": post_op["ref"]},
            },
        }
    )
    assert worker_readback["status"] == "intent"
    assert worker_readback["operation"]["arguments"] == {
        "channel": CHANNEL_ID,
        "all": True,
        "cwd": "/repos/repo-a",
    }
    assert "from" not in worker_readback["operation"]["arguments"]

    acked_row = {
        **unhandled_row,
        "handled": True,
        "handleNote": "commander-first-ack",
    }
    readback_obs = response(
        post_op,
        basis="same-channel-readback",
        outcome="unknown",
        envelope=None,
        readback={
            "original_ref": post_op["ref"],
            "pages": [response(worker_readback["operation"], {"items": [acked_row]})],
        },
        body_readback=upstream_readback(state["channel"], acked_row),
        post_provenance={
            **{
                key: post_op[key]
                for key in ("invocation_id", "installation", "actor", "cwd")
            },
            "original_ref": post_op["ref"],
            "channel_id": CHANNEL_ID,
            "from": "repo-a:EPIC-101",
            "seq": 17,
            "evidence": "recovered post already ACKed by Commander",
        },
    )
    with channel_io_guard():
        recovered_post = post_observation(worker_inputs, post_intent, readback_obs)
    assert (
        recovered_post["status"],
        recovered_post["reason"],
        recovered_post["pending"],
    ) == ("posted", "post-observed", None)
    assert recovered_post["receipt"] == {
        "channel_id": CHANNEL_ID,
        "from": "repo-a:EPIC-101",
        "seq": 17,
    }

    duplicate_ack = plan(
        "ack",
        state=first_ack_done,
        admission=COMMANDER_ADMISSION,
        ref="cmd-ack-2",
        items=[ack_payload],
        note="duplicate-retry-note",
    )
    dup_data = {
        "handled": [],
        "alreadyHandled": [17],
        "note": "duplicate-retry-note",
    }
    assert (
        observe(duplicate_ack, response(duplicate_ack["operation"], dup_data))["status"]
        == "recover-original"
    )
    first_proof = [
        {
            "decision": ack_payload["decision"],
            "evidence": "first commander ack",
            "note": "commander-first-ack",
        }
    ]
    dup_done = observe(
        duplicate_ack,
        response(duplicate_ack["operation"], dup_data, first_handling=first_proof),
    )
    assert (dup_done["status"], dup_done["reason"], dup_done["pending"]) == (
        "acknowledged",
        "ack-observed",
        None,
    )

    unknown_dup = observe(
        duplicate_ack,
        response(duplicate_ack["operation"], outcome="unknown", envelope=None),
    )
    cmd_ack_read = plan(
        "messages",
        state=unknown_dup,
        admission=COMMANDER_ADMISSION,
        ref="cmd-ack-readback",
        recovery={"original_ref": duplicate_ack["operation"]["ref"]},
    )
    assert cmd_ack_read["operation"]["arguments"] == {
        "channel": CHANNEL_ID,
        "all": True,
        "cwd": INITIATIVE_DIRWS,
    }
    preserved_note_readback = response(
        duplicate_ack["operation"],
        basis="same-channel-readback",
        outcome="unknown",
        envelope=None,
        first_handling=first_proof,
        readback={
            "original_ref": duplicate_ack["operation"]["ref"],
            "pages": [response(cmd_ack_read["operation"], {"items": [acked_row]})],
        },
    )
    assert (
        observe(unknown_dup, preserved_note_readback)["status"],
        observe(unknown_dup, preserved_note_readback)["pending"],
    ) == ("acknowledged", None)

    mutated_note_readback = deepcopy(preserved_note_readback)
    mutated_note_readback["readback"]["pages"][0]["envelope"]["data"]["items"][0][
        "handleNote"
    ] = "duplicate-retry-note"
    assert (
        observe(unknown_dup, mutated_note_readback)["pending"] == unknown_dup["pending"]
    )


def test_stage_participant_retired_settlement_and_fresh_handle_reentry_bounds():
    _, state = _open_initiative_channel()
    stage1_claim = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-a-s1",
        runtime_session="rt-a-s1",
        location="pane-a-s1",
        occupant="occ-a-s1",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    _, state = _bind_initiative_participant(
        state, stage1_claim, "repo-a:EPIC-101", ref="bind-s1"
    )

    settlement = {
        "invocation_id": INITIATIVE_INVOCATION["id"],
        "channel_id": CHANNEL_ID,
        "handle": "repo-a:EPIC-101",
        "runtime": state["channel"]["participants"]["repo-a:EPIC-101"]["runtime"],
        "evidence": ["stage-1 epic settled"],
        "intake_settled": True,
        "execution_settled": True,
        "descendants_settled": True,
        "outputs_settled": True,
        "communication_settled": True,
    }
    incomplete = {
        "handle": "repo-a:EPIC-101",
        "cause": "stage-participant-retired",
        "settlement": {**settlement, "communication_settled": False},
    }
    assert (
        plan("retire", state=state, admission=COMMANDER_ADMISSION, **incomplete)[
            "reason"
        ]
        == "settlement-unverified"
    )

    retire_intent = plan(
        "retire",
        state=state,
        admission=COMMANDER_ADMISSION,
        ref="retire-s1",
        handle="repo-a:EPIC-101",
        cause="stage-participant-retired",
        settlement=settlement,
    )
    assert retire_intent["status"] == "intent"
    assert retire_intent["operation"]["tool"] == "channel_remove"
    assert retire_intent["operation"]["arguments"] == {
        "channel": CHANNEL_ID,
        "handle": "repo-a:EPIC-101",
        "cwd": INITIATIVE_DIRWS,
    }
    retired = observe(
        retire_intent,
        response(
            retire_intent["operation"],
            {"participant": participant("repo-a:EPIC-101", "worker", removed=True)},
        ),
    )
    assert (retired["status"], retired["reason"], retired["pending"]) == (
        "ready",
        "participant-removed",
        None,
    )
    assert retired["channel"]["participants"]["repo-a:EPIC-101"]["status"] == "removed"

    stage3_claim = _initiative_claim(
        "Epic Coordinator",
        public_handle="epic-co-a-s3",
        runtime_session="rt-a-s3",
        location="pane-a-s3",
        occupant="occ-a-s3",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    reused_handle = plan(
        "bind",
        state=retired,
        admission=COMMANDER_ADMISSION,
        ref="rebind-old-handle",
        **bind_request(stage3_claim, handle="repo-a:EPIC-101"),
    )
    assert (
        reused_handle["status"],
        reused_handle["reason"],
        reused_handle["operation"],
    ) == ("held", "participant-conflict", None)

    for too_long in ("repo-a:EPIC-101#" + "2" * 49, "🐬" * 65):
        with pytest.raises(ValueError, match="Sorage participant handle"):
            plan(
                "bind",
                state=retired,
                admission=COMMANDER_ADMISSION,
                ref="rebind-too-long",
                **bind_request(stage3_claim, handle=too_long),
            )

    for at_bound in ("repo-a:EPIC-101#" + "2" * 48, "🐬" * 64):
        assert len(at_bound) == 64
        assert len(at_bound.encode("utf-8")) <= 256
        bounded_intent = plan(
            "bind",
            state=retired,
            admission=COMMANDER_ADMISSION,
            ref="rebind-at-bound",
            **bind_request(stage3_claim, handle=at_bound),
        )
        assert bounded_intent["status"] == "intent"
        assert bounded_intent["operation"]["arguments"]["handle"] == at_bound

    reentry_intent, reentry_state = _bind_initiative_participant(
        retired, stage3_claim, "repo-a:EPIC-101#2", ref="rebind-s3"
    )
    assert reentry_intent["operation"]["tool"] == "channel_add"
    assert reentry_intent["operation"]["arguments"]["handle"] == "repo-a:EPIC-101#2"
    assert reentry_intent["operation"]["arguments"]["role"] == "worker"
    assert (
        reentry_state["channel"]["participants"]["repo-a:EPIC-101"]["status"]
        == "removed"
    )
    assert (
        reentry_state["channel"]["participants"]["repo-a:EPIC-101#2"]["status"]
        == "active"
    )
    stage3_reservation = _initiative_reservation(
        stage3_claim["observation"],
        display_role="Epic Coordinator",
        repository="/repos/repo-a",
        epic="EPIC-101",
    )
    assert correlate_sender(
        channel=reentry_state["channel"],
        reservation=stage3_reservation,
        receipt={"channel_id": CHANNEL_ID, "from": "repo-a:EPIC-101", "seq": 1},
    ) == {"status": "stale", "reason": "sender-unavailable"}
    assert correlate_sender(
        channel=reentry_state["channel"],
        reservation=stage3_reservation,
        receipt={"channel_id": CHANNEL_ID, "from": "repo-a:EPIC-101#2", "seq": 2},
    ) == {"status": "matched", "reason": "same-participant"}
