"""End-to-end source-only construction with an explicitly synthetic pair oracle."""

import copy
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_admission import check_pair_interface
from adaptive_bundles import BundleError, sha256, verified_bundle
from adaptive_definitions import (
    BASE_V3,
    GROUP_V1,
    canonical_json,
    native_document,
    pair_key,
)
from adaptive_preparation import (
    allocate_pair_identity,
    prepare,
    reserved_pair_versions,
)
from test_adaptive_admission_v3_unit import author_response, documents, package
from test_adaptive_bundles_v3_unit import initialize
from test_adaptive_composition_v3_unit import doc_draft
from test_adaptive_preparation_unit import assignment


class PairOracle:
    """Synthetic strict authoring adapter. Real-native authoring is a separate gate."""

    generation = 3

    def __init__(self, repository):
        self.repository = repository
        self.calls = []

    def successor_identity(self):
        self.calls.append("identity")
        return {"version": "v0.2.20"}

    def author_v3(self, path, verb, *flags, schema=None):
        self.calls.append((path.name, verb, flags))
        doc = native_document(path.read_bytes(), schema)
        result = author_response(verb, path.name, doc)
        if verb == "format":
            return result | {
                "document": path.read_text(),
                "changed": False,
                "mode": "check" if "--check" in flags else "stdout",
            }
        return result | {"valid": True}

    def preview_pair(self, base, group, *, installed=False):
        if installed:
            from adaptive_definitions import ASSETS

            assert base.is_relative_to(ASSETS) and group.is_relative_to(ASSETS)
        records = {}
        for part, path, schema in (("base", base, BASE_V3), ("group", group, GROUP_V1)):
            raw = path.read_bytes()
            doc = native_document(raw, schema)
            preview = author_response("preview", path.name, doc)
            identity = (doc["id"], doc["version"], preview["digest"])
            for name in ("aquarium-task-v3", "aquarium-task-goal-control-v3"):
                original_base, original_group, original = package(name)
                if raw == (original_base if part == "base" else original_group):
                    identity = pair_key(original)[part == "group"]
                    break
            records[part] = {
                "key": identity,
                "document": doc,
                "source_sha256": sha256(raw),
                "preview": preview,
            }
            records[part + "_key"] = identity
        check_pair_interface(records["base"]["document"], records["group"]["document"])
        self.calls.append("preview-pair")
        return records

    def pair_identity(self, base, group):
        value = self.preview_pair(base, group)
        return value["base_key"], value["group_key"]


def pair_assignment(repository, *, mode="prepare", reuse=False):
    value = assignment(repository, mode=mode)
    plan = value["target"]["procedure_plan"]
    effects = ["work", "evidence", "assessment", "control", "finalization"]
    value["authority"]["effects"] = effects
    plan.update(
        generation=3,
        effects=effects,
        source_dispositions={
            "podway/procedures/aquarium-task-v3.yaml": "Group research needs an additional bounded document fixture.",
            "adaptive/reusable/task-goal-control-v3.yaml": "This Task uses the ordinary managed shell.",
        },
    )
    draft = doc_draft()
    coverage = copy.deepcopy(plan["drafts"][0]["coverage"])
    _, _, binding = package()
    for row in coverage:
        row["obligation"] = next(iter(binding["obligations"]))
    draft.update(
        coverage=coverage, reason="An explicit Group port covers the added research."
    )
    if reuse:
        draft.pop("composition")
        draft.pop("kind")
        plan["candidates"] = [draft]
        plan["drafts"] = []
    else:
        plan["drafts"] = [draft]
    return value


def test_group_only_preparation_derives_bootstrap_without_writing_governed_source(
    tmp_path,
):
    repository = initialize(tmp_path)
    client = PairOracle(repository)
    result = prepare(
        repository, pair_assignment(repository), client=client, generation=3
    )
    assert result["status"] == "prepared"
    prepared = result["assignment"]["target"]["prepared_definition"]
    base = native_document(Path(prepared["source_path"]).read_bytes(), BASE_V3)
    before, _, _ = documents()
    assert base["id"].startswith("aquarium-adapt-task-")
    assert base["graph"]["entry"] == "suitability-bootstrap"
    assert base["execution_group"] == before["execution_group"]
    assert base["graph"]["nodes"][2:] == before["graph"]["nodes"]
    bundle = verified_bundle(repository, Path(prepared["path"]), generation=3)
    assert bundle["binding"] == result["binding"]
    assert (
        len(
            [
                call
                for call in client.calls
                if isinstance(call, tuple) and call[1] == "format"
            ]
        )
        == 4
    )


