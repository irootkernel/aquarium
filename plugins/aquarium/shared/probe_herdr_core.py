#!/usr/bin/env python3
"""Non-starting Unix-socket readiness probe for herdr-core (hc).

Runnable directly with ``python3 -I -S -B <plugin-root>/shared/probe_herdr_core.py``.
Never executes ``hc`` or starts/restarts a daemon, and never emits raw socket paths
or raw environment variable values in its JSON output.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import socket
import stat
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    tomllib = None  # type: ignore[assignment]

SCHEMA = "aquarium.herdr-core-probe/v1"
PROTOCOL_GENERATION = 1
DEFAULT_TIMEOUT = 3.0
MAX_TIMEOUT = 30.0
MAX_RESPONSE_BYTES = 1_048_576
DEFAULT_REQUIRED_METHODS: tuple[str, ...] = (
    "hello",
    "server.status",
    "terminal.run",
    "terminal.get",
    "terminal.send",
    "terminal.wait",
    "terminal.read",
    "terminal.kill",
    "terminal.rm",
)
TUI_IDENTITY_VARS: tuple[str, ...] = (
    "HERDR_WORKSPACE_ID",
    "HERDR_TAB_ID",
    "HERDR_PANE_ID",
    "HERDR_SESSION",
    "HERDR_SOCKET_PATH",
)
FORBIDDEN_SESSION_CHARS = frozenset('./\\:*?"<>|')
_FALLBACK_SOCKET_ASSIGN_RE = re.compile(r"^\s*socket\s*=\s*(.+?)\s*$")
_POSITIVE_INT_RE = re.compile(r"[0-9]+")


class ProbeError(Exception):
    """Structured probe failure carrying only safe status/reason codes."""

    def __init__(self, status: str, reason: str, exit_code: int = 1) -> None:
        super().__init__(reason)
        self.status = status
        self.reason = reason
        self.exit_code = exit_code


class _ArgParseError(Exception):
    """Internal parser error converted into bounded JSON output."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class _SilentArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that never echoes raw CLI values to stderr."""

    def error(self, message: str) -> Any:  # type: ignore[override]
        lowered = message.lower()
        if "not allowed with argument" in lowered:
            raise _ArgParseError("mutually_exclusive_args")
        raise _ArgParseError("invalid_arguments")


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F for ch in value)


def validate_session_name(name: str) -> bool:
    """Return True iff *name* is a safe hc session identifier."""
    if not isinstance(name, str) or not name or not name.strip():
        return False
    if ".." in name:
        return False
    if _has_control_chars(name):
        return False
    return not any(ch in FORBIDDEN_SESSION_CHARS for ch in name)


def _validate_socket_path(path_value: str) -> bool:
    if not isinstance(path_value, str) or not path_value or not path_value.strip():
        return False
    return "\x00" not in path_value


