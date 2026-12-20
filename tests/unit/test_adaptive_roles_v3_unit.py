"""Typed scoped item and criterion roles."""

import sys
from contextlib import nullcontext
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import read_pair_package, source_records
from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_definitions import BASE_V3, GROUP_V1, native_document
from adaptive_execution import scoped_qualification_for_record
from adaptive_roles import (
    prepare_role_dispatch,
    scoped_criterion_rows,
    scoped_record_operations,
    scoped_slot_items,
    verify_scoped_criterion_result,
)


def test_existing_role_dispatch_and_native_intake_share_the_scoped_fence(
    tmp_path, monkeypatch
):
    cursor = {
        "attempt": {"node": "apply", "scope": {"kind": "base"}},
        "goal_revision": 1,
        "session": "fictional",
    }
    operation = {"digest": "qualified-operation", "role": "executor"}
    assignment = {"role": "executor"}
    frame = {
        "attempt": cursor["attempt"],
        "role": "executor",
        "writer_grant": "new-writer",
    }
    issued = {"assignment": assignment, "frame": frame}
    records = [{"item_id": "proof", "record": {"type": "text", "value": "actual"}}]
    calls = []

    def verified(_, packet, selected, reference, *, completed=False):
        calls.append((reference, completed))
        assert selected == operation and packet["writer_transfer_requested"]
        if reference != "retained":
            raise BundleError(
                "authority-required", "Original role reservation is foreign"
            )
        return (
            {"issued": issued, "report": {"records": records}} if completed else issued
        )

    packet = {
        "writer_transfer_requested": True,
        "recording_assignment": {
            "attempt": cursor["attempt"],
            "operation_digest": operation["digest"],
            "reservation": "retained",
            "role": "executor",
        },
    }
    monkeypatch.setattr("adaptive_execution.scoped_role_dispatch", verified)
    monkeypatch.setattr(
        "adaptive_execution.scoped_runtime_packet", lambda *_: (assignment, packet)
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_execution_context",
        lambda *_, **__: {
            "operation": operation,
            "expected": {"workspace_uuid": "workspace", "cursor": cursor},
        },
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_store_lock", lambda *_: nullcontext()
    )
    monkeypatch.setattr(
        "adaptive_admission.NativeClient.observe",
        lambda *_, **__: {"workspace": "workspace", "cursor": cursor},
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.checked_observation", lambda native, *_: native
    )
    path = tmp_path / "issued.json"
    raw = canonical_json(assignment)
    path.write_bytes(raw)
    original = {
        "reference": {"path": path.name, "bytes": len(raw), "sha256": sha256(raw)},
        "body": raw.decode(),
    }
    scope = {
        "repository": str(tmp_path),
        "roots": [],
        "entrypoint": "epic-handler",
        "qualification": {},
        "podway": "/disposable/fixture/podway",
    }
    assert (
        prepare_role_dispatch(assignment, "retained", original, scoped=scope)[
            "request"
        ]["reference"]
        == "retained"
    )
    observation = {"workspace": "workspace", "cursor": cursor}
    pair = {"binding": {"nodes": {"base": {"apply": {"role": "executor"}}}}}
    scoped_qualification_for_record(observation, pair, packet, operation, records)
    assert calls == [("retained", False), ("retained", True)]
    with pytest.raises(BundleError, match="original role response"):
        scoped_qualification_for_record(observation, pair, packet, operation, [])
    with pytest.raises(BundleError, match="reservation is foreign"):
        prepare_role_dispatch(assignment, "other", original, scoped=scope)


def test_role_item_batch_is_pinned_to_current_slot():
    observation = {
        "guidance": {
            "definition": {
                "items": [{"id": "result", "type": "choice", "choices": ["passed"]}]
            }
        },
        "items": [{"item": "result", "revision": 2}],
    }
    row = {
        "item_id": "result",
        "expected_item_revision": 2,
        "record": {"type": "choice", "value": "passed"},
    }
    assert scoped_record_operations(
        observation, [row], authorized_items={"result"}
    ) == [row]
    with pytest.raises(BundleError, match="role slot"):
        scoped_record_operations(observation, [row], authorized_items=set())
    with pytest.raises(BundleError, match="stale"):
        scoped_record_operations(observation, [row | {"expected_item_revision": 1}])
    with pytest.raises(BundleError, match="duplicate"):
        scoped_record_operations(observation, [row, row])


def test_partial_criterion_batch_keeps_untouched_negative_and_null_states():
    goal = {
        "statement": "Fixture",
        "revision": 2,
        "actor": None,
        "criteria": [
            {"id": "a", "statement": "Original", "status": "unsatisfied"},
            {"id": "b", "statement": "Current", "status": None},
            {"id": "c", "statement": "Pending", "status": None},
        ],
    }
    observation = {"goal": goal, "cursor": {"goal_revision": 2}, "items": []}
    row = {
        "criterion": "b",
        "status": "satisfied",
        "reason": "Current evidence",
        "citations": [{"kind": "execution_result"}],
    }
    detail = {"source": {"scope": "execution_result"}, "item": "proof"}
    assert scoped_criterion_rows(observation, [row], [{"detail": detail}])[0][
        "sources"
    ] == [detail]
    actual = goal | {
        "criteria": [
            goal["criteria"][0],
            goal["criteria"][1] | {"status": "satisfied"},
            goal["criteria"][2],
        ]
    }
    verify_scoped_criterion_result(goal, actual, [row])
    with pytest.raises(BundleError, match="untouched"):
        verify_scoped_criterion_result(
            goal, actual | {"criteria": actual["criteria"][1:]}, [row]
        )
    with pytest.raises(BundleError, match="unresolved"):
        scoped_criterion_rows(observation, [row], [])


