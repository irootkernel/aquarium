from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest import mock

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "plugins/aquarium/skills/dev-setup/scripts"
spec = importlib.util.spec_from_file_location(
    "toolchain_test_inspector", SCRIPTS / "inspect_tools.py"
)
inspector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inspector)


def inspect(root, versions=None):
    versions = versions or {}

    def command(argv, cwd, timeout, environment_overrides=None):
        assert cwd == Path("/")
        assert all(value not in argv for value in ("install", "exec", "trust", "ls"))
        if argv[0] == "/tools/mise":
            assert environment_overrides == {
                "MISE_AUTO_INSTALL": "0",
                "MISE_EXEC_AUTO_INSTALL": "0",
            }
        else:
            assert environment_overrides == {
                "GOTOOLCHAIN": "local",
                "RUSTUP_AUTO_INSTALL": "0",
                "MISE_AUTO_INSTALL": "0",
                "MISE_EXEC_AUTO_INSTALL": "0",
            }
        return {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "stdout": versions.get(Path(argv[0]).name, ""),
            "stderr": "",
        }

    with (
        mock.patch.object(
            inspector.shutil,
            "which",
            side_effect=lambda name: "/tools/" + name if name in versions else None,
        ),
        mock.patch.object(inspector, "run_command", side_effect=command),
    ):
        return inspector.inspect_project_toolchains(root, 1)


def test_pins_templates_multiple_versions_and_path_are_separate(tmp_path):
    source = '[tools]\npython = ["3.12.8", "3.13.1"]\nnode = "{{ exec(command=\'PRIVATE\') }}"\n'
    (tmp_path / "mise.toml").write_text(source)
    result = inspect(
        tmp_path, {"mise": "2026.11.7 macos-arm64", "python3": "Python 3.12.8"}
    )
    assert result["declarations"][0]["versions"] == ["3.12.8", "3.13.1"]
    assert result["declarations"][0]["multiple"] is True
    assert result["declarations"][1]["state"] == "unresolved"
    assert "PRIVATE" not in str(result)
    assert result["selection_verified"] is False
    assert result["path_observations"][2]["declaration_comparison"] == "matches-one-pin"
    assert (tmp_path / "mise.toml").read_text() == source


def test_missing_mise_and_differing_project_versions(tmp_path):
    for index, pin in enumerate(("3.12.8", "3.13.1")):
        project = tmp_path / str(index)
        project.mkdir()
        (project / "mise.toml").write_text(f'[tools]\npython = "{pin}"\n')
        result = inspect(project, {"python3": "Python 3.11.9"})
        assert result["declarations"][0]["versions"] == [pin]
        assert result["global_prerequisite"] == "aquarium:dev-setup-global mise"
        assert (
            result["path_observations"][2]["declaration_comparison"]
            == "differs-from-pins"
        )


def test_native_minimums_remain_separate_from_pins(tmp_path):
    (tmp_path / "mise.toml").write_text(
        '[tools]\ngo="1.27.2"\nrust="1.97.1"\npython="3.14.0"\n'
    )
    (tmp_path / "go.mod").write_text("module fixture\ngo 1.26\ntoolchain go1.27.1\n")
    (tmp_path / "Cargo.toml").write_text('[package]\nrust-version="1.90"\n')
    (tmp_path / "pyproject.toml").write_text('[project]\nrequires-python=">=3.11"\n')
    result = inspect(tmp_path)
    assert [(r["role"], r["version"]) for r in result["native_declarations"]] == [
        ("minimum", "1.26"),
        ("preferred-toolchain", "1.27.1"),
        ("msrv", "1.90"),
        ("support-range", ">=3.11"),
    ]


def test_unreadable_and_symlinked_authorities_are_not_read(tmp_path):
    private = tmp_path / "private"
    private.write_text('[tools]\npython="3.12.8"\n')
    (tmp_path / "mise.toml").symlink_to(private)
    (tmp_path / ".mise.toml").write_text("malformed = [")
    result = inspect(tmp_path)
    states = {row["path"]: row["state"] for row in result["configurations"]}
    assert states["mise.toml"] == "unsafe"
    assert states[".mise.toml"] == "unreadable"
    assert result["declarations"] == []


@pytest.mark.parametrize("value", ['{ version="3.12.8" }', "[]", '"latest"', "42"])
def test_declaration_shapes_are_conservative(tmp_path, value):
    (tmp_path / "mise.toml").write_text("[tools]\npython=" + value)
    row = inspect(tmp_path)["declarations"][0]
    assert row["state"] == ("exact" if value.startswith("{") else "unresolved")


