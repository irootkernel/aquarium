"""Unit tests for the read-only stdlib Aquarium tool-adoption auditor."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
AUDITOR = ROOT / "plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py"
ALL_TOOLS = (
    "podway",
    "mulgae",
    "gaori",
    "sorage",
    "sanho",
    "dolgorae",
    "haepari",
    "haeryong",
    "herdr-zcode",
)


def _load_auditor_module() -> ModuleType:
    """Import audit_tool_adoption without emitting bytecode under the skill tree."""
    spec = importlib.util.spec_from_file_location(
        "audit_tool_adoption_test_mod", AUDITOR
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    previous_flag = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous_flag
    return module


def _run_auditor(
    *args: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", "-B", str(AUDITOR), *args],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


def _git(repo: Path, *args: str) -> str:
    env = os.environ.copy()
    env["GIT_AUTHOR_DATE"] = "2026-12-08T00:00:00Z"
    env["GIT_COMMITTER_DATE"] = "2026-12-08T00:00:00Z"
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    return result.stdout.strip()


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _make_aquarium_fixture(tmp_path: Path, name: str = "aquarium-fixture") -> Path:
    repo = tmp_path / name
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.name", "Audit Fixture")
    _git(repo, "config", "user.email", "audit@example.invalid")

    manifest_body = json.dumps(
        {"name": "aquarium", "version": "0.1.23", "description": "Fixture plugin"},
        indent=2,
    )
    for host_dir in (
        ".antigravity-plugin",
        ".claude-plugin",
        ".codex-plugin",
        ".zcode-plugin",
    ):
        _write_text(repo / f"plugins/aquarium/{host_dir}/plugin.json", manifest_body)

    _write_text(
        repo / ".gitignore",
        textwrap.dedent(
            """\
            __pycache__/
            *.py[cod]
            .sorage/
            /.mulgae/*
            !/.mulgae/config.yaml
            .gaori/*
            !.gaori/tester.yaml
            """
        ),
    )
    _write_text(repo / ".podway/.gitignore", "runtime/\n")
    _write_text(repo / ".mulgae/config.yaml", "schema: 1\n")
    _write_text(repo / ".gaori/tester.yaml", "schema: 1\n")
    _write_text(repo / "AGENTS.md", "# AGENTS.md\n\nShort fixture guidance.\n")

    _write_text(
        repo / "docs/roadmap/README.md",
        textwrap.dedent(
            """\
            # Roadmap

            | Epic | Title | Status |
            | --- | --- | --- |
            | EPIC-010 | Historical adoption of v0.1.27 | Completed |
            | EPIC-030 | Withdrawn adoption of v0.2.19 | Cancelled |
            | EPIC-056 | Active tool adoption work | In Progress |

            ## EPIC-010: Historical adoption

            **Status:** `Completed`

            Historical mention of v0.1.27 and aquarium-dev-setup-inspection.v28.

            | Task | Title | Status |
            | --- | --- | --- |
            | TASK-100 | Done task v0.1.27 | Completed |

            ## EPIC-030: Withdrawn adoption

            **Status:** `Cancelled`

            Withdrawn note mentioning podway-0.2.19-aarch64-apple-darwin and (0, 2, 19).

            | Task | Title | Status |
            | --- | --- | --- |
            | TASK-162 | Cancelled task v0.2.19 | Cancelled |

            ## EPIC-056: Active tool adoption work

            **Status:** `In Progress`

            | Task | Title | Status |
            | --- | --- | --- |
            | TASK-267 | Withdrawn row v0.2.19 | Cancelled |
            | TASK-268 | Active scaffold | In Progress |
            """
        ),
    )
    _write_text(repo / "docs/todo/TODO-RELEASE-V0.1.24.md", "# Release dossier\n")
    _write_text(
        repo / "CHANGELOG.md",
        "# Changelog\n\n## v0.1.23\n\nAdopted v0.1.27 and aquarium-dev-setup-inspection.v28.\n",
    )
    _write_text(
        repo / "docs/architecture-decision-records/0001-history.md",
        "# ADR 0001\n\nHistorical note referencing v0.1.27.\n",
    )

    _write_text(
        repo / "plugins/aquarium/skills/dev-setup/SKILL.md",
        textwrap.dedent(
            """\
            ---
            name: dev-setup
            description: "Local dev setup fixture skill."
            ---

            Uses schema `aquarium-dev-setup-inspection.v29`.
            """
        ),
    )
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup-global/SKILL.md",
        textwrap.dedent(
            """\
            ---
            name: dev-setup-global
            description: "Global dev setup fixture skill."
            disable-model-invocation: true
            ---

            All `2` canonical trusted global skills.
            Schema `aquarium-dev-setup-global-inspection.v13`.
            Unrelated 19-file copy and 18 components.
            """
        ),
    )
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup-global/references/host-companions.md",
        textwrap.dedent(
            """\
            # Host Companions

            Schema `aquarium-dev-setup-global-inspection.v13`.
            Links all `2` canonical trusted global skills.
            """
        ),
    )
    _write_text(
        repo / "plugins/aquarium/hosts/claude/adapter.md",
        "# Claude Adapter\n\n- **2 canonical paired-skill symlinks:** linked cleanly.\n",
    )
    _write_text(
        repo / "plugins/aquarium/references/tool-catalog.md",
        "# Tool Catalog\n\nCurrent catalog.\n",
    )
    _write_text(
        repo / "plugins/aquarium/references/production-status.md",
        "# Production Status\n\nGlobal inspector schema `aquarium-dev-setup-global-inspection.v13`.\n",
    )

    _write_text(
        repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py",
        textwrap.dedent(
            """\
            SCHEMA_VERSION = "aquarium-dev-setup-inspection.v29"
            SUPPORTED_HOSTS = ("agy", "claude", "codex", "zcode")
            CANONICAL_TRUSTED_SKILLS = ("use-podway", "use-mulgae")
            OPTIONAL_CANONICAL_SKILLS = frozenset({"use-haeryong"})
            PODWAY_MINIMUM_VERSION = (0, 2, 19)
            MULGAE_MINIMUM_VERSION = (0, 1, 28)
            MULGAE_NATIVE_CONTRACT: dict[str, int] = {"minimum_command_schema": 26}
            GAORI_READ_SCHEMAS: dict[str, str] = {"runs list": "gaori.runs-list/v1"}
            GAORI_FLAT_SCHEMAS: dict[str, str] = {"runs stats": "gaori-command-stats.v1"}
            GAORI_ERROR_SCHEMA = "gaori.error/v1"
            HAEPARI_CAPABILITIES = ("managed-execution/v1",)
            SORAGE_DOCTOR_CATALOG = ("home.permissions",)
            """
        ),
    )
    _write_text(
        repo
        / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py",
        textwrap.dedent(
            """\
            SCHEMA_VERSION = "aquarium-dev-setup-global-inspection.v13"
            SUPPORTED_HOSTS = ("agy", "claude", "codex", "zcode")
            GLOBAL_COMPONENTS = ("podway", "mulgae")
            EXTERNAL_SKILL_BODY_ADVISORY_BYTES = 24_000
            ZCODE_DESCRIPTION_DROP_CHARS = 1_024
            ZCODE_METADATA_BUDGET_CHARS = 20_000
            HERDR_ZCODE_DESKTOP_MINIMUM = (3, 18, 2)
            HERDR_ZCODE_NODE_MINIMUM = (20, 0, 0)
            PODWAY_SKILL_COMMIT = "0000000000000000000000000000000000000000"
            """
        ),
    )
    _write_text(
        repo / "plugins/aquarium/skills/version/SKILL.md",
        textwrap.dedent(
            """\
            ---
            name: version
            description: "Version fixture skill."
            ---

            Reports local versions.
            """
        ),
    )
    _write_text(
        repo / "plugins/aquarium/skills/version/scripts/inspect_versions.py",
        textwrap.dedent(
            """\
            HERDR_ZCODE_REPOSITORY = "irootkernel/herdr-zcode"
            REPOSITORIES = {
                "aquarium": "irootkernel/aquarium",
                **{
                    name: f"irootkernel/{name}"
                    for name in (
                        "podway",
                        "mulgae",
                        "gaori",
                        "sorage",
                        "sanho",
                        "dolgorae",
                        "haepari",
                        "haeryong",
                        "herdr-zcode",
                    )
                },
            }
            """
        ),
    )
    _write_text(
        repo / "plugins/aquarium/tools/aquarium-status/status_contract.py",
        textwrap.dedent(
            """\
            LEDGER_SCHEMA = "aquarium-production-status/v2"
            COMPONENTS = frozenset({"podway", "mulgae", "gaori"})
            """
        ),
    )
    _write_text(
        repo / "tests/vm/recipes/mulgae_adoption.py",
        textwrap.dedent(
            """\
            ADMITTED = {
                "aquarium-dev-setup-global-inspection.v9",
                "aquarium-dev-setup-global-inspection.v10",
                "aquarium-dev-setup-global-inspection.v11",
                "aquarium-dev-setup-global-inspection.v12",
                "aquarium-dev-setup-global-inspection.v13",
            }
            """
        ),
    )

    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "initial fixture")
    return repo


def _snapshot_tree(root: Path) -> dict[str, tuple[int, int]]:
    snap: dict[str, tuple[int, int]] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in sorted(filenames):
            file_path = Path(dirpath) / name
            rel = str(file_path.relative_to(root))
            stat = file_path.lstat()
            snap[rel] = (stat.st_size, stat.st_mtime_ns)
    return snap


# --- Exit 2 Fail-Closed Rejection Tests ---


def test_rejects_non_aquarium_git_repo(tmp_path: Path) -> None:
    plain = tmp_path / "plain-repo"
    plain.mkdir()
    _git(plain, "init", "-q", "-b", "main")
    result = _run_auditor("--repository", str(plain), "--tool", "podway")
    assert result.returncode == 2
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert payload["error"]["code"] == "not_aquarium_repository"


def test_rejects_non_git_directory(tmp_path: Path) -> None:
    not_git = tmp_path / "not-git"
    not_git.mkdir()
    result = _run_auditor("--repository", str(not_git), "--tool", "podway")
    assert result.returncode == 2
    assert result.stderr == ""
    assert json.loads(result.stdout)["error"]["code"] == "not_aquarium_repository"


def test_rejects_missing_host_manifest(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    (repo / "plugins/aquarium/.zcode-plugin/plugin.json").unlink()
    result = _run_auditor("--repository", str(repo), "--tool", "podway")
    assert result.returncode == 2
    assert result.stderr == ""
    assert json.loads(result.stdout)["error"]["code"] == "not_aquarium_repository"


@pytest.mark.parametrize(
    "escape_target",
    [
        "repo_root_symlink",
        "plugins/aquarium/.claude-plugin/plugin.json",
        "AGENTS.md",
        "plugins/aquarium/skills/dev-setup/SKILL.md",
    ],
)
def test_rejects_symlink_escapes(tmp_path: Path, escape_target: str) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    outside = tmp_path / "outside.txt"
    outside.write_text("outside\n", encoding="utf-8")

    if escape_target == "repo_root_symlink":
        link_repo = tmp_path / "symlink-repo"
        link_repo.symlink_to(repo, target_is_directory=True)
        result = _run_auditor("--repository", str(link_repo), "--tool", "podway")
    else:
        target = repo / escape_target
        target.unlink()
        target.symlink_to(outside)
        result = _run_auditor("--repository", str(repo), "--tool", "podway")

    assert result.returncode == 2
    assert result.stderr == ""
    assert json.loads(result.stdout)["error"]["code"] == "path_escape"


@pytest.mark.parametrize(
    "tool",
    ["ouroboros", "herdr", "stack-diagram", "humanizer", "mise", "unknown"],
)
def test_rejects_unsupported_tools(tmp_path: Path, tool: str) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    result = _run_auditor("--repository", str(repo), "--tool", tool)
    assert result.returncode == 2
    assert result.stderr == ""
    assert json.loads(result.stdout)["error"]["code"] == "unsupported_tool"


@pytest.mark.parametrize(
    "extra_args,expected_code",
    [
        (["--mode", "invalid"], "invalid_arguments"),
        (["--previous-version", "not-a-semver"], "invalid_arguments"),
        (["--previous-global-schema", "bad"], "invalid_arguments"),
        (["--previous-local-schema", "vX"], "invalid_arguments"),
        (["--mode", "post-change", "--base-ref=--exec=bad"], "invalid_arguments"),
        (["--mode", "post-change", "--base-ref=^HEAD"], "invalid_base_ref"),
        (
            ["--mode", "post-change", "--base-ref", "nonexistent-ref"],
            "invalid_base_ref",
        ),
        (
            ["--mode", "baseline", "--base-ref", "nonexistent-ref"],
            "invalid_base_ref",
        ),
    ],
)
def test_rejects_invalid_cli_arguments(
    tmp_path: Path, extra_args: list[str], expected_code: str
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    result = _run_auditor("--repository", str(repo), "--tool", "podway", *extra_args)
    assert result.returncode == 2
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["error"]["code"] == expected_code
    if "--base-ref=--exec=bad" in extra_args:
        assert "invalid --base-ref" in payload["error"]["message"]


# --- Live Repository Baseline Structure Checks (No Prose Pinning) ---


@pytest.mark.parametrize("tool", ALL_TOOLS)
def test_live_repository_baseline_all_nine_tools(tool: str) -> None:
    result = _run_auditor(
        "--repository", str(ROOT), "--tool", tool, "--mode", "baseline"
    )
    assert result.returncode == 0, result.stderr + result.stdout
    assert result.stderr == ""
    report = json.loads(result.stdout)

    assert report["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert report["status"] in {"ok", "findings"}
    assert isinstance(report["findings"], list)
    assert report["tool"] == tool
    assert report["mode"] == "baseline"
    assert report["auditor_origin"]["kind"] == "checkout_local"
    assert Path(report["auditor_origin"]["script_path"]) == AUDITOR.resolve()

    ast_data = report["ast_constants"]
    inspect_tools = ast_data["inspect_tools"]
    assert isinstance(inspect_tools["SCHEMA_VERSION"], str)
    assert inspect_tools["SCHEMA_VERSION"].startswith("aquarium-dev-setup-inspection.v")
    assert isinstance(inspect_tools["CANONICAL_TRUSTED_SKILLS"], list)
    assert inspect_tools["CANONICAL_TRUSTED_SKILLS_COUNT"] == len(
        inspect_tools["CANONICAL_TRUSTED_SKILLS"]
    )
    assert isinstance(inspect_tools["OPTIONAL_CANONICAL_SKILLS"], list)
    assert len(inspect_tools["OPTIONAL_CANONICAL_SKILLS"]) > 0

    inspect_global = ast_data["inspect_global_tools"]
    assert isinstance(inspect_global["SCHEMA_VERSION"], str)
    assert inspect_global["SCHEMA_VERSION"].startswith(
        "aquarium-dev-setup-global-inspection.v"
    )

    repos = ast_data["inspect_versions"]["REPOSITORIES"]
    assert isinstance(repos, dict)
    assert repos[tool] == f"irootkernel/{tool}"

    status_components = ast_data["status_contract"]["COMPONENTS"]
    assert isinstance(status_components, list)
    assert len(status_components) > 0

    roadmap = report["roadmap"]
    assert (
        isinstance(roadmap["max_epic_number"], int) and roadmap["max_epic_number"] >= 56
    )
    assert roadmap["next_epic_id"] == f"EPIC-{roadmap['max_epic_number'] + 1:03d}"
    assert (
        isinstance(roadmap["max_task_number"], int)
        and roadmap["max_task_number"] >= 268
    )
    assert roadmap["next_task_id"] == f"TASK-{roadmap['max_task_number'] + 1:03d}"
    assert isinstance(roadmap["active_release_dossiers"], list)

    checks = report["checks"]
    assert set(checks) == {
        "four_host_manifest_parity",
        "agents_md_byte_budget",
        "skill_budgets",
        "schema_version_consistency",
        "trusted_skills_count_references",
        "ignored_runtime_leakage",
        "touchpoint_coverage",
        "stale_reference_scan",
    }
    assert checks["four_host_manifest_parity"]["status"] in {"ok", "findings"}
    assert isinstance(checks["four_host_manifest_parity"]["manifests"], dict)
    assert checks["agents_md_byte_budget"]["status"] in {"ok", "findings"}
    assert isinstance(checks["agents_md_byte_budget"]["bytes"], int)
    assert checks["skill_budgets"]["status"] in {"ok", "findings"}
    assert isinstance(checks["skill_budgets"]["skills"], list)
    assert (
        checks["skill_budgets"]["zcode_metadata_budget_metric_scope"]
        == "partial_advisory_plugin_only"
    )
    assert checks["schema_version_consistency"]["status"] in {"ok", "findings"}
    assert isinstance(checks["schema_version_consistency"]["targets"], dict)
    assert checks["trusted_skills_count_references"]["advisory_only"] is True
    assert isinstance(
        checks["trusted_skills_count_references"]["advisory_locations"], list
    )
    assert checks["ignored_runtime_leakage"]["status"] in {"ok", "findings"}
    assert isinstance(checks["ignored_runtime_leakage"]["leaked_files"], list)
    assert checks["touchpoint_coverage"]["status"] == "skipped"
    for category, rows in checks["touchpoint_coverage"]["categories"].items():
        missing = [row["path"] for row in rows if row["state"] != "present"]
        assert missing == [], f"{tool}/{category} has absent touchpoints: {missing}"
    assert checks["stale_reference_scan"]["status"] == "skipped"


# --- Disposable Git Fixture Post-Change & Drift Tests ---


def test_fixture_clean_baseline_and_tracked_configs_never_false_positive(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    result = _run_auditor(
        "--repository", str(repo), "--tool", "mulgae", "--mode", "post-change"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "ok"
    assert report["findings"] == []
    assert report["auditor_origin"]["kind"] == "external_or_installed"
    assert report["checks"]["ignored_runtime_leakage"]["leaked_files"] == []
    assert (
        report["checks"]["schema_version_consistency"]["targets"][
            "mulgae_adoption_set_membership"
        ]["status"]
        == "ok"
    )


def test_fixture_detects_manifest_version_drift(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "plugins/aquarium/.codex-plugin/plugin.json",
        json.dumps({"name": "aquarium", "version": "0.1.24"}),
    )
    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "post-change"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    assert report["checks"]["four_host_manifest_parity"]["status"] == "findings"
    assert report["checks"]["four_host_manifest_parity"]["version_parity"] is False


def test_fixture_detects_oversized_agents_md_and_skill_budgets(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(repo / "AGENTS.md", "a" * 12_289)
    advisory_desc = "d" * 260
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup/SKILL.md",
        f'---\nname: dev-setup\ndescription: "{advisory_desc}"\n---\n\n'
        "aquarium-dev-setup-inspection.v29\n" + ("x" * 24_000),
    )
    too_long_desc = "q" * 1_025
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup-global/SKILL.md",
        f'---\nname: dev-setup-global\ndescription: "{too_long_desc}"\n'
        "disable-model-invocation: true\n---\n\n"
        "aquarium-dev-setup-global-inspection.v13\n",
    )

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "post-change"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    assert report["checks"]["agents_md_byte_budget"]["status"] == "findings"
    assert report["checks"]["agents_md_byte_budget"]["bytes"] == 12_289

    skill_check = report["checks"]["skill_budgets"]
    assert skill_check["status"] == "findings"
    assert "dev-setup" in skill_check["zcode_listing_truncated_skills"]
    by_skill = {item["skill"]: item for item in skill_check["skills"]}
    assert by_skill["dev-setup"]["body_within_budget"] is False
    assert by_skill["dev-setup"]["description_within_budget"] is True
    assert by_skill["dev-setup"]["zcode_listing_truncation_advisory"] is True
    assert by_skill["dev-setup-global"]["description_within_budget"] is False


def test_fixture_detects_schema_drift_and_mulgae_set_membership(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    inspect_tools = repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
    inspect_tools.write_text(
        inspect_tools.read_text(encoding="utf-8").replace(".v29", ".v30"),
        encoding="utf-8",
    )
    inspect_global = (
        repo
        / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
    )
    inspect_global.write_text(
        inspect_global.read_text(encoding="utf-8").replace(".v13", ".v14"),
        encoding="utf-8",
    )
    for rel in (
        "plugins/aquarium/skills/dev-setup-global/SKILL.md",
        "plugins/aquarium/skills/dev-setup-global/references/host-companions.md",
        "plugins/aquarium/references/production-status.md",
    ):
        path = repo / rel
        path.write_text(
            path.read_text(encoding="utf-8").replace(".v13", ".v14"), encoding="utf-8"
        )

    result = _run_auditor(
        "--repository", str(repo), "--tool", "mulgae", "--mode", "post-change"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    targets = report["checks"]["schema_version_consistency"]["targets"]
    assert targets["dev_setup_skill"]["status"] == "findings"
    assert targets["dev_setup_global_skill"]["status"] == "ok"
    assert targets["host_companions_reference"]["status"] == "ok"
    assert targets["production_status_reference"]["status"] == "ok"
    assert targets["mulgae_adoption_set_membership"]["status"] == "findings"
    assert targets["mulgae_adoption_set_membership"]["member_present"] is False


def test_fixture_detects_staged_ignored_runtime_leakage(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(repo / ".mulgae/runs/leaked.json", "{}\n")
    _write_text(repo / ".podway/runtime/state.db", "secret\n")
    _git(repo, "add", "-f", ".mulgae/runs/leaked.json", ".podway/runtime/state.db")

    result = _run_auditor(
        "--repository", str(repo), "--tool", "mulgae", "--mode", "post-change"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    leakage = report["checks"]["ignored_runtime_leakage"]
    assert leakage["status"] == "findings"
    assert ".mulgae/runs/leaked.json" in leakage["staged_ignored_files"]
    assert ".podway/runtime/state.db" in leakage["staged_ignored_files"]
    assert ".mulgae/runs/leaked.json" in leakage["leaked_files"]
    assert ".podway/runtime/state.db" in leakage["leaked_files"]
    assert ".mulgae/config.yaml" not in leakage["leaked_files"]
    assert ".gaori/tester.yaml" not in leakage["leaked_files"]


def test_fixture_stale_reference_scan_excludes_history_and_reports_active(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "plugins/aquarium/references/tool-catalog.md",
        "# Tool Catalog\n\nStale ref v0.1.27 and aquarium-dev-setup-inspection.v28.\n",
    )
    roadmap = repo / "docs/roadmap/README.md"
    roadmap.write_text(
        roadmap.read_text(encoding="utf-8") + "Active follow-up mentioning v0.1.27.\n",
        encoding="utf-8",
    )

    result = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "podway",
        "--mode",
        "post-change",
        "--previous-version",
        "v0.1.27",
        "--previous-local-schema",
        "v28",
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    stale = report["checks"]["stale_reference_scan"]
    assert stale["status"] == "findings"
    matched_paths = {item["path"] for item in stale["matches"]}
    assert "plugins/aquarium/references/tool-catalog.md" in matched_paths
    assert "docs/roadmap/README.md" in matched_paths
    assert "CHANGELOG.md" not in matched_paths
    assert "docs/architecture-decision-records/0001-history.md" not in matched_paths
    roadmap_lines = [
        item["line"]
        for item in stale["matches"]
        if item["path"] == "docs/roadmap/README.md"
    ]
    assert all(line > 20 for line in roadmap_lines)


def test_fixture_git_diff_touchpoint_coverage(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    base_sha = _git(repo, "rev-parse", "HEAD")

    inspect_tools = repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
    inspect_tools.write_text(
        inspect_tools.read_text(encoding="utf-8") + "# updated\n", encoding="utf-8"
    )
    _write_text(
        repo / "plugins/aquarium/references/tool-catalog.md",
        "# Tool Catalog\n\nUpdated for Podway.\n",
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "adopt update")

    result = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "podway",
        "--mode",
        "post-change",
        "--base-ref",
        base_sha,
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    coverage = report["checks"]["touchpoint_coverage"]
    assert coverage["status"] == "ok"
    assert coverage["resolved_base_commit"] == base_sha

    inspector_states = {
        row["path"]: row["state"]
        for row in coverage["categories"]["inspectors"]["files"]
    }
    assert (
        inspector_states["plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"]
        == "changed"
    )
    assert (
        inspector_states[
            "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
        ]
        == "unchanged"
    )

    contract_states = {
        row["path"]: row["state"]
        for row in coverage["categories"]["contracts_and_skills"]["files"]
    }
    assert contract_states["plugins/aquarium/references/tool-catalog.md"] == "changed"
    assert (
        contract_states["plugins/aquarium/references/podway-integration.md"] == "absent"
    )


def test_fixture_unknown_symbols_and_no_target_import_execution(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py",
        textwrap.dedent(
            """\
            import os
            raise RuntimeError("target python must never be imported or executed")
            SCHEMA_VERSION = os.environ.get("DYNAMIC_SCHEMA", "v29")
            CANONICAL_TRUSTED_SKILLS = ("use-podway",)
            PODWAY_MINIMUM_VERSION = tuple(map(int, "0.2.19".split(".")))
            """
        ),
    )

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 0, result.stderr + result.stdout
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    inspect_tools: dict[str, Any] = report["ast_constants"]["inspect_tools"]
    assert inspect_tools["SCHEMA_VERSION"] == "unknown"
    assert inspect_tools["OPTIONAL_CANONICAL_SKILLS"] == "unknown"
    assert inspect_tools["PODWAY_MINIMUM_VERSION"] == "unknown"
    assert inspect_tools["CANONICAL_TRUSTED_SKILLS"] == ["use-podway"]
    assert inspect_tools["CANONICAL_TRUSTED_SKILLS_COUNT"] == 1
    assert report["checks"]["schema_version_consistency"]["status"] == "findings"
    assert (
        report["checks"]["schema_version_consistency"]["targets"]["dev_setup_skill"][
            "status"
        ]
        == "unverifiable"
    )


def test_stat_dirty_index_immutability_and_hostile_git_env(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    tracked_file = repo / "AGENTS.md"
    index_file = repo / ".git/index"
    index_before = index_file.read_bytes()

    stat_before = tracked_file.stat()
    os.utime(
        tracked_file,
        (stat_before.st_atime + 60, stat_before.st_mtime + 60),
    )

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "post-change"
    )
    assert result.returncode == 0, result.stderr + result.stdout
    first_report = json.loads(result.stdout)
    first_docs = {
        row["path"]: row["state"]
        for row in first_report["checks"]["touchpoint_coverage"]["categories"][
            "canonical_and_public_docs"
        ]["files"]
    }
    assert first_docs["AGENTS.md"] == "unchanged"
    assert index_file.read_bytes() == index_before

    hostile_env = os.environ.copy()
    bogus_dir = tmp_path / "bogus-git"
    bogus_dir.mkdir()
    hostile_env.update(
        {
            "GIT_DIR": str(bogus_dir / ".git"),
            "GIT_WORK_TREE": str(bogus_dir),
            "GIT_INDEX_FILE": str(bogus_dir / "index"),
            "GIT_COMMON_DIR": str(bogus_dir / "common"),
            "GIT_OBJECT_DIRECTORY": str(bogus_dir / "objects"),
            "GIT_CONFIG_GLOBAL": str(bogus_dir / "nonexistent.gitconfig"),
        }
    )
    hostile_result = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "podway",
        "--mode",
        "post-change",
        env=hostile_env,
    )
    assert hostile_result.returncode == 0, hostile_result.stderr + hostile_result.stdout
    assert hostile_result.stderr == ""
    report = json.loads(hostile_result.stdout)
    assert report["status"] == "ok"
    hostile_docs = {
        row["path"]: row["state"]
        for row in report["checks"]["touchpoint_coverage"]["categories"][
            "canonical_and_public_docs"
        ]["files"]
    }
    assert hostile_docs["AGENTS.md"] == "unchanged"
    assert index_file.read_bytes() == index_before


def test_fixture_absent_mulgae_adoption_reports_findings(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    (repo / "tests/vm/recipes/mulgae_adoption.py").unlink()
    result = _run_auditor(
        "--repository", str(repo), "--tool", "mulgae", "--mode", "baseline"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    schema_check = report["checks"]["schema_version_consistency"]
    assert schema_check["status"] == "findings"
    assert (
        schema_check["targets"]["mulgae_adoption_set_membership"]["status"] == "absent"
    )


def test_invalid_utf8_skill_returns_exit_2_json_error(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    (repo / "plugins/aquarium/skills/version/SKILL.md").write_bytes(b"\xff\xfe\x80\x81")
    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 2
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert payload["error"]["code"] == "invalid_utf8"


def test_fixture_default_post_change_uncommitted_untracked_and_deleted_touchpoints(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    inspect_tools = repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
    inspect_tools.write_text(
        inspect_tools.read_text(encoding="utf-8") + "# uncommitted change\n",
        encoding="utf-8",
    )
    _write_text(
        repo / "plugins/aquarium/references/podway-integration.md",
        "# Podway Integration\n\nUntracked new contract.\n",
    )
    (repo / "plugins/aquarium/references/tool-catalog.md").unlink()

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "post-change"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    coverage = report["checks"]["touchpoint_coverage"]
    assert coverage["status"] == "ok"
    assert coverage["base_ref"] == "HEAD"

    inspector_states = {
        row["path"]: row["state"]
        for row in coverage["categories"]["inspectors"]["files"]
    }
    assert (
        inspector_states["plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"]
        == "changed"
    )
    assert "plugins/aquarium/shared/adaptive_native_runtime.py" in inspector_states
    assert "plugins/aquarium/shared/adaptive_admission.py" in inspector_states

    contract_states = {
        row["path"]: row["state"]
        for row in coverage["categories"]["contracts_and_skills"]["files"]
    }
    assert (
        contract_states["plugins/aquarium/references/podway-integration.md"]
        == "changed"
    )
    assert contract_states["plugins/aquarium/references/tool-catalog.md"] == "absent"
    assert "plugins/aquarium/references/sorage-collaboration.md" in contract_states

    doc_paths = {
        row["path"]
        for row in coverage["categories"]["canonical_and_public_docs"]["files"]
    }
    assert "plugins/aquarium/references/production-status.md" in doc_paths
    assert "docs/ops/release-policy.md" in doc_paths
    vm_paths = {row["path"] for row in coverage["categories"]["vm_suites"]["files"]}
    assert {
        "tests/vm/host_bundle.py",
        "tests/vm/run_acceptance.py",
        "tests/vm/adaptive_cases.py",
        "tests/vm/recipes/manual_cases.py",
        "tests/vm/recipes/guest_main.py",
        "tests/vm/recipes/podway_upgrade.py",
        "tests/vm/recipes/release_orchestration.py",
    }.issubset(vm_paths)


def test_fixture_detects_global_schema_drift_across_docs(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    inspect_global = (
        repo
        / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
    )
    inspect_global.write_text(
        inspect_global.read_text(encoding="utf-8").replace(".v13", ".v14"),
        encoding="utf-8",
    )

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "post-change"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    targets = report["checks"]["schema_version_consistency"]["targets"]
    assert targets["dev_setup_global_skill"]["status"] == "findings"
    assert targets["host_companions_reference"]["status"] == "findings"
    assert targets["production_status_reference"]["status"] == "findings"


def test_fixture_stale_archive_tuple_cancelled_roadmap_and_mulgae_schema_skip(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "plugins/aquarium/references/tool-catalog.md",
        "# Tool Catalog\n\nDownload podway-0.2.19-aarch64-apple-darwin.tar.gz.\n",
    )

    result = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "mulgae",
        "--mode",
        "post-change",
        "--previous-version",
        "0.2.19",
        "--previous-global-schema",
        "v12",
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"
    stale = report["checks"]["stale_reference_scan"]
    assert stale["status"] == "findings"
    matches_by_path: dict[str, set[str]] = {}
    for item in stale["matches"]:
        matches_by_path.setdefault(item["path"], set()).add(item["token"])

    assert "0.2.19" in matches_by_path["plugins/aquarium/references/tool-catalog.md"]
    assert (
        "(0, 2, 19)"
        in matches_by_path["plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"]
    )
    assert "docs/roadmap/README.md" not in matches_by_path
    assert "tests/vm/recipes/mulgae_adoption.py" not in matches_by_path


def test_fixture_stale_version_tgz_archive_and_herdr_zcode_touchpoints(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "tests/vm/recipes/mulgae_payload.py",
        'ARCHIVE = "herdr-zcode-0.2.0.tgz"\nNEWER = "herdr-zcode-0.2.0.1.tgz"\n',
    )

    result = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "herdr-zcode",
        "--mode",
        "post-change",
        "--previous-version",
        "0.2.0",
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "findings"

    vm_paths = {
        row["path"]
        for row in report["checks"]["touchpoint_coverage"]["categories"]["vm_suites"][
            "files"
        ]
    }
    assert "tests/vm/recipes/mulgae_payload.py" in vm_paths
    assert "tests/vm/host_bundle.py" in vm_paths
    test_paths = {
        row["path"]
        for row in report["checks"]["touchpoint_coverage"]["categories"][
            "tests_and_compat"
        ]["files"]
    }
    assert "tests/unit/test_vm_host_bundle_unit.py" in test_paths

    payload_matches = [
        item
        for item in report["checks"]["stale_reference_scan"]["matches"]
        if item["path"] == "tests/vm/recipes/mulgae_payload.py"
    ]
    assert len(payload_matches) == 1
    assert payload_matches[0]["line"] == 1
    assert payload_matches[0]["token"] == "0.2.0"


def test_corrupt_head_fails_closed_while_unborn_head_succeeds(tmp_path: Path) -> None:
    corrupt_head_repo = _make_aquarium_fixture(tmp_path, "corrupt-head")
    (corrupt_head_repo / ".git/HEAD").write_text(
        "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef\n", encoding="utf-8"
    )
    res_head = _run_auditor(
        "--repository",
        str(corrupt_head_repo),
        "--tool",
        "podway",
        "--mode",
        "post-change",
    )
    assert res_head.returncode == 2
    assert res_head.stderr == ""
    assert json.loads(res_head.stdout)["error"]["code"] == "git_command_failed"

    corrupt_ref_repo = _make_aquarium_fixture(tmp_path, "corrupt-ref")
    (corrupt_ref_repo / ".git/refs/heads/main").write_text(
        "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef\n", encoding="utf-8"
    )
    res_ref = _run_auditor(
        "--repository",
        str(corrupt_ref_repo),
        "--tool",
        "podway",
        "--mode",
        "post-change",
    )
    assert res_ref.returncode == 2
    assert res_ref.stderr == ""
    assert json.loads(res_ref.stdout)["error"]["code"] == "git_command_failed"

    unborn_repo = _make_aquarium_fixture(tmp_path, "unborn-head")
    (unborn_repo / ".git/refs/heads/main").unlink()
    res_unborn = _run_auditor(
        "--repository", str(unborn_repo), "--tool", "podway", "--mode", "post-change"
    )
    assert res_unborn.returncode == 0, res_unborn.stderr + res_unborn.stdout
    assert res_unborn.stderr == ""
    unborn_report = json.loads(res_unborn.stdout)
    assert (
        unborn_report["checks"]["touchpoint_coverage"]["resolved_base_commit"] is None
    )


def test_huge_int_manifest_json_returns_exit_2_json_error(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    (repo / "plugins/aquarium/.claude-plugin/plugin.json").write_text(
        '{"name": "aquarium", "version": "0.1.23", "huge": ' + ("9" * 5000) + "}\n",
        encoding="utf-8",
    )
    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 2
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert payload["error"]["code"] == "invalid_input"


def test_deeply_nested_manifest_json_returns_exit_2_json_error(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    depth = 1_000_000
    (repo / "plugins/aquarium/.claude-plugin/plugin.json").write_text(
        '{"name": "aquarium", "version": "0.1.23", "deep": '
        + ("[" * depth)
        + ("]" * depth)
        + "}\n",
        encoding="utf-8",
    )
    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 2
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert payload["error"]["code"] == "invalid_input"


def test_oversized_hex_constant_serialization_returns_exit_2_json_error(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    inspect_tools = repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
    inspect_tools.write_text(
        inspect_tools.read_text(encoding="utf-8")
        + f"\nPODWAY_MINIMUM_VERSION = 0x{'f' * 5000}\n",
        encoding="utf-8",
    )
    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 2
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert payload["error"]["code"] == "invalid_input"


def test_literal_pathspec_staged_filenames_do_not_break_git_checks(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    special_names = (":(bad", ":?foo")
    for name in special_names:
        _write_text(repo / name, "special pathspec fixture\n")
    _git(repo, "add", "--", *(f"./{name}" for name in special_names))

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "post-change"
    )
    assert result.returncode == 0, result.stderr + result.stdout
    assert result.stderr == ""
    report = json.loads(result.stdout)
    assert report["status"] == "ok"
    assert report["checks"]["ignored_runtime_leakage"]["status"] == "ok"
    assert report["checks"]["touchpoint_coverage"]["changed_files_total"] == len(
        special_names
    )


def test_fixture_zcode_combined_budget_is_advisory_only(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    valid_desc = "a" * 1_000
    for idx in range(21):
        _write_text(
            repo / f"plugins/aquarium/skills/extra-skill-{idx:02d}/SKILL.md",
            f'---\nname: extra-skill-{idx:02d}\ndescription: "{valid_desc}"\n---\n\nBody.\n',
        )

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["status"] == "ok"
    assert report["checks"]["skill_budgets"]["status"] == "ok"
    assert (
        report["checks"]["skill_budgets"]["combined_plugin_description_chars"] > 20_000
    )
    advisories = [
        item
        for item in report["findings"]
        if item["check"] == "skill_budgets" and item["severity"] == "advisory"
    ]
    assert len(advisories) == 1


def test_fixture_ast_unhashable_set_and_augassign_resolve_unknown(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py",
        textwrap.dedent(
            """\
            SCHEMA_VERSION = "aquarium-dev-setup-inspection.v29"
            CANONICAL_TRUSTED_SKILLS = ("use-podway",)
            CANONICAL_TRUSTED_SKILLS += ("use-mulgae",)
            OPTIONAL_CANONICAL_SKILLS = {["unhashable"]}
            """
        ),
    )

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 0, result.stderr + result.stdout
    report = json.loads(result.stdout)
    inspect_tools = report["ast_constants"]["inspect_tools"]
    assert inspect_tools["CANONICAL_TRUSTED_SKILLS"] == "unknown"
    assert inspect_tools["OPTIONAL_CANONICAL_SKILLS"] == "unknown"


def test_zero_write_and_zero_bytecode_behavior(tmp_path: Path) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    script_dir = AUDITOR.parent

    repo_before = _snapshot_tree(repo)
    script_before = _snapshot_tree(script_dir)

    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "post-change"
    )
    assert result.returncode == 0

    assert _snapshot_tree(repo) == repo_before
    assert _snapshot_tree(script_dir) == script_before
    assert not list(repo.rglob("__pycache__"))
    assert not list(repo.rglob("*.pyc"))
    assert not list(script_dir.rglob("__pycache__"))
    assert not list(script_dir.rglob("*.pyc"))


def test_collect_worktree_modified_files_uses_ignore_submodules_and_tracks_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    mod = _load_auditor_module()
    observed_args: list[list[str]] = []
    real_run_git = mod._run_git

    def _spy_run_git(repo_root: Path, args: list[str], **kwargs: Any) -> Any:
        observed_args.append(list(args))
        return real_run_git(repo_root, args, **kwargs)

    monkeypatch.setattr(mod, "_run_git", _spy_run_git)

    assert mod._collect_worktree_modified_files(repo) == set()
    assert observed_args and "--ignore-submodules=dirty" in observed_args[-1]

    _write_text(repo / "AGENTS.md", "# AGENTS.md\n\nDirty worktree edit.\n")
    _write_text(repo / "untracked-note.txt", "ignored by -uno\n")
    assert mod._collect_worktree_modified_files(repo) == {"AGENTS.md"}
    assert "--ignore-submodules=dirty" in observed_args[-1]

    _git(repo, "add", "AGENTS.md")
    assert mod._collect_worktree_modified_files(repo) == set()
    assert "--ignore-submodules=dirty" in observed_args[-1]


def test_run_git_injects_git_literal_pathspecs_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    mod = _load_auditor_module()
    captured_envs: list[dict[str, str]] = []
    real_subprocess_run = mod.subprocess.run

    def _spy_subprocess_run(*args: Any, **kwargs: Any) -> Any:
        env = kwargs.get("env")
        if isinstance(env, dict):
            captured_envs.append(dict(env))
        return real_subprocess_run(*args, **kwargs)

    monkeypatch.setattr(mod.subprocess, "run", _spy_subprocess_run)

    default_res = mod._run_git(repo, ["rev-parse", "--show-toplevel"])
    assert default_res.returncode == 0
    assert captured_envs
    assert all(env.get("GIT_LITERAL_PATHSPECS") == "1" for env in captured_envs)

    captured_envs.clear()
    disabled_res = mod._run_git(
        repo, ["rev-parse", "--show-toplevel"], literal_pathspecs=False
    )
    assert disabled_res.returncode == 0
    assert captured_envs
    assert all("GIT_LITERAL_PATHSPECS" not in env for env in captured_envs)


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"schema_version": "aquarium-tool-adoption-audit/v1", "bad": float("nan")},
        {"schema_version": "aquarium-tool-adoption-audit/v1", "bad": float("inf")},
        {"schema_version": "aquarium-tool-adoption-audit/v1", "bad": object()},
    ],
)
def test_main_json_fallback_rejects_non_strict_and_unserializable_payloads(
    bad_payload: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    mod = _load_auditor_module()
    monkeypatch.setattr(mod, "run_audit", lambda _argv=None: (0, bad_payload))

    exit_code = mod.main(["--repository", str(ROOT), "--tool", "podway"])
    captured = capsys.readouterr()
    assert exit_code == 2
    assert captured.err == ""

    def _reject_non_strict(token: str) -> Any:
        raise AssertionError(f"non-strict JSON constant emitted: {token}")

    parsed = json.loads(captured.out, parse_constant=_reject_non_strict)
    assert parsed["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert parsed["error"]["code"] == "invalid_input"


def test_non_finite_float_ast_constant_returns_exit_2_strict_json(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    inspect_tools = repo / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
    inspect_tools.write_text(
        inspect_tools.read_text(encoding="utf-8")
        + "\nPODWAY_MINIMUM_VERSION = 1e500\n",
        encoding="utf-8",
    )
    result = _run_auditor(
        "--repository", str(repo), "--tool", "podway", "--mode", "baseline"
    )
    assert result.returncode == 2
    assert result.stderr == ""

    def _reject_non_strict(token: str) -> Any:
        raise AssertionError(f"non-strict JSON constant emitted: {token}")

    payload = json.loads(result.stdout, parse_constant=_reject_non_strict)
    assert payload["schema_version"] == "aquarium-tool-adoption-audit/v1"
    assert payload["error"]["code"] == "invalid_input"


def test_post_change_detects_vm_host_suites_and_scenario_docs_stale_versions(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "tests/vm/host_suites.json",
        json.dumps(
            {
                "schema": "aquarium.vm-host-suites/v1",
                "suites": {
                    "sorage-adoption": {
                        "note": "sorage v0.1.6",
                        "manual": {
                            "scenario_document": "harness/tests/vm/recipes/scenarios/sorage-adoption.md"
                        },
                    },
                    "mulgae-adoption": {
                        "note": "mulgae v0.1.28 and herdr-zcode 0.2.0",
                        "manual": {
                            "scenario_document": "harness/tests/vm/recipes/scenarios/mulgae-adoption.md",
                            "required_scenarios": ["herdr-zcode-installation"],
                        },
                    },
                },
            },
            indent=2,
        )
        + "\n",
    )
    _write_text(
        repo / "tests/vm/recipes/scenarios/sorage-adoption.md",
        "# Sorage v0.1.6 installed adoption\n\nPin sorage-v0.1.6-darwin-arm64.\n",
    )
    _write_text(
        repo / "tests/vm/recipes/scenarios/squad-channel.md",
        "# Squad Channel\n\nRequires Sorage v0.1.6 and Podway v0.2.19.\n",
    )
    _write_text(
        repo / "tests/vm/recipes/scenarios/mulgae-adoption.md",
        "# Mulgae v0.1.28 and herdr-zcode installed adoption\n\n"
        "- mulgae@v0.1.28\n"
        "- herdr-zcode-0.2.0.tgz\n",
    )
    _write_text(
        repo / "tests/vm/recipes/scenarios/herdr-runtimes.md",
        "# Herdr runtime verification\n\nRequires herdr-zcode and ZCode Desktop >=3.18.2.\n",
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "add vm suites and scenario docs")

    sorage_res = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "sorage",
        "--mode",
        "post-change",
        "--previous-version",
        "0.1.6",
    )
    assert sorage_res.returncode == 0, sorage_res.stderr + sorage_res.stdout
    sorage_report = json.loads(sorage_res.stdout)
    assert sorage_report["status"] == "findings"
    sorage_vm = {
        row["path"]
        for row in sorage_report["checks"]["touchpoint_coverage"]["categories"][
            "vm_suites"
        ]["files"]
    }
    assert {
        "tests/vm/host_suites.json",
        "tests/vm/recipes/scenarios/sorage-adoption.md",
        "tests/vm/recipes/scenarios/squad-channel.md",
    }.issubset(sorage_vm)
    sorage_tests = {
        row["path"]
        for row in sorage_report["checks"]["touchpoint_coverage"]["categories"][
            "tests_and_compat"
        ]["files"]
    }
    assert "tests/unit/test_vm_host_bundle_unit.py" in sorage_tests
    sorage_stale_paths = {
        item["path"]
        for item in sorage_report["checks"]["stale_reference_scan"]["matches"]
    }
    assert {
        "tests/vm/host_suites.json",
        "tests/vm/recipes/scenarios/sorage-adoption.md",
        "tests/vm/recipes/scenarios/squad-channel.md",
    }.issubset(sorage_stale_paths)

    mulgae_res = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "mulgae",
        "--mode",
        "post-change",
        "--previous-version",
        "0.1.28",
    )
    assert mulgae_res.returncode == 0, mulgae_res.stderr + mulgae_res.stdout
    mulgae_report = json.loads(mulgae_res.stdout)
    assert mulgae_report["status"] == "findings"
    mulgae_stale_paths = {
        item["path"]
        for item in mulgae_report["checks"]["stale_reference_scan"]["matches"]
    }
    assert {
        "tests/vm/host_suites.json",
        "tests/vm/recipes/scenarios/mulgae-adoption.md",
    }.issubset(mulgae_stale_paths)

    herdr_res = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "herdr-zcode",
        "--mode",
        "post-change",
        "--previous-version",
        "0.2.0",
    )
    assert herdr_res.returncode == 0, herdr_res.stderr + herdr_res.stdout
    herdr_report = json.loads(herdr_res.stdout)
    assert herdr_report["status"] == "findings"
    herdr_vm = {
        row["path"]
        for row in herdr_report["checks"]["touchpoint_coverage"]["categories"][
            "vm_suites"
        ]["files"]
    }
    assert {
        "tests/vm/host_suites.json",
        "tests/vm/recipes/scenarios/mulgae-adoption.md",
        "tests/vm/recipes/scenarios/herdr-runtimes.md",
    }.issubset(herdr_vm)
    herdr_stale_paths = {
        item["path"]
        for item in herdr_report["checks"]["stale_reference_scan"]["matches"]
    }
    assert {
        "tests/vm/host_suites.json",
        "tests/vm/recipes/scenarios/mulgae-adoption.md",
    }.issubset(herdr_stale_paths)

    mod = _load_auditor_module()
    assert (
        "tests/unit/test_adaptive_native_runtime_v3_unit.py"
        in mod.build_tool_touchpoints("podway")["tests_and_compat"]
    )
    assert (
        "tests/unit/test_inspect_review_target_unit.py"
        not in mod.build_tool_touchpoints("dolgorae")["tests_and_compat"]
    )


def test_r6_touchpoints_matrix_and_stale_reference_regressions(tmp_path: Path) -> None:
    mod = _load_auditor_module()

    expected_sorage_contracts = {
        "plugins/aquarium/skills/dev-setup-bundle/SKILL.md",
        "plugins/aquarium/skills/dev-setup-bundle/references/manifest.md",
    }
    expected_mulgae_contracts = {
        "plugins/aquarium/assets/podway/procedures/aquarium-goal-default-v3.yaml",
        "plugins/aquarium/assets/podway/procedures/aquarium-task-default-v3.yaml",
        "plugins/aquarium/assets/podway/procedures/aquarium-validation-default-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/common-epic-goal-v3.fragment.yaml",
        "plugins/aquarium/assets/adaptive/reusable/common-epic-validation-v3.fragment.yaml",
        "plugins/aquarium/assets/adaptive/reusable/epic-handler-goal-default-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/epic-handler-validation-default-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/epic-squad-goal-default-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/epic-squad-validation-default-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/technical-review-v3.fragment.json",
    }
    expected_podway_contracts = {
        "plugins/aquarium/skills/task-handler/SKILL.md",
        "plugins/aquarium/skills/task-handler/references/contract-and-resume.md",
        "plugins/aquarium/references/agent-orchestration.md",
    }
    expected_haepari_vm_suites = {
        "tests/vm/recipes/mulgae_adoption.py",
    }

    assert expected_sorage_contracts.issubset(
        set(mod.build_tool_touchpoints("sorage")["contracts_and_skills"])
    )
    assert expected_mulgae_contracts.issubset(
        set(mod.build_tool_touchpoints("mulgae")["contracts_and_skills"])
    )
    assert expected_podway_contracts.issubset(
        set(mod.build_tool_touchpoints("podway")["contracts_and_skills"])
    )
    assert expected_haepari_vm_suites.issubset(
        set(mod.build_tool_touchpoints("haepari")["vm_suites"])
    )

    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup-bundle/SKILL.md",
        textwrap.dedent(
            """\
            ---
            name: dev-setup-bundle
            description: "Bundle setup fixture skill."
            ---

            Only compatible `v0.1.6+` storage admits native Sorage doctor checks.
            """
        ),
    )
    _write_text(
        repo / "plugins/aquarium/skills/dev-setup-bundle/references/manifest.md",
        "# Manifest\n\n`sorage_project_slug` selects Sorage `v0.1.6+`.\n",
    )
    _write_text(
        repo
        / "plugins/aquarium/assets/podway/procedures/aquarium-goal-default-v3.yaml",
        "notes:\n  - Check the exact Mulgae 0.1.28 contract for Mulgae.\n",
    )
    _write_text(
        repo
        / "plugins/aquarium/assets/adaptive/reusable/technical-review-v3.fragment.json",
        json.dumps(
            {"instructions": ["Check the exact Mulgae 0.1.28 contract for Mulgae."]},
            indent=2,
        )
        + "\n",
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "add sorage bundle and mulgae v3 asset fixtures")

    sorage_res = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "sorage",
        "--mode",
        "post-change",
        "--previous-version",
        "0.1.6",
    )
    assert sorage_res.returncode == 0, sorage_res.stderr + sorage_res.stdout
    sorage_report = json.loads(sorage_res.stdout)
    assert sorage_report["status"] == "findings"
    sorage_stale = {
        item["path"]
        for item in sorage_report["checks"]["stale_reference_scan"]["matches"]
    }
    assert expected_sorage_contracts.issubset(sorage_stale)

    mulgae_res = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "mulgae",
        "--mode",
        "post-change",
        "--previous-version",
        "0.1.28",
    )
    assert mulgae_res.returncode == 0, mulgae_res.stderr + mulgae_res.stdout
    mulgae_report = json.loads(mulgae_res.stdout)
    assert mulgae_report["status"] == "findings"
    mulgae_stale = {
        item["path"]
        for item in mulgae_report["checks"]["stale_reference_scan"]["matches"]
    }
    assert {
        "plugins/aquarium/assets/podway/procedures/aquarium-goal-default-v3.yaml",
        "plugins/aquarium/assets/adaptive/reusable/technical-review-v3.fragment.json",
    }.issubset(mulgae_stale)


def test_fixture_roadmap_archive_monotonic_ids_and_stale_exclusion(
    tmp_path: Path,
) -> None:
    repo = _make_aquarium_fixture(tmp_path)
    _write_text(
        repo / "docs/roadmap/README.md",
        "# Roadmap\n\n## EPIC-045: Active\n\n**Status:** `Planned`\n\n| TASK-210 | Keep | Active | Planned | — |\n",
    )
    _write_text(
        repo / "docs/roadmap/archive/README.md",
        "# Roadmap Archive\n\n## EPIC-058: Archived\n\n**Status:** `Completed`\n\n| TASK-281 | Old Podway v0.2.19 | Done | Completed | — |\n",
    )
    _git(repo, "add", "docs/roadmap/README.md", "docs/roadmap/archive/README.md")
    _git(repo, "commit", "-qm", "add archived roadmap ids")

    result = _run_auditor(
        "--repository",
        str(repo),
        "--tool",
        "podway",
        "--mode",
        "post-change",
        "--previous-version",
        "0.2.19",
    )
    assert result.returncode == 0, result.stderr + result.stdout
    report = json.loads(result.stdout)
    assert report["roadmap"]["max_epic_number"] == 58
    assert report["roadmap"]["next_epic_id"] == "EPIC-059"
    assert report["roadmap"]["max_task_number"] == 281
    assert report["roadmap"]["next_task_id"] == "TASK-282"
    stale = report["checks"]["stale_reference_scan"]
    assert "docs/roadmap/archive/" in stale["excluded_paths"]
    assert all(
        item["path"] != "docs/roadmap/archive/README.md" for item in stale["matches"]
    )


def test_closed_nine_tool_catalog_rejects_pre_wave4b_conduits(
    tmp_path: Path,
) -> None:
    assert len(ALL_TOOLS) == 9
    repo = _make_aquarium_fixture(tmp_path)
    for conduit in ("tide", "tether", "airlock", "gul"):
        result = _run_auditor("--repository", str(repo), "--tool", conduit)
        assert result.returncode == 2
        assert result.stderr == ""
        assert json.loads(result.stdout)["error"]["code"] == "unsupported_tool"


@pytest.mark.parametrize(
    "skill_name",
    ("release-handler", "tool-adoption", "new-feature", "task-commit", "task-close"),
)
def test_epic070_modified_skills_stay_within_structural_budgets(
    skill_name: str,
) -> None:
    raw = (ROOT / f"plugins/aquarium/skills/{skill_name}/SKILL.md").read_text(
        encoding="utf-8"
    )
    parts = raw.split("---", 2)
    assert len(parts) == 3, f"{skill_name} missing YAML frontmatter"
    frontmatter, body = parts[1], parts[2].lstrip("\n")
    desc_lines = [
        line for line in frontmatter.splitlines() if line.startswith("description:")
    ]
    assert len(desc_lines) == 1, f"{skill_name} missing description field"
    desc = desc_lines[0].split(":", 1)[1].strip().strip('"')
    max_desc = 1_024 if "disable-model-invocation: true" in frontmatter else 240
    assert len(desc) <= max_desc, (
        f"{skill_name} description is {len(desc)} chars (>{max_desc})"
    )
    body_bytes = len(body.encode("utf-8"))
    assert body_bytes < 24_000, f"{skill_name} body is {body_bytes} B (>=24000)"
