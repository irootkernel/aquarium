import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "candidate_artifact", Path(__file__).parents[1] / "vm/candidate_artifact.py"
)
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


@pytest.fixture
def payload(tmp_path):
    repository = tmp_path / "repository"
    repository.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.name", "Fixture"],
        ["config", "user.email", "fixture@example.invalid"],
    ):
        subprocess.run(["git", "-C", str(repository), *args], check=True)
    plugin = repository / "plugins/aquarium/.codex-plugin/plugin.json"
    plugin.parent.mkdir(parents=True)
    plugin.write_text('{"name":"aquarium","version":"0.1.22"}')
    executable = repository / "plugins/aquarium/tool"
    executable.write_text("#!/bin/sh\nexit 0\n")
    executable.chmod(0o755)
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-qm", "fixture"], check=True
    )
    sha = subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "HEAD"], text=True
    ).strip()
    output = tmp_path / "output"
    output.mkdir()
    return repository, sha, output


def test_build_without_channel_or_makefile_preserves_payload_identity(payload):
    repository, sha, output = payload
    manifest = builder.build(repository, sha, output)
    artifact = output / "marketplace"
    assert manifest["git_sha"] == sha
    assert manifest["development_version"] == f"v0.1.22-dev.{sha[:12]}"
    assert manifest["sha256"] == builder.artifact_digest(artifact)
    assert (artifact / "plugins/aquarium/tool").stat().st_mode & 0o777 == 0o755
    plugin = json.loads(
        (artifact / "plugins/aquarium/.codex-plugin/plugin.json").read_text()
    )
    assert plugin["version"] == f"0.1.22-dev.{sha[:12]}"


def test_dirty_or_wrong_selected_commit_is_refused_before_output(payload):
    repository, sha, output = payload
    with pytest.raises(builder.ArtifactError):
        builder.build(repository, "0" * 40, output)
    (repository / "uncommitted").write_text("uncommitted")
    with pytest.raises(builder.ArtifactError):
        builder.build(repository, sha, output)
    assert not list(output.iterdir())


def test_nonempty_and_symlink_output_are_refused(payload, tmp_path):
    repository, sha, output = payload
    (output / "sentinel").write_text("preserve")
    with pytest.raises(builder.ArtifactError):
        builder.build(repository, sha, output)
    link = tmp_path / "link"
    link.symlink_to(output, target_is_directory=True)
    with pytest.raises(builder.ArtifactError):
        builder.build(repository, sha, link)
    assert (output / "sentinel").read_text() == "preserve"


def test_digest_refuses_symlinks_and_distinguishes_prefix_paths(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a/file").write_text("nested")
    (tmp_path / "a.txt").write_text("sibling")
    before = builder.artifact_digest(tmp_path)
    (tmp_path / "a/file").write_text("changed")
    assert builder.artifact_digest(tmp_path) != before
    (tmp_path / "alias").symlink_to(tmp_path / "a/file")
    with pytest.raises(builder.ArtifactError):
        builder.artifact_digest(tmp_path)


def test_build_stamps_all_present_committed_manifests_and_rejects_mismatch(payload):
    repository, _sha, output = payload
    host_manifests = (
        ".antigravity-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        ".codex-plugin/plugin.json",
        ".zcode-plugin/plugin.json",
    )
    for rel in host_manifests:
        target = repository / "plugins/aquarium" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('{"name":"aquarium","version":"0.1.22"}\n', encoding="utf-8")
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-qm", "all-manifests"], check=True
    )
    sha = subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "HEAD"], text=True
    ).strip()

    manifest = builder.build(repository, sha, output)
    artifact = output / "marketplace"
    assert manifest["development_version"] == f"v0.1.22-dev.{sha[:12]}"
    for rel in host_manifests:
        stamped = json.loads((artifact / "plugins/aquarium" / rel).read_text())
        assert stamped == {
            "name": "aquarium",
            "version": f"0.1.22-dev.{sha[:12]}",
        }

    (repository / "plugins/aquarium/.claude-plugin/plugin.json").write_text(
        '{"name":"aquarium","version":"0.1.99"}\n', encoding="utf-8"
    )
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-qm", "mismatch"], check=True
    )
    bad_sha = subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "HEAD"], text=True
    ).strip()
    bad_output = output.parent / "bad-output"
    bad_output.mkdir()
    with pytest.raises(builder.ArtifactError, match="disagree"):
        builder.build(repository, bad_sha, bad_output)
    assert not list(bad_output.iterdir())


