"""Offline black-box E2E verification for four-host Aquarium plugin packaging."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PLUGIN_ROOT = ROOT / "plugins/aquarium"
MANIFEST_CLI = ROOT / "plugins/aquarium/tools/aquarium-status/plugin_manifest.py"
MAX_SKILL_BODY_BYTES = 24_000
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)


def _load_candidate_artifact():
    spec = importlib.util.spec_from_file_location(
        "aquarium_e2e_candidate_artifact", ROOT / "tests/vm/candidate_artifact.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _ignore_untracked_runtime(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in {"__pycache__", ".omc", ".pytest_cache"}}


def _build_disposable_package_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "package-repo"
    repo.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.name", "Packaging Fixture"],
        ["config", "user.email", "packaging@example.invalid"],
    ):
        subprocess.run(["git", "-C", str(repo), *args], check=True)

    shutil.copytree(ROOT / ".agents/plugins", repo / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", repo / ".claude-plugin")
    shutil.copytree(
        PLUGIN_ROOT,
        repo / "plugins/aquarium",
        ignore=_ignore_untracked_runtime,
    )
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    commit_env = os.environ.copy()
    commit_env["GIT_AUTHOR_DATE"] = "2026-12-03T00:00:00Z"
    commit_env["GIT_COMMITTER_DATE"] = "2026-12-03T00:00:00Z"
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-qm", "package snapshot"],
        check=True,
        env=commit_env,
    )
    sha = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    # Ensure semver prerelease identifier is never an invalid leading-zero numeric token.
    if sha[:12].isdigit() and sha.startswith("0"):
        commit_env["GIT_COMMITTER_DATE"] = "2026-12-03T00:00:01Z"
        subprocess.run(
            ["git", "-C", str(repo), "commit", "--amend", "-qm", "package snapshot"],
            check=True,
            env=commit_env,
        )
        sha = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
        ).strip()
    return repo, sha


def _make_roadmap_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "roadmap-repo"
    repo.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "--local", "user.name", "Roadmap User"],
        ["config", "--local", "user.email", "roadmap@example.invalid"],
    ):
        subprocess.run(["git", "-C", str(repo), *args], check=True)
    roadmap = repo / "docs/roadmap/README.md"
    roadmap.parent.mkdir(parents=True)
    roadmap.write_text("| TASK-1 | In Progress |\n", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(repo), "add", "docs/roadmap/README.md"], check=True
    )
    return repo


def _run_staged_hook(
    command_template: str,
    *,
    plugin_root: Path,
    env_var: str | None,
    payload: dict[str, Any],
) -> subprocess.CompletedProcess[str]:
    command = (
        command_template.replace(f"${{{env_var}}}", str(plugin_root))
        if env_var
        else command_template
    )
    argv = shlex.split(command)
    if argv and argv[0] == "python3":
        argv[0] = sys.executable
    return subprocess.run(
        argv,
        cwd=str(plugin_root),
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )


def _skill_body_bytes(skill_md: Path) -> int:
    text = skill_md.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    assert match is not None, f"missing YAML frontmatter: {skill_md}"
    return len(text[match.end() :].encode("utf-8"))


def test_four_host_staged_packages_skill_bodies_and_hooks_cli(tmp_path: Path) -> None:
    builder = _load_candidate_artifact()
    repo, sha = _build_disposable_package_repo(tmp_path)
    roadmap_repo = _make_roadmap_repo(tmp_path)

    staged_roots: dict[str, Path] = {}
    for host in builder.SUPPORTED_HOSTS:
        out_dir = tmp_path / f"staged-{host}"
        out_dir.mkdir()
        receipt = builder.build_host(repo, sha, out_dir, host)
        assert receipt["artifact_kind"] == f"{host}-plugin"
        assert receipt["development_version"].endswith(f"-dev.{sha[:12]}")
        staged_roots[host] = out_dir / receipt["artifact_path"]

        plugin_dir = (
            staged_roots[host]
            if host == "agy"
            else staged_roots[host] / "plugins/aquarium"
        )
        manifest_check = subprocess.run(
            [sys.executable, "-B", "-I", str(MANIFEST_CLI), str(plugin_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert manifest_check.returncode == 0, manifest_check.stderr
        resolved = json.loads(manifest_check.stdout)
        assert resolved["name"] == "aquarium"
        assert resolved["version"].endswith(f"-dev.{sha[:12]}")
        assert resolved["manifests"] == [builder.HOST_MANIFEST_BY_HOST[host]]

    # Verify staged Claude package carries hosts/claude/agents/*.md + adapter.md,
    # while agy, codex, and zcode exclude hosts/claude/ and all 4 omit root agents/.
    expected_claude_agents = (
        "hosts/claude/agents/evaluator.md",
        "hosts/claude/agents/operator.md",
        "hosts/claude/agents/support-operator.md",
        "hosts/claude/agents/subagent-reviewer.md",
        "hosts/claude/adapter.md",
    )
    claude_plugin_staged = staged_roots["claude"] / "plugins/aquarium"
    for rel in expected_claude_agents:
        assert (claude_plugin_staged / rel).is_file(), (
            f"missing in claude bundle: {rel}"
        )
    assert not (claude_plugin_staged / "agents").exists()

    for host in ("agy", "codex", "zcode"):
        plugin_dir = (
            staged_roots[host]
            if host == "agy"
            else staged_roots[host] / "plugins/aquarium"
        )
        assert not (plugin_dir / "hosts/claude").exists(), (
            f"foreign hosts/claude leaked into {host} bundle"
        )
        assert not (plugin_dir / "agents").exists(), (
            f"forbidden root agents/ present in {host} bundle"
        )

    # Check all 33 skills stay strictly under 24,000 decimal body bytes in staged AGY output.
    agy_plugin = staged_roots["agy"]
    skill_files = sorted((agy_plugin / "skills").glob("*/SKILL.md"))
    assert len(skill_files) == 33
    for skill_md in skill_files:
        body_bytes = _skill_body_bytes(skill_md)
        assert body_bytes < MAX_SKILL_BODY_BYTES, (
            f"{skill_md.parent.name} body is {body_bytes} B (>= {MAX_SKILL_BODY_BYTES})"
        )

    # Verify AGY root hooks.json allow/deny behavior directly via staged command.
    agy_hooks = json.loads((agy_plugin / "hooks.json").read_text(encoding="utf-8"))
    agy_command = agy_hooks["aquarium-task-commit-gate"]["PreToolUse"][0]["hooks"][0][
        "command"
    ]
    agy_deny = _run_staged_hook(
        agy_command,
        plugin_root=agy_plugin,
        env_var=None,
        payload={
            "toolCall": {
                "name": "run_command",
                "args": {
                    "CommandLine": "git commit -m 'direct'",
                    "Cwd": str(roadmap_repo),
                },
            }
        },
    )
    assert agy_deny.returncode == 0, agy_deny.stderr
    assert agy_deny.stderr == ""
    decision = json.loads(agy_deny.stdout)
    assert decision["decision"] == "deny"
    assert "$aquarium:task-commit" in decision["reason"]

    agy_allow = _run_staged_hook(
        agy_command,
        plugin_root=agy_plugin,
        env_var=None,
        payload={
            "toolCall": {
                "name": "run_command",
                "args": {
                    "CommandLine": "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m 'gated'",
                    "Cwd": str(roadmap_repo),
                },
            }
        },
    )
    assert agy_allow.returncode == 0
    assert agy_allow.stdout == ""
    assert agy_allow.stderr == ""

    # Verify Claude, Codex, and ZCode staged host hooks allow/deny behavior.
    host_hooks = (
        ("claude", "hosts/claude/hooks.json", "CLAUDE_PLUGIN_ROOT"),
        ("codex", "hosts/codex/hooks.json", "PLUGIN_ROOT"),
        ("zcode", "hosts/zcode/hooks.json", "ZCODE_PLUGIN_ROOT"),
    )
    for host, hook_rel, env_var in host_hooks:
        plugin_dir = staged_roots[host] / "plugins/aquarium"
        hook_doc = json.loads((plugin_dir / hook_rel).read_text(encoding="utf-8"))
        command = hook_doc["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        assert f"${{{env_var}}}" in command

        denied = _run_staged_hook(
            command,
            plugin_root=plugin_dir,
            env_var=env_var,
            payload={
                "tool_input": {"command": "git commit -m 'direct'"},
                "cwd": str(roadmap_repo),
            },
        )
        assert denied.returncode == 0, denied.stderr
        assert denied.stderr == ""
        parsed = json.loads(denied.stdout)
        assert parsed["hookSpecificOutput"]["permissionDecision"] == "deny"

        allowed = _run_staged_hook(
            command,
            plugin_root=plugin_dir,
            env_var=env_var,
            payload={
                "tool_input": {
                    "command": "AQUARIUM_COMMIT_GATE=task-commit-v1 git commit -m 'gated'"
                },
                "cwd": str(roadmap_repo),
            },
        )
        assert allowed.returncode == 0, allowed.stderr
        assert allowed.stdout == ""
        assert allowed.stderr == ""

    # Run live native strict CLI validators on staged packages when binaries are installed.
    if shutil.which("agy") is not None:
        agy_val = subprocess.run(
            ["agy", "plugin", "validate", "--strict", "--json", str(agy_plugin)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert agy_val.returncode == 0, agy_val.stderr + agy_val.stdout
        agy_report = json.loads(agy_val.stdout)
        assert agy_report["findings"] == []
        assert agy_report["components"]["skills"] == 33
        assert agy_report["components"]["hooks"] == 1
        assert agy_report["components"]["rules"] == 1

    if shutil.which("claude") is not None:
        claude_market = staged_roots["claude"]
        claude_plugin = claude_market / "plugins/aquarium"
        for target in (claude_market, claude_plugin):
            res = subprocess.run(
                ["claude", "plugin", "validate", "--strict", "--json", str(target)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert res.returncode == 0, res.stderr + res.stdout
            report = json.loads(res.stdout)
            assert report["success"] is True
            assert report["manifest"]["errors"] == []
            assert report["manifest"]["warnings"] == []
            assert report["advice"] == []
            if target == claude_plugin:
                assert sorted(report["provides"]["agents"]) == [
                    "aquarium:evaluator",
                    "aquarium:operator",
                    "aquarium:subagent-reviewer",
                    "aquarium:support-operator",
                ]

        dir_res = subprocess.run(
            [
                "claude",
                "plugin",
                "validate",
                "--profile",
                "directory",
                "--strict",
                "--json",
                str(claude_plugin),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert dir_res.returncode == 0, dir_res.stderr + dir_res.stdout
        dir_report = json.loads(dir_res.stdout)
        assert dir_report["success"] is True
        assert dir_report["directory"]["findings"] == []

    if shutil.which("zcode") is not None:
        zcode_market = staged_roots["zcode"]
        zcode_plugin = zcode_market / "plugins/aquarium"
        zcode_env = os.environ.copy()
        zcode_env["ZCODE_STORAGE_DIR"] = str(tmp_path / "zcode-storage")
        for target in (zcode_plugin, zcode_market / ".claude-plugin/marketplace.json"):
            res = subprocess.run(
                ["zcode", "plugins", "validate", "--json", str(target)],
                capture_output=True,
                text=True,
                check=False,
                env=zcode_env,
            )
            assert res.returncode == 0, res.stderr + res.stdout
            zreport = json.loads(res.stdout)
            assert zreport["ok"] is True
            assert zreport["diagnostics"] == []


def test_unified_source_root_passes_available_native_strict_validators(
    tmp_path: Path,
) -> None:
    if shutil.which("agy") is not None:
        res = subprocess.run(
            ["agy", "plugin", "validate", "--strict", "--json", str(PLUGIN_ROOT)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr + res.stdout
        report = json.loads(res.stdout)
        assert report["findings"] == []
        assert report["components"]["skills"] == 33
        assert report["components"]["hooks"] == 1
        assert report["components"]["rules"] == 1

    if shutil.which("claude") is not None:
        for args in (
            ["claude", "plugin", "validate", "--strict", "--json", str(PLUGIN_ROOT)],
            [
                "claude",
                "plugin",
                "validate",
                "--profile",
                "directory",
                "--strict",
                "--json",
                str(PLUGIN_ROOT),
            ],
            ["claude", "plugin", "validate", "--strict", "--json", str(ROOT)],
        ):
            res = subprocess.run(args, capture_output=True, text=True, check=False)
            assert res.returncode == 0, res.stderr + res.stdout
            report = json.loads(res.stdout)
            assert report["success"] is True
            assert report["manifest"]["errors"] == []
            assert report["manifest"]["warnings"] == []

    if shutil.which("zcode") is not None:
        zcode_env = os.environ.copy()
        zcode_env["ZCODE_STORAGE_DIR"] = str(tmp_path / "zcode-storage-unified")
        for target in (PLUGIN_ROOT, ROOT / ".claude-plugin/marketplace.json"):
            res = subprocess.run(
                ["zcode", "plugins", "validate", "--json", str(target)],
                capture_output=True,
                text=True,
                check=False,
                env=zcode_env,
            )
            assert res.returncode == 0, res.stderr + res.stdout
            zreport = json.loads(res.stdout)
            assert zreport["ok"] is True
            assert zreport["diagnostics"] == []
