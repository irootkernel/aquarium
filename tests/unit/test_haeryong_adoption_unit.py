"""Offline envelope-faithful unit/integration tests for Haeryong v0.1.1 and stack-diagram.

These tests use synthetic fake binaries and archives emitting Haeryong's closed
`{"data": ..., "error": null, "request_id": "..."}` JSON envelope. They verify
Aquarium's offline floor/archive/pairing/smoke contracts and do NOT establish
live UTM macOS VM `haeryong-adoption` qualification for `v0.1.1`.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import stat
import sys
import tarfile
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

REPOSITORY = Path(__file__).resolve().parents[2]
INSPECT_TOOLS_PATH = (
    REPOSITORY / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
)
INSPECT_GLOBAL_PATH = (
    REPOSITORY
    / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
)
INSPECT_VERSIONS_PATH = (
    REPOSITORY / "plugins/aquarium/skills/version/scripts/inspect_versions.py"
)
HAERYONG_RECIPE_PATH = REPOSITORY / "tests/vm/recipes/haeryong_adoption.py"


def _load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _build_synthetic_haeryong_archive(
    dest_dir: Path,
    *,
    binary_bytes: bytes,
    skill_bytes: bytes,
    compat_doc: dict[str, Any] | None = None,
    top_prefix: str = "",
    tamper_inner_sums: bool = False,
    add_symlink: bool = False,
) -> tuple[Path, Path, dict[str, str]]:
    """Build a synthetic `haeryong-0.1.1-darwin-arm64.tar.gz` + outer `SHA256SUMS`."""
    compat = (
        compat_doc
        if compat_doc is not None
        else {
            "schema": "haeryong-macos-distribution/v1",
            "version": "0.1.1",
            "target": "darwin/arm64",
            "companion_skills": [
                {"name": "stack-diagram", "repository": "caru-ini/stack-diagram"}
            ],
        }
    )
    compat_bytes = (json.dumps(compat, indent=2, sort_keys=True) + "\n").encode("utf-8")
    inner_files = {
        "compatibility.json": compat_bytes,
        "haeryong": binary_bytes,
        "skills/use-haeryong/SKILL.md": skill_bytes,
    }
    inner_lines = []
    for rel, raw in sorted(inner_files.items()):
        digest = hashlib.sha256(raw).hexdigest()
        if tamper_inner_sums and rel == "haeryong":
            digest = "0" * 64
        inner_lines.append(f"{digest}  {rel}\n")
    inner_sums_bytes = "".join(inner_lines).encode("utf-8")
    inner_files["SHA256SUMS"] = inner_sums_bytes

    archive_name = "haeryong-0.1.1-darwin-arm64.tar.gz"
    archive_path = dest_dir / archive_name
    prefix = f"{top_prefix.rstrip('/')}/" if top_prefix else ""
    with tarfile.open(archive_path, "w:gz") as tar:
        for rel, raw in sorted(inner_files.items()):
            info = tarfile.TarInfo(name=prefix + rel)
            info.size = len(raw)
            info.mode = 0o755 if rel == "haeryong" else 0o644
            tar.addfile(info, io.BytesIO(raw))
        if add_symlink:
            link = tarfile.TarInfo(name=prefix + "bad-link")
            link.type = tarfile.SYMTYPE
            link.linkname = "/etc/hosts"
            tar.addfile(link)

    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    outer_sums = dest_dir / "SHA256SUMS"
    outer_sums.write_text(f"{archive_sha}  {archive_name}\n", encoding="utf-8")
    outer_sha = hashlib.sha256(outer_sums.read_bytes()).hexdigest()
    return (
        archive_path,
        outer_sums,
        {
            "outer_sha256": outer_sha,
            "archive_sha256": archive_sha,
            "binary_sha256": hashlib.sha256(binary_bytes).hexdigest(),
            "skill_sha256": hashlib.sha256(skill_bytes).hexdigest(),
        },
    )


def _write_fake_haeryong_cli(
    target: Path,
    *,
    skill_sha256: str,
    skill_version: str = "1.4.1",
    binary_version: str = "0.1.1",
    features: dict[str, bool] | None = None,
    warnings: list[str] | None = None,
) -> None:
    feat = {"drafts": True} if features is None else features
    script = f"""#!{sys.executable}
