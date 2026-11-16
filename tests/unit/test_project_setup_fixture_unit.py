"""Source-only fixture and evidence boundaries; installed skill cases are manual."""

import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from types import MethodType, SimpleNamespace
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/vm/recipes"))
sys.path.insert(0, str(ROOT / "plugins/aquarium/skills/test-setup/scripts"))
import inspect_testing
import project_setup as suite
import setup_fixture


@pytest.mark.parametrize("name", setup_fixture.projects(ROOT))
def test_disposable_project_has_retained_git_identity(tmp_path, name):
    destination = tmp_path.resolve() / name
    row = setup_fixture.seed(ROOT, destination, name)
    assert (
        subprocess.check_output(
            ["git", "-C", str(destination), "rev-parse", "HEAD"],
            text=True,
            env=setup_fixture.git_environment(),
        ).strip()
        == row["head"]
    )
    assert not subprocess.check_output(
        ["git", "-C", str(destination), "status", "--porcelain"],
        env=setup_fixture.git_environment(),
    )
    original = {
        p.relative_to(destination): p.read_bytes()
        for p in destination.rglob("*")
        if p.is_file()
    }
    with pytest.raises(ValueError, match="preserve"):
        setup_fixture.seed(ROOT, destination, name)
    assert original == {
        p.relative_to(destination): p.read_bytes()
        for p in destination.rglob("*")
        if p.is_file()
    }


def test_symlinked_ancestor_refused_before_fixture_write(tmp_path):
    alias = tmp_path / "alias"
    actual = tmp_path / "actual"
    actual.mkdir()
    alias.symlink_to(actual, target_is_directory=True)
    with pytest.raises(ValueError, match="physical"):
        setup_fixture.seed(ROOT, alias / "project", "existing")
    assert list(actual.iterdir()) == []


@pytest.mark.parametrize(
    "name,languages",
    [
        ("existing", ["python"]),
        ("polyglot", ["python", "rust"]),
        ("planning-only", []),
        ("fresh-adoption", ["python"]),
        ("docs-bootstrap", ["python"]),
    ],
)
def test_real_inspector_distinguishes_product_inputs_without_executing_them(
    tmp_path, name, languages
):
    root = tmp_path.resolve() / name
    setup_fixture.seed(ROOT, root, name)
    result = inspect_testing.inspect_repository(root)
    assert result["detected_languages"] == languages
    assert result["semantic_scope"] == "not_evaluated"
    if name == "existing":
        assert result["structural_status"] == "conforming"
    elif name == "planning-only":
        assert result["structural_status"] != "conforming"
        assert not (root / "Makefile").exists()
        assert not (root / "tests").exists()
    elif name == "polyglot":
        assert result["structural_status"] != "conforming"
        assert (root / "native/src/lib.rs").is_file()
    else:
        assert (root / "greet.py").is_file()
        assert not (root / "mise.toml").exists()
        if name == "docs-bootstrap":
            assert not (root / "docs").exists()


def test_toolchain_inspection_preserves_missing_pin_and_native_roles(tmp_path):
    scripts = ROOT / "plugins/aquarium/skills/dev-setup/scripts"
    spec = importlib.util.spec_from_file_location(
        "project_setup_tool_inspector", scripts / "inspect_tools.py"
    )
    inspector = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inspector)
    for name in ("polyglot", "scoped-failure"):
        root = tmp_path.resolve() / name
        setup_fixture.seed(ROOT, root, name)
        original = (root / "mise.toml").read_bytes()
        with (
            mock.patch.object(inspector.shutil, "which", return_value=None),
            mock.patch.object(
                inspector,
                "run_command",
                side_effect=AssertionError("no executable selected"),
            ),
        ):
            result = inspector.inspect_project_toolchains(root, 1)
        assert (root / "mise.toml").read_bytes() == original
        declarations = {row["tool"]: row for row in result["declarations"]}
        if name == "polyglot":
            assert declarations["python"]["versions"] == ["3.13.2", "3.12.9"]
        else:
            assert declarations["python"]["versions"] == ["99.0.0"]


def test_docs_cli_discovers_existing_ids_without_moving_authorities(tmp_path):
    root = tmp_path.resolve() / "existing"
    setup_fixture.seed(ROOT, root, "existing")
    before = (root / "docs/roadmap/README.md").read_bytes()
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-I",
            str(ROOT / "plugins/aquarium/skills/docs-setup/scripts/inspect_docs.py"),
            "--repository",
            str(root),
        ],
        capture_output=True,
        text=True,
        check=False,
        env=setup_fixture.git_environment(),
    )
    document = json.loads(result.stdout)
    assert result.returncode == 0
    assert document["structural_status"] == "nonconforming"
    assert {row["code"] for row in document["findings"]} == {
        "documentation_role_missing"
    }
    epic = document["roadmaps"][0]["epics"][0]
    assert epic["id"] == "EPIC-701"
    assert epic["tasks"][0]["id"] == "TASK-702"
    assert (root / "docs/roadmap/README.md").read_bytes() == before
    assert not (root / "roadmap").exists()