def _parse_timeout(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise _ArgParseError("invalid_timeout") from exc
    if not math.isfinite(value) or value <= 0.0 or value > MAX_TIMEOUT:
        raise _ArgParseError("invalid_timeout")
    return value


def _parse_expected_pid(raw: str) -> int:
    if not _POSITIVE_INT_RE.fullmatch(raw):
        raise _ArgParseError("invalid_expected_pid")
    try:
        value = int(raw, 10)
    except ValueError as exc:
        raise _ArgParseError("invalid_expected_pid") from exc
    if value <= 0:
        raise _ArgParseError("invalid_expected_pid")
    return value


def _parse_expected_core_id(raw: str) -> str:
    if not raw or not raw.strip() or _has_control_chars(raw):
        raise _ArgParseError("invalid_expected_core_id")
    return raw


def _parse_require_method(raw: str) -> str:
    if not raw or not raw.strip() or _has_control_chars(raw):
        raise _ArgParseError("invalid_require_method")
    return raw


def _normalize_real_path(path_value: str, home: Path | None = None) -> str | None:
    if not _validate_socket_path(path_value):
        return None
    expanded = path_value
    if path_value == "~" and home is not None:
        expanded = str(home)
    elif path_value.startswith("~/") and home is not None:
        expanded = str(home / path_value[2:])
    elif path_value.startswith("~"):
        expanded = os.path.expanduser(path_value)
    try:
        return os.path.realpath(expanded)
    except (OSError, ValueError):
        return None


def _resolve_home(env: Mapping[str, str], home: Path | None) -> Path:
    if home is not None:
        return home
    env_home = env.get("HOME", "")
    if env_home and "\x00" not in env_home:
        return Path(env_home)
    return Path.home()


def _resolve_xdg_dir(env: Mapping[str, str], var_name: str, fallback: Path) -> Path:
    raw = env.get(var_name, "")
    if raw and "\x00" not in raw and os.path.isabs(raw):
        return Path(raw)
    return fallback


def build_caller_context(
    env: Mapping[str, str],
    resolved_socket: str | None = None,
    *,
    home: Path | None = None,
) -> dict[str, bool]:
    """Return privacy-safe caller-context booleans with zero raw env values."""
    term_socket = env.get("HC_TERMINAL_SOCKET", "")
    term_socket_present = bool(term_socket)
    matches_resolved = False
    if term_socket_present and resolved_socket is not None:
        resolved_home = _resolve_home(env, home)
        norm_term = _normalize_real_path(term_socket, resolved_home)
        norm_target = _normalize_real_path(resolved_socket, resolved_home)
        if norm_term is not None and norm_target is not None:
            matches_resolved = norm_term == norm_target
    return {
        "herdr_env_enabled": env.get("HERDR_ENV") == "1",
        "tui_identity_claim_present": any(
            bool(env.get(name, "")) for name in TUI_IDENTITY_VARS
        ),
        "hc_terminal_id_present": bool(env.get("HC_TERMINAL_ID", "")),
        "hc_terminal_socket_present": term_socket_present,
        "hc_terminal_socket_matches_resolved": matches_resolved,
    }


def _make_payload(
    *,
    status: str,
    caller_context: dict[str, bool],
    reason: str | None = None,
    socket_source: str | None = None,
    core_id: str | None = None,
    core_name: str | None = None,
    pid: int | None = None,
    version: str | None = None,
    generation: int | None = None,
    methods_verified: list[str] | None = None,
    missing_methods: list[str] | None = None,
    live: int | None = None,
    finished: int | None = None,
    uptime_ms: int | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema": SCHEMA,
        "status": status,
    }
    if status != "ready" and reason is not None:
        payload["reason"] = reason
    payload.update(
        {
            "socket_source": socket_source,
            "core_id": core_id,
            "core_name": core_name,
            "pid": pid,
            "version": version,
            "generation": generation,
            "methods_verified": [] if methods_verified is None else methods_verified,
            "missing_methods": [] if missing_methods is None else missing_methods,
            "live": live,
            "finished": finished,
            "uptime_ms": uptime_ms,
            "caller_context": caller_context,
        }
    )
    return payload


def _inspect_toml_for_socket(node: Any) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "socket":
                if not isinstance(value, str):
                    raise ProbeError("unavailable", "config_unreadable", exit_code=1)
                if value.strip():
                    raise ProbeError(
                        "unavailable", "config_socket_override", exit_code=1
                    )
            else:
                _inspect_toml_for_socket(value)
    elif isinstance(node, list):
        for item in node:
            _inspect_toml_for_socket(item)


def _check_config_fallback(text: str) -> None:
    meaningful_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        meaningful_lines.append(stripped)
    if not meaningful_lines:
        return
    for line in meaningful_lines:
        match = _FALLBACK_SOCKET_ASSIGN_RE.fullmatch(line)
        if match:
            rhs = match.group(1).strip()
            if rhs not in ('""', "''"):
                raise ProbeError("unavailable", "config_socket_override", exit_code=1)
    raise ProbeError("unavailable", "config_unreadable", exit_code=1)


def _is_path_bearing(value: str) -> bool:
    return os.path.isabs(value) or "/" in value or "\\" in value


def _collect_sensitive_paths(
    socket_path: str, env: Mapping[str, str], home: Path
) -> tuple[tuple[str, ...], tuple[re.Pattern[str], ...]]:
    """Return ``(substring_tokens, boundary_patterns)`` for path redaction.

    Absolute or separator-bearing paths are matched as substrings. Bare relative
    filenames (e.g., ``"private.sock"`` or ``"0"``) are matched as standalone
    tokens (not bounded by ``[A-Za-z0-9._+-]``) on the active socket or
    ``HC_TERMINAL_SOCKET`` (never shadowed bare ``HC_SOCKET``), catching
    ``"host:private.sock"`` without colliding with ``"0"`` inside ``"0.1.23"``.
    """
    substring_tokens: list[str] = []
    boundary_patterns: list[re.Pattern[str]] = []
    seen_sub: set[str] = set()
    seen_bare: set[str] = set()

    def add_path(raw: str, *, include_bare_token: bool, normalize: bool) -> None:
        if not raw:
            return
        if _is_path_bearing(raw):
            if raw not in seen_sub:
                seen_sub.add(raw)
                substring_tokens.append(raw)
        elif include_bare_token and raw not in seen_bare:
            seen_bare.add(raw)
            boundary_patterns.append(
                re.compile(rf"(?<![A-Za-z0-9._+-]){re.escape(raw)}(?![A-Za-z0-9._+-])")
            )
        if normalize:
            norm = _normalize_real_path(raw, home)
            if norm and _is_path_bearing(norm) and norm not in seen_sub:
                seen_sub.add(norm)
                substring_tokens.append(norm)

    add_path(socket_path, include_bare_token=True, normalize=True)
    add_path(env.get("HC_TERMINAL_SOCKET", ""), include_bare_token=True, normalize=True)
    hc_socket = env.get("HC_SOCKET", "")
    if hc_socket and _is_path_bearing(hc_socket):
        add_path(hc_socket, include_bare_token=False, normalize=True)
    return tuple(substring_tokens), tuple(boundary_patterns)


def _contains_sensitive_path(
    value: str, sensitive: tuple[tuple[str, ...], tuple[re.Pattern[str], ...]]
) -> bool:
    substring_tokens, boundary_patterns = sensitive
    if any(token in value for token in substring_tokens):
        return True
    return any(pattern.search(value) is not None for pattern in boundary_patterns)


def _check_config_and_runtime_guards(env: Mapping[str, str], home: Path) -> None:
    config_home = _resolve_xdg_dir(env, "XDG_CONFIG_HOME", home / ".config")
    config_path = config_home / "herdr-core" / "config.toml"
    try:
        os.lstat(config_path)
        config_exists = True
    except FileNotFoundError:
        config_exists = False
    except OSError as exc:
        raise ProbeError("unavailable", "config_unreadable", exit_code=1) from exc
    if config_exists:
        try:
            text = config_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise ProbeError("unavailable", "config_unreadable", exit_code=1) from exc
        if tomllib is not None:
            try:
                parsed = tomllib.loads(text)
            except (ValueError, TypeError) as exc:
                raise ProbeError(
                    "unavailable", "config_unreadable", exit_code=1
                ) from exc
            _inspect_toml_for_socket(parsed)
        else:
            _check_config_fallback(text)

    runtime_dir = env.get("XDG_RUNTIME_DIR", "")
    if runtime_dir:
        raise ProbeError("unavailable", "xdg_runtime_dir_ambiguous", exit_code=1)


def _build_session_socket_path(env: Mapping[str, str], home: Path, name: str) -> str:
    state_home = _resolve_xdg_dir(env, "XDG_STATE_HOME", home / ".local" / "state")
    return str(state_home / "herdr-core" / name / f"{name}.sock")


def resolve_socket_target(
    *,
    cli_socket: str | None,
    cli_session: str | None,
    env: Mapping[str, str],
    home: Path | None = None,
) -> tuple[str, str]:
    """Resolve the target hc Unix socket using native 5-level precedence.

    Returns ``(socket_path, socket_source)``.
    """
    resolved_home = _resolve_home(env, home)

    # Level 1: explicit --socket (bypasses config.toml and XDG_RUNTIME_DIR guards)
    if cli_socket is not None:
        if not _validate_socket_path(cli_socket):
            raise ProbeError("invalid_arguments", "invalid_socket_path", exit_code=2)
        return cli_socket, "cli_socket"

    # Level 2: explicit --session (subject to config.toml and XDG_RUNTIME_DIR guards)
    if cli_session is not None:
        if not validate_session_name(cli_session):
            raise ProbeError("invalid_arguments", "invalid_session_name", exit_code=2)
        _check_config_and_runtime_guards(env, resolved_home)
        return _build_session_socket_path(
            env, resolved_home, cli_session
        ), "cli_session"

    # Level 3: HC_SOCKET (bypasses config.toml and XDG_RUNTIME_DIR guards)
    env_socket = env.get("HC_SOCKET", "")
    if env_socket:
        if not _validate_socket_path(env_socket):
            raise ProbeError("unavailable", "invalid_socket_path", exit_code=1)
        return env_socket, "env_socket"

    # Level 4: HC_SESSION (subject to config.toml and XDG_RUNTIME_DIR guards)
    env_session = env.get("HC_SESSION", "")
    if env_session:
        if not validate_session_name(env_session):
            raise ProbeError("unavailable", "invalid_session_name", exit_code=1)
        _check_config_and_runtime_guards(env, resolved_home)
        return _build_session_socket_path(
            env, resolved_home, env_session
        ), "env_session"

    # Level 5: implicit "default" session
    _check_config_and_runtime_guards(env, resolved_home)
    default_path = _build_session_socket_path(env, resolved_home, "default")
    term_socket = env.get("HC_TERMINAL_SOCKET", "")
    if term_socket:
        norm_term = _normalize_real_path(term_socket, resolved_home)
        norm_default = _normalize_real_path(default_path, resolved_home)
        if norm_term is None or norm_default is None or norm_term != norm_default:
            raise ProbeError("mismatch", "terminal_socket_ambiguity", exit_code=1)
    return default_path, "default"


class UnixSocketRpcClient:
    """Bounded, non-starting AF_UNIX newline-delimited JSON-RPC 2.0 client."""

    def __init__(self, socket_path: str, timeout: float) -> None:
        self._socket_path = socket_path
        self._timeout = timeout
        self._sock: socket.socket | None = None
        self._reader: Any = None
        self._next_id = 0

    def _ensure_connected(self) -> None:
        if self._sock is not None:
            return
        try:
            st = os.stat(self._socket_path)
        except FileNotFoundError as exc:
            raise ProbeError("unavailable", "socket_missing", exit_code=1) from exc
        except OSError as exc:
            raise ProbeError("unavailable", "invalid_socket", exit_code=1) from exc
        if not stat.S_ISSOCK(st.st_mode):
            raise ProbeError("unavailable", "invalid_socket", exit_code=1)

        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            sock.settimeout(self._timeout)
            sock.connect(self._socket_path)
            self._sock = sock
            self._reader = sock.makefile("rb")
        except FileNotFoundError as exc:
            sock.close()
            raise ProbeError("unavailable", "socket_missing", exit_code=1) from exc
        except ConnectionRefusedError as exc:
            sock.close()
            raise ProbeError("unavailable", "connection_refused", exit_code=1) from exc
        except TimeoutError as exc:
            sock.close()
            raise ProbeError("unavailable", "timeout", exit_code=1) from exc
        except OSError as exc:
            sock.close()
            raise ProbeError("unavailable", "connection_error", exit_code=1) from exc

    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._ensure_connected()
        assert self._sock is not None
        assert self._reader is not None

        self._next_id += 1
        req_id = self._next_id
        encoded = (
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "method": method,
                    "params": params,
                },
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")

        try:
            self._sock.sendall(encoded)
            raw_line = self._reader.readline(MAX_RESPONSE_BYTES + 1)
        except TimeoutError as exc:
            raise ProbeError("unavailable", "timeout", exit_code=1) from exc
        except OSError as exc:
            raise ProbeError("unavailable", "connection_error", exit_code=1) from exc

        if not raw_line:
            raise ProbeError("unavailable", "connection_closed", exit_code=1)
        if len(raw_line) > MAX_RESPONSE_BYTES or not raw_line.endswith(b"\n"):
            raise ProbeError("incompatible", "malformed_response", exit_code=1)

        try:
            decoded = json.loads(raw_line.decode("utf-8"))
        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValueError,
            RecursionError,
        ) as exc:
            raise ProbeError("incompatible", "malformed_response", exit_code=1) from exc

        if (
            not isinstance(decoded, dict)
            or decoded.get("jsonrpc") != "2.0"
            or type(decoded.get("id")) is not int
            or decoded.get("id") != req_id
        ):
            raise ProbeError("incompatible", "malformed_response", exit_code=1)

        has_result = "result" in decoded
        has_error = "error" in decoded
        if has_result == has_error:
            raise ProbeError("incompatible", "malformed_response", exit_code=1)
        if has_error:
            err = decoded["error"]
            if (
                method == "hello"
                and isinstance(err, dict)
                and isinstance(err.get("data"), dict)
                and err["data"].get("kind") == "unsupported_generation"
            ):
                raise ProbeError("incompatible", "unsupported_generation", exit_code=1)
            raise ProbeError("incompatible", "rpc_error", exit_code=1)

        result = decoded["result"]
        if not isinstance(result, dict):
            raise ProbeError("incompatible", "malformed_response", exit_code=1)
        return result

    def close(self) -> None:
        if self._reader is not None:
            try:
                self._reader.close()
            except OSError:
                pass
            self._reader = None
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = _SilentArgumentParser(
        prog="probe_herdr_core.py",
        description="Non-starting AF_UNIX readiness probe for herdr-core (hc).",
        allow_abbrev=False,
    )
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--socket", dest="socket", default=None)
    target.add_argument("--session", dest="session", default=None)
    parser.add_argument(
        "--require-method", dest="require_methods", action="append", default=[]
    )
    parser.add_argument("--expected-core-id", dest="expected_core_id", default=None)
    parser.add_argument("--expected-pid", dest="expected_pid", default=None)
    parser.add_argument("--timeout", dest="timeout", default=str(DEFAULT_TIMEOUT))

    args = parser.parse_args(argv)
    if args.socket is not None and not _validate_socket_path(args.socket):
        raise _ArgParseError("invalid_socket_path")
    if args.session is not None and not validate_session_name(args.session):
        raise _ArgParseError("invalid_session_name")
    args.require_methods = [_parse_require_method(m) for m in args.require_methods]
    if args.expected_core_id is not None:
        args.expected_core_id = _parse_expected_core_id(args.expected_core_id)
    if args.expected_pid is not None:
        args.expected_pid = _parse_expected_pid(args.expected_pid)
    args.timeout = _parse_timeout(args.timeout)
    return args


