"""Run an approved test command with mise after non-installing preparation checks."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

PREFLIGHT_TIMEOUT_SECONDS = 30.0
PREFLIGHT_TERMINATE_GRACE_SECONDS = 2.0
STAGE_NAME_RE = re.compile(r"^[A-Za-z0-9_./-]+$")


def format_utc_offset(dt: datetime) -> str:
    offset = dt.utcoffset()
    total_seconds = int(offset.total_seconds()) if offset is not None else 0
    sign = "+" if total_seconds >= 0 else "-"
    hours, minutes = divmod(abs(total_seconds) // 60, 60)
    return f"{sign}{hours:02d}:{minutes:02d}"


def format_elapsed(elapsed: float) -> str:
    elapsed = max(0.0, elapsed)
    tenths = round(elapsed * 10)
    if tenths < 600:
        return f"{tenths / 10:.1f}s"
    sec = round(elapsed)
    if sec < 3600:
        return f"{sec // 60}m{sec % 60:02d}s"
    return f"{sec // 3600}h{(sec % 3600) // 60:02d}m{sec % 60:02d}s"


def format_stage_line(
    stage: str, start_dt: datetime, end_dt: datetime, elapsed: float, rc: int
) -> str:
    start_off = format_utc_offset(start_dt)
    end_off = format_utc_offset(end_dt)
    start_ts = start_dt.strftime("%Y-%m-%d %H:%M:%S")
    if start_off != end_off:
        start_ts = f"{start_ts} {start_off}"
    end_ts = end_dt.strftime("%Y-%m-%d %H:%M:%S")
    dur = format_elapsed(elapsed)
    return f"[{start_ts} -> {end_ts} {end_off} | {dur:>10}] exit: {rc:3d}, {stage}"


def _normalize_returncode(rc: int) -> int:
    return 128 - rc if rc < 0 else rc


def _write_stdout_chunk(chunk: bytes) -> None:
    if hasattr(sys.stdout, "buffer"):
        sys.stdout.buffer.write(chunk)
        sys.stdout.buffer.flush()
    else:
        sys.stdout.write(chunk.decode("utf-8", errors="replace"))
        sys.stdout.flush()


def _drain_fd_nonblocking(fd: int) -> bytes | None:
    last_byte: bytes | None = None
    try:
        os.set_blocking(fd, False)
    except OSError:
        return None
    while True:
        try:
            chunk = os.read(fd, 65536)
        except (BlockingIOError, OSError):
            break
        if not chunk:
            break
        _write_stdout_chunk(chunk)
        last_byte = chunk[-1:]
    return last_byte


def _run_child(argv: list[str], root: Path, environment: dict[str, str]) -> int:
    proc_holder: dict[str, subprocess.Popen[bytes] | None] = {"proc": None}
    interrupted = False
    terminated_by_sig: list[int] = []
    saw_output = False
    last_byte = b""

    def _on_sigterm(signum: int, _frame: object) -> None:
        terminated_by_sig.append(signum)
        child = proc_holder["proc"]
        if child is not None:
            pgid = child.pid if isinstance(child.pid, int) and child.pid > 0 else None
            _signal_group_or_proc(child, pgid, signal.SIGTERM)

    prev_handler = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGTERM, _on_sigterm)
    proc: subprocess.Popen[bytes] | None = None
    try:
        try:
            proc = subprocess.Popen(
                argv,
                cwd=root,
                env=environment,
                stdout=subprocess.PIPE if not sys.stdout.isatty() else None,
                start_new_session=True,
            )
            proc_holder["proc"] = proc
        except OSError:
            print(
                "error: prepared test command could not start; verify the approved command and its prepared dependencies before retrying",
                file=sys.stderr,
            )
            return 2
        if proc.stdout is not None:
            fd = proc.stdout.fileno()
            while True:
                try:
                    chunk = os.read(fd, 65536)
                    if not chunk:
                        break
                    _write_stdout_chunk(chunk)
                    saw_output = True
                    last_byte = chunk[-1:]
                except InterruptedError:
                    continue
                except KeyboardInterrupt:
                    interrupted = True
                    _terminate_process_group(
                        proc, sig=signal.SIGINT, close_streams=False
                    )
                    drained = _drain_fd_nonblocking(fd)
                    if drained is not None:
                        saw_output = True
                        last_byte = drained
                    break
                except OSError:
                    break
        while True:
            try:
                rc = proc.wait()
                break
            except KeyboardInterrupt:
                interrupted = True
                _terminate_process_group(proc, sig=signal.SIGINT, close_streams=False)
                rc = proc.returncode if proc.returncode is not None else -signal.SIGINT
                break
        if saw_output and last_byte != b"\n":
            _write_stdout_chunk(b"\n")
        if interrupted:
            return 130
        normalized = _normalize_returncode(rc)
        if terminated_by_sig and normalized == 0:
            return 128 + terminated_by_sig[0]
        return normalized
    finally:
        if proc is not None:
            _close_streams(proc)
        signal.signal(signal.SIGTERM, prev_handler)


def repository_member(path: Path, root: Path) -> bool:
    if path.is_relative_to(root):
        return True
    for ancestor in (path.parent, *path.parent.parents):
        if ancestor.exists() and ancestor.samefile(root):
            return True
    return False


def _group_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _signal_group_or_proc(
    proc: subprocess.Popen[str], pgid: int | None, sig: int
) -> None:
    if pgid is not None:
        try:
            os.killpg(pgid, sig)
        except ProcessLookupError:
            return
        except OSError:
            pass
        else:
            return
    if proc.poll() is None:
        try:
            if sig == signal.SIGKILL:
                proc.kill()
            else:
                proc.terminate()
        except OSError:
            pass


def _reap_process(proc: subprocess.Popen[str]) -> bool:
    interrupted = False
    while True:
        try:
            proc.wait()
            return interrupted
        except KeyboardInterrupt:
            interrupted = True


def _wait_group_gone(pgid: int) -> bool:
    interrupted = False
    deadline = time.monotonic() + PREFLIGHT_TERMINATE_GRACE_SECONDS
    while time.monotonic() < deadline and _group_alive(pgid):
        try:
            time.sleep(0.02)
        except KeyboardInterrupt:
            interrupted = True
            break
    return interrupted


def _close_streams(proc: subprocess.Popen[str]) -> None:
    for stream in (proc.stdout, proc.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass


def _terminate_process_group(
    proc: subprocess.Popen[str] | subprocess.Popen[bytes],
    *,
    sig: int = signal.SIGTERM,
    close_streams: bool = True,
) -> bool:
    pgid = proc.pid if isinstance(proc.pid, int) and proc.pid > 0 else None
    interrupted = False
    try:
        _signal_group_or_proc(proc, pgid, sig)
        need_kill = False
        try:
            proc.wait(timeout=PREFLIGHT_TERMINATE_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            need_kill = True
        except KeyboardInterrupt:
            interrupted = True
            need_kill = True
        if need_kill:
            _signal_group_or_proc(proc, pgid, signal.SIGKILL)
            interrupted = _reap_process(proc) or interrupted
        if pgid is not None and _group_alive(pgid):
            if interrupted:
                _signal_group_or_proc(proc, pgid, signal.SIGKILL)
            else:
                interrupted = _wait_group_gone(pgid) or interrupted
                if _group_alive(pgid):
                    _signal_group_or_proc(proc, pgid, signal.SIGKILL)
            if _group_alive(pgid):
                kill_deadline = time.monotonic() + PREFLIGHT_TERMINATE_GRACE_SECONDS
                while time.monotonic() < kill_deadline and _group_alive(pgid):
                    try:
                        time.sleep(0.02)
                    except KeyboardInterrupt:
                        interrupted = True
    finally:
        if close_streams:
            _close_streams(proc)
    return interrupted


def _parse_cli_args(
    arguments: list[str] | None,
) -> tuple[argparse.ArgumentParser, argparse.Namespace, list[str]]:
    raw = list(sys.argv[1:] if arguments is None else arguments)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=".")
    parser.add_argument("--stage", default=None)
    parser.add_argument("--substages", default=None)
    parser.add_argument("--no-mise", action="store_true")
    value_opts = {"--repository", "--stage", "--substages"}
    value_prefixes = tuple(f"{opt}=" for opt in value_opts)
    i = 0
    command: list[str] = []
    while i < len(raw):
        tok = raw[i]
        if tok == "--":
            command = raw[i + 1 :]
            break
        if tok in value_opts:
            i += 2 if i + 1 < len(raw) else 1
        elif tok == "--no-mise" or tok.startswith(value_prefixes):
            i += 1
        elif tok.startswith("-"):
            parser.parse_args(raw[i : i + 1])
            i += 1
        else:
            command = raw[i:]
            break
    args = parser.parse_args(raw[:i])
    if args.substages is not None:
        if args.stage is None:
            parser.error("--substages requires --stage")
        if not args.substages.strip():
            parser.error("--substages requires a make executable")
        if not command:
            parser.error("at least one sub-stage is required after --")
        if any(not sub or sub.startswith("-") for sub in command):
            parser.error("invalid sub-stage name")
    if args.stage is not None and not STAGE_NAME_RE.fullmatch(args.stage):
        parser.error("invalid --stage name")
    if not command:
        parser.error("an approved command is required after --")
    return parser, args, command


def _preflight_mise(
    root: Path, environment: dict[str, str]
) -> tuple[Path | None, int | None]:
    try:
        selected = shutil.which("mise")
        if selected is None or not Path(selected).is_absolute():
            raise ValueError
        mise_path = Path(selected)
        containing_path = mise_path.parent.resolve() / mise_path.name
        mise = mise_path.resolve()
        if (
            repository_member(mise_path, root)
            or repository_member(containing_path, root)
            or repository_member(mise, root)
        ):
            raise ValueError
    except (OSError, RuntimeError, ValueError):
        print(
            "error: a prepared mise outside the repository and a regular project directory are required; run scoped dev-setup mise diagnosis before retrying",
            file=sys.stderr,
        )
        return None, 2
    preflight_timed_out = False
    preflight_interrupted = False
    proc: subprocess.Popen[str] | None = None
    stdout: str | None = None
    returncode: int | None = None
    try:
        proc = subprocess.Popen(
            [str(mise), "ls", "--current", "--missing", "--json"],
            cwd=root,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        stdout, _ = proc.communicate(timeout=PREFLIGHT_TIMEOUT_SECONDS)
        returncode = proc.returncode
    except subprocess.TimeoutExpired:
        preflight_timed_out = True
        if proc is not None and _terminate_process_group(proc):
            preflight_interrupted = True
    except KeyboardInterrupt:
        preflight_interrupted = True
        if proc is not None:
            _terminate_process_group(proc)
    except (OSError, ValueError):
        if proc is not None:
            if proc.poll() is None:
                if _terminate_process_group(proc):
                    preflight_interrupted = True
            else:
                _close_streams(proc)
    if preflight_interrupted:
        print(
            "error: mise preflight was interrupted; test command was not run.",
            file=sys.stderr,
        )
        return None, 130
    if preflight_timed_out:
        print(
            f"error: mise preflight timed out after {PREFLIGHT_TIMEOUT_SECONDS:g}s; test command was not run. Run dev-setup for mise before retrying.",
            file=sys.stderr,
        )
        return None, 2
    try:
        missing = json.loads(stdout) if returncode == 0 and stdout is not None else None
    except (ValueError, RecursionError):
        missing = None
    if not isinstance(missing, dict) or missing:
        print(
            "error: mise preparation is missing or unverifiable; test command was not run. Run dev-setup for mise, inspect selected versions, and separately approve preparing missing runtimes before retrying.",
            file=sys.stderr,
        )
        return None, 2
    return mise, None


def main(arguments=None):
    _, args, command = _parse_cli_args(arguments)
    root = Path(args.repository).expanduser().absolute()
    try:
        if (
            any(path.is_symlink() for path in (root, *root.parents))
            or not root.is_dir()
        ):
            raise ValueError
        root = root.resolve()
    except (OSError, RuntimeError, ValueError):
        print(
            "error: a prepared mise outside the repository and a regular project directory are required; run scoped dev-setup mise diagnosis before retrying",
            file=sys.stderr,
        )
        return 2
    environment = os.environ.copy()
    environment.update(
        MISE_AUTO_INSTALL="0",
        MISE_EXEC_AUTO_INSTALL="0",
        GOTOOLCHAIN="local",
        RUSTUP_AUTO_INSTALL="0",
    )
    mise: Path | None = None
    if not args.no_mise:
        mise, refusal = _preflight_mise(root, environment)
        if refusal is not None:
            return refusal
    if args.stage is not None:
        start_dt = datetime.now().astimezone()
        t0 = time.monotonic()
        if args.substages is not None:
            rc = 0
            for sub in command:
                rc = _run_child(
                    [args.substages, "--no-print-directory", sub], root, environment
                )
                if rc != 0:
                    break
        else:
            argv = command if args.no_mise else [str(mise), "exec", "--", *command]
            rc = _run_child(argv, root, environment)
        elapsed = max(0.0, time.monotonic() - t0)
        end_dt = datetime.now().astimezone()
        sys.stdout.flush()
        sys.stderr.flush()
        print(format_stage_line(args.stage, start_dt, end_dt, elapsed, rc), flush=True)
        return rc
    os.chdir(root)
    try:
        if args.no_mise:
            os.execvpe(command[0], command, environment)
        else:
            os.execvpe(str(mise), [str(mise), "exec", "--", *command], environment)
    except OSError:
        print(
            "error: prepared test command could not start; verify the approved command and its prepared dependencies before retrying",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