def test_plan_only_never_requires_native_client_or_writes(tmp_path):
    value = pair_assignment(tmp_path, mode="plan-only")
    result = prepare(tmp_path, value, generation=3)
    assert result["status"] == "planned"
    assert result["writes"] == [] and result["native_checks"] == "not-run"
    assert not (tmp_path / "definitions").exists()


def test_exact_known_reuse_preserves_the_two_source_byte_sets(tmp_path):
    repository = initialize(tmp_path)
    result = prepare(
        repository,
        pair_assignment(repository, reuse=True),
        client=PairOracle(repository),
        generation=3,
    )
    stored = result["assignment"]["target"]["prepared_definition"]
    base, group, binding = package()
    assert Path(stored["source_path"]).read_bytes() == base
    assert Path(stored["group_path"]).read_bytes() == group
    assert binding == result["binding"]


def test_version_reserves_complete_candidates_across_roots(tmp_path):
    from adaptive_definitions import definition_id

    base, group, binding = documents()
    roots = [tmp_path / "defs", tmp_path / "other"]
    for index, root in enumerate(roots, start=2):
        candidate = copy.deepcopy(binding)
        base["id"] = "aquarium-adapt-task-revision"
        base["version"] = str(index)
        raw, group_raw = canonical_json(base), canonical_json(group)
        candidate["base"].update(
            id=base["id"], version=str(index), source_sha256=sha256(raw)
        )
        candidate["group"]["source_sha256"] = sha256(group_raw)
        path = root / ".candidates" / definition_id(candidate)
        path.mkdir(parents=True)
        for filename, contents in (
            ("procedure.yaml", raw),
            ("group.yaml", group_raw),
            ("binding.json", canonical_json(candidate)),
        ):
            (path / filename).write_bytes(contents)
    used = reserved_pair_versions(tmp_path, roots)
    base["version"] = "1"
    allocate_pair_identity(used, "base", base, "task")
    assert base["version"] == "4"
    assert group["version"] == "1"


@pytest.mark.parametrize(
    "member, damaged_binding",
    [
        ("base", None),
        ("group", None),
        ("base", b"{"),
        ("group", b"{"),
    ],
)
def test_incomplete_candidate_member_blocks_reusing_its_lineage(
    tmp_path, member, damaged_binding
):
    base, group, _ = documents()
    document = base if member == "base" else group
    document.update(id="aquarium-adapt-task-existing", version="2")
    root = tmp_path / "defs"
    candidate = root / ".candidates" / ("1" * 64)
    candidate.mkdir(parents=True)
    filename = "procedure.yaml" if member == "base" else "group.yaml"
    (candidate / filename).write_bytes(canonical_json(document))
    if damaged_binding is not None:
        (candidate / "binding.json").write_bytes(damaged_binding)
    used = reserved_pair_versions(tmp_path, [root])
    document["version"] = "1"
    with pytest.raises(BundleError, match="history needs recovery"):
        allocate_pair_identity(used, member, document, "task")
    assert document["version"] == "1"


def test_fit_rejects_unrelated_decision_even_with_valid_producer_items(tmp_path):
    from adaptive_preparation import fit_pair, requirements

    repository = initialize(tmp_path)
    value = pair_assignment(repository)
    base, group, binding = documents()
    plan = value["target"]["procedure_plan"]
    coverage = plan["drafts"][0]["coverage"]
    criteria = requirements(repository, value)
    assert fit_pair(value, criteria, base, group, binding, coverage)["coverage"]
    obligation = binding["obligations"][coverage[0]["obligation"]]
    obligation["decision"] = {"document": "base", "node": "approve-closeout"}
    with pytest.raises(BundleError) as error:
        fit_pair(value, criteria, base, group, binding, coverage)
    assert error.value.details["property"] == "obligation-evidence"


