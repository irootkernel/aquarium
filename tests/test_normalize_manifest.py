from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import textwrap
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/aquarium/skills/dev-setup-bundle/scripts/normalize_manifest.py"

BASE_V2_MANIFEST = textwrap.dedent("""
    schema: aquarium.dev-setup-bundle/v2
    defaults:
      tools: [mulgae, sorage]
      global_mcp: []
      agents_guidance: skip
    targets:
      - path: repository-a
""").lstrip()


@dataclass
class ManifestWorkspace:
    base: Path
    repository_a: Path
    repository_b: Path

    def write_manifest(self, name: str, body: str) -> Path:
        path = self.base / name
        path.write_text(textwrap.dedent(body).lstrip(), encoding="utf-8")
        return path

    def run_script(
        self,
        manifest: Path | None = None,
        *,
        environment: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        arguments = [sys.executable, str(SCRIPT)]
        if manifest is not None:
            arguments.extend(["--manifest", str(manifest)])
        return subprocess.run(
            arguments,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
        )


def create_repository(base: Path, name: str) -> Path:
    repository = base / name
    subprocess.run(
        ["git", "init", "--quiet", str(repository)],
        check=True,
        capture_output=True,
        text=True,
    )
    return repository


def load_normalizer() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location("normalize_manifest", SCRIPT)
    assert spec is not None and spec.loader is not None, (
        "could not load normalize_manifest.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def assert_error(result: subprocess.CompletedProcess[str], code: str) -> dict[str, Any]:
    assert result.returncode == 2
    assert result.stdout == ""
    payload = json.loads(result.stderr)
    assert payload["schema_version"] == "aquarium-dev-setup-bundle-error.v2"
    assert payload["error"]["code"] == code
    return payload


@pytest.fixture
def workspace(tmp_path: Path) -> ManifestWorkspace:
    repository_a = create_repository(tmp_path, "repository-a")
    repository_b = create_repository(tmp_path, "repository-b")
    (repository_a / "nested").mkdir()
    return ManifestWorkspace(
        base=tmp_path,
        repository_a=repository_a,
        repository_b=repository_b,
    )


def test_sorage_mcp_global_union_and_local_override(
    workspace: ManifestWorkspace,
) -> None:
    manifest = workspace.write_manifest(
        "sorage.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [sorage]
          global_mcp: [sorage]
          agents_guidance: skip
        targets:
          - path: repository-a
          - path: repository-b
            local_mcp: [sorage]
        """,
    )
    result = workspace.run_script(manifest)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["required_global_mcp"] == ["sorage"]
    assert plan["targets"][0]["global_mcp"] == ["sorage"]
    assert plan["targets"][1]["global_mcp"] == []
    assert plan["targets"][1]["local_mcp"] == ["sorage"]


def test_normalizes_ready_and_invalid_targets(workspace: ManifestWorkspace) -> None:
    manifest = workspace.write_manifest(
        "bundle.yaml",
        f"""
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [dolgorae, mulgae, gaori, sorage, podway, haepari, ouroboros, lora, deslop, humanizer, im-not-ai]
          global_mcp: [mulgae, gaori]
          agents_guidance: skip
        targets:
          - path: repository-a
            include: [sanho]
            exclude: [ouroboros]
            local_mcp: [mulgae]
            agents_guidance: propose
          - path: {workspace.repository_b}
          - path: missing-repository
        """,
    )

    result = workspace.run_script(manifest)

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    plan = json.loads(result.stdout)
    assert plan["schema_version"] == "aquarium-dev-setup-bundle-plan.v2"
    assert plan["manifest"]["path"] == str(manifest.resolve())
    assert (
        plan["manifest"]["sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()
    )
    assert [target["status"] for target in plan["targets"]] == [
        "ready",
        "ready",
        "invalid",
    ]
    first = plan["targets"][0]
    assert first["repository"] == str(workspace.repository_a.resolve())
    assert "sanho" in first["tools"]
    assert "dolgorae" in first["tools"]
    assert "ouroboros" not in first["tools"]
    assert first["local_mcp"] == ["mulgae"]
    assert first["global_mcp"] == ["gaori"]
    assert plan["required_global_mcp"] == ["mulgae", "gaori"]
    assert first["agents_guidance"] == "propose"
    assert plan["targets"][2]["reason_codes"] == ["target_not_found"]
    assert plan["shared_tools"] == [
        "sanho",
        "dolgorae",
        "mulgae",
        "gaori",
        "sorage",
        "podway",
        "haepari",
        "ouroboros",
        "lora",
        "deslop",
        "humanizer",
        "im-not-ai",
    ]


def test_v2_scopes_and_target_intent(workspace: ManifestWorkspace) -> None:
    manifest = workspace.write_manifest(
        "scopes.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae, gaori, sorage]
          global_mcp: [mulgae, gaori]
          mulgae_artist: false
          agents_guidance: skip
        targets:
          - path: repository-a
            local_mcp: [mulgae]
            sorage_project_slug: project-a
            mulgae_artist: true
          - path: repository-b
            local_mcp: [mulgae, gaori]
            sorage_project_slug: 웹-앱
        """,
    )
    plan = json.loads(workspace.run_script(manifest).stdout)
    assert plan["required_global_mcp"] == ["gaori"]
    assert plan["targets"][0]["global_mcp"] == ["gaori"]
    assert plan["targets"][0]["local_mcp"] == ["mulgae"]
    assert plan["targets"][0]["mulgae_artist"] is True
    assert plan["targets"][1]["global_mcp"] == []
    assert plan["targets"][1]["local_mcp"] == ["mulgae", "gaori"]
    assert plan["targets"][1]["mulgae_artist"] is False
    assert plan["targets"][1]["sorage_project_slug"] == "웹-앱"


def test_local_only_and_unselected_defaults_need_no_global_registration(
    workspace: ManifestWorkspace,
) -> None:
    manifest = workspace.write_manifest(
        "local-only.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae]
          global_mcp: [mulgae, gaori]
          agents_guidance: skip
        targets:
          - path: repository-a
            local_mcp: [mulgae]
          - path: missing-repository
        """,
    )
    plan = json.loads(workspace.run_script(manifest).stdout)
    assert plan["required_global_mcp"] == []
    assert plan["targets"][0]["global_mcp"] == []
    assert plan["targets"][0]["local_mcp"] == ["mulgae"]
    assert plan["targets"][1]["status"] == "invalid"
    assert plan["targets"][1]["global_mcp"] == ["mulgae"]


@pytest.mark.parametrize(
    ("name", "line", "code"),
    [
        ("v1", "schema: aquarium.dev-setup-bundle/v1", "unsupported_schema"),
        ("old-default", "  project_mcp: []", "unknown_key"),
        ("old-target", "    project_mcp_include: [mulgae]", "unknown_key"),
        ("invalid-slug", "    sorage_project_slug: Bad Slug", "invalid_sorage_slug"),
        ("null-slug", "    sorage_project_slug: null", "invalid_sorage_slug"),
        ("non-list", "    local_mcp: mulgae", "invalid_type"),
        ("duplicate", "    local_mcp: [mulgae, mulgae]", "duplicate_value"),
        ("unknown-mcp", "    local_mcp: [unknown]", "unsupported_value"),
        ("haepari-mcp", "    local_mcp: [haepari]", "unsupported_value"),
        ("haeryong-mcp", "    local_mcp: [haeryong]", "unsupported_value"),
        (
            "stack-diagram-mcp",
            "    local_mcp: [stack-diagram]",
            "unsupported_value",
        ),
        ("non-bool", "    mulgae_artist: yes-ish", "invalid_type"),
        ("old-mcp-map", "    mcp: {mulgae: local}", "unknown_key"),
    ],
)
def test_rejects_v1_scope_and_invalid_target_intent(
    workspace: ManifestWorkspace, name: str, line: str, code: str
) -> None:
    if name == "v1":
        body = BASE_V2_MANIFEST.replace("schema: aquarium.dev-setup-bundle/v2", line)
    elif name == "old-default":
        body = BASE_V2_MANIFEST.replace("  global_mcp: []", "  global_mcp: []\n" + line)
    else:
        body = BASE_V2_MANIFEST + line + "\n"
    assert_error(
        workspace.run_script(workspace.write_manifest(f"{name}.yaml", body)), code
    )


@pytest.mark.parametrize(
    ("filename", "tools_replacement", "target_line", "expected_code"),
    [
        (
            "slug-without-tool.yaml",
            "[mulgae]",
            "    sorage_project_slug: project-a\n",
            "invalid_sorage_selection",
        ),
        (
            "artist-without-tool.yaml",
            "[sorage]",
            "    mulgae_artist: true\n",
            "invalid_artist_selection",
        ),
    ],
)
def test_rejects_target_intent_without_matching_tool(
    workspace: ManifestWorkspace,
    filename: str,
    tools_replacement: str,
    target_line: str,
    expected_code: str,
) -> None:
    body = BASE_V2_MANIFEST.replace("[mulgae, sorage]", tools_replacement) + target_line
    assert_error(
        workspace.run_script(workspace.write_manifest(filename, body)),
        expected_code,
    )


def test_writing_skills_keep_installation_and_guidance_selection_separate(
    workspace: ManifestWorkspace,
) -> None:
    manifest = workspace.write_manifest(
        "writing-skills.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [humanizer, im-not-ai]
          global_mcp: []
          agents_guidance: propose
        targets:
          - path: repository-a
            exclude: [im-not-ai]
          - path: repository-b
            agents_guidance: skip
        """,
    )

    result = workspace.run_script(manifest)

    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["targets"][0]["tools"] == ["humanizer"]
    assert plan["targets"][0]["agents_guidance"] == "propose"
    assert plan["targets"][1]["tools"] == ["humanizer", "im-not-ai"]
    assert plan["targets"][1]["agents_guidance"] == "skip"
    assert plan["shared_tools"] == ["humanizer", "im-not-ai"]


def test_manifest_change_changes_digest(workspace: ManifestWorkspace) -> None:
    manifest = workspace.write_manifest(
        "digest.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae]
          global_mcp: []
          agents_guidance: skip
        targets:
          - path: repository-a
        """,
    )
    first = json.loads(workspace.run_script(manifest).stdout)
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace("skip", "propose"),
        encoding="utf-8",
    )
    second = json.loads(workspace.run_script(manifest).stdout)
    assert first["manifest"]["sha256"] != second["manifest"]["sha256"]


def test_duplicate_git_roots_are_all_invalid(workspace: ManifestWorkspace) -> None:
    manifest = workspace.write_manifest(
        "duplicate-root.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae]
          global_mcp: []
          agents_guidance: skip
        targets:
          - path: repository-a
          - path: repository-a/nested
        """,
    )
    result = workspace.run_script(manifest)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["shared_tools"] == []
    assert all(
        target["status"] == "invalid"
        and target["reason_codes"] == ["duplicate_git_root"]
        for target in plan["targets"]
    )


def test_linked_worktrees_are_duplicate_git_roots(
    workspace: ManifestWorkspace,
) -> None:
    subprocess.run(
        [
            "git",
            "-C",
            str(workspace.repository_a),
            "-c",
            "user.name=Aquarium Test",
            "-c",
            "user.email=aquarium@example.invalid",
            "commit",
            "--quiet",
            "--allow-empty",
            "-m",
            "initial",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    linked_worktree = workspace.base / "repository-a-linked"
    subprocess.run(
        [
            "git",
            "-C",
            str(workspace.repository_a),
            "worktree",
            "add",
            "--quiet",
            "--detach",
            str(linked_worktree),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    manifest = workspace.write_manifest(
        "linked-worktrees.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae]
          global_mcp: []
          agents_guidance: skip
        targets:
          - path: repository-a
          - path: repository-a-linked
        """,
    )

    result = workspace.run_script(manifest)

    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert all(
        target["status"] == "invalid"
        and target["reason_codes"] == ["duplicate_git_root"]
        for target in plan["targets"]
    )


def test_ignores_repository_scoping_git_environment(
    workspace: ManifestWorkspace,
) -> None:
    plain_directory = workspace.base / "plain-directory"
    plain_directory.mkdir()
    manifest = workspace.write_manifest(
        "ambient-git.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae]
          global_mcp: []
          agents_guidance: skip
        targets:
          - path: plain-directory
          - path: repository-a/nested
        """,
    )
    environment = os.environ.copy()
    invalid_config = workspace.base / "invalid-git-config"
    invalid_config.write_text("[invalid\n", encoding="utf-8")
    environment.update(
        {
            "GIT_CEILING_DIRECTORIES": str(workspace.repository_a),
            "GIT_COMMON_DIR": str(workspace.repository_b / ".git"),
            "GIT_CONFIG_GLOBAL": str(invalid_config),
            "GIT_CONFIG_SYSTEM": str(invalid_config),
            "GIT_DIR": str(workspace.repository_b / ".git"),
            "GIT_WORK_TREE": "/",
        }
    )

    result = workspace.run_script(manifest, environment=environment)

    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert [target["status"] for target in plan["targets"]] == ["invalid", "ready"]
    assert plan["targets"][0]["reason_codes"] == ["target_not_git_repository"]
    assert plan["targets"][1]["repository"] == str(workspace.repository_a.resolve())


def test_selection_errors_do_not_probe_targets(workspace: ManifestWorkspace) -> None:
    git_call_log = workspace.base / "git-calls.log"
    shim_directory = workspace.base / "shim"
    shim_directory.mkdir()
    git_shim = shim_directory / "git"
    git_shim.write_text(
        '#!/bin/sh\nprintf called >> "$GIT_CALL_LOG"\nexit 1\n',
        encoding="utf-8",
    )
    git_shim.chmod(0o755)
    manifest = workspace.write_manifest(
        "late-selection-error.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae]
          global_mcp: []
          agents_guidance: skip
        targets:
          - path: repository-a
          - path: repository-b
            include: [gaori]
            exclude: [gaori]
        """,
    )
    environment = os.environ.copy()
    environment["GIT_CALL_LOG"] = str(git_call_log)
    environment["PATH"] = f"{shim_directory}{os.pathsep}{environment['PATH']}"

    result = workspace.run_script(manifest, environment=environment)

    assert_error(result, "conflicting_override")
    assert not git_call_log.exists()


@pytest.mark.parametrize(
    ("name", "body", "expected_code"),
    [
        (
            "alias",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults: &defaults
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets: *defaults
            """,
            "invalid_yaml",
        ),
        (
            "duplicate-key",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              tools: [gaori]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
            """,
            "invalid_yaml",
        ),
        (
            "merge-key",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              <<: {tools: [mulgae]}
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
            """,
            "invalid_yaml",
        ),
        (
            "unknown-key",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
            unexpected: true
            """,
            "unknown_key",
        ),
        (
            "conflicting-override",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
                include: [gaori]
                exclude: [gaori]
            """,
            "conflicting_override",
        ),
        (
            "unsupported-mcp",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
                local_mcp: [gaori]
            """,
            "invalid_mcp_selection",
        ),
        (
            "unsupported-tool-mcp",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [sorage]
              global_mcp: [unknown]
              agents_guidance: skip
            targets:
              - path: repository-a
            """,
            "unsupported_value",
        ),
    ],
)
def test_rejects_unsafe_or_ambiguous_yaml(
    workspace: ManifestWorkspace, name: str, body: str, expected_code: str
) -> None:
    manifest = workspace.write_manifest(f"{name}.yaml", body)
    assert_error(workspace.run_script(manifest), expected_code)


def test_rejects_missing_pyyaml_with_json_error(
    workspace: ManifestWorkspace,
) -> None:
    blocker = workspace.base / "missing-pyyaml"
    blocker.mkdir()
    (blocker / "yaml.py").write_text(
        'raise ModuleNotFoundError("No module named yaml", name="yaml")\n',
        encoding="utf-8",
    )
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(blocker)
    result = workspace.run_script(
        workspace.base / "unused.yaml", environment=environment
    )
    assert_error(result, "runtime_dependency_missing")


def test_rejects_unsupported_pyyaml_with_json_error(
    workspace: ManifestWorkspace,
) -> None:
    blocker = workspace.base / "unsupported-pyyaml"
    blocker.mkdir()
    (blocker / "yaml.py").write_text('__version__ = "7.0.0"\n', encoding="utf-8")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(blocker)
    result = workspace.run_script(
        workspace.base / "unused.yaml", environment=environment
    )
    payload = assert_error(result, "runtime_dependency_unsupported")
    assert "7.0.0" in payload["error"]["message"]


def test_rejects_unsupported_python(monkeypatch: pytest.MonkeyPatch) -> None:
    normalizer = load_normalizer()
    monkeypatch.setattr(normalizer.sys, "version_info", (3, 9, 6))
    with pytest.raises(normalizer.ManifestError) as raised:
        normalizer.require_python()
    assert raised.value.code == "runtime_dependency_unsupported"
    assert "3.9.6" in str(raised.value)


def test_argument_errors_are_json_only(workspace: ManifestWorkspace) -> None:
    assert_error(workspace.run_script(), "invalid_arguments")


def test_v2_admits_haeryong_and_stack_diagram_tools_not_mcp(
    workspace: ManifestWorkspace,
) -> None:
    manifest = workspace.write_manifest(
        "haeryong-bundle.yaml",
        """
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [mulgae, haeryong, stack-diagram]
          global_mcp: [mulgae]
          agents_guidance: propose
        targets:
          - path: repository-a
            exclude: [haeryong]
          - path: repository-b
            include: [sanho]
            agents_guidance: skip
        """,
    )
    result = workspace.run_script(manifest)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["schema_version"] == "aquarium-dev-setup-bundle-plan.v2"
    assert plan["shared_tools"] == ["sanho", "mulgae", "haeryong", "stack-diagram"]
    assert plan["required_global_mcp"] == ["mulgae"]
    assert plan["targets"][0]["tools"] == ["mulgae", "stack-diagram"]
    assert plan["targets"][0]["agents_guidance"] == "propose"
    assert plan["targets"][1]["tools"] == [
        "sanho",
        "mulgae",
        "haeryong",
        "stack-diagram",
    ]
    assert plan["targets"][1]["agents_guidance"] == "skip"


@pytest.mark.parametrize("tool_name", ("haeryong", "stack-diagram"))
def test_v2_rejects_haeryong_and_stack_diagram_as_global_mcp(
    workspace: ManifestWorkspace, tool_name: str
) -> None:
    bad_manifest = workspace.write_manifest(
        f"bad-global-mcp-{tool_name}.yaml",
        f"""
        schema: aquarium.dev-setup-bundle/v2
        defaults:
          tools: [{tool_name}]
          global_mcp: [{tool_name}]
          agents_guidance: skip
        targets:
          - path: repository-a
        """,
    )
    assert_error(workspace.run_script(bad_manifest), "unsupported_value")
