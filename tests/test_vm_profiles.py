from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
PROFILES_ROOT = REPOSITORY / "tests/vm/profiles"
VALIDATOR_PATH = PROFILES_ROOT / "validate_profiles.py"
STABLE_PROFILE = PROFILES_ROOT / "proposed-stable-haepari-0.1.0-aquarium-0.1.21.json"
CANDIDATE_PROFILE = (
    PROFILES_ROOT / "proposed-candidate-haepari-0.1.0-aquarium-0.1.22.json"
)
DERIVED_STABLE = (
    PROFILES_ROOT / "proposed-stable-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0.json"
)
FULL_COMBINATION_STABLE = (
    PROFILES_ROOT / "proposed-stable-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0"
    "-podway-0.2.14.json"
)
FULL_COMBINATION_CANDIDATE = (
    PROFILES_ROOT / "proposed-candidate-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0"
    "-podway-0.2.14-dev-406f84cc58d1.json"
)
COMMITTED_CANDIDATE = FULL_COMBINATION_CANDIDATE
TESTED_SHA12 = "406f84cc58d1"
INVENTORY_BEFORE = PROFILES_ROOT / "fixtures/inventory-before.json"
INVENTORY_CANDIDATE = PROFILES_ROOT / "fixtures/inventory-candidate.json"
INVENTORY_POST_CLEANUP = PROFILES_ROOT / "fixtures/inventory-post-cleanup.json"


def load_validator() -> Any:
    spec = importlib.util.spec_from_file_location(
        "vm_profile_validator", VALIDATOR_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_host_bundle(module_name: str) -> Any:
    spec = importlib.util.spec_from_file_location(
        module_name, REPOSITORY / "tests/vm/host_bundle.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def find_component(document: dict[str, Any], name: str) -> dict[str, Any]:
    return next(
        component for component in document["components"] if component["name"] == name
    )


def write_skill_tree(root: Path) -> None:
    (root / "use-haepari").mkdir(parents=True)
    (root / "use-haepari" / "SKILL.md").write_text(
        "---\nname: use-haepari\n---\n# Use Haepari\n", encoding="utf-8"
    )


def sealed_plugin_component() -> dict[str, Any]:
    return {
        "name": "aquarium-plugin",
        "role": "guest",
        "installation_scope": "codex-plugin-cache",
        "version": "0.1.21-dev.63bbcf7e4db8",
        "sealed_artifact": {
            "tree_sha256": "a" * 64,
            "development_version": "v0.1.21-dev.63bbcf7e4db8",
        },
    }


@pytest.fixture(scope="module")
def validator() -> Any:
    return load_validator()


@pytest.fixture
def base_profile() -> dict[str, Any]:
    return load_json(STABLE_PROFILE)


@pytest.fixture
def inventory_before() -> dict[str, Any]:
    return load_json(INVENTORY_BEFORE)


# --- Profile validation ---


def test_committed_proposed_profiles_are_valid(validator: Any) -> None:
    for path in (STABLE_PROFILE, CANDIDATE_PROFILE):
        assert validator.validate_profile(load_json(path)) == []


def test_committed_profiles_have_distinct_immutable_identities(validator: Any) -> None:
    stable = load_json(STABLE_PROFILE)
    candidate = load_json(CANDIDATE_PROFILE)
    assert stable["profile_id"] != candidate["profile_id"]
    raw_stable = STABLE_PROFILE.read_bytes()
    raw_candidate = CANDIDATE_PROFILE.read_bytes()
    assert raw_stable != raw_candidate
    assert validator.digest_bytes(raw_stable) == hashlib.sha256(raw_stable).hexdigest()


def test_profile_with_unknown_top_level_key_is_rejected(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["vm_provisioned"] = True
    assert validator.validate_profile(profile) != []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("vm_uuid", "12345678-90AB-CDEF-1234-567890ABCDEF"),
        ("mac_address", "02:00:00:00:00:01"),
        ("installation_id", "local-0123456789abcdef"),
        ("registered_resource_id", "sample-vm"),
        ("identity_file", "ssh key material"),
    ],
)
def test_machine_local_bindings_are_rejected(
    validator: Any, base_profile: dict[str, Any], field: str, value: str
) -> None:
    profile = copy.deepcopy(base_profile)
    profile[field] = value
    errors = validator.validate_profile(profile)
    assert errors, f"{field} was accepted"


def test_absolute_and_home_paths_are_rejected(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["components"][0]["installation_scope"] = "/Users/operator/tools"
    errors = validator.validate_profile(profile)
    assert any("path" in error for error in errors)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("vm_provisioned", True),
        ("migration_passed", True),
    ],
)
def test_profile_claiming_qualification_outcomes_is_rejected(
    validator: Any, base_profile: dict[str, Any], field: str, value: bool
) -> None:
    profile = copy.deepcopy(base_profile)
    profile[field] = value
    assert validator.validate_profile(profile) != []


