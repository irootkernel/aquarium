#!/usr/bin/env python3
"""Submit Aquarium's sealed VM suites through the installed Haepari CLI.

The wrapper persists every request key and exact spec before the first
submission, observes through native blocking calls only, and reconnects an
existing Job from the saved private run directory without ever creating a
replacement Job. It never performs a VM power operation and never installs a
candidate on the host.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import posixpath
import queue
import re
import select
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

import host_bundle

REPOSITORY = Path(__file__).resolve().parents[2]
RUN_SCHEMA = "aquarium.vm-host-run/v1"
ENVELOPE_SCHEMA = "haepari.envelope/v1"
DOCTOR_SCHEMA = "haepari.doctor/v1"
VERDICT_EXITS = {"PASS": 0, "FAIL": 1, "INCOMPLETE": 3, "CANCELLED": 4}
EXIT_VERDICTS = {value: key for key, value in VERDICT_EXITS.items()}
EXIT2_CLASSIFICATIONS = {"RESULT_UNAVAILABLE", "CONFLICT", "INVALID_REQUEST"}
PROBE_KINDS = {"identical-replay", "changed-survivor-replay", "admit-despite-gap"}
KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_EPERM_SETTLE_SECONDS = 0.25
_EPERM_SETTLE_INTERVAL = 0.01
_DEFAULT_STOP_GRACE = 10.0
_DEFAULT_REAP_BOUND = 10.0
_DEFAULT_JOIN_BOUND = 5.0
_SIGNAL_STOP_GRACE = 2.0
_SIGNAL_REAP_BOUND = 2.0
_SIGNAL_JOIN_BOUND = 2.0
# The registered resource-v2 ceilings make 26100 s the longest possible Job
# (prepare 1800 + manual 21600 + collect 900 + cleanup 1800); the tagged queue
# rule requires queue_seconds >= (jobs ahead + 1) * that maximum.
MAX_JOB_SECONDS = 26100
QUEUE_CEILING = 86400
MAX_JOBS_AHEAD = 2


class Refusal(RuntimeError):
    def __init__(self, message: str, *, native: bool = False, exit_code: int = 2):
        super().__init__(message)
        self.native = native
        self.exit_code = exit_code


def save(path: Path, value: Any) -> None:
    descriptor, temporary = tempfile.mkstemp(prefix=".save-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as stream:
            json.dump(value, stream, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def report(kind: str, **payload: Any) -> None:
    print(json.dumps({"kind": kind, **payload}, ensure_ascii=False), flush=True)


class _WrapperSignalInterrupt(BaseException):
    """Raised by the main-thread signal handler so finally blocks unwind."""

    def __init__(self, signum: int) -> None:
        super().__init__(f"wrapper interrupted by signal {signum}")
        self.signum = signum
        self.mutating_interrupted = False
        self.problems: list[str] = []


def _is_mutating_command(args: tuple[str, ...]) -> bool:
    if not args:
        return False
    if args[0] in {"submit", "cancel"}:
        return True
    return args[:2] == ("manual", "complete")


def _leader_exited_unreaped(pid: int) -> bool:
    """True once the leader exited; it stays a zombie, pinning the pgid.

    Raises ChildProcessError when the child is no longer ours to
    observe; that is a reported problem, never confirmed exit.
    """
    result = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    return result is not None and result.si_pid == pid


def _confirm_eperm_zombie_exit(
    pid: int,
    leader_exited_fn: Any,
    *,
    settle_seconds: float = _EPERM_SETTLE_SECONDS,
    poll_interval: float = _EPERM_SETTLE_INTERVAL,
) -> bool:
    """Confirm whether Darwin killpg EPERM is a zombie-only group response.

    Polls leader_exited_fn(pid) over a bounded settle window without reaping.
    Returns True only when the owned child's exit is positively observed.
    ChildProcessError returns False immediately.
    """
    deadline = time.monotonic() + settle_seconds
    while True:
        try:
            if leader_exited_fn(pid):
                return True
        except ChildProcessError:
            return False
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(poll_interval, remaining))


def _signal_group(
    pid: int,
    sig: int,
    problems: list[str],
    *,
    label: str = "observer",
    leader_exited_fn: Any = None,
) -> None:
    """Signal an owned process group while its unreaped leader pins the pgid.

    macOS answers EPERM (not ESRCH) when the only member left is the
    zombie leader; that is "nothing live to signal" only once the leader's
    exit is confirmed within the bounded settle window, otherwise a
    reported problem.
    """
    exited_fn = leader_exited_fn or _leader_exited_unreaped
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        pass
    except PermissionError as error:
        if not _confirm_eperm_zombie_exit(pid, exited_fn):
            problems.append(f"signal {sig} to the {label} group refused: {error}")
    except OSError as error:
        problems.append(f"signal {sig} to the {label} group failed: {error}")


def _stop_process_group(
    process: subprocess.Popen[Any],
    *,
    grace: float = _DEFAULT_STOP_GRACE,
    reap_bound: float = _DEFAULT_REAP_BOUND,
    label: str = "observer",
    signal_group_fn: Any = None,
    leader_exited_fn: Any = None,
    problems: list[str] | None = None,
) -> tuple[int | None, list[str]]:
    """Run bounded SIGTERM -> grace -> SIGKILL -> WNOHANG reap on a group."""
    issues = problems if problems is not None else []
    if process.returncode is not None:
        return process.returncode, issues
    pid = process.pid
    exited_fn = leader_exited_fn or _leader_exited_unreaped
    sig_fn = signal_group_fn or (
        lambda target_pid, sig, out: _signal_group(
            target_pid, sig, out, label=label, leader_exited_fn=exited_fn
        )
    )
    owned = True
    sig_fn(pid, signal.SIGTERM, issues)
    deadline = time.monotonic() + grace
    try:
        while True:
            if exited_fn(pid):
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.05, remaining))
    except ChildProcessError:
        owned = False
        issues.append(f"{label} leader is no longer an owned child")
    returncode: int | None = None
    if owned:
        # Always escalate while the unreaped leader pins the pgid.
        sig_fn(pid, signal.SIGKILL, issues)
        deadline = time.monotonic() + reap_bound
        reaped = False
        try:
            while True:
                waited, status = os.waitpid(pid, os.WNOHANG)
                if waited == pid:
                    returncode = os.waitstatus_to_exitcode(status)
                    process.returncode = returncode
                    reaped = True
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(0.05, remaining))
        except ChildProcessError:
            issues.append(f"{label} leader status unavailable during reap")
        if not reaped and not any("status unavailable" in p for p in issues):
            issues.append(f"{label} leader not reaped within bounds")
    return returncode, issues


def _close_process_pipes(process: subprocess.Popen[Any]) -> list[str]:
    issues: list[str] = []
    for name in ("stdout", "stderr"):
        stream = getattr(process, name, None)
        if stream is not None:
            try:
                stream.close()
            except OSError as error:
                issues.append(f"{name} pipe close failed: {error}")
    return issues


class _ActiveChild:
    def __init__(
        self,
        entry_id: int,
        *,
        kind: str,
        mutating: bool,
        process: subprocess.Popen[Any] | None = None,
        observer: Any = None,
    ) -> None:
        self.entry_id = entry_id
        self.kind = kind
        self.mutating = mutating
        self.process = process
        self.observer = observer
        self.lock = threading.Lock()
        self.torn_down = False


class _ActiveChildRegistry:
    """Thread-safe tracker for in-flight invoke() children and Observers."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._next_id = 0
        self._entries: dict[int, _ActiveChild] = {}
        self._mutating_interrupted = False
        self._teardown_problems: list[str] = []
        self._defer_depth = 0
        self._pending_signum: int | None = None
        self._unwinding = False

    def reset_interrupt_state(self) -> None:
        with self._lock:
            self._mutating_interrupted = False
            self._teardown_problems.clear()
            self._defer_depth = 0
            self._pending_signum = None
            self._unwinding = False

    def handle_signal(self, signum: int) -> bool:
        """Return True if the caller should raise _WrapperSignalInterrupt now.

        Runs exclusively on the main thread inside a Python signal handler;
        never acquires self._lock to avoid self-deadlock when the signal
        interrupts the main thread while it holds self._lock.
        """
        if self._unwinding:
            return False
        if self._defer_depth > 0:
            if self._pending_signum is None:
                self._pending_signum = signum
            return False
        self._pending_signum = None
        self._unwinding = True
        return True

    @contextlib.contextmanager
    def defer_signals(self):
        """Defer raising _WrapperSignalInterrupt until leaving a critical block."""
        if threading.current_thread() is not threading.main_thread():
            yield
            return
        self._defer_depth += 1
        try:
            yield
        finally:
            self._defer_depth -= 1
            if (
                self._defer_depth == 0
                and self._pending_signum is not None
                and not self._unwinding
            ):
                pending = self._pending_signum
                self._pending_signum = None
                self._unwinding = True
                raise _WrapperSignalInterrupt(pending)

    def mark_mutating_interrupted(self) -> None:
        with self._lock:
            self._mutating_interrupted = True

    def record_teardown_problems(self, issues: list[str]) -> None:
        if not issues:
            return
        with self._lock:
            for issue in issues:
                if issue not in self._teardown_problems:
                    self._teardown_problems.append(issue)

    def was_mutating_interrupted(self) -> bool:
        with self._lock:
            return self._mutating_interrupted

    def register_process(
        self, process: subprocess.Popen[Any], *, mutating: bool
    ) -> _ActiveChild:
        with self._lock:
            self._next_id += 1
            entry = _ActiveChild(
                self._next_id,
                kind="mutating" if mutating else "read_only",
                mutating=mutating,
                process=process,
            )
            self._entries[entry.entry_id] = entry
            return entry

    def register_observer(self, observer: Any) -> _ActiveChild:
        with self._lock:
            self._next_id += 1
            entry = _ActiveChild(
                self._next_id,
                kind="read_only",
                mutating=False,
                observer=observer,
            )
            self._entries[entry.entry_id] = entry
            return entry

    def unregister(self, entry: _ActiveChild | None) -> None:
        if entry is None:
            return
        is_reaped = entry.process is not None and entry.process.returncode is not None
        if not entry.torn_down and not is_reaped:
            return
        with self._lock:
            self._entries.pop(entry.entry_id, None)

    def stop_all(
        self,
        *,
        grace: float = _SIGNAL_STOP_GRACE,
        reap_bound: float = _SIGNAL_REAP_BOUND,
        join_bound: float = _SIGNAL_JOIN_BOUND,
    ) -> dict[str, Any]:
        with self._lock:
            entries = list(self._entries.values())
            self._entries.clear()
            mutating_interrupted = self._mutating_interrupted
            problems = list(self._teardown_problems)
        stopped = 0
        for entry in entries:
            if entry.mutating:
                mutating_interrupted = True
                with self._lock:
                    self._mutating_interrupted = True
            if entry.observer is not None:
                problem = entry.observer.stop(
                    grace=grace,
                    reap_bound=reap_bound,
                    join_bound=join_bound,
                )
                stopped += 1
                if problem is not None and problem not in problems:
                    problems.append(problem)
            elif entry.process is not None:
                with entry.lock:
                    if not entry.torn_down:
                        _, issues = _stop_process_group(
                            entry.process,
                            grace=grace,
                            reap_bound=reap_bound,
                            label="invocation",
                        )
                        issues.extend(_close_process_pipes(entry.process))
                        entry.torn_down = True
                        stopped += 1
                        for issue in issues:
                            if issue not in problems:
                                problems.append(issue)
        self.record_teardown_problems(problems)
        return {
            "stopped": stopped,
            "mutating_interrupted": mutating_interrupted,
            "problems": problems,
        }


_ACTIVE_CHILDREN = _ActiveChildRegistry()


def _teardown_invoke_process(
    process: subprocess.Popen[Any],
    entry: _ActiveChild | None,
    *,
    grace: float = _SIGNAL_STOP_GRACE,
    reap_bound: float = _SIGNAL_REAP_BOUND,
) -> list[str]:
    if entry is not None:
        with entry.lock:
            if entry.torn_down:
                return []
            _, issues = _stop_process_group(
                process,
                grace=grace,
                reap_bound=reap_bound,
                label="invocation",
            )
            issues.extend(_close_process_pipes(process))
            entry.torn_down = True
            return issues
    _, issues = _stop_process_group(
        process,
        grace=grace,
        reap_bound=reap_bound,
        label="invocation",
    )
    issues.extend(_close_process_pipes(process))
    return issues


