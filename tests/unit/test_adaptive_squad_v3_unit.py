"""Independent Squad panel, attribution, and exact historical receipts."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import installed_package, read_pair_package
from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_definitions import definition_id
from adaptive_execution import scoped_panel_proof
from adaptive_squad import (
    scoped_squad_planning_approval,
    scoped_squad_reports,
    scoped_verified_existing,
)


def test_v3_squad_p06_binds_both_packaged_pairs_to_the_approved_plan(tmp_path):
    plan = "Accepted Epic plan"
    approvals = {}
    for family in ("goal", "validation"):
        base, group, binding = read_pair_package(
            installed_package(
                f"adaptive/reusable/epic-squad-{family}-v3.yaml", generation=3
            )
        )
        approvals[family] = {
            "family": family,
            "source_sha256": sha256(base),
            "group_source_sha256": sha256(group),
            "binding_sha256": sha256(canonical_json(binding)),
            "bundle_id": definition_id(binding),
            "native": {name: binding[name] for name in ("base", "group")},
            "review_route": "mulgae",
        }
    approval = {
        "source": "user",
        "decision": "approved",
        "plan": plan,
        "plan_sha256": sha256(plan.encode()),
        "plan_bytes": len(plan),
        "planning_basis": approvals,
    }
    assignment = {
        "target": {"plan": plan},
        "authority": {"user_directions": [approval], "review": {"route": "mulgae"}},
    }
    assert scoped_squad_planning_approval(tmp_path, assignment, binding) == approval
    approvals["goal"]["group_source_sha256"] = "stale"
    with pytest.raises(BundleError, match="retained v3 pair"):
        scoped_squad_planning_approval(tmp_path, assignment, binding)


def native_actor(handle, runtime=None):
    return {
        "route": "native",
        "public_handle": handle,
        "runtime_session": runtime or handle,
    }


def herdr_actor(handle, terminal, occupant):
    return native_actor(handle) | {
        "route": "herdr",
        "adapter": "herdr-core",
        "endpoint": "workspace",
        "terminal": terminal,
        "occupant": occupant,
    }


def test_integration_panel_needs_three_distinct_current_seats():
    rows = [
        {"selector": "integration-assessment", "role": "Epic Evaluator"},
        {"selector": "integration-assessment-operator-one", "role": "Task Operator"},
        {"selector": "integration-assessment-operator-two", "role": "Task Operator"},
    ]
    reports = {
        row["selector"]: {
            "role": row["role"],
            "candidate": "target",
            "actor": f"seat-{index}",
            "original_digest": "sha256:" + str(index) * 64,
        }
        for index, row in enumerate(rows)
    }

    def verify(slot, row):
        assert reports[slot["selector"]] == row
        return native_actor(row["actor"]), row

    assert (
        scoped_squad_reports(
            rows, reports, "target", verify=verify, writers=(native_actor("another"),)
        )
        == reports
    )
    with pytest.raises(BundleError, match="non-author"):
        scoped_squad_reports(
            rows,
            reports,
            "target",
            verify=verify,
            writers=(native_actor("different-writer-handle", runtime="seat-1"),),
        )
    with pytest.raises(BundleError, match="not independent"):
        scoped_squad_reports(rows, reports, "changed", verify=verify)
    reports.pop("integration-assessment")
    with pytest.raises(BundleError, match="missing"):
        scoped_squad_reports(rows, reports, "target", verify=verify)


@pytest.mark.parametrize("collision", ("runtime", "occupant", "terminal"))
@pytest.mark.parametrize("against_writer", (False, True))
def test_squad_seats_reject_identity_collisions_with_distinct_public_handles(
    collision, against_writer
):
    first = herdr_actor("first", "terminal-one", "occupant-one")
    second = herdr_actor("second", "terminal-two", "occupant-two")
    field = {
        "runtime": "runtime_session",
        "occupant": "occupant",
        "terminal": "terminal",
    }[collision]
    writer = herdr_actor("writer", "writer-terminal", "writer-occupant")
    alias = (writer if against_writer else second) | {field: first[field]}
    actors = {
        "one": first,
        "two": second if against_writer else alias,
        "three": native_actor("third"),
    }
    slots = [{"selector": name, "role": "Task Operator"} for name in actors]
    reports = {
        name: {
            "role": "Task Operator",
            "candidate": "target",
            "actor": actor["public_handle"],
            "original_digest": sha256(name.encode()),
        }
        for name, actor in actors.items()
    }
    writers = [alias | {"public_handle": "writer"}] if against_writer else []
    with pytest.raises(BundleError, match="non-author|distinct actual"):
        scoped_squad_reports(
            slots,
            reports,
            "target",
            verify=lambda slot, row: (actors[slot["selector"]], row["original_digest"]),
            writers=writers,
        )


def test_read_only_existing_resolution_needs_both_original_and_current_authority():
    acceptance = {
        "source": "user",
        "decision": "accepted",
        "mode": "verified-existing",
        "candidate": "target",
        "tree": "tree",
        "paths": ["record.md"],
    }
    receipt = {
        "candidate": "target",
        "tree": "tree",
        "paths": ["record.md"],
        "original_authority": "original approval",
        "commit": "commit",
        "verified": True,
    }
    scoped_verified_existing(acceptance, receipt, "target")
    for stale in (
        None,
        receipt | {"candidate": "old"},
        receipt | {"original_authority": ""},
    ):
        with pytest.raises(BundleError, match="original authorized"):
            scoped_verified_existing(acceptance, stale, "target")


def test_panel_rejects_unsettled_or_substituted_native_originals(tmp_path, monkeypatch):
    node = "epic-integration-assessment"
    scope = {
        "kind": "group",
        "group_execution_id": "selected",
        "definition_digest": "definition",
    }
    attempt = {"scope": scope, "node": node}
    observation = {
        "workspace": "workspace",
        "cursor": {
            "attempt": attempt,
            "session": "squad-native",
            "selected_group": "selected",
            "goal_revision": 3,
        },
        "goal": {"criteria": [{"id": "original"}]},
    }
    sources = {}
    reports = {}
    reservations = {}
    items = {}
    for index, role in enumerate(("Epic Evaluator", "Task Operator", "Task Operator")):
        selector = f"seat-{index}"
        reference = f"original-op-{index}"
        item = f"report-{index}"
        body = {"criteria": ["original"], "seat": selector}
        result = {
            "issued": {
                "frame": {
                    "attempt": attempt,
                    "goal_revision": 3,
                    "role": role,
                    "selector": selector,
                    "candidate": "target",
                    "criteria": ["original"],
                },
                "actor": native_actor(selector),
            },
            "report": body,
            "report_digest": sha256(canonical_json(body)),
        }
        reservations[reference] = {
            "request": {"reference": reference},
            "test_result": result,
        }
        reports[selector] = {
            "role": role,
            "actor": selector,
            "candidate": "target",
            "original_digest": result["report_digest"],
            "reservation": reference,
        }
        sources[selector] = ({"selector": selector, "role": role}, node, item)
        items[item] = body
    packet = {
        "_retained_roles": {"workspace": "workspace", "reservations": reservations}
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_history",
        lambda *_: [
            {"attempt": attempt, "validity": "valid", "lifecycle": "completed"}
        ],
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_item", lambda *args: {"value": items[args[-1]]}
    )
    monkeypatch.setattr("adaptive_execution.scoped_artifact", lambda _, value: value)
    monkeypatch.setattr(
        "adaptive_roles.scoped_role_reservation",
        lambda row, *, completed: row["test_result"] if completed else None,
    )
    client = SimpleNamespace(repository=tmp_path)
    assert scoped_panel_proof(
        client, observation, packet, reports, sources, "target", full_criteria=True
    ) == {name: row["original_digest"] for name, row in reports.items()}
    reservations["writer-original"] = {
        "request": {"reference": "writer-original"},
        "assignment": {"role": "executor", "authority": {"effects": ["work"]}},
        "scoped_frame": {
            "attempt": {"session": "squad-native"},
            "workspace": "workspace",
        },
        "instance": native_actor("writer", runtime="seat-1"),
    }
    with pytest.raises(BundleError, match="non-author"):
        scoped_panel_proof(
            client,
            observation,
            packet | {"writers": []},
            reports,
            sources,
            "target",
            full_criteria=True,
        )
    del reservations["writer-original"]
    items["report-1"] = items["report-2"]
    with pytest.raises(BundleError, match="Native panel item"):
        scoped_panel_proof(
            client, observation, packet, reports, sources, "target", full_criteria=True
        )
