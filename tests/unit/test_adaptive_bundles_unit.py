"""Storage/admission behavior with synthetic native oracles, never execution proof."""

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "plugins/aquarium/shared"
sys.path.insert(0, str(SHARED))
import adaptive_admission as admission
import adaptive_bundles as bundles
import adaptive_definitions as definitions
import adaptive_native_runtime as runtime_contract
import adaptive_preparation as preparation
from test_procedure_alignment_contracts import historical_package_file

SPEC = importlib.util.spec_from_file_location(
    "selected_inspect_tools",
    ROOT / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py",
)
inspector = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(inspector)


def git(repository, *args):
    return subprocess.run(
        ["git", "-C", str(repository), *args], capture_output=True, check=True
    )


@pytest.fixture
def repository(tmp_path):
    repository = tmp_path / "work tree 한글"
    repository.mkdir()
    git(repository, "init", "-q")
    return repository.resolve()


class Oracle:
    """Synthetic source identity oracle for isolated behavior tests."""

    def __init__(self, repository):
        self.repository = repository
        self.health = Mock(return_value=None)

    def preview(self, path):
        source = bundles.read_regular(self.repository, Path(path))
        value = yaml.safe_load(source)
        if not isinstance(value, dict) or not {"id", "version"} <= value.keys():
            raise bundles.BundleError(
                "native-invalid", "Synthetic native parser rejected source"
            )
        return {
            "procedure_id": value["id"],
            "procedure_version": value["version"],
            "procedure_digest": bundles.sha256(source),
        }

    def identity(self, path):
        value = self.preview(path)
        return tuple(
            value[field]
            for field in ("procedure_id", "procedure_version", "procedure_digest")
        )


@pytest.fixture
def historical_single(repository):
    source = historical_package_file("podway/procedures/aquarium-task-v2.yaml")
    path = repository / "sources/task source.yaml"
    path.parent.mkdir()
    path.write_bytes(source)
    client = Oracle(repository)
    binding = admission.reference_binding(source, client.preview(path))
    return source, path, client, binding


@pytest.fixture
def pair(tmp_path):
    from test_adaptive_bundles_v3_unit import retained_pair

    return retained_pair(tmp_path)


def publish_pair(repository, pair, *, root="flows", identity=None):
    base, group, binding, _, native_identity, qualify = pair
    return bundles.publish_bundle(
        repository,
        ["flows", "other flows"],
        root,
        base,
        binding,
        group_source=group,
        qualify=qualify,
        native_identity=identity or native_identity,
    )


def test_publish_resolve_and_resume_self_contained(repository, pair):
    base, group, binding, key, identity, _ = pair
    result = publish_pair(repository, pair)
    assert result["status"] == "resolved"
    assert (result["source"], result["group_source"]) == (base, group)
    assert (repository / "flows/.local/.gitignore").read_bytes() == b"*\n"
    assert git(repository, "status", "--porcelain", "--", "flows").stdout == b""
    resolved = bundles.resolve_bundle(
        repository,
        ["flows", "other flows"],
        key,
        native_identity=identity,
    )
    assert resolved["bundle_id"] == definitions.definition_id(binding)
    assert publish_pair(repository, pair, root="other flows")["path"] == result["path"]
    assert not (repository / "other flows").exists()


def test_retained_v1_bundle_can_be_read_but_cannot_enter_v3_dispatch(repository):
    source = (ROOT / "tests/fixtures/aquarium-task-v33.yaml").read_bytes()
    path = repository / "task.yaml"
    path.write_bytes(source)
    client = Oracle(repository)
    binding = admission.reference_binding(source, client.preview(path))
    assert binding["schema"] == "aquarium.procedure-binding/v1"
    original = definitions.canonical_json(binding)
    stored = repository / "flows/.local" / definitions.definition_id(binding)
    stored.mkdir(parents=True)
    (stored / "procedure.yaml").write_bytes(source)
    (stored / "binding.json").write_bytes(original)
    historical = bundles.verified_bundle(repository, stored, generation=1)
    assert historical["source"] == source and historical["binding"] == binding
    with pytest.raises(
        bundles.BundleError, match="Retained definition is not a binding"
    ):
        bundles.verified_bundle(repository, stored)
    with pytest.raises(bundles.BundleError) as refused:
        bundles.publish_bundle(
            repository,
            ["flows"],
            "flows",
            source,
            binding,
            generation=1,
            qualify=Mock(side_effect=AssertionError),
            native_identity=Mock(side_effect=AssertionError),
        )
    assert refused.value.code == "unsupported"
    assert (stored / "binding.json").read_bytes() == original
    assert (stored / "procedure.yaml").read_bytes() == source
    assert sorted(path.name for path in stored.iterdir()) == [
        "binding.json",
        "procedure.yaml",
    ]


def test_identical_aliases_and_native_tuple_verification(repository, pair):
    base, group, binding, key, identity, _ = pair
    result = publish_pair(repository, pair)
    target = repository / "other flows/.local" / result["bundle_id"]
    target.parent.mkdir(parents=True)
    (target.parent / ".gitignore").write_text("*\n")
    shutil.copytree(result["path"], target)
    resolved = bundles.resolve_bundle(
        repository,
        ["flows", "other flows"],
        key,
        native_identity=identity,
    )
    assert resolved["status"] == "resolved" and len(resolved["aliases"]) == 2
    assert (
        bundles.resolve_bundle(repository, ["flows"], key)["status"]
        == "not-established"
    )
    forged = copy.deepcopy(binding)
    forged["group"]["digest"] = "sha256:" + "0" * 64
    stored = repository / "flows/.local" / definitions.definition_id(forged)
    stored.mkdir()
    for name, raw in (
        ("procedure.yaml", base),
        ("group.yaml", group),
        ("binding.json", definitions.canonical_json(forged)),
    ):
        (stored / name).write_bytes(raw)
    assert (
        bundles.resolve_bundle(
            repository,
            ["flows"],
            definitions.pair_key(forged),
            native_identity=identity,
        )["status"]
        == "corrupt"
    )


def test_mapping_conflict_across_roots_stops_without_replacing(repository, pair):
    base, group, binding, key, identity, _ = pair
    result = publish_pair(repository, pair)
    mapping = copy.deepcopy(binding)
    mapping["parameters"]["extra"] = {
        "type": "text",
        "required": False,
        "description": "Changed mapping",
    }
    target = repository / "other flows/.local" / definitions.definition_id(mapping)
    target.mkdir(parents=True)
    (target.parent / ".gitignore").write_text("*\n")
    (target / "procedure.yaml").write_bytes(base)
    (target / "group.yaml").write_bytes(group)
    (target / "binding.json").write_bytes(definitions.canonical_json(mapping))
    assert (
        bundles.resolve_bundle(
            repository,
            ["flows", "other flows"],
            key,
            native_identity=identity,
        )["status"]
        == "ambiguous"
    )
    with pytest.raises(bundles.BundleError) as error:
        publish_pair(repository, pair)
    assert error.value.code == "ambiguous"
    assert Path(result["path"]).is_dir() and target.is_dir()


def test_competing_writers_share_worktree_uniqueness(repository, pair):
    with ThreadPoolExecutor(max_workers=2) as executors:
        results = list(
            executors.map(
                lambda root: publish_pair(repository, pair, root=root),
                ["flows", "other flows"],
            )
        )
    assert results[0]["path"] == results[1]["path"]
    assert len(list(repository.glob("*/.local/" + results[0]["bundle_id"]))) == 1
    assert not (repository / ".git/aquarium-adapt.lock").exists()


@pytest.mark.parametrize("replacement", ["worktree", "retention parent"])
def test_publication_rejects_replaced_directory_before_publish(
    repository, pair, replacement
):
    _, _, binding, _, identity, _ = pair
    local = repository / "flows/.local"
    selected = repository if replacement == "worktree" else local
    moved = selected.with_name("replaced " + replacement)

    def native_identity(base, group):
        key = identity(base, group)
        if base.parent.name.startswith(".prepare-"):
            selected.rename(moved)
            selected.mkdir()
        return key

    error = "Worktree" if replacement == "worktree" else "Retention directory"
    with pytest.raises(
        bundles.BundleError, match=f"{error} changed during publication"
    ):
        publish_pair(repository, pair, identity=native_identity)
    moved_root = moved / "flows/.local" if replacement == "worktree" else moved
    assert not (moved_root / definitions.definition_id(binding)).exists()
    assert not list(moved_root.glob(".prepare-*"))
    assert not list(local.glob("*"))


@pytest.mark.parametrize(
    "damage",
    [
        "source",
        "missing-binding",
        "missing-group",
        "unknown-schema",
        "compatibility",
        "nonstring-schema",
    ],
)
def test_selected_damage_is_distinct_and_preserves_files(repository, pair, damage):
    result = publish_pair(repository, pair)
    path = Path(result["path"])
    if damage == "source":
        (path / "procedure.yaml").write_bytes(b"broken source")
    elif damage in {"missing-binding", "missing-group"}:
        (
            path / ("binding.json" if damage == "missing-binding" else "group.yaml")
        ).unlink()
    else:
        value = json.loads((path / "binding.json").read_bytes())
        value["schema" if damage != "compatibility" else "compatibility"] = (
            []
            if damage == "nonstring-schema"
            else "aquarium.procedure-binding/v999"
            if damage == "unknown-schema"
            else "aquarium.adaptive/v999"
        )
        (path / "binding.json").write_bytes(definitions.canonical_json(value))
    resolved = bundles.resolve_bundle(
        repository,
        ["flows"],
        pair[3],
        native_identity=pair[4],
        bundle_id=result["bundle_id"],
    )
    assert resolved["status"] == (
        "unsupported" if damage == "unknown-schema" else "corrupt"
    )
    assert path.is_dir()


def test_unrelated_invalid_historical_and_partial_preparation_do_not_block(
    repository, pair
):
    result = publish_pair(repository, pair)
    local = repository / "flows/.local"
    (local / ".prepare-old").mkdir()
    historical = local / ("f" * 64)
    historical.mkdir()
    (historical / "binding.json").write_text("unreadable historical file")
    resolved = bundles.resolve_bundle(
        repository,
        ["flows"],
        pair[3],
        native_identity=pair[4],
    )
    assert resolved["status"] == "resolved" and resolved["path"] == result["path"]
    assert resolved["diagnostics"][0]["key_established"] is False
    assert (local / ".prepare-old").is_dir()


@pytest.mark.parametrize("kind", ["root", "bundle", "file"])
def test_symlink_sources_and_aliases_are_not_followed(repository, pair, tmp_path, kind):
    result = publish_pair(repository, pair)
    if kind == "root":
        (repository / "linked").symlink_to(tmp_path, target_is_directory=True)
        with pytest.raises(bundles.BundleError) as error:
            bundles.resolve_bundle(
                repository,
                ["linked"],
                pair[3],
                native_identity=pair[4],
            )
        assert error.value.code == "unsafe"
    elif kind == "bundle":
        local = repository / "other flows/.local"
        local.mkdir(parents=True)
        (local / result["bundle_id"]).symlink_to(
            result["path"], target_is_directory=True
        )
        assert (
            bundles.resolve_bundle(
                repository,
                ["flows", "other flows"],
                pair[3],
                native_identity=pair[4],
                bundle_id=result["bundle_id"],
            )["status"]
            == "unsafe"
        )
    else:
        path = Path(result["path"]) / "procedure.yaml"
        path.unlink()
        path.symlink_to(tmp_path / "unreadable")
        assert (
            bundles.resolve_bundle(
                repository,
                ["flows"],
                pair[3],
                native_identity=pair[4],
                bundle_id=result["bundle_id"],
            )["status"]
            == "unsafe"
        )


@pytest.mark.parametrize(
    "policy",
    ["custom-conflict", "fake-name-only", "tracked-target", "tracked-good-ignore"],
)
def test_actual_ignore_and_tracking_policy(repository, pair, policy):
    local = repository / "flows/.local"
    local.mkdir(parents=True)
    ignore = local / ".gitignore"
    if policy == "custom-conflict":
        ignore.write_text("unrelated\n")
    elif policy == "fake-name-only":
        ignore.write_text("/" + "0" * 64 + "/\n")
    else:
        ignore.write_text("*\n")
        git(repository, "add", "-f", str(ignore))
        if policy == "tracked-target":
            target = local / definitions.definition_id(pair[2])
            target.mkdir()
            (target / "procedure.yaml").write_bytes(pair[0])
            (target / "group.yaml").write_bytes(pair[1])
            (target / "binding.json").write_bytes(definitions.canonical_json(pair[2]))
            git(repository, "add", "-f", str(target / "procedure.yaml"))
    before = ignore.read_bytes()
    if policy == "tracked-good-ignore":
        assert publish_pair(repository, pair)["status"] == "resolved"
    else:
        with pytest.raises(bundles.BundleError) as error:
            publish_pair(repository, pair)
        assert error.value.code in {"ignore-conflict", "tracked-conflict"}
    assert ignore.read_bytes() == before