import json, os, sys

argv = sys.argv[1:]
mode = os.environ.get("FAKE_HAERYONG_MODE", "ok")
req_id = "req-unit-001"
warnings = {warnings!r}

def emit(data, error=None, code=0):
    env = {{"data": data, "error": error, "request_id": req_id}}
    if warnings is not None:
        env["warnings"] = warnings
    print(json.dumps(env))
    sys.exit(code)

if argv == ["version", "--json"]:
    reported_sha = "f" * 64 if mode == "mismatch" else {skill_sha256!r}
    emit({{
        "binary": {binary_version!r},
        "source_revision": "15f1b43f994461642510cede081d429964d538d1",
        "target": "darwin/arm64",
        "go": "go1.27.1",
        "local_control_api": "local-control-v1",
        "product_api": "1.0",
        "package": "1.0",
        "sqlite_schema_revision": "36",
        "skill": {skill_version!r},
        "skill_sha256": reported_sha,
        "codex_version": "0.164.0",
        "codex_darwin_arm64_sha256": "d8990e3ee7acfbc26f91265b12a1a83f0fee40d0e0f8f1f40a37d4ec21f499cf",
    }})

if argv[:2] == ["service", "status"] and "--json" in argv:
    emit({{"control_ready": True, "storage": {{"ready": True}}}})

if argv[:1] == ["status"] and "--json" in argv:
    emit({{
        "provider": {{"enabled": False, "reason": "ai_disabled"}},
        "scheduler": {{"available": False, "reason": "ai_disabled"}},
        "features": {feat!r},
    }})

if argv[:2] == ["projects", "list"] and "--json" in argv:
    emit({{"projects": []}})

if argv[:2] == ["sources", "status"] and "--json" in argv:
    emit({{"sources": []}})

