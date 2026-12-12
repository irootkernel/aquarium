"""Synthetic adapter controls, never installed/native-agent acceptance."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_podway_upgrade_unit as podway_tests

environment = podway_tests.environment
upgrade = podway_tests.upgrade

VM = Path(__file__).resolve().parents[1] / "vm"
sys.path.insert(0, str(VM))
sys.path.insert(0, str(VM / "recipes"))
import manual_cases
import native_observation
import run_acceptance


def test_squad_channel_registry_carries_migrated_squad_cases():
    suites = json.loads((VM / "host_suites.json").read_text())["suites"]
    assert len(suites) == 19
    for retired in (
        "haepari-combination",
        "role-foundations",
        "epic-squad",
        "epic-role-procedures",
    ):
        assert retired not in suites
    assert "single-host-qualification" in suites
    assert "four-host-qualification" in suites
    assert "haeryong-adoption" in suites
    channel_cases = json.loads((VM / "fixtures/squad-channel/cases.json").read_bytes())
    suite = suites["squad-channel"]
    assert suite["modes"] == ["manual"]
    assert suite["environment_profile"] == "podway-candidate"
    assert set(suite["manual"]["required_scenarios"]) == set(channel_cases["cases"])
    for migrated in (
        "correction-seams",
        "negative-evidence",
        "candidate-finalization-recovery",
        "rendered-ui-consumer",
        "resume-review-evidence",
    ):
        assert migrated in channel_cases["cases"]
        assert f"results/squad-channel/{migrated}.json" in suite["required_outputs"]
    assert channel_cases["cases"]["rendered-ui-consumer"] == [
        "unchanged-filter-and-transition-reuse",
        "changed-transition-destination-focus-state",
        "browser-unavailable-before-and-during",
        "documentation-no-impact",
        "stale-or-authored-capture-refused",
    ]
    assert (
        "invalid-inventory-preserved-on-stage-failure"
        in channel_cases["cases"]["correction-seams"]
    )
    assert (
        "native-ee-no-channel-before-herdr"
        in channel_cases["cases"]["mixed-channel-delivery"]
    )
    assert (
        "first-due-herdr-creates-invocation-channel"
        in channel_cases["cases"]["mixed-channel-delivery"]
    )
    assert (
        "results/podway-upgrade/result.json"
        in suites["podway-upgrade"]["required_outputs"]
    )
    # M1: Verify 1:1 structured traceability for all retired epic-squad + epic-role-procedures groups.
    consolidated = channel_cases["consolidated_from"]
    for retired_group in (
        "epic-squad:native-multitask",
        "epic-squad:operation-recovery",
        "epic-squad:integration-closeout",
        "epic-squad:handler-continuity",
        "epic-squad:mixed-correction-commit",
        "epic-squad:mixed-recovery",
        "epic-squad:correction-seams",
        "epic-squad:negative-evidence",
        "epic-squad:candidate-finalization-recovery",
        "epic-role-procedures:rendered-ui-consumer",
    ):
        assert retired_group in consolidated
        entry = consolidated[retired_group]
        assert entry["case"] in channel_cases["cases"]
        assert set(entry["checks"]) <= set(channel_cases["cases"][entry["case"]])
    # F2: Verify 100% 1:1 accounting of all 6 retired epic-role-procedures groups (36 exact original keys).
    expected_role_groups = {
        "handler-admission-and-roles": {
            "exact-packaged-both",
            "independent-te-continuity-ee",
            "bounded-to-so",
            "no-task-phase",
            "host-denial-held",
            "foreign-and-busy-refused",
        },
        "planning-member-validation": {
            "exact-approved-start-and-begin",
            "uncertain-begin-no-double-start",
            "exact-member-commit",
            "substantive-roster-gate",
            "qualified-validation-successor",
            "actual-closeout-acceptance",
        },
        "criteria-and-roadmap-promotion": {
            "superseded-citation-refused",
            "resolved-current-citation",
            "roadmap-only-git-original",
            "exact-postimage-record-commit",
            "unchanged-ee-zero-dispatch",
            "verified-live-and-historical-proof",
            "unexpected-drift-held",
        },
        "verification-and-review-reuse": {
            "first-independent-integration",
            "selected-technical-route",
            "same-target-no-repeat",
            "changed-missing-unknown-due",
            "receipt-input-delta",
            "shared-identity-checked",
            "herdr-original-ordinal-recovery",
        },
        "rendered-ui-consumer": {
            "unchanged-filter-and-transition-reuse",
            "changed-transition-destination-focus-state",
            "browser-unavailable-before-and-during",
            "documentation-no-impact",
            "stale-or-authored-capture-refused",
        },
        "retained-and-opt-out-upgrade": {
            "released-retained-baseline",
            "preserved-retained-role-and-source",
            "opt-out-no-podway",
            "isolated-fresh-gen2",
            "consumer-restoration",
        },
    }
    assert set(upgrade.CONSOLIDATED_ROLE_PROCEDURE_GROUPS) == set(expected_role_groups)
    total_keys = 0
    for group, expected_keys in expected_role_groups.items():
        actual_map = upgrade.CONSOLIDATED_ROLE_PROCEDURE_GROUPS[group]
        assert set(actual_map) == expected_keys
        assert all(isinstance(v, str) and ":" in v for v in actual_map.values())
        total_keys += len(actual_map)
    assert total_keys == 36


def test_podway_upgrade_preserves_invalid_inventory_on_consumer_cleanup(
    environment, monkeypatch
):
    context, _state, binary, results, _run, skills = environment
    monkeypatch.setattr(upgrade.lib, "finish", podway_tests.finish)
    monkeypatch.setattr(upgrade.lib, "RECORDED_INVENTORIES", {})
    assert upgrade.run(context, "prepare", skills, suite="podway-upgrade") == 0
    binary.write_bytes(b"candidate")
    assert upgrade.run(context, "candidate", skills, suite="podway-upgrade") == 0
    invalid = b'{"inventories": {"original-failed-cleanup":'
    (results / "inventories.json").write_bytes(invalid)
    assert (
        upgrade.run(
            context,
            "consumer-cleanup",
            lambda _stage: pytest.fail(
                "invalid history must be refused before writer observation"
            ),
            suite="podway-upgrade",
        )
        == 2
    )
    assert (results / "inventories.json").read_bytes() == invalid


def test_manual_cases_publish_preserves_malformed_inventory_file(tmp_path):
    invalid = b'{"inventories": {"original":'
    target = tmp_path / "inventories.json"
    target.write_bytes(invalid)
    with pytest.raises(manual_cases.lib.RecipeError, match="Preserve the original"):
        manual_cases.publish(target, {"before": [], "candidate": [], "after": []})
    assert target.read_bytes() == invalid


def test_existing_handle_capture_uses_public_reader_and_preserves_original(
    tmp_path, monkeypatch
):
    repository = tmp_path / "fixture"
    repository.mkdir()
    (repository / "product.txt").write_text("original product")
    output = tmp_path / "capture.json"
    calls = []
    monkeypatch.setattr(
        run_acceptance, "guest_guard", lambda uuid: calls.append(("guard", uuid))
    )
    observation = {
        "schema": "aquarium.vm-native-observation/v1",
        "root": {"id": "existing"},
        "descendants": [],
    }
    monkeypatch.setattr(
        native_observation,
        "collect",
        lambda codex, cwd, handle: (
            calls.append((codex, cwd, handle)) or dict(observation)
        ),
    )
    argv = [
        "--codex",
        "codex",
        "--cwd",
        str(repository),
        "--thread-id",
        "existing",
        "--expected-guest-uuid",
        "guest",
        "--candidate",
        "a" * 40,
        "--case",
        "operation-recovery",
        "--output",
        str(output),
    ]
    assert native_observation.main(argv) == 0
    captured = json.loads(output.read_text())
    assert captured["root"] == observation["root"]
    assert captured["candidate"] == "a" * 40
    assert set(captured["product_image"]) == {"product.txt"}
    assert calls == [("guard", "guest"), ("codex", repository, "existing")]
    original = output.read_bytes()
    with pytest.raises(run_acceptance.GateError):
        native_observation.main(argv)
    assert output.read_bytes() == original
    assert (
        len(calls) == 3
    )  # Second call verifies guest identity, but never reads another operation.


def test_agy_native_observer_headless_syntax_fallback_redaction_and_db_refusal(
    tmp_path, monkeypatch
):
    argv_plan = native_observation.agy_headless_argv(
        "/usr/local/bin/agy", "inspect status", mode="plan", allow_plan_mcp=True
    )
    assert argv_plan == [
        "/usr/local/bin/agy",
        "-p=inspect status",
        "--output-format=stream-json",
        "--mode=plan",
        "--dangerously-skip-permissions",
    ]
    argv_auto = native_observation.agy_headless_argv(
        "/usr/local/bin/agy", "inspect status", mode="auto"
    )
    assert argv_auto == [
        "/usr/local/bin/agy",
        "-p=inspect status",
        "--output-format=stream-json",
        "--mode=auto",
        "--dangerously-skip-permissions",
    ]

    invocations = []

    def fake_run(argv, **kwargs):
        invocations.append(argv)
        if "--mode=plan" in argv:
            return SimpleNamespace(
                returncode=1,
                stdout="",
                stderr="plan mode blocked",
            )
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"type": "result", "thinking": "secret", "ok": True})
            + "\n",
            stderr="",
        )

    monkeypatch.setattr(native_observation.subprocess, "run", fake_run)
    outcome = native_observation.run_agy_headless(
        "/usr/local/bin/agy", tmp_path, "run smoke"
    )
    assert outcome["effective_mode"] == "auto"
    assert outcome["exit_code"] == 0
    assert len(invocations) == 2
    assert outcome["fallback"]["events"] == [{"type": "result", "ok": True}]

    conv = tmp_path / "conv-123"
    (conv / ".system_generated/logs").mkdir(parents=True)
    (conv / ".system_generated/subagents").mkdir(parents=True)
    (conv / ".system_generated/swarm").mkdir(parents=True)
    (conv / ".system_generated/logs/transcript.jsonl").write_text(
        json.dumps({"role": "assistant", "thinking": "hidden", "text": "visible"})
        + "\n"
        + json.dumps({"type": "thinking", "text": "private"})
        + "\n",
        encoding="utf-8",
    )
    (conv / ".system_generated/subagents/sub-1.json").write_text(
        json.dumps({"id": "sub-1", "reasoning": "hidden", "status": "done"}),
        encoding="utf-8",
    )
    (conv / ".system_generated/swarm/swarm.json").write_text(
        json.dumps({"id": "swarm-1", "thought": "hidden"}),
        encoding="utf-8",
    )
    (conv / ".system_generated/swarm/board.jsonl").write_text(
        json.dumps({"seq": 1, "agent": "to-1", "text": "done"}) + "\n",
        encoding="utf-8",
    )
    observed = native_observation.collect_agy(conv)
    assert observed["host"] == "agy"
    assert observed["transcript"] == [
        {"role": "assistant", "text": "visible"},
        {"type": "thinking", "redacted": True},
    ]
    assert observed["subagents"] == {"sub-1.json": {"id": "sub-1", "status": "done"}}
    assert observed["swarm"]["swarm.json"] == {"id": "swarm-1"}
    assert observed["swarm"]["board.jsonl"] == [
        {"seq": 1, "agent": "to-1", "text": "done"}
    ]

    auth_dir = tmp_path / "auth"
    auth_dir.mkdir()
    with pytest.raises(native_observation.ObservationError, match="auth/history"):
        native_observation.collect_agy(auth_dir)
    with pytest.raises(native_observation.ObservationError, match="auth/history"):
        native_observation._safe_agy_file(conv, "history.sqlite3")
