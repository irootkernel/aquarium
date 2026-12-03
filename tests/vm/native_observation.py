"""Read bounded public Codex and AGY evidence for one acceptance invocation."""

from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

OBSERVATION_SCHEMA = "aquarium.vm-native-observation/v1"
AGY_REDACTED_KEYS = frozenset(
    {
        "thinking",
        "thought",
        "thoughts",
        "reasoning",
        "internal_reasoning",
        "private_thought",
        "reasoning_content",
    }
)
AGY_SENSITIVE_SUFFIXES = (
    ".db",
    ".sqlite",
    ".sqlite3",
    ".sqlite-wal",
    ".sqlite-shm",
    ".pb",
)
AGY_SENSITIVE_SEGMENTS = frozenset(
    {"auth", "tokens", "credentials", "history", "implicit"}
)
_AGY_SUCCESS_STATUSES = frozenset({"completed", "success", "done", "ok"})
_AGY_FAILED_STATUSES = frozenset({"failed", "error"})
_AGY_INTERRUPTED_STATUSES = frozenset({"interrupted", "cancelled", "canceled"})
_AGY_FAILURE_STATUSES = _AGY_FAILED_STATUSES | _AGY_INTERRUPTED_STATUSES
_AGY_ACTIVE_STATUSES = frozenset(
    {"active", "running", "inprogress", "in_progress", "pending", "started"}
)
_AGY_TERMINAL_TYPES = frozenset({"result", "turn.completed", "done", "completed"})
_AGY_ERROR_TYPES = frozenset({"error", "turn.failed"})
_AGY_USER_TYPES = frozenset({"user", "usermessage", "user_input"})
_AGY_USER_RESET_TYPES = _AGY_USER_TYPES | frozenset({"turn.started"})
_AGY_COMMAND_TYPES = frozenset(
    {"tool_use", "commandexecution", "command_execution", "run_command", "shell"}
)
_AGY_ASSISTANT_TYPES = frozenset(
    {
        "assistant",
        "agentmessage",
        "agent_response",
        "planner_response",
        "result",
        "response",
    }
)
_AGY_THINKING_TYPES = frozenset({"thinking", "thought", "reasoning"})


class ObservationError(RuntimeError):
    pass


class PublicReader:
    """One foreground native Codex reader, with no provider turn or daemon."""

    def __init__(self, codex, cwd, timeout=60, *, config_args=()):
        self.process = subprocess.Popen(
            [codex, *config_args, "app-server", "--listen", "stdio://"],
            cwd=cwd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        self.messages = queue.Queue()
        self.deadline = time.monotonic() + timeout
        self.serial = 0
        self.requests = []
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.process.stdout:
            try:
                self.messages.put(json.loads(line))
            except json.JSONDecodeError:
                continue
        self.messages.put(None)

    def __enter__(self):
        try:
            self.request(
                "initialize",
                {
                    "clientInfo": {"name": "aquarium-vm-observer", "version": "1"},
                    "capabilities": {"experimentalApi": True},
                },
            )
            self.process.stdin.write('{"method":"initialized","params":{}}\n')
            self.process.stdin.flush()
            return self
        except Exception:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *_):
        self.process.stdin.close()
        self.process.terminate()
        try:
            self.process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()

    def request(self, method, params):
        self.serial += 1
        value = {"id": self.serial, "method": method, "params": params}
        self.requests.append(value)
        self.process.stdin.write(json.dumps(value) + "\n")
        self.process.stdin.flush()
        while True:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise ObservationError(f"public read timed out: {method}")
            try:
                reply = self.messages.get(timeout=remaining)
            except queue.Empty as error:
                raise ObservationError(f"public read timed out: {method}") from error
            if reply is None:
                raise ObservationError("public reader exited before its response")
            if reply.get("id") != self.serial:
                continue
            if "error" in reply:
                raise ObservationError(f"{method}: {reply['error']}")
            return reply["result"]

    def pages(self, method, params):
        values = []
        while True:
            page = self.request(method, params)
            values.extend(page["data"])
            cursor = page.get("nextCursor")
            if not cursor:
                return values
            params = {**params, "cursor": cursor}

    def thread(self, identifier):
        thread = self.request(
            "thread/read", {"threadId": identifier, "includeTurns": False}
        )["thread"]
        metadata = {
            key: thread.get(key)
            for key in (
                "id",
                "sessionId",
                "parentThreadId",
                "cwd",
                "source",
                "status",
                "cliVersion",
                "agentRole",
            )
        }
        items = self.pages(
            "thread/items/list", {"threadId": identifier, "sortDirection": "asc"}
        )
        items = [entry.get("item", entry) for entry in items]
        # Public reasoning summaries and private journal paths are unnecessary.
        items = [
            item for item in items if item.get("type") not in {"reasoning", "plan"}
        ]
        turns = self.pages(
            "thread/turns/list",
            {"threadId": identifier, "itemsView": "full", "sortDirection": "asc"},
        )
        return {
            "metadata": metadata,
            "items": items,
            "turns": [
                {
                    **{key: turn.get(key) for key in ("id", "status", "error")},
                    "items": [
                        entry.get("item", entry)
                        for entry in turn.get("items", [])
                        if entry.get("item", entry).get("type")
                        not in {"reasoning", "plan"}
                    ],
                }
                for turn in turns
            ],
        }


def discover(codex, cwd):
    with PublicReader(codex, cwd) as reader:
        result = reader.request(
            "skills/list", {"cwds": [str(cwd)], "forceReload": True}
        )
    return result


