"""Scoped runtime dispatch, conditional results and Coordinator controls."""

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, canonical_json, sha256
from adaptive_execution import (
    joined_pair_graph,
    scoped_apply,
    scoped_approval_history,
    scoped_assessment_stage,
    scoped_build_request,
    scoped_check_journals,
    scoped_decision_entry,
    scoped_effect_gate,
    scoped_effect_owner,
    scoped_escalation,
    scoped_evidence,
    scoped_execution_context,
    scoped_journal_location,
    scoped_journal_state,
    scoped_local_settle_route,
    scoped_master_closeout,
    scoped_original_sources,
    scoped_prior_effect,
    scoped_remaining_review_authority,
    scoped_result_ready,
    scoped_role_dispatch,
    scoped_save_pending,
    scoped_settlement,
    scoped_store_journal,
    scoped_templates,
    scoped_whole_epic_closeout,
    scoped_writer_transfer,
)
from adaptive_native_runtime import checked_apply


def test_locally_invalid_requests_never_invoke_native_health(tmp_path):
    class Incompatible:
        generation = 3

        def health(self):
            raise AssertionError("Invalid requests must fail before native health")

        def __getattr__(self, name):
            raise AssertionError(f"Unexpected access before health: {name}")

    with pytest.raises(BundleError, match="ordinary invocation context"):
        scoped_execution_context(
            tmp_path,
            roots=[],
            entrypoint="task-handler",
            qualification=None,
            client=Incompatible(),
        )
    with pytest.raises(BundleError, match="Missing or unknown fields"):
        scoped_apply(tmp_path, [], "task-handler", None, Incompatible(), {})


def test_prepared_source_basis_requires_exact_current_bytes(tmp_path):
    source = tmp_path / "requirements.md"
    source.write_bytes(b"Original requirement\n")
    assignment = {
        "work": {
            "requirement_sources": [
                {
                    "path": source.name,
                    "id": "original",
                    "sha256": sha256(source.read_bytes()),
                }
            ]
        },
        "target": {"procedure_plan": {"family": "goal"}},
        "success_criteria": ["Original requirement"],
    }
    client = SimpleNamespace(repository=tmp_path)
    reader = scoped_original_sources(client, assignment, {}, None)
    assert reader(assignment["work"]["requirement_sources"][0]) == source.read_bytes()
    source.write_bytes(b"Changed requirement\n")
    with pytest.raises(BundleError, match="Original source changed"):
        scoped_original_sources(
            client, assignment, {"original_sources": {}}, {"lifecycle": "prepared"}
        )


WORKSPACE = "00000000-0000-4000-8000-000000000001"


def test_writer_dispatch_gate_needs_the_exact_unused_replacement(monkeypatch, tmp_path):
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: "settled")
    attempt = {"node": "task-work", "scope": {"kind": "group"}, "session": "s"}
    observation = {
        "workspace": WORKSPACE,
        "cursor": {"attempt": attempt, "session": "s", "goal_revision": 1},
    }
    operation = {"digest": "operation"}
    actor = {
        "route": "native",
        "runtime_session": "writer-runtime",
        "public_handle": "replacement",
    }
    reservation = {
        "request": {"reference": "fresh"},
        "scoped_frame": {
            "writer_grant": "new",
            "workspace": WORKSPACE,
            "attempt": attempt,
            "goal_revision": 1,
            "operation_digest": "operation",
        },
        "assignment": {"role": "executor", "authority": {"effects": ["work"]}},
        "instance": actor,
    }
    grant = {
        "source": "user",
        "id": "new",
        "scope": attempt,
        "operation_digest": "operation",
        "settlement": "settled",
        "actor": actor,
        "reservation": "fresh",
    }
    previous = reservation | {"request": {"reference": "old"}}
    packet = {
        "_repository": tmp_path,
        "_retained_roles": {
            "workspace": WORKSPACE,
            "reservations": {"old": previous, "fresh": reservation},
        },
        "reservations": {"old": previous},
        "writer_transfer": {
            "actor": actor,
            "previous_reservation": "old",
            "grant": grant,
        },
    }
    scoped_writer_transfer(packet, observation, operation, reservation)
    with pytest.raises(BundleError, match="current grant"):
        scoped_writer_transfer(
            packet | {"consumed_grants": ["new"]}, observation, operation, reservation
        )
    for inventory in ({}, {"old": previous}):
        additional = previous | {"request": {"reference": "earlier"}}
        incomplete = {
            "workspace": WORKSPACE,
            "reservations": {
                "old": previous,
                "fresh": reservation,
                "earlier": additional,
            },
        }
        with pytest.raises(BundleError, match="every prior Writer"):
            scoped_writer_transfer(
                packet | {"reservations": inventory, "_retained_roles": incomplete},
                observation,
                operation,
                reservation,
            )
    scoped_writer_transfer(
        packet
        | {
            "reservations": {"old": previous, "earlier": additional},
            "_retained_roles": incomplete,
        },
        observation,
        operation,
        reservation,
    )
    with pytest.raises(BundleError, match="current grant"):
        scoped_writer_transfer(
            packet,
            observation,
            operation,
            reservation | {"instance": actor | {"runtime_session": "different"}},
        )
    monkeypatch.setattr("adaptive_roles.scoped_role_reservation", lambda row, **_: row)
    assert scoped_role_dispatch(observation, packet, operation, "fresh") == reservation
    with pytest.raises(BundleError, match="replacement grant is absent"):
        scoped_role_dispatch(
            observation,
            {k: v for k, v in packet.items() if k != "writer_transfer"},
            operation,
            "fresh",
        )
    nonwriter = previous | {"assignment": {"role": "evaluator"}}
    with pytest.raises(BundleError, match="current grant"):
        scoped_writer_transfer(
            packet
            | {
                "reservations": {"old": nonwriter},
                "_retained_roles": {
                    "workspace": WORKSPACE,
                    "reservations": {"old": nonwriter, "fresh": reservation},
                },
            },
            observation,
            operation,
            reservation,
        )
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("/.podway/procedures/.local/\n")
    owner = scoped_store_journal(tmp_path, WORKSPACE, owner=True)
    scoped_save_pending(tmp_path, owner, "c" * 64 + ".owner", {"grant": "earlier"})
    with pytest.raises(BundleError, match="owner reservation is unresolved"):
        scoped_writer_transfer(packet, observation, operation, reservation)
    with (
        pytest.raises(BundleError, match="owner reservation is unresolved"),
        scoped_effect_owner(
            SimpleNamespace(repository=tmp_path),
            observation,
            {},
            {"id": "different"},
            kind="stage",
            expected=observation["cursor"],
        ),
    ):
        pytest.fail("an unresolved owner must block writes under a different grant")


def test_out_of_scope_escalation_requires_current_direction_and_candidate():
    cursor = {"attempt": {"node": "decide-review"}, "session_revision": 8}
    change = {
        "scope": "out-of-scope",
        "source": "user",
        "cursor": cursor,
        "candidate": "selected-candidate",
        "reference": "Original direction",
    }
    packet = {"candidate": "selected-candidate", "scope_change": change}
    assert scoped_escalation(packet, cursor) == {
        "owner": "user",
        "routes": ["goal.revise", "new-feature", "refactor"],
        "reference": "Original direction",
    }
    assert scoped_escalation(packet, cursor | {"session_revision": 9}) is None
    assert scoped_escalation(packet | {"candidate": "other"}, cursor) is None


def test_accepted_squad_correction_requires_current_whole_epic_reestablishment(
    monkeypatch,
):
    names = (
        "epic-correction-postcommit-decision",
        "epic-restore-integration-basis",
        "epic-whole-epic-assessment",
        "epic-whole-epic-confirmation-decision",
    )
    history = [
        {
            "attempt": {"node": name},
            "validity": "valid",
            "lifecycle": "completed",
            "trace_sequence": index,
            "decision": {"option": option} if option else None,
        }
        for index, (name, option) in enumerate(
            zip(names, ("verified", None, None, "confirmed"))
        )
    ]
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: history)
    observation = {"cursor": {"goal_revision": 2}}
    confirmation = {
        "status": "confirmed",
        "candidate": "accepted",
        "goal_revision": 2,
        "assessment_attempt": history[2]["attempt"],
        "report": "whole report",
        "basis": "restored basis",
    }
    packet = {"candidate": "accepted", "whole_epic_confirmation": confirmation}
    evidence = [
        {"detail": {"item": item, "source": {"node": node}}, "value": value}
        for node, item, value in (
            (names[1], "integration-basis", "restored basis"),
            (names[2], "whole-epic-assessment-report", "whole report"),
            ("epic-correction-postcommit", "postcommit-evidence", "commit proof"),
        )
    ]
    with pytest.raises(BundleError, match="verified correction commit"):
        scoped_whole_epic_closeout(None, observation, packet, evidence, {})
    with pytest.raises(BundleError, match="restored whole-Epic candidate"):
        scoped_whole_epic_closeout(
            None, observation, packet | {"candidate": "stale"}, evidence, {}
        )
    history.pop()
    with pytest.raises(BundleError, match="fresh whole-Epic basis"):
        scoped_whole_epic_closeout(None, observation, packet, evidence, {})


