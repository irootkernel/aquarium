"""Verify reproducible deploy packaging and optional explicit-target tool compatibility on a disposable snapshot."""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_TOP_DIRS = frozenset(
    {".git", ".podway", ".mulgae", ".venv", "release", "__pycache__"}
)
EXCLUDED_STAGED_NAMES = frozenset(
    {"__pycache__", ".podway", ".mulgae", ".gaori", ".git", ".venv"}
)
ALLOWED_CORE_SETTINGS: dict[str, set[str]] = {
    "repositoryformatversion": {"0"},
    "filemode": {"true"},
    "bare": {"false"},
    "logallrefupdates": {"true", "false"},
    "ignorecase": {"true", "false"},
    "precomposeunicode": {"true", "false"},
    "symlinks": {"true", "false"},
}
REQUIRED_CORE_DEFAULTS: dict[str, str] = {
    "repositoryformatversion": "0",
    "filemode": "true",
    "bare": "false",
}
TOOL_SPECS = (
    ("PODWAY_BIN", "podway", "verify_podway_compatibility.py"),
    ("GAORI_BIN", "gaori", "verify_gaori_compatibility.py"),
    ("SANHO_BIN", "sanho", "verify_sanho_compatibility.py"),
)


class DeployCompatError(RuntimeError):
    """Raised when deploy compatibility prerequisites or checks fail."""


def _validate_physical_executable(
    path: Path,
    label: str,
    *,
    require_podway_assets: bool = False,
) -> Path:
    if not path.is_absolute():
        raise DeployCompatError(f"{label} must be an absolute path: {path}")
    if path.is_symlink():
        raise DeployCompatError(f"{label} must not be a symlink: {path}")
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise DeployCompatError(f"{label} is missing or unreadable: {path}") from error
    if resolved != path:
        raise DeployCompatError(
            f"{label} and its path components must be physical (got {path}, resolved {resolved})"
        )
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise DeployCompatError(
            f"{label} must be a regular executable file: {resolved}"
        )
    if require_podway_assets:
        assets_dir = resolved.parent.parent / "share" / "podway"
        if assets_dir.is_symlink():
            raise DeployCompatError(
                f"{label} adjacent share/podway must not be a symlink: {assets_dir}"
            )
        try:
            assets_resolved = assets_dir.resolve(strict=True)
        except OSError as error:
            raise DeployCompatError(
                f"{label} is missing adjacent share/podway assets at {assets_dir}"
            ) from error
        if assets_resolved != assets_dir or not assets_resolved.is_dir():
            raise DeployCompatError(
                f"{label} adjacent share/podway must be a physical directory: {assets_dir}"
            )
    return resolved


def resolve_tool_binary(
    env_var: str,
    tool_name: str,
    *,
    env: dict[str, str] | None = None,
) -> Path | None:
    """Validate an explicitly configured physical binary; never auto-discover host tools."""
    active_env = os.environ if env is None else env
    require_assets = tool_name == "podway"
    explicit = active_env.get(env_var, "").strip()
    if not explicit:
        return None
    return _validate_physical_executable(
        Path(explicit), env_var, require_podway_assets=require_assets
    )


def resolve_explicit_binaries(
    *,
    env: dict[str, str] | None = None,
) -> dict[str, Path]:
    """Return validated binaries only for TOOL_SPECS env vars explicitly supplied."""
    resolved: dict[str, Path] = {}
    for env_var, tool_name, _ in TOOL_SPECS:
        binary = resolve_tool_binary(env_var, tool_name, env=env)
        if binary is not None:
            resolved[env_var] = binary
    return resolved


def is_excluded_relative_path(rel: Path) -> bool:
    parts = rel.parts
    if not parts:
        return True
    if parts[0] in EXCLUDED_TOP_DIRS:
        return True
    if any(part == "__pycache__" for part in parts):
        return True
    return len(parts) >= 2 and parts[0] == ".gaori" and parts[1] in {"runs", "stats"}