@pytest.mark.parametrize(
    "relative",
    [
        ".config/mise.toml",
        ".config/mise/config.toml",
        ".mise/config.toml",
        ".config/mise/conf.d/local.toml",
        "mise.production.toml",
        ".mise.testing.toml",
    ],
)
def test_existing_mise_layouts_require_reconciliation(tmp_path, relative):
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    source = '[tools]\n"core:python"="3.12.8"\nnodejs="22.1.0"\ngolang="1.27.1"\n'
    path.write_text(source)
    result = inspect(tmp_path)
    assert result["local_action"] == "reconcile-existing"
    assert {row["tool"] for row in result["declarations"]} == {"python", "node", "go"}
    assert path.read_text() == source


@pytest.mark.parametrize(
    ("relative", "source", "tool", "pin"),
    [
        (".python-version", "3.14.0rc1\n", "python", "3.14.0rc1"),
        (".nvmrc", "v22.1.0\n", "node", "v22.1.0"),
        (".node-version", "22.1.0\n", "node", "22.1.0"),
        ("rust-toolchain", "1.97.1\n", "rust", "1.97.1"),
        ("rust-toolchain.toml", '[toolchain]\nchannel="1.97.1"\n', "rust", "1.97.1"),
        ("package.json", '{"packageManager":"bun@1.3.14"}', "bun", "1.3.14"),
        (".tool-versions", "python 3.12.8 # selected\n", "python", "3.12.8"),
    ],
)
def test_native_selection_is_preserved_before_new_adoption(
    tmp_path, relative, source, tool, pin
):
    path = tmp_path / relative
    path.write_text(source)
    result = inspect(tmp_path)
    assert result["local_action"] == "reconcile-existing"
    assert any(
        row["tool"] == tool
        and row["version"] == pin
        and row["role"] == "native-selection"
        for row in result["native_declarations"]
    )
    assert path.read_text() == source


def test_native_support_errors_do_not_become_mise_configuration(tmp_path):
    outside = tmp_path / "outside"
    outside.write_text("PRIVATE")
    (tmp_path / "pyproject.toml").symlink_to(outside)
    (tmp_path / "go.mod").symlink_to(outside)
    result = inspect(tmp_path)
    assert result["local_action"] == "propose-mise.toml"
    assert {
        row["path"] for row in result["native_inputs"] if row["state"] == "unsafe"
    } == {"pyproject.toml", "go.mod"}
    assert not any(row["state"] != "missing" for row in result["configurations"])


def test_workspace_msrv_comments_and_prereleases(tmp_path):
    (tmp_path / "Cargo.toml").write_text('[workspace.package]\nrust-version="1.90"\n')
    (tmp_path / "go.mod").write_text(
        "module fixture\ngo 1.27 // minimum\ntoolchain go1.27.1 // selected\n"
    )
    (tmp_path / "mise.toml").write_text('[tools]\npython="3.14.0rc1"\n')
    result = inspect(
        tmp_path, {"python3": "Python 3.14.0rc1", "mise": "2026.11.7-rc1 macos-arm64"}
    )
    assert {row["version"] for row in result["native_declarations"]} == {
        "1.90",
        "1.27",
        "1.27.1",
    }
    assert result["path_observations"][2]["version"] == "3.14.0rc1"
    assert result["path_observations"][2]["declaration_comparison"] == "matches-one-pin"
    assert result["mise"]["version"] == "2026.11.7-rc1"
    assert result["global_prerequisite"] is None
    assert result["mise"]["native_capabilities_verified"] is False


@pytest.mark.parametrize("kind", ["absolute", "relative", "symlink"])
def test_repository_executable_and_relative_path_never_run(tmp_path, monkeypatch, kind):
    project = tmp_path / "project"
    project.mkdir()
    binary = project / "bin/python3"
    binary.parent.mkdir()
    marker = tmp_path / "executed"
    binary.write_text(f'#!/bin/sh\ntouch "{marker}"\n')
    binary.chmod(0o755)
    selected = str(binary)
    if kind == "relative":
        monkeypatch.chdir(project)
        selected = "bin/python3"
    elif kind == "symlink":
        link = tmp_path / "python3"
        link.symlink_to(binary)
        selected = str(link)
    with mock.patch.object(
        inspector.shutil,
        "which",
        side_effect=lambda name: selected if name == "python3" else None,
    ):
        result = inspector.inspect_project_toolchains(project, 1)
    assert result["path_observations"][2]["state"].startswith("unsafe-")
    assert not marker.exists()