@pytest.mark.parametrize(
    "command", ["writer.transfer", "closeout.commit", "closeout.stage"]
)
def test_external_effects_have_no_apply_command(command):
    with pytest.raises(BundleError, match="Unknown native operation"):
        checked_apply(
            {
                "schema": "aquarium.adaptive-apply-input/v1",
                "command": command,
                "expected": {},
                "idempotency_key": "scope",
                "input": {},
            }
        )


def test_joined_graph_keeps_same_named_nodes_scoped():
    node = {"id": "entry"}
    proof = {
        "documents": {
            "base": {
                "graph": {"nodes": [node]},
                "execution_group": {"anchor": "entry"},
            },
            "group": {"graph": {"nodes": [node], "entry": "entry"}},
        },
        "structural": {
            "operations": {
                "base/entry": {"role": "coordinator"},
                "group/entry": {"role": "executor"},
            },
            "obligations": [{"property": "local-settlement-live-authority"}],
        },
    }
    graph = joined_pair_graph(proof)
    assert set(graph["nodes"]) == {"base/entry", "group/entry"}
    assert graph["group_entry"] == "group/entry"
    assert graph["operations"] == proof["structural"]["operations"]


@pytest.mark.parametrize("status", ["completed", "stopped"])
def test_return_only_requires_current_conditional_items(status):
    declaration = [
        {"id": "execution-status", "type": "choice", "required": True},
        {
            "id": "stop-evidence",
            "type": "artifact",
            "required_when": [{"item": "execution-status", "equals": "stopped"}],
        },
        {
            "id": "candidate-evidence",
            "type": "artifact",
            "required_when": [{"item": "execution-status", "equals": "completed"}],
        },
    ]
    due = {
        "execution-status",
        "stop-evidence" if status == "stopped" else "candidate-evidence",
    }
    items = [
        {"item": row["id"], "required": row["id"] in due, "satisfied": row["id"] in due}
        for row in declaration
    ]
    observation = {"guidance": {"ready": True, "items": items}}
    scoped_result_ready(observation, declaration, {"execution-status": status})
    items[0]["satisfied"] = False
    with pytest.raises(BundleError, match="missing"):
        scoped_result_ready(observation, declaration, {"execution-status": status})


def test_preserve_and_revise_do_not_require_a_running_native_template():
    observation = {
        "workspace": "fixture",
        "cursor": {"session": "session"},
        "lifecycle": "running",
        "mutation_templates": [],
    }
    assert scoped_templates(observation) == {"session.start_replace", "goal.revise"}


def test_post_ee_route_uses_its_own_history_row():
    cursor = {
        "attempt": {
            "node": "task-first-view-decision",
            "scope": {"kind": "group"},
            "session": "session",
        },
        "goal_revision": 2,
    }
    observation = {"cursor": cursor, "decision_entry": 2}
    history = [
        {
            "attempt": cursor["attempt"] | {"node": "task-result-decision"},
            "decision_entry": 1,
        },
        {"attempt": cursor["attempt"], "decision_entry": 2},
    ]
    pin = cursor["attempt"] | {"goal_revision": 2, "next_decision_entry": 2}
    assert scoped_decision_entry(observation, history, pin) == 2
    with pytest.raises(BundleError, match="ordinals differ"):
        scoped_decision_entry(observation, history, pin | {"next_decision_entry": 1})


@pytest.mark.parametrize("ordinal,stage", [(1, "not-scored"), (2, "lightweight")])
def test_unscored_early_stage_is_exact(ordinal, stage):
    scoped_assessment_stage(stage, 0, "failure", ordinal, {})
    with pytest.raises(BundleError):
        scoped_assessment_stage(stage, 1, "failure", ordinal, {})


def test_fourth_review_requires_fresh_local_correction_authority():
    def evidence(item, value):
        return {
            "detail": {"item": item, "source": {"node": "local-settle"}},
            "value": value,
        }

    obligation = {
        "basis": ["group", "local-settle", "local-settlement-authority-evidence"]
    }
    items = [
        evidence("assessment-verdict", "incomplete"),
        evidence("local-settlement-authority", "direction-required"),
        evidence("local-settlement-authority-evidence", "current"),
    ]
    packet = {"candidate": "target", "remaining_review_authority": "work-unit"}
    artifact = {
        "candidate": "target",
        "review_count": 4,
        "authority": "direction-required",
        "grant": None,
    }
    assert (
        scoped_local_settle_route(obligation, items, 4, packet, authorization=artifact)
        == "await-direction"
    )
    items[1]["value"] = "correction-authorized"
    with pytest.raises(BundleError, match="must be refreshed"):
        scoped_local_settle_route(obligation, items, 4, packet, authorization=artifact)
    assert [scoped_remaining_review_authority(count) for count in (0, 3, 4)] == [
        "work-unit",
        "confirmation",
        "direction-required",
    ]


def test_all_three_settlement_surfaces_are_required():
    observation = {"cursor": {"session": "fixture"}, "workspace": "workspace"}
    proof = {
        **observation,
        "pending_operations": [],
        "active_writer": None,
        "candidate": "candidate",
        "working_copy_basis": {"digest": "copy", "descriptor": "snapshot"},
        "operations": {},
        "inventory": {
            surface: {
                "state": "unused",
                "reference": "Original dispatch inventory",
                "reservations": [],
            }
            for surface in ("native", "herdr-core", "herdr-zcode")
        },
    }
    retained = {
        "admission": {"surfaces": []},
        "dispatch": {"operations": {}},
        "channel": {"operations": {}, "pending": []},
        "continuation": {
            "cursor": observation["cursor"],
            "operations": {},
            "pending": [],
            "active_writer": None,
            "candidate": proof["candidate"],
            "working_copy_basis": proof["working_copy_basis"],
        },
    }
    packet = {
        "settlement": proof,
        "pending_operations": [],
        "reservations": {},
        "_retained_settlement": retained,
        "candidate": proof["candidate"],
        "working_copy_basis": proof["working_copy_basis"],
    }
    assert scoped_settlement(packet, observation).startswith("sha256:")
    proof["inventory"]["herdr-tui"] = {
        "state": "unused",
        "reference": "Legacy",
        "reservations": [],
    }
    with pytest.raises(BundleError, match="Three-surface"):
        scoped_settlement(packet, observation)
    del proof["inventory"]["herdr-tui"]
    del proof["inventory"]["herdr-zcode"]
    with pytest.raises(BundleError, match="Three-surface"):
        scoped_settlement(packet, observation)

    proof["inventory"]["herdr-zcode"] = {
        "state": "unused",
        "reference": "Original",
        "reservations": [],
    }
    cases = [
        ("admission", "surfaces", ["herdr-core"], "Unknown surface"),
        ("continuation", "candidate", "foreign", "snapshot"),
        ("channel", "pending", ["unsettled"], "active operation"),
        ("dispatch", "operations", {"foreign": {"surface": "native"}}, "identities"),
    ]
    for ledger, field, value, error in cases:
        changed = deepcopy(retained)
        changed[ledger][field] = value
        with pytest.raises(BundleError, match=error):
            scoped_settlement(packet | {"_retained_settlement": changed}, observation)


def test_required_evidence_cannot_skip_missing_native_producer():
    observation = {
        "cursor": {},
        "guidance": {
            "evidence": [{"declaration": {"required": True}, "attempt": None}]
        },
    }
    with pytest.raises(BundleError) as error:
        scoped_evidence(None, observation)
    assert error.value.code == "not-established"


@pytest.mark.parametrize(
    "source,target",
    [
        ("approve-application", "apply-documents"),
        ("approve-documentation", "document"),
        ("epic-record-decision", "epic-apply-records"),
    ],
)
def test_native_application_retry_admits_only_its_exact_new_attempt(
    monkeypatch, source, target
):
    previous = {"node": source, "scope": {"kind": "base"}, "attempt": "stale-decision"}
    current = {
        "node": target,
        "scope": {"kind": "base"},
        "attempt": "fresh-application",
    }
    cursor = {"attempt": current, "selected_group": "group"}
    approval = {
        "decision_attempt": previous,
        "active_attempt": current,
        "option": "retry-application",
        "trace": [previous, current],
    }
    history = [
        {
            "attempt": previous,
            "lifecycle": "completed",
            "validity": "stale",
            "selected_group": "group",
            "trace_sequence": 3,
            "decision": {"option": "retry-application"},
        },
        {
            "attempt": current,
            "lifecycle": "active",
            "validity": "valid",
            "trace_sequence": 4,
        },
    ]
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: history)
    scoped_approval_history(None, {"cursor": cursor}, approval)
    with pytest.raises(BundleError, match="unbound"):
        scoped_approval_history(
            None,
            {"cursor": cursor | {"attempt": current | {"attempt": "displaced"}}},
            approval,
        )