def test_all_shipped_v3_role_slots_cover_their_required_native_items():
    catalog = [row for _, row in source_records(generation=3)]
    assert len(catalog) == 11
    seen = set()
    for record in catalog:
        base, group, binding = read_pair_package(record)
        name = binding["base"]["id"]
        for scope, raw, schema in (("base", base, BASE_V3), ("group", group, GROUP_V1)):
            document = native_document(raw, schema)
            for placement in document["graph"]["nodes"]:
                node = placement["id"]
                declaration = binding["nodes"][scope][node]
                slots = declaration.get("role_slots", [])
                if slots:
                    definition = document["node_definitions"][placement["use"]]
                    required = {
                        row["id"]
                        for row in definition.get("items", [])
                        if row.get("required")
                    }
                    covered = set().union(
                        *(scoped_slot_items(node, slot, definition) for slot in slots)
                    )
                    if declaration["role"] == "executor" and any(
                        slot["role"] == "Coordinator" for slot in slots
                    ):
                        covered |= {
                            item["id"] for item in definition["items"]
                        } - covered
                    assert required <= covered, (name, scope, node, required - covered)
                    seen.add((binding["base"]["id"], node))
    assert (
        "aquarium-epic-handler-validation-v3",
        "epic-integration-assessment",
    ) in seen


def test_criterion_citations_optional_and_decision_local_citations_bind_bytes():
    attempt = {"attempt": "decision"}
    observation = {
        "goal": {"revision": 1, "criteria": [{"id": "c", "status": None}]},
        "cursor": {"attempt": attempt, "goal_revision": 1},
        "items": [{"item": "proof", "recorded": True, "revision": 3}],
    }
    row = {"criterion": "c", "status": "satisfied", "reason": "Result", "citations": []}
    assert scoped_criterion_rows(observation, [row], []) == []
    assert (
        scoped_criterion_rows(observation, [row | {"status": "unsatisfied"}], []) == []
    )
    local = row | {"citations": [{"kind": "item", "item": "proof"}]}
    detail = {
        "source_attempt": {"attempt": attempt},
        "item": "proof",
        "item_revision": 3,
        "recorded": True,
        "value_digest": sha256(b"actual"),
    }
    pins = scoped_criterion_rows(
        observation, [local], [], read_local=lambda _: {"detail": detail}
    )
    assert pins[0]["sources"] == [
        {"attempt": attempt, "revision": 3, "value_digest": detail["value_digest"]}
    ]
    with pytest.raises(BundleError, match="readback changed"):
        scoped_criterion_rows(
            observation,
            [local],
            [],
            read_local=lambda _: {"detail": detail | {"item_revision": 2}},
        )


@pytest.mark.parametrize(
    ("procedure", "node", "artifact"),
    [
        ("aquarium-design-v3", "discover", "context-constraints"),
        ("aquarium-war-room-v3", "investigate", "research-evidence"),
    ],
)
def test_primary_executor_and_secondary_coordinator_are_separate(
    procedure, node, artifact, monkeypatch
):
    source = next(
        row for _, row in source_records(generation=3) if row["base"]["id"] == procedure
    )
    _, raw, binding = read_pair_package(source)
    group = native_document(raw, GROUP_V1)
    placement = next(row for row in group["graph"]["nodes"] if row["id"] == node)
    definition = group["node_definitions"][placement["use"]]
    operation = binding["nodes"]["group"][node] | {"digest": "operation"}
    attempt = {"node": node, "scope": {"kind": "group"}}
    view = {
        "cursor": {"attempt": attempt},
        "guidance": {"definition": definition},
        "items": [{"item": item["id"], "revision": 0} for item in definition["items"]],
    }
    data = [
        {
            "item_id": artifact,
            "expected_item_revision": 0,
            "record": (
                {"type": "list", "value": ["approved constraint"]}
                if artifact == "context-constraints"
                else {"type": "artifact", "path": "evidence.json"}
            ),
        }
    ]
    monkeypatch.setattr(
        "adaptive_execution.scoped_role_dispatch",
        lambda *a, **k: {
            "issued": {"frame": {"role": "executor"}},
            "report": {"records": data},
        },
    )
    seat = {
        "attempt": attempt,
        "operation_digest": "operation",
        "role": "executor",
        "reservation": "actual-result",
    }
    granted = scoped_qualification_for_record(
        view, {"binding": binding}, {"recording_assignment": seat}, operation, data
    )
    assert artifact in granted and "control-direction" not in granted
    assert scoped_record_operations(view, data, authorized_items=granted) == data
    choice = [
        {
            "item_id": "control-direction",
            "expected_item_revision": 0,
            "record": {"type": "choice", "value": "continue"},
        }
    ]
    with pytest.raises(BundleError, match="role slot"):
        scoped_record_operations(view, choice, authorized_items=granted)

    def no_foreign_reservation(*_, **__):
        pytest.fail("Coordinator slot must not use an executor receipt")

    monkeypatch.setattr(
        "adaptive_execution.scoped_role_dispatch", no_foreign_reservation
    )
    delegated = {
        "recording_assignment": seat
        | {"role": "Coordinator", "selector": "control-direction", "reservation": None}
    }
    with pytest.raises(BundleError, match="Coordinator authority"):
        scoped_qualification_for_record(
            view,
            {"binding": binding},
            delegated,
            operation,
            choice,
            grant={"source": "executor"},
        )
    coordinator = scoped_qualification_for_record(
        view,
        {"binding": binding},
        delegated,
        operation,
        choice,
        grant={"source": "coordinator"},
    )
    assert (
        scoped_record_operations(view, choice, authorized_items=coordinator) == choice
    )
    with pytest.raises(BundleError, match="role slot"):
        scoped_record_operations(view, data, authorized_items=coordinator)
