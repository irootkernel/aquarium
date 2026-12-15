"""Run an approved test command with mise after non-installing preparation checks."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

PREFLIGHT_TIMEOUT_SECONDS = 30.0
PREFLIGHT_TERMINATE_GRACE_SECONDS = 2.0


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


def _terminate_process_group(proc: subprocess.Popen[str]) -> bool:
    pgid = proc.pid if isinstance(proc.pid, int) and proc.pid > 0 else None
    interrupted = False
    try:
        _signal_group_or_proc(proc, pgid, signal.SIGTERM)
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
        _close_streams(proc)
    return interrupted


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=".")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(arguments)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("an approved command is required after --")
    root = Path(args.repository).expanduser().absolute()
    try:
        if (
            any(path.is_symlink() for path in (root, *root.parents))
            or not root.is_dir()
        ):
            raise ValueError
        root = root.resolve()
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
        return 2
    environment = os.environ.copy()
    environment.update(
        MISE_AUTO_INSTALL="0",
        MISE_EXEC_AUTO_INSTALL="0",
        GOTOOLCHAIN="local",
        RUSTUP_AUTO_INSTALL="0",
    )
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
        return 130
    if preflight_timed_out:
        print(
            f"error: mise preflight timed out after {PREFLIGHT_TIMEOUT_SECONDS:g}s; test command was not run. Run dev-setup for mise before retrying.",
            file=sys.stderr,
        )
        return 2
    try:
        missing = json.loads(stdout) if returncode == 0 and stdout is not None else None
    except (ValueError, RecursionError):
        missing = None
    if not isinstance(missing, dict) or missing:
        print(
            "error: mise preparation is missing or unverifiable; test command was not run. Run dev-setup for mise, inspect selected versions, and separately approve preparing missing runtimes before retrying.",
            file=sys.stderr,
        )
        return 2
    os.chdir(root)
    try:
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
