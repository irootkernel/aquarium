"""Exact pair suitability and scoped checkpoint reporting."""

import copy
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, sha256
from adaptive_definitions import canonical_json, definition_id, native_document
from adaptive_preparation import prepare
from adaptive_suitability import (
    BOOTSTRAP_DIGEST_V3,
    assess_pair_report,
    qualify_prepared,
)
from test_adaptive_admission_v3_unit import package
from test_adaptive_bundles_v3_unit import initialize
from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
from test_adaptive_suitability_unit import report_for as ordinary_report


def record_dispatch(request, prepared=None):
    issued = copy.deepcopy(request["assignment"])
    issued["native"] = {
        "harness": "Codex",
        "public_handle": "synthetic-evaluator",
        "session_id": "evaluator-session",
    }
    if prepared is not None:
        prepared["target"]["suitability_assignment"] = issued
    return request | {"assignment": issued}


def report_for(request):
    return ordinary_report(request["target"]) | {
        "role": "evaluator",
        "assignment": copy.deepcopy(request["assignment"]),
        "native": copy.deepcopy(request["assignment"]["native"]),
    }


def current_prepared(path, *, reuse=False):
    repository = initialize(path)
    client = PairOracle(repository)
    value = prepare(
        repository,
        pair_assignment(repository, reuse=reuse),
        client=client,
        generation=3,
    )
    return repository, client, value["assignment"]


def test_group_adaptation_independent_assessment_and_retention(tmp_path):
    repository, client, value = current_prepared(tmp_path)
    request = qualify_prepared(repository, value, client=client, generation=3)
    assert request["status"] == "assessment-required"
    assert request["target"]["candidate"].keys() == {"base", "group", "bundle_id"}
    report = report_for(record_dispatch(request, value))
    qualified = qualify_prepared(
        repository, value, client=client, generation=3, assessment=report, retain=True
    )
    assert qualified["status"] == "qualified"
    assert (
        qualified["bootstrap"]["items"]["suitability-current"]["operation_digest"]
        == BOOTSTRAP_DIGEST_V3
    )
    assert qualified["retention"]["status"] == "resolved"
    assert (
        qualified["retention"]["group_source"]
        == Path(value["target"]["prepared_definition"]["group_path"]).read_bytes()
    )


@pytest.mark.parametrize("field", ["source_path", "group_path"])
def test_either_source_drift_refuses_current_assessment(tmp_path, field):
    repository, client, value = current_prepared(tmp_path)
    report = report_for(
        qualify_prepared(repository, value, client=client, generation=3)
    )
    path = Path(value["target"]["prepared_definition"][field])
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(BundleError, match="exact prepared pair|Exact prepared pair"):
        qualify_prepared(
            repository, value, client=client, generation=3, assessment=report
        )


def test_changed_group_cannot_reuse_bootstrap_free_base(tmp_path):
    repository, client, value = current_prepared(tmp_path)
    prepared = value["target"]["prepared_definition"]
    binding_path = Path(prepared["binding_path"])
    binding = native_document(
        binding_path.read_bytes(), "aquarium.procedure-binding/v3"
    )
    base_raw, _, original = package()
    binding["base"] = original["base"]
    binding["nodes"]["base"] = original["nodes"]["base"]
    prepared["base"] = original["base"]
    prepared["kind"] = "reuse"
    prepared["bundle_id"] = definition_id(binding)
    Path(prepared["source_path"]).write_bytes(base_raw)
    binding_path.write_bytes(canonical_json(binding))
    with pytest.raises(BundleError, match="lacks its v3 suitability bootstrap"):
        qualify_prepared(repository, value, client=client, generation=3)