def test_scope_escalation_also_rejects_the_resolved_declarative_route(monkeypatch):
    from adaptive_bundles import canonical_json

    operation = {"digest": "operation"}
    attempt = {"scope": {"kind": "group"}, "node": "decide"}
    cursor = {
        "session": "session",
        "session_revision": 7,
        "selected_group": "group",
        "attempt": attempt,
    }
    observation = {
        "workspace": "workspace",
        "cursor": cursor,
        "guidance": {"allowed_option_ids": ["retry"]},
    }
    expected = {
        "cursor": cursor,
        "workspace_uuid": "workspace",
        "operation": {"node": "group/decide", "digest": "operation"},
    }
    data = {"option": "retry", "reason": "requested"}
    request = {
        "command": "session.decide",
        "input": data,
        "expected": expected,
        "idempotency_key": "request",
    }
    grant = {
        "command": "session.decide",
        "expected": expected,
        "input_digest": sha256(canonical_json(data)),
        "source": "user",
        "reference": "old grant",
        "scope": "in-scope",
        "consumed": False,
    }
    packet = {
        "candidate": "candidate",
        "scope_change": {
            "scope": "out-of-scope",
            "source": "user",
            "cursor": cursor,
            "candidate": "candidate",
            "reference": "new direction",
        },
        "authorizations": [grant],
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_frame", lambda *_: ("group/decide", operation, {})
    )
    monkeypatch.setattr("adaptive_execution.scoped_evidence", lambda *_: [])
    monkeypatch.setattr(
        "adaptive_execution.scoped_templates", lambda *_: {"session.decide"}
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_decision_policy", lambda *_: {"effect": "rework"}
    )
    with pytest.raises(BundleError) as error:
        scoped_build_request(None, observation, {}, None, {}, packet, request, None)
    assert error.value.code == "scope-escalation-required"


def test_unresolved_and_refused_native_keys_have_distinct_journal_states(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    repo = tmp_path.resolve()
    (repo / ".gitignore").write_text("/.podway/procedures/.local/\n")
    roots = [Path(".podway/procedures/one"), Path(".podway/procedures/two")]
    for root in roots:
        (repo / root).mkdir(parents=True)
    inventory = {"workspace": WORKSPACE}

    def location(root, key):
        return scoped_journal_location(
            repo,
            [root],
            {"authority": {"preparation": {"write_root": str(root)}}},
            inventory,
            key,
        )

    journal, name = location(roots[0], "first")
    other_path, other = location(roots[1], "fresh")
    assert other_path == journal
    pending = {"metadata": {"one_time_grant": "grant"}}
    scoped_save_pending(repo, journal, name, pending)
    with pytest.raises(BundleError, match="earlier scoped request"):
        scoped_check_journals(repo, WORKSPACE, (journal, other))
    scoped_journal_state(
        repo, journal, name, pending, status="refused", code="SESSION_REVISION_CONFLICT"
    )
    scoped_check_journals(repo, WORKSPACE, (journal, other), "grant")
    scoped_save_pending(repo, journal, other, pending)
    scoped_journal_state(
        repo, journal, other, pending, status="verified", request_id="original"
    )
    with pytest.raises(BundleError, match="One-time authority"):
        scoped_check_journals(repo, WORKSPACE, None, "grant")


@pytest.mark.parametrize(
    "operation", ["writer.transfer", "closeout.commit", "closeout.stage"]
)
def test_public_cli_refuses_external_effect_before_any_subprocess(
    tmp_path, operation, monkeypatch, capsys
):
    import manage_adaptive_procedure as cli

    request = tmp_path / "request.json"
    request.write_text(
        json.dumps(
            {
                "schema": "aquarium.adaptive-apply-input/v1",
                "command": operation,
                "expected": {},
                "idempotency_key": "attempt",
                "input": {},
            }
        )
    )
    qualification = tmp_path / "qualification.json"
    qualification.write_text("{}")

    def refuse_process(*args, **kwargs):
        pytest.fail(f"Local refusal launched a subprocess: {args}")

    monkeypatch.setattr(subprocess, "Popen", refuse_process)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure.py",
            "apply",
            "--repository",
            str(tmp_path),
            "--entrypoint",
            "epic-handler",
            "--root",
            ".podway/procedures",
            "--qualification",
            str(qualification),
            "--operation-input",
            str(request),
        ],
    )
    assert cli.main() == 2
    assert json.loads(capsys.readouterr().out)["message"] == "Unknown native operation"
    assert not (tmp_path / ".podway/runtime").exists()


@pytest.mark.parametrize("flag", ["--binding", "--session"])
@pytest.mark.parametrize("value", ["invalid", ""])
def test_cli_apply_refuses_unused_fences_before_git(
    tmp_path, flag, value, monkeypatch, capsys
):
    import manage_adaptive_procedure as cli

    def refuse_process(*args, **kwargs):
        pytest.fail(f"Local refusal launched a subprocess: {args}")

    monkeypatch.setattr(subprocess, "Popen", refuse_process)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure.py",
            "apply",
            "--repository",
            str(tmp_path),
            "--entrypoint",
            "epic-handler",
            "--root",
            ".podway/procedures",
            "--qualification",
            "unused.json",
            "--operation-input",
            "unused.json",
            flag,
            value,
        ],
    )
    assert cli.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid-arguments"


@pytest.mark.parametrize("action", ["inspect", "retain"])
def test_cli_source_actions_refuse_conflicting_review_route_before_git(
    tmp_path, action, monkeypatch, capsys
):
    import manage_adaptive_procedure as cli
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, _, retained = retained_pair_case(
        tmp_path, "goal", "goal", "epic-handler"
    )
    packet = tmp_path / "qualification.json"
    packet.write_text(json.dumps(invocation))
    pair = Path(retained["path"])

    def refuse_process(*args, **kwargs):
        pytest.fail(f"Conflicting selection launched a subprocess: {args}")

    monkeypatch.setattr(subprocess, "Popen", refuse_process)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure.py",
            action,
            "--repository",
            str(tmp_path),
            "--root",
            "definitions",
            "--entrypoint",
            "epic-handler",
            "--source",
            str(pair / "procedure.yaml"),
            "--group",
            str(pair / "group.yaml"),
            "--binding",
            str(pair / "binding.json"),
            "--qualification",
            str(packet),
            "--review-route",
            "mulgae",
            *(["--write-root", "definitions"] if action == "retain" else []),
        ],
    )
    assert cli.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "route-unavailable"
    assert not (tmp_path / ".podway/runtime").exists()


def test_squad_modes_bind_distinct_read_only_proofs(tmp_path, monkeypatch):
    from adaptive_finalization import scoped_git_images

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    # Supply a legitimate immutable empty tree and baseline commit in the test fixture.
    subprocess.run(
        [
            "git",
            "-C",
            str(tmp_path),
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "fixture baseline",
        ],
        check=True,
    )
    (tmp_path / "record.md").write_bytes(b"baseline")
    images = scoped_git_images(tmp_path, ["record.md"])
    observation = {
        "cursor": {
            "session": "validation",
            "goal_revision": 2,
            "attempt": {"node": "epic-postcommit"},
        }
    }
    client = SimpleNamespace(repository=tmp_path)
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: None)
    monkeypatch.setattr(
        "adaptive_finalization.scoped_finalization_observation", lambda *_: None
    )
    prior = []
    monkeypatch.setattr(
        "adaptive_execution.scoped_prior_effect",
        lambda *args, **kwargs: prior.append((args[3:], kwargs)),
    )
    tree = subprocess.check_output(
        ["git", "-C", str(tmp_path), "rev-parse", "HEAD^{tree}"], text=True
    ).strip()
    monkeypatch.setattr(
        "adaptive_execution.scoped_master_native", lambda *_: acceptance
    )
    acceptance = {
        "source": "user",
        "decision": "accepted",
        "candidate": "candidate",
        "session": "validation",
        "goal_revision": 2,
        "paths": ["record.md"],
        "tree": tree,
    }
    packet = {
        "candidate": "candidate",
        "master_acceptance": acceptance,
        "effect_receipts": [],
        "no_effect": {
            "baseline": images,
            "outstanding": [],
            "reference": "original review",
            "candidate": "candidate",
        },
    }
    acceptance.update(mode="no-new-commit", zero_effect_basis=images)
    scoped_master_closeout(
        client, observation, packet, "no-new-commit", postcommit=True
    )
    assert not prior and scoped_git_images(tmp_path, ["record.md"]) == images
    (tmp_path / "record.md").write_bytes(b"drift")
    with pytest.raises(BundleError, match="repository state changed"):
        scoped_master_closeout(
            client, observation, packet, "no-new-commit", postcommit=True
        )
    (tmp_path / "record.md").write_bytes(b"baseline")
    acceptance["mode"] = "verified-existing"
    approval = {
        "decision_attempt": {"node": "epic-record-decision"},
        "active_attempt": {"node": "epic-closeout-commit"},
    }
    grant = {
        "id": "old-grant",
        "reference": "old-approval",
        "target": "candidate",
        "paths": ["record.md"],
        "tree": tree,
        "native_approval": approval,
    }
    receipt = {
        "candidate": "candidate",
        "commit": "original",
        "kind": "commit",
        "grant": "old-grant",
        "paths": ["record.md"],
        "tree": tree,
        "original_authority": "old-approval",
        "verified": True,
        "approval": {"forged": "receipt assertions are not authoritative"},
    }
    packet |= {
        "existing_commit": receipt,
        "original_commit_grant": grant,
        "consumed_grants": ["old-grant"],
    }
    scoped_master_closeout(
        client, observation, packet, "verified-existing", postcommit=True
    )
    assert prior.pop() == ((receipt, approval, grant), {"allow_archived": True})
    acceptance["mode"] = "new-commit"
    with pytest.raises(BundleError, match="original approved closeout commit"):
        scoped_master_closeout(
            client, observation, packet, "new-commit", postcommit=True
        )
    packet |= {
        "effect_receipts": [receipt],
        "effect_grants": {"old-grant": grant},
        "effect_approval": approval,
    }
    scoped_master_closeout(client, observation, packet, "new-commit", postcommit=True)
    assert prior.pop() == ((receipt, approval, grant), {"node": "epic-closeout-commit"})
    assert scoped_git_images(tmp_path, ["record.md"]) == images


