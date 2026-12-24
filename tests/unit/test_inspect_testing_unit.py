from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIRECTORY = ROOT / "plugins/aquarium/skills/test-setup/scripts"
sys.path.insert(0, str(SCRIPT_DIRECTORY))

import inspect_testing


def _seed_minimal_v2_repo(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "requirements.txt").write_text("pytest>=9.1.1\n")
    (root / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\naddopts = ["--strict-config"]\n'
    )
    (root / "Makefile").write_text(
        ".NOTPARALLEL:\n"
        ".PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release fmt test-requirements\n"
        "test:\n\t@$(MAKE) --no-print-directory test-prepare\n\t@$(MAKE) --no-print-directory test-unit\n"
        "\t@$(MAKE) --no-print-directory test-int\n\t@$(MAKE) --no-print-directory test-e2e\n"
        "test-requirements:\n\t@true\n"
        "test-prepare: test-requirements\n\t$(RUFF) format --check src tests\n"
        "test-unit: test-requirements\n\tpython3 -m pytest tests/unit\n"
        'test-int: test-requirements\n\t@echo "not applicable"\n'
        "test-e2e: test-requirements\n\tpython3 -m pytest tests/e2e\n"
        'test-deploy: test-requirements\n\t@echo "not applicable"\n'
        'test-release: test-requirements\n\t@echo "not applicable"\n'
        "fmt:\n\t$(RUFF) format src tests\n"
    )
    (root / "TESTING.md").write_text(
        "# Testing\n\n## Contract\nContract: aquarium-test-contract/v2\nProfile: make\n\n"
        "## Canonical Commands\nok\n\n## Stage Mapping\nok\n\n## Test Frameworks\nok\n\n"
        "## Gaori Mapping\nok\n\n## E2E Environment\nok\n\n## Language Diagnostics\nok\n\n## Legacy Waivers\nNone.\n"
    )
    gaori_dir = root / ".gaori"
    gaori_dir.mkdir(exist_ok=True)
    (gaori_dir / "tester.yaml").write_text(
        "version: 2\ncommands:\n"
        "  full:\n    command:\n      - make\n      - test\n    parser: generic\n    timeout_sec: 1200\n"
        '  prepare:\n    command: ["make", "test-prepare"]\n    parser: generic\n    timeout_sec: 300\n'
        '  unit:\n    command: ["make", "test-unit"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  int:\n    command: ["make", "test-int"]\n    parser: generic\n    timeout_sec: 300\n'
        '  e2e:\n    command: ["make", "test-e2e"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  deploy:\n    command: ["make", "test-deploy"]\n    parser: generic\n    timeout_sec: 300\n'
        '  test-release:\n    command: ["make", "test-release"]\n    parser: generic\n    timeout_sec: 300\n'
        "redaction:\n  patterns:\n    - name: secret\n      regex: 'secret=\\S+'\n      replace: 'secret=<redacted>'\n"
    )
    (root / ".gitignore").write_text("/.gaori/*\n!.gaori/tester.yaml\n/release/\n")


def test_selected_profile_distinguishes_supported_root_shapes() -> None:
    assert inspect_testing.selected_profile(["python"]) == "make"
    assert inspect_testing.selected_profile(["typescript"]) == "make"
    assert inspect_testing.selected_profile(["python", "typescript"]) == "polyglot-make"


@pytest.mark.parametrize(
    ("command", "parser"),
    [
        ("'pytest' tests -k 'left or right'", "pytest"),
        ("pytest tests -k 'left;right'", "pytest"),
        ("pytest unit&&pytest integration", "pytest"),
        ("pytest unit && other-runner integration", "generic"),
        ("pytest tests || true", "generic"),
        ("pytest tests\nother-runner integration", "generic"),
        (
            "PIP_NO_INDEX=1 env FOO=1 python3 -I -B tests/run_prepared.py --repository . -- pytest tests",
            "pytest",
        ),
        ("mise exec -- go test -count=1 -v ./...", "go-test"),
        ("go test -json ./...", "generic"),
        ("CI=1 NO_COLOR=1 bun run --no-install playwright test", "playwright"),
    ],
)
def test_parser_follows_commands_and_preserves_quoted_arguments(
    command: str, parser: str
) -> None:
    assert inspect_testing.stage_output_parser([command], {}) == parser


def test_inspect_testing_imports_are_stdlib_only() -> None:
    source = (SCRIPT_DIRECTORY / "inspect_testing.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] in sys.stdlib_module_names
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] in sys.stdlib_module_names


