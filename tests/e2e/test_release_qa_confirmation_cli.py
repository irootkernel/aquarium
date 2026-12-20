from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.legacy_v01_adaptive

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/aquarium/skills/release-qa/scripts/manage_release_qa.py"


def run(*arguments: str, expected: int = 0) -> dict:
    completed = subprocess.run(
        [str(SCRIPT), *arguments], capture_output=True, text=True, check=False
    )
    assert completed.returncode == expected, completed.stdout + completed.stderr
    assert "Traceback" not in completed.stdout + completed.stderr
    return json.loads(completed.stdout)


def git(repo: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def dump(path: Path, value: object) -> Path:
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


@pytest.fixture
def cli_case(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "QA")
    git(repo, "config", "user.email", "qa@example.invalid")
    (repo / "contract.txt").write_text("one\n", encoding="utf-8")
    git(repo, "add", "contract.txt")
    git(repo, "commit", "-m", "baseline")
    git(repo, "tag", "v1.0.0")
    (repo / "contract.txt").write_text("two\n", encoding="utf-8")
    git(repo, "commit", "-am", "candidate")
    evidence = Path(tempfile.mkdtemp(prefix="release-qa.", dir="/tmp")).resolve()
    yield repo, evidence
    shutil.rmtree(evidence, ignore_errors=True)


@pytest.fixture
def native_roots():
    roots = [
        Path(tempfile.mkdtemp(prefix="release-qa.native.", dir="/tmp")).resolve()
        for _ in range(2)
    ]
    yield roots
    for root in roots:
        shutil.rmtree(root, ignore_errors=True)


def cluster(
    root: Path, candidate: str, outcome: str, *, native_roots: list[Path] | None = None
) -> Path:
    proof = root / "proof.txt"
    proof.write_text("observation\n", encoding="utf-8")
    environment = {
        "HOME": str(root / "home"),
        "TMPDIR": str(root / "tmp"),
        "source_sha": candidate,
        "network": "offline",
    }
    if native_roots:
        environment["native_helper_roots"] = [str(path) for path in native_roots]
    return dump(
        root / "cluster.json",
        {
            "schema": "aquarium-release-qa-cluster-result/v1",
            "cluster_id": "cluster-contract",
            "candidate_sha": candidate,
            "source_status": {"before": "clean", "after": "clean"},
            "scenarios": [
                {
                    "id": "scenario-contract",
                    "sources": ["release-delta:contract.txt"],
                    "procedure": "inspect isolated contract fixture",
                    "controlled_environment": environment,
                    "expected": "contract is usable",
                    "observed": "observation",
                    "outcome": outcome,
                    "evidence": [str(proof)],
                }
            ],
            "verified_findings": (
                [
                    {
                        "id": "finding-contract",
                        "scenario_id": "scenario-contract",
                        "severity": "Medium",
                    }
                ]
                if outcome == "finding"
                else []
            ),
        },
    )


@pytest.mark.parametrize("first_release", [False, True])
@pytest.mark.parametrize("native_fixtures", [False, True])
def test_cli_freeze_prepare_begin_finish_and_single_attempt(
    cli_case, native_roots, first_release, native_fixtures
):
    repo, evidence = cli_case
    candidate = git(repo, "rev-parse", "HEAD")
    commits = git(
        repo, "rev-list", "--reverse", "HEAD" if first_release else "v1.0.0..HEAD"
    ).splitlines()
    full_input = dump(
        evidence / "full-input.json",
        {
            "schema": "aquarium-release-qa-full-pass/v2",
            "repository": str(repo),
            "version": "v1.0.1",
            "baseline_mode": "first_release" if first_release else "previous_release",
            "previous_release": None if first_release else "v1.0.0",
            "candidate_sha": candidate,
            "evidence_root": str(evidence),
            "design_gate_state": "not_enrolled",
            "active_design_gates": [],
            "design_gate_matrix": [],
            "cluster_results": [
                str(
                    cluster(
                        evidence,
                        candidate,
                        "finding",
                        native_roots=native_roots if native_fixtures else None,
                    )
                )
            ],
            "commit_matrix": [
                {"commit": commit, "scenarios": ["scenario-contract"]}
                for commit in commits
            ],
            "surface_matrix": [
                {"path": "contract.txt", "scenarios": ["scenario-contract"]}
            ],
        },
    )
    record = evidence / "record.json"
    assert (
        run("freeze-full", "--input", str(full_input), "--output", str(record))[
            "verdict"
        ]
        == "FINDINGS"
    )

    (repo / "contract.txt").write_text("three\n", encoding="utf-8")
    git(repo, "commit", "-am", "remediation")
    remediated = git(repo, "rev-parse", "HEAD")
    prepare_input = dump(
        evidence / "prepare-input.json",
        {
            "schema": "aquarium-release-qa-confirmation-prepare/v2",
            "repository": str(repo),
            "full_record": str(record),
            "candidate_sha": remediated,
            "changed_surface_mappings": [
                {"path": "contract.txt", "scenarios": ["scenario-contract"]}
            ],
            "finding_reproductions": [
                {
                    "finding_id": "finding-contract",
                    "scenario_id": "scenario-contract",
                }
            ],
        },
    )
    manifest = evidence / "manifest.json"
    run(
        "prepare-confirmation",
        "--input",
        str(prepare_input),
        "--output",
        str(manifest),
    )
    confirmation = Path(tempfile.mkdtemp(prefix="release-qa.", dir="/tmp")).resolve()
    second = Path(tempfile.mkdtemp(prefix="release-qa.", dir="/tmp")).resolve()
    fresh_native = []
    try:
        if native_fixtures:
            for retained in native_roots:
                payload = (
                    json.dumps(
                        [str(confirmation), str(retained)], separators=(",", ":")
                    )
                    + "\n"
                ).encode()
                path = confirmation.parent / (
                    "release-qa.native-" + hashlib.sha256(payload).hexdigest()
                )
                path.mkdir(mode=0o700)
                fresh_native.append(path)
        begin_value = {
            "schema": "aquarium-release-qa-confirmation-begin/v2",
            "repository": str(repo),
            "full_record": str(record),
            "manifest": str(manifest),
            "confirmation_root": str(confirmation),
        }
        begin_input = dump(evidence / "begin-input.json", begin_value)
        claim_receipt = run("begin-confirmation", "--input", str(begin_input))
        claim = claim_receipt["path"]
        repeated = run("begin-confirmation", "--input", str(begin_input))
        assert repeated == claim_receipt

        second_value = json.loads(begin_input.read_text())
        second_value["confirmation_root"] = str(second)
        dump(begin_input, second_value)
        error = run("begin-confirmation", "--input", str(begin_input), expected=2)
        assert error["schema"] == "aquarium-release-qa-error/v1"
        assert error["error"]["code"] == "claim_invalid"
        dump(begin_input, begin_value)

        result_file = cluster(
            confirmation, remediated, "pass", native_roots=fresh_native
        )
        finish_input = dump(
            confirmation / "finish-input.json",
            {
                "schema": "aquarium-release-qa-confirmation-finish/v2",
                "repository": str(repo),
                "full_record": str(record),
                "manifest": str(manifest),
                "claim": claim,
                "claim_digest": claim_receipt["digest"],
                "confirmation_root": str(confirmation),
                "cluster_results": [str(result_file)],
            },
        )
        result = run(
            "finish-confirmation",
            "--input",
            str(finish_input),
            "--output",
            str(confirmation / "result.json"),
        )
        assert result["verdict"] == "PASS"
        assert result["schema"] == "aquarium-release-qa-confirmation-result/v2"
        assert (
            run(
                "finish-confirmation",
                "--input",
                str(finish_input),
                "--output",
                str(confirmation / "result.json"),
            )
            == result
        )
        terminal = json.loads((confirmation / "result.json").read_text())
        assert terminal["claim_digest"] == claim_receipt["digest"]
        assert terminal["diagnostic"] is None
        assert len(list(confirmation.glob("settlement-admission-*.json"))) == 1
        settled_begin = run(
            "begin-confirmation", "--input", str(begin_input), expected=2
        )
        assert settled_begin["error"]["code"] == "confirmation_already_started"
    finally:
        for path in fresh_native:
            shutil.rmtree(path, ignore_errors=True)
        shutil.rmtree(confirmation, ignore_errors=True)
        shutil.rmtree(second, ignore_errors=True)


def test_cli_returns_structured_error_for_invalid_schema(tmp_path: Path):
    request = dump(tmp_path / "request.json", {"schema": "wrong"})
    response = run(
        "freeze-full",
        "--input",
        str(request),
        "--output",
        str(tmp_path / "output.json"),
        expected=2,
    )
    assert response == {
        "schema": "aquarium-release-qa-error/v1",
        "error": {
            "code": "schema_invalid",
            "message": "freeze input must use aquarium-release-qa-full-pass/v2",
        },
    }


@pytest.mark.parametrize("content", ["", "[]", "{broken"])
def test_cli_rejects_empty_wrong_type_and_malformed_json_without_traceback(
    tmp_path: Path, content: str
):
    request = tmp_path / "request.json"
    request.write_text(content, encoding="utf-8")
    response = run(
        "freeze-full",
        "--input",
        str(request),
        "--output",
        str(tmp_path / "output.json"),
        expected=2,
    )
    assert response["schema"] == "aquarium-release-qa-error/v1"
    assert response["error"]["code"] == "input_invalid"


def test_cli_validates_large_json_without_a_size_quota(tmp_path: Path):
    request = tmp_path / "request.json"
    dump(request, {"schema": "wrong", "observation": "x" * (5 * 1024 * 1024)})
    output = tmp_path / "output.json"
    response = run(
        "freeze-full",
        "--input",
        str(request),
        "--output",
        str(output),
        expected=2,
    )
    assert response["error"]["code"] == "schema_invalid"
    assert not output.exists()
