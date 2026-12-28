#!/usr/bin/env python3
"""Dual-name planning and non-focus Herdr.app UI adoption helper for herdr-core (hc).

RETAINED across Wave 4B consolidation alongside probe_herdr_core.py.
Runnable directly with ``python3 -I -S -B <plugin-root>/shared/herdr_core_pane.py``.
Uses Python stdlib only, never auto-starts ``hc``, never invokes focus commands,
and never emits raw socket paths in its JSON output.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

SCHEMA = "aquarium.herdr-core-pane/v1"
ROLES: tuple[str, ...] = ("rev", "ee", "te", "to", "so", "co", "ex", "tether")
ALLOWED_OWNERS: tuple[str, ...] = ("tether",)
MAX_SLUG_LENGTH = 32
DEFAULT_RETRIES = 5
MAX_RETRIES = 20
DEFAULT_RETRY_DELAY = 0.2
MAX_RETRY_DELAY = 5.0
HERDR_APP_TIMEOUT = 5.0

_CORE_SLUG_RE = re.compile(r"^c-(rev|ee|te|to|so|co|ex|tether)-[a-z0-9_-]{1,28}$")
_INVALID_TOKEN_RUN_RE = re.compile(r"[^a-z0-9_-]+")
_NONNEG_INT_RE = re.compile(r"[0-9]+")
_PROBE_MODULE: Any = None


class _PaneError(Exception):
    """Structured error carrying only safe status/reason codes and exit code."""

    def __init__(self, status: str, reason: str, exit_code: int) -> None:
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


def _load_probe_module() -> Any:
    global _PROBE_MODULE
    if _PROBE_MODULE is not None:
        return _PROBE_MODULE
    probe_path = Path(__file__).resolve().parent / "probe_herdr_core.py"
    spec = importlib.util.spec_from_file_location(
        "_aquarium_probe_herdr_core", probe_path
    )
    if spec is None or spec.loader is None:
        raise _PaneError("unavailable", "probe_module_unavailable", exit_code=1)
    module = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = prev
    _PROBE_MODULE = module
    return module


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F for ch in value)


def _validate_nonempty_safe(value: str | None, reason: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or not value.strip()
        or _has_control_chars(value)
    ):
        raise _PaneError("invalid_arguments", reason, exit_code=2)
    return value


def _sanitize_token(raw: str | None, reason: str) -> str:
    if (
        not isinstance(raw, str)
        or not raw
        or not raw.strip()
        or _has_control_chars(raw)
    ):
        raise _PaneError("invalid_arguments", reason, exit_code=2)
    cleaned = _INVALID_TOKEN_RUN_RE.sub("-", raw.lower()).strip("-_")
    if not cleaned:
        raise _PaneError("invalid_arguments", reason, exit_code=2)
    return cleaned


def _parse_retries(raw: str) -> int:
    if not _NONNEG_INT_RE.fullmatch(raw):
        raise _ArgParseError("invalid_retries")
    try:
        value = int(raw, 10)
    except ValueError as exc:
        raise _ArgParseError("invalid_retries") from exc
    if value < 1 or value > MAX_RETRIES:
        raise _ArgParseError("invalid_retries")
    return value


def _parse_retry_delay(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise _ArgParseError("invalid_retry_delay") from exc
    if not math.isfinite(value) or value < 0.0 or value > MAX_RETRY_DELAY:
        raise _ArgParseError("invalid_retry_delay")
    return value


def _default_tab_id() -> str:
    return f"tb{uuid.uuid4().hex}"


def _default_probe_fn(
    argv: list[str], *, env: Mapping[str, str]
) -> tuple[dict[str, Any], int]:
    probe = _load_probe_module()
    return probe.run_probe(argv, env=env)


def normalize_pane(
    *,
    role: str,
    token: str,
    seat: str | None = None,
    owner: str | None = None,
) -> dict[str, Any]:
    """Normalize role, identifier, and optional seat/owner into dual names and labels."""
    if role not in ROLES:
        raise _PaneError("invalid_arguments", "invalid_role", exit_code=2)
    if owner is not None and owner not in ALLOWED_OWNERS:
        raise _PaneError("invalid_arguments", "invalid_owner", exit_code=2)

    id_slug = _sanitize_token(token, "invalid_id")
    prefix = f"c-{role}-"

    if seat is not None:
        seat_slug = _sanitize_token(seat, "invalid_seat")
        max_suffix = MAX_SLUG_LENGTH - len(prefix) - 1 - len(seat_slug)
        if max_suffix < 1:
            raise _PaneError("invalid_arguments", "seat_too_long", exit_code=2)
        suffix = id_slug[:max_suffix].rstrip("-_")
        if not suffix:
            raise _PaneError("invalid_arguments", "invalid_id", exit_code=2)
        core_slug = f"{prefix}{suffix}-{seat_slug}"
        ui_title = core_slug
        is_child = True
    else:
        max_suffix = MAX_SLUG_LENGTH - len(prefix)
        suffix = id_slug[:max_suffix].rstrip("-_")
        if not suffix:
            raise _PaneError("invalid_arguments", "invalid_id", exit_code=2)
        core_slug = f"{prefix}{suffix}"
        ui_title = f"[C] {role}-{suffix}"
        is_child = False

    if len(core_slug) > MAX_SLUG_LENGTH or _CORE_SLUG_RE.fullmatch(core_slug) is None:
        raise _PaneError("invalid_arguments", "invalid_slug", exit_code=2)

    labels = ["subagent_pane=1"]
    if owner == "tether":
        labels.append("owner=tether")

    return {
        "schema": SCHEMA,
        "status": "ok",
        "role": role,
        "core_slug": core_slug,
        "ui_title": ui_title,
        "is_child": is_child,
        "owner": owner,
        "labels": labels,
    }


def _query_herdr_app_ls(
    *,
    runner: Callable[..., Any],
    which_fn: Callable[[str], str | None],
) -> dict[str, Any] | None:
    if which_fn("herdr-app") is None:
        return None
    try:
        proc = runner(
            ["herdr-app", "ls"],
            capture_output=True,
            text=True,
            timeout=HERDR_APP_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if getattr(proc, "returncode", 1) != 0:
        return None
    raw_out = getattr(proc, "stdout", "")
    if not isinstance(raw_out, str) or not raw_out.strip():
        return None
    try:
        decoded = json.loads(raw_out)
    except (ValueError, TypeError, RecursionError):
        return None
    if not isinstance(decoded, dict) or not isinstance(decoded.get("spaces"), list):
        return None
    return decoded


def _match_local_space(spaces: list[Any], cwd_real: str) -> str | None:
    best_key: tuple[bool, int] | None = None
    best_id: str | None = None
    for space in spaces:
        if not isinstance(space, dict):
            continue
        if space.get("machine") is not None:
            continue
        space_id = space.get("id")
        folder = space.get("folder")
        if (
            not isinstance(space_id, str)
            or not space_id
            or _has_control_chars(space_id)
            or not isinstance(folder, str)
            or not folder
            or "\x00" in folder
            or _has_control_chars(folder)
        ):
            continue
        folder_real = os.path.realpath(folder)
        exact = cwd_real == folder_real
        prefix = folder_real == "/" or cwd_real.startswith(
            folder_real.rstrip("/") + "/"
        )
        if not exact and not prefix:
            continue
        key = (exact, len(folder_real))
        if best_key is None or key > best_key:
            best_key = key
            best_id = space_id
    return best_id


def _is_non_default_endpoint(
    session: str | None, socket: str | None, env: Mapping[str, str]
) -> bool:
    if socket is not None:
        return True
    if session is not None and session != "default":
        return True
    if session is None and env.get("HC_SOCKET", ""):
        return True
    env_session = env.get("HC_SESSION", "")
    return session != "default" and bool(env_session) and env_session != "default"


def _validate_target_flags(session: str | None, socket: str | None) -> None:
    if session is not None and socket is not None:
        raise _PaneError("invalid_arguments", "mutually_exclusive_args", exit_code=2)
    if session is not None:
        _validate_nonempty_safe(session, "invalid_session_name")
        if not _load_probe_module().validate_session_name(session):
            raise _PaneError("invalid_arguments", "invalid_session_name", exit_code=2)
    if socket is not None and (
        not isinstance(socket, str) or not socket.strip() or "\x00" in socket
    ):
        raise _PaneError("invalid_arguments", "invalid_socket_path", exit_code=2)


def plan_spawn(
    *,
    role: str,
    token: str,
    cwd: str,
    seat: str | None = None,
    parent: str | None = None,
    owner: str | None = None,
    session: str | None = None,
    socket: str | None = None,
    env: Mapping[str, str] | None = None,
    probe_fn: Callable[..., tuple[dict[str, Any], int]] | None = None,
    runner: Callable[..., Any] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    tab_id_factory: Callable[[], str] | None = None,
) -> tuple[dict[str, Any], int]:
    """Validate preconditions and emit deterministic ``hc run`` argv and UI plan."""
    _validate_target_flags(session, socket)
    if seat is not None and parent is None:
        raise _PaneError("invalid_arguments", "seat_requires_parent", exit_code=2)
    if parent is not None:
        _validate_nonempty_safe(parent, "invalid_parent")
    if (
        not isinstance(cwd, str)
        or not cwd
        or not cwd.strip()
        or _has_control_chars(cwd)
        or not os.path.isabs(cwd)
    ):
        raise _PaneError("invalid_arguments", "cwd_not_absolute", exit_code=2)

    norm = normalize_pane(role=role, token=token, seat=seat, owner=owner)
    is_child = parent is not None
    cwd_real = os.path.realpath(cwd)
    if not os.path.isdir(cwd_real):
        return (
            {
                "schema": SCHEMA,
                "status": "unavailable",
                "reason": "cwd_not_found",
                "core_slug": norm["core_slug"],
                "ui_title": norm["ui_title"],
                "is_child": is_child,
                "parent": parent,
            },
            1,
        )

    effective_env: Mapping[str, str] = os.environ if env is None else env
    effective_probe = _default_probe_fn if probe_fn is None else probe_fn
    probe_argv: list[str] = []
    if socket is not None:
        probe_argv = ["--socket", socket]
    elif session is not None:
        probe_argv = ["--session", session]

    probe_payload, probe_code = effective_probe(probe_argv, env=effective_env)
    probe_status = probe_payload.get("status")
    if probe_code != 0 or probe_status != "ready":
        return (
            {
                "schema": SCHEMA,
                "status": "unavailable",
                "reason": probe_payload.get("reason") or probe_status or "probe_failed",
                "probe_status": probe_status,
                "core_id": probe_payload.get("core_id"),
                "socket_source": probe_payload.get("socket_source"),
                "core_slug": norm["core_slug"],
                "ui_title": norm["ui_title"],
                "is_child": is_child,
                "parent": parent,
            },
            1,
        )

    socket_source = probe_payload.get("socket_source")
    is_default_session = socket_source == "default" or (
        socket_source == "cli_session" and session == "default"
    )
    space_id: str | None = None
    tab_id: str | None = None
    ui_adoption_mode = "headless_noop"
    if is_default_session and not is_child:
        eff_runner = subprocess.run if runner is None else runner
        eff_which = shutil.which if which_fn is None else which_fn
        ls_data = _query_herdr_app_ls(runner=eff_runner, which_fn=eff_which)
        if ls_data is not None:
            matched_space = _match_local_space(ls_data["spaces"], cwd_real)
            if matched_space is not None:
                space_id = matched_space
                tab_id = (
                    _default_tab_id() if tab_id_factory is None else tab_id_factory()
                )
                ui_adoption_mode = "herdr_app_space_tab"

    # hc 0.1.23 selects endpoints via HC_SESSION/HC_SOCKET env vars (no --session flag on hc run).
    endpoint_pin_required = False
    endpoint_env_key: str | None = None
    if socket_source in ("cli_socket", "env_socket"):
        endpoint_pin_required = True
        endpoint_env_key = "HC_SOCKET"
    elif socket_source in ("cli_session", "env_session"):
        endpoint_pin_required = True
        endpoint_env_key = "HC_SESSION"

    labels = list(norm["labels"])
    if ui_adoption_mode == "herdr_app_space_tab":
        labels.extend([f"herdr.space={space_id}", f"herdr.tab={tab_id}"])

    hc_argv = ["hc", "run", "--bg", "--json"]
    if parent is not None:
        hc_argv.extend(["--parent", parent])
    else:
        hc_argv.append("--no-parent")
    hc_argv.extend(["--no-notify", "--name", norm["core_slug"], "--cwd", cwd_real])
    for label in labels:
        hc_argv.extend(["--label", label])

    return (
        {
            "schema": SCHEMA,
            "status": "ok",
            "core_slug": norm["core_slug"],
            "ui_title": norm["ui_title"],
            "is_child": is_child,
            "parent": parent,
            "cwd": cwd_real,
            "core_id": probe_payload.get("core_id"),
            "socket_source": socket_source,
            "endpoint_pin_required": endpoint_pin_required,
            "endpoint_env_key": endpoint_env_key,
            "ui_adoption_mode": ui_adoption_mode,
            "space_id": space_id,
            "tab_id": tab_id,
            "labels": labels,
            "hc_argv": hc_argv,
        },
        0,
    )


def _find_terminal_in_ls(
    spaces: list[Any], terminal: str, tab_id: str | None
) -> tuple[str, str, str | None] | None:
    best_score = 0
    best_match: tuple[str, str, str | None] | None = None
    for space in spaces:
        if not isinstance(space, dict) or space.get("machine") is not None:
            continue
        tabs = space.get("tabs")
        if not isinstance(tabs, list):
            continue
        for tab in tabs:
            if not isinstance(tab, dict):
                continue
            cur_tab_id = tab.get("id")
            if (
                not isinstance(cur_tab_id, str)
                or not cur_tab_id
                or _has_control_chars(cur_tab_id)
            ):
                continue
            if tab_id is not None and cur_tab_id != tab_id:
                continue
            terminals = tab.get("terminals")
            if not isinstance(terminals, list):
                continue
            for entry in terminals:
                if not isinstance(entry, dict):
                    continue
                cur_term = entry.get("terminal")
                cur_name = entry.get("name")
                score = 0
                if cur_term == terminal:
                    score = 2
                elif cur_name == terminal:
                    score = 1
                if score > best_score:
                    best_score = score
                    resolved_term = (
                        cur_term if isinstance(cur_term, str) and cur_term else terminal
                    )
                    raw_pane = entry.get("pane")
                    resolved_pane = (
                        raw_pane
                        if isinstance(raw_pane, str)
                        and raw_pane
                        and not _has_control_chars(raw_pane)
                        else None
                    )
                    best_match = (resolved_term, cur_tab_id, resolved_pane)
    return best_match


def _run_rename(runner: Callable[..., Any], argv: list[str]) -> bool:
    try:
        proc = runner(
            argv,
            capture_output=True,
            text=True,
            timeout=HERDR_APP_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return getattr(proc, "returncode", 1) == 0


def adopt_ui(
    *,
    terminal: str,
    ui_title: str,
    tab_id: str | None = None,
    session: str | None = None,
    socket: str | None = None,
    retries: int = DEFAULT_RETRIES,
    retry_delay: float = DEFAULT_RETRY_DELAY,
    env: Mapping[str, str] | None = None,
    runner: Callable[..., Any] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    sleep_fn: Callable[[float], None] | None = None,
) -> tuple[dict[str, Any], int]:
    """Perform bounded non-focus ``tab.rename`` / ``pane.rename`` adoption in Herdr.app."""
    _validate_nonempty_safe(terminal, "invalid_terminal")
    _validate_nonempty_safe(ui_title, "invalid_ui_title")
    if tab_id is not None:
        _validate_nonempty_safe(tab_id, "invalid_tab_id")
    _validate_target_flags(session, socket)
    if type(retries) is not int or retries < 1 or retries > MAX_RETRIES:
        raise _PaneError("invalid_arguments", "invalid_retries", exit_code=2)
    if (
        isinstance(retry_delay, bool)
        or not isinstance(retry_delay, (int, float))
        or not math.isfinite(retry_delay)
        or retry_delay < 0.0
        or retry_delay > MAX_RETRY_DELAY
    ):
        raise _PaneError("invalid_arguments", "invalid_retry_delay", exit_code=2)

    effective_env: Mapping[str, str] = os.environ if env is None else env
    if _is_non_default_endpoint(session, socket, effective_env):
        return (
            {
                "schema": SCHEMA,
                "status": "headless_noop",
                "reason": "non_default_endpoint",
                "terminal": terminal,
                "tab_id": tab_id,
                "pane_id": None,
                "ui_title": ui_title,
                "tab_renamed": False,
                "pane_renamed": False,
            },
            0,
        )

    eff_which = shutil.which if which_fn is None else which_fn
    if eff_which("herdr-app") is None:
        return (
            {
                "schema": SCHEMA,
                "status": "headless_noop",
                "reason": "herdr_app_unavailable",
                "terminal": terminal,
                "tab_id": tab_id,
                "pane_id": None,
                "ui_title": ui_title,
                "tab_renamed": False,
                "pane_renamed": False,
            },
            0,
        )

    eff_runner = subprocess.run if runner is None else runner
    eff_sleep = time.sleep if sleep_fn is None else sleep_fn
    match: tuple[str, str, str | None] | None = None
    for attempt in range(retries):
        ls_data = _query_herdr_app_ls(runner=eff_runner, which_fn=eff_which)
        if ls_data is None:
            return (
                {
                    "schema": SCHEMA,
                    "status": "headless_noop",
                    "reason": "herdr_app_unavailable",
                    "terminal": terminal,
                    "tab_id": tab_id,
                    "pane_id": None,
                    "ui_title": ui_title,
                    "tab_renamed": False,
                    "pane_renamed": False,
                },
                0,
            )
        match = _find_terminal_in_ls(ls_data["spaces"], terminal, tab_id)
        if match is not None:
            break
        if attempt + 1 < retries and retry_delay > 0.0:
            eff_sleep(retry_delay)

    if match is None:
        return (
            {
                "schema": SCHEMA,
                "status": "headless_noop",
                "reason": "terminal_not_adopted",
                "terminal": terminal,
                "tab_id": tab_id,
                "pane_id": None,
                "ui_title": ui_title,
                "tab_renamed": False,
                "pane_renamed": False,
            },
            0,
        )

    found_terminal, found_tab_id, found_pane_id = match
    if not _run_rename(
        eff_runner,
        ["herdr-app", "do", "tab.rename", "--id", found_tab_id, "--name", ui_title],
    ):
        return (
            {
                "schema": SCHEMA,
                "status": "rename_failed",
                "reason": "tab_rename_failed",
                "terminal": found_terminal,
                "tab_id": found_tab_id,
                "pane_id": found_pane_id,
                "ui_title": ui_title,
                "tab_renamed": False,
                "pane_renamed": False,
            },
            1,
        )

    pane_renamed = False
    out_pane_id: str | None = None
    if found_pane_id is not None:
        if not _run_rename(
            eff_runner,
            [
                "herdr-app",
                "do",
                "pane.rename",
                "--pane",
                found_pane_id,
                "--name",
                ui_title,
            ],
        ):
            return (
                {
                    "schema": SCHEMA,
                    "status": "rename_failed",
                    "reason": "pane_rename_failed",
                    "terminal": found_terminal,
                    "tab_id": found_tab_id,
                    "pane_id": found_pane_id,
                    "ui_title": ui_title,
                    "tab_renamed": True,
                    "pane_renamed": False,
                },
                1,
            )
        pane_renamed = True
        out_pane_id = found_pane_id

    return (
        {
            "schema": SCHEMA,
            "status": "adopted",
            "terminal": found_terminal,
            "tab_id": found_tab_id,
            "pane_id": out_pane_id,
            "ui_title": ui_title,
            "tab_renamed": True,
            "pane_renamed": pane_renamed,
        },
        0,
    )


def _build_parser() -> _SilentArgumentParser:
    parser = _SilentArgumentParser(
        prog="herdr_core_pane.py",
        description="Dual-name planning and non-focus Herdr.app adoption for herdr-core (hc).",
        allow_abbrev=False,
    )
    sub = parser.add_subparsers(
        dest="command", required=True, parser_class=_SilentArgumentParser
    )

    p_norm = sub.add_parser("normalize", allow_abbrev=False)
    p_norm.add_argument("--role", required=True)
    p_norm.add_argument("--id", dest="token", required=True)
    p_norm.add_argument("--seat", default=None)
    p_norm.add_argument("--owner", default=None)

    p_plan = sub.add_parser("plan-spawn", allow_abbrev=False)
    p_plan.add_argument("--role", required=True)
    p_plan.add_argument("--id", dest="token", required=True)
    p_plan.add_argument("--cwd", required=True)
    p_plan.add_argument("--seat", default=None)
    p_plan.add_argument("--parent", default=None)
    p_plan.add_argument("--owner", default=None)
    plan_target = p_plan.add_mutually_exclusive_group()
    plan_target.add_argument("--session", default=None)
    plan_target.add_argument("--socket", default=None)

    p_adopt = sub.add_parser("adopt-ui", allow_abbrev=False)
    p_adopt.add_argument("--terminal", required=True)
    p_adopt.add_argument("--ui-title", dest="ui_title", required=True)
    p_adopt.add_argument("--tab-id", dest="tab_id", default=None)
    adopt_target = p_adopt.add_mutually_exclusive_group()
    adopt_target.add_argument("--session", default=None)
    adopt_target.add_argument("--socket", default=None)
    p_adopt.add_argument("--retries", default=str(DEFAULT_RETRIES))
    p_adopt.add_argument(
        "--retry-delay", dest="retry_delay", default=str(DEFAULT_RETRY_DELAY)
    )

    return parser


def run_cli(
    argv: list[str] | None = None,
    *,
    env: Mapping[str, str] | None = None,
    probe_fn: Callable[..., tuple[dict[str, Any], int]] | None = None,
    runner: Callable[..., Any] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    sleep_fn: Callable[[float], None] | None = None,
    tab_id_factory: Callable[[], str] | None = None,
) -> tuple[dict[str, Any], int]:
    """Execute CLI dispatch and return ``(payload_dict, exit_code)``."""
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
        if args.command == "normalize":
            payload = normalize_pane(
                role=args.role,
                token=args.token,
                seat=args.seat,
                owner=args.owner,
            )
            return payload, 0
        if args.command == "plan-spawn":
            return plan_spawn(
                role=args.role,
                token=args.token,
                cwd=args.cwd,
                seat=args.seat,
                parent=args.parent,
                owner=args.owner,
                session=args.session,
                socket=args.socket,
                env=env,
                probe_fn=probe_fn,
                runner=runner,
                which_fn=which_fn,
                tab_id_factory=tab_id_factory,
            )
        if args.command == "adopt-ui":
            retries = _parse_retries(args.retries)
            retry_delay = _parse_retry_delay(args.retry_delay)
            return adopt_ui(
                terminal=args.terminal,
                ui_title=args.ui_title,
                tab_id=args.tab_id,
                session=args.session,
                socket=args.socket,
                retries=retries,
                retry_delay=retry_delay,
                env=env,
                runner=runner,
                which_fn=which_fn,
                sleep_fn=sleep_fn,
            )
        raise _ArgParseError("invalid_arguments")
    except _ArgParseError as exc:
        return (
            {
                "schema": SCHEMA,
                "status": "invalid_arguments",
                "reason": exc.reason,
            },
            2,
        )
    except _PaneError as exc:
        return (
            {
                "schema": SCHEMA,
                "status": exc.status,
                "reason": exc.reason,
            },
            exc.exit_code,
        )


def main(argv: list[str] | None = None) -> int:
    payload, exit_code = run_cli(argv)
    sys.stdout.write(json.dumps(payload, indent=2) + "\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
