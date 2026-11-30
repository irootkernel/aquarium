"""Selection and source preparation controls; synthetic oracles are not native proof."""

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "plugins/aquarium/shared"
sys.path.insert(0, str(SHARED))
import adaptive_admission as admission
import adaptive_bundles as bundles
import adaptive_preparation as prep
from adaptive_definitions import canonical_json, pair_key


@pytest.fixture
def repository(tmp_path):
    path = tmp_path / "work 한글"
    path.mkdir()
    subprocess.run(["git", "-C", str(path), "init", "-q"], check=True)
    return path


def action(title, items):
    return {"type": "action", "title": title, "intent": title, "items": items}


def text(identifier):
    return {
        "id": identifier,
        "type": "text",
        "prompt": identifier,
        "required": True,
        "min_length": 1,
        "max_length": 2000,
    }


def authored(performance=False):
    """Two different source/evidence/Decision structures from explicit work inputs."""
    defs = {
        "deliver": action("Document approved API migration", [text("documentation")]),
        "assess": action(
            "Independently assess original requirements", [text("assessment")]
        ),
        "outcome": {
            "type": "decision",
            "title": "Determine original goal achievement",
            "objective": "Use the independent assessment",
            "prompt": "What did the assessment establish?",
            "options": [
                {"id": key, "label": key, "criteria": reason}
                for key, reason in [
                    ("pass", "Every original requirement is established."),
                    ("fail", "At least one original requirement is unmet."),
                    ("stopped", "Work is stopped before achievement is established."),
                    (
                        "superseded",
                        "A consented replacement has preserved the original history.",
                    ),
                ]
            ],
            "reason": {
                "required": True,
                "prompt": "Cite original requirements and assessment evidence.",
            },
            "assessment": {
                "target": "session_goal",
                "outcomes": {
                    "pass": "achieved",
                    "fail": "not_achieved",
                    "stopped": "not_achieved",
                    "superseded": "superseded",
                },
            },
        },
        "finish": action(
            "Deliver complete result and acceptance boundary", [text("result")]
        ),
    }
    nodes = [
        {"id": "deliver", "use": "deliver", "next": "assess"},
        {
            "id": "assess",
            "use": "assess",
            "evidence_from": [
                {"node": "deliver", "items": ["documentation"], "required": True}
            ],
            "next": "outcome",
        },
        {
            "id": "outcome",
            "use": "outcome",
            "evidence_from": [
                {"node": "assess", "items": ["assessment"], "required": True}
            ],
            "routes": {
                key: {"to": "finish", "effect": "advance"}
                for key in ["pass", "fail", "stopped", "superseded"]
            },
        },
        {"id": "finish", "use": "finish", "terminal": True},
    ]
    entry = "deliver"
    producer_item = "documentation"
    if performance:
        defs["measure"] = action(
            "Measure current query latency",
            [
                {
                    "id": "latency",
                    "type": "integer",
                    "prompt": "Record measured milliseconds",
                    "required": True,
                    "minimum": 0,
                    "maximum": 100000,
                }
            ],
        )
        defs["classify"] = {
            "type": "decision",
            "title": "Classify measured latency",
            "objective": "Choose the applicable tuning strategy",
            "prompt": "Does measured latency exceed the approved budget?",
            "options": [
                {
                    "id": "tune",
                    "label": "Tune slow query",
                    "criteria": "Latency exceeds the 100 ms work budget.",
                    "guards": [
                        {
                            "evidence": {"node": "measure", "item": "latency"},
                            "at_least": 101,
                        }
                    ],
                },
                {
                    "id": "preserve",
                    "label": "Preserve fast query",
                    "criteria": "Latency is within the 100 ms work budget.",
                    "guards": [
                        {
                            "evidence": {"node": "measure", "item": "latency"},
                            "at_most": 100,
                        }
                    ],
                },
            ],
            "reason": {
                "required": True,
                "prompt": "Cite measurements and selected strategy.",
            },
        }
        defs["deliver"] = action(
            "Implement the approved query policy", [text("query-policy")]
        )
        nodes[0]["evidence_from"] = [
            {"node": "measure", "items": ["latency"], "required": True},
            {"node": "classify", "required": True},
        ]
        defs["preserve"] = action(
            "Preserve the measured fast query", [text("baseline-policy")]
        )
        nodes[1]["evidence_from"] = [
            {"node": "measure", "items": ["latency"], "required": True},
            {"node": "deliver", "items": ["query-policy"], "required": False},
            {"node": "preserve", "items": ["baseline-policy"], "required": False},
        ]
        nodes.append(
            {
                "id": "preserve",
                "use": "preserve",
                "next": "assess",
                "evidence_from": [
                    {"node": "measure", "items": ["latency"], "required": True},
                    {"node": "classify", "required": True},
                ],
            }
        )
        nodes[:0] = [
            {"id": "measure", "use": "measure", "next": "classify"},
            {
                "id": "classify",
                "use": "classify",
                "evidence_from": [
                    {"node": "measure", "items": ["latency"], "required": True}
                ],
                "routes": {
                    key: {
                        "to": "deliver" if key == "tune" else "preserve",
                        "effect": "advance",
                    }
                    for key in ["tune", "preserve"]
                },
            },
        ]
        entry, producer_item = "measure", "query-policy"
    native = {
        "schema": "podway.procedure/v2",
        "id": "draft-source",
        "version": "1",
        "name": "Approved query policy"
        if performance
        else "API migration documentation",
        "purpose": "Prepare the actual bounded work definition; suitability remains independently assessed.",
        "goal_tracking": True,
        "manual_rework": {"allowed_targets": [entry]},
        "node_definitions": defs,
        "graph": {"entry": entry, "nodes": nodes},
    }
    mapping = {
        "schema": "aquarium.procedure-binding/v2",
        "compatibility": "aquarium.adaptive/v2",
        "family": "task",
        "entrypoints": ["task-handler"],
        "nodes": {
            node["id"]: {
                "kind": defs[node["use"]]["type"],
                "role": "evaluator"
                if node["id"] == "assess"
                else "executor"
                if node["id"] in {"measure", "deliver"}
                else "coordinator",
                "effects": ["work"] if node["id"] in {"measure", "deliver"} else [],
                "capabilities": [],
            }
            for node in nodes
        },
        "parameters": {},
        "obligations": {
            "original-work": {
                "source": "Original approved work requirements",
                "applicability": "This bounded work definition",
                "producers": (
                    [
                        {"node": "deliver", "item": producer_item},
                        {"node": "preserve", "item": "baseline-policy"},
                    ]
                    if performance
                    else [{"node": "deliver", "item": producer_item}]
                ),
                "evidence": [{"node": "assess", "item": "assessment"}],
                "assessor": "assess",
                "decision": "outcome",
                "effects": ["work"],
            }
        },
        "goal_assessments": [
            {"node": "outcome", "outcomes": defs["outcome"]["assessment"]["outcomes"]}
        ],
        "closeout": [{"node": "finish", "kind": "shared", "requires": ["outcome"]}],
        "origins": [],
    }
    return native, mapping


def assignment(repository, *, mode="plan-only", performance=False):
    original = {
        "criteria": [
            {
                "id": "delivery",
                "text": "Deliver the approved change and verify its original contract.",
                "parts": [
                    {"id": "deliver", "text": "Deliver the approved change."},
                    {"id": "verify", "text": "Verify the original contract."},
                ],
            },
            {"id": "omitted", "text": "Preserve backwards compatibility."},
        ]
    }
    path = repository / "requirements.json"
    path.write_text(json.dumps(original))
    native, mapping = authored(performance)
    coverage = [
        {
            "criterion": "original:" + row["id"],
            "part": part["id"],
            "obligation": "original-work",
            "reason": part["text"],
        }
        for row in original["criteria"]
        for part in row.get("parts", [{"id": "whole", "text": row["text"]}])
    ]
    return {
        "schema": "aquarium.assignment/v3",
        "role": "executor",
        "purpose": "Prepare the exact work definition",
        "instructions": "Preserve original criteria and authority; do no product work.",
        "checkpoint": "Before independent suitability qualification",
        "procedure": None,
        "native": {"harness": "Codex", "available_handle": "synthetic-test"},
        "deliverables": ["Exact source/binding and original-source coverage plan"],
        "evidence": [],
        "gaps": ["Independent semantic sufficiency remains due"],
        "work": {
            "requirement_sources": [
                {
                    "id": "original",
                    "path": path.name,
                    "sha256": bundles.sha256(path.read_bytes()),
                    "format": "json",
                }
            ]
        },
        "target": {
            "procedure_plan": {
                "family": "task",
                "entrypoint": "task-handler",
                "mode": mode,
                "effects": ["work"],
                "review": {"route": "not-applicable", "team": [], "transmission": []},
                "discovery_roots": ["definitions"],
                "source_dispositions": {
                    "aquarium-task-v2.yaml": "The actual work requires a documentation-only producer without implementation/refinement obligations."
                },
                "candidates": [],
                "drafts": [
                    {
                        "kind": "author",
                        "document": native,
                        "mapping": mapping,
                        "coverage": coverage,
                        "reason": "The work needs this actual producer and assessment structure.",
                    }
                ],
            }
        },
        "success_criteria": ["original:delivery"],
        "authority": {
            "allowed": ["Disclosed source-only preparation"],
            "excluded": ["Product work", "Session operations"],
            "effects": ["work"],
            "review": {"route": "not-applicable", "team": [], "transmission": []},
            "preparation": {
                "native_authoring": True,
                "roots": ["definitions"],
                "write_root": "definitions",
            },
        },
    }


