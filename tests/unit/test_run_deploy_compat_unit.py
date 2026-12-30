"""Native pytest unit tests for tests/run_deploy_compat.py."""

from __future__ import annotations

import importlib.util
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "aquarium_run_deploy_compat", ROOT / "tests/run_deploy_compat.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _make_executable(path: Path, body: str = "#!/bin/sh\nexit 0\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    return path


def _make_fake_tool_home(tmp_path: Path, *, include: tuple[str, ...]) -> Path:
    home = tmp_path.resolve() / "home"
    home.mkdir(parents=True)
    if "podway" in include:
        _make_executable(home / ".local" / "bin" / "podway")
        (home / ".local" / "share" / "podway").mkdir(parents=True)
    if "gaori" in include:
        _make_executable(home / "go" / "bin" / "gaori")
    if "sanho" in include:
        _make_executable(home / "go" / "bin" / "sanho")
    return home


def _make_fixture_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    env = dict(os.environ)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_SYSTEM"] = os.devnull

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(repo), *args], env=env, check=True)

    git("-c", "init.defaultBranch=main", "init", "-q")
    (repo / "tracked.txt").write_text("base\n", encoding="utf-8")
    (repo / ".gitignore").write_text(
        ".gaori/*\n!.gaori/tester.yaml\n", encoding="utf-8"
    )
    (repo / ".gaori").mkdir()
    (repo / ".gaori" / "tester.yaml").write_text("version: 2\n", encoding="utf-8")
    git("add", ".")
    git(
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-qm",
        "init",
    )
    return repo


def test_resolve_explicit_binaries_ignores_host_tools(tmp_path: Path) -> None:
    mod = _load_module()
    home = _make_fake_tool_home(tmp_path, include=("podway", "gaori", "sanho"))
    path_env = os.pathsep.join([str(home / ".local" / "bin"), str(home / "go" / "bin")])
    assert (
        mod.resolve_explicit_binaries(env={"PATH": path_env, "HOME": str(home)}) == {}
    )


def test_resolve_tool_binary_handles_unset_valid_and_invalid_explicit_paths(
    tmp_path: Path,
) -> None:
    mod = _load_module()
    resolved_tmp = tmp_path.resolve()
    assert mod.resolve_tool_binary("SANHO_BIN", "sanho", env={"PATH": ""}) is None
    assert (
        mod.resolve_tool_binary("SANHO_BIN", "sanho", env={"SANHO_BIN": "   "}) is None
    )

    real_bin = _make_executable(resolved_tmp / "real" / "gaori")
    assert (
        mod.resolve_tool_binary(
            "GAORI_BIN", "gaori", env={"GAORI_BIN": str(real_bin), "PATH": ""}
        )
        == real_bin
    )

    with pytest.raises(mod.DeployCompatError, match="absolute"):
        mod.resolve_tool_binary(
            "GAORI_BIN", "gaori", env={"GAORI_BIN": "relative/gaori", "PATH": ""}
        )
    with pytest.raises(mod.DeployCompatError, match="missing"):
        mod.resolve_tool_binary(
            "GAORI_BIN",
            "gaori",
            env={"GAORI_BIN": str(resolved_tmp / "absent"), "PATH": ""},
        )

    link_bin = resolved_tmp / "link-gaori"
    link_bin.symlink_to(real_bin)
    with pytest.raises(mod.DeployCompatError, match="symlink"):
        mod.resolve_tool_binary(
            "GAORI_BIN", "gaori", env={"GAORI_BIN": str(link_bin), "PATH": ""}
        )

    podway_no_assets = _make_executable(resolved_tmp / "isolated" / "bin" / "podway")
    with pytest.raises(mod.DeployCompatError, match="share/podway"):
        mod.resolve_tool_binary(
            "PODWAY_BIN",
            "podway",
            env={"PODWAY_BIN": str(podway_no_assets), "PATH": ""},
        )

    non_exec = resolved_tmp / "real" / "noexec"
    non_exec.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    non_exec.chmod(0o644)
    with pytest.raises(mod.DeployCompatError, match="executable"):
        mod.resolve_tool_binary(
            "GAORI_BIN", "gaori", env={"GAORI_BIN": str(non_exec), "PATH": ""}
        )

    dir_bin = resolved_tmp / "real" / "dir-bin"
    dir_bin.mkdir()
    with pytest.raises(mod.DeployCompatError, match="regular executable"):
        mod.resolve_tool_binary(
            "GAORI_BIN", "gaori", env={"GAORI_BIN": str(dir_bin), "PATH": ""}
        )

    link_parent = resolved_tmp / "parent-link"
    link_parent.symlink_to(resolved_tmp / "real")
    with pytest.raises(mod.DeployCompatError, match="physical"):
        mod.resolve_tool_binary(
            "GAORI_BIN",
            "gaori",
            env={"GAORI_BIN": str(link_parent / "gaori"), "PATH": ""},
        )

    podway_link_root = resolved_tmp / "podway-sym"
    podway_sym_bin = _make_executable(podway_link_root / "bin" / "podway")
    real_assets = resolved_tmp / "real-podway-share"
    real_assets.mkdir()
    (podway_link_root / "share").mkdir()
    (podway_link_root / "share" / "podway").symlink_to(real_assets)
    with pytest.raises(mod.DeployCompatError, match="symlink"):
        mod.resolve_tool_binary(
            "PODWAY_BIN",
            "podway",
            env={"PODWAY_BIN": str(podway_sym_bin), "PATH": ""},
        )