def test_exclusive_publication_preserves_partial_target_and_cleans_owned_draft(
    repository, pair, monkeypatch
):
    local = repository / "flows/.local"
    target = local / definitions.definition_id(pair[2])
    target.mkdir(parents=True)
    with pytest.raises(bundles.BundleError) as error:
        publish_pair(repository, pair)
    assert error.value.code == "corrupt" and target.is_dir()
    target.rmdir()
    original = bundles._rename_exclusive

    def competing(descriptor, source, destination):
        os.mkdir(destination, dir_fd=descriptor)
        original(descriptor, source, destination)

    monkeypatch.setattr(bundles, "_rename_exclusive", competing)
    with pytest.raises(bundles.BundleError) as error:
        publish_pair(repository, pair)
    assert error.value.code == "publication-conflict"
    assert target.is_dir()
    assert not list(local.glob(".prepare-*"))


def test_selected_source_verifies_both_native_members_and_early_health_gate(
    repository, pair
):
    from test_adaptive_preparation_v3_unit import PairOracle

    base, group, binding, key, _, _ = pair
    roots = ["flows"]
    root = repository / roots[0]
    root.mkdir()
    source, group_path, binding_path = (
        root / name for name in ("base.yml", "group.yml", "binding.json")
    )
    for path, raw in (
        (source, base),
        (group_path, group),
        (binding_path, definitions.canonical_json(binding)),
    ):
        path.write_bytes(raw)
    client = PairOracle(repository)
    options = {
        "roots": roots,
        "entrypoint": "task-handler",
        "route": "herdr",
        "client": client,
        "binding_path": binding_path,
        "group_path": group_path,
    }
    result = admission.selected_source(repository, source, **options)
    assert result["status"] == "qualified-graph"
    assert result["base_key"] == key[0] and result["group_key"] == key[1]
    assert client.calls == ["preview-pair"]
    with pytest.raises(bundles.BundleError) as error:
        admission.selected_source(repository, source, **options, runtime_ready=False)
    assert error.value.code == "runtime-unavailable"
    group_path.write_bytes(group + b"\n")
    with pytest.raises(bundles.BundleError) as error:
        admission.selected_source(repository, source, **options)
    assert error.value.code == "source-drift"
    assert client.calls == ["preview-pair"]


def test_storage_recovery_verifies_retained_pair_without_original_library(
    repository, pair, tmp_path, monkeypatch
):
    assets = tmp_path / "library"
    assets.mkdir()
    monkeypatch.setattr(admission, "ASSETS", assets)
    result = publish_pair(repository, pair)
    assets.rmdir()
    resumed = bundles.resolve_bundle(
        repository,
        ["flows"],
        pair[3],
        native_identity=pair[4],
        bundle_id=result["bundle_id"],
    )
    assert resumed["source"] == pair[0]
    assert resumed["group_source"] == pair[1]
    assert resumed["binding"] == pair[2]


@pytest.mark.parametrize(
    "valid,exit_status,expected",
    [
        (False, 1, "native-invalid"),
        (False, 0, "native-invalid"),
        (True, 1, "native-invalid"),
        ("false", 0, "unsupported-runtime"),
    ],
)
def test_native_check_preserves_authoritative_rejection_and_exit(
    repository, pair, monkeypatch, valid, exit_status, expected
):
    from test_adaptive_admission_v3_unit import author_response

    path = repository / "base.yaml"
    path.write_bytes(pair[0])
    document = definitions.native_document(pair[0], definitions.BASE_V3)
    result = author_response("check", path.name, document)
    result["valid"] = valid
    output = {
        "schema": "podway.output/v4",
        "command": "procedure.check",
        "result": result,
    }
    monkeypatch.setattr(
        admission.subprocess,
        "run",
        Mock(
            return_value=subprocess.CompletedProcess(
                [], exit_status, json.dumps(output).encode(), b""
            )
        ),
    )
    with pytest.raises(bundles.BundleError) as error:
        admission.NativeClient(repository, "fake").preview_member(path)
    assert error.value.code == expected
    if expected == "native-invalid":
        assert error.value.details == {
            "native_exit_status": exit_status,
            "native_result": result,
        }


@pytest.mark.parametrize(
    "payload,expected",
    [
        (
            {"schema": "podway.error/v2", "code": "WORKSPACE_CONTRACT_MISMATCH"},
            "WORKSPACE_CONTRACT_MISMATCH",
        ),
        ([], "unsupported-runtime"),
    ],
)
def test_native_error_codes_and_malformed_envelopes(
    repository, monkeypatch, payload, expected
):
    monkeypatch.setattr(
        admission.subprocess,
        "run",
        Mock(
            return_value=subprocess.CompletedProcess(
                [], 5, json.dumps(payload).encode(), b""
            )
        ),
    )
    with pytest.raises(bundles.BundleError) as error:
        admission.NativeClient(repository, "fake").read(
            ["observe"], "session.observe", {"podway.observation-result/v8"}
        )
    assert error.value.code == expected


def test_missing_leaf_beneath_symlinked_ancestor_is_unsafe(repository, pair, tmp_path):
    (repository / "linked").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(bundles.BundleError) as error:
        bundles.resolve_bundle(
            repository,
            ["linked/not-created"],
            pair[3],
            native_identity=pair[4],
        )
    assert error.value.code == "unsafe"
    assert not (tmp_path / "not-created").exists()
    assert (
        bundles.resolve_bundle(
            repository,
            ["safe/not-created"],
            pair[3],
            native_identity=pair[4],
        )["status"]
        == "missing"
    )


def test_unknown_rename_outcome_preserves_published_bytes(
    repository, pair, monkeypatch
):
    original = bundles._rename_exclusive

    def unknown(descriptor, source, destination):
        original(descriptor, source, destination)
        raise InterruptedError("simulated response loss after rename")

    monkeypatch.setattr(bundles, "_rename_exclusive", unknown)
    with pytest.raises(InterruptedError):
        publish_pair(repository, pair)
    result = bundles.resolve_bundle(
        repository,
        ["flows"],
        pair[3],
        native_identity=pair[4],
    )
    assert result["status"] == "resolved"
    assert (result["source"], result["group_source"]) == pair[:2]


def test_same_key_comment_variant_reuses_original_bytes_but_changed_mapping_stops(
    repository, pair
):
    result = publish_pair(repository, pair)
    base, group, original, key, _, _ = pair
    changed = group + b"\n# Different authoring bytes\n"
    mapping = copy.deepcopy(original)
    mapping["group"]["source_sha256"] = bundles.sha256(changed)

    def identity(base_path, group_path):
        assert base_path.read_bytes() == base
        assert group_path.read_bytes() in {group, changed}
        return key

    reused = bundles.publish_bundle(
        repository,
        ["flows", "other flows"],
        "other flows",
        base,
        mapping,
        group_source=changed,
        qualify=lambda raw, binding, *, group_source: None,
        native_identity=identity,
    )
    assert reused["path"] == result["path"] and reused["group_source"] == group
    mapping["origins"] = [
        {
            "id": "changed-origin",
            "version": "1",
            "sha256": "sha256:" + "d" * 64,
            "source": "optional-library",
        }
    ]
    with pytest.raises(bundles.BundleError) as error:
        bundles.publish_bundle(
            repository,
            ["flows"],
            "flows",
            base,
            mapping,
            group_source=changed,
            qualify=lambda raw, binding, *, group_source: None,
            native_identity=identity,
        )
    assert error.value.code == "ambiguous"


@pytest.mark.parametrize(
    "case",
    [
        "ready",
        "conflict",
        "customized",
        "with-basis",
        "corrupt",
        "ambiguous",
        "unassessed",
    ],
)
def test_selected_inspector_is_independent_of_aggregate_library_and_provider_health(
    repository, monkeypatch, case
):
    from test_adaptive_admission_v3_unit import package

    base, group, binding = package("aquarium-goal-v3")
    if case == "unassessed":
        group += b"\n# Changed pair source\n"
        binding["group"]["source_sha256"] = bundles.sha256(group)
    if case == "corrupt":
        (repository / ".local" / definitions.definition_id(binding)).mkdir(parents=True)
    if case == "ambiguous":
        monkeypatch.setattr(
            bundles,
            "resolve_bundle",
            lambda *args, **kwargs: {"status": "ambiguous", "aliases": ["one", "two"]},
        )
    paths = [
        repository / name for name in ("procedure.yaml", "group.yaml", "binding.json")
    ]
    for path, raw in zip(
        paths, (base, group, definitions.canonical_json(binding)), strict=True
    ):
        path.write_bytes(raw)
    base_key, group_key = definitions.pair_key(binding)
    tool = {
        "executable": "synthetic-oracle",
        "runtime_readiness": {"state": "ready"},
        "managed_procedures": [
            {
                "path": ".podway/procedures/aquarium-design-v3.yaml",
                "update_explanation": "missing",
            },
        ],
        "readiness_status": "degraded",
    }
    if case in {"customized", "with-basis"}:
        custom = repository / ".podway/procedures/aquarium-goal-default-v3.yaml"
        custom.parent.mkdir(parents=True)
        custom.write_bytes(group + b"\n# Local adopted Group\n")
    client = Mock(generation=3, repository=repository)
    client.preview_pair.return_value = {
        "base_key": base_key,
        "group_key": group_key,
        **{
            part: {
                "document": definitions.native_document(raw, schema),
                "source_sha256": bundles.sha256(raw),
                "preview": {},
            }
            for part, raw, schema in (
                ("base", base, definitions.BASE_V3),
                ("group", group, definitions.GROUP_V1),
            )
        },
    }
    client.health.return_value = (
        {
            "base": {**binding["base"], "digest": "sha256:" + "b" * 64},
            "lifecycle": "running",
            "cursor": {"session": "00000000-0000-4000-8000-000000000002"},
        }
        if case == "conflict"
        else None
    )
    probe = Mock(return_value=tool)
    monkeypatch.setattr(inspector, "inspect_podway", probe)
    monkeypatch.setattr(admission, "NativeClient", lambda *args: client)
    result = inspector.inspect_selected_podway(
        repository,
        30,
        source=paths[0],
        group=paths[1],
        binding_path=paths[2],
        roots=["."],
        entrypoint="epic-handler",
        route="herdr",
        customization_basis="Keep the adopted Group obligations."
        if case == "with-basis"
        else None,
    )
    probe.assert_called_once_with(repository, 30, executable=None, check_managed=False)
    observed = result["selected_procedure"]
    assert result["tools"]["podway"]["readiness_status"] == "degraded"
    if case in {"corrupt", "ambiguous", "unassessed"}:
        assert observed["status"] == (
            "assessment-required" if case == "unassessed" else case
        )
        return
    if case == "customized":
        assert observed["status"] == "not-established"
        assert observed["details"]["adopted_customizations"][0]["path"] == str(
            custom.relative_to(repository)
        )
        return
    assert observed["status"] == ("session-conflict" if case == "conflict" else "ready")
    assert observed["base_key"] == base_key
    assert observed["group_key"] == group_key
    assert observed["work_identity_reconciliation_required"] == (case == "conflict")
    assert bool(observed["adopted_customizations"]) == (case == "with-basis")


@pytest.mark.parametrize("missing", ["bundle", "group"])
def test_missing_adopted_bundle_has_no_legacy_resume_fallback(
    repository, monkeypatch, missing
):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, _, retained = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    path = Path(retained["path"])
    if missing == "bundle":
        shutil.rmtree(path)
    else:
        (path / "group.yaml").unlink()
    probe = Mock(
        side_effect=AssertionError("Incomplete retained sources reached Podway")
    )
    monkeypatch.setattr(inspector, "inspect_podway", probe)
    result = inspector.inspect_selected_podway(
        repository,
        30,
        roots=["definitions"],
        entrypoint="task-handler",
        route="herdr",
        resume=True,
        qualification=invocation,
    )
    assert result["selected_procedure"]["status"] == "missing"
    probe.assert_not_called()


def test_standalone_missing_dependencies_reports_interpreter_without_native_work(
    repository,
):
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-B",
            str(SHARED / "manage_adaptive_procedure.py"),
            "inspect",
            "--repository",
            str(repository),
            "--root",
            "flows",
            "--entrypoint",
            "task-handler",
            "--source",
            "not-created",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    value = json.loads(result.stdout)
    assert value["status"] == "missing-prerequisite" and value["dependency"] in {
        "yaml",
        "jsonschema",
    }
    assert value["interpreter"]
    assert not (repository / ".podway").exists()