class Oracle:
    """Synthetic formatter/identity behavior, explicitly not actual Podway evidence."""

    def __init__(self, repository):
        self.repository = repository
        self.read = Mock(side_effect=self._read)
        self.health = Mock(
            side_effect=AssertionError(
                "Source-only preparation must not inspect native state"
            )
        )

    def _read(self, argv, command, schemas):
        if command == "procedure.format" and "--check" not in argv:
            return {
                "document": bundles.read_regular(
                    self.repository, self.repository / argv[-1]
                ).decode()
            }
        return {"synthetic": True, "command": command}

    def preview(self, path):
        raw = bundles.read_regular(self.repository, path)
        value = yaml.safe_load(raw)
        return {
            "procedure_id": value["id"],
            "procedure_version": value["version"],
            "procedure_digest": bundles.sha256(canonical_json(value)),
        }

    def identity(self, path):
        preview = self.preview(path)
        return tuple(
            preview[key]
            for key in ["procedure_id", "procedure_version", "procedure_digest"]
        )


def known_candidate(repository, value):
    path = repository / "definitions/custom name.yml"
    path.parent.mkdir(exist_ok=True)
    raw = (
        ROOT / "plugins/aquarium/assets/podway/procedures/aquarium-task-v2.yaml"
    ).read_bytes()
    path.write_bytes(raw)
    mapping = admission.reference_mapping(raw)
    obligation = next(iter(mapping["obligations"]))
    plan = value["target"]["procedure_plan"]
    plan["effects"] = sorted(
        {effect for node in mapping["nodes"].values() for effect in node["effects"]}
    )
    value["authority"]["effects"] = plan["effects"][:]
    plan["candidates"] = [
        {
            "path": str(path.relative_to(repository)),
            "sha256": bundles.sha256(raw),
            "coverage": [
                {**row, "obligation": obligation}
                for row in plan["drafts"][0]["coverage"]
            ],
            "reason": "The existing full Task contract is adequate for this implementation.",
        }
    ]
    return path


def assert_code(code, call):
    with pytest.raises(bundles.BundleError) as caught:
        call()
    assert caught.value.code == code


