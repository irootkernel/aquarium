"""Read bounded public Codex and AGY evidence for one acceptance invocation."""

from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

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


def _redact_agy_value(value: Any) -> Any:
    """Strip internal thinking/reasoning fields recursively from AGY records."""
    if isinstance(value, dict):
        if value.get("type") in {"thinking", "reasoning"}:
            return {"type": value.get("type"), "redacted": True}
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
            for key in ("conversation_id", "session_id", "thread_id"):
                val = event.get(key)
                if isinstance(val, str) and val:
                    conv_id = val
                    break
        if isinstance(event.get("turn_id"), str) and event["turn_id"]:
            explicit_turn_id = event["turn_id"]
        etype = event.get("type")
        status = event.get("status")
        if (
            event.get("is_error") is True
            or etype in {"error", "turn.failed"}
            or (
                etype in {"result", "turn.completed", "done", "completed"}
                and (
                    event.get("error")
                    or status in {"failed", "error", "interrupted", "cancelled"}
                )
            )
        ):
            terminal_status = (
                "interrupted" if status in {"interrupted", "cancelled"} else "failed"
            )
            terminal_error = {
                "message": str(
                    event.get("error") or event.get("message") or "AGY turn failed"
                )
            }
            if (
                isinstance(event.get("id"), str)
                and event["id"]
                and explicit_turn_id is None
            ):
                explicit_turn_id = event["id"]
        elif etype in {"result", "turn.completed", "done", "completed"} and status in {
            None,
            "completed",
            "success",
            "ok",
        }:
            terminal_status = "completed"
            terminal_error = None
            if (
                isinstance(event.get("id"), str)
                and event["id"]
                and explicit_turn_id is None
            ):
                explicit_turn_id = event["id"]
    return {
        "conversation_id": conv_id,
        "turn_id": explicit_turn_id or f"stream-{path.stem}",
        "events": events,
        "terminal_status": terminal_status,
        "terminal_error": terminal_error,
    }


def _normalize_agy_items(
    records: list[Any], *, turn_prefix: str = "agy"
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for idx, entry in enumerate(records):
        if not isinstance(entry, dict):
            continue
        item_id = str(entry.get("id") or f"{turn_prefix}-item-{idx}")
        role = entry.get("role")
        etype = entry.get("type")
        if role == "user" or etype in {"user", "userMessage"}:
            items.append(
                {
                    "id": item_id,
                    "type": "userMessage",
                    "content": [
                        {
                            "type": "text",
                            "text": str(
                                entry.get("text") or entry.get("content") or ""
                            ),
                        }
                    ],
                }
            )
        elif etype == "subAgentActivity" and isinstance(
            entry.get("agentThreadId"), str
        ):
            items.append(
                {
                    "id": item_id,
                    "type": "subAgentActivity",
                    "kind": str(entry.get("kind", "")),
                    "agentThreadId": entry["agentThreadId"],
                }
            )
        elif entry.get("command") or etype in {"tool_use", "commandExecution"}:
            items.append(
                {
                    "id": item_id,
                    "type": "commandExecution",
                    "command": str(entry.get("command", "")),
                    "status": str(entry.get("status", "completed")),
                    "exitCode": entry.get("exitCode", 0),
                }
            )
        elif role == "assistant" or etype in {"assistant", "agentMessage", "result"}:
            text = entry.get("text") or entry.get("content") or entry.get("result")
            if isinstance(text, str) and text:
                items.append(
                    {
                        "id": item_id,
                        "type": "agentMessage",
                        "phase": str(entry.get("phase", "final_answer")),
                        "text": text,
                    }
                )
    return items


def _normalize_agy_descendants(
    subagents: dict[str, Any], parent_id: str, cwd: Path
) -> list[dict[str, Any]]:
    descendants: list[dict[str, Any]] = []
    for filename, payload in sorted(subagents.items()):
        if not isinstance(payload, dict):
            continue
        child_id = str(
            payload.get("id")
            or payload.get("conversation_id")
            or filename.removesuffix(".json")
        )
        child_status = str(payload.get("status", "completed"))
        if child_status in {"active", "running", "inProgress"}:
            turn_status = "inProgress"
            meta_status = "active"
        elif child_status in {"failed", "error"}:
            turn_status = "failed"
            meta_status = "idle"
        elif child_status in {"interrupted", "cancelled"}:
            turn_status = "interrupted"
            meta_status = "idle"
        else:
            turn_status = "completed"
            meta_status = "idle"
        child_records = (
            payload.get("transcript")
            if isinstance(payload.get("transcript"), list)
            else payload.get("items")
            if isinstance(payload.get("items"), list)
            else []
        )
        child_turn_id = str(payload.get("turn_id") or f"{child_id}-turn-0")
        child_items = _normalize_agy_items(child_records, turn_prefix=child_turn_id)
        if not child_items and isinstance(payload.get("result"), str):
            child_items.append(
                {
                    "id": f"{child_turn_id}-result",
                    "type": "agentMessage",
                    "phase": "final_answer",
                    "text": payload["result"],
                }
            )
        descendants.append(
            {
                "metadata": {
                    "id": child_id,
                    "parentThreadId": str(payload.get("parentThreadId") or parent_id),
                    "cwd": str(payload.get("cwd") or cwd),
                    "status": {"type": meta_status},
                },
                "items": child_items,
                "turns": [
                    {
                        "id": child_turn_id,
                        "status": turn_status,
                        "error": payload.get("error"),
                        "items": child_items,
                    }
                ],
            }
        )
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
        role = rec.get("role")
        etype = rec.get("type")
        status = rec.get("status")
        step = rec.get("step")
        # F3: A new turn start or subsequent user prompt resets prior terminal
        # state so a resumed turn with partial output never inherits Turn 1's
        # `"completed"` status.
        if role == "user" or etype in {"user", "userMessage", "turn.started"}:
            terminal_status = None
            terminal_error = None
            continue
        if (
            rec.get("is_error") is True
            or etype in {"error", "turn.failed"}
            or status in {"failed", "error", "interrupted", "cancelled"}
            or (
                etype in {"result", "turn.completed", "done", "completed"}
                and bool(rec.get("error"))
            )
        ):
            terminal_status = (
                "interrupted" if status in {"interrupted", "cancelled"} else "failed"
            )
            terminal_error = {
                "message": str(
                    rec.get("error") or rec.get("message") or "AGY turn failed"
                )
            }
            if (
                isinstance(rec.get("id"), str)
                and rec["id"]
                and turn_id == default_turn_id
            ):
                turn_id = rec["id"]
        elif (
            etype in {"result", "turn.completed", "done", "completed"}
            or (step == "PLANNER_RESPONSE" and status == "completed")
        ) and status in {None, "completed", "success", "ok"}:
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
        if brain_records:
            all_items.extend(
                _normalize_agy_items(brain_records, turn_prefix=brain_prefix)
            )
        for index, stream in enumerate(parsed_streams):
            tid = stream["turn_id"]
            if tid in seen_turn_ids:
                tid = f"{tid}-{index}"
            seen_turn_ids.add(tid)
            turn_items = _normalize_agy_items(stream["events"], turn_prefix=tid)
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
        collected.get("subagents", {}), conv_id, cwd
    )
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