def invoke(
    binary: str,
    *args: str,
    timeout: int = 120,
    mutating: bool = False,
) -> tuple[int, dict[str, Any]]:
    is_mutating = bool(mutating or _is_mutating_command(args))
    process: subprocess.Popen[str] | None = None
    entry: _ActiveChild | None = None
    try:
        with _ACTIVE_CHILDREN.defer_signals():
            process = subprocess.Popen(
                [binary, *args],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=True,
            )
            entry = _ACTIVE_CHILDREN.register_process(process, mutating=is_mutating)
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            issues: list[str] = []
            try:
                with _ACTIVE_CHILDREN.defer_signals():
                    issues = _teardown_invoke_process(process, entry)
                    _ACTIVE_CHILDREN.record_teardown_problems(issues)
            except _WrapperSignalInterrupt as sig_error:
                if is_mutating:
                    sig_error.mutating_interrupted = True
                    _ACTIVE_CHILDREN.mark_mutating_interrupted()
                sig_error.problems.extend(issues)
                raise
            if issues:
                raise Refusal(
                    "Haepari caller deadline expired; teardown incomplete "
                    f"({'; '.join(issues)}); reconnect with the original run "
                    "directory, spec and key"
                ) from None
            raise Refusal(
                "Haepari caller deadline expired; reconnect with the original run "
                "directory, spec and key"
            ) from None
        except BaseException as error:
            issues = _teardown_invoke_process(process, entry)
            _ACTIVE_CHILDREN.record_teardown_problems(issues)
            if isinstance(error, _WrapperSignalInterrupt):
                if is_mutating:
                    error.mutating_interrupted = True
                    _ACTIVE_CHILDREN.mark_mutating_interrupted()
                error.problems.extend(issues)
            raise
    finally:
        _ACTIVE_CHILDREN.unregister(entry)
    returncode = process.returncode
    if returncode is None or returncode < 0:
        raise Refusal(
            "Haepari CLI was interrupted; reconnect with the original run "
            "directory, spec and key"
        )
    try:
        envelope = json.loads(stdout)
    except json.JSONDecodeError:
        raise Refusal(
            "Haepari response unavailable; select a compatible CLI/controller and "
            f"reconnect with the original run directory: {stderr[:400]}"
        ) from None
    if (
        not isinstance(envelope, dict)
        or envelope.get("schema") != ENVELOPE_SCHEMA
        or not isinstance(envelope.get("ok"), bool)
    ):
        raise Refusal(
            "unsupported Haepari response; select a compatible CLI/controller and "
            "retain the original run directory, spec and key"
        )
    payload = envelope.get("data" if envelope["ok"] else "error")
    if not isinstance(payload, dict):
        raise Refusal(
            "malformed Haepari payload; retain the original run directory and key"
        )
    return returncode, envelope


def require_run_dir(raw: str) -> Path:
    run = Path(raw)
    if not run.is_absolute() or run.is_symlink():
        raise Refusal("RUN_DIR must be an absolute physical directory")
    for parent in run.parents:
        if parent.is_symlink():
            raise Refusal("RUN_DIR must not have a symlink ancestor")
    if run.exists():
        info = run.lstat()
        if not stat.S_ISDIR(info.st_mode) or run.is_symlink():
            raise Refusal("RUN_DIR must be a regular directory")
        if stat.S_IMODE(info.st_mode) != 0o700 or info.st_uid != os.geteuid():
            raise Refusal("RUN_DIR must be owned by the current user with mode 0700")
    else:
        run.mkdir(mode=0o700, parents=False)
    return run.resolve()


def load_record(run: Path) -> dict[str, Any]:
    try:
        record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Refusal(
            "saved run.json is unreadable; retain the original run directory and "
            "inspect its keys and specs"
        ) from None
    if not isinstance(record, dict) or record.get("schema") != RUN_SCHEMA:
        raise Refusal(
            "saved run.json has an unsupported shape; retain the original run "
            "directory and inspect its keys and specs"
        )
    return record


def validate_record(record: dict[str, Any], args: Any) -> None:
    supplied_profile = getattr(args, "baseline_profile", None)
    if supplied_profile:
        source = Path(supplied_profile)
        sealed = Path(args.run_dir) / "bundle/profile/stable.json"
        if (
            source != source.resolve()
            or not source.is_file()
            or source.read_bytes() != sealed.read_bytes()
        ):
            raise Refusal("resume requires the original sealed baseline profile")
    supplied_haeryong = getattr(args, "haeryong_adoption_input", None)
    if supplied_haeryong:
        if args.suite != host_bundle.HAERYONG_ADOPTION_SUITE:
            raise Refusal(
                "Haeryong adoption input requires explicit haeryong-adoption selection"
            )
        source = Path(supplied_haeryong)
        inputs_path = Path(args.run_dir) / "bundle/harness/inputs.json"
        try:
            sealed_inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
            sealed_files = sealed_inputs["haeryong_adoption"]["files"]
        except (OSError, ValueError, KeyError, TypeError):
            raise Refusal(
                "resume requires the original sealed Haeryong adoption input"
            ) from None
        if (
            not source.is_absolute()
            or source != source.resolve()
            or not source.is_dir()
            or any(
                (source / rel).is_symlink()
                or not (source / rel).is_file()
                or hashlib.sha256((source / rel).read_bytes()).hexdigest() != digest
                for rel, digest in sealed_files.items()
            )
        ):
            raise Refusal("resume requires the original sealed Haeryong adoption input")
    for key in ("resource", "suite"):
        if record.get(key) != getattr(args, key):
            raise Refusal(
                "resume requires the original resource and suite; select a "
                "new run directory for a new run"
            )
    if args.suite != "all" and record.get("mode") != args.mode:
        raise Refusal("resume requires the original mode; select a new run directory")
    if record.get("source_mode", "committed") != getattr(args, "source", "committed"):
        raise Refusal(
            "resume requires the original source mode; select a new run directory"
        )
    names = record.get("declared_suites")
    entries = record.get("jobs")
    if (
        not isinstance(names, list)
        or not names
        or not all(isinstance(name, str) for name in names)
        or len(set(names)) != len(names)
        or (args.suite != "all" and names != [args.suite])
        or not isinstance(entries, list)
        or len(entries) != len(names)
    ):
        raise Refusal(
            "saved suite/Job membership is incomplete; retain and inspect the "
            "original run and keys"
        )
    keys: set[str] = set()
    job_ids: set[str] = set()
    for index, (name, entry) in enumerate(zip(names, entries)):
        if (
            not isinstance(entry, dict)
            or entry.get("suite") != name
            or entry.get("spec") != f"spec-{index}.json"
            or not isinstance(entry.get("request_key"), str)
            or not KEY_RE.fullmatch(entry["request_key"])
            or entry["request_key"] in keys
            or not isinstance(entry.get("submission_started"), bool)
            or not isinstance(entry.get("spec_sha256"), str)
        ):
            raise Refusal("saved Job binding is invalid; retain the original run")
        keys.add(entry["request_key"])
        if "job_id" in entry:
            if (
                not isinstance(entry["job_id"], str)
                or not KEY_RE.fullmatch(entry["job_id"])
                or entry["job_id"] in job_ids
                or not entry["submission_started"]
            ):
                raise Refusal("saved Job identity is invalid; no aggregate PASS exists")
            job_ids.add(entry["job_id"])


def verify_installation_binding(binary: str, record: dict[str, Any]) -> None:
    """Bind every operation to the recorded installation through the VM-free
    projection; reconnection never requires a guest-reaching probe."""
    waited, envelope = invoke(
        binary,
        "doctor",
        "--projection",
        "--section",
        "queue",
        "--limit",
        "1",
        "--json",
    )
    if waited != 0 or not envelope["ok"]:
        issue = envelope.get("error", {})
        raise Refusal(
            f"cannot confirm the recorded Haepari installation ({issue.get('code')}); "
            "reconnect later with the original run directory"
        )
    projection = envelope.get("data", {})
    installation_id = record.get("installation_id")
    if not observed_installation_id(installation_id):
        raise Refusal("the saved run has no observed Haepari installation identity")
    if projection.get("installation_id") != installation_id:
        raise Refusal(
            "the selected Haepari installation changed; do not replay this key "
            "against another installation"
        )


