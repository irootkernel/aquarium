"""Channel lifecycle tests use captured shapes without Sorage or Herdr calls."""

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_channel import correlate_sender, observe_channel, plan_channel
from adaptive_roles import correlate_role_instance, reserve
from test_adaptive_roles_unit import (
    HERDR,
    assignment,
    brief_for,
    observations,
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
    return {
        "adapter": "herdr-tui",
        "public_handle": actor["public_handle"],
        "runtime_session": actor["runtime_session"],
        "address": {key: actor[key] for key in ("herdr_session", "pane", "occupant")},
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


@pytest.mark.parametrize("field", ["pane", "occupant"])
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
    channel["participants"]["worker-1"]["runtime"]["adapter"] = "herdr-core"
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
        ("CHN_TOO_LARGE", 65),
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
            {"status": "available", "version": "0.1.4"},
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
        {"limit": 201},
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
