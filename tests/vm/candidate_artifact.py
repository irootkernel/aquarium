"""Build committed or worktree Aquarium payloads and stamp-free payload digests."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any

MANIFEST_SCHEMA = "aquarium-dev-artifact-manifest/v1"
PAYLOAD_DIGEST_SCHEMA = "aquarium-payload-digest/v1"
PAYLOAD_TREE_ALGORITHM = "aquarium-payload-tree-sha256/v1"
SKILL_TREE_ALGORITHM = "aquarium-skill-tree-sha256/v1"
SOURCE_MODES = ("committed", "worktree")
SHA12_RE = re.compile(r"^[0-9a-f]{12}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
TRACKED_ROOTS = (".agents/plugins/marketplace.json", "plugins/aquarium")
PLUGIN_PREFIX = "plugins/aquarium/"
SUPPORTED_HOSTS = ("agy", "claude", "codex", "zcode")
HOST_MANIFEST_BY_HOST = {
    "agy": ".antigravity-plugin/plugin.json",
    "claude": ".claude-plugin/plugin.json",
    "codex": ".codex-plugin/plugin.json",
    "zcode": ".zcode-plugin/plugin.json",
}
HOST_CONFIG: dict[str, dict[str, Any]] = {
    "agy": {
        "artifact_path": "plugin",
        "tracked_roots": ("plugins/aquarium",),
        "required_root_files": (),
        "strip_plugin_prefix": True,
        "exclude_plugin_prefixes": (
            ".claude-plugin/",
            ".codex-plugin/",
            ".zcode-plugin/",
            "hosts/",
        ),
        "exclude_plugin_files": ("assets/hero.png",),
        "exclude_skill_agents": True,
    },
    "claude": {
        "artifact_path": "marketplace",
        "tracked_roots": (".claude-plugin/marketplace.json", "plugins/aquarium"),
        "required_root_files": (".claude-plugin/marketplace.json",),
        "strip_plugin_prefix": False,
        "exclude_plugin_prefixes": (
            ".antigravity-plugin/",
            ".codex-plugin/",
            ".zcode-plugin/",
            "rules/",
            "hosts/codex/",
            "hosts/zcode/",
        ),
        "exclude_plugin_files": ("hooks.json",),
        "exclude_skill_agents": False,
    },
    "codex": {
        "artifact_path": "marketplace",
        "tracked_roots": (".agents/plugins/marketplace.json", "plugins/aquarium"),
        "required_root_files": (".agents/plugins/marketplace.json",),
        "strip_plugin_prefix": False,
        "exclude_plugin_prefixes": (
            ".antigravity-plugin/",
            ".claude-plugin/",
            ".zcode-plugin/",
            "rules/",
            "hosts/claude/",
            "hosts/zcode/",
        ),
        "exclude_plugin_files": ("hooks.json",),
        "exclude_skill_agents": False,
    },
    "zcode": {
        "artifact_path": "marketplace",
        "tracked_roots": (".claude-plugin/marketplace.json", "plugins/aquarium"),
        "required_root_files": (".claude-plugin/marketplace.json",),
        "strip_plugin_prefix": False,
        "exclude_plugin_prefixes": (
            ".antigravity-plugin/",
            ".claude-plugin/",
            ".codex-plugin/",
            "rules/",
            "hosts/claude/",
            "hosts/codex/",
        ),
        "exclude_plugin_files": ("hooks.json",),
        "exclude_skill_agents": True,
    },
}


class ArtifactError(ValueError):
    pass


def _load_plugin_manifest():
    path = (
        Path(__file__).resolve().parents[2]
        / "plugins/aquarium/shared/plugin_manifest.py"
    )
    spec = importlib.util.spec_from_file_location("aquarium_vm_plugin_manifest", path)
    if spec is None or spec.loader is None:
        raise ArtifactError(f"plugin manifest resolver is unavailable: {path}")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_digest(path: Path) -> str:
    if path.is_symlink():
        raise ArtifactError("artifact must not be a symbolic link")
    if path.is_file():
        return f"sha256:{_file_digest(path)}"
    if not path.is_dir():
        raise ArtifactError("artifact must be a regular file or directory")
    digest = hashlib.sha256()
    for candidate in sorted(path.rglob("*"), key=lambda item: item.as_posix()):
        if candidate.is_symlink() or not (candidate.is_file() or candidate.is_dir()):
            raise ArtifactError(
                "artifact may contain only regular files and directories"
            )
        if candidate.is_file():
            digest.update(candidate.relative_to(path).as_posix().encode("utf-8"))
            digest.update(b"\0")
            digest.update(bytes.fromhex(_file_digest(candidate)))
            digest.update(b"\n")
    return f"sha256:{digest.hexdigest()}"


def _git_runner(repository: Path):
    def git(*arguments: str) -> bytes:
        result = subprocess.run(
            ["git", "-C", str(repository), *arguments], capture_output=True, check=False
        )
        if result.returncode:
            raise ArtifactError(result.stderr.decode("utf-8", errors="replace").strip())
        return result.stdout

    return git


def _reject_json_constant(constant: str) -> Any:
    raise ValueError(f"unsupported JSON constant: {constant}")


def _canonical_manifest_without_version(raw: bytes, label: str) -> bytes:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ArtifactError(f"manifest is not valid UTF-8: {label}") from error
    try:
        data = json.loads(text, parse_constant=_reject_json_constant)
    except (json.JSONDecodeError, ValueError, RecursionError) as error:
        raise ArtifactError(f"manifest is not valid JSON: {label}") from error
    if not isinstance(data, dict):
        raise ArtifactError(f"manifest must be a JSON object: {label}")
    version = data.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ArtifactError(f"manifest version must be a non-empty string: {label}")
    stripped = {key: value for key, value in data.items() if key != "version"}
    return json.dumps(
        stripped, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def payload_tree_sha256_from_entries(
    entries: list[tuple[int, str, bytes]], manifest_paths: set[str]
) -> str:
    """Compute a deterministic payload tree digest ignoring only manifest version stamps."""
    digest = hashlib.sha256(PAYLOAD_TREE_ALGORITHM.encode("utf-8") + b"\0")
    for mode, relative, raw in sorted(
        entries, key=lambda item: item[1].encode("utf-8")
    ):
        body = (
            _canonical_manifest_without_version(raw, relative)
            if relative in manifest_paths
            else raw
        )
        path_bytes = relative.encode("utf-8")
        executable = b"\x01" if (mode & 0o111) else b"\x00"
        digest.update(
            len(path_bytes).to_bytes(8, "big")
            + path_bytes
            + executable
            + len(body).to_bytes(8, "big")
            + hashlib.sha256(body).digest()
        )
    return digest.hexdigest()


def skill_tree_sha256_from_entries(
    entries: list[tuple[int, str, bytes]], skills_prefix: str
) -> str:
    """Compute the exact aquarium-skill-tree-sha256/v1 digest over skill entries."""
    skill_entries: list[tuple[str, bool, str]] = []
    for mode, relative, raw in entries:
        if not relative.startswith(skills_prefix):
            continue
        skill_rel = relative[len(skills_prefix) :]
        skill_entries.append(
            (skill_rel, bool(mode & 0o111), hashlib.sha256(raw).hexdigest())
        )
    digest = hashlib.sha256(SKILL_TREE_ALGORITHM.encode("utf-8") + b"\0")
    for skill_rel, executable, file_sha in sorted(
        skill_entries, key=lambda item: item[0].encode("utf-8")
    ):
        bit = "1" if executable else "0"
        digest.update(f"{skill_rel}\t{bit}\t{file_sha}\n".encode())
    return digest.hexdigest()


def _validate_output_dir(output: Path) -> None:
    if (
        not output.is_absolute()
        or output != output.resolve()
        or not output.is_dir()
        or any(output.iterdir())
    ):
        raise ArtifactError("output must be an empty physical absolute directory")


def _validate_inputs(repository: Path, git_sha: str, output: Path):
    git = _git_runner(repository)
    root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    if root != repository.resolve() or not (root / ".git").is_dir():
        raise ArtifactError("build requires a canonical disposable Git clone")
    if (
        git("symbolic-ref", "--short", "HEAD").decode().strip() != "main"
        or git("rev-parse", "HEAD").decode().strip() != git_sha
        or git("rev-parse", "refs/heads/main").decode().strip() != git_sha
        or git("status", "--porcelain=v1").strip()
    ):
        raise ArtifactError("build requires clean local main at the selected commit")
    _validate_output_dir(output)
    plugin_manifest = _load_plugin_manifest()
    try:
        resolved = plugin_manifest.resolve_committed_manifests(
            repository, rev="HEAD", plugin_rel="plugins/aquarium"
        )
    except plugin_manifest.ManifestError as error:
        raise ArtifactError(str(error)) from error
    return git, resolved


def _validate_worktree_inputs(
    repository: Path, output: Path | None, *, base_sha: str | None = None
):
    git = _git_runner(repository)
    root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    git_marker = root / ".git"
    if (
        root != repository.resolve()
        or git_marker.is_symlink()
        or not (git_marker.is_dir() or git_marker.is_file())
    ):
        raise ArtifactError(
            "worktree build requires a valid Git repository or worktree root"
        )
    head_sha = git("rev-parse", "HEAD").decode().strip()
    if base_sha is not None and base_sha != head_sha:
        raise ArtifactError("worktree base commit does not match repository HEAD")
    if output is not None:
        _validate_output_dir(output)
    plugin_manifest = _load_plugin_manifest()
    try:
        resolved = plugin_manifest.resolve_plugin_manifests(root / "plugins/aquarium")
    except plugin_manifest.ManifestError as error:
        raise ArtifactError(str(error)) from error
    worktree_dirty = bool(
        git("status", "--porcelain=v1", "--untracked-files=all").strip()
    )
    return git, root, head_sha, worktree_dirty, resolved


def _committed_entries(
    git, roots: tuple[str, ...], *, rev: str = "HEAD"
) -> list[tuple[int, str]]:
    entries: list[tuple[int, str]] = []
    for record in git("ls-tree", "-r", "-z", rev, "--", *roots).split(b"\0"):
        if not record:
            continue
        metadata, relative = record.split(b"\t", 1)
        mode, kind, _ = metadata.decode().split(" ", 2)
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ArtifactError("committed payload contains an unsupported Git entry")
        entries.append((int(mode, 8), relative.decode("utf-8")))
    if not entries:
        raise ArtifactError("committed payload is empty")
    return entries


def _worktree_entries(git, root: Path, roots: tuple[str, ...]) -> list[tuple[int, str]]:
    """List git-visible working tree entries safely with lexical lstat checks."""
    listing = git(
        "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *roots
    )
    seen: set[str] = set()
    entries: list[tuple[int, str]] = []
    for raw_record in listing.split(b"\0"):
        if not raw_record:
            continue
        relative = raw_record.decode("utf-8")
        if relative in seen:
            continue
        seen.add(relative)
        parts = PurePosixPath(relative).parts
        if (
            not parts
            or relative.startswith("/")
            or any(part in {"", ".", ".."} for part in parts)
        ):
            raise ArtifactError(f"unsafe worktree entry path: {relative}")
        if "__pycache__" in parts:
            raise ArtifactError(f"worktree payload contains bytecode cache: {relative}")
        current = root
        for part in parts[:-1]:
            current = current / part
            try:
                info = os.lstat(current)
            except OSError as error:
                raise ArtifactError(
                    f"worktree entry is missing on disk (stage deletions with git rm): {relative}"
                ) from error
            if stat.S_ISLNK(info.st_mode):
                raise ArtifactError(
                    f"worktree payload contains a symbolic link: {relative}"
                )
            if not stat.S_ISDIR(info.st_mode):
                raise ArtifactError(
                    f"worktree payload contains a non-directory ancestor: {relative}"
                )
        leaf = current / parts[-1]
        try:
            info = os.lstat(leaf)
        except OSError as error:
            raise ArtifactError(
                f"worktree entry is missing on disk (stage deletions with git rm): {relative}"
            ) from error
        if stat.S_ISLNK(info.st_mode):
            raise ArtifactError(
                f"worktree payload contains a symbolic link: {relative}"
            )
        if not stat.S_ISREG(info.st_mode):
            raise ArtifactError(
                f"worktree payload contains a nonregular file: {relative}"
            )
        if not leaf.resolve().is_relative_to(root):
            raise ArtifactError(f"worktree entry escapes repository root: {relative}")
        mode = 0o100755 if (stat.S_IMODE(info.st_mode) & 0o111) else 0o100644
        entries.append((mode, relative))
    if not entries:
        raise ArtifactError("worktree payload is empty")
    entries.sort(key=lambda item: item[1].encode("utf-8"))
    return entries


def _read_worktree_bytes(root: Path, relative: str) -> bytes:
    path = root / relative
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ArtifactError(
                    f"worktree payload contains a nonregular file: {relative}"
                )
            return stream.read()
    except ArtifactError:
        raise
    except OSError as error:
        raise ArtifactError(f"cannot read worktree file {relative}: {error}") from error


def _is_excluded_for_host(relative: str, config: dict[str, Any]) -> bool:
    if not relative.startswith(PLUGIN_PREFIX):
        return False
    plugin_rel = relative[len(PLUGIN_PREFIX) :]
    if plugin_rel in config["exclude_plugin_files"]:
        return True
    for prefix in config["exclude_plugin_prefixes"]:
        if plugin_rel.startswith(prefix):
            return True
    if config["exclude_skill_agents"]:
        parts = PurePosixPath(plugin_rel).parts
        if len(parts) >= 3 and parts[0] == "skills" and parts[2] == "agents":
            return True
    return False


def _filter_host_entries(
    entries: list[tuple[int, str]], host: str, config: dict[str, Any]
) -> list[tuple[int, str, str]]:
    present_paths = {relative for _mode, relative in entries}
    for required_file in config["required_root_files"]:
        if required_file not in present_paths:
            raise ArtifactError(
                f"payload is missing required {host} file: {required_file}"
            )
    filtered: list[tuple[int, str, str]] = []
    for mode, relative in entries:
        if _is_excluded_for_host(relative, config):
            continue
        if config["strip_plugin_prefix"]:
            if not relative.startswith(PLUGIN_PREFIX):
                continue
            dest_rel = relative[len(PLUGIN_PREFIX) :]
        else:
            dest_rel = relative
        filtered.append((mode, relative, dest_rel))
    if not filtered:
        raise ArtifactError(f"filtered {host} payload is empty")
    return filtered


def build(repository: Path, git_sha: str, output: Path) -> dict[str, Any]:
    git, resolved = _validate_inputs(repository, git_sha, output)
    version = resolved.version
    entries = _committed_entries(git, TRACKED_ROOTS)
    entry_bytes: list[tuple[int, str, bytes]] = []
    artifact = output / "marketplace"
    for mode, relative in entries:
        raw = git("show", f"HEAD:{relative}")
        entry_bytes.append((mode, relative, raw))
        target = artifact / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(mode & 0o777)
    manifest_paths = {
        f"plugins/aquarium/{manifest_rel}" for manifest_rel in resolved.manifests
    }
    payload_digest = payload_tree_sha256_from_entries(entry_bytes, manifest_paths)
    skill_digest = skill_tree_sha256_from_entries(
        entry_bytes, "plugins/aquarium/skills/"
    )
    for manifest_rel, manifest_data in resolved.manifests.items():
        stamped = dict(manifest_data)
        stamped["version"] = f"{version}-dev.{git_sha[:12]}"
        (artifact / "plugins/aquarium" / manifest_rel).write_text(
            json.dumps(stamped, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    return {
        "schema": MANIFEST_SCHEMA,
        "project_id": "aquarium",
        "source_mode": "committed",
        "git_sha": git_sha,
        "payload_tree_sha256": payload_digest,
        "skill_tree_sha256": skill_digest,
        "development_version": f"v{version}-dev.{git_sha[:12]}",
        "artifact_kind": "codex-plugin",
        "artifact_path": "marketplace",
        "sha256": artifact_digest(artifact),
    }


def build_worktree(
    repository: Path, output: Path, *, base_sha: str | None = None
) -> dict[str, Any]:
    git, root, head_sha, worktree_dirty, resolved = _validate_worktree_inputs(
        repository, output, base_sha=base_sha
    )
    version = resolved.version
    entries = _worktree_entries(git, root, TRACKED_ROOTS)
    entry_bytes: list[tuple[int, str, bytes]] = [
        (mode, relative, _read_worktree_bytes(root, relative))
        for mode, relative in entries
    ]
    manifest_paths = {
        f"plugins/aquarium/{manifest_rel}" for manifest_rel in resolved.manifests
    }
    payload_digest = payload_tree_sha256_from_entries(entry_bytes, manifest_paths)
    skill_digest = skill_tree_sha256_from_entries(
        entry_bytes, "plugins/aquarium/skills/"
    )
    stamp = f"{version}-dev.worktree.{payload_digest[:12]}"

    artifact = output / "marketplace"
    for mode, relative, raw in entry_bytes:
        target = artifact / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(mode & 0o777)
    for manifest_rel, manifest_data in resolved.manifests.items():
        stamped = dict(manifest_data)
        stamped["version"] = stamp
        (artifact / "plugins/aquarium" / manifest_rel).write_text(
            json.dumps(stamped, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    return {
        "schema": MANIFEST_SCHEMA,
        "project_id": "aquarium",
        "source_mode": "worktree",
        "git_sha": head_sha,
        "base_commit": head_sha,
        "worktree_dirty": worktree_dirty,
        "payload_tree_sha256": payload_digest,
        "skill_tree_sha256": skill_digest,
        "development_version": f"v{stamp}",
        "artifact_kind": "codex-plugin",
        "artifact_path": "marketplace",
        "sha256": artifact_digest(artifact),
    }


def build_host(
    repository: Path, git_sha: str, output: Path, host: str
) -> dict[str, Any]:
    if host not in HOST_CONFIG:
        raise ArtifactError(
            f"unsupported host {host!r}; expected one of {', '.join(SUPPORTED_HOSTS)}"
        )
    git, resolved = _validate_inputs(repository, git_sha, output)
    target_manifest_rel = HOST_MANIFEST_BY_HOST[host]
    if target_manifest_rel not in resolved.manifests:
        raise ArtifactError(
            f"committed payload is missing {host} manifest: {target_manifest_rel}"
        )

    config = HOST_CONFIG[host]
    entries = _committed_entries(git, config["tracked_roots"])
    filtered = _filter_host_entries(entries, host, config)

    version = resolved.version
    artifact_path = config["artifact_path"]
    artifact = output / artifact_path
    entry_bytes: list[tuple[int, str, bytes]] = []
    for mode, source_rel, dest_rel in filtered:
        raw = git("show", f"HEAD:{source_rel}")
        entry_bytes.append((mode, dest_rel, raw))
        target = artifact / dest_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(mode & 0o777)

    manifest_dest_rel = (
        target_manifest_rel
        if config["strip_plugin_prefix"]
        else f"plugins/aquarium/{target_manifest_rel}"
    )
    skills_prefix = (
        "skills/" if config["strip_plugin_prefix"] else "plugins/aquarium/skills/"
    )
    payload_digest = payload_tree_sha256_from_entries(entry_bytes, {manifest_dest_rel})
    skill_digest = skill_tree_sha256_from_entries(entry_bytes, skills_prefix)

    stamped = dict(resolved.manifests[target_manifest_rel])
    stamped["version"] = f"{version}-dev.{git_sha[:12]}"
    (artifact / manifest_dest_rel).write_text(
        json.dumps(stamped, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    return {
        "schema": MANIFEST_SCHEMA,
        "project_id": "aquarium",
        "source_mode": "committed",
        "git_sha": git_sha,
        "payload_tree_sha256": payload_digest,
        "skill_tree_sha256": skill_digest,
        "development_version": f"v{version}-dev.{git_sha[:12]}",
        "artifact_kind": f"{host}-plugin",
        "artifact_path": artifact_path,
        "sha256": artifact_digest(artifact),
    }


def build_host_worktree(
    repository: Path,
    output: Path,
    host: str,
    *,
    base_sha: str | None = None,
    stamp_sha12: str | None = None,
) -> dict[str, Any]:
    if host not in HOST_CONFIG:
        raise ArtifactError(
            f"unsupported host {host!r}; expected one of {', '.join(SUPPORTED_HOSTS)}"
        )
    if stamp_sha12 is not None and not SHA12_RE.fullmatch(stamp_sha12):
        raise ArtifactError("stamp_sha12 must be a 12-character lowercase hex digest")
    git, root, head_sha, worktree_dirty, resolved = _validate_worktree_inputs(
        repository, output, base_sha=base_sha
    )
    target_manifest_rel = HOST_MANIFEST_BY_HOST[host]
    if target_manifest_rel not in resolved.manifests:
        raise ArtifactError(
            f"worktree payload is missing {host} manifest: {target_manifest_rel}"
        )

    config = HOST_CONFIG[host]
    entries = _worktree_entries(git, root, config["tracked_roots"])
    filtered = _filter_host_entries(entries, host, config)
    entry_bytes: list[tuple[int, str, bytes]] = [
        (mode, dest_rel, _read_worktree_bytes(root, source_rel))
        for mode, source_rel, dest_rel in filtered
    ]

    manifest_dest_rel = (
        target_manifest_rel
        if config["strip_plugin_prefix"]
        else f"plugins/aquarium/{target_manifest_rel}"
    )
    skills_prefix = (
        "skills/" if config["strip_plugin_prefix"] else "plugins/aquarium/skills/"
    )
    payload_digest = payload_tree_sha256_from_entries(entry_bytes, {manifest_dest_rel})
    skill_digest = skill_tree_sha256_from_entries(entry_bytes, skills_prefix)

    version = resolved.version
    effective_sha12 = stamp_sha12 or payload_digest[:12]
    stamp = f"{version}-dev.worktree.{effective_sha12}"
    artifact_path = config["artifact_path"]
    artifact = output / artifact_path
    for mode, dest_rel, raw in entry_bytes:
        target = artifact / dest_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(mode & 0o777)

    stamped = dict(resolved.manifests[target_manifest_rel])
    stamped["version"] = stamp
    (artifact / manifest_dest_rel).write_text(
        json.dumps(stamped, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    return {
        "schema": MANIFEST_SCHEMA,
        "project_id": "aquarium",
        "source_mode": "worktree",
        "git_sha": head_sha,
        "base_commit": head_sha,
        "worktree_dirty": worktree_dirty,
        "payload_tree_sha256": payload_digest,
        "skill_tree_sha256": skill_digest,
        "development_version": f"v{stamp}",
        "artifact_kind": f"{host}-plugin",
        "artifact_path": artifact_path,
        "sha256": artifact_digest(artifact),
    }


def compute_payload_digest(
    repository: Path,
    *,
    source: str = "committed",
    rev: str = "HEAD",
    host: str | None = None,
) -> dict[str, Any]:
    """Compute stamp-free payload_tree_sha256 and skill_tree_sha256 without writing files."""
    if source not in SOURCE_MODES:
        raise ArtifactError(
            f"unsupported source mode {source!r}; expected one of {', '.join(SOURCE_MODES)}"
        )
    if host is not None and host not in HOST_CONFIG:
        raise ArtifactError(
            f"unsupported host {host!r}; expected one of {', '.join(SUPPORTED_HOSTS)}"
        )

    if source == "worktree":
        git, root, head_sha, worktree_dirty, resolved = _validate_worktree_inputs(
            repository, None
        )
        effective_rev: str | None = None
        if host is None:
            raw_entries = _worktree_entries(git, root, TRACKED_ROOTS)
            entry_bytes = [
                (mode, rel, _read_worktree_bytes(root, rel))
                for mode, rel in raw_entries
            ]
            manifest_paths = {f"plugins/aquarium/{rel}" for rel in resolved.manifests}
            skills_prefix = "plugins/aquarium/skills/"
        else:
            target_manifest_rel = HOST_MANIFEST_BY_HOST[host]
            if target_manifest_rel not in resolved.manifests:
                raise ArtifactError(
                    f"worktree payload is missing {host} manifest: {target_manifest_rel}"
                )
            config = HOST_CONFIG[host]
            raw_entries = _worktree_entries(git, root, config["tracked_roots"])
            filtered = _filter_host_entries(raw_entries, host, config)
            entry_bytes = [
                (mode, dest_rel, _read_worktree_bytes(root, source_rel))
                for mode, source_rel, dest_rel in filtered
            ]
            manifest_paths = {
                target_manifest_rel
                if config["strip_plugin_prefix"]
                else f"plugins/aquarium/{target_manifest_rel}"
            }
            skills_prefix = (
                "skills/"
                if config["strip_plugin_prefix"]
                else "plugins/aquarium/skills/"
            )
    else:
        git = _git_runner(repository)
        root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
        if root != repository.resolve():
            raise ArtifactError(
                "repository must point to the physical Git top-level directory"
            )
        head_sha = git("rev-parse", f"{rev}^{{commit}}").decode().strip()
        worktree_dirty = bool(
            git("status", "--porcelain=v1", "--untracked-files=all").strip()
        )
        effective_rev = rev
        plugin_manifest = _load_plugin_manifest()
        try:
            resolved = plugin_manifest.resolve_committed_manifests(
                root, rev=head_sha, plugin_rel="plugins/aquarium"
            )
        except plugin_manifest.ManifestError as error:
            raise ArtifactError(str(error)) from error
        if host is None:
            raw_entries = _committed_entries(git, TRACKED_ROOTS, rev=head_sha)
            entry_bytes = [
                (mode, rel, git("show", f"{head_sha}:{rel}"))
                for mode, rel in raw_entries
            ]
            manifest_paths = {f"plugins/aquarium/{rel}" for rel in resolved.manifests}
            skills_prefix = "plugins/aquarium/skills/"
        else:
            target_manifest_rel = HOST_MANIFEST_BY_HOST[host]
            if target_manifest_rel not in resolved.manifests:
                raise ArtifactError(
                    f"committed payload is missing {host} manifest: {target_manifest_rel}"
                )
            config = HOST_CONFIG[host]
            raw_entries = _committed_entries(git, config["tracked_roots"], rev=head_sha)
            filtered = _filter_host_entries(raw_entries, host, config)
            entry_bytes = [
                (mode, dest_rel, git("show", f"{head_sha}:{source_rel}"))
                for mode, source_rel, dest_rel in filtered
            ]
            manifest_paths = {
                target_manifest_rel
                if config["strip_plugin_prefix"]
                else f"plugins/aquarium/{target_manifest_rel}"
            }
            skills_prefix = (
                "skills/"
                if config["strip_plugin_prefix"]
                else "plugins/aquarium/skills/"
            )

    payload_digest = payload_tree_sha256_from_entries(entry_bytes, manifest_paths)
    skill_digest = skill_tree_sha256_from_entries(entry_bytes, skills_prefix)
    return {
        "schema": PAYLOAD_DIGEST_SCHEMA,
        "algorithm": PAYLOAD_TREE_ALGORITHM,
        "skill_tree_algorithm": SKILL_TREE_ALGORITHM,
        "source_mode": source,
        "rev": effective_rev,
        "host": host,
        "base_commit": head_sha,
        "worktree_dirty": worktree_dirty,
        "manifest_version": resolved.version,
        "payload_tree_sha256": payload_digest,
        "skill_tree_sha256": skill_digest,
        "file_count": len(entry_bytes),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    digest_parser = subparsers.add_parser(
        "payload-digest",
        help="Compute stamp-free payload_tree_sha256 and skill_tree_sha256.",
    )
    digest_parser.add_argument("--repository", default=".")
    digest_parser.add_argument("--source", choices=SOURCE_MODES, default="committed")
    digest_parser.add_argument("--rev", default="HEAD")
    digest_parser.add_argument("--host", choices=SUPPORTED_HOSTS, default=None)
    digest_parser.add_argument("--expect-payload-sha256", default=None)
    digest_parser.add_argument("--expect-skill-sha256", default=None)
    arguments = parser.parse_args(argv)

    try:
        for flag_name, value in (
            ("--expect-payload-sha256", arguments.expect_payload_sha256),
            ("--expect-skill-sha256", arguments.expect_skill_sha256),
        ):
            if value is not None and not SHA256_RE.fullmatch(value):
                raise ArtifactError(
                    f"{flag_name} must be a lowercase 64-character SHA-256 hex digest"
                )
        result = compute_payload_digest(
            Path(arguments.repository).resolve(),
            source=arguments.source,
            rev=arguments.rev,
            host=arguments.host,
        )
    except (ArtifactError, OSError) as error:
        print(f"candidate_artifact: {error}", file=sys.stderr)
        return 2

    matched = True
    if (
        arguments.expect_payload_sha256 is not None
        or arguments.expect_skill_sha256 is not None
    ):
        payload_matched = (
            None
            if arguments.expect_payload_sha256 is None
            else result["payload_tree_sha256"] == arguments.expect_payload_sha256
        )
        skill_matched = (
            None
            if arguments.expect_skill_sha256 is None
            else result["skill_tree_sha256"] == arguments.expect_skill_sha256
        )
        matched = (payload_matched is not False) and (skill_matched is not False)
        result["expectation_check"] = {
            "matched": matched,
            "payload_tree_sha256_matched": payload_matched,
            "skill_tree_sha256_matched": skill_matched,
        }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if matched else 1


if __name__ == "__main__":
    raise SystemExit(main())