def _create_four_host_fixture(tmp_path: Path) -> tuple[Path, str]:
    repository = tmp_path / "four-host-repo"
    repository.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.name", "Fixture"],
        ["config", "user.email", "fixture@example.invalid"],
    ):
        subprocess.run(["git", "-C", str(repository), *args], check=True)

    files = {
        ".agents/plugins/marketplace.json": json.dumps(
            {
                "name": "root-kernel",
                "plugins": [
                    {
                        "name": "aquarium",
                        "source": {"source": "local", "path": "./plugins/aquarium"},
                    }
                ],
            }
        )
        + "\n",
        ".claude-plugin/marketplace.json": json.dumps(
            {
                "name": "root-kernel",
                "owner": {"name": "Root Kernel", "email": "cs@rootkernel.xyz"},
                "metadata": {"description": "Fixture marketplace."},
                "plugins": [
                    {
                        "name": "aquarium",
                        "source": "./plugins/aquarium",
                        "description": "Fixture plugin.",
                    }
                ],
            }
        )
        + "\n",
        "plugins/aquarium/.antigravity-plugin/plugin.json": json.dumps(
            {"name": "aquarium", "version": "0.1.23", "logo": "assets/logo.svg"}
        )
        + "\n",
        "plugins/aquarium/.claude-plugin/plugin.json": json.dumps(
            {
                "name": "aquarium",
                "version": "0.1.23",
                "hooks": "./hosts/claude/hooks.json",
            }
        )
        + "\n",
        "plugins/aquarium/.claude-plugin/icon.png": "png-bytes",
        "plugins/aquarium/.codex-plugin/plugin.json": json.dumps(
            {
                "name": "aquarium",
                "version": "0.1.23",
                "skills": "./skills/",
                "hooks": "./hosts/codex/hooks.json",
            }
        )
        + "\n",
        "plugins/aquarium/.zcode-plugin/plugin.json": json.dumps(
            {
                "name": "aquarium",
                "version": "0.1.23",
                "hooks": "./hosts/zcode/hooks.json",
            }
        )
        + "\n",
        "plugins/aquarium/README.md": "# Aquarium\n",
        "plugins/aquarium/hooks.json": '{"aquarium-task-commit-gate":{"enabled":true}}\n',
        "plugins/aquarium/hooks/task_commit_gate.py": "print('gate')\n",
        "plugins/aquarium/hosts/claude/hooks.json": '{"hooks":{"PreToolUse":[]}}\n',
        "plugins/aquarium/hosts/codex/hooks.json": '{"hooks":{"PreToolUse":[]}}\n',
        "plugins/aquarium/hosts/zcode/hooks.json": '{"hooks":{"PreToolUse":[]}}\n',
        "plugins/aquarium/rules/aquarium-agy-runtime.md": "# Rule\n",
        "plugins/aquarium/assets/logo.svg": "<svg/>\n",
        "plugins/aquarium/assets/hero.png": "hero-bytes",
        "plugins/aquarium/skills/demo/SKILL.md": "---\nname: demo\ndescription: demo\n---\nbody\n",
        "plugins/aquarium/skills/demo/agents/openai.yaml": "interface:\n  default_prompt: demo\n",
    }
    for rel, content in files.items():
        target = repository / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-qm", "four-host-fixture"],
        check=True,
    )
    sha = subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "HEAD"], text=True
    ).strip()
    return repository, sha


