from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[1]
GLOBAL_SCRIPT = (
    ROOT / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
)
PROJECT_SCRIPT = ROOT / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
SORAGE_CONFIG = (ROOT / "tests/fixtures/sorage-v0.1.2-config.yaml").read_text(
    encoding="utf-8"
)

sys.path.insert(0, str(GLOBAL_SCRIPT.parent))

import inspect_global_tools

HERDR_ZCODE_VERSION = {
    "name": "herdr-zcode",
    "version": "0.2.1",
    "runtimes": ["core"],
    "osc7501": True,
    "minZcodeAppVersion": "4.2.1",
    "capabilities": [
        "core",
        "osc7501",
        "catalogFile",
        "prepareIsolated",
        "checkDesktop",
    ],
}
HERDR_ZCODE_DESKTOP = {
    "compatible": True,
    "appVersion": "4.2.1",
    "minZcodeAppVersion": "4.2.1",
    "nodeVersion": "24.21.0",
    "electronVersion": "44.7.0",
    "build": "SECRET_BUILD",
    "appBundle": "/private/SECRET_BUNDLE",
}
HERDR_ZCODE_DESKTOP_REFUSAL = {
    "compatible": False,
    "reason": "app_bundle_missing",
    "message": "SECRET_MESSAGE",
    "appBundle": "/private/SECRET_BUNDLE",
    "appVersion": None,
    "minZcodeAppVersion": "4.2.1",
}


@pytest.fixture
def herdr_zcode_inspection(tmp_path, monkeypatch):
    inspector = inspect_global_tools.load_inspector()
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    home = tmp_path / "home"
    home.mkdir()
    codex = home / ".codex"
    installed_bin = home / ".local/bin"
    installed_bin.mkdir(parents=True)
    for name in ("herdr-zcode", "node", "npm"):
        tool = installed_bin / name
        tool.touch()
        tool.chmod(0o755)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(codex))
    monkeypatch.setenv("PATH", str(installed_bin))
    skill = home / ".agents/skills/use-herdr-zcode"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: use-herdr-zcode\n---\n", encoding="utf-8"
    )
    (skill / "references/herdr-core.md").write_text("Herdr Core\n", encoding="utf-8")
    responses = {
        ("herdr-zcode", "--version", "--json"): (0, HERDR_ZCODE_VERSION),
        ("herdr-zcode", "--check-desktop", "--json"): (0, HERDR_ZCODE_DESKTOP),
        ("node", "--version"): (0, b"v20.0.0\n"),
        ("npm", "--version"): (0, b"11.19.0\n"),
    }
    calls = []

    def run(args, **kwargs):
        command = (Path(args[0]).name, *args[1:])
        calls.append((args, kwargs))
        response = responses[command]
        if isinstance(response, Exception):
            raise response
        exit_code, output = response
        if isinstance(output, dict):
            output = json.dumps(output).encode()
        return subprocess.CompletedProcess(args, exit_code, output, b"SECRET_STDERR")

    monkeypatch.setattr(inspector.subprocess, "run", run)

    def inspect():
        result = inspect_global_tools.inspect_global(
            str(tmp_path), 2.5, components=("herdr-zcode", "lora")
        )
        assert list(result["tools"]) == ["herdr-zcode", "lora"]
        assert "SECRET_" not in json.dumps(result["tools"]["herdr-zcode"])
        return result["tools"]["herdr-zcode"]

    return inspect, responses, calls, home, installed_bin, skill


@pytest.mark.parametrize(
    "override", ["/private/SECRET_OVERRIDE", "relative/SECRET_OVERRIDE"]
)
def test_herdr_zcode_hardened_probe_contract(
    herdr_zcode_inspection, monkeypatch, override
):
    inspect, _, calls, home, installed_bin, skill = herdr_zcode_inspection
    removed = (
        "NVM_DIR",
        "HERDR_ZCODE_APP_BUNDLE",
        "NODE_OPTIONS",
        "NODE_PATH",
        "ELECTRON_RUN_AS_NODE",
        "NPM_CONFIG_CACHE",
        "npm_config_registry",
    )
    for name in removed:
        monkeypatch.setenv(name, override)
    monkeypatch.setenv("MISE_AUTO_INSTALL", "1")
    monkeypatch.setenv("MISE_EXEC_AUTO_INSTALL", "1")
    monkeypatch.setenv("PATH", f":relative:{installed_bin}:")
    result = inspect()
    assert result["selection_state"] == "path_matches_canonical"
    assert set(result) == {
        "selection_state",
        "cli",
        "desktop",
        "installation_prerequisites",
        "paired_skill",
    }
    ok = {
        "attempted": True,
        "ok": True,
        "exit_code": 0,
        "timed_out": False,
        "reason": None,
    }
    assert result["cli"] == {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": True,
        "status": "installed",
        "version": "0.2.1",
        "version_supported": True,
        "native_capabilities_verified": True,
        "min_zcode_app_version": "4.2.1",
        "version_probe": ok,
    }
    assert result["desktop"] == {
        "status": "compatible",
        "compatible": True,
        "app_version": "4.2.1",
        "min_zcode_app_version": "4.2.1",
        "node_version": "24.21.0",
        "electron_version": "44.7.0",
        "probe": ok,
    }
    assert result["installation_prerequisites"] == {
        "node": {
            "installed": True,
            "version": "v20.0.0",
            "supported": True,
            "minimum": "20.0.0",
            "probe": ok,
        },
        "npm": {
            "installed": True,
            "version": "11.19.0",
            "supported": True,
            "minimum": None,
            "probe": ok,
        },
    }
    assert result["paired_skill"] == {
        "status": "configured",
        "canonical_present": True,
        "duplicate": False,
        "unsafe_tree": False,
        "unexpected_entries": False,
        "frontmatter_valid": True,
        "shadowed_by_sibling_dirs": [],
        "files": [
            {
                "path": name,
                "present": True,
                "sha256": hashlib.sha256((skill / name).read_bytes()).hexdigest(),
            }
            for name in ("SKILL.md", "references/herdr-core.md")
        ],
    }
    assert [args for args, _ in calls] == [
        [str(installed_bin / "herdr-zcode"), "--version", "--json"],
        [str(installed_bin / "herdr-zcode"), "--check-desktop", "--json"],
        [str(installed_bin / "node"), "--version"],
        [str(installed_bin / "npm"), "--version"],
    ]
    for _, call in calls:
        assert call["cwd"] == "/" and call["timeout"] == 2.5
        environment = call["env"]
        assert environment["HOME"] == str(home)
        assert environment["PATH"] == str(installed_bin)
        assert set(removed).isdisjoint(environment)
        assert environment["NPM_CONFIG_UPDATE_NOTIFIER"] == "false"
        assert (
            environment["MISE_AUTO_INSTALL"]
            == environment["MISE_EXEC_AUTO_INSTALL"]
            == "0"
        )


@pytest.mark.parametrize(
    "version,supported",
    [
        ("0.2.1", True),
        ("v0.2.1", True),
        ("0.2.1+build.1", True),
        ("0.2.99+build.1", True),
        ("0.2.0", False),
        ("0.1.99", False),
        ("0.2.1-rc.1", False),
        ("0.3.0", False),
        ("1.0.0", False),
        ("9.4.0+build.1", False),
    ],
)
def test_herdr_zcode_version_floor(herdr_zcode_inspection, version, supported):
    inspect, responses, *_ = herdr_zcode_inspection
    responses[("herdr-zcode", "--version", "--json")] = (
        0,
        {**HERDR_ZCODE_VERSION, "version": version},
    )
    result = inspect()
    assert result["cli"]["version_supported"] is supported
    assert result["cli"]["status"] == ("installed" if supported else "degraded")
    assert result["desktop"]["status"] == "compatible"


@pytest.mark.parametrize(
    "field,value,reason",
    [
        ("name", {}, "invalid_response"),
        ("minZcodeAppVersion", 3.18, "invalid_response"),
        ("minZcodeAppVersion", "04.2.1", "invalid_response"),
        ("minZcodeAppVersion", "4.2.0", "invalid_response"),
        ("minZcodeAppVersion", "3.18.2", "invalid_response"),
        ("runtimes", ["core", {}], "invalid_response"),
        ("capabilities", ["core", []], "invalid_response"),
        ("osc7501", 1, "invalid_response"),
        ("osc7501", False, "missing_capabilities"),
        ("runtimes", ["tui"], "missing_capabilities"),
        ("runtimes", ["tui", "core"], "missing_capabilities"),
        ("runtimes", [], "missing_capabilities"),
        *[
            (
                "capabilities",
                [
                    name
                    for name in HERDR_ZCODE_VERSION["capabilities"]
                    if name != missing
                ],
                "missing_capabilities",
            )
            for missing in HERDR_ZCODE_VERSION["capabilities"]
        ],
    ],
)
def test_herdr_zcode_bad_version_fields_do_not_block_desktop(
    herdr_zcode_inspection, field, value, reason
):
    inspect, responses, *_ = herdr_zcode_inspection
    responses[("herdr-zcode", "--version", "--json")] = (
        0,
        {**HERDR_ZCODE_VERSION, field: value},
    )
    result = inspect()
    assert result["cli"]["status"] == "degraded"
    assert result["cli"]["version_probe"]["reason"] == reason
    assert result["cli"]["version_probe"]["exit_code"] == 0
    assert result["desktop"]["status"] == "compatible"


@pytest.mark.parametrize(
    "response,reason,exit_code",
    [
        ((0, b"\xff"), "invalid_utf8", 0),
        ((0, b'{"name":"herdr-zcode","name":"bad"}'), "invalid_json", 0),
        ((0, b'{"extra":NaN}'), "invalid_json", 0),
        ((0, b'{"extra":Infinity}'), "invalid_json", 0),
        ((0, b'{"extra":1e309}'), "invalid_json", 0),
        ((0, b'{"extra":[[[0'), "invalid_json", 0),
        ((0, b"[]"), "invalid_response", 0),
        ((7, HERDR_ZCODE_VERSION), "nonzero_exit", 7),
        (subprocess.TimeoutExpired("SECRET_COMMAND", 2.5), "timeout", None),
        (OSError("SECRET_ERROR"), "execution_failed", None),
    ],
)
def test_herdr_zcode_probe_failures_keep_exit_and_siblings(
    herdr_zcode_inspection, response, reason, exit_code
):
    inspect, responses, *_ = herdr_zcode_inspection
    responses[("herdr-zcode", "--version", "--json")] = response
    result = inspect()
    assert result["cli"]["version_probe"] == {
        "attempted": True,
        "ok": False,
        "exit_code": exit_code,
        "timed_out": reason == "timeout",
        "reason": reason,
    }
    assert result["cli"]["version"] is None
    assert result["desktop"]["status"] == "compatible"
    assert result["paired_skill"]["status"] == "configured"


def test_herdr_zcode_json_recursion_failure_isolated(
    herdr_zcode_inspection, monkeypatch
):
    inspect, *_ = herdr_zcode_inspection
    inspector = inspect_global_tools.load_inspector()
    decoder = mock.Mock(
        side_effect=[RecursionError("SECRET_RECURSION"), HERDR_ZCODE_DESKTOP]
    )
    monkeypatch.setattr(inspector, "strict_json_loads", decoder)
    result = inspect()
    assert result["cli"]["version_probe"]["reason"] == "invalid_json"
    assert result["cli"]["version_probe"]["exit_code"] == 0
    assert result["desktop"]["status"] == "compatible"


@pytest.mark.parametrize(
    "exit_code,payload,status,reason",
    [
        (1, HERDR_ZCODE_DESKTOP_REFUSAL, "incompatible", "app_bundle_missing"),
        (0, HERDR_ZCODE_DESKTOP_REFUSAL, "unverifiable", "invalid_response"),
        (1, HERDR_ZCODE_DESKTOP, "unverifiable", "invalid_response"),
        (
            1,
            {**HERDR_ZCODE_DESKTOP_REFUSAL, "reason": []},
            "unverifiable",
            "invalid_response",
        ),
        (
            1,
            {**HERDR_ZCODE_DESKTOP_REFUSAL, "reason": "SECRET_UNKNOWN"},
            "unverifiable",
            "invalid_response",
        ),
        (
            0,
            {**HERDR_ZCODE_DESKTOP, "compatible": 1},
            "unverifiable",
            "invalid_response",
        ),
        (
            0,
            {**HERDR_ZCODE_DESKTOP, "minZcodeAppVersion": 3},
            "unverifiable",
            "invalid_response",
        ),
        (
            0,
            {**HERDR_ZCODE_DESKTOP, "appVersion": "4.2.0"},
            "unverifiable",
            "invalid_response",
        ),
        (
            0,
            {**HERDR_ZCODE_DESKTOP, "minZcodeAppVersion": "4.2.0"},
            "unverifiable",
            "invalid_response",
        ),
        (
            1,
            {**HERDR_ZCODE_DESKTOP_REFUSAL, "minZcodeAppVersion": "3.18.2"},
            "unverifiable",
            "invalid_response",
        ),
    ],
)
def test_herdr_zcode_desktop_refusal_is_redacted(
    herdr_zcode_inspection, exit_code, payload, status, reason
):
    inspect, responses, *_ = herdr_zcode_inspection
    responses[("herdr-zcode", "--check-desktop", "--json")] = (exit_code, payload)
    result = inspect()
    assert result["desktop"]["status"] == status
    assert result["desktop"]["probe"]["reason"] == reason
    assert result["desktop"]["probe"]["exit_code"] == exit_code
    assert result["cli"]["status"] == "installed"


def test_herdr_zcode_disagreeing_verified_minimums_degrade_only_desktop(
    herdr_zcode_inspection,
):
    inspect, responses, calls, *_ = herdr_zcode_inspection
    responses[("herdr-zcode", "--version", "--json")] = (
        0,
        {**HERDR_ZCODE_VERSION, "minZcodeAppVersion": "4.3.0"},
    )
    result = inspect()
    assert [args[1] for args, _ in calls[:2]] == ["--version", "--check-desktop"]
    assert result["cli"]["status"] == "installed"
    assert result["cli"]["min_zcode_app_version"] == "4.3.0"
    assert result["desktop"]["status"] == "unverifiable"
    assert result["desktop"]["compatible"] is None
    assert result["desktop"]["min_zcode_app_version"] is None
    assert result["desktop"]["probe"] == {
        "attempted": True,
        "ok": False,
        "exit_code": 0,
        "timed_out": False,
        "reason": "desktop_minimum_mismatch",
    }


def test_herdr_zcode_prerequisites_do_not_change_cli_or_desktop(herdr_zcode_inspection):
    inspect, responses, _, _, installed_bin, _ = herdr_zcode_inspection
    (installed_bin / "node").unlink()
    responses[("npm", "--version")] = (1, b"SECRET_NPM_OUTPUT")
    first = inspect()
    assert (
        first["installation_prerequisites"]["node"]["probe"]["reason"]
        == "executable_missing"
    )
    assert (
        first["installation_prerequisites"]["npm"]["probe"]["reason"] == "nonzero_exit"
    )
    node = installed_bin / "node"
    node.touch()
    node.chmod(0o755)
    responses[("node", "--version")] = (0, b"v19.9.0")
    second = inspect()
    assert second["installation_prerequisites"]["node"]["version"] == "v19.9.0"
    assert not second["installation_prerequisites"]["node"]["supported"]
    assert first["cli"] == second["cli"]
    assert first["desktop"] == second["desktop"]


def test_herdr_zcode_accepts_canonical_npm_link_and_filters_relative_path(
    herdr_zcode_inspection, monkeypatch
):
    inspect, _, calls, home, installed_bin, _ = herdr_zcode_inspection
    launcher = installed_bin / "herdr-zcode"
    target = home / ".local/lib/node_modules/herdr-zcode/bin/herdr-zcode"
    target.parent.mkdir(parents=True)
    launcher.rename(target)
    launcher.symlink_to("../lib/node_modules/herdr-zcode/bin/herdr-zcode")
    alias = home / "alias"
    alias.symlink_to(installed_bin, target_is_directory=True)
    monkeypatch.setenv("PATH", str(alias))
    assert inspect()["selection_state"] == "path_matches_canonical"
    monkeypatch.chdir(home)
    monkeypatch.setenv("PATH", ":.local/bin")
    assert inspect()["selection_state"] == "canonical_only"
    launcher.unlink()
    calls.clear()
    assert inspect()["selection_state"] == "missing"
    assert not calls


def test_herdr_zcode_reports_shadowing_then_unsafe_canonical(
    herdr_zcode_inspection, monkeypatch
):
    inspect, _, calls, home, installed_bin, _ = herdr_zcode_inspection
    other = home / "other"
    other.mkdir()
    executable = other / "herdr-zcode"
    executable.touch()
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", f"{other}:{installed_bin}")
    assert inspect()["selection_state"] == "path_shadows_canonical"
    launcher = installed_bin / "herdr-zcode"
    launcher.unlink()
    launcher.symlink_to(executable)
    assert inspect()["selection_state"] == "path_with_unsafe_canonical"
    monkeypatch.setenv("PATH", str(installed_bin))
    calls.clear()
    result = inspect()
    assert result["selection_state"] == "unsafe_path"
    assert result["desktop"]["status"] == "not_checked"
    assert all(Path(args[0]).name != "herdr-zcode" for args, _ in calls)
    monkeypatch.setenv("PATH", "")
    assert inspect()["selection_state"] == "unsafe_canonical"


def test_herdr_zcode_refuses_unsafe_canonical_launcher_reached_through_path_alias(
    herdr_zcode_inspection, monkeypatch
):
    inspect, _, calls, home, installed_bin, _ = herdr_zcode_inspection
    launcher = installed_bin / "herdr-zcode"
    unauthorized = home / "unauthorized-executable"
    launcher.rename(unauthorized)
    launcher.symlink_to(unauthorized)
    alias = home / "alias"
    alias.symlink_to(installed_bin, target_is_directory=True)
    monkeypatch.setenv("PATH", str(alias))

    result = inspect()
    assert result["selection_state"] == "unsafe_path"
    assert result["cli"]["version_probe"]["reason"] == "unsafe_executable"
    assert result["desktop"]["status"] == "not_checked"
    assert [Path(args[0]).name for args, _ in calls] == ["node", "npm"]


def test_herdr_zcode_probes_distinct_path_when_canonical_parent_loops(
    herdr_zcode_inspection, monkeypatch
):
    inspect, _, calls, home, installed_bin, _ = herdr_zcode_inspection
    path_bin = home / "other-bin"
    installed_bin.rename(path_bin)
    installed_bin.symlink_to(installed_bin.name, target_is_directory=True)
    monkeypatch.setenv("PATH", str(path_bin))

    result = inspect()
    assert result["selection_state"] == "path_with_unsafe_canonical"
    assert result["cli"]["status"] == "installed"
    assert result["desktop"]["status"] == "compatible"
    assert [args for args, _ in calls[:2]] == [
        [str(path_bin / "herdr-zcode"), "--version", "--json"],
        [str(path_bin / "herdr-zcode"), "--check-desktop", "--json"],
    ]

    calls.clear()
    monkeypatch.setenv("PATH", str(installed_bin))
    assert inspect()["selection_state"] == "unsafe_canonical"
    assert not calls


@pytest.mark.parametrize(
    "control", ["\x00", "\x0b", "\x0c", "\x1c", "\x7f", "\x85", "\u2028", "\u2029"]
)
def test_herdr_zcode_rejects_raw_frontmatter_control_characters(
    herdr_zcode_inspection, control
):
    inspect, _, _, _, _, skill = herdr_zcode_inspection
    (skill / "SKILL.md").write_bytes(
        f"---\nname: use-herdr-zcode\ndescription: A guide{control}\n---\n".encode()
    )

    paired = inspect()["paired_skill"]
    assert paired["status"] == "degraded"
    assert paired["frontmatter_valid"] is False


@pytest.mark.parametrize(
    "description,valid",
    [
        ("[unfinished", False),
        ("{unfinished", False),
        ("[a, b]", False),
        ('"unfinished', False),
        ("'unfinished", False),
        ("'A user''s guide'", True),
        ('"A guide: for executors"', True),
    ],
)
def test_herdr_zcode_frontmatter_requires_supported_scalar_values(
    herdr_zcode_inspection, description, valid
):
    inspect, _, _, _, _, skill = herdr_zcode_inspection
    (skill / "SKILL.md").write_text(
        f"---\nname: use-herdr-zcode\ndescription: {description}\n---\n",
        encoding="utf-8",
    )
    paired = inspect()["paired_skill"]
    assert paired["frontmatter_valid"] is valid
    assert paired["status"] == ("configured" if valid else "degraded")


