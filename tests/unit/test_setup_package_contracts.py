"""Executable package containment and complete upstream inventory regressions."""

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LINK_CHECK = ROOT / "tests/support/local_references.rb"
INVENTORY = (
    ROOT / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_skill_inventory.py"
)
TREE_SHA = "a" * 40


def check_links(root):
    if shutil.which("ruby") is None:
        pytest.fail("Ruby is unavailable; install Ruby 3.3+ (macOS: brew install ruby)")
    return subprocess.run(
        ["ruby", str(LINK_CHECK), str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_published_plugin_resolves_without_repository(tmp_path):
    target = tmp_path / "installed-plugin"
    shutil.copytree(ROOT / "plugins/aquarium", target, symlinks=True)
    result = check_links(target)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "fault", [None, "null", "missing", "map", "command", "escape", "args"]
)
def test_package_validator_supports_optional_mcp_but_validates_advertised_declarations(
    tmp_path, fault
):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    plugin = tmp_path / "plugins/aquarium"
    manifest_path = plugin / ".codex-plugin/plugin.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["mcpServers"] = None if fault == "null" else "./fixture-mcp.json"
    manifest_path.write_text(json.dumps(manifest))
    launcher = plugin / "fixture-launcher"
    launcher.write_text("#!/bin/sh\nexit 0\n")
    launcher.chmod(0o755)
    server = {"command": "./fixture-launcher", "args": []}
    if fault == "command":
        server["command"] = False
    elif fault == "escape":
        server["command"] = "./../outside"
    elif fault == "args":
        server["args"] = "invalid"
    if fault != "missing":
        (plugin / "fixture-mcp.json").write_text(
            json.dumps({"mcpServers": [] if fault == "map" else {"fixture": server}})
        )
    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode == 0) is (fault is None), result.stderr


@pytest.mark.parametrize(
    "forbidden",
    [
        "hooks/hooks.json",
        "agents",
        "CLAUDE.md",
        ".mcp.json",
        "settings.json",
        "commands",
        "bin",
    ],
)
def test_package_validator_rejects_forbidden_root_paths(tmp_path, forbidden):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    target = tmp_path / "plugins/aquarium" / forbidden
    if forbidden in {"agents", "commands", "bin"}:
        target.mkdir(parents=True)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("{}\n", encoding="utf-8")
    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "forbidden plugin root path" in result.stderr


def test_package_validator_rejects_oversized_skill_body(tmp_path):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    skill = tmp_path / "plugins/aquarium/skills/status/SKILL.md"
    skill.write_text(
        skill.read_text(encoding="utf-8") + ("x" * 24_000) + "\n", encoding="utf-8"
    )
    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "24000" in result.stderr or "24_000" in result.stderr


def test_package_validator_rejects_empty_pretooluse_hook_group(tmp_path):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "plugins/aquarium/hosts/codex/hooks.json").write_text(
        json.dumps({"hooks": {"PreToolUse": [{"matcher": "^Bash$", "hooks": []}]}}),
        encoding="utf-8",
    )
    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "PreToolUse hook group has no command hooks" in result.stderr


def test_package_validator_rejects_empty_agy_pretooluse_hook_group(tmp_path):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "plugins/aquarium/hooks.json").write_text(
        json.dumps(
            {
                "aquarium-task-commit-gate": {
                    "enabled": True,
                    "PreToolUse": [{"matcher": "run_command", "hooks": []}],
                }
            }
        ),
        encoding="utf-8",
    )
    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "AGY PreToolUse hook group must contain at least one command hook" in (
        result.stderr
    )


