from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/aquarium/skills/test-setup/scripts/inspect_testing.py"


def run_inspector(repository: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--repository", str(repository)],
        check=False,
        capture_output=True,
        text=True,
    )


def write_conforming_repository(repository: Path) -> None:
    repository.joinpath("Makefile").write_text(
        """\
.NOTPARALLEL:
.PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release fmt
test:
\t@$(MAKE) --no-print-directory test-prepare
\t@$(MAKE) --no-print-directory test-unit
\t@$(MAKE) --no-print-directory test-int
\t@$(MAKE) --no-print-directory test-e2e
test-prepare:
\t@true
test-unit:
\tpython3 -m pytest tests/unit
test-int:
\tpython3 -m pytest tests/integration
test-e2e:
\tpython3 -m pytest tests/e2e
test-deploy:
\t@echo "not applicable"
test-release:
\t@echo "not applicable"
fmt:
\t@true
""",
        encoding="utf-8",
    )
    repository.joinpath("TESTING.md").write_text(
        """\
# Testing

## Contract

Contract: aquarium-test-contract/v2
Profile: make

## Canonical Commands

Fixture commands.

## Stage Mapping

Fixture stages.

## Test Frameworks

Fixture frameworks.

## Gaori Mapping

Tracked `.gaori/tester.yaml` v2.

## E2E Environment

Disposable fixture.

## Language Diagnostics

Not applicable.

## Legacy Waivers

None.
""",
        encoding="utf-8",
    )
    repository.joinpath("pyproject.toml").write_text(
        '[tool.pytest.ini_options]\naddopts = ["--strict-config"]\n',
        encoding="utf-8",
    )
    repository.joinpath("requirements.txt").write_text(
        "pytest==9.1.1\n",
        encoding="utf-8",
    )
    gaori_dir = repository / ".gaori"
    gaori_dir.mkdir(exist_ok=True)
    gaori_dir.joinpath("tester.yaml").write_text(
        """\
version: 2
commands:
  base:
    command: ["make", "test"]
    tags: [base, make]
    parser: generic
    timeout_sec: 1200
  prepare:
    command: ["make", "test-prepare"]
    tags: [make, prepare]
    parser: generic
    timeout_sec: 300
  unit:
    command: ["make", "test-unit"]
    tags: [unit]
    parser: pytest
    timeout_sec: 300
  int:
    command: ["make", "test-int"]
    tags: [integration]
    parser: pytest
    timeout_sec: 300
  e2e:
    command: ["make", "test-e2e"]
    tags: [e2e]
    parser: pytest
    timeout_sec: 300
  deploy:
    command: ["make", "test-deploy"]
    tags: [deploy]
    parser: generic
    timeout_sec: 300
  test-release:
    command: ["make", "test-release"]
    tags: [release]
    parser: generic
    timeout_sec: 300
redaction:
  patterns:
    - name: token
      regex: 'token=\\S+'
      replace: 'token=<redacted>'
""",
        encoding="utf-8",
    )
    repository.joinpath(".gitignore").write_text(
        "/.gaori/*\n!.gaori/tester.yaml\n/release/\n",
        encoding="utf-8",
    )


def test_cli_reports_a_conforming_python_repository(tmp_path: Path) -> None:
    write_conforming_repository(tmp_path)

    completed = run_inspector(tmp_path)
    payload = json.loads(completed.stdout)

    assert completed.returncode == 0
    assert completed.stderr == ""
    assert payload["schema_version"] == "aquarium-test-setup-inspection.v2"
    assert payload["contract_state"] == "v2"
    assert payload["selected_profile"] == "make"
    assert payload["detected_languages"] == ["python"]
    assert payload["structural_status"] == "conforming"
    assert payload["findings"] == []
    assert payload["make"]["not_parallel"] is True
    assert payload["make"]["output_unverifiable"] is False
    assert payload["gaori_config"]["version"] == 2
    assert payload["gaori_config"]["gitignore_gaori_ok"] is True
    assert payload["gaori_config"]["gitignore_release_ok"] is True
    assert all(
        definition["execution_unverifiable"] is False
        for target in payload["make"]["targets"].values()
        for definition in target["definitions"]
    )