emit(None, {{"code": "UNSUPPORTED_COMMAND", "message": " ".join(argv)}}, code=2)
"""
    target.write_text(script, encoding="utf-8")
    target.chmod(0o755)


def test_v011_archive_double_checksum_compatibility_and_skill_pairing_match_and_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify v0.1.1 double-SHA256SUMS, compatibility.json, and data.skill_sha256 match/mismatch."""
    recipe = _load("haeryong_adoption_unit_recipe", HAERYONG_RECIPE_PATH)
    inspect_tools = _load("inspect_tools_haeryong_unit", INSPECT_TOOLS_PATH)
    inspect_global = _load("inspect_global_haeryong_unit", INSPECT_GLOBAL_PATH)
    inspect_versions = _load("inspect_versions_haeryong_unit", INSPECT_VERSIONS_PATH)

    skill_bytes = b"---\nname: use-haeryong\ndescription: Synthetic unit fixture.\n---\n# Fixture\n"
    skill_sha = hashlib.sha256(skill_bytes).hexdigest()

    fake_bin_src = tmp_path / "src-bin" / "haeryong"
    fake_bin_src.parent.mkdir(parents=True)
    _write_fake_haeryong_cli(fake_bin_src, skill_sha256=skill_sha)
    binary_bytes = fake_bin_src.read_bytes()

    stage = tmp_path / "stage"
    stage.mkdir()
    archive_path, outer_sums, hashes = _build_synthetic_haeryong_archive(
        stage,
        binary_bytes=binary_bytes,
        skill_bytes=skill_bytes,
        top_prefix="haeryong-0.1.1-darwin-arm64",
    )

    extracted = tmp_path / "extracted"
    verified = recipe.verify_and_extract_archive(
        archive_path,
        outer_sums,
        extracted,
        expected_outer_sha256=hashes["outer_sha256"],
        expected_archive_sha256=hashes["archive_sha256"],
        expected_skill_sha256=hashes["skill_sha256"],
    )
    assert verified["compatibility_schema"] == "haeryong-macos-distribution/v1"
    assert verified["companion_skills"] == [
        {"name": "stack-diagram", "repository": "caru-ini/stack-diagram"}
    ]
    assert verified["binary_sha256"] == hashes["binary_sha256"]
    assert verified["skill_sha256"] == hashes["skill_sha256"]
    assert (extracted / "haeryong").is_file()
    assert stat.S_IMODE((extracted / "haeryong").stat().st_mode) == 0o755

    # Tampered inner SHA256SUMS must fail closed.
    bad_inner = tmp_path / "bad-inner"
    bad_inner.mkdir()
    bad_archive, bad_outer, bad_hashes = _build_synthetic_haeryong_archive(
        bad_inner,
        binary_bytes=binary_bytes,
        skill_bytes=skill_bytes,
        tamper_inner_sums=True,
    )
    with pytest.raises(ValueError, match="inner SHA256SUMS mismatch"):
        recipe.verify_and_extract_archive(
            bad_archive,
            bad_outer,
            None,
            expected_outer_sha256=bad_hashes["outer_sha256"],
            expected_archive_sha256=bad_hashes["archive_sha256"],
            expected_skill_sha256=bad_hashes["skill_sha256"],
        )

    # Archive symlink member must fail closed.
    bad_link = tmp_path / "bad-link"
    bad_link.mkdir()
    sym_archive, sym_outer, sym_hashes = _build_synthetic_haeryong_archive(
        bad_link,
        binary_bytes=binary_bytes,
        skill_bytes=skill_bytes,
        add_symlink=True,
    )
    with pytest.raises(ValueError, match="unsafe entry"):
        recipe.verify_and_extract_archive(
            sym_archive,
            sym_outer,
            None,
            expected_outer_sha256=sym_hashes["outer_sha256"],
            expected_archive_sha256=sym_hashes["archive_sha256"],
            expected_skill_sha256=sym_hashes["skill_sha256"],
        )

    # Wire the extracted fake binary + skill into isolated HOME and run inspectors.
    home = tmp_path / "home"
    bin_dir = home / ".local/bin"
    skill_dir = home / ".agents/skills/use-haeryong"
    bin_dir.mkdir(parents=True)
    skill_dir.mkdir(parents=True)
    installed_bin = bin_dir / "haeryong"
    installed_bin.write_bytes((extracted / "haeryong").read_bytes())
    installed_bin.chmod(0o755)
    (skill_dir / "SKILL.md").write_bytes(
        (extracted / "skills/use-haeryong/SKILL.md").read_bytes()
    )

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setattr(inspect_global, "load_inspector", lambda: inspect_tools)
    monkeypatch.setattr(inspect_tools.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspect_tools.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(inspect_tools, "is_arm64_macho", lambda _p: True)

    # Matched `data.skill_sha256` across inspect_global_tools + inspect_versions.
    monkeypatch.setenv("FAKE_HAERYONG_MODE", "ok")
    matched = inspect_global.inspect_global(
        str(tmp_path), 5.0, components=("haeryong",), host="agy"
    )
    hr = matched["tools"]["haeryong"]
    assert hr["status"] == "installed"
    assert hr["cli"]["version"] == "0.1.1"
    assert hr["skill_pairing"]["status"] == "matched"
    assert hr["skill_pairing"]["matches"] is True
    assert hr["skill_pairing"]["observed_skill_sha256"] == skill_sha
    assert hr["skill_pairing"]["reported_skill_sha256"] == skill_sha

    version_probe = inspect_versions.local_cli("haeryong")
    assert version_probe["status"] == "observed"
    assert version_probe["version"] == "0.1.1"

    # Mismatched `data.skill_sha256` must diagnose independently without mutating SKILL.md.
    monkeypatch.setenv("FAKE_HAERYONG_MODE", "mismatch")
    mismatched = inspect_global.inspect_global(
        str(tmp_path), 5.0, components=("haeryong",), host="agy"
    )
    hr_mis = mismatched["tools"]["haeryong"]
    assert hr_mis["skill_pairing"]["status"] == "mismatch"
    assert hr_mis["skill_pairing"]["matches"] is False
    assert (skill_dir / "SKILL.md").read_bytes() == skill_bytes


def test_v011_companion_skills_context_refs_and_v010_rejection_unit_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unit check for v0.1.1 companion_skills, context_refs, warnings, and v0.1.0 rejection."""
    recipe = _load("haeryong_adoption_v011_syn", HAERYONG_RECIPE_PATH)
    inspect_tools = _load("inspect_tools_v011_syn", INSPECT_TOOLS_PATH)

    # v0.1.1 compatibility.json with `companion_skills`.
    compat_doc = {
        "schema": "haeryong-macos-distribution/v1",
        "version": "0.1.1",
        "target": "darwin/arm64",
        "companion_skills": [
            {"name": "stack-diagram", "repository": "caru-ini/stack-diagram"}
        ],
    }
    parsed = recipe.parse_compatibility_document(json.dumps(compat_doc).encode("utf-8"))
    assert parsed["schema"] == "haeryong-macos-distribution/v1"
    assert parsed["companion_skills"] == [
        {"name": "stack-diagram", "repository": "caru-ini/stack-diagram"}
    ]

    # v0.1.1 `status --json` advertising `features.context_refs: true` + `warnings`.
    home = tmp_path / "home"
    bin_dir = home / ".local/bin"
    skill_dir = home / ".agents/skills/use-haeryong"
    repo = tmp_path / "repo"
    bin_dir.mkdir(parents=True)
    skill_dir.mkdir(parents=True)
    repo.mkdir()
    skill_bytes = b"---\nname: use-haeryong\ndescription: Synthetic v0.1.1.\n---\n"
    (skill_dir / "SKILL.md").write_bytes(skill_bytes)
    fake_bin = bin_dir / "haeryong"
    _write_fake_haeryong_cli(
        fake_bin,
        skill_sha256=hashlib.sha256(skill_bytes).hexdigest(),
        skill_version="1.4.1",
        binary_version="0.1.1",
        features={"drafts": True, "context_refs": True},
        warnings=["synthetic-unit-only"],
    )

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    monkeypatch.setattr(inspect_tools.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspect_tools.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(inspect_tools, "is_arm64_macho", lambda _p: True)

    result = inspect_tools.inspect_haeryong(repo, 5.0, profile="synthetic")
    assert result["status"] == "installed"
    assert result["version"] == "0.1.1"
    assert result["service"]["status"] == "running"
    assert result["service"]["running"] is True
    assert result["sources"]["status"] == "not_registered"
    assert result["readiness_status"] == "ready"
    assert result["daemon_status"]["ai_enabled"] is False
    assert result["daemon_status"]["features"] == {
        "drafts": True,
        "context_refs": True,
    }

    # Older v0.1.0 binary must fail closed as unsupported_version / degraded.
    _write_fake_haeryong_cli(
        fake_bin,
        skill_sha256=hashlib.sha256(skill_bytes).hexdigest(),
        skill_version="1.2.0",
        binary_version="0.1.0",
    )
    old_result = inspect_tools.inspect_haeryong(repo, 5.0, profile="synthetic")
    assert old_result["status"] == "degraded"
    assert old_result["version_supported"] is False
    assert old_result["readiness_status"] == "unsupported_version"


def test_stack_diagram_v080_19_file_tree_and_missing_python_playwright_diagnostics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify 19-file stack-diagram tree and independent Python/Playwright diagnostics."""
    inspect_tools = _load("inspect_tools_sd_unit", INSPECT_TOOLS_PATH)
    inspect_global = _load("inspect_global_sd_unit", INSPECT_GLOBAL_PATH)

    assert len(inspect_tools.STACK_DIAGRAM_SKILL_FILES) == 19
    home = tmp_path / "home"
    skill_dir = home / ".agents/skills/stack-diagram"
    for rel in inspect_tools.STACK_DIAGRAM_SKILL_FILES:
        target = skill_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if rel == "SKILL.md":
            target.write_text(
                "---\nname: stack-diagram\ndescription: Diagram skill.\nlicense: MIT\n---\n",
                encoding="utf-8",
            )
        else:
            target.write_bytes(b"synthetic\n")

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.delenv("PLAYWRIGHT_BROWSERS_PATH", raising=False)
    monkeypatch.setattr(inspect_global, "load_inspector", lambda: inspect_tools)

    # Missing python3 leaves agent_skill configured while flagging python/playwright independently.
    with mock.patch.object(inspect_tools.shutil, "which", return_value=None):
        no_py = inspect_global.inspect_global(
            str(tmp_path), 5.0, components=("stack-diagram",), host="agy"
        )
    sd_no_py = no_py["tools"]["stack-diagram"]
    assert sd_no_py["status"] == "configured"
    assert sd_no_py["agent_skill"]["status"] == "configured"
    assert len(sd_no_py["agent_skill"]["installations"][0]["files"]) == 19
    assert sd_no_py["runtime_prerequisites"]["python"]["installed"] is False
    assert sd_no_py["runtime_prerequisites"]["python"]["supported"] is False
    assert sd_no_py["runtime_prerequisites"]["playwright"]["status"] == "unverifiable"

    # Python >=3.9 present but Playwright absent: agent_skill stays configured, playwright is not_installed.
    py_ok = {
        "attempted": True,
        "ok": True,
        "exit_code": 0,
        "timed_out": False,
        "result": {"version": "3.13.1", "major": 3, "minor": 13, "micro": 1},
    }
    pw_absent = {
        "attempted": True,
        "ok": True,
        "exit_code": 0,
        "timed_out": False,
        "result": {"installed": False},
    }
    with (
        mock.patch.object(
            inspect_tools.shutil, "which", return_value="/usr/bin/python3"
        ),
        mock.patch.object(inspect_tools, "json_probe", side_effect=[py_ok, pw_absent]),
    ):
        no_pw = inspect_global.inspect_global(
            str(tmp_path), 5.0, components=("stack-diagram",), host="agy"
        )
    sd_no_pw = no_pw["tools"]["stack-diagram"]
    assert sd_no_pw["status"] == "configured"
    assert sd_no_pw["runtime_prerequisites"]["python"]["supported"] is True
    assert sd_no_pw["runtime_prerequisites"]["playwright"]["installed"] is False
    assert sd_no_pw["runtime_prerequisites"]["playwright"]["status"] == "not_installed"

    # Missing 1 of the 19 required files degrades stack-diagram.
    (skill_dir / "scripts/render_png.py").unlink()
    with mock.patch.object(inspect_tools.shutil, "which", return_value=None):
        degraded = inspect_global.inspect_global(
            str(tmp_path), 5.0, components=("stack-diagram",), host="agy"
        )
    assert degraded["tools"]["stack-diagram"]["status"] == "degraded"


def test_claude_not_installed_vs_absolute_symlinks_across_19_canonical_skills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify Claude skill-link matrix across all 21 canonical trusted skills."""
    inspect_tools = _load("inspect_tools_claude_21", INSPECT_TOOLS_PATH)
    assert len(inspect_tools.CANONICAL_TRUSTED_SKILLS) == 21
    assert {"use-haeryong", "stack-diagram"} <= set(
        inspect_tools.CANONICAL_TRUSTED_SKILLS
    )
    assert {"use-haeryong", "stack-diagram"} <= set(
        inspect_tools.OPTIONAL_CANONICAL_SKILLS
    )

    home = tmp_path / "home"
    canonical_root = home / ".agents/skills"
    claude_dir = home / ".claude"
    claude_skills = claude_dir / "skills"
    canonical_root.mkdir(parents=True)
    claude_skills.mkdir(parents=True)

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(claude_dir))

    # Install non-optional canonical skills with absolute symlinks; leave all optional skills absent.
    for name in inspect_tools.CANONICAL_TRUSTED_SKILLS:
        if name in inspect_tools.OPTIONAL_CANONICAL_SKILLS:
            continue
        target = canonical_root / name
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
        os.symlink(str(target), claude_skills / name)

    baseline = inspect_tools.inspect_claude_skill_links()
    assert baseline["status"] == "configured"
    assert len(baseline["skills"]) == 21
    for opt in inspect_tools.OPTIONAL_CANONICAL_SKILLS:
        assert baseline["skills"][opt]["state"] == "not_installed"

    # Stray broken symlink for an absent optional skill must degrade rather than hide as not_installed.
    os.symlink(str(canonical_root / "use-haeryong"), claude_skills / "use-haeryong")
    stray = inspect_tools.inspect_claude_skill_links()
    assert stray["status"] == "degraded"
    assert stray["skills"]["use-haeryong"]["state"] == "broken_symlink"
    (claude_skills / "use-haeryong").unlink()

    # Install use-haeryong and stack-diagram canonically: missing Claude symlink degrades.
    for name in ("use-haeryong", "stack-diagram"):
        target = canonical_root / name
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")

    missing_links = inspect_tools.inspect_claude_skill_links()
    assert missing_links["status"] == "degraded"
    assert missing_links["skills"]["use-haeryong"]["state"] == "missing"
    assert missing_links["skills"]["stack-diagram"]["state"] == "missing"

    # Relative symlink must degrade (`relative_symlink`).
    os.symlink("../../.agents/skills/use-haeryong", claude_skills / "use-haeryong")
    os.symlink(str(canonical_root / "stack-diagram"), claude_skills / "stack-diagram")
    rel_links = inspect_tools.inspect_claude_skill_links()
    assert rel_links["status"] == "degraded"
    assert rel_links["skills"]["use-haeryong"]["state"] == "relative_symlink"
    assert rel_links["skills"]["stack-diagram"]["state"] == "linked"

    # Replace with absolute symlinks across all installed skills -> configured.
    (claude_skills / "use-haeryong").unlink()
    os.symlink(str(canonical_root / "use-haeryong"), claude_skills / "use-haeryong")
    all_ok = inspect_tools.inspect_claude_skill_links()
    assert all_ok["status"] == "configured"
    assert all_ok["skills"]["use-haeryong"]["state"] == "linked"
    assert all_ok["skills"]["use-haeryong"]["is_absolute"] is True
    assert all_ok["skills"]["stack-diagram"]["state"] == "linked"
    assert all_ok["skills"]["stack-diagram"]["is_absolute"] is True


def test_sibling_dot_dir_shadowing_for_use_haeryong_and_stack_diagram(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify sibling dot-dir shadowing degrades both skills without prose-pinning."""
    inspect_tools = _load("inspect_tools_shadow_unit", INSPECT_TOOLS_PATH)
    inspect_global = _load("inspect_global_shadow_unit", INSPECT_GLOBAL_PATH)

    home = tmp_path / "home"
    skills_root = home / ".agents/skills"
    (skills_root / "use-haeryong").mkdir(parents=True)
    (skills_root / "use-haeryong/SKILL.md").write_text(
        "---\nname: use-haeryong\ndescription: Fixture.\n---\n", encoding="utf-8"
    )
    (skills_root / ".use-haeryong.bak").mkdir(parents=True)
    (skills_root / ".use-haeryong.bak/SKILL.md").write_text(
        "---\nname: use-haeryong\ndescription: Shadow.\n---\n", encoding="utf-8"
    )
    for rel in inspect_tools.STACK_DIAGRAM_SKILL_FILES:
        target = skills_root / "stack-diagram" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "---\nname: stack-diagram\ndescription: Fixture.\n---\n"
            if rel == "SKILL.md"
            else "data\n",
            encoding="utf-8",
        )
    (skills_root / ".stack-diagram-old").mkdir(parents=True)
    (skills_root / ".stack-diagram-old/SKILL.md").write_text(
        "---\nname: stack-diagram\ndescription: Shadow.\n---\n", encoding="utf-8"
    )

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setattr(inspect_global, "load_inspector", lambda: inspect_tools)

    with mock.patch.object(inspect_tools.shutil, "which", return_value=None):
        report = inspect_global.inspect_global(
            str(tmp_path),
            5.0,
            components=("haeryong", "stack-diagram"),
            host="agy",
        )
    assert report["skill_shadowing"]["status"] == "degraded"
    colliding_names = {row["name"] for row in report["skill_shadowing"]["collisions"]}
    assert {"use-haeryong", "stack-diagram"} <= colliding_names


