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
        "  base:\n    command:\n      - make\n      - test\n    parser: generic\n    timeout_sec: 1200\n"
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
            "  base:\n",
            "  full:\n",
            "gaori_prohibited_command_id",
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
            "test-deploy: test-requirements\n\t$(GAORI) run base",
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


@pytest.mark.parametrize(
    ("command", "parser"),
    [
        ("$(RUN_STAGE) -- python3 -m pytest tests/unit", "pytest"),
        ("${RUN_STAGE} --no-mise -- go test -count=1 -v ./...", "go-test"),
        (
            "python3 -I -B tests/run_prepared.py --repository . --stage test-unit --no-mise -- pytest tests/unit",
            "pytest",
        ),
        ("$(RUN_STAGE) -- ginkgo --no-color ./...", "ginkgo"),
        ("$(RUN_STAGE) -- cargo test --offline --locked", "cargo-test"),
        ("$(RUN_STAGE) -- bun run --no-install playwright test", "playwright"),
    ],
)
def test_stage_wrapper_unwrapping_preserves_specialized_parsers(
    command: str, parser: str
) -> None:
    assert inspect_testing.stage_output_parser([command], {}) == parser


def test_v2_run_stage_substages_conforming_and_plain_backward_compat(
    tmp_path: Path,
) -> None:
    _seed_minimal_v2_repo(tmp_path)
    legacy = inspect_testing.inspect_repository(tmp_path)
    assert legacy["structural_status"] == "conforming"
    assert legacy["make"]["stage_timing_enrolled"] is False

    mk = tmp_path / "Makefile"
    mk.write_text(
        "override RUN_STAGE = python3 -I -B tests/run_prepared.py --repository . --stage $@\n"
        ".NOTPARALLEL:\n"
        ".PHONY: test test-prepare _test-prepare test-unit test-int test-e2e test-deploy test-release fmt test-requirements\n"
        "test:\n\t@$(RUN_STAGE) --substages $(MAKE) -- test-prepare test-unit test-int test-e2e\n"
        "test-requirements:\n\t@true\n"
        "test-prepare: test-requirements\n\t@$(RUN_STAGE) -- $(MAKE) --no-print-directory _test-prepare\n"
        "_test-prepare:\n\t$(RUFF) format --check src tests\n"
        "test-unit:\n\tPIP_NO_INDEX=1 $(RUN_STAGE) -- python3 -m pytest tests/unit\n"
        "test-int:\n\tPIP_NO_INDEX=1 $(RUN_STAGE) -- python3 -m pytest tests/int\n"
        "test-e2e:\n\tPIP_NO_INDEX=1 $(RUN_STAGE) -- python3 -m pytest tests/e2e\n"
        'test-deploy: test-requirements\n\t@echo "not applicable"\n'
        'test-release: test-requirements\n\t@echo "not applicable"\n'
        "fmt:\n\t$(RUFF) format src tests\n"
    )
    enrolled = inspect_testing.inspect_repository(tmp_path)
    assert enrolled["structural_status"] == "conforming"
    assert enrolled["findings"] == []
    assert enrolled["make"]["stage_timing_enrolled"] is True
    assert enrolled["make"]["aggregate_mode"] == "recursive_recipe"
    assert enrolled["make"]["aggregate_recursive_calls"] == [
        "test-prepare",
        "test-unit",
        "test-int",
        "test-e2e",
    ]
    parsers = enrolled["frameworks"]["gaori"]["stage_parser_defaults"]
    assert parsers["test-unit"] == "pytest"
    assert parsers["test-int"] == "pytest"

    # Negative sentinels through wrapped RUN_STAGE
    orig_mk = mk.read_text()
    mk.write_text(
        orig_mk.replace(
            "_test-prepare:\n\t$(RUFF) format --check src tests",
            "_test-prepare:\n\t$(RUN_PREPARED) $(RUFF) format src tests",
        )
    )
    assert "prepare_mutating_command" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }

    mk.write_text(
        orig_mk.replace(
            "test-prepare: test-requirements\n\t@$(RUN_STAGE) -- $(MAKE) --no-print-directory _test-prepare",
            "test-prepare: test-requirements\n\t@$(RUN_STAGE) --substages $(MAKE) -- _test-prepare",
        ).replace(
            "_test-prepare:\n\t$(RUFF) format --check src tests",
            "_test-prepare:\n\t$(RUN_PREPARED) $(RUFF) format src tests",
        )
    )
    assert "prepare_mutating_command" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }

    mk.write_text(
        orig_mk.replace(
            'test-deploy: test-requirements\n\t@echo "not applicable"',
            "test-deploy: test-requirements\n\t$(RUN_STAGE) -- $(GAORI) run unit",
        )
    )
    assert "gaori_in_makefile_recipe" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }

    mk.write_text(
        orig_mk.replace(
            "test:\n\t@$(RUN_STAGE) --substages $(MAKE) -- test-prepare test-unit test-int test-e2e",
            "test:\n\t-@$(RUN_STAGE) --substages $(MAKE) -- test-prepare test-unit test-int test-e2e",
        )
    )
    assert "make_aggregate_order_unverifiable" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }

    mk.write_text(
        orig_mk.replace(
            "PIP_NO_INDEX=1 $(RUN_STAGE) -- python3 -m pytest tests/unit",
            "python3 -m pytest tests/unit",
        )
    )
    assert (
        inspect_testing.inspect_repository(tmp_path)["make"]["stage_timing_enrolled"]
        is False
    )


