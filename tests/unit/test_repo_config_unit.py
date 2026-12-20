"""Unit tests for tests/support/repo_config.py (ADR-0018, TASK-301)."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "support"))

from repo_config import (
    IGNORE_ENV_VAR,
    MAX_SOCKET_PATH_BYTES,
    RepoConfigError,
    allocate_short_socket_dir,
    resolve_isolation_root,
)


def _write_config(repo_root: Path, text: str) -> Path:
    cfg = repo_root / "config.yaml"
    cfg.write_text(text, encoding="utf-8")
    return cfg


def test_ignore_env_var_falls_back_to_tmpdir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _write_config(
        repo,
        "schema: aquarium.repo-config/v1\nisolation_dir: /nonexistent-invalid-ignored\n",
    )
    monkeypatch.setenv(IGNORE_ENV_VAR, "1")
    assert resolve_isolation_root(repo) == Path(tempfile.gettempdir()).resolve()


def test_absent_config_falls_back_to_tmpdir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    assert resolve_isolation_root(repo) == Path(tempfile.gettempdir()).resolve()


def test_valid_external_isolation_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "repo"
    repo.mkdir()
    iso = base / "scratch" / "aquarium"
    _write_config(
        repo,
        f"schema: aquarium.repo-config/v1\nisolation_dir: {iso}\n",
    )
    assert resolve_isolation_root(repo) == iso
    assert not iso.exists()


def test_rejects_symlink_config_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "repo"
    repo.mkdir()
    real_cfg = base / "real.yaml"
    real_cfg.write_text(
        f"schema: aquarium.repo-config/v1\nisolation_dir: {base / 'iso'}\n",
        encoding="utf-8",
    )
    (repo / "config.yaml").symlink_to(real_cfg)
    with pytest.raises(RepoConfigError, match="symlink"):
        resolve_isolation_root(repo)


def test_rejects_symlink_isolation_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "repo"
    repo.mkdir()
    real_dir = base / "real_iso"
    real_dir.mkdir()
    link_dir = base / "link_iso"
    link_dir.symlink_to(real_dir)
    _write_config(
        repo,
        f"schema: aquarium.repo-config/v1\nisolation_dir: {link_dir / 'child'}\n",
    )
    with pytest.raises(RepoConfigError, match="symlink"):
        resolve_isolation_root(repo)


def test_rejects_duplicate_yaml_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "repo"
    repo.mkdir()
    _write_config(
        repo,
        (
            "schema: aquarium.repo-config/v1\n"
            f"isolation_dir: {base / 'a'}\n"
            f"isolation_dir: {base / 'b'}\n"
        ),
    )
    with pytest.raises(RepoConfigError, match="duplicate key"):
        resolve_isolation_root(repo)


def test_rejects_wrong_schema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "repo"
    repo.mkdir()
    _write_config(
        repo,
        f"schema: aquarium.repo-config/v99\nisolation_dir: {base / 'iso'}\n",
    )
    with pytest.raises(RepoConfigError, match="schema"):
        resolve_isolation_root(repo)


def test_rejects_relative_isolation_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    repo = tmp_path.resolve() / "repo"
    repo.mkdir()
    _write_config(
        repo,
        "schema: aquarium.repo-config/v1\nisolation_dir: relative/scratch\n",
    )
    with pytest.raises(RepoConfigError, match="absolute"):
        resolve_isolation_root(repo)


def test_rejects_in_repo_and_dot_git_isolation_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "repo"
    repo.mkdir()
    _write_config(
        repo,
        f"schema: aquarium.repo-config/v1\nisolation_dir: {repo / 'scratch'}\n",
    )
    with pytest.raises(RepoConfigError, match="outside repository root"):
        resolve_isolation_root(repo)

    external_git_dir = base / "other" / ".git" / "scratch"
    _write_config(
        repo,
        f"schema: aquarium.repo-config/v1\nisolation_dir: {external_git_dir}\n",
    )
    with pytest.raises(RepoConfigError, match=r"\.git"):
        resolve_isolation_root(repo)


def test_rejects_world_writable_isolation_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "repo"
    repo.mkdir()
    iso = base / "world_iso"
    iso.mkdir()
    iso.chmod(0o777)
    _write_config(
        repo,
        f"schema: aquarium.repo-config/v1\nisolation_dir: {iso}\n",
    )
    with pytest.raises(RepoConfigError, match="world-writable"):
        resolve_isolation_root(repo)


def test_rejects_case_variant_and_uppercase_git_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    base = tmp_path.resolve()
    repo = base / "RepoCase"
    repo.mkdir()
    case_variant = base / "repocase" / "scratch"
    if os.path.lexists(base / "repocase") and os.path.samefile(base / "repocase", repo):
        _write_config(
            repo,
            f"schema: aquarium.repo-config/v1\nisolation_dir: {case_variant}\n",
        )
        with pytest.raises(RepoConfigError, match="outside repository root"):
            resolve_isolation_root(repo)

    upper_git = base / "other" / ".GIT" / "scratch"
    _write_config(
        repo,
        f"schema: aquarium.repo-config/v1\nisolation_dir: {upper_git}\n",
    )
    with pytest.raises(RepoConfigError, match=r"\.git"):
        resolve_isolation_root(repo)


def test_unmounted_volume_falls_back_to_tmpdir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IGNORE_ENV_VAR, raising=False)
    monkeypatch.setattr(os.path, "ismount", lambda _path: False)
    repo = tmp_path.resolve() / "repo"
    repo.mkdir()
    _write_config(
        repo,
        (
            "schema: aquarium.repo-config/v1\n"
            "isolation_dir: /Volumes/DefinitelyUnmountedAquariumVol12345/scratch\n"
        ),
    )
    assert resolve_isolation_root(repo) == Path(tempfile.gettempdir()).resolve()


def test_allocate_short_socket_dir_length_and_cleanup() -> None:
    created_path: Path | None = None
    with allocate_short_socket_dir() as sock_dir:
        created_path = Path(sock_dir)
        assert created_path.is_dir()
        sock_path = created_path / "s.sock"
        assert len(os.fsencode(sock_path)) <= MAX_SOCKET_PATH_BYTES
    assert created_path is not None
    assert not created_path.exists()
