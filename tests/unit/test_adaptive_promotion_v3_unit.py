"""Separate pre-finalization consent and same-origin v3 pair promotion."""

import copy
import json
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/aquarium/shared"))

from adaptive_bundles import BundleError, sha256
from adaptive_definitions import (
    GROUP_V1,
    canonical_json,
    definition_id,
    native_document,
    operation_contracts,
)
from adaptive_preparation import prepare, requirements
from adaptive_promotion import apply, offer
from adaptive_suitability import evaluator_assignment, suitability_target
from test_adaptive_admission_v3_unit import author_response, package
from test_adaptive_bundles_v3_unit import initialize
from test_adaptive_composition_v3_unit import doc_draft
from test_adaptive_preparation_v3_unit import PairOracle, pair_assignment
from test_adaptive_suitability_v3_unit import record_dispatch, report_for


def reference(repository, path):
    path = Path(path)
    return {
        "path": str(path.relative_to(repository)),
        "sha256": sha256(path.read_bytes()),
    }


def request_for(repository, *, fragment=False):
    origin = {
        "workflow": "aquarium:task-handler",
        "epic": "EPIC-050",
        "task": "TASK-235",
        "reference": "ordinary-task-assignment",
    }
    candidate = {
        "name": "paired-task",
        "kind": "fragment" if fragment else "whole",
        "future_use": "Reuse the reviewed task shape.",
        "limits": "Applies to bounded review scope only.",
        "use": {
            "outcome": "successful",
            "reference": "prior-use",
            "evidence": "reviewed current result",
        },
    }
    if fragment:
        result = prepare(
            repository,
            pair_assignment(repository),
            client=PairOracle(repository),
            generation=3,
        )
        paths = result["assignment"]["target"]["prepared_definition"]
        draft = doc_draft()
        candidate.update(
            source=draft["composition"]["components"][0]["source"],
            binding=reference(repository, paths["binding_path"]),
            representative={
                "source": reference(repository, paths["source_path"]),
                "group": reference(repository, paths["group_path"]),
                "draft": draft,
            },
        )
    else:
        base, group, binding = package()
        for filename, raw in (
            ("base.yaml", base),
            ("group.yaml", group),
            ("binding.json", canonical_json(binding)),
        ):
            (repository / filename).write_bytes(raw)
        candidate.update(
            source=reference(repository, repository / "base.yaml"),
            group=reference(repository, repository / "group.yaml"),
            binding=reference(repository, repository / "binding.json"),
        )
    return {
        "generation": 3,
        "origin": origin,
        "library_root": "library",
        "candidates": [candidate],
    }


def finalization(origin):
    return {
        "origin": origin,
        "accepted": True,
        "reference": "Accepted original work",
        "no_commit": True,
        "native": {"required": False},
    }


@pytest.mark.parametrize("fragment", [False, True])
def test_offer_precedes_finalization_then_exact_consent_applies(tmp_path, fragment):
    repository = initialize(tmp_path)
    request = request_for(repository, fragment=fragment)
    client = PairOracle(repository)
    result = offer(repository, request, client, generation=3)
    proposal = result["proposal"]
    assert "finalization" not in proposal and not (repository / "library").exists()
    decision = {
        "source": "user",
        "proposal_id": proposal["id"],
        "selected": ["paired-task"],
    }
    done = finalization(request["origin"])
    with pytest.raises(BundleError):
        apply(repository, proposal, decision, {}, client, generation=3)
    with pytest.raises(BundleError, match="another original"):
        apply(
            repository,
            proposal,
            decision,
            finalization(request["origin"] | {"task": "TASK-236"}),
            client,
            generation=3,
        )
    applied = apply(repository, proposal, decision, done, client, generation=3)
    assert applied["status"] == "promotion-applied"
    assert len(applied["paths"]) == (5 if fragment else 3)
    assert (
        apply(repository, proposal, decision, done, client, generation=3)["paths"]
        == applied["paths"]
    )
    assert applied["commit"] == "not-performed"


def test_promotion_wrapper_offers_before_finalization(tmp_path, monkeypatch, capsys):
    import json
    import sys

    import promote_adaptive_procedure

    repository = initialize(tmp_path)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(request_for(repository)))
    monkeypatch.setattr(
        "adaptive_admission.NativeClient",
        lambda repo, binary, *, generation: PairOracle(repository),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "promote_adaptive_procedure.py",
            "offer",
            "--repository",
            str(repository),
            "--generation",
            "3",
            "--input",
            str(request),
            "--podway",
            "synthetic",
        ],
    )
    assert promote_adaptive_procedure.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "preservation-offer"


def test_decline_and_source_drift_are_read_only(tmp_path):
    repository = initialize(tmp_path)
    request = request_for(repository)
    client = PairOracle(repository)
    proposal = offer(repository, request, client, generation=3)["proposal"]
    decision = {"source": "user", "proposal_id": proposal["id"], "selected": []}
    assert (
        apply(repository, proposal, decision, {}, client, generation=3)["status"]
        == "preservation-declined"
    )
    (repository / "group.yaml").write_text("changed")
    decision["selected"] = ["paired-task"]
    with pytest.raises(BundleError, match="changed"):
        apply(
            repository,
            proposal,
            decision,
            finalization(request["origin"]),
            client,
            generation=3,
        )
    assert not (repository / "library").exists()