def test_explicit_development_manifest_normalizes_only_named_roots(tmp_path):
    worlds = tmp_path.resolve()
    for name in ("existing", "polyglot"):
        setup_fixture.seed(ROOT, worlds / name, name)
    manifest = worlds / "development-bundle.json"
    shutil.copyfile(
        ROOT / "tests/vm/fixtures/project-setup/development-bundle.json", manifest
    )
    command = [
        sys.executable,
        "-B",
        "-I",
        str(
            ROOT
            / "plugins/aquarium/skills/dev-setup-bundle/scripts/normalize_manifest.py"
        ),
        "--manifest",
        str(manifest),
    ]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        env=setup_fixture.git_environment(),
    )
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["shared_tools"] == ["sanho"]
    assert result["required_global_mcp"] == []
    assert [row["repository"] for row in result["targets"]] == [
        str(worlds / name) for name in ("existing", "polyglot")
    ]
    assert all(row["tools"] == ["sanho"] for row in result["targets"])


@pytest.fixture
def context(tmp_path, monkeypatch):
    import guest_main

    root = tmp_path.resolve()
    results = root / "results/project-setup"
    results.mkdir(parents=True)
    home = root / "home"
    consumer = home / ".aquarium"
    consumer.mkdir(parents=True)
    (consumer / "state").write_text("candidate state\n")
    ctx = SimpleNamespace(
        root=root,
        checkout=ROOT,
        home=home,
        inputs={"candidate": {"git_sha": "a" * 40}},
        valid_identity=True,
        scope_roots=lambda: [("user-global", consumer, ".aquarium")],
        profile_digest=lambda _: "b" * 64,
    )
    ctx.snapshot = MethodType(guest_main.Context.snapshot, ctx)
    skills = {
        "comparisons": {"all_passed": True},
        "effective_configuration": {
            "marketplaces": {"fixture": "candidate"},
            "installed_plugin": {"version": "candidate"},
        },
        "scopes": [{"scope": "codex-rules", "sha256": "c" * 64}],
    }

    def identity(*args, **kwargs):
        return {
            **copy.deepcopy(skills),
            "comparisons": {"all_passed": ctx.valid_identity},
        }

    monkeypatch.setattr(guest_main, "skill_identity_document", identity)
    monkeypatch.setattr(suite.lib, "verify_guest_identity", dict)
    monkeypatch.setattr(suite.lib, "verify_sealed_inputs", lambda _: {})
    monkeypatch.setattr(suite.lib, "guard", lambda _: {})
    monkeypatch.setattr(suite.lib, "results_directory", lambda _: results)
    monkeypatch.setattr(suite.lib, "RECORDED_INVENTORIES", {})
    return ctx, results


def read(path):
    return json.loads(path.read_text())


def originals(results, case):
    directory = results / "cases" / case
    directory.mkdir(parents=True, exist_ok=True)
    for name in suite.MEMBERS:
        (directory / name).write_text(
            json.dumps(
                {
                    "candidate_sha": "a" * 40,
                    "observations": ["synthetic source-only observation"],
                }
            )
        )


def prepared(context):
    ctx, results = context
    assert suite.run(ctx, "ready") == 0
    assert suite.run(ctx, "prepare") == 0
    originals(results, "released-baseline")
    assert suite.run(ctx, "candidate") == 0
    return ctx, results


def declare(context):
    ctx, results = context
    installed = read(results / "candidate.json")
    declaration = {
        key: installed[key] for key in ("candidate_sha", "inventory", "state")
    }
    declaration["approved_changes"] = []
    (results / "retained-state.json").write_text(json.dumps(declaration))
    shutil.rmtree(ctx.root / "project-setup-worlds")
    return declaration


def test_wrong_guest_identity_precedes_writes(tmp_path, monkeypatch):
    def refuse():
        raise suite.lib.IdentityError("wrong guest")

    monkeypatch.setattr(suite.lib, "verify_guest_identity", refuse)
    with pytest.raises(suite.lib.IdentityError):
        suite.run(SimpleNamespace(root=tmp_path / "absent"), "ready")
    assert list(tmp_path.iterdir()) == []