def test_postcommit_reuses_immutable_receipt_at_preserved_prior_cursor(
    monkeypatch, tmp_path
):
    from adaptive_bundles import canonical_json

    def attempt(node):
        return {"session": "validation", "node": node, "scope": {"kind": "base"}}

    approve, commit, postcommit = map(
        attempt, ["epic-record-decision", "epic-closeout-commit", "epic-postcommit"]
    )
    original_cursor = {
        "session": "validation",
        "session_revision": 12,
        "goal_revision": 2,
        "selected_group": "group",
        "attempt": commit,
    }
    before = {"workspace": "store", "cursor": original_cursor}
    after = {
        "workspace": "store",
        "cursor": original_cursor | {"attempt": postcommit, "session_revision": 13},
    }
    approval = {
        "decision_attempt": approve,
        "active_attempt": commit,
        "trace": [approve, commit],
        "option": "approved",
    }
    grant = {"id": "original", "preflight": {"before": "pinned"}}
    receipt = {"cursor": original_cursor, "attempt": commit, "kind": "commit"}
    journal = {
        "native": {"command": "session.complete"},
        "before": before,
        "metadata": {"owner_effect_digests": [sha256(canonical_json(receipt))]},
    }
    ledger = [(journal, {"cursor": after["cursor"], "request_id": "native"})]
    trace = [
        {
            "attempt": approve,
            "lifecycle": "completed",
            "validity": "valid",
            "selected_group": "group",
            "trace_sequence": 5,
            "decision": {"option": "approved"},
        },
        {
            "attempt": commit,
            "lifecycle": "completed",
            "validity": "valid",
            "trace_sequence": 6,
        },
        {
            "attempt": postcommit,
            "lifecycle": "active",
            "validity": "valid",
            "trace_sequence": 7,
        },
    ]
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: trace)
    monkeypatch.setattr(
        "adaptive_execution.scoped_verified_journals", lambda *_: iter(ledger)
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_verify_owner_state", lambda *_: grant["preflight"]
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.request_from_pending", lambda value: value
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.NativeRuntimeClient.outcome",
        lambda *_: {"request_id": "native"},
    )
    seen = []
    monkeypatch.setattr(
        "adaptive_finalization.scoped_effect_receipt",
        lambda *args, **_: seen.append(args[1:]),
    )
    client = SimpleNamespace(repository=tmp_path, generation=3)
    scoped_prior_effect(
        client, after, {}, receipt, approval, grant, node="epic-closeout-commit"
    )
    assert seen == [(before, receipt, approval, grant)]
    with pytest.raises(BundleError, match="outcome is unverified"):
        scoped_prior_effect(
            client,
            after,
            {},
            receipt | {"cursor": after["cursor"]},
            approval,
            grant,
            node="epic-closeout-commit",
        )


def test_effect_complete_requires_original_owner_receipt(monkeypatch):
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: None)
    monkeypatch.setattr("adaptive_execution.scoped_approval_history", lambda *_: None)
    monkeypatch.setattr(
        "adaptive_finalization.scoped_finalization_observation", lambda *_: None
    )
    packet = {"no_effect": {"outstanding": [], "reference": "absence"}}
    with pytest.raises(BundleError, match="Required external effect receipt"):
        scoped_effect_gate(None, {}, packet, required=True, kind="commit")