def test_cli_preserves_contract_across_make_layout_changes(tmp_path: Path) -> None:
    write_conforming_repository(tmp_path)
    makefile = tmp_path / "Makefile"
    makefile.write_text(
        "FILES := first.py \\\n  second.py\n"
        + makefile.read_text().replace("python3 -m pytest", "'python3' -m 'pytest'")
    )

    completed = run_inspector(tmp_path)
    payload = json.loads(completed.stdout)

    assert completed.returncode == 0
    assert payload["structural_status"] == "conforming"
    assert (
        payload["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"] == "pytest"
    )


def test_cli_does_not_evaluate_make_expansions(tmp_path: Path) -> None:
    write_conforming_repository(tmp_path)
    makefile = tmp_path / "Makefile"
    marker = tmp_path / "inspector-must-not-create"
    makefile.write_text(f"PROBE := $(shell touch {marker})\n" + makefile.read_text())
    before = {
        path.relative_to(tmp_path): path.read_bytes()
        for path in tmp_path.rglob("*")
        if path.is_file()
    }

    completed = run_inspector(tmp_path)
    payload = json.loads(completed.stdout)

    assert completed.returncode == 0
    assert payload["semantic_scope"] == "not_evaluated"
    assert payload["make"]["output_unverifiable"] is True
    assert {
        path.relative_to(tmp_path): path.read_bytes()
        for path in tmp_path.rglob("*")
        if path.is_file()
    } == before
    assert not marker.exists()


def test_cli_reports_missing_contract_entrypoints_without_mutation(
    tmp_path: Path,
) -> None:
    before = sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*"))

    completed = run_inspector(tmp_path)
    payload = json.loads(completed.stdout)

    after = sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*"))
    codes = {item["code"] for item in payload["findings"]}
    assert completed.returncode == 0
    assert payload["structural_status"] == "nonconforming"
    assert {
        "makefile_missing",
        "testing_document_missing",
        "gaori_config_missing",
    } <= codes
    assert after == before