def test_mise_repository_executable_is_not_probed(tmp_path):
    binary = tmp_path / "mise"
    binary.write_text("#!/bin/sh\nexit 1\n")
    binary.chmod(0o755)
    with (
        mock.patch.object(inspector.shutil, "which", return_value=str(binary)),
        mock.patch.object(inspector, "run_command") as run,
    ):
        result = inspector.inspect_project_toolchains(tmp_path, 1)
    run.assert_not_called()
    assert result["mise"]["status"] == "unverifiable"
    assert result["mise"]["selection_state"] == "unsafe-repository-executable"
    assert result["global_prerequisite"] is None


def test_probe_failures_keep_normalized_metadata(tmp_path):
    with (
        mock.patch.object(
            inspector.shutil,
            "which",
            side_effect=lambda name: "/tools/mise" if name == "mise" else None,
        ),
        mock.patch.object(
            inspector,
            "run_command",
            return_value={
                "attempted": True,
                "ok": False,
                "exit_code": None,
                "timed_out": False,
                "error_code": "execution_failed",
                "error_type": "PermissionError",
                "reason": "unavailable",
                "stdout": "PRIVATE",
            },
        ),
    ):
        result = inspector.inspect_project_toolchains(tmp_path, 1)
    assert result["mise"]["probes"]["version"]["error_code"] == "execution_failed"
    assert result["mise"]["probes"]["version"]["reason"] == "unavailable"
    assert result["global_prerequisite"] == "aquarium:dev-setup-global mise"
    assert "PRIVATE" not in str(result)


def test_parse_and_access_errors_are_localized(tmp_path):
    (tmp_path / "mise.toml").write_text('[tools]\npython="3.12.8"\n')
    module = inspector.project_toolchain_inspector()
    with (
        mock.patch.object(module.tomllib, "loads", side_effect=RecursionError),
        mock.patch.object(module.shutil, "which", return_value=None),
    ):
        result = module.inspect_project(
            tmp_path,
            inspector.safe_managed_file_state,
            inspector.run_command,
            inspector.base_tool,
            1,
        )
    assert any(
        row["path"] == "mise.toml" and row["state"] == "unreadable"
        for row in result["configurations"]
    )
    with mock.patch.object(Path, "is_symlink", side_effect=PermissionError):
        assert module.read_config(
            tmp_path, "mise.toml", inspector.safe_managed_file_state
        ) == (None, "unreadable")
        _, states = module.config_paths(tmp_path)
    assert states and all(row["state"] == "unreadable" for row in states)


def test_symlinked_config_parent_is_preserved_without_reading(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "mise.toml").write_text('[tools]\npython="3.12.8"\n')
    (tmp_path / ".config").symlink_to(outside, target_is_directory=True)
    result = inspect(tmp_path)
    assert result["declarations"] == []
    assert result["local_action"] == "reconcile-existing"


def test_project_toolchain_probes_require_explicit_selection(tmp_path):
    with (
        mock.patch.object(inspector, "resolve_repository", return_value=tmp_path),
        mock.patch.object(inspector, "repository_inventory", return_value={}),
        mock.patch.object(inspector, "inspect_sanho", return_value={}),
        mock.patch.object(inspector, "inspect_mulgae", return_value={}),
        mock.patch.object(inspector, "inspect_gaori", return_value={}),
        mock.patch.object(inspector, "inspect_sorage", return_value={}),
        mock.patch.object(
            inspector, "inspect_project_toolchains", return_value={"selected": True}
        ) as selected,
    ):
        assert "project_toolchains" not in inspector.inspect(str(tmp_path), 1)
        selected.assert_not_called()
        assert inspector.inspect(str(tmp_path), 1, include_project_toolchains=True)[
            "project_toolchains"
        ] == {"selected": True}
        selected.assert_called_once_with(tmp_path, 1)


@pytest.mark.parametrize("name", ["mise.lock", ".tool-versions"])
def test_lock_and_legacy_selection_safety_states(tmp_path, name):
    path = tmp_path / name
    path.write_text("unresolved legacy selection\n")
    result = inspect(tmp_path)
    assert result["local_action"] == "reconcile-existing"
    path.unlink()
    path.symlink_to(tmp_path / "absent")
    result = inspect(tmp_path)
    assert result["local_action"] == "reconcile-existing"
    assert any(
        row["path"] == name and row["state"] == "unsafe"
        for row in result["configurations"] + result["native_inputs"]
    )


