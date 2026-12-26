#!/usr/bin/env python3
"""Read-only probe for optional CodeGraph CLI, MCP config, markers, and index.

Runnable directly with ``python3 -I -S -B <plugin-root>/shared/probe_codegraph.py``.
``RETAINED`` across Wave 4B alongside ``probe_herdr_core.py``.
Never runs ``codegraph install``, ``init``, ``index``, or ``sync``, always forces
``DO_NOT_TRACK=1`` and ``CODEGRAPH_TELEMETRY=0`` on every subprocess, rejects
symlinks via ``os.lstat()``, and never emits raw stderr, exceptions, or secrets.
"""

from __future__ import annotations

import argparse
import errno
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    tomllib = None  # type: ignore[assignment]

SCHEMA = "aquarium.codegraph-probe/v1"
DEFAULT_TIMEOUT = 5.0
MAX_TIMEOUT = 30.0
SUPPORTED_HOSTS: tuple[str, ...] = ("agy", "claude", "codex", "zcode")
EXPECTED_MCP_ARGS: tuple[str, ...] = ("serve", "--mcp", "--no-telemetry")
INSTALL_MARKER = "<!-- CODEGRAPH_START -->"
INSTALL_MARKER_FILES: tuple[str, ...] = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
MAX_CONFIG_BYTES = 2_097_152
MAX_MARKER_BYTES = 1_048_576
MAX_TRACKED_FILES = 100

