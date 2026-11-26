"""Exact installed Squad package admission and pre-approval evidence."""

import copy
import sys
from pathlib import Path
from unittest.mock import Mock, call

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))
import adaptive_admission as admission
from adaptive_bundles import BundleError

ROUTES = ("not-required", "mulgae", "herdr", "subagent-review", "waived")


@pytest.fixture
def package_inspection(tmp_path):
    def inspect(family, route, *, owner="epic-squad", caller="epic-squad"):
        locator = f"adaptive/reusable/{owner}-{family}.yaml"
        record = admission.installed_package(locator)
        native = record["binding"]["procedure"]
        client = Mock()
        client.preview.return_value = {
            f"procedure_{field}": native[field] for field in ("id", "version", "digest")
        }
        client.preview.return_value["admissible"] = True
        return admission.selected_source(
            tmp_path,
            None,
            roots=["definitions"],
            entrypoint=caller,
            route=route,
            client=client,
            runtime_ready=True,
            graph=True,
            package_locator=locator,
        )

    return inspect


@pytest.mark.parametrize("family", ["goal", "validation"])
@pytest.mark.parametrize("route", ROUTES)
def test_exact_squad_package_admits_selected_route(package_inspection, family, route):
    result = package_inspection(family, route)
    assert result["status"] == "ready"
    assert result["qualification_status"] == "qualified-known"
    proof = result["structural"]
    assert proof["status"] == "compatible", proof["issues"]
    assert proof["basis"]["native"]["id"] == f"aquarium-epic-squad-{family}"
    assert proof["basis"]["review_route"] == route


@pytest.mark.parametrize("family", ["goal", "validation"])
@pytest.mark.parametrize(
    "owner,caller", [("epic-squad", "epic-handler"), ("epic-handler", "epic-squad")]
)
def test_exact_package_owner_does_not_cross_locator(
    package_inspection, family, owner, caller
):
    with pytest.raises(BundleError) as caught:
        package_inspection(family, "herdr", owner=owner, caller=caller)
    assert caught.value.code == "incompatible"


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_handler_package_cannot_omit_technical_review(package_inspection, family):
    with pytest.raises(BundleError) as caught:
        package_inspection(
            family, "not-required", owner="epic-handler", caller="epic-handler"
        )
    assert caught.value.code == "route-unavailable"


@pytest.fixture
def planning_inspections(package_inspection):
    return [
        package_inspection(family, "not-required") for family in ("goal", "validation")
    ]


def test_both_exact_package_proofs_support_planning(planning_inspections):
    goal, validation = planning_inspections
    basis = admission.squad_planning_basis(goal, validation, "not-required")
    assert basis == {
        family: result["structural"]["basis"]
        for family, result in zip(("goal", "validation"), planning_inspections)
    }


@pytest.mark.parametrize(
    "fault", ["missing", "failed", "route", "graph", "binding", "native"]
)
def test_planning_holds_on_unestablished_or_foreign_proof(planning_inspections, fault):
    goal, validation = copy.deepcopy(planning_inspections)
    if fault == "missing":
        del goal["structural"]
    elif fault == "failed":
        goal["structural"]["status"] = "incompatible"
    elif fault == "route":
        goal["structural"]["basis"]["review_route"] = "herdr"
    elif fault == "graph":
        goal["graph"]["entry"] = "different"
    elif fault == "binding":
        goal["graph"]["provenance"]["binding"]["sha256"] = "different"
    else:
        goal["structural"]["basis"]["native"] = validation["structural"]["basis"][
            "native"
        ]
    with pytest.raises(BundleError) as caught:
        admission.squad_planning_basis(goal, validation, "not-required")
    assert caught.value.code == (
        "not-established" if fault in {"missing", "failed"} else "source-drift"
    )


@pytest.mark.parametrize("route", ["blocked", "prior-applies"])
@pytest.mark.parametrize("owner", ["epic-handler", "epic-squad"])
def test_review_basis_states_are_not_selected_provider_routes(
    package_inspection, route, owner
):
    with pytest.raises(BundleError) as caught:
        package_inspection("validation", route, owner=owner, caller=owner)
    assert caught.value.code == "route-unavailable"


@pytest.mark.parametrize(
    "field",
    [
        "source_sha256",
        "binding_sha256",
        "bundle_id",
        "native",
        "id",
        "version",
        "digest",
        "review_route",
    ],
)
@pytest.mark.parametrize("missing", [False, True])
def test_squad_planning_basis_rejects_empty_identity_on_both_sides(
    planning_inspections, field, missing
):
    goal, validation = copy.deepcopy(planning_inspections)
    basis = goal["structural"]["basis"]
    provenance = goal["graph"]["provenance"]
    if field in {"id", "version", "digest"}:
        provenance["native"] = dict(provenance["native"])
        primary, other = basis["native"], provenance["native"]
        other_key = field
    elif field in {"source_sha256", "binding_sha256"}:
        primary, other = basis, provenance[field.removesuffix("_sha256")]
        other_key = "sha256"
    elif field == "bundle_id":
        primary, other, other_key = basis, provenance["binding"], field
    elif field == "review_route":
        primary, other, other_key = basis, basis["context"]["review"], "route"
    else:
        primary, other, other_key = basis, provenance, field
    if missing:
        del primary[field], other[other_key]
    else:
        primary[field] = other[other_key] = None
    route = None if field == "review_route" else "not-required"
    with pytest.raises(BundleError):
        admission.squad_planning_basis(goal, validation, route)