def test_stage_commands_unwraps_bun_run_inside_run_stage(tmp_path: Path) -> None:
    (tmp_path / "Makefile").write_text(
        "test-unit:\n\t@$(RUN_STAGE) --no-mise -- bun run --no-install test:unit\n"
    )
    pkg = {"scripts": {"test:unit": "vitest run tests/unit"}}
    cmds = inspect_testing.stage_commands(tmp_path, pkg)
    assert cmds["test-unit"] == ["vitest run tests/unit"]
    assert inspect_testing.stage_output_parser(cmds["test-unit"], {}) == "vitest"


def test_no_network_env_run_stage_unwraps_to_pytest() -> None:
    cmd = "$(NO_NETWORK_ENV) $(RUN_STAGE) -- $(PYTHON) -m pytest tests/unit"
    assert (
        inspect_testing.stage_output_parser([cmd], {"PYTHON": {"python3"}}) == "pytest"
    )


def test_wrapped_substages_aggregate_expands_bun_playwright_parser(
    tmp_path: Path,
) -> None:
    (tmp_path / "Makefile").write_text(
        "test-e2e:\n\t@$(RUN_STAGE) --substages $(MAKE) -- test-e2e-ui\n"
        "test-e2e-ui:\n\t@$(RUN_STAGE) --no-mise -- bun run --no-install test:e2e\n"
    )
    pkg = {"scripts": {"test:e2e": "playwright test"}}
    cmds = inspect_testing.stage_commands(tmp_path, pkg)
    assert cmds["test-e2e"] == ["playwright test"]
    assert inspect_testing.stage_output_parser(cmds["test-e2e"], {}) == "playwright"


def test_wrapped_bun_reentry_and_missing_stage_substages_rejected(
    tmp_path: Path,
) -> None:
    _seed_minimal_v2_repo(tmp_path)
    mk = tmp_path / "Makefile"
    orig = mk.read_text()
    mk.write_text(
        orig.replace(
            "python3 -m pytest tests/unit",
            "$(RUN_STAGE) -- bun run --no-install test:int",
        )
    )
    assert "make_stage_reentry" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }

    calls, ok = inspect_testing._parse_recursive_calls(
        [
            "@python3 -I -B tests/run_prepared.py --substages $(MAKE) -- test-prepare test-unit"
        ]
    )
    assert calls == []
    assert ok is False


def test_wrapped_helper_substage_bun_reentry_detected(tmp_path: Path) -> None:
    _seed_minimal_v2_repo(tmp_path)
    mk = tmp_path / "Makefile"
    mk.write_text(
        mk.read_text().replace(
            "test-e2e: test-requirements\n\tpython3 -m pytest tests/e2e",
            "test-e2e: test-requirements\n\t@$(RUN_STAGE) --substages $(MAKE) -- test-e2e-ui\n"
            "test-e2e-ui:\n\t@$(RUN_STAGE) -- bun run --no-install test:int",
        )
    )
    assert "make_stage_reentry" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }


