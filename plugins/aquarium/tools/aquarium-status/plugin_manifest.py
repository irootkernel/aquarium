#!/usr/bin/env python3
"""Fail-closed multi-host plugin manifest resolver for Aquarium."""

from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any

HOST_MANIFEST_PATHS = (
    ".antigravity-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".zcode-plugin/plugin.json",
)
MAX_MANIFEST_BYTES = 1024 * 1024


class ManifestError(ValueError):
    """Raised when host plugin manifests are missing, unsafe, malformed, or inconsistent."""

    def __init__(self, message: str, *, code: str = "invalid_manifest") -> None:
        super().__init__(message)
        self.code = code


class ResolvedPluginManifests:
    """Resolved and validated host plugin manifests."""

    __slots__ = ("manifests", "name", "paths", "version")

    def __init__(
        self,
        name: str,
        version: str,
        manifests: dict[str, dict[str, Any]],
        paths: tuple[Path, ...],
    ) -> None:
        self.name = name
        self.version = version
        self.manifests = manifests
        self.paths = paths

    @property
    def primary_path(self) -> Path:
        return self.paths[0]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ResolvedPluginManifests):
            return NotImplemented
        return (
            self.name == other.name
            and self.version == other.version
            and self.manifests == other.manifests
            and self.paths == other.paths
        )

    def __repr__(self) -> str:
        return (
            f"ResolvedPluginManifests(name={self.name!r}, "
            f"version={self.version!r}, manifests={self.manifests!r}, "
            f"paths={self.paths!r})"
        )


def _reject_json_constant(constant: str) -> Any:
    raise ValueError(f"unsupported JSON constant: {constant}")


def _parse_manifest_bytes(raw_bytes: bytes, label: str) -> dict[str, Any]:
    if len(raw_bytes) > MAX_MANIFEST_BYTES:
        raise ManifestError(f"manifest exceeds maximum allowed size: {label}")
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ManifestError(f"manifest is not valid UTF-8: {label}") from error
    try:
        data = json.loads(text, parse_constant=_reject_json_constant)
    except (json.JSONDecodeError, ValueError, RecursionError) as error:
        raise ManifestError(f"manifest is not valid JSON: {label}") from error
    if not isinstance(data, dict):
        raise ManifestError(f"manifest must be a JSON object: {label}")
    for field in ("name", "version"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ManifestError(f"manifest {field} must be a non-empty string: {label}")
    return data


def _read_safe_manifest(
    root: Path, relative: str
) -> tuple[Path, dict[str, Any]] | None:
    parts = Path(relative).parts
    current = root
    for part in parts[:-1]:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return None
        except OSError as error:
            raise ManifestError(
                f"cannot inspect manifest directory {relative}: {error}"
            ) from error
        if stat.S_ISLNK(info.st_mode):
            raise ManifestError(
                f"manifest directory must not be a symbolic link: {relative}"
            )
        if not stat.S_ISDIR(info.st_mode):
            raise ManifestError(f"manifest parent path is not a directory: {relative}")

    manifest_path = current / parts[-1]
    try:
        file_info = manifest_path.lstat()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise ManifestError(f"cannot inspect manifest {relative}: {error}") from error
    if stat.S_ISLNK(file_info.st_mode):
        raise ManifestError(f"manifest must not be a symbolic link: {relative}")
    if not stat.S_ISREG(file_info.st_mode):
        raise ManifestError(f"manifest must be a regular file: {relative}")

    dir_flags = (
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    )
    file_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        dir_fd = os.open(current, dir_flags)
        try:
            file_fd = os.open(parts[-1], file_flags, dir_fd=dir_fd)
        finally:
            os.close(dir_fd)
        with os.fdopen(file_fd, "rb") as stream:
            stat_info = os.fstat(stream.fileno())
            if not stat.S_ISREG(stat_info.st_mode):
                raise ManifestError(f"manifest must be a regular file: {relative}")
            raw_bytes = stream.read(MAX_MANIFEST_BYTES + 1)
    except ManifestError:
        raise
    except OSError as error:
        raise ManifestError(f"cannot read manifest {relative}: {error}") from error
    return manifest_path, _parse_manifest_bytes(raw_bytes, relative)


def _finalize_manifests(
    manifests: dict[str, dict[str, Any]], paths: tuple[Path, ...]
) -> ResolvedPluginManifests:
    if not manifests:
        raise ManifestError("no host plugin manifest found", code="missing_manifest")
    names = {item["name"] for item in manifests.values()}
    versions = {item["version"] for item in manifests.values()}
    if len(names) != 1:
        raise ManifestError("host plugin manifests disagree on name")
    if len(versions) != 1:
        raise ManifestError("host plugin manifests disagree on version")
    return ResolvedPluginManifests(
        name=next(iter(names)),
        version=next(iter(versions)),
        manifests=manifests,
        paths=paths,
    )


def resolve_plugin_manifests(plugin_root: Path | str) -> ResolvedPluginManifests:
    root = Path(plugin_root)
    try:
        root_info = root.lstat()
    except FileNotFoundError as error:
        raise ManifestError(
            f"plugin root does not exist: {root}", code="missing_manifest"
        ) from error
    except OSError as error:
        raise ManifestError(f"cannot inspect plugin root {root}: {error}") from error
    if stat.S_ISLNK(root_info.st_mode):
        raise ManifestError(f"plugin root must not be a symbolic link: {root}")
    if not stat.S_ISDIR(root_info.st_mode):
        raise ManifestError(f"plugin root is not a directory: {root}")

    manifests: dict[str, dict[str, Any]] = {}
    paths: list[Path] = []
    for relative in HOST_MANIFEST_PATHS:
        loaded = _read_safe_manifest(root, relative)
        if loaded is None:
            continue
        manifest_path, data = loaded
        manifests[relative] = data
        paths.append(manifest_path)
    return _finalize_manifests(manifests, tuple(paths))


def _git(repo_root: Path, *arguments: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(repo_root), *arguments],
        capture_output=True,
        check=False,
    )
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise ManifestError(message or f"git command failed: {' '.join(arguments)}")
    return result.stdout


