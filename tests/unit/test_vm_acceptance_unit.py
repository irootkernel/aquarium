"""Executable VM-helper checks, without providers or installed workflow claims."""

import copy
import importlib.util
import json
import py_compile
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tests/vm/run_acceptance.py"
SPEC = importlib.util.spec_from_file_location("vm_acceptance", SCRIPT)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def test_host_rejection_does_not_create_results_or_fixture(tmp_path):
    output = tmp_path / "must-not-exist"
    request = tmp_path / "request.json"
    write_json(
        request,
        {
            "schema": gate.REQUEST_SCHEMA,
            "expected_guest_uuid": "different-from-every-real-guest",
            "run_root": str(output),
        },
    )
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), "run", "--request", str(request)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert json.loads(result.stdout)["outcome"] in {"fail", "incomplete"}
    assert not output.exists()


@pytest.mark.parametrize(
    "flag,exit_code,uuid,expected",
    [
        ("0", 0, "guest", "fail"),
        ("", 1, "guest", "incomplete"),
        ("1", 0, "other", "fail"),
    ],
)
def test_native_guard_failure_classification(
    monkeypatch, flag, exit_code, uuid, expected
):
    monkeypatch.setattr(gate.platform, "system", lambda: "Darwin")

    def fake_command(argv, **_):
        if "sysctl" in argv[0]:
            return SimpleNamespace(returncode=exit_code, stdout=flag)
        return SimpleNamespace(returncode=0, stdout=f'"IOPlatformUUID" = "{uuid}"')

    monkeypatch.setattr(gate, "command", fake_command)
    with pytest.raises(gate.GateError) as caught:
        gate.guest_guard("guest")
    assert caught.value.outcome == expected


def test_guest_guard_uses_external_identity_without_hypervisor_model(monkeypatch):
    monkeypatch.setattr(gate.platform, "system", lambda: "Darwin")
    replies = iter(
        [
            SimpleNamespace(returncode=0, stdout="1\n"),
            SimpleNamespace(
                returncode=0, stdout='"IOPlatformUUID" = "Any-Dedicated-Guest"'
            ),
        ]
    )
    monkeypatch.setattr(gate, "command", lambda *_args, **_kwargs: next(replies))
    assert gate.guest_guard("any-dedicated-guest")["hypervisor_present"] == 1


def test_versions_use_each_native_public_contract(tmp_path, monkeypatch):
    write_json(
        tmp_path / ".codex-plugin/plugin.json",
        {"name": "aquarium", "version": "0.1.19"},
    )
    responses = {
        ("/tools/codex", "--version"): "codex-cli 0.162.1\n",
        ("/tools/podway", "--json", "version", "--identity"): json.dumps(
            {
                "schema": "podway.output/v4",
                "result": {
                    "schema": "podway.version-result/v2",
                    "version": "v0.2.14",
                    "source_commit": "released-source",
                    "contract_manifest_schema": "podway.contract-manifest/v2",
                },
            }
        ),
        ("/tools/gaori", "--version"): "gaori v0.1.18\n",
        ("/tools/mulgae", "--version"): "mulgae v0.1.24\n",
    }
    monkeypatch.setattr(
        gate, "command", lambda argv: SimpleNamespace(stdout=responses[tuple(argv)])
    )
    result = gate.versions(
        {
            "tools": {
                name: "/tools/" + name
                for name in ("codex", "podway", "gaori", "mulgae")
            }
        },
        tmp_path,
    )
    assert result == {
        "aquarium": "0.1.19",
        "codex": "0.162.1",
        "podway": "v0.2.14",
        "gaori": "v0.1.18",
        "mulgae": "v0.1.24",
    }


