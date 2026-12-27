from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/aquarium/skills/test-setup/scripts/run_prepared.py"
REPO_COPY = ROOT / "tests/run_prepared.py"
spec = importlib.util.spec_from_file_location("test_runtime_candidate", SCRIPT)
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


def _fake_popen(
    returncode: int = 0,
    stdout: str = "{}",
    stderr: str = "",
    communicate_side_effect=None,
):
    proc = mock.MagicMock()
    proc.pid = None
    proc.returncode = returncode
    proc.stdout = mock.MagicMock()
    proc.stderr = mock.MagicMock()
    proc.poll.return_value = returncode
    if communicate_side_effect is not None:
        proc.communicate.side_effect = communicate_side_effect
    else:
        proc.communicate.return_value = (stdout, stderr)
    return proc


@pytest.mark.parametrize(
    "missing", [{"node": [{"installed": False}]}, [], None, "invalid"]
)
def test_missing_or_unverifiable_preparation_does_not_run_command(tmp_path, missing):
    proc = _fake_popen(returncode=0, stdout=json.dumps(missing))
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(runtime.subprocess, "Popen", return_value=proc),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        assert (
            runtime.main(
                ["--repository", str(tmp_path), "--", "bun", "run", "test:unit"]
            )
            == 2
        )
    execute.assert_not_called()


def test_preflight_failure_does_not_run_command(tmp_path):
    proc = _fake_popen(returncode=2, stdout="{}")
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(runtime.subprocess, "Popen", return_value=proc),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        assert runtime.main(["--repository", str(tmp_path), "--", "cargo", "test"]) == 2
    execute.assert_not_called()


def test_prepared_command_uses_native_exec_without_installation(tmp_path):
    proc = _fake_popen(returncode=0, stdout="{}")
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(runtime.subprocess, "Popen", return_value=proc) as probe,
        mock.patch.object(runtime.os, "execvpe") as execute,
        mock.patch.object(runtime.os, "chdir"),
    ):
        assert (
            runtime.main(
                [
                    "--repository",
                    str(tmp_path),
                    "--",
                    "cargo",
                    "test",
                    "--color",
                    "never",
                ]
            )
            == 0
        )
    assert probe.call_args.args[0] == [
        "/prepared/mise",
        "ls",
        "--current",
        "--missing",
        "--json",
    ]
    assert probe.call_args.kwargs["start_new_session"] is True
    assert (
        proc.communicate.call_args.kwargs["timeout"]
        == runtime.PREFLIGHT_TIMEOUT_SECONDS
    )
    assert execute.call_args.args[:2] == (
        "/prepared/mise",
        ["/prepared/mise", "exec", "--", "cargo", "test", "--color", "never"],
    )
    for environment in (probe.call_args.kwargs["env"], execute.call_args.args[2]):
        assert environment["MISE_AUTO_INSTALL"] == "0"
        assert environment["MISE_EXEC_AUTO_INSTALL"] == "0"
        assert environment["GOTOOLCHAIN"] == "local"
        assert environment["RUSTUP_AUTO_INSTALL"] == "0"


@pytest.mark.parametrize("kind", ["inside", "relative", "link-inside", "link-outside"])
def test_mise_cannot_be_selected_through_project_paths(tmp_path, kind):
    root = tmp_path / "project"
    root.mkdir()
    inside = root / "mise"
    inside.write_text("marker")
    outside = tmp_path / "mise"
    outside.write_text("marker")
    selected = str(inside)
    if kind == "relative":
        selected = "bin/mise"
    elif kind == "link-inside":
        outside.unlink()
        outside.symlink_to(inside)
        selected = str(outside)
    elif kind == "link-outside":
        inside.unlink()
        inside.symlink_to(outside)
    with (
        mock.patch.object(runtime.shutil, "which", return_value=selected),
        mock.patch.object(runtime.subprocess, "Popen") as probe,
    ):
        assert runtime.main(["--repository", str(root), "--", "pytest"]) == 2
    probe.assert_not_called()