@pytest.mark.parametrize("count", range(5))
def test_not_required_does_not_consume_or_interrupt_review_ordinals(monkeypatch, count):
    from adaptive_execution import scoped_review_carryover

    design = {"attempt": "anchor"}
    receipts = [
        {
            "attempt": {"attempt": f"review-{i}"},
            "ordinal": i,
            "operation": f"provider-operation-{i}",
            "provider": "not-required" if i == 0 else "mulgae",
            "candidate": "current",
        }
        for i in range(count + 1)
    ]
    history = [
        {
            "attempt": row["attempt"],
            "items": [{"item": "review-ordinal", "recorded": True}],
            "lifecycle": "completed",
        }
        for row in receipts
    ]
    observation = {
        "workspace": WORKSPACE,
        "cursor": {"session": "s", "session_revision": 7},
    }
    group = {"execution": "g", "definition_digest": "d", "activation_sequence": 1}
    plan = {
        "design_attempt": design["attempt"],
        "items": [
            {"item": "consumed-review-ordinals", "revision": 1, "value_digest": "zero"}
        ],
    }
    client = SimpleNamespace(
        group_show=lambda *_, **__: {
            "session_revision": 7,
            "truncated": False,
            "group": {"summary": group, "plan": plan},
        }
    )
    spent = {row["attempt"]["attempt"]: row for row in receipts}
    monkeypatch.setattr(
        "adaptive_execution.scoped_history",
        lambda *args: history if len(args) > 2 else [{"attempt": design}],
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_item",
        lambda _, __, attempt, item: {
            "value": {
                "kind": "integer",
                "value": spent[attempt["attempt"]]["ordinal"]
                if item == "review-ordinal"
                else 0,
            },
            "detail": {"item_revision": 1, "value_digest": "zero"},
        },
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_verified_review",
        lambda _, __, attempt, **___: spent[attempt["attempt"]],
    )
    assert (
        scoped_review_carryover(
            client, observation, [group], {"review_receipts": receipts}
        )
        == count
    )


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "initial-without-writers",
        "initial-planned-writer",
        "future-global-criterion",
        "missing-report",
        "symlink-report",
        "rewritten-report",
        "missing-assignment",
        "missing-coordinator-assignment",
        "foreign-coordinator-assignment",
        "unreserved-self-authored",
        "retained-writer-omitted",
        "anchor-planner-self-review",
        "prior-writer-omitted",
        "missing-writers",
        "empty-writers",
        "invalid-writers",
        "self-authored",
        "wrong-actor",
        "wrong-operation",
        "wrong-role",
        "wrong-attempt",
        "wrong-basis",
        "wrong-claim",
        "failed-checkpoint",
        "missing-criteria",
    ],
)
def test_anchor_assessment_requires_pinned_independent_originals(
    tmp_path, monkeypatch, fault
):
    from adaptive_execution import scoped_activation, scoped_plan_assessment

    name = "plan-assessment-check"
    attempt = "anchor"
    evaluator = "independent-plan-evaluator"
    operation = "assigned-plan-review"
    cursor = {
        "attempt": {
            "attempt": attempt,
            "node": "record-plan",
            "session": "session",
            "scope": {"kind": "base"},
        },
        "session": "session",
        "goal_revision": 2,
    }
    observation = {"workspace": WORKSPACE, "cursor": cursor}
    client = SimpleNamespace(repository=tmp_path)
    basis = {"descriptor": "current plan", "digest": sha256(b"plan")}
    target = {"design_attempt": attempt, "input_basis": basis, "check_item": name}
    common = {
        "native": {"public_handle": evaluator, "operation": operation},
        "target": target,
        "checkpoint": "plan",
        "work": {"repository": str(tmp_path), "assignment_scope": "plan"},
    }

    def pin(file, value):
        body = canonical_json(value)
        (tmp_path / file).write_bytes(body)
        return {
            "path": file,
            "sha256": sha256(body),
            "bytes": len(body),
            "media_type": "application/json",
        }

    issued = deepcopy(common) | {
        "schema": "aquarium.assignment/v3",
        "role": "executor" if fault == "wrong-role" else "evaluator",
        "success_criteria": ["plan"],
    }
    assignment = pin("assignment.json", issued)
    actor = {
        "route": "native",
        "runtime_session": "plan-runtime",
        "public_handle": evaluator,
    }
    frame = {
        "issuer": "coordinator",
        "workspace": WORKSPACE,
        "repository": str(tmp_path),
        "attempt": cursor["attempt"],
        "goal_revision": cursor["goal_revision"],
        "assignment_sha256": assignment["sha256"],
        "role": "evaluator",
    }
    dispatch = {
        "assignment": issued,
        "frame": frame,
        "operation": operation,
        "actor": actor,
    }
    request = {"reference": operation, "bytes": canonical_json(dispatch).decode()}
    report = deepcopy(common) | {
        "schema": "aquarium.evaluator-assessment/v3",
        "assignment": assignment,
        "issued": dispatch,
        "verdict": "pass",
        "checkpoint_result": "fail" if fault == "failed-checkpoint" else "pass",
        "authority": {"effects": []},
        "criteria": [{"id": "plan", "state": "met"}],
        "findings": [],
    }
    if fault == "future-global-criterion":
        report["verdict"] = "evidence-needed"
        report["checkpoint_assessment"] = {
            "phase": "plan",
            "state": "met",
            "basis": "The plan is complete against its assigned scope.",
            "criteria": deepcopy(report["criteria"]),
        }
        report["criteria"][0].update(
            state="unverified", reason="Implementation is due in a later phase."
        )
    if fault == "missing-criteria":
        del report["criteria"]
    if fault == "wrong-actor":
        report["native"]["public_handle"] = "foreign"
    if fault == "wrong-operation":
        report["native"]["operation"] = "foreign-operation"
    if fault == "wrong-attempt":
        report["target"]["design_attempt"] = "previous-anchor"
    if fault == "wrong-basis":
        report["target"]["input_basis"] = {"digest": sha256(b"old plan")}
    if fault == "wrong-claim":
        report["target"]["check_item"] = "epic-plan-assessment-check"
    original = pin("report.json", report)
    reservations = {
        operation: {
            "assignment": issued,
            "instance": actor,
            "request": request,
            "scoped_frame": frame,
            "original": {
                "body": canonical_json(report).decode(),
                "receipt": {"reference": operation, "body_sha256": original["sha256"]},
                "instance": actor,
                "request": request,
                "media_type": "application/json",
                "status": "complete",
            },
            "settlement": {
                "request": request,
                "instance": actor,
                "ready": True,
                "basis": "current-observation",
                "operation": {
                    "reference": operation,
                    "settled": True,
                    "status": "completed",
                },
                "outputs": [],
                "modifying_descendants": [],
            },
        },
        "owned-writer": {
            "assignment": {"role": "executor", "authority": {"effects": ["work"]}},
            "instance": {
                "public_handle": evaluator
                if fault in {"retained-writer-omitted", "self-authored"}
                else "writer"
            },
            "request": {"reference": "owned-writer"},
            "scoped_frame": {"workspace": WORKSPACE, "attempt": {"session": "session"}},
        },
    }
    if fault == "unreserved-self-authored":
        del reservations[operation]
    initial = fault in {"initial-without-writers", "initial-planned-writer"}
    if initial:
        del reservations["owned-writer"]
    if fault == "anchor-planner-self-review":
        reservations["planner"] = {
            "assignment": {"role": "executor", "authority": {"effects": []}},
            "instance": {"public_handle": evaluator},
            "request": {"reference": "planner"},
            "scoped_frame": frame | {"role": "executor"},
        }
    if fault == "prior-writer-omitted":
        monkeypatch.setattr(
            "adaptive_execution.scoped_verified_journals",
            lambda *_: [
                (
                    {
                        "before": {
                            "cursor": {
                                "session": "session",
                                "selected_group": "previous",
                            }
                        },
                        "native": {"command": "item.record_many"},
                        "metadata": {"writer_handle": evaluator},
                    },
                    {},
                )
            ],
        )
    report_path = tmp_path / original["path"]
    if fault in {"missing-report", "symlink-report"}:
        report_path.unlink()
        if fault == "symlink-report":
            report_path.symlink_to(tmp_path / "assignment.json")
    if fault == "rewritten-report":
        report_path.write_bytes(b"{}")
    if fault == "missing-assignment":
        (tmp_path / "assignment.json").unlink()
    check = {
        "outcome": "pass",
        "output_digest": original["sha256"],
        "input_basis": basis,
    }
    packet = {
        "writers": [evaluator if fault == "self-authored" else "writer"],
        "_retained_roles": {"workspace": WORKSPACE, "reservations": reservations},
        "plan_assessments": {
            name: {
                "original": original,
                "evaluator": evaluator,
                "operation": operation,
                "assignment": report["assignment"],
                "design_attempt": attempt,
                "output_digest": original["sha256"],
                "input_basis": basis,
            }
        },
    }
    if fault == "missing-writers":
        del packet["writers"]
    if fault in {"empty-writers", "initial-without-writers"}:
        packet["writers"] = []
    if fault == "invalid-writers":
        packet["writers"] = [""]
    if fault == "missing-coordinator-assignment":
        del packet["plan_assessments"][name]["assignment"]
    if fault == "foreign-coordinator-assignment":
        packet["plan_assessments"][name]["assignment"] = pin(
            "foreign-assignment.json", issued
        )
    if initial:
        group = tmp_path / "group.yaml"
        group.write_bytes(b"fixture group")
        packet["working_copy_basis"] = basis
        cursor["selected_group"] = None
        observation.update(plan={"design_attempt": attempt}, remaining_activations=1)
        pair = {
            "base_key": ("task", "1", "base-digest"),
            "graph": {
                "documents": {
                    "base": {
                        "execution_group": {
                            "anchor": "record-plan",
                            "plan_inputs": [name],
                        }
                    }
                }
            },
        }
        group_key = ("fixture", "1", "group-digest")
        replacement = {
            "base_key": pair["base_key"],
            "group_key": group_key,
            "group_path": group,
        }
        client.preview_member = lambda *_, **__: {
            "key": group_key,
            "source_sha256": sha256(group.read_bytes()),
            "document": {},
        }
        monkeypatch.setattr("adaptive_execution.scoped_group_list", lambda *_: [])
        monkeypatch.setattr(
            "adaptive_execution.scoped_current_values", lambda *_: {name: check}
        )
        payload, _ = scoped_activation(
            client,
            observation,
            pair,
            replacement,
            packet,
            {"predecessor": None, "prior_work": []},
        )
        assert payload["plan"]["design_attempt"] == attempt
    elif fault not in {None, "future-global-criterion"}:
        with pytest.raises(BundleError) as error:
            scoped_plan_assessment(client, observation, packet, name, check)
        if fault in {
            "missing-writers",
            "empty-writers",
            "invalid-writers",
            "missing-coordinator-assignment",
            "foreign-coordinator-assignment",
            "unreserved-self-authored",
            "retained-writer-omitted",
            "anchor-planner-self-review",
            "prior-writer-omitted",
        }:
            assert error.value.code == "authority-required"
    else:
        scoped_plan_assessment(client, observation, packet, name, check)