@pytest.mark.parametrize(
    "entrypoint,route,expected",
    [
        ("new-project", "not-applicable", "incompatible"),
        ("task-handler", None, "route-unavailable"),
        ("task-handler", "not-required", "route-unavailable"),
        ("task-handler", "absent-route", "route-unavailable"),
        ("task-handler", "independent-review", "route-unavailable"),
    ],
)
def test_selected_entrypoint_and_route_are_verified_before_native(
    repository, pair, entrypoint, route, expected, monkeypatch
):
    base, group, binding, _, _, _ = pair
    paths = [repository / name for name in ("base.yaml", "group.yaml", "binding.json")]
    for path, raw in zip(
        paths, (base, group, definitions.canonical_json(binding)), strict=True
    ):
        path.write_bytes(raw)
    probe = Mock(side_effect=AssertionError("Invalid selection reached the runtime"))
    monkeypatch.setattr(inspector, "inspect_podway", probe)
    result = inspector.inspect_selected_podway(
        repository,
        30,
        source=paths[0],
        group=paths[1],
        binding_path=paths[2],
        roots=["."],
        entrypoint=entrypoint,
        route=route,
    )
    assert result["selected_procedure"]["status"] == expected
    probe.assert_not_called()


def test_same_family_customization_is_disclosed_without_unrelated_template_policy(
    repository,
):
    from test_adaptive_admission_v3_unit import package

    root = repository / ".podway/procedures"
    root.mkdir(parents=True)
    task, _, _ = package("aquarium-task-v3")
    design, _, _ = package("aquarium-design-v3")
    (root / "aquarium-task-v3.yaml").write_bytes(task + b"\n# Adopted Task copy\n")
    (root / "aquarium-design-v3.yaml").write_bytes(
        design + b"\n# Adopted Design copy\n"
    )
    [selected] = inspector.selected_podway_customizations(repository, "task")
    assert selected == {
        "path": ".podway/procedures/aquarium-task-v3.yaml",
        "update_explanation": "local_customization",
    }


def test_native_reads_bind_cwd_and_respect_authoring_request_contract(
    repository, monkeypatch
):
    run = Mock(
        return_value=subprocess.CompletedProcess(
            [],
            0,
            json.dumps(
                {
                    "schema": "podway.output/v4",
                    "command": "version",
                    "result": {"schema": "version"},
                }
            ).encode(),
            b"",
        )
    )
    monkeypatch.setattr(admission.subprocess, "run", run)
    client = admission.NativeClient(repository, "fake")
    client.read(["version", "--identity"], "version", None)
    assert run.call_args.kwargs["cwd"] == repository
    assert "--worktree" not in run.call_args.args[0]
    run.return_value.stdout = json.dumps(
        {"schema": "podway.output/v4", "command": "procedure.preview", "result": {}}
    ).encode()
    client.read(["procedure", "preview", "source.yaml"], "procedure.preview", None)
    assert "--worktree" not in run.call_args.args[0]
    run.return_value.stdout = json.dumps(
        {"schema": "podway.output/v4", "command": "session.observe", "result": {}}
    ).encode()
    client.read(["observe"], "session.observe", None)
    assert run.call_args.args[0][3:5] == ["--worktree", str(repository)]
    assert all(
        call.args[0][1:3] == ["--contract-generation", "2"]
        for call in run.call_args_list
    )


def test_known_contract_binds_every_managed_pair_and_preserves_historical_mapping(
    historical_single, tmp_path, monkeypatch
):
    for family in ("task", "goal", "validation", "design", "war-room"):
        relative = f"podway/procedures/aquarium-{family}"
        base = (admission.ASSETS / f"{relative}-v3.yaml").read_bytes()
        group = (admission.ASSETS / f"{relative}-default-v3.yaml").read_bytes()
        record, documents = admission.known_source(base, group_source=group)
        assert record["base"]["source_sha256"] == bundles.sha256(base)
        assert record["group"]["source_sha256"] == bundles.sha256(group)
        assert {doc["schema"] for doc in documents} == {
            definitions.BASE_V3,
            definitions.GROUP_V1,
        }
        with pytest.raises(bundles.BundleError, match="Both pair members"):
            admission.known_source(base)

    contract = json.loads(
        (admission.ASSETS / "adaptive/known-sources-v2.json").read_bytes()
    )
    assets = tmp_path / "assets"
    (assets / "adaptive").mkdir(parents=True)
    source, path, client, _binding = historical_single
    before = admission.reference_binding(source, client.preview(path))
    contract["sources"].append({"source_sha256": "sha256:" + "0" * 64})
    (assets / "adaptive/known-sources-v2.json").write_text(json.dumps(contract))
    monkeypatch.setattr(admission, "ASSETS", assets)
    assert admission.reference_binding(source, client.preview(path)) == before


def test_active_discovery_lists_registered_pairs_and_excludes_legacy_or_unpaired_files(
    repository, historical_single
):
    plan = {
        "discovery_roots": ["flows"],
        "family": "task",
        "entrypoint": "task-handler",
    }
    source, _path, _client, binding = historical_single
    retained = repository / "flows/.local" / definitions.definition_id(binding)
    retained.mkdir(parents=True)
    (retained / "procedure.yaml").write_bytes(source)
    (retained / "binding.json").write_bytes(definitions.canonical_json(binding))
    (repository / "flows" / "unregistered-group-v3.yaml").write_text(
        "schema: podway.execution-group/v1"
    )
    entries, diagnostics = preparation.discover_pairs(repository, plan)
    assert {entry["installed"] for entry in entries} == {
        "podway/procedures/aquarium-task-v3.yaml",
        "adaptive/reusable/task-goal-control-v3.yaml",
    }
    assert all(entry["group"]["id"] == "aquarium-task-default-v3" for entry in entries)
    assert diagnostics == []
    assert (retained / "procedure.yaml").read_bytes() == source


@pytest.mark.parametrize(
    "family,version,entrypoint",
    [
        ("task", "32", "task-handler"),
        ("goal", "35", "epic-handler"),
        ("validation", "34", "epic-validator"),
    ],
)
def test_subagent_route_preserves_prior_sources_without_reinterpreting_them(
    family,
    version,
    entrypoint,
):
    from test_adaptive_admission_v3_unit import package

    base, group, current = package(f"aquarium-{family}-v3")
    admission.check_pair_interface(
        definitions.native_document(base, definitions.BASE_V3),
        definitions.native_document(group, definitions.GROUP_V1),
    )
    prior = (ROOT / f"tests/fixtures/aquarium-{family}-v{version}.yaml").read_bytes()
    assert entrypoint in current["entrypoints"]
    assert admission.selected_pair_review(current, entrypoint, "subagent-review") == {
        "route": "subagent-review",
        "binding_check": "aquarium.shared.review-route-binding/v3",
    }
    binding = admission.reference_mapping(prior)
    assert admission.known_source(prior, generation=2)[0]["version"] == version
    for adaptive in (False, True):
        for route in ("independent-review", "subagent-review"):
            qualification = (
                {"assignment": {"authority": {"review": {"route": route}}}}
                if adaptive
                else None
            )
            with pytest.raises(bundles.BundleError) as error:
                admission.selection_contract(
                    prior, binding, entrypoint, route, qualification
                )
            assert error.value.code == "route-unavailable"
        qualification = (
            {"assignment": {"authority": {"review": {"route": "herdr"}}}}
            if adaptive
            else None
        )
        admission.selection_contract(prior, binding, entrypoint, "herdr", qualification)


@pytest.mark.parametrize(
    "logical,signature",
    [
        ("review-route", "aquarium.goal.review-routing/v2"),
        ("effective-review-route", "aquarium.task.review-routing/v2"),
    ],
)
@pytest.mark.parametrize("aliases", ["default", "current", "history"])
def test_adaptive_route_checks_actual_choices_without_reinterpreting_history(
    logical, signature, aliases
):
    alias = logical if aliases == "default" else "selected-provider"
    prior = logical if aliases == "history" else "prior-review-route"
    document = {
        "node_definitions": {
            "review": {
                "items": [
                    {"id": alias, "type": "choice", "choices": ["independent-review"]},
                    {
                        "id": prior,
                        "type": "choice",
                        "choices": ["independent-review"],
                    },
                ]
            }
        },
        "graph": {"nodes": [{"id": "custom-review", "use": "review"}]},
    }
    binding = {
        "family": "task",
        "entrypoints": ["task-handler"],
        "nodes": {
            "custom-review": {
                "capabilities": [
                    {
                        "signature": signature,
                        "fields": {}
                        if aliases == "default"
                        else {logical: alias, "prior-review-route": prior},
                    }
                ]
            },
        },
    }
    qualification = {
        "assignment": {"authority": {"review": {"route": "subagent-review"}}}
    }

    def select():
        admission.selection_contract(
            yaml.safe_dump(document).encode(),
            binding,
            "task-handler",
            "subagent-review",
            qualification,
        )

    with pytest.raises(bundles.BundleError) as error:
        select()
    assert error.value.code == "route-unavailable"
    document["node_definitions"]["review"]["items"][0]["choices"] = ["subagent-review"]
    select()


@pytest.mark.parametrize("name", ["review-route", "effective-review-route", "example"])
@pytest.mark.parametrize("signature", [None, "aquarium.task.approval/v2"])
def test_adaptive_route_ignores_bookkeeping_names_and_unrelated_capability_aliases(
    name, signature
):
    document = {
        "node_definitions": {
            "example": {
                "items": [
                    {
                        "id": name,
                        "type": "choice",
                        "choices": ["example-a", "example-b"],
                    }
                ]
            }
        },
        "graph": {"nodes": [{"id": "example", "use": "example"}]},
    }
    binding = {
        "family": "task",
        "entrypoints": ["task-handler"],
        "nodes": {
            "example": {
                "capabilities": []
                if signature is None
                else [{"signature": signature, "fields": {"review-route": name}}]
            }
        },
    }
    admission.selection_contract(
        yaml.safe_dump(document).encode(),
        binding,
        "task-handler",
        "subagent-review",
        {"assignment": {"authority": {"review": {"route": "subagent-review"}}}},
    )


def test_renamed_operations_keep_established_effects_and_prior_contracts():
    registry = json.loads(
        (admission.ASSETS / "adaptive/operation-contracts-v1.json").read_bytes()
    )
    for family, version in (("task", 32), ("goal", 35), ("validation", 34)):
        before = yaml.safe_load(
            (ROOT / f"tests/fixtures/aquarium-{family}-v{version}.yaml").read_bytes()
        )
        successor = {"task": 33, "goal": 36, "validation": 35}[family]
        after = yaml.safe_load(
            (ROOT / f"tests/fixtures/aquarium-{family}-v{successor}.yaml").read_bytes()
        )
        changed = []
        for name, definition in before["node_definitions"].items():
            old = bundles.sha256(definitions.canonical_json(definition))
            new = bundles.sha256(
                definitions.canonical_json(after["node_definitions"][name])
            )
            if old == new or old not in registry:
                continue
            assert registry[new]["basis"]["native_version"] == after["version"]
            for field in ("native_id", "definition"):
                assert registry[new]["basis"][field] == registry[old]["basis"][field]
            assert {k: v for k, v in registry[new].items() if k != "basis"} == {
                k: v for k, v in registry[old].items() if k != "basis"
            }
            changed.append(name)
        assert changed


def test_forged_group_tuple_refuses_selected_id_and_preserves_unrelated_pair(
    repository, pair
):
    base, group, binding, key, identity, _ = pair
    valid = publish_pair(repository, pair)
    forged = copy.deepcopy(binding)
    forged["group"]["digest"] = "sha256:" + "d" * 64
    path = repository / "other flows/.local" / definitions.definition_id(forged)
    path.mkdir(parents=True)
    (path.parent / ".gitignore").write_text("*\n")
    original = {
        "procedure.yaml": base,
        "group.yaml": group,
        "binding.json": definitions.canonical_json(forged),
    }
    for name, raw in original.items():
        (path / name).write_bytes(raw)
    forged_key = definitions.pair_key(forged)
    selected = bundles.resolve_bundle(
        repository,
        ["flows", "other flows"],
        forged_key,
        native_identity=identity,
        bundle_id=path.name,
    )
    assert selected["status"] == "corrupt"
    assert any(
        item["path"] == str(path) and item["key_established"]
        for item in selected["diagnostics"]
    )
    unrelated = bundles.resolve_bundle(
        repository,
        ["flows", "other flows"],
        key,
        native_identity=identity,
        bundle_id=valid["bundle_id"],
    )
    assert unrelated["status"] == "resolved" and unrelated["path"] == valid["path"]
    assert {member.name: member.read_bytes() for member in path.iterdir()} == original


def test_publication_requires_native_proof_before_writes(repository, pair):
    base, group, binding, _, _, _ = pair
    qualify = Mock()
    with pytest.raises(bundles.BundleError) as error:
        bundles.publish_bundle(
            repository,
            ["flows"],
            "flows",
            base,
            binding,
            group_source=group,
            qualify=qualify,
        )
    assert error.value.code == "not-established"
    qualify.assert_not_called()
    assert not (repository / "flows").exists()
    assert not (repository / ".git/aquarium-adapt.lock").exists()


