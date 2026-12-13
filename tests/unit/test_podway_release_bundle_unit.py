"""Sealed release inputs never execute upstream code or modify the baseline."""

import copy
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "podway_release_bundle", ROOT / "tests/vm/host_bundle.py"
)
bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle)


@pytest.fixture
def release(tmp_path, monkeypatch):
    source = tmp_path / "release"
    hashes = {}
    for relative in bundle.PODWAY_RELEASE_FILES:
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"synthetic {relative}\n".encode())
        hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    (source / "bin/podway").chmod(0o755)
    monkeypatch.setattr(bundle, "PODWAY_RELEASE_FILES", hashes)
    stable = json.loads((bundle.PROFILES_ROOT / bundle.STABLE_PROFILE_NAME).read_text())
    profile = bundle.derive_candidate_profile(
        stable, "a" * 64, "v0.1.21-dev.123456789abc", "b" * 64
    )
    return source, profile


def test_release_sealing_updates_only_the_selected_candidate(tmp_path, release):
    source, profile = release
    previous = copy.deepcopy(profile)
    files, identity = bundle.seal_podway_release(source, tmp_path / "bundle", profile)
    current = {row["name"]: row for row in profile["components"]}
    before = {row["name"]: row for row in previous["components"]}
    assert current["podway"]["version"] == "v0.2.20"
    assert before["podway"]["version"] == "v0.2.14"
    assert current["use-podway"]["pin"] == {"commit": bundle.PODWAY_RELEASE_COMMIT}
    assert (
        current["use-podway"]["skill_tree"]["sha256"] == identity["skill_tree_sha256"]
    )
    assert all((tmp_path / "bundle" / name).is_file() for name in files)
    assert len(files) == len(bundle.PODWAY_RELEASE_FILES)
    assert bundle._PROFILE_VALIDATOR.validate_profile(profile) == []


@pytest.mark.parametrize("version", ["v0.2.14", "v0.2.16", "v0.2.17", "v0.2.19"])
def test_release_profile_identity_tracks_the_selected_podway(
    tmp_path, release, version
):
    source, profile = release
    profile["profile_id"] = profile["profile_id"].replace(
        "-podway-0.2.14-", f"-podway-{version.removeprefix('v')}-"
    )
    next(row for row in profile["components"] if row["name"] == "podway")["version"] = (
        version
    )
    ordinary_id = profile["profile_id"]
    bundle.seal_podway_release(source, tmp_path / "bundle", profile)
    assert "-podway-0.2.20-" in profile["profile_id"]
    assert profile["profile_id"] != ordinary_id


def test_release_profile_keeps_custom_ids_usable(tmp_path, release):
    source, profile = release
    profile["profile_id"] = "proposed-candidate-current-host"
    bundle.seal_podway_release(source, tmp_path / "bundle", profile)
    assert profile["profile_id"] != "proposed-candidate-current-host"
    assert bundle._PROFILE_VALIDATOR.validate_profile(profile) == []


@pytest.mark.parametrize("mutation", ["changed", "missing", "extra", "symlink"])
def test_release_sealing_refuses_incomplete_or_unverified_bytes(
    tmp_path, release, mutation
):
    source, profile = release
    path = source / "skills/use-podway/references/goal.md"
    if mutation == "changed":
        path.write_text("changed source")
    elif mutation == "missing":
        path.unlink()
    elif mutation == "extra":
        (source / "skills/use-podway/unexpected").write_text("extra")
    else:
        path.unlink()
        path.symlink_to(source / "skills/use-podway/SKILL.md")
    with pytest.raises(bundle.BundleError):
        bundle.seal_podway_release(source, tmp_path / "bundle", profile)
    assert not (tmp_path / "bundle").exists()


def test_release_sealing_checks_copied_bytes_again(tmp_path, monkeypatch, release):
    source, profile = release
    original_copy = bundle._copy_tree

    def drift(source, target, **kwargs):
        copied = original_copy(source, target, **kwargs)
        (target / "bin/podway").write_text("changed during copy")
        return copied

    monkeypatch.setattr(bundle, "_copy_tree", drift)
    with pytest.raises(bundle.BundleError, match="changed while sealing"):
        bundle.seal_podway_release(source, tmp_path / "bundle", profile)


def test_previous_release_is_sealed_separately(tmp_path, release, monkeypatch):
    source, _ = release
    shutil.rmtree(source / "skills/create-podway-procedure")
    inventory = {
        name: hashlib.sha256((source / name).read_bytes()).hexdigest()
        for name in bundle.PODWAY_PREVIOUS_RELEASE_FILES
    }
    monkeypatch.setattr(bundle, "PODWAY_PREVIOUS_RELEASE_FILES", inventory)
    files, tree = bundle.seal_previous_podway_release(source, tmp_path / "bundle")
    assert all((tmp_path / "bundle" / name).is_file() for name in files)
    assert not (tmp_path / "bundle/dependencies/podway-0.2.20").exists()
    assert tree == bundle.skill_tree_digest_from_directory(source / "skills/use-podway")
    skill = source / "skills/use-podway/SKILL.md"
    unchanged = skill.read_bytes()
    skill.chmod(0o755)
    with pytest.raises(bundle.BundleError, match="file mode differs"):
        bundle.seal_previous_podway_release(source, tmp_path / "mode-refused")
    assert skill.read_bytes() == unchanged
    assert not (tmp_path / "mode-refused").exists()
    skill.chmod(0o644)
    (source / "bin/podway").write_bytes(b"tampered previous executable")
    with pytest.raises(bundle.BundleError, match="digest differs"):
        bundle.seal_previous_podway_release(source, tmp_path / "refused")
    assert not (tmp_path / "refused").exists()


@pytest.mark.parametrize("skill", ["use-podway", "create-podway-procedure"])
def test_release_refuses_mode_only_tampering_before_sealing(tmp_path, release, skill):
    source, profile = release
    file = source / "skills" / skill / "SKILL.md"
    image = file.read_bytes()
    original = copy.deepcopy(profile)
    file.chmod(0o755)
    assert file.read_bytes() == image
    with pytest.raises(bundle.BundleError, match="file mode differs"):
        bundle.seal_podway_release(source, tmp_path / "refused", profile)
    assert profile == original
    assert not (tmp_path / "refused").exists()


def test_release_refuses_mode_drift_after_copy(tmp_path, release, monkeypatch):
    source, profile = release
    copier = bundle._copy_tree

    def change_mode(source, target):
        paths = copier(source, target)
        (target / "skills/create-podway-procedure/SKILL.md").chmod(0o755)
        return paths

    monkeypatch.setattr(bundle, "_copy_tree", change_mode)
    with pytest.raises(bundle.BundleError, match="file mode changed"):
        bundle.seal_podway_release(source, tmp_path / "refused", profile)