@pytest.mark.parametrize(
    "ordinal,with_receipt,mode",
    [
        (0, False, "failed"),
        (0, True, "failed"),
        (1, False, "failed"),
        (1, True, "failed"),
        (0, False, "direction-only"),
        (0, False, "hidden-provider"),
    ],
)
def test_failed_review_and_direction_only_cases_leave_the_ordinal_unspent(
    monkeypatch, tmp_path, ordinal, with_receipt, mode
):
    from adaptive_execution import scoped_review_carryover

    design = {"attempt": "anchor"}
    attempt = {"attempt": "review"}
    group = {
        "execution": "group",
        "definition_digest": "definition",
        "activation_sequence": 1,
    }
    carry = {"item": "consumed-review-ordinals", "revision": 1, "value_digest": "zero"}
    history = [
        {
            "attempt": attempt,
            "lifecycle": "completed",
            "items": [{"item": "review-ordinal", "recorded": True}],
        }
    ]
    observation = {
        "workspace": WORKSPACE,
        "cursor": {"session": "s", "session_revision": 7},
    }
    client = SimpleNamespace(
        repository=tmp_path,
        group_show=lambda *_, **__: {
            "session_revision": 7,
            "truncated": False,
            "group": {
                "summary": group,
                "plan": {"design_attempt": design["attempt"], "items": [carry]},
            },
        },
    )
    receipt = {
        "attempt": attempt,
        "ordinal": ordinal,
        "operation": "call",
        "provider": "herdr",
        "candidate": "current",
    }
    original = receipt | {
        "original_result": {
            "status": "completed" if mode == "hidden-provider" else "failed"
        }
    }
    values = {
        "review-ordinal": {"kind": "integer", "value": ordinal},
        "consumed-review-ordinals": {"kind": "integer", "value": 0},
    }
    if mode != "failed":
        history[0]["items"].append({"item": "review-direction", "recorded": True})
        values.update(
            {
                "review-direction": {"kind": "choice", "value": "direction-required"},
                "review-evidence": {} if mode == "direction-only" else receipt,
            }
        )
        monkeypatch.setattr(
            "adaptive_execution.scoped_artifact", lambda _, value: value
        )
    monkeypatch.setattr(
        "adaptive_execution.scoped_history",
        lambda *args: history if len(args) > 2 else [{"attempt": design}],
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_item",
        lambda *args: {
            "value": values[args[-1]],
            "detail": {"item_revision": 1, "value_digest": "zero"},
        },
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_verified_review", lambda *_, **__: original
    )

    def carryover():
        return scoped_review_carryover(
            client,
            observation,
            [group],
            {"review_receipts": [receipt] if with_receipt else []},
        )

    if mode == "hidden-provider":
        with pytest.raises(BundleError, match="original settlement"):
            carryover()
    else:
        assert carryover() == 0


@pytest.mark.parametrize(
    "fault", [None, "no-direction", "wrong-ordinal", "wrong-successor", "wrong-outcome"]
)
@pytest.mark.parametrize(
    "direction_node",
    ["decide-user-direction", "task-direction-decision", "epic-direction-decision"],
)
def test_extra_review_reopens_the_exact_settled_user_direction(
    tmp_path, monkeypatch, fault, direction_node
):
    from adaptive_execution import scoped_review_ordinal_authority

    scope = {
        "kind": "group",
        "group_execution_id": "current-group",
        "definition_digest": "definition",
    }
    direction = {"node": direction_node, "scope": scope}
    correction = {"node": "implement", "scope": scope}
    review = {"node": "review", "scope": scope}
    rows = [
        {
            "attempt": direction,
            "trace_sequence": 1,
            "lifecycle": "completed",
            "decision": {
                "option": "stop" if fault == "no-direction" else "fix-and-review"
            },
        },
        {"attempt": correction, "trace_sequence": 2},
        {"attempt": review, "trace_sequence": 3},
    ]
    pending = {
        "native": {"command": "session.decide"},
        "before": {"cursor": {"attempt": direction}},
        "metadata": {
            "one_time_grant": "consumed-user-grant",
            "extra_review_ordinal": 6 if fault == "wrong-ordinal" else 5,
        },
    }
    state = {
        "cursor": {"attempt": {} if fault == "wrong-successor" else correction},
        "request_id": "original-result",
    }
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: rows)
    monkeypatch.setattr(
        "adaptive_execution.scoped_verified_journals", lambda *_: [(pending, state)]
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.request_from_pending", lambda value: value
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.NativeRuntimeClient.outcome",
        lambda *_: {
            "request_id": "foreign" if fault == "wrong-outcome" else "original-result"
        },
    )
    client = SimpleNamespace(repository=tmp_path, generation=3)
    observation = {"workspace": WORKSPACE}
    if fault:
        with pytest.raises(BundleError, match="exact ordinal") as error:
            scoped_review_ordinal_authority(client, observation, review, 5)
        assert error.value.code == "authority-required"
    else:
        scoped_review_ordinal_authority(client, observation, review, 5)


@pytest.mark.parametrize(
    "direction_node", ["task-direction-decision", "epic-direction-decision"]
)
@pytest.mark.parametrize(
    "source,ordinal", [("user", 5), ("coordinator", 5), ("user", None)]
)
def test_packaged_review_direction_records_only_exact_user_authority(
    monkeypatch, direction_node, source, ordinal
):
    cursor = {
        "session": "session",
        "selected_group": "group",
        "session_revision": 9,
        "attempt": {"node": direction_node, "scope": {"kind": "group"}},
    }
    observation = {
        "workspace": WORKSPACE,
        "cursor": cursor,
        "guidance": {"allowed_option_ids": ["fix-and-review"]},
    }
    node = f"group/{direction_node}"
    options = {"routes": {"fix-and-review": {"effect": "rework", "to": "writer"}}}
    pair = {
        "graph": {
            "structural": {"obligations": []},
            "documents": {
                "base": {
                    "execution_group": {"plan_inputs": ["consumed-review-ordinals"]}
                }
            },
        }
    }
    expected = {
        "workspace_uuid": WORKSPACE,
        "cursor": cursor,
        "operation": {"node": node, "digest": "op"},
    }
    data = {"option": "fix-and-review", "reason": "Correct once, then review."}
    request = {
        "command": "session.decide",
        "input": data,
        "expected": expected,
        "idempotency_key": "direction",
    }
    grant = {
        "command": "session.decide",
        "expected": expected,
        "input_digest": sha256(canonical_json(data)),
        "source": source,
        "reference": "Current direction",
        "scope": "in-scope",
        "id": "grant",
        "consumed": False,
        "review_ordinal": ordinal,
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_frame", lambda *_: (node, {"digest": "op"}, options)
    )
    monkeypatch.setattr("adaptive_execution.scoped_evidence", lambda *_: [])
    monkeypatch.setattr(
        "adaptive_execution.scoped_templates", lambda *_: {"session.decide"}
    )
    monkeypatch.setattr("adaptive_execution.scoped_group_list", lambda *_: [])
    monkeypatch.setattr(
        "adaptive_execution.scoped_review_carryover", lambda *_, **__: 4
    )
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: "settled")
    monkeypatch.setattr(
        "adaptive_native_runtime.scoped_request", lambda *args, **kwargs: args
    )

    def decide():
        return scoped_build_request(
            None,
            observation,
            pair,
            None,
            {},
            {"authorizations": [grant]},
            request,
            None,
        )[1]

    if source == "user" and ordinal == 5:
        assert decide() == {"one_time_grant": "grant", "extra_review_ordinal": 5}
    else:
        with pytest.raises(BundleError, match="exact next ordinal") as error:
            decide()
        assert error.value.code == "authority-required"


def test_reviewed_rejects_injected_ordinal_five_without_verified_carryover(monkeypatch):
    from adaptive_execution import scoped_decision_policy

    observation = {"cursor": {"attempt": {"node": "decide-review"}}, "guidance": {}}
    evidence = [
        {"detail": {"item": "review-ordinal"}, "value": {"kind": "integer", "value": 5}}
    ]
    placement = {"routes": {"reviewed": {"effect": "advance"}}}
    pair = {"graph": {"structural": {"obligations": []}}}
    request = {"input": {"option": "reviewed"}}
    monkeypatch.setattr("adaptive_execution.scoped_group_list", lambda *_: [])
    monkeypatch.setattr(
        "adaptive_execution.scoped_review_carryover", lambda *_, **__: 4
    )
    with pytest.raises(BundleError, match="not the verified ordinal") as error:
        scoped_decision_policy(
            None, observation, pair, {}, request, placement, evidence
        )
    assert error.value.code == "authority-required"


