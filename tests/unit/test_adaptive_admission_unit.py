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
    from adaptive_definitions import BASE_V3, GROUP_V1, native_document, pair_key

    def inspect(family, route, *, owner="epic-squad", caller="epic-squad"):
        locator = f"adaptive/reusable/{owner}-{family}-v3.yaml"
        record = admission.installed_package(locator)
        base, group, binding = admission.read_pair_package(record)
        base_key, group_key = pair_key(binding)
        client = Mock(repository=tmp_path, generation=3)
        client.preview_pair.return_value = {
            "base_key": base_key,
            "group_key": group_key,
            "base": {
                "document": native_document(base, BASE_V3),
                "source_sha256": binding["base"]["source_sha256"],
                "preview": {},
            },
            "group": {
                "document": native_document(group, GROUP_V1),
                "source_sha256": binding["group"]["source_sha256"],
                "preview": {},
            },
        }
        return admission.selected_source(
            tmp_path,
            None,
            roots=["definitions"],
            entrypoint=caller,
            route=route,
            client=client,
            qualification={"assignment": {"authority": {"review": {"route": route}}}},
            graph=True,
            package_locator=locator,
        )

    return inspect


@pytest.mark.parametrize("family", ["goal", "validation"])
@pytest.mark.parametrize("route", ROUTES)
def test_exact_squad_package_admits_selected_route(package_inspection, family, route):
    result = package_inspection(family, route)
    assert result["status"] == "qualified-graph"
    assert result["structural"]["status"] == "compatible"
    assert result["base_key"][0] == f"aquarium-epic-squad-{family}-v3"
    assert result["group_key"][0] == f"aquarium-epic-squad-{family}-default-v3"

    assert result["review_route"] == {
        "route": route,
        "binding_check": "aquarium.shared.review-route-binding/v3",
    }


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_exact_handler_package_refuses_squad_only_review_route(
    package_inspection, family
):
    with pytest.raises(BundleError) as caught:
        package_inspection(
            family, "not-required", owner="epic-handler", caller="epic-handler"
        )
    assert caught.value.code == "route-unavailable"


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


@pytest.fixture
def planned_pair(tmp_path):
    from adaptive_bundles import sha256
    from adaptive_definitions import canonical_json, definition_id

    plan = "Exact Squad TASK-237 planning fixture"
    approval = {
        "source": "user",
        "decision": "approved",
        "plan": plan,
        "plan_sha256": sha256(plan.encode()),
        "plan_bytes": len(plan.encode()),
        "planning_basis": {},
    }
    binding = None
    for family in ("goal", "validation"):
        record = admission.installed_package(
            f"adaptive/reusable/epic-squad-{family}-v3.yaml"
        )
        base, group, binding = admission.read_pair_package(record)
        approval["planning_basis"][family] = {
            "family": family,
            "source_sha256": sha256(base),
            "group_source_sha256": sha256(group),
            "binding_sha256": sha256(canonical_json(binding)),
            "bundle_id": definition_id(binding),
            "native": {key: binding[key] for key in ("base", "group")},
            "review_route": "not-required",
        }
    assignment = {
        "target": {"plan": plan},
        "authority": {
            "review": {"route": "not-required"},
            "user_directions": [approval],
        },
    }
    return tmp_path, assignment, binding, approval


def test_both_exact_package_proofs_support_planning(planned_pair):
    from adaptive_squad import scoped_squad_planning_approval

    repository, assignment, binding, approval = planned_pair
    assert scoped_squad_planning_approval(repository, assignment, binding) == approval


@pytest.mark.parametrize(
    "fault", ["missing", "failed", "route", "group", "binding", "native"]
)
def test_planning_holds_on_unestablished_or_foreign_proof(planned_pair, fault):
    from adaptive_squad import scoped_squad_planning_approval

    repository, assignment, binding, approval = planned_pair
    goal = approval["planning_basis"]["goal"]
    if fault == "missing":
        assignment["authority"]["user_directions"].clear()
    elif fault == "failed":
        approval["decision"] = "denied"
    else:
        goal[
            {
                "route": "review_route",
                "group": "group_source_sha256",
                "binding": "binding_sha256",
                "native": "native",
            }[fault]
        ] = "other"
    with pytest.raises(BundleError) as caught:
        scoped_squad_planning_approval(repository, assignment, binding)
    assert caught.value.code == (
        "authority-required" if fault in {"missing", "failed"} else "source-drift"
    )


@pytest.mark.parametrize(
    "field",
    [
        "source_sha256",
        "group_source_sha256",
        "binding_sha256",
        "bundle_id",
        "native",
        "review_route",
    ],
)
@pytest.mark.parametrize("missing", [False, True])
def test_squad_planning_basis_rejects_empty_identity(planned_pair, field, missing):
    from adaptive_squad import scoped_squad_planning_approval

    repository, assignment, binding, approval = planned_pair
    goal = approval["planning_basis"]["goal"]
    if missing:
        del goal[field]
    else:
        goal[field] = None
    with pytest.raises(BundleError, match="exact retained v3 pair"):
        scoped_squad_planning_approval(repository, assignment, binding)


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

    binding = admission.installed_package(
        "adaptive/reusable/epic-squad-goal.yaml", generation=2
    )["binding"]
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