def _required_methods(extra: list[str]) -> tuple[str, ...]:
    ordered: list[str] = []
    seen: set[str] = set()
    for method in (*DEFAULT_REQUIRED_METHODS, *extra):
        if method not in seen:
            seen.add(method)
            ordered.append(method)
    return tuple(ordered)


def _optional_nonneg_int(mapping: dict[str, Any], key: str) -> int | None:
    if key not in mapping or mapping[key] is None:
        return None
    value = mapping[key]
    if type(value) is not int or value < 0:
        raise ProbeError("incompatible", "invalid_status", exit_code=1)
    return value


def run_probe(
    argv: list[str] | None = None,
    *,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
    rpc_factory: Callable[[str, float], Any] | None = None,
) -> tuple[dict[str, Any], int]:
    """Run the probe and return ``(payload_dict, exit_code)``."""
    effective_env: Mapping[str, str] = os.environ if env is None else env
    resolved_home = _resolve_home(effective_env, home)
    base_context = build_caller_context(effective_env, None, home=resolved_home)

    try:
        args = _parse_args(argv)
    except _ArgParseError as exc:
        return (
            _make_payload(
                status="invalid_arguments",
                reason=exc.reason,
                caller_context=base_context,
            ),
            2,
        )

    socket_source: str | None = None
    caller_context = base_context
    try:
        socket_path, socket_source = resolve_socket_target(
            cli_socket=args.socket,
            cli_session=args.session,
            env=effective_env,
            home=resolved_home,
        )
        caller_context = build_caller_context(
            effective_env, socket_path, home=resolved_home
        )
    except ProbeError as exc:
        # Preserve socket_source when resolution failed after determining the level.
        inferred_source = socket_source
        if inferred_source is None:
            if args.socket is not None:
                inferred_source = "cli_socket"
            elif args.session is not None:
                inferred_source = "cli_session"
            elif effective_env.get("HC_SOCKET", ""):
                inferred_source = "env_socket"
            elif effective_env.get("HC_SESSION", ""):
                inferred_source = "env_session"
            else:
                inferred_source = "default"
        return (
            _make_payload(
                status=exc.status,
                reason=exc.reason,
                socket_source=inferred_source,
                caller_context=caller_context,
            ),
            exc.exit_code,
        )

    sensitive_paths = _collect_sensitive_paths(
        socket_path, effective_env, resolved_home
    )
    required = _required_methods(args.require_methods)
    factory = UnixSocketRpcClient if rpc_factory is None else rpc_factory
    client = factory(socket_path, args.timeout)

    generation: int | None = None
    version: str | None = None
    core_id: str | None = None
    core_name: str | None = None
    pid: int | None = None
    live: int | None = None
    finished: int | None = None
    uptime_ms: int | None = None
    methods_verified: list[str] = []
    missing_methods: list[str] = []

    try:
        hello_res = client.call("hello", {"generation": PROTOCOL_GENERATION})
        if not isinstance(hello_res, dict):
            raise ProbeError("incompatible", "invalid_hello", exit_code=1)

        gen_val = hello_res.get("generation")
        if type(gen_val) is not int or gen_val != PROTOCOL_GENERATION:
            raise ProbeError("incompatible", "unsupported_generation", exit_code=1)
        generation = gen_val

        ver_val = hello_res.get("version")
        core_val = hello_res.get("core")
        methods_val = hello_res.get("methods")
        if (
            not isinstance(ver_val, str)
            or not ver_val.strip()
            or not isinstance(core_val, dict)
            or not isinstance(core_val.get("id"), str)
            or not core_val["id"].strip()
            or not isinstance(methods_val, list)
            or any(not isinstance(item, str) for item in methods_val)
        ):
            raise ProbeError("incompatible", "invalid_hello", exit_code=1)

        if _contains_sensitive_path(
            ver_val, sensitive_paths
        ) or _contains_sensitive_path(core_val["id"], sensitive_paths):
            raise ProbeError("incompatible", "invalid_hello", exit_code=1)

        version = ver_val
        core_id = core_val["id"]
        raw_name = core_val.get("name")
        core_name = (
            raw_name
            if isinstance(raw_name, str)
            and not _contains_sensitive_path(raw_name, sensitive_paths)
            else None
        )

        advertised = set(methods_val)
        methods_verified = [m for m in required if m in advertised]
        missing_methods = [m for m in required if m not in advertised]
        if missing_methods:
            raise ProbeError("incompatible", "missing_methods", exit_code=1)

        status_res = client.call("server.status", {})
        if not isinstance(status_res, dict):
            raise ProbeError("incompatible", "invalid_status", exit_code=1)

        status_core = status_res.get("core")
        if (
            not isinstance(status_core, dict)
            or not isinstance(status_core.get("id"), str)
            or not status_core["id"].strip()
        ):
            raise ProbeError("incompatible", "invalid_status", exit_code=1)
        if status_core["id"] != core_id:
            raise ProbeError("mismatch", "core_id_mismatch", exit_code=1)

        pid_val = status_res.get("pid")
        if type(pid_val) is not int or pid_val <= 0:
            raise ProbeError("incompatible", "invalid_status", exit_code=1)
        pid = pid_val

        live = _optional_nonneg_int(status_res, "live")
        finished = _optional_nonneg_int(status_res, "finished")
        uptime_ms = _optional_nonneg_int(status_res, "uptime_ms")

        if args.expected_core_id is not None and core_id != args.expected_core_id:
            raise ProbeError("mismatch", "endpoint_drift", exit_code=1)
        if args.expected_pid is not None and pid != args.expected_pid:
            raise ProbeError("mismatch", "daemon_pid_drift", exit_code=1)

    except ProbeError as exc:
        return (
            _make_payload(
                status=exc.status,
                reason=exc.reason,
                socket_source=socket_source,
                core_id=core_id,
                core_name=core_name,
                pid=pid,
                version=version,
                generation=generation,
                methods_verified=methods_verified,
                missing_methods=missing_methods,
                live=live,
                finished=finished,
                uptime_ms=uptime_ms,
                caller_context=caller_context,
            ),
            exc.exit_code,
        )
    finally:
        close = getattr(client, "close", None)
        if callable(close):
            close()

    return (
        _make_payload(
            status="ready",
            socket_source=socket_source,
            core_id=core_id,
            core_name=core_name,
            pid=pid,
            version=version,
            generation=generation,
            methods_verified=methods_verified,
            missing_methods=missing_methods,
            live=live,
            finished=finished,
            uptime_ms=uptime_ms,
            caller_context=caller_context,
        ),
        0,
    )


def main(argv: list[str] | None = None) -> int:
    payload, exit_code = run_probe(argv)
    sys.stdout.write(json.dumps(payload, indent=2) + "\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