def test_herdr_zcode_counts_only_the_active_codex_home_for_duplicates(
    herdr_zcode_inspection, monkeypatch
):
    inspect, _, _, home, _, _ = herdr_zcode_inspection
    custom_home = home / "active-codex"
    monkeypatch.setenv("CODEX_HOME", str(custom_home))
    (home / ".codex/skills/use-herdr-zcode").mkdir(parents=True)

    inactive = inspect()["paired_skill"]
    assert inactive["status"] == "configured"
    assert inactive["duplicate"] is False

    (custom_home / "skills/use-herdr-zcode").mkdir(parents=True)
    active = inspect()["paired_skill"]
    assert active["status"] == "degraded"
    assert active["duplicate"] is True


@pytest.mark.parametrize(
    "finding",
    [
        "missing",
        "frontmatter",
        "duplicate_name",
        "quoted_name",
        "symlink",
        "extra_file",
        "extra_dir",
        "duplicate",
        "read_error",
    ],
)
def test_herdr_zcode_strict_skill_structure(
    herdr_zcode_inspection, monkeypatch, finding
):
    inspect, _, _, home, _, skill = herdr_zcode_inspection
    skill_file = skill / "SKILL.md"
    reference = skill / "references/herdr-core.md"
    if finding == "missing":
        reference.unlink()
    elif finding == "frontmatter":
        skill_file.write_text("name: use-herdr-zcode\n", encoding="utf-8")
    elif finding in ("duplicate_name", "quoted_name"):
        key = "name" if finding == "duplicate_name" else '"name"'
        skill_file.write_text(
            f"---\nname: use-herdr-zcode\n{key}: use-herdr-zcode\n---\n",
            encoding="utf-8",
        )
    elif finding == "symlink":
        reference.unlink()
        reference.symlink_to(skill_file)
    elif finding == "extra_file":
        (skill / "SECRET_EXTRA").touch()
    elif finding == "extra_dir":
        (skill / "SECRET_EXTRA").mkdir()
    elif finding == "duplicate":
        (home / ".codex/skills/use-herdr-zcode").mkdir(parents=True)
    elif finding == "read_error":
        native_open = os.open

        def open_file(path, *args, **kwargs):
            if path == "herdr-core.md":
                raise PermissionError("SECRET_FILE")
            return native_open(path, *args, **kwargs)

        monkeypatch.setattr(os, "open", open_file)
    result = inspect()
    paired = result["paired_skill"]
    assert paired["status"] == "degraded"
    assert paired["canonical_present"]
    assert paired["duplicate"] == (finding == "duplicate")
    if finding == "read_error":
        assert paired["files"][1] == {
            "path": "references/herdr-core.md",
            "present": True,
            "sha256": None,
        }
    elif finding in ("extra_file", "extra_dir"):
        assert paired["unexpected_entries"]
    assert result["cli"]["status"] == "installed"


def test_mise_component_is_isolated(tmp_path, monkeypatch):
    inspector = mock.Mock()
    inspector.inspect_mise.return_value = {
        "status": "missing",
        "installed": False,
        "version": None,
        "probes": {},
    }
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    payload = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("mise",)
    )
    assert payload["tools"] == {
        "mise": {"cli": {"status": "missing", "installed": False, "version": None}}
    }
    inspector.inspect_mise.assert_called_once_with(1.0)
    assert len(inspector.mock_calls) == 1


@pytest.mark.parametrize("requested_other", [False, True])
def test_global_mise_in_non_git_home_does_not_infer_project_ownership(
    tmp_path, monkeypatch, requested_other
):
    inspector = inspect_global_tools.load_inspector()
    home = tmp_path / "home"
    home.mkdir()
    requested = tmp_path / "other"
    requested.mkdir()
    binary = home / ".local/bin/mise"
    binary.parent.mkdir(parents=True)
    binary.write_text("Non-executed global fixture.\n")
    monkeypatch.chdir(home)
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    with (
        mock.patch.object(
            inspector.shutil,
            "which",
            side_effect=lambda name: str(binary) if name == "mise" else None,
        ),
        mock.patch.object(
            inspector,
            "resolve_repository",
            side_effect=AssertionError("global diagnosis must not discover a Git root"),
        ),
        mock.patch.object(
            inspector,
            "run_command",
            return_value={
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "stdout": "2026.11.7 macos-arm64",
                "stderr": "",
            },
        ) as run,
    ):
        result = inspect_global_tools.inspect_global(
            str(requested) if requested_other else None, 1, components=("mise",)
        )
    assert not (home / ".git").exists()
    assert not (requested / ".git").exists()
    assert result["tools"]["mise"]["cli"]["status"] == "installed"
    assert result["tools"]["mise"]["cli"]["version"] == "2026.11.7"
    run.assert_called_once_with(
        [str(binary.resolve()), "--version"],
        Path("/"),
        1,
        environment_overrides={"MISE_AUTO_INSTALL": "0", "MISE_EXEC_AUTO_INSTALL": "0"},
    )


def test_aquarium_status_component_scope_is_isolated(tmp_path, monkeypatch):
    inspector = mock.Mock()
    diagnosis = {
        "schema": "aquarium-status-runtime-inspection/v1",
        "status": "missing",
        "bundled": {
            "plugin_version": "0.1.17",
            "source_sha256": "bundled-source",
        },
        "installed": None,
        "launcher": {
            "path": "/isolated/home/.local/bin/aquarium-status",
            "state": "missing",
        },
        "runtime_root": "/isolated/home/.local/share/aquarium-status",
        "action": "install",
    }
    status_inspector = mock.Mock(return_value=diagnosis)
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setattr(
        inspect_global_tools, "inspect_aquarium_status", status_inspector
    )

    payload = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("aquarium-status",)
    )

    assert payload["tools"] == {"aquarium-status": diagnosis}
    status_inspector.assert_called_once_with()
    assert inspector.method_calls == []


def test_aquarium_python_component_is_read_only_and_scoped(tmp_path, monkeypatch):
    inspector = mock.Mock()
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setenv("HOME", str(tmp_path))
    payload = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("aquarium-python",)
    )
    assert set(payload["tools"]) == {"aquarium-python"}
    result = payload["tools"]["aquarium-python"]
    assert result["status"] == "missing-prerequisite"
    assert result["component"] == "aquarium-python"
    assert not (tmp_path / ".aquarium").exists()
    assert inspector.method_calls == []


def test_other_component_scope_skips_aquarium_status(tmp_path, monkeypatch):
    inspector = mock.Mock()
    inspector.inspect_lora.return_value = {"status": "configured"}
    status_inspector = mock.Mock()
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setattr(
        inspect_global_tools, "inspect_aquarium_status", status_inspector
    )

    payload = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("lora",)
    )

    assert payload["tools"] == {"lora": {"status": "configured"}}
    status_inspector.assert_not_called()
    inspector.inspect_lora.assert_called_once_with()


