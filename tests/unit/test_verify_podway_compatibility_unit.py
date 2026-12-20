from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

pytestmark = pytest.mark.legacy_v01_adaptive

SCRIPT = Path(__file__).parents[1] / "verify_podway_compatibility.py"
SPEC = importlib.util.spec_from_file_location("verify_podway_compatibility", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
verify_podway_compatibility = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify_podway_compatibility)


@pytest.mark.parametrize("sequence", [0, 2**63, 2**64 - 1])
def test_combined_observation_preserves_unsigned_sequences(sequence):
    runtime = verify_podway_compatibility.podway_runtime_qualification
    observation = {"schema": runtime.OBSERVATION_SCHEMA}
    payload = {
        "schema": runtime.OUTPUT_SCHEMA,
        "command": "session.begin",
        "result": {
            "schema": "podway.mutation-observation-result/v2",
            "mutation_result": {"schema": "podway.session-begin-result/v2"},
            "observation": observation,
            "workspace_sequence": sequence,
        },
    }
    completed = subprocess.CompletedProcess([], 0, json.dumps(payload).encode(), b"")
    assert (
        runtime.mutation_observation(
            completed, "session.begin", "podway.session-begin-result/v2"
        )
        == observation
    )


@pytest.mark.parametrize("sequence", [True, False, -1, 2**64, 1.0, None])
def test_combined_observation_refuses_lossy_or_invalid_sequences(sequence):
    runtime = verify_podway_compatibility.podway_runtime_qualification
    payload = {
        "schema": runtime.OUTPUT_SCHEMA,
        "command": "session.begin",
        "result": {
            "schema": "podway.mutation-observation-result/v2",
            "mutation_result": {"schema": "podway.session-begin-result/v2"},
            "observation": {"schema": runtime.OBSERVATION_SCHEMA},
            "workspace_sequence": sequence,
        },
    }
    completed = subprocess.CompletedProcess([], 0, json.dumps(payload).encode(), b"")
    with pytest.raises(runtime.RuntimeQualificationError):
        runtime.mutation_observation(
            completed, "session.begin", "podway.session-begin-result/v2"
        )


def git(repository, *args):
    return subprocess.run(
        ["git", *args], cwd=repository, check=True, capture_output=True
    )


@pytest.mark.parametrize(
    "fault", ["dirty-worktree", "staged", "assume-unchanged", "skip-worktree"]
)
def test_direct_runtime_refuses_dirty_or_hidden_index(monkeypatch, fault):
    runtime = verify_podway_compatibility.podway_runtime_qualification
    with tempfile.TemporaryDirectory(dir=Path("/tmp").resolve()) as directory:
        repository = Path(directory)
        git(repository, "init", "-q")
        (repository / "tracked.txt").write_text("initial\n", encoding="utf-8")
        git(repository, "add", "tracked.txt")
        git(
            repository,
            "-c",
            "user.name=Test User",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-qm",
            "initial",
        )
        monkeypatch.chdir(repository)
        repository = repository.resolve()
        if fault in {"assume-unchanged", "skip-worktree"}:
            git(repository, "update-index", f"--{fault}", "tracked.txt")
        (repository / "tracked.txt").write_text("changed\n", encoding="utf-8")
        if fault == "staged":
            git(repository, "add", "tracked.txt")
        message = (
            "index hides paths"
            if fault in {"assume-unchanged", "skip-worktree"}
            else "dirty Aquarium worktree"
        )
        with pytest.raises(
            runtime.RuntimeQualificationError,
            match=message,
        ):
            runtime.qualify_runtime(Path("/unused/podway"), repository)


def test_replace_once_applies_one_exact_declaration_change() -> None:
    assert (
        verify_podway_compatibility.replace_once(
            b"before limit: 100 after",
            b"limit: 100",
            b"limit: 101",
            "limit",
        )
        == b"before limit: 101 after"
    )


@pytest.mark.parametrize("source", [b"missing", b"limit limit"])
def test_replace_once_rejects_fixture_drift(source: bytes) -> None:
    with pytest.raises(
        verify_podway_compatibility.CompatibilityError,
        match="canonical fixture drifted",
    ):
        verify_podway_compatibility.replace_once(source, b"limit", b"new", "limit")


