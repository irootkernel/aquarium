"""Native pytest unit tests for tests/run_deploy_compat.py."""

from __future__ import annotations

import importlib.util
import os
import stat
import subprocess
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
    repo.mkdir()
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


def test_resolve_all_binaries_fails_closed_when_any_tool_missing(
    tmp_path: Path,
) -> None:
    mod = _load_module()
    for omitted in ("podway", "gaori", "sanho"):
        present = tuple(t for t in ("podway", "gaori", "sanho") if t != omitted)
        home = _make_fake_tool_home(tmp_path / f"miss-{omitted}", include=present)
        with pytest.raises(mod.DeployCompatError, match=omitted):
            mod.resolve_all_binaries(env={"PATH": ""}, home=home)


def test_resolve_tool_binary_rejects_symlink_and_missing_podway_assets(
    tmp_path: Path,
) -> None:
    mod = _load_module()
    resolved_tmp = tmp_path.resolve()
    real_bin = _make_executable(resolved_tmp / "real" / "gaori")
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


def test_run_deploy_compat_cleans_on_pass_and_preserves_on_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_module()
    home = _make_fake_tool_home(tmp_path, include=("podway", "gaori", "sanho"))
    repo = _make_fixture_repo(tmp_path)
    tests_dir = repo / "tests"
    tests_dir.mkdir()
    for _, _, script_name in mod.TOOL_SPECS:
        (tests_dir / script_name).write_text("import sys; sys.exit(0)\n")

    assert mod.run_deploy_compat(repo, env={"PATH": ""}, home=home) == 0
    captured_pass = capsys.readouterr()
    assert "preserved deploy snapshot" not in captured_pass.err

    # Inject failure in sanho script and verify snapshot path is preserved.
    (tests_dir / "verify_sanho_compatibility.py").write_text(
        "import sys; sys.exit(3)\n"
    )
    assert mod.run_deploy_compat(repo, env={"PATH": ""}, home=home) == 3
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
    home = _make_fake_tool_home(tmp_path, include=("podway", "gaori", "sanho"))
    non_git_dir = tmp_path / "not-a-git-repo"
    non_git_dir.mkdir()

    assert mod.run_deploy_compat(non_git_dir, env={"PATH": ""}, home=home) == 1
    captured = capsys.readouterr()
    marker = "preserved deploy snapshot: "
    assert marker in captured.err
    preserved_line = next(line for line in captured.err.splitlines() if marker in line)
    preserved_path = Path(preserved_line.split(marker, 1)[1].strip())
    assert preserved_path.is_dir()
    mod.cleanup_snapshot(preserved_path)
    assert not preserved_path.exists()
