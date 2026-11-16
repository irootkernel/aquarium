from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/aquarium/skills/test-setup/scripts/run_prepared.py"
spec = importlib.util.spec_from_file_location("test_runtime_candidate", SCRIPT)
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


@pytest.mark.parametrize(
    "missing", [{"node": [{"installed": False}]}, [], None, "invalid"]
)
def test_missing_or_unverifiable_preparation_does_not_run_command(tmp_path, missing):
    result = SimpleNamespace(returncode=0, stdout=json.dumps(missing))
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(runtime.subprocess, "run", return_value=result),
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
    result = SimpleNamespace(returncode=2, stdout="{}")
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(runtime.subprocess, "run", return_value=result),
        mock.patch.object(runtime.os, "execvpe") as execute,
    ):
        assert runtime.main(["--repository", str(tmp_path), "--", "cargo", "test"]) == 2
    execute.assert_not_called()


def test_prepared_command_uses_native_exec_without_installation(tmp_path):
    result = SimpleNamespace(returncode=0, stdout="{}")
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(runtime.subprocess, "run", return_value=result) as probe,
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
        mock.patch.object(runtime.subprocess, "run") as probe,
    ):
        assert runtime.main(["--repository", str(root), "--", "pytest"]) == 2
    probe.assert_not_called()


@pytest.mark.parametrize("missing", [False, True])
def test_cli_preserves_native_exit_and_refuses_missing_pin_before_exec(
    tmp_path, missing
):
    import os
    import subprocess
    import sys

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
        " os.execv(sys.argv[3], sys.argv[3:])\n"
    )
    mise.chmod(0o755)
    marker = root / "executed"
    child = (
        "from pathlib import Path; import sys; "
        f"Path({str(marker)!r}).write_text('yes'); "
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
    assert ("native failure detail" in result.stderr) == (not missing)


@pytest.mark.parametrize("repository_selected", [True, False])
def test_cli_normalizes_parent_alias_without_losing_final_symlink_provenance(
    tmp_path, repository_selected
):
    import os
    import subprocess
    import sys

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
        mock.patch.object(runtime.subprocess, "run") as probe,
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
    result = SimpleNamespace(returncode=0, stdout="{}", stderr=private_detail)
    if failure == "invalid-json":
        result.stdout = private_detail
    with (
        mock.patch.object(runtime.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(
            runtime.subprocess,
            "run",
            return_value=result,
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
        mock.patch.object(runtime.subprocess, "run") as probe,
    ):
        assert runtime.main(["--repository", str(root), "--", "pytest"]) == 2
    probe.assert_not_called()