class TestInspectGlobalTools:
    def setup_method(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary_directory.name)
        self.repository = self.base / "repository"
        self.home = self.base / "home"
        self.codex_home = self.base / "codex"
        self.bin_directory = self.base / "bin"
        for path in (self.repository, self.home, self.codex_home, self.bin_directory):
            path.mkdir()
        self.environment = os.environ.copy()
        for host_var in ("CLAUDE_CONFIG_DIR", "ZCODE_STORAGE_DIR"):
            self.environment.pop(host_var, None)
        self.environment.update(
            {
                "HOME": str(self.home),
                "CODEX_HOME": str(self.codex_home),
                "PATH": f"{self.bin_directory}:/usr/bin:/bin",
                "HAEPARI_HOME": "",
            }
        )
        subprocess.run(
            ["git", "init", "--quiet"],
            cwd=self.repository,
            env=self.environment,
            check=True,
        )

    def teardown_method(self) -> None:
        self.temporary_directory.cleanup()

    def run_inspector(
        self, script: Path, *, include_repository: bool = True
    ) -> dict[str, object]:
        arguments = [
            sys.executable,
            str(script),
            "--timeout-seconds",
            "1",
        ]
        if include_repository:
            arguments.extend(("--repository", str(self.repository)))
        completed = subprocess.run(
            arguments,
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )
        assert completed.returncode == 0, completed.stderr
        return json.loads(completed.stdout)

    @pytest.mark.parametrize(
        ("version", "supported"),
        [
            ("v0.1.18", False),
            ("v0.1.19", False),
            ("v0.1.20", False),
            ("v0.1.21", False),
            ("v0.1.20-rc.1", False),
            ("v0.2.0", False),
            ("0.2.0", False),
            ("v0.2.1", True),
            ("0.2.1", True),
            ("v0.2.9", True),
            ("v0.2.1-rc.1", False),
            ("v0.2.1+build.1", False),
            ("v0.2.01", False),
            ("v0.3.0", False),
            ("v1.0.0", False),
        ],
    )
    def test_gaori_global_version_floor(self, version: str, supported: bool) -> None:
        executable = self.bin_directory / "gaori"
        executable.write_text(
            f"#!/bin/sh\nprintf '%s\\n' '{json.dumps({'name': 'gaori', 'version': version})}'\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)

        with mock.patch.dict(os.environ, self.environment, clear=True):
            tool = inspect_global_tools.inspect_global(
                str(self.repository), 1.0, components=("gaori",)
            )["tools"]["gaori"]

        assert tool["cli"]["version"] == (None if version == "v0.2.01" else version)
        assert tool["cli"]["version_supported"] is supported
        assert tool["cli"]["status"] == ("installed" if supported else "degraded")

    @pytest.mark.parametrize("host", ["agy", "claude", "codex", "zcode"])
    @pytest.mark.parametrize("version", ["v0.2.1", "v0.2.9"])
    def test_gaori_global_accepts_additive_version_metadata_across_four_hosts(
        self, host: str, version: str
    ) -> None:
        payload = {
            "name": "gaori",
            "version": version,
            "capabilities": ["context_refs"],
            "read_schemas": [
                {"command": "runs show", "schema": "gaori.runs-show/v1"},
                {"command": "excerpt", "schema": "gaori.excerpt/v1"},
            ],
            "errors": [
                {"code": "publish_in_progress", "retryable": True},
                {"code": "run_not_found", "retryable": False},
            ],
        }
        executable = self.bin_directory / "gaori"
        executable.write_text(
            f"#!/bin/sh\nprintf '%s\\n' '{json.dumps(payload)}'\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)

        with mock.patch.dict(os.environ, self.environment, clear=True):
            result = inspect_global_tools.inspect_global(
                str(self.repository), 1.0, components=("gaori",), host=host
            )

        assert result["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
        cli = result["tools"]["gaori"]["cli"]
        assert cli["version"] == version
        assert cli["version_supported"] is True
        assert cli["status"] == "installed"

    @pytest.mark.parametrize(
        "payload",
        [
            {
                "schema": "gaori.error/v1",
                "tool_version": "v0.2.0",
                "error": {"code": "internal_error", "retryable": False},
            },
            {"name": "not-gaori", "version": "v0.2.0"},
            {"name": "gaori", "version": "v0.2.01"},
            {"name": "gaori", "version": "vv0.2.0"},
            {"name": "gaori", "version": "not-a-version"},
        ],
    )
    def test_gaori_global_version_fails_closed_on_error_or_wrong_name(
        self, payload: dict[str, object]
    ) -> None:
        executable = self.bin_directory / "gaori"
        executable.write_text(
            f"#!/bin/sh\nprintf '%s\\n' '{json.dumps(payload)}'\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)

        with mock.patch.dict(os.environ, self.environment, clear=True):
            cli = inspect_global_tools.inspect_global(
                str(self.repository), 1.0, components=("gaori",)
            )["tools"]["gaori"]["cli"]

        assert cli["version"] is None
        assert cli["version_supported"] is False
        assert cli["status"] == "degraded"

    @pytest.mark.parametrize(
        ("exit_code", "error_code", "expected_error_code"),
        [
            (3, "internal_error", "internal_error"),
            (0, "publish_in_progress", "publish_in_progress"),
            (3, "UNTRUSTED_GLOBAL_ERR", "invalid_error_envelope"),
        ],
    )
    def test_gaori_global_version_normalizes_error_envelope_probe(
        self, exit_code: int, error_code: str, expected_error_code: str
    ) -> None:
        payload = {
            "schema": "gaori.error/v1",
            "tool_version": "v0.2.0",
            "error": {
                "code": error_code,
                "retryable": error_code == "publish_in_progress",
            },
        }
        executable = self.bin_directory / "gaori"
        executable.write_text(
            f"#!/bin/sh\nprintf '%s\\n' '{json.dumps(payload)}'\nexit {exit_code}\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)

        with mock.patch.dict(os.environ, self.environment, clear=True):
            cli = inspect_global_tools.inspect_global(
                str(self.repository), 1.0, components=("gaori",)
            )["tools"]["gaori"]["cli"]

        assert cli["version"] is None
        assert cli["version_supported"] is False
        assert cli["version_probe"]["ok"] is False
        assert cli["version_probe"]["error_code"] == expected_error_code
        assert cli["status"] == "degraded"

    def test_gaori_global_missing_read_json_reference_degrades_paired_skill(
        self,
    ) -> None:
        assert inspect_global_tools.load_inspector().supported_gaori_version(
            "v0.2." + "1" * 4500
        )
        assert not inspect_global_tools.load_inspector().supported_gaori_version(
            "v0.1." + "1" * 4500
        )
        inspector = inspect_global_tools.load_inspector()
        execution = self.home / ".agents/skills/use-gaori"
        for name in inspector.GAORI_SKILL_FILES:
            if name == "references/read-json.md":
                continue
            path = execution / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("---\nname: use-gaori\n---\n", encoding="utf-8")
        with mock.patch.dict(os.environ, self.environment, clear=True):
            skill = inspect_global_tools.inspect_global(
                str(self.repository), 1.0, components=("gaori",)
            )["tools"]["gaori"]["paired_skill"]
        assert skill["status"] == "degraded"

    def test_global_inventory_has_only_user_global_scope(self) -> None:
        payload = self.run_inspector(GLOBAL_SCRIPT)

        assert payload["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
        assert payload["inspection_scope"] == "user_global"
        assert "repository" not in payload
        for name in (
            "sanho",
            "mulgae",
            "herdr-zcode",
            "gaori",
            "sorage",
            "podway",
            "haepari",
            "haeryong",
        ):
            assert "status" in payload["tools"][name]["cli"]
        assert payload["tools"]["sorage"]["cli"]["status"] == "missing"
        assert set(payload["tools"]["sorage"]["paired_skills"]) == {
            "use-sorage",
            "start-exchange",
            "join-exchange",
            "supervise-channel",
            "report-channel",
        }
        assert (
            payload["tools"]["sorage"]["paired_skill"]
            == payload["tools"]["sorage"]["paired_skills"]["use-sorage"]
        )
        assert "status" in payload["tools"]["dolgorae"]
        assert "installation_prerequisites" in payload["tools"]["mulgae"]
        assert payload["tools"]["haepari"]["cli"]["status"] == "missing"
        assert payload["tools"]["haepari"]["controller"]["status"] == (
            "home_unselected"
        )
        assert payload["tools"]["haepari"]["paired_skill"]["status"] == "missing"
        assert payload["tools"]["haeryong"]["cli"]["status"] == "missing"
        assert payload["tools"]["haeryong"]["paired_skill"]["status"] == "missing"
        assert payload["tools"]["haeryong"]["skill_pairing"]["status"] == (
            "cli_unobserved"
        )
        assert payload["tools"]["haeryong"]["service"]["status"] == "executable_missing"
        assert payload["tools"]["stack-diagram"]["status"] == "missing"
        assert "runtime_prerequisites" in payload["tools"]["stack-diagram"]
        for name in ("lora", "deslop", "humanizer", "im-not-ai", "stack-diagram"):
            assert "status" in payload["tools"][name]
            assert "cli" not in payload["tools"][name]
        assert "homes" in payload["tools"]["ouroboros"]
        assert "cli" in payload["tools"]["ouroboros"]
        assert set(payload["tools"]) == {
            "mise",
            "sanho",
            "dolgorae",
            "mulgae",
            "herdr-zcode",
            "gaori",
            "sorage",
            "podway",
            "haepari",
            "haeryong",
            "stack-diagram",
            "codegraph",
            "lora",
            "deslop",
            "humanizer",
            "im-not-ai",
            "ouroboros",
            "aquarium-status",
            "aquarium-python",
        }
        assert list(payload["tools"]) == list(inspect_global_tools.GLOBAL_COMPONENTS)

    def test_global_paired_skill_uses_only_agents_canonical_root(self) -> None:
        codex_skill = self.codex_home / "skills/use-sorage"
        codex_skill.mkdir(parents=True)
        codex_skill.joinpath("SKILL.md").write_text(
            "---\nname: use-sorage\ndescription: test\n---\n", encoding="utf-8"
        )

        payload = self.run_inspector(GLOBAL_SCRIPT)
        paired_skill = payload["tools"]["sorage"]["paired_skill"]
        assert paired_skill["status"] == "degraded"
        assert paired_skill["canonical_present"] is False

        agents_skill = self.home / ".agents/skills/use-sorage"
        agents_skill.mkdir(parents=True)
        agents_skill.joinpath("SKILL.md").write_text(
            "---\nname: use-sorage\ndescription: test\n---\n", encoding="utf-8"
        )

        payload = self.run_inspector(GLOBAL_SCRIPT)
        paired_skill = payload["tools"]["sorage"]["paired_skill"]
        assert paired_skill["status"] == "degraded"
        assert paired_skill["canonical_present"] is True

        for relative in inspect_global_tools.load_inspector().SORAGE_SKILL_FILES[1:]:
            target = agents_skill / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("Policy reference", encoding="utf-8")

        codex_skill.joinpath("SKILL.md").unlink()
        codex_skill.rmdir()
        payload = self.run_inspector(GLOBAL_SCRIPT)
        paired_skill = payload["tools"]["sorage"]["paired_skill"]
        assert paired_skill["status"] == "configured"
        assert paired_skill["installations"][0]["path"] == str(agents_skill)
        assert paired_skill == payload["tools"]["sorage"]["paired_skills"]["use-sorage"]
        assert (
            payload["tools"]["sorage"]["paired_skills"]["start-exchange"]["status"]
            == "missing"
        )
        assert (
            payload["tools"]["sorage"]["paired_skills"]["join-exchange"]["status"]
            == "missing"
        )
        assert (
            payload["tools"]["sorage"]["paired_skills"]["supervise-channel"]["status"]
            == "missing"
        )
        assert (
            payload["tools"]["sorage"]["paired_skills"]["report-channel"]["status"]
            == "missing"
        )

    @pytest.mark.parametrize(
        "skill_name",
        ("start-exchange", "join-exchange", "supervise-channel", "report-channel"),
    )
    @pytest.mark.parametrize(
        "case",
        ["valid", "missing", "partial", "invalid", "duplicate", "alternate", "symlink"],
    )
    def test_sorage_exchange_and_channel_skills_are_independent(
        self, skill_name: str, case: str
    ) -> None:
        inspector = inspect_global_tools.load_inspector()
        use_sorage = self.home / ".agents/skills/use-sorage"
        for relative in inspector.SORAGE_SKILL_FILES:
            path = use_sorage / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "---\nname: use-sorage\n---\n"
                if relative == "SKILL.md"
                else "Policy reference\n",
                encoding="utf-8",
            )
        all_extras = (
            "start-exchange",
            "join-exchange",
            "supervise-channel",
            "report-channel",
        )
        canonical = self.home / ".agents/skills" / skill_name
        alternate = self.codex_home / "skills" / skill_name
        required_map = {
            "start-exchange": inspector.SORAGE_START_EXCHANGE_SKILL_FILES,
            "join-exchange": inspector.SORAGE_JOIN_EXCHANGE_SKILL_FILES,
            "supervise-channel": inspector.SORAGE_SUPERVISE_CHANNEL_SKILL_FILES,
            "report-channel": inspector.SORAGE_REPORT_CHANNEL_SKILL_FILES,
        }
        required = required_map[skill_name]
        if skill_name in ("start-exchange", "join-exchange"):
            assert required == ("SKILL.md", "references/exchange-loop.md")
        else:
            assert required == ("SKILL.md",)
            if case == "partial":
                return
        if case != "missing":
            target = alternate if case == "alternate" else canonical
            target.mkdir(parents=True)
            declared = "wrong-name" if case == "invalid" else skill_name
            target.joinpath("SKILL.md").write_text(
                f"---\nname: {declared}\ndescription: test\n---\n", encoding="utf-8"
            )
            if case != "partial" and len(required) > 1:
                ref = target / required[1]
                ref.parent.mkdir(parents=True, exist_ok=True)
                ref.write_text("Exchange loop reference\n", encoding="utf-8")
            if case == "duplicate":
                alternate.mkdir(parents=True)
                for relative in required:
                    dest = alternate / relative
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes((canonical / relative).read_bytes())
            if case == "symlink":
                link_target = required[1] if len(required) > 1 else "SKILL.md"
                external = self.base / f"external-{Path(link_target).name}"
                (canonical / link_target).rename(external)
                (canonical / link_target).symlink_to(external)

        with mock.patch.dict(os.environ, self.environment, clear=True):
            payload = inspect_global_tools.inspect_global(
                str(self.repository), 1.0, components=("sorage",)
            )

        assert set(payload["tools"]) == {"sorage"}
        sorage = payload["tools"]["sorage"]
        assert sorage["cli"]["status"] == "missing"
        assert sorage["paired_skill"] == sorage["paired_skills"]["use-sorage"]
        assert sorage["paired_skill"]["status"] == "configured"
        for other_skill in all_extras:
            if other_skill != skill_name:
                assert sorage["paired_skills"][other_skill]["status"] == "missing"
        extra = sorage["paired_skills"][skill_name]
        expected = (
            "configured"
            if case == "valid"
            else "missing"
            if case == "missing"
            else "degraded"
        )
        assert extra["status"] == expected
        assert extra["duplicate"] is (case == "duplicate")
        assert extra["canonical_path"] == str(canonical)
        if case == "valid":
            files = extra["installations"][0]["files"]
            assert [row["path"] for row in files] == list(required)
            assert all(row["present"] and row["sha256"] for row in files)

    @pytest.mark.parametrize(
        "case",
        ["valid", "missing", "partial", "invalid", "duplicate", "alternate", "symlink"],
    )
    def test_gaori_status_skill_is_independent(self, case: str) -> None:
        inspector = inspect_global_tools.load_inspector()
        execution = self.home / ".agents/skills/use-gaori"
        for name in inspector.GAORI_SKILL_FILES:
            path = execution / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("---\nname: use-gaori\n---\n", encoding="utf-8")
        canonical = self.home / ".agents/skills/use-gaori-status"
        alternate = self.codex_home / "skills/use-gaori-status"
        if case != "missing":
            target = alternate if case == "alternate" else canonical
            target.mkdir(parents=True)
            if case != "partial":
                name = "wrong-name" if case == "invalid" else "use-gaori-status"
                target.joinpath("SKILL.md").write_text(
                    f"---\nname: {name}\n---\n", encoding="utf-8"
                )
            if case == "duplicate":
                alternate.mkdir(parents=True)
                alternate.joinpath("SKILL.md").write_bytes(
                    canonical.joinpath("SKILL.md").read_bytes()
                )
            if case == "symlink":
                external = self.base / "external.md"
                canonical.joinpath("SKILL.md").rename(external)
                canonical.joinpath("SKILL.md").symlink_to(external)

        with mock.patch.dict(os.environ, self.environment, clear=True):
            payload = inspect_global_tools.inspect_global(
                str(self.repository), 1.0, components=("gaori",)
            )
        assert set(payload["tools"]) == {"gaori"}
        gaori = payload["tools"]["gaori"]
        assert gaori["paired_skill"]["status"] == "configured"
        assert gaori["cli"]["status"] == "missing"
        status_skill = gaori["status_skill"]
        expected = (
            "configured"
            if case == "valid"
            else "missing"
            if case == "missing"
            else "degraded"
        )
        assert status_skill["status"] == expected
        assert status_skill["duplicate"] is (case == "duplicate")
        assert status_skill["canonical_path"] == str(canonical)
        if case == "valid":
            files = status_skill["installations"][0]["files"]
            assert len(files) == 1
            assert files[0]["path"] == "SKILL.md"
            assert files[0]["sha256"]

    def test_project_gaori_status_skill_trusts_only_presence(self) -> None:
        canonical = self.home / ".agents/skills/use-gaori-status"
        canonical.mkdir(parents=True)
        canonical.joinpath("SKILL.md").write_text("invalid content", encoding="utf-8")
        payload = self.run_inspector(PROJECT_SCRIPT)
        assert payload["trusted_global_skills"]["use-gaori-status"] == {
            "canonical_path": str(canonical),
            "present": True,
            "verification_scope": "presence_only",
        }

    def test_global_ouroboros_probe_uses_neutral_working_directory(self) -> None:
        inspector = mock.MagicMock()
        inspector.SANHO_SKILL_FILES = ()
        inspector.DOLGORAE_SKILL_FILES = ()
        inspector.MULGAE_SKILL_FILES = ()
        inspector.GAORI_SKILL_FILES = ()
        inspector.SORAGE_SKILL_FILES = ()
        inspector.SORAGE_START_EXCHANGE_SKILL_FILES = ()
        inspector.SORAGE_JOIN_EXCHANGE_SKILL_FILES = ()
        inspector.SORAGE_SUPERVISE_CHANNEL_SKILL_FILES = ()
        inspector.SORAGE_REPORT_CHANNEL_SKILL_FILES = ()
        inspector.HAEPARI_SKILL_FILES = ()
        inspector.HAERYONG_SKILL_FILES = ()
        inspector.STACK_DIAGRAM_SKILL_FILES = ()
        inspector.inspect_haepari_cli.return_value = {
            "status": "missing",
            "installed": False,
            "executable": None,
            "probes": {},
        }
        inspector.inspect_haeryong_cli.return_value = {
            "status": "missing",
            "installed": False,
            "executable": None,
            "probes": {},
        }
        inspector.shutil.which.return_value = None
        inspector.haepari_controller_state.return_value = {
            "selected_home": None,
            "reachable": None,
            "installation_id": None,
            "status": "home_unselected",
        }
        inspector.inspect_dolgorae.return_value = {
            "status": "missing",
            "installed": False,
            "executable": None,
            "probes": {},
        }
        inspector.inspect_agent_skill.return_value = {"status": "missing"}
        inspector.inspect_mulgae_installation_prerequisites.return_value = {}
        for component in (
            inspector.inspect_lora,
            inspector.inspect_deslop,
            inspector.inspect_humanizer,
            inspector.inspect_im_not_ai,
            inspector.inspect_ouroboros,
        ):
            component.return_value = {"status": "missing"}
        cli = {
            "status": "missing",
            "installed": False,
            "executable": None,
            "probes": {},
        }
        sorage = {**cli, "probes": {"doctor": {"attempted": False}}}
        podway = {
            **cli,
            "identity": None,
            "paired_skills": {},
            "probes": {"identity": {"attempted": False}},
        }

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(
                inspect_global_tools, "load_inspector", return_value=inspector
            ),
            mock.patch.object(
                inspect_global_tools, "inspect_ouroboros", return_value={}
            ) as inspect_ouroboros_global,
            mock.patch.object(
                inspect_global_tools,
                "inspect_versioned_cli",
                return_value=cli,
            ) as inspect_versioned,
            mock.patch.object(
                inspect_global_tools,
                "inspect_global_sorage",
                return_value=sorage,
            ),
            mock.patch.object(
                inspect_global_tools,
                "inspect_global_herdr_zcode",
                return_value={},
            ) as inspect_herdr_zcode,
            mock.patch.object(
                inspect_global_tools,
                "inspect_global_podway",
                return_value=podway,
            ),
            mock.patch.object(
                inspect_global_tools,
                "inspect_global_mcp",
                return_value={"status": "unavailable"},
            ),
        ):
            inspect_global_tools.inspect_global(str(self.repository), 3.5)

        inspect_ouroboros_global.assert_called_once_with(
            inspector, Path(self.repository.anchor), 3.5, (), False
        )
        inspect_herdr_zcode.assert_called_once_with(inspector, 3.5)
        inspector.inspect_dolgorae.assert_called_once_with(
            Path(self.repository.anchor), 3.5
        )
        inspector.inspect_haepari_cli.assert_called_once_with(
            Path(self.repository.anchor), 3.5
        )
        inspector.haepari_controller_state.assert_called_once_with(
            inspector.inspect_haepari_cli.return_value,
            Path(self.repository.anchor),
            3.5,
        )
        assert len(inspect_versioned.mock_calls) == 3
        assert all(
            call.args[2] == Path(self.repository.anchor)
            for call in inspect_versioned.mock_calls
        )
        inspector.inspect_mulgae_installation_prerequisites.assert_called_once_with(
            Path(self.repository.anchor),
            3.5,
            environment_overrides={"GOTOOLCHAIN": "local"},
        )

    def test_dolgorae_scope_skips_unselected_component_probes(self) -> None:
        inspector = mock.MagicMock()
        inspector.SANHO_SKILL_FILES = ()
        inspector.DOLGORAE_SKILL_FILES = ()
        inspector.MULGAE_SKILL_FILES = ()
        inspector.GAORI_SKILL_FILES = ()
        inspector.SORAGE_SKILL_FILES = ()
        inspector.SORAGE_START_EXCHANGE_SKILL_FILES = ()
        inspector.SORAGE_JOIN_EXCHANGE_SKILL_FILES = ()
        inspector.SORAGE_SUPERVISE_CHANNEL_SKILL_FILES = ()
        inspector.SORAGE_REPORT_CHANNEL_SKILL_FILES = ()
        inspector.inspect_dolgorae.return_value = {
            "status": "configured",
            "installed": True,
            "executable": "/usr/local/bin/dolgorae",
            "probes": {},
        }

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(
                inspect_global_tools, "load_inspector", return_value=inspector
            ),
            mock.patch.object(
                inspect_global_tools, "inspect_versioned_cli"
            ) as inspect_versioned,
            mock.patch.object(
                inspect_global_tools, "inspect_global_sorage"
            ) as inspect_sorage,
            mock.patch.object(
                inspect_global_tools, "inspect_global_podway"
            ) as inspect_podway,
            mock.patch.object(
                inspect_global_tools, "inspect_global_mcp"
            ) as inspect_mcp,
        ):
            payload = inspect_global_tools.inspect_global(
                str(self.repository),
                3.5,
                components=("dolgorae",),
            )

        assert list(payload["tools"]) == ["dolgorae"]
        inspector.inspect_dolgorae.assert_called_once_with(
            Path(self.repository.anchor), 3.5
        )
        inspect_versioned.assert_not_called()
        inspect_sorage.assert_not_called()
        inspect_podway.assert_not_called()
        inspect_mcp.assert_not_called()
        inspector.inspect_agent_skill.assert_called_once_with("use-dolgorae", ())
        inspector.inspect_mulgae_installation_prerequisites.assert_not_called()
        inspector.inspect_ouroboros.assert_not_called()
        inspector.inspect_haepari_cli.assert_not_called()
        inspector.haepari_controller_state.assert_not_called()

    def test_non_sorage_version_probe_does_not_require_a_matching_name(self) -> None:
        inspector = mock.MagicMock()
        inspector.base_tool.return_value = {
            "status": "missing",
            "installed": True,
            "executable": "/usr/local/bin/example",
            "probes": {},
        }
        inspector.json_probe.return_value = {
            "ok": True,
            "result": {"name": "unexpected", "version": "v1.2.3"},
        }
        inspector.normalized_probe.side_effect = lambda probe: probe
        inspector.version_from_probe.return_value = "v1.2.3"

        tool = inspect_global_tools.inspect_versioned_cli(
            inspector,
            "example",
            self.repository,
            1.0,
            ["version", "--json"],
            lambda version: version == "v1.2.3",
        )

        assert tool["version"] == "v1.2.3"
        assert tool["status"] == "installed"
        inspector.json_probe.assert_called_once_with(
            ["/usr/local/bin/example", "version", "--json"],
            Path(self.repository.anchor),
            1.0,
        )

    def test_cli_component_preserves_dolgorae_capabilities_probe(self) -> None:
        capabilities = {"attempted": True, "ok": True, "exit_code": 0}

        component = inspect_global_tools.cli_component(
            {
                "status": "configured",
                "probes": {"capabilities": capabilities},
            }
        )

        assert component["capabilities_probe"] == capabilities

    def test_global_mcp_probe_uses_neutral_working_directory(self) -> None:
        inspector = mock.MagicMock()
        inspector.inspect_global_mcp_scope.return_value = {"status": "unavailable"}

        inspect_global_tools.inspect_global_mcp(
            inspector, "gaori", "/usr/local/bin/gaori", self.repository, 2.0
        )

        inspector.inspect_global_mcp_scope.assert_called_once_with(
            "gaori", "/usr/local/bin/gaori", self.repository, 2.0
        )

    @pytest.mark.parametrize(
        ("initialized", "blocking_count", "expected", "degraded"),
        (
            (False, 0, "not_initialized", False),
            (True, 0, "initialized", False),
            (None, 0, "unverifiable", True),
            (True, 1, "unverifiable", True),
        ),
    )
    def test_sorage_initialization_outcomes(
        self,
        initialized: bool | None,
        blocking_count: int,
        expected: str,
        degraded: bool,
    ) -> None:
        inspector = mock.MagicMock()
        inspector.sorage_preflight.return_value = (
            {"contract_valid": True},
            "compatible",
        )
        inspector.sorage_upgrade_skip_reason.return_value = None
        inspector.json_probe.return_value = {"ok": True}
        inspector.normalize_sorage_doctor.return_value = (
            {"ok": True},
            initialized,
            blocking_count,
        )
        tool = {
            "status": "installed",
            "installed": True,
            "executable": "/usr/local/bin/sorage",
            "probes": {"version": {"contract_valid": True}},
        }

        with mock.patch.object(
            inspect_global_tools, "inspect_versioned_cli", return_value=tool
        ):
            result = inspect_global_tools.inspect_global_sorage(
                inspector, self.repository, 1.0, True
            )

        assert result["initialization_status"] == expected
        assert (result["status"] == "degraded") is degraded
        inspector.json_probe.assert_called_once_with(
            ["/usr/local/bin/sorage", "doctor", "--json"],
            Path(self.repository.anchor),
            1.0,
            error_json_on_stderr=True,
        )

    @pytest.mark.parametrize("timeout", ("0", "-1", "nan", "inf", "86401"))
    def test_invalid_timeouts_return_json_error(self, timeout: str) -> None:
        completed = subprocess.run(
            [sys.executable, str(GLOBAL_SCRIPT), "--timeout-seconds", timeout],
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

        assert completed.returncode == 2
        assert json.loads(completed.stdout)["error"]["code"] == "invalid_arguments"

    @pytest.mark.parametrize("kind", ("missing", "file"))
    def test_invalid_working_directories_return_json_error(self, kind: str) -> None:
        requested = self.base / kind
        if kind == "file":
            requested.write_text("not a directory\n", encoding="utf-8")
        completed = subprocess.run(
            [sys.executable, str(GLOBAL_SCRIPT), "--repository", str(requested)],
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

        assert completed.returncode == 2
        assert (
            json.loads(completed.stdout)["error"]["code"] == "invalid_working_directory"
        )

    def test_missing_project_inspector_has_specific_error(self) -> None:
        with (
            mock.patch.object(
                inspect_global_tools, "PROJECT_INSPECTOR", self.base / "missing.py"
            ),
            pytest.raises(inspect_global_tools.InspectionError) as caught,
        ):
            inspect_global_tools.load_inspector()

        assert caught.value.code == "inspector_unavailable"

    def test_failed_project_inspector_import_is_not_cached(self) -> None:
        broken = self.base / "broken_inspector.py"
        broken.write_text("raise RuntimeError('broken')\n", encoding="utf-8")
        module_name = "aquarium_project_tool_inspector"
        with (
            mock.patch.object(inspect_global_tools, "PROJECT_INSPECTOR", broken),
            pytest.raises(RuntimeError, match="broken"),
        ):
            inspect_global_tools.load_inspector()

        assert module_name not in sys.modules

    def test_project_inventory_excludes_global_components_and_trusts_presence(
        self,
    ) -> None:
        deslop = self.home / ".agents/skills/deslop"
        deslop.mkdir(parents=True)
        (deslop / "unexpected.txt").write_text("not upstream\n", encoding="utf-8")

        payload = self.run_inspector(PROJECT_SCRIPT)

        assert payload["schema_version"] == "aquarium-dev-setup-inspection.v29"
        assert "deslop" not in payload["tools"]
        assert "ouroboros" not in payload["tools"]
        assert payload["trusted_global_skills"]["deslop"] == {
            "canonical_path": str(deslop),
            "present": True,
            "verification_scope": "presence_only",
        }

        global_payload = self.run_inspector(GLOBAL_SCRIPT)
        assert global_payload["tools"]["deslop"]["status"] == "degraded"
        assert not global_payload["tools"]["deslop"]["installed"]

    def test_global_lora_and_deslop_reject_alternate_root_only(self) -> None:
        for name in ("lore-commits", "lore-query", "deslop"):
            skill = self.codex_home / "skills" / name
            skill.mkdir(parents=True)
            skill.joinpath("SKILL.md").write_text(
                f"---\nname: {name}\ndescription: test\n---\n", encoding="utf-8"
            )
        (self.codex_home / "skills/deslop/LICENSE").write_text(
            "test\n", encoding="utf-8"
        )

        payload = self.run_inspector(GLOBAL_SCRIPT)

        assert payload["tools"]["lora"]["status"] == "degraded"
        assert payload["tools"]["lora"]["installed"] is False
        assert payload["tools"]["deslop"]["status"] == "degraded"
        assert payload["tools"]["deslop"]["installed"] is False

    def test_global_lora_and_deslop_accept_agents_canonical_root(self) -> None:
        for name in ("lore-commits", "lore-query", "deslop"):
            skill = self.home / ".agents/skills" / name
            skill.mkdir(parents=True)
            skill.joinpath("SKILL.md").write_text(
                f"---\nname: {name}\ndescription: test\n---\n", encoding="utf-8"
            )
        (self.home / ".agents/skills/deslop/LICENSE").write_text(
            "test\n", encoding="utf-8"
        )

        payload = self.run_inspector(GLOBAL_SCRIPT)

        assert payload["tools"]["lora"]["status"] == "unverifiable"
        assert payload["tools"]["lora"]["installed"] is True
        assert payload["tools"]["deslop"]["status"] == "unverifiable"
        assert payload["tools"]["deslop"]["installed"] is True

    def test_project_inspector_starts_without_global_verifier_module(self) -> None:
        isolated_script = self.base / "isolated/dev-setup/scripts/inspect_tools.py"
        isolated_script.parent.mkdir(parents=True)
        isolated_script.write_bytes(PROJECT_SCRIPT.read_bytes())
        isolated_script.with_name("project_toolchains.py").write_bytes(
            PROJECT_SCRIPT.with_name("project_toolchains.py").read_bytes()
        )

        payload = self.run_inspector(isolated_script)

        assert payload["schema_version"] == "aquarium-dev-setup-inspection.v29"
        assert "error" not in payload

    def test_global_inventory_runs_outside_a_git_worktree_without_repository(
        self,
    ) -> None:
        working_directory = self.base / "not-a-repository"
        working_directory.mkdir()
        completed = subprocess.run(
            [
                sys.executable,
                str(GLOBAL_SCRIPT),
                "--timeout-seconds",
                "1",
            ],
            cwd=working_directory,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

        assert completed.returncode == 0, completed.stderr
        assert json.loads(completed.stdout)["inspection_scope"] == "user_global"

    def test_invalid_sorage_version_contract_never_runs_doctor(self) -> None:
        doctor_marker = self.base / "doctor-ran"
        sorage = self.bin_directory / "sorage"
        sorage.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "version" ]; then\n'
            "  printf '%s\\n' '{\"version\":\"v0.2.0\"}'\n"
            "  exit 0\n"
            "fi\n"
            f"touch {doctor_marker}\n"
            "exit 0\n",
            encoding="utf-8",
        )
        sorage.chmod(0o755)

        completed = subprocess.run(
            [
                sys.executable,
                str(GLOBAL_SCRIPT),
                "--repository",
                str(self.repository),
                "--include-sorage-initialization",
                "--timeout-seconds",
                "1",
            ],
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

        assert completed.returncode == 0, completed.stderr
        payload = json.loads(completed.stdout)["tools"]["sorage"]
        assert payload["cli"]["status"] == "degraded"
        assert payload["cli"]["version"] is None
        assert payload["cli"]["version_supported"] is False
        assert not payload["cli"]["version_probe"]["contract_valid"]
        assert payload["initialization_probe"]["reason"] == "unsupported_runtime"
        assert not doctor_marker.exists()

    @pytest.mark.parametrize(
        "version",
        ("v0.1.1", "v0.1.4", "v0.1.5", "v0.1.6", "v0.2.0-rc.1", "v0.3.0"),
    )
    def test_sorage_unsupported_version_is_refused_before_doctor(
        self, version: str
    ) -> None:
        doctor_marker = self.base / "doctor-ran"
        sorage = self.bin_directory / "sorage"
        sorage.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "version" ]; then\n'
            f"  printf '%s\\n' '{json.dumps({'name': 'sorage', 'version': version})}'\n"
            "  exit 0\n"
            "fi\n"
            f"touch {doctor_marker}\n"
            "exit 0\n",
            encoding="utf-8",
        )
        sorage.chmod(0o755)
        inspector = inspect_global_tools.load_inspector()
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspector.platform, "system", return_value="Darwin"),
            mock.patch.object(inspector.platform, "machine", return_value="arm64"),
        ):
            result = inspect_global_tools.inspect_global_sorage(
                inspector, self.repository, 1.0, True
            )
        assert result["version"] == version
        assert result["initialization_status"] == "not_applicable"
        assert result["probes"]["doctor"]["reason"] == "unsupported_runtime"
        assert not doctor_marker.exists()

    def test_cli_routes_sorage_preflight_confirmation(self) -> None:
        output = io.StringIO()
        result = {"schema_version": inspect_global_tools.SCHEMA_VERSION}
        with (
            mock.patch.object(
                sys,
                "argv",
                [
                    "inspect_global_tools.py",
                    "--repository",
                    str(self.repository),
                    "--include-sorage-initialization",
                    "--sorage-upgrade-preflight-complete",
                ],
            ),
            mock.patch.object(
                inspect_global_tools, "inspect_global", return_value=result
            ) as inspect,
            mock.patch.object(sys, "stdout", output),
        ):
            exit_code = inspect_global_tools.main()

        assert exit_code == 0
        inspect.assert_called_once_with(
            str(self.repository),
            10.0,
            True,
            inspect_global_tools.GLOBAL_COMPONENTS,
            (),
            False,
            True,
        )
        assert json.loads(output.getvalue()) == result

    def test_cli_normalizes_repeated_component_scope_in_catalog_order(self) -> None:
        output = io.StringIO()
        result = {"schema_version": inspect_global_tools.SCHEMA_VERSION}
        with (
            mock.patch.object(
                sys,
                "argv",
                [
                    "inspect_global_tools.py",
                    "--repository",
                    str(self.repository),
                    "--component",
                    "podway",
                    "--component",
                    "herdr-zcode",
                    "--component",
                    "herdr-zcode",
                    "--component",
                    "dolgorae",
                    "--component",
                    "podway",
                ],
            ),
            mock.patch.object(
                inspect_global_tools, "inspect_global", return_value=result
            ) as inspect,
            mock.patch.object(sys, "stdout", output),
        ):
            exit_code = inspect_global_tools.main()

        assert exit_code == 0
        inspect.assert_called_once_with(
            str(self.repository),
            10.0,
            False,
            ("dolgorae", "herdr-zcode", "podway"),
            (),
            False,
            False,
        )
        assert json.loads(output.getvalue()) == result

    @pytest.mark.parametrize(
        "arguments",
        (
            ("--verify-dolgorae-release",),
            ("--component", "dolgorae", "--include-sorage-initialization"),
            ("--component", "herdr-zcode", "--include-sorage-initialization"),
            ("--component", "unknown"),
        ),
    )
    def test_invalid_component_scope_returns_json_error(
        self, arguments: tuple[str, ...]
    ) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(GLOBAL_SCRIPT),
                "--repository",
                str(self.repository),
                *arguments,
            ],
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

        assert completed.returncode == 2
        payload = json.loads(completed.stdout)
        assert payload["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
        assert payload["error"]["code"] == "invalid_arguments"


@pytest.fixture
def ouroboros_homes(tmp_path, monkeypatch):
    import hashlib

    import inspect_ouroboros

    home = tmp_path / "user"
    current = home / ".codex-hsy"
    default = home / ".codex"
    bin_dir = tmp_path / "bin"
    for path in (current, default, bin_dir):
        path.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(current))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.delenv("ZCODE_STORAGE_DIR", raising=False)
    monkeypatch.setenv("PATH", str(bin_dir) + ":/usr/bin:/bin")
    log = tmp_path / "commands.jsonl"
    monkeypatch.setenv("PROBE_LOG", str(log))
    source = {
        "rules/ouroboros.md": b"rules from the package\n",
        "skills/ouroboros-auto/SKILL.md": b"---\nname: auto\n---\nupstream\n",
    }
    expected = {
        path: hashlib.sha256(content).hexdigest() for path, content in source.items()
    }
    monkeypatch.setattr(inspect_ouroboros, "packaged_assets", lambda *args: expected)
    program = """
import json, os, sys, tomllib
from pathlib import Path
name = Path(sys.argv[0]).name
home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
with open(os.environ["PROBE_LOG"], "a") as stream:
    stream.write(json.dumps({"name": name, "args": sys.argv[1:], "home": str(home), "cwd": os.getcwd()}) + "\\n")
if name == "ooo":
    if sys.argv[1:] == ["--version"]:
        print("Ouroboros version 0.53.0")
    elif sys.argv[1:] == ["codex", "doctor"]:
        sys.exit(1 if (home / "doctor-failed").exists() else 0)
    elif sys.argv[1:] == ["mcp", "doctor", "--json"]:
        print("[]")
    else:
        sys.exit(2)
elif name == "codex":
    configured = (home / "config.toml").exists()
    if sys.argv[1:] == ["mcp", "list", "--json"]:
        print(json.dumps([{"name": "ouroboros"}] if configured else []))
        sys.exit(0)
    if not configured:
        print("No MCP server named 'ouroboros' found.", file=sys.stderr)
        sys.exit(1)
    entry = tomllib.loads((home / "config.toml").read_text())["mcp_servers"]["ouroboros"]
    print(json.dumps({"name": "ouroboros", "enabled": True, "transport": {"type": "stdio", **entry}}))
"""
    for name in ("ooo", "codex", "uvx"):
        path = bin_dir / name
        path.write_text(f"#!{sys.executable}\n" + program)
        path.chmod(0o755)

    def install(target, binding=None, pin="0.53.0"):
        target.mkdir(parents=True, exist_ok=True)
        for relative, contents in source.items():
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents)
        env = {"OUROBOROS_AGENT_RUNTIME": "codex", "OUROBOROS_LLM_BACKEND": "codex"}
        if binding != "absent":
            env["CODEX_HOME"] = str(binding or target)
        args = [
            "--isolated",
            "--python",
            ">=3.12",
            "--from",
            "ouroboros-ai[mcp]" + (f"=={pin}" if pin else ""),
            "ouroboros",
            "mcp",
            "serve",
        ]
        (target / "config.toml").write_text(
            "[mcp_servers.ouroboros]\ncommand = "
            + json.dumps(str(bin_dir / "uvx"))
            + "\nargs = "
            + json.dumps(args)
            + "\n[mcp_servers.ouroboros.env]\n"
            + "".join(f"{key} = {json.dumps(value)}\n" for key, value in env.items())
        )

    install(current)
    install(default)
    return inspect_ouroboros, home, current, default, log, install, source


