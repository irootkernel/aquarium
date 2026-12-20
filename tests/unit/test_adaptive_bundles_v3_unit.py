"""Pair retention and explicit corruption/ambiguity behavior."""

import copy
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

import adaptive_bundles
from adaptive_bundles import (
    BundleError,
    publish_bundle,
    resolve_bundle,
    verified_bundle,
)
from adaptive_definitions import canonical_json, definition_id, pair_key
from test_adaptive_admission_v3_unit import package


def initialize(path):
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    return path


def retained_pair(tmp_path):
    source, group, binding = package()
    key = pair_key(binding)

    def identity(base_path, group_path):
        assert base_path.read_bytes() == source
        assert group_path.read_bytes() == group
        return key

    def qualify(raw, actual, *, group_source):
        assert (raw, group_source, actual) == (source, group, binding)

    return source, group, binding, key, identity, qualify


def test_triplet_publication_retry_and_corruption(tmp_path):
    repository = initialize(tmp_path)
    source, group, binding, key, identity, qualify = retained_pair(tmp_path)
    roots = ["definitions"]
    kwargs = {
        "qualify": qualify,
        "native_identity": identity,
        "generation": 3,
        "group_source": group,
    }
    result = publish_bundle(repository, roots, roots[0], source, binding, **kwargs)
    assert result["status"] == "resolved"
    assert result["group_source"] == group
    assert (
        publish_bundle(repository, roots, roots[0], source, binding, **kwargs)["path"]
        == result["path"]
    )
    _, _, other = package("aquarium-task-goal-control-v3")
    assert (
        resolve_bundle(repository, roots, pair_key(other), generation=3)["status"]
        == "missing"
    )
    key_dir = repository / "definitions/.local" / definition_id(binding)
    (key_dir / "group.yaml").unlink()
    damaged = resolve_bundle(
        repository, roots, key, native_identity=identity, generation=3
    )
    assert damaged["status"] == "corrupt"


def test_corrupt_exact_alias_cannot_hide_behind_an_intact_pair(tmp_path):
    repository = initialize(tmp_path)
    source, group, binding, key, identity, qualify = retained_pair(tmp_path)
    roots = ["me", "other"]
    publish_bundle(
        repository,
        roots,
        roots[0],
        source,
        binding,
        group_source=group,
        qualify=qualify,
        native_identity=identity,
        generation=3,
    )
    alias = repository / "other/.local" / definition_id(binding)
    alias.mkdir(parents=True)
    (alias / "binding.json").write_bytes(canonical_json(binding))
    (alias / "procedure.yaml").write_bytes(source)
    assert (
        resolve_bundle(repository, roots, key, native_identity=identity, generation=3)[
            "status"
        ]
        == "corrupt"
    )


def test_prepare_stage_is_not_a_retained_bundle(tmp_path):
    repository = initialize(tmp_path)
    source, group, binding, key, _, _ = retained_pair(tmp_path)
    candidate = repository / "definitions/.candidates" / definition_id(binding)
    candidate.mkdir(parents=True)
    for name, raw in (
        ("procedure.yaml", source),
        ("group.yaml", group),
        ("binding.json", canonical_json(binding)),
    ):
        (candidate / name).write_bytes(raw)
    assert verified_bundle(repository, candidate, generation=3)["group_source"] == group
    assert (
        resolve_bundle(repository, ["definitions"], key, generation=3)["status"]
        == "missing"
    )


def test_pair_symlink_and_changed_binding_are_refused(tmp_path):
    repository = initialize(tmp_path)
    source, group, binding, _, identity, qualify = retained_pair(tmp_path)
    result = publish_bundle(
        repository,
        ["defs"],
        "defs",
        source,
        binding,
        group_source=group,
        qualify=qualify,
        native_identity=identity,
        generation=3,
    )
    path = repository / "defs/.local" / result["bundle_id"]
    swapped = copy.deepcopy(binding)
    swapped["group"]["version"] = "2"
    (path / "binding.json").write_bytes(canonical_json(swapped))
    with pytest.raises(BundleError, match="bundle ID"):
        verified_bundle(repository, path, generation=3)
    (path / "binding.json").write_bytes(canonical_json(binding))
    other = repository / "symlink-target"
    other.write_bytes(group)
    (path / "group.yaml").unlink()
    (path / "group.yaml").symlink_to(other)
    with pytest.raises(BundleError):
        verified_bundle(repository, path, generation=3)


def test_stage_failure_keeps_no_partial_pair(tmp_path):
    repository = initialize(tmp_path)
    source, group, binding, _, _, qualify = retained_pair(tmp_path)

    def refused(*paths):
        assert all(path.is_file() for path in paths)
        raise BundleError("native-invalid", "Synthetic verifier refused staged pair")

    with pytest.raises(BundleError, match="staged pair"):
        publish_bundle(
            repository,
            ["defs"],
            "defs",
            source,
            binding,
            group_source=group,
            qualify=qualify,
            native_identity=refused,
            generation=3,
        )
    assert sorted(p.name for p in (repository / "defs/.local").iterdir()) == [
        ".gitignore"
    ]


def test_retention_rejects_stage_inode_swap_after_descriptor_verification(
    tmp_path, monkeypatch
):
    repository = initialize(tmp_path)
    source, group, binding, _, identity, qualify = retained_pair(tmp_path)
    read_member = adaptive_bundles.read_member

    def replace_stage(parent, name, label):
        contents = read_member(parent, name, label)
        if name == "binding.json" and label.parent.name.startswith(".prepare-"):
            label.parent.rename(label.parent.with_name("original-stage"))
            label.parent.mkdir()
            (label.parent / "procedure.yaml").write_bytes(source)
        return contents

    monkeypatch.setattr(adaptive_bundles, "read_member", replace_stage)
    with pytest.raises(BundleError, match="Staging directory changed"):
        publish_bundle(
            repository,
            ["defs"],
            "defs",
            source,
            binding,
            group_source=group,
            qualify=qualify,
            native_identity=identity,
            generation=3,
        )
    local = repository / "defs/.local"
    assert not (local / definition_id(binding)).exists()
    foreign = next(local.glob(".prepare-*"))
    assert sorted(path.name for path in foreign.iterdir()) == ["procedure.yaml"]