def test_provider_completion_and_not_required_need_their_original_proof(
    tmp_path, monkeypatch
):
    from adaptive_execution import scoped_verified_review

    scope = {
        "kind": "group",
        "group_execution_id": "selected",
        "definition_digest": "original",
    }
    history = [
        {
            "attempt": {"attempt": node, "node": node, "scope": scope},
            "trace_sequence": i,
            "validity": "valid",
            "lifecycle": "completed",
        }
        for i, node in enumerate(
            (
                "task-first-view-basis",
                "task-review-policy",
                "task-review-not-required",
                "task-record",
            )
        )
    ]
    history[1]["decision"] = {"option": "not-required"}
    attempt = history[-1]["attempt"]
    route = {
        "attempt": attempt,
        "candidate": sha256(b"candidate"),
        "provider": "mulgae",
        "operation": "review",
        "ordinal": 1,
        "original": {"sha256": sha256(b"original")},
    }
    original = route | {"status": "completed"}
    pins = {"policy": {}, "settlement": {}}
    values = {
        "review-evidence": route,
        "review-route-binding-check": {
            "outcome": "pass",
            "input_basis": {"digest": route["candidate"]},
            "output_digest": route["original"]["sha256"],
        },
        "policy-not-required": {},
        "first-view-evidence": {},
    }
    monkeypatch.setattr("adaptive_execution.scoped_artifact", lambda _, value: value)
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: history)
    monkeypatch.setattr(
        "adaptive_execution.handler_pinned_body",
        lambda _, ref: original if ref == route["original"] else pins.get(ref, {}),
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_item", lambda *args: {"value": values[args[-1]]}
    )
    client = SimpleNamespace(repository=tmp_path)
    with pytest.raises(BundleError, match="Mulgae publication settlement"):
        scoped_verified_review(client, {}, attempt)

    route.update(ordinal=0, status="incomplete")
    original.update(route)
    values["review-route-binding-check"]["outcome"] = "inconclusive"
    assert (
        scoped_verified_review(client, {}, attempt, allow_unconsumed=True)["ordinal"]
        == 0
    )
    with pytest.raises(BundleError, match="native review check disagree"):
        scoped_verified_review(client, {}, attempt)
    values["review-route-binding-check"]["outcome"] = "pass"

    route.update(provider="not-required", ordinal=0)
    original.update(route, status="approved", source="user", policy_basis="policy")
    with pytest.raises(BundleError, match="not-required policy"):
        scoped_verified_review(client, {}, attempt, review_route="not-required")
    pins["policy"] = {
        "candidate": route["candidate"],
        "attempt": history[2]["attempt"],
        "additional_review": "not-required",
        "first_panel": {str(i): sha256(bytes([i])) for i in range(3)},
    }
    values["policy-not-required"] = pins["policy"]
    values["first-view-evidence"] = {
        "candidate": route["candidate"],
        "reports": pins["policy"]["first_panel"],
    }
    assert (
        scoped_verified_review(client, {}, attempt, review_route="not-required")[
            "ordinal"
        ]
        == 0
    )
    with pytest.raises(BundleError, match="not-required policy"):
        scoped_verified_review(client, {}, attempt, review_route="mulgae")
    values["first-view-evidence"]["reports"] = {"unbound": sha256(b"unbound")}
    with pytest.raises(BundleError, match="not-required policy"):
        scoped_verified_review(client, {}, attempt, review_route="not-required")


def test_local_correction_requires_exact_target_and_unspent_id(monkeypatch):
    from adaptive_execution import scoped_local_correction

    cursor = {
        "session": "validation",
        "selected_group": "new-group",
        "goal_revision": 3,
    }
    grant = {
        "id": "grant",
        "source": "user",
        "reference": "local correction decision",
        "candidate": "current",
        "consumed": False,
        "target": cursor | {"node": "discover"},
    }
    packet = {"candidate": "current", "local_correction": grant}
    assert scoped_local_correction(packet, {"cursor": cursor}, {"discover"}) == grant
    for bad in ({"id": ""}, {"target": grant["target"] | {"selected_group": "prior"}}):
        with pytest.raises(
            BundleError, match="explicit ID and exact correction target"
        ):
            scoped_local_correction(
                packet | {"local_correction": grant | bad},
                {"cursor": cursor},
                {"discover"},
            )
    assert (
        scoped_local_correction(
            packet | {"consumed_grants": ["grant"]}, {"cursor": cursor}, {"discover"}
        )
        is None
    )

    from adaptive_bundles import canonical_json

    attempt = {"node": "await-user-direction", "scope": {"kind": "group"}}
    actual = cursor | {"attempt": attempt, "session_revision": 10}
    observation = {"workspace": WORKSPACE, "cursor": actual, "guidance": {}}
    data = {"target": "discover", "reason": "new direction"}
    node = "group/await-user-direction"
    expected = {
        "cursor": actual,
        "workspace_uuid": WORKSPACE,
        "operation": {"node": node, "digest": "operation"},
    }
    request = {
        "expected": expected,
        "command": "session.rework",
        "input": data,
        "idempotency_key": "replacement",
    }
    authority = {
        "command": request["command"],
        "expected": expected,
        "input_digest": sha256(canonical_json(data)),
        "source": "user",
        "reference": "declared rework",
        "scope": "in-scope",
        "consumed": False,
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_frame",
        lambda *_: (node, {"digest": "operation"}, {}),
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_templates", lambda *_: {request["command"]}
    )
    monkeypatch.setattr("adaptive_execution.scoped_active_history", lambda *_: [])
    monkeypatch.setattr("adaptive_design.scoped_manual_target", lambda *_: None)
    monkeypatch.setattr("adaptive_execution.scoped_settlement", lambda *_: "settled")
    monkeypatch.setattr("adaptive_native_runtime.scoped_request", lambda *args: args)
    pair = {"graph": {"documents": {"group": {}}}}

    def build(id_, **context):
        return scoped_build_request(
            None,
            observation,
            pair,
            None,
            {},
            packet | {"authorizations": [authority | {"id": id_}]} | context,
            request,
            None,
        )

    _, metadata = build("grant")
    assert metadata["one_time_grant"] == grant["id"]
    with pytest.raises(BundleError, match="exact local correction grant"):
        build("different")
    with pytest.raises(BundleError, match="exact local correction grant"):
        build("grant", consumed_grants=["grant"])


@pytest.mark.parametrize(
    "status,unmet,unverified,obligations",
    [
        ("satisfied", 0, 0, []),
        ("unsatisfied", 0, 0, []),
        ("unverified", 0, 0, []),
        ("satisfied", 1, 0, []),
        ("satisfied", 0, 1, []),
        ("satisfied", 0, 0, ["open"]),
    ],
)
def test_whole_epic_needs_satisfied_criteria_and_zero_open_obligations(
    status, unmet, unverified, obligations
):
    from adaptive_execution import scoped_whole_epic_results

    report = {
        "criterion_results": [{"id": "one", "status": status}],
        "unmet": unmet,
        "unverified": unverified,
        "unresolved_obligations": obligations,
    }
    if status == "satisfied" and not (unmet or unverified or obligations):
        scoped_whole_epic_results(report, ["one"])
    else:
        with pytest.raises(BundleError, match="unmet, unverified or unresolved"):
            scoped_whole_epic_results(report, ["one"])


def test_master_closeout_and_postcommit_reopen_exact_native_acceptance(
    tmp_path, monkeypatch
):
    from adaptive_bundles import canonical_json
    from adaptive_execution import scoped_master_native, scoped_postcommit_master

    def attempt(node):
        return {"scope": {"kind": "base"}, "node": node}

    current = attempt("epic-postcommit-decision")
    master = attempt("epic-master-acceptance")
    postcommit = attempt("epic-postcommit")
    decision = attempt("epic-master-decision")
    observation = {
        "workspace": WORKSPACE,
        "cursor": {
            "session": "s",
            "goal_revision": 3,
            "attempt": current,
            "session_revision": 15,
            "selected_group": "retained",
        },
    }
    original = {
        "mode": "verified-existing",
        "candidate": sha256(b"native"),
        "paths": ["record.md"],
        "tree": "a" * 40,
        "session": "s",
        "goal_revision": 3,
        "source": "user",
        "decision": "accepted",
    }
    values = {
        "master-state": "accepted",
        "closeout-resolution": original["mode"],
        "closeout-resolution-evidence": original,
        "accepted-closeout-readiness": {"outcome": "pass"},
    }
    trace = [
        {
            "attempt": value,
            "trace_sequence": i,
            "lifecycle": "completed",
            "validity": "valid",
        }
        for i, value in enumerate((master, decision, postcommit))
    ]
    trace[1]["decision"] = {"option": "accepted-verified-existing"}
    monkeypatch.setattr("adaptive_execution.scoped_history", lambda *_: trace)
    monkeypatch.setattr(
        "adaptive_execution.scoped_item", lambda *args: {"value": values[args[-1]]}
    )
    monkeypatch.setattr("adaptive_execution.scoped_artifact", lambda _, value: value)
    client = SimpleNamespace(repository=tmp_path, generation=3)
    assert scoped_master_native(client, observation) == original
    row = {
        "native": {"command": "session.complete"},
        "before": {"cursor": {"attempt": postcommit}},
        "metadata": {
            "master_closeout": {
                "mode": original["mode"],
                "acceptance_digest": sha256(canonical_json(original)),
            }
        },
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_verified_journals",
        lambda *_: [(row, {"cursor": observation["cursor"], "request_id": "native"})],
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.request_from_pending", lambda value: value
    )
    monkeypatch.setattr(
        "adaptive_native_runtime.NativeRuntimeClient.outcome",
        lambda *_: {"request_id": "native"},
    )
    packet = {"candidate": original["candidate"], "master_acceptance": original}
    assert scoped_postcommit_master(client, observation, packet) == original
    for alteration in (
        {"candidate": sha256(b"foreign")},
        {"tree": "b" * 40},
        {"paths": ["elsewhere.md"]},
        {"mode": "no-new-commit"},
    ):
        forged = packet | {"master_acceptance": original | alteration}
        restored = scoped_postcommit_master(client, observation, forged)
        assert restored == original
        with pytest.raises(BundleError, match="Exact current Master acceptance"):
            scoped_master_closeout(
                client, observation, forged, restored["mode"], postcommit=True
            )
    node = "base/epic-postcommit-decision"
    expected = {
        "workspace_uuid": WORKSPACE,
        "cursor": observation["cursor"],
        "operation": {"node": node, "digest": "operation"},
    }
    observation["guidance"] = {"allowed_option_ids": ["verified"]}
    data = {"option": "verified", "reason": "verified closeout"}
    request = {
        "command": "session.decide",
        "expected": expected,
        "input": data,
        "idempotency_key": "postcommit",
    }
    authority = {
        "command": "session.decide",
        "expected": expected,
        "input_digest": sha256(canonical_json(data)),
        "source": "user",
        "reference": "verification",
        "consumed": False,
    }
    monkeypatch.setattr(
        "adaptive_execution.scoped_frame",
        lambda *_: (node, {"digest": "operation"}, {}),
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_templates", lambda *_: {"session.decide"}
    )
    monkeypatch.setattr(
        "adaptive_execution.scoped_decision_policy", lambda *_: {"effect": "advance"}
    )
    with pytest.raises(BundleError, match="Exact current Master acceptance"):
        scoped_build_request(
            client,
            observation,
            {},
            None,
            {},
            forged | {"authorizations": [authority]},
            request,
            None,
        )
    trace[1]["decision"]["option"] = "accepted-no-new-commit"
    with pytest.raises(BundleError, match="Original native decision"):
        scoped_postcommit_master(client, observation, packet)