def test_prepare_identity_failure_is_recoverable_without_partial_worlds(context):
    ctx, results = context
    ctx.valid_identity = False
    assert suite.run(ctx, "prepare") == 2
    assert not (ctx.root / "project-setup-worlds").exists()
    failed = (results / "captures/prepare/initial.json").read_bytes()
    ctx.valid_identity = True
    assert suite.run(ctx, "prepare", "corrected") == 0
    assert (results / "captures/prepare/initial.json").read_bytes() == failed
    assert len(read(results / "prepare.json")["attempts"]) == 2
    worlds = Path(read(results / "prepare.json")["worlds"])
    assert not (worlds / "main/fresh-adoption/mise.toml").exists()
    assert not (worlds / "main/docs-bootstrap/docs").exists()
    assert (worlds / "main/docs-bootstrap/greet.py").is_file()
    assert (worlds / "bundle/development-bundle.json").is_file()
    (worlds / "main/existing/README.md").write_text("changed main case")
    for group in (
        "bundle",
        "standalone-dev",
        "standalone-docs",
        "standalone-tests",
        "migration",
    ):
        assert (
            worlds / group / "existing/README.md"
        ).read_text() != "changed main case"
    selected = (results / "prepare.json").read_bytes()
    assert suite.run(ctx, "prepare", "corrected") == 2
    assert (results / "prepare.json").read_bytes() == selected


@pytest.mark.parametrize("invalid", ["", "{}", "not-json", '{"candidate_sha":"wrong"}'])
def test_candidate_refuses_invalid_baseline_records_and_recovers(context, invalid):
    ctx, results = context
    assert suite.run(ctx, "prepare") == 0
    originals(results, "released-baseline")
    observation = results / "cases/released-baseline/observation.json"
    observation.write_text(invalid)
    assert suite.run(ctx, "candidate") == 2
    assert observation.read_text() == invalid
    originals(results, "released-baseline")
    assert suite.run(ctx, "candidate", "corrected") == 0
    assert read(results / "captures/candidate/initial.json")["outcome"] == "incomplete"


@pytest.mark.parametrize("phase", ["consumer-final", "consumer-cleanup"])
def test_current_candidate_identity_required_after_installation(context, phase):
    ctx, results = prepared(context)
    declare(context)
    if phase == "consumer-cleanup":
        assert suite.run(ctx, "consumer-final") == 0
    ctx.valid_identity = False
    assert suite.run(ctx, phase) == 2
    assert read(results / f"{phase}.json")["outcome"] == "incomplete"
    assert "installed skills" in read(results / f"{phase}.json")["problem"]


def test_retained_state_world_removal_and_concrete_delta_requirements(context):
    ctx, results = prepared(context)
    installed = read(results / "candidate.json")
    declaration = {
        key: installed[key] for key in ("candidate_sha", "inventory", "state")
    }
    declaration["approved_changes"] = []
    (results / "retained-state.json").write_text(json.dumps(declaration))
    assert suite.run(ctx, "consumer-final") == 2
    assert (
        "run-owned project worlds remain"
        in read(results / "consumer-final.json")["violations"]
    )
    shutil.rmtree(ctx.root / "project-setup-worlds")
    (ctx.home / ".aquarium/state").write_text("approved new state\n")
    declaration["inventory"][0]["sha256"] = hashlib.sha256(
        b"approved new state\n"
    ).hexdigest()
    (results / "retained-state.json").write_text(json.dumps(declaration))
    assert suite.run(ctx, "consumer-final", "unapproved") == 2
    declaration["approved_changes"] = [
        {
            "installation_scope": "user-global",
            "relative_path": ".aquarium/state",
            "approval_reference": "synthetic explicit change approval",
        }
    ]
    (results / "retained-state.json").write_text(json.dumps(declaration))
    assert suite.run(ctx, "consumer-final", "approved") == 0
    assert suite.run(ctx, "consumer-cleanup") == 0
    assert read(results / "consumer-cleanup.json")["observable_cleanup"] == "verified"
    assert read(results / "result.json")["consumer_cleanup"] == "unverified"