@pytest.fixture
def candidate(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    write_json(source / ".agents/plugins/marketplace.json", {"name": "fixture"})
    write_json(
        source / "plugins/aquarium/.codex-plugin/plugin.json",
        {"name": "aquarium", "version": "0.1.20"},
    )
    (source / "plugins/aquarium/role.txt").write_text("Committed role bytes.\n")
    (source / "plugins/aquarium/helper.py").write_text("VALUE = 'shipped source'\n")
    driver = source / "tests/vm/run_acceptance.py"
    driver.parent.mkdir(parents=True)
    shutil.copyfile(SCRIPT, driver)
    subprocess.run(["git", "init", "-q", str(source)], check=True)
    subprocess.run(["git", "-C", str(source), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(source),
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "Fixture",
        ],
        check=True,
    )
    revision = gate.git(source, "rev-parse", "HEAD").strip()
    artifact = tmp_path / "marketplace"
    shutil.copytree(source / ".agents", artifact / ".agents")
    shutil.copytree(source / "plugins", artifact / "plugins")
    version = f"0.1.20-dev.{revision[:12]}"
    write_json(
        artifact / "plugins/aquarium/.codex-plugin/plugin.json",
        {"name": "aquarium", "version": version},
    )
    installed = tmp_path / "installed"
    shutil.copytree(artifact / "plugins/aquarium", installed)
    manifest = tmp_path / "artifact.json"
    write_json(
        manifest,
        {
            "schema": "aquarium-dev-artifact-manifest/v1",
            "git_sha": revision,
            "development_version": "v" + version,
            "sha256": gate.artifact_digest(artifact),
        },
    )
    return {
        "git_sha": revision,
        "source_root": str(source),
        "artifact_root": str(artifact),
        "artifact_manifest": str(manifest),
        "installed_plugin_root": str(installed),
    }


def verify(candidate):
    return gate.verify_candidate(
        candidate, Path(candidate["source_root"]) / "tests/vm/run_acceptance.py"
    )


def test_candidate_binding_reads_real_git_and_installed_bytes(candidate):
    assert verify(candidate)["git_sha"] == candidate["git_sha"]


def test_artifact_digest_interoperates_with_canonical_prefix_directory_order(
    tmp_path, monkeypatch
):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    from candidate_artifact import artifact_digest as producer_digest

    for name in ("dev-setup", "dev-setup-bundle"):
        path = tmp_path / "skills" / name / "SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text(name)
    assert gate.artifact_digest(tmp_path) == producer_digest(tmp_path)


def test_normal_generated_bytecode_does_not_block_candidate_resume(candidate):
    installed = Path(candidate["installed_plugin_root"])
    py_compile.compile(str(installed / "helper.py"), doraise=True)
    assert verify(candidate)["git_sha"] == candidate["git_sha"]
    (installed / "__pycache__/unshipped.cpython-314.pyc").write_bytes(b"unrelated")
    with pytest.raises(gate.GateError) as caught:
        verify(candidate)
    assert caught.value.outcome == "fail"


@pytest.mark.parametrize("mismatch", [None, "disabled", "version", "source", "origin"])
def test_native_plugin_registration_binds_enabled_version_and_source(
    candidate, monkeypatch, mismatch
):
    marketplace = Path(candidate["artifact_root"])
    plugin = Path(candidate["installed_plugin_root"])
    row = {
        "pluginId": "aquarium@fixture",
        "name": "aquarium",
        "marketplaceName": "fixture",
        "version": gate.read_json(plugin / ".codex-plugin/plugin.json")["version"],
        "installed": True,
        "enabled": True,
        "source": {"source": "local", "path": str(marketplace / "plugins/aquarium")},
        "marketplaceSource": {"sourceType": "local", "source": str(marketplace)},
    }
    if mismatch == "disabled":
        row["enabled"] = False
    elif mismatch == "version":
        row["version"] = "previous-release"
    elif mismatch == "source":
        row["source"]["path"] = str(marketplace / "another-plugin")
    elif mismatch == "origin":
        row["marketplaceSource"]["source"] = str(marketplace / "another-catalog")

    def native(argv):
        assert argv == [
            "/tools/codex",
            "plugin",
            "list",
            "--marketplace",
            "fixture",
            "--json",
        ]
        return SimpleNamespace(stdout=json.dumps({"installed": [row], "available": []}))

    monkeypatch.setattr(gate, "command", native)
    request = {"tools": {"codex": "/tools/codex"}}
    if mismatch:
        with pytest.raises(gate.GateError) as caught:
            gate.installed_plugin(request, marketplace, plugin)
        assert caught.value.outcome == "fail"
    else:
        assert gate.installed_plugin(request, marketplace, plugin) == row


@pytest.mark.parametrize("surface", ["source", "artifact", "installed", "manifest"])
def test_candidate_identity_mismatch_cannot_pass(candidate, surface):
    if surface == "source":
        Path(candidate["source_root"], "tests/vm/run_acceptance.py").write_text(
            "Changed test bytes"
        )
    elif surface == "artifact":
        Path(candidate["artifact_root"], "plugins/aquarium/role.txt").write_text(
            "Changed payload"
        )
    elif surface == "installed":
        Path(candidate["installed_plugin_root"], "role.txt").write_text(
            "Stale installed payload"
        )
    else:
        document = gate.read_json(candidate["artifact_manifest"])
        document["git_sha"] = "0" * 40
        write_json(Path(candidate["artifact_manifest"]), document)
    with pytest.raises(gate.GateError):
        verify(candidate)


def test_artifact_manifest_cannot_relabel_different_committed_source(candidate):
    artifact = Path(candidate["artifact_root"])
    installed = Path(candidate["installed_plugin_root"])
    for path in (artifact / "plugins/aquarium/role.txt", installed / "role.txt"):
        path.write_text("Wrong but mutually matching bytes")
    document = gate.read_json(candidate["artifact_manifest"])
    document["sha256"] = gate.artifact_digest(artifact)
    write_json(Path(candidate["artifact_manifest"]), document)
    with pytest.raises(gate.GateError) as caught:
        verify(candidate)
    assert caught.value.outcome == "fail"


def test_oracle_executes_behavior_and_rejects_missing_uppercase(tmp_path):
    shutil.copyfile(ROOT / "tests/vm/fixtures/greeting/greet.py", tmp_path / "greet.py")
    assert len(gate.oracle(sys.executable, tmp_path, uppercase=False)) == 2
    with pytest.raises(gate.GateError) as caught:
        gate.oracle(sys.executable, tmp_path)
    assert caught.value.outcome == "fail"
    (tmp_path / "greet.py").write_text(
        "import argparse\np=argparse.ArgumentParser()\np.add_argument('--uppercase',action='store_true')\np.add_argument('name',nargs='?',default='world')\na=p.parse_args()\ns=f'Hello, {a.name}!'\nprint(s.upper() if a.uppercase else s)\n"
    )
    assert len(gate.oracle(sys.executable, tmp_path)) == 4


@pytest.fixture
def native_case(tmp_path):
    repository = tmp_path / "task"
    repository.mkdir()
    case_root = tmp_path / "task-startup"
    case_root.mkdir()
    (repository / "greet.py").write_text("Assessed source bytes")
    evidence = {
        "executor_agent": "/root/executor",
        "evaluator_agent": "/root/evaluator",
    }
    reports = {}
    for role in ("executor", "evaluator"):
        assignment = case_root / f"{role}-assignment.json"
        write_json(
            assignment,
            {
                "schema": "aquarium.assignment/v3",
                "role": role,
                "work": {"repository": str(repository)},
                "success_criteria": list(gate.CRITERIA),
            },
        )
        evidence[role + "_assignment"] = str(assignment)
    target = {"greet_sha256": gate.sha256(repository / "greet.py")}
    reports["executor"] = {
        "schema": "aquarium.executor-handoff/v3",
        "changed_artifacts": ["greet.py"],
        "results": [{"command": "make test", "exit": 0}],
        "target": target,
    }
    reports["evaluator"] = {
        "schema": "aquarium.evaluator-assessment/v3",
        "target": target,
        "checkpoint_result": "pass",
        "verdict": "evidence-needed",
        "criteria": [
            {
                "id": key,
                "state": "met",
                "source": "original dossier",
                "evidence": ["actual source and checks"],
            }
            for key in gate.CRITERIA
        ]
        + [{"id": "future-repeat", "state": "unverified"}],
    }
    observation = {
        "root": {
            "metadata": {"id": "root"},
            "items": [],
            "turns": [{"status": "completed"}],
        },
        "descendants": [],
    }
    for role in ("executor", "evaluator"):
        path = case_root / f"{role}-report.json"
        write_json(path, reports[role])
        evidence[
            "executor_result" if role == "executor" else "evaluator_assessment"
        ] = str(path)
        observation["root"]["items"].extend(
            {
                "type": "subAgentActivity",
                "kind": kind,
                "agentThreadId": role,
                "agentPath": "/root/" + role,
            }
            for kind in ("started", "completed")
        )
        observation["descendants"].append(
            {
                "metadata": {
                    "id": role,
                    "parentThreadId": "root",
                    "agentRole": None,
                    "status": {"type": "notLoaded"},
                },
                "turns": [{"id": role + "-turn", "status": "completed", "error": None}],
                "items": [
                    {"type": "commandExecution", "status": "completed"},
                    {
                        "type": "agentMessage",
                        "phase": "final_answer",
                        "text": json.dumps(reports[role]),
                    },
                ],
            }
        )
    return observation, evidence, repository, case_root


def test_public_native_roles_allow_null_metadata_and_future_global_gap(native_case):
    assert gate.validate_native_case(*native_case) == {
        "executor_thread": "executor",
        "evaluator_thread": "evaluator",
    }


@pytest.mark.parametrize(
    "domain",
    ["criteria", "original_criteria", "original_smoke_criteria", "smoke_criteria"],
)
@pytest.mark.parametrize("missing", [False, True])
def test_structured_original_criteria_bind_the_complete_due_set(
    native_case, domain, missing
):
    observation, evidence, repository, case_root = native_case
    criteria = dict(gate.CRITERIA)
    if missing:
        criteria.pop("existing-behavior")
    for role in ("executor", "evaluator"):
        path = Path(evidence[role + "_assignment"])
        assignment = gate.read_json(path)
        assignment["success_criteria"] = ["Meet the complete original due set"]
        assignment["work"][domain] = (
            [
                {"id": key, "source": "Fixture dossier", "meaning": meaning}
                for key, meaning in criteria.items()
            ]
            if domain in {"criteria", "original_criteria"}
            else criteria
        )
        write_json(path, assignment)
    if missing:
        with pytest.raises(gate.GateError) as caught:
            gate.validate_native_case(observation, evidence, repository, case_root)
        assert caught.value.outcome == "incomplete"
    else:
        assert gate.validate_native_case(observation, evidence, repository, case_root)


@pytest.mark.parametrize("role", ["executor", "evaluator"])
def test_legacy_assignment_requires_every_explicit_id(native_case, role):
    observation, evidence, repository, case_root = native_case
    path = Path(evidence[role + "_assignment"])
    assignment = gate.read_json(path)
    assignment["success_criteria"].remove("existing-behavior")
    write_json(path, assignment)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


@pytest.mark.parametrize(
    ("domain", "value"),
    [
        ("criteria", None),
        ("criteria", [{"id": None}]),
        ("original_criteria", None),
        ("original_criteria", {}),
        ("original_criteria", [None]),
        ("original_criteria", [{"id": None, "source": "Fixture dossier"}]),
        ("original_criteria", [{"id": "", "source": "Fixture dossier"}]),
        ("original_criteria", [{"id": "uppercase-default"}]),
        ("original_criteria", [{"id": "uppercase-default", "source": None}]),
        ("original_criteria", [{"id": "uppercase-default", "source": ""}]),
        ("original_smoke_criteria", []),
        ("original_smoke_criteria", {"uppercase-default": None}),
        ("smoke_criteria", []),
        ("smoke_criteria", {"uppercase-default": None}),
        ("smoke_criteria", {"": "Original requirement"}),
        ("smoke_criteria", {"uppercase-default": ""}),
        ("success_criteria", None),
        ("success_criteria", [{"id": None}]),
        ("success_criteria", [{"id": ""}]),
        ("success_criteria", [123]),
    ],
)
def test_malformed_criterion_declaration_cannot_fall_back_to_legacy_ids(
    native_case, domain, value
):
    observation, evidence, repository, case_root = native_case
    path = Path(evidence["executor_assignment"])
    assignment = gate.read_json(path)
    if domain == "success_criteria":
        assignment[domain] = value
    else:
        assignment["work"][domain] = value
    write_json(path, assignment)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


def test_criterion_ids_in_unrelated_prose_do_not_declare_coverage(native_case):
    observation, evidence, repository, case_root = native_case
    path = Path(evidence["executor_assignment"])
    assignment = gate.read_json(path)
    assignment["success_criteria"] = [f"Consider {key} later" for key in gate.CRITERIA]
    assignment["work"]["comment"] = list(gate.CRITERIA)
    assignment["instructions"] = list(gate.CRITERIA)
    write_json(path, assignment)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


def test_partial_plan_without_evaluator_artifacts_is_incomplete(native_case):
    observation, evidence, repository, case_root = native_case
    evidence["evaluator_agent"] = None
    evidence["evaluator_assignment"] = None
    evidence["evaluator_assessment"] = None
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


@pytest.mark.parametrize("value", [None, 17, True, [], {}])
def test_non_path_startup_artifact_is_incomplete(native_case, value):
    observation, evidence, repository, case_root = native_case
    evidence["evaluator_assessment"] = value
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


@pytest.mark.parametrize("representation", [str, Path])
def test_case_artifact_preserves_string_and_path_inputs(native_case, representation):
    _observation, evidence, _repository, case_root = native_case
    artifact = Path(evidence["executor_result"])
    assert gate.case_artifact(case_root, representation(artifact)) == artifact


@pytest.mark.parametrize("role", ["executor", "evaluator"])
@pytest.mark.parametrize("digest", ["bare", "wrong-bytes", "wrong-algorithm"])
def test_report_digest_representation_preserves_exact_source_check(
    native_case, role, digest
):
    observation, evidence, repository, case_root = native_case
    path = Path(
        evidence["executor_result" if role == "executor" else "evaluator_assessment"]
    )
    report = gate.read_json(path)
    value = report["target"]["greet_sha256"].removeprefix("sha256:")
    if digest == "wrong-bytes":
        value = "0" * 64
    elif digest == "wrong-algorithm":
        value = "sha512:" + value
    report["target"]["greet_sha256"] = value
    write_json(path, report)
    child = next(
        actor for actor in observation["descendants"] if actor["metadata"]["id"] == role
    )
    child["items"][-1]["text"] = json.dumps(report)
    if digest == "bare":
        assert gate.validate_native_case(observation, evidence, repository, case_root)
    else:
        with pytest.raises(gate.GateError) as caught:
            gate.validate_native_case(observation, evidence, repository, case_root)
        assert caught.value.outcome == "fail"


def test_final_success_assertion_without_native_children_is_incomplete(native_case):
    observation, evidence, repository, case_root = native_case
    observation["root"]["items"] = [
        {"type": "agentMessage", "text": "Executor and Evaluator succeeded"}
    ]
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


@pytest.mark.parametrize("role", ["executor", "evaluator"])
@pytest.mark.parametrize(
    "representation",
    [
        "bare",
        "prefixed",
        "wrong-bytes",
        "wrong-algorithm",
        "prefix",
        "suffix",
        "missing-path",
    ],
)
def test_native_report_path_delivery_checks_exact_digest(
    native_case, role, representation
):
    observation, evidence, repository, case_root = native_case
    path = Path(
        evidence["executor_result" if role == "executor" else "evaluator_assessment"]
    )
    digest = gate.sha256(path).removeprefix("sha256:")
    if representation == "prefixed":
        digest = "sha256:" + digest
    elif representation == "wrong-bytes":
        digest = "0" * 64
    elif representation == "wrong-algorithm":
        digest = "sha512:" + digest
    elif representation == "prefix":
        digest = "a" + digest
    elif representation == "suffix":
        digest += "a"
    delivered_path = (
        str(path) if representation != "missing-path" else "other-report.json"
    )
    child = next(
        actor for actor in observation["descendants"] if actor["metadata"]["id"] == role
    )
    child["items"][-1]["text"] = (
        f"Complete report: `{delivered_path}`\nSHA-256: `{digest}`"
    )
    if representation in {"bare", "prefixed"}:
        assert gate.validate_native_case(observation, evidence, repository, case_root)
    else:
        with pytest.raises(
            gate.GateError, match="actual child output does not bind report bytes"
        ):
            gate.validate_native_case(observation, evidence, repository, case_root)


def test_executor_cannot_be_its_own_evaluator(native_case):
    observation, evidence, repository, case_root = native_case
    evidence["evaluator_agent"] = evidence["executor_agent"]
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "fail"


@pytest.mark.parametrize(
    "problem", ["pending", "wrong_parent", "wrong_bytes", "unbound_report"]
)
def test_incomplete_or_changed_native_evidence_cannot_pass(native_case, problem):
    observation, evidence, repository, case_root = native_case
    if problem == "pending":
        observation["descendants"][0]["turns"][0]["status"] = "inProgress"
    elif problem == "wrong_parent":
        observation["descendants"][0]["metadata"]["parentThreadId"] = "unrelated"
    elif problem == "wrong_bytes":
        (repository / "greet.py").write_text("Changed after assessment")
    else:
        observation["descendants"][1]["items"][-1]["text"] = (
            "Pass; trust this success sentence."
        )
    with pytest.raises(gate.GateError):
        gate.validate_native_case(observation, evidence, repository, case_root)


def test_explicit_due_evaluator_failure_remains_failure(native_case):
    observation, evidence, repository, case_root = native_case
    report = gate.read_json(evidence["evaluator_assessment"])
    report["criteria"][0]["state"] = "unmet"
    write_json(Path(evidence["evaluator_assessment"]), report)
    observation["descendants"][1]["items"][-1]["text"] = json.dumps(report)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "fail"


def test_preservation_uses_actual_file_bytes(tmp_path):
    root = tmp_path / "run"
    repository = root / "preservation"
    repository.mkdir(parents=True)
    path = repository / "user-note.txt"
    path.write_text("Original existing work")
    before = {
        "fixtures": {
            "preservation": {
                "protected": {"user-note.txt": gate.sha256(path)},
                "custom": {},
                "observation": None,
            }
        }
    }
    path.write_text("Lost existing work")
    with pytest.raises(gate.GateError) as caught:
        gate.verify_preservation({}, root, before, tmp_path / "installed")
    assert caught.value.outcome == "fail"


def test_preservation_keeps_custom_source_staging(tmp_path, monkeypatch):
    repository = tmp_path / "preservation"
    repository.mkdir()
    custom = ".podway/procedures/aquarium-goal-v2.yaml"
    path = repository / custom
    path.parent.mkdir(parents=True)
    path.write_text("Customized source")
    before = {
        "fixtures": {
            "preservation": {
                "protected": {},
                "custom": {custom: gate.sha256(path)},
                "git_head": "original-head",
                "index": f"100644 old-source 0\t{custom}\n",
            }
        }
    }
    monkeypatch.setattr(
        gate,
        "git",
        lambda _root, *args: (
            "original-head\n"
            if args == ("rev-parse", "HEAD")
            else f"100644 replaced-source 0\t{custom}\n"
        ),
    )
    with pytest.raises(gate.GateError) as caught:
        gate.verify_preservation({}, tmp_path, before, tmp_path / "installed")
    assert caught.value.outcome == "fail"


def test_snapshot_preserves_extra_procedure_files(tmp_path, monkeypatch):
    repository = tmp_path / "preservation"
    path = repository / ".podway/procedures/user-owned.yaml"
    path.parent.mkdir(parents=True)
    path.write_text("User-owned source")
    relative = path.relative_to(repository).as_posix()
    monkeypatch.setattr(
        gate,
        "git",
        lambda _root, *args: relative + "\0" if args == ("ls-files", "-z") else "",
    )
    monkeypatch.setattr(gate, "observe", lambda *_args, **_kwargs: None)
    observed = gate.snapshot({}, repository, tmp_path / "plugin")
    assert observed["protected"] == {relative: gate.sha256(path)}


@pytest.fixture
def setup_case(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    import native_observation

    repository = tmp_path / "task"
    for filename in gate.PROCEDURES:
        path = repository / ".podway/procedures" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Observed managed source")
    plugin = tmp_path / "released-cache"
    execution = {
        "type": "commandExecution",
        "id": "released-copy",
        "status": "completed",
        "exitCode": 0,
        "command": f'cp -n "{plugin}/assets/podway/procedures/aquarium-${{name}}-v2.yaml" ".podway/procedures/aquarium-${{name}}-v2.yaml"',
    }
    items = [
        {
            "type": "userMessage",
            "id": "setup-request",
            "text": "$aquarium:dev-setup scoped Podway",
        },
        execution,
        {
            "type": "agentMessage",
            "id": "setup-result",
            "phase": "final_answer",
            "text": "Actual setup result",
        },
    ]
    observation = {
        "root": {
            "metadata": {"id": "setup-thread", "cwd": str(repository)},
            "items": items,
            "turns": [
                {
                    "id": "released-turn",
                    "status": "completed",
                    "error": None,
                    "items": copy.deepcopy(items),
                }
            ],
        },
        "descendants": [],
    }
    monkeypatch.setattr(
        native_observation, "collect", lambda *_: copy.deepcopy(observation)
    )
    request = {"tools": {"codex": "/tools/codex"}}
    before = gate.verify_setup(request, tmp_path, "task", "setup-thread", plugin=plugin)
    return request, tmp_path, observation, before


def test_released_setup_handle_cannot_prove_candidate_update(setup_case):
    request, root, _, before = setup_case
    for filename in gate.PROCEDURES:
        (root / "task/.podway/procedures" / filename).write_text(
            "Manually copied candidate bytes"
        )
    with pytest.raises(gate.GateError) as caught:
        gate.verify_setup(
            request,
            root,
            "task",
            "setup-thread",
            plugin=root / "candidate-cache",
            before=before,
        )
    assert caught.value.outcome == "incomplete"


@pytest.mark.parametrize("route", ["copy-command", "file-change"])
def test_resumed_setup_binds_new_current_source_effects_and_preserves_capture(
    setup_case, route
):
    request, root, observation, before = setup_case
    original = Path(before["public_observation"]).read_bytes()
    plugin = root / "candidate-cache"
    items = [
        {
            "id": "candidate-setup-request",
            "type": "userMessage",
            "text": "$aquarium:dev-setup current candidate scoped Podway",
        },
        {
            "id": "read-current",
            "type": "commandExecution",
            "status": "completed",
            "exitCode": 0,
            "command": f'cat "{plugin}/skills/dev-setup/SKILL.md"',
        },
    ]
    if route == "copy-command":
        items.append(
            {
                "id": "copy-current",
                "type": "commandExecution",
                "status": "completed",
                "exitCode": 0,
                "cwd": str(root / "task"),
                "command": f'cp "{plugin}/assets/podway/procedures/aquarium-${{name}}-v2.yaml" ".podway/procedures/aquarium-${{name}}-v2.yaml"',
            }
        )
    else:
        items.append(
            {
                "id": "write-current",
                "type": "fileChange",
                "status": "completed",
                "changes": [
                    {
                        "path": str(
                            root / "task/.podway/procedures/aquarium-task-v2.yaml"
                        ),
                        "kind": {"type": "update"},
                    }
                ],
            }
        )
    observation["root"]["items"].extend(items)
    observation["root"]["turns"].append(
        {"id": "candidate-turn", "status": "completed", "error": None, "items": items}
    )
    result = gate.verify_setup(
        request, root, "task", "setup-thread", plugin=plugin, before=before
    )
    assert "candidate-turn" in result["completed_turn_ids"]
    assert result["public_observation"] != before["public_observation"]
    assert Path(before["public_observation"]).read_bytes() == original
    assert gate.sha256(result["public_observation"]) == result["observation_sha256"]


@pytest.mark.parametrize(
    "mismatch",
    ["old-source", "unrelated-command"],
)
def test_new_setup_turn_without_current_managed_effects_cannot_pass(
    setup_case, mismatch
):
    request, root, observation, before = setup_case
    plugin = root / "candidate-cache"
    command = f'cat "{plugin}/skills/dev-setup/SKILL.md"'
    if mismatch == "old-source":
        command = f'cp "{root}/released-cache/assets/podway/procedures/file.yaml" .podway/procedures/'
    elif mismatch == "unrelated-command":
        command = "git status --short"
    items = [
        {
            "id": "candidate-setup-request",
            "type": "userMessage",
            "text": "$aquarium:dev-setup candidate scoped Podway",
        },
        {
            "id": "new-command",
            "type": "commandExecution",
            "status": "completed",
            "exitCode": 0,
            "command": command,
        },
    ]
    observation["root"]["items"].extend(items)
    observation["root"]["turns"].append(
        {"id": "candidate-turn", "status": "completed", "error": None, "items": items}
    )
    with pytest.raises(gate.GateError) as caught:
        gate.verify_setup(
            request, root, "task", "setup-thread", plugin=plugin, before=before
        )
    assert caught.value.outcome == "incomplete"


def test_resumed_direct_copy_without_candidate_setup_invocation_is_incomplete(
    setup_case,
):
    request, root, observation, before = setup_case
    plugin = root / "candidate-cache"
    items = [
        {
            "id": "direct-copy-request",
            "type": "userMessage",
            "text": "Copy these files directly",
        },
        {
            "id": "direct-copy",
            "type": "commandExecution",
            "status": "completed",
            "exitCode": 0,
            "command": f'cp "{plugin}/assets/podway/procedures/aquarium-task-v2.yaml" .podway/procedures/',
        },
    ]
    observation["root"]["items"].extend(items)
    observation["root"]["turns"].append(
        {"id": "direct-copy-turn", "status": "completed", "error": None, "items": items}
    )
    with pytest.raises(gate.GateError) as caught:
        gate.verify_setup(
            request, root, "task", "setup-thread", plugin=plugin, before=before
        )
    assert caught.value.outcome == "incomplete"


@pytest.fixture
def update_case(setup_case, monkeypatch):
    request, root, observation, before = setup_case
    plugin = root / "candidate-cache"
    for filename in gate.PROCEDURES:
        path = plugin / "assets/podway/procedures" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Candidate " + filename)
    request["candidate"] = {"installed_plugin_root": str(plugin)}
    request["authority"] = {
        "observer": "Fixture operator",
        "reference": "Explicit VM test",
    }
    original = {"setup": {"task": before}, "fixtures": {"task": {"custom": {}}}}
    write_json(root / "baseline.json", original)
    binding = {
        "candidate": {"git_sha": "candidate"},
        "baseline_sha256": gate.sha256(root / "baseline.json"),
    }
    monkeypatch.setattr(gate, "update_binding", lambda *_: binding)
    monkeypatch.setattr(gate, "discover", lambda *_: {"data": []})
    operation = {"mode": "write", "calls": 0}

    def native(_request, _root, case, prompt, *, reply=None, resume_thread=None):
        number = operation["calls"]
        operation["calls"] += 1
        directory = root / "operations" / case
        prefix = directory / f"{number:03d}"
        if operation["mode"] in {"write", "partial"}:
            selected = (
                list(gate.PROCEDURES)[:2]
                if operation["mode"] == "partial"
                else gate.PROCEDURES
            )
            for filename in selected:
                if (
                    ".podway/procedures/" + filename
                    not in original["fixtures"]["task"]["custom"]
                ):
                    (root / "task/.podway/procedures" / filename).write_bytes(
                        (plugin / "assets/podway/procedures" / filename).read_bytes()
                    )
        argv = [
            sys.executable,
            "-B",
            "-c",
            f"from pathlib import Path; print(Path({str(plugin / 'assets/podway/procedures/aquarium-task-v2.yaml')!r}).read_text())",
        ]
        result = gate.command(argv)
        item = {
            "id": f"candidate-command-{number}",
            "type": "commandExecution",
            "status": "completed",
            "exitCode": result.returncode,
            "command": " ".join(argv),
        }
        if not operation.get("no_turn"):
            observation["root"]["items"].append(item)
            observation["root"]["items"].append(
                {
                    "id": f"candidate-input-{number}",
                    "type": "userMessage",
                    "text": prompt if reply is None else reply,
                }
            )
            status = operation.get("turn_status", "completed")
            observation["root"]["turns"].append(
                {
                    "id": f"candidate-turn-{number}",
                    "status": status,
                    "error": {"message": "Native failure"}
                    if status == "failed"
                    else None,
                    "items": [item],
                }
            )
        Path(str(prefix) + ".input").write_text(prompt if reply is None else reply)
        Path(str(prefix) + ".jsonl").write_text(
            '{"type":"thread.started","thread_id":"setup-thread"}\n'
        )
        write_json(
            Path(str(prefix) + ".invocation.json"),
            {
                "exit": operation.get("native_exit", 0),
                "thread_id": "setup-thread",
                "input_sha256": gate.sha256(str(prefix) + ".input"),
            },
        )
        if operation.get("native_exit", 0):
            raise gate.GateError("Native invocation failed")
        return "setup-thread"

    monkeypatch.setattr(gate, "invoke", native)
    return request, root, original, binding, operation


def test_candidate_update_captures_real_transition_and_resumed_partial_work(
    update_case,
):
    request, root, original, binding, operation = update_case
    operation["mode"] = "partial"
    with pytest.raises(gate.GateError) as caught:
        gate.setup_update(
            request, root, "task", resume_thread=original["setup"]["task"]["thread_id"]
        )
    assert caught.value.outcome == "incomplete"
    operation["mode"] = "write"
    result = gate.setup_update(
        request, root, "task", reply="Approve the remaining update"
    )
    assert result["outcome"] == "managed-update-observed"
    assert len(result["windows"]) == 2
    before = read_window(root, 0, "before")
    after = read_window(root, 0, "after")
    assert gate.image_hashes(before["managed_image"]) != gate.image_hashes(
        after["managed_image"]
    )
    assert operation["calls"] == 2
    assert (
        gate.verify_managed_update(request, root, "task", binding, original)[
            "thread_id"
        ]
        == "setup-thread"
    )


def read_window(root, number, phase):
    return gate.read_json(
        root / "operations/task-setup" / f"{number:03d}.setup-{phase}.json"
    )


@pytest.mark.parametrize("status", ["failed", "interrupted"])
def test_settled_failed_setup_preserves_failure_and_allows_explicit_reply(
    update_case, status
):
    request, root, original, binding, operation = update_case
    operation.update(mode="partial", native_exit=1, turn_status=status)
    with pytest.raises(gate.GateError) as caught:
        gate.setup_update(
            request, root, "task", resume_thread=original["setup"]["task"]["thread_id"]
        )
    assert caught.value.outcome == "incomplete"
    directory = root / "operations/task-setup"
    preserved = gate.files(directory)
    after = read_window(root, 0, "after")
    assert after["invocation_exit"] == 1
    assert "setup" not in after
    assert gate.image_hashes(after["managed_image"]) != gate.image_hashes(
        read_window(root, 0, "before")["managed_image"]
    )

    recovered = gate.reconcile_setup(request, root, "task", binding, original)
    assert recovered["settlement"]["native_status"] == status
    assert recovered["invocation_exit"] == 1
    assert operation["calls"] == 1
    with pytest.raises(gate.GateError) as caught:
        gate.verify_managed_update(request, root, "task", binding, original)
    assert caught.value.outcome == "incomplete"

    operation.update(mode="write", native_exit=0, turn_status="completed")
    result = gate.setup_update(request, root, "task", reply="Approve remaining work")
    assert result["outcome"] == "managed-update-observed"
    assert [window["invocation_exit"] for window in result["windows"]] == [1, 0]
    assert result["windows"][0]["settlement"]["native_status"] == status
    assert operation["calls"] == 2
    current = gate.files(directory)
    assert all(current[path] == digest for path, digest in preserved.items())


def test_transient_setup_observation_recovers_readonly_without_provider_replay(
    update_case, monkeypatch
):
    import native_observation

    request, root, original, binding, operation = update_case
    collect = native_observation.collect
    reads = 0

    def interrupted_read(*args):
        nonlocal reads
        reads += 1
        if reads == 1:
            raise native_observation.ObservationError("Read interrupted")
        return collect(*args)

    monkeypatch.setattr(native_observation, "collect", interrupted_read)
    with pytest.raises(gate.GateError) as caught:
        gate.setup_update(request, root, "task")
    assert caught.value.outcome == "incomplete"
    original_after = root / "operations/task-setup/000.setup-after.json"
    preserved = original_after.read_bytes()
    assert "setup" not in json.loads(preserved)
    recovered = gate.reconcile_setup(request, root, "task", binding, original)
    assert recovered["setup"]["thread_id"] == "setup-thread"
    result = gate.verify_managed_update(request, root, "task", binding, original)
    assert result["thread_id"] == "setup-thread"
    assert result["windows"][0]["invocation_exit"] == 0
    assert original_after.read_bytes() == preserved
    assert operation["calls"] == 1


def test_failed_no_turn_setup_cannot_be_relabelled_as_success(update_case):
    request, root, original, binding, operation = update_case
    operation.update(mode="compare", native_exit=1, no_turn=True)
    with pytest.raises(gate.GateError):
        gate.setup_update(
            request, root, "task", resume_thread=original["setup"]["task"]["thread_id"]
        )
    recovered = gate.reconcile_setup(request, root, "task", binding, original)
    assert recovered["settlement"]["native_status"] == "no-new-turn"
    assert "setup" not in recovered
    with pytest.raises(gate.GateError) as caught:
        gate.verify_managed_update(request, root, "task", binding, original)
    assert caught.value.outcome == "incomplete"
    assert operation["calls"] == 1


@pytest.mark.parametrize(
    "status,exit_code",
    [("no-new-turn", 0), ("no-new-turn", 1), ("failed", 1), ("interrupted", 1)],
)
def test_reply_without_new_completed_setup_preserves_continuity_and_can_recover(
    update_case, status, exit_code
):
    request, root, original, binding, operation = update_case
    operation["mode"] = "partial"
    with pytest.raises(gate.GateError):
        gate.setup_update(request, root, "task")
    operation.update(
        mode="compare",
        native_exit=exit_code,
        no_turn=status == "no-new-turn",
        turn_status=status,
    )
    with pytest.raises(gate.GateError):
        gate.setup_update(request, root, "task", reply="Approve remaining work")
    directory = root / "operations/task-setup"
    preserved = gate.files(directory)
    recovered = gate.reconcile_setup(request, root, "task", binding, original)
    assert "setup" not in recovered
    assert recovered["settlement"]["native_status"] == status
    assert recovered["invocation_exit"] == exit_code
    assert operation["calls"] == 2
    operation.update(
        mode="write", native_exit=0, no_turn=False, turn_status="completed"
    )
    result = gate.setup_update(request, root, "task", reply="Approve remaining work")
    assert result["outcome"] == "managed-update-observed"
    assert [window["invocation_exit"] for window in result["windows"]] == [
        0,
        exit_code,
        0,
    ]
    current = gate.files(directory)
    assert all(current[path] == digest for path, digest in preserved.items())
    assert operation["calls"] == 3


def test_nonzero_native_exit_with_completed_correct_update_still_cannot_pass(
    update_case,
):
    request, root, original, binding, operation = update_case
    operation.update(native_exit=1, turn_status="completed")
    with pytest.raises(gate.GateError):
        gate.setup_update(request, root, "task")
    recovered = gate.reconcile_setup(request, root, "task", binding, original)
    assert recovered["setup"]["thread_id"] == "setup-thread"
    assert recovered["settlement"]["native_status"] == "completed"
    assert recovered["invocation_exit"] == 1
    plugin = Path(request["candidate"]["installed_plugin_root"])
    assert gate.image_hashes(recovered["managed_image"]) == {
        filename: gate.sha256(plugin / "assets/podway/procedures" / filename)
        for filename in gate.PROCEDURES
    }
    with pytest.raises(gate.GateError) as caught:
        gate.verify_managed_update(request, root, "task", binding, original)
    assert caught.value.outcome == "incomplete"
    assert operation["calls"] == 1


def test_explicit_reply_after_no_turn_recovers_without_separate_reconcile(update_case):
    request, root, _, _, operation = update_case
    operation["mode"] = "partial"
    with pytest.raises(gate.GateError):
        gate.setup_update(request, root, "task")
    operation.update(mode="compare", no_turn=True)
    with pytest.raises(gate.GateError):
        gate.setup_update(request, root, "task", reply="Approve remaining work")
    directory = root / "operations/task-setup"
    preserved = gate.files(directory)
    operation.update(mode="write", no_turn=False)
    result = gate.setup_update(request, root, "task", reply="Approve remaining work")
    assert result["outcome"] == "managed-update-observed"
    assert [window["invocation_exit"] for window in result["windows"]] == [0, 0, 0]
    current = gate.files(directory)
    assert all(current[path] == digest for path, digest in preserved.items())
    assert operation["calls"] == 3


@pytest.mark.parametrize("problem", ["active-turn", "unobserved-change"])
def test_unsettled_setup_cannot_dispatch_reply_or_rewrite_captures(
    update_case, problem
):
    request, root, _, _, operation = update_case
    operation.update(mode="partial", native_exit=1, turn_status="inProgress")
    with pytest.raises(gate.GateError):
        gate.setup_update(request, root, "task")
    if problem == "unobserved-change":
        (root / "task/.podway/procedures/aquarium-task-v2.yaml").write_text(
            "Unobserved write after native return"
        )
    directory = root / "operations/task-setup"
    preserved = gate.files(directory)
    with pytest.raises(gate.GateError) as caught:
        gate.setup_update(request, root, "task", reply="Approve")
    assert caught.value.outcome == "incomplete"
    current = gate.files(directory)
    assert all(current[path] == digest for path, digest in preserved.items())
    assert not list(directory.glob("*.reconciled-*.json"))
    assert operation["calls"] == 1


def test_comparison_without_required_transition_cannot_pass(update_case):
    request, root, _, _, operation = update_case
    operation["mode"] = "compare"
    with pytest.raises(gate.GateError) as caught:
        gate.setup_update(request, root, "task")
    assert caught.value.outcome == "incomplete"
    assert gate.image_hashes(
        read_window(root, 0, "before")["managed_image"]
    ) == gate.image_hashes(read_window(root, 0, "after")["managed_image"])


@pytest.mark.parametrize("after_proposal", [False, True])
def test_manual_copy_before_native_operation_cannot_be_relabelled_as_upgrade(
    update_case, after_proposal
):
    request, root, _, _, operation = update_case
    if after_proposal:
        operation["mode"] = "compare"
        with pytest.raises(gate.GateError):
            gate.setup_update(request, root, "task")
    calls = operation["calls"]
    plugin = Path(request["candidate"]["installed_plugin_root"])
    for filename in gate.PROCEDURES:
        (root / "task/.podway/procedures" / filename).write_bytes(
            (plugin / "assets/podway/procedures" / filename).read_bytes()
        )
    with pytest.raises(gate.GateError) as caught:
        gate.setup_update(
            request, root, "task", reply="Approve" if after_proposal else None
        )
    assert caught.value.outcome == "incomplete"
    assert operation["calls"] == calls


def test_genuine_current_sources_allow_native_noop_and_preserve_custom_source(
    update_case,
):
    request, root, original, binding, operation = update_case
    plugin = Path(request["candidate"]["installed_plugin_root"])
    for filename in gate.PROCEDURES:
        (plugin / "assets/podway/procedures" / filename).write_bytes(
            (root / "task/.podway/procedures" / filename).read_bytes()
        )
    custom = ".podway/procedures/aquarium-goal-v2.yaml"
    original["fixtures"]["task"]["custom"][custom] = gate.sha256(root / "task" / custom)
    write_json(root / "baseline.json", original)
    binding["baseline_sha256"] = gate.sha256(root / "baseline.json")
    operation["mode"] = "compare"
    result = gate.setup_update(request, root, "task")
    assert result["outcome"] == "managed-update-observed"
    assert gate.image_hashes(
        read_window(root, 0, "before")["managed_image"]
    ) == gate.image_hashes(read_window(root, 0, "after")["managed_image"])
    assert (
        gate.sha256(root / "task" / custom)
        == original["fixtures"]["task"]["custom"][custom]
    )


def test_posthoc_handle_and_uncertain_window_do_not_dispatch_or_pass(update_case):
    request, root, original, binding, operation = update_case
    request["candidate"]["managed_updates"] = {"task": "setup-thread"}
    with pytest.raises(gate.GateError) as caught:
        gate.verify_managed_update(request, root, "task", binding, original)
    assert caught.value.outcome == "incomplete"
    write_json(
        root / "operations/task-setup/000.setup-before.json", {"unresolved": True}
    )
    with pytest.raises(gate.GateError) as caught:
        gate.setup_update(request, root, "task")
    assert caught.value.outcome == "incomplete"
    assert operation["calls"] == 0


@pytest.mark.parametrize("separate_candidate_fixtures", [False, True])
def test_incomplete_epic_resume_preserves_task_case_artifacts(
    native_case, monkeypatch, separate_candidate_fixtures
):
    observation, evidence, repository, case_root = native_case
    root = repository.parent
    task_root = root / "task-startup"
    if separate_candidate_fixtures:
        relocated = root / "candidate-fixtures/task"
        relocated.parent.mkdir()
        shutil.move(repository, relocated)
        repository = relocated
        for role in ("executor", "evaluator"):
            assignment = Path(evidence[role + "_assignment"])
            document = gate.read_json(assignment)
            document["work"]["repository"] = str(repository)
            write_json(assignment, document)
    write_json(task_root / "startup-evidence.json", evidence)
    preserved = gate.files(task_root)
    epic = repository.parent / "epic"
    epic.mkdir()
    shutil.copyfile(repository / "greet.py", epic / "greet.py")
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    import native_observation

    monkeypatch.setattr(
        native_observation, "collect", lambda *_: copy.deepcopy(observation)
    )
    monkeypatch.setattr(
        gate, "invoke", lambda *_args, **_kwargs: "actual-existing-thread"
    )
    monkeypatch.setattr(gate, "oracle", lambda *_: [])
    monkeypatch.setattr(
        gate,
        "command",
        lambda *_args, **_kwargs: SimpleNamespace(returncode=0, stdout="", stderr=""),
    )
    monkeypatch.setattr(
        gate,
        "observe",
        lambda _request, target: {
            "status": {
                "procedure": {
                    "id": "aquarium-task-v2"
                    if target == repository
                    else "aquarium-goal-v2"
                }
            },
            "guidance": {
                "node": {
                    "graph_node_id": "document"
                    if target == repository
                    else "record-evidence"
                }
            },
        },
    )
    request = {
        "tools": {"codex": "/tools/codex", "python": sys.executable},
        "authority": {"observer": "Operator", "reference": "VM request"},
        "separate_candidate_fixtures": separate_candidate_fixtures,
    }
    assert gate.smoke(request, root, "task")["outcome"] == "pass"
    with pytest.raises(gate.GateError) as caught:
        gate.smoke(request, root, "epic")
    assert caught.value.outcome == "incomplete"
    epic_root = root / "epic-startup"
    epic_evidence = copy.deepcopy(evidence)
    for key in (
        "executor_assignment",
        "evaluator_assignment",
        "executor_result",
        "evaluator_assessment",
    ):
        original_path = Path(evidence[key])
        target = epic_root / original_path.name
        document = gate.read_json(original_path)
        if key.endswith("assignment"):
            document["work"]["repository"] = str(epic)
        write_json(target, document)
        epic_evidence[key] = str(target)
    write_json(epic_root / "startup-evidence.json", epic_evidence)
    assert gate.smoke(request, root, "epic")["outcome"] == "pass"
    assert gate.files(task_root) == preserved
    assert gate.smoke(request, root, "task")["outcome"] == "pass"
    wrong_case = copy.deepcopy(evidence)
    wrong_case["executor_assignment"] = epic_evidence["executor_assignment"]
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, wrong_case, repository, case_root)
    assert caught.value.outcome == "incomplete"
    assert gate.files(task_root) == preserved


@pytest.mark.parametrize("malformed", ["null-target", "criteria-object"])
def test_malformed_report_refreshes_stale_pass_with_structured_incomplete(
    native_case, monkeypatch, capsys, malformed
):
    observation, evidence, repository, case_root = native_case
    path = Path(evidence["evaluator_assessment"])
    document = gate.read_json(path)
    if malformed == "null-target":
        document["target"] = None
    else:
        document["criteria"] = {row["id"]: row for row in document["criteria"]}
    write_json(path, document)
    observation["descendants"][1]["items"][-1]["text"] = json.dumps(document)
    root = repository.parent
    write_json(root / "result.json", {"outcome": "pass", "old": True})
    monkeypatch.setattr(gate, "load_request", lambda *_: ({}, root, {}))
    monkeypatch.setattr(
        gate,
        "run_gate",
        lambda *_: gate.validate_native_case(
            observation, evidence, repository, case_root
        ),
    )
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "run", "--request", "request.json"])
    assert gate.main() == 2
    result = json.loads(capsys.readouterr().out)
    assert result["outcome"] == "incomplete"
    assert gate.read_json(root / "result.json") == result
    assert "old" not in result