@pytest.mark.parametrize("missing", [False, True])
def test_cli_preserves_native_exit_and_streams_and_refuses_missing_pin_before_exec(
    tmp_path, missing
):
    root = tmp_path / "project"
    root.mkdir()
    bindir = tmp_path / "prepared"
    bindir.mkdir()
    mise = bindir / "mise"
    mise.write_text(
        f"#!{sys.executable}\n"
        "import json,os,sys\n"
        "if sys.argv[1] == 'ls':\n"
        f" print(json.dumps({{'node': [{{'installed': False}}]}} if {missing!r} else {{}}))\n"
        "else:\n"
        " assert os.environ['MISE_AUTO_INSTALL'] == '0'\n"
        " assert os.environ['MISE_EXEC_AUTO_INSTALL'] == '0'\n"
        " assert os.environ['GOTOOLCHAIN'] == 'local'\n"
        " assert os.environ['RUSTUP_AUTO_INSTALL'] == '0'\n"
        " os.execv(sys.argv[3], sys.argv[3:])\n"
    )
    mise.chmod(0o755)
    marker = root / "executed"
    child = (
        "from pathlib import Path; import sys; "
        f"Path({str(marker)!r}).write_text('yes'); "
        "print('native stdout detail'); "
        "print('native failure detail',file=sys.stderr); sys.exit(7)"
    )
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--repository",
            str(root),
            "--",
            sys.executable,
            "-c",
            child,
        ],
        env={**os.environ, "PATH": str(bindir)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == (2 if missing else 7)
    assert marker.exists() == (not missing)
    assert ("native stdout detail" in result.stdout) == (not missing)
    assert ("native failure detail" in result.stderr) == (not missing)


@pytest.mark.parametrize("repository_selected", [True, False])
def test_cli_normalizes_parent_alias_without_losing_final_symlink_provenance(
    tmp_path, repository_selected
):
    physical = tmp_path.resolve()
    root = physical / "project"
    root.mkdir()
    outside = physical / "prepared"
    outside.mkdir()
    alias = physical / "alias"
    alias.symlink_to(physical, target_is_directory=True)
    probed = physical / "mise-executed"
    child = physical / "child-executed"
    mise = outside / "mise"
    mise.write_text(
        f"#!{sys.executable}\n"
        "from pathlib import Path\n"
        "import os,sys\n"
        f"Path({str(probed)!r}).write_text('yes')\n"
        "if sys.argv[1] == 'ls': print('{}')\n"
        "else: os.execv(sys.argv[3], sys.argv[3:])\n"
    )
    mise.chmod(0o755)
    (root / "mise").symlink_to(mise)
    selected = alias / ("project" if repository_selected else "prepared")
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--repository",
            str(root),
            "--",
            sys.executable,
            "-c",
            f"from pathlib import Path; Path({str(child)!r}).write_text('yes'); raise SystemExit(7)",
        ],
        env={**os.environ, "PATH": str(selected)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == (2 if repository_selected else 7)
    assert probed.exists() == (not repository_selected)
    assert child.exists() == (not repository_selected)


def test_missing_mise_does_not_probe_or_execute(tmp_path):
    with (
        mock.patch.object(runtime.shutil, "which", return_value=None),
        mock.patch.object(runtime.subprocess, "Popen") as probe,
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        assert runtime.main(["--repository", str(tmp_path), "--", "pytest"]) == 2
    probe.assert_not_called()
    execute.assert_not_called()


@pytest.mark.parametrize("spelling", ["root", "ancestor", "alias-parent"])
def test_unsafe_repository_spelling_is_refused_before_tool_selection(
    tmp_path, spelling
):
    physical = tmp_path.resolve()
    root = physical / "project"
    root.mkdir()
    alias = physical / "alias"
    alias.symlink_to(root if spelling == "root" else physical, target_is_directory=True)
    selected = alias if spelling == "root" else alias / "project"
    if spelling == "alias-parent":
        selected = alias / ".." / physical.name / "project"
    with mock.patch.object(runtime.shutil, "which") as locate:
        assert runtime.main(["--repository", str(selected), "--", "pytest"]) == 2
    locate.assert_not_called()


@pytest.mark.parametrize("failure", ["probe-error", "invalid-json", "exec-error"])
def test_preparation_or_start_error_refuses_without_reflecting_private_detail(
    tmp_path, capsys, failure
):
    private_detail = "SYNTHETIC_PRIVATE_CONFIGURATION"
    proc = _fake_popen(
        returncode=0,
        stdout=private_detail if failure == "invalid-json" else "{}",
        stderr=private_detail,
    )
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(
            runtime.subprocess,
            "Popen",
            return_value=proc,
            side_effect=OSError(private_detail) if failure == "probe-error" else None,
        ),
        mock.patch.object(runtime.os, "chdir"),
        mock.patch.object(
            runtime.os, "execvpe", side_effect=OSError(private_detail)
        ) as execute,
    ):
        assert runtime.main(["--repository", str(tmp_path), "--", "pytest"]) == 2
    if failure != "exec-error":
        execute.assert_not_called()
    assert private_detail not in capsys.readouterr().err


def test_physical_case_or_directory_alias_preserves_repository_link_owner(tmp_path):
    physical = tmp_path.resolve()
    root = physical / "MiXeDProject"
    root.mkdir()
    alternate = physical / "mixedproject"
    if not alternate.exists():
        alternate.symlink_to(root, target_is_directory=True)
    outside = physical / "prepared-mise"
    outside.write_text("fixture")
    (root / "mise").symlink_to(outside)
    with (
        mock.patch.object(
            runtime.shutil, "which", return_value=str(alternate / "mise")
        ),
        mock.patch.object(runtime.subprocess, "Popen") as probe,
    ):
        assert runtime.main(["--repository", str(root), "--", "pytest"]) == 2
    probe.assert_not_called()


def _write_stalled_mise(
    bindir: Path,
    child_pid_file: Path,
    grandchild_ready_file: Path,
    private_stderr: str,
    *,
    child_ignores_sigterm: bool = False,
) -> Path:
    mise = bindir / "mise"
    grandchild_code = (
        "import json, os, signal, time; from pathlib import Path; "
        "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        f"tmp = Path({str(grandchild_ready_file)!r} + '.tmp'); "
        "tmp.write_text(json.dumps({'grandchild': os.getpid()})); "
        f"tmp.replace(Path({str(grandchild_ready_file)!r})); "
        "time.sleep(60)"
    )
    sigterm_line = (
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        if child_ignores_sigterm
        else ""
    )
    mise.write_text(
        f"#!{sys.executable}\n"
        "import json, os, signal, subprocess, sys, time\n"
        "from pathlib import Path\n"
        f"{sigterm_line}"
        f"print({private_stderr!r}, file=sys.stderr, flush=True)\n"
        f"tmp = Path({str(child_pid_file)!r} + '.tmp')\n"
        "tmp.write_text(json.dumps({'child': os.getpid()}))\n"
        f"tmp.replace(Path({str(child_pid_file)!r}))\n"
        f"subprocess.Popen([{sys.executable!r}, '-c', {grandchild_code!r}])\n"
        "time.sleep(60)\n"
    )
    mise.chmod(0o755)
    return mise


def _wait_for_markers(*markers: Path, ceiling: float = 5.0) -> None:
    deadline = time.monotonic() + ceiling
    while time.monotonic() < deadline:
        if all(marker.exists() for marker in markers):
            return
        time.sleep(0.02)
    missing = [str(marker) for marker in markers if not marker.exists()]
    raise AssertionError(f"fixture ready markers did not appear: {missing}")


def test_stalled_preflight_times_out_kills_and_reaps_child_and_grandchild(
    tmp_path, capsys
):
    physical = tmp_path.resolve()
    root = physical / "project"
    root.mkdir()
    bindir = physical / "prepared"
    bindir.mkdir()
    child_pid_file = physical / "child.json"
    grandchild_ready_file = physical / "grandchild.json"
    private_detail = "SYNTHETIC_PRIVATE_PREFLIGHT_STDERR"
    mise = _write_stalled_mise(
        bindir, child_pid_file, grandchild_ready_file, private_detail
    )
    real_popen = subprocess.Popen

    def ready_then_timeout_popen(*args, **kwargs):
        proc = real_popen(*args, **kwargs)
        orig_communicate = proc.communicate

        def wait_ready_then_communicate(*c_args, **c_kwargs):
            _wait_for_markers(child_pid_file, grandchild_ready_file)
            return orig_communicate(timeout=0.05)

        proc.communicate = wait_ready_then_communicate
        return proc

    assert runtime.PREFLIGHT_TIMEOUT_SECONDS == 30.0
    with (
        mock.patch.object(runtime, "PREFLIGHT_TERMINATE_GRACE_SECONDS", 0.2),
        mock.patch.object(runtime.shutil, "which", return_value=str(mise)),
        mock.patch.object(
            runtime.subprocess, "Popen", side_effect=ready_then_timeout_popen
        ),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        exit_code = runtime.main(["--repository", str(root), "--", "pytest"])

    assert exit_code == 2
    execute.assert_not_called()
    child_pid = json.loads(child_pid_file.read_text())["child"]
    grandchild_pid = json.loads(grandchild_ready_file.read_text())["grandchild"]
    with pytest.raises(ProcessLookupError):
        os.kill(child_pid, 0)
    with pytest.raises(ProcessLookupError):
        os.kill(grandchild_pid, 0)
    err = capsys.readouterr().err
    assert "timed out" in err
    assert private_detail not in err


def test_interrupted_preflight_kills_and_reaps_owned_child_group(tmp_path, capsys):
    physical = tmp_path.resolve()
    root = physical / "project"
    root.mkdir()
    bindir = physical / "prepared"
    bindir.mkdir()
    child_pid_file = physical / "child.json"
    grandchild_ready_file = physical / "grandchild.json"
    private_detail = "SYNTHETIC_PRIVATE_INTERRUPT_STDERR"
    mise = _write_stalled_mise(
        bindir, child_pid_file, grandchild_ready_file, private_detail
    )
    real_popen = subprocess.Popen

    def interrupting_popen(*args, **kwargs):
        proc = real_popen(*args, **kwargs)

        def interrupt_after_ready(*c_args, **c_kwargs):
            _wait_for_markers(child_pid_file, grandchild_ready_file)
            raise KeyboardInterrupt

        proc.communicate = interrupt_after_ready
        return proc

    with (
        mock.patch.object(runtime, "PREFLIGHT_TERMINATE_GRACE_SECONDS", 0.2),
        mock.patch.object(runtime.shutil, "which", return_value=str(mise)),
        mock.patch.object(runtime.subprocess, "Popen", side_effect=interrupting_popen),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        exit_code = runtime.main(["--repository", str(root), "--", "pytest"])

    assert exit_code == 130
    execute.assert_not_called()
    child_pid = json.loads(child_pid_file.read_text())["child"]
    grandchild_pid = json.loads(grandchild_ready_file.read_text())["grandchild"]
    with pytest.raises(ProcessLookupError):
        os.kill(child_pid, 0)
    with pytest.raises(ProcessLookupError):
        os.kill(grandchild_pid, 0)
    err = capsys.readouterr().err
    assert "interrupted" in err
    assert private_detail not in err


def test_keyboard_interrupt_during_timeout_cleanup_still_sigkills_and_reaps(
    tmp_path, capsys
):
    physical = tmp_path.resolve()
    root = physical / "project"
    root.mkdir()
    bindir = physical / "prepared"
    bindir.mkdir()
    child_pid_file = physical / "child.json"
    grandchild_ready_file = physical / "grandchild.json"
    private_detail = "SYNTHETIC_PRIVATE_CLEANUP_INTERRUPT_STDERR"
    mise = _write_stalled_mise(
        bindir,
        child_pid_file,
        grandchild_ready_file,
        private_detail,
        child_ignores_sigterm=True,
    )
    real_popen = subprocess.Popen
    wait_interrupts = {"grace": 0, "reap": 0}

    def interrupt_during_cleanup_popen(*args, **kwargs):
        proc = real_popen(*args, **kwargs)
        orig_communicate = proc.communicate
        orig_wait = proc.wait

        def wait_ready_then_timeout(*c_args, **c_kwargs):
            _wait_for_markers(child_pid_file, grandchild_ready_file)
            return orig_communicate(timeout=0.05)

        def interrupted_wait(*w_args, **w_kwargs):
            if (w_args or w_kwargs.get("timeout") is not None) and wait_interrupts[
                "grace"
            ] == 0:
                wait_interrupts["grace"] += 1
                raise KeyboardInterrupt
            if (
                not w_args
                and w_kwargs.get("timeout") is None
                and wait_interrupts["reap"] == 0
            ):
                wait_interrupts["reap"] += 1
                raise KeyboardInterrupt
            return orig_wait(*w_args, **w_kwargs)

        proc.communicate = wait_ready_then_timeout
        proc.wait = interrupted_wait
        return proc

    with (
        mock.patch.object(runtime, "PREFLIGHT_TERMINATE_GRACE_SECONDS", 0.2),
        mock.patch.object(runtime.shutil, "which", return_value=str(mise)),
        mock.patch.object(
            runtime.subprocess, "Popen", side_effect=interrupt_during_cleanup_popen
        ),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        exit_code = runtime.main(["--repository", str(root), "--", "pytest"])

    assert exit_code == 130
    assert wait_interrupts == {"grace": 1, "reap": 1}
    execute.assert_not_called()
    child_pid = json.loads(child_pid_file.read_text())["child"]
    grandchild_pid = json.loads(grandchild_ready_file.read_text())["grandchild"]
    with pytest.raises(ProcessLookupError):
        os.kill(child_pid, 0)
    with pytest.raises(ProcessLookupError):
        os.kill(grandchild_pid, 0)
    err = capsys.readouterr().err
    assert "interrupted" in err
    assert private_detail not in err


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_non_utf8_preflight_output_refuses_cleanly_without_exec(
    tmp_path, capsys, stream
):
    physical = tmp_path.resolve()
    root = physical / "project"
    root.mkdir()
    bindir = physical / "prepared"
    bindir.mkdir()
    mise = bindir / "mise"
    secret = "SYNTHETIC_BINARY_SECRET"
    if stream == "stdout":
        payload = f"sys.stdout.buffer.write(b'\\xff\\xfe{secret}')\n"
    else:
        payload = (
            "sys.stdout.write('{}')\n"
            f"sys.stderr.buffer.write(b'\\xff\\xfe{secret}')\n"
        )
    mise.write_text(f"#!{sys.executable}\nimport sys\n{payload}")
    mise.chmod(0o755)

    with (
        mock.patch.object(runtime.shutil, "which", return_value=str(mise)),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        exit_code = runtime.main(["--repository", str(root), "--", "pytest"])

    assert exit_code == 2
    execute.assert_not_called()
    err = capsys.readouterr().err
    assert "mise preparation is missing or unverifiable" in err
    assert secret not in err


def test_repo_copy_is_byte_identical_to_canonical_run_prepared():
    assert REPO_COPY.is_file()
    assert REPO_COPY.read_bytes() == SCRIPT.read_bytes()


STAGE_LINE_RE = (
    r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?: [+-]\d{2}:\d{2})?) -> "
    r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{2}:\d{2}) \|"
    r"\s+(\d+\.\ds|\d+m\d{2}s|\d+h\d{2}m\d{2}s)\] exit:\s+(-?\d{1,3}), "
    r"([A-Za-z0-9_./-]+)$"
)


@pytest.mark.parametrize(
    ("elapsed", "expected"),
    [
        (0.0, "0.0s"),
        (4.12, "4.1s"),
        (59.9, "59.9s"),
        (59.96, "1m00s"),
        (3599.0, "59m59s"),
        (3600.0, "1h00m00s"),
        (99 * 3600 + 59 * 60 + 59, "99h59m59s"),
        (999 * 3600 + 59 * 60 + 59, "999h59m59s"),
    ],
)
def test_format_elapsed_boundaries(elapsed: float, expected: str) -> None:
    import re

    formatted = runtime.format_elapsed(elapsed)
    assert formatted == expected
    assert len(formatted) <= 10
    from datetime import datetime, timedelta, timezone

    tz = timezone(timedelta(hours=9))
    dt = datetime(2026, 12, 27, 8, 30, 0, tzinfo=tz)
    line = runtime.format_stage_line("test-unit", dt, dt, elapsed, 0)
    assert re.fullmatch(STAGE_LINE_RE, line)
    assert f"| {expected:>10}] exit:   0, test-unit" in line


def test_format_stage_line_emits_start_offset_only_on_dst_change() -> None:
    import re
    from datetime import datetime, timedelta, timezone

    start_same = datetime(2026, 12, 27, 8, 0, 0, tzinfo=timezone(timedelta(hours=9)))
    end_same = datetime(2026, 12, 27, 8, 0, 4, tzinfo=timezone(timedelta(hours=9)))
    same_line = runtime.format_stage_line("test-unit", start_same, end_same, 4.0, 0)
    assert (
        same_line
        == "[2026-12-27 08:00:00 -> 2026-12-27 08:00:04 +09:00 |       4.0s] exit:   0, test-unit"
    )
    assert re.fullmatch(STAGE_LINE_RE, same_line)

    start_dst = datetime(2026, 11, 1, 1, 59, 58, tzinfo=timezone(timedelta(hours=-4)))
    end_dst = datetime(2026, 11, 1, 1, 0, 2, tzinfo=timezone(timedelta(hours=-5)))
    dst_line = runtime.format_stage_line("test-e2e", start_dst, end_dst, 4.0, 130)
    assert (
        dst_line
        == "[2026-11-01 01:59:58 -04:00 -> 2026-11-01 01:00:02 -05:00 |       4.0s] exit: 130, test-e2e"
    )
    assert re.fullmatch(STAGE_LINE_RE, dst_line)


@pytest.mark.parametrize(
    ("raw_rc", "expected"), [(-2, 130), (-15, 143), (-9, 137), (0, 0), (7, 7)]
)
def test_signal_returncode_normalization(raw_rc: int, expected: int) -> None:
    assert runtime._normalize_returncode(raw_rc) == expected


def test_stage_no_mise_leaf_emits_timeline_and_skips_preflight(tmp_path: Path) -> None:
    import re

    root = tmp_path.resolve()
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(SCRIPT),
            "--repository",
            str(root),
            "--no-mise",
            "--stage",
            "smoke",
            "--",
            sys.executable,
            "-c",
            "print('leaf-ok')",
        ],
        env={"PATH": "/nonexistent"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert lines[0] == "leaf-ok"
    assert len(lines) == 2
    match = re.fullmatch(STAGE_LINE_RE, lines[1])
    assert match is not None
    assert match.group(4) == "0"
    assert match.group(5) == "smoke"


def test_stage_preflight_failure_emits_no_timeline_line(tmp_path: Path, capsys) -> None:
    proc = _fake_popen(returncode=2, stdout="{}")
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(runtime.subprocess, "Popen", return_value=proc),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        rc = runtime.main(
            ["--repository", str(tmp_path), "--stage", "test-unit", "--", "pytest"]
        )
    assert rc == 2
    execute.assert_not_called()
    assert capsys.readouterr().out == ""


def test_substages_fail_fast_and_post_order_timeline(tmp_path: Path) -> None:
    import re

    root = tmp_path.resolve()
    log = root / "order.txt"
    fake_make = root / "fake_make.py"
    fake_make.write_text(
        f"#!{sys.executable}\n"
        "from pathlib import Path\n"
        "import sys\n"
        "sub = sys.argv[-1]\n"
        f"with Path({str(log)!r}).open('a') as f: f.write(sub + '\\n')\n"
        "print(f'[2026-12-27 08:00:00 -> 2026-12-27 08:00:01 +00:00 |       0.1s] exit:   {7 if sub == \"test-unit\" else 0}, {sub}', flush=True)\n"
        "sys.exit(7 if sub == 'test-unit' else 0)\n"
    )
    fake_make.chmod(0o755)
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(SCRIPT),
            "--repository",
            str(root),
            "--no-mise",
            "--stage",
            "test",
            "--substages",
            str(fake_make),
            "--",
            "test-prepare",
            "test-unit",
            "test-int",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 7
    assert log.read_text().splitlines() == ["test-prepare", "test-unit"]
    lines = result.stdout.splitlines()
    assert len(lines) == 3
    assert lines[0].endswith(", test-prepare")
    assert lines[1].endswith(", test-unit")
    match = re.fullmatch(STAGE_LINE_RE, lines[2])
    assert match is not None
    assert match.group(4) == "7"
    assert match.group(5) == "test"


@pytest.mark.parametrize(
    "argv",
    [
        ["--stage", "bad name", "--", "true"],
        ["--substages", "make", "--", "test-unit"],
        ["--stage", "test", "--substages", "make", "--"],
        ["--stage", "test", "--"],
    ],
)
def test_stage_cli_validation_errors_exit_2(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        runtime.main(argv)
    assert exc.value.code == 2


def test_run_child_keyboard_interrupt_sends_sigint_and_returns_130(
    tmp_path: Path,
) -> None:
    proc = _fake_popen(returncode=-15)
    proc.stdout = None
    proc.wait.side_effect = [KeyboardInterrupt]
    with (
        mock.patch.object(runtime.subprocess, "Popen", return_value=proc),
        mock.patch.object(runtime, "_terminate_process_group") as term,
    ):
        rc = runtime._run_child(["sleep", "60"], tmp_path, dict(os.environ))
    assert rc == 130
    assert term.call_args.kwargs["sig"] == runtime.signal.SIGINT
    assert term.call_args.kwargs["close_streams"] is False


def test_legacy_cli_preserves_double_dash_after_first_positional() -> None:
    _, args, command = runtime._parse_cli_args(
        ["--repository", ".", "npm", "test", "--", "--runInBand"]
    )
    assert args.repository == "."
    assert args.stage is None
    assert command == ["npm", "test", "--", "--runInBand"]


def test_stage_leaf_without_trailing_newline_starts_timeline_at_col_0(
    tmp_path: Path,
) -> None:
    import re

    root = tmp_path.resolve()
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(SCRIPT),
            "--repository",
            str(root),
            "--no-mise",
            "--stage",
            "smoke",
            "--",
            sys.executable,
            "-c",
            "import sys; sys.stdout.write('ok')",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout.startswith("ok\n[")
    lines = result.stdout.splitlines()
    assert len(lines) == 2
    assert re.fullmatch(STAGE_LINE_RE, lines[1])


def test_run_child_keyboard_interrupt_in_stdout_write_sends_sigint_and_returns_130(
    tmp_path: Path,
) -> None:
    proc = _fake_popen(returncode=-15)
    proc.stdout = mock.MagicMock()
    proc.stdout.fileno.return_value = 99
    with (
        mock.patch.object(runtime.sys.stdout, "isatty", return_value=False),
        mock.patch.object(runtime.subprocess, "Popen", return_value=proc),
        mock.patch.object(runtime.os, "read", return_value=b"partial"),
        mock.patch.object(
            runtime, "_write_stdout_chunk", side_effect=KeyboardInterrupt
        ),
        mock.patch.object(runtime, "_drain_fd_nonblocking", return_value=None),
        mock.patch.object(runtime, "_terminate_process_group") as term,
    ):
        rc = runtime._run_child(["echo", "partial"], tmp_path, dict(os.environ))
    assert rc == 130
    assert term.call_args.kwargs["sig"] == runtime.signal.SIGINT
    assert term.call_args.kwargs["close_streams"] is False


def test_run_child_inherits_stdout_when_isatty(tmp_path: Path) -> None:
    proc = _fake_popen(returncode=0)
    proc.stdout = None
    proc.wait.return_value = 0
    with (
        mock.patch.object(runtime.sys.stdout, "isatty", return_value=True),
        mock.patch.object(runtime.subprocess, "Popen", return_value=proc) as popen,
    ):
        assert runtime._run_child(["true"], tmp_path, dict(os.environ)) == 0
    assert popen.call_args.kwargs["stdout"] is None