def test_materialize_snapshot_copies_dirty_and_excludes_runtime_dirs(
    tmp_path: Path,
) -> None:
    mod = _load_module()
    repo = _make_fixture_repo(tmp_path)
    # Create dirty tracked edit, deleted tracked file, staged file, and untracked file.
    (repo / "tracked.txt").write_text("dirty\n", encoding="utf-8")
    (repo / "deleted.txt").write_text("gone\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "deleted.txt"], check=True)
    (repo / "deleted.txt").unlink()
    (repo / "new_untracked.txt").write_text("hello\n", encoding="utf-8")
    # Create runtime directories that must be excluded even if tracked/present.
    for rel in (
        ".podway/runtime/state.db",
        ".mulgae/cache.json",
        ".gaori/runs/r1/log.txt",
        ".gaori/stats/rollup.jsonl",
        "release/pkg.tar.gz",
        "__pycache__/mod.cpython-314.pyc",
    ):
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("ignored\n", encoding="utf-8")

    snapshot = mod.materialize_snapshot(repo)
    try:
        assert snapshot.is_relative_to(Path("/tmp").resolve())
        assert (snapshot / "tracked.txt").read_text(encoding="utf-8") == "dirty\n"
        assert (snapshot / "new_untracked.txt").read_text(encoding="utf-8") == "hello\n"
        assert not (snapshot / "deleted.txt").exists()
        assert (snapshot / ".gaori" / "tester.yaml").is_file()
        for rel in (
            ".podway",
            ".mulgae",
            ".gaori/runs",
            ".gaori/stats",
            "release",
            "__pycache__",
        ):
            assert not (snapshot / rel).exists(), f"runtime dir leaked: {rel}"

        # Verify .git/config contains strictly [core] with allowed 7-key set only.
        cfg_lines = (
            (snapshot / ".git" / "config").read_text(encoding="utf-8").splitlines()
        )
        headers = [line.strip().lower() for line in cfg_lines if line.startswith("[")]
        assert headers == ["[core]"]
        allowed_keys = set(mod.ALLOWED_CORE_SETTINGS)
        for line in cfg_lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("["):
                continue
            key, value = (part.strip().lower() for part in stripped.split("=", 1))
            assert key in allowed_keys
            assert value in mod.ALLOWED_CORE_SETTINGS[key]

        status = subprocess.check_output(
            ["git", "-C", str(snapshot), "status", "--porcelain=v1"], text=True
        )
        assert status == ""
    finally:
        mod.cleanup_snapshot(snapshot)
    assert not snapshot.exists()


def test_cleanup_snapshot_handles_readonly_files(tmp_path: Path) -> None:
    mod = _load_module()
    root = tmp_path / "ro-snap"
    nested = root / "sub"
    nested.mkdir(parents=True)
    ro_file = nested / "frozen.txt"
    ro_file.write_text("immutable\n", encoding="utf-8")
    ro_file.chmod(stat.S_IRUSR)
    nested.chmod(stat.S_IRUSR | stat.S_IXUSR)

    mod.cleanup_snapshot(root)
    assert not root.exists()


def test_verify_snapshot_deployment_fails_closed_when_inputs_missing(
    tmp_path: Path,
) -> None:
    mod = _load_module()
    staging = tmp_path / "stage"
    staging.mkdir()
    missing_plugin = tmp_path / "no-plugin"
    missing_plugin.mkdir()
    with pytest.raises(mod.DeployCompatError, match="plugins/aquarium"):
        mod.verify_snapshot_deployment(missing_plugin, staging, Path(sys.executable))

    missing_builder = tmp_path / "no-builder"
    (missing_builder / "plugins" / "aquarium").mkdir(parents=True)
    with pytest.raises(mod.DeployCompatError, match="candidate_artifact.py"):
        mod.verify_snapshot_deployment(missing_builder, staging, Path(sys.executable))


def _write_stub_builder(
    repo: Path,
    *,
    manifest_stdout: str = '{"name": "aquarium", "version": "0.1.25-dev.1234567890ab"}\n',
    nondeterministic: bool = False,
    digest_mismatch: bool = False,
    leaked_rel: str | None = None,
) -> None:
    builder_path = repo / "tests" / "vm" / "candidate_artifact.py"
    builder_path.parent.mkdir(parents=True, exist_ok=True)
    plugin_root = repo / "plugins" / "aquarium"
    plugin_root.mkdir(parents=True, exist_ok=True)
    (plugin_root / "marker.txt").write_text("ok\n", encoding="utf-8")
    script_body = f"print({manifest_stdout!r}, end='')\n"
    builder_path.write_text(
        f"""from pathlib import Path
import os

SUPPORTED_HOSTS = ("agy", "claude")
_CALLS = 0


def build_host(snapshot, sha, out_dir, host):
    global _CALLS
    _CALLS += 1
    assert "GIT_DIR" not in os.environ
    artifact_path = "plugin" if host == "agy" else "marketplace"
    plugin_dir = out_dir / artifact_path
    if host != "agy":
        plugin_dir = plugin_dir / "plugins" / "aquarium"
    script = plugin_dir / "tools" / "aquarium-status" / "plugin_manifest.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text({script_body!r}, encoding="utf-8")
    leaked = {leaked_rel!r}
    if leaked:
        target = plugin_dir / leaked
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("bad\\n", encoding="utf-8")
    digest_val = "sha256:" + ("a" if (not {nondeterministic!r} or _CALLS % 2 == 1) else "b")
    return {{
        "development_version": "v0.1.25-dev.1234567890ab",
        "artifact_path": artifact_path,
        "sha256": digest_val,
        "payload_tree_sha256": "p1",
        "skill_tree_sha256": "s1",
    }}


def compute_payload_digest(snapshot, *, source, rev, host):
    assert source == "committed"
    assert "GIT_DIR" not in os.environ
    return {{
        "payload_tree_sha256": "p-bad" if {digest_mismatch!r} else "p1",
        "skill_tree_sha256": "s1",
    }}
""",
        encoding="utf-8",
    )


def test_verify_snapshot_deployment_passes_and_rejects_defects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mod = _load_module()
    python_bin = Path(sys.executable)

    # Pass path (also ensures GIT_DIR is sanitized for builder calls).
    good_repo = _make_fixture_repo(tmp_path / "good")
    _write_stub_builder(good_repo)
    good_stage = tmp_path / "stage-good"
    good_stage.mkdir()
    monkeypatch.setenv("GIT_DIR", "/nonexistent-git-dir")
    summary = mod.verify_snapshot_deployment(good_repo, good_stage, python_bin)
    assert set(summary["hosts"]) == {"agy", "claude"}  # type: ignore[arg-type]

    monkeypatch.delenv("GIT_DIR", raising=False)
    for label, kwargs, match in (
        ("nondet", {"nondeterministic": True}, "non-deterministic"),
        ("digest", {"digest_mismatch": True}, "payload digest mismatch"),
        ("nonobj", {"manifest_stdout": "[]\n"}, "JSON object"),
        (
            "badver",
            {"manifest_stdout": '{"name": "aquarium", "version": "9.9.9"}\n'},
            "manifest identity mismatch",
        ),
        ("leak-venv", {"leaked_rel": ".venv/pyvenv.cfg"}, "excluded path"),
        ("leak-git", {"leaked_rel": ".git/config"}, "excluded path"),
        ("leak-release-dir", {"leaked_rel": "release/pkg.tgz"}, "excluded path"),
    ):
        bad_repo = _make_fixture_repo(tmp_path / label)
        _write_stub_builder(bad_repo, **kwargs)
        bad_stage = tmp_path / f"stage-{label}"
        bad_stage.mkdir()
        with pytest.raises(mod.DeployCompatError, match=match):
            mod.verify_snapshot_deployment(bad_repo, bad_stage, python_bin)


def test_run_deploy_compat_verify_packaging_cleanup_and_preservation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_module()
    pass_repo = _make_fixture_repo(tmp_path / "pkg-pass")
    _write_stub_builder(pass_repo)
    assert mod.run_deploy_compat(pass_repo, env={"PATH": ""}) == 0
    captured_pass = capsys.readouterr()
    assert "preserved deploy" not in captured_pass.err
    payload = json.loads(captured_pass.out.strip().splitlines()[-1])
    assert payload["deploy_packaging"] == "passed"
    assert payload["explicit_compat_passed"] == []

    fail_repo = _make_fixture_repo(tmp_path / "pkg-fail")
    _write_stub_builder(fail_repo, nondeterministic=True)
    assert mod.run_deploy_compat(fail_repo, env={"PATH": ""}) == 1
    captured_fail = capsys.readouterr()
    for prefix in ("preserved deploy snapshot: ", "preserved deploy staging: "):
        assert prefix in captured_fail.err
        line = next(ln for ln in captured_fail.err.splitlines() if prefix in ln)
        preserved = Path(line.split(prefix, 1)[1].strip())
        assert preserved.is_dir()
        mod.cleanup_snapshot(preserved)
        assert not preserved.exists()


def test_run_deploy_compat_cleans_on_pass_and_preserves_on_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_module()
    home = _make_fake_tool_home(tmp_path, include=("podway", "gaori", "sanho"))
    path_env = os.pathsep.join([str(home / ".local" / "bin"), str(home / "go" / "bin")])
    repo = _make_fixture_repo(tmp_path)
    tests_dir = repo / "tests"
    tests_dir.mkdir()
    marker_log = tmp_path / "invoked.txt"
    for _, _, script_name in mod.TOOL_SPECS:
        (tests_dir / script_name).write_text(
            f"from pathlib import Path\n"
            f"Path({str(marker_log)!r}).open('a').write({script_name!r} + '\\n')\n",
            encoding="utf-8",
        )

    # Without explicit env vars, host binaries on PATH/HOME are ignored.
    assert (
        mod.run_deploy_compat(
            repo,
            env={"PATH": path_env, "HOME": str(home)},
            verify_packaging=False,
        )
        == 0
    )
    captured_skip = capsys.readouterr()
    assert "preserved deploy snapshot" not in captured_skip.err
    assert not marker_log.exists()

    # Explicitly setting SANHO_BIN invokes only verify_sanho_compatibility.py.
    sanho_bin = home / "go" / "bin" / "sanho"
    assert (
        mod.run_deploy_compat(
            repo,
            env={"PATH": path_env, "HOME": str(home), "SANHO_BIN": str(sanho_bin)},
            verify_packaging=False,
        )
        == 0
    )
    capsys.readouterr()
    assert marker_log.read_text(encoding="utf-8").splitlines() == [
        "verify_sanho_compatibility.py"
    ]

    # Inject failure in explicit sanho script and verify snapshot path is preserved.
    (tests_dir / "verify_sanho_compatibility.py").write_text(
        "import sys; sys.exit(3)\n", encoding="utf-8"
    )
    assert (
        mod.run_deploy_compat(
            repo,
            env={"PATH": "", "SANHO_BIN": str(sanho_bin)},
            verify_packaging=False,
        )
        == 3
    )
    captured_fail = capsys.readouterr()
    marker = "preserved deploy snapshot: "
    assert marker in captured_fail.err
    preserved_line = next(
        line for line in captured_fail.err.splitlines() if marker in line
    )
    preserved_path = Path(preserved_line.split(marker, 1)[1].strip())
    assert preserved_path.is_dir()
    mod.cleanup_snapshot(preserved_path)
    assert not preserved_path.exists()


def test_run_deploy_compat_preserves_and_reports_snapshot_on_materialize_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_module()
    non_git_dir = tmp_path / "not-a-git-repo"
    non_git_dir.mkdir()

    assert mod.run_deploy_compat(non_git_dir, env={"PATH": ""}) == 1
    captured = capsys.readouterr()
    marker = "preserved deploy snapshot: "
    assert marker in captured.err
    preserved_line = next(line for line in captured.err.splitlines() if marker in line)
    preserved_path = Path(preserved_line.split(marker, 1)[1].strip())
    assert preserved_path.is_dir()
    mod.cleanup_snapshot(preserved_path)
    assert not preserved_path.exists()