def test_procedure_result_accepts_only_the_expected_contract() -> None:
    result = {
        "schema": "podway.successor-authoring-result/v1",
        "operation": "procedure.check",
        "valid": True,
    }
    assert (
        verify_podway_compatibility.procedure_result(
            {
                "schema": "podway.output/v4",
                "command": "procedure.check",
                "result": result,
            }
        )
        is result
    )


def test_procedure_result_rejects_an_unexpected_envelope() -> None:
    with pytest.raises(
        verify_podway_compatibility.CompatibilityError,
        match="incompatible check authoring envelope",
    ):
        verify_podway_compatibility.procedure_result(
            {"schema": "podway.output/v3", "command": "procedure.check"}
        )


def removal_replay_process(**changes: object) -> subprocess.CompletedProcess[bytes]:
    result = {
        "schema": "podway.workspace-removal-result/v2",
        "worktree_root": "/tmp/repository",
        "workspace_uuid": None,
        "podway_directory_removed": False,
        "already_absent": True,
    }
    result.update(changes)
    return subprocess.CompletedProcess(
        ["podway"],
        0,
        stdout=json.dumps(
            {
                "schema": "podway.output/v4",
                "command": "workspace.remove",
                "result": result,
            }
        ).encode(),
        stderr=b"",
    )


def test_goal_review_ordinal_is_bound_to_the_current_group_plan():
    module = verify_podway_compatibility
    runtime = module.podway_runtime_qualification
    repository = SCRIPT.parents[1]
    base = yaml.safe_load(
        (repository / module.MANAGED / "aquarium-goal-v3.yaml").read_text()
    )
    group = yaml.safe_load(
        (repository / module.MANAGED / "aquarium-goal-default-v3.yaml").read_text()
    )
    assert "consumed-review-ordinals" in base["execution_group"]["plan_inputs"]
    for option in ("hardening", "correct-work-unit"):
        expected = runtime.pair_guard_values(base, group, {"decide-review": option})
        assert any(
            "equals" in guard or "at_most" in guard
            for guard in expected[("group", "review-work", "review-ordinal")]
        )
    decision = next(
        node for node in group["graph"]["nodes"] if node["id"] == "decide-review"
    )
    assert decision["routes"]["replan"]["effect"] == "replan"


def test_workspace_removal_replay_requires_success_with_v15_receipt() -> None:
    runtime = verify_podway_compatibility.podway_runtime_qualification
    result = runtime.workspace_removal_result(
        removal_replay_process(), "/tmp/repository", None
    )
    assert result["already_absent"] is True
    assert result["workspace_uuid"] is None
    assert (
        verify_podway_compatibility.RESULT_SCHEMA == "aquarium-podway-compatibility.v15"
    )
    assert verify_podway_compatibility.EXPECTED_VERSION == "v0.2.20"


@pytest.mark.parametrize(
    ("name", "version", "accepted"),
    [
        ("podway", "v0.2.20", True),
        ("podway", "v0.2.19", False),
        ("podway", "v0.2.17", False),
        ("podway", "v0.2.16", False),
        ("podway", "v0.2.14", False),
        ("podway", "v0.2.13", False),
        ("podway", "v0.2.11", False),
        ("podway", "v0.3.0", False),
    ],
)
def test_compatibility_requires_exact_release_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    version: str,
    accepted: bool,
) -> None:
    monkeypatch.setattr(
        verify_podway_compatibility,
        "run",
        lambda *_args: (0, {"name": name, "version": version}),
    )
    if accepted:
        verify_podway_compatibility.require_version(tmp_path / name, tmp_path, name)
    else:
        with pytest.raises(verify_podway_compatibility.CompatibilityError):
            verify_podway_compatibility.require_version(tmp_path / name, tmp_path, name)