def _git_ls_tree_entry(
    repo_root: Path, rev: str, repo_rel: str
) -> tuple[str, str] | None:
    raw = _git(repo_root, "ls-tree", "-z", rev, "--", repo_rel)
    records = [record for record in raw.split(b"\0") if record]
    if not records:
        return None
    if len(records) != 1:
        raise ManifestError(f"ambiguous committed manifest entry: {repo_rel}")
    metadata, _path = records[0].split(b"\t", 1)
    mode, kind, _sha = metadata.decode("utf-8").split(" ", 2)
    return mode, kind


def resolve_committed_manifests(
    repo_root: Path | str,
    rev: str = "HEAD",
    plugin_rel: str = "plugins/aquarium",
) -> ResolvedPluginManifests:
    root = Path(repo_root)
    plugin_posix = PurePosixPath(plugin_rel)
    if (
        not rev
        or not plugin_rel
        or plugin_posix.is_absolute()
        or ".." in plugin_posix.parts
    ):
        raise ManifestError("invalid committed manifest lookup arguments")

    manifests: dict[str, dict[str, Any]] = {}
    paths: list[Path] = []
    for relative in HOST_MANIFEST_PATHS:
        rel_posix = PurePosixPath(relative)
        parent_rel = (plugin_posix / rel_posix.parent).as_posix()
        parent_entry = _git_ls_tree_entry(root, rev, parent_rel)
        if parent_entry is None:
            continue
        parent_mode, parent_kind = parent_entry
        if parent_mode == "120000" or parent_kind != "tree":
            raise ManifestError(
                f"committed manifest directory must be a Git tree, not a link: {relative}"
            )
        manifest_rel = (plugin_posix / rel_posix).as_posix()
        entry = _git_ls_tree_entry(root, rev, manifest_rel)
        if entry is None:
            continue
        mode, kind = entry
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ManifestError(
                f"committed manifest must be a regular Git blob: {relative}"
            )
        raw_bytes = _git(root, "show", f"{rev}:{manifest_rel}")
        manifests[relative] = _parse_manifest_bytes(raw_bytes, manifest_rel)
        paths.append(Path(manifest_rel))
    return _finalize_manifests(manifests, tuple(paths))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate and resolve Aquarium host plugin manifests."
    )
    parser.add_argument(
        "plugin_root",
        nargs="?",
        default=str(Path(__file__).resolve().parents[2]),
        help="Path to the Aquarium plugin root directory.",
    )
    arguments = parser.parse_args(argv)
    try:
        resolved = resolve_plugin_manifests(arguments.plugin_root)
    except ManifestError as error:
        sys.stderr.write(f"error: {error}\n")
        return 1
    payload = {
        "name": resolved.name,
        "version": resolved.version,
        "manifests": list(resolved.manifests),
    }
    sys.stdout.write(json.dumps(payload, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
