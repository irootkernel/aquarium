"""Read-only resolver for machine-local repository isolation config (ADR-0018)."""

from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path
from typing import Any

import yaml

REPO_CONFIG_SCHEMA = "aquarium.repo-config/v1"
IGNORE_ENV_VAR = "AQUARIUM_IGNORE_LOCAL_CONFIG"
MAX_SOCKET_PATH_BYTES = 96


class RepoConfigError(ValueError):
    """Raised when a local config.yaml violates workspace hygiene constraints."""


class _UniqueSafeLoader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
    """Safe YAML loader that rejects duplicate mapping keys."""


def _construct_unique_mapping(
    loader: Any,
    node: yaml.MappingNode,
    deep: bool = False,
) -> dict[Any, Any]:
    loader.flatten_mapping(node)
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise RepoConfigError(
                f"config.yaml keys must be strings, got {type(key).__name__}"
            )
        if key in mapping:
            raise RepoConfigError(f"duplicate key in config.yaml: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueSafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def _fallback_tmp_dir() -> Path:
    return Path(tempfile.gettempdir()).resolve()


def _has_symlink_component(path: Path) -> bool:
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        if not os.path.lexists(current):
            return False
        if os.path.islink(current):
            return True
    return False


def _read_regular_file(path: Path) -> str:
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        raise RepoConfigError(f"config.yaml must not be a symlink: {path}")
    if not stat.S_ISREG(st.st_mode):
        raise RepoConfigError(f"config.yaml must be a regular file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise RepoConfigError(f"cannot open config.yaml safely: {exc}") from exc
    with os.fdopen(fd, "r", encoding="utf-8") as handle:
        return handle.read()


def _worktree_git_dir(repo_resolved: Path) -> Path | None:
    dot_git = repo_resolved / ".git"
    if dot_git.is_dir():
        return dot_git.resolve()
    if dot_git.is_file():
        content = dot_git.read_text(encoding="utf-8").strip()
        if content.startswith("gitdir:"):
            raw = content.split(":", 1)[1].strip()
            candidate = Path(raw)
            if not candidate.is_absolute():
                candidate = repo_resolved / candidate
            return candidate.resolve()
    return None


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        pass
    if not os.path.lexists(root):
        return False
    for candidate in (path, *path.parents):
        if os.path.lexists(candidate):
            try:
                if os.path.samefile(candidate, root):
                    return True
            except OSError:
                continue
    return False


def resolve_isolation_root(repo_root: Path) -> Path:
    """Resolve the machine-local isolation root without mutating the repo."""
    if os.environ.get(IGNORE_ENV_VAR) == "1":
        return _fallback_tmp_dir()

    config_path = repo_root / "config.yaml"
    if not os.path.lexists(config_path):
        return _fallback_tmp_dir()

    raw_text = _read_regular_file(config_path)
    try:
        data = yaml.load(raw_text, Loader=_UniqueSafeLoader)
    except yaml.YAMLError as exc:
        raise RepoConfigError(f"invalid YAML in config.yaml: {exc}") from exc

    if not isinstance(data, dict):
        raise RepoConfigError("config.yaml root must be a YAML mapping")
    if data.get("schema") != REPO_CONFIG_SCHEMA:
        raise RepoConfigError(
            f"config.yaml schema must be {REPO_CONFIG_SCHEMA!r}, got {data.get('schema')!r}"
        )

    raw_dir = data.get("isolation_dir")
    if not isinstance(raw_dir, str) or not raw_dir.strip():
        raise RepoConfigError("config.yaml isolation_dir must be a non-empty string")

    target = Path(raw_dir)
    if not target.is_absolute():
        raise RepoConfigError(f"isolation_dir must be an absolute path: {raw_dir!r}")
    if ".." in target.parts:
        raise RepoConfigError(
            f"isolation_dir must not contain '..' segments: {raw_dir!r}"
        )
    if _has_symlink_component(target):
        raise RepoConfigError(
            f"isolation_dir must not contain symlink components: {raw_dir!r}"
        )

    if len(target.parts) >= 3 and target.parts[:2] == ("/", "Volumes"):
        volume_root = Path("/", "Volumes", target.parts[2])
        if not os.path.ismount(volume_root):
            return _fallback_tmp_dir()

    repo_resolved = repo_root.resolve()
    target_resolved = target.resolve(strict=False)
    if _is_within(target_resolved, repo_resolved):
        raise RepoConfigError(
            f"isolation_dir must be strictly outside repository root: {target_resolved}"
        )
    if any(part.casefold() == ".git" for part in target.parts) or any(
        part.casefold() == ".git" for part in target_resolved.parts
    ):
        raise RepoConfigError(
            f"isolation_dir must not reside inside a .git directory: {target_resolved}"
        )
    git_dir = _worktree_git_dir(repo_resolved)
    if git_dir is not None and _is_within(target_resolved, git_dir):
        raise RepoConfigError(
            f"isolation_dir must not reside inside git metadata dir: {target_resolved}"
        )

    if os.path.lexists(target):
        target_st = os.lstat(target)
        if not stat.S_ISDIR(target_st.st_mode):
            raise RepoConfigError(
                f"isolation_dir exists and is not a directory: {target}"
            )
        if bool(target_st.st_mode & stat.S_IWOTH):
            raise RepoConfigError(f"isolation_dir must not be world-writable: {target}")

    return target_resolved


def allocate_short_socket_dir(
    prefix: str = "aq-sock-",
) -> tempfile.TemporaryDirectory[str]:
    """Allocate a temp dir whose child s.sock path is <= 96 UTF-8 bytes."""
    candidates: list[str] = []
    default_tmp = str(Path(tempfile.gettempdir()).resolve())
    candidates.append(default_tmp)
    if "/tmp" not in candidates:
        candidates.append("/tmp")

    for base in candidates:
        try:
            td = tempfile.TemporaryDirectory(prefix=prefix, dir=base)
        except OSError:
            continue
        socket_path = Path(td.name) / "s.sock"
        if len(os.fsencode(socket_path)) <= MAX_SOCKET_PATH_BYTES:
            return td
        td.cleanup()

    raise RepoConfigError(
        f"unable to allocate socket directory within {MAX_SOCKET_PATH_BYTES} bytes"
    )
