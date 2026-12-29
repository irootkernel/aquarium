"""Separate Herdr transport identities and support wrapper profiles."""

import sys
from copy import deepcopy
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_channel import (
    observe_participant_post,
    plan_participant_post,
    scoped_reservation_surface,
)
from adaptive_roles import (
    _actor_identity,
    _channel_intake,
    reserve,
    scoped_role_reservation,
)
from test_adaptive_channel_unit import (
    ADMISSION,
    OTHER_ID,
    native_refusal,
    observe,
    outstanding,
    plan,
    response,
)
from test_adaptive_roles_unit import (
    channel_role_case,
    intake,
    original_channel_report,
    wrapper_assignment,
)


@pytest.mark.parametrize("adapter", ["herdr-core"])
def test_same_transport_can_carry_only_an_explicit_so_profile(adapter):
    reservation = {
        "instance": {"route": "herdr", "adapter": adapter},
        "assignment": {"target": {"role_execution": {"cli": "codex"}}},
    }
    assert scoped_reservation_surface(reservation) == adapter
    reservation["assignment"]["target"]["role_execution"]["cli"] = "herdr-zcode"
    assert scoped_reservation_surface(reservation) == "herdr-zcode"
    reservation["instance"]["route"] = "native"
    assert scoped_reservation_surface(reservation) is None


def test_wrong_herdr_address_family_is_not_projected():
    for instance in (
        {"route": "herdr", "adapter": "herdr-core", "pane": "wrong"},
        {"route": "herdr", "adapter": "herdr-tui"},
        {"route": "herdr"},
    ):
        assert scoped_reservation_surface({"instance": instance}) is None


@pytest.mark.parametrize(
    "adapter, support, nonfactual",
    [
        ("herdr-core", False, False),
        ("herdr-core", True, False),
        ("herdr-core", True, True),
    ],
)
def test_original_scoped_channel_report_requires_uuid_sequence_body_and_ack(
    adapter, support, nonfactual
):
    state, case = channel_role_case(adapter=adapter)
    reservation = reserve(**case)["reservation"]
    previous = reservation["request"]
    if support:
        approved = wrapper_assignment()
        assignment = deepcopy(reservation["assignment"])
        assignment["work"].update(approved["work"])
        assignment["target"].update(approved["target"])
        assignment["authority"]["effects"] = []
        reservation["assignment"] = assignment
        reservation["instance"]["settings"] = {
            "profile_status": "matched",
            "observed": assignment["target"]["role_execution"]["requested"],
        }
    else:
        assignment = reservation["assignment"]
    actor = _actor_identity(reservation["instance"])
    attempt = {
        "node": assignment["checkpoint"],
        "attempt": previous["fences"]["attempt_id"],
    }
    frame = {"repository": assignment["work"]["repository"], "attempt": attempt}
    reservation["scoped_frame"] = frame
    issued = {
        "assignment": assignment,
        "actor": actor,
        "frame": frame,
        "operation": previous["reference"],
    }
    request = {**previous, "bytes": canonical_json(issued).decode()}
    reservation["request"] = request
    if not support:
        for claim in (
            {"instance": reservation["instance"] | {"cli": "herdr-zcode"}},
            {"profile": {"cli": "herdr-zcode"}},
            {"surface": "herdr-zcode"},
        ):
            with pytest.raises(BundleError, match="approved Support Operator"):
                scoped_role_reservation(reservation | claim, completed=False)
    body = canonical_json(
        {
            "issued": issued,
            "results": [
                {"fact": "Observed exit status", "evidence": ["retained readback"]}
            ],
            "changed_artifacts": [],
        }
        | ({"verdict": "pass"} if nonfactual else {})
    ).decode()
    original = {
        "body": body,
        "status": "complete",
        "media_type": "application/json",
        "instance": actor,
        "request": request,
        "receipt": {
            "reference": request["reference"],
            "body_sha256": sha256(body.encode()),
        },
    }
    reservation["original"] = original_channel_report(state, reservation, original)
    native = {
        "node": {"graph_node_id": attempt["node"]},
        "attempt": {"attempt_id": attempt["attempt"]},
    }
    captured, reason = _channel_intake(
        reservation, reservation["original"], assignment, native, request
    )
    assert captured, reason
    intake = {
        "status": "intaken",
        **{key: captured[key] for key in ("channel_id", "from", "seq", "sha256")},
        "operation_ref": request["reference"],
        "evidence": captured["decision"]["evidence"],
    }
    channel_observation = reservation["original"]["channel_observation"]
    ack = plan(
        "ack", state=state, items=[{**channel_observation, "intake_evidence": intake}]
    )
    assert ack["status"] == "intent", ack
    handling = {
        "channel": state["channel"],
        "operation": ack["operation"],
        "decision": captured["decision"],
        "observation": response(
            ack["operation"],
            {"handled": [captured["seq"]], "alreadyHandled": [], "note": None},
        ),
    }
    reservation["settlement"] = {
        "instance": actor,
        "request": request,
        "operation": {"reference": request["reference"], "settled": True},
        "basis": "current-observation",
        "ready": True,
        "outputs": [],
        "modifying_descendants": [],
        "channel_handling": handling,
    }
    if nonfactual:
        with pytest.raises(BundleError, match="Support Operator"):
            scoped_role_reservation(reservation, completed=True)
        return
    assert scoped_role_reservation(reservation, completed=True)[
        "report_digest"
    ] == sha256(body.encode())
    for change in ("uuid", "sequence", "pending", "upstream-conflict"):
        stale = deepcopy(reservation)
        if change == "uuid":
            stale["original"]["channel_observation"]["channel"]["id"] = OTHER_ID
        elif change == "sequence":
            stale["original"]["channel_observation"]["seq"] += 1
        elif change == "pending":
            stale["settlement"]["channel_handling"]["observation"] = None
        else:
            stale["channel_intake"] = captured | {"body": "foreign result"}
        with pytest.raises(BundleError, match="Channel"):
            scoped_role_reservation(stale, completed=True)