def test_current_checkpoint_pass_preserves_future_product_gaps(tmp_path):
    repository, client, value = current_prepared(tmp_path)
    options = {"client": client, "generation": 3, "combined_task_plan": True}
    request = qualify_prepared(repository, value, **options)
    report = report_for(record_dispatch(request, value))
    report.update(
        verdict="evidence-needed",
        checkpoint_result="pass",
        gaps=[{"scope": "product-delivery", "reason": "Execution is future."}],
    )
    for row in report["criteria"]:
        row["status"] = "unverified"
        for part in row["parts"]:
            part["status"] = "unverified"
    accepted = qualify_prepared(repository, value, assessment=report, **options)
    assert accepted["status"] == "qualified"
    imported = accepted["bootstrap"]["artifact_evidence"]["suitability-assessment"]
    assert imported["verdict"] == "evidence-needed"
    assert all(row["status"] == "unverified" for row in imported["criteria"])
    assert accepted["bootstrap"]["items"]["suitability-verdict"] == "pass"
    for status in ("unmet", "unverified"):
        report["checkpoint_criteria"] = [
            {"id": "current-fit", "state": status, "evidence": ["gap"]}
        ]
        with pytest.raises(BundleError, match="lacks passage"):
            qualify_prepared(repository, value, assessment=report, **options)


@pytest.mark.parametrize(
    "bad",
    [
        "missing-assignment",
        "missing-role",
        "missing-native",
        "executor",
        "executor-assignment",
        "wrong-checkpoint",
        "other-assignment",
        "missing-dispatch",
        "runtime-name-only",
        "other-session",
        "other-handle",
        "writer-handle",
        "claimed-writer-handle",
    ],
)
def test_current_pair_report_needs_independent_attribution_for_bootstrap_and_retention(
    tmp_path, bad
):
    repository, client, value = current_prepared(tmp_path)
    options = {"client": client, "generation": 3}
    request = record_dispatch(qualify_prepared(repository, value, **options), value)
    report = report_for(request)
    if bad == "missing-dispatch":
        value["target"].pop("suitability_assignment")
    elif bad == "writer-handle":
        writer = value["native"]["available_handle"]
        value["target"]["suitability_assignment"]["native"]["public_handle"] = writer
        report["assignment"]["native"]["public_handle"] = writer
        report["native"]["public_handle"] = writer
    elif bad == "claimed-writer-handle":
        report["public_handle"] = value["native"]["available_handle"]
    elif bad == "runtime-name-only":
        report["native"] = {"harness": "Codex"}
    elif bad == "other-session":
        report["native"]["session_id"] = "unrelated-session"
    elif bad == "other-handle":
        report["native"]["public_handle"] = "unrelated-evaluator"
    elif bad.startswith("missing-"):
        report.pop(bad.removeprefix("missing-"))
    elif bad == "executor":
        report["role"] = "executor"
    elif bad == "executor-assignment":
        report["assignment"] = report["assignment"] | {"role": "executor"}
    elif bad == "wrong-checkpoint":
        report["checkpoint"] = "post-execution"
    else:
        report["assignment"] = report["assignment"] | {
            "instructions": "Different dispatch."
        }
    for retain in (False, True):
        with pytest.raises(BundleError, match="independent Evaluator"):
            qualify_prepared(
                repository, value, assessment=report, retain=retain, **options
            )
    assert not list(repository.glob("**/.local/*/binding.json"))


def test_unknown_evaluator_identity_needs_independent_dispatch_reference(tmp_path):
    repository, client, value = current_prepared(tmp_path)
    options = {"client": client, "generation": 3}
    request = qualify_prepared(repository, value, **options)
    native = {
        "harness": "Codex",
        "public_handle": "unknown",
        "session_id": "unknown",
        "lifecycle": "dispatched",
        "dispatch_reference": "Coordinator dispatch log for the independent Evaluator",
    }
    for invalid in (
        {"harness": "Codex"},
        {key: val for key, val in native.items() if key != "dispatch_reference"},
        native | {"lifecycle": "not-dispatched"},
        native | {"assigned_agent": value["native"]["available_handle"]},
    ):
        issued = request["assignment"] | {"native": invalid}
        value["target"]["suitability_assignment"] = issued
        report = report_for(request | {"assignment": issued})
        # A report-supplied reference cannot replace the Coordinator's record.
        report["native"]["dispatch_reference"] = native["dispatch_reference"]
        with pytest.raises(BundleError, match="independent Evaluator"):
            qualify_prepared(repository, value, assessment=report, **options)
    assert not list(repository.glob("**/.local/*/binding.json"))

    issued = request["assignment"] | {"native": native}
    value["target"]["suitability_assignment"] = issued
    report = report_for(request | {"assignment": issued})
    qualified = qualify_prepared(
        repository, value, assessment=report, retain=True, **options
    )
    assert qualified["status"] == "qualified"
    assert qualified["retention"]["status"] == "resolved"
    imported = qualified["bootstrap"]["artifact_evidence"]["suitability-assessment"]
    assert (
        imported["native"]["public_handle"]
        == imported["native"]["session_id"]
        == "unknown"
    )