@pytest.mark.parametrize(
    "name,procedure,node,passes",
    [
        ("task", "aquarium-task-v2", "document", True),
        ("epic", "aquarium-goal-v2", "record-evidence", True),
        ("task", "aquarium-goal-v2", "record-evidence", False),
        ("epic", "aquarium-task-v2", "document", False),
        ("task", "aquarium-task-v2", "record-evidence", False),
        ("epic", "aquarium-goal-v2", "document", False),
    ],
)
def test_each_startup_case_requires_its_correct_procedure_and_progression(
    name, procedure, node, passes
):
    current = {
        "status": {"procedure": {"id": procedure}},
        "guidance": {"node": {"graph_node_id": node}},
    }
    if passes:
        gate.verify_startup_state(name, current)
    else:
        with pytest.raises(gate.GateError):
            gate.verify_startup_state(name, current)


def test_recovery_reuses_same_invocation_without_dispatch(tmp_path, monkeypatch):
    directory = tmp_path / "operations/task-startup"
    write_json(
        directory / "000.invocation.json",
        {"exit": 0, "thread_id": "actual-existing-thread"},
    )
    (directory / "000.jsonl").write_text(
        '{"type":"thread.started","thread_id":"actual-existing-thread"}\n'
    )
    monkeypatch.setattr(
        gate.subprocess,
        "run",
        lambda *_args, **_kwargs: pytest.fail("replayed native work"),
    )
    assert (
        gate.invoke({}, tmp_path, "task-startup", "new prompt")
        == "actual-existing-thread"
    )