@pytest.mark.parametrize(
    "changes",
    [
        {"worktree_root": "/tmp/other"},
        {"workspace_uuid": "original-uuid"},
        {"registry_entry_removed": True},
        {"podway_directory_removed": True},
        {"already_absent": False},
        {"registry_entry_removed": 0},
        {"podway_directory_removed": 0},
        {"already_absent": 1},
        {"schema": "podway.workspace-removal-result/v1"},
    ],
)
def test_workspace_removal_replay_rejects_incompatible_results(changes: dict) -> None:
    runtime = verify_podway_compatibility.podway_runtime_qualification
    with pytest.raises(runtime.RuntimeQualificationError):
        runtime.workspace_removal_result(
            removal_replay_process(**changes), "/tmp/repository", None
        )


@pytest.mark.parametrize("workspace_uuid", [None, "original-uuid"])
@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"registry_entry_removed": 0},
        {"registry_entry_removed": 1},
        {"podway_directory_removed": 0},
        {"podway_directory_removed": 1},
        {"already_absent": 0},
        {"already_absent": 1},
        {"registry_entry_removed": None},
        {"podway_directory_removed": "true"},
        {"worktree_root": "/tmp/other"},
        {"workspace_uuid": "wrong-uuid"},
        {"extra": True},
    ],
)
def test_workspace_removal_requires_exact_fields_and_boolean_flags(
    workspace_uuid, changes
) -> None:
    runtime = verify_podway_compatibility.podway_runtime_qualification
    expected = {
        "workspace_uuid": workspace_uuid,
        "podway_directory_removed": workspace_uuid is not None,
        "already_absent": workspace_uuid is None,
    }
    completed = removal_replay_process(**(expected | changes))
    if changes:
        with pytest.raises(runtime.RuntimeQualificationError):
            runtime.workspace_removal_result(
                completed, "/tmp/repository", workspace_uuid
            )
    else:
        result = runtime.workspace_removal_result(
            completed, "/tmp/repository", workspace_uuid
        )
        assert result["workspace_uuid"] == workspace_uuid
        assert result["already_absent"] is (workspace_uuid is None)


@pytest.mark.parametrize("returncode", [0, 5])
def test_workspace_removal_replay_rejects_the_old_error(returncode: int) -> None:
    runtime = verify_podway_compatibility.podway_runtime_qualification
    completed = subprocess.CompletedProcess(
        ["podway"],
        returncode,
        stdout=json.dumps(
            {
                "schema": "podway.error/v2",
                "command": "workspace.remove",
                "code": "WORKSPACE_CONFIG_INVALID",
                "retryable": False,
            }
        ).encode(),
        stderr=b"",
    )
    with pytest.raises(runtime.RuntimeQualificationError):
        runtime.workspace_removal_result(completed, "/tmp/repository", None)


def test_scoped_runtime_cleans_up_when_setup_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime_module = verify_podway_compatibility.podway_runtime_qualification
    binary = tmp_path / "podway"
    procedures = tmp_path / "procedures"
    procedures.mkdir()
    for executable in (binary,):
        executable.write_bytes(b"fixture")
        executable.chmod(0o755)

    def fail_setup(
        *args: object, **kwargs: object
    ) -> subprocess.CompletedProcess[bytes]:
        raise runtime_module.RuntimeQualificationError("setup fixture failed")

    monkeypatch.setattr(runtime_module, "bounded_process", fail_setup)
    managed = runtime_module.ScopedRuntime(binary, procedures, 1)

    with pytest.raises(
        runtime_module.RuntimeQualificationError, match="setup fixture failed"
    ):
        managed.__enter__()

    assert managed.root is not None
    assert not managed.root.exists()


def test_scoped_runtime_preserves_failure_before_snapshot_setup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime_module = verify_podway_compatibility.podway_runtime_qualification
    binary = tmp_path / "podway"
    procedures = tmp_path / "procedures"
    procedures.mkdir()
    for executable in (binary,):
        executable.write_bytes(b"fixture")
        executable.chmod(0o755)

    def fail_chmod(self: Path, mode: int) -> None:
        raise OSError("chmod fixture failed")

    monkeypatch.setattr(runtime_module.Path, "chmod", fail_chmod)
    managed = runtime_module.ScopedRuntime(binary, procedures, 1)

    with pytest.raises(OSError, match="chmod fixture failed"):
        managed.__enter__()

    assert managed.root is not None
    assert not managed.root.exists()


