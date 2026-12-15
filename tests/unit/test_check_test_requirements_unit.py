"""Minimum-version admission and mise/.venv pinning for test requirements."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
from packaging.version import Version

SCRIPT = Path(__file__).parents[1] / "check_test_requirements.py"
SPEC = importlib.util.spec_from_file_location("check_test_requirements", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


@pytest.mark.parametrize("installed", ["9.1.1", "9.2.0", "10.0.0", "10.0.0rc1"])
def test_equal_and_higher_dependency_versions_are_admitted(installed: str) -> None:
    assert (
        checker.dependency_errors({"pytest": Version("9.1.1")}, {"pytest": installed})
        == []
    )


@pytest.mark.parametrize("installed", ["9.1.0", "9.1.1rc1"])
def test_lower_dependency_versions_are_rejected(installed: str) -> None:
    assert checker.dependency_errors(
        {"pytest": Version("9.1.1")}, {"pytest": installed}
    )


def test_missing_distribution_remains_a_prerequisite_failure() -> None:
    assert checker.dependency_errors({"pytest": Version("9.1.1")}, {})


@pytest.mark.parametrize("installed", ["0.16.2", "0.16.8", "0.16.10", "0.17.0"])
def test_standalone_ruff_equal_or_above_minimum_is_admitted(installed: str) -> None:
    assert checker.dependency_errors({"ruff": Version("0.16.2")}, {}) == []
    assert checker.ruff_error(f"ruff {installed}\n", 0, Version("0.16.2")) is None


@pytest.mark.parametrize(
    ("output", "exit_code"), [("ruff 0.16.1", 0), ("unavailable", 1)]
)
def test_old_or_failed_ruff_is_rejected(output: str, exit_code: int) -> None:
    assert checker.ruff_error(output, exit_code, Version("0.16.2"))


def test_minimum_declarations_normalize_names_and_preserve_bounds(
    tmp_path: Path,
) -> None:
    path = tmp_path / "requirements.txt"
    path.write_text("# Development minimums\nPyYAML >= 6.0.3\nruff>=0.16.2\n")
    assert checker.read_minimums(path) == {
        "pyyaml": Version("6.0.3"),
        "ruff": Version("0.16.2"),
    }


@pytest.mark.parametrize(
    "content", ["pytest==9.1.1", "pytest>=9.1.1,<10", "pytest>=9.1.1\nPyTest>=9.2.0"]
)
def test_fixed_upper_bounded_or_duplicate_declarations_are_rejected(
    tmp_path: Path, content: str
) -> None:
    path = tmp_path / "requirements.txt"
    path.write_text(content)
    with pytest.raises(ValueError):
        checker.read_minimums(path)


def test_read_mise_python_pin_reads_tools_python(tmp_path: Path) -> None:
    mise_toml = tmp_path / "mise.toml"
    mise_toml.write_text('[tools]\npython = "3.14.6"\n', encoding="utf-8")
    assert checker.read_mise_python_pin(mise_toml) == "3.14.6"


def test_read_mise_python_pin_rejects_missing_pin(tmp_path: Path) -> None:
    mise_toml = tmp_path / "mise.toml"
    mise_toml.write_text("[tools]\n", encoding="utf-8")
    with pytest.raises(ValueError):
        checker.read_mise_python_pin(mise_toml)


def test_selected_mise_python_install_path_uses_zero_install_env(
    tmp_path: Path,
) -> None:
    install_dir = (tmp_path / "mise-installs/python/3.14.6").resolve()
    install_dir.mkdir(parents=True)
    payload = {
        "python": [
            {
                "version": "3.14.6",
                "requested_version": "3.14.6",
                "install_path": str(install_dir),
                "installed": True,
                "active": True,
            }
        ]
    }
    fake_result = SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
    with (
        mock.patch.object(checker.shutil, "which", return_value="/prepared/mise"),
        mock.patch.object(
            checker.subprocess, "run", return_value=fake_result
        ) as run_mock,
    ):
        assert (
            checker.selected_mise_python_install_path(tmp_path, "3.14.6") == install_dir
        )
    assert run_mock.call_args.args[0] == ["/prepared/mise", "ls", "--current", "--json"]
    assert run_mock.call_args.kwargs["env"]["MISE_AUTO_INSTALL"] == "0"
    assert run_mock.call_args.kwargs["env"]["MISE_EXEC_AUTO_INSTALL"] == "0"


def _make_venv(repo_root: Path, home_dir: Path) -> Path:
    venv_bin = repo_root / ".venv" / "bin"
    venv_bin.mkdir(parents=True)
    (repo_root / ".venv" / "pyvenv.cfg").write_text(
        f"home = {home_dir}\ninclude-system-site-packages = false\n",
        encoding="utf-8",
    )
    return venv_bin / "python"


def test_interpreter_errors_accepts_valid_matching_venv(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    mise_install = tmp_path / "mise/installs/python/3.14.6"
    (mise_install / "bin").mkdir(parents=True)
    venv_python = _make_venv(repo_root, mise_install / "bin")

    assert (
        checker.interpreter_errors(
            repo_root,
            executable=venv_python,
            base_prefix=mise_install,
            python_version="3.14.6",
            expected_version="3.14.6",
            mise_install_path=mise_install,
        )
        == []
    )


def test_interpreter_errors_refuses_missing_venv(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    mise_install = tmp_path / "mise/installs/python/3.14.6"
    mise_install.mkdir(parents=True)

    errors = checker.interpreter_errors(
        repo_root,
        executable=Path("/usr/bin/python3"),
        base_prefix=mise_install,
        python_version="3.14.6",
        expected_version="3.14.6",
        mise_install_path=mise_install,
    )
    assert any(".venv is missing" in err for err in errors)


def test_interpreter_errors_refuses_alternate_path_fallback(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    mise_install = tmp_path / "mise/installs/python/3.14.6"
    (mise_install / "bin").mkdir(parents=True)
    _make_venv(repo_root, mise_install / "bin")

    errors = checker.interpreter_errors(
        repo_root,
        executable=Path("/usr/bin/python3"),
        base_prefix=mise_install,
        python_version="3.14.6",
        expected_version="3.14.6",
        mise_install_path=mise_install,
    )
    assert any("must run from repository .venv" in err for err in errors)


def test_interpreter_errors_refuses_wrong_base_python(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    mise_install = tmp_path / "mise/installs/python/3.14.6"
    (mise_install / "bin").mkdir(parents=True)
    framework_python = tmp_path / "Library/Frameworks/Python.framework/Versions/3.14"
    (framework_python / "bin").mkdir(parents=True)
    venv_python = _make_venv(repo_root, framework_python / "bin")

    errors = checker.interpreter_errors(
        repo_root,
        executable=venv_python,
        base_prefix=framework_python,
        python_version="3.14.6",
        expected_version="3.14.6",
        mise_install_path=mise_install,
    )
    assert any("base Python" in err for err in errors)
    assert any("pyvenv.cfg home" in err for err in errors)


def test_interpreter_errors_refuses_mismatched_mise_version(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    mise_install = tmp_path / "mise/installs/python/3.14.6"
    (mise_install / "bin").mkdir(parents=True)
    venv_python = _make_venv(repo_root, mise_install / "bin")

    errors = checker.interpreter_errors(
        repo_root,
        executable=venv_python,
        base_prefix=mise_install,
        python_version="3.13.5",
        expected_version="3.14.6",
        mise_install_path=mise_install,
    )
    assert any("does not match mise.toml pin" in err for err in errors)


@pytest.mark.parametrize("missing_mod", ["execnet", "xdist"])
def test_module_errors_refuses_missing_execnet_or_xdist(missing_mod: str) -> None:
    def fake_import(name: str):
        if name == missing_mod:
            raise ModuleNotFoundError(name)
        return object()

    with mock.patch.object(checker.importlib, "import_module", side_effect=fake_import):
        errors = checker.module_errors()
    assert errors == [f"unimportable module {missing_mod}: ModuleNotFoundError"]


@pytest.mark.parametrize(
    ("exc", "exc_name"),
    [
        (ImportError("broken native extension"), "ImportError"),
        (RuntimeError("init failed"), "RuntimeError"),
    ],
)
def test_main_rejects_discoverable_but_unimportable_module_with_exit_2(
    tmp_path: Path, monkeypatch, capsys, exc: Exception, exc_name: str
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / "requirements.txt").write_text("ruff>=0.16.2\n", encoding="utf-8")
    (repo_root / "mise.toml").write_text(
        '[tools]\npython = "3.14.6"\n', encoding="utf-8"
    )
    mise_install = tmp_path / "mise/installs/python/3.14.6"
    (mise_install / "bin").mkdir(parents=True)
    venv_python = _make_venv(repo_root, mise_install / "bin")
    monkeypatch.chdir(repo_root)
    monkeypatch.setattr(checker.sys, "argv", ["check_test_requirements.py", "ruff"])
    monkeypatch.setattr(checker.sys, "executable", str(venv_python))
    monkeypatch.setattr(checker.sys, "base_prefix", str(mise_install))
    monkeypatch.setattr(checker.platform, "python_version", lambda: "3.14.6")

    def fake_import(name: str):
        if name == "xdist":
            raise exc
        return object()

    ruff_ok = SimpleNamespace(returncode=0, stdout="ruff 0.17.7\n", stderr="")
    with (
        mock.patch.object(importlib.util, "find_spec", return_value=object()),
        mock.patch.object(checker.importlib, "import_module", side_effect=fake_import),
        mock.patch.object(
            checker, "selected_mise_python_install_path", return_value=mise_install
        ),
        mock.patch.object(checker.subprocess, "run", return_value=ruff_ok),
    ):
        assert importlib.util.find_spec("xdist") is not None
        assert checker.main() == 2

    err = capsys.readouterr().err
    assert f"unimportable module xdist: {exc_name}" in err