def normalize_git_config(config_path: Path) -> None:
    """Restrict snapshot .git/config strictly to the allowed [core] 7-key set."""
    if config_path.is_symlink() or not config_path.is_file():
        raise DeployCompatError(
            f"snapshot .git/config must be a regular file: {config_path}"
        )
    if config_path.stat().st_nlink != 1:
        raise DeployCompatError(
            f"snapshot .git/config must not be hard-linked: {config_path}"
        )
    core_values: dict[str, str] = {}
    in_core = False
    for raw_line in config_path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            in_core = stripped.lower() == "[core]"
            continue
        if not in_core:
            continue
        match = re.fullmatch(r"([A-Za-z]+)\s*=\s*([A-Za-z0-9]+)", stripped)
        if match is None:
            continue
        key, value = match.group(1).lower(), match.group(2).lower()
        allowed = ALLOWED_CORE_SETTINGS.get(key)
        if allowed is not None and value in allowed:
            core_values[key] = value
    for req_key, req_value in REQUIRED_CORE_DEFAULTS.items():
        core_values.setdefault(req_key, req_value)
    lines = ["[core]"]
    for key in sorted(core_values):
        lines.append(f"\t{key} = {core_values[key]}")
    config_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _clean_git_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base_env is None else base_env)
    for key in (
        "GIT_AUTHOR_NAME",
        "GIT_AUTHOR_EMAIL",
        "GIT_COMMITTER_NAME",
        "GIT_COMMITTER_EMAIL",
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
    ):
        env.pop(key, None)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_SYSTEM"] = os.devnull
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_ALLOW_PROTOCOL"] = "file"
    return env


@contextlib.contextmanager
def _temporary_clean_git_env() -> Iterator[None]:
    """Sanitize process Git env vars while calling helpers that inherit os.environ."""
    previous = dict(os.environ)
    clean = _clean_git_env(previous)
    os.environ.clear()
    os.environ.update(clean)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(previous)


def _create_snapshot_dir() -> Path:
    temp_root = Path("/tmp").resolve()
    return Path(
        tempfile.mkdtemp(
            prefix=f"aquarium-deploy-podway-{os.getuid()}-",
            dir=temp_root,
        )
    ).resolve()


def _create_staging_dir() -> Path:
    temp_root = Path("/tmp").resolve()
    return Path(
        tempfile.mkdtemp(
            prefix=f"aquarium-deploy-stage-{os.getuid()}-",
            dir=temp_root,
        )
    ).resolve()