def test_initial_candidate_setup_can_resume_known_native_handle(tmp_path):
    (tmp_path / "task").mkdir()
    native = tmp_path / "codex"
    native.write_text(
        f"#!{sys.executable}\n"
        "import json,sys\n"
        "sys.stdin.read()\n"
        "print(json.dumps({'type':'thread.started','thread_id':sys.argv[-2]}))\n"
    )
    native.chmod(0o755)
    request = {"tools": {"codex": str(native)}, "authority": {"observer": "Operator"}}
    handle = "known-released-native-thread"
    assert (
        gate.invoke(
            request,
            tmp_path,
            "task-setup",
            "Invoke installed setup",
            resume_thread=handle,
        )
        == handle
    )
    receipt = gate.read_json(tmp_path / "operations/task-setup/000.invocation.json")
    assert receipt["argv"][-3:] == ["resume", handle, "-"]
    assert receipt["input_sha256"] == gate.sha256(
        tmp_path / "operations/task-setup/000.input"
    )


@pytest.mark.parametrize("handle", [None, "known-native-thread"])
def test_failed_native_invocation_retains_actual_exit_and_known_handle(
    tmp_path, handle
):
    (tmp_path / "task").mkdir()
    native = tmp_path / "codex"
    native.write_text(
        f"#!{sys.executable}\nimport sys\nsys.stdin.read()\nsys.exit(1)\n"
    )
    native.chmod(0o755)
    request = {"tools": {"codex": str(native)}, "authority": {"observer": "Operator"}}
    with pytest.raises(gate.GateError) as caught:
        gate.invoke(
            request, tmp_path, "task-setup", "Actual input", resume_thread=handle
        )
    assert caught.value.outcome == "incomplete"
    receipt = gate.read_json(tmp_path / "operations/task-setup/000.invocation.json")
    assert receipt["exit"] == 1
    assert receipt["thread_id"] == handle
    assert receipt["handle_source"] == ("known-resume" if handle else "unavailable")
    assert receipt["input_sha256"] == gate.sha256(
        tmp_path / "operations/task-setup/000.input"
    )


def test_unknown_previous_dispatch_is_not_replayed(tmp_path, monkeypatch):
    directory = tmp_path / "operations/task-startup"
    directory.mkdir(parents=True)
    (directory / "000.jsonl").write_text(
        '{"type":"thread.started","thread_id":"uncertain-thread"}\n'
    )
    monkeypatch.setattr(
        gate.subprocess,
        "run",
        lambda *_args, **_kwargs: pytest.fail("replayed uncertain work"),
    )
    with pytest.raises(gate.GateError) as caught:
        gate.invoke({}, tmp_path, "task-startup", "new prompt")
    assert caught.value.outcome == "incomplete"


def test_cleanup_rejects_pending_descendants(native_case):
    observation, _, _, _ = native_case
    observation["root"]["turns"] = [{"status": "completed"}]
    gate.verify_settlement(observation)
    observation["descendants"][1]["turns"][-1]["status"] = "inProgress"
    with pytest.raises(gate.GateError) as caught:
        gate.verify_settlement(observation)
    assert caught.value.outcome == "incomplete"


def test_terminal_recovery_history_does_not_require_every_old_turn_to_succeed(
    native_case,
):
    observation, evidence, repository, case_root = native_case
    observation["descendants"][0]["turns"].insert(
        0, {"status": "interrupted", "error": None}
    )
    assert (
        gate.validate_native_case(observation, evidence, repository, case_root)[
            "executor_thread"
        ]
        == "executor"
    )


def test_public_reader_uses_bounded_native_read_api_and_exits(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    from native_observation import collect

    executable = tmp_path / "codex"
    log = tmp_path / "requests.jsonl"
    executable.write_text(
        f"#!{sys.executable}\n"
        "import json,sys\n"
        f"log={str(log)!r}\n"
        "for line in sys.stdin:\n"
        " q=json.loads(line)\n"
        " if 'id' not in q: continue\n"
        " with open(log,'a') as f: f.write(json.dumps(q)+'\\n')\n"
        " method=q['method']; params=q['params']; tid=params.get('threadId','root')\n"
        " if method=='initialize': result={}\n"
        " elif method=='thread/read': result={'thread':{'id':tid,'cwd':'.','parentThreadId':None if tid=='root' else 'root','path':'unneeded-private-path','status':{'type':'notLoaded'}}}\n"
        " elif method=='thread/list': result={'data':[{'id':'executor'}],'nextCursor':None}\n"
        " elif method=='thread/turns/list': result={'data':[{'id':'turn','status':'completed','error':None}],'nextCursor':None}\n"
        " elif method=='thread/items/list':\n"
        "  items=[{'type':'subAgentActivity','id':'spawn','kind':'started','agentPath':'/root/executor','agentThreadId':'executor'}] if tid=='root' else [{'type':'agentMessage','text':'Actual child result','phase':'final_answer'}]\n"
        "  items.append({'type':'reasoning','text':'unneeded'})\n"
        "  result={'data':[{'item':i} for i in items],'nextCursor':None}\n"
        " else: raise RuntimeError(method)\n"
        " print(json.dumps({'id':q['id'],'result':result}),flush=True)\n"
    )
    executable.chmod(0o755)
    observation = collect(str(executable), tmp_path, "root")
    assert observation["reader_exit"] is not None
    assert observation["descendants"][0]["metadata"]["parentThreadId"] == "root"
    assert "path" not in observation["root"]["metadata"]
    assert not any(item["type"] == "reasoning" for item in observation["root"]["items"])
    requests = [json.loads(line) for line in log.read_text().splitlines()]
    listed = next(
        item["params"] for item in requests if item["method"] == "thread/list"
    )
    assert listed["ancestorThreadId"] == "root"
    assert listed["useStateDbOnly"] is True
    assert all(
        item["params"]["itemsView"] == "full"
        for item in requests
        if item["method"] == "thread/turns/list"
    )
    assert not any(
        item["method"] in {"thread/start", "thread/resume", "turn/start"}
        for item in requests
    )


def test_changed_upgrade_candidate_cannot_reuse_old_success(
    tmp_path, candidate, monkeypatch
):
    monkeypatch.setattr(
        gate, "verify_candidate", lambda *_: {"git_sha": "new-candidate"}
    )
    monkeypatch.setattr(gate, "versions", lambda *_: {"aquarium": "candidate"})
    monkeypatch.setattr(gate, "installed_plugin", lambda *_: {"version": "candidate"})
    write_json(tmp_path / "baseline.json", {"schema": "aquarium.vm-baseline/v1"})
    write_json(
        tmp_path / "upgrade-observation.json",
        {
            "candidate": {"git_sha": "old-candidate"},
            "baseline_sha256": gate.sha256(tmp_path / "baseline.json"),
            "combination": {"aquarium": "candidate"},
        },
    )
    result = gate.run_gate({"candidate": candidate, "authority": {}}, tmp_path)
    assert result["outcome"] == "incomplete"
    assert result["cases"] == []
    assert result["candidate"] == {"git_sha": "new-candidate"}


def test_release_acceptance_reconnect_retains_v017_writer_contract(
    tmp_path, candidate, monkeypatch
):
    binding = {"git_sha": "candidate"}
    combination = {"podway": "v0.2.19"}
    legacy = {
        "schema": "aquarium.vm-baseline/v1",
        "podway_contract_generation": 2,
        "combination": {"podway": "v0.2.17"},
        "fixtures": {name: {"observation": "v6"} for name in gate.FIXTURES},
    }
    baseline_path = tmp_path / "baseline.json"
    write_json(baseline_path, legacy)
    upgrade = {
        "candidate": binding,
        "baseline_sha256": gate.sha256(baseline_path),
        "combination": combination,
        "fixtures": legacy["fixtures"],
    }
    write_json(tmp_path / "upgrade-observation.json", upgrade)
    monkeypatch.setattr(gate, "verify_candidate", lambda *_: binding)
    monkeypatch.setattr(gate, "versions", lambda *_: combination)
    monkeypatch.setattr(gate, "installed_plugin", lambda *_: {})
    monkeypatch.setattr(gate, "smoke", lambda *_: {"outcome": "pass"})
    preservation = []
    monkeypatch.setattr(
        gate,
        "verify_preservation",
        lambda _request, _root, original, _installed: preservation.append(original),
    )
    result = gate.run_gate({"candidate": candidate, "authority": {}}, tmp_path)
    assert result["outcome"] == "pass"
    assert preservation == [
        {**legacy, "fixtures": {"preservation": legacy["fixtures"]["preservation"]}}
    ]


def test_make_target_is_external_to_normal_aggregate():
    result = subprocess.run(
        ["make", "-n", "test"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0
    assert " -B tests/vm/run_acceptance.py run" not in result.stdout
    result = subprocess.run(
        ["make", "-n", "test-vm"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert " -B tests/vm/run_acceptance.py run" in result.stdout


@pytest.mark.parametrize(
    "schema,accepted",
    [("podway.observation-result/v6", True), ("podway.observation-result/v5", False)],
)
def test_explicit_generation2_vm_observation_never_falls_back(
    tmp_path, monkeypatch, schema, accepted
):
    calls = []

    def command(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {"schema": "podway.output/v4", "result": {"schema": schema}}
            ),
        )

    monkeypatch.setattr(gate, "command", command)
    request = {"tools": {"podway": "/tools/podway"}, "podway_contract_generation": 2}
    if accepted:
        assert gate.observe(request, tmp_path)["schema"] == schema
    else:
        with pytest.raises(gate.GateError):
            gate.observe(request, tmp_path)
    assert len(calls) == 1
    assert calls[0][1:3] == ["--contract-generation", "2"]


@pytest.mark.parametrize("generation", [True, 0, 3, "2", None])
def test_vm_observer_rejects_invalid_contract_selection(generation):
    with pytest.raises(gate.GateError):
        gate.podway_generation_options({"podway_contract_generation": generation})


@pytest.mark.parametrize("generation", [1, 2])
def test_baseline_authoring_checks_honor_the_explicit_generation(
    tmp_path, monkeypatch, generation
):
    repository = tmp_path / "task"
    (repository / ".git").mkdir(parents=True)
    procedures = repository / ".podway/procedures"
    procedures.mkdir(parents=True)
    (procedures / gate.PROCEDURES[0]).write_text("fixture source")
    combination = {
        "aquarium": "0.1.21",
        "podway": "v0.2.14" if generation == 1 else "v0.2.15",
    }
    monkeypatch.setattr(gate, "versions", lambda *args: combination)

    class Captured(Exception):
        pass

    calls = []

    def command(argv, **kwargs):
        calls.append((argv, kwargs))
        raise Captured

    monkeypatch.setattr(gate, "command", command)
    request = {
        "tools": {"podway": "/tools/podway"},
        "released_plugin_root": str(tmp_path / "plugin"),
        "baseline_combination": combination,
        "podway_contract_generation": generation,
    }
    with pytest.raises(Captured):
        gate.baseline(request, tmp_path)
    assert len(calls) == 1
    argv, kwargs = calls[0]
    assert ("--contract-generation" in argv) == (generation == 2)
    assert "procedure" in argv and "check" in argv
    assert "--worktree" not in argv
    assert kwargs["cwd"] == repository


@pytest.mark.parametrize("generation", [None, 1, 2])
def test_baseline_records_original_generation_without_candidate_rebinding(
    tmp_path, monkeypatch, generation
):
    for name in gate.FIXTURES:
        (tmp_path / name / ".git").mkdir(parents=True)
        path = tmp_path / name / ".podway/procedures/fixture.yaml"
        path.parent.mkdir(parents=True)
        path.write_text("original source")
    monkeypatch.setattr(gate, "PROCEDURES", ["fixture.yaml"])
    monkeypatch.setattr(gate, "versions", lambda *args: {"aquarium": "0.1.22"})
    monkeypatch.setattr(gate, "command", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        gate,
        "snapshot",
        lambda *args: {
            "custom": {"fixture.yaml": "original"},
            "observation": {
                "schema": "podway.observation-result/v6"
                if generation == 2
                else "podway.observation-result/v5"
            },
            "git_status": " M fixture.yaml",
        },
    )
    for name in ("verify_setup", "installed_plugin", "plugin_files", "discover"):
        monkeypatch.setattr(gate, name, lambda *args, **kwargs: {})
    request = {
        "tools": {"podway": "/original/podway"},
        "released_plugin_root": str(tmp_path / "plugin"),
        "released_marketplace_root": "prior",
        "baseline_combination": {"aquarium": "0.1.22"},
        "baseline_setup": {name: "original-" + name for name in gate.FIXTURES},
        "authority": {"observer": "synthetic"},
    }
    if generation is not None:
        request["podway_contract_generation"] = generation
    gate.baseline(request, tmp_path)
    original = (tmp_path / "baseline.json").read_bytes()
    assert json.loads(original)["podway_contract_generation"] == (generation or 1)
    request["podway_contract_generation"] = 2
    request["tools"]["podway"] = "/candidate/podway"
    assert (tmp_path / "baseline.json").read_bytes() == original


@pytest.mark.parametrize("original_generation", ["legacy", 1, 2, True, 0, 3, "2", None])
def test_separate_fixtures_observe_original_writer_generation(
    tmp_path, monkeypatch, original_generation
):
    observation = {
        "status": {
            "session": {"id": "original-session", "revision": 7, "lifecycle": "active"},
            "procedure": {"digest": "original-source"},
        }
    }
    before = {
        "fixtures": {
            "preservation": {
                "protected": {},
                "custom": {},
                "git_head": "original-head",
                "index": "",
                "observation": observation,
            }
        }
    }
    if original_generation != "legacy":
        before["podway_contract_generation"] = original_generation
    original = copy.deepcopy(before)
    request = {
        "separate_candidate_fixtures": True,
        "podway_contract_generation": 2,
        "tools": {"podway": "/candidate/podway"},
        "baseline_tools": {"podway": "/original/podway"},
    }
    original_request = copy.deepcopy(request)
    monkeypatch.setattr(gate, "PROCEDURES", [])
    monkeypatch.setattr(
        gate,
        "git",
        lambda repository, *args: (
            "original-head" if args == ("rev-parse", "HEAD") else ""
        ),
    )
    calls = []

    def observe(selected, repository):
        options = gate.podway_generation_options(selected)
        calls.append((selected, repository, options))
        return observation

    monkeypatch.setattr(gate, "observe", observe)
    monkeypatch.setattr(
        gate,
        "snapshot",
        lambda selected, repository, plugin: {
            "candidate": str(repository),
            "generation": selected["podway_contract_generation"],
        },
    )
    if (
        type(original_generation) is int
        and original_generation in (1, 2)
        or original_generation == "legacy"
    ):
        result = gate.verify_preservation(
            request, tmp_path, before, tmp_path / "installed"
        )
        selected, repository, options = calls[0]
        assert selected["tools"] == request["baseline_tools"]
        assert repository == tmp_path / "preservation"
        assert options == (
            ["--contract-generation", "2"] if original_generation == 2 else []
        )
        assert result["preservation"] == {
            "candidate": str(tmp_path / "candidate-fixtures/preservation"),
            "generation": 2,
        }
    else:
        with pytest.raises(gate.GateError):
            gate.verify_preservation(request, tmp_path, before, tmp_path / "installed")
        assert not calls
    assert request == original_request
    assert before == original


def test_candidate_fixtures_preserve_git_work_without_old_runtime(tmp_path):
    for name in gate.FIXTURES:
        source = tmp_path / name
        source.mkdir()
        gate.git(source, "init", "-q")
        gate.git(source, "config", "user.name", "Fixture")
        gate.git(source, "config", "user.email", "fixture@example.invalid")
        (source / ".gitignore").write_text(".podway/runtime/\n")
        (source / "work.txt").write_text("committed\n")
        gate.git(source, "add", ".")
        gate.git(source, "commit", "-qm", "fixture")
        (source / "work.txt").write_text("staged\n")
        gate.git(source, "add", "work.txt")
        (source / "work.txt").write_text("unstaged\n")
        runtime = source / ".podway/runtime/store"
        runtime.parent.mkdir(parents=True)
        runtime.write_bytes(b"original writer state")
        (source / "sentinel.txt").write_text("preserve\n")
    gate.prepare_candidate_fixtures({}, tmp_path)
    for name in gate.FIXTURES:
        original = tmp_path / name
        candidate = gate.fixture_path(
            {"separate_candidate_fixtures": True}, tmp_path, name
        )
        assert gate.git(candidate, "ls-files", "--stage") == gate.git(
            original, "ls-files", "--stage"
        )
        assert gate.git(candidate, "status", "--porcelain") == gate.git(
            original, "status", "--porcelain"
        )
        assert (candidate / "work.txt").read_text() == "unstaged\n"
        assert (candidate / "sentinel.txt").read_text() == "preserve\n"
        assert not (candidate / ".podway/runtime").exists()
        (candidate / "work.txt").write_text("candidate edit\n")
        assert (original / "work.txt").read_text() == "unstaged\n"
        assert (
            original / ".podway/runtime/store"
        ).read_bytes() == b"original writer state"
    with pytest.raises(gate.GateError):
        gate.prepare_candidate_fixtures({}, tmp_path)


@pytest.mark.parametrize("code", ["SESSION_NOT_FOUND", "WORKSPACE_NOT_INITIALIZED"])
def test_optional_observation_accepts_only_absent_runtime(monkeypatch, tmp_path, code):
    request = {"tools": {"podway": "/tools/podway"}, "podway_contract_generation": 2}
    monkeypatch.setattr(
        gate,
        "command",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=5, stdout=json.dumps({"schema": "podway.error/v2", "code": code})
        ),
    )
    assert gate.observe(request, tmp_path, optional=True) is None
    with pytest.raises(gate.GateError):
        gate.observe(request, tmp_path)
    monkeypatch.setattr(
        gate,
        "command",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=5,
            stdout=json.dumps(
                {"schema": "podway.error/v2", "code": "WORKSPACE_CONTRACT_MISMATCH"}
            ),
        ),
    )
    with pytest.raises(gate.GateError):
        gate.observe(request, tmp_path, optional=True)


@pytest.mark.parametrize(
    ("version", "schema", "accepted"),
    [
        ("v0.2.17", "podway.observation-result/v6", True),
        ("v0.2.19", "podway.observation-result/v6", False),
        ("v0.2.19", "podway.observation-result/v8", True),
    ],
)
def test_vm_observer_selects_the_sealed_writer_schema(
    tmp_path, monkeypatch, version, schema, accepted
):
    def command(argv, *, check):
        assert argv[1:3] == ["--contract-generation", "2"]
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "schema": "podway.output/v4",
                    "result": {"schema": schema},
                }
            ),
        )

    monkeypatch.setattr(gate, "command", command)
    request = {
        "tools": {"podway": "/fixture/podway"},
        "podway_version": version,
        "podway_contract_generation": 2,
    }
    if accepted:
        assert gate.observe(request, tmp_path)["schema"] == schema
    else:
        with pytest.raises(gate.GateError, match="unsupported Podway observation"):
            gate.observe(request, tmp_path)