@pytest.mark.parametrize(
    "mutation,expected_error",
    [
        ("isolation", "forbidden keys: isolation"),
        ("permissionMode", "forbidden keys: permissionMode"),
        ("hooks", "forbidden keys: hooks"),
        ("mcpServers", "forbidden keys: mcpServers"),
        ("skills", "forbidden keys: skills"),
        ("readonly_write_tool", "must omit mutating tools"),
        ("operator_missing_disallowed_agent", "must include Agent in disallowedTools"),
        ("oversized_skill_description", "skill description must be <= 1024"),
    ],
)
def test_package_validator_enforces_claude_agent_frontmatter_and_skill_description_cap(
    tmp_path, mutation, expected_error
):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)

    plugin = tmp_path / "plugins/aquarium"
    if mutation in {"isolation", "permissionMode", "hooks", "mcpServers", "skills"}:
        agent = plugin / "hosts/claude/agents/operator.md"
        text = agent.read_text(encoding="utf-8")
        extra = (
            "isolation: worktree\n"
            if mutation == "isolation"
            else "permissionMode: plan\n"
            if mutation == "permissionMode"
            else "hooks: {}\n"
            if mutation == "hooks"
            else "mcpServers: []\n"
            if mutation == "mcpServers"
            else "skills:\n  - task-commit\n"
        )
        agent.write_text(
            text.replace("model: inherit\n", f"model: inherit\n{extra}", 1),
            encoding="utf-8",
        )
    elif mutation == "readonly_write_tool":
        agent = plugin / "hosts/claude/agents/evaluator.md"
        text = agent.read_text(encoding="utf-8")
        agent.write_text(
            text.replace("tools: Read, Grep, Glob, Bash", "tools: Read, Write"),
            encoding="utf-8",
        )
    elif mutation == "operator_missing_disallowed_agent":
        agent = plugin / "hosts/claude/agents/operator.md"
        text = agent.read_text(encoding="utf-8")
        agent.write_text(text.replace("disallowedTools: Agent\n", ""), encoding="utf-8")
    elif mutation == "oversized_skill_description":
        skill = plugin / "skills/status/SKILL.md"
        long_desc = "a" * 1025
        skill.write_text(
            f'---\nname: status\ndescription: "{long_desc}"\ndisable-model-invocation: true\n---\n\n# Status\n',
            encoding="utf-8",
        )

    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert expected_error in result.stderr


@pytest.mark.parametrize(
    "fault,expected_error",
    [
        (
            "enable_model_invocation",
            "initiative commander must disable model invocation",
        ),
        (
            "allow_implicit_invocation",
            "initiative commander must require explicit invocation",
        ),
    ],
)
def test_package_validator_enforces_initiative_commander_explicit_gating(
    tmp_path, fault, expected_error
):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)

    plugin = tmp_path / "plugins/aquarium"
    if fault == "enable_model_invocation":
        skill = plugin / "skills/initiative-commander/SKILL.md"
        skill.write_text(
            skill.read_text(encoding="utf-8").replace(
                "disable-model-invocation: true\n", "", 1
            ),
            encoding="utf-8",
        )
    else:
        ui = plugin / "skills/initiative-commander/agents/openai.yaml"
        ui.write_text(
            ui.read_text(encoding="utf-8").replace(
                "allow_implicit_invocation: false", "allow_implicit_invocation: true", 1
            ),
            encoding="utf-8",
        )

    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert expected_error in result.stderr