def _load_candidate_artifact(snapshot: Path):
    artifact_module = snapshot / "tests" / "vm" / "candidate_artifact.py"
    if not artifact_module.is_file():
        raise DeployCompatError(
            f"snapshot is missing candidate_artifact.py: {artifact_module}"
        )
    spec = importlib.util.spec_from_file_location(
        "aquarium_deploy_candidate_artifact", artifact_module
    )
    if spec is None or spec.loader is None:
        raise DeployCompatError(
            f"unable to load candidate_artifact.py: {artifact_module}"
        )
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def verify_snapshot_deployment(
    snapshot: Path,
    staging_dir: Path,
    python_bin: Path,
) -> dict[str, object]:
    """Verify reproducible four-host packaging, manifest resolution, and payload digests."""
    plugin_dir = snapshot / "plugins" / "aquarium"
    if not plugin_dir.is_dir():
        raise DeployCompatError(f"snapshot is missing plugins/aquarium: {plugin_dir}")
    builder = _load_candidate_artifact(snapshot)
    git_env = _clean_git_env()
    rev_proc = subprocess.run(
        ["git", "-C", str(snapshot), "rev-parse", "HEAD"],
        env=git_env,
        capture_output=True,
        text=True,
        check=False,
    )
    if rev_proc.returncode != 0:
        raise DeployCompatError(
            f"failed to resolve snapshot HEAD: {rev_proc.stderr.strip()}"
        )
    sha = rev_proc.stdout.strip()
    hosts_summary: dict[str, dict[str, Any]] = {}
    for host in builder.SUPPORTED_HOSTS:
        out1 = staging_dir / f"build1-{host}"
        out2 = staging_dir / f"build2-{host}"
        out1.mkdir(parents=True, exist_ok=True)
        out2.mkdir(parents=True, exist_ok=True)
        with _temporary_clean_git_env():
            receipt1 = builder.build_host(snapshot, sha, out1, host)
            receipt2 = builder.build_host(snapshot, sha, out2, host)
            for field in ("sha256", "payload_tree_sha256", "skill_tree_sha256"):
                if receipt1[field] != receipt2[field]:
                    raise DeployCompatError(
                        f"non-deterministic {host} staging {field}: "
                        f"{receipt1[field]} != {receipt2[field]}"
                    )
            digest = builder.compute_payload_digest(
                snapshot, source="committed", rev=sha, host=host
            )
        for field in ("payload_tree_sha256", "skill_tree_sha256"):
            if digest[field] != receipt1[field]:
                raise DeployCompatError(
                    f"{host} payload digest mismatch for {field}: "
                    f"{digest[field]} != {receipt1[field]}"
                )
        staged_artifact = out1 / receipt1["artifact_path"]
        staged_plugin_root = (
            staged_artifact
            if host == "agy"
            else staged_artifact / "plugins" / "aquarium"
        )
        manifest_script = (
            staged_plugin_root / "tools" / "aquarium-status" / "plugin_manifest.py"
        )
        proc = subprocess.run(
            [str(python_bin), "-B", str(manifest_script), str(staged_plugin_root)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise DeployCompatError(
                f"{host} plugin_manifest.py failed: {proc.stderr.strip() or proc.stdout.strip()}"
            )
        manifest_payload = json.loads(proc.stdout)
        if not isinstance(manifest_payload, dict):
            raise DeployCompatError(
                f"{host} plugin_manifest.py must emit a JSON object: {manifest_payload!r}"
            )
        expected_version = receipt1["development_version"].removeprefix("v")
        if (
            manifest_payload.get("name") != "aquarium"
            or manifest_payload.get("version") != expected_version
        ):
            raise DeployCompatError(
                f"{host} manifest identity mismatch: got {manifest_payload}, "
                f"expected name='aquarium' version={expected_version!r}"
            )
        for entry in staged_artifact.rglob("*"):
            if entry.name in EXCLUDED_STAGED_NAMES or (
                entry.name == "release" and entry.is_dir()
            ):
                raise DeployCompatError(
                    f"{host} staged artifact leaked excluded path: {entry}"
                )
        hosts_summary[host] = {
            "development_version": receipt1["development_version"],
            "sha256": receipt1["sha256"],
            "payload_tree_sha256": receipt1["payload_tree_sha256"],
            "skill_tree_sha256": receipt1["skill_tree_sha256"],
        }
    return {"git_sha": sha, "hosts": hosts_summary}


def materialize_snapshot(
    source_repo: Path,
    *,
    snapshot: Path | None = None,
) -> Path:
    """Copy live candidate files into an isolated physical /private/tmp Git repo."""
    owns_snapshot = snapshot is None
    target = _create_snapshot_dir() if snapshot is None else snapshot
    try:
        return _populate_snapshot(source_repo, target)
    except BaseException:
        if owns_snapshot:
            print(f"preserved deploy snapshot: {target}", file=sys.stderr)
        raise


def _populate_snapshot(source_repo: Path, snapshot: Path) -> Path:
    listing = subprocess.run(
        [
            "git",
            "-C",
            str(source_repo),
            "ls-files",
            "--cached",
            "--others",
            "--exclude-standard",
            "-z",
        ],
        env=_clean_git_env(),
        capture_output=True,
        check=False,
    )
    if listing.returncode != 0:
        raise DeployCompatError(
            f"failed to list repository files: {listing.stderr.decode('utf-8', errors='replace').strip()}"
        )
    for raw_entry in listing.stdout.split(b"\0"):
        if not raw_entry:
            continue
        rel = Path(os.fsdecode(raw_entry))
        if rel.is_absolute() or ".." in rel.parts or is_excluded_relative_path(rel):
            continue
        src = source_repo / rel
        if src.is_symlink() or not src.is_file():
            continue
        dst = snapshot / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    git_env = _clean_git_env()

    def run_git(*args: str) -> None:
        proc = subprocess.run(
            ["git", "-C", str(snapshot), *args],
            env=git_env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise DeployCompatError(
                f"snapshot git {' '.join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}"
            )

    run_git("-c", "init.defaultBranch=main", "init", "-q")
    normalize_git_config(snapshot / ".git" / "config")
    hooks_dir = snapshot / ".git" / "hooks"
    if hooks_dir.is_dir():
        for entry in hooks_dir.iterdir():
            if not entry.name.endswith(".sample") and entry.is_file():
                entry.unlink()
    run_git("add", "-A")
    run_git(
        "-c",
        "user.name=Deploy Compatibility Snapshot",
        "-c",
        "user.email=deploy-compat@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "core.hooksPath=/dev/null",
        "commit",
        "-qm",
        "snapshot",
    )
    for attempt in range(1, 10):
        sha_proc = subprocess.run(
            ["git", "-C", str(snapshot), "rev-parse", "HEAD"],
            env=git_env,
            capture_output=True,
            text=True,
            check=False,
        )
        if sha_proc.returncode != 0:
            raise DeployCompatError(
                f"snapshot git rev-parse HEAD failed: {sha_proc.stderr.strip()}"
            )
        sha = sha_proc.stdout.strip()
        if not (sha[:12].isdigit() and sha.startswith("0")):
            break
        amend_env = dict(git_env)
        amend_env["GIT_COMMITTER_DATE"] = f"2026-12-03T00:00:{attempt:02d}Z"
        amend_proc = subprocess.run(
            [
                "git",
                "-C",
                str(snapshot),
                "-c",
                "user.name=Deploy Compatibility Snapshot",
                "-c",
                "user.email=deploy-compat@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
                "commit",
                "--amend",
                "-qm",
                "snapshot",
            ],
            env=amend_env,
            capture_output=True,
            text=True,
            check=False,
        )
        if amend_proc.returncode != 0:
            raise DeployCompatError(
                f"snapshot git commit --amend failed: "
                f"{amend_proc.stderr.strip() or amend_proc.stdout.strip()}"
            )
    else:
        raise DeployCompatError("unable to avoid leading-zero numeric snapshot SHA")
    return snapshot


def cleanup_snapshot(snapshot: Path) -> None:
    """Restore user write bits on read-only fixtures and delete the snapshot."""
    if not snapshot.exists():
        return
    for root, dirs, files in os.walk(snapshot, followlinks=False):
        root_path = Path(root)
        try:
            current = root_path.stat().st_mode
            root_path.chmod(current | stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
        except OSError:
            pass
        for name in (*dirs, *files):
            entry = root_path / name
            if entry.is_symlink():
                continue
            try:
                mode = entry.stat().st_mode
                extra = (
                    (stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
                    if entry.is_dir()
                    else (stat.S_IWUSR | stat.S_IRUSR)
                )
                entry.chmod(mode | extra)
            except OSError:
                pass
    shutil.rmtree(snapshot)


def _select_python(live_repo: Path) -> Path:
    venv_python = live_repo / ".venv" / "bin" / "python"
    if venv_python.is_file() and os.access(venv_python, os.X_OK):
        return venv_python
    return Path(sys.executable)


def run_deploy_compat(
    live_repo: Path = ROOT,
    *,
    env: dict[str, str] | None = None,
    verify_packaging: bool = True,
) -> int:
    try:
        explicit_binaries = resolve_explicit_binaries(env=env)
    except DeployCompatError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    python_bin = _select_python(live_repo)
    snapshot: Path | None = None
    staging_dir: Path | None = None
    passed = False
    try:
        snapshot = _create_snapshot_dir()
        materialize_snapshot(live_repo, snapshot=snapshot)
        deploy_summary: dict[str, object] | None = None
        if verify_packaging:
            staging_dir = _create_staging_dir()
            deploy_summary = verify_snapshot_deployment(
                snapshot, staging_dir, python_bin
            )
            git_sha = str(deploy_summary["git_sha"])
        else:
            rev_proc = subprocess.run(
                ["git", "-C", str(snapshot), "rev-parse", "HEAD"],
                env=_clean_git_env(),
                capture_output=True,
                text=True,
                check=False,
            )
            if rev_proc.returncode != 0:
                raise DeployCompatError(
                    f"failed to resolve snapshot HEAD: {rev_proc.stderr.strip()}"
                )
            git_sha = rev_proc.stdout.strip()

        base_env = dict(os.environ if env is None else env)
        explicit_passed: list[str] = []
        for env_var, _, script_name in TOOL_SPECS:
            if env_var not in explicit_binaries:
                continue
            child_env = dict(base_env)
            child_env[env_var] = str(explicit_binaries[env_var])
            proc = subprocess.run(
                [str(python_bin), "-B", str(snapshot / "tests" / script_name)],
                cwd=str(snapshot),
                env=child_env,
                check=False,
            )
            if proc.returncode != 0:
                print(
                    f"error: {script_name} exited with {proc.returncode}",
                    file=sys.stderr,
                )
                return proc.returncode
            explicit_passed.append(script_name)
        print(
            json.dumps(
                {
                    "git_sha": git_sha,
                    "deploy_packaging": "passed" if verify_packaging else "skipped",
                    "explicit_compat_passed": explicit_passed,
                }
            )
        )
        passed = True
        return 0
    except (
        DeployCompatError,
        OSError,
        ValueError,
        subprocess.SubprocessError,
    ) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        if passed:
            try:
                if staging_dir is not None:
                    cleanup_snapshot(staging_dir)
            finally:
                if snapshot is not None:
                    cleanup_snapshot(snapshot)
        else:
            if snapshot is not None:
                print(f"preserved deploy snapshot: {snapshot}", file=sys.stderr)
            if staging_dir is not None:
                print(f"preserved deploy staging: {staging_dir}", file=sys.stderr)


def main() -> int:
    return run_deploy_compat(ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
