"""Check the selected test environment against declared minimum versions."""

from __future__ import annotations

import importlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11 fallback
    tomllib = None

try:
    from packaging.version import InvalidVersion, Version
except ImportError:
    print("packaging is unavailable; prepare the test environment", file=sys.stderr)
    raise SystemExit(2)

REQUIRED_MODULES = ("pytest", "yaml", "jsonschema", "execnet", "xdist")
MISE_QUERY_TIMEOUT_SECONDS = 30.0


def normalize_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def read_minimums(path: Path) -> dict[str, Version]:
    minimums = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.split("#", 1)[0].strip()
        if not value:
            continue
        match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*>=\s*(\S+)", value)
        if match is None:
            raise ValueError(f"expected a minimum requirement: {value}")
        name, min_version = match.groups()
        key = normalize_name(name)
        if key in minimums:
            raise ValueError(f"duplicate requirement: {name}")
        minimums[key] = Version(min_version)
    return minimums


def dependency_errors(
    minimums: dict[str, Version], installed: dict[str, str]
) -> list[str]:
    errors = []
    for name, minimum in minimums.items():
        # Ruff may be a standalone executable, independent of Python metadata.
        if name == "ruff":
            continue
        observed = installed.get(name)
        if observed is None:
            errors.append(f"missing distribution: {name}")
        elif Version(observed) < minimum:
            errors.append(f"{name} {observed} is below minimum {minimum}")
    return errors


def ruff_error(output: str, returncode: int, minimum: Version) -> str | None:
    match = re.fullmatch(r"ruff\s+(\S+)", output.strip())
    if returncode != 0 or match is None:
        return f"Ruff version could not be read: {output.strip()}"
    observed = Version(match.group(1))
    if observed < minimum:
        return f"Ruff {observed} is below minimum {minimum}"
    return None


def module_errors(modules: tuple[str, ...] = REQUIRED_MODULES) -> list[str]:
    errors: list[str] = []
    for module in modules:
        try:
            importlib.import_module(module)
        except Exception as error:  # noqa: BLE001
            errors.append(f"unimportable module {module}: {type(error).__name__}")
    return errors


def read_mise_python_pin(path: Path) -> str:
    if tomllib is None:
        raise ValueError("tomllib is unavailable; Python 3.11 or newer is required")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    tools = data.get("tools")
    pin = tools.get("python") if isinstance(tools, dict) else None
    if not isinstance(pin, str) or not pin.strip():
        raise ValueError("mise.toml must declare tools.python as a non-empty string")
    return pin.strip()


def read_pyvenv_home(venv_dir: Path) -> Path | None:
    cfg = venv_dir / "pyvenv.cfg"
    if not cfg.is_file():
        return None
    for line in cfg.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == "home" and value.strip():
            return Path(value.strip())
    return None


def selected_mise_python_install_path(repo_root: Path, expected_version: str) -> Path:
    mise_bin = shutil.which("mise")
    if not mise_bin:
        raise ValueError("mise is unavailable")
    env = os.environ.copy()
    env.update(MISE_AUTO_INSTALL="0", MISE_EXEC_AUTO_INSTALL="0")
    result = subprocess.run(
        [mise_bin, "ls", "--current", "--json"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=MISE_QUERY_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise ValueError("mise ls --current --json failed")
    payload = json.loads(result.stdout)
    entries = payload.get("python") if isinstance(payload, dict) else None
    if not isinstance(entries, list):
        raise TypeError("mise ls --current --json did not report python entries")
    for entry in entries:
        if (
            isinstance(entry, dict)
            and entry.get("installed") is True
            and entry.get("version") == expected_version
            and isinstance(entry.get("install_path"), str)
            and entry["install_path"].strip()
        ):
            return Path(entry["install_path"]).resolve()
    raise ValueError(
        f"mise has no installed Python {expected_version} for this repository"
    )


def interpreter_errors(
    repo_root: Path,
    *,
    executable: Path,
    base_prefix: Path,
    python_version: str,
    expected_version: str,
    mise_install_path: Path | None,
) -> list[str]:
    errors: list[str] = []
    venv_dir = repo_root / ".venv"
    if not venv_dir.is_dir():
        return [
            f"repository .venv is missing; create .venv with mise Python {expected_version}"
        ]
    venv_root = venv_dir.resolve()
    exec_path = executable.parent.resolve() / executable.name
    if not exec_path.is_relative_to(venv_root):
        errors.append(
            f"interpreter {executable} must run from repository .venv ({venv_root})"
        )
    if python_version != expected_version:
        errors.append(
            f"Python {python_version} does not match mise.toml pin {expected_version}"
        )
    if mise_install_path is None:
        errors.append("mise Python install_path could not be verified")
    else:
        resolved_mise = mise_install_path.resolve()
        resolved_base = base_prefix.resolve()
        if not resolved_base.is_relative_to(resolved_mise):
            errors.append(
                f".venv base Python {resolved_base} does not match mise install_path {resolved_mise}"
            )
        pyvenv_home = read_pyvenv_home(venv_root)
        if pyvenv_home is None:
            errors.append(
                f".venv/pyvenv.cfg is missing home entry for mise install_path {resolved_mise}"
            )
        elif not pyvenv_home.resolve().is_relative_to(resolved_mise):
            errors.append(
                f".venv pyvenv.cfg home {pyvenv_home.resolve()} does not match mise install_path {resolved_mise}"
            )
    return errors


def main() -> int:
    try:
        repo_root = Path.cwd()
        minimums = read_minimums(repo_root / "requirements.txt")
        installed = {}
        for name in minimums:
            if name == "ruff":
                continue
            try:
                installed[name] = version(name)
            except PackageNotFoundError:
                pass
        errors = dependency_errors(minimums, installed)
        if sys.version_info < (3, 11):  # noqa: UP036
            errors.append("Python 3.11 or newer is required")
        errors.extend(module_errors(REQUIRED_MODULES))
        expected_version = read_mise_python_pin(repo_root / "mise.toml")
        mise_install_path: Path | None = None
        try:
            mise_install_path = selected_mise_python_install_path(
                repo_root, expected_version
            )
        except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as error:
            errors.append(str(error))
        errors.extend(
            interpreter_errors(
                repo_root,
                executable=Path(sys.executable),
                base_prefix=Path(sys.base_prefix),
                python_version=platform.python_version(),
                expected_version=expected_version,
                mise_install_path=mise_install_path,
            )
        )
        ruff = subprocess.run(
            [sys.argv[1], "--version"], capture_output=True, text=True, check=False
        )
        failure = ruff_error(
            ruff.stdout or ruff.stderr, ruff.returncode, minimums["ruff"]
        )
        if failure:
            errors.append(failure)
    except (OSError, ValueError, InvalidVersion) as error:
        errors = [str(error)]
    if errors:
        print("; ".join(errors), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