@pytest.mark.parametrize(
    "relative_path",
    [
        "references/host-runtime-adapter.md",
        "references/hosts/agy.md",
        "references/hosts/claude.md",
        "references/hosts/codex.md",
        "references/hosts/zcode.md",
    ],
)
@pytest.mark.parametrize("fault", ["missing", "symlink"])
def test_package_validator_rejects_missing_or_symlinked_host_runtime_adapters(
    tmp_path, relative_path, fault
):
    shutil.copytree(ROOT / "plugins/aquarium", tmp_path / "plugins/aquarium")
    shutil.copytree(ROOT / ".agents/plugins", tmp_path / ".agents/plugins")
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    (tmp_path / "tests/support").mkdir(parents=True)
    shutil.copy2(ROOT / "tests/validate.rb", tmp_path / "tests/validate.rb")
    shutil.copy2(LINK_CHECK, tmp_path / "tests/support/local_references.rb")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)

    target = tmp_path / "plugins/aquarium" / relative_path
    if fault == "missing":
        target.unlink()
    else:
        outside = tmp_path / "outside-adapter.md"
        outside.write_text("# Outside\n", encoding="utf-8")
        target.unlink()
        target.symlink_to(outside)

    result = subprocess.run(
        ["ruby", str(tmp_path / "tests/validate.rb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert relative_path in result.stderr
    if fault == "missing":
        assert "missing local path" in result.stderr
    else:
        assert (
            "regular non-symlink file" in result.stderr
            or "symlink is not a package input" in result.stderr
        )


@pytest.mark.parametrize("target", ["../outside.md", "missing.md", "linked.md"])
def test_package_rejects_escape_missing_and_symlink(tmp_path, target):
    plugin = tmp_path / "plugin"
    plugin.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("outside\n")
    (plugin / "linked.md").symlink_to(outside)
    (plugin / "SKILL.md").write_text(f"[resource]({target})\n")
    assert check_links(plugin).returncode != 0


def metadata():
    return {
        "sha": TREE_SHA,
        "truncated": False,
        "tree": [
            {
                "path": "skills/use-example",
                "type": "tree",
                "mode": "040000",
                "sha": "b" * 40,
            },
            {
                "path": "skills/use-example/SKILL.md",
                "type": "blob",
                "mode": "100644",
                "sha": "c" * 40,
            },
            {
                "path": "skills/use-example/references",
                "type": "tree",
                "mode": "040000",
                "sha": "d" * 40,
            },
            {
                "path": "skills/use-example/references/new.md",
                "type": "blob",
                "mode": "100644",
                "sha": "e" * 40,
            },
        ],
    }


def run_inventory(
    document, tree_sha=TREE_SHA, skill_path="skills/use-example", raw=None
):
    import sys

    return subprocess.run(
        [
            sys.executable,
            str(INVENTORY),
            "--tree-sha",
            tree_sha,
            "--skill-path",
            skill_path,
        ],
        check=False,
        input=json.dumps(document) if raw is None else raw,
        capture_output=True,
        text=True,
    )


def test_inventory_includes_new_producer_files():
    result = run_inventory(metadata())
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout)["files"] == [
        {"path": "SKILL.md", "blob_sha": "c" * 40, "mode": "100644"},
        {"path": "references/new.md", "blob_sha": "e" * 40, "mode": "100644"},
    ]


@pytest.mark.parametrize(
    "case",
    [
        "truncated",
        "wrong-tree",
        "duplicate",
        "escape",
        "symlink",
        "submodule",
        "missing-skill",
        "missing-directory",
        "invalid-blob",
        "mode-list",
    ],
)
def test_inventory_refuses_incomplete_or_unsafe_source(case):
    document = copy.deepcopy(metadata())
    if case == "truncated":
        document["truncated"] = True
    elif case == "wrong-tree":
        document["sha"] = "f" * 40
    elif case == "duplicate":
        document["tree"].append(document["tree"][-1])
    elif case == "escape":
        document["tree"][-1]["path"] = "skills/use-example/../escape"
    elif case == "symlink":
        document["tree"][-1]["mode"] = "120000"
    elif case == "submodule":
        document["tree"][-1].update(type="commit", mode="160000")
    elif case == "missing-directory":
        document["tree"].pop(0)
    elif case == "invalid-blob":
        document["tree"][-1]["sha"] = "short"
    elif case == "mode-list":
        document["tree"][-1]["mode"] = ["100644"]
    else:
        document["tree"].pop(1)
    result = run_inventory(document)
    assert result.returncode == 2
    assert "error" in json.loads(result.stdout)
    assert not result.stderr


def test_link_parent_traversal_cannot_hide_symlink(tmp_path):
    plugin = tmp_path / "plugin"
    plugin.mkdir()
    outside = tmp_path / "outside"
    (outside / "directory").mkdir(parents=True)
    (plugin / "link").symlink_to(outside / "directory", target_is_directory=True)
    (plugin / "target.md").write_text("inside\n")
    (outside / "target.md").write_text("outside\n")
    (plugin / "SKILL.md").write_text("[target](link/../target.md)\n")
    result = check_links(plugin)
    assert result.returncode != 0
    assert "symlink" in result.stderr


def test_nested_links_can_reach_package_root(tmp_path):
    (tmp_path / "skills/example").mkdir(parents=True)
    (tmp_path / "target.md").write_text("resource\n")
    (tmp_path / "skills/example/SKILL.md").write_text(
        "[target](../../target.md)\n[root](../../)\n"
    )
    result = check_links(tmp_path)
    assert result.returncode == 0, result.stderr


def test_guide_links_follow_canonical_document_migration(tmp_path):
    source = tmp_path / "legacy/labels.md"
    source.parent.mkdir()
    source.write_text("# Label policy\n\nTrim surrounding whitespace.\n")
    destination = tmp_path / "docs/specs/labels.md"
    guide = tmp_path / "src/catalog/AGENTS.md"
    guide.parent.mkdir(parents=True)
    guide.write_text("[Label policy](../../legacy/labels.md)\n")
    assert not destination.exists()
    result = check_links(tmp_path)
    assert result.returncode == 0, result.stderr

    original = source.read_bytes()
    destination.parent.mkdir(parents=True)
    source.rename(destination)
    assert not source.exists()
    assert destination.read_bytes() == original
    assert check_links(tmp_path).returncode != 0

    guide.write_text("[Label policy](../../docs/specs/labels.md)\n")
    result = check_links(tmp_path)
    assert result.returncode == 0, result.stderr


def test_feature_move_requires_rebased_guide_links(tmp_path):
    canonical = tmp_path / "docs/specs/labels.md"
    canonical.parent.mkdir(parents=True)
    canonical.write_text("# Label policy\n\nTrim surrounding whitespace.\n")
    feature = tmp_path / "src/catalog"
    feature.mkdir(parents=True)
    (feature / "labels.py").write_text(
        "def normalize(value):\n    return value.strip()\n"
    )
    guide = feature / "AGENTS.md"
    guide.write_text("[Label policy](../../docs/specs/labels.md)\n")
    result = check_links(tmp_path)
    assert result.returncode == 0, result.stderr

    destination = tmp_path / "src/products/catalog"
    destination.parent.mkdir()
    feature.rename(destination)
    assert not feature.exists()
    assert (destination / "labels.py").is_file()
    assert check_links(tmp_path).returncode != 0

    (destination / "AGENTS.md").write_text(
        "[Label policy](../../../docs/specs/labels.md)\n"
    )
    result = check_links(tmp_path)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "arguments", [{"tree_sha": "abc"}, {"skill_path": "skills/use-example/.."}]
)
def test_inventory_invalid_selection_is_structured(arguments):
    result = run_inventory(metadata(), **arguments)
    assert result.returncode == 2
    assert json.loads(result.stdout)["error"]["code"] == "invalid_inventory"
    assert not result.stderr


def test_inventory_preserves_executable_mode():
    document = metadata()
    document["tree"][-1]["mode"] = "100755"
    result = run_inventory(document)
    assert result.returncode == 0
    assert json.loads(result.stdout)["schema_version"] == "aquarium-skill-inventory/v1"
    assert json.loads(result.stdout)["files"][-1]["mode"] == "100755"


def test_inventory_malformed_and_deep_json_errors_are_structured():
    for raw in (
        "{",
        "[" * 2000 + "]" * 2000,
        "[]",
        "null",
        json.dumps({**metadata(), "tree": {}}),
        json.dumps({**metadata(), "tree": [1]}),
    ):
        result = run_inventory(None, raw=raw)
        assert result.returncode == 2
        assert json.loads(result.stdout)["error"]["code"] == "invalid_inventory"
        assert not result.stderr