def _seed_release_repo(
    root: Path,
    release_recipe: str,
    *,
    target: str = "release",
    preflight: str = "release-preflight",
    prereqs: str = "",
    release_timeout: int = 300,
) -> None:
    _seed_minimal_v2_repo(root)
    mk = root / "Makefile"
    hdr = f"{target}: {prereqs}".rstrip()
    body = f"\n{release_recipe}" if release_recipe else ""
    extra = f"{preflight}:\n\t@true\nrelease-pack:\n\t@true\n{hdr}{body}\nfmt:"
    mk.write_text(
        mk.read_text()
        .replace(" fmt ", f" {preflight} {target} release-pack fmt ")
        .replace("fmt:", extra)
    )
    if target == "release":
        cfg = root / ".gaori/tester.yaml"
        cfg.write_text(
            cfg.read_text().replace(
                "redaction:\n",
                '  release:\n    command: ["make", "release"]\n'
                f"    parser: generic\n    timeout_sec: {release_timeout}\n"
                "redaction:\n",
            )
        )


@pytest.mark.parametrize(
    ("target", "preflight", "recipe"),
    [
        (
            "release",
            "release-preflight",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                '\t@./scripts/release-pack.sh --release-dir "$(RELEASE_DIR)"'
            ),
        ),
        (
            "release",
            "release-preflight",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@./scripts/release-pack.sh --release-dir release/make"
            ),
        ),
        (
            "release",
            "release-preflight",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@$(MAKE) --no-print-directory release-pack"
            ),
        ),
        (
            "release",
            "release-preflight",
            (
                '\t@echo "starting"\n\t@$(MAKE) --no-print-directory release-preflight\n'
                "\t@./scripts/release-pack.sh"
            ),
        ),
        (
            "release",
            "release-preflight",
            "\t@$(RUN_STAGE) --substages $(MAKE) -- release-preflight release-pack",
        ),
        (
            "release",
            "release-preflight",
            "\t@$(MAKE) --no-print-directory release-preflight && ./scripts/release-pack.sh",
        ),
        (
            "release-patch",
            "release-patch-preflight",
            (
                "\t@$(MAKE) --no-print-directory release-patch-preflight\n"
                "\t@./scripts/release-pack.sh"
            ),
        ),
    ],
)
def test_v2_dieted_release_contract_conforming(
    tmp_path: Path, target: str, preflight: str, recipe: str
) -> None:
    _seed_release_repo(
        tmp_path, recipe, target=target, preflight=preflight, release_timeout=300
    )
    result = inspect_testing.inspect_repository(tmp_path)
    assert result["structural_status"] == "conforming"
    assert result["findings"] == []


def test_v2_release_timeout_must_remain_positive(tmp_path: Path) -> None:
    _seed_release_repo(
        tmp_path,
        "\t@$(MAKE) --no-print-directory release-preflight\n"
        "\t@./scripts/release-pack.sh",
        release_timeout=0,
    )
    codes = {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }
    assert "gaori_timeout_invalid" in codes
    assert "gaori_timeout_hierarchy_invalid" not in codes