def test_staged_native_mismatch_preserves_no_final_bundle(repository, pair):
    base, group, binding, _, identity, _ = pair
    mapping = copy.deepcopy(binding)
    mapping["group"]["digest"] = "sha256:" + "d" * 64
    seen = []

    def actual_identity(base_path, group_path):
        seen.append(group_path)
        return identity(base_path, group_path)

    with pytest.raises(bundles.BundleError) as error:
        bundles.publish_bundle(
            repository,
            ["flows"],
            "flows",
            base,
            mapping,
            group_source=group,
            qualify=lambda raw, actual, *, group_source: None,
            native_identity=actual_identity,
        )
    assert error.value.code == "corrupt"
    assert any(path.parent.name.startswith(".prepare-") for path in seen)
    assert sorted(path.name for path in (repository / "flows/.local").iterdir()) == [
        ".gitignore"
    ]
    assert not (
        repository / "flows/.local" / definitions.definition_id(mapping)
    ).exists()


def bounded_storage_read(repository, *, path=None, key=None, bundle_id=None):
    script = """
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import yaml
import adaptive_bundles as bundles
from adaptive_definitions import canonical_json
request=json.loads(sys.argv[2])
repository=Path(request['repository'])
def identity(*paths):
    values = [yaml.safe_load(bundles.read_regular(repository, path)) for path in paths]
    return tuple((value['id'], value['version'], bundles.sha256(canonical_json(value))) for value in values)
try:
    if request['path'] is not None:
        result={'sha256':bundles.sha256(bundles.read_regular(repository,Path(request['path'])))}
    else:
        result=bundles.resolve_bundle(repository,['flows'],request['key'],native_identity=identity,bundle_id=request['bundle_id'])
        result.pop('source',None)
        result.pop('group_source',None)
except bundles.BundleError as error:
    result={'status':error.code}
print(json.dumps(result))
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            str(SHARED),
            json.dumps(
                {
                    "repository": str(repository),
                    "path": str(path) if path is not None else None,
                    "key": key,
                    "bundle_id": bundle_id,
                }
            ),
        ],
        capture_output=True,
        check=True,
        timeout=10,
        cwd=repository,
    )
    return json.loads(result.stdout)


def test_regular_source_read_still_returns_exact_bytes(repository, pair):
    base = repository / "base.yaml"
    base.write_bytes(pair[0])
    result = bounded_storage_read(repository, path=base)
    assert result["sha256"] == bundles.sha256(pair[0])


def test_selected_source_fifo_is_rejected_without_writer(repository):
    base = repository / "base.yaml"
    os.mkfifo(base)
    assert bounded_storage_read(repository, path=base)["status"] == "unsafe"
    assert base.exists()


@pytest.mark.parametrize("filename", ["procedure.yaml", "group.yaml", "binding.json"])
def test_selected_bundle_fifo_is_rejected_without_writer(repository, pair, filename):
    published = publish_pair(repository, pair)
    path = Path(published["path"]) / filename
    path.unlink()
    os.mkfifo(path)
    result = bounded_storage_read(
        repository, key=pair[3], bundle_id=published["bundle_id"]
    )
    assert result["status"] == "unsafe"
    assert path.exists()


@pytest.mark.parametrize("filename", ["procedure.yaml", "group.yaml", "binding.json"])
def test_unrelated_historical_fifo_does_not_block_valid_selected_bundle(
    repository, pair, filename
):
    published = publish_pair(repository, pair)
    historical = repository / "flows/.local" / ("f" * 64)
    historical.mkdir()
    if filename == "procedure.yaml":
        (historical / "binding.json").write_text("unassociated historical binding")
    os.mkfifo(historical / filename)
    result = bounded_storage_read(
        repository, key=pair[3], bundle_id=published["bundle_id"]
    )
    assert result["status"] == "resolved" and result["path"] == published["path"]
    assert any(
        item["path"] == str(historical) and item["key_established"] is False
        for item in result["diagnostics"]
    )
    assert (historical / filename).exists()


@pytest.mark.parametrize(
    "missing", ["procedure.yaml", "group.yaml", "binding.json", "all"]
)
@pytest.mark.parametrize("write_root", ["flows", "other flows"])
def test_associated_loss_stops_selection_and_retention_before_writes(
    repository, pair, missing, write_root
):
    result = publish_pair(repository, pair)
    path = Path(result["path"])
    names = ("procedure.yaml", "group.yaml", "binding.json")
    for name in names if missing == "all" else (missing,):
        (path / name).unlink()
    before = {
        member.relative_to(repository): member.read_bytes()
        for member in repository.rglob("*")
        if member.is_file()
    }
    selected = bundles.resolve_bundle(
        repository,
        ["flows", "other flows"],
        pair[3],
        native_identity=pair[4],
        bundle_id=result["bundle_id"],
    )
    assert selected["status"] == "corrupt"
    with pytest.raises(bundles.BundleError) as error:
        publish_pair(repository, pair, root=write_root)
    assert error.value.code == "corrupt"
    assert before == {
        member.relative_to(repository): member.read_bytes()
        for member in repository.rglob("*")
        if member.is_file()
    }
    assert not (repository / "other flows").exists()


@pytest.mark.parametrize("write_root", ["flows", "other flows"])
def test_empty_candidate_directory_stops_before_policy_or_lock_writes(
    repository, pair, write_root
):
    selected = repository / "flows/.local" / definitions.definition_id(pair[2])
    selected.mkdir(parents=True)
    result = bundles.resolve_bundle(
        repository,
        ["flows", "other flows"],
        pair[3],
        native_identity=pair[4],
        bundle_id=selected.name,
    )
    assert result["status"] == "corrupt"
    with pytest.raises(bundles.BundleError) as error:
        publish_pair(repository, pair, root=write_root)
    assert error.value.code == "corrupt"
    assert list(selected.iterdir()) == []
    assert not (selected.parent / ".gitignore").exists()
    assert not (repository / ".git/aquarium-adapt.lock").exists()
    assert not (repository / "other flows").exists()


def test_unrelated_empty_historical_directory_remains_diagnostic(repository, pair):
    historical = repository / "flows/.local" / ("f" * 64)
    historical.mkdir(parents=True)
    selected = bundles.resolve_bundle(
        repository,
        ["flows"],
        pair[3],
        native_identity=pair[4],
        bundle_id=definitions.definition_id(pair[2]),
    )
    assert selected["status"] == "missing"
    assert selected["diagnostics"][0]["key_established"] is False
    assert publish_pair(repository, pair)["status"] == "resolved"
    assert historical.is_dir() and list(historical.iterdir()) == []


@pytest.mark.parametrize("root", ["-custom flows 한글", ":(bad)", "square[1]"])
def test_safe_custom_root_names_preserve_literal_git_paths(repository, pair, root):
    base, group, binding, key, identity, qualify = pair
    result = bundles.publish_bundle(
        repository,
        [root],
        root,
        base,
        binding,
        group_source=group,
        native_identity=identity,
        qualify=qualify,
    )
    assert result["status"] == "resolved"
    assert Path(result["path"]).is_relative_to(repository / root)
    assert (
        bundles.resolve_bundle(repository, [root], key, native_identity=identity)[
            "status"
        ]
        == "resolved"
    )


def native_identity_payload():
    return {
        "schema": "podway.version-result/v2",
        "product": "podway",
        "version": "v0.2.20",
        "target": "aarch64-apple-darwin",
        "build_identity": "sha256:" + "a" * 64,
        "source_commit": "b" * 40,
        "contract_manifest_schema": "podway.contract-manifest/v2",
        "contract_manifest_digest": "sha256:" + "c" * 64,
    }


@pytest.mark.parametrize(
    "version",
    ["v0.2.14", "v0.2.17", "v0.2.18", "v0.2.19", "v0.2.20-rc.1", "v0.3.0", "v1.0.0"],
)
def test_generation2_client_refuses_unsupported_writer(
    repository, monkeypatch, version
):
    identity = {**native_identity_payload(), "version": version}
    run = Mock(
        return_value=subprocess.CompletedProcess(
            [],
            0,
            json.dumps(
                {
                    "schema": "podway.output/v4",
                    "command": "version",
                    "result": identity,
                }
            ).encode(),
            b"",
        )
    )
    monkeypatch.setattr(admission.subprocess, "run", run)
    with pytest.raises(bundles.BundleError) as error:
        admission.NativeClient(repository, "synthetic").health()
    assert error.value.code == "unsupported-runtime"
    assert run.call_count == 1


def test_generation2_native_error_preserves_writer_and_citation_details(
    repository, monkeypatch
):
    details = {
        "schema": "podway.workspace-contract-mismatch-details/v2",
        "actual_product_version": "v0.2.14",
        "actual_contract_manifest_digest": "sha256:" + "a" * 64,
    }
    run = Mock(
        return_value=subprocess.CompletedProcess(
            [],
            5,
            json.dumps(
                {
                    "schema": "podway.error/v2",
                    "code": "WORKSPACE_CONTRACT_MISMATCH",
                    "details": details,
                }
            ).encode(),
            b"",
        )
    )
    monkeypatch.setattr(admission.subprocess, "run", run)
    with pytest.raises(bundles.BundleError) as error:
        admission.NativeClient(repository, "synthetic").read(
            ["observe"], "session.observe", {"podway.observation-result/v8"}
        )
    assert error.value.details["native_details"] == details
    assert run.call_count == 1


@pytest.fixture
def runtime_probes(repository, monkeypatch):
    (repository / ".podway").mkdir()
    (repository / ".podway/config.yaml").write_text("fixture configuration")
    scenario = {
        "procedure": None,
        "observation": None,
        "doctor_error": None,
        "doctor_timeout": False,
    }
    monkeypatch.setattr(inspector.shutil, "which", lambda name: "/synthetic/podway")
    monkeypatch.setattr(inspector.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(inspector.platform, "machine", lambda: "arm64")

    def probe(arguments, *args, **kwargs):
        assert arguments[1:3] == ["--contract-generation", "2"]
        request = arguments[3:]
        if request[:1] == ["--worktree"]:
            assert request[1] == str(repository)
            request = request[2:]
        result = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "stdout": "",
            "stderr": "",
        }
        if request == ["version", "--json"]:
            result["result"] = {"name": "podway", "version": "v0.2.20"}
            return result
        if request == ["--json", "version", "--identity"]:
            command = "version"
            value = native_identity_payload()
        elif request == ["--json", "doctor"]:
            command = "workspace.doctor"
            value = {"healthy": True}
            if scenario["doctor_timeout"]:
                return {**result, "ok": False, "exit_code": None, "timed_out": True}
            if scenario["doctor_error"]:
                return {
                    **result,
                    "ok": False,
                    "exit_code": 5,
                    "result": {
                        "schema": "podway.error/v2",
                        "command": command,
                        "code": scenario["doctor_error"],
                    },
                }
        elif request == ["--json", "status"]:
            assert arguments[1:] == [
                "--contract-generation",
                "2",
                "--worktree",
                str(repository),
                "--json",
                "status",
            ]
            command = "session.status"
            if scenario["procedure"] is None and scenario["observation"] is None:
                return {
                    **result,
                    "ok": False,
                    "exit_code": 1,
                    "result": {
                        "schema": "podway.error/v2",
                        "command": command,
                        "code": "SESSION_NOT_FOUND",
                    },
                }
            value = scenario["observation"] or {
                "schema": "podway.observation-result/v7",
                "workspace": "00000000-0000-4000-8000-000000000003",
                "base": scenario["procedure"],
                "lifecycle": "prepared",
                "cursor": {
                    "session": "00000000-0000-4000-8000-000000000001",
                    "session_revision": 0,
                    "goal_revision": None,
                    "attempt": None,
                    "selected_group": None,
                },
            }
        else:
            pytest.fail(f"Unexpected native probe: {request}")
        result["result"] = {
            "schema": "podway.output/v4",
            "command": command,
            "result": value,
        }
        return result

    monkeypatch.setattr(inspector, "json_probe", probe)
    return scenario


@pytest.mark.parametrize(
    "identity,version",
    [("aquarium-adapt-task-probe", "1"), ("foreign-procedure", "release.1")],
)
def test_actual_inspector_runtime_accepts_native_identity_without_managed_allowlist(
    repository, runtime_probes, identity, version
):
    procedure = {"id": identity, "version": version, "digest": "sha256:" + "a" * 64}
    runtime_probes["procedure"] = procedure
    result = inspector.inspect_podway(repository, 30)
    assert result["runtime_readiness"] == {
        "state": "ready",
        "session_procedure": procedure,
        "session_lifecycle": "prepared",
        "session_contract_supported": True,
    }
    assert result["readiness_status"] != "ready"


@pytest.mark.parametrize(
    "failure", ["WORKSPACE_CONTRACT_MISMATCH", "WORKSPACE_BUSY", "timeout"]
)
def test_actual_selected_runtime_failure_keeps_native_probe_details(
    repository, pair, runtime_probes, failure
):
    base, group, binding, _, _, _ = pair
    root = repository / "flows"
    root.mkdir()
    paths = [root / name for name in ("base.yaml", "group.yaml", "binding.json")]
    for path, raw in zip(
        paths, (base, group, definitions.canonical_json(binding)), strict=True
    ):
        path.write_bytes(raw)
    runtime_probes["doctor_error"] = None if failure == "timeout" else failure
    runtime_probes["doctor_timeout"] = failure == "timeout"
    result = inspector.inspect_selected_podway(
        repository,
        30,
        source=paths[0],
        group=paths[1],
        binding_path=paths[2],
        roots=["flows"],
        entrypoint="task-handler",
        route="herdr",
    )
    selected = result["selected_procedure"]
    assert selected["status"] == "runtime-unavailable"
    assert selected["details"]["runtime_readiness"]["state"] == "degraded"
    doctor = selected["details"]["probes"]["doctor"]
    assert (
        doctor["timed_out"] if failure == "timeout" else doctor["error_code"] == failure
    )


def test_actual_no_session_resume_returns_missing_session(
    repository, runtime_probes, monkeypatch
):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, invocation, _, _ = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    monkeypatch.setattr(client, "health", lambda: None)
    monkeypatch.setattr(admission, "NativeClient", lambda *_args: client)
    result = inspector.inspect_selected_podway(
        repository,
        30,
        roots=["definitions"],
        entrypoint="task-handler",
        route="herdr",
        resume=True,
        qualification=invocation,
    )
    assert result["selected_procedure"]["status"] == "missing-session"
    assert (
        result["tools"]["podway"]["runtime_readiness"]["session_contract_supported"]
        is True
    )


def test_unflagged_gen2_status_allows_resume_of_the_observed_selected_pair(
    repository, runtime_probes, monkeypatch
):
    from test_adaptive_recovery_matrix_unit import observe_placement, retained_pair_case

    client, invocation, observation, retained = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    observe_placement(observation, retained, "group", "implement")
    runtime_probes["observation"] = {
        key: value for key, value in observation.items() if key != "mutation_templates"
    } | {"schema": "podway.observation-result/v7"}
    monkeypatch.setattr(admission, "NativeClient", lambda *_: client)
    result = inspector.inspect_selected_podway(
        repository,
        30,
        roots=["definitions"],
        entrypoint="task-handler",
        resume=True,
        qualification=invocation,
    )
    tool = result["tools"]["podway"]
    assert (
        tool["probes"]["session_status"]["result_schema"]
        == "podway.observation-result/v7"
    )
    assert tool["runtime_readiness"]["state"] == "ready"
    selected = result["selected_procedure"]
    assert selected["status"] == "ready" and selected["retention_status"] == "resolved"
    assert selected["binding"] == retained["binding"]
    assert selected["session"]["cursor"] == observation["cursor"]


@pytest.mark.parametrize("installed", [False, True])
def test_selected_inspection_refuses_legacy_plan_before_registered_pair_lookup(
    repository, monkeypatch, installed
):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    _, invocation, _, retained = retained_pair_case(
        repository, "goal", "epic-squad-goal", "epic-squad"
    )
    invocation["assignment"]["target"]["procedure_plan"]["generation"] = 2
    path = Path(retained["path"])
    selection = (
        {"package_locator": "adaptive/reusable/epic-squad-goal-v3.yaml"}
        if installed
        else {
            "source": path / "procedure.yaml",
            "group": path / "group.yaml",
            "binding_path": path / "binding.json",
        }
    )
    probe = Mock(side_effect=AssertionError("Legacy plan reached native inspection"))
    lookup = Mock(side_effect=AssertionError("Legacy plan reached registered lookup"))
    monkeypatch.setattr(inspector, "inspect_podway", probe)
    monkeypatch.setattr(
        admission, "installed_package" if installed else "check_selected_pair", lookup
    )
    result = inspector.inspect_selected_podway(
        repository,
        30,
        roots=["definitions"],
        entrypoint="epic-squad",
        qualification=invocation,
        **selection,
    )
    assert result["selected_procedure"]["status"] == "invalid-arguments"
    assert "generation" in result["selected_procedure"]["message"]
    probe.assert_not_called()
    lookup.assert_not_called()


def test_unavailable_and_not_checked_runtime_fields_are_explicit(
    repository, runtime_probes, monkeypatch
):
    monkeypatch.setattr(inspector.shutil, "which", lambda name: None)
    unavailable = inspector.inspect_podway(repository, 30)["runtime_readiness"]
    assert (
        unavailable["state"] == "unavailable"
        and unavailable["session_contract_supported"] is None
    )
    monkeypatch.setattr(inspector.shutil, "which", lambda name: "/synthetic/podway")
    (repository / ".podway/config.yaml").unlink()
    unchecked = inspector.inspect_podway(repository, 30)["runtime_readiness"]
    assert (
        unchecked["state"] == "degraded"
        and unchecked["session_contract_supported"] is None
    )


def test_real_native_client_health_machine_envelopes(
    repository, runtime_probes, monkeypatch
):
    from test_adaptive_admission_v3_unit import observation

    responses = [
        {
            "schema": "podway.output/v4",
            "command": "version",
            "result": native_identity_payload(),
        },
        {
            "schema": "podway.output/v4",
            "command": "workspace.doctor",
            "result": {"healthy": True},
        },
        {
            "schema": "podway.output/v4",
            "command": "session.observe",
            "result": observation()
            | {
                "base": {
                    "id": "foreign",
                    "version": "release.1",
                    "digest": "sha256:" + "a" * 64,
                }
            },
        },
    ]
    monkeypatch.setattr(
        admission.subprocess,
        "run",
        Mock(
            side_effect=[
                subprocess.CompletedProcess([], 0, json.dumps(value).encode(), b"")
                for value in responses
            ]
        ),
    )
    result = admission.NativeClient(repository, "synthetic").health()
    assert result["base"]["version"] == "release.1"


def test_native_preview_escapes_safe_dash_leading_paths(repository, pair, monkeypatch):
    from test_adaptive_admission_v3_unit import author_response

    location = "-root/-known.yaml"
    path = repository / location
    path.parent.mkdir()
    path.write_bytes(pair[0])
    document = definitions.native_document(pair[0], definitions.BASE_V3)
    payloads = [
        {
            "schema": "podway.output/v4",
            "command": f"procedure.{verb}",
            "result": author_response(verb, location, document),
        }
        for verb in ("check", "preview", "show")
    ]
    run = Mock(
        side_effect=[
            subprocess.CompletedProcess([], 0, json.dumps(row).encode(), b"")
            for row in payloads
        ]
    )
    monkeypatch.setattr(admission.subprocess, "run", run)
    answer = admission.NativeClient(repository, "synthetic").preview_member(path)
    assert answer["document"] == document
    assert run.call_count == 3
    assert all(call.args[0][-2:] == ["--", location] for call in run.call_args_list)


@pytest.fixture
def launcher(monkeypatch):
    from types import SimpleNamespace

    spec = importlib.util.spec_from_file_location(
        "adaptive_launcher", SHARED / "manage_adaptive_procedure.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(
        module,
        "importlib",
        SimpleNamespace(
            util=SimpleNamespace(
                spec_from_file_location=lambda *args: SimpleNamespace(
                    loader=SimpleNamespace(exec_module=lambda value: None)
                ),
                module_from_spec=lambda spec: inspector,
            )
        ),
    )
    return module


@pytest.fixture
def launcher_pair(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    base, group, binding = admission.read_pair_package(
        admission.installed_package("podway/procedures/aquarium-task-v3.yaml")
    )
    root = repository / "flows"
    root.mkdir()
    paths = [root / name for name in ("procedure.yaml", "group.yaml", "binding.json")]
    for path, raw in zip(
        paths, (base, group, definitions.canonical_json(binding)), strict=True
    ):
        path.write_bytes(raw)
    client = PairOracle(repository)
    client.health = Mock(
        side_effect=AssertionError("Source authoring cannot inspect a live session")
    )
    value = pair_assignment(repository, reuse=True)
    value["target"]["procedure_plan"]["discovery_roots"] = ["flows"]
    value["authority"]["preparation"].update(roots=["flows"], write_root="flows")
    value["work"]["repository"] = str(repository)
    value["authority"]["review"]["route"] = value["target"]["procedure_plan"]["review"][
        "route"
    ] = "herdr"
    return paths, client, value, binding


def launch(launcher, repository, selected, monkeypatch, action="inspect"):
    paths, client, value, _ = selected
    arguments = [
        "manage_adaptive_procedure",
        action,
        "--repository",
        str(repository),
        "--root",
        "flows",
        "--entrypoint",
        "task-handler",
        "--review-route",
        "herdr",
        "--source",
        str(paths[0]),
        "--group",
        str(paths[1]),
        "--binding",
        str(paths[2]),
        "--podway",
        "/synthetic/podway",
    ]
    if action == "retain":
        invocation = repository / "invocation.json"
        invocation.write_text(json.dumps({"assignment": value}))
        arguments.extend(["--write-root", "flows", "--qualification", str(invocation)])
    monkeypatch.setattr(sys, "argv", arguments)
    monkeypatch.setattr(admission, "NativeClient", lambda *args, **kwargs: client)
    return launcher.main()


@pytest.mark.parametrize(
    "case", ["retired-package", "wrong-owner", "wrong-prepared-id"]
)
def test_manage_refuses_local_conflicts_before_any_subprocess(
    repository, launcher, launcher_pair, monkeypatch, capsys, case
):
    paths, _, value, binding = launcher_pair
    args = [
        "manage_adaptive_procedure",
        "inspect" if case != "wrong-prepared-id" else "retain",
        "--repository",
        str(repository),
        "--root",
        "flows",
        "--podway",
        "/fixture/podway",
    ]
    if case != "wrong-prepared-id":
        args.extend(
            [
                "--entrypoint",
                "epic-handler",
                "--graph",
                "--installed-package",
                "adaptive/reusable/epic-handler-goal.yaml"
                if case == "retired-package"
                else "adaptive/reusable/epic-squad-goal-v3.yaml",
            ]
        )
    else:
        value["target"]["prepared_definition"] = {
            "generation": 3,
            "bundle_id": "f" * 64,
            "base": binding["base"],
            "group": binding["group"],
        }
        invocation = repository / "wrong-prepared.json"
        invocation.write_text(json.dumps({"assignment": value}))
        args.extend(
            [
                "--entrypoint",
                "task-handler",
                "--write-root",
                "flows",
                "--qualification",
                str(invocation),
            ]
        )
        for flag, path in zip(("--source", "--group", "--binding"), paths, strict=True):
            args.extend([flag, str(path)])
    monkeypatch.setattr(sys, "argv", args)
    call = Mock(side_effect=AssertionError("Local rejection attempted a subprocess"))
    monkeypatch.setattr(subprocess, "Popen", call)
    assert launcher.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "incompatible"
    call.assert_not_called()
    assert not (repository / "flows/.local").exists()


@pytest.mark.parametrize("generation", [1, 2, "3", None])
def test_direct_retention_refuses_declared_legacy_generation(
    repository, launcher_pair, monkeypatch, generation
):
    from adaptive_entrypoint import EntryPointError
    from adaptive_execution import scoped_retain

    paths, client, value, _ = launcher_pair
    value["target"].pop("prepared_definition", None)
    value["target"]["procedure_plan"]["generation"] = generation
    call = Mock(side_effect=AssertionError("Local rejection attempted a subprocess"))
    monkeypatch.setattr(subprocess, "Popen", call)
    with pytest.raises(EntryPointError, match="generation"):
        scoped_retain(
            repository,
            ["flows"],
            "task-handler",
            client,
            {"assignment": value},
            source=paths[0],
            group=paths[1],
            binding=paths[2],
            write_root="flows",
        )
    call.assert_not_called()
    client.health.assert_not_called()
    assert not (repository / "flows/.local").exists()


@pytest.mark.parametrize("action", ["inspect", "retain"])
def test_launcher_success_paths_leave_session_untouched_and_expose_pair(
    repository, launcher_pair, launcher, monkeypatch, capsys, action
):
    _, client, _, binding = launcher_pair
    historical = repository / "flows/.local" / ("f" * 64)
    historical.mkdir(parents=True)
    assert launch(launcher, repository, launcher_pair, monkeypatch, action) == 0
    answer = json.loads(capsys.readouterr().out)
    assert answer["status"] == ("retained" if action == "retain" else "qualified-graph")
    assert answer["bundle_id"] == definitions.definition_id(binding)
    client.health.assert_not_called()
    if action == "inspect":
        assert answer["activation"] == "not-performed"
        assert not (historical.parent / answer["bundle_id"]).exists()
    else:
        resolved = bundles.resolve_bundle(
            repository,
            ["flows"],
            definitions.pair_key(binding),
            native_identity=client.pair_identity,
            bundle_id=answer["bundle_id"],
        )
        assert resolved["path"] == answer["path"]
        assert any(
            row["path"] == str(historical) and not row["key_established"]
            for row in resolved["diagnostics"]
        )


@pytest.mark.parametrize(
    "failure", ["WORKSPACE_CONTRACT_MISMATCH", "timeout", "conflict"]
)
def test_launcher_resume_preserves_runtime_failures_and_conflicting_session(
    repository, launcher, monkeypatch, capsys, failure
):
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    client, value, state, _ = retained_pair_case(
        repository, "task", "task", "task-handler"
    )
    expected = "stale-observation" if failure == "conflict" else "runtime-unavailable"
    if failure != "conflict":
        client.health = Mock(
            side_effect=bundles.BundleError(
                expected, "Native health failed", {"cause": failure}
            )
        )
    request = repository / "invocation.json"
    request.write_text(json.dumps(value))
    session = str(uuid.uuid4()) if failure == "conflict" else state["cursor"]["session"]

    class FixtureClient(runtime_contract.NativeClient):
        def __new__(cls, *args, **kwargs):
            return client

    monkeypatch.setattr(admission, "NativeClient", FixtureClient)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure",
            "resume",
            "--repository",
            str(repository),
            "--root",
            "definitions",
            "--entrypoint",
            "task-handler",
            "--qualification",
            str(request),
            "--session",
            session,
            "--podway",
            "/synthetic/podway",
        ],
    )
    assert launcher.main() == 2
    captured = capsys.readouterr()
    assert captured.err == ""
    answer = json.loads(captured.out)
    assert answer["status"] == expected
    if failure != "conflict":
        assert answer["details"]["cause"] == failure
    assert not (repository / ".podway").exists()


def test_static_launcher_does_not_depend_on_worktree_status_probe(
    repository, launcher_pair, launcher, monkeypatch, capsys
):
    original = inspector.run_command

    def command(arguments, *args, **kwargs):
        assert arguments[:3] != ["git", "--no-optional-locks", "status"]
        return original(arguments, *args, **kwargs)

    monkeypatch.setattr(inspector, "run_command", command)
    assert launch(launcher, repository, launcher_pair, monkeypatch) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out)["status"] == "qualified-graph"


@pytest.mark.parametrize("missing", [False, True])
def test_launcher_invalid_repository_is_json_before_native_work(tmp_path, missing):
    repository = tmp_path / "not-git"
    if not missing:
        repository.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            str(SHARED / "manage_adaptive_procedure.py"),
            "inspect",
            "--repository",
            str(repository),
            "--root",
            "flows",
            "--source",
            "source.yaml",
            "--entrypoint",
            "task-handler",
            "--review-route",
            "herdr",
            "--podway",
            "uninvoked-podway",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 2 and result.stderr == ""
    assert json.loads(result.stdout)["status"] == "invalid-arguments"
    with pytest.raises(inspector.InspectionError) as error:
        inspector.resolve_repository(str(repository), 5)
    assert error.value.code == (
        "invalid_repository_path" if missing else "not_a_git_repository"
    )


def test_empty_equivalent_alias_has_established_selected_damage(repository, pair):
    result = publish_pair(repository, pair)
    alias = repository / "other flows/.local" / result["bundle_id"]
    alias.mkdir(parents=True)
    resolved = bundles.resolve_bundle(
        repository,
        ["flows", "other flows"],
        pair[3],
        native_identity=pair[4],
        bundle_id=result["bundle_id"],
    )
    assert resolved["status"] == "corrupt"
    assert any(
        item["path"] == str(alias)
        and item["code"] == "corrupt"
        and item["key_established"] is True
        for item in resolved["diagnostics"]
    )


def test_generation2_client_does_not_retry_observation_v5(repository, monkeypatch):
    run = Mock(
        return_value=subprocess.CompletedProcess(
            [],
            0,
            json.dumps(
                {
                    "schema": "podway.output/v4",
                    "command": "session.observe",
                    "result": {"schema": "podway.observation-result/v5"},
                }
            ).encode(),
            b"",
        )
    )
    monkeypatch.setattr(admission.subprocess, "run", run)
    with pytest.raises(bundles.BundleError) as error:
        admission.NativeClient(repository, "synthetic").read(
            ["observe"], "session.observe", {"podway.observation-result/v8"}
        )
    assert error.value.code == "unsupported-runtime"
    assert run.call_count == 1


def test_packaged_handler_admits_only_exact_native_tuple_and_entrypoint(repository):
    from test_adaptive_preparation_unit import package_oracle

    locator = "adaptive/reusable/epic-handler-goal-v3.yaml"
    record = admission.installed_package(locator)
    base, group, binding = admission.read_pair_package(record)
    client = package_oracle(repository, record)
    result = admission.selected_pair_graph(
        repository,
        None,
        None,
        None,
        package_locator=locator,
        client=client,
        entrypoint="epic-handler",
    )
    assert result["binding"] == binding
    assert (result["base_key"], result["group_key"]) == definitions.pair_key(binding)
    assert admission.known_source(base, group_source=group)[0] == record
    for owner in ("epic-squad", "epic-validator"):
        with pytest.raises(bundles.BundleError, match="does not support"):
            admission.selected_pair_graph(
                repository,
                None,
                None,
                None,
                package_locator=locator,
                client=client,
                entrypoint=owner,
            )
    assert client.calls == ["preview-pair"]


def test_packaged_handler_explicit_duplicate_and_future_owner_isolation(
    repository, monkeypatch
):
    from test_adaptive_preparation_unit import package_oracle

    records = list(admission.source_records())
    for owner in ("epic-handler", "epic-squad"):
        locator = f"adaptive/reusable/{owner}-goal-v3.yaml"
        record = admission.installed_package(locator)
        base, group, binding = admission.read_pair_package(record)
        assert admission.known_source(base, group_source=group)[0] == record
        assert binding["entrypoints"] == [owner]
        discovered, _ = preparation.discover_pairs(
            repository,
            {"family": "goal", "entrypoint": owner, "discovery_roots": ["flows"]},
        )
        packaged = [
            row["installed"]
            for row in discovered
            if row.get("installed", "").startswith("adaptive/")
        ]
        assert packaged == [locator]
        client = package_oracle(repository, record)
        retain_graph_fixture(repository, "flows", base, group, binding)
        result = bundles.resolve_bundle(
            repository,
            ["flows"],
            definitions.pair_key(binding),
            native_identity=client.pair_identity,
            bundle_id=definitions.definition_id(binding),
        )
        assert result["status"] == "resolved" and result["binding"] == binding
    monkeypatch.setattr(
        admission,
        "source_records",
        lambda *, generation: iter([*records, (generation, record)]),
    )
    with pytest.raises(bundles.BundleError) as conflict:
        admission.known_source(base, group_source=group)
    assert conflict.value.code == "ambiguous"


def test_packaged_handler_validation_admission_rejects_copy_and_other_owners(
    repository,
):
    from test_adaptive_preparation_unit import package_oracle

    locator = "adaptive/reusable/epic-handler-validation-v3.yaml"
    record = admission.installed_package(locator)
    base, group, binding = admission.read_pair_package(record)
    client = package_oracle(repository, record)
    paths = [repository / name for name in ("base.yaml", "group.yaml", "binding.json")]
    for path, raw in zip(
        paths, (base, group, definitions.canonical_json(binding)), strict=True
    ):
        path.write_bytes(raw)
    for entrypoint in ("epic-validator", "epic-squad"):
        with pytest.raises(bundles.BundleError, match="does not support"):
            admission.selected_pair_graph(
                repository, *paths, client=client, entrypoint=entrypoint
            )
    paths[1].write_bytes(group + b"\n# edited copy")
    with pytest.raises(bundles.BundleError, match="differs from binding") as error:
        admission.selected_pair_graph(
            repository, *paths, client=client, entrypoint="epic-handler"
        )
    assert error.value.code == "source-drift"
    assert client.calls == []


@pytest.mark.parametrize(
    "executable,environment",
    [
        ("bin/podway", None),
        ("podway", {"PATH": "bin"}),
    ],
)
def test_native_installed_handler_preview_uses_package_cwd(
    repository, monkeypatch, executable, environment
):
    from test_adaptive_admission_v3_unit import author_response

    locator = "adaptive/reusable/epic-handler-goal-v3.yaml"
    record = admission.installed_package(locator)
    entries = {
        record["package"][part]: schema
        for part, schema in (
            ("base", definitions.BASE_V3),
            ("group", definitions.GROUP_V1),
        )
    }
    if environment is not None:
        binary = repository / "bin/podway"
        binary.parent.mkdir()
        binary.write_text("#!/bin/sh\n")
        binary.chmod(0o755)
    calls = []

    def run(argv, *, cwd, env, **kwargs):
        assert env == environment
        if argv[-2:] == ["version", "--identity"]:
            assert cwd == repository
            command, payload = "version", native_identity_payload()
        else:
            assert cwd == admission.ASSETS
            assert argv[:5] == [
                str(repository / "bin/podway"),
                "--contract-generation",
                "2",
                "--json",
                "procedure",
            ]
            verb = argv[5]
            delimiter, path = argv[-2:]
            assert delimiter == "--" and path in entries
            document = definitions.native_document(
                (cwd / path).read_bytes(), entries[path]
            )
            command, payload = (
                f"procedure.{verb}",
                author_response(verb, path, document),
            )
            calls.append((path, verb))
        stdout = json.dumps(
            {"schema": "podway.output/v4", "command": command, "result": payload}
        ).encode()
        return subprocess.CompletedProcess(argv, 0, stdout, b"")

    monkeypatch.setattr(admission.subprocess, "run", run)
    client = admission.NativeClient(repository, executable, environment=environment)
    base, group = (
        admission.ASSETS / record["package"][part] for part in ("base", "group")
    )
    result = client.preview_pair(base, group, installed=True)
    assert result["base"]["preview"]["admissible"] is True
    assert result["group"]["preview"]["admissible"] is True
    assert calls == [
        (path, verb) for path in entries for verb in ("check", "preview", "show")
    ]


def test_native_installed_handler_preview_rejects_missing_binary_without_subprocess(
    repository, monkeypatch
):
    package = admission.ASSETS / "adaptive/reusable/epic-handler-goal-v3.yaml"
    run = Mock(side_effect=AssertionError("missing binary must not invoke subprocess"))
    monkeypatch.setattr(admission.subprocess, "run", run)
    client = admission.NativeClient(
        repository, "podway", environment={"PATH": "missing-bin"}
    )
    with pytest.raises(bundles.BundleError) as error:
        client.preview_member(package, installed=True)
    assert error.value.code == "missing-prerequisite"
    run.assert_not_called()


def inspect_graph_cli(
    launcher,
    repository,
    monkeypatch,
    capsys,
    client,
    source,
    *,
    binding=None,
    group=None,
    qualification=None,
    assessment=None,
    entrypoint="task-handler",
    route="herdr",
    root="flows",
    extra=(),
):
    args = [
        "manage_adaptive_procedure",
        "inspect",
        "--graph",
        "--repository",
        str(repository),
        "--root",
        root,
        "--entrypoint",
        entrypoint,
        "--podway",
        client.executable,
        *extra,
    ]
    if "--installed-package" not in extra and route is not None:
        args += ["--review-route", route]
    if group is not None:
        args += ["--group", str(group)]
    if source is not None:
        args += ["--source", str(source)]
    if binding is not None:
        args += ["--binding", str(binding)]
    if qualification is not None:
        input_path = repository / "qualification.json"
        context = {"assignment": qualification}
        if assessment is not None:
            context["assessment"] = assessment
        input_path.write_text(json.dumps(context))
        args += ["--qualification", str(input_path)]
    monkeypatch.setattr(admission, "NativeClient", lambda *args, **kwargs: client)
    monkeypatch.setattr(sys, "argv", args)
    code = launcher.main()
    return code, json.loads(capsys.readouterr().out)


def retain_graph_fixture(repository, root, base, group, binding):
    """Place an exact pair and binding in the disposable local library."""
    local = repository / root / ".local"
    local.mkdir(parents=True, exist_ok=True)
    (local / ".gitignore").write_text("*\n")
    path = local / definitions.definition_id(binding)
    path.mkdir()
    for filename, raw in (
        ("procedure.yaml", base),
        ("group.yaml", group),
        ("binding.json", definitions.canonical_json(binding)),
    ):
        (path / filename).write_bytes(raw)
    return path


@pytest.mark.parametrize(
    "case,expected",
    [
        ("goal", "qualified-graph"),
        ("validation", "qualified-graph"),
        ("retained", "qualified-graph"),
        ("session-conflict", "qualified-graph"),
        ("external-path", "unsafe"),
        ("external-locator", "incompatible"),
        ("mixed-source", "invalid-arguments"),
        ("mixed-binding", "invalid-arguments"),
        ("mixed-qualification", "invalid-arguments"),
        ("wrong-owner", "invalid-input"),
        ("source-drift", "source-drift"),
        ("binding-drift", "source-drift"),
        ("symlink", "unsafe"),
        ("native-refusal", "native-invalid"),
        ("preview-drift", "source-drift"),
        ("source-race", "source-drift"),
        ("binding-race", "source-drift"),
    ],
)
def test_graph_inspects_exact_installed_handler_package(
    repository, launcher, monkeypatch, capsys, tmp_path, case, expected
):
    from test_adaptive_preparation_unit import package_oracle

    subject = "validation" if case == "validation" else "goal"
    locator = f"adaptive/reusable/epic-handler-{subject}-v3.yaml"
    record = admission.installed_package(locator)
    assets = tmp_path / "installed" / "assets"
    for name in (record["package"][part] for part in ("base", "group", "binding")):
        location = assets / name
        location.parent.mkdir(parents=True, exist_ok=True)
        location.write_bytes((admission.ASSETS / name).read_bytes())
    registry = assets / "adaptive/known-sources-v3.json"
    registry.write_bytes(
        (admission.ASSETS / "adaptive/known-sources-v3.json").read_bytes()
    )
    monkeypatch.setattr(admission, "ASSETS", assets)
    source, group, binding = admission.read_pair_package(record)
    base_path, group_path, binding_path = (
        assets / record["package"][member] for member in ("base", "group", "binding")
    )
    client = package_oracle(repository, record)
    client.executable = "/synthetic/podway"
    client.health = Mock(
        side_effect=AssertionError("A static graph must not probe live state")
    )
    selected_base = selected_group = selected_binding = None
    entrypoint = "epic-handler"
    extra = ("--installed-package", locator)
    if case == "retained":
        bundles.publish_bundle(
            repository,
            ["flows"],
            "flows",
            source,
            binding,
            group_source=group,
            qualify=lambda *args, **kwargs: None,
            native_identity=client.pair_identity,
        )
    elif case == "session-conflict":
        client.health.side_effect = None
        client.health.return_value = {
            "base": {"digest": bundles.sha256(b"foreign session")}
        }
    elif case == "external-path":
        selected_base, selected_group, selected_binding = (
            base_path,
            group_path,
            binding_path,
        )
        extra = ()
    elif case == "external-locator":
        extra = ("--installed-package", str(base_path))
    elif case == "mixed-source":
        selected_base = base_path
    elif case == "mixed-binding":
        selected_binding = binding_path
    elif case == "mixed-qualification":
        qualification_path = tmp_path / "qualification.json"
        qualification_path.write_text(json.dumps({"assignment": {}}))
        extra += ("--qualification", str(qualification_path))
    elif case == "wrong-owner":
        entrypoint = "task-handler"
    elif case == "source-drift":
        group_path.write_bytes(group + b"\n")
    elif case == "binding-drift":
        binding_path.write_bytes(binding_path.read_bytes() + b"\n")
    elif case == "symlink":
        moved = tmp_path / group_path.name
        group_path.rename(moved)
        group_path.symlink_to(moved)

    preview = client.preview_pair

    def preview_pair(*args, **kwargs):
        if case == "native-refusal":
            raise bundles.BundleError("native-invalid", "Group diagnostics failed")
        result = preview(*args, **kwargs)
        if case == "preview-drift":
            result["group_key"] = (
                *result["group_key"][:2],
                bundles.sha256(b"foreign preview"),
            )
        if case in {"source-race", "binding-race"}:
            target = group_path if case == "source-race" else binding_path
            target.write_bytes(target.read_bytes() + b"\n")
        return result

    client.preview_pair = Mock(side_effect=preview_pair)
    runtime = repository / ".podway/runtime"
    runtime.mkdir(parents=True)
    (runtime / "existing.txt").write_bytes(b"existing Store bytes")

    def inventory():
        return {
            path.relative_to(repository): path.read_bytes() if path.is_file() else None
            for path in repository.rglob("*")
        }

    before = inventory()
    code, result = inspect_graph_cli(
        launcher,
        repository,
        monkeypatch,
        capsys,
        client,
        selected_base,
        group=selected_group,
        binding=selected_binding,
        entrypoint=entrypoint,
        extra=extra,
    )
    assert inventory() == before
    assert result["status"] == expected
    client.health.assert_not_called()
    if code == 0:
        assert result["activation"] == "not-performed"
        assert result["bundle_id"] == definitions.definition_id(binding)
        assert [result["base_key"], result["group_key"]] == json.loads(
            json.dumps(definitions.pair_key(binding))
        )
        assert result["artifacts"]["base"]["path"] == str(base_path)
        assert result["artifacts"]["group"]["sha256"] == bundles.sha256(group)
        assert (
            result["artifacts"]["binding"]["sha256"]
            == record["package"]["binding_sha256"]
        )
        assert (
            result["graph"]["group_entry"]
            == "group/" + result["documents"]["group"]["graph"]["entry"]
        )
        client.preview_pair.assert_called_once_with(
            base_path, group_path, installed=True
        )
    else:
        assert code == 2 and "graph" not in result
        assert client.preview_pair.called is (
            case in {"native-refusal", "preview-drift", "source-race", "binding-race"}
        )


@pytest.mark.parametrize(
    "flags,entrypoint,graph",
    [
        (["--source", "sources/task.yaml"], "epic-handler", True),
        (["--binding", "sources/binding.json"], "epic-handler", True),
        (["--qualification", "qualification.json"], "epic-handler", True),
        ([], "task-handler", True),
        ([], "epic-handler", False),
    ],
)
def test_selected_source_rejects_invalid_installed_package_arguments(
    repository, launcher, monkeypatch, capsys, flags, entrypoint, graph
):
    native = Mock(
        side_effect=AssertionError("Invalid arguments must precede the client")
    )
    resolve = Mock(side_effect=AssertionError("Invalid arguments must precede Git"))
    monkeypatch.setattr(admission, "NativeClient", native)
    monkeypatch.setattr(inspector, "resolve_repository", resolve)
    args = [
        "manage_adaptive_procedure",
        "inspect",
        "--repository",
        str(repository),
        "--entrypoint",
        entrypoint,
        "--root",
        "flows",
        "--installed-package",
        "adaptive/reusable/epic-handler-goal-v3.yaml",
        "--podway",
        "/synthetic/podway",
        *flags,
    ]
    monkeypatch.setattr(sys, "argv", args + (["--graph"] if graph else []))
    assert launcher.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == (
        "invalid-input" if entrypoint == "task-handler" else "invalid-arguments"
    )
    native.assert_not_called()
    resolve.assert_not_called()


@pytest.mark.parametrize(
    "case,expected",
    [("non-handler", "incompatible"), ("duplicate-locator", "ambiguous")],
)
def test_selected_source_installed_package_registry_guards(
    repository, monkeypatch, case, expected
):
    name = "epic-squad" if case == "non-handler" else "epic-handler"
    locator = f"adaptive/reusable/{name}-goal-v3.yaml"
    record = admission.installed_package(locator)
    if case == "duplicate-locator":
        monkeypatch.setattr(
            admission,
            "source_records",
            lambda *, generation: iter(
                [(generation, record), (generation, copy.deepcopy(record))]
            ),
        )
    client = Mock(generation=3, repository=repository)
    with pytest.raises(bundles.BundleError) as error:
        admission.selected_source(
            repository,
            None,
            roots=["flows"],
            entrypoint="epic-handler",
            client=client,
            graph=True,
            package_locator=locator,
        )
    assert error.value.code == expected
    client.preview_pair.assert_not_called()
    client.health.assert_not_called()


@pytest.mark.parametrize("action", ["inspect", "retain"])
def test_installed_handler_locator_requires_graph(
    launcher, repository, monkeypatch, capsys, action
):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "manage_adaptive_procedure",
            action,
            "--repository",
            str(repository),
            "--entrypoint",
            "epic-handler",
            "--installed-package",
            "adaptive/reusable/epic-handler-goal.yaml",
        ],
    )
    assert launcher.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid-arguments"


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_graph_inspects_packaged_handler_and_original_retained_provenance(
    repository, launcher, monkeypatch, capsys, family
):
    from test_adaptive_preparation_unit import package_oracle

    locator = f"adaptive/reusable/epic-handler-{family}-v3.yaml"
    package = admission.installed_package(locator)
    base, group, binding = admission.read_pair_package(package)
    retained = retain_graph_fixture(repository, "flows", base, group, binding)
    client = package_oracle(repository, package)
    client.executable = "/synthetic/podway"
    group_path = retained / "group.yaml"
    binding_path = retained / "binding.json"
    code, proof = inspect_graph_cli(
        launcher,
        repository,
        monkeypatch,
        capsys,
        client,
        retained / "procedure.yaml",
        binding=binding_path,
        group=group_path,
        entrypoint="epic-handler",
    )
    assert (code, proof["status"]) == (0, "qualified-graph")
    graph = proof["graph"]
    assert set(graph["nodes"]) == {
        f"{part}/{node['id']}"
        for part, document in proof["documents"].items()
        for node in document["graph"]["nodes"]
    }
    assert graph["boundary"] == proof["documents"]["base"]["execution_group"]
    assert (
        graph["group_entry"] == "group/" + proof["documents"]["group"]["graph"]["entry"]
    )
    assert graph["obligations"] == proof["structural"]["obligations"]
    assert proof["binding"] == binding
    assert proof["artifacts"]["group"] == {
        "path": str(group_path),
        "byte_size": len(group),
        "sha256": bundles.sha256(group),
    }
    assert proof["artifacts"]["binding"]["sha256"] == bundles.sha256(
        binding_path.read_bytes()
    )
    assert proof["bundle_id"] == retained.name
    assert proof["activation"] == "not-performed"


def test_graph_inspects_retained_managed_reference_with_exact_binding(
    repository, pair, launcher, monkeypatch, capsys
):
    from test_adaptive_preparation_v3_unit import PairOracle

    base, group, binding, _, _, _ = pair
    alias = retain_graph_fixture(repository, "flows", base, group, binding)
    client = PairOracle(repository)
    client.executable = "/synthetic/podway"

    def inspect(binding_path):
        return inspect_graph_cli(
            launcher,
            repository,
            monkeypatch,
            capsys,
            client,
            alias / "procedure.yaml",
            group=alias / "group.yaml",
            binding=binding_path,
        )

    code, rejected = inspect(None)
    assert (code, rejected["status"]) == (2, "invalid-arguments")
    assert client.calls == []
    code, proof = inspect(alias / "binding.json")
    assert (code, proof["status"]) == (0, "qualified-graph")
    assert proof["bundle_id"] == alias.name
    assert proof["binding"] == binding
    assert proof["artifacts"]["binding"]["path"] == str(alias / "binding.json")


@pytest.mark.parametrize(
    "case",
    [
        "pending",
        "conflict",
        "wrong-binding",
        "collision",
        "wrong-preview",
        "qualification-refusal",
    ],
)
def test_graph_pending_proof_and_retained_identity(
    repository, launcher, monkeypatch, capsys, case
):
    from adaptive_suitability import qualify_prepared
    from test_adaptive_suitability_v3_unit import current_prepared

    _, client, assignment = current_prepared(repository)
    assignment["work"]["repository"] = str(repository)
    assignment["authority"]["review"]["route"] = assignment["target"]["procedure_plan"][
        "review"
    ]["route"] = "herdr"
    exact = assignment["target"]["prepared_definition"]
    base, group, binding_path = (
        Path(exact[name]) for name in ("source_path", "group_path", "binding_path")
    )
    binding = definitions.parse_definition(binding_path.read_bytes())
    client.executable = "/synthetic/podway"
    client.health = Mock(
        return_value={"base": {"digest": bundles.sha256(b"foreign session")}}
    )
    before = client.preview_pair

    def wrong_preview(*args, **kwargs):
        result = before(*args, **kwargs)
        result["group_key"] = (
            *result["group_key"][:2],
            bundles.sha256(b"wrong preview"),
        )
        return result

    if case in {"wrong-binding", "collision"}:
        other = copy.deepcopy(binding)
        other["parameters"]["extra"] = {
            "type": "text",
            "required": False,
            "description": "Different explicit binding authority.",
        }
        retain_graph_fixture(
            repository, "definitions", base.read_bytes(), group.read_bytes(), other
        )
        if case == "collision":
            retain_graph_fixture(
                repository,
                "definitions",
                base.read_bytes(),
                group.read_bytes(),
                binding,
            )
        resolved = bundles.resolve_bundle(
            repository,
            ["definitions"],
            definitions.pair_key(binding),
            native_identity=client.pair_identity,
            bundle_id=definitions.definition_id(binding),
        )
        assert resolved["status"] == (
            "ambiguous" if case == "collision" else "resolved"
        )
        if case == "wrong-binding":
            assert resolved["bundle_id"] != exact["bundle_id"]
    elif case == "wrong-preview":
        client.preview_pair = wrong_preview
    elif case == "qualification-refusal":
        exact["coverage_plan"]["coverage"].clear()
        with pytest.raises(bundles.BundleError, match="coverage is incomplete"):
            qualify_prepared(repository, assignment, client=client)
    else:
        requested = qualify_prepared(repository, assignment, client=client)
        assert requested["status"] == "assessment-required"
        assert requested["target"]["candidate"] == {
            "bundle_id": definitions.definition_id(binding),
            "base": binding["base"],
            "group": binding["group"],
        }
    code, answer = inspect_graph_cli(
        launcher,
        repository,
        monkeypatch,
        capsys,
        client,
        base,
        group=group,
        binding=binding_path,
        qualification=assignment,
        route=None,
        root="definitions",
    )
    client.health.assert_not_called()
    if case == "wrong-preview":
        assert (code, answer["status"]) == (2, "source-drift")
        assert "graph" not in answer
    else:
        assert (code, answer["status"]) == (0, "qualified-graph")
        assert answer["binding"] == binding
        assert answer["activation"] == "not-performed"


@pytest.mark.parametrize(
    "known_source", [False, True], ids=["qualified", "qualified-known"]
)
@pytest.mark.parametrize("swap", [False, True], ids=["same-binding", "binding-race"])
def test_graph_authenticates_the_successful_qualified_binding(
    repository, launcher, monkeypatch, capsys, known_source, swap
):
    from adaptive_suitability import qualify_prepared
    from test_adaptive_suitability_v3_unit import (
        current_prepared,
        record_dispatch,
        report_for,
    )

    _, native, work = current_prepared(repository, reuse=known_source)
    work["work"]["repository"] = str(repository)
    work["authority"]["review"]["route"] = work["target"]["procedure_plan"]["review"][
        "route"
    ] = "herdr"
    exact = work["target"]["prepared_definition"]
    base, group, binding_path = (
        Path(exact[name]) for name in ("source_path", "group_path", "binding_path")
    )
    original = binding_path.read_bytes()
    binding = definitions.parse_definition(original)
    assessment = None
    if not known_source:
        due = qualify_prepared(repository, work, client=native)
        assessment = report_for(record_dispatch(due, work))
    proof = qualify_prepared(repository, work, client=native, assessment=assessment)
    assert proof["status"] == ("qualified-known" if known_source else "qualified")
    assert proof["binding"] == binding
    native.executable = "/synthetic/podway"
    foreign = copy.deepcopy(binding)
    foreign["parameters"]["changed"] = {
        "type": "text",
        "required": False,
        "description": "Different explicit binding authority.",
    }
    foreign_bytes = definitions.canonical_json(foreign)
    assert definitions.pair_key(foreign) == definitions.pair_key(binding)
    assert definitions.definition_id(foreign) != definitions.definition_id(binding)
    before = native.preview_pair

    def replace_binding(*args, **kwargs):
        result = before(*args, **kwargs)
        binding_path.write_bytes(foreign_bytes)
        return result

    if swap:
        native.preview_pair = replace_binding
    code, answer = inspect_graph_cli(
        launcher,
        repository,
        monkeypatch,
        capsys,
        native,
        base,
        group=group,
        binding=binding_path,
        qualification=work,
        route=None,
        root="definitions",
    )
    if swap:
        assert (code, answer["status"]) == (2, "source-drift")
        assert binding_path.read_bytes() == foreign_bytes
        assert "graph" not in answer
    else:
        assert (code, answer["status"]) == (0, "qualified-graph")
        assert answer["bundle_id"] == definitions.definition_id(binding)
        assert answer["artifacts"]["binding"]["sha256"] == bundles.sha256(original)


@pytest.mark.parametrize(
    "case,expected",
    [
        ("source-race", "source-drift"),
        ("binding-race", "source-drift"),
        ("bad-binding", "incompatible"),
        ("missing-binding", "missing"),
        ("bad-preview", "native-invalid"),
        ("bad-check", "native-invalid"),
        ("bad-source", "incompatible"),
        ("missing-source", "missing"),
        ("unsafe-source", "unsafe"),
        ("foreign-preview-file", "unsupported-runtime"),
        ("wrong-owner", "incompatible"),
        ("unavailable-runtime", "qualified-graph"),
        ("foreign-session", "qualified-graph"),
        ("retained-race", "source-drift"),
    ],
)
def test_graph_inspect_fails_closed_on_identity_errors_and_ignores_session_state(
    repository, pair, launcher, monkeypatch, capsys, case, expected
):
    from test_adaptive_preparation_v3_unit import PairOracle

    base, group, binding, _, _, _ = pair
    path = retain_graph_fixture(repository, "flows", base, group, binding)
    base_path, group_path, binding_path = (
        path / filename for filename in ("procedure.yaml", "group.yaml", "binding.json")
    )
    client = PairOracle(repository)
    client.executable = "/synthetic/podway"
    client.health = Mock()
    if case == "bad-source":
        group_path.write_bytes(b"invalid: [")
    elif case == "missing-source":
        group_path.unlink()
    elif case == "unsafe-source":
        link = group_path.with_name("unsafe-group.yaml")
        link.symlink_to(group_path)
        group_path = link
    elif case == "bad-binding":
        binding_path.write_text('{"broken":')
    elif case == "missing-binding":
        binding_path.unlink()
    elif case == "unavailable-runtime":
        client.health.side_effect = bundles.BundleError(
            "runtime-unavailable", "Workspace uninitialized"
        )
    elif case == "foreign-session":
        client.health.return_value = {
            "base": {"digest": bundles.sha256(b"foreign session")}
        }
    before = client.preview_pair

    def preview(*args, **kwargs):
        if case in {"bad-preview", "bad-check", "foreign-preview-file"}:
            raise bundles.BundleError(expected, "Native pair source probe refused")
        result = before(*args, **kwargs)
        if case in {"source-race", "binding-race", "retained-race"}:
            changed = {
                "source-race": base_path,
                "binding-race": binding_path,
                "retained-race": group_path,
            }[case]
            changed.write_bytes(changed.read_bytes() + b"\n")
        return result

    client.preview_pair = Mock(side_effect=preview)
    code, answer = inspect_graph_cli(
        launcher,
        repository,
        monkeypatch,
        capsys,
        client,
        base_path,
        group=group_path,
        binding=binding_path,
        entrypoint="epic-handler" if case == "wrong-owner" else "task-handler",
    )
    assert answer["status"] == expected
    client.health.assert_not_called()
    if code:
        assert code == 2 and "graph" not in answer
    else:
        assert expected == "qualified-graph"
        assert answer["activation"] == "not-performed"


def test_graph_opt_out_and_mutating_mode_never_inspect(
    repository, launcher, monkeypatch, capsys
):
    def unexpected(*args, **kwargs):
        pytest.fail("Invalid graph mode or explicit opt-out must avoid inspection")

    monkeypatch.setattr(inspector, "inspect_selected_podway", unexpected)
    args = [
        "manage_adaptive_procedure",
        "inspect",
        "--graph",
        "--repository",
        str(repository),
        "--entrypoint",
        "epic-squad",
        "--podway-opt-out",
    ]
    monkeypatch.setattr(sys, "argv", args)
    assert launcher.main() == 0
    skipped = json.loads(capsys.readouterr().out)
    assert skipped["status"] == "podway-inapplicable" and "graph" not in skipped
    args[1] = "retain"
    args.remove("--podway-opt-out")
    assert launcher.main() == 2
    invalid = json.loads(capsys.readouterr().out)
    assert invalid["status"] == "invalid-arguments" and "graph" not in invalid


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_squad_installed_graph_does_not_refresh_git_index(
    repository, runtime_probes, launcher, monkeypatch, capsys, family
):
    from test_adaptive_preparation_unit import package_oracle

    tracked = repository / "tracked.txt"
    tracked.write_text("tracked fixture\n")
    git(repository, "add", tracked.name)
    git(
        repository,
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qm",
        "Create an index fixture",
    )
    stat_before = tracked.stat()
    os.utime(
        tracked, ns=(stat_before.st_atime_ns, stat_before.st_mtime_ns - 2_000_000_000)
    )
    index = repository / ".git/index"
    before = index.read_bytes(), index.stat().st_mtime_ns
    control = repository.parent / "control.index"
    shutil.copyfile(index, control)
    subprocess.run(
        ["git", "-C", str(repository), "status", "--porcelain=v1", "-z"],
        env={**os.environ, "GIT_INDEX_FILE": str(control), "GIT_OPTIONAL_LOCKS": "1"},
        check=True,
        capture_output=True,
    )
    assert control.read_bytes() != before[0], "The test index must be refreshable"
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "1")

    locator = f"adaptive/reusable/epic-squad-{family}-v3.yaml"
    record = admission.installed_package(locator)
    client = package_oracle(repository, record)
    client.executable = "/synthetic/podway"
    (repository / "untracked").write_bytes(b"preserve")
    (repository / ".gitignore").write_text("ignored\n")
    (repository / "ignored").write_bytes(b"preserve")

    def inventory():
        return {
            path.relative_to(repository): path.read_bytes() if path.is_file() else None
            for path in repository.rglob("*")
        }

    before_inventory = inventory()
    code, result = inspect_graph_cli(
        launcher,
        repository,
        monkeypatch,
        capsys,
        client,
        None,
        entrypoint="epic-squad",
        route="not-required",
        extra=("--installed-package", locator),
    )
    assert code == 0, result
    assert result["structural"]["status"] == "compatible"
    assert result["artifacts"]["base"]["path"] == str(admission.ASSETS / locator)
    assert (index.read_bytes(), index.stat().st_mtime_ns) == before
    assert inventory() == before_inventory


@pytest.mark.parametrize(
    "owner,source",
    [
        ("epic-squad", "epic-squad-goal"),
        ("epic-squad", "epic-handler-goal"),
        ("epic-squad", "squad-goal"),
        ("epic-handler", "epic-squad-validation"),
    ],
)
def test_installed_package_rejects_opt_out_before_inspection(
    repository, launcher, capsys, monkeypatch, owner, source
):
    client = Mock(executable="/synthetic/podway")
    code, result = inspect_graph_cli(
        launcher,
        repository,
        monkeypatch,
        capsys,
        client,
        None,
        entrypoint=owner,
        extra=(
            "--podway-opt-out",
            "--installed-package",
            f"adaptive/reusable/{source}.yaml",
        ),
    )
    assert code == 2
    assert result["status"] == "invalid-arguments"
    assert "graph" not in result
    client.preview.assert_not_called()


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_exact_handler_and_squad_bundles_retain_and_resume_together(repository, family):
    from adaptive_execution import execution_context
    from test_adaptive_recovery_matrix_unit import retained_pair_case

    cases = {}
    for owner in ("epic-handler", "epic-squad"):
        client, qualification, state, retained = retained_pair_case(
            repository, family, f"{owner}-{family}", owner
        )
        cases[owner] = (client, qualification, state, retained)
    assert cases["epic-handler"][3]["bundle_id"] != cases["epic-squad"][3]["bundle_id"]
    for owner, (client, qualification, state, retained) in cases.items():
        seen = execution_context(
            repository,
            roots=["definitions"],
            entrypoint=owner,
            route="herdr",
            client=client,
            qualification=qualification,
            session=state["cursor"]["session"],
        )
        assert seen["status"] == "prepared"
        assert seen["expected"]["bundle_id"] == retained["bundle_id"]
        assert seen["expected"]["cursor"] == state["cursor"]
        assert retained["binding"]["entrypoints"] == [owner]


@pytest.mark.parametrize("binding_version", [None, 1, 2])
def test_selected_v3_pair_refuses_missing_or_legacy_definition_before_native(
    tmp_path, monkeypatch, binding_version
):
    from test_adaptive_admission_v3_unit import package

    base, group, current = package("aquarium-task-v3")
    source = tmp_path / "procedure.yaml"
    source.write_bytes(base)
    group_path = tmp_path / "group.yaml"
    group_path.write_bytes(group)
    binding_path = tmp_path / "binding.json"
    if binding_version:
        old = {
            "schema": f"aquarium.procedure-binding/v{binding_version}",
            "compatibility": f"aquarium.adaptive/v{binding_version}",
        }
        binding_path.write_text(json.dumps(old))
    else:
        binding_path.write_bytes(definitions.canonical_json(current))
        group_path = None

    def forbidden(*args, **kwargs):
        pytest.fail("Selected-source rejection launched a subprocess")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    with pytest.raises(bundles.BundleError):
        admission.selected_source(
            tmp_path,
            source,
            roots=["."],
            entrypoint="task-handler",
            group_path=group_path,
            binding_path=binding_path,
        )
    assert not (tmp_path / ".podway").exists()