def observed_installation_id(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value != "unobserved"


def queue_position(binary: str, resource: str) -> int:
    ahead = 0
    cursor: str | None = None
    while True:
        arguments = ["jobs", "list", "--resource", resource, "--state", "queued"]
        if cursor:
            arguments += ["--cursor", cursor]
        waited, envelope = invoke(binary, *arguments, "--json")
        if waited != 0 or not envelope["ok"]:
            raise Refusal(
                "queue position is unobservable; retry submission when the "
                "controller is reachable"
            )
        data = envelope.get("data", {})
        jobs = data.get("jobs")
        if not isinstance(jobs, list):
            raise Refusal("queue inventory is malformed; refuse speculative sizing")
        ahead += len(jobs)
        if not data.get("more"):
            break
        cursor = data.get("next_cursor")
        if not isinstance(cursor, str) or not cursor:
            raise Refusal("queue pagination is truncated; refuse speculative sizing")
    waited, envelope = invoke(binary, "resources", "list", "--json")
    if waited != 0 or not envelope["ok"]:
        raise Refusal(
            "resource occupancy is unobservable; retain the original run and "
            f"follow the native retry policy: {json.dumps(envelope.get('error', {}))}",
            native=True,
            exit_code=waited or 2,
        )
    for row in envelope.get("data", {}).get("resources", []):
        if isinstance(row, dict) and row.get("resource_id") == resource:
            occupancy = row.get("occupancy")
            if isinstance(occupancy, int) and occupancy > 0:
                ahead += 1
            break
    return ahead


def require_queue_budget(queue_seconds: int, ahead: int) -> None:
    if ahead > MAX_JOBS_AHEAD:
        raise Refusal(
            f"{ahead} Jobs are ahead; the queue ceiling never admits a third "
            "waiting Job safely"
        )
    if queue_seconds < (ahead + 1) * MAX_JOB_SECONDS:
        raise Refusal(
            f"queue_seconds {queue_seconds} is below the tagged minimum "
            f"{(ahead + 1) * MAX_JOB_SECONDS} for {ahead} Jobs ahead"
        )
    if queue_seconds > QUEUE_CEILING:
        raise Refusal(f"queue_seconds {queue_seconds} exceeds the 86400 ceiling")


def read_spec(run: Path, entry: dict[str, Any]) -> dict[str, Any]:
    path = run / entry["spec"]
    if path.parent != run or path.is_symlink() or not path.is_file():
        raise Refusal("saved spec is missing; preserve this run for inspection")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["spec_sha256"]:
        raise Refusal(
            "the saved spec changed; preserve this run instead of constructing a "
            "new request"
        )
    spec = json.loads(raw)
    if not isinstance(spec, dict) or spec.get("resource_id") is None:
        raise Refusal("saved spec is malformed; preserve the original run")
    return spec


def submit_suite(
    binary: str, run: Path, record: dict[str, Any], entry: dict[str, Any], args: Any
) -> None:
    if entry.get("job_id"):
        # Reconnect observes the saved Job natively; a deliberate identical
        # same-key replay is a labelled probe, never the reconnect path.
        report("reconnect", suite=entry["suite"], job_id=entry["job_id"])
        return
    if not entry["submission_started"]:
        ahead = queue_position(binary, args.resource)
        require_queue_budget(read_spec(run, entry)["deadlines"]["queue_seconds"], ahead)
        entry["submission_started"] = True
        save(run / "run.json", record)
    waited, envelope = invoke(
        binary,
        "submit",
        "--spec",
        str(run / entry["spec"]),
        "--request-key",
        entry["request_key"],
        "--json",
        mutating=True,
    )
    if waited != 0 or not envelope["ok"]:
        issue = envelope.get("error", {})
        guidance = (
            "correct the declaration and select a new empty run directory; retain "
            "this original run for inspection"
            if issue.get("code") == "INVALID_REQUEST"
            else "retain this run directory without changing its key and follow the "
            "error retry policy"
        )
        raise Refusal(
            f"submission refused; {guidance}: {json.dumps(issue)[:600]}",
            native=True,
            exit_code=waited or 2,
        )
    receipt = envelope.get("data", {})
    job_id = receipt.get("job_id")
    if not isinstance(job_id, str) or not KEY_RE.fullmatch(job_id):
        raise Refusal("malformed Job receipt; retain the original spec and key")
    if entry.get("job_id") and entry["job_id"] != job_id:
        raise Refusal("replay returned a different Job; preserve the original run")
    entry["job_id"] = job_id
    save(run / "run.json", record)
    report("admission", suite=entry["suite"], job_id=job_id)


def classify_wait(
    waited: int, envelope: dict[str, Any]
) -> tuple[str, int, dict[str, Any]]:
    if envelope["ok"]:
        verdict = envelope.get("data", {}).get("final_verdict")
        expected = VERDICT_EXITS.get(verdict)
        if expected is None or waited != expected:
            raise Refusal(
                "terminal verdict and CLI exit disagree; no aggregate PASS exists"
            )
        return verdict, waited, envelope.get("data", {})
    issue = envelope.get("error", {})
    code = issue.get("code")
    if waited == 5:
        return "PENDING", 5, issue
    if waited == 2 and code in EXIT2_CLASSIFICATIONS:
        return "UNAVAILABLE", 2, issue
    if waited == 6:
        return "UNKNOWN", 6, issue
    raise Refusal(
        f"observation failed without a verdict ({code}); preserve the original "
        "run and reconcile the same key",
        native=True,
        exit_code=waited or 2,
    )


class Observer:
    """A `haepari events --follow` child in its own session, read without
    blocking (the reference observer lifecycle).

    Ownership is established at the first allocation: the pipe is created
    non-blocking before the spawn, a spawn failure closes both ends, the
    parent write end is closed right after a successful spawn, and a
    reader-start failure runs the full teardown before re-raising.
    """

    def __init__(self, arguments: list[str]) -> None:
        self.records: queue.Queue[str | None] = queue.Queue()
        self.stop_event = threading.Event()
        self.process: subprocess.Popen | None = None
        self.read_fd: int | None = None
        self.reader: threading.Thread | None = None
        self.returncode: int | None = None
        self._stop_lock = threading.Lock()
        self._registry_handle: _ActiveChild | None = None
        read_fd, write_fd = os.pipe()
        try:
            os.set_blocking(read_fd, False)
            with _ACTIVE_CHILDREN.defer_signals():
                self.process = subprocess.Popen(
                    arguments,
                    stdout=write_fd,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self._registry_handle = _ACTIVE_CHILDREN.register_observer(self)
        except BaseException:
            os.close(read_fd)
            os.close(write_fd)
            raise
        # The child holds its own copy; the parent never writes.
        os.close(write_fd)
        self.read_fd = read_fd
        try:
            self.reader = threading.Thread(
                target=self._read, args=(read_fd,), daemon=True
            )
            self.reader.start()
        except BaseException:
            self.reader = None
            self.stop()  # tears the group down and closes the fd
            raise

    def _read(self, fd: int) -> None:
        pending = bytearray()
        try:
            while not self.stop_event.is_set():
                ready, _, _ = select.select([fd], [], [], 0.2)
                if not ready:
                    continue
                try:
                    chunk = os.read(fd, 65536)
                except (BlockingIOError, InterruptedError):
                    continue
                except OSError:
                    break
                if not chunk:
                    break
                pending += chunk
                while b"\n" in pending:
                    line, _, rest = pending.partition(b"\n")
                    self.records.put(line.decode("utf-8", errors="replace"))
                    pending = bytearray(rest)
        finally:
            self.records.put(None)

    def _leader_exited_unreaped(self, pid: int) -> bool:
        """True once the leader exited; it stays a zombie, pinning the pgid.

        Raises ChildProcessError when the child is no longer ours to
        observe; that is a reported problem, never confirmed exit.
        """
        return _leader_exited_unreaped(pid)

    def _signal_group(self, pid: int, sig: int, problems: list[str]) -> None:
        """Signal the owned group while its unreaped leader pins the id.

        macOS answers EPERM (not ESRCH) when the only member left is the
        zombie leader; that is "nothing live to signal" once the leader's
        exit is confirmed within the bounded settle window, otherwise a
        reported problem.
        """
        _signal_group(
            pid,
            sig,
            problems,
            label="observer",
            leader_exited_fn=self._leader_exited_unreaped,
        )

    def stop(
        self,
        *,
        grace: float = _DEFAULT_STOP_GRACE,
        reap_bound: float = _DEFAULT_REAP_BOUND,
        join_bound: float = _DEFAULT_JOIN_BOUND,
    ) -> str | None:
        """Run the one teardown sequence; return None on verified teardown.

        Stop event, group SIGTERM, bounded unreaped waitid poll, always
        group SIGKILL while the unreaped leader pins the pgid, bounded
        WNOHANG reap loop, bounded reader join, then close the read fd only
        once the reader has exited. Any problem is returned verbatim.
        """
        with self._stop_lock:
            problems: list[str] = []
            completed = False
            self.stop_event.set()
            try:
                process = self.process
                if process is not None and self.returncode is None:
                    returncode, _ = _stop_process_group(
                        process,
                        grace=grace,
                        reap_bound=reap_bound,
                        label="observer",
                        signal_group_fn=self._signal_group,
                        leader_exited_fn=self._leader_exited_unreaped,
                        problems=problems,
                    )
                    if returncode is not None:
                        self.returncode = returncode
                if self.reader is not None:
                    self.reader.join(timeout=join_bound)
                    if self.reader.is_alive():
                        problems.append("reader thread did not terminate")
                if self.read_fd is not None and (
                    self.reader is None or not self.reader.is_alive()
                ):
                    try:
                        os.close(self.read_fd)
                    except OSError as error:
                        problems.append(f"read end close failed: {error}")
                    self.read_fd = None
                completed = True
            finally:
                if completed:
                    handle = self._registry_handle
                    self._registry_handle = None
                    if handle is not None:
                        handle.torn_down = True
                        _ACTIVE_CHILDREN.unregister(handle)
            return "; ".join(problems) or None


def follow_to_awaiting(
    binary: str, job_id: str, budget: int
) -> dict[str, Any] | str | None:
    """Reach manual readiness through the native blocking event stream.

    The Observer owns the process, pipe, reader and teardown; this
    function keeps only the record parsing, the classification and the
    reconnect policy. A permanent error (parsed error code, or a known
    exit-2 condition) returns the error dictionary as a terminal
    classification; only transport loss without `end` or an exit-6
    uncertainty resumes with `--after`.
    """
    deadline = time.monotonic() + budget
    cursor: int | None = None
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            report("observer-stopped-locally", job_id=job_id, reason="budget")
            return None
        arguments = [binary, "events", job_id, "--follow", "--json"]
        if cursor is not None:
            arguments += ["--after", str(cursor)]
        observer = Observer(arguments)
        found: dict[str, Any] | None = None
        stream_error: dict[str, Any] | None = None
        saw_end = False
        budget_expired = False
        reader_eof = False
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    budget_expired = True
                    break
                try:
                    line = observer.records.get(timeout=min(remaining, 1.0))
                except queue.Empty:
                    continue
                if line is None:
                    reader_eof = True
                    break
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if record.get("schema") != "haepari.observer/v1":
                    continue
                kind = record.get("type")
                events = record.get("events") or {}
                next_cursor = events.get("next_cursor")
                if isinstance(next_cursor, int):
                    cursor = next_cursor
                elif isinstance(record.get("cursor"), int):
                    cursor = record["cursor"]
                if kind == "error":
                    stream_error = dict(record.get("error") or {})
                    break
                if kind == "end":
                    saw_end = True
                    break
                snapshot = events.get("snapshot") or {}
                if snapshot.get("job_state") == "awaiting_manual":
                    found = snapshot
                    break
        finally:
            reason = (
                "readiness"
                if found is not None
                else "error"
                if stream_error is not None
                else "end"
                if saw_end
                else "budget"
                if budget_expired
                else "eof"
                if reader_eof
                else None
            )
            # One stop sequence for readiness, budget, error, end, EOF and
            # read-error alike; abnormal unwind (e.g. signal) uses bounded
            # signal-teardown limits.
            if reason is None:
                problem = observer.stop(
                    grace=_SIGNAL_STOP_GRACE,
                    reap_bound=_SIGNAL_REAP_BOUND,
                    join_bound=_SIGNAL_JOIN_BOUND,
                )
            else:
                problem = observer.stop()
            if reason is not None:
                report("observer-stopped-locally", job_id=job_id, reason=reason)
            if problem is not None:
                report(
                    "observer-teardown-incomplete",
                    job_id=job_id,
                    problem=problem,
                )
        final_exit = observer.returncode
        if (
            observer.read_fd is not None
            or (observer.reader is not None and observer.reader.is_alive())
            or problem is not None
        ):
            # Teardown failed: never reconnect or report readiness with an
            # unverified observer lifecycle in this invocation.
            return {
                "code": "OBSERVER_TEARDOWN_INCOMPLETE",
                "exit": final_exit,
                "problem": problem,
            }
        if stream_error is not None:
            stream_error["exit"] = final_exit
            code = stream_error.get("code")
            if code not in {"TRANSPORT_UNCERTAIN", "STORAGE_UNAVAILABLE"} and (
                final_exit != 6
            ):
                # A permanent known error is a terminal classification.
                return stream_error
            report("event-stream-error", job_id=job_id, error=stream_error)
            continue
        if found is not None:
            return found
        if saw_end:
            return None
        if budget_expired:
            return None
        if final_exit in (0, 6):
            if final_exit == 0:
                report("event-stream-resumed", job_id=job_id, after=cursor)
            else:
                report(
                    "event-stream-uncertain",
                    job_id=job_id,
                    after=cursor,
                    exit=final_exit,
                )
            continue
        # A nonzero exit without a parsed error record and without `end`:
        # a known exit-2 condition is terminal; other losses resume.
        if final_exit == 2:
            return {"code": "STREAM_EXIT_2", "exit": final_exit}
        report("event-stream-resumed", job_id=job_id, after=cursor, exit=final_exit)


def manual_hold(
    binary: str, entry: dict[str, Any], args: Any, receipt: dict[str, Any]
) -> None:
    report(
        "manual-hold",
        suite=entry["suite"],
        job_id=entry["job_id"],
        state=receipt.get("job_state"),
        revision=receipt.get("job_revision"),
        scenario=(
            "finalize the Mulgae evidence and use host_wrapper.py submit-complete"
            if entry["suite"] == host_bundle.MULGAE.SUITE
            else "stage case evidence in the Job's declared output paths, finish "
            "consumer cleanup and verify its inventory, then submit the closed "
            "haepari.manual-result/v1 record through: "
            f"{args.haepari} manual complete {entry['job_id']} --input <record.json> "
            f"--expected-revision <n> --json"
        ),
    )


def wait_for_suite(
    binary: str, entry: dict[str, Any], args: Any
) -> tuple[str, int, dict[str, Any]]:
    step = str(args.wait_timeout)
    rounds = 0
    while rounds < args.wait_rounds:
        rounds += 1
        waited, envelope = invoke(
            binary,
            "wait",
            entry["job_id"],
            "--timeout",
            f"{step}s",
            "--json",
            timeout=args.wait_timeout + 60,
        )
        outcome, code, detail = classify_wait(waited, envelope)
        if outcome != "PENDING":
            return outcome, code, detail
        if entry.get("mode", "auto") != "manual":
            continue
        snapshot = follow_to_awaiting(
            binary, entry["job_id"], max(args.wait_timeout, 30)
        )
        if (
            isinstance(snapshot, dict)
            and snapshot.get("code") == "OBSERVER_TEARDOWN_INCOMPLETE"
        ):
            # Teardown failed: do not reconnect or report readiness in this
            # invocation; the observer was not provably stopped.
            report(
                "follow-teardown-incomplete",
                suite=entry["suite"],
                job_id=entry["job_id"],
                code=snapshot["code"],
                problem=snapshot.get("problem"),
            )
            return "UNKNOWN", 2, snapshot
        if isinstance(snapshot, dict) and snapshot.get("code"):
            # Terminal follow error: report UNKNOWN with the native error,
            # never PENDING.
            report(
                "follow-terminal-error",
                suite=entry["suite"],
                job_id=entry["job_id"],
                error=snapshot,
            )
            return "UNKNOWN", 2, snapshot
        if isinstance(snapshot, dict):
            manual_hold(binary, entry, args, snapshot)
            return "PENDING", 5, {"job_state": "awaiting_manual"}
    report(
        "wait-rounds-exhausted",
        job_id=entry.get("job_id"),
        note="observation stays PENDING; reconnect with the original run directory",
    )
    return "PENDING", 5, {}


def _allowed_export_path(path: str) -> bool:
    """Haepari's export files[] paths are exactly output.log, artifacts/<p>
    or recovery-<...>, mirroring the native client's rule."""
    return (
        path == "output.log"
        or (path.startswith("artifacts/") and len(path) > len("artifacts/"))
        or (path.startswith("recovery-") and len(path) > len("recovery-"))
    )


def _valid_artifact_path(path: str) -> bool:
    """Haepari's native artifact-path validity: a clean relative POSIX path
    without traversal, backslashes, NUL or surrogate code points."""
    return (
        bool(path)
        and path not in {".", ".."}
        and not path.startswith("/")
        and not path.startswith("../")
        and "\\" not in path
        and "\x00" not in path
        and not any("\ud800" <= character <= "\udfff" for character in path)
        and posixpath.normpath(path) == path
    )


def _safe_export_file(destination: Path, relative: str) -> bool:
    """No symlink anywhere on the consumed path: the export directory, every
    intermediate directory (lstat) and the leaf regular file."""
    current = Path(destination)
    parts = relative.split("/")
    try:
        if stat.S_ISLNK(os.lstat(current).st_mode):
            return False
        for part in parts[:-1]:
            current = current / part
            if not stat.S_ISDIR(os.lstat(current).st_mode):
                return False
        return stat.S_ISREG(os.lstat(current / parts[-1]).st_mode)
    except (OSError, ValueError):
        return False


def _valid_listed_entry(item: Any) -> bool:
    """A files[] or result.artifacts[] entry: a dict with string path and
    digest, and an integer size_bytes that is never a bool."""
    return (
        isinstance(item, dict)
        and isinstance(item.get("path"), str)
        and isinstance(item.get("sha256"), str)
        and re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", item["sha256"]) is not None
        and isinstance(item.get("size_bytes"), int)
        and not isinstance(item.get("size_bytes"), bool)
        and item["size_bytes"] >= 0
    )


def _verify_manual_case_originals(
    directory,
    manifest,
    case_receipts,
    baseline,
    digest,
    *,
    suite,
    strip_env_keys=("aquarium", "podway_release"),
):
    records = manifest.get("members")
    if (
        manifest.get("schema") != "aquarium.vm-evidence-archive/v1"
        or manifest.get("archive") != "originals.tar"
        or manifest.get("archive_present") is not True
        or manifest.get("sha256") != digest
        or manifest.get("missing_required") != []
        or not isinstance(records, list)
        or len(records) > 256
    ):
        return False
    prefix = f"results/{suite}/originals/"
    expected = {}
    for row in records:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("path"), str)
            or not row["path"].startswith(prefix)
            or posixpath.normpath(row["path"]) != row["path"]
            or row["path"] in expected
            or type(row.get("size")) is not int
            or row["size"] < 0
            or not isinstance(row.get("sha256"), str)
            or re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is None
        ):
            return False
        expected[row["path"]] = (row["size"], row["sha256"])
    if (
        manifest.get("required") != sorted(expected)
        or sum(size for size, _ in expected.values()) > 64 * 1024 * 1024
    ):
        return False

    receipts = {prefix + case + ".json": body for case, body in case_receipts.items()}
    receipts[prefix + "released-baseline.json"] = {
        key: value for key, value in baseline.items() if key not in set(strip_env_keys)
    }
    referenced = set()
    try:
        with tarfile.open(directory / "originals.tar", "r:") as archive:
            seen = set()
            for member in archive:
                name = member.name
                if not member.isfile() or name not in expected or name in seen:
                    return False
                seen.add(name)
                size, pin = expected[name]
                if member.size != size:
                    return False
                with archive.extractfile(member) as raw:
                    if name in receipts:
                        body = raw.read()
                        if (
                            hashlib.sha256(body).hexdigest() != pin
                            or json.loads(body) != receipts[name]
                        ):
                            return False
                        for observation in receipts[name]["observations"].values():
                            for ref in observation["evidence"]:
                                if expected.get(ref["path"]) != (
                                    ref["bytes"],
                                    ref["sha256"],
                                ):
                                    return False
                                referenced.add(ref["path"])
                    elif hashlib.file_digest(raw, "sha256").hexdigest() != pin:
                        return False
            return seen == expected.keys() == (receipts.keys() | referenced)
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError):
        return False


