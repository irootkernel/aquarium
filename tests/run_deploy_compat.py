"""Run Podway, Gaori, and Sanho compatibility gates on a disposable snapshot."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_TOP_DIRS = frozenset(
    {".git", ".podway", ".mulgae", ".venv", "release", "__pycache__"}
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
        if not assets_dir.is_dir():
            raise DeployCompatError(
                f"{label} is missing adjacent share/podway assets at {assets_dir}"
            )
    return resolved


def resolve_tool_binary(
    env_var: str,
    tool_name: str,
    *,
    env: dict[str, str] | None = None,
    home: Path | None = None,
) -> Path:
    """Resolve an official physical non-symlink binary for one compatibility tool."""
    active_env = os.environ if env is None else env
    require_assets = tool_name == "podway"
    explicit = active_env.get(env_var, "").strip()
    if explicit:
        return _validate_physical_executable(
            Path(explicit), env_var, require_podway_assets=require_assets
        )

    candidates: list[Path] = []
    found_on_path = shutil.which(tool_name, path=active_env.get("PATH"))
    if found_on_path:
        candidates.append(Path(found_on_path))
    base_home = Path.home() if home is None else home
    candidates.append(base_home / "go" / "bin" / tool_name)
    candidates.append(base_home / ".local" / "bin" / tool_name)

    seen: set[Path] = set()
    errors: list[str] = []
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        if not os.path.lexists(candidate):
            continue
        try:
            return _validate_physical_executable(
                candidate, env_var, require_podway_assets=require_assets
            )
        except DeployCompatError as error:
            errors.append(str(error))
    detail = f" ({'; '.join(errors)})" if errors else ""
    raise DeployCompatError(
        f"{env_var} could not locate a valid physical executable for {tool_name}{detail}"
    )


def resolve_all_binaries(
    *,
    env: dict[str, str] | None = None,
    home: Path | None = None,
) -> dict[str, Path]:
    return {
        env_var: resolve_tool_binary(env_var, tool_name, env=env, home=home)
        for env_var, tool_name, _ in TOOL_SPECS
    }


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


def _create_snapshot_dir() -> Path:
    temp_root = Path("/tmp").resolve()
    return Path(
        tempfile.mkdtemp(
            prefix=f"aquarium-deploy-podway-{os.getuid()}-",
            dir=temp_root,
        )
    ).resolve()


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
    home: Path | None = None,
) -> int:
    try:
        binaries = resolve_all_binaries(env=env, home=home)
    except DeployCompatError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    python_bin = _select_python(live_repo)
    snapshot: Path | None = None
    passed = False
    try:
        snapshot = _create_snapshot_dir()
        materialize_snapshot(live_repo, snapshot=snapshot)
        base_env = dict(os.environ if env is None else env)
        for env_var, _, script_name in TOOL_SPECS:
            child_env = dict(base_env)
            child_env[env_var] = str(binaries[env_var])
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
        passed = True
        return 0
    except (DeployCompatError, OSError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        if snapshot is not None:
            if passed:
                cleanup_snapshot(snapshot)
            else:
                print(f"preserved deploy snapshot: {snapshot}", file=sys.stderr)


def main() -> int:
    return run_deploy_compat(ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