def test_build_host_isolates_foreign_metadata_and_is_deterministic(tmp_path):
    repository, sha = _create_four_host_fixture(tmp_path)
    expected_version = f"0.1.23-dev.{sha[:12]}"

    assert builder.SUPPORTED_HOSTS == ("agy", "claude", "codex", "zcode")

    expectations = {
        "agy": {
            "artifact_path": "plugin",
            "manifest_path": "plugin/.antigravity-plugin/plugin.json",
            "must_exist": (
                "plugin/.antigravity-plugin/plugin.json",
                "plugin/README.md",
                "plugin/hooks.json",
                "plugin/hooks/task_commit_gate.py",
                "plugin/rules/aquarium-agy-runtime.md",
                "plugin/assets/logo.svg",
                "plugin/skills/demo/SKILL.md",
            ),
            "must_absent": (
                "plugin/.claude-plugin",
                "plugin/.codex-plugin",
                "plugin/.zcode-plugin",
                "plugin/hosts",
                "plugin/assets/hero.png",
                "plugin/skills/demo/agents",
                "marketplace",
            ),
        },
        "claude": {
            "artifact_path": "marketplace",
            "manifest_path": "marketplace/plugins/aquarium/.claude-plugin/plugin.json",
            "must_exist": (
                "marketplace/.claude-plugin/marketplace.json",
                "marketplace/plugins/aquarium/.claude-plugin/plugin.json",
                "marketplace/plugins/aquarium/.claude-plugin/icon.png",
                "marketplace/plugins/aquarium/hosts/claude/hooks.json",
                "marketplace/plugins/aquarium/hooks/task_commit_gate.py",
                "marketplace/plugins/aquarium/skills/demo/SKILL.md",
            ),
            "must_absent": (
                "marketplace/.agents",
                "marketplace/plugins/aquarium/.antigravity-plugin",
                "marketplace/plugins/aquarium/.codex-plugin",
                "marketplace/plugins/aquarium/.zcode-plugin",
                "marketplace/plugins/aquarium/hooks.json",
                "marketplace/plugins/aquarium/rules",
                "marketplace/plugins/aquarium/hosts/codex",
                "marketplace/plugins/aquarium/hosts/zcode",
            ),
        },
        "codex": {
            "artifact_path": "marketplace",
            "manifest_path": "marketplace/plugins/aquarium/.codex-plugin/plugin.json",
            "must_exist": (
                "marketplace/.agents/plugins/marketplace.json",
                "marketplace/plugins/aquarium/.codex-plugin/plugin.json",
                "marketplace/plugins/aquarium/hosts/codex/hooks.json",
                "marketplace/plugins/aquarium/assets/hero.png",
                "marketplace/plugins/aquarium/skills/demo/agents/openai.yaml",
            ),
            "must_absent": (
                "marketplace/.claude-plugin",
                "marketplace/plugins/aquarium/.antigravity-plugin",
                "marketplace/plugins/aquarium/.claude-plugin",
                "marketplace/plugins/aquarium/.zcode-plugin",
                "marketplace/plugins/aquarium/hooks.json",
                "marketplace/plugins/aquarium/rules",
                "marketplace/plugins/aquarium/hosts/claude",
                "marketplace/plugins/aquarium/hosts/zcode",
            ),
        },
        "zcode": {
            "artifact_path": "marketplace",
            "manifest_path": "marketplace/plugins/aquarium/.zcode-plugin/plugin.json",
            "must_exist": (
                "marketplace/.claude-plugin/marketplace.json",
                "marketplace/plugins/aquarium/.zcode-plugin/plugin.json",
                "marketplace/plugins/aquarium/hosts/zcode/hooks.json",
                "marketplace/plugins/aquarium/hooks/task_commit_gate.py",
                "marketplace/plugins/aquarium/skills/demo/SKILL.md",
            ),
            "must_absent": (
                "marketplace/.agents",
                "marketplace/plugins/aquarium/.antigravity-plugin",
                "marketplace/plugins/aquarium/.claude-plugin",
                "marketplace/plugins/aquarium/.codex-plugin",
                "marketplace/plugins/aquarium/hooks.json",
                "marketplace/plugins/aquarium/rules",
                "marketplace/plugins/aquarium/hosts/claude",
                "marketplace/plugins/aquarium/hosts/codex",
                "marketplace/plugins/aquarium/skills/demo/agents",
            ),
        },
    }

    for host, spec in expectations.items():
        out_a = tmp_path / f"out-{host}-a"
        out_b = tmp_path / f"out-{host}-b"
        out_a.mkdir()
        out_b.mkdir()
        first = builder.build_host(repository, sha, out_a, host)
        second = builder.build_host(repository, sha, out_b, host)
        assert first == second
        assert first["artifact_kind"] == f"{host}-plugin"
        assert first["artifact_path"] == spec["artifact_path"]
        assert first["development_version"] == f"v{expected_version}"
        assert first["sha256"] == builder.artifact_digest(out_a / spec["artifact_path"])
        stamped = json.loads((out_a / spec["manifest_path"]).read_text("utf-8"))
        assert stamped["version"] == expected_version
        for rel in spec["must_exist"]:
            assert (out_a / rel).exists(), f"{host}: missing {rel}"
        for rel in spec["must_absent"]:
            assert not (out_a / rel).exists(), f"{host}: unexpected {rel}"


def test_build_host_rejects_unknown_host_and_missing_target_manifest(payload, tmp_path):
    repository, sha, output = payload
    with pytest.raises(builder.ArtifactError, match="unsupported host"):
        builder.build_host(repository, sha, output, "grok")
    with pytest.raises(builder.ArtifactError, match="missing agy manifest"):
        builder.build_host(repository, sha, output, "agy")
    with pytest.raises(builder.ArtifactError, match="missing required codex file"):
        builder.build_host(repository, sha, output, "codex")
    assert not list(output.iterdir())