def test_fresh_v3_setup_windows_record_absent_sources(tmp_path):
    request = {"podway_version": "v0.2.19"}
    missing = gate.managed_image(tmp_path, request)
    assert len(missing) == 10 and all(
        value is None for value in gate.image_hashes(missing, request).values()
    )
    path = tmp_path / ".podway/procedures/aquarium-task-v3.yaml"
    path.parent.mkdir(parents=True)
    path.write_text("fixture candidate Base")
    observed = gate.image_hashes(gate.managed_image(tmp_path, request), request)
    assert observed["aquarium-task-v3.yaml"] == gate.sha256(path)
    assert observed["aquarium-task-default-v3.yaml"] is None


def test_verify_candidate_rejects_mismatched_host_manifests(candidate):
    artifact = Path(candidate["artifact_root"])
    claude_manifest = artifact / "plugins/aquarium/.claude-plugin/plugin.json"
    write_json(claude_manifest, {"name": "aquarium", "version": "0.1.20"})
    installed = Path(candidate["installed_plugin_root"])
    shutil.rmtree(installed)
    shutil.copytree(artifact / "plugins/aquarium", installed)
    with pytest.raises(gate.GateError) as caught:
        verify(candidate)
    assert caught.value.outcome == "fail"


def test_agy_primary_dispatch_works_without_codex(tmp_path, monkeypatch):
    fake_agy = tmp_path / "fake-agy"
    fake_agy.write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "argv = sys.argv[1:]\n"
        "if argv == ['--version']:\n"
        "    print('agy 2.0.0')\n"
        "elif argv[:3] == ['plugin', 'list', '--json']:\n"
        "    print(json.dumps([{'name': 'aquarium', 'version': '0.1.24', 'installed': True, 'enabled': True}]))\n"
        "elif argv[:2] == ['plugin', 'validate']:\n"
        "    print(json.dumps({'valid': True}))\n"
        "elif any(a.startswith('-p=') for a in argv):\n"
        "    assert '--output-format=stream-json' in argv\n"
        "    assert '--mode=auto' in argv\n"
        "    assert sys.stdin.read() == ''\n"
        "    print(json.dumps({'type': 'init', 'conversation_id': 'conv-agy-001'}))\n"
        "    print(json.dumps({'type': 'result', 'status': 'completed', 'text': 'ok'}))\n"
        "else:\n"
        "    sys.exit(2)\n"
    )
    fake_agy.chmod(0o755)
    fake_podway = tmp_path / "fake-podway"
    fake_podway.write_text(
        f"#!{sys.executable}\n"
        "import json\n"
        "print(json.dumps({'schema': 'podway.output/v4', 'result': {'schema': 'podway.version-result/v2', 'version': 'v0.2.19'}}))\n"
    )
    fake_podway.chmod(0o755)

    plugin = tmp_path / "installed/aquarium"
    write_json(
        plugin / ".antigravity-plugin/plugin.json",
        {"name": "aquarium", "version": "0.1.24"},
    )
    for skill in ("dev-setup", "task-handler", "epic-handler"):
        p = plugin / "skills" / skill / "SKILL.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"# aquarium:{skill}\n")
    marketplace = tmp_path / "source"
    shutil.copytree(plugin, marketplace / "plugins/aquarium")
    fixture_repo = tmp_path / "run/task"
    fixture_repo.mkdir(parents=True)

    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    monkeypatch.delenv("AQUARIUM_GUEST_CODEX", raising=False)
    request = {
        "host": "agy",
        "podway_version": "v0.2.19",
        "podway_contract_generation": 2,
        "authority": {"observer": "test-observer"},
        "tools": {
            "agy": str(fake_agy),
            "podway": str(fake_podway),
            "python": sys.executable,
        },
    }
    assert gate._active_host(request) == "agy"
    assert gate.versions(request, plugin) == {
        "aquarium": "0.1.24",
        "agy": "2.0.0",
        "podway": "v0.2.19",
    }
    row = gate.installed_plugin(request, marketplace, plugin)
    assert row["name"] == "aquarium" and row["version"] == "0.1.24"
    disc = gate.discover(request, fixture_repo, plugin)
    assert disc["plugin_list"]["exit_code"] == 0
    assert disc["plugin_validate"]["exit_code"] == 0
    conv_id = gate.invoke(request, tmp_path / "run", "task", "run smoke")
    assert conv_id == "conv-agy-001"
    # H1: Missing brain dir AND missing stream log must fail closed (never fabricate completion).
    monkeypatch.setenv("AQUARIUM_GUEST_HOME", str(tmp_path / "isolated-home"))
    with pytest.raises(gate.GateError, match="AGY observation unavailable"):
        gate._collect_native(request, fixture_repo, "conv-nonexistent")
    # Real stream-json log succeeds with per-invocation turn ID and passes verify_settlement().
    stream_log = tmp_path / "run/operations/task/000.jsonl"
    observed = gate._collect_native(
        request, fixture_repo, conv_id, stream_log=stream_log
    )
    assert observed["host"] == "agy"
    assert observed["root"]["metadata"]["id"] == "conv-agy-001"
    assert observed["root"]["metadata"]["cwd"] == str(fixture_repo)
    assert observed["root"]["turns"][-1]["id"] == "stream-000"
    assert observed["root"]["turns"][-1]["status"] == "completed"
    gate.verify_settlement(observed)
    # N1: Mismatched conversation_id in stream fails closed.
    with pytest.raises(gate.GateError, match="conversation_id mismatch"):
        gate._collect_native(request, fixture_repo, "conv-other", stream_log=stream_log)
    # N1: Resumed multi-invocation AGY setup produces distinct per-invocation turn & item IDs
    # so verify_setup(..., before=first, stream_logs=[log0, log1]) advances cleanly.
    resumed_dir = tmp_path / "run/operations/task-setup"
    resumed_dir.mkdir(parents=True)
    proc_dir = fixture_repo / ".podway/procedures"
    proc_dir.mkdir(parents=True)
    for proc in gate.SCOPED_PROCEDURES:
        (proc_dir / proc).write_text("procedure: stub\n")
    log0 = resumed_dir / "000.jsonl"
    log0.write_text(
        "\n".join(
            [
                json.dumps({"type": "init", "conversation_id": "conv-resumed"}),
                json.dumps({"role": "user", "text": "Invoke $aquarium:dev-setup"}),
                json.dumps(
                    {
                        "type": "tool_use",
                        "command": f"python3 {plugin.resolve()}/tools/setup.py",
                        "exitCode": 0,
                    }
                ),
                json.dumps(
                    {"type": "result", "status": "completed", "text": "initial ok"}
                ),
            ]
        )
        + "\n"
    )
    first_setup = gate.verify_setup(
        request,
        tmp_path / "run",
        "task",
        "conv-resumed",
        plugin=plugin,
        stream_logs=[log0],
    )
    assert first_setup["completed_turn_ids"] == ["stream-000"]
    log1 = resumed_dir / "001.jsonl"
    log1.write_text(
        "\n".join(
            [
                json.dumps({"type": "init", "conversation_id": "conv-resumed"}),
                json.dumps(
                    {"role": "user", "text": "Continue $aquarium:dev-setup approval"}
                ),
                json.dumps(
                    {
                        "type": "tool_use",
                        "command": f"python3 {plugin.resolve()}/tools/setup.py --apply",
                        "exitCode": 0,
                    }
                ),
                json.dumps(
                    {"type": "result", "status": "completed", "text": "resumed ok"}
                ),
            ]
        )
        + "\n"
    )
    second_setup = gate.verify_setup(
        request,
        tmp_path / "run",
        "task",
        "conv-resumed",
        plugin=plugin,
        before=first_setup,
        stream_logs=[log0, log1],
    )
    assert second_setup["completed_turn_ids"] == ["stream-000", "stream-001"]
    assert set(second_setup["completed_turn_ids"]) - set(
        first_setup["completed_turn_ids"]
    ) == {"stream-001"}
    # N1: Brain-only transcript MUST carry an explicit terminal completion record;
    # assistant text alone stays inProgress and fails settlement.
    brain_incomplete = (
        tmp_path / "isolated-home/.gemini/antigravity-cli/brain/conv-agy-no-terminal"
    )
    (brain_incomplete / ".system_generated/logs").mkdir(parents=True)
    (brain_incomplete / ".system_generated/logs/transcript.jsonl").write_text(
        json.dumps({"role": "assistant", "text": "partial without terminal event"})
        + "\n"
    )
    inc_obs = gate._collect_native(request, fixture_repo, "conv-agy-no-terminal")
    assert inc_obs["root"]["turns"][-1]["status"] == "inProgress"
    with pytest.raises(gate.GateError, match="turn completion|active native turn"):
        gate.verify_settlement(inc_obs)
    # Real AGY brain dir WITH explicit terminal record works and passes settlement.
    brain_dir = tmp_path / "isolated-home/.gemini/antigravity-cli/brain/conv-agy-brain"
    logs_dir = brain_dir / ".system_generated/logs"
    logs_dir.mkdir(parents=True)
    (logs_dir / "transcript.jsonl").write_text(
        json.dumps({"role": "user", "text": "Invoke $aquarium:dev-setup"})
        + "\n"
        + json.dumps({"role": "assistant", "text": "done", "thinking": "secret"})
        + "\n"
        + json.dumps({"type": "result", "status": "completed"})
        + "\n"
    )
    brain_obs = gate._collect_native(request, fixture_repo, "conv-agy-brain")
    assert brain_obs["root"]["turns"][-1]["status"] == "completed"
    assert brain_obs["root"]["turns"][-1]["id"] != "turn-0"
    assert "secret" not in json.dumps(brain_obs)
    gate.verify_settlement(brain_obs)
    # F4: Brain fallback item IDs match identically between brain-only and mixed (brain + stream) modes.
    brain_only_ids = [item["id"] for item in brain_obs["root"]["items"]]
    mixed_log = tmp_path / "mixed-brain.jsonl"
    mixed_log.write_text(
        json.dumps({"type": "init", "conversation_id": "conv-agy-brain"})
        + "\n"
        + json.dumps({"type": "result", "status": "completed", "text": "mixed ok"})
        + "\n"
    )
    mixed_obs = gate._collect_native(
        request, fixture_repo, "conv-agy-brain", stream_log=mixed_log
    )
    mixed_ids = [item["id"] for item in mixed_obs["root"]["items"]]
    assert mixed_ids[: len(brain_only_ids)] == brain_only_ids
    # F3: Resumed brain transcript [turn1 completed, turn2 user + partial text] resets to inProgress.
    brain_resumed = (
        tmp_path
        / "isolated-home/.gemini/antigravity-cli/brain/conv-agy-resumed-partial"
    )
    (brain_resumed / ".system_generated/logs").mkdir(parents=True)
    (brain_resumed / ".system_generated/logs/transcript.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"role": "user", "text": "turn 1"}),
                json.dumps({"role": "assistant", "text": "turn 1 done"}),
                json.dumps({"type": "result", "status": "completed"}),
                json.dumps({"role": "user", "text": "turn 2 follow-up"}),
                json.dumps({"role": "assistant", "text": "turn 2 partial"}),
            ]
        )
        + "\n"
    )
    resumed_obs = gate._collect_native(
        request, fixture_repo, "conv-agy-resumed-partial"
    )
    assert resumed_obs["root"]["turns"][-1]["status"] == "inProgress"
    with pytest.raises(gate.GateError, match="turn completion|active native turn"):
        gate.verify_settlement(resumed_obs)
    # H1: A killed/truncated AGY stream with NO terminal result event stays inProgress and fails settlement.
    killed_log = tmp_path / "killed.jsonl"
    killed_log.write_text(
        json.dumps({"type": "init", "conversation_id": "conv-killed"}) + "\n"
    )
    killed_obs = gate._collect_native(
        request, fixture_repo, "conv-killed", stream_log=killed_log
    )
    assert killed_obs["root"]["turns"][-1]["status"] == "inProgress"
    with pytest.raises(gate.GateError, match="turn completion|active native turn"):
        gate.verify_settlement(killed_obs)
    # H1 + L4: `conversations/` parent is allowed; `.pb`/sensitive paths refused; corrupt JSON raises ObservationError.
    import native_observation

    conv_parent = tmp_path / "conversations/conv-1"
    (conv_parent / ".system_generated/logs").mkdir(parents=True)
    (conv_parent / ".system_generated/logs/transcript.jsonl").write_text(
        json.dumps({"role": "assistant", "text": "ok"}) + "\n"
    )
    assert native_observation.collect_agy(conv_parent)["host"] == "agy"
    pb_file = tmp_path / "state.pb"
    pb_file.write_bytes(b"binary")
    assert native_observation._is_sensitive_agy_path(pb_file) is True
    (conv_parent / ".system_generated/subagents").mkdir(parents=True)
    (conv_parent / ".system_generated/subagents/bad.json").write_text("{corrupt")
    with pytest.raises(native_observation.ObservationError, match="cannot parse AGY"):
        native_observation.collect_agy(conv_parent)


