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


def test_build_worktree_and_host_worktree_seal_dirty_branch_and_linked_worktree(
    tmp_path,
):
    repository, base_sha = _create_four_host_fixture(tmp_path)
    (repository / ".gitignore").write_text("*.ignored\n", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(repository), "checkout", "-qb", "feat/worktree-dev"],
        check=True,
    )
    (repository / "plugins/aquarium/skills/demo/SKILL.md").write_text(
        "---\nname: demo\ndescription: dirty edit\n---\nupdated body\n",
        encoding="utf-8",
    )
    (repository / "plugins/aquarium/skills/demo/extra.md").write_text(
        "untracked non-ignored skill file\n", encoding="utf-8"
    )
    (repository / "plugins/aquarium/local.ignored").write_text(
        "must not be sealed\n", encoding="utf-8"
    )

    out_unified = tmp_path / "worktree-unified"
    out_unified.mkdir()
    manifest = builder.build_worktree(repository, out_unified)
    payload_sha = manifest["payload_tree_sha256"]
    expected_stamp = f"0.1.23-dev.worktree.{payload_sha[:12]}"
    assert manifest["source_mode"] == "worktree"
    assert manifest["git_sha"] == base_sha
    assert manifest["base_commit"] == base_sha
    assert manifest["worktree_dirty"] is True
    assert manifest["development_version"] == f"v{expected_stamp}"
    assert (out_unified / "marketplace/plugins/aquarium/skills/demo/extra.md").exists()
    assert not (out_unified / "marketplace/plugins/aquarium/local.ignored").exists()

    profile_spec = importlib.util.spec_from_file_location(
        "candidate_artifact_test_validate_profiles",
        Path(__file__).parents[1] / "vm/profiles/validate_profiles.py",
    )
    profile_validator = importlib.util.module_from_spec(profile_spec)
    profile_spec.loader.exec_module(profile_validator)
    assert manifest[
        "skill_tree_sha256"
    ] == profile_validator.tree_digest_from_directory(
        out_unified / "marketplace/plugins/aquarium/skills"
    )

    out_agy = tmp_path / "worktree-agy"
    out_agy.mkdir()
    agy_manifest = builder.build_host_worktree(
        repository, out_agy, "agy", stamp_sha12=payload_sha[:12]
    )
    assert agy_manifest["source_mode"] == "worktree"
    assert agy_manifest["development_version"] == f"v{expected_stamp}"
    assert agy_manifest["artifact_path"] == "plugin"
    assert agy_manifest[
        "skill_tree_sha256"
    ] == profile_validator.tree_digest_from_directory(out_agy / "plugin/skills")
    assert not (out_agy / "plugin/skills/demo/agents").exists()

    # Linked Git worktree (.git is a regular file, not a directory) is supported.
    linked = tmp_path / "linked-worktree"
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "worktree",
            "add",
            "-q",
            "-b",
            "wt-link",
            str(linked),
        ],
        check=True,
    )
    assert (linked / ".git").is_file()
    out_linked = tmp_path / "linked-out"
    out_linked.mkdir()
    linked_manifest = builder.build_worktree(linked, out_linked)
    assert linked_manifest["source_mode"] == "worktree"
    assert linked_manifest["worktree_dirty"] is False


def test_worktree_refuses_symlinks_pycache_and_unstaged_deletions(tmp_path):
    repository, _sha = _create_four_host_fixture(tmp_path)

    # Unstaged deletion is refused; staged `git rm` succeeds.
    readme = repository / "plugins/aquarium/README.md"
    readme.unlink()
    out_missing = tmp_path / "out-missing"
    out_missing.mkdir()
    with pytest.raises(builder.ArtifactError, match="missing on disk"):
        builder.build_worktree(repository, out_missing)
    subprocess.run(
        ["git", "-C", str(repository), "rm", "-q", "plugins/aquarium/README.md"],
        check=True,
    )
    manifest = builder.build_worktree(repository, out_missing)
    assert manifest["source_mode"] == "worktree"
    assert not (out_missing / "marketplace/plugins/aquarium/README.md").exists()

    # Symlink inside worktree payload is refused.
    link = repository / "plugins/aquarium/skills/demo/alias.md"
    link.symlink_to(repository / "plugins/aquarium/skills/demo/SKILL.md")
    out_link = tmp_path / "out-link"
    out_link.mkdir()
    with pytest.raises(builder.ArtifactError, match="symbolic link"):
        builder.build_worktree(repository, out_link)
    link.unlink()

    # Unignored __pycache__ is refused.
    cache = repository / "plugins/aquarium/hooks/__pycache__/gate.pyc"
    cache.parent.mkdir(parents=True)
    cache.write_bytes(b"pyc")
    out_cache = tmp_path / "out-cache"
    out_cache.mkdir()
    with pytest.raises(builder.ArtifactError, match="bytecode cache"):
        builder.build_worktree(repository, out_cache)