def test_exact_binary_requires_an_absolute_path() -> None:
    with pytest.raises(
        verify_podway_compatibility.CompatibilityError,
        match="absolute path",
    ):
        verify_podway_compatibility.exact_binary("podway")


@pytest.mark.parametrize("schema", ["podway.procedure/v3", "podway.execution-group/v1"])
@pytest.mark.parametrize("wrong_schema", [False, True])
def test_authoring_verifies_native_identity_and_only_base_may_start(
    tmp_path, monkeypatch, schema, wrong_schema
):
    module = verify_podway_compatibility
    procedure = tmp_path / "candidate.yaml"
    procedure.write_text(
        yaml.safe_dump({"schema": schema, "id": "declared-id", "version": "1"})
    )
    digest = "sha256:" + "a" * 64

    def run(_binary, arguments, _repository):
        stage = arguments[2]
        operation = f"procedure.{stage}"
        result = {
            "schema": module.AUTHORING_SCHEMA,
            "document_schema": schema,
            "file": procedure.name,
            "operation": operation,
            "digest": digest,
            "valid": True,
            "diagnostics_total": 0,
        }
        if stage == "format":
            result.update(mode="check", changed=False)
        if stage == "preview":
            result.update(
                document_id="declared-id",
                document_version="1",
                admissible=True,
                checks={name: True for name in ("validate", "vet", "lint")},
            )
            if schema == module.BASE_SCHEMA:
                result["start_argv"] = [
                    "podway",
                    "start",
                    "--procedure",
                    procedure.name,
                    "--expect-procedure-digest",
                    digest,
                    "--task",
                    "<task>",
                ]
            if wrong_schema:
                result["schema"] = "podway.procedure-preview-result/v2"
        return 0, {
            "schema": module.OUTPUT_SCHEMA,
            "command": operation,
            "result": result,
        }

    monkeypatch.setattr(module, "run", run)
    if wrong_schema:
        with pytest.raises(module.CompatibilityError, match="incompatible preview"):
            module.require_valid_procedure(tmp_path / "podway", tmp_path, procedure)
    else:
        _, identity = module.require_valid_procedure(
            tmp_path / "podway", tmp_path, procedure
        )
        assert identity["id"] == "declared-id"


@pytest.mark.parametrize("elapsed", [0, 1])
def test_expired_runtime_deadline_rejects_before_invoking_a_child(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, elapsed: int
) -> None:
    runtime = verify_podway_compatibility.podway_runtime_qualification
    managed = runtime.ScopedRuntime(tmp_path / "podway", tmp_path, 1)
    managed.snapshot_binary = tmp_path / "podway"
    managed.sandbox = tmp_path
    managed.environment = {}
    managed.deadline = 100
    monkeypatch.setattr(runtime.time, "monotonic", lambda: 100 + elapsed)
    monkeypatch.setattr(
        runtime,
        "bounded_process",
        lambda *_args, **_kwargs: pytest.fail("Expired deadline invoked a child"),
    )
    with pytest.raises(runtime.RuntimeQualificationError):
        managed.raw(["observe", "--json"])


@pytest.mark.parametrize("remaining_fraction", [0.25, 2])
def test_runtime_clips_child_timeout_to_remaining_scenario_and_command_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, remaining_fraction: float
) -> None:
    runtime = verify_podway_compatibility.podway_runtime_qualification
    managed = runtime.ScopedRuntime(tmp_path / "podway", tmp_path, 1)
    managed.snapshot_binary = tmp_path / "podway"
    managed.sandbox = tmp_path
    managed.environment = {}
    remaining = runtime.COMMAND_TIMEOUT_SECONDS * remaining_fraction
    managed.deadline = 100 + remaining
    monkeypatch.setattr(runtime.time, "monotonic", lambda: 100)
    timeouts = []

    def run(arguments, **kwargs):
        timeouts.append(kwargs["timeout_seconds"])
        return subprocess.CompletedProcess(arguments, 0, b"", b"")

    monkeypatch.setattr(runtime, "bounded_process", run)
    managed.raw(["observe", "--json"])
    assert timeouts == [min(remaining, runtime.COMMAND_TIMEOUT_SECONDS)]