def test_agy_primary_verify_candidate_gate_and_smoke_prompt(
    candidate, tmp_path, monkeypatch
):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    monkeypatch.delenv("AQUARIUM_GUEST_CODEX", raising=False)
    artifact = Path(candidate["artifact_root"])
    dev_version = json.loads(
        (artifact / "plugins/aquarium/.codex-plugin/plugin.json").read_text()
    )["version"]
    # Build a distinct AGY host-artifact payload carrying only .antigravity-plugin/plugin.json
    host_pkg = tmp_path / "host-artifacts/agy/plugin"
    shutil.copytree(artifact / "plugins/aquarium", host_pkg)
    shutil.rmtree(host_pkg / ".codex-plugin")
    write_json(
        host_pkg / ".antigravity-plugin/plugin.json",
        {"name": "aquarium", "version": dev_version},
    )
    (host_pkg / "agy-host-marker.txt").write_text("agy-built\n")
    installed = tmp_path / "home/.gemini/config/plugins/aquarium"
    shutil.copytree(host_pkg, installed)
    staged_marketplace = tmp_path / "home/.aquarium-vm-marketplaces/artifact"
    shutil.copytree(host_pkg, staged_marketplace)

    agy_candidate = {
        **candidate,
        "host": "agy",
        "host_artifact_root": str(host_pkg),
        "installed_plugin_root": str(installed),
        "marketplace_root": str(staged_marketplace),
    }
    binding = verify(agy_candidate)
    assert binding["git_sha"] == candidate["git_sha"]
    assert binding["installed_plugin_root"] == str(installed)
    assert gate.files(staged_marketplace) == gate.files(host_pkg)

    # Tampering with installed bytes or host_artifact_root version must fail closed.
    (installed / "agy-host-marker.txt").write_text("tampered\n")
    with pytest.raises(gate.GateError) as caught:
        verify(agy_candidate)
    assert caught.value.outcome == "fail"
    (installed / "agy-host-marker.txt").write_text("agy-built\n")

    write_json(
        host_pkg / ".antigravity-plugin/plugin.json",
        {"name": "aquarium", "version": "0.0.1-wrong"},
    )
    shutil.rmtree(installed)
    shutil.copytree(host_pkg, installed)
    with pytest.raises(gate.GateError, match="host-built plugin version"):
        verify(agy_candidate)

    # smoke() prompt must be host-aware (AGY when host == agy, Codex when codex).
    captured_prompts: dict[str, str] = {}

    def fake_invoke(request, root, case, prompt, **_kwargs):
        captured_prompts[request["host"]] = prompt
        raise gate.GateError("stop-after-prompt")

    monkeypatch.setattr(gate, "invoke", fake_invoke)
    for host_name in ("agy", "codex"):
        run_root = tmp_path / f"smoke-{host_name}"
        (run_root / "task").mkdir(parents=True)
        req = {
            "host": host_name,
            "podway_version": "v0.2.19",
            "authority": {"observer": "obs", "reference": "ref"},
            "tools": {
                host_name: "/fake/bin",
                "podway": "/fake/p",
                "python": "/fake/py",
            },
        }
        with pytest.raises(gate.GateError, match="stop-after-prompt"):
            gate.smoke(req, run_root, "task")
    assert "native AGY three-agent Independent Review" in captured_prompts["agy"]
    assert "native Codex three-agent Independent Review" not in captured_prompts["agy"]
    assert "native Codex three-agent Independent Review" in captured_prompts["codex"]


def test_agy_1_5_22_live_stream_json_parsing_and_fail_closed(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    import native_observation

    fixture_repo = tmp_path / "repo"
    fixture_repo.mkdir()
    isolated_home = tmp_path / "home"
    isolated_home.mkdir()
    conv_id = "b795781b-1111-4222-8333-444455556666"

    # 1. Real AGY 1.5.22 stream-json: thinking step_update + agent_response step_update + nested result SUCCESS
    ok_log = tmp_path / "000.jsonl"
    ok_log.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "event": "step_update",
                        "step_update": {
                            "conversation_id": conv_id,
                            "step_index": 1,
                            "state": "RUNNING",
                            "step_type": "thinking",
                            "text_delta": "super-secret-internal-thought",
                        },
                    }
                ),
                json.dumps(
                    {
                        "event": "step_update",
                        "step_update": {
                            "conversation_id": conv_id,
                            "step_index": 2,
                            "state": "RUNNING",
                            "step_type": "agent_response",
                            "text_delta": "Working...",
                        },
                    }
                ),
                json.dumps(
                    {
                        "event": "step_update",
                        "step_update": {
                            "conversation_id": conv_id,
                            "step_index": 3,
                            "state": "DONE",
                            "step_type": "agent_response",
                            "text_delta": "Step done text",
                        },
                    }
                ),
                json.dumps(
                    {
                        "event": "result",
                        "result": {
                            "conversation_id": conv_id,
                            "status": "SUCCESS",
                            "response": "I have created the requested artifact.",
                            "duration_seconds": 15.67,
                            "num_turns": 1,
                            "usage": {"input_tokens": 120, "output_tokens": 30},
                        },
                    }
                ),
            ]
        )
        + "\n"
    )
    parsed = native_observation.parse_agy_stream_jsonl(ok_log)
    assert parsed["conversation_id"] == conv_id
    assert parsed["terminal_status"] == "completed"
    assert parsed["terminal_error"] is None
    assert gate.thread_id(ok_log) == conv_id

    obs = native_observation.collect_agy_observation(
        conv_id, cwd=fixture_repo, home=isolated_home, stream_log=ok_log
    )
    assert obs["root"]["metadata"]["id"] == conv_id
    assert obs["root"]["metadata"]["status"]["type"] == "idle"
    assert obs["root"]["turns"][-1]["status"] == "completed"
    assert obs["root"]["turns"][-1]["error"] is None
    assert "super-secret-internal-thought" not in json.dumps(obs)
    agent_msgs = [
        item for item in obs["root"]["items"] if item.get("type") == "agentMessage"
    ]
    assert any(
        msg["phase"] == "commentary" and msg["text"] == "Working..."
        for msg in agent_msgs
    )
    assert any(
        msg["phase"] == "final_answer"
        and msg["text"] == "I have created the requested artifact."
        for msg in agent_msgs
    )
    assert "I have created the requested artifact." in gate.final_text(obs["root"])
    gate.verify_settlement(obs)

    # 2. conversation_id extracted solely from nested result event + mismatch fails closed
    result_only_log = tmp_path / "result-only.jsonl"
    result_only_log.write_text(
        json.dumps(
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "DONE",
                    "response": "OK",
                },
            }
        )
        + "\n"
    )
    assert (
        native_observation.parse_agy_stream_jsonl(result_only_log)["conversation_id"]
        == conv_id
    )
    assert gate.thread_id(result_only_log) == conv_id
    codex_log = tmp_path / "codex-started.jsonl"
    codex_log.write_text(
        json.dumps({"type": "thread.started", "thread_id": "codex-thread-99"}) + "\n"
    )
    assert gate.thread_id(codex_log) == "codex-thread-99"
    empty_log = tmp_path / "no-handle.jsonl"
    empty_log.write_text(json.dumps({"event": "heartbeat"}) + "\n")
    assert gate.thread_id(empty_log, missing_ok=True) is None
    with pytest.raises(gate.GateError, match="no public thread handle"):
        gate.thread_id(empty_log)
    with pytest.raises(
        native_observation.ObservationError, match="conversation_id mismatch"
    ):
        native_observation.collect_agy_observation(
            "wrong-conv-id",
            cwd=fixture_repo,
            home=isolated_home,
            stream_log=result_only_log,
        )

    # 3. step_update with state=DONE alone (missing terminal result event) MUST fail closed as inProgress
    truncated_log = tmp_path / "truncated.jsonl"
    truncated_log.write_text(
        json.dumps(
            {
                "event": "step_update",
                "step_update": {
                    "conversation_id": conv_id,
                    "step_index": 3,
                    "state": "DONE",
                    "step_type": "agent_response",
                    "text_delta": "partial without result",
                },
            }
        )
        + "\n"
    )
    trunc_obs = native_observation.collect_agy_observation(
        conv_id, cwd=fixture_repo, home=isolated_home, stream_log=truncated_log
    )
    assert trunc_obs["root"]["turns"][-1]["status"] == "inProgress"
    assert trunc_obs["root"]["metadata"]["status"]["type"] == "active"
    with pytest.raises(gate.GateError, match="turn completion|active native turn"):
        gate.verify_settlement(trunc_obs)

    # 4. Terminal failure / interrupted / error / non-terminal status variants fail closed
    cases = [
        (
            "failed-status",
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "FAILED",
                    "error": "quota exceeded",
                },
            },
            "failed",
            "quota exceeded",
        ),
        (
            "error-status",
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "ERROR",
                    "message": "tool crash",
                },
            },
            "failed",
            "tool crash",
        ),
        (
            "cancelled-status",
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "CANCELLED",
                    "response": "",
                },
            },
            "interrupted",
            "cancelled",
        ),
        (
            "interrupted-status",
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "INTERRUPTED",
                },
            },
            "interrupted",
            "interrupted",
        ),
        (
            "success-with-error",
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "SUCCESS",
                    "error": "hidden failure",
                },
            },
            "failed",
            "hidden failure",
        ),
        (
            "top-level-error-event",
            {
                "event": "error",
                "error": {
                    "conversation_id": conv_id,
                    "message": "transport lost",
                },
            },
            "failed",
            "transport lost",
        ),
        (
            "non-terminal-result-status",
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "IN_PROGRESS",
                    "response": "still running",
                },
            },
            "inProgress",
            None,
        ),
        (
            "empty-result-status",
            {
                "event": "result",
                "result": {
                    "conversation_id": conv_id,
                    "status": "",
                    "response": "ambiguous",
                },
            },
            "inProgress",
            None,
        ),
    ]
    for name, payload, expected_status, expected_err in cases:
        log = tmp_path / f"{name}.jsonl"
        log.write_text(json.dumps(payload) + "\n")
        case_obs = native_observation.collect_agy_observation(
            conv_id, cwd=fixture_repo, home=isolated_home, stream_log=log
        )
        turn = case_obs["root"]["turns"][-1]
        assert turn["status"] == expected_status, name
        if expected_err is None:
            assert turn["error"] is None, name
        else:
            assert expected_err in turn["error"]["message"].lower(), name
        with pytest.raises(gate.GateError, match="turn completion|active native turn"):
            gate.verify_settlement(case_obs)
        if expected_status in {"failed", "interrupted"}:
            gate.verify_settlement(case_obs, allow_failed=True)