def collect(codex, cwd, thread_id):
    with PublicReader(codex, cwd) as reader:
        root = reader.thread(thread_id)
        descendants = reader.pages(
            "thread/list",
            {
                "ancestorThreadId": thread_id,
                "cwd": root["metadata"]["cwd"],
                "sourceKinds": ["subAgent", "subAgentThreadSpawn", "subAgentOther"],
                "useStateDbOnly": True,
            },
        )
        identifiers = {thread["id"] for thread in descendants}
        identifiers.update(
            item["agentThreadId"]
            for item in root["items"]
            if item.get("type") == "subAgentActivity"
        )
        children = [reader.thread(identifier) for identifier in sorted(identifiers)]
        requests = reader.requests
    return {
        "schema": OBSERVATION_SCHEMA,
        "root": root,
        "descendants": children,
        "requests": requests,
        "reader_exit": reader.process.returncode,
    }


def _norm_str(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip().lower()
    return str(value).strip().lower()


def _format_agy_error(
    error: Any, fallback_message: Any = None, *, default: str = "AGY turn failed"
) -> str:
    if isinstance(error, dict):
        for key in ("message", "detail", "error"):
            msg = error.get(key)
            if isinstance(msg, str) and msg.strip():
                return msg
    if error:
        return str(error)
    if isinstance(fallback_message, str) and fallback_message.strip():
        return fallback_message
    return default


def _normalize_agy_status(status: Any, *, default: str = "completed") -> str:
    norm = _norm_str(status)
    if norm is None:
        return default
    if norm in _AGY_SUCCESS_STATUSES:
        return "completed"
    if norm in _AGY_FAILED_STATUSES:
        return "failed"
    if norm in _AGY_INTERRUPTED_STATUSES:
        return "interrupted"
    if norm in _AGY_ACTIVE_STATUSES:
        return "inProgress"
    return str(status)


def _extract_agy_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts: list[str] = []
        for part in value:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                piece = part.get("text") or part.get("content")
                if isinstance(piece, str):
                    parts.append(piece)
        return "".join(parts)
    if isinstance(value, dict):
        for key in ("response", "text", "content", "text_delta"):
            piece = value.get(key)
            if isinstance(piece, str):
                return piece
    return ""


def _unwrap_agy_json_string(value: Any) -> str:
    text = _extract_agy_text(value)
    if len(text) >= 2 and text.startswith('"') and text.endswith('"'):
        try:
            unwrapped = json.loads(text)
        except json.JSONDecodeError:
            unwrapped = None
        if isinstance(unwrapped, str):
            return unwrapped
    return text


def extract_agy_conversation_id(record: Any) -> str | None:
    """Extract conversation/session/thread ID from flat or nested AGY records."""
    if not isinstance(record, dict):
        return None
    for key in ("conversation_id", "session_id", "thread_id"):
        val = record.get(key)
        if isinstance(val, str) and val:
            return val
    for container_key in ("step_update", "result", "init", "metadata", "error"):
        nested = record.get(container_key)
        if isinstance(nested, dict):
            for key in ("conversation_id", "session_id", "thread_id"):
                val = nested.get(key)
                if isinstance(val, str) and val:
                    return val
    return None


def _redact_agy_value(value: Any) -> Any:
    """Strip internal thinking/reasoning fields recursively from AGY records."""
    if isinstance(value, dict):
        if _norm_str(value.get("type")) in _AGY_THINKING_TYPES:
            return {"type": value.get("type"), "redacted": True}
        if _norm_str(value.get("step_type")) in _AGY_THINKING_TYPES:
            redacted = {
                k: v
                for k, v in value.items()
                if k.lower()
                in {
                    "conversation_id",
                    "session_id",
                    "thread_id",
                    "step_index",
                    "state",
                    "step_type",
                }
            }
            redacted["redacted"] = True
            return redacted
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            if key.lower() in AGY_REDACTED_KEYS:
                continue
            cleaned[key] = _redact_agy_value(item)
        return cleaned
    if isinstance(value, list):
        return [_redact_agy_value(item) for item in value]
    return value


def _is_sensitive_agy_path(path: Path) -> bool:
    lower_name = path.name.lower()
    if lower_name.endswith(AGY_SENSITIVE_SUFFIXES):
        return True
    lower_parts = {part.lower() for part in path.parts}
    if lower_parts & AGY_SENSITIVE_SEGMENTS:
        return True
    return any(
        token in lower_name for token in ("auth", "token", "credential", "secret")
    )


def _safe_agy_file(root: Path, relative: str) -> Path | None:
    candidate = root / relative
    if candidate.is_symlink():
        raise ObservationError(f"AGY observation refuses symlinked log: {relative}")
    if _is_sensitive_agy_path(candidate):
        raise ObservationError(
            f"AGY observation refuses auth/history database path: {relative}"
        )
    if not candidate.exists():
        return None
    resolved = candidate.resolve()
    if not resolved.is_relative_to(root.resolve()) or not candidate.is_file():
        raise ObservationError(f"AGY observation path escapes root: {relative}")
    return candidate


def _read_jsonl_redacted(path: Path) -> list[Any]:
    try:
        raw_text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ObservationError(f"cannot read AGY log {path.name}: {error}") from error
    records: list[Any] = []
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        records.append(_redact_agy_value(parsed))
    return records


def _read_json_redacted(path: Path) -> Any:
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError) as error:
        raise ObservationError(
            f"cannot parse AGY artifact {path.name}: {error}"
        ) from error
    return _redact_agy_value(parsed)