def test_promotion_cli_decline_needs_no_finalization(tmp_path, monkeypatch, capsys):
    import promote_adaptive_procedure

    repository = initialize(tmp_path)
    proposal = offer(
        repository, request_for(repository), PairOracle(repository), generation=3
    )["proposal"]
    request = repository / "request.json"
    request.write_text(
        json.dumps(
            {
                "proposal": proposal,
                "decision": {
                    "source": "user",
                    "proposal_id": proposal["id"],
                    "selected": [],
                },
            }
        )
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "promote_adaptive_procedure.py",
            "apply",
            "--repository",
            str(repository),
            "--generation",
            "3",
            "--input",
            str(request),
            "--podway",
            "unused",
        ],
    )
    assert promote_adaptive_procedure.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "preservation-declined"
    assert not (repository / "library").exists()


def test_promotion_rechecks_independent_operation_contracts_on_the_consented_pair(
    tmp_path,
):
    repository = initialize(tmp_path)
    request = request_for(repository)
    candidate = request["candidates"][0]
    group_path = repository / candidate["group"]["path"]
    group = native_document(group_path.read_bytes(), GROUP_V1)
    _, _, binding = package()
    definition = group["node_definitions"]["implement"]
    contract = operation_contracts(3)[sha256(canonical_json(definition))]
    definition["intent"] += " Preserve the independently reviewed assembly evidence."
    digest = sha256(canonical_json(definition))
    binding["semantic_contracts"][digest] = contract
    group_path.write_bytes(canonical_json(group))
    binding["group"].update(
        digest=author_response("preview", group_path.name, group)["digest"],
        source_sha256=sha256(group_path.read_bytes()),
    )
    binding_path = repository / candidate["binding"]["path"]
    binding_path.write_bytes(canonical_json(binding))
    candidate.update(
        group=reference(repository, group_path),
        binding=reference(repository, binding_path),
    )
    assignment = pair_assignment(repository)
    criteria = requirements(repository, assignment)
    assert criteria
    target = suitability_target(
        binding, {"work": assignment["work"], "criteria": criteria}
    )
    issued = record_dispatch(
        {
            "target": target,
            "assignment": evaluator_assignment(assignment, target),
        }
    )
    report = report_for(issued)
    report["applicability"]["operation_contracts"] = {
        digest: {"contract": contract, "evidence": "Independent source reconciliation"},
    }
    client = PairOracle(repository)
    with pytest.raises(BundleError) as error:
        offer(repository, request, client, generation=3)
    assert error.value.details["issues"][0]["property"] == "operation-proof"
    candidate["suitability_assessment"] = report
    with pytest.raises(BundleError, match="Issued independent Evaluator assignment"):
        offer(repository, request, client, generation=3)
    candidate["suitability_assignment"] = issued["assignment"]
    mismatched = copy.deepcopy(request)
    mismatched["candidates"][0]["suitability_assessment"]["assignment"][
        "instructions"
    ] = "A different dispatch."
    with pytest.raises(BundleError, match="current independent Evaluator"):
        offer(repository, mismatched, client, generation=3)
    empty = copy.deepcopy(request)
    empty["candidates"][0]["suitability_assignment"]["target"]["procedure_suitability"][
        "basis"
    ]["criteria"] = {}
    with pytest.raises(BundleError, match="exact original criteria"):
        offer(repository, empty, client, generation=3)
    proposal = offer(repository, request, client, generation=3)["proposal"]
    pinned = proposal["candidates"][0]["candidate"]["suitability_assessment"]
    assert pinned["target"]["procedure_suitability"]["candidate"][
        "bundle_id"
    ] == definition_id(binding)
    decision = {
        "source": "user",
        "proposal_id": proposal["id"],
        "selected": [candidate["name"]],
    }
    done = finalization(request["origin"])
    for field, match in (
        ("suitability_assignment", "exact original criteria"),
        ("suitability_assessment", "current independent Evaluator"),
    ):
        invalid = copy.deepcopy(proposal)
        proof = invalid["candidates"][0]["candidate"][field]
        if field == "suitability_assignment":
            proof["target"]["procedure_suitability"]["basis"]["criteria"] = {}
        else:
            proof["assignment"]["instructions"] = "A different dispatch."
        del invalid["id"]
        invalid["id"] = sha256(canonical_json(invalid))
        with pytest.raises(BundleError, match=match):
            apply(
                repository,
                invalid,
                decision | {"proposal_id": invalid["id"]},
                done,
                client,
                generation=3,
            )
    tampered = copy.deepcopy(proposal)
    replaced = tampered["candidates"][0]["candidate"]["suitability_assessment"]
    replaced["applicability"]["operation_contracts"][digest]["contract"]["effect"] = (
        "control"
    )
    with pytest.raises(BundleError, match="proposal changed"):
        apply(repository, tampered, decision, done, client, generation=3)
    del tampered["id"]
    tampered["id"] = sha256(canonical_json(tampered))
    with pytest.raises(BundleError, match="Operation semantics"):
        apply(
            repository,
            tampered,
            decision | {"proposal_id": tampered["id"]},
            done,
            client,
            generation=3,
        )
    assert not (repository / "library").exists()
    assert (
        apply(repository, proposal, decision, done, client, generation=3)["status"]
        == "promotion-applied"
    )
    repeated = apply(repository, proposal, decision, done, client, generation=3)
    assert repeated["status"] == "promotion-applied"
    assert len(repeated["paths"]) == 3