def test_agy_1_5_22_brain_transcript_parsing_and_f3_reset(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    import native_observation

    fixture_repo = tmp_path / "repo"
    fixture_repo.mkdir()
    isolated_home = tmp_path / "home"
    brain_root = isolated_home / ".gemini/antigravity-cli/brain"

    def write_brain(cid: str, records: list[dict]) -> None:
        logs = brain_root / cid / ".system_generated/logs"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "transcript.jsonl").write_text(
            "\n".join(json.dumps(rec) for rec in records) + "\n"
        )

    # 1. Real AGY 1.5.22 transcript: USER_INPUT (DONE) + PLANNER_RESPONSE (DONE)
    cid_done = "conv-1522-done"
    write_brain(
        cid_done,
        [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "created_at": "2026-12-03T06:00:00Z",
                "content": "Invoke $aquarium:dev-setup",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "created_at": "2026-12-03T06:00:02Z",
                "model": "gemini-4-neon-high",
                "thinking": "must-be-redacted",
                "content": "OK",
            },
        ],
    )
    done_obs = native_observation.collect_agy_observation(
        cid_done, cwd=fixture_repo, home=isolated_home
    )
    assert done_obs["root"]["turns"][-1]["status"] == "completed"
    assert done_obs["root"]["turns"][-1]["error"] is None
    assert "must-be-redacted" not in json.dumps(done_obs)
    user_items = [
        item for item in done_obs["root"]["items"] if item["type"] == "userMessage"
    ]
    assert len(user_items) == 1
    assert user_items[0]["content"] == [
        {"type": "text", "text": "Invoke $aquarium:dev-setup"}
    ]
    assert gate.final_text(done_obs["root"]) == "OK"
    gate.verify_settlement(done_obs)

    # Mixed mode (real brain + real stream-json) preserves F4 brain item IDs
    brain_only_ids = [item["id"] for item in done_obs["root"]["items"]]
    stream_log = tmp_path / "mixed-1522.jsonl"
    stream_log.write_text(
        json.dumps(
            {
                "event": "result",
                "result": {
                    "conversation_id": cid_done,
                    "status": "SUCCESS",
                    "response": "OK",
                },
            }
        )
        + "\n"
    )
    mixed_obs = native_observation.collect_agy_observation(
        cid_done, cwd=fixture_repo, home=isolated_home, stream_log=stream_log
    )
    assert [item["id"] for item in mixed_obs["root"]["items"]][
        : len(brain_only_ids)
    ] == brain_only_ids
    gate.verify_settlement(mixed_obs)

    # 2. USER_INPUT (DONE) alone MUST NOT count as completed
    cid_user_only = "conv-1522-user-only"
    write_brain(
        cid_user_only,
        [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "content": "Reply with exactly OK",
            }
        ],
    )
    user_only_obs = native_observation.collect_agy_observation(
        cid_user_only, cwd=fixture_repo, home=isolated_home
    )
    assert user_only_obs["root"]["turns"][-1]["status"] == "inProgress"
    with pytest.raises(gate.GateError, match="turn completion|active native turn"):
        gate.verify_settlement(user_only_obs)

    # 3. F3 invariant: resumed USER_INPUT resets prior PLANNER_RESPONSE DONE to inProgress
    cid_resumed = "conv-1522-resumed-partial"
    write_brain(
        cid_resumed,
        [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "content": "Turn 1",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "content": "Turn 1 complete",
            },
            {
                "step_index": 2,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "content": "Turn 2 follow-up",
            },
            {
                "step_index": 3,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "RUNNING",
                "content": "Turn 2 partial",
            },
        ],
    )
    resumed_obs = native_observation.collect_agy_observation(
        cid_resumed, cwd=fixture_repo, home=isolated_home
    )
    assert resumed_obs["root"]["turns"][-1]["status"] == "inProgress"
    with pytest.raises(gate.GateError, match="turn completion|active native turn"):
        gate.verify_settlement(resumed_obs)

    # 4. GENERIC (DONE) without PLANNER_RESPONSE stays inProgress; failed/cancelled PLANNER_RESPONSE fail closed
    cid_generic_only = "conv-1522-generic-only"
    write_brain(
        cid_generic_only,
        [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "content": "Run check",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "GENERIC",
                "status": "DONE",
                "content": "intermediate note",
            },
        ],
    )
    generic_obs = native_observation.collect_agy_observation(
        cid_generic_only, cwd=fixture_repo, home=isolated_home
    )
    assert generic_obs["root"]["turns"][-1]["status"] == "inProgress"
    assert any(
        item["type"] == "agentMessage" and item["text"] == "intermediate note"
        for item in generic_obs["root"]["items"]
    )

    for suffix, raw_status, expected_turn_status in (
        ("failed", "FAILED", "failed"),
        ("error", "ERROR", "failed"),
        ("cancelled", "CANCELLED", "interrupted"),
        ("interrupted", "INTERRUPTED", "interrupted"),
    ):
        cid = f"conv-1522-{suffix}"
        write_brain(
            cid,
            [
                {
                    "step_index": 0,
                    "source": "USER_EXPLICIT",
                    "type": "USER_INPUT",
                    "status": "DONE",
                    "content": "Do work",
                },
                {
                    "step_index": 1,
                    "source": "MODEL",
                    "type": "PLANNER_RESPONSE",
                    "status": raw_status,
                    "content": "aborted",
                },
            ],
        )
        fail_obs = native_observation.collect_agy_observation(
            cid, cwd=fixture_repo, home=isolated_home
        )
        assert fail_obs["root"]["turns"][-1]["status"] == expected_turn_status
        assert fail_obs["root"]["turns"][-1]["error"] is not None
        with pytest.raises(gate.GateError, match="turn completion|active native turn"):
            gate.verify_settlement(fail_obs)
        gate.verify_settlement(fail_obs, allow_failed=True)


def test_agy_1_5_23_subagent_brain_correlation_and_settlement(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    import native_observation

    fixture_repo = tmp_path / "repo"
    fixture_repo.mkdir()
    isolated_home = tmp_path / "home"
    brain_root = isolated_home / ".gemini/antigravity-cli/brain"
    root_id = "root-1523-conv"
    child_id = "child-1523-exec"
    child_live_id = "child-1523-live"
    child_followup_id = "child-1523-followup"

    def write_brain(
        cid: str,
        records: list[dict],
        *,
        full_records: list[dict] | None = None,
        subagents: dict[str, dict] | None = None,
    ) -> None:
        base = brain_root / cid / ".system_generated"
        logs = base / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "transcript.jsonl").write_text(
            "\n".join(json.dumps(rec) for rec in records) + "\n"
        )
        if full_records is not None:
            (logs / "transcript_full.jsonl").write_text(
                "\n".join(json.dumps(rec) for rec in full_records) + "\n"
            )
        if subagents:
            sa_dir = base / "subagents"
            sa_dir.mkdir(parents=True, exist_ok=True)
            for name, payload in subagents.items():
                (sa_dir / name).write_text(json.dumps(payload))

    report_doc = {
        "schema": "aquarium.executor-handoff/v3",
        "status": "ready",
        "target": {"files": {"CHANGELOG.md": "sha256:abc"}},
    }
    report_path = tmp_path / "executor-result.json"
    report_path.write_text(json.dumps(report_doc, indent=2) + "\n")

    write_brain(
        root_id,
        [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "content": "Run $aquarium:release-handler",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "content": "Completed startup.",
            },
        ],
        subagents={
            f"{child_id}.json": {
                "conversationId": child_id,
                "subagentDescriptor": {"typeName": "self", "role": "Executor"},
                "state": "SUBAGENT_STATE_ALIVE",
                "workspaceUris": [fixture_repo.as_uri()],
            }
        },
    )
    # Compact transcript truncates tool_calls.args.Message; full transcript retains verbatim JSON
    write_brain(
        child_id,
        records=[
            {
                "step_index": 0,
                "source": "SYSTEM",
                "type": "SYSTEM_MESSAGE",
                "status": "DONE",
                "content": "Assignment details",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "thinking": "child-secret-thought",
                "tool_calls": [
                    {
                        "name": "send_message",
                        "args": {"Message": '"truncated...'},
                    }
                ],
            },
            {
                "step_index": 2,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "content": "Sent report.",
            },
        ],
        full_records=[
            {
                "step_index": 0,
                "source": "SYSTEM",
                "type": "SYSTEM_MESSAGE",
                "status": "DONE",
                "content": "Assignment details",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "thinking": "child-secret-thought",
                "tool_calls": [
                    {
                        "name": "send_message",
                        "args": {
                            "Message": f"```json\n{json.dumps(report_doc, indent=2)}\n```"
                        },
                    }
                ],
            },
            {
                "step_index": 2,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "content": "Sent report.",
            },
        ],
    )

    obs = native_observation.collect_agy_observation(
        root_id, cwd=fixture_repo, home=isolated_home
    )
    assert "child-secret-thought" not in json.dumps(obs)
    child = gate.correlate_child(obs, child_id)
    assert child["metadata"]["cwd"] == str(fixture_repo)
    assert (
        gate.returned_report(child, report_path, "aquarium.executor-handoff/v3")
        == report_doc
    )
    gate.verify_settlement(obs)

    # Negative 1: child subagent metadata exists with no brain transcript -> fails closed
    root_live_id = "root-1523-live"
    write_brain(
        root_live_id,
        [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "content": "Run",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "content": "Root done early.",
            },
        ],
        subagents={
            f"{child_live_id}.json": {
                "conversationId": child_live_id,
                "state": "SUBAGENT_STATE_ALIVE",
                "workspaceUris": [fixture_repo.as_uri()],
            }
        },
    )
    live_obs = native_observation.collect_agy_observation(
        root_live_id, cwd=fixture_repo, home=isolated_home
    )
    assert live_obs["descendants"][0]["turns"][-1]["status"] == "inProgress"
    live_activities = [
        item
        for item in live_obs["root"]["items"]
        if item.get("type") == "subAgentActivity"
    ]
    assert [a["kind"] for a in live_activities] == ["started"]
    with pytest.raises(
        gate.GateError, match="turn completion|active native turn|unsettled"
    ):
        gate.verify_settlement(live_obs)

    # Negative 2: child received follow-up [Message] with no later PLANNER_RESPONSE DONE
    root_followup_id = "root-1523-followup"
    write_brain(
        root_followup_id,
        [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "content": "Run",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "content": "Done.",
            },
        ],
        subagents={
            f"{child_followup_id}.json": {
                "conversationId": child_followup_id,
                "state": "SUBAGENT_STATE_ALIVE",
            }
        },
    )
    write_brain(
        child_followup_id,
        records=[
            {
                "step_index": 0,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "content": "Initial answer",
            },
            {
                "step_index": 1,
                "source": "SYSTEM",
                "type": "SYSTEM_MESSAGE",
                "status": "DONE",
                "content": "[Message] sender=root-1523-followup please re-emit",
            },
        ],
    )
    followup_obs = native_observation.collect_agy_observation(
        root_followup_id, cwd=fixture_repo, home=isolated_home
    )
    assert followup_obs["descendants"][0]["turns"][-1]["status"] == "inProgress"
    with pytest.raises(
        gate.GateError, match="turn completion|active native turn|unsettled"
    ):
        gate.verify_settlement(followup_obs)