def test_v011_local_auth_connect_and_isolated_daemon_smoke_with_fake_cli(
    tmp_path: Path,
) -> None:
    """Verify v0.1.1 HMAC loopback auth connect (+ --no-input reuse) and SSH-safe daemon smoke."""
    recipe = _load("haeryong_adoption_smoke_unit", HAERYONG_RECIPE_PATH)
    assert not hasattr(recipe, "build_pairing_approval_intent")
    assert not hasattr(recipe, "encode_pairing_approval_intent")

    # Fake stateful Haeryong v0.1.1 binary exercising exact v0.1.1 CLI flags/envelopes:
    # init (no --port, mode 0700 data/client dirs) -> daemon run (--data-dir, --port)
    # -> service status (service.Identity) -> auth connect (connected: true, session_id, no raw token)
    # -> auth connect --no-input (reuses remembered credential) -> status (provider + scheduler)
    # -> projects register -> authoring open (--project only)
    # -> authoring submit (draft.draft_id) -> drafts list (draft_id) -> authoring release.
    state_dir = tmp_path / "fake-state"
    state_dir.mkdir()
    fake_bin = tmp_path / "haeryong"
    fake_bin.write_text(
        f"""#!{sys.executable}
import json, os, signal, stat, sys, time
from pathlib import Path

state = Path({str(state_dir)!r})
argv = sys.argv[1:]
fault = os.environ.get("FAULT", "")

def emit(data, error=None, code=0):
    print(json.dumps({{"data": data, "error": error, "request_id": "req-smoke"}}))
    sys.exit(code)

def check_0700(flag):
    if flag in argv:
        p = Path(argv[argv.index(flag) + 1])
        assert (stat.S_IMODE(p.stat().st_mode) & 0o077) == 0, f"{{flag}} not 0700"

check_0700("--data-dir")
check_0700("--client-dir")

if argv[:1] == ["init"]:
    assert "--data-dir" in argv
    assert "--port" not in argv
    (state / "inited").write_text("ok")
    emit({{"initialized": True}})

if argv[:2] == ["daemon", "run"]:
    assert "--data-dir" in argv
    assert "--port" in argv
    (state / "running").write_text("1")
    def _stop(_sig, _frame):
        (state / "running").unlink(missing_ok=True)
        sys.exit(0)
    signal.signal(signal.SIGTERM, _stop)
    while True:
        time.sleep(0.05)

if argv[:2] == ["service", "status"]:
    assert "--data-dir" in argv
    is_up = (state / "running").exists()
    emit({{"control_ready": is_up, "storage": {{"ready": is_up}}}})

if argv[:2] == ["auth", "connect"]:
    assert "--data-dir" in argv
    assert "--client-dir" in argv
    if "--no-input" in argv:
        assert (state / "connected.json").exists(), "auth connect --no-input called before connect"
        payload = {{
            "connected": False if fault == "REUSE_FALSE" else True,
            "library_id": "lib-1",
            "principal_id": "prin-1",
            "endpoint": "http://127.0.0.1:19270",
        }}
        if fault == "REUSE_TOKEN_LEAK":
            payload["token"] = "raw-secret"
        emit(payload)
    payload = {{
        "connected": False if fault == "CONNECT_FALSE" else True,
        "library_id": "lib-1",
        "principal_id": "prin-1",
        "session_id": "sess-smoke-1",
        "endpoint": "http://127.0.0.1:19270",
    }}
    if fault == "TOKEN_LEAK":
        payload["token"] = "raw-secret"
    (state / "connected.json").write_text(json.dumps(payload))
    emit(payload)

if argv[:1] == ["status"]:
    assert "--data-dir" in argv
    assert "--client-dir" in argv
    payload = {{
        "provider": {{"enabled": False, "reason": "" if fault == "MISSING_REASON" else "ai_disabled"}},
        "scheduler": {{"available": False, "reason": "ai_disabled"}},
    }}
    if fault == "MISSING_PROVIDER":
        payload.pop("provider")
    if fault == "MISSING_SCHEDULER":
        payload.pop("scheduler")
    if fault == "DRAFTS_FALSE":
        payload["features"] = {{"drafts": False}}
    emit(payload)

if argv[:2] == ["projects", "register"]:
    assert "--data-dir" in argv
    assert "--client-dir" in argv
    assert "--name" in argv
    emit({{"result": {{"project_id": "proj-smoke-1"}}}})

if argv[:2] == ["authoring", "open"]:
    assert "--data-dir" in argv
    assert "--client-dir" in argv
    assert "--project" in argv
    assert "--document-purpose" not in argv
    assert "--name" not in argv
    tree = state / "working-tree"
    tree.mkdir(exist_ok=True)
    emit({{"work_id": "work-1", "absolute_path": str(tree), "precondition": {{"etag": "e1"}}}})

if argv[:2] == ["authoring", "submit"]:
    assert "--data-dir" in argv
    assert "--client-dir" in argv
    assert "--input" in argv
    assert "--name" in argv
    assert "--document-purpose" in argv
    assert (state / "working-tree/report.html").is_file()
    (state / "submitted").write_text("1")
    emit({{
        "work": {{"work_id": "work-1", "precondition": {{"etag": "e2"}}}},
        "draft": ({{}} if fault == "NO_DRAFT_ID" else {{"draft_id": "draft-1", "status": "submitted"}}),
    }})

if argv[:2] == ["drafts", "list"]:
    assert "--data-dir" in argv
    assert "--client-dir" in argv
    rows = [] if fault == "UNLISTED_DRAFT" else ([{{"draft_id": "draft-1"}}] if (state / "submitted").exists() else [])
    emit({{"drafts": rows}})

if argv[:2] == ["authoring", "release"]:
    assert "--data-dir" in argv
    assert "--client-dir" in argv
    input_idx = argv.index("--input") + 1
    saved_submit = json.loads(Path(argv[input_idx]).read_text())
    assert saved_submit["precondition"]["etag"] == "e2"
    emit({{"released": True}})

emit(None, {{"code": "UNKNOWN", "message": " ".join(argv)}}, code=2)
""",
        encoding="utf-8",
    )
    fake_bin.chmod(0o755)

    work = tmp_path / "work"
    repo = tmp_path / "repo"
    repo.mkdir()
    summary = recipe.run_isolated_daemon_smoke(fake_bin, work, repo, timeout=15.0)
    assert summary["project_id"] == "proj-smoke-1"
    assert summary["session_id"] == "sess-smoke-1"
    assert summary["ai_enabled"] is False
    assert summary["provider_reason"] == "ai_disabled"
    assert summary["features"] is None
    assert summary["draft_id"] == "draft-1"
    assert summary["submit_observed"] is True
    assert summary["drafts_observed"] is True
    assert summary["daemon_terminated"] is True
    assert stat.S_IMODE((work / "data").stat().st_mode) == 0o700
    assert stat.S_IMODE((work / "client").stat().st_mode) == 0o700
    assert (work / "daemon.log").is_file()
    assert not (state_dir / "running").exists()

    # Negative controls: auth connect failure/leak, reuse failure/leak, missing provider/scheduler/reason, drafts=false, missing draft_id, unlisted draft.
    for fault_name, env_flag, exc_type, match_pattern in (
        (
            "connect-false",
            "CONNECT_FALSE",
            RuntimeError,
            "did not establish local owner session",
        ),
        (
            "token-leak",
            "TOKEN_LEAK",
            RuntimeError,
            "did not establish local owner session",
        ),
        (
            "reuse-false",
            "REUSE_FALSE",
            RuntimeError,
            "did not reuse saved credential",
        ),
        (
            "reuse-token-leak",
            "REUSE_TOKEN_LEAK",
            RuntimeError,
            "did not reuse saved credential",
        ),
        ("missing-provider", "MISSING_PROVIDER", TypeError, "status.provider"),
        ("missing-scheduler", "MISSING_SCHEDULER", TypeError, "status.scheduler"),
        (
            "missing-reason",
            "MISSING_REASON",
            RuntimeError,
            "provider.reason='ai_disabled'",
        ),
        ("drafts-disabled", "DRAFTS_FALSE", RuntimeError, "features.drafts=true"),
        ("missing-draft-id", "NO_DRAFT_ID", RuntimeError, "no draft.draft_id"),
        (
            "draft-unlisted",
            "UNLISTED_DRAFT",
            RuntimeError,
            "not observed in drafts list",
        ),
    ):
        fault_bin = tmp_path / f"haeryong-{fault_name}"
        fault_state = tmp_path / f"state-{fault_name}"
        fault_state.mkdir()
        fault_bin.write_text(
            fake_bin.read_text(encoding="utf-8").replace(
                str(state_dir), str(fault_state)
            ),
            encoding="utf-8",
        )
        fault_bin.chmod(0o755)
        fault_work = tmp_path / f"work-{fault_name}"
        with pytest.raises(exc_type, match=match_pattern) as exc_info:
            recipe.run_isolated_daemon_smoke(
                fault_bin,
                fault_work,
                repo,
                timeout=15.0,
                env={**os.environ, "FAULT": env_flag},
            )
        if env_flag in {"TOKEN_LEAK", "REUSE_TOKEN_LEAK"}:
            assert "raw-secret" not in str(exc_info.value)
        assert not (fault_state / "running").exists()