def test_package_dependencies_uses_only_mapping_sections() -> None:
    dependencies = inspect_testing.package_dependencies(
        {
            "dependencies": {"runtime": "1.0.0"},
            "devDependencies": {"pytest": "9.1.1"},
            "peerDependencies": ["ignored"],
        }
    )

    assert dependencies == {"runtime", "pytest"}


def test_minimum_pytest_requirement_is_a_valid_authority(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("pytest>=9.1.1\n")
    assert inspect_testing.invalid_python_config_authorities(tmp_path) == set()
    assert inspect_testing.python_authority_declares_pytest(
        tmp_path / "requirements.txt", tmp_path
    )


def test_v2_minimal_repo_shared_test_requirements_and_literal_int_canonical(
    tmp_path: Path,
) -> None:
    _seed_minimal_v2_repo(tmp_path)
    result = inspect_testing.inspect_repository(tmp_path)
    assert result["schema_version"] == "aquarium-test-setup-inspection.v2"
    assert result["structural_status"] == "conforming"
    assert result["contract_state"] == "v2"
    assert result["findings"] == []
    py_entry = next(
        e for e in result["frameworks"]["entries"] if e["language"] == "python"
    )
    assert py_entry["status"] == "canonical"
    assert result["gaori_config"]["version"] == 2
    assert result["pyramid_summary"] == {
        "unit": 0,
        "int": 0,
        "e2e": 0,
        "deploy": 0,
        "release": 0,
    }


def test_v2_legacy_v1_and_retired_profile_rejected(tmp_path: Path) -> None:
    _seed_minimal_v2_repo(tmp_path)
    doc = tmp_path / "TESTING.md"
    doc.write_text(
        doc.read_text()
        .replace("aquarium-test-contract/v2", "aquarium-test-contract/v1")
        .replace("Profile: make", "Profile: typescript-bun")
    )
    result = inspect_testing.inspect_repository(tmp_path)
    codes = {f["code"] for f in result["findings"]}
    assert result["contract_state"] == "legacy_v1_migration_required"
    assert result["structural_status"] == "nonconforming"
    assert {
        "contract_v1_upgrade_required",
        "retired_profile_migration_required",
    } <= codes


def test_v2_timeout_hierarchy_and_disjoint_tiers_sentinels(tmp_path: Path) -> None:
    _seed_minimal_v2_repo(tmp_path)
    cfg = tmp_path / ".gaori/tester.yaml"
    cfg.write_text(cfg.read_text().replace("timeout_sec: 1200", "timeout_sec: 500"))
    codes = {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }
    assert "gaori_timeout_hierarchy_invalid" in codes

    _seed_minimal_v2_repo(tmp_path)
    mk = tmp_path / "Makefile"
    mk.write_text(
        mk.read_text().replace(
            'test-deploy: test-requirements\n\t@echo "not applicable"',
            "test-deploy: test-requirements\n\tpython3 -m pytest tests/unit",
        )
    )
    codes = {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }
    assert "make_tiers_not_disjoint" in codes

    _seed_minimal_v2_repo(tmp_path)
    (tmp_path / ".gitignore").write_text("/.gaori/*\n")
    codes = {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }
    assert {"gitignore_gaori_invalid", "gitignore_release_missing"} <= codes


@pytest.mark.parametrize(
    ("rel", "old", "new", "expected_code"),
    [
        (
            ".gaori/tester.yaml",
            "version: 2",
            "version: 1",
            "gaori_config_version_invalid",
        ),
        (
            ".gaori/tester.yaml",
            '["make", "test-unit"]',
            '["make", "test-wrong"]',
            "gaori_make_parity_mismatch",
        ),
        (
            ".gaori/tester.yaml",
            "  deploy:\n",
            '  integration:\n    command: ["make", "test-int"]\n    parser: pytest\n    timeout_sec: 100\n  deploy:\n',
            "gaori_prohibited_command_id",
        ),
        (
            ".gaori/tester.yaml",
            "    parser: pytest\n",
            "",
            "gaori_parser_missing",
        ),
        (
            ".gaori/tester.yaml",
            "redaction:\n  patterns:\n    - name: secret\n      regex: 'secret=\\S+'\n      replace: 'secret=<redacted>'\n",
            "",
            "gaori_redaction_missing",
        ),
        (
            ".gaori/tester.yaml",
            '  deploy:\n    command: ["make", "test-deploy"]\n    parser: generic\n    timeout_sec: 300\n',
            "",
            "gaori_required_ids_missing",
        ),
        (
            ".gaori/tester.yaml",
            "timeout_sec: 300",
            "timeout_sec: 0",
            "gaori_timeout_invalid",
        ),
        (
            "Makefile",
            "test-prepare: test-requirements\n\t$(RUFF) format --check src tests",
            "test-prepare: test-requirements\n\t$(PYTHON) -m ruff format src tests",
            "prepare_mutating_command",
        ),
        (
            "Makefile",
            "test-prepare: test-requirements\n\t$(RUFF) format --check src tests",
            "test-prepare: test-requirements\n\t$(MAKE) fmt",
            "prepare_mutating_command",
        ),
        (
            "Makefile",
            'test-deploy: test-requirements\n\t@echo "not applicable"',
            "test-deploy: test-requirements\n\t@$(MAKE) --no-print-directory test",
            "make_tiers_not_disjoint",
        ),
        (
            "Makefile",
            'test-deploy: test-requirements\n\t@echo "not applicable"',
            "test-deploy: test-requirements\n\t-@$(MAKE) --no-print-directory test-deploy-unit",
            "make_aggregate_parallel_unsafe",
        ),
        (
            "Makefile",
            'test-deploy: test-requirements\n\t@echo "not applicable"',
            "test-deploy: test-requirements\n\t$(GAORI) run full",
            "gaori_in_makefile_recipe",
        ),
        (
            "Makefile",
            'test-deploy: test-requirements\n\t@echo "not applicable"',
            "test-deploy: test-requirements\n\t-gaori run unit || true",
            "gaori_in_makefile_recipe",
        ),
        (
            "Makefile",
            "fmt:",
            "release-preflight:\n\t@true\nrelease: release-preflight\n\t@true\nfmt:",
            "release_aggregate_invalid",
        ),
        (
            ".gitignore",
            "/.gaori/*\n!.gaori/tester.yaml\n",
            "!.gaori/tester.yaml\n/.gaori/*\n",
            "gitignore_gaori_invalid",
        ),
        (
            ".gitignore",
            "/.gaori/*\n!.gaori/tester.yaml\n",
            ".gaori/\n!.gaori/tester.yaml\n.gaori/runs/\n.gaori/stats/\n",
            "gitignore_gaori_invalid",
        ),
    ],
)
def test_v2_negative_mutation_sentinels(
    tmp_path: Path, rel: str, old: str, new: str, expected_code: str
) -> None:
    _seed_minimal_v2_repo(tmp_path)
    target = tmp_path / rel
    updated = target.read_text().replace(old, new, 1)
    assert updated != target.read_text()
    target.write_text(updated)
    codes = {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }
    assert expected_code in codes


def test_v2_yaml_inline_comments_indent2_patterns_and_wrapped_runner(
    tmp_path: Path,
) -> None:
    _seed_minimal_v2_repo(tmp_path)
    cfg = tmp_path / ".gaori/tester.yaml"
    cfg.write_text(
        cfg.read_text()
        .replace("version: 2", "version: 2  # v2 comment")
        .replace(
            'command: ["make", "test-unit"]', 'command: ["make", "test-unit"]  # gate'
        )
        .replace("    - name: secret", "  - name: secret")
    )
    mk = tmp_path / "Makefile"
    mk.write_text(
        "PYTHON := python3\n"
        + mk.read_text().replace(
            "python3 -m pytest tests/unit",
            "PIP_NO_INDEX=1 $(RUN_PREPARED) $(PYTHON) -m pytest tests/unit",
        )
    )
    result = inspect_testing.inspect_repository(tmp_path)
    assert result["structural_status"] == "conforming"
    assert result["findings"] == []


def test_v2_prerequisite_test_int_is_not_treated_as_not_applicable(
    tmp_path: Path,
) -> None:
    _seed_minimal_v2_repo(tmp_path)
    mk = tmp_path / "Makefile"
    mk.write_text(
        mk.read_text().replace(
            'test-int: test-requirements\n\t@echo "not applicable"',
            'int-suite:\n\tpython3 -m unittest discover\ntest-int: test-requirements int-suite\n\t@echo "done"',
        )
    )
    py = next(
        e
        for e in inspect_testing.inspect_repository(tmp_path)["frameworks"]["entries"]
        if e["language"] == "python"
    )
    assert py["status"] == "waiver_required"