def test_payload_tree_sha256_invariance_across_worktree_commit_and_version_bump(
    tmp_path,
):
    repository, _base_sha = _create_four_host_fixture(tmp_path)
    skill = repository / "plugins/aquarium/skills/demo/SKILL.md"
    skill.write_text(
        "---\nname: demo\ndescription: v2\n---\nchanged\n", encoding="utf-8"
    )

    wt_unified = builder.compute_payload_digest(repository, source="worktree")
    wt_agy = builder.compute_payload_digest(repository, source="worktree", host="agy")
    wt_claude = builder.compute_payload_digest(
        repository, source="worktree", host="claude"
    )

    out_wt = tmp_path / "wt"
    out_wt.mkdir()
    wt_manifest = builder.build_worktree(repository, out_wt)
    assert wt_manifest["payload_tree_sha256"] == wt_unified["payload_tree_sha256"]
    assert wt_manifest["skill_tree_sha256"] == wt_unified["skill_tree_sha256"]

    # Commit the exact same plugin bytes (plus an unrelated docs file).
    (repository / "README.md").write_text("unrelated repo doc\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-qm", "commit-verified-bytes"],
        check=True,
    )
    committed_sha = subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "HEAD"], text=True
    ).strip()

    head_unified = builder.compute_payload_digest(repository, source="committed")
    head_agy = builder.compute_payload_digest(
        repository, source="committed", host="agy"
    )
    head_claude = builder.compute_payload_digest(
        repository, source="committed", host="claude"
    )
    assert head_unified["payload_tree_sha256"] == wt_unified["payload_tree_sha256"]
    assert head_unified["skill_tree_sha256"] == wt_unified["skill_tree_sha256"]
    assert head_agy["payload_tree_sha256"] == wt_agy["payload_tree_sha256"]
    assert head_claude["payload_tree_sha256"] == wt_claude["payload_tree_sha256"]

    out_committed = tmp_path / "committed"
    out_committed.mkdir()
    committed_manifest = builder.build(repository, committed_sha, out_committed)
    assert (
        committed_manifest["payload_tree_sha256"] == wt_unified["payload_tree_sha256"]
    )

    # Version-only bump across all four manifests preserves payload_tree_sha256.
    for rel in builder.HOST_MANIFEST_BY_HOST.values():
        path = repository / "plugins/aquarium" / rel
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["version"] = "0.1.25"
        path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    bumped_unified = builder.compute_payload_digest(repository, source="worktree")
    bumped_agy = builder.compute_payload_digest(
        repository, source="worktree", host="agy"
    )
    assert bumped_unified["payload_tree_sha256"] == wt_unified["payload_tree_sha256"]
    assert bumped_agy["payload_tree_sha256"] == wt_agy["payload_tree_sha256"]

    # Changing any non-version manifest field immediately changes payload_tree_sha256.
    agy_manifest_path = repository / "plugins/aquarium/.antigravity-plugin/plugin.json"
    original_agy_manifest = agy_manifest_path.read_bytes()
    agy_doc = json.loads(original_agy_manifest.decode("utf-8"))
    agy_doc["logo"] = "assets/other.svg"
    agy_manifest_path.write_text(json.dumps(agy_doc, indent=2) + "\n", encoding="utf-8")
    mutated_agy = builder.compute_payload_digest(
        repository, source="worktree", host="agy"
    )
    assert mutated_agy["payload_tree_sha256"] != wt_agy["payload_tree_sha256"]
    agy_manifest_path.write_bytes(original_agy_manifest)

    # A same-length 1-byte mutation in a regular non-manifest file changes payload_tree_sha256.
    readme_path = repository / "plugins/aquarium/README.md"
    original_readme = readme_path.read_bytes()
    flipped_byte = b"X" if original_readme[:1] != b"X" else b"Y"
    mutated_readme = flipped_byte + original_readme[1:]
    assert len(mutated_readme) == len(original_readme)
    readme_path.write_bytes(mutated_readme)
    assert (
        builder.compute_payload_digest(repository, source="worktree")[
            "payload_tree_sha256"
        ]
        != wt_unified["payload_tree_sha256"]
    )
    assert (
        builder.compute_payload_digest(repository, source="worktree", host="agy")[
            "payload_tree_sha256"
        ]
        != wt_agy["payload_tree_sha256"]
    )
    readme_path.write_bytes(original_readme)

    # Toggling the executable bit on a regular non-manifest file changes payload_tree_sha256.
    original_mode = readme_path.stat().st_mode
    readme_path.chmod(0o755)
    try:
        assert (
            builder.compute_payload_digest(repository, source="worktree")[
                "payload_tree_sha256"
            ]
            != wt_unified["payload_tree_sha256"]
        )
        assert (
            builder.compute_payload_digest(repository, source="worktree", host="agy")[
                "payload_tree_sha256"
            ]
            != wt_agy["payload_tree_sha256"]
        )
    finally:
        readme_path.chmod(original_mode)


def test_payload_digest_cli_reports_match_mismatch_and_invalid_args(tmp_path, capsys):
    repository, _sha = _create_four_host_fixture(tmp_path)
    rc_ok = builder.main(
        [
            "payload-digest",
            "--repository",
            str(repository),
            "--source",
            "worktree",
            "--host",
            "agy",
        ]
    )
    assert rc_ok == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["schema"] == "aquarium-payload-digest/v1"
    assert doc["algorithm"] == "aquarium-payload-tree-sha256/v1"

    rc_match = builder.main(
        [
            "payload-digest",
            "--repository",
            str(repository),
            "--source",
            "committed",
            "--rev",
            "HEAD",
            "--host",
            "agy",
            "--expect-payload-sha256",
            doc["payload_tree_sha256"],
            "--expect-skill-sha256",
            doc["skill_tree_sha256"],
        ]
    )
    assert rc_match == 0
    matched = json.loads(capsys.readouterr().out)
    assert matched["expectation_check"]["matched"] is True

    rc_mismatch = builder.main(
        [
            "payload-digest",
            "--repository",
            str(repository),
            "--source",
            "committed",
            "--host",
            "agy",
            "--expect-payload-sha256",
            "0" * 64,
        ]
    )
    assert rc_mismatch == 1
    mismatched = json.loads(capsys.readouterr().out)
    assert mismatched["expectation_check"]["matched"] is False

    rc_invalid = builder.main(
        [
            "payload-digest",
            "--repository",
            str(repository),
            "--expect-payload-sha256",
            "not-a-sha",
        ]
    )
    assert rc_invalid == 2