@pytest.mark.parametrize("drift", [None, "base", "group"])
def test_squad_validation_apply_requires_the_approved_v3_member_roster(
    tmp_path, monkeypatch, drift
):
    from contextlib import nullcontext

    import adaptive_execution as execution
    import adaptive_squad
    from adaptive_admission import installed_package, read_pair_package
    from adaptive_definitions import canonical_json, pair_key
    from adaptive_native_runtime import NativeRuntimeClient, disposition_request
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, qualification, observed, retained = retained_pair_case(
        tmp_path, "validation", "epic-squad-validation", "epic-squad"
    )
    assignment, packet = qualification["assignment"], qualification["v3_runtime"]
    work = assignment["work"]
    work.update(epic="EPIC-050", task=None)
    plan = "Approved Epic member plan"
    assignment["target"]["plan"] = plan
    record = installed_package("adaptive/reusable/epic-squad-goal-v3.yaml")
    _, _, binding = read_pair_package(record)
    base_key, group_key = pair_key(binding)
    observed.update(
        base=dict(zip(("id", "version", "digest"), base_key, strict=True)),
        lifecycle="completed",
        goal={"outcome": "achieved"},
        lifecycle_guidance={"current_terminal_disposition": True},
    )
    cursor = observed["cursor"]
    cursor["session_revision"] = 9
    observed["mutation_templates"] = [
        {
            "command": "session.start",
            "authority": "optimistic_concurrency_only",
            "preconditions": {
                key: value for key, value in cursor.items() if key != "session"
            },
        }
    ]
    workspace = observed["workspace"]
    group_execution = "00000000-0000-4000-8000-000000000009"
    member_task = "TASK-236"
    members = [{"task": member_task, "scope": "substantive"}]
    scoped_work = execution.work_identity(assignment)
    approval = {
        "source": "user",
        "decision": "approved",
        "plan": plan,
        "work": scoped_work,
        "members": members,
    }
    assignment["authority"]["user_directions"] = [approval]

    def pin(name, body):
        raw = canonical_json(body)
        (tmp_path / name).write_bytes(raw)
        return {
            "path": name,
            "bytes": len(raw),
            "sha256": sha256(raw),
            "media_type": "application/json",
        }

    receipt = {
        "task": member_task,
        "epic": work["epic"],
        "workflow": work["workflow_owner"],
        "reconciled_diff": True,
        "reconciled_identity": True,
        "commit": "a" * 40,
        "parent": "b" * 40,
        "tree": "c" * 40,
    }
    commit = pin("commit.json", receipt)
    terminal = deepcopy(observed)
    if drift == "base":
        terminal["base"]["digest"] = sha256(b"foreign Base")
    native_workspace = {"uuid": workspace}
    disposition = {
        "kind": "handed_off",
        "reference": commit["path"],
        "summary": "Verified member",
    }
    handoff = {
        "schema": "podway.output/v4",
        "command": "session.terminal_disposition",
        "workspace": native_workspace,
        "result": {
            "schema": "podway.terminal-disposition-result/v2",
            "session_id": cursor["session"],
            "session_revision": cursor["session_revision"],
            "disposition": disposition,
        },
    }
    packet["handler_member_roster"] = pin(
        "roster.json",
        {
            "plan": plan,
            "work": scoped_work,
            "members": [
                {
                    **members[0],
                    "group_execution": group_execution,
                    "terminal": pin(
                        "terminal.json",
                        {
                            "schema": "podway.output/v4",
                            "command": "session.observe",
                            "workspace": native_workspace,
                            "result": terminal,
                        },
                    ),
                    "disposition": pin("disposition.json", handoff),
                    "commit": commit,
                }
            ],
        },
    )
    packet["validation_predecessor"] = {
        "cursor": cursor,
        "approval": "approved-start",
        "task": member_task,
        "disposition_request": disposition_request(
            "session.terminal_disposition", workspace, "handed-off", cursor, disposition
        ).pending(),
    }
    expected = {
        "workspace_uuid": workspace,
        "cursor": cursor,
        "bundle_id": retained["bundle_id"],
        "operation": None,
    }
    data = {"title": "Epic Validation", "existing": "archive-disposed"}
    operation = {
        "schema": "aquarium.adaptive-apply-input/v1",
        "command": "session.start",
        "input": data,
        "idempotency_key": "start-validation",
        "expected": expected,
    }
    consent = {
        "source": "user",
        "reference": "approved-start",
        "expected": expected,
        "input_digest": sha256(canonical_json(data)),
    }
    packet["authorizations"] = [
        {
            **consent,
            "command": "session.start",
            "consumed": False,
            "members": [member_task],
        }
    ]

    client.observe = lambda **_: deepcopy(observed)

    def group_show(session, group, **fence):
        assert (session, group, fence) == (
            cursor["session"],
            group_execution,
            {"if_workspace_uuid": workspace},
        )
        return {
            "workspace": workspace,
            "session": session,
            "session_revision": cursor["session_revision"],
            "truncated": False,
            "next_page_token": None,
            "group": {
                "base_digest": base_key[2],
                "closure": {"cause": "returned"},
                "summary": {
                    "execution": group,
                    "outcome": "completed",
                    "definition_digest": sha256(b"foreign Group")
                    if drift == "group"
                    else group_key[2],
                },
            },
        }

    client.group_show = group_show
    monkeypatch.setattr(
        adaptive_squad, "scoped_squad_planning_approval", lambda *_: approval
    )
    monkeypatch.setattr(
        execution, "handler_early_ee", lambda *args, **kwargs: {"approval": approval}
    )
    monkeypatch.setattr(execution, "scoped_settlement", lambda *args: "settled")
    monkeypatch.setattr(
        execution,
        "scoped_journal_location",
        lambda *args: (tmp_path / "pending", "request.json"),
    )
    monkeypatch.setattr(
        execution, "scoped_store_lock", lambda *args: nullcontext(lambda: None)
    )
    monkeypatch.setattr(
        execution,
        "handler_git",
        lambda repo, command, *args: (receipt["commit"] + "\n").encode(),
    )
    checked_receipts = []
    monkeypatch.setattr(
        execution,
        "handler_member_git_identity",
        lambda repo, proof, member_work, task: checked_receipts.append(
            (proof, member_work, task)
        ),
    )
    monkeypatch.setattr(NativeRuntimeClient, "outcome", lambda self, native: handoff)
    sent = []

    class ReachedNativeMutation(Exception):
        pass

    def submit(self, native):
        sent.append(native)
        raise ReachedNativeMutation

    monkeypatch.setattr(NativeRuntimeClient, "execute", submit)
    if drift is None:
        with pytest.raises(ReachedNativeMutation):
            scoped_apply(
                tmp_path,
                ["definitions"],
                "epic-squad",
                qualification,
                client,
                operation,
                consent=consent,
            )
        assert checked_receipts == [(receipt, scoped_work, member_task)]
        assert len(sent) == 1 and sent[0].command == "session.start"
        assert (tmp_path / "pending/request.json").is_file()
    else:
        with pytest.raises(
            BundleError, match=f"Member roster {drift.title()} differs"
        ) as refusal:
            scoped_apply(
                tmp_path,
                ["definitions"],
                "epic-squad",
                qualification,
                client,
                operation,
                consent=consent,
            )
        assert refusal.value.code == "source-drift"
        assert not sent and not checked_receipts
        assert not (tmp_path / "pending").exists()