def test_cli_rejects_symlinked_repository_root(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    write_conforming_repository(repository)
    linked_repository = tmp_path / "linked-repository"
    linked_repository.symlink_to(repository, target_is_directory=True)

    completed = run_inspector(linked_repository)
    payload = json.loads(completed.stdout)

    assert completed.returncode == 2
    assert payload["schema_version"] == "aquarium-test-setup-inspection-error.v1"
    assert payload["error"]["code"] == "repository_symlinked"


def test_cli_rejects_symlinked_repository_ancestor(tmp_path: Path) -> None:
    parent = tmp_path / "parent"
    repository = parent / "repository"
    repository.mkdir(parents=True)
    write_conforming_repository(repository)
    linked_parent = tmp_path / "linked-parent"
    linked_parent.symlink_to(parent, target_is_directory=True)

    completed = run_inspector(linked_parent / "repository")
    payload = json.loads(completed.stdout)

    assert completed.returncode == 2
    assert payload["error"]["code"] == "repository_symlinked"


def test_cli_rejects_symlink_ancestor_before_dotdot(tmp_path: Path) -> None:
    external = tmp_path / "external"
    escaped_repository = external / "escape" / "repository"
    escaped_repository.mkdir(parents=True)
    write_conforming_repository(escaped_repository)
    link = tmp_path / "link"
    link.symlink_to(external / "child", target_is_directory=True)

    completed = run_inspector(link / ".." / "escape" / "repository")
    payload = json.loads(completed.stdout)

    assert completed.returncode == 2
    assert payload["error"]["code"] == "repository_symlinked"


def test_cli_mutation_sentinels_reject_v2_violations(tmp_path: Path) -> None:
    write_conforming_repository(tmp_path)
    mk = tmp_path / "Makefile"
    orig_mk = mk.read_text()

    mk.write_text(orig_mk.replace(".NOTPARALLEL:\n", ""))
    assert "make_notparallel_missing" in {
        f["code"] for f in json.loads(run_inspector(tmp_path).stdout)["findings"]
    }

    mk.write_text(orig_mk + "\ndist:\n\t@true\n")
    assert "prohibited_legacy_dist_target" in {
        f["code"] for f in json.loads(run_inspector(tmp_path).stdout)["findings"]
    }

    mk.write_text(orig_mk + "\ntest-offline:\n\t@true\n")
    assert "prohibited_test_offline_target" in {
        f["code"] for f in json.loads(run_inspector(tmp_path).stdout)["findings"]
    }

    mk.write_text(
        orig_mk.replace(
            "test-prepare:\n\t@true", "test-prepare:\n\t$(RUFF) format plugins tests"
        )
    )
    assert "prepare_mutating_command" in {
        f["code"] for f in json.loads(run_inspector(tmp_path).stdout)["findings"]
    }

    mk.write_text(
        orig_mk.replace(
            'test-deploy:\n\t@echo "not applicable"', "test-deploy:\n\tgaori run unit"
        )
    )
    assert "gaori_in_makefile_recipe" in {
        f["code"] for f in json.loads(run_inspector(tmp_path).stdout)["findings"]
    }

    mk.write_text(orig_mk)
    cfg = tmp_path / ".gaori/tester.yaml"
    cfg.write_text(cfg.read_text().replace("  base:\n", "  full:\n", 1))
    assert {"gaori_prohibited_command_id", "gaori_required_ids_missing"} <= {
        f["code"] for f in json.loads(run_inspector(tmp_path).stdout)["findings"]
    }


def test_cli_reports_stage_timing_enrollment_status(tmp_path: Path) -> None:
    write_conforming_repository(tmp_path)
    legacy = json.loads(run_inspector(tmp_path).stdout)
    assert legacy["make"]["stage_timing_enrolled"] is False

    (tmp_path / "Makefile").write_text(
        """\
override RUN_STAGE = python3 -I -B tests/run_prepared.py --repository . --stage $@
.NOTPARALLEL:
.PHONY: test test-prepare _test-prepare test-unit test-int test-e2e test-deploy test-release fmt
test:
\t@$(RUN_STAGE) --substages $(MAKE) -- test-prepare test-unit test-int test-e2e
test-prepare:
\t@$(RUN_STAGE) -- $(MAKE) --no-print-directory _test-prepare
_test-prepare:
\t@true
test-unit:
\t@$(RUN_STAGE) -- python3 -m pytest tests/unit
test-int:
\t@$(RUN_STAGE) -- python3 -m pytest tests/integration
test-e2e:
\t@$(RUN_STAGE) -- python3 -m pytest tests/e2e
test-deploy:
\t@echo "not applicable"
test-release:
\t@echo "not applicable"
fmt:
\t@true
""",
        encoding="utf-8",
    )
    completed = run_inspector(tmp_path)
    payload = json.loads(completed.stdout)
    assert completed.returncode == 0
    assert payload["structural_status"] == "conforming"
    assert payload["findings"] == []
    assert payload["make"]["stage_timing_enrolled"] is True
    assert payload["make"]["aggregate_mode"] == "recursive_recipe"


def test_cli_dieted_release_contract_and_reaggregation_sentinel(
    tmp_path: Path,
) -> None:
    write_conforming_repository(tmp_path)
    mk = tmp_path / "Makefile"
    dieted = (
        mk.read_text(encoding="utf-8").replace(
            " fmt\n", " release-preflight release fmt\n"
        )
        + "release-preflight:\n\t@true\n"
        + "release:\n\t@$(MAKE) --no-print-directory release-preflight\n"
        + '\t@./scripts/release-pack.sh --release-dir "$(RELEASE_DIR)"\n'
    )
    mk.write_text(dieted, encoding="utf-8")
    cfg = tmp_path / ".gaori/tester.yaml"
    cfg.write_text(
        cfg.read_text(encoding="utf-8").replace(
            "redaction:\n",
            '  release:\n    command: ["make", "release"]\n'
            "    tags: [release, package]\n    parser: generic\n"
            "    timeout_sec: 300\nredaction:\n",
        ),
        encoding="utf-8",
    )
    ok = run_inspector(tmp_path)
    ok_payload = json.loads(ok.stdout)
    assert ok.returncode == 0
    assert ok_payload["structural_status"] == "conforming"
    assert ok_payload["findings"] == []

    mk.write_text(
        dieted + "\t@$(MAKE) --no-print-directory test-release\n", encoding="utf-8"
    )
    bad = run_inspector(tmp_path)
    bad_codes = {f["code"] for f in json.loads(bad.stdout)["findings"]}
    assert bad.returncode == 0
    assert "release_aggregate_invalid" in bad_codes