def _v3_participant_post_inputs(
    adapter, *, support=False, transport="cli", body_source="inline"
):
    state, case = channel_role_case(adapter=adapter)
    reservation = reserve(**case)["reservation"]
    if support:
        approved = wrapper_assignment()
        assignment = deepcopy(reservation["assignment"])
        assignment["work"].update(approved["work"])
        assignment["target"].update(approved["target"])
        assignment["authority"]["effects"] = []
        reservation["assignment"] = assignment
    expected_surface = "herdr-zcode" if support else adapter
    assert scoped_reservation_surface(reservation) == expected_surface
    participant = {
        "handle": "worker-1",
        "instance": reservation["instance"],
        "installation": state["channel"]["installation"],
        "actor": "worker-actor",
        "cwd": "/sender/workspace",
        "evidence": "observed worker workspace",
    }
    admission = {
        **ADMISSION,
        "installation": state["channel"]["installation"],
        "actor": "worker-actor",
        "cwd": "/sender/workspace",
        "mcp": {
            **ADMISSION["mcp"],
            "status": "available" if transport == "mcp" else "unavailable",
        },
    }
    request = {
        "action": "post",
        "ref": "participant-post-v3",
        "from": "worker-1",
        "kind": "report",
        "original_operation": reservation["request"]["reference"],
    }
    if body_source == "bodyFile":
        request.update(
            bodyFile="report.md",
            source={
                "path": "report.md",
                "cwd": "/sender/workspace",
                "resolved_cwd": "/sender/workspace",
                "resolved_path": "/sender/workspace/report.md",
                "body": "report\n",
                "evidence": "file readback",
            },
        )
    else:
        request["body"] = "report\n"
    return state, participant, admission, request


