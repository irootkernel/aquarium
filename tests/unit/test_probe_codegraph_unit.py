from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PROBE_PATH = REPO_ROOT / "plugins/aquarium/shared/probe_codegraph.py"


def _load_probe() -> Any:
    spec = importlib.util.spec_from_file_location(
        "aquarium_test_probe_codegraph", PROBE_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


probe = _load_probe()


def _init_git_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=str(repo),
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"], cwd=str(repo), check=True
    )


def _write_fake_codegraph(path: Path, body: str) -> Path:
    path.write_text(f"#!/usr/bin/env python3\n{body}\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def test_probe_env_forces_telemetry_off_without_mutating_input() -> None:
    base = {"PATH": "/usr/bin", "DO_NOT_TRACK": "0", "CODEGRAPH_TELEMETRY": "1"}
    env = probe.probe_env(base)
    assert env["DO_NOT_TRACK"] == "1"
    assert env["CODEGRAPH_TELEMETRY"] == "0"
    assert env["PATH"] == "/usr/bin"
    assert base["DO_NOT_TRACK"] == "0"
    assert base["CODEGRAPH_TELEMETRY"] == "1"


def test_probe_cli_absent(tmp_path: Path) -> None:
    assert probe.probe_cli(env={"PATH": str(tmp_path)}) == {
        "status": "not_installed",
        "version": None,
        "path": None,
    }


def test_probe_cli_observed_checks_env_and_neutral_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    recorded: dict[str, Any] = {}
    exe = tmp_path / "codegraph"
    exe.write_text("", encoding="utf-8")

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        recorded["cmd"] = cmd
        recorded["cwd"] = kwargs.get("cwd")
        recorded["env"] = kwargs.get("env")
        return subprocess.CompletedProcess(
            cmd, 0, "codegraph v1.2.3-rc.1+build.4\n", ""
        )

    monkeypatch.setattr(probe.subprocess, "run", fake_run)
    result = probe.probe_cli(executable=str(exe), timeout=2.5, env={"PATH": "/bin"})
    assert result == {
        "status": "observed",
        "version": "v1.2.3-rc.1+build.4",
        "path": str(exe.absolute()),
    }
    assert recorded["cmd"] == [str(exe.absolute()), "version"]
    assert recorded["cwd"] == "/"
    assert recorded["env"]["DO_NOT_TRACK"] == "1"
    assert recorded["env"]["CODEGRAPH_TELEMETRY"] == "0"


@pytest.mark.parametrize(
    ("effect", "expected_status", "expected_reason"),
    [
        (subprocess.TimeoutExpired(["cg", "version"], 1.0), "timeout", "timeout"),
        (OSError("SECRET_PATH"), "execution_failed", "execution_failed"),
        (
            subprocess.CompletedProcess(["cg", "version"], 2, "", "SECRET_STDERR"),
            "nonzero_exit",
            "nonzero_exit",
        ),
        (
            subprocess.CompletedProcess(["cg", "version"], 0, "not-a-version\n", ""),
            "invalid_version_response",
            "invalid_version_response",
        ),
    ],
)
def test_probe_cli_failure_modes_hide_raw_details(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    effect: Any,
    expected_status: str,
    expected_reason: str,
) -> None:
    exe = tmp_path / "codegraph"
    exe.write_text("", encoding="utf-8")

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if isinstance(effect, Exception):
            raise effect
        return effect

    monkeypatch.setattr(probe.subprocess, "run", fake_run)
    result = probe.probe_cli(executable=str(exe), timeout=1.0)
    assert result["status"] == expected_status
    assert result["reason"] == expected_reason
    assert result["version"] is None
    assert "SECRET_" not in json.dumps(result)


def test_probe_mcp_all_four_hosts_configured_and_no_secret_leak(tmp_path: Path) -> None:
    # agy
    agy_cfg = tmp_path / ".gemini/config/mcp_config.json"
    agy_cfg.parent.mkdir(parents=True)
    agy_cfg.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "codegraph": {
                        "command": "codegraph",
                        "args": ["serve", "--mcp", "--no-telemetry"],
                        "env": {"DO_NOT_TRACK": "1", "API_KEY": "SECRET_AGY"},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    agy_res = probe.probe_mcp("agy", env={}, home=tmp_path)
    assert agy_res == {
        "status": "configured",
        "host": "agy",
        "scope": "global",
        "do_not_track_env": True,
    }
    assert "SECRET_AGY" not in json.dumps(agy_res)

    # claude (global and CLAUDE_CONFIG_DIR + project override)
    claude_dir = tmp_path / "claude-cfg"
    claude_dir.mkdir()
    repo = tmp_path / "repo"
    (claude_dir / ".claude.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "codegraph": {
                        "command": "codegraph",
                        "args": ["serve", "--mcp", "--no-telemetry"],
                    }
                },
                "projects": {
                    str(repo): {
                        "mcpServers": {
                            "codegraph": {
                                "command": "codegraph",
                                "args": ["serve", "--mcp"],
                                "env": {"TOKEN": "SECRET_CLAUDE"},
                            }
                        }
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    claude_global = probe.probe_mcp(
        "claude", env={"CLAUDE_CONFIG_DIR": str(claude_dir)}, home=tmp_path
    )
    assert claude_global == {
        "status": "degraded",
        "host": "claude",
        "scope": "global",
        "reason": "telemetry_not_disabled",
        "do_not_track_env": False,
    }
    claude_project = probe.probe_mcp(
        "claude",
        env={"CLAUDE_CONFIG_DIR": str(claude_dir)},
        home=tmp_path,
        repo=repo,
    )
    assert claude_project == {
        "status": "degraded",
        "host": "claude",
        "scope": "project",
        "reason": "telemetry_not_disabled",
        "do_not_track_env": False,
    }
    assert "SECRET_CLAUDE" not in json.dumps(claude_project)

    # codex
    codex_dir = tmp_path / "codex-home"
    codex_dir.mkdir()
    (codex_dir / "config.toml").write_text(
        '[mcp_servers.codegraph]\ncommand = "codegraph"\n'
        'args = ["serve", "--mcp", "--no-telemetry"]\n'
        '[mcp_servers.codegraph.env]\nDO_NOT_TRACK = "1"\nSECRET = "SECRET_CODEX"\n',
        encoding="utf-8",
    )
    codex_res = probe.probe_mcp(
        "codex", env={"CODEX_HOME": str(codex_dir)}, home=tmp_path
    )
    assert codex_res == {
        "status": "configured",
        "host": "codex",
        "scope": "global",
        "do_not_track_env": True,
    }
    assert "SECRET_CODEX" not in json.dumps(codex_res)

    # zcode (double /cli avoidance)
    zcode_cli = tmp_path / "zcode-store/cli"
    zcode_cli.mkdir(parents=True)
    (zcode_cli / "config.json").write_text(
        json.dumps(
            {
                "mcp": {
                    "servers": {
                        "codegraph": {
                            "command": "codegraph",
                            "args": ["serve", "--mcp", "--no-telemetry"],
                            "env": {"DO_NOT_TRACK": "0"},
                        }
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    zcode_res = probe.probe_mcp(
        "zcode", env={"ZCODE_STORAGE_DIR": str(zcode_cli)}, home=tmp_path
    )
    assert zcode_res == {
        "status": "degraded",
        "host": "zcode",
        "scope": "global",
        "reason": "telemetry_not_disabled",
        "do_not_track_env": False,
    }


def test_probe_mcp_claude_project_configured_does_not_mask_degraded_global(
    tmp_path: Path,
) -> None:
    claude_dir = tmp_path / "claude-cfg"
    claude_dir.mkdir()
    repo = tmp_path / "repo"
    (claude_dir / ".claude.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "codegraph": {
                        "command": "codegraph",
                        "args": ["serve", "--mcp"],
                    }
                },
                "projects": {
                    str(repo): {
                        "mcpServers": {
                            "codegraph": {
                                "command": "codegraph",
                                "args": ["serve", "--mcp", "--no-telemetry"],
                                "env": {"DO_NOT_TRACK": "1"},
                            }
                        }
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    res = probe.probe_mcp(
        "claude",
        env={"CLAUDE_CONFIG_DIR": str(claude_dir)},
        home=tmp_path,
        repo=repo,
    )
    assert res == {
        "status": "degraded",
        "host": "claude",
        "scope": "global",
        "reason": "telemetry_not_disabled",
        "do_not_track_env": False,
    }


def test_probe_mcp_rejects_symlinked_ancestor_dir(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "mcp_config.json").write_text(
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
    home = tmp_path / "home"
    (home / ".gemini").mkdir(parents=True)
    (home / ".gemini/config").symlink_to(outside)
    assert probe.probe_mcp("agy", env={}, home=home) == {
        "status": "degraded",
        "host": "agy",
        "reason": "symlink_rejected",
        "do_not_track_env": None,
    }

    zcode_home = tmp_path / "zhome"
    (zcode_home / ".zcode").mkdir(parents=True)
    (zcode_home / ".zcode/cli").symlink_to(outside)
    assert probe.probe_mcp("zcode", env={}, home=zcode_home)["reason"] == (
        "symlink_rejected"
    )


def test_probe_mcp_absent_degraded_symlink_and_malformed(tmp_path: Path) -> None:
    # absent
    assert probe.probe_mcp("agy", env={}, home=tmp_path) == {
        "status": "not_registered",
        "host": "agy",
        "do_not_track_env": None,
    }

    # unexpected args with --no-telemetry
    agy_cfg = tmp_path / ".gemini/config/mcp_config.json"
    agy_cfg.parent.mkdir(parents=True)
    agy_cfg.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "codegraph": {
                        "command": "codegraph",
                        "args": ["serve", "--no-telemetry"],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    assert probe.probe_mcp("agy", env={}, home=tmp_path) == {
        "status": "degraded",
        "host": "agy",
        "scope": "global",
        "reason": "unexpected_mcp_args",
        "do_not_track_env": False,
    }

    # symlink rejected via os.lstat()
    real_cfg = tmp_path / "real.json"
    real_cfg.write_text("{}", encoding="utf-8")
    link_codex = tmp_path / "codex-sym"
    link_codex.mkdir()
    (link_codex / "config.toml").symlink_to(real_cfg)
    assert (
        probe.probe_mcp("codex", env={"CODEX_HOME": str(link_codex)}, home=tmp_path)[
            "reason"
        ]
        == "symlink_rejected"
    )

    # malformed JSON / TOML
    agy_cfg.write_text("{not-json", encoding="utf-8")
    assert probe.probe_mcp("agy", env={}, home=tmp_path)["reason"] == "malformed_config"

    bad_codex = tmp_path / "codex-bad"
    bad_codex.mkdir()
    (bad_codex / "config.toml").write_text("[[[invalid", encoding="utf-8")
    assert (
        probe.probe_mcp("codex", env={"CODEX_HOME": str(bad_codex)}, home=tmp_path)[
            "reason"
        ]
        == "malformed_config"
    )


def test_probe_install_markers_clean_detected_and_symlink_rejected(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
    assert probe.probe_install_markers(repo) == {"status": "clean", "files": []}

    (repo / "CLAUDE.md").write_text("<!-- CODEGRAPH_START -->\n", encoding="utf-8")
    assert probe.probe_install_markers(repo) == {
        "status": "degraded",
        "reason": "upstream_install_marker_detected",
        "files": ["CLAUDE.md"],
    }

    target = tmp_path / "outside.md"
    target.write_text("# Outside\n", encoding="utf-8")
    (repo / "GEMINI.md").symlink_to(target)
    res = probe.probe_install_markers(repo)
    assert res["status"] == "degraded"
    assert res["files"] == ["CLAUDE.md"]
    assert res["unreadable_files"] == ["GEMINI.md"]


def test_probe_repository_not_initialized(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_git_repo(repo)
    assert probe.probe_repository(repo) == {
        "status": "not_initialized",
        "initialized": False,
        "ignored": None,
        "tracked_files": [],
        "index": None,
    }


def test_probe_repository_ready_and_degraded_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    _init_git_repo(repo)
    (repo / ".gitignore").write_text(".codegraph/\n", encoding="utf-8")
    (repo / ".codegraph").mkdir()
    exe = tmp_path / "codegraph"
    exe.write_text("", encoding="utf-8")

    payload = {
        "initialized": True,
        "version": "1.4.0",
        "pendingChanges": {"added": 0, "modified": 0, "removed": 0},
        "rebuildInProgress": False,
        "worktreeMismatch": False,
        "index": {
            "reindexRecommended": False,
            "filesNeedingReindex": 0,
            "filesWithParseErrors": 0,
            "builtWithVersion": "1.4.0",
        },
    }
    real_run = subprocess.run

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd[0] == str(exe.absolute()):
            assert cmd[1:3] == ["status", "--json"]
            assert kwargs["env"]["DO_NOT_TRACK"] == "1"
            assert kwargs["env"]["CODEGRAPH_TELEMETRY"] == "0"
            return subprocess.CompletedProcess(cmd, 0, json.dumps(payload), "")
        return real_run(cmd, **kwargs)

    monkeypatch.setattr(probe.subprocess, "run", fake_run)
    ready = probe.probe_repository(repo, executable=str(exe), timeout=2.0)
    assert ready["status"] == "ready"
    assert ready["initialized"] is True
    assert ready["ignored"] is True
    assert ready["tracked_files"] == []
    assert ready["version"] == "1.4.0"
    assert ready["pendingChanges"] == {"added": 0, "modified": 0, "removed": 0}
    assert ready["rebuildInProgress"] is False
    assert ready["worktreeMismatch"] is False
    assert ready["index"] == payload["index"]

    # Mutate payload to exercise degraded statuses
    for patch, expected_reason in (
        ({"worktreeMismatch": True}, "worktree_mismatch"),
        ({"rebuildInProgress": True}, "rebuild_in_progress"),
        (
            {
                "index": {
                    **payload["index"],
                    "reindexRecommended": True,
                    "filesNeedingReindex": 3,
                    "builtWithVersion": "1.3.0",
                }
            },
            "reindex_recommended",
        ),
        (
            {"index": {**payload["index"], "filesWithParseErrors": 2}},
            "parse_errors",
        ),
        (
            {"pendingChanges": {"added": 1, "modified": 0, "removed": 0}},
            "pending_changes",
        ),
    ):
        payload_copy = {**payload, **patch}

        def fake_degraded(
            cmd: list[str],
            _body: dict[str, Any] = payload_copy,
            **kwargs: Any,
        ) -> subprocess.CompletedProcess[str]:
            if cmd[0] == str(exe.absolute()):
                return subprocess.CompletedProcess(cmd, 0, json.dumps(_body), "")
            return real_run(cmd, **kwargs)

        monkeypatch.setattr(probe.subprocess, "run", fake_degraded)
        res = probe.probe_repository(repo, executable=str(exe), timeout=2.0)
        assert res["status"] == "degraded"
        assert res["reason"] == expected_reason
        if "index" in patch:
            assert res["index"] == patch["index"]


def test_probe_repository_detects_tracked_files_leak(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    _init_git_repo(repo)
    cg_dir = repo / ".codegraph"
    cg_dir.mkdir()
    (cg_dir / "state.json").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "add", ".codegraph/state.json"], cwd=str(repo), check=True)
    subprocess.run(["git", "commit", "-q", "-m", "leak"], cwd=str(repo), check=True)

    exe = tmp_path / "codegraph"
    exe.write_text("", encoding="utf-8")

    real_run = subprocess.run

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd[0] == str(exe.absolute()):
            return subprocess.CompletedProcess(
                cmd, 0, json.dumps({"initialized": True, "version": "1.0.0"}), ""
            )
        return real_run(cmd, **kwargs)

    monkeypatch.setattr(probe.subprocess, "run", fake_run)
    res = probe.probe_repository(repo, executable=str(exe), timeout=2.0)
    assert res["status"] == "degraded"
    assert res["reason"] == "tracked_codegraph_files"
    assert res["tracked_files"] == [".codegraph/state.json"]


def test_probe_repository_git_failures_and_global_ignore_degrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    _init_git_repo(repo)
    (repo / ".codegraph").mkdir()
    exe = tmp_path / "codegraph"
    exe.write_text("", encoding="utf-8")
    real_run = subprocess.run

    # Global-only ignore (not root .gitignore) must degrade as not_root_gitignored.
    def fake_global_ignore(
        cmd: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        if cmd[:2] == ["git", "check-ignore"]:
            return subprocess.CompletedProcess(
                cmd, 0, "/home/user/.config/git/ignore:1:.codegraph\t.codegraph\n", ""
            )
        if cmd[:2] == ["git", "ls-files"]:
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return subprocess.CompletedProcess(
            cmd, 0, json.dumps({"initialized": True, "version": "1.0.0"}), ""
        )

    monkeypatch.setattr(probe.subprocess, "run", fake_global_ignore)
    res_global = probe.probe_repository(repo, executable=str(exe), timeout=2.0)
    assert res_global["status"] == "degraded"
    assert res_global["ignored"] is False
    assert res_global["reason"] == "not_root_gitignored"

    # Negated root .gitignore rule (!.codegraph/) must degrade as not_root_gitignored.
    def fake_negated_ignore(
        cmd: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        if cmd[:2] == ["git", "check-ignore"]:
            return subprocess.CompletedProcess(
                cmd, 0, ".gitignore:1:!.codegraph/\t.codegraph\n", ""
            )
        if cmd[:2] == ["git", "ls-files"]:
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return subprocess.CompletedProcess(
            cmd, 0, json.dumps({"initialized": True, "version": "1.0.0"}), ""
        )

    monkeypatch.setattr(probe.subprocess, "run", fake_negated_ignore)
    res_negated = probe.probe_repository(repo, executable=str(exe), timeout=2.0)
    assert res_negated["status"] == "degraded"
    assert res_negated["ignored"] is False
    assert res_negated["reason"] == "not_root_gitignored"

    # Failed git ls-files must degrade as git_check_error, never silently ready.
    def fake_ls_fail(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd[:2] == ["git", "check-ignore"]:
            return subprocess.CompletedProcess(
                cmd, 0, ".gitignore:1:.codegraph/\t.codegraph\n", ""
            )
        if cmd[:2] == ["git", "ls-files"]:
            return subprocess.CompletedProcess(cmd, 128, "", "fatal: corrupt index")
        return subprocess.CompletedProcess(
            cmd, 0, json.dumps({"initialized": True, "version": "1.0.0"}), ""
        )

    monkeypatch.setattr(probe.subprocess, "run", fake_ls_fail)
    res_fail = probe.probe_repository(repo, executable=str(exe), timeout=2.0)
    assert res_fail["status"] == "degraded"
    assert res_fail["reason"] == "git_check_error"

    # Timeout on git check-ignore must degrade as git_check_error.
    def fake_ig_timeout(
        cmd: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        if cmd[:2] == ["git", "check-ignore"]:
            raise subprocess.TimeoutExpired(cmd, 1.0)
        return real_run(cmd, **kwargs)

    monkeypatch.setattr(probe.subprocess, "run", fake_ig_timeout)
    res_to = probe.probe_repository(repo, executable=str(exe), timeout=2.0)
    assert res_to["status"] == "degraded"
    assert res_to["reason"] == "git_check_error"


def test_probe_repository_relative_path_and_strict_status_schema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    child = tmp_path / "child"
    _init_git_repo(child)
    (child / ".gitignore").write_text(".codegraph/\n", encoding="utf-8")
    (child / ".codegraph").mkdir()
    exe = tmp_path / "codegraph"
    exe.write_text("", encoding="utf-8")
    real_run = subprocess.run
    seen: list[tuple[list[str], str | None]] = []

    def fake_ok(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd[0] == str(exe.absolute()):
            seen.append((cmd, kwargs.get("cwd")))
            return subprocess.CompletedProcess(
                cmd, 0, json.dumps({"initialized": True, "version": "1.0.0"}), ""
            )
        return real_run(cmd, **kwargs)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(probe.subprocess, "run", fake_ok)
    res = probe.probe_repository("child", executable=str(exe), timeout=2.0)
    assert res["status"] == "ready"
    assert seen == [
        (
            [str(exe.absolute()), "status", "--json", str(child.resolve())],
            str(child.resolve()),
        )
    ]

    # Empty JSON object {} must fail closed as invalid_status_response.
    def fake_empty(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd[0] == str(exe.absolute()):
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        return real_run(cmd, **kwargs)

    monkeypatch.setattr(probe.subprocess, "run", fake_empty)
    bad = probe.probe_repository(child, executable=str(exe), timeout=2.0)
    assert bad["status"] == "degraded"
    assert bad["reason"] == "invalid_status_response"


def test_cli_direct_isolated_execution(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _write_fake_codegraph(
        bin_dir / "codegraph",
        "import json, os, sys\n"
        "assert os.environ.get('DO_NOT_TRACK') == '1'\n"
        "assert os.environ.get('CODEGRAPH_TELEMETRY') == '0'\n"
        "if sys.argv[1:] == ['version']:\n"
        "    print('codegraph 2.0.0')\n"
        "else:\n"
        "    print(json.dumps({'initialized': True, 'version': '2.0.0'}))\n",
    )
    repo = tmp_path / "repo"
    _init_git_repo(repo)
    (repo / ".gitignore").write_text(".codegraph/\n", encoding="utf-8")
    (repo / ".codegraph").mkdir()

    env = {"PATH": f"{bin_dir}:/usr/bin:/bin", "HOME": str(tmp_path)}
    run = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-B",
            str(PROBE_PATH),
            "--repository",
            str(repo),
            "--host",
            "agy",
            "--timeout",
            "5",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0
    payload = json.loads(run.stdout)
    assert payload["schema"] == "aquarium.codegraph-probe/v1"
    assert payload["status"] == "ready"
    assert payload["cli"]["version"] == "2.0.0"
    assert payload["mcp"]["status"] == "not_registered"
    assert payload["install_markers"] == {"status": "clean", "files": []}
    assert payload["repository"]["status"] == "ready"

    bad = subprocess.run(
        [sys.executable, "-I", "-S", "-B", str(PROBE_PATH), "--host", "bogus"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad.returncode == 2
    assert json.loads(bad.stdout)["status"] == "invalid_arguments"