@pytest.mark.parametrize(
    "relative",
    [
        ".config/mise/conf.d/.env.production.toml",
        "mise/conf.d/.env.toml",
    ],
)
def test_discovered_env_fragments_are_excluded_without_reading(tmp_path, relative):
    path = tmp_path / relative
    path.parent.mkdir(parents=True)
    path.write_text('[tools]\npython="3.12.8"\n')
    read_text = Path.read_text

    def protected_read(candidate, *args, **kwargs):
        assert candidate != path, "environment fragment must never be opened"
        return read_text(candidate, *args, **kwargs)

    with mock.patch.object(Path, "read_text", protected_read):
        result = inspect(tmp_path)
    assert result["local_action"] == "reconcile-existing"
    assert result["declarations"] == []
    assert any(
        row["path"] == relative and row["state"] == "excluded-sensitive"
        for row in result["configurations"]
    )


def test_env_named_ancestor_blocks_fragment_read(tmp_path):
    relative = ".env.private/fragment.toml"
    path = tmp_path / relative
    path.parent.mkdir()
    path.write_text('[tools]\npython="3.12.8"\n')
    module = inspector.project_toolchain_inspector()
    with mock.patch.object(
        Path, "read_text", side_effect=AssertionError("forbidden read")
    ):
        assert module.read_config(
            tmp_path, relative, inspector.safe_managed_file_state
        ) == (
            None,
            "excluded-sensitive",
        )


@pytest.mark.parametrize("command", ["mise", "python3"])
@pytest.mark.parametrize("alias_kind", ["parent", "case", "path-directory"])
@pytest.mark.parametrize("repository_selected", [True, False])
def test_physical_executable_owner_is_checked_before_version_probe(
    tmp_path, command, alias_kind, repository_selected
):
    physical = tmp_path.resolve()
    project = physical / "MiXeDProject"
    project.mkdir()
    outside = physical / "OuTsIdE"
    outside.mkdir()
    binary = outside / command
    binary.write_text("Non-executed fixture; all version probes are mocked.\n")
    (project / command).symlink_to(binary)
    owner = project if repository_selected else outside
    if alias_kind == "path-directory":
        if repository_selected:
            owner = project / "bin"
            owner.mkdir()
            (owner / command).symlink_to(binary)
        alias = physical / "path-directory"
        alias.symlink_to(owner, target_is_directory=True)
        selected = alias / command
        if repository_selected:
            assert not selected.is_relative_to(project)
            assert not selected.resolve().is_relative_to(project)
            assert not selected.parent.samefile(project)
            assert selected.parent.resolve().is_relative_to(project)
    elif alias_kind == "parent":
        alias = physical / "alias"
        alias.symlink_to(physical, target_is_directory=True)
        selected = alias / owner.name / command
    else:
        alternate = owner.with_name(owner.name.lower())
        if not alternate.exists():
            alternate.symlink_to(owner, target_is_directory=True)
        selected = alternate / command
    version = "2026.11.7 macos-arm64" if command == "mise" else "Python 3.14.0"
    with (
        mock.patch.object(
            inspector.shutil,
            "which",
            side_effect=lambda name: str(selected) if name == command else None,
        ),
        mock.patch.object(
            inspector,
            "run_command",
            return_value={
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "stdout": version,
                "stderr": "",
            },
        ) as run,
    ):
        result = inspector.inspect_project_toolchains(project, 1)
    if repository_selected:
        run.assert_not_called()
        state = (
            result["mise"]["selection_state"]
            if command == "mise"
            else next(
                row["state"]
                for row in result["path_observations"]
                if row["tool"] == "python"
            )
        )
        assert state == "unsafe-repository-executable"
    else:
        run.assert_called_once()
        argv, cwd, timeout = run.call_args.args
        assert Path(argv[0]).is_absolute()
        assert Path(argv[0]).samefile(binary)
        assert argv[1:] == ["--version"]
        assert cwd == Path("/")
        assert timeout == 1
        controls = run.call_args.kwargs["environment_overrides"]
        assert controls["MISE_AUTO_INSTALL"] == "0"
        assert controls["MISE_EXEC_AUTO_INSTALL"] == "0"
        if command == "python3":
            assert controls["GOTOOLCHAIN"] == "local"
            assert controls["RUSTUP_AUTO_INSTALL"] == "0"