def _verify_manual_case_outputs(
    destination: Path,
    required_outputs: list[str],
    declared: dict[str, dict[str, Any]],
    consumed: dict[str, Any],
    terminal: dict[str, Any],
    *,
    suite: str,
    sealed_candidate: dict[str, Any] | None = None,
) -> bool:
    """Reconcile a manual-case suite's frozen evidence with native-collected bytes."""
    prefix = f"results/{suite}/"
    receipts = {
        "prepared.json",
        "fixture.json",
        "released-baseline.json",
        "candidate.json",
    }
    archives = {
        "originals.tar": "archive_sha256",
        "originals.manifest.json": "manifest_sha256",
    }
    final = {"stage-evidence.json", "consumer-cleanup.json", "inventories.json"}
    case_paths = set(required_outputs) - {
        prefix + name for name in receipts | archives.keys() | final | {"result.json"}
    }

    def matches(pins, names):
        return (
            isinstance(pins, dict)
            and pins.keys() == names
            and all(
                prefix + name in declared
                and pin == declared[prefix + name]["sha256"].removeprefix("sha256:")
                for name, pin in pins.items()
            )
        )

    def receipt(name):
        path = prefix + name
        raw = (destination / "artifacts" / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != declared[path]["sha256"].removeprefix(
            "sha256:"
        ):
            return None
        return json.loads(raw)

    pins = consumed.get("evidence_sha256")
    if not matches(pins, final):
        return False
    try:
        stage = receipt("stage-evidence.json")
        cleanup = receipt("consumer-cleanup.json")
    except (OSError, ValueError):
        return False
    job = consumed.get("job")
    if (
        not isinstance(stage, dict)
        or not isinstance(cleanup, dict)
        or not isinstance(job, dict)
        or job.get("job_id") != terminal["job_id"]
        or any(
            key not in consumed
            or stage.get(key) != consumed[key]
            or cleanup.get(key) != consumed[key]
            for key in (
                "job",
                "candidate",
                "fixture",
                "fixture_sha256",
                "profile_sha256",
            )
        )
        or cleanup.get("stage_evidence_sha256") != pins["stage-evidence.json"]
        or not matches(stage.get("receipts"), receipts)
    ):
        return False
    archive_pins = stage.get("originals")
    if (
        not isinstance(archive_pins, dict)
        or archive_pins.keys() != set(archives.values())
        or not matches(
            {name: archive_pins[key] for name, key in archives.items()}, archives.keys()
        )
    ):
        return False
    cases = stage.get("cases")
    if (
        not isinstance(cases, dict)
        or not cases
        or {prefix + name + ".json" for name in cases} != case_paths
    ):
        return False
    fixture_root = consumed["fixture"]
    if (
        not isinstance(fixture_root, str)
        or not fixture_root.startswith("/")
        or posixpath.normpath(fixture_root) != fixture_root
        or not fixture_root.endswith(f"/fixtures/{suite}")
        or consumed.get("fixture_paths")
        != {
            "released": f"{fixture_root}/released",
            "generation_2": f"{fixture_root}/gen2",
        }
    ):
        return False
    expected = {
        key: consumed[key]
        for key in (
            "job",
            "candidate",
            "fixture",
            "fixture_paths",
            "fixture_sha256",
            "profile_sha256",
        )
    }
    selectable = suite in host_bundle.SELECTED_HOST.SUITES
    if selectable:
        if not sealed_candidate:
            return False
        requested = sealed_candidate.get("requested_host")
        lease = terminal.get("lease_generation")
        profile = sealed_candidate.get("profile_sha256")
        if (
            type(lease) is not int
            or lease <= 0
            or job.get("lease_generation") != str(lease)
            or not isinstance(profile, str)
            or not re.fullmatch(r"[0-9a-f]{64}", profile)
            or consumed["profile_sha256"] != profile
        ):
            return False
        if requested not in host_bundle.SUPPORTED_GUEST_HOSTS or any(
            doc.get("requested_host") != requested for doc in (consumed, stage, cleanup)
        ):
            return False
        if not host_bundle.SELECTED_HOST.LIVE_CHECKS[suite].keys() <= cases.keys():
            return False
        expected["requested_host"] = requested
    states = set()
    case_receipts = {}
    for name, row in cases.items():
        if (
            not isinstance(row, dict)
            or row.keys() != {"outcome", "sha256"}
            or row["outcome"] not in ("pass", "fail", "incomplete", "unobserved")
            or not matches({name + ".json": row["sha256"]}, {name + ".json"})
        ):
            return False
        states.add(row["outcome"])
        try:
            body = receipt(name + ".json")
        except (OSError, ValueError, KeyError):
            return False
        bound = {**expected, "case": name, "outcome": row["outcome"]}
        if (
            not isinstance(body, dict)
            or any(body.get(key) != value for key, value in bound.items())
            or row["outcome"] == "unobserved"
            and body != bound
        ):
            return False
        if row["outcome"] != "unobserved":
            if selectable and not host_bundle.SELECTED_HOST.valid_turn(
                suite, body, requested
            ):
                return False
            case_receipts[name] = body
    strip_env_keys = {
        host_bundle.FOUR_HOST_SUITE: ("aquarium", "hosts"),
        host_bundle.HAERYONG_ADOPTION_SUITE: ("aquarium", "haeryong_baseline"),
        host_bundle.SELECTED_HOST.SUITE: ("aquarium",),
    }.get(suite, ("aquarium", "podway_release"))
    try:
        # Check the four frozen receipts by their semantic names.
        prepared = receipt("prepared.json")
        fixture = receipt("fixture.json")
        baseline = receipt("released-baseline.json")
        candidate = receipt("candidate.json")
        inventories = receipt("inventories.json")
        manifest = receipt("originals.manifest.json")
        for row in (stage, cleanup, prepared, fixture, baseline, candidate):
            if not isinstance(row, dict) or any(
                row.get(key) != value for key, value in expected.items()
            ):
                return False
        if (
            not isinstance(manifest, dict)
            or not isinstance(inventories, dict)
            or inventories.get("before") != prepared.get("inventory")
            or inventories.get("candidate") != candidate.get("inventory")
            or prepared.get("aquarium") != baseline.get("aquarium")
            or not _verify_manual_case_originals(
                destination / "artifacts" / prefix,
                manifest,
                case_receipts,
                baseline,
                archive_pins["archive_sha256"],
                suite=suite,
                strip_env_keys=strip_env_keys,
            )
        ):
            return False
        if selectable:
            prep_aq = prepared.get("aquarium")
            cand_aq = candidate.get("aquarium")
            if requested in host_bundle.SELECTED_HOST.CONFIG_ENV:
                config_root = sealed_candidate.get("config_root")
                explicit = sealed_candidate.get("config_explicit")
                if (
                    not config_root
                    or type(explicit) is not bool
                    or any(
                        not isinstance(aq, dict)
                        or aq.get("config_root") != config_root
                        or aq.get("config_explicit") is not explicit
                        for aq in (prep_aq, cand_aq)
                    )
                ):
                    return False
            if (
                not isinstance(prep_aq, dict)
                or prep_aq.get("primary_host") != requested
                or not prep_aq.get("host_version")
                or not isinstance(cand_aq, dict)
                or cand_aq.get("primary_host") != requested
                or cand_aq.get("host_version") != prep_aq["host_version"]
                or cand_aq.get("version")
                != sealed_candidate["development_version"].removeprefix("v")
                or not sealed_candidate.get("host_artifact_sha256")
                or cand_aq.get("artifact_sha256")
                != sealed_candidate["host_artifact_sha256"]
            ):
                return False
        if suite == host_bundle.HAERYONG_ADOPTION_SUITE:
            required_surface_keys = {
                "local_bin_haeryong",
                "shared_use_haeryong",
                "shared_stack_diagram",
                "claude_use_haeryong",
                "claude_stack_diagram",
                "launch_agents_haeryong",
                "app_support_haeryong",
            }
            required_payload_keys = (
                "haeryong_version",
                "archive_sha256",
                "skill_sha256",
                "stack_diagram_version",
                "stack_diagram_tree_sha256",
            )
            prep_hr = prepared.get("haeryong_baseline")
            base_hr = baseline.get("haeryong_baseline")
            cand_payload = candidate.get("haeryong_payload")
            if (
                not isinstance(prep_hr, dict)
                or set(prep_hr) != required_surface_keys
                or not isinstance(base_hr, dict)
                or set(base_hr) != required_surface_keys
                or prep_hr != base_hr
                or not isinstance(cand_payload, dict)
                or set(cand_payload) != set(required_payload_keys)
                or any(
                    not isinstance(cand_payload.get(k), str) or not cand_payload[k]
                    for k in required_payload_keys
                )
            ):
                return False
            expected_payload = (
                sealed_candidate.get("haeryong_payload")
                if isinstance(sealed_candidate, dict)
                else None
            )
            if (
                not isinstance(expected_payload, dict)
                or set(expected_payload) != set(required_payload_keys)
                or any(
                    not isinstance(expected_payload.get(k), str)
                    or not expected_payload[k]
                    for k in required_payload_keys
                )
                or cand_payload != expected_payload
            ):
                return False
        if cleanup.get("consumer_cleanup") == "verified":
            if cleanup.get("aquarium") != baseline.get("aquarium") or inventories.get(
                "after"
            ) != inventories.get("before"):
                return False
            if suite == "four-host-qualification":
                if prepared.get("hosts") != baseline.get("hosts") or cleanup.get(
                    "hosts"
                ) != baseline.get("hosts"):
                    return False
            elif suite == host_bundle.HAERYONG_ADOPTION_SUITE:
                cleanup_hr = cleanup.get("haeryong_baseline")
                if (
                    not isinstance(cleanup_hr, dict)
                    or set(cleanup_hr) != required_surface_keys
                    or cleanup_hr != baseline["haeryong_baseline"]
                ):
                    return False
            elif not selectable and any(
                cleanup["podway_tools"][key] != baseline["podway_release"][key]
                for key in ("binary_sha256", "skill_tree_sha256")
            ):
                return False
    except (OSError, ValueError, KeyError, TypeError):
        return False
    restoration = cleanup.get("consumer_cleanup")
    if (
        restoration not in ("verified", "unverified")
        or consumed.get("consumer_cleanup") != restoration
    ):
        return False
    expected_outcome = (
        "fail"
        if restoration == "unverified" or "fail" in states
        else "pass"
        if states == {"pass"}
        else "incomplete"
    )
    return consumed.get("outcome") == expected_outcome and (
        terminal.get("final_verdict") != "PASS" or expected_outcome == "pass"
    )


def _podway_baseline_restored(run, results, sealed, consumed, native):
    """Verify the baseline-only restoration using exported phase and inventory bytes."""

    def document(name):
        return json.loads((results / name).read_text())

    try:
        baseline = document("prepared.json")
        cleanup = document("consumer-cleanup.json")
        inventories = document("inventories.json")["inventories"]
        job = {
            "job_id": native["job_id"],
            "lease_generation": str(native["lease_generation"]),
        }
        seal = sealed["input"]
        bundle = host_bundle.MULGAE.physical(seal["root"])
        profile = "profile/stable.json"
        if (
            bundle != run / "bundle"
            or profile not in seal["selected_files"]
            or host_bundle.tree_sha256(bundle, seal["selected_files"])
            != seal["inventory_digest"]
        ):
            return False
        stable = host_bundle.MULGAE.file_digest(bundle, profile)
        keys = {
            "job": job,
            "suite": "podway-upgrade",
            "candidate_sha": sealed["git_sha"],
            "stable_profile_sha256": stable,
            "candidate_profile_sha256": sealed["environment"]["profile_digest"],
        }
        if any(
            row.get(key) != value
            for row in (baseline, cleanup)
            for key, value in keys.items()
        ):
            return False
        for receipt, phase in ((baseline, "before"), (cleanup, "post_cleanup")):
            inventory = inventories[phase]
            if (
                inventory["phase"] != phase
                or inventory["profile_digest"] != stable
                or inventory["entries"] != receipt["inventory"]
            ):
                return False
        baseline_skills, cleanup_skills = baseline["skills"], cleanup["skills"]

        def rules(skills):
            [row] = [row for row in skills["scopes"] if row["scope"] == "codex-rules"]
            return row

        return (
            baseline["phase"] == "prepare"
            and cleanup["phase"] == "consumer-cleanup"
            and cleanup["inventory"] == baseline["inventory"]
            and cleanup["consumer_cleanup"]
            == consumed["consumer_cleanup"]
            == "verified"
            and cleanup["candidate_verification"]
            == consumed["candidate_verification"]
            == "unobserved"
            and baseline_skills["effective_configuration"]
            == cleanup_skills["effective_configuration"]
            and rules(baseline_skills) == rules(cleanup_skills)
            and all(
                baseline["tools"][key] == cleanup["tools"][key]
                for key in (
                    "binary_sha256",
                    "skill_tree_sha256",
                    "paired_skill_tree_sha256",
                )
            )
        )
    except (OSError, KeyError, ValueError, TypeError, host_bundle.TreeDigestError):
        return False


def _verify_export(
    destination: Path,
    entry: dict[str, Any],
    required_outputs: list[str],
    sealed_candidate: dict[str, Any],
    terminal_result: dict[str, Any],
) -> tuple[bool, dict[str, Any] | None] | None:
    """Return the partial flag and verified suite result for an intact export."""
    destination = Path(destination)
    try:
        if not _safe_export_file(destination, "manifest.json"):
            return None
        manifest = json.loads((destination / "manifest.json").read_text())
        if not _safe_export_file(destination, "result.json"):
            return None
        exported_result = json.loads((destination / "result.json").read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(manifest, dict):
        return None
    result = manifest.get("result")
    files = manifest.get("files")
    if (
        manifest.get("schema") != "haepari.artifact-manifest/v1"
        or manifest.get("job_id") != entry.get("job_id")
        or not isinstance(result, dict)
        or result.get("schema") not in ("haepari.result/v1", "haepari.result/v2")
        or result.get("job_id") != entry.get("job_id")
        or not isinstance(files, list)
        or exported_result != result
        or result != terminal_result
    ):
        return None
    listed: dict[str, dict[str, Any]] = {}
    lowered: set[str] = set()
    for item in files:
        if not _valid_listed_entry(item):
            return None
        path = item["path"]
        if path.casefold() in lowered or not _allowed_export_path(path):
            return None
        lowered.add(path.casefold())
        listed[path] = item
    for path, item in listed.items():
        if not _valid_artifact_path(path):
            return None
        if not _safe_export_file(destination, path):
            return None
        try:
            content = (destination / path).read_bytes()
        except (OSError, ValueError):
            return None
        if len(content) != item["size_bytes"] or hashlib.sha256(
            content
        ).hexdigest() != item["sha256"].removeprefix("sha256:"):
            return None
    artifacts = result.get("artifacts", [])
    if not isinstance(artifacts, list):
        return None
    declared: dict[str, dict[str, Any]] = {}
    declared_lowered: set[str] = set()
    for item in artifacts:
        if not _valid_listed_entry(item):
            return None
        path = item["path"]
        if path.casefold() in declared_lowered or not _valid_artifact_path(path):
            return None
        declared_lowered.add(path.casefold())
        declared[path] = item
    # Every declared artifact must be delivered: files[] carries it under
    # artifacts/<path> with the same size and digest, required or not.
    for path, item in declared.items():
        listed_item = listed.get(f"artifacts/{path}")
        if listed_item is None:
            return None
        if (
            item["size_bytes"] != listed_item["size_bytes"]
            or item["sha256"] != listed_item["sha256"]
        ):
            return None
    logs = result.get("logs", [])
    gaps = result.get("evidence_gaps", [])
    if not isinstance(logs, list) or not isinstance(gaps, list):
        return None
    missing_guest_log = (
        result.get("final_verdict") == "INCOMPLETE"
        and result.get("evidence_completeness") == "partial"
        and "output.log" not in listed
        and not os.path.lexists(destination / "output.log")
        and any(
            isinstance(gap, dict)
            and gap.get("path") == "output.log"
            and gap.get("reason") == "guest_log_uncollected"
            for gap in gaps
        )
    )
    if "output.log" not in listed and not missing_guest_log:
        return None
    declared_logs: dict[str, dict[str, Any]] = {}
    logs_lowered: set[str] = set()
    for item in logs:
        if not _valid_listed_entry(item):
            return None
        path = item["path"]
        if (
            path.casefold() in logs_lowered
            or not _valid_artifact_path(path)
            or not _allowed_export_path(path)
        ):
            return None
        logs_lowered.add(path.casefold())
        declared_logs[path] = item
    # An explicitly uncollected guest log can retain its native declaration.
    for path, item in declared_logs.items():
        listed_item = listed.get(path)
        if listed_item is None:
            if path == "output.log" and missing_guest_log:
                continue
            return None
        if (
            item["size_bytes"] != listed_item["size_bytes"]
            or item["sha256"] != listed_item["sha256"]
        ):
            return None
    # Closed mapping: each delivery is accepted when any membership holds —
    # a declared result.logs path (wherever it lives, even under
    # artifacts/), an artifacts/<p> delivery of a declared artifact, or a
    # recovery-<...> entry whose schema this Task never observed (prefix,
    # digest and size only). When a path satisfies more than one membership,
    # the agreement loops above already hold both declarations to the one
    # delivered file.
    for path in listed:
        if path in declared_logs:
            continue
        if path.startswith("artifacts/") and path[len("artifacts/") :] in declared:
            continue
        if path.startswith("recovery-"):
            continue
        return None
    for required in required_outputs:
        if not _valid_artifact_path(required):
            return None
    missing_outputs = set(required_outputs) - declared.keys()
    suite = entry["suite"]
    baseline_only = (
        suite in {"podway-upgrade", host_bundle.HERDR_RUNTIMES.SUITE}
        and missing_outputs == {f"results/{suite}/candidate.json"}
        and result["schema"] == "haepari.result/v2"
        and result.get("final_verdict") in {"INCOMPLETE", "FAIL"}
        and result.get("evidence_completeness") == "partial"
        and type(result.get("lease_generation")) is int
        and result["lease_generation"] > 0
        and any(
            isinstance(gap, dict)
            and gap.get("path") in missing_outputs
            and gap.get("reason") == "required_output_absent"
            for gap in gaps
        )
        and not os.path.lexists(destination / "artifacts" / next(iter(missing_outputs)))
    )
    if missing_outputs and not baseline_only:
        if (
            entry["suite"] == host_bundle.HERDR_RUNTIMES.SUITE
            and result["schema"] == "haepari.result/v2"
            and result.get("final_verdict") == "INCOMPLETE"
            and result.get("evidence_completeness") == "partial"
            and "output.log" in declared_logs
            and "output.log" in listed
            and missing_outputs
            <= {
                gap["path"]
                for gap in gaps
                if isinstance(gap, dict)
                and isinstance(gap.get("path"), str)
                and gap.get("reason") == "required_output_absent"
            }
            and all(
                not os.path.lexists(destination / "artifacts" / path)
                for path in missing_outputs
            )
        ):
            return True, None
        return (True, None) if missing_guest_log else None
    # The consumed suite result is read only as one of the already-verified
    # listed files.
    consumed_relative = f"artifacts/results/{entry['suite']}/result.json"
    if consumed_relative not in listed:
        return (True, None) if missing_guest_log else None
    try:
        consumed = json.loads((destination / consumed_relative).read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(consumed, dict):
        return None
    if consumed.get("suite") != entry["suite"]:
        return None
    candidate = consumed.get("candidate")
    if not isinstance(candidate, dict):
        return None
    if not all(
        candidate.get(key) == sealed_candidate.get(key)
        for key in ("git_sha", "development_version", "artifact_tree_sha256")
    ):
        return None
    if candidate.get("source_mode", "committed") != sealed_candidate.get(
        "source_mode", "committed"
    ):
        return None
    if (
        isinstance(sealed_candidate.get("payload_tree_sha256"), str)
        and "payload_tree_sha256" in candidate
        and candidate.get("payload_tree_sha256")
        != sealed_candidate["payload_tree_sha256"]
    ):
        return None
    if (
        baseline_only
        and suite == "podway-upgrade"
        and not _podway_baseline_restored(
            destination.parent,
            destination / "artifacts/results/podway-upgrade",
            sealed_candidate,
            consumed,
            result,
        )
    ):
        return None
    if entry["suite"] in {
        "squad-channel",
        host_bundle.FOUR_HOST_SUITE,
        *host_bundle.SELECTED_HOST.SUITES,
    } and not _verify_manual_case_outputs(
        destination,
        required_outputs,
        declared,
        consumed,
        terminal_result,
        suite=entry["suite"],
        sealed_candidate=sealed_candidate,
    ):
        return None
    if entry["suite"] == host_bundle.HERDR_RUNTIMES.SUITE:
        try:
            if (
                candidate.get("base_commit") != candidate["git_sha"]
                or (
                    candidate.get("source_mode", "committed") != "worktree"
                    and candidate.get("dirty_harness_snapshot") is not False
                )
                or type(result.get("lease_generation")) is not int
                or result["lease_generation"] <= 0
            ):
                return None
            binding = {
                "job": {
                    "job_id": result["job_id"],
                    "lease_generation": str(result["lease_generation"]),
                },
                "candidate": candidate,
                "profile_sha256": sealed_candidate["environment"]["profile_digest"],
            }
            if not host_bundle.HERDR_RUNTIMES.verify_export(
                destination / "artifacts" / f"results/{entry['suite']}",
                binding,
                consumed,
                required_outputs,
                result,
            ):
                return None
        except (OSError, KeyError, ValueError, TypeError, tarfile.TarError):
            return None
    if entry["suite"] == host_bundle.MULGAE.SUITE:
        try:
            exported_job = consumed["job"]
            profile = sealed_candidate["environment"]
            if (
                required_outputs is None
                or set(required_outputs)
                != {
                    f"results/mulgae-adoption/{name}"
                    for name in host_bundle.MULGAE.OUTPUTS
                }
                or exported_job
                != {
                    "job_id": result["job_id"],
                    "lease_generation": str(result["lease_generation"]),
                }
                or consumed["profile_id"] != profile["profile_id"]
                or consumed["profile_sha256"] != profile["profile_digest"]
            ):
                return None
            actual = host_bundle.MULGAE.verify_final_outputs(
                destination / "artifacts/results/mulgae-adoption", consumed
            )
            if result.get("final_verdict") == "PASS" and (
                actual != "pass" or missing_guest_log
            ):
                return None
        except (OSError, KeyError, ValueError, TypeError, tarfile.TarError):
            return None
    return missing_guest_log or baseline_only, consumed


def export_results(
    binary: str,
    run: Path,
    entry: dict[str, Any],
    required_outputs: list[str],
    sealed_candidate: dict[str, Any],
    terminal_result: dict[str, Any],
) -> dict[str, Any] | None:
    base = run / f"export-{entry['suite']}"
    destination = base
    ordinal = 1
    while destination.exists():
        verified = _verify_export(
            destination, entry, required_outputs, sealed_candidate, terminal_result
        )
        if verified is not None:
            partial, suite_result = verified
            report(
                "export-reuse",
                suite=entry["suite"],
                destination=str(destination),
                partial=partial,
            )
            return suite_result
        ordinal += 1
        destination = run / f"export-{entry['suite']}-r{ordinal}"
    waited, envelope = invoke(
        binary,
        "export",
        entry["job_id"],
        "--to",
        str(destination),
        "--json",
        timeout=300,
    )
    if waited != 0 or not envelope["ok"]:
        report(
            "export-unavailable",
            suite=entry["suite"],
            error=envelope.get("error", {}),
        )
        return None
    verified = _verify_export(
        destination, entry, required_outputs, sealed_candidate, terminal_result
    )
    if verified is None:
        report(
            "export-unverified",
            suite=entry["suite"],
            destination=str(destination),
        )
        return None
    partial, suite_result = verified
    report(
        "export", suite=entry["suite"], destination=str(destination), partial=partial
    )
    return suite_result


def settle_suite_result(
    binary: str,
    run: Path,
    record: dict[str, Any],
    entry: dict[str, Any],
    outcome: str,
    code: int,
    detail: dict[str, Any],
) -> tuple[str, int]:
    entry["observation"] = {
        "outcome": outcome,
        "final_verdict": detail.get("final_verdict"),
        "workload_outcome": detail.get("workload_outcome"),
        "evidence_completeness": detail.get("evidence_completeness"),
        "cleanup_outcome": detail.get("cleanup_outcome"),
        "consumer_cleanup": (
            detail.get("consumer_cleanup")
            if isinstance(detail.get("consumer_cleanup"), str)
            else "unobserved"
        ),
    }
    if isinstance(detail.get("evidence_gaps"), list):
        entry["observation"]["evidence_gaps"] = detail["evidence_gaps"]
    save(run / "run.json", record)
    suite_result = None
    if outcome in VERDICT_EXITS and entry.get("job_id"):
        spec = read_spec(run, entry)
        required_outputs = spec["workload"]["required_outputs"]
        binding = record.get("installation_binding", {})
        sealed_candidate = {
            "git_sha": binding.get("candidate_git_sha"),
            "source_mode": binding.get(
                "source_mode", record.get("source_mode", "committed")
            ),
            "development_version": binding.get("development_version"),
            "artifact_tree_sha256": binding.get("artifact_tree_sha256"),
        }
        if isinstance(binding.get("payload_tree_sha256"), str):
            sealed_candidate["payload_tree_sha256"] = binding["payload_tree_sha256"]
        if entry["suite"] in {
            host_bundle.MULGAE.SUITE,
            host_bundle.HERDR_RUNTIMES.SUITE,
            "podway-upgrade",
        }:
            sealed_candidate["environment"] = spec["environment"]
        if entry["suite"] == "podway-upgrade":
            sealed_candidate["input"] = spec.get("input")
        if entry["suite"] in host_bundle.SELECTED_HOST.SUITES:
            inputs_path = run / "bundle/harness/inputs.json"
            sealed_payload: dict[str, Any] = {}
            try:
                sealed_inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                sealed_inputs = None
            environment = spec["workload"]["environment"]
            requested = environment.get("AQUARIUM_GUEST_HOST")
            sealed_candidate["profile_sha256"] = spec["environment"]["profile_digest"]
            config_env = host_bundle.SELECTED_HOST.CONFIG_ENV.get(requested)
            if (
                isinstance(sealed_inputs, dict)
                and sealed_inputs.get("requested_host") == requested
                and (
                    not config_env
                    or (
                        ("config_root" in sealed_inputs) == (config_env in environment)
                        and sealed_inputs.get("config_root")
                        == environment.get(config_env)
                    )
                )
            ):
                digests = sealed_inputs.get("host_artifact_tree_sha256")
                if (
                    isinstance(digests, dict)
                    and requested in host_bundle.SUPPORTED_GUEST_HOSTS
                ):
                    sealed_candidate["requested_host"] = requested
                    sealed_candidate["host_artifact_sha256"] = digests.get(requested)
                    if config_env:
                        sealed_candidate["config_explicit"] = config_env in environment
                        sealed_candidate["config_root"] = environment.get(
                            config_env, str(Path(environment["HOME"]) / f".{requested}")
                        )
            if isinstance(sealed_inputs, dict) and isinstance(
                sealed_inputs.get("haeryong_adoption"), dict
            ):
                haeryong_meta = sealed_inputs["haeryong_adoption"]
                sealed_payload = {
                    key: haeryong_meta.get(key)
                    for key in (
                        "haeryong_version",
                        "archive_sha256",
                        "skill_sha256",
                        "stack_diagram_version",
                        "stack_diagram_tree_sha256",
                    )
                }
            sealed_candidate["haeryong_payload"] = sealed_payload
        suite_result = export_results(
            binary, run, entry, required_outputs, sealed_candidate, detail
        )
    consumer = "unverified"
    if suite_result is not None:
        value = suite_result.get("consumer_cleanup")
        if value in ("verified", "failed"):
            consumer = value
        if suite_result.get("candidate_verification") in (
            "observed",
            "unobserved",
            "failed",
        ):
            entry["observation"]["candidate_verification"] = suite_result[
                "candidate_verification"
            ]
    entry["observation"]["consumer_cleanup"] = consumer
    if consumer != "verified" and outcome == "PASS":
        entry["observation"]["acceptance"] = "blocked"
        outcome, code = "ACCEPTANCE-BLOCKED", 3
    save(run / "run.json", record)
    report("result", suite=entry["suite"], **entry["observation"])
    return outcome, code


def cancel_run(binary: str, run: Path, record: dict[str, Any], args: Any) -> int:
    verify_installation_binding(binary, record)
    pending = [entry for entry in record["jobs"] if entry.get("job_id")]
    if not pending:
        raise Refusal("cancellation needs an existing admitted Job in this run")
    outcome, code = "PENDING", 5
    for entry in pending:
        saved = entry.get("cancellation")
        if saved is None:
            waited, envelope = invoke(
                binary, "inspect", entry["job_id"], "--json", timeout=60
            )
            if waited != 0 or not envelope["ok"]:
                raise Refusal("cannot inspect the Job before cancellation")
            # The real inspect envelope nests the receipt: data.receipt.
            data = envelope.get("data")
            receipt = data.get("receipt") if isinstance(data, dict) else None
            revision = (
                receipt.get("job_revision") if isinstance(receipt, dict) else None
            )
            if not isinstance(revision, int) or isinstance(revision, bool):
                raise Refusal("the Job receipt carries no job_revision")
            saved = {
                "expected_revision": revision,
                "request_key": entry["request_key"],
                "state": "prepared",
            }
            entry["cancellation"] = saved
            save(run / "run.json", record)
        if saved.get("state") in {"prepared", "prepared-uncertain"}:
            # Byte-identical replay: the persisted revision and key are reused.
            waited, envelope = invoke(
                binary,
                "cancel",
                entry["job_id"],
                "--expected-revision",
                str(saved["expected_revision"]),
                "--request-key",
                saved["request_key"],
                "--json",
                mutating=True,
            )
            if envelope["ok"]:
                saved.update(
                    {"state": "acknowledged", "response": envelope.get("data")}
                )
                save(run / "run.json", record)
            else:
                issue = envelope.get("error", {})
                code = issue.get("code")
                if code in {"STALE_REVISION", "CONFLICT"}:
                    saved.update({"state": "refused", "error": issue})
                    save(run / "run.json", record)
                    report(
                        "cancel-refused",
                        suite=entry["suite"],
                        job_id=entry["job_id"],
                        error=issue,
                        note="the refused cancellation never reports cancelled; "
                        "the terminal disposition follows",
                    )
                elif waited == 6 or code in {
                    "TRANSPORT_UNCERTAIN",
                    "STORAGE_UNAVAILABLE",
                }:
                    # Uncertain outcome: keep the original payload for
                    # byte-identical replay or native reconciliation.
                    saved.update({"state": "prepared-uncertain", "error": issue})
                    save(run / "run.json", record)
                    report(
                        "cancel-uncertain",
                        suite=entry["suite"],
                        job_id=entry["job_id"],
                        error=issue,
                        note="the cancellation outcome is uncertain; the "
                        "original payload is retained for replay",
                    )
                else:
                    saved.update({"state": "prepared", "error": issue})
                    save(run / "run.json", record)
                    raise Refusal(
                        f"cancellation failed ({code}); the Job continues and "
                        "the payload is retained for replay",
                        native=True,
                        exit_code=waited or 2,
                    )
        outcome, code, detail = wait_for_suite(binary, entry, args)
        native_outcome = outcome
        outcome, code = settle_suite_result(
            binary, run, record, entry, outcome, code, detail
        )
        report(
            "cancel-settled",
            suite=entry["suite"],
            job_id=entry["job_id"],
            cancellation=entry["cancellation"].get("state"),
            outcome=native_outcome,
        )
    report("aggregate", status=outcome, run_dir=str(run))
    return code


def run_probe(binary: str, run: Path, record: dict[str, Any], args: Any) -> int:
    verify_installation_binding(binary, record)
    # Persist the probe classification before the deliberate submit so an
    # existing run keeps its probe-class marking even if the probe fails.
    if not record.get("probe_class"):
        record["probe_class"] = True
        save(run / "run.json", record)
    entry = next(item for item in record["jobs"] if item.get("job_id"))
    if args.probe == "identical-replay":
        waited, envelope = invoke(
            binary,
            "submit",
            "--spec",
            str(run / entry["spec"]),
            "--request-key",
            entry["request_key"],
            "--json",
            mutating=True,
        )
        replayed = envelope.get("data", {}).get("job_id") if envelope["ok"] else None
        observation = {
            "probe": "identical-replay",
            "ok": bool(envelope["ok"] and replayed == entry["job_id"]),
            "cli_exit": waited,
            "error": envelope.get("error"),
        }
    else:
        target = run / "bundle/harness/tests/vm/recipes/guest_entry.sh"
        if target.is_symlink() or not target.is_file():
            raise Refusal("probe needs a sealed harness input to mutate")
        with target.open("ab") as stream:
            stream.write(b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        waited, envelope = invoke(
            binary,
            "submit",
            "--spec",
            str(run / entry["spec"]),
            "--request-key",
            entry["request_key"],
            "--json",
            mutating=True,
        )
        code = envelope.get("error", {}).get("code")
        observation = {
            "probe": "changed-survivor-replay",
            "ok": bool(not envelope["ok"] and code == "CONFLICT"),
            "cli_exit": waited,
            "error": envelope.get("error"),
        }
    # Retain every probe observation on the entry, in order.
    entry.setdefault("probe_observations", []).append(observation)
    save(run / "run.json", record)
    report("probe", **observation)
    return 0 if observation["ok"] else 2


def check_mulgae_verifier(binary, run, spec, receipt, workspace):
    """Bind the SSH route to the native preparation and the original input seal."""
    job_id = receipt["job_id"]
    waited, response = invoke(binary, "events", job_id, "--limit", "1000", "--json")
    try:
        batch = response["data"]
        current = batch["snapshot"]
        preparations = [
            event["payload"]["workspace"]
            for event in batch["events"]
            if event["kind"] == "manual_preparation_stopped"
            and event["job_id"] == job_id
            and event["payload"]["backend"] == "utm-macos"
        ]
        if (
            waited
            or not response["ok"]
            or any(
                receipt[key] != current[key]
                for key in ("job_id", "job_revision", "job_state", "lease_generation")
            )
            or not preparations
            or preparations[-1] != workspace
            or not workspace.endswith(f"/{job_id}/workspace")
        ):
            raise ValueError("native manual workspace or revision differs")
        seal = spec["input"]
        admission = receipt["admission"]
        if (
            admission["input_digest"].removeprefix("sha256:")
            != seal["inventory_digest"]
            or admission["resource_id"] != spec["resource_id"]
            or admission["environment_profile_id"] != spec["environment"]["profile_id"]
            or admission["environment_profile_digest"].removeprefix("sha256:")
            != spec["environment"]["profile_digest"]
            or current["admission"] != admission
        ):
            raise ValueError(
                "native Job admission differs from the saved verifier seal"
            )
        bundle = host_bundle.MULGAE.physical(seal["root"])
        if (
            bundle != run / "bundle"
            or host_bundle.tree_sha256(bundle, seal["selected_files"])
            != seal["inventory_digest"]
        ):
            raise ValueError("original verifier input seal differs")
        files = {
            name: host_bundle.MULGAE.file_digest(bundle, name)
            for name in seal["selected_files"]
            if name.startswith("harness/tests/vm/recipes/")
            or name == "harness/inputs.json"
        }
        if (
            not {
                "harness/tests/vm/recipes/guest_entry.sh",
                "harness/tests/vm/recipes/guest_main.py",
                "harness/tests/vm/recipes/mulgae_adoption.py",
                "harness/inputs.json",
            }
            <= files.keys()
        ):
            raise ValueError("original verifier files are missing from the seal")
        return files
    except (
        KeyError,
        ValueError,
        OSError,
        TypeError,
        host_bundle.TreeDigestError,
    ) as error:
        raise Refusal(
            "cannot bind the native Job workspace and sealed verifier"
        ) from error


def verify_mulgae_guest(args, spec, files):
    """Use the operator's existing pinned guest route for one read-only phase."""
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@-]*", args.guest_ssh_target):
        raise Refusal("select the existing pinned guest SSH target")
    if not args.guest_workspace.startswith("/"):
        raise Refusal("select the native absolute guest workspace")
    host_bundle.MULGAE.relative(args.guest_workspace.removeprefix("/"))
    environment = spec["workload"]["environment"]
    assignments = " ".join(
        shlex.quote(f"{key}={value}") for key, value in environment.items()
    )
    workspace = shlex.quote(args.guest_workspace)
    verifier = Path("harness/tests/vm/recipes")
    sealed_paths = {verifier}
    pin_checks = []
    for name, digest in sorted(files.items()):
        relative = Path(host_bundle.MULGAE.relative(name))
        if relative.is_relative_to(verifier):
            sealed_paths.add(relative)
            sealed_paths.update(
                parent for parent in relative.parents if parent.is_relative_to(verifier)
            )
        directory = shlex.quote(f"{args.guest_workspace}/{relative.parent}")
        quoted = shlex.quote(name)
        pin_checks.extend(
            (
                f'test "$(cd -P {directory} && /bin/pwd -P)" = {directory}',
                f"test -f {quoted} && test ! -L {quoted} || exit 2",
                f"printf '%s  %s\\n' {digest} {quoted} | /usr/bin/shasum -a 256 -c -s",
            )
        )
    allowed = " -o ".join(
        "-path " + shlex.quote(re.sub(r"([\\*?\[\]])", r"\\\1", path.as_posix()))
        for path in sorted(sealed_paths)
    )
    command = (
        "set -eu\n"
        f"cd -P {workspace}\n"
        f'test "$(/bin/pwd -P)" = {workspace}\n' + "\n".join(pin_checks) + "\n"
        f"unexpected=$(/usr/bin/find {verifier} ! \\( {allowed} \\) -print)\n"
        'test -z "$unexpected" || exit 2\n'
        "test -f operator-parent-context.json\n"
        "test ! -L operator-parent-context.json\n"
        "parent=$(/bin/cat operator-parent-context.json)\n"
        "cd harness\n"
        f'exec /usr/bin/env -i {assignments} HAEPARI_PARENT_CONTEXT="$parent" '
        "/bin/sh tests/vm/recipes/guest_entry.sh --suite mulgae-adoption "
        "--phase verify-completion\n"
    )
    return subprocess.run(
        [
            "ssh",
            "-T",
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "ConnectTimeout=10",
            "--",
            args.guest_ssh_target,
            "/bin/sh",
            "-s",
        ],
        input=command,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


def mulgae_manual_events(binary, receipt):
    job_id = receipt["job_id"]
    after = 0
    while True:
        try:
            code, envelope = invoke(
                binary,
                "events",
                job_id,
                "--after",
                str(after),
                "--limit",
                "1000",
                "--json",
            )
        except Refusal:
            return
        if code or not envelope["ok"]:
            return
        page = envelope["data"]
        snapshot = page.get("snapshot", {})
        if (
            snapshot.get("job_id") != job_id
            or type(snapshot.get("job_revision")) is not int
            or snapshot["job_revision"] < receipt["job_revision"]
        ):
            return
        for event in page.get("events") or []:
            if event.get("job_id") == job_id:
                yield event
        cursor = page.get("next_cursor")
        if not page.get("more") or type(cursor) is not int or cursor <= after:
            return
        after = cursor


def reconcile_mulgae_completion(binary, run, record, previous, receipt, result):
    name = previous.get("input", "mulgae-manual-completion.json")
    job_id = receipt["job_id"]
    if name != Path(name).name:
        raise Refusal("saved completion input path differs")
    raw = host_bundle.MULGAE.read(run, name)[0]
    if host_bundle.MULGAE.digest(raw) != previous["input_sha256"]:
        raise Refusal("saved completion input bytes differ")
    canon = host_bundle.MULGAE.canonical
    saved = canon(host_bundle.MULGAE.document(raw))
    reasons = set()
    for event in mulgae_manual_events(binary, receipt):
        body = event.get("payload", {})
        kind = event.get("kind")
        if kind == "manual_completed" and canon(body) == saved:
            previous.update(
                state="acknowledged",
                observed_job_state=receipt["job_state"],
                completion_event_cursor=event.get("cursor"),
            )
            save(run / "run.json", record)
            report(
                "manual-complete-reconciled",
                job_id=job_id,
                job_state=receipt["job_state"],
            )
            return 0
        if kind in {"manual_aborted", "manual_abandonment_intent"}:
            reasons.add(body.get("reason"))
        elif kind == "cancel_requested" and body.get("before_outcome") is True:
            reasons.add("manual_cancelled")
    native_verdict = receipt.get("verdict")
    if result.get("job_id") == job_id:
        reasons.add(result.get("reason"))
        native_verdict = result.get("final_verdict") or native_verdict
    if "manual_deadline" in reasons:
        status, fallback = "deadline-expired", 3
    elif "manual_cancelled" in reasons or native_verdict == "CANCELLED":
        status, fallback = "cancelled", 4
    else:
        status, fallback = "job-advanced", 2
    exit_code = VERDICT_EXITS.get(native_verdict) or fallback
    previous.update(
        state=status,
        observed_job_state=receipt["job_state"],
        native_verdict=native_verdict,
        exit_code=exit_code,
    )
    save(run / "run.json", record)
    report(
        "manual-completion-unconfirmed",
        job_id=job_id,
        state=status,
        native_verdict=native_verdict,
    )
    return exit_code


def submit_mulgae_completion(binary, run, record, args):
    jobs = record.get("jobs", [])
    if len(jobs) != 1 or record.get("suite") != host_bundle.MULGAE.SUITE:
        raise Refusal("completion requires the original Mulgae adoption run")
    entry = jobs[0]
    if (
        entry.get("suite") != host_bundle.MULGAE.SUITE
        or entry.get("mode") != "manual"
        or not entry.get("job_id")
    ):
        raise Refusal("completion requires an admitted Mulgae manual Job")
    spec = read_spec(run, entry)
    if spec.get("suite") != host_bundle.MULGAE.SUITE or spec.get("mode") != "manual":
        raise Refusal("saved spec is not the original Mulgae manual Job")
    waited, response = invoke(binary, "inspect", entry["job_id"], "--json")
    receipt = response.get("data", {}).get("receipt", {})
    if waited or not response.get("ok") or receipt.get("job_id") != entry["job_id"]:
        raise Refusal("native Mulgae Job receipt unavailable")
    previous = entry.get("mulgae_manual_completion")
    revision = receipt.get("job_revision")
    lease = receipt.get("lease_generation")
    state = receipt.get("job_state")
    if type(revision) is not int or not isinstance(state, str) or not state:
        raise Refusal("native Mulgae Job revision or state unavailable")
    if previous is not None:
        if previous["state"] == "acknowledged":
            report("manual-complete-already-acknowledged", job_id=entry["job_id"])
            return 0
        if state != "awaiting_manual" and revision >= previous["revision"]:
            return reconcile_mulgae_completion(
                binary,
                run,
                record,
                previous,
                receipt,
                response["data"].get("result") or {},
            )
        latest_hold = {"revision": revision, "lease_generation": lease}
        if (
            any(previous[key] != value for key, value in latest_hold.items())
            and previous.get("renew_at") != latest_hold
        ):
            previous["state"] = "renewal-required"
            previous["renew_at"] = latest_hold
            save(run / "run.json", record)
            raise Refusal(
                "native revision or lease changed; renew the guest completion admission"
            )
    if state != "awaiting_manual" or type(lease) is not int or lease <= 0:
        raise Refusal("native Mulgae Job is not held for this completion")
    files = check_mulgae_verifier(binary, run, spec, receipt, args.guest_workspace)
    try:
        probe = verify_mulgae_guest(args, spec, files)
    except (OSError, subprocess.TimeoutExpired):
        probe = None
    if probe is None or probe.returncode == 255:
        # Network-only failures never advance admission or amend any guest receipt.
        with (run / "mulgae-completion-transport.jsonl").open(
            "a", encoding="utf-8"
        ) as stream:
            stream.write(
                json.dumps(
                    {
                        "job_id": entry["job_id"],
                        "lease_generation": lease,
                        "revision": revision,
                        "retryable": True,
                        "reason": "guest_verification_transport_unavailable",
                    }
                )
                + "\n"
            )
        raise Refusal("guest verification transport unavailable; retry on the same Job")
    refusal_generation = None
    try:
        evidence = host_bundle.MULGAE.document(probe.stdout.encode())
        if evidence.get("binding", {}).get("job") == {
            "job_id": entry["job_id"],
            "lease_generation": str(lease),
        }:
            generation = evidence.get("generation")
            if isinstance(generation, str) and re.fullmatch(
                r"[0-9a-f]{32}", generation
            ):
                refusal_generation = generation
        if probe.returncode:
            raise ValueError("guest preflight refused")

        template = evidence["template"]
        bind = evidence["binding"]
        admitted = evidence["admission"]
        profile = spec["environment"]
        candidate = record["installation_binding"]
        expected_job = {"job_id": entry["job_id"], "lease_generation": str(lease)}
        generation = admitted["generation"]
        if not re.fullmatch(r"[0-9a-f]{32}", generation):
            raise ValueError("guest admission generation is invalid")
        for path in run.glob("mulgae-completion-refusal-*.json"):
            original = host_bundle.MULGAE.document(path.read_bytes())
            if (
                original["job_id"] == entry["job_id"]
                and original["lease_generation"] == lease
                and original.get("admission_generation") == generation
            ):
                raise ValueError("refresh the refused guest admission before retrying")
        if (
            probe.returncode
            or evidence["status"] != "verified"
            or bind["job"] != expected_job
            or bind["profile_id"] != profile["profile_id"]
            or bind["profile_sha256"] != profile["profile_digest"]
            or bind["candidate"]["git_sha"] != candidate["candidate_git_sha"]
            or bind["candidate"]["artifact_tree_sha256"]
            != candidate["artifact_tree_sha256"]
            or bind["candidate"]["development_version"]
            != candidate["development_version"]
            or admitted["binding"] != bind
            or host_bundle.MULGAE.digest(host_bundle.MULGAE.canonical(template) + b"\n")
            != host_bundle.MULGAE.sha_pin(admitted["template_sha256"])
            or template.keys()
            != {"schema", "job_id", "profile_id", "profile_digest", "scenarios"}
            or template["schema"] != "haepari.manual-result/v1"
            or template["job_id"] != entry["job_id"]
            or template["profile_id"] != profile["profile_id"]
            or template["profile_digest"] != profile["profile_digest"]
            or sorted(row["id"] for row in template["scenarios"])
            != sorted(spec["manual"]["required_scenarios"])
        ):
            raise ValueError("guest admission or template binding differs")
    except (KeyError, ValueError, TypeError, AttributeError) as error:
        save(
            run / f"mulgae-completion-refusal-{time.time_ns()}.json",
            {
                "job_id": entry["job_id"],
                "lease_generation": lease,
                "revision": revision,
                "admission_generation": refusal_generation,
                "reason": "guest_completion_precondition_unverified",
            },
        )
        raise Refusal(
            "guest did not verify current settlement, custody and completion"
        ) from error
    if not args.observer.strip() or any(ord(char) < 32 for char in args.observer):
        raise Refusal("an authorized observer label is required")
    completion = {
        **template,
        "installation_id": record["installation_id"],
        "expected_revision": revision,
        "observer": args.observer,
    }
    path = run / (
        previous.get("input", "mulgae-manual-completion.json")
        if previous
        else "mulgae-manual-completion.json"
    )
    if previous and previous["state"] == "submission-uncertain":
        raw = host_bundle.MULGAE.read(run, path.name)[0]
        if (
            host_bundle.MULGAE.digest(raw) != previous["input_sha256"]
            or host_bundle.MULGAE.document(raw) != completion
        ):
            raise Refusal("the exact saved completion cannot be replayed")
    else:
        if previous:
            if generation == previous["admission_generation"]:
                raise Refusal(
                    "renew the guest completion admission before the new revision"
                )
            raw = host_bundle.MULGAE.read(run, path.name)[0]
            if host_bundle.MULGAE.digest(raw) != previous["input_sha256"]:
                raise Refusal("the previous completion bytes differ")
            path = run / f"mulgae-manual-completion-r{revision}-l{lease}.json"
        save(path, completion)
        entry["mulgae_manual_completion"] = {
            "revision": revision,
            "lease_generation": lease,
            "admission_generation": generation,
            "state": "submission-uncertain",
            "input": path.name,
            "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        save(run / "run.json", record)
    waited, response = invoke(
        binary,
        "manual",
        "complete",
        entry["job_id"],
        "--input",
        str(path),
        "--expected-revision",
        str(revision),
        "--json",
        mutating=True,
    )
    if waited or not response.get("ok"):
        raise Refusal("native completion not acknowledged; inspect the original Job")
    if response.get("data", {}).get("job_id") != entry["job_id"]:
        raise Refusal("native completion receipt names another Job")
    entry["mulgae_manual_completion"]["state"] = "acknowledged"
    save(run / "run.json", record)
    report("manual-complete", job_id=entry["job_id"], revision=revision)
    return 0


def submit_completion_command():
    parser = argparse.ArgumentParser(prog="host_wrapper.py submit-complete")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--guest-ssh-target", required=True)
    parser.add_argument("--guest-workspace", required=True)
    parser.add_argument("--observer", required=True)
    args = parser.parse_args(sys.argv[2:])
    if os.environ.get("HAEPARI_PARENT_CONTEXT"):
        raise Refusal("Mulgae completion submission requires the host context")
    run = require_run_dir(args.run_dir)
    if not (run / "run.json").is_file():
        raise Refusal("completion requires the original run")
    binary = shutil.which(os.environ.get("HAEPARI", ""))
    if not binary:
        raise Refusal("select the installed Haepari CLI")
    lock = os.open(run / "caller.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock, "a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Refusal("another caller owns the original run") from None
        record = load_record(run)
        if record.get("controller_home") != os.environ.get("HAEPARI_HOME"):
            raise Refusal("select the original Haepari controller home")
        verify_installation_binding(binary, record)
        return submit_mulgae_completion(binary, run, record, args)


def _run_main() -> int:
    if sys.argv[1:2] == ["submit-complete"]:
        return submit_completion_command()
    args = parse_arguments()
    if os.environ.get("HAEPARI_PARENT_CONTEXT"):
        raise Refusal("the host wrapper cannot enqueue from a managed guest context")
    if not args.haepari or not args.resource or not args.run_dir:
        raise Refusal("HAEPARI, RESOURCE and RUN_DIR are required")
    controller_home = os.environ.get("HAEPARI_HOME", "")
    if not Path(controller_home).is_absolute():
        raise Refusal("HAEPARI_HOME must select an absolute controller root")
    binary = shutil.which(args.haepari)
    if binary is None:
        raise Refusal("PREREQUISITE_UNAVAILABLE: select an installed Haepari CLI")
    args.haepari = str(Path(binary).resolve())
    run = require_run_dir(args.run_dir)
    report("run", run_dir=str(run))
    lock = os.open(run / "caller.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock, "a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Refusal("another caller owns this run; reconnect after it exits")
        saved = run / "run.json"
        if saved.exists():
            record = load_record(run)
            validate_record(record, args)
            if args.cancel:
                return cancel_run(args.haepari, run, record, args)
            verify_installation_binding(args.haepari, record)
            if args.probe in {"identical-replay", "changed-survivor-replay"}:
                return run_probe(args.haepari, run, record, args)
        else:
            if any(path.name != "caller.lock" for path in run.iterdir()):
                raise Refusal(
                    "unfinished run preparation is retained; inspect it and select "
                    "a new empty run directory"
                )
            if not args.guest_context:
                raise Refusal(
                    "GUEST_CONTEXT is mandatory for a live submission; supply the "
                    "private guest context file"
                )
            waited, envelope = invoke(
                args.haepari, "doctor", "--resource", args.resource, "--json"
            )
            gap_observation = None
            if args.probe == "admit-despite-gap":
                # Record the very gap this probe admits despite: the CLI
                # exit, the envelope's ok, readiness, each gap's code and
                # message, and the error envelope when ok is false.
                doctor_data = envelope.get("data", {}) if envelope.get("ok") else {}
                gap_observation = {
                    "probe": "admit-despite-gap",
                    "doctor_exit": waited,
                    "doctor_ok": bool(envelope.get("ok")),
                    "ready": bool(doctor_data.get("ready")) if doctor_data else False,
                    "gaps": [
                        {
                            "code": gap.get("code"),
                            "message": gap.get("message"),
                        }
                        for gap in doctor_data.get("gaps", [])
                        if isinstance(gap, dict)
                    ],
                    "error": envelope.get("error") if not envelope.get("ok") else None,
                }
                gap_observation["ok"] = bool(
                    (not doctor_data.get("ready") and gap_observation["gaps"])
                    or gap_observation["error"]
                )
                if not gap_observation["ok"]:
                    raise Refusal(
                        "the probe needs a doctor gap or error to admit "
                        "despite; doctor reported neither, and an ordinary "
                        "run is submitted without AQUARIUM_VM_PROBE"
                    )
                report("probe", **gap_observation)
            elif waited != 0 or not envelope["ok"]:
                issue = envelope.get("error", {})
                raise Refusal(
                    f"{issue.get('code', 'PREREQUISITE_UNAVAILABLE')}: "
                    f"{issue.get('message', 'inspect the controller and HAEPARI_HOME')}"
                )
            doctor = envelope.get("data", {}) if envelope["ok"] else {}
            if doctor and doctor.get("schema") != DOCTOR_SCHEMA:
                raise Refusal("the selected controller lacks the preflight contract")
            if doctor and args.probe != "admit-despite-gap" and not doctor.get("ready"):
                gaps = "; ".join(
                    str(gap.get("message", "")) for gap in doctor.get("gaps", [])
                )
                raise Refusal(f"PREREQUISITE_UNAVAILABLE: {gaps}")
            installation_id = doctor.get("installation_id")
            if not observed_installation_id(installation_id):
                raise Refusal(
                    "the selected controller returned no installation identity"
                )
            built = host_bundle.build_bundle(
                run,
                Path(args.guest_context),
                args.suite,
                args.resource,
                args.mode,
                candidate_sha=args.candidate_sha,
                artifact_dir=Path(args.artifact_dir) if args.artifact_dir else None,
                artifact_manifest=(
                    json.loads(Path(args.artifact_manifest).read_text(encoding="utf-8"))
                    if args.artifact_manifest
                    else None
                ),
                fixture_requirements=(
                    Path(args.fixture_requirements)
                    if args.fixture_requirements
                    else None
                ),
                queue_override=args.queue_seconds,
                podway_previous_release=Path(args.podway_previous_release)
                if getattr(args, "podway_previous_release", None)
                else None,
                podway_release=Path(args.podway_release)
                if getattr(args, "podway_release", None)
                else None,
                baseline_profile=Path(args.baseline_profile)
                if getattr(args, "baseline_profile", None)
                else None,
                mulgae_adoption_input=getattr(args, "mulgae_adoption_input", None),
                use_herdr_zcode_source=getattr(args, "use_herdr_zcode_source", None),
                haeryong_adoption_input=getattr(args, "haeryong_adoption_input", None),
                source_mode=getattr(args, "source", "committed"),
            )
            record = {
                "schema": RUN_SCHEMA,
                "installation_id": installation_id,
                "controller_home": controller_home,
                "resource": args.resource,
                "suite": args.suite,
                "mode": args.mode,
                "source_mode": getattr(args, "source", "committed"),
                "probe_class": bool(args.probe),
                **built,
            }
            if gap_observation is not None:
                # The admitted entry keeps the doctor-gap observation in the
                # probe record list.
                record["jobs"][0]["probe_observations"] = [gap_observation]
            save(saved, record)
        outcome, code = "PASS", 0
        for entry in record["jobs"]:
            if code:
                report(
                    "skipped",
                    suite=entry["suite"],
                    reason=f"earlier suite status is {outcome}",
                )
                continue
            submit_suite(args.haepari, run, record, entry, args)
            if args.probe == "changed-survivor-replay":
                probe_code = run_probe(args.haepari, run, record, args)
                if probe_code != 0:
                    return probe_code
                report(
                    "aggregate",
                    status="PENDING",
                    run_dir=str(run),
                    job_ids=[entry["job_id"]],
                )
                return 5
            outcome, code, detail = wait_for_suite(args.haepari, entry, args)
            outcome, code = settle_suite_result(
                args.haepari, run, record, entry, outcome, code, detail
            )
        report(
            "aggregate",
            status=outcome,
            run_dir=str(run),
            job_ids=[
                entry["job_id"] for entry in record["jobs"] if entry.get("job_id")
            ],
        )
        return code
    return 2


def parse_arguments() -> Any:
    class Arguments:
        pass

    arguments = Arguments()
    arguments.haepari = os.environ.get("HAEPARI", "")
    arguments.resource = os.environ.get("AQUARIUM_VM_RESOURCE", "")
    arguments.mode = os.environ.get("AQUARIUM_VM_MODE", "")
    arguments.suite = os.environ.get("AQUARIUM_VM_SUITE", "")
    arguments.run_dir = os.environ.get("AQUARIUM_VM_RUN_DIR", "")
    arguments.guest_context = os.environ.get("AQUARIUM_VM_GUEST_CONTEXT", "")
    arguments.probe = os.environ.get("AQUARIUM_VM_PROBE", "")
    arguments.cancel = bool(os.environ.get("AQUARIUM_VM_CANCEL"))
    arguments.wait_timeout = int(os.environ.get("AQUARIUM_VM_WAIT_TIMEOUT", "900"))
    arguments.wait_rounds = int(os.environ.get("AQUARIUM_VM_WAIT_ROUNDS", "480"))
    arguments.queue_seconds = (
        int(os.environ["AQUARIUM_VM_QUEUE_SECONDS"])
        if os.environ.get("AQUARIUM_VM_QUEUE_SECONDS")
        else None
    )
    arguments.podway_previous_release = (
        os.environ.get("AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE") or None
    )
    arguments.podway_release = os.environ.get("AQUARIUM_VM_PODWAY_RELEASE") or None
    arguments.candidate_sha = os.environ.get("AQUARIUM_VM_CANDIDATE_SHA") or None
    arguments.artifact_dir = os.environ.get("AQUARIUM_VM_ARTIFACT_DIR") or None
    arguments.artifact_manifest = (
        os.environ.get("AQUARIUM_VM_ARTIFACT_MANIFEST") or None
    )
    arguments.fixture_requirements = (
        os.environ.get("AQUARIUM_VM_FIXTURE_REQUIREMENTS") or None
    )
    arguments.baseline_profile = os.environ.get("AQUARIUM_VM_BASELINE_PROFILE") or None
    arguments.mulgae_adoption_input = os.environ.get(
        "AQUARIUM_VM_MULGAE_ADOPTION_INPUT"
    )
    arguments.use_herdr_zcode_source = os.environ.get(
        "AQUARIUM_VM_USE_HERDR_ZCODE_SOURCE"
    )
    arguments.haeryong_adoption_input = (
        os.environ.get("AQUARIUM_VM_HAERYONG_ADOPTION_INPUT") or None
    )
    arguments.source = os.environ.get("AQUARIUM_VM_SOURCE") or "committed"
    if arguments.source not in host_bundle.SOURCE_MODES:
        raise Refusal("AQUARIUM_VM_SOURCE must be committed or worktree")
    if arguments.probe and arguments.probe not in PROBE_KINDS:
        raise Refusal(f"unknown probe kind: {arguments.probe}")
    if arguments.mode not in {"auto", "manual"}:
        raise Refusal("MODE must be auto or manual")
    if not arguments.suite:
        raise Refusal("SUITE is required")
    return arguments


def _safe_report(kind: str, **payload: Any) -> None:
    try:
        report(kind, **payload)
    except OSError:
        with contextlib.suppress(OSError):
            devnull_fd = os.open(os.devnull, os.O_WRONLY)
            sys.stdout = os.fdopen(devnull_fd, "w", encoding="utf-8")


def _report_signal_interruption(
    signum: int,
    stop_result: dict[str, Any],
    *,
    mutating_hint: bool,
    extra_problems: list[str] | None = None,
) -> int:
    problems: list[str] = []
    for source in (stop_result.get("problems") or [], extra_problems or []):
        for issue in source:
            if issue not in problems:
                problems.append(issue)
    if problems:
        _safe_report("signal-teardown-incomplete", signum=signum, problems=problems)
    mutating = bool(mutating_hint or stop_result.get("mutating_interrupted"))
    if mutating:
        if problems:
            message = (
                f"wrapper interrupted by signal {signum} during a mutating "
                f"Haepari request; child teardown incomplete ({'; '.join(problems)}); "
                "mutation outcome is uncertain; inspect owned child state and "
                "reconcile original request key and Job state before retrying"
            )
        else:
            message = (
                f"wrapper interrupted by signal {signum} during a mutating "
                "Haepari request; mutation outcome is uncertain; reconcile "
                "original request key and Job state before retrying"
            )
    elif problems:
        message = (
            f"wrapper interrupted by signal {signum}; child teardown incomplete "
            f"({'; '.join(problems)}); inspect owned child state and reconnect "
            "with the original run directory"
        )
    else:
        message = (
            f"wrapper interrupted by signal {signum}; in-flight "
            "observation children stopped; reconnect with the original "
            "run directory"
        )
    _safe_report("refusal", source="wrapper", message=message)
    return 2


def main() -> int:
    _ACTIVE_CHILDREN.reset_interrupt_state()
    handled_signals = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
    previous_handlers: dict[int, Any] = {}
    is_main_thread = threading.current_thread() is threading.main_thread()

    def _handle_signal(signum: int, _frame: Any) -> None:
        if _ACTIVE_CHILDREN.handle_signal(signum):
            raise _WrapperSignalInterrupt(signum)

    if is_main_thread:
        for sig in handled_signals:
            prev = signal.getsignal(sig)
            if prev == signal.SIG_IGN:
                continue
            previous_handlers[sig] = prev
            signal.signal(sig, _handle_signal)
    interrupted: _WrapperSignalInterrupt | None = None
    try:
        return _run_main()
    except _WrapperSignalInterrupt as error:
        interrupted = error
        stop_result = _ACTIVE_CHILDREN.stop_all(
            grace=_SIGNAL_STOP_GRACE,
            reap_bound=_SIGNAL_REAP_BOUND,
            join_bound=_SIGNAL_JOIN_BOUND,
        )
        return _report_signal_interruption(
            interrupted.signum,
            stop_result,
            mutating_hint=interrupted.mutating_interrupted,
            extra_problems=interrupted.problems,
        )
    finally:
        if interrupted is None:
            _ACTIVE_CHILDREN.stop_all(
                grace=_SIGNAL_STOP_GRACE,
                reap_bound=_SIGNAL_REAP_BOUND,
                join_bound=_SIGNAL_JOIN_BOUND,
            )
        if is_main_thread:
            for sig, handler in previous_handlers.items():
                signal.signal(sig, handler)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except _WrapperSignalInterrupt as error:
        stop_result = _ACTIVE_CHILDREN.stop_all(
            grace=_SIGNAL_STOP_GRACE,
            reap_bound=_SIGNAL_REAP_BOUND,
            join_bound=_SIGNAL_JOIN_BOUND,
        )
        sys.exit(
            _report_signal_interruption(
                error.signum,
                stop_result,
                mutating_hint=error.mutating_interrupted,
                extra_problems=error.problems,
            )
        )
    except (Refusal, OSError, ValueError, KeyError, TypeError) as error:
        native = getattr(error, "native", False)
        _safe_report(
            "refusal", source="native" if native else "wrapper", message=str(error)
        )
        sys.exit(getattr(error, "exit_code", 2))