def test_two_serial_group_revisions_reserve_versions_from_candidates(tmp_path):
    repository = initialize(tmp_path)
    client = PairOracle(repository)
    first = prepare(
        repository, pair_assignment(repository), client=client, generation=3
    )
    origin = first["assignment"]["target"]["prepared_definition"]
    base = first["binding"]["base"]
    group = native_document(Path(origin["group_path"]).read_bytes(), GROUP_V1)
    for expected in ("2", "3"):
        value = pair_assignment(repository)
        draft = value["target"]["procedure_plan"]["drafts"][0]
        draft.pop("installed")
        draft.pop("composition")
        draft["kind"] = "author"
        for logical, field in (
            ("base", "source_path"),
            ("group", "group_path"),
            ("binding", "binding_path"),
        ):
            path = Path(origin[field])
            draft[logical] = {
                "path": str(path.relative_to(repository)),
                "sha256": sha256(path.read_bytes()),
            }
        draft["group_document"] = {
            **group,
            "purpose": "Current scoped variation " + expected,
        }
        observed = prepare(repository, value, client=client, generation=3)
        assert observed["binding"]["base"] == base
        assert observed["binding"]["group"]["id"] == group["id"]
        assert observed["binding"]["group"]["version"] == expected
        assert (
            Path(
                observed["assignment"]["target"]["prepared_definition"]["path"]
            ).parent.name
            == ".candidates"
        )


def test_prepare_wrapper_reports_explicit_pair_plan(tmp_path, monkeypatch, capsys):
    import json
    import sys

    import prepare_adaptive_procedure

    assignment = tmp_path / "input.json"
    assignment.write_text(json.dumps(pair_assignment(tmp_path, mode="plan-only")))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prepare_adaptive_procedure.py",
            "--repository",
            str(tmp_path),
            "--generation",
            "3",
            "--assignment",
            str(assignment),
        ],
    )
    assert prepare_adaptive_procedure.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "planned"


def test_pair_native_authoring_requires_existing_grant(tmp_path):
    value = pair_assignment(tmp_path)
    value["authority"]["preparation"]["native_authoring"] = False
    client = PairOracle(tmp_path)
    with pytest.raises(BundleError, match="authority"):
        prepare(tmp_path, value, client=client, generation=3)
    assert client.calls == []


def test_dirws_read_only_pair_discovery_and_reuse_skip_git_while_publish_stays_git_only(
    monkeypatch, tmp_path
):
    from unittest.mock import Mock

    import adaptive_bundles
    from adaptive_definitions import definition_id
    from adaptive_preparation import discover_pairs, select_pair

    dirws = tmp_path / "standalone"
    dirws.mkdir()
    base, group, binding = package()
    bundle_dir = dirws / "definitions/.local" / definition_id(binding)
    bundle_dir.mkdir(parents=True)
    for name, data in (
        ("procedure.yaml", base),
        ("group.yaml", group),
        ("binding.json", canonical_json(binding)),
    ):
        (bundle_dir / name).write_bytes(data)

    monkeypatch.setattr(
        adaptive_bundles,
        "git",
        lambda *_a, **_kw: (_ for _ in ()).throw(
            AssertionError("git must not run for read-only directory discovery/reuse")
        ),
    )
    value = pair_assignment(dirws, mode="plan-only", reuse=True)
    coverage = value["target"]["procedure_plan"]["candidates"][0]["coverage"]
    value["target"]["procedure_plan"]["candidates"] = [
        {
            "bundle": str(bundle_dir.relative_to(dirws)),
            "coverage": coverage,
            "reason": "Exact retained directory pair",
        }
    ]
    entries, diagnostics = discover_pairs(
        dirws, value["target"]["procedure_plan"], workspace_kind="directory"
    )
    assert diagnostics == []
    assert any(row.get("path") == str(bundle_dir.relative_to(dirws)) for row in entries)
    selected = select_pair(dirws, value, workspace_kind="directory")
    assert selected["kind"] == "reuse"
    assert selected["binding"] == binding

    # Git-only publication_lock remains enforced outside a Git worktree.
    monkeypatch.setattr(
        adaptive_bundles, "git", lambda *_a, **_kw: Mock(returncode=128, stdout=b"")
    )
    with (
        pytest.raises(BundleError, match="publication lock"),
        adaptive_bundles.publication_lock(dirws),
    ):
        pass