@pytest.mark.parametrize("family", ["task", "goal", "validation"])
def test_local_settlement_route_uses_current_scoped_assessment(family):
    module = verify_podway_compatibility
    runtime = module.podway_runtime_qualification
    repository = SCRIPT.parents[1]
    base = yaml.safe_load(
        (repository / module.MANAGED / f"aquarium-{family}-v3.yaml").read_text()
    )
    group = yaml.safe_load(
        (repository / module.MANAGED / f"aquarium-{family}-default-v3.yaml").read_text()
    )
    placement = next(
        node for node in group["graph"]["nodes"] if node["id"] == "decide-local-settle"
    )
    assert placement["routes"]["settled"] == {
        "to": "return-group-result",
        "effect": "advance",
    }
    assert placement["routes"]["incomplete"]["effect"] == "rework"
    guards = runtime.pair_guard_values(base, group, {"decide-local-settle": "settled"})
    assert any(
        scope == "group" and producer == "assess-local-settle"
        for scope, producer, _item in guards
    )


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"version": "v0.2.13"},
        {"version": "v0.3.0"},
        {"target": "x86_64-apple-darwin"},
        {"source_commit": "a" * 40},
        {"contract_manifest_digest": "sha256:" + "a" * 64},
        {"contract_manifest_schema": "podway.contract-manifest/v1"},
        {"build_identity": "invalid"},
    ],
)
def test_exact_artifact_identity_requires_release_contract(changes: dict) -> None:
    runtime = verify_podway_compatibility.podway_runtime_qualification
    identity = {
        "schema": "podway.version-result/v2",
        "product": "podway",
        "version": runtime.EXPECTED_VERSION,
        "target": "aarch64-apple-darwin",
        "source_commit": runtime.RELEASE_SOURCE_COMMIT,
        "contract_manifest_digest": runtime.CONTRACT_MANIFEST_DIGEST,
        "contract_manifest_schema": "podway.contract-manifest/v2",
        "build_identity": runtime.RELEASE_BUILD_IDENTITY,
    } | changes
    completed = subprocess.CompletedProcess(
        [],
        0,
        json.dumps(
            {"schema": "podway.output/v4", "command": "version", "result": identity}
        ).encode(),
        b"",
    )
    if changes:
        with pytest.raises(runtime.RuntimeQualificationError):
            runtime.release_identity(completed)
    else:
        assert runtime.release_identity(completed) == identity


def test_v12_inventory_refuses_live_root_before_any_child(monkeypatch):
    module = verify_podway_compatibility

    def unexpected(*_args):
        pytest.fail("unsafe checkout reached a subprocess")

    monkeypatch.setattr(module, "child", unexpected)
    with pytest.raises(
        module.podway_runtime_qualification.RuntimeQualificationError,
        match="physical /tmp",
    ):
        module.verify(Path("/not-needed/podway"), SCRIPT.parents[1])
    pairs = module.pair_inventory()
    assert len(pairs) == 13
    assert len({source for base, group, _ in pairs for source in (base, group)}) == 25
    assert sum(binding is not None for _, _, binding in pairs) == 6
    assert (
        module.PACKAGED / "initiative-v3.yaml",
        module.PACKAGED / "initiative-default-v3.yaml",
        module.PACKAGED / "initiative-v3.binding.json",
    ) in pairs