def test_cleanup_failure_and_incremental_staging_keep_originals_and_outputs(context):
    ctx, results = prepared(context)
    declare(context)
    assert suite.run(ctx, "consumer-final") == 0
    (ctx.home / ".aquarium/leftover").write_text("temporary effect")
    assert suite.run(ctx, "consumer-cleanup") == 2
    original_failure = (results / "captures/consumer-cleanup/initial.json").read_bytes()
    (ctx.home / ".aquarium/leftover").unlink()
    assert suite.run(ctx, "consumer-cleanup", "corrected") == 0
    assert (
        results / "captures/consumer-cleanup/initial.json"
    ).read_bytes() == original_failure
    for case in suite.CASES:
        originals(results, case)
    (results / "cases/planning-only/after.json").unlink()
    assert suite.run(ctx, "stage-evidence") == 2
    first = (results / "staging/initial/planning-only.tar").read_bytes()
    assert read(results / "evidence/planning-only.manifest.json")[
        "missing_required"
    ] == ["after.json"]
    originals(results, "planning-only")
    assert suite.run(ctx, "stage-evidence", "corrected") == 0
    assert (results / "staging/initial/planning-only.tar").read_bytes() == first
    assert any(
        row["outcome"] == "incomplete"
        for row in read(results / "result.json")["history"]
    )
    with tarfile.open(results / "history.tar") as archive:
        names = archive.getnames()
        assert "captures/consumer-cleanup/initial.json" in names
        assert "staging/initial/planning-only.tar" in names
    registry = read(ROOT / "tests/vm/host_suites.json")["suites"][suite.SUITE]
    assert all((ctx.root / path).is_file() for path in registry["required_outputs"])
    spec = importlib.util.spec_from_file_location(
        "project_setup_host_bundle", ROOT / "tests/vm/host_bundle.py"
    )
    bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bundle)
    bundle.validate_suite(
        suite.SUITE, registry, {registry["manual"]["scenario_document"]}
    )
    assert set(registry["manual"]["required_scenarios"]) == set(suite.CASES)
    assert read(results / "result.json")["consumer_cleanup"] == "unverified"
    assert read(results / "stage-evidence.json")["outcome"] == "pass"


def test_invalid_inventory_history_is_preserved_before_snapshot(context):
    ctx, results = context
    path = results / "inventories.json"
    for value in (
        '{"schema":"wrong","inventories":{}}',
        '{"schema":"aquarium.vm-suite-inventories/v1","inventories":[]}',
    ):
        path.write_text(value)
        assert suite.run(ctx, "prepare") == 2
        assert path.read_text() == value
        assert not (ctx.root / "project-setup-worlds").exists()


@pytest.mark.parametrize("relative", ["cases", "cases/released-baseline", "evidence"])
def test_evidence_symlink_ancestors_never_open_external_bytes(
    context, relative, monkeypatch
):
    ctx, results = context
    outside = ctx.root / "outside"
    outside.mkdir()
    (outside / "observation.json").write_text("private sentinel")
    link = results / relative
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(outside, target_is_directory=True)
    original = Path.read_text

    def spy(path, *args, **kwargs):
        assert not path.resolve().is_relative_to(outside)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", spy)
    assert suite.run(ctx, "stage-evidence") == 2
    assert not (results / "staging").exists()


def test_git_fixture_checks_ignore_host_redirects(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "wrong.git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "wrong-index"))
    root = tmp_path.resolve() / "fresh-adoption"
    row = setup_fixture.seed(ROOT, root, "fresh-adoption")
    assert (
        subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            env=setup_fixture.git_environment(),
            text=True,
        ).strip()
        == row["head"]
    )
    assert not (tmp_path / "wrong-index").exists()


def test_managed_driver_dispatches_capture_without_installation(context, monkeypatch):
    import guest_main

    ctx, results = context
    monkeypatch.setattr(guest_main, "Context", lambda: ctx)
    monkeypatch.setenv("HAEPARI_PARENT_CONTEXT", "synthetic managed boundary")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "guest_main.py",
            "--suite",
            "project-setup",
            "--phase",
            "ready",
            "--capture",
            "dispatch",
        ],
    )
    assert guest_main.main() == 0
    assert (results / "captures/ready/dispatch.json").is_file()
    assert read(results / "ready.json")["functional_cases"] == "unverified"


def synthetic_manual_assessment(results):
    """Possible future original manual report; no actual VM/manual truth is asserted."""
    return {
        "candidate_sha": "a" * 40,
        "cleanup_capture": read(results / "consumer-cleanup.json")["selected_capture"],
        "consumer_cleanup": "verified",
        "coverage": "full",
        "observer": "synthetic manual observer",
        "assessment_reference": "synthetic original manual assessment",
        "evidence_references": [
            "synthetic tool/config/runtime/resource/settlement observations"
        ],
    }