def test_physical_membership_lookup_error_fails_closed_in_public_diagnosis(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    binary = outside / "mise"
    binary.write_text("Non-executed version fixture.\n")
    with (
        mock.patch.object(
            inspector.shutil,
            "which",
            side_effect=lambda name: str(binary) if name == "mise" else None,
        ),
        mock.patch.object(
            Path, "samefile", side_effect=OSError("synthetic lookup failure")
        ),
        mock.patch.object(inspector, "run_command") as run,
    ):
        result = inspector.inspect_project_toolchains(project, 1)
    run.assert_not_called()
    assert result["mise"]["status"] == "unverifiable"
    assert result["mise"]["selection_state"] == "unverifiable-executable"
    assert result["global_prerequisite"] is None


@pytest.mark.parametrize("command", ["mise", "go", "rustc", "python3", "bun", "node"])
@pytest.mark.parametrize("directory_alias", [False, True])
def test_external_multicall_selection_retains_dispatch_name(
    tmp_path, command, directory_alias
):
    project = tmp_path / "project"
    project.mkdir()
    (project / "mise.toml").write_text(
        '[tools]\ngo="1.27.2"\nrust="1.97.1"\npython="3.14.0"\n'
        'bun="1.3.14"\nnode="22.1.0"\n'
    )
    outside = tmp_path / "outside"
    outside.mkdir()
    multicall = outside / "multicall"
    multicall.write_text(
        '#!/bin/sh\ncase "${0##*/}" in\n'
        'mise) echo "2026.11.7 macos-arm64";;\n'
        'go) echo "go version go1.27.2 fixture";;\n'
        'rustc) echo "rustc 1.97.1 (fixture)";;\n'
        'python3) echo "Python 3.14.0";;\n'
        'bun) echo "1.3.14";;\n'
        'node) echo "v22.1.0";;\n'
        "*) exit 127;;\nesac\n"
    )
    multicall.chmod(0o755)
    selected = outside / command
    selected.symlink_to(multicall)
    if directory_alias:
        alias = tmp_path / "alias"
        alias.symlink_to(outside, target_is_directory=True)
        selected = alias / command
    real_command = inspector.run_command

    def command_with_controls(argv, cwd, timeout, environment_overrides=None):
        assert argv[0] == str(outside / command)
        assert cwd == Path("/")
        assert environment_overrides["MISE_AUTO_INSTALL"] == "0"
        assert environment_overrides["MISE_EXEC_AUTO_INSTALL"] == "0"
        if command != "mise":
            assert environment_overrides["GOTOOLCHAIN"] == "local"
            assert environment_overrides["RUSTUP_AUTO_INSTALL"] == "0"
        return real_command(
            argv, cwd, timeout, environment_overrides=environment_overrides
        )

    with (
        mock.patch.object(
            inspector.shutil,
            "which",
            side_effect=lambda name: str(selected) if name == command else None,
        ),
        mock.patch.object(inspector, "run_command", side_effect=command_with_controls),
    ):
        result = inspector.inspect_project_toolchains(project, 1)
    if command == "mise":
        assert result["mise"]["status"] == "installed"
        assert result["mise"]["version"] == "2026.11.7"
        assert result["global_prerequisite"] is None
    else:
        tool = {"rustc": "rust", "python3": "python"}.get(command, command)
        row = next(row for row in result["path_observations"] if row["tool"] == tool)
        assert row["state"] == "observed"
        assert row["declaration_comparison"] == "matches-one-pin"


@pytest.mark.parametrize("selected_kind", ["relative", "repository", "target"])
def test_refused_mise_selection_requires_path_reconciliation(tmp_path, selected_kind):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    binary = project / "mise"
    binary.write_text("Non-executed refusal fixture.\n")
    if selected_kind == "relative":
        selected = "bin/mise"
    elif selected_kind == "repository":
        selected = str(binary)
    else:
        link = outside / "mise"
        link.symlink_to(binary)
        selected = str(link)
    with (
        mock.patch.object(
            inspector.shutil,
            "which",
            side_effect=lambda name: selected if name == "mise" else None,
        ),
        mock.patch.object(inspector, "run_command") as run,
    ):
        result = inspector.inspect_project_toolchains(project, 1)
    run.assert_not_called()
    assert result["mise"]["installed"] is True
    assert result["mise"]["status"] == "unverifiable"
    assert result["global_prerequisite"] is None