def test_plan_only_never_writes_or_calls_native(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    snapshot = {
        str(path.relative_to(repository)): ("file", path.read_bytes())
        if path.is_file()
        else ("directory", None)
        for path in repository.rglob("*")
    }
    client = Oracle(repository)
    result = prep.prepare(repository, value, client=client)
    assert result["status"] == "planned"
    assert result["selection"]["kind"] == "draft"
    assert result["writes"] == []
    client.read.assert_not_called()
    client.health.assert_not_called()
    assert snapshot == {
        str(path.relative_to(repository)): ("file", path.read_bytes())
        if path.is_file()
        else ("directory", None)
        for path in repository.rglob("*")
    }


@pytest.mark.parametrize("generation", [1, 2])
def test_current_preparation_refuses_retained_generation(repository, generation):
    from adaptive_entrypoint import EntryPointError
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    value["target"]["procedure_plan"]["generation"] = generation
    client = PairOracle(repository)
    before = {
        path: path.read_bytes() for path in repository.rglob("*") if path.is_file()
    }
    with pytest.raises(EntryPointError, match="Declared Aquarium generation differs"):
        prep.prepare(repository, value, client=client)
    assert client.calls == []
    assert before == {
        path: path.read_bytes() for path in repository.rglob("*") if path.is_file()
    }


def test_current_selection_records_retained_candidate_without_reusing_it(repository):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    historical = repository / "historical.yaml"
    historical.write_bytes(
        (ROOT / "tests/fixtures/aquarium-task-v33.yaml").read_bytes()
    )
    source, group, _ = package()
    legacy = admission.reference_binding(
        historical.read_bytes(), Oracle(repository).preview(historical)
    )
    assert legacy["schema"] == "aquarium.procedure-binding/v1"
    refs = {}
    for member, data in (
        ("base", source),
        ("group", group),
        ("binding", canonical_json(legacy)),
    ):
        path = repository / member
        path.write_bytes(data)
        refs[member] = {"path": member, "sha256": bundles.sha256(data)}
    value["target"]["procedure_plan"]["candidates"] = [refs]
    result = prep.select(repository, value)
    assert result["kind"] == "draft"
    assert any(
        row.get("code") == "incompatible" and "v3 binding" in row["message"]
        for row in result["considered"]
    )


def test_known_reuse_precedes_generation_with_disclosed_alternatives(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only", reuse=True)
    assert prep.select(repository, value)["kind"] == "reuse"


def test_generation_does_not_silently_bypass_known_default(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    value["target"]["procedure_plan"]["source_dispositions"] = {}
    with pytest.raises(bundles.BundleError) as caught:
        prep.select(repository, value)
    assert caught.value.code == "not-established"
    assert len(caught.value.details["discovered"]) == 2


def test_prepares_complete_ignored_selfcontained_candidates_without_adopting(
    repository,
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    original = copy.deepcopy(value)
    result = prep.prepare(repository, value, client=PairOracle(repository))
    target = result["assignment"]["target"]["prepared_definition"]
    path = Path(target["path"])
    candidate = bundles.verified_bundle(repository, path)
    assert candidate["binding"] == result["binding"]
    assert candidate["binding"]["base"]["id"].startswith("aquarium-adapt-task-")
    assert candidate["binding"]["base"]["version"] == "1"
    assert Path(target["source_path"]) == path / "procedure.yaml"
    assert Path(target["group_path"]) == path / "group.yaml"
    assert Path(target["binding_path"]) == path / "binding.json"
    bundles.local_status(repository, path)
    assert not (repository / "definitions/.local").exists()
    assert target["adoption"] == "not-performed"
    assert value == original
    assert result["assignment"]["authority"] == original["authority"]
    assert result["assignment"]["work"] == original["work"]


def test_custom_filename_reuse_returns_exact_complete_copy_and_preserves_checkpoint(
    repository,
):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, reuse=True)
    base, group, binding = package()
    originals = {
        "base": (repository / "custom base.yml", base),
        "group": (repository / "custom group.yml", group),
        "binding": (repository / "a binding.json", canonical_json(binding)),
    }
    row = value["target"]["procedure_plan"]["candidates"][0]
    row.pop("installed")
    for name, (path, raw) in originals.items():
        path.write_bytes(raw)
        row[name] = {"path": path.name, "sha256": bundles.sha256(raw)}
    result = prep.prepare(repository, value, client=PairOracle(repository))
    target = result["assignment"]["target"]["prepared_definition"]
    assert result["assignment"]["checkpoint"] == value["checkpoint"]
    assert Path(target["source_path"]).read_bytes() == base
    assert Path(target["group_path"]).read_bytes() == group
    assert Path(target["binding_path"]).read_bytes() == originals["binding"][1]
    for path, _ in originals.values():
        path.unlink()
    assert (
        bundles.verified_bundle(repository, Path(target["path"]))["binding"] == binding
    )


@pytest.mark.parametrize(
    "case,code",
    [
        ("missing-part", "not-established"),
        ("foreign-part", "not-established"),
        ("effect-grant", "authority-required"),
        ("review-grant", "authority-required"),
        ("publish", "incompatible"),
        ("missing-evidence", "incompatible"),
    ],
)
def test_original_coverage_review_effects_and_endpoints(repository, case, code):
    from test_adaptive_admission_v3_unit import documents
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only", reuse=True)
    selected = prep.select(repository, value)
    coverage = selected["coverage_plan"]["coverage"]
    plan = value["target"]["procedure_plan"]
    base, group, binding = documents()
    if case == "missing-part":
        coverage.pop()
    elif case == "foreign-part":
        coverage[0]["part"] = "invented"
    elif case == "effect-grant":
        value["authority"]["effects"] = []
    elif case == "review-grant":
        plan["review"]["transmission"] = ["unapproved-provider"]
    elif case == "publish":
        binding["nodes"]["group"]["implement"]["effects"].append("publish")
    else:
        binding["obligations"][coverage[0]["obligation"]]["producers"][0]["item"] = (
            "missing"
        )
    assert_code(
        code,
        lambda: prep.fit_pair(
            value, prep.requirements(repository, value), base, group, binding, coverage
        ),
    )


def test_no_preparation_authority_stops_before_any_write_or_native_call(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    value["authority"].pop("preparation")
    client = PairOracle(repository)
    assert_code(
        "authority-required", lambda: prep.prepare(repository, value, client=client)
    )
    assert not (repository / "definitions").exists()
    assert client.calls == []


def test_source_drift_stops_before_preparation(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    (repository / "requirements.json").write_text("{}")
    assert_code(
        "source-drift",
        lambda: prep.prepare(repository, value, client=PairOracle(repository)),
    )
    assert not (repository / "definitions").exists()


def test_unqualified_adopted_customizations_remain_due(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    source = copy.deepcopy(value["work"]["requirement_sources"][0])
    source.update(id="custom", role="adopted-customization")
    value["work"]["requirement_sources"].append(source)
    assert_code("not-established", lambda: prep.select(repository, value))
    coverage = value["target"]["procedure_plan"]["drafts"][0]["coverage"]
    coverage.extend(
        {**row, "criterion": row["criterion"].replace("original:", "custom:")}
        for row in coverage[:]
    )
    assert_code("not-established", lambda: prep.select(repository, value))
    value["target"]["procedure_plan"]["customization_disposition"] = (
        "Preserve the currently adopted scope; no changed obligation is authorized."
    )
    assert len(prep.select(repository, value)["coverage_plan"]["criteria"]) == 4


def test_optional_template_sources_are_not_requirements_or_startup_dependencies(
    repository,
):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    value["work"]["requirement_sources"].append(
        {
            "id": "optional",
            "role": "historical",
            "path": "absent.yaml",
            "sha256": "absent",
        }
    )
    assert prep.select(repository, value)["kind"] == "draft"


def test_markdown_retains_paragraph_nested_and_compound_original_text(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only", reuse=False)
    text_value = "# Goal\nMandatory paragraph.\n- Deliver change and preserve old API.\n  - Retain error semantics.\n"
    path = repository / "original.md"
    path.write_text(text_value)
    value["work"]["requirement_sources"] = [
        {
            "id": "markdown",
            "path": path.name,
            "sha256": bundles.sha256(path.read_bytes()),
            "section": "# Goal",
        }
    ]
    value["success_criteria"] = ["markdown:whole"]
    value["target"]["procedure_plan"]["drafts"][0]["coverage"] = [
        {
            "criterion": "markdown:whole",
            "part": "whole",
            "obligation": value["target"]["procedure_plan"]["drafts"][0]["coverage"][0][
                "obligation"
            ],
            "reason": "Assess the complete original section, including compound clauses.",
        }
    ]
    selected = prep.select(repository, value)
    assert (
        "Mandatory paragraph."
        in selected["coverage_plan"]["criteria"]["markdown:whole"]["text"]
    )
    assert (
        "Retain error semantics."
        in selected["coverage_plan"]["criteria"]["markdown:whole"]["text"]
    )
    assert (
        selected["coverage_plan"]["semantic_completeness"]
        == "requires-independent-original-source-assessment"
    )


def test_strategy_preference_and_unresolved_composition(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only", reuse=True)
    plan = value["target"]["procedure_plan"]
    plan["drafts"] = [{"kind": "compose", "installed": "unknown-pair.yaml"}]
    assert prep.select(repository, value)["kind"] == "reuse"
    plan["source_dispositions"]["podway/procedures/aquarium-task-v3.yaml"] = (
        "The approved Group needs a different scoped implementation."
    )
    plan["candidates"] = []
    plan["drafts"][0]["composition"] = {"components": []}
    assert_code("not-established", lambda: prep.select(repository, value))


def test_malformed_unrelated_history_is_diagnostic_and_does_not_block_identity_allocation(
    repository,
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    root = repository / "definitions/.local" / ("f" * 64)
    root.mkdir(parents=True)
    (root / "procedure.yaml").write_text("schema: [")
    result = prep.prepare(repository, value, client=PairOracle(repository))
    assert result["status"] == "prepared"
    assert any(
        row["status"] == "missing" and row["path"] == str(root)
        for row in result["considered"]
    )
    assert (root / "procedure.yaml").read_text() == "schema: ["


def test_existing_tracked_ignore_conflict_precedes_source_bytes(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    root = repository / "definitions/.candidates"
    root.mkdir(parents=True)
    (root / ".gitignore").write_text("unrelated\n")
    subprocess.run(
        ["git", "-C", str(repository), "add", "definitions/.candidates/.gitignore"],
        check=True,
    )
    client = PairOracle(repository)
    assert_code(
        "ignore-conflict", lambda: prep.prepare(repository, value, client=client)
    )
    assert list(root.iterdir()) == [root / ".gitignore"]
    assert not any(isinstance(call, tuple) for call in client.calls)


def test_formatter_replacement_symlink_is_not_followed(repository):
    path = repository / "stage.yaml"
    path.write_text("placeholder")
    victim = repository / "victim"
    victim.write_text("preserve")
    client = Oracle(repository)
    original = client._read

    def replace(argv, command, schemas):
        result = original(argv, command, schemas)
        if command == "procedure.format" and "--check" not in argv:
            path.unlink()
            path.symlink_to(victim)
        return result

    client.read.side_effect = replace
    with pytest.raises(OSError):
        prep.author_checks(client, path, format_source=True)
    assert victim.read_text() == "preserve"


def test_cli_plan_only_and_invalid_input_json_boundary(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    command = [
        sys.executable,
        str(SHARED / "prepare_adaptive_procedure.py"),
        "--repository",
        str(repository),
        "--assignment",
        "-",
    ]
    result = subprocess.run(
        command, input=json.dumps(value), text=True, capture_output=True, check=False
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["status"] == "planned"
    failed = subprocess.run(
        command, input="{}", text=True, capture_output=True, check=False
    )
    assert failed.returncode == 2
    assert json.loads(failed.stdout)["status"] == "invalid-input"


def test_explicit_malformed_pair_selection_is_incompatible_json(repository):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only", reuse=True)
    _, group, binding = package()
    candidate = value["target"]["procedure_plan"]["candidates"][0]
    candidate.pop("installed")
    for name, raw in (
        ("base", b"schema: ["),
        ("group", group),
        ("binding", canonical_json(binding)),
    ):
        path = repository / name
        path.write_bytes(raw)
        candidate[name] = {"path": name, "sha256": bundles.sha256(raw)}
    result = run_preparation_cli(repository, json.dumps(value))
    assert result.returncode == 2
    failure = json.loads(result.stdout)
    assert failure["status"] == "incompatible"
    assert "Malformed native source" in failure["message"]
    assert result.stderr == ""


@pytest.mark.parametrize("operation", ["format", "validate", "vet", "lint"])
@pytest.mark.parametrize("valid", [False, True])
def test_native_authoring_nonzero_diagnostic_gate_preserves_original_result(
    repository, monkeypatch, operation, valid
):
    payload = {
        "schema": "podway.procedure-diagnostics-result/v1",
        "valid": valid,
        "diagnostics": [{"code": "AUTHORING_SCHEMA_INVALID", "severity": "error"}],
    }
    envelope = {
        "schema": "podway.output/v4",
        "command": "procedure." + operation,
        "result": payload,
    }
    monkeypatch.setattr(
        admission.subprocess,
        "run",
        Mock(
            return_value=subprocess.CompletedProcess(
                [], 1, stdout=json.dumps(envelope).encode(), stderr=b""
            )
        ),
    )
    client = admission.NativeClient(repository, "explicit-synthetic-binary")
    with pytest.raises(bundles.BundleError) as caught:
        client.read(
            ["procedure", operation, "--", "source.yaml"],
            "procedure." + operation,
            None,
        )
    assert caught.value.code == "native-invalid"
    assert caught.value.details["native_result"] == payload
    assert caught.value.details["native_exit_status"] == 1


def test_native_authoring_malformed_machine_output_and_missing_process_are_distinct(
    repository, monkeypatch
):
    envelope = {
        "schema": "podway.output/v4",
        "command": "procedure.vet",
        "result": {
            "schema": "podway.procedure-diagnostics-result/v1",
            "valid": "false",
        },
    }
    monkeypatch.setattr(
        admission.subprocess,
        "run",
        Mock(
            return_value=subprocess.CompletedProcess(
                [], 0, stdout=json.dumps(envelope).encode(), stderr=b""
            )
        ),
    )
    client = admission.NativeClient(repository, "synthetic")
    assert_code(
        "unsupported-runtime",
        lambda: client.read(["procedure", "vet"], "procedure.vet", None),
    )
    monkeypatch.setattr(
        admission.subprocess, "run", Mock(side_effect=FileNotFoundError())
    )
    assert_code(
        "runtime-failure",
        lambda: client.read(["procedure", "vet"], "procedure.vet", None),
    )


def test_typed_review_route_alias_is_supported_without_claiming_control_continuity(
    repository,
):
    value = assignment(repository)
    plan = value["target"]["procedure_plan"]
    draft = plan["drafts"][0]
    draft["document"]["node_definitions"]["deliver"]["items"].append(
        {
            "id": "selected-provider",
            "type": "choice",
            "prompt": "Record the approved route",
            "required": True,
            "choices": ["herdr"],
        }
    )
    draft["mapping"]["nodes"]["deliver"]["capabilities"] = [
        {
            "signature": "aquarium.task.review-routing/v2",
            "fields": {"effective-review-route": "selected-provider"},
        }
    ]
    plan["review"] = {
        "route": "herdr",
        "team": ["Claude"],
        "transmission": ["approved exact source"],
    }
    value["authority"]["review"] = copy.deepcopy(plan["review"])
    result = prep.review_fit(draft["document"], draft["mapping"], plan["review"])
    assert result["status"] == "not-established"
    assert result["declarations_checked"] == [
        {"node": "deliver", "item": "selected-provider"}
    ]
    draft["document"]["node_definitions"]["deliver"]["items"][-1]["choices"] = [
        "mulgae"
    ]
    assert_code(
        "incompatible",
        lambda: prep.review_fit(draft["document"], draft["mapping"], plan["review"]),
    )


def test_identity_collision_and_positive_revision_use_discovered_custom_extensions(
    repository, monkeypatch
):
    assignment(repository)
    root = repository / "definitions"
    root.mkdir()
    native, _ = authored()
    native["id"] = "aquarium-adapt-task-existing"
    native["version"] = "9"
    path = root / "history.custom"
    path.write_text(yaml.safe_dump(native))
    revision = {
        "revision_of": {
            "path": str(path.relative_to(repository)),
            "sha256": bundles.sha256(path.read_bytes()),
        }
    }
    assert prep.allocate_identity(repository, [root], "task", revision) == (
        native["id"],
        "10",
    )
    sequence = iter(["existing", "fresh"])
    monkeypatch.setattr(
        prep.uuid, "uuid4", lambda: type("Token", (), {"hex": next(sequence)})()
    )
    assert prep.allocate_identity(repository, [root], "task", {}) == (
        "aquarium-adapt-task-fresh",
        "1",
    )


def test_generated_candidates_cannot_enter_known_source_admission(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    client = PairOracle(repository)
    result = prep.prepare(repository, value, client=client)
    target = result["assignment"]["target"]["prepared_definition"]
    assert target["base"]["digest"] != target["base"]["source_sha256"]
    assert_code(
        "not-established",
        lambda: admission.known_source(
            Path(target["source_path"]).read_bytes(),
            group_source=Path(target["group_path"]).read_bytes(),
        ),
    )
    assert (
        bundles.resolve_bundle(
            repository,
            ["definitions"],
            pair_key(result["binding"]),
            native_identity=client.pair_identity,
        )["status"]
        == "missing"
    )


def test_adaptive_structures_differ_in_actual_production_evidence_and_guards(
    repository,
):
    produced = []
    for performance_work in (False, True):
        value = assignment(repository, performance=performance_work)
        document, mapping = authored(performance_work)
        coverage = value["target"]["procedure_plan"]["drafts"][0]["coverage"]
        proof = prep.fit(
            value, prep.requirements(repository, value), document, mapping, coverage
        )
        assert proof["coverage"] == coverage
        produced.append((document, mapping))
    (documentation, documentation_mapping), (performance, performance_mapping) = (
        produced
    )
    assert (
        documentation["node_definitions"]["deliver"]["items"][0]["id"]
        == "documentation"
    )
    assert performance["node_definitions"]["measure"]["items"][0]["type"] == "integer"
    branch = next(
        node for node in performance["graph"]["nodes"] if node["id"] == "classify"
    )
    assert branch["routes"]["tune"]["to"] != branch["routes"]["preserve"]["to"]
    options = performance["node_definitions"]["classify"]["options"]
    assert options[0]["guards"][0]["at_least"] == 101
    assert options[1]["guards"][0]["at_most"] == 100
    assert len(documentation_mapping["obligations"]["original-work"]["producers"]) == 1
    assert len(performance_mapping["obligations"]["original-work"]["producers"]) == 2
    assessment = next(
        node for node in performance["graph"]["nodes"] if node["id"] == "assess"
    )
    assert {row["node"] for row in assessment["evidence_from"]} == {
        "measure",
        "deliver",
        "preserve",
    }


def test_ordinary_assignment_contract_and_existing_goal_checkpoint_are_preserved(
    repository,
):
    from adaptive_suitability import qualify_prepared

    value, record = package_preparation(repository, "epic-handler", "goal")
    invalid = copy.deepcopy(value)
    invalid.pop("native")
    assert_code("incompatible", lambda: prep.select(repository, invalid))
    client = package_oracle(repository, record)
    prepared = prep.prepare(repository, value, client=client)
    current = prepared["assignment"]
    assert current["checkpoint"] == value["checkpoint"]
    qualified = qualify_prepared(repository, current, client=client)
    assert qualified["status"] == "qualified-known"
    assert qualified["bootstrap"] is None


@pytest.mark.parametrize("grant", [False, "true", None])
def test_preparation_permission_is_explicit_boolean(repository, grant):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    value["authority"]["preparation"]["native_authoring"] = grant
    client = PairOracle(repository)
    assert_code(
        "authority-required", lambda: prep.prepare(repository, value, client=client)
    )
    assert client.calls == []
    assert not (repository / "definitions").exists()


def test_known_reuse_does_not_acquire_new_authoring_gates(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=True)
    client = PairOracle(repository)
    result = prep.prepare(repository, value, client=client)
    assert (
        result["assignment"]["target"]["prepared_definition"]["assessment"]["status"]
        == "compatible"
    )
    assert all(isinstance(call, str) for call in client.calls)
    assert "preview-pair" in client.calls


@pytest.mark.parametrize(
    "changed,exit_status,code",
    [
        (True, 1, "native-invalid"),
        (True, 0, "native-invalid"),
        ("true", 0, "unsupported-runtime"),
    ],
)
def test_native_format_check_typed_source_gate(
    repository, monkeypatch, changed, exit_status, code
):
    payload = {
        "schema": "podway.procedure-source-result/v1",
        "changed": changed,
        "target_schema": "podway.procedure/v2",
    }
    envelope = {
        "schema": "podway.output/v4",
        "command": "procedure.format",
        "result": payload,
    }
    monkeypatch.setattr(
        admission.subprocess,
        "run",
        Mock(
            return_value=subprocess.CompletedProcess(
                [], exit_status, stdout=json.dumps(envelope).encode(), stderr=b""
            )
        ),
    )
    client = admission.NativeClient(repository, "synthetic")
    assert_code(
        code,
        lambda: client.read(
            ["procedure", "format", "--check", "--", "source.yaml"],
            "procedure.format",
            {"podway.procedure-source-result/v1"},
        ),
    )


def test_authoring_checks_require_supported_result_schemas(repository):
    native, _ = authored()
    path = repository / "source.yaml"
    path.write_text(yaml.safe_dump(native))
    client = Oracle(repository)
    prep.author_checks(client, path, format_source=True)
    calls = {call.args[1]: call.args[2] for call in client.read.call_args_list}
    assert calls["procedure.format"] == {
        "podway.procedure-source-result/v1",
        "podway.procedure-diagnostics-result/v1",
    }
    for operation in ["validate", "vet", "lint"]:
        assert calls["procedure." + operation] == {
            "podway.procedure-diagnostics-result/v1"
        }


@pytest.mark.parametrize(
    "invalid", [None, [], {"schema": "aquarium.assignment/v3", "role": "evaluator"}]
)
def test_library_rejects_invalid_ordinary_assignment_without_attribute_errors(
    repository, invalid
):
    assert_code("incompatible", lambda: prep.select(repository, invalid))


def test_boolean_adequacy_or_limitation_is_not_current_fit_evidence(repository):
    value = assignment(repository)
    value["target"]["procedure_plan"]["source_dispositions"][
        "aquarium-task-v2.yaml"
    ] = True
    assert_code("not-established", lambda: prep.select(repository, value))


def select_herdr(value):
    review = {
        "route": "herdr",
        "team": ["Claude"],
        "transmission": ["approved exact source"],
    }
    value["authority"]["review"] = copy.deepcopy(review)
    value["target"]["procedure_plan"]["review"] = review


def test_provider_specialized_source_preserves_review_envelope_until_independent_fit(
    repository,
):
    from adaptive_suitability import qualify_prepared
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    select_herdr(value)
    native = PairOracle(repository)
    result = prep.prepare(repository, value, client=native)
    prepared = result["assignment"]
    assert prepared["authority"] == value["authority"]
    assert (
        prepared["target"]["prepared_definition"]["coverage_plan"]["review"]
        == value["authority"]["review"]
    )
    assert (
        qualify_prepared(repository, prepared, client=native)["status"]
        == "assessment-required"
    )


def test_unrelated_same_name_choice_is_bookkeeping_not_a_route_capability(repository):
    value = assignment(repository)
    select_herdr(value)
    draft = value["target"]["procedure_plan"]["drafts"][0]
    draft["document"]["node_definitions"]["finish"]["items"].append(
        {
            "id": "review-route",
            "type": "choice",
            "required": True,
            "prompt": "Classify a historical example in the delivered document",
            "choices": ["example-a", "example-b"],
        }
    )
    selected = prep.review_fit(
        draft["document"], draft["mapping"], value["authority"]["review"]
    )
    assert selected["declarations_checked"] == []
    assert selected["status"] == "not-established"


def test_actual_mapped_route_contradiction_rejects_at_owning_placement(repository):
    value = assignment(repository)
    select_herdr(value)
    draft = value["target"]["procedure_plan"]["drafts"][0]
    draft["mapping"]["nodes"]["deliver"]["capabilities"] = [
        {
            "signature": "aquarium.task.review-routing/v2",
            "fields": {"effective-review-route": "provider"},
        }
    ]
    draft["document"]["node_definitions"]["deliver"]["items"].append(
        {
            "id": "provider",
            "type": "choice",
            "required": True,
            "prompt": "Select the current technical reviewer",
            "choices": ["mulgae"],
        }
    )
    assert_code(
        "incompatible",
        lambda: prep.review_fit(
            draft["document"], draft["mapping"], value["authority"]["review"]
        ),
    )
    draft["document"]["node_definitions"]["deliver"]["items"][-1]["choices"] = ["herdr"]
    selected = prep.review_fit(
        draft["document"], draft["mapping"], value["authority"]["review"]
    )
    assert selected["declarations_checked"] == [{"node": "deliver", "item": "provider"}]
    assert selected["status"] == "not-established"


@pytest.mark.parametrize(
    "identifier,version",
    [
        (["broken"], "1"),
        ("foreign-source", ["1"]),
        (True, "1"),
        ("foreign-source", None),
        ("foreign-source", 1),
    ],
)
def test_invalid_historical_identity_types_are_diagnostic_not_authoring_blockers(
    repository, identifier, version
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    root = repository / "definitions"
    root.mkdir()
    (root / "broken.old").write_text(
        yaml.safe_dump(
            {"schema": "podway.procedure/v2", "id": identifier, "version": version}
        )
    )
    result = prep.prepare(repository, value, client=PairOracle(repository))
    _, diagnostics = prep.discover(repository, {"discovery_roots": ["definitions"]})
    assert result["status"] == "prepared"
    assert any(
        row.get("path") == "definitions/broken.old"
        and row["status"] == "native-invalid"
        for row in diagnostics
    )


def test_foreign_nondigit_native_versions_remain_valid_discovery_identities(repository):
    assignment(repository)
    root = repository / "definitions"
    root.mkdir()
    native, _ = authored()
    native.update(id="foreign-source", version="stable+한글")
    path = root / "foreign.old"
    path.write_text(yaml.safe_dump(native))
    found, diagnostics = prep.discover(repository, {"discovery_roots": ["definitions"]})
    assert any(
        row["id"] == native["id"] and row["version"] == native["version"]
        for row in found
    )
    assert diagnostics == []
    identifier, version = prep.allocate_identity(repository, [root], "task", {})
    assert identifier.startswith("aquarium-adapt-task-")
    assert version == "1"


def test_known_reuse_preserves_structural_review_contract_without_extra_suitability(
    repository,
):
    from adaptive_suitability import qualify_prepared
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, reuse=True)
    select_herdr(value)
    client = PairOracle(repository)
    result = prep.prepare(repository, value, client=client)
    qualified = qualify_prepared(repository, result["assignment"], client=client)
    assert qualified["status"] == "qualified-known"
    assert qualified["bootstrap"] is None
    assert qualified["binding"] == result["binding"]


def test_unknown_operation_field_names_do_not_establish_review_semantics(repository):
    value = assignment(repository)
    select_herdr(value)
    draft = value["target"]["procedure_plan"]["drafts"][0]
    draft["mapping"]["nodes"]["deliver"]["capabilities"] = [
        {
            "signature": "example.unknown-operation/v1",
            "fields": {"review-route": "historical-provider"},
        }
    ]
    draft["document"]["node_definitions"]["deliver"]["items"].append(
        {
            "id": "historical-provider",
            "type": "choice",
            "required": True,
            "prompt": "Classify the historical sample",
            "choices": ["mulgae"],
        }
    )
    selected = prep.review_fit(
        draft["document"], draft["mapping"], value["authority"]["review"]
    )
    assert selected["status"] == "not-established"
    assert selected["declarations_checked"] == []


def managed_custom(repository):
    from test_procedure_alignment_contracts import historical_package_file

    path = repository / ".podway/procedures/aquarium-task-v2.yaml"
    path.parent.mkdir(parents=True)
    native = yaml.safe_load(
        historical_package_file("podway/procedures/aquarium-task-v2.yaml")
    )
    native["node_definitions"]["plan-record"]["instructions"].append(
        "Preserve the repository-specific API error guarantee."
    )
    path.write_text(yaml.safe_dump(native, sort_keys=False))
    return path


@pytest.fixture
def adopted_group(repository):
    from test_adaptive_admission_v3_unit import package

    _, group, _ = package()
    path = repository / ".podway/procedures/aquarium-task-default-v3.yaml"
    path.parent.mkdir(parents=True)
    native = yaml.safe_load(group)
    entry = native["graph"]["entry"]
    use = next(row["use"] for row in native["graph"]["nodes"] if row["id"] == entry)
    native["node_definitions"][use]["instructions"].append(
        "Preserve the repository-specific API error guarantee."
    )
    path.write_text(yaml.safe_dump(native, sort_keys=False))
    return path


@pytest.mark.parametrize("reuse", [False, True])
def test_actual_managed_custom_authority_precedes_fit_even_outside_discovery_roots(
    repository, adopted_group, reuse
):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only", reuse=reuse)
    with pytest.raises(bundles.BundleError, match="Adopted v3 source needs"):
        prep.select(repository, value)
    value["target"]["procedure_plan"]["customization_disposition"] = (
        "Preserve the repository-specific API error guarantee in the original-source assessment."
    )
    selected = prep.select(repository, value)
    authority = selected["coverage_plan"]["source_authority"]
    [source] = authority["managed_sources"]
    assert source["classification"] == "local_customization"
    assert source["sha256"] == bundles.sha256(adopted_group.read_bytes())
    assert source["original_text"] == adopted_group.read_text()
    assert (
        authority["semantic_completeness"]
        == "requires-independent-original-source-assessment"
    )
    assert selected["kind"] == ("reuse" if reuse else "draft")


def test_meaningful_managed_preservation_basis_permits_approved_preparation(
    repository, adopted_group
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    origin = adopted_group.read_bytes()
    value["target"]["procedure_plan"]["customization_disposition"] = (
        "Retain the custom API error guarantee and independently assess its complete original source."
    )
    result = prep.prepare(repository, value, client=PairOracle(repository))
    exact = result["assignment"]["target"]["prepared_definition"]
    assert result["status"] == "prepared"
    assert (
        exact["coverage_plan"]["source_authority"]["managed_sources"][0][
            "classification"
        ]
        == "local_customization"
    )
    assert adopted_group.read_bytes() == origin


def test_arbitrary_same_id_template_is_not_adopted_authority(repository):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    path = repository / "definitions/templates/aquarium-task-v3.yaml"
    path.parent.mkdir(parents=True)
    path.write_bytes(package()[0] + b"\n# Optional template example\n")
    assert (
        prep.select(repository, value)["coverage_plan"]["source_authority"][
            "managed_sources"
        ]
        == []
    )


def test_static_managed_provenance_reads_v3_pair_and_preserves_legacy_bytes(repository):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import pair_assignment
    from test_procedure_alignment_contracts import historical_package_file

    legacy = repository / ".podway/procedures/aquarium-task-v2.yaml"
    legacy.parent.mkdir(parents=True)
    raw = historical_package_file("podway/procedures/aquarium-task-v2.yaml")
    legacy.write_bytes(raw)
    base, group, _ = package()
    for name, data in (
        ("aquarium-task-v3.yaml", base),
        ("aquarium-task-default-v3.yaml", group),
    ):
        (legacy.parent / name).write_bytes(data)
    value = pair_assignment(repository, mode="plan-only")
    authority = prep.select(repository, value)["coverage_plan"]["source_authority"]
    assert [row["sha256"] for row in authority["managed_sources"]] == [
        bundles.sha256(base),
        bundles.sha256(group),
    ]
    assert all(
        row["classification"] == "current_canonical"
        for row in authority["managed_sources"]
    )
    assert legacy.read_bytes() == raw


def run_preparation_cli(repository, raw, *, podway=None):
    return subprocess.run(
        [
            sys.executable,
            str(SHARED / "prepare_adaptive_procedure.py"),
            "--repository",
            str(repository),
            "--assignment",
            "-",
            *(["--podway", str(podway)] if podway is not None else []),
        ],
        input=raw,
        text=True,
        capture_output=True,
        check=False,
    )


@pytest.mark.parametrize("invalid", [5, [{}], [], 0, False])
@pytest.mark.parametrize("reference", ["base", "group"])
def test_malformed_source_references_return_public_json_errors(
    repository, reference, invalid
):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only", reuse=True)
    candidate = value["target"]["procedure_plan"]["candidates"][0]
    candidate.pop("installed")
    base, group, binding = package()
    for name, raw in (
        ("base", base),
        ("group", group),
        ("binding", canonical_json(binding)),
    ):
        (repository / name).write_bytes(raw)
        candidate[name] = {"path": name, "sha256": bundles.sha256(raw)}
    candidate[reference] = invalid
    value["target"]["procedure_plan"]["source_dispositions"][
        "podway/procedures/aquarium-task-v3.yaml"
    ] = "Use only the explicitly selected pair reference for this test."
    before = {path.relative_to(repository) for path in repository.rglob("*")}
    result = run_preparation_cli(
        repository, json.dumps(value), podway=repository / "must-not-run"
    )
    assert result.returncode == 2 and result.stderr == ""
    outcome = json.loads(result.stdout)
    assert outcome["status"] in {"invalid-input", "not-established"}
    assert "Traceback" not in result.stdout
    assert {path.relative_to(repository) for path in repository.rglob("*")} == before


def test_valid_adaptation_and_revision_references_prepare_normally(repository):
    from adaptive_definitions import GROUP_V1, native_document
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    native = PairOracle(repository)
    value = pair_assignment(repository)
    first = prep.prepare(repository, value, client=native)
    kept = first["assignment"]["target"]["prepared_definition"]
    draft = value["target"]["procedure_plan"]["drafts"][0]
    draft.pop("installed")
    draft.pop("composition")
    draft["kind"] = "author"
    for name, field in (
        ("base", "source_path"),
        ("group", "group_path"),
        ("binding", "binding_path"),
    ):
        path = Path(kept[field])
        draft[name] = {
            "path": str(path.relative_to(repository)),
            "sha256": bundles.sha256(path.read_bytes()),
        }
    group = native_document(Path(kept["group_path"]).read_bytes(), GROUP_V1)
    draft["group_document"] = {
        **group,
        "purpose": "Retain the established scope and assess a bounded local change.",
    }
    revised = prep.prepare(repository, value, client=native)
    assert revised["binding"]["base"] == first["binding"]["base"]
    assert revised["binding"]["group"]["id"] == group["id"]
    assert revised["binding"]["group"]["version"] == "2"


def test_new_pair_preparation_assigns_initial_managed_identity(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository)
    result = prep.prepare(repository, value, client=PairOracle(repository))
    assert result["binding"]["base"]["id"].startswith("aquarium-adapt-task-")
    assert result["binding"]["base"]["version"] == "1"


@pytest.mark.parametrize(
    "field,invalid",
    [
        ("source_dispositions", None),
        ("source_dispositions", []),
        ("criterion_links", None),
        ("criterion_links", []),
    ],
)
def test_malformed_optional_containers_return_typed_json(repository, field, invalid):
    value = assignment(repository)
    value["target"]["procedure_plan"][field] = invalid
    result = run_preparation_cli(repository, json.dumps(value))
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "invalid-input"
    assert result.stderr == ""


@pytest.mark.parametrize("case", ["source", "candidate", "mapping-nodes", "section"])
def test_nested_malformed_assignment_is_json_failure(repository, case):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    plan = value["target"]["procedure_plan"]
    if case == "source":
        value["work"]["requirement_sources"] = ["not-an-object"]
    elif case == "candidate":
        plan["candidates"] = ["not-an-object"]
    elif case == "mapping-nodes":
        plan["drafts"] = [5]
    else:
        value["work"]["requirement_sources"][0].pop("format")
        value["work"]["requirement_sources"][0]["section"] = ["unsupported"]
    result = run_preparation_cli(repository, json.dumps(value))
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "invalid-input"
    assert result.stderr == ""


def test_deep_json_parser_returns_typed_json_without_numeric_caps(repository):
    result = run_preparation_cli(repository, "[" * 2000 + "]" * 2000)
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "invalid-input"
    assert result.stderr == ""


@pytest.mark.parametrize("fence", ["```", "~~~~"])
def test_markdown_section_preserves_fenced_heading_text_and_real_boundaries(fence):
    body = (
        "First obligation.\n"
        + fence
        + "\n# Run the migration\nAcceptance\n----------\n"
        + fence
        + "\nSecond obligation.\n### Details\nPreserve errors.\n"
    )
    text_value = (
        "# Scope\nUnselected.\n## Acceptance\n" + body + "## Following\nOutside.\n"
    )
    assert prep.markdown_section(text_value, "## Acceptance") == body


def test_markdown_duplicate_heading_is_ambiguous_and_setext_selector_is_supported():
    assert_code(
        "not-established",
        lambda: prep.markdown_section(
            "## Acceptance\nA\n## Acceptance\nB\n", "## Acceptance"
        ),
    )
    assert (
        prep.markdown_section(
            "Goal\n====\nFirst.\nSubgoal\n-------\nSecond.\nNext\n====\nOutside.\n",
            "Goal",
        )
        == "First.\nSubgoal\n-------\nSecond.\n"
    )
    assert (
        prep.markdown_section("  ## Goal\nBody.\n## Next\nOutside.\n", "## Goal")
        == "Body.\n"
    )
    assert_code(
        "not-established", lambda: prep.markdown_section("No headings here.", "Goal")
    )


@pytest.mark.parametrize("role", ["adopted_customization", "adopted", None, []])
def test_unknown_requirement_role_cannot_silently_drop_source(repository, role):
    value = assignment(repository)
    value["work"]["requirement_sources"][0]["role"] = role
    assert_code("invalid-input", lambda: prep.select(repository, value))


@pytest.mark.parametrize("family", ["Task", "unknown", []])
def test_unknown_requirement_family_cannot_silently_drop_source(repository, family):
    value = assignment(repository)
    value["work"]["requirement_sources"][0]["family"] = family
    assert_code("invalid-input", lambda: prep.select(repository, value))


def test_recognized_optional_and_other_family_sources_remain_conditional(repository):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    for role, family in [
        ("template", None),
        ("historical", "task"),
        ("requirements", "design"),
    ]:
        value["work"]["requirement_sources"].append(
            {
                "id": role + str(family),
                "path": "absent.optional",
                "sha256": "absent",
                "role": role,
                "family": family,
            }
        )
    assert prep.select(repository, value)["kind"] == "draft"


@pytest.mark.parametrize("disposition", [True, ["preserve"], {"preserve": True}])
def test_truthy_custom_disposition_is_not_preservation_basis(repository, disposition):
    value = assignment(repository)
    managed_custom(repository)
    value["target"]["procedure_plan"]["customization_disposition"] = disposition
    assert_code("not-established", lambda: prep.select(repository, value))


@pytest.mark.parametrize(
    "invalid",
    [
        "reviewed: 2023-02-29\n",
        "value: !!int nope\n",
        "value: !!float nope\n",
        "value: " + "[" * 2000 + "]" * 2000,
    ],
)
def test_constructor_and_depth_failures_are_per_file_history_diagnostics(
    repository, invalid
):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, mode="plan-only")
    path = repository / "definitions/old.invalid"
    path.parent.mkdir()
    path.write_text(invalid)
    assert prep.select(repository, value)["kind"] == "draft"
    _, diagnostics = prep.discover(repository, {"discovery_roots": ["definitions"]})
    assert any(
        row.get("path") == "definitions/old.invalid"
        and row["status"] == "native-invalid"
        for row in diagnostics
    )
    assert prep.allocate_identity(repository, [path.parent], "task", {})[1] == "1"
    assert_code(
        "native-invalid",
        lambda: prep.document(
            repository,
            {
                "path": str(path.relative_to(repository)),
                "sha256": bundles.sha256(path.read_bytes()),
            },
        ),
    )


def drift_setup(repository, case):
    from test_adaptive_admission_v3_unit import package
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, reuse=True)
    draft = value["target"]["procedure_plan"]["candidates"][0]
    draft.pop("installed")
    source, group, binding = package()
    for member, raw in (
        ("base", source),
        ("group", group),
        ("binding", canonical_json(binding)),
    ):
        path = repository / member
        path.write_bytes(raw)
        draft[member] = {"path": path.name, "sha256": bundles.sha256(raw)}
    value["target"]["procedure_plan"]["source_dispositions"][
        "podway/procedures/aquarium-task-v3.yaml"
    ] = "Use the exact local authorized pair and verify its current bytes."
    return value, repository / case


@pytest.mark.parametrize("case", ["group", "binding", "base"])
def test_candidate_member_drift_stops_before_native_or_writes(repository, case):
    from test_adaptive_preparation_v3_unit import PairOracle

    value, path = drift_setup(repository, case)
    path.write_bytes(path.read_bytes() + b"\n")
    client = PairOracle(repository)
    assert_code("source-drift", lambda: prep.prepare(repository, value, client=client))
    assert client.calls == []
    assert not (repository / "definitions/.candidates").exists()


@pytest.mark.parametrize("case", ["group", "binding", "base", "requirements.json"])
def test_mid_preparation_original_basis_drift_cleans_owned_stage(repository, case):
    from test_adaptive_preparation_v3_unit import PairOracle

    value, path = drift_setup(repository, case)
    client = PairOracle(repository)
    original = client.preview_pair

    def mutate(base, group, *, installed=False):
        checked = original(base, group, installed=installed)
        if base.parent.name.startswith(".prepare-"):
            path.write_bytes(path.read_bytes() + b"\n")
        return checked

    client.preview_pair = mutate
    assert_code("source-drift", lambda: prep.prepare(repository, value, client=client))
    assert not list((repository / "definitions/.candidates").glob(".prepare-*"))


@pytest.mark.parametrize("change", ["tuple", "source"])
def test_native_tuple_and_raw_source_currency_are_distinct(repository, change):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, reuse=True)
    client = PairOracle(repository)
    original = client.preview_pair

    def mutate(base, group, *, installed=False):
        result = original(base, group, installed=installed)
        if base.parent.name.startswith(".prepare-"):
            if change == "tuple":
                key = result["group"]["key"]
                result["group"]["key"] = (*key[:2], bundles.sha256(b"foreign tuple"))
            else:
                group.write_bytes(
                    group.read_bytes() + b"\n# Source bytes changed after preview\n"
                )
        return result

    client.preview_pair = mutate
    assert_code("source-drift", lambda: prep.prepare(repository, value, client=client))
    assert not list((repository / "definitions/.candidates").glob(".prepare-*"))


def test_identical_known_candidate_reuses_existing_exact_bundle(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=True)
    first = prep.prepare(repository, value, client=PairOracle(repository))
    second = prep.prepare(repository, value, client=PairOracle(repository))
    assert (
        first["assignment"]["target"]["prepared_definition"]["path"]
        == second["assignment"]["target"]["prepared_definition"]["path"]
    )
    assert first["binding"] == second["binding"]
    assert (
        len(
            [
                path
                for path in (repository / "definitions/.candidates").iterdir()
                if path.is_dir()
            ]
        )
        == 1
    )


def test_valid_evaluator_assignment_reaches_executor_role_boundary(repository):
    value = assignment(repository)
    value["role"] = "evaluator"
    spec = importlib.util.spec_from_file_location(
        "role_boundary_assignment",
        ROOT / "plugins/aquarium/skills/goal-evaluator/scripts/ordinary_assignment.py",
    )
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    assert validator.prepare(value) == value
    assert_code("incompatible", lambda: prep.select(repository, value))


def test_retention_parent_identity_change_cannot_redirect_publication(
    repository, monkeypatch
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    client = PairOracle(repository)
    original = client.author_v3
    saved = repository / "saved-candidates"

    def replace_parent(*args, **kwargs):
        result = original(*args, **kwargs)
        stage = Path(args[0]).parent
        local = stage.parent
        local.rename(saved)
        local.mkdir()
        replacement = local / stage.name
        replacement.mkdir()
        (replacement / "procedure.yaml").write_bytes(
            (saved / stage.name / "procedure.yaml").read_bytes()
        )
        (replacement / "sentinel").write_text("preserve replacement")
        return result

    monkeypatch.setattr(client, "author_v3", replace_parent)
    assert_code("unsafe", lambda: prep.prepare(repository, value, client=client))
    assert list((repository / "definitions/.candidates").glob(".prepare-*/sentinel"))
    assert not list(saved.glob(".prepare-*"))


def test_unowned_stage_replacement_is_never_cleaned_or_published(repository):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    client = PairOracle(repository)
    original = client.preview_pair
    replaced = []

    def replace_stage(path, group, *, installed=False):
        key = original(path, group, installed=installed)
        stage = Path(path).parent
        if not replaced and stage.name.startswith(".prepare-"):
            moved = stage.with_name(stage.name + "-owned")
            stage.rename(moved)
            stage.mkdir()
            (stage / "procedure.yaml").write_bytes(
                (moved / "procedure.yaml").read_bytes()
            )
            (stage / "sentinel").write_text("unowned replacement")
            replaced.append(stage)
        return key

    client.preview_pair = replace_stage
    assert_code("missing", lambda: prep.prepare(repository, value, client=client))
    assert (replaced[0] / "sentinel").read_text() == "unowned replacement"
    assert (replaced[0] / "procedure.yaml").is_file()


def test_competing_publication_target_is_preserved_with_typed_conflict(
    repository, monkeypatch
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    original = prep._rename_exclusive
    targets = []

    def compete(parent, temporary, candidate):
        path = repository / "definitions/.candidates" / candidate
        path.mkdir()
        (path / "sentinel").write_text("competing target")
        targets.append(path)
        return original(parent, temporary, candidate)

    monkeypatch.setattr(prep, "_rename_exclusive", compete)
    assert_code(
        "missing",
        lambda: prep.prepare(repository, value, client=PairOracle(repository)),
    )
    assert (targets[0] / "sentinel").read_text() == "competing target"
    assert not list((repository / "definitions/.candidates").glob(".prepare-*"))


def test_postpublication_bundle_bytes_are_verified_before_success(
    repository, monkeypatch
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    original = prep._rename_exclusive

    def corrupt(parent, temporary, candidate):
        result = original(parent, temporary, candidate)
        path = repository / "definitions/.candidates" / candidate / "group.yaml"
        path.write_bytes(path.read_bytes() + b"\n# Changed after publication\n")
        return result

    monkeypatch.setattr(prep, "_rename_exclusive", corrupt)
    assert_code(
        "corrupt",
        lambda: prep.prepare(repository, value, client=PairOracle(repository)),
    )


def test_cleanup_failure_is_explicit_and_preserves_original_failure(
    repository, monkeypatch
):
    from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment

    value = pair_assignment(repository, mode="prepare", reuse=False)
    client = PairOracle(repository)
    client.author_v3 = Mock(
        side_effect=bundles.BundleError(
            "native-invalid", "Synthetic authoring rejection"
        )
    )
    original = prep.os.unlink

    def fail_cleanup(path, *args, **kwargs):
        if path == "procedure.yaml" and "dir_fd" in kwargs:
            raise PermissionError("Synthetic cleanup denial")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(prep.os, "unlink", fail_cleanup)
    with pytest.raises(bundles.BundleError) as caught:
        prep.prepare(repository, value, client=client)
    assert caught.value.code == "runtime-failure"
    assert caught.value.details["preparation_failure"] == "native-invalid"
    assert list(
        (repository / "definitions/.candidates").glob(".prepare-*/procedure.yaml")
    )


def test_markdown_closing_fence_followed_by_thematic_break_preserves_whole_body():
    body = "First obligation.\n\n```text\n# Example\n```\n---\nSecond obligation.\n\n"
    assert (
        prep.markdown_section("## Target\n" + body + "## Next\nOther.\n", "## Target")
        == body
    )
    assert (
        prep.markdown_section(
            "Target\n------\nFirst.\n\nNext\n----\nOther.\n", "Target"
        )
        == "First.\n\n"
    )


@pytest.mark.parametrize(
    "previous", ["### Nested", "- List item", "> Quoted heading", "***"]
)
def test_markdown_block_structure_is_not_a_setext_paragraph_title(previous):
    body = previous + "\n---\nSecond obligation.\n"
    assert (
        prep.markdown_section("## Target\n" + body + "## Next\nOther.\n", "## Target")
        == body
    )


@pytest.mark.parametrize(
    "case",
    [
        "obligations-list",
        "definition-scalar",
        "obligation-scalar",
        "capability-fields-list",
        "definition-items-scalar",
    ],
)
def test_consumed_fit_containers_fail_as_public_json_input_errors(repository, case):
    from test_adaptive_admission_v3_unit import documents, package
    from test_adaptive_preparation_v3_unit import pair_assignment

    _, group, mapping = documents()
    base_raw, group_raw, _ = package()
    value = pair_assignment(repository, mode="plan-only", reuse=True)
    plan = value["target"]["procedure_plan"]
    draft = plan["candidates"][0]
    for name, raw in (("base", base_raw), ("group", group_raw)):
        (repository / name).write_bytes(raw)
        draft[name] = {"path": name, "sha256": bundles.sha256(raw)}
    draft.pop("installed")
    draft["mapping"] = mapping
    plan["source_dispositions"]["podway/procedures/aquarium-task-v3.yaml"] = (
        "Inspect the explicitly supplied subject pair."
    )
    check = group["node_definitions"][
        next(row["use"] for row in group["graph"]["nodes"] if row["id"] == "implement")
    ]
    if case == "obligations-list":
        draft["mapping"]["obligations"] = []
    elif case == "definition-scalar":
        draft["group"] = 5
    elif case == "obligation-scalar":
        draft["mapping"]["obligations"][next(iter(mapping["obligations"]))] = 5
    elif case == "capability-fields-list":
        draft["mapping"]["nodes"]["group"]["implement"]["capabilities"] = [
            {"signature": "unknown", "fields": []}
        ]
    else:
        check["items"] = 5
        (repository / "group").write_bytes(canonical_json(group))
        digest = bundles.sha256((repository / "group").read_bytes())
        mapping["group"]["source_sha256"] = draft["group"]["sha256"] = digest
    result = run_preparation_cli(repository, json.dumps(value))
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] in {
        "incompatible",
        "invalid-input",
        "not-established",
        "runtime-failure",
    }
    assert result.stderr == ""


def member_preparation(repository):
    from adaptive_definitions import BASE_V3, GROUP_V1, native_document

    value, record = package_preparation(repository, "epic-squad", "goal")
    base, group, binding = admission.read_pair_package(record)
    native = native_document(base, BASE_V3), native_document(group, GROUP_V1)
    value["work"]["task"] = "TASK-001"
    plan = value["target"]["procedure_plan"]
    plan.update(
        family="goal", entrypoint="epic-squad", review={"route": "not-required"}
    )
    value["authority"]["review"] = {"route": "not-required"}
    criteria = prep.requirements(repository, value)
    scope = {
        "task": "TASK-001",
        "criteria": [
            {
                "criterion": identifier,
                "part": part["id"],
                "source": row["source"],
                "source_sha256": row["source_sha256"],
                "due": [
                    {
                        "clause": part["text"],
                        "basis": "Current Task obligation from full original sources",
                    }
                ],
                "later": [
                    {
                        "clause": part["text"],
                        "basis": "Shared duty also applies to the downstream Task",
                    }
                ],
                "gates": [],
            }
            for identifier, row in criteria.items()
            for part in row["parts"]
        ],
    }
    plan["member_scope"] = scope
    coverage = [
        {
            "criterion": row["criterion"],
            "part": row["part"],
            "obligation": next(iter(binding["obligations"])),
            "reason": "Complete source retained; independent full plan/scope judgment remains due",
        }
        for row in scope["criteria"]
    ]
    return value, criteria, native, binding, coverage


def test_member_fit_retains_full_inventory_and_shared_applicability(repository):
    value, original, native, binding, coverage = member_preparation(repository)
    current = prep.requirements(repository, value)
    assert current == original
    result = prep.fit_pair(value, current, *native, binding, coverage)
    assert result["criteria"] == original
    assert result["member_scope"] == value["target"]["procedure_plan"]["member_scope"]
    assert (
        result["semantic_completeness"]
        == "requires-independent-original-source-assessment"
    )


@pytest.mark.parametrize(
    "fault",
    [
        "task",
        "missing",
        "duplicate",
        "unknown",
        "unreadable-clause",
        "basis",
        "null",
        "foreign-owner",
        "source-pin",
    ],
)
def test_member_fit_refuses_untraceable_or_incomplete_scope(repository, fault):
    value, _criteria, _native, _binding, _coverage = member_preparation(repository)
    plan = value["target"]["procedure_plan"]
    scope = plan["member_scope"]
    if fault == "task":
        scope["task"] = "TASK-002"
    elif fault == "missing":
        scope["criteria"].pop()
    elif fault == "duplicate":
        scope["criteria"].append(copy.deepcopy(scope["criteria"][0]))
    elif fault == "unknown":
        scope["criteria"][0]["part"] = "invented"
    elif fault == "unreadable-clause":
        scope["criteria"][0]["due"][0]["clause"] = "Not in the original source"
    elif fault == "basis":
        scope["criteria"][0]["later"][0]["basis"] = " "
    elif fault == "null":
        plan["member_scope"] = None
    elif fault == "source-pin":
        scope["criteria"][0]["source_sha256"] = "sha256:" + "0" * 64
    else:
        plan["entrypoint"] = "epic-handler"
    with pytest.raises(bundles.BundleError):
        prep.requirements(repository, value)


def test_member_fit_is_in_existing_exact_independent_suitability_target(repository):
    from adaptive_suitability import assess_current, suitability_target
    from test_adaptive_suitability_unit import report_for

    value, criteria, document, binding, coverage = member_preparation(repository)
    fitted = prep.fit_pair(value, criteria, *document, binding, coverage)
    basis = {
        "work": value["work"],
        "criteria": criteria,
        "plan": value["target"]["procedure_plan"],
    }
    target = suitability_target(binding, basis, coverage_plan=fitted)
    report = report_for(target)
    assess_current(report, target)
    changed = copy.deepcopy(target)
    changed["coverage_plan"]["member_scope"]["criteria"][0]["due"][0]["basis"] = (
        "Unassessed changed applicability"
    )
    with pytest.raises(bundles.BundleError):
        assess_current(report, changed)


def test_handler_package_reads_actual_sibling_and_filters_entrypoint(repository):
    from adaptive_definitions import BASE_V3, GROUP_V1, native_document

    locator = "adaptive/reusable/epic-handler-goal-v3.yaml"
    package = prep.installed_package(locator)
    for owner in ("epic-handler", "epic-squad"):
        rows, _ = prep.discover_pairs(
            repository,
            {"entrypoint": owner, "family": "goal", "discovery_roots": ["definitions"]},
        )
        assert any(row.get("installed") == locator for row in rows) is (
            owner == "epic-handler"
        )
    base, group, binding = admission.read_pair_package(package)
    for name, schema, raw in (("base", BASE_V3, base), ("group", GROUP_V1, group)):
        assert binding[name]["source_sha256"] == bundles.sha256(raw)
        assert binding[name]["id"] == native_document(raw, schema)["id"]


def test_handler_package_binding_drift_is_not_a_legacy_fallback(
    repository, monkeypatch
):
    locator = "adaptive/reusable/epic-handler-goal-v3.yaml"
    record = prep.installed_package(locator)
    for key in ("base", "group", "binding"):
        locator = record["package"][key]
        path = repository / locator
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((admission.ASSETS / locator).read_bytes())
    path = repository / record["package"]["binding"]
    path.write_bytes(path.read_bytes() + b" ")
    monkeypatch.setattr(admission, "ASSETS", repository)
    with pytest.raises(bundles.BundleError) as caught:
        admission.read_pair_package(record)
    assert caught.value.code == "source-drift"


def package_preparation(repository, owner, family):
    from test_adaptive_preparation_v3_unit import pair_assignment

    value = pair_assignment(repository, reuse=True)
    plan = value["target"]["procedure_plan"]
    route = "not-required" if owner == "epic-squad" else "herdr"
    review = {"route": route, "team": [], "transmission": []}
    locator = f"adaptive/reusable/{owner}-{family}-v3.yaml"
    record = admission.installed_package(locator)
    binding = record["binding"]
    coverage = plan["candidates"][0]["coverage"]
    for row in coverage:
        row["obligation"] = next(iter(binding["obligations"]))
    effects = sorted(
        {
            effect
            for part in binding["nodes"].values()
            for node in part.values()
            for effect in node["effects"]
        }
    )
    plan.update(
        family=family,
        entrypoint=owner,
        review=review,
        effects=effects,
        source_dispositions={
            row[
                "installed"
            ]: "The work uses the exact package scoped to this Epic owner."
            for row in prep.discover_pairs(
                repository, {**plan, "family": family, "entrypoint": owner}
            )[0]
            if "installed" in row and row["installed"] != locator
        },
        candidates=[
            {
                "installed": locator,
                "coverage": coverage,
                "reason": "Use the exact pair for this Epic owner's approved work.",
            }
        ],
    )
    value["authority"].update(review=review, effects=effects)
    value["work"]["workflow_owner"] = "aquarium:" + owner
    return value, record


def package_oracle(repository, record):
    from adaptive_definitions import BASE_V3, GROUP_V1, native_document
    from test_adaptive_admission_v3_unit import author_response
    from test_adaptive_preparation_v3_unit import PairOracle

    source, group_source, binding = admission.read_pair_package(record)
    keys = pair_key(binding)

    class ExactPackageOracle(PairOracle):
        def preview_pair(self, base, group, *, installed=False):
            scope = admission.ASSETS if installed else self.repository
            result = {"base_key": keys[0], "group_key": keys[1]}
            for part, path, schema, original, key in (
                ("base", base, BASE_V3, source, keys[0]),
                ("group", group, GROUP_V1, group_source, keys[1]),
            ):
                raw = bundles.read_regular(scope, path)
                assert raw == original
                document = native_document(raw, schema)
                preview = author_response("preview", path.name, document)
                preview["digest"] = key[2]
                if part == "base":
                    preview["start_argv"][5] = key[2]
                result[part] = {
                    "key": key,
                    "document": document,
                    "preview": preview,
                    "source_sha256": bundles.sha256(raw),
                }
            admission.check_pair_interface(
                result["base"]["document"], result["group"]["document"]
            )
            self.calls.append("preview-pair")
            return result

    return ExactPackageOracle(repository)


def test_exact_packaged_handler_selected_for_ordinary_preparation(repository):
    value, record = package_preparation(repository, "epic-handler", "goal")
    choice = prep.select(repository, value)
    assert choice["kind"] == "reuse" and choice["binding"] == record["binding"]
    plan = value["target"]["procedure_plan"]
    plan["entrypoint"] = "epic-squad"
    for row in prep.discover_pairs(repository, plan)[0]:
        if "installed" in row:
            plan["source_dispositions"][row["installed"]] = (
                "Test only the explicit alternate owner package."
            )
    with pytest.raises(bundles.BundleError) as error:
        prep.select(repository, value)
    assert error.value.code == "not-established"
    assert any(
        row.get("code") == "incompatible" and "Pair scope differs" in row["message"]
        for row in error.value.details["considered"]
    )


def assert_exact_handler_stage(repository, family):
    value, package = package_preparation(repository, "epic-handler", family)
    expected = admission.read_pair_package(package)
    client = package_oracle(repository, package)
    prepared = prep.prepare(repository, value, client=client)
    assert prepared["status"] == "prepared"
    target = prepared["assignment"]["target"]["prepared_definition"]
    path = Path(target["path"])
    assert path.is_relative_to(repository / "definitions/.candidates")
    stored = bundles.verified_bundle(repository, path)
    assert (stored["source"], stored["group_source"], stored["binding"]) == expected
    assert Path(target["binding_path"]).read_bytes() == canonical_json(expected[2])
    assert client.pair_identity(
        path / "procedure.yaml", path / "group.yaml"
    ) == pair_key(expected[2])
    assert (
        target["coverage_plan"]["coverage"]
        == value["target"]["procedure_plan"]["candidates"][0]["coverage"]
    )
    assert client.calls.count("preview-pair") >= 2
    assert not (repository / ".podway").exists()
    return target


def test_packaged_handler_stages_in_disposable_consumer_with_native_preview(repository):
    assert_exact_handler_stage(repository, "goal")


def test_packaged_handler_validation_reads_same_tuple_through_preview(repository):
    locator = "adaptive/reusable/epic-handler-validation-v3.yaml"
    row = prep.installed_package(locator)
    client = package_oracle(repository, row)
    observed = admission.selected_pair_graph(
        repository,
        None,
        None,
        None,
        client=client,
        entrypoint="epic-handler",
        package_locator=locator,
    )
    assert observed["binding"] == row["binding"]
    assert (observed["base_key"], observed["group_key"]) == pair_key(row["binding"])
    assert all(part["checks"]["lint"] is True for part in observed["native"].values())
    assert observed["activation"] == "not-performed"
    assert client.calls == ["preview-pair"]


@pytest.mark.parametrize("entrypoint", ["epic-validator", "epic-squad"])
def test_a5_validation_package_remains_excluded_from_other_owners(
    repository, entrypoint
):
    value, record = package_preparation(repository, "epic-handler", "validation")
    plan = value["target"]["procedure_plan"]
    plan["entrypoint"] = entrypoint
    matches, _ = prep.discover_pairs(repository, plan)
    for row in matches:
        assert row.get("installed") != record["package"]["base"]
        if "installed" in row:
            plan["source_dispositions"][row["installed"]] = (
                "Inspect only the explicit alternate owner package."
            )
    with pytest.raises(bundles.BundleError) as error:
        prep.select(repository, value)
    assert error.value.code == "not-established"
    assert any(
        row.get("code") == "incompatible" and "Pair scope differs" in row["message"]
        for row in error.value.details["considered"]
    )


def test_a5_validation_package_prepares_actual_staged_binding(repository):
    assert_exact_handler_stage(repository, "validation")


def squad_package_assignment(repository, family):
    return package_preparation(repository, "epic-squad", family)


@pytest.mark.parametrize("family", ["goal", "validation"])
def test_exact_squad_package_is_considered_before_generation(repository, family):
    value, record = squad_package_assignment(repository, family)
    selected = prep.select(repository, value)
    assert selected["kind"] == "reuse"
    assert selected["binding"] == record["binding"]
    value["target"]["procedure_plan"]["candidates"] = []
    with pytest.raises(bundles.BundleError) as caught:
        prep.select(repository, value)
    assert caught.value.code == "not-established"
    assert "Discovered pair needs current fit consideration" in str(caught.value)