def host_settlement(context, monkeypatch):
    """Exercise the unchanged acceptance gate; only native/export boundaries are fake."""
    ctx, results = context
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    spec = importlib.util.spec_from_file_location(
        "project_setup_host_wrapper", ROOT / "tests/vm/host_wrapper.py"
    )
    wrapper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wrapper)
    run = ctx.root / "host-run"
    run.mkdir(exist_ok=True)
    spec_path = run / "spec.json"
    spec_path.write_text(
        json.dumps(
            {
                "resource_id": "synthetic-vm",
                "workload": {
                    "required_outputs": read(ROOT / "tests/vm/host_suites.json")[
                        "suites"
                    ][suite.SUITE]["required_outputs"]
                },
            }
        )
    )
    entry = {
        "suite": suite.SUITE,
        "job_id": "synthetic-job",
        "spec": "spec.json",
        "spec_sha256": hashlib.sha256(spec_path.read_bytes()).hexdigest(),
    }
    exported = ctx.root / "exported"
    target = exported / "artifacts/results/project-setup"
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(results / "result.json", target / "result.json")
    monkeypatch.setattr(wrapper, "export_results", lambda *args: str(exported))
    record = {"jobs": [entry]}
    outcome = wrapper.settle_suite_result(
        "never-executed", run, record, entry, "PASS", 0, {"final_verdict": "PASS"}
    )
    return outcome, read(run / "run.json")["jobs"][0]["observation"]


@pytest.mark.parametrize(
    "proof",
    [
        "absent",
        "negative",
        "unverified",
        "malformed",
        "wrong-candidate",
        "stale-capture",
        "partial-coverage",
        "missing-provenance",
        "invalid-outcome",
        "valid",
    ],
)
def test_full_manual_join_reaches_unchanged_host_acceptance_only_with_bound_proof(
    context, monkeypatch, proof
):
    ctx, results = prepared(context)
    declare(context)
    assert suite.run(ctx, "consumer-final") == 0
    assert suite.run(ctx, "consumer-cleanup") == 0
    for case in suite.CASES:
        originals(results, case)
    original = results / "cases/consumer-cleanup/observation.json"
    record = read(original)
    assessment = synthetic_manual_assessment(results)
    if proof == "negative":
        assessment["consumer_cleanup"] = "failed"
    elif proof == "unverified":
        assessment["consumer_cleanup"] = "unverified"
    elif proof == "wrong-candidate":
        assessment["candidate_sha"] = "b" * 40
    elif proof == "stale-capture":
        assessment["cleanup_capture"] = "captures/consumer-cleanup/earlier.json"
    elif proof == "partial-coverage":
        assessment["coverage"] = "partial"
    elif proof == "missing-provenance":
        assessment["evidence_references"] = []
    elif proof == "invalid-outcome":
        assessment["consumer_cleanup"] = []
    if proof != "absent":
        record["manual_consumer_assessment"] = (
            [] if proof == "malformed" else assessment
        )
    original.write_text(json.dumps(record))
    original_bytes = original.read_bytes()
    assert suite.run(ctx, "stage-evidence") == 0
    exported = read(results / "result.json")
    expected = (
        "verified"
        if proof == "valid"
        else "failed"
        if proof == "negative"
        else "unverified"
    )
    assert exported["consumer_cleanup"] == expected
    assert original.read_bytes() == original_bytes
    assert exported["manual_consumer_assessment"]["assessment"] == record.get(
        "manual_consumer_assessment"
    )
    outcome, observation = host_settlement(context, monkeypatch)
    assert outcome == (("PASS", 0) if proof == "valid" else ("ACCEPTANCE-BLOCKED", 3))
    assert observation["consumer_cleanup"] == expected
    assert exported["functional_cases"] == "unverified"


def test_full_manual_claim_cannot_override_own_observable_cleanup_failure(
    context, monkeypatch
):
    ctx, results = prepared(context)
    declare(context)
    assert suite.run(ctx, "consumer-final") == 0
    assert suite.run(ctx, "consumer-cleanup") == 0
    for case in suite.CASES:
        originals(results, case)
    assessment = synthetic_manual_assessment(results)
    (ctx.home / ".aquarium/leftover").write_text("unsettled effect")
    assert suite.run(ctx, "consumer-cleanup", "failed") == 2
    assessment["cleanup_capture"] = read(results / "consumer-cleanup.json")[
        "selected_capture"
    ]
    record_path = results / "cases/consumer-cleanup/observation.json"
    record = read(record_path)
    record["manual_consumer_assessment"] = assessment
    record_path.write_text(json.dumps(record))
    assert suite.run(ctx, "stage-evidence") == 2
    assert read(results / "result.json")["consumer_cleanup"] != "verified"
    assert host_settlement(context, monkeypatch)[0] == ("ACCEPTANCE-BLOCKED", 3)