@pytest.mark.parametrize("with_observation", [False, True])
@pytest.mark.parametrize(
    "readback",
    [
        "lookup-missing",
        "different-session",
        "different-receipt-digest",
        "different-observed-digest",
        "receipt-mode-mismatch",
        "matching",
    ],
)
def test_squad_p08_pbegin_task_preserves_mixed_start_continuation(
    readback, with_observation
):
    from adaptive_bundles import sha256
    from adaptive_definitions import canonical_json
    from test_adaptive_channel_unit import observe, opened, plan, response

    binding = admission.installed_package("adaptive/reusable/epic-squad-goal.yaml")[
        "binding"
    ]
    native = {key: binding["procedure"][key] for key in ("id", "version", "digest")}
    workspace, session, key = "worktree", "prepared-id", "original-start-key"
    foreign_digest = sha256(b"foreign procedure")
    request = {
        "command": "session.start",
        "protocol_major": 1,
        "workspace_id": workspace,
        "preconditions": {
            "expected_procedure_digest": native["digest"],
            "procedure_digest": native["digest"],
        },
        "payload": {
            "source": {"procedure": "approved/procedure.yaml"},
            "task_title": "Approved Task",
        },
    }
    if with_observation:
        request["return_observation"] = True
    original = {
        "idempotency_key": key,
        "request_digest": sha256(canonical_json(request)),
        "canonical_identity": request,
    }
    channel = opened()
    intent = plan("show", state=channel, ref="original-channel-readback")
    pending = observe(intent, response(intent["operation"], outcome="unknown"))[
        "pending"
    ]
    assert pending is not None
    checkpoint = {
        "native": {
            "squad_channel": {
                "invocation": channel["invocation"],
                "channel": channel["channel"],
            },
            "squad_channel_pending": pending,
        },
        "procedure": None,
        "pending_operations": [original],
    }
    before = copy.deepcopy(checkpoint)
    receipt = {
        "schema": "podway.output/v4",
        "command": "session.start",
        "workspace": {"uuid": workspace},
        "result": {
            "schema": "podway.session-start-result/v4",
            "session_state": "prepared",
            "session_id": session,
            "revision": 0,
            "goal_defined": False,
            "procedure_digest": foreign_digest
            if readback == "different-receipt-digest"
            else native["digest"],
        },
    }
    lookup = {
        "found": readback != "lookup-missing",
        "idempotency_key": key,
        "outcome": {"request_digest": original["request_digest"], "response": receipt},
    }
    observation = {
        "schema": "podway.output/v4",
        "command": "session.observe",
        "workspace": {"uuid": workspace},
        "result": {
            "schema": "podway.observation-result/v6",
            "status": {
                "procedure": {
                    **native,
                    "digest": foreign_digest
                    if readback == "different-observed-digest"
                    else native["digest"],
                },
                "session": {
                    "id": "other-session"
                    if readback == "different-session"
                    else session,
                    "revision": 0,
                    "lifecycle": "prepared",
                },
                "current": None,
                "goal_revision": None,
            },
        },
    }
    wrapped_receipt = with_observation != (readback == "receipt-mode-mismatch")
    if wrapped_receipt:
        # The historical successor matches even when the fresh readback drifts.
        successor = copy.deepcopy(observation["result"])
        successor["status"]["procedure"] = native
        successor["status"]["session"]["id"] = session
        receipt["workspace"]["latest_workspace_sequence"] = 1
        receipt["result"] = {
            "schema": "podway.mutation-observation-result/v1",
            "workspace_sequence": 1,
            "mutation_result": receipt["result"],
            "observation": successor,
        }
    client = Mock()
    client.read.side_effect = [lookup, observation]

    result = admission.recover_squad_start(client, binding, checkpoint, original)

    assert checkpoint == before
    assert result["checkpoint"]["native"] == checkpoint["native"]
    if readback == "matching":
        assert result["status"] == "begin-due"
        assert result["checkpoint"]["procedure"] == {"session": session, **native}
        assert result["checkpoint"]["pending_operations"] == []
        assert result["start"] == {
            "request": original,
            "receipt": receipt,
            "observation": observation,
        }
    else:
        assert result == {"status": "hold-start", "checkpoint": before}
    calls = [
        call(
            [
                "outcome",
                "lookup",
                "--idempotency-key",
                key,
                "--if-workspace-uuid",
                workspace,
            ],
            "outcome.lookup",
            {"podway.outcome-lookup-result/v1"},
        )
    ]
    if readback not in {
        "lookup-missing",
        "different-receipt-digest",
        "receipt-mode-mismatch",
    }:
        calls.append(
            call(
                ["observe"],
                "session.observe",
                {"podway.observation-result/v6"},
                include_envelope=True,
            )
        )
    assert client.read.call_args_list == calls
