"""Unit tests for the fail-closed multi-host plugin manifest resolver."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL_MANIFEST = ROOT / "plugins/aquarium/tools/aquarium-status/plugin_manifest.py"
SHARED_MANIFEST = ROOT / "plugins/aquarium/shared/plugin_manifest.py"
HOST_PATHS = (
    ".antigravity-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".zcode-plugin/plugin.json",
)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_manifest(root: Path, relative: str, payload: object) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload), encoding="utf-8")
    return path


@pytest.mark.parametrize("relative", HOST_PATHS)
def test_single_present_manifest_succeeds_for_each_host(tmp_path: Path, relative: str):
    mod = _load("plugin_manifest_single", TOOL_MANIFEST)
    _write_manifest(tmp_path, relative, {"name": "aquarium", "version": "0.1.23"})
    resolved = mod.resolve_plugin_manifests(tmp_path)
    assert resolved.name == "aquarium"
    assert resolved.version == "0.1.23"
    assert list(resolved.manifests) == [relative]
    assert resolved.primary_path == tmp_path / relative


def test_all_four_matching_manifests_resolve_and_shared_wrapper_reexports(
    tmp_path: Path,
):
    tool_mod = _load("plugin_manifest_tool", TOOL_MANIFEST)
    shared_mod = _load("plugin_manifest_shared", SHARED_MANIFEST)
    for relative in HOST_PATHS:
        _write_manifest(tmp_path, relative, {"name": "aquarium", "version": "1.2.3"})
    resolved = shared_mod.resolve_plugin_manifests(tmp_path)
    assert resolved.name == "aquarium"
    assert resolved.version == "1.2.3"
    assert tuple(resolved.manifests) == HOST_PATHS
    assert shared_mod.HOST_MANIFEST_PATHS == tool_mod.HOST_MANIFEST_PATHS


def test_shared_wrapper_and_cli_work_in_isolated_python_mode(tmp_path: Path):
    for relative in HOST_PATHS:
        _write_manifest(tmp_path, relative, {"name": "aquarium", "version": "0.1.23"})
    probe = (
        "import importlib.util, json, sys; "
        f"spec = importlib.util.spec_from_file_location('pm', {str(SHARED_MANIFEST)!r}); "
        "mod = importlib.util.module_from_spec(spec); "
        "spec.loader.exec_module(mod); "
        f"res = mod.resolve_plugin_manifests({str(tmp_path)!r}); "
        "print(json.dumps({'name': res.name, 'version': res.version, 'count': len(res.manifests)}))"
    )
    isolated = subprocess.run(
        [sys.executable, "-B", "-I", "-c", probe],
        capture_output=True,
        text=True,
        check=False,
    )
    assert isolated.returncode == 0, isolated.stderr
    assert json.loads(isolated.stdout) == {
        "name": "aquarium",
        "version": "0.1.23",
        "count": 4,
    }

    cli_ok = subprocess.run(
        [sys.executable, "-B", "-I", str(TOOL_MANIFEST), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli_ok.returncode == 0, cli_ok.stderr
    assert json.loads(cli_ok.stdout)["version"] == "0.1.23"

    (tmp_path / ".zcode-plugin/plugin.json").write_text(
        json.dumps({"name": "aquarium", "version": "0.1.24"}), encoding="utf-8"
    )
    cli_bad = subprocess.run(
        [sys.executable, "-B", "-I", str(TOOL_MANIFEST), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli_bad.returncode != 0
    assert cli_bad.stdout == ""
    assert "disagree" in cli_bad.stderr


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_all",
        "name_mismatch",
        "version_mismatch",
        "empty_name",
        "whitespace_version",
        "non_string_version",
        "non_object_json",
        "invalid_json",
        "nan_json",
    ],
)
def test_resolve_plugin_manifests_fails_closed(tmp_path: Path, mutation: str):
    mod = _load("plugin_manifest_fail", TOOL_MANIFEST)
    if mutation != "missing_all":
        _write_manifest(
            tmp_path,
            ".codex-plugin/plugin.json",
            {"name": "aquarium", "version": "0.1.23"},
        )
    if mutation == "name_mismatch":
        _write_manifest(
            tmp_path,
            ".claude-plugin/plugin.json",
            {"name": "other", "version": "0.1.23"},
        )
    elif mutation == "version_mismatch":
        _write_manifest(
            tmp_path,
            ".antigravity-plugin/plugin.json",
            {"name": "aquarium", "version": "0.1.24"},
        )
    elif mutation == "empty_name":
        _write_manifest(
            tmp_path, ".zcode-plugin/plugin.json", {"name": "", "version": "0.1.23"}
        )
    elif mutation == "whitespace_version":
        _write_manifest(
            tmp_path,
            ".zcode-plugin/plugin.json",
            {"name": "aquarium", "version": "   "},
        )
    elif mutation == "non_string_version":
        _write_manifest(
            tmp_path, ".zcode-plugin/plugin.json", {"name": "aquarium", "version": 123}
        )
    elif mutation == "non_object_json":
        _write_manifest(tmp_path, ".zcode-plugin/plugin.json", "[]")
    elif mutation == "invalid_json":
        _write_manifest(tmp_path, ".zcode-plugin/plugin.json", "{broken")
    elif mutation == "nan_json":
        _write_manifest(
            tmp_path,
            ".zcode-plugin/plugin.json",
            '{"name":"aquarium","version":"0.1.23","extra":NaN}',
        )

    with pytest.raises(mod.ManifestError) as raised:
        mod.resolve_plugin_manifests(tmp_path)
    if mutation == "missing_all":
        assert raised.value.code == "missing_manifest"
    else:
        assert raised.value.code == "invalid_manifest"


@pytest.mark.parametrize(
    "kind",
    [
        "root_symlink",
        "parent_symlink",
        "broken_parent_symlink",
        "file_symlink",
        "broken_file_symlink",
    ],
)
def test_resolve_plugin_manifests_refuses_symlinks(tmp_path: Path, kind: str):
    mod = _load("plugin_manifest_symlink", TOOL_MANIFEST)
    plugin = tmp_path / "plugin"
    plugin.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    outside_file = outside / "plugin.json"
    outside_file.write_text(json.dumps({"name": "aquarium", "version": "0.1.23"}))

    if kind == "root_symlink":
        target = tmp_path / "plugin-link"
        target.symlink_to(plugin, target_is_directory=True)
        _write_manifest(
            plugin,
            ".codex-plugin/plugin.json",
            {"name": "aquarium", "version": "0.1.23"},
        )
        check_root = target
    else:
        check_root = plugin
        if kind == "parent_symlink":
            (plugin / ".codex-plugin").symlink_to(outside, target_is_directory=True)
        elif kind == "broken_parent_symlink":
            (plugin / ".codex-plugin").symlink_to(tmp_path / "missing-dir")
        elif kind == "file_symlink":
            (plugin / ".codex-plugin").mkdir()
            (plugin / ".codex-plugin/plugin.json").symlink_to(outside_file)
        else:
            (plugin / ".codex-plugin").mkdir()
            (plugin / ".codex-plugin/plugin.json").symlink_to(tmp_path / "missing.json")

    with pytest.raises(mod.ManifestError):
        mod.resolve_plugin_manifests(check_root)


def test_resolve_committed_manifests_checks_git_blobs_and_rejects_symlinks(
    tmp_path: Path,
):
    mod = _load("plugin_manifest_git", TOOL_MANIFEST)
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.name", "Fixture"],
        ["config", "user.email", "fixture@example.invalid"],
    ):
        subprocess.run(["git", "-C", str(repo), *args], check=True)

    plugin_dir = repo / "plugins/aquarium"
    for relative in HOST_PATHS[:2]:
        _write_manifest(plugin_dir, relative, {"name": "aquarium", "version": "0.2.0"})
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "initial"], check=True)

    resolved = mod.resolve_committed_manifests(repo)
    assert resolved.name == "aquarium"
    assert resolved.version == "0.2.0"
    assert tuple(resolved.manifests) == HOST_PATHS[:2]

    # Committed version mismatch fails closed.
    _write_manifest(plugin_dir, HOST_PATHS[2], {"name": "aquarium", "version": "0.2.1"})
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "mismatch"], check=True)
    with pytest.raises(mod.ManifestError, match="disagree"):
        mod.resolve_committed_manifests(repo)

    # Committed symlink manifest fails closed.
    (plugin_dir / HOST_PATHS[2]).unlink()
    (plugin_dir / HOST_PATHS[2]).symlink_to("../.antigravity-plugin/plugin.json")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "symlink"], check=True)
    with pytest.raises(mod.ManifestError, match="regular Git blob"):
        mod.resolve_committed_manifests(repo)