@pytest.mark.parametrize(
    ("target", "preflight", "prereqs", "recipe"),
    [
        (
            "release",
            "release-preflight",
            "",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@$(MAKE) --no-print-directory test"
            ),
        ),
        (
            "release",
            "release-preflight",
            "",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@$(MAKE) --no-print-directory test-deploy"
            ),
        ),
        (
            "release",
            "release-preflight",
            "",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@$(MAKE) --no-print-directory test-release"
            ),
        ),
        (
            "release",
            "release-preflight",
            "",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@$(MAKE) --no-print-directory test-unit"
            ),
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(RUN_STAGE) --substages $(MAKE) -- release-preflight test",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(RUN_STAGE) --substages make -- release-preflight",
        ),
        (
            "release",
            "release-preflight",
            "",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@$(RUN_STAGE) --substages make -- test-deploy"
            ),
        ),
        (
            "release",
            "release-preflight",
            "",
            (
                "\t@$(MAKE) --no-print-directory release-preflight\n"
                "\t@$(MAKE) test test-deploy"
            ),
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) test test-deploy",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@$(MAKE) -C . test",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) -C . release-preflight",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@$(MAKE) test V=1",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@$(MAKE) V=1",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@make test",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@make release-preflight",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@/usr/bin/make release-preflight",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@gmake test",
        ),
        (
            "release",
            "release-preflight",
            "",
            (
                "\t@./scripts/release-pack.sh\n"
                "\t@$(MAKE) --no-print-directory release-preflight"
            ),
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@echo $(RELEASE_DIR)\n\t@$(MAKE) --no-print-directory release-preflight",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t-@$(MAKE) --no-print-directory release-preflight",
        ),
        (
            "release",
            "release-preflight",
            "",
            '\t@echo "packaging"',
        ),
        (
            "release",
            "release-preflight",
            "",
            "",
        ),
        (
            "release-patch",
            "release-patch-preflight",
            "",
            (
                "\t@$(MAKE) --no-print-directory release-patch-preflight\n"
                "\t@$(MAKE) --no-print-directory test-deploy"
            ),
        ),
        (
            "release-patch",
            "release-patch-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight",
        ),
        (
            "release-patch",
            "release-patch-preflight",
            "release-patch-preflight",
            "\t@./scripts/release-pack.sh",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@command $(MAKE) test",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@exec make test-deploy",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@env -u FOO make test-deploy",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@/usr/bin/env make test-deploy",
        ),
        (
            "release",
            "release-preflight",
            "",
            '\t@$(MAKE) --no-print-directory release-preflight\n\t@/usr/bin/env -S "make test"',
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@/usr/bin/nohup /usr/bin/make test-deploy",
        ),
        (
            "release",
            "release-preflight",
            "",
            '\t@$(MAKE) --no-print-directory release-preflight\n\t@CONFIG_DIR=./env mise exec -- sh -c "make test"',
        ),
        (
            "release",
            "release-preflight",
            "",
            '\t@$(MAKE) --no-print-directory release-preflight\n\t@env -i mise exec -- sh -c "make test"',
        ),
        (
            "release",
            "release-preflight",
            "",
            '\t@$(MAKE) --no-print-directory release-preflight\n\t@/usr/bin/env -u FOO mise exec -- sh -c "make test"',
        ),
        (
            "release",
            "release-preflight",
            "",
            '\t@$(MAKE) --no-print-directory release-preflight\n\t@command -p sh -c "make test"',
        ),
        (
            "release",
            "release-preflight",
            "",
            '\t@$(MAKE) --no-print-directory release-preflight\n\t@env -S "make test"',
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(RUN_STAGE) --substages $(MAKE) -- release-preflight V=1",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(RUN_STAGE) --substages $(MAKE) -- release-preflight $(NEXT)",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@$(MAKE) --no-print-directory $(NEXT)",
        ),
        (
            "release",
            "release-preflight",
            "",
            "\t@$(MAKE) --no-print-directory release-preflight\n\t@$(RUN_STAGE) --substages $(MAKE) test",
        ),
    ],
)
def test_v2_release_negative_mutation_sentinels(
    tmp_path: Path, target: str, preflight: str, prereqs: str, recipe: str
) -> None:
    _seed_release_repo(
        tmp_path, recipe, target=target, preflight=preflight, prereqs=prereqs
    )
    codes = {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }
    assert "release_aggregate_invalid" in codes


def test_v2_release_duplicate_patch_and_transitive_pack_rejected(
    tmp_path: Path,
) -> None:
    _seed_release_repo(
        tmp_path,
        "\t@$(MAKE) --no-print-directory release-patch-preflight",
        target="release-patch",
        preflight="release-patch-preflight",
    )
    mk = tmp_path / "Makefile"
    mk.write_text(
        mk.read_text().replace(
            "release-patch:\n",
            "release-patch: test\nrelease-patch:\n",
        )
    )
    assert "release_aggregate_invalid" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }

    _seed_release_repo(
        tmp_path,
        "\t@$(MAKE) --no-print-directory release-preflight\n"
        "\t@$(MAKE) --no-print-directory release-pack",
    )
    mk = tmp_path / "Makefile"
    mk.write_text(
        mk.read_text().replace(
            "release-pack:\n\t@true\n", "release-pack: test\n\t@true\n"
        )
    )
    assert "release_aggregate_invalid" in {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }


def test_legacy_lockfile_order_is_deterministic(tmp_path: Path) -> None:
    for name in ("yarn.lock", "pnpm-lock.yaml", "package-lock.json"):
        (tmp_path / name).write_text("x\n")
    res, _ = inspect_testing.inspect_bun(tmp_path, {}, {"present": True}, False)
    assert res["legacy_package_manager_files"] == [
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
    ]