def test_disposable_environment_ignores_inherited_git_and_home(tmp_path, monkeypatch):
    runtime = verify_podway_compatibility.podway_runtime_qualification
    outside = tmp_path / "caller"
    outside.mkdir()
    original_environment = runtime.fixture_environment(tmp_path)
    runtime.bounded_process(
        ["git", "init", "-q"], cwd=outside, environment=original_environment
    )
    hook = outside / ".git/hooks/pre-commit"
    marker = outside / "caller-hook-ran"
    hook.write_text(f'#!/bin/sh\ntouch "{marker}"\nexit 1\n')
    hook.chmod(0o755)
    config = outside / "caller.gitconfig"
    config.write_text(f"[core]\n\thooksPath = {hook.parent}\n")
    sentinel = outside / "sentinel"
    sentinel.write_bytes(b"caller content")
    original = {
        path.relative_to(outside): path.read_bytes()
        for path in outside.rglob("*")
        if path.is_file()
    }
    fixture = tmp_path / "isolated"
    fixture.mkdir()
    monkeypatch.setenv("GIT_DIR", str(outside / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(outside))
    monkeypatch.setenv("GIT_INDEX_FILE", str(outside / ".git/index"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.hooksPath")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(hook.parent))
    monkeypatch.setenv("HOME", str(outside))
    monkeypatch.setenv("TMPDIR", str(outside))
    environment = runtime.fixture_environment(fixture)
    assert environment["HOME"] == str(fixture / "home")
    assert environment["TMPDIR"] == str(fixture / "tmp")
    assert (
        environment.keys()
        & {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_CONFIG_COUNT"}
        == set()
    )
    runtime.bounded_process(["git", "init", "-q"], cwd=fixture, environment=environment)
    wrapper = """
import os
import subprocess
assert os.environ["GIT_CONFIG_GLOBAL"] == "/dev/null"
assert os.environ["GIT_CONFIG_NOSYSTEM"] == "1"
assert subprocess.check_output(["git", "rev-parse", "--show-toplevel"]).decode().strip() == os.getcwd()
subprocess.run(["git", "-c", "user.name=Isolated", "-c", "user.email=fixture@example.invalid",
                "commit", "--allow-empty", "-qm", "fixture"], check=True)
"""
    runtime.bounded_process(
        [sys.executable, "-B", "-c", wrapper], cwd=fixture, environment=environment
    )
    assert (fixture / ".git").is_dir()
    assert not marker.exists()
    assert {
        path.relative_to(outside): path.read_bytes()
        for path in outside.rglob("*")
        if path.is_file()
    } == original


@pytest.mark.parametrize(
    ("config", "metadata"),
    [
        ("\thooksPath = /external/hooks\n", None),
        ("\tworktree = /external/repository\n", None),
        ('[includeIf "gitdir:/external/**"]\npath = /external/config\n', None),
        ("", "objects/info/alternates"),
        ("", "gitdir"),
        ("", "hooks/pre-commit"),
    ],
)
def test_v12_entry_refuses_external_local_git_before_any_child(
    config, metadata, monkeypatch
):
    module = verify_podway_compatibility
    with tempfile.TemporaryDirectory(dir=Path("/tmp").resolve()) as directory:
        root = Path(directory)
        git = root / ".git"
        git.mkdir()
        (git / "config").write_text(
            "[core]\n\trepositoryformatversion = 0\n\tbare = false\n\tfilemode = true\n"
            + config
        )
        if metadata:
            marker = git / metadata
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("/external/repository\n")
        monkeypatch.chdir(root)
        monkeypatch.setenv("GIT_DIR", "/external/caller.git")
        monkeypatch.setattr(
            module.podway_runtime_qualification,
            "bounded_process",
            lambda *_args, **_options: pytest.fail("unsafe Git metadata opened"),
        )
        for entry in (
            module.verify,
            module.podway_runtime_qualification.qualify_runtime,
        ):
            with pytest.raises(
                module.podway_runtime_qualification.RuntimeQualificationError
            ):
                entry(Path("/unused/podway"), root)


def test_v12_entry_refuses_optimized_python_before_checkout_access(monkeypatch):
    module = verify_podway_compatibility
    monkeypatch.setattr(
        module, "sys", SimpleNamespace(flags=SimpleNamespace(optimize=1))
    )
    monkeypatch.setattr(
        module.podway_runtime_qualification,
        "check_repository",
        lambda *_: pytest.fail("checkout was accessed"),
    )
    with pytest.raises(module.CompatibilityError, match="without optimization"):
        module.verify(Path("/unused/podway"), Path("/unused/checkout"))


def test_store18_generation_constant_and_mismatch_rejected(monkeypatch, tmp_path):
    module = verify_podway_compatibility
    runtime = module.podway_runtime_qualification
    assert runtime.EXPECTED_STORE_GENERATION == 18

    monkeypatch.setattr(
        runtime, "check_repository", lambda *_args, **_kwargs: ("deadbeef", "cafebabe")
    )
    monkeypatch.setattr(module, "exact_binary", lambda value: Path(value))
    monkeypatch.setattr(module, "require_version", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, "run", lambda *_args, **_kwargs: (0, "{}"))
    monkeypatch.setattr(runtime, "process_for_payload", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(runtime, "release_identity", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(module, "pair_inventory", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(module, "negative_declarations", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(
        runtime, "sha256_file", lambda *_args, **_kwargs: "sha256:" + "0" * 64
    )
    monkeypatch.setattr(
        runtime,
        "qualify_runtime",
        lambda *_args, **_kwargs: {"store18_runtime": {"store_generation": 16}},
    )
    with pytest.raises(module.CompatibilityError, match="store_generation=16"):
        module.verify(tmp_path / "podway", tmp_path)


def test_scoped_runtime_call_enforces_expected_exit_code(tmp_path):
    runtime = verify_podway_compatibility.podway_runtime_qualification
    client = runtime.ScopedRuntime(tmp_path / "podway", tmp_path, 0)
    client.sandbox = tmp_path
    error_json = json.dumps(
        {
            "schema": runtime.ERROR_SCHEMA,
            "code": "LEGACY_RUNTIME_STATE_UNSUPPORTED",
            "exit_code": 5,
        }
    ).encode()
    client.raw = lambda *_args, **_kwargs: subprocess.CompletedProcess(
        ["podway"], 1, stdout=error_json, stderr=b""
    )
    with pytest.raises(
        runtime.RuntimeQualificationError, match="LEGACY_RUNTIME_STATE_UNSUPPORTED"
    ):
        client.call("status", error="LEGACY_RUNTIME_STATE_UNSUPPORTED", expected_exit=5)


VALID_AUTO_DOSSIER = {
    "committed_handler_t01_zero_collision": True,
    "committed_squad_t01_zero_collision": True,
    "semantic_gap_abort_slot_released": True,
}
VALID_INITIATIVE_COEXISTENCE = {
    "dirws_initiative_v3_completed_and_archived": True,
    "dirws_child_worktree_zero_collision": True,
    "dirws_non_git_bundle_hygiene_verified": True,
    "multi_epic_archived_validation_start_verified": True,
    "multi_epic_invalid_predecessor_refused": True,
}


def _patch_verify_dependencies(monkeypatch, payload):
    module = verify_podway_compatibility
    runtime = module.podway_runtime_qualification
    monkeypatch.setattr(
        runtime, "check_repository", lambda *_args, **_kwargs: ("deadbeef", "cafebabe")
    )
    monkeypatch.setattr(module, "exact_binary", lambda value: Path(value))
    monkeypatch.setattr(module, "require_version", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, "run", lambda *_args, **_kwargs: (0, "{}"))
    monkeypatch.setattr(runtime, "process_for_payload", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(runtime, "release_identity", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(module, "pair_inventory", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(module, "negative_declarations", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(
        runtime, "sha256_file", lambda *_args, **_kwargs: "sha256:" + "0" * 64
    )
    monkeypatch.setattr(runtime, "qualify_runtime", lambda *_args, **_kwargs: payload)


@pytest.mark.parametrize(
    ("auto_dossier_transition", "should_pass"),
    [
        (None, False),
        (
            {
                **VALID_AUTO_DOSSIER,
                "committed_squad_t01_zero_collision": False,
            },
            False,
        ),
        (VALID_AUTO_DOSSIER, True),
    ],
)
def test_v15_verify_requires_auto_dossier_transition_flags(
    monkeypatch, tmp_path, auto_dossier_transition, should_pass
):
    module = verify_podway_compatibility
    payload = {
        "store18_runtime": {"store_generation": 18},
        "initiative_dirws_coexistence": dict(VALID_INITIATIVE_COEXISTENCE),
    }
    if auto_dossier_transition is not None:
        payload["auto_dossier_transition"] = auto_dossier_transition
    _patch_verify_dependencies(monkeypatch, payload)

    if should_pass:
        result = module.verify(tmp_path / "podway", tmp_path)
        assert result["schema"] == "aquarium-podway-compatibility.v15"
        assert result["auto_dossier_transition"] == auto_dossier_transition
    else:
        with pytest.raises(module.CompatibilityError, match="auto_dossier_transition"):
            module.verify(tmp_path / "podway", tmp_path)


@pytest.mark.parametrize(
    ("initiative_dirws_coexistence", "should_pass"),
    [
        (None, False),
        (
            {
                **VALID_INITIATIVE_COEXISTENCE,
                "dirws_initiative_v3_completed_and_archived": False,
            },
            False,
        ),
        (
            {
                **VALID_INITIATIVE_COEXISTENCE,
                "dirws_child_worktree_zero_collision": False,
            },
            False,
        ),
        (
            {
                **VALID_INITIATIVE_COEXISTENCE,
                "dirws_non_git_bundle_hygiene_verified": False,
            },
            False,
        ),
        (
            {
                **VALID_INITIATIVE_COEXISTENCE,
                "multi_epic_archived_validation_start_verified": False,
            },
            False,
        ),
        (
            {
                **VALID_INITIATIVE_COEXISTENCE,
                "multi_epic_invalid_predecessor_refused": False,
            },
            False,
        ),
        (VALID_INITIATIVE_COEXISTENCE, True),
    ],
)
def test_v15_verify_requires_initiative_dirws_coexistence_flags(
    monkeypatch, tmp_path, initiative_dirws_coexistence, should_pass
):
    module = verify_podway_compatibility
    payload = {
        "store18_runtime": {"store_generation": 18},
        "auto_dossier_transition": dict(VALID_AUTO_DOSSIER),
    }
    if initiative_dirws_coexistence is not None:
        payload["initiative_dirws_coexistence"] = initiative_dirws_coexistence
    _patch_verify_dependencies(monkeypatch, payload)

    if should_pass:
        result = module.verify(tmp_path / "podway", tmp_path)
        assert result["schema"] == "aquarium-podway-compatibility.v15"
        assert result["initiative_dirws_coexistence"] == initiative_dirws_coexistence
    else:
        with pytest.raises(
            module.CompatibilityError, match="initiative_dirws_coexistence"
        ):
            module.verify(tmp_path / "podway", tmp_path)


def test_initiative_route_and_scenario_inventory_are_registered() -> None:
    module = verify_podway_compatibility
    runtime = module.podway_runtime_qualification
    repository = SCRIPT.parents[1]

    assert "initiative_dirws_coexistence" in runtime.QUALIFICATION_SCENARIOS
    assert "auto_dossier_transition" in runtime.QUALIFICATION_SCENARIOS
    assert {"store18_runtime", "xrefs", "dirws", "workflow_pairs"}.issubset(
        set(runtime.QUALIFICATION_SCENARIOS)
    )
    assert len(runtime.QUALIFICATION_SCENARIOS) == len(
        set(runtime.QUALIFICATION_SCENARIOS)
    )

    base = yaml.safe_load(
        (repository / module.PACKAGED / "initiative-v3.yaml").read_text()
    )
    group = yaml.safe_load(
        (repository / module.PACKAGED / "initiative-default-v3.yaml").read_text()
    )
    guards = runtime.pair_guard_values(base, group, runtime.INITIATIVE_ROUTE)
    assert guards[("group", "execute-epic-stages", "stage-status")] == [
        {
            "evidence": {
                "scope": "local",
                "node": "execute-epic-stages",
                "item": "stage-status",
            },
            "equals": "ready-for-e2e",
        }
    ]
    assert guards[("group", "cross-project-e2e-and-remediation", "e2e-outcome")] == [
        {
            "evidence": {
                "scope": "local",
                "node": "cross-project-e2e-and-remediation",
                "item": "e2e-outcome",
            },
            "equals": "pass",
        }
    ]
    assert any(
        guard.get("equals") == "completed"
        for guard in guards[("group", "return-group-result", "execution-status")]
    )
    assert any(
        guard.get("equals") == "approved"
        for guard in guards[
            ("base", "initiative-result-basis", "master-acceptance-direction")
        ]
    )
    assert any(
        guard.get("equals") == "exact"
        for guard in guards[("base", "initiative-result-basis", "acceptance-binding")]
    )
    assert any(
        guard.get("equals") == "achieved"
        for guard in guards[
            ("base", "initiative-assessment", "evaluator-final-outcome")
        ]
    )