@pytest.mark.parametrize(
    ("adapter", "support"),
    [
        ("herdr-core", False),
        ("herdr-core", True),
    ],
)
@pytest.mark.parametrize("transport", ["cli", "mcp"])
@pytest.mark.parametrize("body_source", ["inline", "bodyFile"])
@pytest.mark.parametrize(
    ("code", "exit_code"),
    [
        ("CHN_INVALID_INPUT", 64),
    ],
)
def test_v3_participant_post_staging_refusals_settle_exact_call(
    adapter, support, transport, body_source, code, exit_code
):
    state, participant, admission, request = _v3_participant_post_inputs(
        adapter, support=support, transport=transport, body_source=body_source
    )
    post = plan_participant_post(
        invocation=state["invocation"],
        channel=state["channel"],
        participant=participant,
        pending=None,
        admission=admission,
        request=request,
    )
    assert post["status"] == "intent", post
    assert post["operation"]["transport"] == transport
    pending = {"kind": "sorage-participant-post", "operation": post["operation"]}
    original = native_refusal(
        post["operation"], code, exit_code=exit_code if transport == "cli" else None
    )
    refused = observe_participant_post(
        invocation=state["invocation"],
        channel=state["channel"],
        participant=participant,
        pending=pending,
        observation=original,
    )
    assert (refused["status"], refused["reason"], refused["pending"]) == (
        "blocked",
        "native-refused",
        None,
    )
    assert refused["native"] == original
    assert refused["channel"] == state["channel"]


@pytest.mark.parametrize("adapter", ["herdr-core"])
@pytest.mark.parametrize(
    ("code", "exit_code"),
    [
        ("CHN_INVALID_INPUT", 65),
        ("CHN_INVALID_INPUT", 1),
        ("CHN_TOO_LARGE", 65),
        ("CHN_TOO_LARGE", 64),
        ("CHN_TOO_LARGE", 1),
        ("MEMO_TOO_LARGE", 65),
    ],
)
def test_v3_participant_post_mismatched_staging_refusal_keeps_pending(
    adapter, code, exit_code
):
    state, participant, admission, request = _v3_participant_post_inputs(
        adapter, support=False, transport="cli"
    )
    post = plan_participant_post(
        invocation=state["invocation"],
        channel=state["channel"],
        participant=participant,
        pending=None,
        admission=admission,
        request=request,
    )
    assert post["status"] == "intent", post
    pending = {"kind": "sorage-participant-post", "operation": post["operation"]}
    original = native_refusal(post["operation"], code, exit_code=exit_code)
    unknown = observe_participant_post(
        invocation=state["invocation"],
        channel=state["channel"],
        participant=participant,
        pending=pending,
        observation=original,
    )
    assert (unknown["status"], unknown["reason"], unknown["pending"]) == (
        "recover-original",
        "outcome-unknown",
        pending,
    )
    assert unknown["native"] == original
    assert unknown["channel"] == state["channel"]


@pytest.mark.parametrize("adapter", ["herdr-core"])
@pytest.mark.parametrize("transport", ["cli", "mcp"])
def test_v3_coordinator_ack_refusals_handle_chn_invalid_input(adapter, transport):
    code, exit_code = "CHN_INVALID_INPUT", 64
    state, case = channel_role_case(adapter=adapter)
    reservation = reserve(**case)["reservation"]
    report = original_channel_report(state, reservation)
    intaken = intake(reservation, report)
    admission = {
        **ADMISSION,
        "mcp": {
            **ADMISSION["mcp"],
            "status": "available" if transport == "mcp" else "unavailable",
        },
    }
    ack = plan(
        "ack",
        state=state,
        admission=admission,
        items=[
            {
                **report["channel_observation"],
                "intake_evidence": intaken["intake_evidence"],
            }
        ],
    )
    assert ack["status"] == "intent", ack
    assert ack["operation"]["transport"] == transport
    original = native_refusal(
        ack["operation"], code, exit_code=exit_code if transport == "cli" else None
    )
    refused = observe(ack, original)
    assert (refused["status"], refused["reason"], refused["pending"]) == (
        "blocked",
        "native-refused",
        None,
    )
    assert refused["native"] == original
    assert refused["channel"] == state["channel"]
    if transport == "cli":
        mismatched = native_refusal(ack["operation"], code, exit_code=65)
        unknown = observe(ack, mismatched)
        assert (unknown["status"], unknown["reason"], unknown["pending"]) == (
            "recover-original",
            "outcome-unknown",
            outstanding(ack),
        )
        assert unknown["native"] == mismatched
    removed = native_refusal(
        ack["operation"], "CHN_TOO_LARGE", exit_code=65 if transport == "cli" else None
    )
    unknown_removed = observe(ack, removed)
    assert (
        unknown_removed["status"],
        unknown_removed["reason"],
        unknown_removed["pending"],
    ) == (
        "recover-original",
        "outcome-unknown",
        outstanding(ack),
    )
    assert unknown_removed["native"] == removed
