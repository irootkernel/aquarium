"""Fail-closed native host CLI validation for the release verification tier."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = ROOT / "plugins" / "aquarium"
REQUIRED_CLIS = ("agy", "claude", "zcode")
EXPECTED_CLAUDE_AGENT_NAMES = [
    "aquarium:evaluator",
    "aquarium:operator",
    "aquarium:subagent-reviewer",
    "aquarium:support-operator",
]


class ReleaseNativeCliError(RuntimeError):
    """Raised when required native CLIs are missing or validation fails."""


def _load_candidate_artifact():
    spec = importlib.util.spec_from_file_location(
        "aquarium_release_candidate_artifact", ROOT / "tests/vm/candidate_artifact.py"
    )
    if spec is None or spec.loader is None:
        raise ReleaseNativeCliError("unable to load tests/vm/candidate_artifact.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _ignore_untracked_runtime(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in {"__pycache__", ".omc", ".pytest_cache"}}


def _build_disposable_package_repo(work_root: Path) -> tuple[Path, str]:
    repo = work_root / "package-repo"
    repo.mkdir()
    git_env = dict(os.environ)
    for key in (
        "GIT_AUTHOR_NAME",
        "GIT_AUTHOR_EMAIL",
        "GIT_COMMITTER_NAME",
        "GIT_COMMITTER_EMAIL",
    ):
        git_env.pop(key, None)
    git_env["GIT_CONFIG_NOSYSTEM"] = "1"
    git_env["GIT_CONFIG_GLOBAL"] = os.devnull
    git_env["GIT_CONFIG_SYSTEM"] = os.devnull
    git_env["GIT_AUTHOR_DATE"] = "2026-12-03T00:00:00Z"
    git_env["GIT_COMMITTER_DATE"] = "2026-12-03T00:00:00Z"

    def git(*args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            env=git_env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise ReleaseNativeCliError(
                f"package snapshot git {' '.join(args)} failed: {proc.stderr.strip()}"
            )
        return proc.stdout.strip()

    git("-c", "init.defaultBranch=main", "init", "-q")
    shutil.copytree(ROOT / ".agents" / "plugins", repo / ".agents" / "plugins")
    shutil.copytree(ROOT / ".claude-plugin", repo / ".claude-plugin")
    shutil.copytree(
        PLUGIN_ROOT,
        repo / "plugins" / "aquarium",
        ignore=_ignore_untracked_runtime,
    )
    git("add", ".")
    git(
        "-c",
        "user.name=Packaging Fixture",
        "-c",
        "user.email=packaging@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "core.hooksPath=/dev/null",
        "commit",
        "-qm",
        "package snapshot",
    )
    sha = git("rev-parse", "HEAD")
    # Ensure semver prerelease identifier is never an invalid leading-zero numeric token.
    if sha[:12].isdigit() and sha.startswith("0"):
        git_env["GIT_COMMITTER_DATE"] = "2026-12-03T00:00:01Z"
        git(
            "-c",
            "user.name=Packaging Fixture",
            "-c",
            "user.email=packaging@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "--amend",
            "-qm",
            "package snapshot",
        )
        sha = git("rev-parse", "HEAD")
    return repo, sha


def _run_cli(
    argv: list[str],
    *,
    env: dict[str, str] | None = None,
) -> dict:
    proc = subprocess.run(
        argv,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    if proc.returncode != 0:
        raise ReleaseNativeCliError(
            f"{' '.join(argv)} failed (exit {proc.returncode}): {proc.stderr}{proc.stdout}"
        )
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as error:
        raise ReleaseNativeCliError(
            f"{' '.join(argv)} returned invalid JSON: {proc.stdout}"
        ) from error
    if not isinstance(payload, dict):
        raise ReleaseNativeCliError(
            f"{' '.join(argv)} did not return a JSON object: {proc.stdout}"
        )
    return payload


def _validate_agy(agy_bin: str, target: Path) -> None:
    report = _run_cli(
        [agy_bin, "plugin", "validate", "--strict", "--json", str(target)]
    )
    if report.get("findings") != []:
        raise ReleaseNativeCliError(f"agy validate findings for {target}: {report}")
    components = report.get("components")
    if (
        not isinstance(components, dict)
        or components.get("skills") != 34
        or components.get("hooks") != 1
        or components.get("rules") != 1
    ):
        raise ReleaseNativeCliError(
            f"agy validate components mismatch for {target}: {components}"
        )


def _validate_claude(
    claude_bin: str,
    plugin_target: Path,
    marketplace_target: Path,
    *,
    require_marketplace_advice_empty: bool,
) -> None:
    for target in (marketplace_target, plugin_target):
        report = _run_cli(
            [claude_bin, "plugin", "validate", "--strict", "--json", str(target)]
        )
        manifest = report.get("manifest")
        if (
            report.get("success") is not True
            or not isinstance(manifest, dict)
            or manifest.get("errors") != []
            or manifest.get("warnings") != []
        ):
            raise ReleaseNativeCliError(
                f"claude validate failed for {target}: {report}"
            )
        if (target == plugin_target or require_marketplace_advice_empty) and report.get(
            "advice"
        ) != []:
            raise ReleaseNativeCliError(
                f"claude validate advice non-empty for {target}: {report}"
            )
        if target == plugin_target:
            provides = report.get("provides")
            agents = provides.get("agents") if isinstance(provides, dict) else None
            if not isinstance(agents, list) or sorted(agents) != (
                EXPECTED_CLAUDE_AGENT_NAMES
            ):
                raise ReleaseNativeCliError(
                    f"claude provides.agents mismatch for {target}: {agents}"
                )

    dir_report = _run_cli(
        [
            claude_bin,
            "plugin",
            "validate",
            "--profile",
            "directory",
            "--strict",
            "--json",
            str(plugin_target),
        ]
    )
    directory = dir_report.get("directory")
    if (
        dir_report.get("success") is not True
        or not isinstance(directory, dict)
        or directory.get("findings") != []
    ):
        raise ReleaseNativeCliError(
            f"claude directory validate failed for {plugin_target}: {dir_report}"
        )


def _validate_zcode(
    zcode_bin: str,
    plugin_target: Path,
    marketplace_manifest: Path,
    storage_dir: Path,
) -> None:
    env = dict(os.environ)
    env["ZCODE_STORAGE_DIR"] = str(storage_dir)
    for target in (plugin_target, marketplace_manifest):
        report = _run_cli(
            [zcode_bin, "plugins", "validate", "--json", str(target)],
            env=env,
        )
        if report.get("ok") is not True or report.get("diagnostics") != []:
            raise ReleaseNativeCliError(f"zcode validate failed for {target}: {report}")


def _cleanup_dir(path: Path) -> None:
    if not path.exists():
        return
    for root, dirs, files in os.walk(path, followlinks=False):
        root_path = Path(root)
        try:
            root_path.chmod(root_path.stat().st_mode | stat.S_IWUSR | stat.S_IXUSR)
        except OSError:
            pass
        for name in (*dirs, *files):
            entry = root_path / name
            if entry.is_symlink():
                continue
            try:
                mode = entry.stat().st_mode
                entry.chmod(mode | stat.S_IWUSR | stat.S_IRUSR)
            except OSError:
                pass
    shutil.rmtree(path)


def verify_release_native_clis() -> int:
    resolved_bins: dict[str, str] = {}
    missing: list[str] = []
    for name in REQUIRED_CLIS:
        found = shutil.which(name)
        if found is None:
            missing.append(name)
        else:
            resolved_bins[name] = found
    if missing:
        print(
            f"error: required release native CLI(s) missing on PATH: {', '.join(missing)}",
            file=sys.stderr,
        )
        return 1

    work_root = Path(
        tempfile.mkdtemp(
            prefix=f"aquarium-release-native-{os.getuid()}-",
            dir=Path("/tmp").resolve(),
        )
    ).resolve()
    passed = False
    try:
        builder = _load_candidate_artifact()
        repo, sha = _build_disposable_package_repo(work_root)
        staged_roots: dict[str, Path] = {}
        for host in builder.SUPPORTED_HOSTS:
            out_dir = work_root / f"staged-{host}"
            out_dir.mkdir()
            receipt = builder.build_host(repo, sha, out_dir, host)
            staged_roots[host] = out_dir / receipt["artifact_path"]

        _validate_agy(resolved_bins["agy"], staged_roots["agy"])
        _validate_claude(
            resolved_bins["claude"],
            staged_roots["claude"] / "plugins" / "aquarium",
            staged_roots["claude"],
            require_marketplace_advice_empty=True,
        )
        _validate_zcode(
            resolved_bins["zcode"],
            staged_roots["zcode"] / "plugins" / "aquarium",
            staged_roots["zcode"] / ".claude-plugin" / "marketplace.json",
            work_root / "zcode-storage-staged",
        )

        # Unified source root validation across all three host CLIs.
        _validate_agy(resolved_bins["agy"], PLUGIN_ROOT)
        _validate_claude(
            resolved_bins["claude"],
            PLUGIN_ROOT,
            ROOT,
            require_marketplace_advice_empty=False,
        )
        _validate_zcode(
            resolved_bins["zcode"],
            PLUGIN_ROOT,
            ROOT / ".claude-plugin" / "marketplace.json",
            work_root / "zcode-storage-source",
        )
        passed = True
        print("PASS release native host CLI validation (staged + source root)")
        return 0
    except (ReleaseNativeCliError, OSError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        if passed:
            _cleanup_dir(work_root)
        else:
            print(f"preserved release validation dir: {work_root}", file=sys.stderr)


def main() -> int:
    return verify_release_native_clis()


if __name__ == "__main__":
    raise SystemExit(main())