def test_unknown_evaluator_refuses_conflicting_dispatch_and_handle_aliases(tmp_path):
    repository, client, value = current_prepared(tmp_path)
    writer = value["native"]
    writer["dispatch_reference"] = "writer-dispatch"
    request = qualify_prepared(repository, value, client=client, generation=3)
    issued = request["assignment"] | {
        "native": {
            "harness": "Codex",
            "public_handle": "unknown",
            "session_id": "unknown",
            "lifecycle": "dispatched",
            "dispatch_reference": "independent-evaluator-dispatch",
            "delivery_handle": "evaluator-delivery",
        },
    }
    request["assignment"] = issued
    target = request["target"]
    accepted = report_for(request)
    accepted["dispatch_reference"] = issued["native"]["dispatch_reference"]
    accepted["delivery_handle"] = issued["native"]["delivery_handle"]
    assert assess_pair_report(accepted, target, expected_assignment=issued) == accepted

    for field, conflict in (
        ("dispatch_reference", writer["dispatch_reference"]),
        ("dispatch_reference", "unrelated-dispatch"),
        ("available_handle", writer["available_handle"]),
        ("delivery_handle", "unrelated-delivery"),
        ("agent_handle", "unexpected-evaluator"),
        ("handle", writer["available_handle"]),
    ):
        for inside_native in (False, True):
            report = copy.deepcopy(accepted)
            location = report["native"] if inside_native else report
            location[field] = conflict
            with pytest.raises(BundleError, match="independent Evaluator"):
                assess_pair_report(report, target, expected_assignment=issued)

    issued["native"]["agent_handle"] = writer["available_handle"]
    with pytest.raises(BundleError, match="independent Evaluator"):
        assess_pair_report(report_for(request), target, expected_assignment=issued)


def test_qualify_wrapper_reports_both_retained_sources(tmp_path, monkeypatch, capsys):
    import json
    import sys

    import qualify_adaptive_procedure

    repository, client, value = current_prepared(tmp_path)
    request = record_dispatch(
        qualify_prepared(repository, value, client=client, generation=3), value
    )
    assignment, report = tmp_path / "assignment.json", tmp_path / "report.json"
    assignment.write_text(json.dumps(value))
    report.write_text(json.dumps(report_for(request)))
    monkeypatch.setattr(
        "adaptive_admission.NativeClient",
        lambda repo, executable, *, generation: client,
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "qualify_adaptive_procedure.py",
            "--repository",
            str(repository),
            "--podway",
            "synthetic",
            "--generation",
            "3",
            "--assignment",
            str(assignment),
            "--assessment",
            str(report),
            "--retain",
        ],
    )
    assert qualify_adaptive_procedure.main() == 0
    retained = json.loads(capsys.readouterr().out)["retention"]
    for member in ("source", "group_source"):
        assert set(retained[member]) == {"sha256", "byte_size"}


def test_exact_known_pair_keeps_existing_checkpoints(tmp_path):
    repository, client, value = current_prepared(tmp_path, reuse=True)
    result = qualify_prepared(repository, value, client=client, generation=3)
    assert result["status"] == "qualified-known"
    assert result["bootstrap"] is None
    assert (
        sha256(package()[1]) == result["target"]["candidate"]["group"]["source_sha256"]
    )