def inspect_home_fixture(fixture):
    module = fixture[0]
    return module.inspect_ouroboros(inspect_global_tools.load_inspector(), Path("/"), 5)


def test_ouroboros_reads_each_home_and_probes_cli_once(ouroboros_homes):
    _, _, current, default, log, _, _ = ouroboros_homes
    result = inspect_home_fixture(ouroboros_homes)
    assert result["current_home"] == str(current)
    assert result["all_discovered_homes_readiness"] == "configured"
    assert {row["home"] for row in result["homes"]} == {str(current), str(default)}
    assert all(
        row["live_runtime"]["status"] == "not_observed" for row in result["homes"]
    )
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert sum(call["args"] == ["--version"] for call in calls) == 1
    assert all(call["cwd"] == "/" for call in calls)
    assert {call["home"] for call in calls if call["name"] == "codex"} == {
        str(current),
        str(default),
    }
    assert not any(call["args"] == ["mcp", "doctor", "--json"] for call in calls)


def test_ouroboros_other_home_failure_does_not_block_current(ouroboros_homes):
    _, _, current, default, _, _, _ = ouroboros_homes
    (default / "skills/ouroboros-auto/SKILL.md").unlink()
    result = inspect_home_fixture(ouroboros_homes)
    assert result["status"] == result["current_home_readiness"] == "configured"
    assert result["all_discovered_homes_readiness"] == "degraded"
    assert result["homes"][1]["rules"]["status"] == "configured"
    assert result["homes"][1]["skills"]["status"] == "missing"
    (current / "rules/ouroboros.md").write_text("outdated")
    result = inspect_home_fixture(ouroboros_homes)
    assert result["homes"][0]["rules"]["status"] == "different"
    assert result["homes"][0]["skills"]["status"] == "configured"


@pytest.mark.parametrize(
    "binding,reason",
    [
        ("other", "home_mismatch"),
        ("absent", "home_not_explicit"),
        ("relative", "home_invalid"),
    ],
)
def test_ouroboros_successful_doctor_cannot_hide_home_mismatch(
    ouroboros_homes, binding, reason
):
    _, _, current, default, _, install, _ = ouroboros_homes
    install(current, default if binding == "other" else binding)
    result = inspect_home_fixture(ouroboros_homes)
    row = result["homes"][0]
    assert row["codex_integration"]["status"] == "configured"
    assert row["mcp_registration"]["status"] == "configured"
    assert row["home_binding"]["reason"] == reason
    assert row["status"] == "degraded"
    # An auto setup which preserves this entry changes no evidence. An explicit
    # replacement binds to the current home and permits configuration readiness.
    assert inspect_home_fixture(ouroboros_homes)["status"] == "degraded"
    install(current)
    assert inspect_home_fixture(ouroboros_homes)["status"] == "configured"


@pytest.mark.parametrize(
    "pin,status", [(None, "unverifiable"), ("0.51.17", "different")]
)
def test_ouroboros_runtime_package_is_independent(ouroboros_homes, pin, status):
    _, _, current, _, _, install, _ = ouroboros_homes
    install(current, pin=pin)
    result = inspect_home_fixture(ouroboros_homes)
    assert result["cli"]["version"] == "0.53.0"
    assert result["homes"][0]["runtime_package"]["status"] == status
    assert result["status"] == "degraded"


def test_ouroboros_discovers_only_home_candidates_and_merges_aliases(
    ouroboros_homes, monkeypatch
):
    module, home, current, default, _, install, _ = ouroboros_homes
    for name in (".codex-tools", ".codexbar"):
        (home / name).mkdir()
    (home / ".codex-tools" / "config.toml").mkdir()
    other = home / ".codex-work"
    install(other)
    alias = home / ".codex-alias"
    alias.symlink_to(other, target_is_directory=True)
    custom = home / "custom"
    active, homes, failures = module.discover_homes((str(custom),))
    assert not failures
    assert active == current
    assert set(homes) == {current, default, other, custom}
    monkeypatch.delenv("CODEX_HOME")
    assert module.discover_homes()[0] == default
    monkeypatch.chdir(home)
    monkeypatch.setenv("CODEX_HOME", "custom")
    assert module.discover_homes()[0] == custom
    invalid = home / "file"
    invalid.touch()
    with pytest.raises(ValueError):
        module.discover_homes((str(invalid),))


def test_ouroboros_shared_skills_are_migration_evidence_only(ouroboros_homes):
    _, home, current, _, _, _, source = ouroboros_homes
    shared = home / ".agents/skills/ouroboros-auto"
    shared.mkdir(parents=True)
    shared.joinpath("SKILL.md").write_bytes(source["skills/ouroboros-auto/SKILL.md"])
    current.joinpath("skills/ouroboros-auto/SKILL.md").unlink()
    before = shared.joinpath("SKILL.md").read_bytes()
    result = inspect_home_fixture(ouroboros_homes)
    assert result["legacy_shared_skills"] == [str(shared)]
    assert result["homes"][0]["skills"]["status"] == "missing"
    assert shared.joinpath("SKILL.md").read_bytes() == before


def test_ouroboros_shared_skill_blocks_ready_home(ouroboros_homes):
    _, home, _, _, _, _, source = ouroboros_homes
    shared = home / ".agents/skills/ouroboros-auto"
    shared.mkdir(parents=True)
    shared.joinpath("SKILL.md").write_bytes(source["skills/ouroboros-auto/SKILL.md"])

    result = inspect_home_fixture(ouroboros_homes)

    assert result["legacy_shared_skills"] == [str(shared)]
    assert result["homes"][0]["skills"]["status"] == "configured"
    assert result["homes"][0]["status"] == "degraded"
    assert result["homes"][0]["reason"] == "legacy_shared_skills_present"
    assert result["current_home_readiness"] == "degraded"


def test_ouroboros_unrelated_prefixed_shared_skill_does_not_block_home(
    ouroboros_homes,
):
    _, home, _, _, _, _, _ = ouroboros_homes
    unrelated = home / ".agents/skills/ouroboros-notes"
    unrelated.mkdir(parents=True)

    result = inspect_home_fixture(ouroboros_homes)

    assert result["legacy_shared_skills"] == []
    assert result["shared_skill_conflicts"] == []
    assert result["current_home_readiness"] == "configured"


def test_ouroboros_old_unprefixed_shared_skill_blocks_ready_home(ouroboros_homes):
    _, home, _, _, _, _, _ = ouroboros_homes
    shared = home / ".agents/skills/auto"
    shared.mkdir(parents=True)
    shared.joinpath("SKILL.md").write_text("---\nname: auto\n---\nold upstream\n")

    result = inspect_home_fixture(ouroboros_homes)

    assert result["legacy_shared_skills"] == []
    assert result["shared_skill_conflicts"] == [str(shared)]
    assert result["homes"][0]["skills"]["status"] == "configured"
    assert result["homes"][0]["status"] == "degraded"
    assert result["homes"][0]["reason"] == "shared_skill_conflict"

    shared.joinpath("SKILL.md").write_text("---\nname: unrelated\n---\nuser skill\n")
    result = inspect_home_fixture(ouroboros_homes)
    assert result["shared_skill_conflicts"] == []
    assert result["current_home_readiness"] == "configured"


def test_ouroboros_case_alias_merges_by_identity_and_matches_binding(
    ouroboros_homes, monkeypatch
):
    module, home, current, default, _, install, _ = ouroboros_homes
    alias = home / ".Codex-HSY"
    original = Path.stat

    def case_insensitive_stat(path, *args, **kwargs):
        return original(current if path == alias else path, *args, **kwargs)

    # Model the same-directory identity supplied by a case-insensitive filesystem.
    # This exercises both discovery and MCP binding on case-sensitive CI hosts too.
    monkeypatch.setattr(Path, "stat", case_insensitive_stat)
    monkeypatch.setenv("CODEX_HOME", str(alias))
    active, homes, failures = module.discover_homes((str(current),))
    assert active == alias
    assert homes == [alias, default]
    assert not failures
    monkeypatch.setenv("CODEX_HOME", str(current))
    install(current, binding=alias)
    active, homes, failures = module.discover_homes((str(alias),))
    assert active == current
    assert homes == [current, default]
    assert not failures
    result = inspect_home_fixture(ouroboros_homes)
    assert len(result["homes"]) == 2
    assert result["homes"][0]["home_binding"]["reason"] == "home_matches"
    assert result["all_discovered_homes_readiness"] == "configured"


@pytest.mark.parametrize("relative", ["rules", "skills", "skills/ouroboros-auto"])
def test_ouroboros_unreadable_artifact_directory_is_not_missing(
    ouroboros_homes, monkeypatch, relative
):
    _, _, current, default, _, _, _ = ouroboros_homes
    original = os.scandir

    def scandir(path):
        if Path(path) == current / relative:
            raise PermissionError("private directory failure")
        return original(path)

    monkeypatch.setattr(os, "scandir", scandir)
    result = inspect_home_fixture(ouroboros_homes)
    row = result["homes"][0]
    affected = relative.split("/")[0]
    healthy = "rules" if affected == "skills" else "skills"
    assert row[affected] == {"status": "unverifiable", "reason": "artifact_read_failed"}
    assert row[healthy]["status"] == "configured"
    assert row["mcp_registration"]["status"] == "configured"
    assert (
        next(row for row in result["homes"] if row["home"] == str(default))["status"]
        == "configured"
    )
    assert result["current_home_readiness"] == "degraded"


def test_ouroboros_unreadable_discovery_artifacts_keep_home_failure(
    ouroboros_homes, monkeypatch
):
    module, home, _, _, _, _, _ = ouroboros_homes
    candidate = home / ".codex-work"
    (candidate / "rules").mkdir(parents=True)
    original = os.scandir

    def scandir(path):
        if Path(path) == candidate / "rules":
            raise PermissionError("private directory failure")
        return original(path)

    monkeypatch.setattr(os, "scandir", scandir)
    _, homes, failures = module.discover_homes()
    assert candidate in homes
    assert failures == {candidate: "home_inspection_failed"}


def test_ouroboros_symlinked_artifacts_and_extra_files_are_gaps(ouroboros_homes):
    _, _, current, _, _, _, _ = ouroboros_homes
    extra = current / "skills/ouroboros-auto/extra.txt"
    extra.write_text("extra")
    assert inspect_home_fixture(ouroboros_homes)["homes"][0]["skills"]["extra"] == [
        "skills/ouroboros-auto/extra.txt"
    ]
    extra.unlink()
    extra.symlink_to(current / "rules/ouroboros.md")
    assert (
        inspect_home_fixture(ouroboros_homes)["homes"][0]["skills"]["status"]
        == "unsafe"
    )


def test_ouroboros_artifacts_do_not_inherit_aggregate_doctor_failure(ouroboros_homes):
    _, _, current, _, _, _, _ = ouroboros_homes
    (current / "doctor-failed").touch()
    row = inspect_home_fixture(ouroboros_homes)["homes"][0]
    assert row["codex_integration"]["status"] == "degraded"
    assert row["rules"]["status"] == row["skills"]["status"] == "configured"


@pytest.mark.parametrize(
    "installed,latest,status",
    [
        ("0.51.15", "0.53.0", "update_available"),
        ("0.53.0", "0.54.4", "update_available"),
        ("0.54.4", "0.54.4", "current"),
        (None, "0.53.0", "missing"),
    ],
)
def test_ouroboros_freshness_distinguishes_supported_and_latest(
    monkeypatch, installed, latest, status
):
    import inspect_ouroboros

    releases = {
        name: [{"yanked": False}] for name in ("0.51.17", "0.53.0", latest, "0.55.0rc1")
    }
    releases["0.55.0"] = [{"yanked": True}]
    payload = {"info": {"name": "ouroboros-ai"}, "releases": releases}
    response = mock.MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = inspect_ouroboros.PYPI_URL
    response.read.return_value = json.dumps(payload).encode()
    monkeypatch.setattr(
        inspect_ouroboros.urllib.request, "urlopen", lambda *args, **kwargs: response
    )
    result = inspect_ouroboros.release_freshness(
        inspect_global_tools.load_inspector(), ouroboros_cli_observation(installed), 1
    )
    assert result["status"] == status
    assert result["latest_supported"] == latest
    assert result["latest_stable"] == latest
    assert "compatibility_review_required" not in result


def test_ouroboros_freshness_reports_no_supported_release(monkeypatch):
    import inspect_ouroboros

    response = mock.MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = inspect_ouroboros.PYPI_URL
    response.read.return_value = json.dumps(
        {
            "info": {"name": "ouroboros-ai"},
            "releases": {"0.51.0": [{"yanked": False}]},
        }
    ).encode()
    monkeypatch.setattr(
        inspect_ouroboros.urllib.request, "urlopen", lambda *args, **kwargs: response
    )

    result = inspect_ouroboros.release_freshness(
        inspect_global_tools.load_inspector(), ouroboros_cli_observation(None), 1
    )

    assert result["status"] == "missing"
    assert result["latest_stable"] == "0.51.0"
    assert result["latest_supported"] is None


