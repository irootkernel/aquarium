"""Build committed Aquarium payloads without the retired development channel."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any

MANIFEST_SCHEMA = "aquarium-dev-artifact-manifest/v1"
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
    if (
        not output.is_absolute()
        or output != output.resolve()
        or not output.is_dir()
        or any(output.iterdir())
    ):
        raise ArtifactError("output must be an empty physical absolute directory")
    plugin_manifest = _load_plugin_manifest()
    try:
        resolved = plugin_manifest.resolve_committed_manifests(
            repository, rev="HEAD", plugin_rel="plugins/aquarium"
        )
    except plugin_manifest.ManifestError as error:
        raise ArtifactError(str(error)) from error
    return git, resolved


def _committed_entries(git, roots: tuple[str, ...]) -> list[tuple[int, str]]:
    entries: list[tuple[int, str]] = []
    for record in git("ls-tree", "-r", "-z", "HEAD", "--", *roots).split(b"\0"):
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


def build(repository: Path, git_sha: str, output: Path) -> dict[str, str]:
    git, resolved = _validate_inputs(repository, git_sha, output)
    version = resolved.version
    entries = _committed_entries(git, TRACKED_ROOTS)
    artifact = output / "marketplace"
    for mode, relative in entries:
        target = artifact / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git("show", f"HEAD:{relative}"))
        target.chmod(mode & 0o777)
    for manifest_rel, manifest_data in resolved.manifests.items():
        stamped = dict(manifest_data)
        stamped["version"] = f"{version}-dev.{git_sha[:12]}"
        (artifact / "plugins/aquarium" / manifest_rel).write_text(
            json.dumps(stamped, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    return {
        "schema": MANIFEST_SCHEMA,
        "project_id": "aquarium",
        "git_sha": git_sha,
        "development_version": f"v{version}-dev.{git_sha[:12]}",
        "artifact_kind": "codex-plugin",
        "artifact_path": "marketplace",
        "sha256": artifact_digest(artifact),
    }


def build_host(
    repository: Path, git_sha: str, output: Path, host: str
) -> dict[str, str]:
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
    present_paths = {relative for _mode, relative in entries}
    for required_file in config["required_root_files"]:
        if required_file not in present_paths:
            raise ArtifactError(
                f"committed payload is missing required {host} file: {required_file}"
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

    version = resolved.version
    artifact_path = config["artifact_path"]
    artifact = output / artifact_path
    for mode, source_rel, dest_rel in filtered:
        target = artifact / dest_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git("show", f"HEAD:{source_rel}"))
        target.chmod(mode & 0o777)

    stamped = dict(resolved.manifests[target_manifest_rel])
    stamped["version"] = f"{version}-dev.{git_sha[:12]}"
    manifest_dest = (
        artifact / target_manifest_rel
        if config["strip_plugin_prefix"]
        else artifact / "plugins/aquarium" / target_manifest_rel
    )
    manifest_dest.write_text(
        json.dumps(stamped, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    return {
        "schema": MANIFEST_SCHEMA,
        "project_id": "aquarium",
        "git_sha": git_sha,
        "development_version": f"v{version}-dev.{git_sha[:12]}",
        "artifact_kind": f"{host}-plugin",
        "artifact_path": artifact_path,
        "sha256": artifact_digest(artifact),
    }