def test_component_without_identity_axis_is_rejected(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["components"].append(
        {"name": "unpinned", "role": "guest", "installation_scope": "guest-path"}
    )
    errors = validator.validate_profile(profile)
    assert any("identity axis" in error for error in errors)


def test_malformed_identity_pins_are_rejected(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["components"][0]["archive_sha256"] = "ABCD" * 16
    profile["components"][0]["executable_sha256"] = "sha256:not-a-digest"
    profile["components"][1]["version"] = "0.1"
    errors = validator.validate_profile(profile)
    joined = "\n".join(errors)
    assert "archive_sha256" in joined
    assert "executable_sha256" in joined
    assert "version" in joined


def test_duplicate_and_conflicting_components_are_rejected(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["components"].append(copy.deepcopy(profile["components"][0]))
    errors = validator.validate_profile(profile)
    assert any("duplicates" in error for error in errors)
    conflicting = copy.deepcopy(base_profile)
    conflicting["absent_components"].append(
        {"name": conflicting["components"][0]["name"], "reason": "absent"}
    )
    errors = validator.validate_profile(conflicting)
    assert any("also declared present" in error for error in errors)


def test_resource_must_stay_abstract_and_capacity_one(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["resource"] = {"kind": "local", "capacity": 1}
    assert validator.validate_profile(profile) != []
    profile["resource"] = {"kind": "utm-macos", "capacity": 2}
    assert validator.validate_profile(profile) != []
    profile["resource"] = {"kind": "utm-macos", "capacity": 1, "uuid": "abc"}
    assert validator.validate_profile(profile) != []


def test_starting_states_and_upgrade_edges(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["starting_states"] = []
    assert validator.validate_profile(profile) != []
    profile["starting_states"] = [{"kind": "prior_version"}]
    assert validator.validate_profile(profile) != []
    profile["starting_states"] = [{"kind": "product_absent", "aquarium": "0.1.20"}]
    assert validator.validate_profile(profile) != []
    profile["starting_states"] = [
        {"kind": "product_absent"},
        {"kind": "prior_version", "aquarium": "0.1.21"},
    ]
    assert validator.validate_profile(profile) == []


def test_service_plan_identity_is_validated(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    service = profile["components"][0]["controller_service"]
    service["plan"]["schema"] = "haepari.release-service-plan/v2"
    assert validator.validate_profile(profile) == []
    service["plan"]["host_macos_guest_limit"] = 3
    assert any(
        "host_macos_guest_limit" in error
        for error in validator.validate_profile(profile)
    )
    service["plan"]["schema"] = "haepari.development-service-plan/v1"
    errors = validator.validate_profile(profile)
    joined = "\n".join(errors)
    assert "release-service-plan" in joined
    assert "host_macos_guest_limit" in joined


def test_effective_limits_must_match_controller_plan(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    profile = copy.deepcopy(base_profile)
    profile["effective_configuration"]["service_limits"]["global_limit"] = 1
    errors = validator.validate_profile(profile)
    assert any("service_limits must match" in error for error in errors)


# --- Inventory contract ---


@pytest.mark.parametrize(
    "fixture_path",
    [INVENTORY_BEFORE, INVENTORY_CANDIDATE, INVENTORY_POST_CLEANUP],
)
def test_committed_inventory_fixtures_are_valid(
    validator: Any, fixture_path: Path
) -> None:
    assert validator.validate_inventory(load_json(fixture_path)) == []


def test_invalid_inventory_entries_are_rejected(
    validator: Any, inventory_before: dict[str, Any]
) -> None:
    invalid = copy.deepcopy(inventory_before)
    invalid["entries"][0]["relative_path"] = "/absolute/haepari"
    assert validator.validate_inventory(invalid) != []
    invalid = copy.deepcopy(inventory_before)
    invalid["entries"][1]["relative_path"] = "../outside/SKILL.md"
    assert validator.validate_inventory(invalid) != []
    invalid = copy.deepcopy(inventory_before)
    invalid["entries"][2]["sha256"] = "short"
    assert validator.validate_inventory(invalid) != []
    invalid = copy.deepcopy(inventory_before)
    invalid["entries"][3]["executable"] = "yes"
    assert validator.validate_inventory(invalid) != []
    invalid = copy.deepcopy(inventory_before)
    invalid["entries"].append(copy.deepcopy(invalid["entries"][0]))
    assert validator.validate_inventory(invalid) != []
    invalid = copy.deepcopy(inventory_before)
    invalid["phase"] = "during"
    assert validator.validate_inventory(invalid) != []
    invalid = copy.deepcopy(inventory_before)
    invalid["run_root"] = "/private/tmp/run"
    assert validator.validate_inventory(invalid) != []


def test_inventory_identity_includes_the_installation_scope(
    validator: Any, inventory_before: dict[str, Any]
) -> None:
    shadowed = copy.deepcopy(inventory_before)
    shadowed["entries"].append(
        {
            "relative_path": "bin/haepari",
            "executable": True,
            "sha256": "e1a4c0a0" + "0" * 56,
            "installation_scope": "codex-home-skills",
        }
    )
    assert validator.validate_inventory(shadowed) == []
    duplicate = copy.deepcopy(shadowed)
    duplicate["entries"].append(copy.deepcopy(shadowed["entries"][-1]))
    errors = validator.validate_inventory(duplicate)
    assert any("duplicates the codex-home-skills entry" in e for e in errors)


# --- Override semantics ---


def test_whole_unit_override_replaces_only_the_declared_component(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    override = copy.deepcopy(base_profile)
    override["profile_id"] = "proposed-candidate-whole-unit-override"
    override["profile_revision"] = 2
    override["components"] = [
        {
            "name": "aquarium-plugin",
            "role": "guest",
            "installation_scope": "codex-plugin-cache",
            "version": "0.1.22",
            "provenance": {
                "release_tag": "v0.1.22",
                "tag_commit": "0" * 40,
            },
        }
    ]
    merged, errors = validator.apply_override(base_profile, override)
    assert errors == []
    assert merged is not None
    assert merged["profile_id"] == "proposed-candidate-whole-unit-override"
    assert merged["profile_revision"] == 2
    plugin = find_component(merged, "aquarium-plugin")
    assert plugin["version"] == "0.1.22"
    assert plugin["provenance"]["tag_commit"] == "0" * 40
    haepari = find_component(merged, "haepari")
    assert (
        haepari["executable_sha256"]
        == base_profile["components"][0]["executable_sha256"]
    )


def test_skill_only_override_retains_the_binary_and_other_pins(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    override = copy.deepcopy(base_profile)
    override["profile_id"] = "proposed-candidate-skill-only-override"
    haepari = copy.deepcopy(base_profile["components"][0])
    haepari["skill_tree"]["sha256"] = "9" * 64
    override["components"] = [haepari]
    assert validator.skill_only_override_errors(base_profile, override, "haepari") == []
    merged, errors = validator.apply_override(base_profile, override)
    assert errors == []
    assert merged is not None
    podway = find_component(merged, "use-podway")
    assert podway["pin"]["commit"] == "fa29dba929777b020377bc9803cb0a3954d219b1"


def test_skill_only_override_that_changes_binary_pins_is_rejected(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    override = copy.deepcopy(base_profile)
    override["profile_id"] = "proposed-candidate-fake-skill-override"
    haepari = copy.deepcopy(base_profile["components"][0])
    haepari["skill_tree"]["sha256"] = "9" * 64
    haepari["executable_sha256"] = "sha256:" + "a" * 64
    override["components"] = [haepari]
    errors = validator.skill_only_override_errors(base_profile, override, "haepari")
    assert any("executable_sha256" in error for error in errors)


def test_invalid_override_is_rejected(
    validator: Any, base_profile: dict[str, Any]
) -> None:
    override = copy.deepcopy(base_profile)
    override["profile_id"] = "invalid-override"
    override["components"][0]["executable_sha256"] = "sha256:oops"
    merged, errors = validator.apply_override(base_profile, override)
    assert merged is None
    assert errors != []


# --- Tree digests ---


def test_pinned_digest_matches_the_algorithm_over_the_packaged_tree(
    validator: Any,
) -> None:
    pinned = load_json(STABLE_PROFILE)["components"][0]["skill_tree"]
    assert pinned["digest_algorithm"] == "aquarium-skill-tree-sha256/v1"
    assert pinned["sha256"] == validator.tree_digest(
        [
            {
                "relative_path": "SKILL.md",
                "executable": False,
                "sha256": (
                    "00295fa08965a45e15b91b77b5e6e8188d3bb8241c1821651993df5a2e9da4c0"
                ),
            }
        ]
    )
    candidate = load_json(CANDIDATE_PROFILE)["components"][0]["skill_tree"]
    assert candidate["sha256"] == pinned["sha256"]


def test_directory_digest_matches_entry_digest(validator: Any, tmp_path: Path) -> None:
    tree = tmp_path / "use-haepari"
    write_skill_tree(tree.parent)
    assert validator.tree_digest_from_directory(tree) == validator.tree_digest(
        [
            {
                "relative_path": "SKILL.md",
                "executable": False,
                "sha256": hashlib.sha256((tree / "SKILL.md").read_bytes()).hexdigest(),
            }
        ]
    )


def test_every_tree_difference_changes_the_digest(
    validator: Any, tmp_path: Path
) -> None:
    write_skill_tree(tmp_path)
    baseline = validator.tree_digest_from_directory(tmp_path)

    (tmp_path / "use-haepari" / "references").mkdir()
    (tmp_path / "use-haepari" / "references" / "guide.md").write_text(
        "guide\n", encoding="utf-8"
    )
    assert validator.tree_digest_from_directory(tmp_path) != baseline
    (tmp_path / "use-haepari" / "references" / "guide.md").unlink()
    (tmp_path / "use-haepari" / "references").rmdir()
    assert validator.tree_digest_from_directory(tmp_path) == baseline

    (tmp_path / "use-haepari" / "SKILL.md").write_text(
        "---\nname: use-haepari\n---\n# Changed\n", encoding="utf-8"
    )
    changed = validator.tree_digest_from_directory(tmp_path)
    assert changed != baseline
    (tmp_path / "use-haepari" / "SKILL.md").write_text(
        "---\nname: use-haepari\n---\n# Use Haepari\n", encoding="utf-8"
    )
    assert validator.tree_digest_from_directory(tmp_path) == baseline

    (tmp_path / "use-haepari" / "SKILL.md").chmod(0o755)
    assert validator.tree_digest_from_directory(tmp_path) != baseline
    (tmp_path / "use-haepari" / "SKILL.md").chmod(0o644)
    assert validator.tree_digest_from_directory(tmp_path) == baseline

    removed = tmp_path / "use-haepari" / "SKILL.md"
    removed.unlink()
    assert validator.tree_digest_from_directory(tmp_path) != baseline


def test_symlink_in_a_skill_tree_is_rejected(validator: Any, tmp_path: Path) -> None:
    write_skill_tree(tmp_path)
    os.symlink(
        tmp_path / "use-haepari" / "SKILL.md",
        tmp_path / "use-haepari" / "alias.md",
    )
    with pytest.raises(ValueError):
        validator.tree_digest_from_directory(tmp_path)


def test_special_file_in_a_skill_tree_is_rejected(
    validator: Any, tmp_path: Path
) -> None:
    write_skill_tree(tmp_path)
    os.mkfifo(tmp_path / "use-haepari" / "channel")
    with pytest.raises(ValueError):
        validator.tree_digest_from_directory(tmp_path)


def test_skill_tree_requires_the_named_algorithm(validator: Any) -> None:
    profile = load_json(STABLE_PROFILE)
    broken = copy.deepcopy(profile)
    del broken["components"][0]["skill_tree"]["digest_algorithm"]
    errors = validator.validate_profile(broken)
    assert any("digest_algorithm" in error for error in errors)
    broken = copy.deepcopy(profile)
    broken["components"][0]["skill_tree"]["digest_algorithm"] = "sha256"
    errors = validator.validate_profile(broken)
    assert any("digest_algorithm" in error for error in errors)


# --- Validator CLI ---


def test_cli_accepts_committed_documents() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-B",
            str(VALIDATOR_PATH),
            str(STABLE_PROFILE),
            str(CANDIDATE_PROFILE),
            str(INVENTORY_BEFORE),
            str(INVENTORY_CANDIDATE),
            str(INVENTORY_POST_CLEANUP),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    report = json.loads(completed.stdout)
    assert report["schema_version"] == "aquarium.vm-profile-validation/v1"
    assert [document["errors"] for document in report["documents"]] == [
        [] for _ in report["documents"]
    ]


def test_cli_rejects_an_invalid_document(tmp_path: Path) -> None:
    invalid = tmp_path / "invalid-profile.json"
    document = load_json(STABLE_PROFILE)
    document["vm_uuid"] = "12345678-90AB-CDEF-1234-567890ABCDEF"
    invalid.write_text(json.dumps(document), encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, "-B", str(VALIDATOR_PATH), str(invalid)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2
    report = json.loads(completed.stdout)
    assert report["documents"][0]["errors"]


# --- Derived sealed-artifact profiles ---


def test_derived_stable_profile_is_valid_and_pins_aligned_codex(
    validator: Any,
) -> None:
    document = load_json(DERIVED_STABLE)
    assert validator.validate_profile(document) == []
    codex = find_component(document, "codex")
    assert codex["version"] == "0.164.0"
    assert document["profile_id"] != load_json(STABLE_PROFILE)["profile_id"]


def test_sealed_artifact_is_an_optional_closed_identity_axis(validator: Any) -> None:
    document = load_json(DERIVED_STABLE)
    document["components"] = [
        sealed_plugin_component()
        if component.get("name") == "aquarium-plugin"
        else component
        for component in document["components"]
    ]
    assert validator.validate_profile(document) == []
    for mutation in (
        {"tree_sha256": "A" * 64},
        {"tree_sha256": "short"},
        {"tree_sha256": "a" * 64, "development_version": "0.1.21"},
        {"tree_sha256": "a" * 64, "development_version": "v0.1.21", "extra": 1},
    ):
        broken = json.loads(json.dumps(document))
        for component in broken["components"]:
            if component.get("name") == "aquarium-plugin":
                component["sealed_artifact"] = mutation
        assert validator.validate_profile(broken), mutation


def test_sealed_artifact_accepts_worktree_development_version_and_rejects_malformed(
    validator: Any,
) -> None:
    module = load_host_bundle("vm_host_bundle_worktree_profile")
    stable = load_json(FULL_COMBINATION_STABLE)
    generated = module.derive_candidate_profile(
        stable, "c" * 64, "v0.1.24-dev.worktree.0123456789ab", "d" * 64
    )
    assert "-dev-worktree-0123456789ab" in generated["profile_id"]
    assert validator.validate_profile(generated) == []
    for bad_version in (
        "v0.1.24-dev.worktree.0123456789a",
        "v0.1.24-dev.worktree.0123456789abc",
        "v0.1.24-dev.worktree.0123456789AB",
        "v0.1.24-dev.dirty.0123456789ab",
    ):
        broken = json.loads(json.dumps(generated))
        for component in broken["components"]:
            if component.get("name") == "aquarium-plugin":
                component["sealed_artifact"]["development_version"] = bad_version
        assert validator.validate_profile(broken), bad_version


def test_skill_only_override_retains_the_sealed_artifact_binding(
    validator: Any,
) -> None:
    base = load_json(DERIVED_STABLE)
    for component in base["components"]:
        if component.get("name") == "haepari":
            component["sealed_artifact"] = {
                "tree_sha256": "d" * 64,
                "development_version": "v0.1.21-dev.63bbcf7e4db8",
            }
    override = json.loads(json.dumps(base))
    override["profile_id"] = "override-with-skill-tree"
    for component in override["components"]:
        if component.get("name") == "haepari":
            component["skill_tree"] = {
                **component["skill_tree"],
                "sha256": "b" * 64,
            }
    assert validator.validate_profile(override) == []
    assert validator.skill_only_override_errors(base, override, "haepari") == []
    dropped = json.loads(json.dumps(override))
    for component in dropped["components"]:
        if component.get("name") == "haepari":
            del component["sealed_artifact"]
    assert validator.skill_only_override_errors(base, dropped, "haepari")


def test_candidate_profile_generator_binds_sealed_bytes(validator: Any) -> None:
    module = load_host_bundle("vm_host_bundle_profiles")
    stable = load_json(FULL_COMBINATION_STABLE)
    generated = module.derive_candidate_profile(
        stable, "c" * 64, "v0.1.21-dev.63bbcf7e4db8", "d" * 64
    )
    assert validator.validate_profile(generated) == []
    plugin = find_component(generated, "aquarium-plugin")
    assert plugin["sealed_artifact"]["tree_sha256"] == "c" * 64
    assert "provenance" not in plugin
    # The skill pin is the candidate's own tree, never the stable pin.
    assert plugin["skill_tree"]["sha256"] == "d" * 64


def test_derived_candidate_upgrades_from_the_stable_plugin_release(
    validator: Any,
) -> None:
    module = load_host_bundle("vm_host_bundle_edge")
    stable = load_json(FULL_COMBINATION_STABLE)
    generated = module.derive_candidate_profile(
        stable, "c" * 64, "v0.1.21-dev.63bbcf7e4db8", "d" * 64
    )
    stable_plugin = find_component(stable, "aquarium-plugin")
    prior = next(
        state
        for state in generated["starting_states"]
        if state["kind"] == "prior_version"
    )
    assert prior["aquarium"] == stable_plugin["version"]
    assert validator.validate_profile(generated) == []


def test_a_stable_without_a_skill_pin_refuses_derivation() -> None:
    module = load_host_bundle("vm_host_bundle_nopin")
    stable = load_json(DERIVED_STABLE)
    with pytest.raises(module.BundleError):
        module.derive_candidate_profile(
            stable, "c" * 64, "v0.1.21-dev.63bbcf7e4db8", "d" * 64
        )


# --- Committed candidate profile ---


def test_committed_candidate_profile_is_valid(validator: Any) -> None:
    document = load_json(COMMITTED_CANDIDATE)
    assert validator.validate_profile(document) == []


def test_committed_candidate_pins_the_tested_artifact() -> None:
    document = load_json(COMMITTED_CANDIDATE)
    plugin = next(
        component
        for component in document["components"]
        if component.get("sealed_artifact")
    )
    assert (
        plugin["sealed_artifact"]["development_version"] == "v0.1.21-dev.406f84cc58d1"
    )
    assert (
        plugin["sealed_artifact"]["tree_sha256"]
        == "899a278e42b9d5f35436bc076f1a5bffbd986855aaa3e0f702980f57d5e0d69a"
    )
    assert (
        hashlib.sha256(COMMITTED_CANDIDATE.read_bytes()).hexdigest()
        == "09dcb4f1c599be77207d6af18752652d52bb6b0f2ecce28578ede6dbf9aa5d1c"
    )
    assert "provenance" not in plugin


def test_committed_candidate_equals_fresh_derivation_bytes() -> None:
    # The committed candidate must be byte-for-byte what a fresh bundle
    # derivation from the committed stable profile seals, so a stale
    # file (for example an old upgrade edge) fails here.
    module = load_host_bundle("vm_host_bundle_committed")
    committed = load_json(COMMITTED_CANDIDATE)
    plugin = next(
        component
        for component in committed["components"]
        if component.get("sealed_artifact")
    )
    derived = module.derive_candidate_profile(
        load_json(FULL_COMBINATION_STABLE),
        plugin["sealed_artifact"]["tree_sha256"],
        plugin["sealed_artifact"]["development_version"],
        plugin["skill_tree"]["sha256"],
    )
    expected = json.dumps(derived, indent=2, ensure_ascii=False) + "\n"
    assert COMMITTED_CANDIDATE.read_text(encoding="utf-8") == expected


# --- Full-combination profile pair ---


@pytest.mark.parametrize(
    "path",
    [FULL_COMBINATION_STABLE, FULL_COMBINATION_CANDIDATE],
)
def test_both_files_validate_offline(validator: Any, path: Path) -> None:
    assert validator.validate_profile(load_json(path)) == []


def test_stable_pins_the_complete_intended_combination() -> None:
    stable = load_json(FULL_COMBINATION_STABLE)
    versions = {
        component["name"]: component.get("version")
        for component in stable["components"]
        if component.get("version") is not None
    }
    assert versions == {
        "haepari": "0.1.0",
        "aquarium-plugin": "0.1.21",
        "codex": "0.164.0",
        "podway": "v0.2.14",
        "guest-python": "3.14.8",
    }
    assert find_component(stable, "use-podway").get("pin") is not None
    assert (
        find_component(stable, "podway")["executable_sha256"]
        == "sha256:f48adfed9aa04c3fc8c0936c9da172136d8dd8d750eb79c62d876c31bc7677bb"
    )
    skill_tree = find_component(stable, "aquarium-plugin")["skill_tree"]
    assert skill_tree["digest_algorithm"] == "aquarium-skill-tree-sha256/v1"
    assert skill_tree["installation_scope"] == "codex-plugin-cache"


def test_candidate_id_derives_from_the_stable_id_and_binds_the_tested_sha() -> None:
    stable = load_json(FULL_COMBINATION_STABLE)
    candidate = load_json(FULL_COMBINATION_CANDIDATE)
    assert (
        candidate["profile_id"]
        == "proposed-candidate-"
        + stable["profile_id"].removeprefix("proposed-stable-")
        + f"-dev-{TESTED_SHA12}"
    )
    plugin = find_component(candidate, "aquarium-plugin")
    assert plugin["version"] == f"0.1.21-dev.{TESTED_SHA12}"
    assert (
        plugin["sealed_artifact"]["development_version"]
        == f"v0.1.21-dev.{TESTED_SHA12}"
    )
    # The candidate skill pin is its own tree, never the stable pin.
    assert (
        plugin["skill_tree"]["sha256"]
        != find_component(stable, "aquarium-plugin")["skill_tree"]["sha256"]
    )
    assert (
        plugin["skill_tree"]["sha256"]
        == "0029069ef46483360e048d8816b2c0d8543deba14e4d3b9e3d94e078c54a1581"
    )
    prior = [
        state
        for state in candidate["starting_states"]
        if state["kind"] == "prior_version"
    ]
    assert prior == [{"kind": "prior_version", "aquarium": "0.1.21"}]


def test_cli_accepts_every_committed_profile() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-B",
            str(VALIDATOR_PATH),
            *sorted(str(path) for path in PROFILES_ROOT.glob("proposed-*.json")),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


# --- Sealed Podway candidate & four-host inventory ---


def test_t232_herdr_runtimes_uses_sealed_podway_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle = load_host_bundle("vm_herdr_runtimes_profiles")
    suite = bundle.load_suites()["suites"][bundle.HERDR_RUNTIMES.SUITE]
    assert suite["environment_profile"] == "podway-candidate"
    baseline = load_json(FULL_COMBINATION_STABLE)
    ordinary = bundle.derive_candidate_profile(
        baseline, "a" * 64, "v0.1.24-dev.123456789abc", "b" * 64
    )
    selected = copy.deepcopy(ordinary)
    release = tmp_path / "release"
    for name in bundle.PODWAY_RELEASE_FILES:
        path = release / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    monkeypatch.setattr(
        bundle,
        "PODWAY_RELEASE_FILES",
        {
            name: hashlib.sha256((release / name).read_bytes()).hexdigest()
            for name in bundle.PODWAY_RELEASE_FILES
        },
    )
    _, receipt = bundle.seal_podway_release(
        release.resolve(), tmp_path / "bundle", selected
    )
    assert load_validator().validate_profile(selected) == []
    assert (
        len({profile["profile_id"] for profile in (baseline, ordinary, selected)}) == 3
    )
    components = {component["name"]: component for component in selected["components"]}
    assert components["aquarium-plugin"]["sealed_artifact"]["tree_sha256"] == "a" * 64
    assert (
        components["podway"]["executable_sha256"]
        == "sha256:" + receipt["binary_sha256"]
    )
    assert (
        components["use-podway"]["skill_tree"]["sha256"] == receipt["skill_tree_sha256"]
    )
    assert {"hc", "herdr", "sorage", "herdr-zcode", "node", "npm"}.isdisjoint(
        components
    )


def test_four_host_installation_scopes_and_single_file_inventory(
    tmp_path: Path, validator: Any
) -> None:
    document = load_json(INVENTORY_BEFORE)
    for idx, scope in enumerate(
        (
            "agy-plugin-cache",
            "agy-home-skills",
            "agy-config",
            "claude-home-plugins",
            "claude-home-skills",
            "codex-rules",
            "codex-config",
            "zcode-home-plugins",
            "zcode-home-skills",
            "zcode-config",
        )
    ):
        document["entries"].append(
            {
                "relative_path": f"host-scope-{idx}/config.json",
                "executable": False,
                "sha256": f"{idx:064x}",
                "installation_scope": scope,
            }
        )
    assert validator.validate_inventory(document) == []

    spec = importlib.util.spec_from_file_location(
        "vm_tree_digest_profiles", REPOSITORY / "tests/vm/recipes/tree_digest.py"
    )
    assert spec is not None and spec.loader is not None
    tree_digest = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = tree_digest
    spec.loader.exec_module(tree_digest)

    config_file = tmp_path / "settings.json"
    config_file.write_text('{"mode":"plan"}\n', encoding="utf-8")
    entries = tree_digest.inventory_entries(
        config_file, "agy-config", ".gemini/antigravity-cli/settings.json"
    )
    assert entries == [
        {
            "installation_scope": "agy-config",
            "relative_path": ".gemini/antigravity-cli/settings.json",
            "executable": False,
            "sha256": hashlib.sha256(config_file.read_bytes()).hexdigest(),
        }
    ]
    link_file = tmp_path / "linked-skill"
    os.symlink("/abs/target/skill", link_file)
    link_entries = tree_digest.inventory_entries(
        link_file, "claude-home-skills", ".claude/skills/aquarium"
    )
    assert len(link_entries) == 1
    assert link_entries[0]["installation_scope"] == "claude-home-skills"
    assert link_entries[0]["relative_path"] == ".claude/skills/aquarium"
    assert link_entries[0]["executable"] is False