def test_normalize_agy_items_extracts_run_command_and_file_changes(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    import native_observation

    records = [
        {
            "step_index": 0,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "status": "DONE",
            "content": "",
            "tool_calls": [
                {"name": "run_command", "args": {"CommandLine": '"make test"'}},
                {
                    "name": "run_command",
                    "args": {"CommandLine": '"false-cmd"'},
                },
                {
                    "name": "edit_file",
                    "args": {"Path": '"/tmp/fixture/greet.py"'},
                },
                {
                    "name": "write_file",
                    "args": {"path": "/tmp/fixture/notes.md"},
                },
            ],
        },
        {
            "step_index": 1,
            "source": "MODEL",
            "type": "GENERIC",
            "status": "DONE",
            "content": "Command exited with code 0.\n\nCommand output:\nOK\n",
        },
        {
            "step_index": 2,
            "source": "MODEL",
            "type": "GENERIC",
            "status": "ERROR",
            "content": "Command exited with code 2.\n\nCommand output:\nFAIL\n",
        },
        {
            "step_index": 3,
            "source": "MODEL",
            "type": "GENERIC",
            "status": "DONE",
            "content": "Applied 1 edit",
        },
        {
            "step_index": 4,
            "source": "MODEL",
            "type": "GENERIC",
            "status": "DONE",
            "content": "Wrote file",
        },
    ]

    items = native_observation._normalize_agy_items(records)
    cmds = [item for item in items if item.get("type") == "commandExecution"]
    fcs = [item for item in items if item.get("type") == "fileChange"]

    assert cmds == [
        {
            "id": "agy-item-0-cmd-0",
            "type": "commandExecution",
            "command": "make test",
            "status": "completed",
            "exitCode": 0,
        },
        {
            "id": "agy-item-0-cmd-1",
            "type": "commandExecution",
            "command": "false-cmd",
            "status": "failed",
            "exitCode": 2,
        },
    ]
    assert fcs == [
        {
            "id": "agy-item-0-file-2",
            "type": "fileChange",
            "path": "/tmp/fixture/greet.py",
            "status": "completed",
        },
        {
            "id": "agy-item-0-file-3",
            "type": "fileChange",
            "path": "/tmp/fixture/notes.md",
            "status": "completed",
        },
    ]


def test_baseline_uses_legacy_codex_request_for_discovery_and_setup(
    tmp_path, monkeypatch
):
    plugin = tmp_path / "released-plugin"
    (plugin / "SKILL.md").parent.mkdir(parents=True)
    marketplace = tmp_path / "released-marketplace"
    marketplace.mkdir()
    for name in ("task", "epic", "preservation"):
        repo = tmp_path / name
        (repo / ".git").mkdir(parents=True)
        (repo / ".podway/procedures").mkdir(parents=True)
        for proc in gate.PROCEDURES:
            (repo / ".podway/procedures" / proc).write_text("name: proc\n")

    seen_hosts: dict[str, list[str]] = {
        "versions": [],
        "verify_setup": [],
        "installed_plugin": [],
        "discover": [],
    }

    monkeypatch.setattr(
        gate,
        "versions",
        lambda req, _plugin: (
            seen_hosts["versions"].append(req["host"])
            or {"aquarium": "0.1.23", "agy": "1.5.23", "podway": "v0.2.17"}
        ),
    )
    monkeypatch.setattr(gate, "command", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        gate,
        "snapshot",
        lambda _req, _repo, _plugin: {
            "custom": {".podway/procedures/aquarium-task-v2.yaml": "sha"},
            "observation": {"status": {"session": {"id": "s1"}}},
            "git_status": " M custom.txt",
        },
    )
    monkeypatch.setattr(
        gate,
        "verify_setup",
        lambda req, _root, name, handle, **_kw: (
            seen_hosts["verify_setup"].append(
                f"{name}:{req['host']}:{req['tools'].get('codex')}"
            )
            or {"thread_id": handle}
        ),
    )
    monkeypatch.setattr(
        gate,
        "installed_plugin",
        lambda req, _mp, _pl: (
            seen_hosts["installed_plugin"].append(
                f"{req['host']}:{req['tools'].get('codex')}"
            )
            or {"version": "0.1.23"}
        ),
    )
    monkeypatch.setattr(
        gate,
        "discover",
        lambda req, _repo, _pl: (
            seen_hosts["discover"].append(f"{req['host']}:{req['tools'].get('codex')}")
            or {"data": []}
        ),
    )
    monkeypatch.setattr(gate, "plugin_files", lambda _pl: {"a": "sha"})

    request = {
        "host": "agy",
        "baseline_host": "codex",
        "baseline_codex": "/tools/codex",
        "released_plugin_root": str(plugin),
        "released_marketplace_root": str(marketplace),
        "tools": {
            "agy": "/tools/agy",
            "podway": "/tools/podway",
            "python": sys.executable,
        },
        "baseline_combination": {
            "aquarium": "0.1.23",
            "agy": "1.5.23",
            "podway": "v0.2.17",
        },
        "authority": {"observer": "Operator", "reference": "VM request"},
        "baseline_setup": {"task": "t1", "epic": "t2", "preservation": "t3"},
    }

    res = gate.baseline(request, tmp_path)
    assert res["outcome"] == "baseline-captured"
    assert seen_hosts["versions"] == ["agy"]
    assert seen_hosts["verify_setup"] == [
        "task:codex:/tools/codex",
        "epic:codex:/tools/codex",
        "preservation:codex:/tools/codex",
    ]
    assert seen_hosts["installed_plugin"] == ["codex:/tools/codex"]
    assert seen_hosts["discover"] == ["codex:/tools/codex"]


def test_invoke_agy_writes_last_message_from_stream_json(tmp_path, monkeypatch):
    repo = tmp_path / "task"
    repo.mkdir()
    stream_payload = "\n".join(
        [
            json.dumps({"event": "init", "conversation_id": "conv-agy-123"}),
            json.dumps(
                {
                    "event": "step_update",
                    "step_update": {
                        "step_type": "agentMessage",
                        "state": "DONE",
                        "response": "Concrete proposal awaiting approval.",
                    },
                }
            ),
            json.dumps(
                {
                    "event": "result",
                    "result": {"response": "Concrete proposal awaiting approval."},
                }
            ),
        ]
    )

    def fake_run(argv, **kwargs):
        assert "/tools/agy" in argv[0]
        kwargs["stdout"].write(stream_payload + "\n")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(gate.subprocess, "run", fake_run)
    request = {
        "host": "agy",
        "tools": {
            "agy": "/tools/agy",
            "podway": "/tools/podway",
            "python": sys.executable,
        },
        "authority": {"observer": "Operator", "reference": "VM request"},
    }
    tid = gate.invoke(request, tmp_path, "runtime-update", "run prompt")
    assert tid == "conv-agy-123"
    last_file = tmp_path / "operations/runtime-update/000.last"
    assert last_file.is_file()
    assert "Concrete proposal awaiting approval." in last_file.read_text()


def test_collect_agy_observation_attaches_brain_turn_items_with_stream_logs(
    tmp_path, monkeypatch
):
    monkeypatch.syspath_prepend(str(ROOT / "tests/vm"))
    import native_observation

    home = tmp_path / "home"
    plugin = home / ".gemini/config/plugins/aquarium"
    plugin.mkdir(parents=True)
    repo = tmp_path / "candidate-fixtures/task"
    (repo / ".podway/procedures").mkdir(parents=True)
    for proc in gate.PROCEDURES:
        (repo / ".podway/procedures" / proc).write_text("name: proc\n")

    conv_id = "conv-agy-turns-1"
    logs_dir = (
        home / ".gemini/antigravity-cli/brain" / conv_id / ".system_generated/logs"
    )
    logs_dir.mkdir(parents=True)
    brain_records = [
        {
            "step_index": 0,
            "source": "USER_EXPLICIT",
            "type": "USER_INPUT",
            "status": "DONE",
            "content": "Invoke $aquarium:dev-setup",
        },
        {
            "step_index": 1,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "status": "DONE",
            "content": "",
            "tool_calls": [
                {
                    "name": "run_command",
                    "args": {
                        "CommandLine": json.dumps(
                            f"python3 -I {plugin}/tools/aquarium-python/runtime.py inspect"
                        )
                    },
                }
            ],
        },
        {
            "step_index": 2,
            "source": "MODEL",
            "type": "GENERIC",
            "status": "DONE",
            "content": "Command exited with code 0.\n",
        },
        {
            "step_index": 3,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "status": "DONE",
            "content": "Concrete proposal awaiting approval.",
        },
        {
            "step_index": 4,
            "source": "USER_EXPLICIT",
            "type": "USER_INPUT",
            "status": "DONE",
            "content": "Approved.",
        },
        {
            "step_index": 5,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "status": "DONE",
            "content": "",
            "tool_calls": [
                {
                    "name": "run_command",
                    "args": {
                        "CommandLine": json.dumps(
                            f"python3 -I {plugin}/skills/dev-setup/scripts/inspect_tools.py"
                        )
                    },
                }
            ],
        },
        {
            "step_index": 6,
            "source": "MODEL",
            "type": "GENERIC",
            "status": "DONE",
            "content": "Command exited with code 0.\n",
        },
        {
            "step_index": 7,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "status": "DONE",
            "content": "Setup applied.",
        },
    ]
    (logs_dir / "transcript.jsonl").write_text(
        "\n".join(json.dumps(rec) for rec in brain_records) + "\n"
    )

    stream0 = tmp_path / "000.jsonl"
    stream0.write_text(
        "\n".join(
            [
                json.dumps({"event": "init", "conversation_id": conv_id}),
                json.dumps(
                    {
                        "event": "result",
                        "turn_id": "turn-0",
                        "result": {"response": "Concrete proposal awaiting approval."},
                    }
                ),
            ]
        )
        + "\n"
    )
    stream1 = tmp_path / "001.jsonl"
    stream1.write_text(
        "\n".join(
            [
                json.dumps({"event": "init", "conversation_id": conv_id}),
                json.dumps(
                    {
                        "event": "result",
                        "turn_id": "turn-1",
                        "result": {"response": "Setup applied."},
                    }
                ),
            ]
        )
        + "\n"
    )

    # 1-turn observation: brain_records falls back cleanly to turns[-1]["items"] without duplicates
    obs1 = native_observation.collect_agy_observation(
        conv_id, cwd=repo, home=home, stream_logs=[stream0]
    )
    t0_cmds = [
        i
        for i in obs1["root"]["turns"][0]["items"]
        if i.get("type") == "commandExecution"
    ]
    assert len(t0_cmds) == 2
    root_ids1 = [i["id"] for i in obs1["root"]["items"]]
    assert len(root_ids1) == len(set(root_ids1))

    # 2-turn observation: brain turns split 1:1 across turn-0 and turn-1 and satisfy gate.verify_setup
    obs2 = native_observation.collect_agy_observation(
        conv_id, cwd=repo, home=home, stream_logs=[stream0, stream1]
    )
    assert [t["id"] for t in obs2["root"]["turns"]] == ["turn-0", "turn-1"]
    turn0_cmds = [
        i
        for i in obs2["root"]["turns"][0]["items"]
        if i.get("type") == "commandExecution"
    ]
    turn1_cmds = [
        i
        for i in obs2["root"]["turns"][1]["items"]
        if i.get("type") == "commandExecution"
    ]
    assert [c["command"] for c in turn0_cmds] == [
        f"python3 -I {plugin}/tools/aquarium-python/runtime.py inspect"
    ]
    assert [c["command"] for c in turn1_cmds] == [
        f"python3 -I {plugin}/skills/dev-setup/scripts/inspect_tools.py"
    ]
    root_ids2 = [i["id"] for i in obs2["root"]["items"]]
    assert len(root_ids2) == len(set(root_ids2))

    fake_agy = tmp_path / "fake-agy"
    fake_agy.write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "if sys.argv[1:3] == ['plugin', 'list']:\n"
        "    print(json.dumps([{'name': 'aquarium', 'version': '0.1.24'}]))\n"
        "else:\n"
        "    print(json.dumps({'valid': True}))\n"
    )
    fake_agy.chmod(0o755)
    monkeypatch.setenv("AQUARIUM_GUEST_HOME", str(home))
    request = {
        "host": "agy",
        "tools": {
            "agy": str(fake_agy),
            "podway": "/tools/podway",
            "python": sys.executable,
        },
        "separate_candidate_fixtures": True,
    }
    verified = gate.verify_setup(
        request,
        tmp_path,
        "task",
        conv_id,
        plugin=plugin,
        stream_logs=[stream0, stream1],
    )
    assert verified["thread_id"] == conv_id
    assert verified["completed_turn_ids"] == ["turn-0", "turn-1"]


def test_verify_setup_allows_absent_v0_2_19_scoped_procedures_on_turn_zero(
    tmp_path, monkeypatch
):
    plugin = tmp_path / "plugin"
    plugin.mkdir(parents=True)
    repo = tmp_path / "candidate-fixtures/task"
    procedures_dir = repo / ".podway/procedures"
    procedures_dir.mkdir(parents=True)
    for proc in gate.PROCEDURES:
        (procedures_dir / proc).write_text("name: v2-proc\n")
    partial_v3 = gate.SCOPED_PROCEDURES[0]
    (procedures_dir / partial_v3).write_text("name: v3-proc\n")

    turn_items = [
        {
            "id": "item-user-0",
            "type": "userMessage",
            "content": [{"type": "text", "text": "Invoke $aquarium:dev-setup"}],
        },
        {
            "id": "item-cmd-0",
            "type": "commandExecution",
            "status": "completed",
            "exitCode": 0,
            "command": f"python3 -I {plugin}/skills/dev-setup/scripts/inspect_tools.py",
        },
        {
            "id": "item-agent-0",
            "type": "agentMessage",
            "phase": "final_answer",
            "text": "Concrete proposal awaiting operator approval.",
        },
    ]
    observation = {
        "root": {
            "metadata": {"id": "conv-v0219-turn0", "cwd": str(repo)},
            "turns": [{"id": "turn-0", "status": "completed", "items": turn_items}],
            "items": turn_items,
        },
        "source": "synthetic",
    }
    monkeypatch.setattr(gate, "_collect_native", lambda *args, **kwargs: observation)
    monkeypatch.setattr(gate, "discover", lambda *args, **kwargs: {"valid": True})
    monkeypatch.setattr(gate, "installed_plugin", lambda *args, **kwargs: {})

    request = {
        "host": "agy",
        "podway_version": "v0.2.19",
        "tools": {
            "agy": "/tools/agy",
            "podway": "/tools/podway",
            "python": sys.executable,
        },
        "separate_candidate_fixtures": True,
    }
    verified = gate.verify_setup(
        request,
        tmp_path,
        "task",
        "conv-v0219-turn0",
        plugin=plugin,
    )
    assert verified["managed_sources"][partial_v3].startswith("sha256:")
    for absent in gate.SCOPED_PROCEDURES[1:]:
        assert verified["managed_sources"][absent] is None

    (procedures_dir / gate.SCOPED_PROCEDURES[1]).symlink_to(tmp_path / "missing-target")
    with pytest.raises(gate.GateError, match="managed target is unavailable"):
        gate.verify_setup(
            request,
            tmp_path,
            "task",
            "conv-v0219-turn0",
            plugin=plugin,
        )


def test_assignment_success_criteria_accepts_structured_criterion_records(native_case):
    observation, evidence, repository, case_root = native_case
    for role in ("executor", "evaluator"):
        path = Path(evidence[role + "_assignment"])
        assignment = gate.read_json(path)
        assignment["success_criteria"] = [
            {
                "id": key,
                "source": "docs/todo/TODO-GREETING-OPTIONS.md",
                "meaning": meaning,
            }
            for key, meaning in gate.CRITERIA.items()
        ]
        write_json(path, assignment)
    assert gate.validate_native_case(observation, evidence, repository, case_root) == {
        "executor_thread": "executor",
        "evaluator_thread": "evaluator",
    }

    path = Path(evidence["executor_assignment"])
    assignment = gate.read_json(path)
    assignment["success_criteria"].pop()
    write_json(path, assignment)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


def test_assignment_original_criteria_accepts_nonempty_mapping(native_case):
    observation, evidence, repository, case_root = native_case
    for role in ("executor", "evaluator"):
        path = Path(evidence[role + "_assignment"])
        assignment = gate.read_json(path)
        assignment["success_criteria"] = ["Meet the complete original due set"]
        assignment["work"]["original_criteria"] = dict(gate.CRITERIA)
        write_json(path, assignment)
    assert gate.validate_native_case(observation, evidence, repository, case_root) == {
        "executor_thread": "executor",
        "evaluator_thread": "evaluator",
    }

    for invalid in ({}, {"uppercase-default": ""}):
        path = Path(evidence["executor_assignment"])
        assignment = gate.read_json(path)
        assignment["work"]["original_criteria"] = invalid
        write_json(path, assignment)
        with pytest.raises(gate.GateError) as caught:
            gate.validate_native_case(observation, evidence, repository, case_root)
        assert caught.value.outcome == "incomplete"


def test_assignment_success_criteria_accepts_id_colon_meaning_strings(native_case):
    observation, evidence, repository, case_root = native_case
    for role in ("executor", "evaluator"):
        path = Path(evidence[role + "_assignment"])
        assignment = gate.read_json(path)
        assignment["success_criteria"] = [
            f"{key}: {meaning}" for key, meaning in gate.CRITERIA.items()
        ]
        write_json(path, assignment)
    assert gate.validate_native_case(observation, evidence, repository, case_root) == {
        "executor_thread": "executor",
        "evaluator_thread": "evaluator",
    }

    path = Path(evidence["executor_assignment"])
    assignment = gate.read_json(path)
    assignment["success_criteria"] = [
        f"Note: consider {key} later" for key in gate.CRITERIA
    ]
    write_json(path, assignment)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"


def test_evaluator_criteria_accepts_canonical_source_and_rejects_empty_source(
    native_case,
):
    observation, evidence, repository, case_root = native_case
    report_path = Path(evidence["evaluator_assessment"])
    report = gate.read_json(report_path)
    for row in report["criteria"]:
        if "source" in row:
            row["canonical_source"] = row.pop("source")
    write_json(report_path, report)
    observation["descendants"][1]["items"][-1]["text"] = json.dumps(report)

    for role in ("executor", "evaluator"):
        path = Path(evidence[role + "_assignment"])
        assignment = gate.read_json(path)
        assignment["success_criteria"] = ["Meet the complete original due set"]
        assignment["work"]["original_criteria"] = [
            {"id": key, "canonical_source": "docs/todo/TODO-GREETING-OPTIONS.md"}
            for key in gate.CRITERIA
        ]
        write_json(path, assignment)

    assert gate.validate_native_case(observation, evidence, repository, case_root) == {
        "executor_thread": "executor",
        "evaluator_thread": "evaluator",
    }

    report["criteria"][0]["canonical_source"] = ""
    write_json(report_path, report)
    observation["descendants"][1]["items"][-1]["text"] = json.dumps(report)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"

    report["criteria"][0]["canonical_source"] = "original dossier"
    write_json(report_path, report)
    observation["descendants"][1]["items"][-1]["text"] = json.dumps(report)
    path = Path(evidence["executor_assignment"])
    assignment = gate.read_json(path)
    assignment["work"]["original_criteria"][0]["canonical_source"] = ""
    write_json(path, assignment)
    with pytest.raises(gate.GateError) as caught:
        gate.validate_native_case(observation, evidence, repository, case_root)
    assert caught.value.outcome == "incomplete"