def test_ouroboros_freshness_failure_and_opt_in(ouroboros_homes, monkeypatch):
    module = ouroboros_homes[0]
    fetch = mock.Mock(side_effect=OSError("network secret"))
    monkeypatch.setattr(module.urllib.request, "urlopen", fetch)
    assert inspect_home_fixture(ouroboros_homes)["freshness"]["status"] == "not_checked"
    fetch.assert_not_called()
    result = module.release_freshness(
        inspect_global_tools.load_inspector(), ouroboros_cli_observation("0.53.0"), 1
    )
    assert result["status"] == "freshness_unverifiable"
    assert "secret" not in json.dumps(result)


@pytest.mark.parametrize(
    "option", [["--codex-home", "/tmp/home"], ["--verify-ouroboros-release"]]
)
def test_ouroboros_flags_require_selected_component(option):
    completed = subprocess.run(
        [sys.executable, str(GLOBAL_SCRIPT), "--component", "lora", *option],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 2
    assert json.loads(completed.stdout)["error"]["code"] == "invalid_arguments"


@pytest.mark.parametrize(
    "failure", ["version", "path", "digest", "incomplete", "unavailable"]
)
def test_ouroboros_package_asset_probe_fails_closed(tmp_path, failure):
    import inspect_ouroboros

    (tmp_path / "python").touch()
    cli = {
        "installed": True,
        "version_supported": True,
        "executable": str(tmp_path / "ooo"),
        "version": "0.53.0",
    }
    result = {
        "version": "0.53.0",
        "artifacts": {
            "rules/ouroboros.md": "a" * 64,
            "skills/ouroboros-auto/SKILL.md": "b" * 64,
        },
    }
    result["raw_artifacts"] = dict(result["artifacts"])
    if failure == "version":
        result["version"] = "0.51.17"
    elif failure == "path":
        result["artifacts"]["skills/../../outside"] = "a" * 64
    elif failure == "digest":
        result["artifacts"]["rules/ouroboros.md"] = "invalid"
    elif failure == "incomplete":
        result["artifacts"].pop("rules/ouroboros.md")
    inspector = mock.Mock()
    inspector.json_probe.return_value = {
        "ok": failure != "unavailable",
        "result": result,
    }
    assert inspect_ouroboros.packaged_assets(inspector, cli, Path("/"), 1) is None
    assert (
        inspect_ouroboros.inspect_artifacts(tmp_path, "rules", None)["status"]
        == "unverifiable"
    )


def test_ouroboros_public_cli_accepts_extra_home_and_keeps_v3_shape(
    ouroboros_homes, tmp_path
):
    _, _, current, default, _, install, _ = ouroboros_homes
    custom = tmp_path / "custom-home"
    install(custom)
    completed = subprocess.run(
        [
            sys.executable,
            str(GLOBAL_SCRIPT),
            "--component",
            "ouroboros",
            "--codex-home",
            str(custom),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout
    payload = json.loads(completed.stdout)
    assert payload["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
    result = payload["tools"]["ouroboros"]
    assert {row["home"] for row in result["homes"]} == {
        str(current),
        str(default),
        str(custom),
    }
    assert result["freshness"]["status"] == "not_checked"
    # This fixture intentionally lacks the uv-tool package interpreter. CLI
    # success must not turn unavailable package comparison into healthy skills.
    assert all(row["skills"]["status"] == "unverifiable" for row in result["homes"])


def test_ouroboros_asset_manifest_uses_native_rendered_rules(
    tmp_path, monkeypatch, capsys
):
    import hashlib
    import importlib.metadata
    import runpy
    from types import ModuleType, SimpleNamespace

    import inspect_ouroboros

    rule = tmp_path / "ouroboros.md"
    rule.write_text("unrendered source")
    skill = tmp_path / "auto"
    skill.mkdir()
    (skill / "SKILL.md").write_text("upstream skill")
    assets = SimpleNamespace(
        rules_path=rule,
        managed_artifacts=[
            SimpleNamespace(
                source_path=rule, relative_install_path=Path("rules/ouroboros.md")
            ),
            SimpleNamespace(
                source_path=skill, relative_install_path=Path("skills/ouroboros-auto")
            ),
        ],
    )
    context = mock.MagicMock()
    context.__enter__.return_value = assets
    module = ModuleType("ouroboros.codex.artifacts")
    module.resolve_packaged_codex_assets = lambda: context
    rendered_rules = "rendered rules with native runtime guidance"
    native_skill = b"upstream skill with native ../ouroboros-welcome/ link"

    def install(*, codex_dir):
        target = Path(codex_dir)
        (target / "rules").mkdir()
        (target / "rules/ouroboros.md").write_text(rendered_rules)
        (target / "skills/ouroboros-auto").mkdir(parents=True)
        (target / "skills/ouroboros-auto/SKILL.md").write_bytes(native_skill)

    module.install_codex_artifacts = install
    native_home = tmp_path / "native-home"
    native_home.mkdir()
    monkeypatch.setattr(sys, "argv", ["probe", str(native_home)])
    monkeypatch.setitem(sys.modules, "ouroboros.codex.artifacts", module)
    monkeypatch.setattr(importlib.metadata, "version", lambda name: "0.53.0")
    script = tmp_path / "asset_probe.py"
    script.write_text(inspect_ouroboros.ASSET_PROBE)
    runpy.run_path(str(script))
    result = json.loads(capsys.readouterr().out)
    assert (
        result["artifacts"]["rules/ouroboros.md"]
        == hashlib.sha256(rendered_rules.encode()).hexdigest()
    )
    assert (
        result["artifacts"]["skills/ouroboros-auto/SKILL.md"]
        == hashlib.sha256(native_skill).hexdigest()
    )
    assert (
        result["raw_artifacts"]["skills/ouroboros-auto/SKILL.md"]
        == hashlib.sha256(b"upstream skill").hexdigest()
    )


def ouroboros_cli_observation(version, *, installed=True, ok=True):
    return {
        "installed": installed and version is not None,
        "version": version,
        "probes": {"version": {"ok": ok}},
    }


@pytest.mark.parametrize("phase", ["connect", "read"])
def test_ouroboros_http_failure_preserves_global_results(
    ouroboros_homes, monkeypatch, phase
):
    import http.client

    module = ouroboros_homes[0]
    response = mock.MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = module.PYPI_URL
    if phase == "connect":
        fetch = mock.Mock(side_effect=http.client.BadStatusLine("private proxy data"))
    else:
        response.read.side_effect = http.client.IncompleteRead(b"private response data")
        fetch = mock.Mock(return_value=response)
    monkeypatch.setattr(module.urllib.request, "urlopen", fetch)
    output = io.StringIO()
    with (
        mock.patch.object(
            sys,
            "argv",
            [
                "inspect_global_tools.py",
                "--component",
                "ouroboros",
                "--component",
                "deslop",
                "--verify-ouroboros-release",
            ],
        ),
        mock.patch.object(sys, "stdout", output),
    ):
        assert inspect_global_tools.main() == 0
    payload = json.loads(output.getvalue())
    assert "deslop" in payload["tools"]
    result = payload["tools"]["ouroboros"]
    assert result["all_discovered_homes_readiness"] == "configured"
    assert result["freshness"]["status"] == "freshness_unverifiable"
    assert result["freshness"]["reason"] == "release_metadata_unverifiable"
    assert "private proxy data" not in output.getvalue()
    assert "private response data" not in output.getvalue()


@pytest.mark.parametrize("default_active", [False, True])
def test_ouroboros_invalid_active_home_preserves_other_results(
    ouroboros_homes, monkeypatch, default_active
):
    _, home, _, default, log, _, _ = ouroboros_homes
    if default_active:
        import shutil

        shutil.rmtree(default)
        invalid = default
        monkeypatch.delenv("CODEX_HOME")
    else:
        invalid = home / "invalid-home"
        monkeypatch.setenv("CODEX_HOME", str(invalid))
    invalid.write_text("not a directory")
    # The CLI entrypoint exercises the real home/leaf wiring without a package fixture.
    completed = subprocess.run(
        [
            sys.executable,
            str(GLOBAL_SCRIPT),
            "--component",
            "ouroboros",
            "--component",
            "deslop",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout
    payload = json.loads(completed.stdout)
    assert "deslop" in payload["tools"]
    result = payload["tools"]["ouroboros"]
    assert result["current_home_readiness"] == "degraded"
    assert result["homes"][0]["reason"] == "home_not_a_directory"
    assert all(
        result["homes"][0][key]["status"] == "unverifiable"
        for key in (
            "rules",
            "skills",
            "codex_integration",
            "mcp_registration",
            "mcp_runtime",
            "home_binding",
            "runtime_package",
        )
    )
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert sum(call["args"] == ["--version"] for call in calls) == 1
    assert not any(
        call["home"] == str(invalid) and call["args"] != ["--version"] for call in calls
    )
    assert any(
        call["name"] == "codex" and call["home"] != str(invalid) for call in calls
    )
    # Package assets are available in the in-process fixture: the independent home stays ready.
    result = inspect_home_fixture(ouroboros_homes)
    assert any(row["status"] == "configured" for row in result["homes"][1:])
    assert result["all_discovered_homes_readiness"] == "degraded"
    assert invalid.read_text() == "not a directory"


@pytest.mark.parametrize("value", ["", " ", "\t\n"])
def test_ouroboros_blank_home_rejected_before_probes(ouroboros_homes, value):
    module, _, _, _, log, _, _ = ouroboros_homes
    completed = subprocess.run(
        [
            sys.executable,
            str(GLOBAL_SCRIPT),
            "--component",
            "ouroboros",
            "--codex-home",
            value,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2
    assert json.loads(completed.stdout)["error"]["code"] == "invalid_arguments"
    assert not log.exists()
    with pytest.raises(ValueError, match="blank"):
        module.discover_homes((value,))


def test_ouroboros_explicit_file_home_remains_input_error(ouroboros_homes):
    _, home, _, _, log, _, _ = ouroboros_homes
    invalid = home / "file"
    invalid.touch()
    completed = subprocess.run(
        [
            sys.executable,
            str(GLOBAL_SCRIPT),
            "--component",
            "ouroboros",
            "--codex-home",
            str(invalid),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2
    assert json.loads(completed.stdout)["error"]["code"] == "invalid_codex_home"
    assert not log.exists()


def test_ouroboros_relative_home_preserves_spaces_and_missing_target(
    ouroboros_homes, monkeypatch
):
    _, home, _, _, _, _, _ = ouroboros_homes
    monkeypatch.chdir(home)
    requested = " custom home "
    completed = subprocess.run(
        [
            sys.executable,
            str(GLOBAL_SCRIPT),
            "--component",
            "ouroboros",
            "--codex-home",
            requested,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    rows = json.loads(completed.stdout)["tools"]["ouroboros"]["homes"]
    assert any(
        row["home"] == str(home / requested) and row["status"] == "degraded"
        for row in rows
    )
    assert not (home / requested).exists()


@pytest.mark.parametrize(
    "failure",
    ["nonzero", "timeout", "unparseable", "missing", "current", "older", "unsupported"],
)
def test_ouroboros_freshness_uses_cli_probe_evidence(
    ouroboros_homes, monkeypatch, failure
):
    module, _, _, _, _, _, _ = ouroboros_homes
    inspector = inspect_global_tools.load_inspector()
    real_run = inspector.run_command
    version = {"older": "0.51.17", "unsupported": "0.51.0"}.get(failure, "0.53.0")

    def run(command, *args, **kwargs):
        if command[1:] == ["--version"]:
            return {
                "attempted": True,
                "ok": failure not in {"nonzero", "timeout"},
                "exit_code": None
                if failure == "timeout"
                else 1
                if failure == "nonzero"
                else 0,
                "timed_out": failure == "timeout",
                "stdout": "unknown"
                if failure == "unparseable"
                else f"Ouroboros version {version}",
                "stderr": "",
            }
        return real_run(command, *args, **kwargs)

    monkeypatch.setattr(inspector, "run_command", run)
    if failure == "missing":
        real_which = inspector.shutil.which
        monkeypatch.setattr(
            inspector.shutil,
            "which",
            lambda name: None if name == "ooo" else real_which(name),
        )
    response = mock.MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = module.PYPI_URL
    response.read.return_value = json.dumps(
        {"info": {"name": "ouroboros-ai"}, "releases": {"0.53.0": [{"yanked": False}]}}
    ).encode()
    monkeypatch.setattr(
        module.urllib.request, "urlopen", mock.Mock(return_value=response)
    )
    result = module.inspect_ouroboros(inspector, Path("/"), 5, verify_release=True)
    freshness = result["freshness"]
    assert freshness["latest_supported"] == "0.53.0"
    expected = {
        "missing": "missing",
        "current": "current",
        "older": "update_available",
        "unsupported": "incompatible",
    }.get(failure, "freshness_unverifiable")
    assert freshness["status"] == expected
    if failure in {"nonzero", "timeout", "unparseable"}:
        assert freshness["reason"] == "cli_version_unverifiable"
        assert result["current_home_readiness"] == "degraded"


@pytest.mark.parametrize("explicit", [False, True])
def test_ouroboros_unresolvable_home_isolated_or_rejected(
    ouroboros_homes, monkeypatch, explicit
):
    _, _, _, default, log, _, _ = ouroboros_homes
    # This user name cannot be resolved by expanduser; no user-global path is touched.
    invalid = "~aquarium-test-nonexistent-user-827415/home"
    arguments = [
        sys.executable,
        str(GLOBAL_SCRIPT),
        "--component",
        "ouroboros",
        "--component",
        "deslop",
        "--component",
        "im-not-ai",
    ]
    if explicit:
        arguments += ["--codex-home", invalid]
    else:
        monkeypatch.setenv("CODEX_HOME", invalid)
    completed = subprocess.run(arguments, capture_output=True, text=True, check=False)
    payload = json.loads(completed.stdout)
    if explicit:
        assert completed.returncode == 2
        assert payload["error"]["code"] == "invalid_codex_home"
        assert not log.exists()
        return
    assert completed.returncode == 0, completed.stdout
    assert "deslop" in payload["tools"]
    assert payload["tools"]["im-not-ai"]["status"] == "missing"
    assert payload["tools"]["im-not-ai"]["expected_target"].endswith(
        "/.agents/skills/humanize-korean"
    )
    assert payload["tools"]["im-not-ai"]["legacy_codex_home_unresolvable"] is True
    result = payload["tools"]["ouroboros"]
    assert result["current_home"] == invalid
    assert result["homes"][0]["reason"] == "home_resolution_failed"
    assert result["current_home_readiness"] == "degraded"
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert sum(call["args"] == ["--version"] for call in calls) == 1
    assert not any(
        call["home"] == invalid and call["args"] != ["--version"] for call in calls
    )
    result = inspect_home_fixture(ouroboros_homes)
    assert (
        next(row for row in result["homes"] if row["home"] == str(default))["status"]
        == "configured"
    )


def test_ouroboros_unresolvable_launcher_keeps_independent_components(ouroboros_homes):
    _, _, current, default, _, _, _ = ouroboros_homes
    config = current / "config.toml"
    original = config.read_text()
    command_line = next(
        line for line in original.splitlines() if line.startswith("command =")
    )
    config.write_text(
        original.replace(
            command_line, 'command = "~aquarium-test-nonexistent-user-827415/uvx"'
        )
    )
    result = inspect_home_fixture(ouroboros_homes)
    row = result["homes"][0]
    assert row["status"] == "degraded"
    assert row["mcp_registration"]["status"] != "configured"
    assert row["rules"]["status"] == row["skills"]["status"] == "configured"
    assert (
        next(row for row in result["homes"] if row["home"] == str(default))["status"]
        == "configured"
    )
    completed = subprocess.run(
        [
            sys.executable,
            str(GLOBAL_SCRIPT),
            "--component",
            "ouroboros",
            "--component",
            "deslop",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout
    assert "deslop" in json.loads(completed.stdout)["tools"]


@pytest.mark.parametrize("phase", ["discovery", "artifact", "leaf"])
def test_ouroboros_home_permission_failure_preserves_global_payload(
    ouroboros_homes, monkeypatch, phase
):
    _, _, current, default, log, _, _ = ouroboros_homes
    if phase == "discovery":
        original = Path.stat

        def stat(path, *args, **kwargs):
            if path == current / "config.toml":
                raise PermissionError("private filesystem failure")
            return original(path, *args, **kwargs)

        monkeypatch.setattr(Path, "stat", stat)
    elif phase == "artifact":
        original = Path.is_symlink

        def is_symlink(path):
            if path == current / "rules":
                raise PermissionError("private filesystem failure")
            return original(path)

        monkeypatch.setattr(Path, "is_symlink", is_symlink)
    else:
        inspector = inspect_global_tools.load_inspector()
        original = inspector.inspect_ouroboros

        def inspect(repository, timeout_seconds, **kwargs):
            if kwargs["codex_home"] == current:
                raise PermissionError("private filesystem failure")
            return original(repository, timeout_seconds, **kwargs)

        monkeypatch.setattr(inspector, "inspect_ouroboros", inspect)
        monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    output = io.StringIO()
    with (
        mock.patch.object(
            sys,
            "argv",
            [
                "inspect_global_tools.py",
                "--component",
                "ouroboros",
                "--component",
                "deslop",
            ],
        ),
        mock.patch.object(sys, "stdout", output),
    ):
        assert inspect_global_tools.main() == 0
    payload = json.loads(output.getvalue())
    assert "deslop" in payload["tools"]
    assert "private filesystem failure" not in output.getvalue()
    result = payload["tools"]["ouroboros"]
    assert result["cli"]["version"] == "0.53.0"
    assert (
        result["current_home_readiness"]
        == result["all_discovered_homes_readiness"]
        == "degraded"
    )
    assert (
        next(row for row in result["homes"] if row["home"] == str(default))["status"]
        == "configured"
    )
    row = result["homes"][0]
    if phase == "artifact":
        assert row["rules"]["reason"] == "artifact_read_failed"
        assert (
            row["skills"]["status"] == row["mcp_registration"]["status"] == "configured"
        )
    else:
        assert row["reason"] == "home_inspection_failed"
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert sum(call["args"] == ["--version"] for call in calls) == 1
    if phase == "discovery":
        assert not any(
            call["home"] == str(current) and call["args"] != ["--version"]
            for call in calls
        )


@pytest.mark.parametrize(
    "case", ["missing", "complete", "incomplete", "changed", "duplicate"]
)
def test_dolgorae_paired_skill_is_independent_and_exposes_freshness_evidence(
    tmp_path, monkeypatch, case
):
    home = tmp_path / "home"
    codex_home = tmp_path / "codex"
    home.mkdir()
    codex_home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    inspector = inspect_global_tools.load_inspector()
    canonical = home / ".agents/skills/use-dolgorae"
    expected = {
        "SKILL.md": "---\nname: use-dolgorae\n---\n# Dolgorae\n",
    }
    if case == "incomplete":
        canonical.mkdir(parents=True, exist_ok=True)
        (canonical / "notes.md").write_text("Missing SKILL.md\n")
    elif case != "missing":
        for relative, content in expected.items():
            target = canonical / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content + ("Local edit\n" if case == "changed" else ""))
    if case == "duplicate":
        for relative, content in expected.items():
            target = codex_home / "skills/use-dolgorae" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setattr(
        inspector,
        "inspect_dolgorae",
        lambda *args, **kwargs: {
            "status": "installed",
            "installed": True,
            "version": "0.2.1",
            "probes": {},
        },
    )
    payload = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("dolgorae",)
    )
    assert list(payload["tools"]) == ["dolgorae"]
    tool = payload["tools"]["dolgorae"]
    assert tool["cli"]["status"] == tool["status"] == "installed"
    skill = tool["paired_skill"]
    assert (
        skill["status"]
        == {
            "missing": "missing",
            "complete": "configured",
            "incomplete": "degraded",
            "changed": "configured",
            "duplicate": "degraded",
        }[case]
    )
    assert skill["duplicate"] is (case == "duplicate")
    if case in {"complete", "changed"}:
        hashes = {
            entry["path"]: entry["sha256"]
            for entry in skill["installations"][0]["files"]
        }
        assert set(hashes) == set(expected)
        for relative, content in expected.items():
            assert (
                hashes[relative] == hashlib.sha256(content.encode()).hexdigest()
            ) is (case == "complete")


@pytest.mark.parametrize(
    ("version", "api_version", "expected_status", "expected_supported"),
    [
        ("0.2.1", "v2", "installed", True),
        ("0.2.0", "v2", "degraded", False),
        ("0.1.3", None, "degraded", False),
    ],
)
def test_dolgorae_global_inspection_enforces_v2_floor(
    tmp_path, monkeypatch, version, api_version, expected_status, expected_supported
):
    home = tmp_path / "home"
    codex_home = tmp_path / "codex"
    bin_dir = tmp_path / "bin"
    home.mkdir()
    codex_home.mkdir()
    bin_dir.mkdir()
    executable = bin_dir / "dolgorae"
    payload = {"name": "dolgorae", "version": f"v{version}"}
    if api_version is not None:
        payload["api_version"] = api_version
    executable.write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        f"assert sys.argv[1:] == ['version', '--json']\n"
        f"print(json.dumps({payload!r}))\n",
        encoding="utf-8",
    )
    executable.chmod(0o700)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    inspector = inspect_global_tools.load_inspector()
    monkeypatch.setattr(inspector, "is_arm64_macho", lambda _path: True)
    monkeypatch.setattr(inspector.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspector.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    result = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("dolgorae",)
    )
    assert result["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
    tool = result["tools"]["dolgorae"]
    assert tool["status"] == tool["cli"]["status"] == expected_status
    assert tool["cli"]["version_supported"] is expected_supported
    for key in (
        "status",
        "arm64_macho",
        "capabilities_compatible",
        "capability_sha256",
        "executable_sha256",
        "file_identity",
        "identity_stable",
        "regular_file",
        "safe_location",
        "symlinked",
    ):
        assert key in tool
    if expected_status == "installed":
        assert tool["capabilities_compatible"] is True
        assert (
            tool["cli"]["capabilities_probe"]["reason"] == "verified_via_version_api_v2"
        )
    elif api_version is None:
        assert tool["capabilities_compatible"] is False
        assert tool["cli"]["version"] is None
    else:
        assert tool["cli"]["version"] == "0.2.0"
        assert tool["capabilities_compatible"] is True


def test_global_podway_identity_uses_neutral_directory(tmp_path: Path) -> None:
    inspector = mock.MagicMock()
    inspector.PODWAY_SKILL_FILES = ()
    inspector.inspect_agent_skill.return_value = {"status": "missing"}
    inspector.normalize_podway_identity.return_value = (
        {"ok": True},
        {"version": "v0.3.0"},
    )
    inspector.normalized_version.side_effect = lambda value: value.removeprefix("v")
    tool = {
        "installed": True,
        "version_supported": True,
        "version": "v0.3.0",
        "status": "installed",
        "executable": "/fixture/podway",
        "probes": {},
    }
    with mock.patch.object(
        inspect_global_tools, "inspect_versioned_cli", return_value=tool
    ):
        result = inspect_global_tools.inspect_global_podway(inspector, tmp_path, 3.5)
    inspector.json_probe.assert_called_once_with(
        [
            "/fixture/podway",
            "--contract-generation",
            "2",
            "--json",
            "version",
            "--identity",
        ],
        Path(tmp_path.anchor),
        3.5,
    )
    assert result["status"] == "installed"
    assert result["identity"] == {"version": "v0.3.0"}
    assert "daemon" not in result


def test_missing_podway_has_no_service_requirement(tmp_path: Path) -> None:
    inspector = mock.MagicMock()
    inspector.PODWAY_SKILL_FILES = ()
    inspector.inspect_agent_skill.return_value = {"status": "missing"}
    tool = {"installed": False, "status": "missing", "probes": {}}
    with mock.patch.object(
        inspect_global_tools, "inspect_versioned_cli", return_value=tool
    ):
        result = inspect_global_tools.inspect_global_podway(inspector, tmp_path, 3.5)
    inspector.json_probe.assert_not_called()
    assert result["identity"] is None
    assert "daemon" not in result


@pytest.mark.parametrize(
    "case", ["failed", "invalid_schema", "extra_field", "version_mismatch"]
)
def test_global_podway_rejects_unusable_identity(
    tmp_path: Path, monkeypatch, case: str
) -> None:
    inspector = inspect_global_tools.load_inspector()
    identity = {
        "schema": "podway.version-result/v2",
        "product": "podway",
        "version": "v0.2.20",
        "target": "aarch64-apple-darwin",
        "build_identity": "sha256:" + "a" * 64,
        "source_commit": None,
        "contract_manifest_schema": "podway.contract-manifest/v2",
        "contract_manifest_digest": "sha256:" + "b" * 64,
    }
    probe = {
        "attempted": True,
        "ok": case != "failed",
        "exit_code": 1 if case == "failed" else 0,
        "timed_out": False,
        "result": {
            "schema": "podway.output/v4",
            "command": "version",
            "result": identity,
        },
    }
    if case == "invalid_schema":
        probe["result"]["schema"] = "podway.output/v3"
    elif case == "extra_field":
        identity["private_metadata"] = "private-value"
    elif case == "version_mismatch":
        identity["version"] = "v0.2.21"
    tool = {
        "installed": True,
        "version_supported": True,
        "version": "v0.2.20",
        "status": "installed",
        "executable": "/fixture/podway",
        "probes": {},
    }
    monkeypatch.setattr(
        inspect_global_tools, "inspect_versioned_cli", lambda *args, **kwargs: tool
    )
    monkeypatch.setattr(
        inspect_global_tools,
        "inspect_canonical_agent_skill",
        lambda *args: {"status": "missing"},
    )
    monkeypatch.setattr(inspector, "json_probe", lambda *args: probe)
    result = inspect_global_tools.inspect_global_podway(inspector, tmp_path, 3.5)
    assert result["status"] == "degraded"
    assert "private-value" not in json.dumps(result)
    if case != "version_mismatch":
        assert result["identity"] is None
        assert result["probes"]["identity"]["ok"] is False
    else:
        assert result["identity"]["version"] == "v0.2.21"


@pytest.mark.parametrize("name", [None, "other-product"])
def test_global_podway_refuses_invalid_product_summary(tmp_path, monkeypatch, name):
    inspector = inspect_global_tools.load_inspector()
    monkeypatch.setattr(inspector.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspector.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(inspector.shutil, "which", lambda _: "/fixture/podway")
    payload = {"version": "v0.2.20"}
    if name is not None:
        payload["name"] = name
    probe = mock.Mock(
        return_value={
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": payload,
        }
    )
    monkeypatch.setattr(inspector, "json_probe", probe)
    monkeypatch.setattr(
        inspect_global_tools, "inspect_podway_skill", lambda *_: {"status": "missing"}
    )
    tool = inspect_global_tools.inspect_global_podway(inspector, tmp_path, 3.5)
    assert tool["status"] == "degraded"
    assert tool["version"] is None and tool["identity"] is None
    assert probe.call_count == 1


HAEPARI_CAPABILITY_SET = [
    "managed-execution/v1",
    "durable-observation/v1",
    "advisory-lock/v1",
    "managed-recovery/v1",
    "artifact-delivery/v1",
    "evidence-retention/v1",
    "job-evidence-recovery/v1",
    "persistent-guest-identity/v1",
    "attribution/v1",
    "observer-reads/v1",
    "controller-observation/v1",
    "observer-profile/v1",
]

FAKE_HAEPARI = (
    f"#!{sys.executable}\n"
    "import hashlib, json, os, sys\n"
    'key = " ".join(sys.argv[1:])\n'
    'log = os.environ.get("FAKE_HAEPARI_LOG")\n'
    "if log:\n"
    "    with open(log, 'a') as handle:\n"
    "        handle.write(key + '\\n')\n"
    'responses = json.loads(os.environ.get("FAKE_HAEPARI_RESPONSES", "{}"))\n'
    "response = responses.get(key)\n"
    "if response is None:\n"
    "    sys.stderr.write('unsupported command\\n')\n"
    "    sys.exit(2)\n"
    "if '__stdout__' in response:\n"
    "    sys.stdout.write(response['__stdout__'])\n"
    "    sys.exit(response.get('__exit__', 0))\n"
    "payload = {k: v for k, v in response.items()"
    " if k not in ('__exit__', '__stderr__', '__stdout__')}\n"
    "if '__stderr__' in response:\n"
    "    sys.stderr.write(response['__stderr__'])\n"
    'self_digest = "sha256:" + hashlib.sha256('
    'open(sys.argv[0], "rb").read()).hexdigest()\n'
    'print(json.dumps(payload).replace("__SELF_DIGEST__", self_digest))\n'
    "exit_code = response.get('__exit__', 0)\n"
    "if exit_code:\n"
    "    sys.exit(exit_code)\n"
)


def haepari_version_response(
    version: str, executable_sha256: str = "__SELF_DIGEST__"
) -> dict[str, object]:
    return {
        "schema": "haepari.envelope/v1",
        "operation": "version",
        "ok": True,
        "data": {
            "version": version,
            "go_version": "go1.27.1",
            "platform": "darwin/arm64",
            "source_revision": "fc3b975f" + "0" * 32,
            "source_modified": False,
            "executable_sha256": executable_sha256,
        },
    }


def haepari_capabilities_response(
    operation: str = "capabilities", **overrides: object
) -> dict[str, object]:
    data: dict[str, object] = {
        "compiled_backends": ["local"],
        "qualified_backends": [],
        "protocol_versions": ["managed-execution/v1"],
        "capabilities": list(HAEPARI_CAPABILITY_SET),
    }
    data.update(overrides)
    return {
        "schema": "haepari.envelope/v1",
        "operation": operation,
        "ok": True,
        "data": data,
    }


def haepari_projection_response(
    installation_id: str | None,
    operation: str = "operator.projection",
) -> dict[str, object]:
    data: dict[str, object] = {
        "schema": "haepari.operator-diagnostic/v1",
        "view": "diagnostic",
        "section": "queue",
        "observed_at": "2026-10-23T00:00:00Z",
        "any_unknown_occupancy": False,
        "current_config": {
            "status": "present",
            "revision": 1,
            "document_digest": "b" * 64,
            "values_digest": "c" * 64,
            "global_limit": 2,
            "host_macos_guest_limit": 1,
        },
        "page": {"limit": 1, "more": False},
        "resources": [],
    }
    if installation_id is not None:
        data["installation_id"] = installation_id
    return {
        "schema": "haepari.envelope/v1",
        "operation": operation,
        "ok": True,
        "data": data,
    }


def haepari_resources_response(more: bool = False) -> dict[str, object]:
    page: dict[str, object] = {"resources": [], "more": more}
    if more:
        page["next_cursor"] = "sample-cursor"
    return {
        "schema": "haepari.envelope/v1",
        "operation": "resources.list",
        "ok": True,
        "data": page,
    }


def run_haepari_component(
    tmp_path: Path,
    monkeypatch,
    responses: dict[str, object],
    *,
    controller_home: str | None = None,
    with_executable: bool = True,
    symlinked: bool = False,
) -> tuple[dict[str, object], Path]:
    bin_directory = tmp_path / "bin"
    home = tmp_path / "home"
    codex_home = tmp_path / "codex"
    for path in (bin_directory, home, codex_home):
        path.mkdir(exist_ok=True)
    log_path = tmp_path / "fake-haepari.log"
    if with_executable:
        executable = bin_directory / "haepari"
        executable.write_text(FAKE_HAEPARI, encoding="utf-8")
        executable.chmod(0o755)
        if symlinked:
            target = bin_directory / "haepari.real"
            target.write_text(FAKE_HAEPARI, encoding="utf-8")
            target.chmod(0o755)
            executable.unlink()
            executable.symlink_to(target)
    inspector = inspect_global_tools.load_inspector()
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setattr(inspector, "is_arm64_macho", lambda path: True)
    environment = {
        "HOME": str(home),
        "CODEX_HOME": str(codex_home),
        "PATH": f"{bin_directory}:/usr/bin:/bin",
        "FAKE_HAEPARI_RESPONSES": json.dumps(responses),
        "FAKE_HAEPARI_LOG": str(log_path),
    }
    if controller_home is not None:
        environment["HAEPARI_HOME"] = controller_home
    with mock.patch.dict(os.environ, environment, clear=True):
        payload = inspect_global_tools.inspect_global(
            str(tmp_path), 1.0, components=("haepari",)
        )
    return payload["tools"]["haepari"], log_path


def test_haepari_cli_missing_reports_missing_and_unselected_controller(
    tmp_path, monkeypatch
):
    tool, _ = run_haepari_component(tmp_path, monkeypatch, {}, with_executable=False)
    assert tool["cli"]["status"] == "missing"
    assert tool["cli"]["version_probe"]["reason"] == "executable_missing"
    assert tool["controller"]["status"] == "home_unselected"
    assert tool["controller"]["selected_home"] is None
    assert tool["paired_skill"]["status"] == "missing"


def test_haepari_selected_home_without_an_executable_reports_missing(
    tmp_path, monkeypatch
):
    tool, _ = run_haepari_component(
        tmp_path,
        monkeypatch,
        {},
        controller_home=str(tmp_path / "haepari-home"),
        with_executable=False,
    )
    assert tool["controller"]["status"] == "executable_missing"
    assert tool["controller"]["probe"]["reason"] == "executable_missing"


@pytest.mark.parametrize(
    ("version", "supported"),
    [
        ("0.1.0", False),
        ("0.1.1", False),
        ("0.1.2", True),
        ("0.1.3", True),
        ("0.0.9", False),
        ("0.2.0", False),
        ("0.1.2-rc1", False),
    ],
)
def test_haepari_global_version_floor(tmp_path, monkeypatch, version, supported):
    responses = {
        "version --json": haepari_version_response(version),
        "capabilities --json": haepari_capabilities_response(),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["version"] == version
    assert tool["cli"]["version_supported"] is supported
    assert tool["cli"]["status"] == ("installed" if supported else "degraded")
    assert tool["arm64_macho"] is True
    assert tool["executable_sha256"]
    if supported:
        assert tool["reported_executable_sha256"] == (
            "sha256:" + tool["executable_sha256"]
        )
    assert tool["capabilities_compatible"] is True
    assert tool["controller"]["status"] == "home_unselected"


def test_haepari_executable_digest_mismatch_degrades(tmp_path, monkeypatch):
    responses = {
        "version --json": haepari_version_response(
            "0.1.2", executable_sha256="sha256:" + "f" * 64
        ),
        "capabilities --json": haepari_capabilities_response(),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["status"] == "degraded"
    assert tool["cli"]["version"] == "0.1.2"
    assert tool["cli"]["version_probe"]["error_code"] == "executable_digest_mismatch"


def test_haepari_capability_contract_mismatch_degrades_only_capabilities(
    tmp_path, monkeypatch
):
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(
            capabilities=HAEPARI_CAPABILITY_SET[:6]
        ),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["status"] == "degraded"
    assert tool["capabilities_compatible"] is False
    assert (
        tool["cli"]["capabilities_probe"]["error_code"] == "incompatible_capabilities"
    )


def test_haepari_wrong_compiled_backends_degrades(tmp_path, monkeypatch):
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(
            compiled_backends=["utm-macos"]
        ),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["capabilities_compatible"] is False
    assert tool["cli"]["status"] == "degraded"


def test_haepari_nonempty_qualified_backends_stay_acceptable(tmp_path, monkeypatch):
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(
            qualified_backends=["utm-macos"]
        ),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["status"] == "installed"
    assert tool["capabilities_compatible"] is True


def test_haepari_backend_capabilities_report_observed_lists(tmp_path, monkeypatch):
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(
            qualified_backends=["utm-macos"]
        ),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["backend_capabilities"] == {
        "capabilities": list(HAEPARI_CAPABILITY_SET),
        "compiled_backends": ["local"],
        "qualified_backends": ["utm-macos"],
        "protocol_versions": ["managed-execution/v1"],
    }


def test_haepari_v012_twelve_capabilities_observed_and_compatible(
    tmp_path, monkeypatch
):
    capabilities = list(HAEPARI_CAPABILITY_SET)
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(capabilities=capabilities),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["status"] == "installed"
    assert tool["cli"]["version"] == "0.1.2"
    assert tool["cli"]["version_supported"] is True
    assert tool["capabilities_compatible"] is True
    assert tool["backend_capabilities"]["capabilities"] == capabilities

    v011_responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(
            capabilities=HAEPARI_CAPABILITY_SET[:8]
        ),
    }
    v011_tool, _ = run_haepari_component(tmp_path, monkeypatch, v011_responses)
    assert v011_tool["cli"]["status"] == "degraded"
    assert v011_tool["capabilities_compatible"] is False
    assert (
        v011_tool["cli"]["capabilities_probe"]["error_code"]
        == "incompatible_capabilities"
    )


@pytest.mark.parametrize("missing_capability", HAEPARI_CAPABILITY_SET)
def test_haepari_missing_any_single_v012_capability_degrades(
    tmp_path, monkeypatch, missing_capability
):
    capabilities = [c for c in HAEPARI_CAPABILITY_SET if c != missing_capability]
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(capabilities=capabilities),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["status"] == "degraded"
    assert tool["capabilities_compatible"] is False
    assert (
        tool["cli"]["capabilities_probe"]["error_code"] == "incompatible_capabilities"
    )


def test_haepari_backend_capabilities_absent_without_a_valid_envelope(
    tmp_path, monkeypatch
):
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(
            operation="capability.report"
        ),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert "backend_capabilities" not in tool
    assert tool["capabilities_compatible"] is False


def test_haepari_malformed_version_envelope_is_reported(tmp_path, monkeypatch):
    responses = {
        "version --json": {
            "schema": "haepari.envelope/v1",
            "operation": "version",
            "ok": True,
            "data": {
                "version": "0.1.2",
                "platform": "darwin/amd64",
                "executable_sha256": "sha256:" + "e" * 64,
            },
        },
        "capabilities --json": haepari_capabilities_response(),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["status"] == "degraded"
    assert tool["cli"]["version"] is None
    assert tool["cli"]["version_probe"]["error_code"] == "unexpected_version_envelope"
    assert tool["cli"]["capabilities_probe"]["error_code"] == "version_unknown"


def test_haepari_controller_reachable_via_projection_without_reading_resources(
    tmp_path, monkeypatch
):
    controller_home = str(tmp_path / "haepari-home")
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(),
        "doctor --projection --section queue --limit 1 --json": (
            haepari_projection_response("local-0011223344556677")
        ),
        "resources list --json": haepari_resources_response(),
    }
    tool, log_path = run_haepari_component(
        tmp_path, monkeypatch, responses, controller_home=controller_home
    )
    controller = tool["controller"]
    assert controller["status"] == "reachable"
    assert controller["reachable"] is True
    assert controller["installation_id"] == "local-0011223344556677"
    assert controller["selected_home"] == controller_home
    assert tool["cli"]["status"] == "installed"
    invocations = log_path.read_text(encoding="utf-8").splitlines()
    assert "doctor --projection --section queue --limit 1 --json" in invocations
    assert not any(line.startswith("resources list") for line in invocations)


def test_haepari_controller_projection_without_installation_id_is_unobserved(
    tmp_path, monkeypatch
):
    controller_home = str(tmp_path / "haepari-home")
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(),
        "doctor --projection --section queue --limit 1 --json": (
            haepari_projection_response(None)
        ),
    }
    tool, _ = run_haepari_component(
        tmp_path, monkeypatch, responses, controller_home=controller_home
    )
    controller = tool["controller"]
    assert controller["reachable"] is True
    assert controller["installation_id"] is None
    assert controller["status"] == "installation_id_unobserved"


def test_haepari_controller_unreachable_keeps_cli_verdicts(tmp_path, monkeypatch):
    controller_home = str(tmp_path / "haepari-home")
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(),
        "doctor --projection --section queue --limit 1 --json": {"__exit__": 6},
    }
    tool, _ = run_haepari_component(
        tmp_path, monkeypatch, responses, controller_home=controller_home
    )
    controller = tool["controller"]
    assert controller["status"] == "controller_unreachable"
    assert controller["reachable"] is False
    assert controller["installation_id"] is None
    assert tool["cli"]["status"] == "installed"


def test_haepari_controller_rejects_a_foreign_projection_operation(
    tmp_path, monkeypatch
):
    controller_home = str(tmp_path / "haepari-home")
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(),
        "doctor --projection --section queue --limit 1 --json": (
            haepari_projection_response(
                "local-0011223344556677", operation="doctor.projection"
            )
        ),
    }
    tool, _ = run_haepari_component(
        tmp_path, monkeypatch, responses, controller_home=controller_home
    )
    assert tool["controller"]["status"] == "controller_unreachable"


def test_haepari_rejected_executable_skips_the_controller_probe(tmp_path, monkeypatch):
    controller_home = str(tmp_path / "haepari-home")
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(),
    }
    tool, log_path = run_haepari_component(
        tmp_path,
        monkeypatch,
        responses,
        controller_home=controller_home,
        symlinked=True,
    )
    assert tool["cli"]["status"] == "degraded"
    assert tool["cli"]["version_probe"]["reason"] == "executable_unsafe"
    assert tool["controller"]["status"] == "executable_unsafe"
    assert tool["controller"]["probe"]["reason"] == "executable_unsafe"
    assert log_path.exists() is False or log_path.read_text(encoding="utf-8") == ""


def test_haepari_duplicate_skill_copies_degrade_only_the_paired_skill(
    tmp_path, monkeypatch
):
    home = tmp_path / "home"
    codex_home = tmp_path / "codex"
    home.mkdir()
    codex_home.mkdir()
    for root in (
        home / ".agents/skills/use-haepari",
        codex_home / "skills/use-haepari",
    ):
        root.mkdir(parents=True)
        root.joinpath("SKILL.md").write_text(
            "---\nname: use-haepari\ndescription: test\n---\n", encoding="utf-8"
        )
    responses = {
        "version --json": haepari_version_response("0.1.2"),
        "capabilities --json": haepari_capabilities_response(),
    }
    tool, _ = run_haepari_component(tmp_path, monkeypatch, responses)
    assert tool["cli"]["status"] == "installed"
    assert tool["paired_skill"]["status"] == "degraded"
    assert tool["paired_skill"]["duplicate"] is True


@pytest.mark.parametrize("ok", [True, False])
def test_native_asset_probe_parent_cleans_scratch(tmp_path, ok):
    import inspect_ouroboros

    (tmp_path / "python").touch()
    scratch = []

    def probe(command, cwd, timeout):
        home = Path(command[-1])
        scratch.append(home)
        assert home.is_dir() and home == home.resolve()
        (home / "partial").write_text("owned output")
        return {
            "ok": ok,
            "result": {
                "version": "0.59.9",
                "artifacts": manifest,
                "raw_artifacts": manifest,
            },
        }

    manifest = {
        "rules/ouroboros.md": "a" * 64,
        "skills/ouroboros-ooo/SKILL.md": "b" * 64,
    }
    inspector = mock.Mock()
    inspector.json_probe.side_effect = probe
    result = inspect_ouroboros.packaged_assets(
        inspector,
        {
            "installed": True,
            "version_supported": True,
            "executable": str(tmp_path / "ooo"),
            "version": "0.59.9",
        },
        Path("/"),
        1,
    )
    assert bool(result) == ok
    assert not scratch[0].exists()


def test_native_install_digests_and_raw_legacy_provenance_are_independent(
    tmp_path, monkeypatch
):
    import inspect_ouroboros

    monkeypatch.setenv("HOME", str(tmp_path))
    raw = b"../welcome/SKILL.md"
    native = b"../ouroboros-welcome/SKILL.md"
    name = "skills/ouroboros-ooo/SKILL.md"
    target = tmp_path / ".codex" / name
    target.parent.mkdir(parents=True)
    target.write_bytes(native)
    assets = inspect_ouroboros.PackageAssets(
        {name: hashlib.sha256(native).hexdigest()},
        {name: hashlib.sha256(raw).hexdigest()},
    )
    assert (
        inspect_ouroboros.inspect_artifacts(tmp_path / ".codex", "skills", assets)[
            "status"
        ]
        == "configured"
    )
    shared = tmp_path / ".agents/skills/ooo"
    shared.mkdir(parents=True)
    (shared / "SKILL.md").write_bytes(raw)
    assert inspect_ouroboros.legacy_skills(assets.raw) == [str(shared)]
    target.write_bytes(raw)
    assert (
        inspect_ouroboros.inspect_artifacts(tmp_path / ".codex", "skills", assets)[
            "status"
        ]
        == "different"
    )


@pytest.mark.parametrize("link", ["missing-target", "herdr-zcode"])
def test_herdr_zcode_unsafe_canonical_leaf_preserves_other_probes(
    herdr_zcode_inspection, monkeypatch, link
):
    inspect, _, calls, home, installed_bin, _ = herdr_zcode_inspection
    launcher = installed_bin / "herdr-zcode"
    launcher.unlink()
    launcher.symlink_to(link)
    value = inspect()
    assert value["selection_state"] == "unsafe_canonical"
    assert value["desktop"]["status"] == "not_checked"
    assert {Path(args[0]).name for args, _ in calls} == {"node", "npm"}

    other = home / "other"
    other.mkdir()
    executable = other / launcher.name
    executable.touch()
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", f"{installed_bin}:{other}")
    calls.clear()
    value = inspect()
    assert value["selection_state"] == "path_with_unsafe_canonical"
    assert value["cli"]["status"] == "installed"
    assert [args[0] for args, _ in calls if Path(args[0]).name == launcher.name] == [
        str(executable),
        str(executable),
    ]


def test_herdr_zcode_nonexecutable_first_path_candidate_is_skipped(
    herdr_zcode_inspection, monkeypatch
):
    inspect, _, calls, home, installed_bin, _ = herdr_zcode_inspection
    launcher = installed_bin / "herdr-zcode"
    launcher.chmod(0o644)
    value = inspect()
    assert value["selection_state"] == "unsafe_canonical"
    assert all(Path(args[0]).name != launcher.name for args, _ in calls)

    other = home / "safe"
    other.mkdir()
    executable = other / launcher.name
    executable.touch()
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", f"{installed_bin}:{other}")
    calls.clear()
    assert inspect()["selection_state"] == "path_with_unsafe_canonical"
    assert [args[0] for args, _ in calls if Path(args[0]).name == launcher.name] == [
        str(executable),
        str(executable),
    ]


@pytest.mark.parametrize("skill_name", ["use-podway", "create-podway-procedure"])
@pytest.mark.parametrize(
    "case", ["exact", "missing", "drifted", "extra", "symlink", "duplicate"]
)
def test_podway_paired_skill_verifies_the_complete_canonical_tree(
    tmp_path, monkeypatch, skill_name, case
):
    inspector = inspect_global_tools.load_inspector()
    home, codex = tmp_path / "home", tmp_path / "codex"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(codex))
    canonical = home / ".agents/skills" / skill_name
    expected = {}
    for relative in inspect_global_tools.PODWAY_SKILL_PINS[skill_name]:
        path = canonical / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        content = (
            f"---\nname: {skill_name}\ndescription: Fixture.\n---\n"
            if relative == "SKILL.md"
            else f"Fixture {relative}\n"
        ).encode()
        path.write_bytes(content)
        expected[relative] = hashlib.sha256(content).hexdigest()
    pin = canonical / next(
        relative for relative in expected if relative.startswith("references/")
    )
    if case == "missing":
        pin.unlink()
    elif case == "drifted":
        pin.write_text("local edit")
    elif case == "extra":
        (canonical / "extra").write_text("untracked file")
    elif case == "symlink":
        pin.unlink()
        pin.symlink_to(canonical / "SKILL.md")
    elif case == "duplicate":
        (codex / "skills" / skill_name).mkdir(parents=True)
    result = inspect_global_tools.inspect_podway_skill(inspector, skill_name, expected)
    assert result["status"] == ("configured" if case == "exact" else "degraded")
    assert result["source_commit"] == "d323777460080b2a31f52cf3cbf589067d5f7b78"


@pytest.mark.parametrize("host", ["agy", "claude", "codex", "zcode"])
@pytest.mark.parametrize(
    "version,expected_supported",
    [
        ("v0.2.19", False),
        ("v0.2.20", True),
        ("v0.2.21", True),
        ("v0.2.99", True),
        ("v0.3.0", False),
        ("v1.0.0", False),
    ],
)
def test_global_podway_floor_enforced_across_four_hosts(
    tmp_path: Path, monkeypatch, host: str, version: str, expected_supported: bool
) -> None:
    inspector = inspect_global_tools.load_inspector()
    home = tmp_path / "home"
    bin_dir = tmp_path / "bin"
    home.mkdir()
    bin_dir.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(home / ".zcode"))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setattr(inspector.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspector.platform, "machine", lambda: "arm64")

    fake_podway = bin_dir / "podway"
    fake_podway.write_text(
        f"""#!{sys.executable}
import json, sys
if sys.argv[1:] == ["--contract-generation", "2", "version", "--json"]:
    print(json.dumps({{"name": "podway", "version": {version!r}}}))
elif sys.argv[1:] == ["--contract-generation", "2", "--json", "version", "--identity"]:
    print(json.dumps({{
        "schema": "podway.output/v4",
        "command": "version",
        "result": {{
            "schema": "podway.version-result/v2",
            "product": "podway",
            "version": {version!r},
            "target": "aarch64-apple-darwin",
            "build_identity": "sha256:" + "a" * 64,
            "source_commit": "d323777460080b2a31f52cf3cbf589067d5f7b78",
            "contract_manifest_schema": "podway.contract-manifest/v2",
            "contract_manifest_digest": "sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804",
        }},
    }}))
else:
    sys.exit(2)
""",
        encoding="utf-8",
    )
    fake_podway.chmod(0o755)
    result = inspect_global_tools.inspect_global(
        str(tmp_path), 5.0, components=("podway",), host=host
    )
    assert result["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
    assert result["host"] == host
    podway = result["tools"]["podway"]
    assert podway["cli"]["version"] == version
    assert podway["cli"]["version_supported"] is expected_supported
    assert podway["cli"]["status"] == (
        "installed" if expected_supported else "degraded"
    )
    for skill_name in ("use-podway", "create-podway-procedure"):
        assert (
            podway["paired_skills"][skill_name]["source_commit"]
            == "d323777460080b2a31f52cf3cbf589067d5f7b78"
        )


@pytest.mark.parametrize(
    "version,expected_supported",
    [
        ("v0.1.27", False),
        ("v0.1.28", False),
        ("v0.1.28+pathfix", False),
        ("v0.1.29", True),
        ("v0.1.29+build.1", True),
        ("v0.1.30", True),
        ("v0.1.29-rc.1", False),
        ("v0.2.0", False),
        ("v1.0.0", False),
    ],
)
def test_global_mulgae_bounds_enforced(
    tmp_path: Path, monkeypatch, version: str, expected_supported: bool
) -> None:
    inspector = inspect_global_tools.load_inspector()
    home = tmp_path / "home"
    bin_dir = tmp_path / "bin"
    home.mkdir()
    bin_dir.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setattr(inspector.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspector.platform, "machine", lambda: "arm64")

    fake_mulgae = bin_dir / "mulgae"
    fake_mulgae.write_text(
        f"""#!{sys.executable}
import json, sys
if sys.argv[1:] == ["version", "--json"]:
    print(json.dumps({{
        "name": "mulgae",
        "version": {version!r},
        "read_schemas": [{{"command": "runs list", "schema": "mulgae.runs-list/v1"}}],
        "errors": [{{"code": "artifact_unavailable", "retryable": False}}],
    }}))
else:
    sys.exit(2)
""",
        encoding="utf-8",
    )
    fake_mulgae.chmod(0o755)
    result = inspect_global_tools.inspect_global(
        str(tmp_path), 5.0, components=("mulgae",), host="agy"
    )
    mulgae = result["tools"]["mulgae"]
    assert mulgae["cli"]["version"] == version
    assert mulgae["cli"]["version_supported"] is expected_supported
    assert mulgae["cli"]["status"] == (
        "installed" if expected_supported else "degraded"
    )


def test_global_script_runs_under_isolated_mode(tmp_path):
    completed = subprocess.run(
        [sys.executable, "-I", str(GLOBAL_SCRIPT), "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert completed.returncode == 0, completed.stderr
    assert "Inspect Aquarium user-global tool state" in completed.stdout


def test_haeryong_envelope_parsing_pairing_service_and_size_diagnostics(
    tmp_path: Path, monkeypatch
) -> None:
    inspector = inspect_global_tools.load_inspector()
    home = tmp_path / "home"
    bin_dir = tmp_path / "bin"
    home.mkdir()
    bin_dir.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)
    monkeypatch.setattr(inspector.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspector.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(inspector, "is_arm64_macho", lambda _path: True)

    skill_dir = home / ".agents/skills/use-haeryong"
    skill_dir.mkdir(parents=True)
    skill_content = (
        "---\nname: use-haeryong\ndescription: Operate Haeryong safely.\n---\n"
        + ("body line\n" * 2460)
    )
    (skill_dir / "SKILL.md").write_text(skill_content, encoding="utf-8")
    expected_sha = hashlib.sha256(skill_content.encode("utf-8")).hexdigest()

    fake_bin = bin_dir / "haeryong"
    fake_bin.write_text(
        f"""#!{sys.executable}
import json, os, sys
mode = os.environ.get("FAKE_HAERYONG_MODE", "ok")
if sys.argv[1:3] == ["version", "--json"]:
    if mode == "ok":
        print(json.dumps({{
            "data": {{
                "binary": "0.1.1",
                "target": "darwin/arm64",
                "skill": "1.4.1",
                "skill_sha256": "{expected_sha}",
            }},
            "error": None,
            "request_id": "req-v1",
            "warnings": [],
        }}))
    elif mode == "unsupported_v010":
        print(json.dumps({{
            "data": {{
                "binary": "0.1.0",
                "target": "darwin/arm64",
                "skill": "1.2.0",
                "skill_sha256": "{expected_sha}",
            }},
            "error": None,
            "request_id": "req-v010",
        }}))
    elif mode == "mismatch":
        print(json.dumps({{
            "data": {{
                "binary": "0.1.1",
                "target": "darwin/arm64",
                "skill": "1.4.1",
                "skill_sha256": "{"a" * 64}",
            }},
            "error": None,
            "request_id": "req-mismatch",
        }}))
    elif mode == "bad_target":
        print(json.dumps({{
            "data": {{"binary": "0.1.1", "target": "linux/amd64"}},
            "error": None,
            "request_id": "req-bad-target",
        }}))
    elif mode == "envelope_error":
        print(json.dumps({{
            "data": None,
            "error": {{"code": "INTERNAL", "message": "boom"}},
            "request_id": "req-err",
        }}))
    sys.exit(0)
if sys.argv[1:4] == ["service", "status", "--json"]:
    if mode == "ok":
        print(json.dumps({{
            "data": {{"installed": True, "running": False}},
            "error": None,
            "request_id": "req-svc",
        }}))
        sys.exit(0)
    print(json.dumps({{
        "data": None,
        "error": {{"code": "PROFILE_NOT_FOUND", "message": "no profile"}},
        "request_id": "req-svc-err",
    }}))
    sys.exit(1)
sys.exit(2)
""",
        encoding="utf-8",
    )
    fake_bin.chmod(0o755)

    monkeypatch.setenv("FAKE_HAERYONG_MODE", "ok")
    ok_payload = inspect_global_tools.inspect_global(
        str(tmp_path), 5.0, components=("haeryong",), host="agy"
    )
    haeryong = ok_payload["tools"]["haeryong"]
    assert haeryong["status"] == "installed"
    assert haeryong["cli"]["version"] == "0.1.1"
    assert haeryong["cli"]["version_supported"] is True
    assert haeryong["reported_skill_version"] == "1.4.1"
    assert haeryong["reported_skill_sha256"] == expected_sha
    assert haeryong["paired_skill"]["status"] == "configured"
    assert haeryong["skill_pairing"]["status"] == "matched"
    assert haeryong["skill_pairing"]["matches"] is True
    assert haeryong["service"]["status"] == "stopped"
    assert haeryong["service"]["running"] is False
    assert haeryong["skill_size_diagnostics"]["advisory_only"] is True
    assert haeryong["skill_size_diagnostics"]["approaching_24000_bytes"] is True
    assert haeryong["skill_size_diagnostics"]["exceeds_24000_bytes"] is True
    assert (
        haeryong["skill_size_diagnostics"]["zcode_metadata_budget_20000_chars"]
        == 20_000
    )

    monkeypatch.setenv("FAKE_HAERYONG_MODE", "unsupported_v010")
    v010_payload = inspect_global_tools.inspect_global(
        str(tmp_path), 5.0, components=("haeryong",), host="agy"
    )
    v010 = v010_payload["tools"]["haeryong"]
    assert v010["status"] == "degraded"
    assert v010["cli"]["version"] == "0.1.0"
    assert v010["cli"]["version_supported"] is False
    assert v010["service"]["status"] == "unsupported_version"

    monkeypatch.setenv("FAKE_HAERYONG_MODE", "mismatch")
    mismatch_payload = inspect_global_tools.inspect_global(
        str(tmp_path), 5.0, components=("haeryong",), host="agy"
    )
    mismatch = mismatch_payload["tools"]["haeryong"]
    assert mismatch["status"] == "installed"
    assert mismatch["paired_skill"]["status"] == "configured"
    assert mismatch["skill_pairing"]["status"] == "mismatch"
    assert mismatch["skill_pairing"]["matches"] is False
    assert mismatch["service"]["status"] == "not_configured"
    assert (skill_dir / "SKILL.md").read_text(encoding="utf-8") == skill_content

    for bad_mode in ("bad_target", "envelope_error"):
        monkeypatch.setenv("FAKE_HAERYONG_MODE", bad_mode)
        bad_payload = inspect_global_tools.inspect_global(
            str(tmp_path), 5.0, components=("haeryong",), host="agy"
        )
        assert bad_payload["tools"]["haeryong"]["status"] == "degraded"
        assert bad_payload["tools"]["haeryong"]["cli"]["version"] is None


def test_stack_diagram_19_file_tree_prereqs_shadowing_and_size_diagnostics(
    tmp_path: Path, monkeypatch
) -> None:
    inspector = inspect_global_tools.load_inspector()
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)

    skill_dir = home / ".agents/skills/stack-diagram"
    assert len(inspector.STACK_DIAGRAM_SKILL_FILES) == 19
    for rel in inspector.STACK_DIAGRAM_SKILL_FILES:
        target = skill_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if rel == "SKILL.md":
            target.write_text(
                "---\nname: stack-diagram\ndescription: Build architecture stack diagrams.\nlicense: MIT\n---\n# Body\n",
                encoding="utf-8",
            )
        else:
            target.write_bytes(b"fixture")

    # Missing python3 must be reported independently without degrading agent_skill
    with mock.patch.object(inspector.shutil, "which", return_value=None):
        payload = inspect_global_tools.inspect_global(
            str(tmp_path), 5.0, components=("stack-diagram",), host="agy"
        )
    sd = payload["tools"]["stack-diagram"]
    assert sd["status"] == "configured"
    assert sd["installed"] is True
    assert sd["agent_skill"]["status"] == "configured"
    assert len(sd["agent_skill"]["installations"][0]["files"]) == 19
    assert sd["runtime_prerequisites"]["python"]["installed"] is False
    assert sd["runtime_prerequisites"]["playwright"]["optional"] is True
    assert sd["runtime_prerequisites"]["playwright"]["status"] == "unverifiable"
    assert sd["skill_size_diagnostics"]["advisory_only"] is True
    assert sd["skill_size_diagnostics"]["present"] is True
    assert sd["skill_size_diagnostics"]["approaching_24000_bytes"] is False
    assert payload["skill_shadowing"]["status"] == "clean"

    # Sibling dot-directory collision degrades stack-diagram and surfaces in skill_shadowing
    shadow = home / ".agents/skills/.stack-diagram-backup"
    shadow.mkdir(parents=True)
    (shadow / "SKILL.md").write_text(
        "---\nname: stack-diagram\ndescription: Shadow copy.\n---\n", encoding="utf-8"
    )
    with mock.patch.object(inspector.shutil, "which", return_value=None):
        shadowed = inspect_global_tools.inspect_global(
            str(tmp_path), 5.0, components=("stack-diagram",), host="agy"
        )
    assert shadowed["tools"]["stack-diagram"]["status"] == "degraded"
    assert shadowed["skill_shadowing"]["status"] == "degraded"
    assert any(
        item["name"] == "stack-diagram"
        for item in shadowed["skill_shadowing"]["collisions"]
    )
    (shadow / "SKILL.md").unlink()
    shadow.rmdir()

    # Missing one of the 19 required files degrades stack-diagram
    (skill_dir / "assets/fonts/README.md").unlink()
    with mock.patch.object(inspector.shutil, "which", return_value=None):
        incomplete = inspect_global_tools.inspect_global(
            str(tmp_path), 5.0, components=("stack-diagram",), host="agy"
        )
    assert incomplete["tools"]["stack-diagram"]["status"] == "degraded"


def test_stack_diagram_prereq_branches_and_unscoped_skip(
    tmp_path: Path, monkeypatch
) -> None:
    inspector = inspect_global_tools.load_inspector()
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.delenv("PLAYWRIGHT_BROWSERS_PATH", raising=False)

    # Unscoped absent stack-diagram skips spawning python3
    with mock.patch.object(
        inspector.shutil,
        "which",
        side_effect=AssertionError(
            "unscoped absent stack-diagram must not probe python3"
        ),
    ):
        skipped = inspect_global_tools.inspect_global_stack_diagram(
            inspector, Path("/"), 2.0, explicitly_selected=False
        )
    assert skipped["status"] == "missing"
    assert skipped["runtime_prerequisites"]["python"]["installed"] is None
    assert skipped["runtime_prerequisites"]["python"]["supported"] is None
    assert (
        skipped["runtime_prerequisites"]["python"]["probe"]["reason"]
        == "skill_not_installed"
    )
    assert skipped["runtime_prerequisites"]["playwright"]["status"] == "not_checked"
    assert (
        skipped["runtime_prerequisites"]["playwright"]["probe"]["reason"]
        == "skill_not_installed"
    )

    # Unsupported Python <3.9 skips playwright with python_unsupported
    with (
        mock.patch.object(inspector.shutil, "which", return_value="/fake/python3"),
        mock.patch.object(
            inspector,
            "json_probe",
            return_value={
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": {"version": "3.8.18", "major": 3, "minor": 8, "micro": 18},
            },
        ),
    ):
        old_py = inspect_global_tools._stack_diagram_runtime_prerequisites(
            inspector, Path("/"), 2.0
        )
    assert old_py["python"]["installed"] is True
    assert old_py["python"]["version"] == "3.8.18"
    assert old_py["python"]["supported"] is False
    assert old_py["playwright"]["status"] == "unverifiable"
    assert old_py["playwright"]["probe"]["reason"] == "python_unsupported"

    # Python >=3.9 with Playwright installed: available / playwright_only / unverifiable (=0) / not_installed
    py_ok = {
        "attempted": True,
        "ok": True,
        "exit_code": 0,
        "timed_out": False,
        "result": {"version": "3.12.4", "major": 3, "minor": 12, "micro": 4},
    }
    pw_yes = {
        "attempted": True,
        "ok": True,
        "exit_code": 0,
        "timed_out": False,
        "result": {"installed": True},
    }
    pw_no = {
        "attempted": True,
        "ok": True,
        "exit_code": 0,
        "timed_out": False,
        "result": {"installed": False},
    }

    cache_with_chromium = tmp_path / "pw-cache-ok"
    (cache_with_chromium / "chromium-1234").mkdir(parents=True)
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(cache_with_chromium))
    with (
        mock.patch.object(inspector.shutil, "which", return_value="/fake/python3"),
        mock.patch.object(inspector, "json_probe", side_effect=[py_ok, pw_yes]),
    ):
        avail = inspect_global_tools._stack_diagram_runtime_prerequisites(
            inspector, Path("/"), 2.0
        )
    assert avail["python"]["supported"] is True
    assert avail["playwright"]["installed"] is True
    assert avail["playwright"]["chromium_available"] is True
    assert avail["playwright"]["status"] == "available"

    empty_cache = tmp_path / "pw-cache-empty"
    empty_cache.mkdir()
    # Populate default cache under HOME to verify PLAYWRIGHT_BROWSERS_PATH override does not fall through
    (home / "Library/Caches/ms-playwright/chromium-9999").mkdir(parents=True)
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(empty_cache))
    with (
        mock.patch.object(inspector.shutil, "which", return_value="/fake/python3"),
        mock.patch.object(inspector, "json_probe", side_effect=[py_ok, pw_yes]),
    ):
        pw_only = inspect_global_tools._stack_diagram_runtime_prerequisites(
            inspector, Path("/"), 2.0
        )
    assert pw_only["playwright"]["installed"] is True
    assert pw_only["playwright"]["chromium_available"] is False
    assert pw_only["playwright"]["status"] == "playwright_only"

    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", "0")
    with (
        mock.patch.object(inspector.shutil, "which", return_value="/fake/python3"),
        mock.patch.object(inspector, "json_probe", side_effect=[py_ok, pw_yes]),
    ):
        unverif = inspect_global_tools._stack_diagram_runtime_prerequisites(
            inspector, Path("/"), 2.0
        )
    assert unverif["playwright"]["installed"] is True
    assert unverif["playwright"]["chromium_available"] is None
    assert unverif["playwright"]["status"] == "unverifiable"

    monkeypatch.delenv("PLAYWRIGHT_BROWSERS_PATH", raising=False)
    with (
        mock.patch.object(inspector.shutil, "which", return_value="/fake/python3"),
        mock.patch.object(inspector, "json_probe", side_effect=[py_ok, pw_no]),
    ):
        not_inst = inspect_global_tools._stack_diagram_runtime_prerequisites(
            inspector, Path("/"), 2.0
        )
    assert not_inst["playwright"]["installed"] is False
    assert not_inst["playwright"]["chromium_available"] is False
    assert not_inst["playwright"]["status"] == "not_installed"


def test_external_skill_size_diagnostics_frontmatter_and_thresholds(
    tmp_path: Path,
) -> None:
    # Absent SKILL.md
    absent_dir = tmp_path / "absent"
    absent_dir.mkdir()
    absent = inspect_global_tools.inspect_external_skill_size_diagnostics(absent_dir)
    assert absent["advisory_only"] is True
    assert absent["present"] is False
    assert absent["exceeds_24000_bytes"] is None
    assert absent["within_zcode_metadata_budget"] is None

    # Symlinked SKILL.md rejected safely
    real_file = tmp_path / "real.md"
    real_file.write_text("---\nname: x\ndescription: real\n---\n", encoding="utf-8")
    sym_dir = tmp_path / "sym"
    sym_dir.mkdir()
    (sym_dir / "SKILL.md").symlink_to(real_file)
    assert (
        inspect_global_tools.inspect_external_skill_size_diagnostics(sym_dir)["present"]
        is False
    )

    # Block scalar (|)
    block_dir = tmp_path / "block"
    block_dir.mkdir()
    (block_dir / "SKILL.md").write_text(
        "---\nname: test\ndescription: |\n  First block line.\n  Second block line.\nlicense: MIT\n---\nBody\n",
        encoding="utf-8",
    )
    block_diag = inspect_global_tools.inspect_external_skill_size_diagnostics(block_dir)
    assert block_diag["description_chars"] == len(
        "First block line. Second block line."
    )
    assert block_diag["approaching_24000_bytes"] is False
    assert block_diag["exceeds_24000_bytes"] is False
    assert block_diag["within_zcode_metadata_budget"] is True

    # Multi-line plain indented description
    plain_dir = tmp_path / "plain"
    plain_dir.mkdir()
    (plain_dir / "SKILL.md").write_text(
        "---\nname: test\ndescription: Plain line one\n  plain line two\nlicense: MIT\n---\nBody\n",
        encoding="utf-8",
    )
    plain_diag = inspect_global_tools.inspect_external_skill_size_diagnostics(plain_dir)
    assert plain_diag["description_chars"] == len("Plain line one plain line two")

    # Quoted scalar + approaching (>=18,000 B) vs exceeds (>24,000 B) + >20,000 char description
    quoted_dir = tmp_path / "quoted"
    quoted_dir.mkdir()
    (quoted_dir / "SKILL.md").write_text(
        '---\nname: test\ndescription: "Quoted description"\n---\n' + ("x" * 18_500),
        encoding="utf-8",
    )
    q_diag = inspect_global_tools.inspect_external_skill_size_diagnostics(quoted_dir)
    assert q_diag["description_chars"] == len("Quoted description")
    assert q_diag["approaching_24000_bytes"] is True
    assert q_diag["exceeds_24000_bytes"] is False
    assert q_diag["within_zcode_metadata_budget"] is True

    huge_dir = tmp_path / "huge"
    huge_dir.mkdir()
    (huge_dir / "SKILL.md").write_text(
        f"---\nname: test\ndescription: {'d' * 20_005}\n---\n" + ("y" * 25_000),
        encoding="utf-8",
    )
    huge_diag = inspect_global_tools.inspect_external_skill_size_diagnostics(huge_dir)
    assert huge_diag["approaching_24000_bytes"] is True
    assert huge_diag["exceeds_24000_bytes"] is True
    assert huge_diag["within_zcode_metadata_budget"] is False
    assert huge_diag["description_exceeds_1024_chars"] is True

    # Folded (>), strip (|-), indent indicator (|2), and multi-line quoted continuations
    for name, yaml_desc, expected_text in (
        ("folded", ">\n  Folded one.\n  Folded two.", "Folded one. Folded two."),
        ("strip", "|-\n  Strip one.\n  Strip two.", "Strip one. Strip two."),
        ("indent2", "|2\n  Indent one.\n  Indent two.", "Indent one. Indent two."),
        (
            "quoted_multi",
            '"Quoted line one\n  quoted line two"',
            "Quoted line one quoted line two",
        ),
    ):
        d = tmp_path / name
        d.mkdir()
        (d / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {yaml_desc}\n---\nBody\n",
            encoding="utf-8",
        )
        diag = inspect_global_tools.inspect_external_skill_size_diagnostics(d)
        assert diag["description_chars"] == len(expected_text)
        assert diag["description_exceeds_1024_chars"] is False

    # Exact 1024 vs 1025 description_exceeds_1024_chars boundary
    for length, expected_exceeds in ((1024, False), (1025, True)):
        bdir = tmp_path / f"desc_{length}"
        bdir.mkdir()
        (bdir / "SKILL.md").write_text(
            f"---\nname: b\ndescription: {'a' * length}\n---\nBody\n",
            encoding="utf-8",
        )
        bdiag = inspect_global_tools.inspect_external_skill_size_diagnostics(bdir)
        assert bdiag["description_chars"] == length
        assert bdiag["description_exceeds_1024_chars"] is expected_exceeds

    # Invalid UTF-8 bytes in body must not inflate body_bytes via replacement chars
    bad_utf8_dir = tmp_path / "bad_utf8"
    bad_utf8_dir.mkdir()
    front_bytes = b"---\nname: raw\ndescription: Raw bytes\n---\n"
    raw_body = b"abc\xff\xfe\xfd"
    (bad_utf8_dir / "SKILL.md").write_bytes(front_bytes + raw_body)
    utf8_diag = inspect_global_tools.inspect_external_skill_size_diagnostics(
        bad_utf8_dir
    )
    assert utf8_diag["total_bytes"] == len(front_bytes) + len(raw_body)
    assert utf8_diag["body_bytes"] == len(raw_body)
    assert utf8_diag["body_bytes"] <= utf8_diag["total_bytes"]


def test_unscoped_inspect_global_skips_stack_diagram_python_probe_end_to_end(
    tmp_path: Path, monkeypatch
) -> None:
    inspector = inspect_global_tools.load_inspector()
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setenv("PATH", str(tmp_path / "empty-bin"))
    (tmp_path / "empty-bin").mkdir()
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspector)

    real_which = inspector.shutil.which

    def forbid_python3(cmd: str, *args, **kwargs):
        if cmd == "python3":
            raise AssertionError("unscoped absent stack-diagram must not probe python3")
        return real_which(cmd, *args, **kwargs)

    with (
        mock.patch.object(inspector.shutil, "which", side_effect=forbid_python3),
        mock.patch.object(
            inspect_global_tools,
            "inspect_host_companions",
            return_value={"agy": []},
        ),
    ):
        payload = inspect_global_tools.inspect_global(str(tmp_path), 5.0, host="agy")
    sd = payload["tools"]["stack-diagram"]
    assert sd["status"] == "missing"
    assert sd["runtime_prerequisites"]["python"]["probe"]["reason"] == (
        "skill_not_installed"
    )
    assert sd["runtime_prerequisites"]["playwright"]["status"] == "not_checked"


def test_haeryong_service_status_and_pairing_edge_branches() -> None:
    inspector = inspect_global_tools.load_inspector()
    base_cli = {
        "installed": True,
        "validated_executable": "/fake/haeryong",
        "identity_stable": True,
        "arm64_macho": True,
        "version_supported": True,
        "reported_skill_version": "1.4.1",
        "reported_skill_sha256": "b" * 64,
    }

    # identity_stable=False -> executable_unsafe
    unsafe = inspect_global_tools._haeryong_service_status(
        inspector, {**base_cli, "identity_stable": False}, Path("/"), 2.0
    )
    assert unsafe["status"] == "executable_unsafe"
    assert unsafe["probe"]["reason"] == "executable_unsafe"

    # arm64_macho=False -> executable_unsafe without executing json_probe
    with mock.patch.object(inspector, "json_probe") as json_probe_mock:
        non_arm64 = inspect_global_tools._haeryong_service_status(
            inspector, {**base_cli, "arm64_macho": False}, Path("/"), 2.0
        )
    assert non_arm64["status"] == "executable_unsafe"
    assert non_arm64["probe"]["reason"] == "executable_unsafe"
    json_probe_mock.assert_not_called()

    # unsupported_version -> skipped
    unsup = inspect_global_tools._haeryong_service_status(
        inspector, {**base_cli, "version_supported": False}, Path("/"), 2.0
    )
    assert unsup["status"] == "unsupported_version"
    assert unsup["probe"]["reason"] == "unsupported_version"

    # running / stopped / observed
    for payload, expected_status, expected_running in (
        (
            {
                "data": {"installed": True, "running": True},
                "error": None,
                "request_id": "r1",
            },
            "running",
            True,
        ),
        (
            {
                "data": {"installed": True, "running": False},
                "error": None,
                "request_id": "r2",
            },
            "stopped",
            False,
        ),
        (
            {
                "data": {"installed": True, "running": "unknown"},
                "error": None,
                "request_id": "r3",
            },
            "observed",
            None,
        ),
    ):
        with mock.patch.object(
            inspector,
            "json_probe",
            return_value={
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": payload,
            },
        ):
            res = inspect_global_tools._haeryong_service_status(
                inspector, base_cli, Path("/"), 2.0
            )
        assert res["status"] == expected_status
        assert res["running"] is expected_running

    # Timeout and non-JSON (result=None) -> unavailable without invalid_envelope
    for probe_payload in (
        {
            "attempted": True,
            "ok": False,
            "exit_code": None,
            "timed_out": True,
            "result": None,
        },
        {
            "attempted": True,
            "ok": False,
            "exit_code": 1,
            "timed_out": False,
            "result": None,
        },
    ):
        with mock.patch.object(inspector, "json_probe", return_value=probe_payload):
            res = inspect_global_tools._haeryong_service_status(
                inspector, base_cli, Path("/"), 2.0
            )
        assert res["status"] == "unavailable"
        assert res.get("error_code") != "invalid_envelope"
        assert res["probe"].get("error_code") != "invalid_envelope"

    # Exit-0 malformed envelope, exit-0 non-JSON (invalid_json), and non-dict error -> invalid_response
    for probe_payload, expected_err in (
        (
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": {"unexpected": True},
            },
            "invalid_envelope",
        ),
        (
            {
                "attempted": True,
                "ok": False,
                "exit_code": 0,
                "timed_out": False,
                "error_code": "invalid_json",
                "result": None,
            },
            "invalid_json",
        ),
        (
            {
                "attempted": True,
                "ok": False,
                "exit_code": 1,
                "timed_out": False,
                "result": {"data": None, "error": "bad", "request_id": "r-bad"},
            },
            "haeryong_error",
        ),
    ):
        with mock.patch.object(inspector, "json_probe", return_value=probe_payload):
            malformed = inspect_global_tools._haeryong_service_status(
                inspector, base_cli, Path("/"), 2.0
            )
        assert malformed["status"] == "invalid_response"
        assert malformed["error_code"] == expected_err
        assert malformed["probe"]["ok"] is False

    # Valid Haeryong error envelope -> not_configured with preserved error_code
    with mock.patch.object(
        inspector,
        "json_probe",
        return_value={
            "attempted": True,
            "ok": False,
            "exit_code": 1,
            "timed_out": False,
            "result": {
                "data": None,
                "error": {"code": "PROFILE_NOT_FOUND", "message": "missing"},
                "request_id": "r-nf",
            },
        },
    ):
        not_conf = inspect_global_tools._haeryong_service_status(
            inspector, base_cli, Path("/"), 2.0
        )
    assert not_conf["status"] == "not_configured"
    assert not_conf["error_code"] == "PROFILE_NOT_FOUND"
    assert not_conf["probe"]["ok"] is False

    # _haeryong_skill_pairing skill_missing
    pairing = inspect_global_tools._haeryong_skill_pairing(
        base_cli,
        {
            "canonical_path": "/home/.agents/skills/use-haeryong",
            "status": "missing",
            "installations": [],
        },
    )
    assert pairing["status"] == "skill_missing"
    assert pairing["matches"] is None
    assert pairing["observed_skill_sha256"] is None


def test_global_codegraph_probe_absent_and_configured(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    agy_cfg = home / ".gemini/config/mcp_config.json"
    agy_cfg.parent.mkdir(parents=True)
    agy_cfg.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "codegraph": {
                        "command": "codegraph",
                        "args": ["serve", "--mcp", "--no-telemetry"],
                        "env": {"DO_NOT_TRACK": "1"},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    env = {"HOME": str(home), "PATH": str(tmp_path / "empty-bin")}
    with mock.patch.dict(os.environ, env, clear=False):
        payload = inspect_global_tools.inspect_global(
            str(repo), 5.0, components=("codegraph",), host="agy"
        )
    assert payload["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
    assert list(payload["tools"]) == ["codegraph"]
    cg = payload["tools"]["codegraph"]
    assert cg["cli"]["status"] == "not_installed"
    assert cg["global_mcp"]["status"] == "configured"
    assert cg["global_mcp"]["do_not_track_env"] is True
    assert cg["install_markers"] == {"status": "clean", "files": []}
    assert cg["status"] == "degraded"


@pytest.mark.parametrize(
    ("version", "supported"),
    [
        ("v0.2.9", False),
        ("v0.2.10", False),
        ("0.2.10", False),
        ("v0.2.11", True),
        ("0.2.11", True),
        ("v0.2.12", True),
        ("v0.2.99", True),
        ("v0.2.11-rc.1", False),
        ("v0.2.11+build.1", False),
        ("v0.2.011", False),
        ("v0.3.0", False),
        ("v1.0.0", False),
        ("v0.2." + "9" * 5000, True),
    ],
)
def test_sanho_global_version_floor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str, supported: bool
) -> None:
    home = tmp_path / "home"
    bin_dir = tmp_path / "bin"
    home.mkdir()
    bin_dir.mkdir()
    executable = bin_dir / "sanho"
    executable.write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        f"assert sys.argv[1:] == ['version', '--json']\n"
        f"print(json.dumps({{'name': 'sanho', 'version': {version!r}}}))\n",
        encoding="utf-8",
    )
    executable.chmod(0o700)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    payload = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("sanho",)
    )
    assert payload["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
    tool = payload["tools"]["sanho"]["cli"]
    assert tool["version"] == (None if version == "v0.2.011" else version)
    assert tool["version_supported"] is supported
    assert tool["status"] == ("installed" if supported else "degraded")


@pytest.mark.parametrize("host", ["agy", "claude", "codex", "zcode"])
def test_sanho_global_four_host_readiness_and_claude_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, host: str
) -> None:
    home = tmp_path / "home"
    bin_dir = tmp_path / "bin"
    claude_dir = home / ".claude"
    skill_dir = home / ".agents/skills/use-sanho"
    (skill_dir / "references").mkdir(parents=True)
    bin_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("---\nname: use-sanho\n---\n", encoding="utf-8")
    for rel in (
        "references/authoring.md",
        "references/inspection.md",
        "references/lifecycle.md",
        "references/recovery.md",
    ):
        (skill_dir / rel).write_text("# Ref\n", encoding="utf-8")
    if host == "claude":
        (claude_dir / "skills").mkdir(parents=True)
        (claude_dir / "skills/use-sanho").symlink_to(skill_dir)
    executable = bin_dir / "sanho"
    executable.write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        "assert sys.argv[1:] == ['version', '--json']\n"
        "print(json.dumps({'name': 'sanho', 'version': 'v0.2.11'}))\n",
        encoding="utf-8",
    )
    executable.chmod(0o700)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    payload = inspect_global_tools.inspect_global(
        str(tmp_path), 1.0, components=("sanho",), host=host
    )
    sanho = payload["tools"]["sanho"]
    assert sanho["cli"]["version_supported"] is True
    assert sanho["cli"]["status"] == "installed"
    assert sanho["paired_skill"]["status"] == "configured"
    if host == "claude":
        assert payload["host_skill_links"]["skills"]["use-sanho"]["state"] == "linked"
    else:
        assert payload["host_skill_links"] is None
