"""Unit tests for host-scoped .v13/.v29 profiles, AGY companions, shadowing, symlinks, and MCP."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
GLOBAL_SCRIPT = (
    ROOT / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
)
PROJECT_SCRIPT = ROOT / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
OUROBOROS_SCRIPT = (
    ROOT / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_ouroboros.py"
)
INVENTORY_SCRIPT = (
    ROOT / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_skill_inventory.py"
)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


inspect_tools = _load("task249_inspect_tools", PROJECT_SCRIPT)
inspect_global_tools = _load("task249_inspect_global_tools", GLOBAL_SCRIPT)
inspect_ouroboros = _load("task249_inspect_ouroboros", OUROBOROS_SCRIPT)
inspect_skill_inventory = _load("task249_inspect_skill_inventory", INVENTORY_SCRIPT)


def _write_skill(root: Path, dirname: str, skill_name: str, extra_files=()) -> Path:
    target = root / dirname
    target.mkdir(parents=True, exist_ok=True)
    (target / "SKILL.md").write_text(
        f"---\nname: {skill_name}\ndescription: Test skill.\n---\n",
        encoding="utf-8",
    )
    for rel in extra_files:
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {rel}\n", encoding="utf-8")
    return target


def _make_exec(path: Path, body: str = "#!/bin/sh\nexit 0\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    return path


def test_resolve_host_profile_isolated_from_ambient_session_vars(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", str(empty_bin))
    for var in ("CODEX_HOME", "CLAUDE_CONFIG_DIR", "ZCODE_STORAGE_DIR"):
        monkeypatch.delenv(var, raising=False)
    # Ambient AGY/Claude/ZCode session vars must not hijack empty/Codex fixtures.
    monkeypatch.setenv("ANTIGRAVITY_SESSION", "active")
    monkeypatch.setenv("AGY_SESSION_ID", "sess-123")
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(tmp_path / "zcode-store"))

    for resolver in (
        inspect_tools.resolve_host_profile,
        inspect_global_tools._resolve_host_profile,
    ):
        assert resolver() == "codex"
        assert resolver("agy") == "agy"
        assert resolver("claude") == "claude"
        assert resolver("zcode") == "zcode"

    (home / ".gemini/config").mkdir(parents=True)
    assert inspect_tools.resolve_host_profile() == "agy"
    assert inspect_global_tools._resolve_host_profile() == "agy"

    # Explicit CODEX_HOME overrides single home markers for Codex fixtures.
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    assert inspect_tools.resolve_host_profile() == "codex"
    assert inspect_global_tools._resolve_host_profile() == "codex"

    monkeypatch.delenv("CODEX_HOME")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude-cfg"))
    assert inspect_tools.resolve_host_profile() == "claude"
    assert inspect_global_tools._resolve_host_profile() == "claude"

    # Multiple installed host homes must fall back safely to codex instead of picking agy.
    monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    for rel in (".claude", ".codex", ".zcode"):
        (home / rel).mkdir(parents=True)
    assert inspect_tools.resolve_host_profile() == "codex"
    assert inspect_global_tools._resolve_host_profile() == "codex"

    # Sole .zcode home marker resolves zcode cleanly when others are absent.
    for rel in (".gemini/config", ".claude", ".codex"):
        (home / rel).rmdir()
    assert inspect_tools.resolve_host_profile() == "zcode"
    assert inspect_global_tools._resolve_host_profile() == "zcode"


@pytest.mark.parametrize("host", ["claude", "codex", "zcode"])
def test_non_agy_hosts_have_empty_companions_and_zero_agy_probes(
    tmp_path: Path, monkeypatch, host: str
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    for var in ("CODEX_HOME", "CLAUDE_CONFIG_DIR", "ZCODE_STORAGE_DIR"):
        monkeypatch.delenv(var, raising=False)

    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspect_tools)
    with mock.patch.object(
        inspect_global_tools,
        "_inspect_agy_plugin_list",
        side_effect=AssertionError("AGY plugin list must not run for non-AGY host"),
    ):
        payload = inspect_global_tools.inspect_global(
            str(tmp_path), 2.0, host=host, components=("herdr-zcode", "deslop")
        )
    assert payload["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
    assert payload["host"] == host
    assert payload["host_companions"] == {host: []}
    assert "herdr-zcode" in payload["tools"]
    assert payload["backup_roots"] == {
        "skills": str(home / ".aquarium/backups/skills"),
        "plugins": str(home / ".aquarium/backups/plugins"),
    }
    if host == "claude":
        assert payload["host_skill_links"] is not None
        assert len(payload["host_skill_links"]["skills"]) == 21
    else:
        assert payload["host_skill_links"] is None


def test_agy_companions_exclude_aquarium_and_skip_on_scoped_component_runs(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspect_tools)

    with mock.patch.object(
        inspect_global_tools,
        "_inspect_agy_plugin_list",
        side_effect=AssertionError("scoped run must not probe companions"),
    ):
        scoped = inspect_global_tools.inspect_global(
            str(tmp_path), 2.0, host="agy", components=("deslop",)
        )
    assert scoped["host"] == "agy"
    assert scoped["host_companions"] == {"agy": []}

    # With include_host_companions=True, AGY probes agy-fast & gemini-frontend-design only.
    with (
        mock.patch.object(
            inspect_global_tools,
            "_inspect_agy_plugin_list",
            return_value=({"status": "observed", "probe": {"ok": True}}, {}),
        ),
        mock.patch.object(
            inspect_tools,
            "herdr_zcode_find_on_path",
            return_value=(None, "executable_missing"),
        ),
    ):
        included = inspect_global_tools.inspect_global(
            str(tmp_path),
            2.0,
            host="agy",
            components=("deslop",),
            include_host_companions=True,
        )
    ids = [entry["id"] for entry in included["host_companions"]["agy"]]
    assert ids == ["agy-fast", "gemini-frontend-design"]
    assert "aquarium" not in ids


def test_agy_fast_companion_and_local_rules_snapshot_preservation(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    plugin_dir = home / ".gemini/config/plugins/agy-fast"
    (plugin_dir / "rules").mkdir(parents=True)
    (plugin_dir / ".antigravity-plugin").mkdir(parents=True)
    (plugin_dir / ".antigravity-plugin/plugin.json").write_text(
        json.dumps({"name": "agy-fast", "version": "1.0.0"}), encoding="utf-8"
    )
    (plugin_dir / "rules/AGENTS.md").write_text("# agy-fast\n", encoding="utf-8")
    local_rules = plugin_dir / "rules/AGENTS.local.md"
    local_content = b"SECRET_USER_LOCAL_RULES_CONTENT\n"
    local_rules.write_bytes(local_content)
    expected_sha = hashlib.sha256(local_content).hexdigest()

    bin_dir = tmp_path / "bin"
    _make_exec(bin_dir / "node", "#!/bin/sh\necho v22.1.0\n")
    _make_exec(
        bin_dir / "agy",
        '#!/bin/sh\nif [ "$2" = "list" ]; then echo \'[{"name":"agy-fast","enabled":true}]\'; '
        "else echo '{\"findings\":[]}'; fi\n",
    )
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")

    plugin_list_info, plugins = inspect_global_tools._inspect_agy_plugin_list(
        inspect_tools, Path("/"), 5.0
    )
    result = inspect_global_tools.inspect_agy_fast_companion(
        inspect_tools, Path("/"), 5.0, plugin_list_info, plugins
    )
    assert result["status"] == "configured"
    assert result["user_local_rules"]["regular_file"] is True
    assert result["user_local_rules"]["sha256"] == expected_sha
    assert "SECRET_USER_LOCAL_RULES_CONTENT" not in json.dumps(result)
    tree_hash_before = result["tree_sha256_excluding_local_rules"]
    assert tree_hash_before is not None

    # Editing AGENTS.local.md must NOT change tree_sha256_excluding_local_rules.
    local_rules.write_bytes(b"UPDATED_LOCAL_RULES\n")
    result_after = inspect_global_tools.inspect_agy_fast_companion(
        inspect_tools, Path("/"), 5.0, plugin_list_info, plugins
    )
    assert result_after["tree_sha256_excluding_local_rules"] == tree_hash_before
    # Post-restore fail-closed verification catches SHA-256 drift.
    mismatch = inspect_global_tools.verify_agy_fast_local_rules_snapshot(
        plugin_dir, expected_sha
    )
    assert mismatch["ok"] is False
    assert mismatch["reason"] == "local_rules_sha256_mismatch"

    # Restoring exact bytes passes verification.
    local_rules.write_bytes(local_content)
    restored = inspect_global_tools.verify_agy_fast_local_rules_snapshot(
        plugin_dir, expected_sha
    )
    assert restored["ok"] is True

    # Symlinked AGENTS.local.md fails closed as unsafe_user_local_rules.
    outside = tmp_path / "outside.md"
    outside.write_bytes(local_content)
    local_rules.unlink()
    local_rules.symlink_to(outside)
    unsafe_res = inspect_global_tools.inspect_agy_fast_companion(
        inspect_tools, Path("/"), 5.0, plugin_list_info, plugins
    )
    assert unsafe_res["status"] == "degraded"
    assert unsafe_res["reason"] == "unsafe_user_local_rules"


def test_gemini_frontend_design_state_matrix(tmp_path: Path, monkeypatch) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    obs = {"status": "observed", "probe": {"ok": True}}

    # 1. demolab enabled (no explicit enabled key -> enabled != false), no standalone -> satisfied_via_plugin
    res = inspect_global_tools.inspect_gemini_frontend_design_companion(
        inspect_tools, obs, {"demolab": {"name": "demolab"}}
    )
    assert res["status"] == "satisfied_via_plugin"
    assert res["satisfied_via_plugin"] == "demolab"

    # 2. demolab enabled + standalone -> duplicate_with_plugin
    standalone = _write_skill(
        home / ".gemini/config/skills",
        "gemini-frontend-design",
        "gemini-frontend-design",
    )
    res_dup = inspect_global_tools.inspect_gemini_frontend_design_companion(
        inspect_tools, obs, {"demolab": {"name": "demolab", "enabled": True}}
    )
    assert res_dup["status"] == "degraded"
    assert res_dup["reason"] == "duplicate_with_plugin"

    # 3. demolab disabled -> disabled_plugin_conflict
    res_dis = inspect_global_tools.inspect_gemini_frontend_design_companion(
        inspect_tools, obs, {"demolab": {"name": "demolab", "enabled": False}}
    )
    assert res_dis["status"] == "degraded"
    assert res_dis["reason"] == "disabled_plugin_conflict"

    # 4. demolab absent + AGY canonical standalone -> configured
    res_cfg = inspect_global_tools.inspect_gemini_frontend_design_companion(
        inspect_tools, obs, {}
    )
    assert res_cfg["status"] == "configured"

    # 5. demolab absent + cross-host leak in ~/.agents/skills -> cross_host_skill_leak
    for child in standalone.rglob("*"):
        if child.is_file():
            child.unlink()
    standalone.rmdir()
    _write_skill(
        home / ".agents/skills", "gemini-frontend-design", "gemini-frontend-design"
    )
    res_leak = inspect_global_tools.inspect_gemini_frontend_design_companion(
        inspect_tools, obs, {}
    )
    assert res_leak["status"] == "degraded"
    assert res_leak["reason"] == "cross_host_skill_leak"

    # 6. hidden dot-dir shadowing -> shadowed_by_sibling_dir
    _write_skill(
        home / ".gemini/config/skills",
        ".gemini-frontend-design.backup-1",
        "gemini-frontend-design",
    )
    res_shad = inspect_global_tools.inspect_gemini_frontend_design_companion(
        inspect_tools, obs, {}
    )
    assert res_shad["status"] == "degraded"
    assert res_shad["reason"] == "shadowed_by_sibling_dir"


def test_shadowed_by_sibling_dir_across_all_skill_scanners(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    agents_skills = home / ".agents/skills"
    agents_skills.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))

    # Benign hidden directory (.system) must NOT trigger shadowing.
    (agents_skills / ".system").mkdir()
    (agents_skills / ".system/README.md").write_text("system\n", encoding="utf-8")

    # Symlinked hidden directory must be ignored safely (O_NOFOLLOW).
    outside = tmp_path / "outside-backup"
    outside.mkdir()
    (outside / "SKILL.md").write_text("---\nname: use-sanho\n---\n", encoding="utf-8")
    (agents_skills / ".use-sanho.symlink-backup").symlink_to(outside)

    # 1. Paired skill (inspect_agent_skill)
    _write_skill(
        agents_skills, "use-mulgae", "use-mulgae", inspect_tools.MULGAE_SKILL_FILES[1:]
    )
    _write_skill(agents_skills, ".use-mulgae.backup-20260820", "use-mulgae")
    mulgae_skill = inspect_tools.inspect_agent_skill(
        "use-mulgae", inspect_tools.MULGAE_SKILL_FILES
    )
    assert mulgae_skill["status"] == "degraded"
    assert mulgae_skill["reason"] == "shadowed_by_sibling_dir"
    assert len(mulgae_skill["shadowed_by_sibling_dirs"]) == 1

    # Sanho was only symlinked -> must NOT report shadowed
    sanho_skill = inspect_tools.inspect_agent_skill(
        "use-sanho", inspect_tools.SANHO_SKILL_FILES
    )
    assert sanho_skill["shadowed_by_sibling_dirs"] == []

    # 2. herdr-zcode (inspect_herdr_zcode_skill)
    _write_skill(
        agents_skills,
        "use-herdr-zcode",
        "use-herdr-zcode",
        ("references/herdr-core.md",),
    )
    _write_skill(agents_skills, ".use-herdr-zcode.backup", "use-herdr-zcode")
    hz = inspect_global_tools.inspect_herdr_zcode_skill(inspect_tools)
    assert hz["status"] == "degraded"
    assert hz["reason"] == "shadowed_by_sibling_dir"

    # 3. Lora (inspect_lora)
    _write_skill(agents_skills, "lore-commits", "lore-commits")
    _write_skill(agents_skills, "lore-query", "lore-query")
    _write_skill(agents_skills, ".lore-commits.backup", "lore-commits")
    lora = inspect_tools.inspect_lora()
    assert lora["status"] == "degraded"
    assert lora["reason"] == "shadowed_by_sibling_dir"

    # 4. Deslop (inspect_deslop)
    _write_skill(agents_skills, "deslop", "deslop", ("LICENSE",))
    _write_skill(agents_skills, ".deslop.backup", "deslop")
    deslop = inspect_tools.inspect_deslop()
    assert deslop["status"] == "degraded"
    assert deslop["reason"] == "shadowed_by_sibling_dir"

    # 5. Writing skill (inspect_im_not_ai)
    _write_skill(
        agents_skills,
        "humanize-korean",
        "humanize-korean",
        inspect_tools.HUMANIZE_KOREAN_SKILL_FILES[1:],
    )
    _write_skill(agents_skills, ".humanize-korean.backup", "humanize-korean")
    ko = inspect_tools.inspect_im_not_ai()
    assert ko["status"] == "degraded"
    assert ko["reason"] == "shadowed_by_sibling_dir"


def test_claude_21_absolute_symlinks_with_custom_config_dir(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    canonical_root = home / ".agents/skills"
    custom_claude = tmp_path / "custom-claude-config"
    claude_skills = custom_claude / "skills"
    canonical_root.mkdir(parents=True)
    claude_skills.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(custom_claude))

    for name in inspect_tools.CANONICAL_TRUSTED_SKILLS:
        _write_skill(canonical_root, name, name)
        (claude_skills / name).symlink_to(canonical_root / name)

    links = inspect_tools.inspect_claude_skill_links()
    assert links["status"] == "configured"
    assert len(links["skills"]) == 21
    assert all(
        row["state"] == "linked" and row["is_absolute"] is True
        for row in links["skills"].values()
    )

    # Test relative symlink rejection even if target resolves correctly
    (claude_skills / "deslop").unlink()
    rel_target = os.path.relpath(canonical_root / "deslop", claude_skills)
    (claude_skills / "deslop").symlink_to(rel_target)

    # Test regular_copy on lore-commits
    (claude_skills / "lore-commits").unlink()
    _write_skill(claude_skills, "lore-commits", "lore-commits")

    # Test wrong_target_symlink on lore-query
    wrong_dir = tmp_path / "wrong-skill"
    wrong_dir.mkdir()
    (claude_skills / "lore-query").unlink()
    (claude_skills / "lore-query").symlink_to(wrong_dir)

    # Test broken_symlink on humanize-korean
    (claude_skills / "humanize-korean").unlink()
    for p in list((canonical_root / "humanize-korean").rglob("*")):
        p.unlink()
    (canonical_root / "humanize-korean").rmdir()
    (claude_skills / "humanize-korean").symlink_to(canonical_root / "humanize-korean")

    # Test missing on use-sanho
    (claude_skills / "use-sanho").unlink()

    degraded = inspect_tools.inspect_claude_skill_links()
    assert degraded["status"] == "degraded"
    assert degraded["skills"]["deslop"]["state"] == "relative_symlink"
    assert degraded["skills"]["deslop"]["is_absolute"] is False
    assert degraded["skills"]["lore-commits"]["state"] == "regular_copy"
    assert degraded["skills"]["lore-query"]["state"] == "wrong_target_symlink"
    assert degraded["skills"]["humanize-korean"]["state"] == "broken_symlink"
    assert degraded["skills"]["use-sanho"]["state"] == "missing"


def test_claude_skill_links_optional_not_installed_vs_stray_entries(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    canonical_root = home / ".agents/skills"
    claude_dir = tmp_path / "claude-config"
    claude_skills = claude_dir / "skills"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))

    # Empty HOME: 16 required missing + 5 optional not_installed -> overall missing
    empty = inspect_tools.inspect_claude_skill_links()
    assert empty["status"] == "missing"
    assert len(empty["skills"]) == 21
    missing_names = {
        name for name, row in empty["skills"].items() if row["state"] == "missing"
    }
    not_installed_names = {
        name for name, row in empty["skills"].items() if row["state"] == "not_installed"
    }
    assert len(missing_names) == 16
    assert not_installed_names == set(inspect_tools.OPTIONAL_CANONICAL_SKILLS)

    # 16 required linked + 5 optional absent -> overall configured
    canonical_root.mkdir(parents=True)
    claude_skills.mkdir(parents=True)
    for name in inspect_tools.CANONICAL_TRUSTED_SKILLS:
        if name in inspect_tools.OPTIONAL_CANONICAL_SKILLS:
            continue
        _write_skill(canonical_root, name, name)
        (claude_skills / name).symlink_to(canonical_root / name)
    configured = inspect_tools.inspect_claude_skill_links()
    assert configured["status"] == "configured"
    for name in inspect_tools.OPTIONAL_CANONICAL_SKILLS:
        assert configured["skills"][name]["state"] == "not_installed"

    # Canonical optional installed without Claude link -> missing -> degraded
    _write_skill(canonical_root, "use-haeryong", "use-haeryong")
    unlinked_opt = inspect_tools.inspect_claude_skill_links()
    assert unlinked_opt["status"] == "degraded"
    assert unlinked_opt["skills"]["use-haeryong"]["state"] == "missing"

    # Link use-haeryong -> back to configured
    (claude_skills / "use-haeryong").symlink_to(canonical_root / "use-haeryong")
    assert inspect_tools.inspect_claude_skill_links()["status"] == "configured"

    # Stray Claude copy when canonical absent for optional skill -> degraded
    _write_skill(claude_skills, "stack-diagram", "stack-diagram")
    stray_copy = inspect_tools.inspect_claude_skill_links()
    assert stray_copy["status"] == "degraded"
    assert stray_copy["skills"]["stack-diagram"]["state"] == "regular_copy"

    # Stray broken symlink when canonical absent for optional skill -> degraded
    for p in list((claude_skills / "stack-diagram").rglob("*")):
        p.unlink()
    (claude_skills / "stack-diagram").rmdir()
    (claude_skills / "stack-diagram").symlink_to(canonical_root / "stack-diagram")
    broken_opt = inspect_tools.inspect_claude_skill_links()
    assert broken_opt["status"] == "degraded"
    assert broken_opt["skills"]["stack-diagram"]["state"] == "broken_symlink"


def test_agy_mcp_config_preserves_typename_and_enforces_timeouts_and_lazy_load(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    repo = tmp_path / "repo"
    bin_dir = tmp_path / "bin"
    repo.mkdir()
    mulgae_bin = _make_exec(bin_dir / "mulgae")
    gaori_bin = _make_exec(bin_dir / "gaori")
    sorage_bin = _make_exec(bin_dir / "sorage")

    mcp_path = home / ".gemini/config/mcp_config.json"
    mcp_path.parent.mkdir(parents=True)
    mcp_path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "dart-mcp-server": {
                        "$typeName": "exa.cascade_plugins_pb.CascadePluginCommandTemplate",
                        "command": "dart",
                        "args": ["mcp-server"],
                    },
                    "mulgae": {
                        "$typeName": "exa.cascade_plugins_pb.CascadePluginCommandTemplate",
                        "command": str(mulgae_bin),
                        "args": ["mcp"],
                        "timeoutSeconds": 7501,
                        "lazyLoad": True,
                        "env": {"HAEPARI_HOME": str(tmp_path / "haepari")},
                    },
                    "gaori": {
                        "command": str(gaori_bin),
                        "args": ["mcp"],
                        "timeoutSeconds": -1,
                        "lazyLoad": True,
                    },
                    "sorage": {
                        "command": str(sorage_bin),
                        "args": ["mcp"],
                        "lazyLoad": True,
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("SORAGE_HOME", raising=False)

    m = inspect_tools.inspect_global_mcp_scope(
        "mulgae", str(mulgae_bin), repo, 2.0, host="agy"
    )
    assert m["status"] == "configured"
    assert m["preserves_type_name"] is True
    assert m["haepari_home_configured"] is True
    assert m["lazy_load"] is True

    g = inspect_tools.inspect_global_mcp_scope(
        "gaori", str(gaori_bin), repo, 2.0, host="agy"
    )
    assert g["status"] == "configured"
    assert g["preserves_type_name"] is True

    s = inspect_tools.inspect_global_mcp_scope(
        "sorage", str(sorage_bin), repo, 2.0, host="agy"
    )
    assert s["status"] == "configured"
    assert s["mandatory_lazy_load"] is True

    # Eager-loaded sorage or low-timeout mulgae must degrade.
    doc = json.loads(mcp_path.read_text(encoding="utf-8"))
    doc["mcpServers"]["sorage"]["lazyLoad"] = False
    doc["mcpServers"]["mulgae"]["timeoutSeconds"] = 180
    mcp_path.write_text(json.dumps(doc), encoding="utf-8")

    s_bad = inspect_tools.inspect_global_mcp_scope(
        "sorage", str(sorage_bin), repo, 2.0, host="agy"
    )
    assert s_bad["status"] == "degraded"
    assert s_bad["reason"] == "lazy_load_required"

    m_bad = inspect_tools.inspect_global_mcp_scope(
        "mulgae", str(mulgae_bin), repo, 2.0, host="agy"
    )
    assert m_bad["status"] == "degraded"
    assert m_bad["reason"] == "timeout_below_minimum"

    # Workspace .agents/mcp_config.json overrides global cleanly with repo cwd.
    ws_mcp = repo / ".agents/mcp_config.json"
    ws_mcp.parent.mkdir(parents=True)
    ws_mcp.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "mulgae": {
                        "command": str(mulgae_bin),
                        "args": ["mcp"],
                        "cwd": str(repo),
                        "timeoutSeconds": 7501,
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    scoped = inspect_tools.inspect_mulgae_mcp(repo, str(mulgae_bin), 2.0, host="agy")
    assert scoped["status"] == "configured"
    assert scoped["effective_scope"] == "local"


def test_codex_hooks_feature_distinguishes_omitted_false_true_and_deprecated(
    tmp_path: Path, monkeypatch
) -> None:
    codex_home = tmp_path / "codex"
    codex_home.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(codex_home))

    assert inspect_tools.inspect_codex_hooks_feature()["status"] == "config_missing"

    cfg = codex_home / "config.toml"
    cfg.write_text("[features]\nother = true\n", encoding="utf-8")
    omitted = inspect_tools.inspect_codex_hooks_feature()
    assert omitted["status"] == "omitted"
    assert omitted["value"] is None

    cfg.write_text("[features]\nhooks = false\n", encoding="utf-8")
    disabled = inspect_tools.inspect_codex_hooks_feature()
    assert disabled["status"] == "disabled"
    assert disabled["value"] is False

    cfg.write_text("[features]\nhooks = true\n", encoding="utf-8")
    enabled = inspect_tools.inspect_codex_hooks_feature()
    assert enabled["status"] == "enabled"
    assert enabled["value"] is True

    cfg.write_text("[features]\ncodex_hooks = true\n", encoding="utf-8")
    deprecated = inspect_tools.inspect_codex_hooks_feature()
    assert deprecated["status"] == "deprecated_key_only"
    assert deprecated["deprecated_key_present"] is True
    assert deprecated["legacy_value"] is True


def test_ouroboros_non_codex_hosts_do_not_require_codex_and_detect_claude_duplicates(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    bin_dir = tmp_path / "bin"
    _make_exec(bin_dir / "ooo", "#!/bin/sh\necho 'Ouroboros version 0.60.0'\n")
    _make_exec(bin_dir / "uvx", "#!/bin/sh\nexit 0\n")

    # AGY MCP config with uvx --from ouroboros-ai[mcp] ouroboros mcp serve
    agy_mcp = home / ".gemini/config/mcp_config.json"
    agy_mcp.parent.mkdir(parents=True)
    agy_mcp.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "ouroboros": {
                        "command": "uvx",
                        "args": [
                            "--from",
                            "ouroboros-ai[mcp]==0.60.0",
                            "ouroboros",
                            "mcp",
                            "serve",
                        ],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    ooo_cfg = home / ".ouroboros/config.yaml"
    ooo_cfg.parent.mkdir(parents=True)
    ooo_cfg.write_text(
        "runtime_backend: antigravity\nsupports_llm: false\n", encoding="utf-8"
    )

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.delenv("CODEX_HOME", raising=False)

    agy_res = inspect_ouroboros.inspect_ouroboros(
        inspect_tools, Path("/"), 5.0, host="agy"
    )
    assert agy_res["host"] == "agy"
    assert agy_res["status"] == "configured"
    assert agy_res["mcp_registration"]["launcher_kind"] == "uvx_isolated"
    assert agy_res["runtime_package"] == {"status": "pinned", "version": "0.60.0"}
    assert any(
        w["code"] == "ouroboros_agy_supports_llm_false" for w in agy_res["warnings"]
    )
    assert agy_res["homes"] == []

    # Claude duplicate detection: both ~/.claude.json mcpServers and enabledPlugins
    claude_dir = home / ".claude"
    claude_dir.mkdir(parents=True)
    (home / ".claude.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "ouroboros": {
                        "command": "uvx",
                        "args": [
                            "--from",
                            "ouroboros-ai[mcp]",
                            "ouroboros",
                            "mcp",
                            "serve",
                        ],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    (claude_dir / "settings.json").write_text(
        json.dumps({"enabledPlugins": {"ouroboros@marketplace": True}}),
        encoding="utf-8",
    )
    claude_res = inspect_ouroboros.inspect_ouroboros(
        inspect_tools, Path("/"), 5.0, host="claude"
    )
    assert claude_res["host"] == "claude"
    assert claude_res["status"] == "degraded"
    assert claude_res["mcp_registration"]["reason"] == "duplicate_mcp_registration"
    assert len(claude_res["duplicate_mcp_registrations"]) == 2


def test_skill_inventory_supports_demolab_and_agy_fast_plugin_offline() -> None:
    tree_sha = "a" * 40
    blob_sha = "b" * 40
    demolab_tree = {
        "sha": tree_sha,
        "truncated": False,
        "tree": [
            {
                "path": "skills/gemini-frontend-design",
                "type": "tree",
                "mode": "040000",
                "sha": blob_sha,
            },
            {
                "path": "skills/gemini-frontend-design/SKILL.md",
                "type": "blob",
                "mode": "100644",
                "sha": blob_sha,
            },
        ],
    }
    demolab_files = inspect_skill_inventory.inventory(
        demolab_tree, tree_sha, "skills/gemini-frontend-design"
    )
    assert demolab_files == [
        {"path": "SKILL.md", "blob_sha": blob_sha, "mode": "100644"}
    ]

    agy_fast_tree = {
        "sha": tree_sha,
        "truncated": False,
        "tree": [
            {
                "path": ".antigravity-plugin/plugin.json",
                "type": "blob",
                "mode": "100644",
                "sha": blob_sha,
            },
            {
                "path": "rules/AGENTS.md",
                "type": "blob",
                "mode": "100644",
                "sha": blob_sha,
            },
            {
                "path": "rules/AGENTS.local.md",
                "type": "blob",
                "mode": "100644",
                "sha": blob_sha,
            },
        ],
    }
    proc = subprocess.run(
        [
            sys.executable,
            str(INVENTORY_SCRIPT),
            "--tree-sha",
            tree_sha,
            "--skill-path",
            ".",
            "--kind",
            "plugin",
            "--exclude",
            "rules/AGENTS.local.md",
        ],
        input=json.dumps(agy_fast_tree),
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    parsed = json.loads(proc.stdout)
    assert [row["path"] for row in parsed["files"]] == [
        ".antigravity-plugin/plugin.json",
        "rules/AGENTS.md",
    ]


def test_claude_mcp_custom_config_dir_and_cross_scope_signature_dedup(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    bin_dir = tmp_path / "bin"
    mulgae_bin = _make_exec(bin_dir / "mulgae")
    gaori_bin = _make_exec(bin_dir / "gaori")
    sorage_bin = _make_exec(bin_dir / "sorage")
    _make_exec(bin_dir / "ooo", "#!/bin/sh\necho 'Ouroboros version 0.60.0'\n")
    _make_exec(bin_dir / "uvx", "#!/bin/sh\nexit 0\n")

    # Place a decoy ~/.claude.json at HOME that must NOT leak when CLAUDE_CONFIG_DIR is set.
    (home / ".claude.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "mulgae": {"command": str(mulgae_bin), "args": ["mcp"]},
                    "ouroboros": {
                        "command": "uvx",
                        "args": [
                            "--from",
                            "ouroboros-ai[mcp]==0.60.0",
                            "ouroboros",
                            "mcp",
                            "serve",
                        ],
                    },
                }
            }
        ),
        encoding="utf-8",
    )

    custom_claude = tmp_path / "custom-claude"
    custom_claude.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(custom_claude))
    monkeypatch.delenv("SORAGE_HOME", raising=False)
    monkeypatch.delenv("CODEX_HOME", raising=False)

    # Empty custom CLAUDE_CONFIG_DIR must report missing (not leak ~/.claude.json).
    assert (
        inspect_tools.inspect_global_mcp_scope(
            "mulgae", str(mulgae_bin), repo, 2.0, host="claude"
        )["status"]
        == "missing"
    )
    ooo_empty = inspect_ouroboros.inspect_ouroboros(
        inspect_tools, Path("/"), 5.0, host="claude"
    )
    assert ooo_empty["mcp_registration"]["status"] == "missing"

    # Configure mulgae, gaori, sorage in $CLAUDE_CONFIG_DIR/.claude.json.
    (custom_claude / ".claude.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "mulgae": {"command": str(mulgae_bin), "args": ["mcp"]},
                    "gaori": {"command": str(gaori_bin), "args": ["mcp"]},
                    "sorage": {"command": str(sorage_bin), "args": ["mcp"]},
                    "ouroboros": {
                        "command": "uvx",
                        "args": [
                            "--from",
                            "ouroboros-ai[mcp]==0.60.0",
                            "ouroboros",
                            "mcp",
                            "serve",
                        ],
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    assert (
        inspect_tools.inspect_global_mcp_scope(
            "mulgae", str(mulgae_bin), repo, 2.0, host="claude"
        )["status"]
        == "configured"
    )
    assert (
        inspect_tools.inspect_gaori_mcp(repo, str(gaori_bin), 2.0, host="claude")[
            "status"
        ]
        == "configured"
    )
    assert (
        inspect_tools.inspect_sorage_mcp(repo, str(sorage_bin), 2.0, host="claude")[
            "status"
        ]
        == "configured"
    )
    ooo_ok = inspect_ouroboros.inspect_ouroboros(
        inspect_tools, Path("/"), 5.0, host="claude"
    )
    assert ooo_ok["status"] == "configured"
    assert ooo_ok["mcp_registration"]["config_path"] == str(
        custom_claude / ".claude.json"
    )

    # Duplicate command+args signature across global .claude.json and repo .mcp.json degrades.
    (repo / ".mcp.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "mulgae-copy": {"command": str(mulgae_bin), "args": ["mcp"]}
                }
            }
        ),
        encoding="utf-8",
    )
    dup_mulgae = inspect_tools.inspect_mulgae_mcp(
        repo, str(mulgae_bin), 2.0, host="claude"
    )
    assert dup_mulgae["status"] == "degraded"
    assert dup_mulgae["reason"] == "duplicate_mcp_signature"
    assert len(dup_mulgae["duplicates"]) == 2

    # Intentional repo-local override with distinct args (--project-root) succeeds.
    (repo / ".mcp.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "mulgae": {
                        "command": str(mulgae_bin),
                        "args": ["mcp", "--project-root", str(repo)],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    override_mulgae = inspect_tools.inspect_mulgae_mcp(
        repo, str(mulgae_bin), 2.0, host="claude"
    )
    assert override_mulgae["status"] == "configured"
    assert override_mulgae["effective_scope"] == "local"

    # Ouroboros plugin:ouroboros:ouroboros + user ouroboros in custom CLAUDE_CONFIG_DIR degrades.
    (custom_claude / "settings.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "plugin:ouroboros:ouroboros": {
                        "command": "uvx",
                        "args": [
                            "--from",
                            "ouroboros-ai[mcp]==0.60.0",
                            "ouroboros",
                            "mcp",
                            "serve",
                        ],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    ooo_dup = inspect_ouroboros.inspect_ouroboros(
        inspect_tools, Path("/"), 5.0, host="claude"
    )
    assert ooo_dup["status"] == "degraded"
    assert ooo_dup["mcp_registration"]["reason"] == "duplicate_mcp_registration"
    assert len(ooo_dup["duplicate_mcp_registrations"]) == 2


def test_zcode_mcp_strict_schema_cli_config_and_enabled_false(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    bin_dir = tmp_path / "bin"
    mulgae_bin = _make_exec(bin_dir / "mulgae")
    gaori_bin = _make_exec(bin_dir / "gaori")
    sorage_bin = _make_exec(bin_dir / "sorage")
    _make_exec(bin_dir / "ooo", "#!/bin/sh\necho 'Ouroboros version 0.60.0'\n")
    _make_exec(bin_dir / "uvx", "#!/bin/sh\nexit 0\n")

    zcode_store = tmp_path / "zcode-storage"
    config_path = zcode_store / "cli/config.json"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(
        json.dumps(
            {
                "mcp": {
                    "servers": {
                        "mulgae": {
                            "type": "stdio",
                            "command": str(mulgae_bin),
                            "args": ["mcp"],
                            "timeoutMs": 7501000,
                            "alwaysLoad": False,
                            "env": {"HAEPARI_HOME": str(tmp_path / "haepari")},
                        },
                        "gaori": {
                            "type": "stdio",
                            "command": str(gaori_bin),
                            "args": ["mcp"],
                            "timeoutMs": 1800000,
                            "alwaysLoad": False,
                        },
                        "sorage": {
                            "type": "stdio",
                            "command": str(sorage_bin),
                            "args": ["mcp"],
                            "alwaysLoad": False,
                        },
                        "ouroboros": {
                            "type": "stdio",
                            "command": "uvx",
                            "args": [
                                "--from",
                                "ouroboros-ai[mcp]==0.60.0",
                                "ouroboros",
                                "mcp",
                                "serve",
                            ],
                            "alwaysLoad": False,
                        },
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(zcode_store))
    monkeypatch.delenv("SORAGE_HOME", raising=False)
    monkeypatch.delenv("CODEX_HOME", raising=False)

    assert (
        inspect_tools.inspect_global_mcp_scope(
            "mulgae", str(mulgae_bin), repo, 2.0, host="zcode"
        )["status"]
        == "configured"
    )
    assert (
        inspect_tools.inspect_global_mcp_scope(
            "gaori", str(gaori_bin), repo, 2.0, host="zcode"
        )["status"]
        == "configured"
    )
    assert (
        inspect_tools.inspect_global_mcp_scope(
            "sorage", str(sorage_bin), repo, 2.0, host="zcode"
        )["status"]
        == "configured"
    )
    ooo_ok = inspect_ouroboros.inspect_ouroboros(
        inspect_tools, Path("/"), 5.0, host="zcode"
    )
    assert ooo_ok["status"] == "configured"
    assert ooo_ok["mcp_registration"]["config_path"] == str(config_path)

    # ZCODE_STORAGE_DIR ending with /cli must NOT double-append cli/cli/config.json.
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(zcode_store / "cli"))
    assert inspect_tools.effective_zcode_config_path() == config_path
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(zcode_store))

    # Test strict-key rejection, enabled: false, missing HAEPARI_HOME, and sorage alwaysLoad.
    doc = json.loads(config_path.read_text(encoding="utf-8"))
    doc["mcp"]["servers"]["mulgae"]["timeout"] = 7501
    doc["mcp"]["servers"]["gaori"]["enabled"] = False
    doc["mcp"]["servers"]["sorage"]["alwaysLoad"] = True
    doc["mcp"]["servers"]["ouroboros"]["enabled"] = False
    config_path.write_text(json.dumps(doc), encoding="utf-8")

    m_bad = inspect_tools.inspect_global_mcp_scope(
        "mulgae", str(mulgae_bin), repo, 2.0, host="zcode"
    )
    assert m_bad["status"] == "degraded"
    assert m_bad["reason"] == "invalid_strict_mcp_keys"
    assert "timeout" in m_bad["stripped_keys"]

    g_dis = inspect_tools.inspect_global_mcp_scope(
        "gaori", str(gaori_bin), repo, 2.0, host="zcode"
    )
    assert g_dis["status"] == "degraded"
    assert g_dis["reason"] == "registration_disabled"

    s_eager = inspect_tools.inspect_global_mcp_scope(
        "sorage", str(sorage_bin), repo, 2.0, host="zcode"
    )
    assert s_eager["status"] == "degraded"
    assert s_eager["reason"] == "always_load_must_be_false"

    ooo_dis = inspect_ouroboros.inspect_ouroboros(
        inspect_tools, Path("/"), 5.0, host="zcode"
    )
    assert ooo_dis["status"] == "degraded"
    assert ooo_dis["mcp_registration"]["reason"] == "registration_disabled"

    # Missing env.HAEPARI_HOME on mulgae degrades cleanly.
    doc["mcp"]["servers"]["mulgae"].pop("timeout")
    doc["mcp"]["servers"]["mulgae"].pop("env")
    config_path.write_text(json.dumps(doc), encoding="utf-8")
    m_no_haepari = inspect_tools.inspect_global_mcp_scope(
        "mulgae", str(mulgae_bin), repo, 2.0, host="zcode"
    )
    assert m_no_haepari["status"] == "degraded"
    assert m_no_haepari["reason"] == "haepari_home_missing"

    # Repository-local .zcode/config.json overrides global cleanly.
    local_cfg = repo / ".zcode/config.json"
    local_cfg.parent.mkdir(parents=True)
    local_cfg.write_text(
        json.dumps(
            {
                "mcp": {
                    "servers": {
                        "mulgae": {
                            "type": "stdio",
                            "command": str(mulgae_bin),
                            "args": ["mcp", "--project-root", str(repo)],
                            "timeoutMs": 7501000,
                            "alwaysLoad": False,
                            "env": {"HAEPARI_HOME": str(tmp_path / "haepari")},
                        }
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    scoped = inspect_tools.inspect_mulgae_mcp(repo, str(mulgae_bin), 2.0, host="zcode")
    assert scoped["status"] == "configured"
    assert scoped["effective_scope"] == "local"


def test_zcode_legacy_orphan_detection_and_readonly_hook_trust(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    zcode_store = tmp_path / "zcode-store"
    plugins_dir = zcode_store / "cli/plugins"
    (plugins_dir / "marketplaces/aquarium-for-glm").mkdir(parents=True)
    (plugins_dir / "cache/aquarium-for-glm").mkdir(parents=True)
    (plugins_dir / "known_marketplaces.json").write_text(
        json.dumps({"aquarium-for-glm": {"source": "github"}}), encoding="utf-8"
    )
    (plugins_dir / "installed_plugins.json").write_text(
        json.dumps({"plugins": {"aquarium@aquarium-for-glm": {"version": "0.1.17"}}}),
        encoding="utf-8",
    )

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(zcode_store))
    monkeypatch.setattr(inspect_global_tools, "load_inspector", lambda: inspect_tools)

    payload = inspect_global_tools.inspect_global(
        str(repo), 2.0, host="zcode", components=("herdr-zcode",)
    )
    assert payload["host"] == "zcode"
    assert payload["host_companions"] == {"zcode": []}
    assert "herdr-zcode" in payload["tools"]
    orphans = payload["host_legacy_plugins"]
    assert orphans["status"] == "degraded"
    assert orphans["reason"] == "legacy_aquarium_for_glm_present"
    assert {row["kind"] for row in orphans["orphans"]} == {
        "marketplace_dir",
        "cache_dir",
        "known_marketplace_entry",
        "installed_plugin_entry",
    }
    assert (
        "zcode plugins uninstall aquarium@aquarium-for-glm --force"
        in orphans["migration_commands"]
    )

    # Read-only workspace hook-trust inspection: not_applicable when no workspace hooks exist.
    no_hooks = inspect_tools.inspect_zcode_hook_trust(repo)
    assert no_hooks["status"] == "not_applicable"
    assert no_hooks["workspace_hooks_present"] is False
    assert not (home / ".zcode/security").exists()

    # With workspace hooks declared, inspect storage.dir from ~/.zcode/cli/config.json read-only.
    (repo / ".zcode").mkdir()
    (repo / ".zcode/config.json").write_text(
        json.dumps({"hooks": {"PreToolUse": [{"matcher": "^Bash$"}]}}),
        encoding="utf-8",
    )
    custom_sec_root = tmp_path / "custom-zcode-security-root"
    user_cfg = home / ".zcode/cli/config.json"
    user_cfg.parent.mkdir(parents=True)
    user_cfg.write_text(
        json.dumps({"storage": {"dir": str(custom_sec_root)}}), encoding="utf-8"
    )
    missing_trust = inspect_tools.inspect_zcode_hook_trust(repo)
    assert missing_trust["status"] == "missing"
    assert missing_trust["trust_file"] == str(
        custom_sec_root / "security/workspace-hook-trust-v1.json"
    )

    trust_file = custom_sec_root / "security/workspace-hook-trust-v1.json"
    trust_file.parent.mkdir(parents=True)
    trust_file.write_text(
        json.dumps({"schemaVersion": 1, "records": [{"workspacePath": str(repo)}]}),
        encoding="utf-8",
    )
    present_trust = inspect_tools.inspect_zcode_hook_trust(repo)
    assert present_trust["status"] == "present"
    assert present_trust["entry_count"] == 1
    assert present_trust["workspace_trusted"] is True

    trust_file.write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "records": [{"workspacePath": str(tmp_path / "other")}],
            }
        ),
        encoding="utf-8",
    )
    untrusted = inspect_tools.inspect_zcode_hook_trust(repo)
    assert untrusted["status"] == "present"
    assert untrusted["workspace_trusted"] is False

    # Relative storage.dir resolves against home, not process cwd
    user_cfg.write_text(
        json.dumps({"storage": {"dir": "rel-zcode-store"}}), encoding="utf-8"
    )
    rel_trust = inspect_tools.inspect_zcode_hook_trust(repo)
    assert rel_trust["trust_file"] == str(
        home / "rel-zcode-store/security/workspace-hook-trust-v1.json"
    )


def test_claude_same_scope_distinct_signatures_report_duplicate_registration(
    tmp_path: Path, monkeypatch
) -> None:
    home = tmp_path / "home"
    claude_dir = home / ".claude-alt"
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    claude_dir.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))
    claude_json = claude_dir / ".claude.json"
    claude_json.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "mulgae": {"command": "/usr/local/bin/mulgae", "args": ["mcp"]},
                    "mulgae-alt": {"command": "/opt/bin/mulgae-alt", "args": ["serve"]},
                }
            }
        ),
        encoding="utf-8",
    )
    # Match entries by known server keys or _collect_claude_mcp_candidates filter
    entries = [
        {
            "scope": "global",
            "source": str(claude_json),
            "key": "mulgae",
            "kind": "mcp_server",
            "server": {"command": "/usr/local/bin/mulgae", "args": ["mcp"]},
            "signature": ("/usr/local/bin/mulgae", ("mcp",)),
        },
        {
            "scope": "global",
            "source": str(claude_json),
            "key": "mulgae-alt",
            "kind": "mcp_server",
            "server": {"command": "/opt/bin/mulgae-alt", "args": ["serve"]},
            "signature": ("/opt/bin/mulgae-alt", ("serve",)),
        },
    ]
    dups, reason = inspect_tools._find_claude_duplicate_entries(entries)
    assert len(dups) == 2
    assert reason == "duplicate_mcp_registration"


def test_plugin_scripts_do_not_write_bytecode_into_installed_tree(
    tmp_path: Path,
) -> None:
    plugin_copy = tmp_path / "aquarium-plugin"
    shutil.copytree(
        ROOT / "plugins/aquarium",
        plugin_copy,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    home = tmp_path / "home"
    home.mkdir()
    env = os.environ.copy()
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    env["HOME"] = str(home)

    global_proc = subprocess.run(
        [
            sys.executable,
            str(
                plugin_copy / "skills/dev-setup-global/scripts/inspect_global_tools.py"
            ),
            "--repository",
            str(repo),
            "--host",
            "agy",
            "--component",
            "aquarium-status",
            "--component",
            "aquarium-python",
            "--component",
            "podway",
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert global_proc.returncode == 0, global_proc.stderr

    binding_proc = subprocess.run(
        [
            sys.executable,
            str(
                plugin_copy / "skills/goal-evaluator/scripts/bind_prepared_delivery.py"
            ),
            "--help",
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert binding_proc.returncode == 0, binding_proc.stderr

    assert list(plugin_copy.rglob("*.pyc")) == []
    assert list(plugin_copy.rglob("__pycache__")) == []


@pytest.mark.parametrize("host", ["agy", "claude", "codex", "zcode"])
@pytest.mark.parametrize(
    "version,config_payload,expected_supported,expected_status",
    [
        (
            "v0.1.20",
            {"schema_version": 2, "commands": [{"id": "unit"}]},
            False,
            "degraded",
        ),
        (
            "v0.1.21",
            {"schema_version": 2, "commands": [{"id": "unit"}]},
            False,
            "degraded",
        ),
        (
            "v0.2.0",
            {
                "schema": "gaori.config-check/v1",
                "tool_version": "v0.2.0",
                "source": {"revision": "sha256:abc"},
                "data": {"schema_version": 2, "commands": [{"id": "unit"}]},
            },
            False,
            "degraded",
        ),
        (
            "v0.2.1",
            {
                "schema": "gaori.config-check/v1",
                "tool_version": "v0.2.1",
                "source": {"revision": "sha256:abc"},
                "data": {"schema_version": 2, "commands": [{"id": "unit"}]},
            },
            True,
            "configured",
        ),
        (
            "v0.2.9",
            {
                "schema": "gaori.config-check/v1",
                "tool_version": "v0.2.9",
                "source": {"revision": "sha256:def"},
                "data": {"schema_version": 2, "commands": [{"id": "unit"}]},
            },
            True,
            "configured",
        ),
        (
            "v0.1.19",
            {"schema_version": 2, "commands": [{"id": "unit"}]},
            False,
            "degraded",
        ),
        (
            "v0.2.1-rc.1",
            {
                "schema": "gaori.config-check/v1",
                "tool_version": "v0.2.1-rc.1",
                "data": {"schema_version": 2},
            },
            False,
            "degraded",
        ),
        (
            "v0.3.0",
            {
                "schema": "gaori.config-check/v1",
                "tool_version": "v0.3.0",
                "data": {"schema_version": 2},
            },
            False,
            "degraded",
        ),
    ],
)
def test_gaori_version_admission_and_dual_read_config_check_across_four_hosts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    host: str,
    version: str,
    config_payload: dict[str, object],
    expected_supported: bool,
    expected_status: str,
) -> None:
    home = tmp_path / "home"
    repo = tmp_path / "repo"
    bin_dir = tmp_path / "bin"
    home.mkdir()
    (repo / ".gaori").mkdir(parents=True)
    (repo / ".gaori/tester.yaml").write_text("version: 2\n", encoding="utf-8")

    version_payload: dict[str, object] = {
        "name": "gaori",
        "version": version,
        "capabilities": ["context_refs"],
        "read_schemas": [
            {"command": "config check", "schema": "gaori.config-check/v1"},
            {"command": "runs show", "schema": "gaori.runs-show/v1"},
        ],
        "errors": [
            {"code": "publish_in_progress", "retryable": True},
            {"code": "config_invalid", "retryable": False},
        ],
    }
    _make_exec(
        bin_dir / "gaori",
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        f"if sys.argv[1:] == ['version', '--json']:\n"
        f"    print(json.dumps({version_payload!r}))\n"
        f"    raise SystemExit(0)\n"
        f"if sys.argv[1:] == ['--json', 'config', 'check']:\n"
        f"    print(json.dumps({config_payload!r}))\n"
        f"    raise SystemExit(0)\n"
        "raise SystemExit(2)\n",
    )
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    monkeypatch.setenv("ZCODE_STORAGE_DIR", str(home / ".zcode"))

    tool = inspect_tools.inspect_gaori(repo, 2.0, host=host)
    assert tool["version"] == version
    assert tool["version_supported"] is expected_supported
    assert tool["status"] == expected_status
    assert tool["probes"]["config_check"]["ok"] is True

    global_payload = inspect_global_tools.inspect_global(
        str(repo), 2.0, components=("gaori",), host=host
    )
    assert (
        global_payload["schema_version"] == "aquarium-dev-setup-global-inspection.v13"
    )
    assert global_payload["tools"]["gaori"]["cli"]["version"] == version
    assert (
        global_payload["tools"]["gaori"]["cli"]["version_supported"]
        is expected_supported
    )
    assert global_payload["tools"]["gaori"]["cli"]["status"] == (
        "installed" if expected_supported else "degraded"
    )