def _run_agy_json(argv: list[str], cwd: Path, timeout: int = 60) -> dict[str, Any]:
    completed = subprocess.run(
        argv,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    payload: Any = None
    if completed.stdout.strip():
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError:
            payload = None
    return {
        "argv": argv,
        "exit_code": completed.returncode,
        "payload": payload,
        "stderr_tail": completed.stderr[-800:],
    }


def agy_plugin_list(agy: str, cwd: Path, timeout: int = 60) -> dict[str, Any]:
    """Read-only AGY plugin listing via `agy plugin list --json`."""
    return _run_agy_json([agy, "plugin", "list", "--json"], cwd, timeout=timeout)


def agy_plugin_validate(
    agy: str, cwd: Path, target: Path | None = None, timeout: int = 60
) -> dict[str, Any]:
    """Read-only AGY strict validation via `agy plugin validate --strict --json`."""
    argv = [agy, "plugin", "validate"]
    if target is not None:
        argv.append(str(target))
    argv.extend(["--strict", "--json"])
    return _run_agy_json(argv, cwd, timeout=timeout)


def discover_agy(
    agy: str, cwd: Path, *, plugin_target: Path | None = None, timeout: int = 60
) -> dict[str, Any]:
    """Read-only AGY discovery combining plugin list and strict validation."""
    return {
        "host": "agy",
        "plugin_list": agy_plugin_list(agy, cwd, timeout=timeout),
        "plugin_validate": agy_plugin_validate(
            agy, cwd, target=plugin_target, timeout=timeout
        ),
    }


def agy_headless_argv(
    agy: str,
    prompt: str,
    *,
    mode: str = "plan",
    allow_plan_mcp: bool = True,
    extra_args: tuple[str, ...] = (),
) -> list[str]:
    """Build the locked AGY headless argv using `-p=<prompt>` equals syntax."""
    if not isinstance(prompt, str) or not prompt:
        raise ObservationError("AGY headless invocation requires a non-empty prompt")
    argv = [agy, f"-p={prompt}", "--output-format=stream-json"]
    if mode == "plan":
        argv.append("--mode=plan")
        if allow_plan_mcp:
            argv.append("--dangerously-skip-permissions")
    elif mode == "auto":
        argv.append("--mode=auto")
        if allow_plan_mcp:
            argv.append("--dangerously-skip-permissions")
    elif mode:
        argv.append(f"--mode={mode}")
    argv.extend(extra_args)
    return argv


def run_agy_headless(
    agy: str,
    cwd: Path,
    prompt: str,
    *,
    mode: str = "plan",
    allow_plan_mcp: bool = True,
    fallback_auto: bool = True,
    extra_args: tuple[str, ...] = (),
    timeout: int = 180,
) -> dict[str, Any]:
    """Run one headless AGY turn with `--mode=plan` and optional `--mode=auto` fallback."""

    def invoke(selected_mode: str, plan_mcp: bool) -> dict[str, Any]:
        argv = agy_headless_argv(
            agy,
            prompt,
            mode=selected_mode,
            allow_plan_mcp=plan_mcp,
            extra_args=extra_args,
        )
        completed = subprocess.run(
            argv,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        events = []
        for raw_line in completed.stdout.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                events.append(_redact_agy_value(json.loads(line)))
            except json.JSONDecodeError:
                continue
        return {
            "argv": argv,
            "mode": selected_mode,
            "exit_code": completed.returncode,
            "events": events,
            "stderr_tail": completed.stderr[-1200:],
        }

    primary = invoke(mode, allow_plan_mcp)
    fallback = None
    if primary["exit_code"] != 0 and mode == "plan" and fallback_auto:
        fallback = invoke("auto", False)
    return {
        "host": "agy",
        "primary": primary,
        "fallback": fallback,
        "effective_mode": fallback["mode"] if fallback is not None else primary["mode"],
        "exit_code": (
            fallback["exit_code"] if fallback is not None else primary["exit_code"]
        ),
    }


def collect_agy(
    conversation_dir: Path,
    *,
    cwd: Path | None = None,
    agy: str | None = None,
) -> dict[str, Any]:
    """Read-only collection of bounded AGY conversation/subagent/swarm artifacts."""
    root = Path(conversation_dir)
    if root.is_symlink() or not root.is_dir():
        raise ObservationError("AGY observation requires a physical conversation dir")
    if _is_sensitive_agy_path(root):
        raise ObservationError("AGY observation refuses auth/history directory")

    transcript_path = _safe_agy_file(root, ".system_generated/logs/transcript.jsonl")
    transcript = (
        _read_jsonl_redacted(transcript_path) if transcript_path is not None else []
    )

    subagents: dict[str, Any] = {}
    subagents_dir = root / ".system_generated/subagents"
    if subagents_dir.is_symlink():
        raise ObservationError("AGY observation refuses symlinked subagents directory")
    if subagents_dir.is_dir():
        for child in sorted(subagents_dir.glob("*.json")):
            safe = _safe_agy_file(root, child.relative_to(root).as_posix())
            if safe is not None:
                subagents[safe.name] = _read_json_redacted(safe)

    swarm: dict[str, Any] = {}
    for name in ("swarm.json", "members.json", "plan.json"):
        safe = _safe_agy_file(root, f".system_generated/swarm/{name}")
        if safe is not None:
            swarm[name] = _read_json_redacted(safe)
    board_path = _safe_agy_file(root, ".system_generated/swarm/board.jsonl")
    if board_path is not None:
        swarm["board.jsonl"] = _read_jsonl_redacted(board_path)

    discovery = discover_agy(agy, cwd) if agy is not None and cwd is not None else None

    return {
        "schema": OBSERVATION_SCHEMA,
        "host": "agy",
        "conversation_id": root.name,
        "transcript": transcript,
        "subagents": subagents,
        "swarm": swarm,
        "discovery": discovery,
    }


def resolve_agy_brain_dir(identifier: str, *, home: Path | None = None) -> Path | None:
    """Resolve an AGY conversation handle or explicit directory to a physical brain dir."""
    if not isinstance(identifier, str) or not identifier.strip():
        return None
    direct = Path(identifier)
    if direct.exists() or direct.is_symlink():
        if direct.is_symlink():
            raise ObservationError("AGY observation refuses symlinked conversation dir")
        if direct.is_dir():
            if _is_sensitive_agy_path(direct):
                raise ObservationError("AGY observation refuses auth/history directory")
            return direct
        return None
    if "/" in identifier or "\\" in identifier or identifier in {".", ".."}:
        return None
    brain_root = (home or Path.home()) / ".gemini/antigravity-cli/brain"
    candidate = brain_root / identifier
    if candidate.is_symlink():
        raise ObservationError("AGY observation refuses symlinked brain directory")
    if not candidate.is_dir():
        return None
    if not candidate.resolve().is_relative_to(brain_root.resolve()):
        raise ObservationError("AGY brain directory escapes root")
    if _is_sensitive_agy_path(candidate):
        raise ObservationError("AGY observation refuses auth/history directory")
    return candidate


def parse_agy_stream_jsonl(log_path: Path) -> dict[str, Any]:
    """Parse captured AGY `--output-format=stream-json` NDJSON and extract terminal state."""
    path = Path(log_path)
    if path.is_symlink() or not path.is_file():
        raise ObservationError(f"AGY stream-json log is missing or unsafe: {path}")
    if _is_sensitive_agy_path(path):
        raise ObservationError(f"AGY observation refuses sensitive log path: {path}")
    events = _read_jsonl_redacted(path)
    conv_id: str | None = None
    explicit_turn_id: str | None = None
    terminal_status: str | None = None
    terminal_error: dict[str, Any] | None = None
    for event in events:
        if not isinstance(event, dict):
            continue
        if conv_id is None:
            conv_id = extract_agy_conversation_id(event)
        event_kind = _norm_str(event.get("event"))
        etype = _norm_str(event.get("type"))
        effective_type = etype or event_kind
        payload: dict[str, Any] = {}
        if event_kind == "result" and isinstance(event.get("result"), dict):
            payload = event["result"]
        elif event_kind == "step_update" and isinstance(event.get("step_update"), dict):
            payload = event["step_update"]
        elif event_kind == "error" and isinstance(event.get("error"), dict):
            payload = event["error"]

        turn_id_val = payload.get("turn_id") or event.get("turn_id")
        if isinstance(turn_id_val, str) and turn_id_val:
            explicit_turn_id = turn_id_val

        if effective_type == "turn.started":
            terminal_status = None
            terminal_error = None
            continue

        # step_update events report per-step progress (including step state "DONE"),
        # never turn-level terminal completion.
        if event_kind == "step_update" and etype is None:
            if event.get("is_error") is True:
                terminal_status = "failed"
                terminal_error = {
                    "message": _format_agy_error(
                        event.get("error") or payload.get("error"),
                        event.get("message") or payload.get("message"),
                    )
                }
            continue

        status_raw = payload["status"] if "status" in payload else event.get("status")
        status = _norm_str(status_raw)
        err_val = payload.get("error") or (
            payload
            if event_kind == "error" and isinstance(event.get("error"), dict)
            else event.get("error")
        )
        is_error = event.get("is_error") is True or payload.get("is_error") is True
        event_id = payload.get("id") or event.get("id")

        if (
            is_error
            or effective_type in _AGY_ERROR_TYPES
            or (
                effective_type in _AGY_TERMINAL_TYPES
                and (bool(err_val) or status in _AGY_FAILURE_STATUSES)
            )
        ):
            terminal_status = (
                "interrupted" if status in _AGY_INTERRUPTED_STATUSES else "failed"
            )
            fallback_msg = (
                payload.get("message")
                or event.get("message")
                or (
                    f"AGY turn {status}"
                    if status in _AGY_FAILURE_STATUSES
                    else "AGY turn failed"
                )
            )
            terminal_error = {
                "message": _format_agy_error(
                    err_val, fallback_msg, default="AGY turn failed"
                )
            }
            if isinstance(event_id, str) and event_id and explicit_turn_id is None:
                explicit_turn_id = event_id
        elif effective_type in _AGY_TERMINAL_TYPES and status in {
            None,
            *_AGY_SUCCESS_STATUSES,
        }:
            terminal_status = "completed"
            terminal_error = None
            if isinstance(event_id, str) and event_id and explicit_turn_id is None:
                explicit_turn_id = event_id
        elif effective_type in _AGY_TERMINAL_TYPES and status in _AGY_ACTIVE_STATUSES:
            terminal_status = None
            terminal_error = None
    return {
        "conversation_id": conv_id,
        "turn_id": explicit_turn_id or f"stream-{path.stem}",
        "events": events,
        "terminal_status": terminal_status,
        "terminal_error": terminal_error,
    }


def _paired_agy_tool_result(
    records: list[Any], idx: int, tc_idx: int
) -> tuple[str, str]:
    target = idx + 1 + tc_idx
    if target >= len(records):
        return "completed", ""
    candidate = records[target]
    if not isinstance(candidate, dict):
        return "completed", ""
    if _norm_str(candidate.get("type")) != "generic":
        return "completed", ""
    return (
        _normalize_agy_status(candidate.get("status")),
        _extract_agy_text(candidate.get("content") or candidate.get("text") or ""),
    )


def _normalize_agy_items(
    records: list[Any],
    *,
    turn_prefix: str = "agy",
    include_send_message: bool = False,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for idx, entry in enumerate(records):
        if not isinstance(entry, dict):
            continue
        item_id = str(entry.get("id") or f"{turn_prefix}-item-{idx}")
        event_kind = _norm_str(entry.get("event"))
        role = _norm_str(entry.get("role"))
        etype = _norm_str(entry.get("type"))
        step = _norm_str(entry.get("step") or entry.get("step_type"))
        source = _norm_str(entry.get("source"))

        # AGY 1.5.22 stream-json nested step_update envelope
        if event_kind == "step_update" and isinstance(entry.get("step_update"), dict):
            su = entry["step_update"]
            su_type = _norm_str(su.get("step_type") or su.get("type"))
            su_state = _norm_str(su.get("state") or su.get("status"))
            if su_type in _AGY_THINKING_TYPES:
                continue
            if su_type in _AGY_USER_TYPES:
                text = _extract_agy_text(
                    su.get("text") or su.get("content") or su.get("text_delta") or ""
                )
                items.append(
                    {
                        "id": item_id,
                        "type": "userMessage",
                        "content": [{"type": "text", "text": text}],
                    }
                )
            elif su.get("command") or su_type in _AGY_COMMAND_TYPES:
                items.append(
                    {
                        "id": item_id,
                        "type": "commandExecution",
                        "command": str(su.get("command", "")),
                        "status": _normalize_agy_status(su_state),
                        "exitCode": su.get("exitCode", su.get("exit_code", 0)),
                    }
                )
            elif su_type in _AGY_ASSISTANT_TYPES or su_type is None:
                text = _extract_agy_text(
                    su.get("response")
                    or su.get("text")
                    or su.get("content")
                    or su.get("text_delta")
                )
                if text:
                    phase = str(
                        su.get("phase")
                        or (
                            "final_answer"
                            if su_state in {None, *_AGY_SUCCESS_STATUSES}
                            else "commentary"
                        )
                    )
                    items.append(
                        {
                            "id": item_id,
                            "type": "agentMessage",
                            "phase": phase,
                            "text": text,
                        }
                    )
            continue

        # AGY 1.5.22 stream-json nested result envelope
        if event_kind == "result" and isinstance(entry.get("result"), dict):
            res = entry["result"]
            text = _extract_agy_text(
                res.get("response") or res.get("text") or res.get("content")
            )
            if text:
                items.append(
                    {
                        "id": item_id,
                        "type": "agentMessage",
                        "phase": str(
                            res.get("phase") or entry.get("phase") or "final_answer"
                        ),
                        "text": text,
                    }
                )
            continue

        if etype in _AGY_THINKING_TYPES or step in _AGY_THINKING_TYPES:
            continue
        if (
            role == "user"
            or etype in _AGY_USER_TYPES
            or step in _AGY_USER_TYPES
            or source in {"user", "user_explicit"}
        ):
            text = _extract_agy_text(entry.get("text") or entry.get("content") or "")
            items.append(
                {
                    "id": item_id,
                    "type": "userMessage",
                    "content": [{"type": "text", "text": text}],
                }
            )
        elif entry.get("type") == "subAgentActivity" and isinstance(
            entry.get("agentThreadId"), str
        ):
            items.append(
                {
                    "id": item_id,
                    "type": "subAgentActivity",
                    "kind": str(entry.get("kind", "")),
                    "agentThreadId": entry["agentThreadId"],
                    "agentPath": str(entry.get("agentPath") or entry["agentThreadId"]),
                }
            )
        elif (
            entry.get("command")
            or etype in _AGY_COMMAND_TYPES
            or step in _AGY_COMMAND_TYPES
        ):
            items.append(
                {
                    "id": item_id,
                    "type": "commandExecution",
                    "command": str(entry.get("command", "")),
                    "status": _normalize_agy_status(entry.get("status")),
                    "exitCode": entry.get("exitCode", entry.get("exit_code", 0)),
                }
            )
        elif (
            role == "assistant"
            or etype in _AGY_ASSISTANT_TYPES
            or step in _AGY_ASSISTANT_TYPES
            or (etype == "generic" and source == "model")
        ):
            raw_text = (
                entry.get("text")
                or entry.get("content")
                or entry.get("response")
                or (
                    entry.get("result")
                    if isinstance(entry.get("result"), str)
                    else None
                )
            )
            text = _extract_agy_text(raw_text)
            if text:
                items.append(
                    {
                        "id": item_id,
                        "type": "agentMessage",
                        "phase": str(entry.get("phase") or "final_answer"),
                        "text": text,
                    }
                )
            tool_calls = entry.get("tool_calls")
            if isinstance(tool_calls, list):
                for tc_idx, tc in enumerate(tool_calls):
                    if not isinstance(tc, dict):
                        continue
                    tc_name = _norm_str(tc.get("name"))
                    args = tc.get("args")
                    if not isinstance(args, dict):
                        continue
                    if tc_name == "run_command":
                        cmd_text = _unwrap_agy_json_string(
                            args.get("CommandLine")
                            or args.get("command_line")
                            or args.get("command")
                        )
                        res_status, res_content = _paired_agy_tool_result(
                            records, idx, tc_idx
                        )
                        cmd_status = (
                            res_status
                            if res_status != "completed"
                            else _normalize_agy_status(entry.get("status"))
                        )
                        match = re.search(
                            r"Command exited with code (-?\d+)\.", res_content
                        )
                        if match:
                            exit_code = int(match.group(1))
                        elif cmd_status in {"failed", "interrupted"}:
                            exit_code = 1
                        else:
                            exit_code = 0
                        items.append(
                            {
                                "id": f"{item_id}-cmd-{tc_idx}",
                                "type": "commandExecution",
                                "command": cmd_text,
                                "status": cmd_status,
                                "exitCode": exit_code,
                            }
                        )
                    elif tc_name in {
                        "edit_file",
                        "write_file",
                        "replace_file_content",
                        "multi_replace_file_content",
                        "write_to_file",
                    }:
                        path_text = _unwrap_agy_json_string(
                            args.get("Path")
                            or args.get("path")
                            or args.get("TargetFile")
                        )
                        res_status, _res_content = _paired_agy_tool_result(
                            records, idx, tc_idx
                        )
                        fc_status = (
                            res_status
                            if res_status != "completed"
                            else _normalize_agy_status(entry.get("status"))
                        )
                        items.append(
                            {
                                "id": f"{item_id}-file-{tc_idx}",
                                "type": "fileChange",
                                "path": path_text,
                                "status": fc_status,
                            }
                        )
                    elif include_send_message and tc_name == "send_message":
                        msg_text = _unwrap_agy_json_string(
                            args.get("Message") or args.get("message")
                        )
                        if msg_text:
                            items.append(
                                {
                                    "id": f"{item_id}-send-{tc_idx}",
                                    "type": "agentMessage",
                                    "phase": "final_answer",
                                    "text": msg_text,
                                }
                            )
    return items


def _load_agy_subagent_brain(
    child_id: str, *, brain_root: Path | None, home: Path | None
) -> tuple[list[Any], dict[str, Any]]:
    if (
        not isinstance(child_id, str)
        or not child_id.strip()
        or "/" in child_id
        or "\\" in child_id
        or child_id in {".", ".."}
    ):
        return [], {}
    child_dir: Path | None = None
    if brain_root is not None:
        candidate = brain_root / child_id
        if candidate.is_symlink():
            raise ObservationError("AGY observation refuses symlinked brain directory")
        if candidate.is_dir():
            if not candidate.resolve().is_relative_to(brain_root.resolve()):
                raise ObservationError("AGY brain directory escapes root")
            if _is_sensitive_agy_path(candidate):
                raise ObservationError("AGY observation refuses auth/history directory")
            child_dir = candidate
    elif home is not None:
        child_dir = resolve_agy_brain_dir(child_id, home=home)
    if child_dir is None:
        return [], {}
    transcript_path = _safe_agy_file(
        child_dir, ".system_generated/logs/transcript_full.jsonl"
    )
    if transcript_path is None:
        transcript_path = _safe_agy_file(
            child_dir, ".system_generated/logs/transcript.jsonl"
        )
    records = (
        _read_jsonl_redacted(transcript_path) if transcript_path is not None else []
    )
    nested_subagents: dict[str, Any] = {}
    subagents_dir = child_dir / ".system_generated/subagents"
    if subagents_dir.is_symlink():
        raise ObservationError("AGY observation refuses symlinked subagents directory")
    if subagents_dir.is_dir():
        for child in sorted(subagents_dir.glob("*.json")):
            safe = _safe_agy_file(child_dir, child.relative_to(child_dir).as_posix())
            if safe is not None:
                nested_subagents[safe.name] = _read_json_redacted(safe)
    return records, nested_subagents


def _attach_subagent_activities(
    parent_items: list[dict[str, Any]],
    parent_turns: list[dict[str, Any]],
    parent_id: str,
    descendants: list[dict[str, Any]],
) -> None:
    existing = {
        (item.get("kind"), item.get("agentThreadId"))
        for item in parent_items
        if item.get("type") == "subAgentActivity"
    }
    turn_items = parent_turns[-1]["items"] if parent_turns else None
    existing_turn = (
        {
            (item.get("kind"), item.get("agentThreadId"))
            for item in turn_items
            if item.get("type") == "subAgentActivity"
        }
        if turn_items is not None
        else set()
    )
    for child in descendants:
        meta = child.get("metadata") or {}
        if meta.get("parentThreadId") != parent_id:
            continue
        cid = meta.get("id")
        if not isinstance(cid, str) or not cid:
            continue
        turns = child.get("turns") or []
        is_terminal = (
            bool(turns)
            and turns[-1].get("status") in {"completed", "failed", "interrupted"}
            and (meta.get("status") or {}).get("type") != "active"
        )
        events = [("started", f"subagent-{cid}-started")]
        if is_terminal:
            events.append(("completed", f"subagent-{cid}-completed"))
        for kind, act_id in events:
            activity = {
                "id": act_id,
                "type": "subAgentActivity",
                "kind": kind,
                "agentThreadId": cid,
                "agentPath": cid,
            }
            if (kind, cid) not in existing:
                parent_items.append(activity)
                existing.add((kind, cid))
            if turn_items is not None and (kind, cid) not in existing_turn:
                turn_items.append(dict(activity))
                existing_turn.add((kind, cid))


def _normalize_agy_descendants(
    subagents: dict[str, Any],
    parent_id: str,
    cwd: Path,
    *,
    brain_root: Path | None = None,
    home: Path | None = None,
    visited: set[str] | None = None,
) -> list[dict[str, Any]]:
    seen = set(visited or ()) | {parent_id}
    descendants: list[dict[str, Any]] = []
    for filename, payload in sorted(subagents.items()):
        if not isinstance(payload, dict):
            continue
        child_id = str(
            payload.get("id")
            or payload.get("conversation_id")
            or payload.get("conversationId")
            or filename.removesuffix(".json")
        )
        if child_id in seen:
            continue
        seen.add(child_id)
        nested_subagents: dict[str, Any] = {}
        if isinstance(payload.get("transcript"), list):
            child_records = payload["transcript"]
        elif isinstance(payload.get("items"), list):
            child_records = payload["items"]
        else:
            child_records, nested_subagents = _load_agy_subagent_brain(
                child_id, brain_root=brain_root, home=home
            )
        default_tid = str(payload.get("turn_id") or f"{child_id}-turn-0")
        raw_status = payload.get("status")
        child_result = payload.get("result") or payload.get("response")
        if raw_status is not None:
            child_status = _norm_str(raw_status) or "completed"
            if child_status in _AGY_ACTIVE_STATUSES:
                turn_status = "inProgress"
                meta_status = "active"
            elif child_status in _AGY_FAILED_STATUSES:
                turn_status = "failed"
                meta_status = "idle"
            elif child_status in _AGY_INTERRUPTED_STATUSES:
                turn_status = "interrupted"
                meta_status = "idle"
            else:
                turn_status = "completed"
                meta_status = "idle"
            child_turn_id = default_tid
            turn_error = payload.get("error")
        elif child_records:
            child_turn_id, turn_status, turn_error = _brain_terminal_state(
                child_records, default_turn_id=default_tid
            )
            meta_status = "active" if turn_status == "inProgress" else "idle"
        elif child_result:
            child_turn_id = default_tid
            turn_status = "completed"
            meta_status = "idle"
            turn_error = payload.get("error")
        else:
            child_turn_id = default_tid
            turn_status = "inProgress"
            meta_status = "active"
            turn_error = None

        raw_cwd = payload.get("cwd")
        if isinstance(raw_cwd, str) and raw_cwd:
            child_cwd = raw_cwd
        else:
            child_cwd = str(cwd)
            uris = payload.get("workspaceUris")
            if isinstance(uris, list) and uris and isinstance(uris[0], str):
                parsed_uri = urlparse(uris[0])
                if parsed_uri.scheme == "file" and parsed_uri.path:
                    child_cwd = unquote(parsed_uri.path)

        child_items = _normalize_agy_items(
            child_records, turn_prefix=child_turn_id, include_send_message=True
        )
        if not child_items and isinstance(child_result, str) and child_result:
            child_items.append(
                {
                    "id": f"{child_turn_id}-result",
                    "type": "agentMessage",
                    "phase": "final_answer",
                    "text": child_result,
                }
            )
        child_turns = [
            {
                "id": child_turn_id,
                "status": turn_status,
                "error": turn_error,
                "items": list(child_items),
            }
        ]
        grandchildren = (
            _normalize_agy_descendants(
                nested_subagents,
                child_id,
                Path(child_cwd),
                brain_root=brain_root,
                home=home,
                visited=seen,
            )
            if nested_subagents
            else []
        )
        if grandchildren:
            _attach_subagent_activities(
                child_items, child_turns, child_id, grandchildren
            )
        descendants.append(
            {
                "metadata": {
                    "id": child_id,
                    "parentThreadId": str(payload.get("parentThreadId") or parent_id),
                    "cwd": child_cwd,
                    "status": {"type": meta_status},
                },
                "items": child_items,
                "turns": child_turns,
            }
        )
        descendants.extend(grandchildren)
    return descendants


def _brain_terminal_state(
    records: list[Any], *, default_turn_id: str
) -> tuple[str, str, dict[str, Any] | None]:
    """Derive terminal state from explicit end-of-turn records in a brain transcript.

    Never defaults to `"completed"` merely because assistant text exists.
    """
    turn_id = default_turn_id
    terminal_status: str | None = None
    terminal_error: dict[str, Any] | None = None
    for rec in records:
        if not isinstance(rec, dict):
            continue
        if isinstance(rec.get("turn_id"), str) and rec["turn_id"]:
            turn_id = rec["turn_id"]
        role = _norm_str(rec.get("role"))
        etype = _norm_str(rec.get("type"))
        event_kind = _norm_str(rec.get("event"))
        effective_type = etype or event_kind
        status = _norm_str(rec.get("status"))
        step = _norm_str(rec.get("step") or rec.get("step_type"))
        source = _norm_str(rec.get("source"))
        # F3: A new turn start or subsequent user prompt resets prior terminal
        # state so a resumed turn with partial output never inherits Turn 1's
        # `"completed"` status.
        if (
            role == "user"
            or effective_type in _AGY_USER_RESET_TYPES
            or step in _AGY_USER_RESET_TYPES
            or source in {"user", "user_explicit"}
            or (
                effective_type == "system_message"
                and "[Message]" in str(rec.get("content") or "")
            )
        ):
            terminal_status = None
            terminal_error = None
            continue
        is_planner_response = (
            effective_type == "planner_response" or step == "planner_response"
        )
        if (
            rec.get("is_error") is True
            or effective_type in _AGY_ERROR_TYPES
            or status in _AGY_FAILURE_STATUSES
            or (
                (effective_type in _AGY_TERMINAL_TYPES or is_planner_response)
                and bool(rec.get("error"))
            )
        ):
            terminal_status = (
                "interrupted" if status in _AGY_INTERRUPTED_STATUSES else "failed"
            )
            fallback_msg = rec.get("message") or (
                f"AGY turn {status}"
                if status in _AGY_FAILURE_STATUSES
                else "AGY turn failed"
            )
            terminal_error = {
                "message": _format_agy_error(
                    rec.get("error"), fallback_msg, default="AGY turn failed"
                )
            }
            if (
                isinstance(rec.get("id"), str)
                and rec["id"]
                and turn_id == default_turn_id
            ):
                turn_id = rec["id"]
        elif status in _AGY_ACTIVE_STATUSES:
            terminal_status = None
            terminal_error = None
        elif (
            effective_type in _AGY_TERMINAL_TYPES
            and status in {None, *_AGY_SUCCESS_STATUSES}
        ) or (is_planner_response and status in _AGY_SUCCESS_STATUSES):
            terminal_status = "completed"
            terminal_error = None
            if (
                isinstance(rec.get("id"), str)
                and rec["id"]
                and turn_id == default_turn_id
            ):
                turn_id = rec["id"]
    if terminal_status is None:
        return turn_id, "inProgress", None
    return turn_id, terminal_status, terminal_error


def _split_agy_brain_item_turns(
    items: list[dict[str, Any]],
) -> list[list[dict[str, Any]]]:
    turns: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for item in items:
        if item.get("type") == "userMessage" and current:
            turns.append(current)
            current = [item]
        else:
            current.append(item)
    if current:
        turns.append(current)
    return turns


def collect_agy_observation(
    identifier: str,
    *,
    cwd: Path,
    agy: str | None = None,
    home: Path | None = None,
    stream_log: Path | None = None,
    stream_logs: list[Path] | tuple[Path, ...] | None = None,
) -> dict[str, Any]:
    """Collect real AGY evidence from brain dir and/or captured stream-json NDJSON.

    Fails closed when neither real brain artifacts nor captured stream-json
    evidence exists, when observed `conversation_id` mismatches `identifier`,
    or when no explicit end-of-turn completion event was recorded.
    """
    brain_dir = resolve_agy_brain_dir(identifier, home=home)
    candidate_logs: list[Path] = []
    if stream_logs is not None:
        candidate_logs = [Path(p) for p in stream_logs if Path(p).exists()]
    elif stream_log is not None and Path(stream_log).exists():
        candidate_logs = [Path(stream_log)]
    parsed_streams = [parse_agy_stream_jsonl(log) for log in candidate_logs]
    if brain_dir is None and not parsed_streams:
        raise ObservationError(
            f"AGY observation unavailable for {identifier}: "
            "neither brain directory nor stream-json log exists"
        )
    conv_id = str(identifier)
    for stream in parsed_streams:
        observed_cid = stream.get("conversation_id")
        if observed_cid is not None and observed_cid != conv_id:
            raise ObservationError(
                f"AGY stream conversation_id mismatch: expected {conv_id}, "
                f"observed {observed_cid}"
            )
    collected = (
        collect_agy(brain_dir, cwd=cwd, agy=agy)
        if brain_dir is not None
        else {
            "schema": OBSERVATION_SCHEMA,
            "host": "agy",
            "conversation_id": conv_id,
            "transcript": [],
            "subagents": {},
            "swarm": {},
            "discovery": discover_agy(agy, cwd) if agy is not None else None,
        }
    )
    brain_records = collected.get("transcript", [])
    for rec in brain_records:
        if not isinstance(rec, dict):
            continue
        for key in ("conversation_id", "session_id"):
            val = rec.get(key)
            if (
                isinstance(val, str)
                and val
                and brain_dir is not None
                and val != conv_id
                and val != brain_dir.name
            ):
                raise ObservationError(
                    f"AGY transcript {key} mismatch: expected {conv_id}, observed {val}"
                )
    if not brain_records and not any(s["events"] for s in parsed_streams):
        raise ObservationError(
            f"AGY observation for {identifier} contains no transcript or stream events"
        )

    turns: list[dict[str, Any]] = []
    all_items: list[dict[str, Any]] = []
    seen_turn_ids: set[str] = set()
    brain_prefix = f"brain-{brain_dir.name}" if brain_dir is not None else "brain-log"
    if parsed_streams:
        brain_items = (
            _normalize_agy_items(brain_records, turn_prefix=brain_prefix)
            if brain_records
            else []
        )
        brain_chunks = _split_agy_brain_item_turns(brain_items) if brain_items else []
        matched_chunks = bool(brain_chunks) and len(brain_chunks) == len(parsed_streams)
        if brain_items and not matched_chunks:
            all_items.extend(brain_items)
        for index, stream in enumerate(parsed_streams):
            tid = stream["turn_id"]
            if tid in seen_turn_ids:
                tid = f"{tid}-{index}"
            seen_turn_ids.add(tid)
            stream_turn_items = _normalize_agy_items(stream["events"], turn_prefix=tid)
            turn_items = (
                [*brain_chunks[index], *stream_turn_items]
                if matched_chunks
                else stream_turn_items
            )
            turn_status = stream["terminal_status"] or "inProgress"
            turn_error = (
                stream["terminal_error"] if turn_status != "completed" else None
            )
            turns.append(
                {
                    "id": tid,
                    "status": turn_status,
                    "error": turn_error,
                    "items": turn_items,
                }
            )
            all_items.extend(turn_items)
        if brain_items and not matched_chunks and turns:
            turns[-1]["items"] = [*brain_items, *turns[-1]["items"]]
    else:
        default_tid = f"{brain_prefix}-0"
        tid, turn_status, turn_error = _brain_terminal_state(
            brain_records, default_turn_id=default_tid
        )
        turn_items = _normalize_agy_items(brain_records, turn_prefix=brain_prefix)
        turns.append(
            {
                "id": tid,
                "status": turn_status,
                "error": turn_error,
                "items": turn_items,
            }
        )
        all_items.extend(turn_items)

    descendants = _normalize_agy_descendants(
        collected.get("subagents", {}),
        conv_id,
        cwd,
        brain_root=brain_dir.parent if brain_dir is not None else None,
        home=home,
    )
    if descendants:
        _attach_subagent_activities(all_items, turns, conv_id, descendants)
    meta_status = (
        "active" if any(t["status"] == "inProgress" for t in turns) else "idle"
    )
    collected["root"] = {
        "metadata": {
            "id": conv_id,
            "cwd": str(cwd),
            "status": {"type": meta_status},
        },
        "items": all_items,
        "turns": turns,
    }
    collected["descendants"] = descendants
    return collected


def main(argv=None):
    """Capture an existing guest operation; never launch or resume a provider turn."""
    import argparse

    import adaptive_cases
    import run_acceptance as gate

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("agy", "codex"))
    parser.add_argument("--agy")
    parser.add_argument("--codex")
    parser.add_argument("--cwd", required=True, type=Path)
    parser.add_argument("--thread-id")
    parser.add_argument("--conversation-dir", type=Path)
    parser.add_argument("--expected-guest-uuid", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    gate.guest_guard(args.expected_guest_uuid)
    gate.require(
        not args.output.exists() and not args.output.is_symlink(),
        "preserve the original capture",
    )
    gate.require(
        args.cwd.is_dir() and not args.cwd.is_symlink(),
        "capture needs the actual fixture repository",
    )
    host = args.host
    if host is None:
        if args.codex and not args.agy and args.conversation_dir is None:
            host = "codex"
        else:
            host = os.environ.get("AQUARIUM_GUEST_HOST", "agy")
    if host == "codex":
        gate.require(
            bool(args.codex and args.thread_id),
            "codex capture requires --codex and --thread-id",
        )
        observation = collect(args.codex, args.cwd, args.thread_id)
    else:
        gate.require(
            args.conversation_dir is not None,
            "AGY capture requires --conversation-dir",
        )
        observation = collect_agy(args.conversation_dir, cwd=args.cwd, agy=args.agy)
    observation.update(
        candidate=args.candidate,
        case=args.case,
        product_image=adaptive_cases.original_image(gate, args.cwd),
        assurance="Public observation only; semantic scenario and settlement judgments remain due.",
    )
    with args.output.open("x") as stream:
        json.dump(observation, stream, indent=2)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