_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_SEMVER_RE = re.compile(
    r"v?\d+\.\d+\.\d+"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
_VERSION_LINE_RE = re.compile(
    r"\s*(?:codegraph(?:\s+version)?\s+)?("
    r"v?\d+\.\d+\.\d+"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r")\s*",
    re.IGNORECASE,
)


class _ArgParseError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class _SilentArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that never echoes raw CLI values to stderr."""

    def error(self, message: str) -> Any:  # type: ignore[override]
        raise _ArgParseError("invalid_arguments")


def probe_env(base_env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Copy environment and disable CodeGraph telemetry on every subprocess."""
    env = dict(os.environ if base_env is None else base_env)
    env["DO_NOT_TRACK"] = "1"
    env["CODEGRAPH_TELEMETRY"] = "0"
    return env


def _resolve_home(env: Mapping[str, str], home: Path | None) -> Path:
    if home is not None:
        return home
    env_home = env.get("HOME", "")
    if env_home and "\x00" not in env_home:
        return Path(env_home)
    return Path.home()


def _parse_timeout(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise _ArgParseError("invalid_timeout") from exc
    if not math.isfinite(value) or value <= 0.0 or value > MAX_TIMEOUT:
        raise _ArgParseError("invalid_timeout")
    return value


def _extract_semver(raw: str) -> str | None:
    if not isinstance(raw, str):
        return None
    plain = _ANSI_RE.sub("", raw)
    match = _VERSION_LINE_RE.fullmatch(plain)
    if not match:
        return None
    candidate = match.group(1)
    return candidate if _SEMVER_RE.fullmatch(candidate) else None


def _read_regular_file(
    path: Path, max_bytes: int, *, base_dir: Path | None = None
) -> tuple[str | None, str | None]:
    """Read a UTF-8 regular file after lexical ``os.lstat()`` checks.

    When *base_dir* is provided, every path component strictly beneath
    *base_dir* is checked with ``os.lstat()`` so symlinked subdirectories
    (such as ``~/.gemini/config -> /outside``) fail closed without walking
    above *base_dir*.
    """
    if base_dir is not None:
        try:
            rel = path.relative_to(base_dir)
        except ValueError:
            return None, "unreadable"
        current = base_dir
        parts = rel.parts
        for idx, part in enumerate(parts):
            current = current / part
            try:
                st = os.lstat(current)
            except FileNotFoundError:
                return None, "missing"
            except OSError:
                return None, "unreadable"
            if stat.S_ISLNK(st.st_mode):
                return None, "symlink_rejected"
            is_leaf = idx == len(parts) - 1
            if not is_leaf:
                if not stat.S_ISDIR(st.st_mode):
                    return None, "not_regular_file"
            else:
                if not stat.S_ISREG(st.st_mode):
                    return None, "not_regular_file"
                if st.st_size > max_bytes:
                    return None, "file_too_large"
    else:
        try:
            st = os.lstat(path)
        except FileNotFoundError:
            return None, "missing"
        except OSError:
            return None, "unreadable"

        if stat.S_ISLNK(st.st_mode):
            return None, "symlink_rejected"
        if not stat.S_ISREG(st.st_mode):
            return None, "not_regular_file"
        if st.st_size > max_bytes:
            return None, "file_too_large"

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return None, "missing"
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            return None, "symlink_rejected"
        return None, "unreadable"

    try:
        with os.fdopen(fd, "rb") as handle:
            raw = handle.read(max_bytes + 1)
    except OSError:
        return None, "unreadable"

    if len(raw) > max_bytes:
        return None, "file_too_large"
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError:
        return None, "unreadable"


def _effective_path(env: Mapping[str, str] | None) -> str | None:
    if env is None:
        return None
    return env.get("PATH")


def _resolve_executable(
    executable: str | None, env: Mapping[str, str] | None
) -> str | None:
    if executable is not None:
        return str(Path(executable).absolute())
    found = shutil.which("codegraph", path=_effective_path(env))
    if found is None:
        return None
    return str(Path(found).absolute())


def probe_cli(
    executable: str | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Probe ``codegraph version`` from a neutral ``/`` cwd with telemetry off."""
    exe_path = _resolve_executable(executable, env)
    if exe_path is None:
        return {"status": "not_installed", "version": None, "path": None}

    result: dict[str, Any] = {"version": None, "path": exe_path}
    try:
        proc = subprocess.run(
            [exe_path, "version"],
            cwd="/",
            env=probe_env(env),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {**result, "status": "timeout", "reason": "timeout"}
    except (OSError, UnicodeError):
        return {**result, "status": "execution_failed", "reason": "execution_failed"}

    if proc.returncode != 0:
        return {
            **result,
            "status": "nonzero_exit",
            "reason": "nonzero_exit",
            "exit_code": proc.returncode,
        }

    version = _extract_semver(proc.stdout)
    if version is None:
        return {
            **result,
            "status": "invalid_version_response",
            "reason": "invalid_version_response",
        }
    return {**result, "status": "observed", "version": version}


def _host_mcp_config_path(
    host: str, env: Mapping[str, str], home: Path
) -> tuple[Path, Path, str]:
    """Return ``(base_dir, config_path, config_format)`` for *host*."""
    if host == "agy":
        return home, home / ".gemini" / "config" / "mcp_config.json", "json"
    if host == "claude":
        raw = env.get("CLAUDE_CONFIG_DIR", "").strip()
        if raw:
            base = Path(raw).expanduser()
            if not base.is_absolute():
                base = Path.cwd() / base
            return base, base / ".claude.json", "json"
        return home, home / ".claude.json", "json"
    if host == "codex":
        raw = env.get("CODEX_HOME", "").strip()
        if raw:
            base = Path(raw).expanduser()
            if not base.is_absolute():
                base = Path.cwd() / base
            return base, base / "config.toml", "toml"
        return home, home / ".codex" / "config.toml", "toml"
    # zcode: avoid double /cli when ZCODE_STORAGE_DIR already ends with /cli
    raw = env.get("ZCODE_STORAGE_DIR", "").strip()
    if raw:
        base = Path(raw).expanduser()
        if not base.is_absolute():
            base = Path.cwd() / base
        cli_dir = base if base.name == "cli" else base / "cli"
        return base, cli_dir / "config.json", "json"
    return home, home / ".zcode" / "cli" / "config.json", "json"


def _evaluate_mcp_entry(entry: Any, host: str, scope: str) -> dict[str, Any]:
    if not isinstance(entry, dict):
        return {
            "status": "degraded",
            "host": host,
            "scope": scope,
            "reason": "malformed_server_entry",
            "do_not_track_env": False,
        }

    env_block = entry.get("env")
    do_not_track_env = (
        isinstance(env_block, dict) and env_block.get("DO_NOT_TRACK") == "1"
    )

    args = entry.get("args")
    if isinstance(args, list) and all(isinstance(item, str) for item in args):
        if tuple(args) == EXPECTED_MCP_ARGS:
            if do_not_track_env:
                return {
                    "status": "configured",
                    "host": host,
                    "scope": scope,
                    "do_not_track_env": True,
                }
            reason = "telemetry_not_disabled"
        else:
            reason = (
                "unexpected_mcp_args"
                if "--no-telemetry" in args
                else "telemetry_not_disabled"
            )
    else:
        reason = "telemetry_not_disabled"

    return {
        "status": "degraded",
        "host": host,
        "scope": scope,
        "reason": reason,
        "do_not_track_env": do_not_track_env,
    }


def _lookup_nested_server(
    data: dict[str, Any], keys: tuple[str, ...]
) -> tuple[bool, Any, bool]:
    """Return ``(present, value, malformed_container)``."""
    current: Any = data
    for key in keys:
        if not isinstance(current, dict):
            return False, None, True
        if key not in current:
            return False, None, False
        current = current[key]
    return True, current, False


def probe_mcp(
    host: str | None = None,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
    repo: str | Path | None = None,
) -> dict[str, Any]:
    """Inspect host MCP config read-only for ``codegraph`` without leaking secrets."""
    if host is None:
        return {"status": "not_requested", "host": None, "do_not_track_env": None}
    if host not in SUPPORTED_HOSTS:
        return {
            "status": "invalid_host",
            "host": None,
            "reason": "unsupported_host",
            "do_not_track_env": None,
        }

    effective_env = os.environ if env is None else env
    resolved_home = _resolve_home(effective_env, home)
    base_dir, config_path, config_format = _host_mcp_config_path(
        host, effective_env, resolved_home
    )
    text, read_error = _read_regular_file(
        config_path, MAX_CONFIG_BYTES, base_dir=base_dir
    )
    if read_error == "missing":
        return {"status": "not_registered", "host": host, "do_not_track_env": None}
    if read_error is not None or text is None:
        return {
            "status": "degraded",
            "host": host,
            "reason": read_error or "unreadable",
            "do_not_track_env": None,
        }

    if config_format == "toml":
        if tomllib is None:
            return {
                "status": "degraded",
                "host": host,
                "reason": "toml_parser_unavailable",
                "do_not_track_env": None,
            }
        try:
            parsed = tomllib.loads(text)
        except (ValueError, TypeError, RecursionError):
            return {
                "status": "degraded",
                "host": host,
                "reason": "malformed_config",
                "do_not_track_env": None,
            }
    else:
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError, RecursionError):
            return {
                "status": "degraded",
                "host": host,
                "reason": "malformed_config",
                "do_not_track_env": None,
            }

    if not isinstance(parsed, dict):
        return {
            "status": "degraded",
            "host": host,
            "reason": "malformed_config",
            "do_not_track_env": None,
        }

    if host == "claude":
        project_result: dict[str, Any] | None = None
        if repo is not None:
            repo_candidates = []
            raw_repo = str(repo)
            repo_candidates.append(raw_repo)
            try:
                resolved_repo = os.path.realpath(raw_repo)
            except OSError:
                resolved_repo = raw_repo
            if resolved_repo not in repo_candidates:
                repo_candidates.append(resolved_repo)
            projects = parsed.get("projects")
            if projects is not None and not isinstance(projects, dict):
                return {
                    "status": "degraded",
                    "host": host,
                    "reason": "malformed_config",
                    "do_not_track_env": None,
                }
            if isinstance(projects, dict):
                for candidate in repo_candidates:
                    if candidate in projects:
                        present, entry, malformed = _lookup_nested_server(
                            projects[candidate], ("mcpServers", "codegraph")
                        )
                        if malformed:
                            return {
                                "status": "degraded",
                                "host": host,
                                "reason": "malformed_config",
                                "do_not_track_env": None,
                            }
                        if present:
                            project_result = _evaluate_mcp_entry(entry, host, "project")
                            break
        present, entry, malformed = _lookup_nested_server(
            parsed, ("mcpServers", "codegraph")
        )
        if malformed:
            return {
                "status": "degraded",
                "host": host,
                "reason": "malformed_config",
                "do_not_track_env": None,
            }
        global_result = _evaluate_mcp_entry(entry, host, "global") if present else None
        if project_result is not None and global_result is not None:
            do_not_track_env = bool(
                project_result["do_not_track_env"] and global_result["do_not_track_env"]
            )
            if project_result["status"] == "degraded":
                return {**project_result, "do_not_track_env": do_not_track_env}
            if global_result["status"] == "degraded":
                return {**global_result, "do_not_track_env": do_not_track_env}
            return project_result
        if project_result is not None:
            return project_result
        if global_result is not None:
            return global_result
        return {"status": "not_registered", "host": host, "do_not_track_env": None}
    elif host == "agy":
        present, entry, malformed = _lookup_nested_server(
            parsed, ("mcpServers", "codegraph")
        )
    elif host == "codex":
        present, entry, malformed = _lookup_nested_server(
            parsed, ("mcp_servers", "codegraph")
        )
    else:  # zcode
        present, entry, malformed = _lookup_nested_server(
            parsed, ("mcp", "servers", "codegraph")
        )

    if malformed:
        return {
            "status": "degraded",
            "host": host,
            "reason": "malformed_config",
            "do_not_track_env": None,
        }
    if not present:
        return {"status": "not_registered", "host": host, "do_not_track_env": None}
    return _evaluate_mcp_entry(entry, host, "global")


def probe_install_markers(
    repo: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> dict[str, Any]:
    """Scan repo instruction files read-only for upstream CodeGraph markers."""
    del env, home
    if repo is None:
        return {"status": "clean", "files": []}

    repo_path = Path(repo).resolve()
    marker_files: list[str] = []
    unreadable_files: list[str] = []
    for relname in INSTALL_MARKER_FILES:
        text, read_error = _read_regular_file(
            repo_path / relname, MAX_MARKER_BYTES, base_dir=repo_path
        )
        if read_error == "missing":
            continue
        if read_error is not None or text is None:
            unreadable_files.append(relname)
            continue
        if INSTALL_MARKER in text:
            marker_files.append(relname)

    if marker_files:
        payload: dict[str, Any] = {
            "status": "degraded",
            "reason": "upstream_install_marker_detected",
            "files": marker_files,
        }
        if unreadable_files:
            payload["unreadable_files"] = unreadable_files
        return payload
    if unreadable_files:
        return {
            "status": "degraded",
            "reason": "marker_scan_failed",
            "files": [],
            "unreadable_files": unreadable_files,
        }
    return {"status": "clean", "files": []}


def _nonneg_int(value: Any) -> int | None:
    if type(value) is int and value >= 0:
        return value
    return None


def _count_or_int(value: Any) -> int | None:
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, list):
        return len(value)
    return None


def _git_check_codegraph(
    repo_path: Path, timeout: float, env: Mapping[str, str] | None
) -> tuple[bool | None, list[str], str | None]:
    run_env = probe_env(env)
    ignored: bool | None = None
    git_error: str | None = None
    try:
        ig_proc = subprocess.run(
            ["git", "check-ignore", "-v", "--no-index", ".codegraph"],
            cwd=str(repo_path),
            env=run_env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if ig_proc.returncode == 0:
            entries = [
                line.split("\t", 1)[0].split(":", 2)
                for line in ig_proc.stdout.splitlines()
                if line.strip()
            ]
            if any(
                len(parts) == 3
                and parts[0] == ".gitignore"
                and not parts[2].startswith("!")
                for parts in entries
            ):
                ignored = True
            else:
                ignored = False
                git_error = "not_root_gitignored"
        elif ig_proc.returncode == 1:
            ignored = False
        else:
            git_error = "git_check_error"
    except (subprocess.TimeoutExpired, OSError, UnicodeError):
        ignored = None
        git_error = "git_check_error"

    tracked_files: list[str] = []
    try:
        ls_proc = subprocess.run(
            ["git", "ls-files", "--", ".codegraph"],
            cwd=str(repo_path),
            env=run_env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if ls_proc.returncode == 0:
            tracked_files = [line for line in ls_proc.stdout.splitlines() if line][
                :MAX_TRACKED_FILES
            ]
        else:
            git_error = "git_check_error"
    except (subprocess.TimeoutExpired, OSError, UnicodeError):
        tracked_files = []
        git_error = "git_check_error"

    return ignored, tracked_files, git_error


def probe_repository(
    repo: str | Path,
    executable: str | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Read-only probe of ``.codegraph/``, Git ignore/track state, and status JSON."""
    repo_path = Path(repo).resolve()
    codegraph_dir = repo_path / ".codegraph"
    try:
        st = os.lstat(codegraph_dir)
    except FileNotFoundError:
        return {
            "status": "not_initialized",
            "initialized": False,
            "ignored": None,
            "tracked_files": [],
            "index": None,
        }
    except OSError:
        return {
            "status": "degraded",
            "initialized": False,
            "reason": "codegraph_dir_unreadable",
            "ignored": None,
            "tracked_files": [],
            "index": None,
        }

    if stat.S_ISLNK(st.st_mode):
        return {
            "status": "degraded",
            "initialized": False,
            "reason": "symlink_rejected",
            "ignored": None,
            "tracked_files": [],
            "index": None,
        }
    if not stat.S_ISDIR(st.st_mode):
        return {
            "status": "degraded",
            "initialized": False,
            "reason": "not_a_directory",
            "ignored": None,
            "tracked_files": [],
            "index": None,
        }

    ignored, tracked_files, git_error = _git_check_codegraph(repo_path, timeout, env)
    base: dict[str, Any] = {
        "initialized": True,
        "ignored": ignored,
        "tracked_files": tracked_files,
        "version": None,
        "pendingChanges": None,
        "rebuildInProgress": None,
        "worktreeMismatch": None,
        "index": None,
    }

    if git_error == "git_check_error":
        return {**base, "status": "degraded", "reason": "git_check_error"}

    exe_path = _resolve_executable(executable, env)
    if exe_path is None:
        if tracked_files:
            return {**base, "status": "degraded", "reason": "tracked_codegraph_files"}
        if git_error == "not_root_gitignored":
            return {**base, "status": "degraded", "reason": "not_root_gitignored"}
        if ignored is False:
            return {**base, "status": "degraded", "reason": "codegraph_not_ignored"}
        return {**base, "status": "degraded", "reason": "cli_not_installed"}

    try:
        proc = subprocess.run(
            [exe_path, "status", "--json", str(repo_path)],
            cwd=str(repo_path),
            env=probe_env(env),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {**base, "status": "degraded", "reason": "timeout"}
    except (OSError, UnicodeError):
        return {**base, "status": "degraded", "reason": "execution_failed"}

    if proc.returncode != 0:
        return {
            **base,
            "status": "degraded",
            "reason": "nonzero_exit",
            "exit_code": proc.returncode,
        }

    try:
        data = json.loads(proc.stdout)
    except (ValueError, TypeError, RecursionError):
        return {**base, "status": "degraded", "reason": "invalid_status_response"}

    if not isinstance(data, dict):
        return {**base, "status": "degraded", "reason": "invalid_status_response"}

    raw_initialized = data.get("initialized")
    if type(raw_initialized) is not bool:
        return {**base, "status": "degraded", "reason": "invalid_status_response"}
    initialized = raw_initialized
    raw_version = data.get("version")
    version = (
        raw_version
        if isinstance(raw_version, str) and _SEMVER_RE.fullmatch(raw_version)
        else None
    )

    pending_changes: dict[str, int | None] | None = None
    raw_pending = data.get("pendingChanges")
    if isinstance(raw_pending, dict):
        pending_changes = {
            "added": _count_or_int(raw_pending.get("added")),
            "modified": _count_or_int(raw_pending.get("modified")),
            "removed": _count_or_int(raw_pending.get("removed")),
        }

    rebuild_in_progress = (
        data["rebuildInProgress"]
        if isinstance(data.get("rebuildInProgress"), bool)
        else None
    )
    worktree_mismatch = (
        data["worktreeMismatch"]
        if isinstance(data.get("worktreeMismatch"), bool)
        else None
    )

    index_info: dict[str, Any] | None = None
    raw_index = data.get("index")
    if isinstance(raw_index, dict):
        built_with = raw_index.get("builtWithVersion")
        index_info = {
            "reindexRecommended": (
                raw_index["reindexRecommended"]
                if isinstance(raw_index.get("reindexRecommended"), bool)
                else None
            ),
            "filesNeedingReindex": _count_or_int(raw_index.get("filesNeedingReindex")),
            "filesWithParseErrors": _count_or_int(
                raw_index.get("filesWithParseErrors")
            ),
            "builtWithVersion": (
                built_with
                if isinstance(built_with, str) and _SEMVER_RE.fullmatch(built_with)
                else None
            ),
        }

    result: dict[str, Any] = {
        **base,
        "initialized": initialized,
        "version": version,
        "pendingChanges": pending_changes,
        "rebuildInProgress": rebuild_in_progress,
        "worktreeMismatch": worktree_mismatch,
        "index": index_info,
    }

    if git_error == "git_check_error":
        return {**result, "status": "degraded", "reason": "git_check_error"}
    if tracked_files:
        return {**result, "status": "degraded", "reason": "tracked_codegraph_files"}
    if git_error == "not_root_gitignored":
        return {**result, "status": "degraded", "reason": "not_root_gitignored"}
    if ignored is False:
        return {**result, "status": "degraded", "reason": "codegraph_not_ignored"}
    if not initialized:
        return {**result, "status": "not_initialized"}
    if worktree_mismatch is True:
        return {**result, "status": "degraded", "reason": "worktree_mismatch"}
    if rebuild_in_progress is True:
        return {**result, "status": "degraded", "reason": "rebuild_in_progress"}
    if index_info is not None and index_info["reindexRecommended"] is True:
        return {**result, "status": "degraded", "reason": "reindex_recommended"}
    if (
        index_info is not None
        and _nonneg_int(index_info["filesWithParseErrors"])
        and index_info["filesWithParseErrors"] > 0
    ):
        return {**result, "status": "degraded", "reason": "parse_errors"}
    if pending_changes is not None and any(
        (_nonneg_int(pending_changes[key]) or 0) > 0
        for key in ("added", "modified", "removed")
    ):
        return {**result, "status": "degraded", "reason": "pending_changes"}
    return {**result, "status": "ready"}


def probe_codegraph(
    repository: str | Path | None = None,
    host: str | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    *,
    executable: str | None = None,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> dict[str, Any]:
    """Run the complete read-only CodeGraph probe and return the v1 payload."""
    cli = probe_cli(executable=executable, timeout=timeout, env=env)
    mcp = probe_mcp(host=host, env=env, home=home, repo=repository)
    install_markers = probe_install_markers(repo=repository, env=env, home=home)
    repo_result = (
        probe_repository(repository, executable=executable, timeout=timeout, env=env)
        if repository is not None
        else None
    )

    degraded = (
        cli["status"]
        in {
            "timeout",
            "nonzero_exit",
            "execution_failed",
            "invalid_version_response",
        }
        or mcp["status"] in {"degraded", "invalid_host"}
        or install_markers["status"] == "degraded"
        or (repo_result is not None and repo_result["status"] == "degraded")
    )
    if degraded:
        overall = "degraded"
    elif (
        cli["status"] == "not_installed"
        and mcp["status"] in {"not_registered", "not_requested"}
        and (repo_result is None or repo_result["status"] == "not_initialized")
    ):
        overall = "absent"
    elif cli["status"] == "observed":
        overall = "ready"
    else:
        overall = "degraded"

    return {
        "schema": SCHEMA,
        "status": overall,
        "cli": cli,
        "mcp": mcp,
        "install_markers": install_markers,
        "repository": repo_result,
    }


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = _SilentArgumentParser(
        prog="probe_codegraph.py",
        description="Read-only probe for optional CodeGraph integration.",
        allow_abbrev=False,
    )
    parser.add_argument("--repository", dest="repository", default=None)
    parser.add_argument("--host", dest="host", choices=SUPPORTED_HOSTS, default=None)
    parser.add_argument("--timeout", dest="timeout", default=str(DEFAULT_TIMEOUT))
    args = parser.parse_args(argv)
    args.timeout = _parse_timeout(args.timeout)
    return args


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parse_args(argv)
    except _ArgParseError as exc:
        payload = {
            "schema": SCHEMA,
            "status": "invalid_arguments",
            "reason": exc.reason,
            "cli": None,
            "mcp": None,
            "install_markers": None,
            "repository": None,
        }
        sys.stdout.write(json.dumps(payload, indent=2) + "\n")
        return 2

    payload = probe_codegraph(
        repository=args.repository,
        host=args.host,
        timeout=args.timeout,
    )
    sys.stdout.write(json.dumps(payload, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
