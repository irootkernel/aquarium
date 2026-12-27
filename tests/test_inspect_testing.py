from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/aquarium/skills/test-setup/scripts/inspect_testing.py"

sys.path.insert(0, str(SCRIPT.parent))

import inspect_testing


@contextmanager
def case(**labels: object):
    try:
        yield
    except AssertionError as error:
        raise AssertionError(f"case {labels}: {error}") from error


class TestInspectTesting:
    @pytest.fixture(autouse=True)
    def repository_fixture(self, tmp_path: Path) -> None:
        self.repository = tmp_path / "repository"
        self.repository.mkdir()

    def write(self, relative_path: str, content: str) -> None:
        path = self.repository / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(content), encoding="utf-8")

    def write_gaori_v2(self) -> None:
        self.write(
            ".gaori/tester.yaml",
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
                parser: generic
                timeout_sec: 300
              int:
                command: ["make", "test-int"]
                tags: [integration]
                parser: generic
                timeout_sec: 300
              e2e:
                command: ["make", "test-e2e"]
                tags: [e2e]
                parser: generic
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
                - name: secret
                  regex: 'secret=\\S+'
                  replace: 'secret=<redacted>'
            """,
        )
        self.write(".gitignore", "/.gaori/*\n!.gaori/tester.yaml\n/release/\n")

    def enroll(self, profile: str) -> None:
        if not (self.repository / ".gaori/tester.yaml").exists():
            self.write_gaori_v2()
        self.write(
            "TESTING.md",
            f"""\
            # Testing

            ## Contract

            Contract: aquarium-test-contract/v2
            Profile: {profile}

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
        )

    def write_make_contract(
        self, commands: dict[str, str] | None = None, preamble: str = ""
    ) -> None:
        recipes = {
            "test": "\n".join(
                f"$(MAKE) {stage}" for stage in inspect_testing.MAKE_STAGES
            ),
            **{stage: "@true" for stage in inspect_testing.MAKE_STAGES},
            "test-deploy": '@echo "not applicable"',
            "test-release": '@echo "not applicable"',
            **(commands or {}),
        }
        self.write(
            "Makefile",
            preamble
            + ".NOTPARALLEL:\n"
            + ".PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release\n\n"
            + "\n\n".join(
                name + ":\n" + "\n".join("\t" + line for line in recipe.splitlines())
                for name, recipe in recipes.items()
            )
            + "\n",
        )

    def write_bun_adapter(self) -> None:
        self.write(
            "Makefile",
            """\
            .NOTPARALLEL:
            .PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release

            test:
            \t$(MAKE) test-prepare
            \t$(MAKE) test-unit
            \t$(MAKE) test-int
            \t$(MAKE) test-e2e

            test-prepare:
            \tbun run test:prepare

            test-unit:
            \tbun run test:unit

            test-int:
            \tbun run test:int

            test-e2e:
            \tbun run test:e2e

            test-deploy:
            \t@echo "not applicable"

            test-release:
            \t@echo "not applicable"
            """,
        )

    def write_ginkgo_make_contract(self) -> None:
        self.write(
            "Makefile",
            """\
            .NOTPARALLEL:
            .PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release
            test:
            \t$(MAKE) test-prepare
            \t$(MAKE) test-unit
            \t$(MAKE) test-int
            \t$(MAKE) test-e2e
            test-prepare:
            \t@true
            test-unit:
            \tginkgo -race ./...
            test-int:
            \tginkgo -race ./...
            test-e2e:
            \t@true
            test-deploy:
            \t@echo "not applicable"
            test-release:
            \t@echo "not applicable"
            """,
        )

    def write_ginkgo_evidence(self) -> None:
        self.write(
            "go.mod",
            """\
            module example.com/fixture

            go 1.26

            require (
                github.com/onsi/ginkgo/v2 v2.27.2
                github.com/onsi/gomega v1.38.2
            )
            """,
        )
        self.write(
            "go.sum",
            """\
            github.com/onsi/ginkgo/v2 v2.27.2 h1:fixture
            github.com/onsi/gomega v1.38.2 h1:fixture
            """,
        )
        self.write(
            "fixture_test.go",
            """\
            package fixture_test

            import (
                . "github.com/onsi/ginkgo/v2"
                . "github.com/onsi/gomega"
            )
            """,
        )

    def write_bun_package(self, test_command: str | None = None) -> None:
        package = {
            "name": "fixture",
            "private": True,
            "packageManager": "bun@1.3.14",
            "devDependencies": {"typescript": "1.0.0", "vitest": "4.0.0"},
            "scripts": {
                "test": test_command
                or "bun run test:prepare && bun run test:unit && bun run test:int && bun run test:e2e",
                "test:prepare": "bun run format && bun run lint && bun run typecheck",
                "test:unit": "bun run vitest run tests/unit",
                "test:int": "bun run vitest run tests/integration",
                "test:e2e": "bun run vitest run tests/e2e",
            },
        }
        self.write("package.json", json.dumps(package))
        self.write("bun.lock", 'vitest = "4.0.0"\n')

    @staticmethod
    def framework(result: dict[str, object], language: str) -> dict[str, object]:
        frameworks = result["frameworks"]
        assert isinstance(frameworks, dict)
        entries = frameworks["entries"]
        assert isinstance(entries, list)
        return next(entry for entry in entries if entry["language"] == language)

    def test_conforming_make_profile(self) -> None:
        self.write_make_contract({"test-unit": "cargo test", "test-int": "cargo test"})
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["selected_profile"] == "make"
        assert result["structural_status"] == "conforming"
        assert result["make"]["aggregate_mode"] == "recursive_recipe"
        assert result["make"]["aggregate_recursive_calls"] == list(
            inspect_testing.MAKE_STAGES
        )

    def test_unrelated_make_configuration_preserves_stage_behavior(self) -> None:
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write_make_contract(
            {
                "test": "@printf 'Running tests\\n'\n"
                + "\n".join(
                    f"$(MAKE) '{stage}'" for stage in inspect_testing.MAKE_STAGES
                ),
                "test-unit": "$(PYTHON) -m 'pytest' tests/unit",
                "test-int": "$(PYTHON) -m pytest tests/integration",
            },
            preamble="FILES := one.py \\\n  two.py\n"
            "ifneq ($(wildcard .venv/bin/python),)\nPYTHON := .venv/bin/python\n"
            "else # fallback\nPYTHON := python3\nendif # interpreter\n"
            "define UNUSED_MESSAGE\nnot a rule\nendef # message\n"
            "BUN ?= bun\nUNUSED = $(info not expanded)\n"
            "unrelated: BUN = false\n",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert result["make"]["output_unverifiable"] is False
        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]
        assert parsers["test-unit"] == parsers["test-int"] == "pytest"

    def test_make_read_time_output_affects_parser_but_not_stage_order(self) -> None:
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write_make_contract(
            {"test-unit": "pytest unit", "test-int": "pytest integration"},
            preamble="$(info Building tests)\n",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert result["make"]["output_unverifiable"] is True
        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]
        assert parsers["test-unit"] == parsers["test-int"] == "generic"

    @pytest.mark.parametrize(
        ("declarations", "expected"),
        [
            ("PYTHON := false\nPYTHON := python3\n", "pytest"),
            ("ifdef OPTIONAL_RUNNER\nPYTHON := python3\nendif # optional\n", "generic"),
        ],
    )
    def test_runner_resolution_uses_effective_definitions(
        self, declarations: str, expected: str
    ) -> None:
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write_make_contract(
            {
                "test-unit": "$(PYTHON) -m pytest unit",
                "test-int": "python3 -m pytest integration",
            },
            preamble=declarations,
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]
        assert parsers["test-unit"] == expected
        assert parsers["test-int"] == "pytest"

    @pytest.mark.parametrize("unconditional", [False, True])
    def test_conditional_phony_does_not_prove_unconditional_execution(
        self, unconditional: bool
    ) -> None:
        self.write_make_contract({"test-unit": "cargo test", "test-int": "cargo test"})
        self.write("Cargo.toml", '[package]\nname="product"\n')
        makefile = self.repository / "Makefile"
        content = makefile.read_text()
        notp, declaration, rest = content.split("\n", 2)
        makefile.write_text(
            notp
            + "\nifdef STRICT\n"
            + declaration
            + "\nendif # strict\n"
            + rest
            + ("\n" + declaration + "\n" if unconditional else "")
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == (
            "conforming" if unconditional else "unverifiable"
        )
        for target in result["make"]["targets"].values():
            assert target["phony"] is unconditional
            assert (
                target["definitions"][0]["execution_unverifiable"] is not unconditional
            )
        codes = {item["code"] for item in result["findings"]}
        assert ("make_target_execution_unverifiable" in codes) is not unconditional
        assert "make_target_not_phony" not in codes

    def test_rule_comment_cannot_supply_an_inline_recipe(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text()
            .replace("test:\n", "test: # all stages; fail fast\n")
            .replace("test-unit:\n\t@true", "test-unit: ; @printf '# unit; ready\\n'")
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert {row["code"] for row in result["findings"]} == {
            "product_discovery_unverified"
        }
        assert result["make"]["aggregate_mode"] == "recursive_recipe"
        assert (
            result["make"]["targets"]["test"]["definitions"][0]["recipe_command_count"]
            == 4
        )
        assert (
            result["make"]["targets"]["test-unit"]["definitions"][0][
                "recipe_command_count"
            ]
            == 1
        )

    def test_conditional_phony_is_local_to_one_shared_rule_target(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text()
            .replace(
                ".PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release",
                ".PHONY: test test-prepare test-int test-e2e test-deploy test-release\n"
                "ifdef STRICT\n.PHONY: test-unit\nendif",
            )
            .replace("test-unit:\n\t@true\n\ntest-int:", "test-unit test-int:")
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        targets = result["make"]["targets"]
        assert targets["test-unit"]["definitions"][0]["execution_unverifiable"] is True
        assert targets["test-int"]["definitions"][0]["execution_unverifiable"] is False

    @pytest.mark.parametrize(
        "runner",
        ["ginkgo", "bun run vitest run", "bun test", "dart test", "flutter test"],
    )
    def test_joined_runner_commands_retain_framework_evidence(
        self, runner: str
    ) -> None:
        command = f"{runner} unit && {runner} integration"
        self.write_make_contract({"test-unit": command, "test-int": command})
        language = "go"
        if runner == "ginkgo":
            self.write_ginkgo_evidence()
        elif runner.startswith("bun"):
            language = "typescript"
            self.write_bun_adapter()
            self.write_bun_package()
            package = json.loads((self.repository / "package.json").read_text())
            for stage in ("test:unit", "test:int"):
                package["scripts"][stage] = command
            self.write("package.json", json.dumps(package))
        else:
            language = "flutter" if runner.startswith("flutter") else "dart"
            self.write(
                "pubspec.yaml",
                "dev_dependencies:\n  "
                + (
                    "flutter_test:\n    sdk: flutter\n"
                    if language == "flutter"
                    else "test: ^1.25.0\n"
                ),
            )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        entry = self.framework(result, language)
        if runner == "bun test":
            assert "bun-test" in entry["detected"]
            assert entry["status"] == "waiver_required"
        else:
            assert entry["status"] == "canonical"
            assert entry["unit_int_parser"] != "generic"

    @pytest.mark.parametrize("prerequisite", ["ready:\n", "ready: ready\n"])
    def test_prerequisite_output_is_followed_without_executing_it(
        self, prerequisite: str
    ) -> None:
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write_make_contract(
            {"test-unit": "pytest unit", "test-int": "pytest integration"}
        )
        path = self.repository / "Makefile"
        path.write_text(
            path.read_text().replace("test-unit:\n", "test-unit: ready\n")
            + prerequisite
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]
        assert parsers["test-unit"] == (
            "generic" if "ready: ready" in prerequisite else "pytest"
        )
        assert parsers["test-int"] == "pytest"

    @pytest.mark.parametrize(
        ("aggregate", "valid"),
        [
            (
                'bun run "test:prepare"&&bun run test:unit &&\n bun run test:int&&bun run test:e2e',
                True,
            ),
            (
                "bun run test:unit && bun run test:prepare && bun run test:int && bun run test:e2e",
                False,
            ),
            (
                "bun run test:prepare; bun run test:unit; bun run test:int; bun run test:e2e",
                False,
            ),
            (
                "bun run test:prepare && bun run test:unit && bun run test:int && bun run test:e2e && bun run test:e2e",
                False,
            ),
        ],
    )
    def test_bun_aggregate_checks_execution_order_and_failure_propagation(
        self, aggregate: str, valid: bool
    ) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        package = json.loads((self.repository / "package.json").read_text())
        package["scripts"]["test"] = aggregate
        self.write("package.json", json.dumps(package))
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        # In v2, root Makefile owns aggregate orchestration; scripts.test does not affect conformance.
        assert result["selected_profile"] == "make"
        assert result["make"]["aggregate_mode"] == "recursive_recipe"
        assert result["structural_status"] == "conforming"

    def test_testing_document_accepts_structured_markdown_declarations(self) -> None:
        self.write_make_contract({"test-unit": "cargo test", "test-int": "cargo test"})
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.enroll("make")
        path = self.repository / "TESTING.md"
        content = (
            path.read_text()
            .replace("## Contract", "## contract ##")
            .replace(
                "Contract: aquarium-test-contract/v2\nProfile: make",
                "- **Contract:** `aquarium-test-contract/v2`\n- **Profile:** `make`",
            )
            .replace(
                "Fixture commands.",
                "```sh\nmake test\n```",
            )
        )
        path.write_text(content)

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert result["testing_document"]["profile"] == "make"

    @pytest.mark.parametrize(
        "example",
        [
            "<!-- Contract: aquarium-test-contract/v2 -->",
            "```text\nContract: aquarium-test-contract/v2\n```",
        ],
    )
    def test_document_examples_do_not_enroll_the_repository(self, example: str) -> None:
        self.write_make_contract()
        self.enroll("make")
        path = self.repository / "TESTING.md"
        path.write_text(
            path.read_text().replace("Contract: aquarium-test-contract/v2", example)
        )

        result = inspect_testing.inspect_repository(self.repository)

        assert "testing_contract_unregistered" in {
            item["code"] for item in result["findings"]
        }

    def test_list_nested_fenced_example_cannot_conflict_with_real_declarations(
        self,
    ) -> None:
        self.write_make_contract({"test-unit": "cargo test", "test-int": "cargo test"})
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.enroll("make")
        path = self.repository / "TESTING.md"
        path.write_text(
            path.read_text().replace(
                "Profile: make",
                "Profile: make\n\n"
                "- Migration example:\n"
                "    ```text\n"
                "    Contract: aquarium-test-contract/v1\n"
                "    Profile: typescript-bun\n"
                "    ```",
            )
        )

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert result["testing_document"]["profile"] == "make"

    def test_first_contract_body_line_cannot_enroll_from_indented_example(
        self,
    ) -> None:
        self.write_make_contract()
        self.enroll("make")
        path = self.repository / "TESTING.md"
        content = path.read_text()
        content = content.replace(
            "## Contract\n\nContract: aquarium-test-contract/v2\nProfile: make",
            "## Contract\n    Contract: aquarium-test-contract/v2\n"
            "    Profile: typescript-bun\n\nProfile: make",
        )
        path.write_text(content)

        result = inspect_testing.inspect_repository(self.repository)

        assert not result["testing_document"]["contract_registered"]
        assert result["testing_document"]["profile"] == "make"

    def test_trailing_unicode_whitespace_does_not_change_declarations(self) -> None:
        self.write_make_contract({"test-unit": "cargo test", "test-int": "cargo test"})
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.enroll("make")
        path = self.repository / "TESTING.md"
        path.write_text(
            path.read_text()
            .replace(
                "Contract: aquarium-test-contract/v2",
                "Contract: aquarium-test-contract/v2\N{NO-BREAK SPACE}",
            )
            .replace("Profile: make", "Profile: make\N{NO-BREAK SPACE}")
        )

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert result["testing_document"]["profile"] == "make"

    def test_contract_identifier_is_exact_while_profile_enum_is_case_normalized(
        self,
    ) -> None:
        self.write_make_contract({"test-unit": "cargo test", "test-int": "cargo test"})
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.enroll("make")
        path = self.repository / "TESTING.md"
        path.write_text(path.read_text().replace("Profile: make", "Profile: MAKE"))

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"

        path.write_text(
            path.read_text().replace(
                "Contract: aquarium-test-contract/v2",
                "Contract: Aquarium-Test-Contract/v2",
            )
        )
        result = inspect_testing.inspect_repository(self.repository)
        assert "testing_contract_unregistered" in {
            item["code"] for item in result["findings"]
        }

    def test_document_prose_does_not_enroll_or_select_a_profile(self) -> None:
        self.write_make_contract()
        self.enroll("make")
        path = self.repository / "TESTING.md"
        path.write_text(
            path.read_text().replace(
                "Contract: aquarium-test-contract/v2\nProfile: make",
                "This repository is enrolled in aquarium-test-contract/v2 with the make profile.",
            )
        )

        result = inspect_testing.inspect_repository(self.repository)

        codes = {item["code"] for item in result["findings"]}
        assert "testing_contract_unregistered" in codes
        assert "testing_profile_missing" in codes

    def test_document_rejects_conflicting_structured_declarations(self) -> None:
        self.write_make_contract()
        self.enroll("make")
        path = self.repository / "TESTING.md"
        path.write_text(
            path.read_text().replace(
                "Contract: aquarium-test-contract/v2\nProfile: make",
                "Contract: aquarium-test-contract/v2\n"
                "Contract: aquarium-test-contract/v1\n"
                "Profile: make\n"
                "Profile: typescript-bun",
            )
        )

        result = inspect_testing.inspect_repository(self.repository)

        codes = {item["code"] for item in result["findings"]}
        assert "testing_contract_unregistered" in codes
        assert "testing_profile_missing" in codes

    def test_symlinked_root_makefile_is_not_read(self) -> None:
        external = self.repository.parent / "credentials.make"
        external.write_text("credential-marker: secret\n", encoding="utf-8")
        (self.repository / "Makefile").symlink_to(external)
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert not result["make"]["present"]
        assert "credential-marker" not in json.dumps(result)

    def test_prerequisite_aggregate_is_parallel_unsafe(self) -> None:
        self.write(
            "Makefile",
            """\
            .NOTPARALLEL:
            .PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release
            test: test-prepare test-unit test-int test-e2e
            test-prepare test-unit test-int test-e2e test-deploy test-release:
            \t@true
            """,
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["make"]["aggregate_mode"] == "prerequisites"
        assert "make_aggregate_parallel_unsafe" in {
            item["code"] for item in result["findings"]
        }

    def test_quoted_recursive_make_text_is_not_an_executable_stage(self) -> None:
        self.write(
            "Makefile",
            """\
            .NOTPARALLEL:
            .PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release
            test:
            \t@echo '$(MAKE) test-prepare'
            \t@echo '$(MAKE) test-unit'
            \t@echo '$(MAKE) test-int'
            \t@echo '$(MAKE) test-e2e'
            test-prepare test-unit test-int test-e2e test-deploy test-release:
            \t@true
            """,
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["make"]["aggregate_mode"] == "unverifiable"
        assert result["make"]["aggregate_recursive_calls"] == []
        assert "make_aggregate_order_unverifiable" in {
            item["code"] for item in result["findings"]
        }

    def test_error_ignoring_recursive_make_calls_are_not_fail_fast(self) -> None:
        self.write_make_contract()
        makefile = self.repository.joinpath("Makefile")
        makefile.write_text(
            makefile.read_text(encoding="utf-8").replace("\t$(MAKE)", "\t-$(MAKE)"),
            encoding="utf-8",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert result["make"]["aggregate_mode"] == "unverifiable"
        assert result["make"]["aggregate_recursive_calls"] == []

    def test_extra_make_aggregate_command_is_unverifiable(self) -> None:
        self.write_make_contract()
        makefile = self.repository.joinpath("Makefile")
        makefile.write_text(
            makefile.read_text(encoding="utf-8").replace(
                "\t$(MAKE) test-unit", "\tfalse\n\t$(MAKE) test-unit"
            ),
            encoding="utf-8",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert result["make"]["aggregate_mode"] == "unverifiable"

    def test_oneshell_make_aggregate_is_unverifiable(self) -> None:
        self.write_make_contract()
        makefile = self.repository.joinpath("Makefile")
        makefile.write_text(
            ".ONESHELL:\n" + makefile.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert result["make"]["global_shell_semantics"]
        assert "make_authority_unverifiable" in {
            item["code"] for item in result["findings"]
        }

    def test_custom_make_shell_is_unverifiable(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            "SHELL := /bin/true\n" + makefile.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert result["make"]["global_shell_semantics"]

    def test_makeflags_error_ignoring_is_unverifiable(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            "MAKEFLAGS += -i\n" + makefile.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert result["make"]["global_shell_semantics"]

    def test_included_make_authority_is_unverifiable(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            "include ignored.mk\n" + makefile.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        self.write("ignored.mk", ".IGNORE:\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert result["make"]["authority_includes_unresolved"]

    def test_conforming_typescript_bun_profile_and_make_adapter(self) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]
        assert result["selected_profile"] == "make"
        assert result["structural_status"] == "conforming"
        assert result["make"]["aggregate_mode"] == "recursive_recipe"
        assert self.framework(result, "typescript")["status"] == "canonical"
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"]
            == "vitest"
        )

    def test_bun_reverse_make_edge_and_unpinned_runtime_fail(self) -> None:
        self.write_bun_package(test_command="make test")
        package = json.loads(
            (self.repository / "package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] = "make test-unit"
        package.pop("packageManager")
        (self.repository / "package.json").write_text(
            json.dumps(package), encoding="utf-8"
        )
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        codes = {item["code"] for item in result["findings"]}

        assert result["structural_status"] == "nonconforming"
        assert "bun_make_cycle" in codes
        assert "bun_version_unpinned" in codes

    def test_bun_upward_make_test_forward_is_allowed_in_v2(self) -> None:
        self.write_bun_package(test_command="make test")
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        assert "bun_make_cycle" not in {item["code"] for item in result["findings"]}

    def test_polyglot_root_keeps_make_authority(self) -> None:
        self.write_ginkgo_make_contract()
        self.write_bun_package()
        self.write_ginkgo_evidence()
        path = self.repository / "Makefile"
        content = path.read_text()
        for stage in ("unit", "int"):
            content = content.replace(
                f"test-{stage}:\n\tginkgo -race ./...",
                f"test-{stage}:\n\tginkgo -race ./... && bun run test:{stage}",
            )
        path.write_text(content)
        self.enroll("polyglot-make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["go", "typescript"]
        assert result["selected_profile"] == "polyglot-make"
        assert result["structural_status"] == "conforming"
        assert result["make"]["aggregate_mode"] == "recursive_recipe"
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"]
            == "generic"
        )

    def test_go_ginkgo_and_gomega_are_canonical(self) -> None:
        self.write_ginkgo_make_contract()
        self.write_ginkgo_evidence()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "go")

        assert result["structural_status"] == "conforming"
        assert framework["status"] == "canonical"
        assert framework["unit_int_parser"] == "ginkgo"

    def test_ginkgo_information_commands_are_not_canonical(self) -> None:
        for subcommand in (
            "--dry-run ./...",
            "--dry-run=true ./...",
            "--dryRun ./...",
            "build ./...",
            "help",
            "labels",
            "outline",
            "version",
        ):
            with case(subcommand=subcommand):
                self.write_ginkgo_make_contract()
                makefile = self.repository / "Makefile"
                makefile.write_text(
                    makefile.read_text(encoding="utf-8").replace(
                        "ginkgo -race ./...", f"ginkgo {subcommand}"
                    ),
                    encoding="utf-8",
                )
                self.write_ginkgo_evidence()
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "unverifiable"

    def test_go_comments_are_not_ginkgo_dependency_or_import_authority(self) -> None:
        self.write_ginkgo_make_contract()
        self.write(
            "go.mod",
            "module example.com/fixture\n\ngo 1.26\n\n"
            "// github.com/onsi/ginkgo/v2 v2.27.2\n"
            "// github.com/onsi/gomega v1.38.2\n",
        )
        self.write(
            "go.sum",
            "// github.com/onsi/ginkgo/v2 v2.27.2 h1:fixture\n"
            "// github.com/onsi/gomega v1.38.2 h1:fixture\n",
        )
        self.write(
            "fixture_test.go",
            "package fixture_test\n\n"
            "// github.com/onsi/ginkgo/v2\n"
            "// github.com/onsi/gomega\n",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "go")["status"] == "waiver_required"

    def test_ginkgo_explicit_false_dry_run_executes_tests(self) -> None:
        self.write_ginkgo_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8").replace(
                "ginkgo -race ./...", "ginkgo --dry-run=false -race ./..."
            ),
            encoding="utf-8",
        )
        self.write_ginkgo_evidence()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert self.framework(result, "go")["status"] == "canonical"

    def test_go_standard_testing_requires_legacy_waiver_review(self) -> None:
        self.write_make_contract()
        self.write("go.mod", "module example.com/fixture\n\ngo 1.26\n")
        self.write("thing_test.go", 'package fixture\n\nimport "testing"\n')
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "go")

        assert result["structural_status"] == "unverifiable"
        assert framework["waiver_required"]
        assert "framework_waiver_required" in {
            item["code"] for item in result["findings"]
        }

    def test_stale_go_dependencies_do_not_select_ginkgo_parser(self) -> None:
        self.write_make_contract()
        self.write_ginkgo_evidence()
        self.repository.joinpath("go.sum").unlink()
        self.write("fixture_test.go", 'package fixture\n\nimport "testing"\n')
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "go")

        assert result["structural_status"] == "unverifiable"
        assert framework["unit_int_parser"] == "generic"
        assert framework["waiver_required"]

    def test_dependency_only_python_does_not_select_pytest_parser(self) -> None:
        self.write_make_contract()
        self.write(
            "pyproject.toml", '[project.optional-dependencies]\ntest = ["pytest>=8"]\n'
        )
        self.write("Cargo.toml", '[package]\nname = "fixture"\nversion = "0.1.0"\n')
        self.enroll("polyglot-make")

        result = inspect_testing.inspect_repository(self.repository)

        assert self.framework(result, "python")["unit_int_parser"] == "generic"
        assert self.framework(result, "rust")["unit_int_parser"] == "generic"
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-int"]
            == "generic"
        )

    @pytest.mark.parametrize(
        ("unit_command", "canonical"),
        [
            ("@echo unit\n$(PYTHON) -m pytest tests/unit\n@printf 'done\\n'", True),
            ("@echo unit && $(PYTHON) -m pytest tests/unit && printf 'done\\n'", True),
            ("@echo pytest tests/unit", False),
        ],
    )
    def test_python_logging_preserves_framework_evidence(
        self, unit_command: str, canonical: bool
    ) -> None:
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write_make_contract(
            {"test-unit": unit_command, "test-int": "$(PYTHON) -m pytest tests/int"},
            preamble="PYTHON := python3\n",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "python")
        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]

        assert result["structural_status"] == (
            "conforming" if canonical else "unverifiable"
        )
        assert framework["status"] == ("canonical" if canonical else "waiver_required")
        assert parsers["test-unit"] == "generic"
        assert parsers["test-int"] == "pytest"

    def test_python_mixed_frameworks_require_waiver_and_map_stage_parsers(self) -> None:
        self.write(
            "Makefile",
            """\
            .NOTPARALLEL:
            .PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release

            test:
            \t$(MAKE) test-prepare
            \t$(MAKE) test-unit
            \t$(MAKE) test-int
            \t$(MAKE) test-e2e

            test-prepare:
            \t@true

            test-unit:
            \tpython3 -m pytest tests/unit

            test-int:
            \tpython3 -m unittest tests/test_integration.py

            test-e2e:
            \tpython3 -m pytest tests/e2e

            test-deploy:
            \t@echo "not applicable"

            test-release:
            \t@echo "not applicable"
            """,
        )
        self.write("pyproject.toml", "[tool.pytest.ini_options]\n")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "python")
        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]

        assert result["structural_status"] == "unverifiable"
        assert framework["detected"] == ["pytest", "unittest"]
        assert framework["waiver_required"]
        assert parsers["test-unit"] == "pytest"
        assert parsers["test-int"] == "generic"

    @pytest.mark.parametrize(
        "runner",
        [
            "python3 -m nose",
            "python3 -m nose2",
            "python3 -m nosetests",
            ".venv/bin/nose2",
        ],
    )
    def test_pytest_and_legacy_nose_mixture_requires_waiver(self, runner: str) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace(
                "test-unit:\n\t@true",
                f"test-unit:\n\tpython3 -m pytest tests/unit\n\t{runner} tests.legacy",
            )
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest tests/int"),
            encoding="utf-8",
        )
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "python")

        assert result["structural_status"] == "unverifiable"
        assert framework["detected"] == ["pytest", "legacy-python-runner"]
        assert framework["unit_int_parser"] == "generic"

    def test_pytest_requirement_with_extras_is_valid_authority(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int"),
            encoding="utf-8",
        )
        self.write("requirements.txt", "pytest[testing]==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert self.framework(result, "python")["status"] == "canonical"

    def test_pytest_plugin_pin_is_not_malformed_core_authority(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int"),
            encoding="utf-8",
        )
        self.write("requirements.txt", "pytest==9.1.1\npytest-cov==7.0.0\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"

    def test_pytest_configuration_is_not_dependency_authority(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int"),
            encoding="utf-8",
        )
        self.write(
            "pyproject.toml",
            "[project]\nname = 'pytest'\n[tool.pytest.ini_options]\naddopts = '-ra'\n",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["status"] == "waiver_required"

    def test_python_unittest_e2e_requires_waiver(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int")
            .replace(
                "test-e2e:\n\t@true",
                "test-e2e:\n\tpython3 -m unittest discover tests/e2e",
            ),
            encoding="utf-8",
        )
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["status"] == "waiver_required"

    def test_empty_bun_lock_is_not_dependency_evidence(self) -> None:
        self.write_bun_package()
        self.write("bun.lock", "")
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert "bun_lock_missing" in {item["code"] for item in result["findings"]}

    @pytest.mark.parametrize("e2e_path", ["tests/e2e", "e2e"])
    def test_typescript_profile_allows_python_pytest_e2e_handler(
        self, e2e_path: str
    ) -> None:
        self.write_bun_package()
        self.write("requirements-dev.txt", "pytest>=8.0\n")
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = f"python3 -m pytest {e2e_path}"
        self.write("package.json", json.dumps(package))
        self.write(f"{e2e_path}/test_cli.py", "def test_cli():\n    assert True\n")
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]
        assert result["selected_profile"] == "make"
        assert result["structural_status"] == "conforming"

    def test_pytest_option_value_is_not_a_typescript_owned_e2e_root(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m pytest --rootdir src e2e"
        self.write("package.json", json.dumps(package))
        self.write("e2e/test_cli.py", "def test_cli():\n    assert True\n")
        self.write("src/service.py", "def run():\n    return True\n")
        self.write_bun_adapter()
        self.enroll("polyglot-make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["python", "typescript"]
        assert result["selected_profile"] == "polyglot-make"

    def test_pytest_node_selector_is_a_typescript_owned_e2e_source(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m pytest e2e/test_cli.py::test_cli"
        self.write("package.json", json.dumps(package))
        self.write("e2e/test_cli.py", "def test_cli():\n    assert True\n")
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]
        assert result["selected_profile"] == "make"

    def test_pytest_ignore_value_is_not_a_typescript_owned_e2e_root(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m pytest --ignore src e2e"
        self.write("package.json", json.dumps(package))
        self.write("e2e/test_cli.py", "def test_cli():\n    assert True\n")
        self.write("src/service.py", "def run():\n    return True\n")
        self.write_bun_adapter()
        self.enroll("polyglot-make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["python", "typescript"]
        assert result["selected_profile"] == "polyglot-make"

    def test_unknown_pytest_option_fails_closed_for_e2e_ownership(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m pytest --plugin-path e2e"
        self.write("package.json", json.dumps(package))
        self.write("e2e/test_cli.py", "def test_cli():\n    assert True\n")
        self.write_bun_adapter()
        self.enroll("polyglot-make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["python", "typescript"]
        assert result["selected_profile"] == "polyglot-make"

    def test_unknown_equals_pytest_option_fails_closed_for_e2e_ownership(
        self,
    ) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m pytest --plugin-path=e2e e2e"
        self.write("package.json", json.dumps(package))
        self.write("e2e/test_cli.py", "def test_cli():\n    assert True\n")
        self.write_bun_adapter()
        self.enroll("polyglot-make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["python", "typescript"]

    def test_pytest_option_terminator_preserves_e2e_roots(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m pytest -- e2e src"
        self.write("package.json", json.dumps(package))
        self.write("e2e/test_cli.py", "def test_cli():\n    assert True\n")
        self.write("src/test_service.py", "def test_service():\n    assert True\n")
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]

    def test_pytest_assert_value_is_not_an_e2e_root(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m pytest --assert plain e2e"
        self.write("package.json", json.dumps(package))
        self.write("e2e/test_cli.py", "def test_cli():\n    assert True\n")
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]

    def test_node_modules_python_is_not_product_source(self) -> None:
        self.write_bun_package()
        self.write(
            "node_modules/example/tool.py", "def dependency():\n    return True\n"
        )
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]

    def test_venv_python_is_not_product_or_framework_source(self) -> None:
        self.write_bun_package()
        self.write(
            "venv/lib/python3.13/site-packages/example/test_helpers.py",
            "import unittest\n",
        )
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]
        assert {entry["language"] for entry in result["frameworks"]["entries"]} == {
            "typescript"
        }

    def test_vitest_list_subcommand_is_not_canonical(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] = "bun run vitest list tests/unit"
        package["scripts"]["test:int"] = "bun run vitest list tests/integration"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "typescript")["status"] == "waiver_required"

    def test_gmake_reverse_edge_is_a_bun_make_cycle(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += " && gmake hidden-test"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert "test:unit" in result["bun"]["make_cycles"]
        assert "bun_make_cycle" in {item["code"] for item in result["findings"]}

    def test_tox_python_is_not_product_or_framework_source(self) -> None:
        self.write_bun_package()
        self.write(
            ".tox/lib/python3.13/site-packages/example/test_helpers.py",
            "import unittest\n",
        )
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["typescript"]
        assert result["frameworks"]["entries"] == [
            entry
            for entry in result["frameworks"]["entries"]
            if entry["language"] == "typescript"
        ]

    def test_typescript_profile_requires_waiver_for_python_unittest_e2e(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "python3 -m unittest discover tests/e2e"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "typescript")["status"] == "canonical"
        assert self.framework(result, "python")["legacy_stages"] == ["test-e2e"]
        assert self.framework(result, "python")["status"] == "waiver_required"

    def test_typescript_and_manifestless_python_unit_layers_are_polyglot(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        for name in ("test:unit", "test:int"):
            package["scripts"][name] += " && python3 -m unittest tests.legacy"
        package["scripts"]["test:e2e"] = "python3 -m pytest tests/e2e"
        self.write("package.json", json.dumps(package))
        self.write("src/service.py", "def run():\n    return True\n")
        self.write_bun_adapter()
        self.enroll("polyglot-make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["python", "typescript"]
        assert result["selected_profile"] == "polyglot-make"
        assert result["structural_status"] == "unverifiable"
        assert "framework_waiver_required" in {
            row["code"] for row in result["findings"]
        }
        assert self.framework(result, "python")["status"] == "waiver_required"
        assert self.framework(result, "typescript")["status"] == "waiver_required"

    @pytest.mark.parametrize(
        ("name", "content"),
        [
            ("requirements.txt", "# pytest\n"),
            ("setup.py", "# pytest\nfrom setuptools import setup\nsetup()\n"),
            ("setup.py", "from setuptools import setup\nsetup(name='pytest')\n"),
            (
                "setup.py",
                "from setuptools import setup\nsetup(extras_require={'pytest': ['requests==2.0.0']})\n",
            ),
            ("setup.cfg", "[metadata]\nname = pytest\n"),
        ],
    )
    def test_pytest_comments_are_not_dependency_authority(
        self, name: str, content: str
    ) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int"),
            encoding="utf-8",
        )
        self.write(name, content)
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["status"] == "waiver_required"

    def test_requirements_only_python_root_detects_mixed_frameworks(self) -> None:
        self.write(
            "Makefile",
            """\
            .NOTPARALLEL:
            .PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release
            test:
            \t$(MAKE) test-prepare
            \t$(MAKE) test-unit
            \t$(MAKE) test-int
            \t$(MAKE) test-e2e
            test-prepare:
            \t@true
            test-unit:
            \tpython3 -m pytest tests/unit
            test-int:
            \tpython3 -m unittest tests/test_integration.py
            test-e2e:
            \tpython3 -m pytest tests/e2e
            test-deploy:
            \t@echo "not applicable"
            test-release:
            \t@echo "not applicable"
            """,
        )
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["python"]
        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["detected"] == ["pytest", "unittest"]

    def test_manifestless_python_runner_and_source_require_framework_review(
        self,
    ) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace(
                "test-unit:\n\t@true",
                "test-unit:\n\tpython3 -m unittest tests.test_unit",
            )
            .replace(
                "test-int:\n\t@true",
                "test-int:\n\tpython3 -m unittest tests.test_integration",
            )
            .replace(
                "test-e2e:\n\t@true",
                "test-e2e:\n\tpython3 -m unittest tests.test_e2e",
            ),
            encoding="utf-8",
        )
        self.write("tests/test_unit.py", "import unittest\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["detected_languages"] == ["python"]
        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["status"] == "waiver_required"

    def test_python_dependency_and_opaque_wrapper_are_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository.joinpath("Makefile")
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("\t@true\n\ntest-int:", "\t./run-unit\n\ntest-int:")
            .replace("\t@true\n\ntest-e2e:", "\t./run-int\n\ntest-e2e:"),
            encoding="utf-8",
        )
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write("tests/test_legacy.py", "import unittest\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "python")

        assert result["structural_status"] == "unverifiable"
        assert framework["detected"] == ["pytest", "unittest"]
        assert framework["unit_int_parser"] == "generic"

    def test_invalid_root_package_manifest_is_nonconforming(self) -> None:
        for content in ("{", '{"value":1e309}', '{"name":"a","name":"b"}'):
            with case(content=content):
                self.write_make_contract()
                self.write("package.json", content)
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "nonconforming"
                assert "package_json_invalid" in {
                    item["code"] for item in result["findings"]
                }

    def test_invalid_pyproject_cannot_prove_pytest(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int"),
            encoding="utf-8",
        )
        self.write("pyproject.toml", '[project\nname = "pytest-fixture"\n')
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert "pyproject_invalid" in {item["code"] for item in result["findings"]}

    def test_invalid_python_config_cannot_prove_pytest(self) -> None:
        for name, config in (
            ("pytest.ini", "[pytest\naddopts = -ra\n"),
            ("requirements.txt", "pytest==\n"),
            ("setup.cfg", "[tool:pytest\naddopts = -ra\n"),
            ("setup.py", "pytest setup(\n"),
        ):
            with case(name=name):
                self.write_make_contract()
                makefile = self.repository / "Makefile"
                makefile.write_text(
                    makefile.read_text(encoding="utf-8")
                    .replace(
                        "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit"
                    )
                    .replace(
                        "test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int"
                    ),
                    encoding="utf-8",
                )
                if name != "requirements.txt":
                    self.write("requirements.txt", "pytest==9.1.1\n")
                self.write(name, config)
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "nonconforming"
                assert "python_config_invalid" in {
                    item["code"] for item in result["findings"]
                }

    def test_testing_document_profile_must_match_executable_authority(self) -> None:
        self.write_make_contract()
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("typescript-bun")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert "retired_profile_migration_required" in {
            item["code"] for item in result["findings"]
        }

    def test_testing_document_requires_every_contract_section(self) -> None:
        self.write_make_contract()
        self.write("TESTING.md", "Contract: aquarium-test-contract/v2\n")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert "testing_sections_missing" in {
            item["code"] for item in result["findings"]
        }

    def test_testing_document_requires_nonempty_contract_sections(self) -> None:
        self.write_make_contract()
        headings = "\n\n".join(
            f"## {heading}" for heading in inspect_testing.TESTING_HEADINGS
        )
        self.write(
            "TESTING.md",
            f"# Testing\n\n{headings}\n\nContract: aquarium-test-contract/v2\nProfile: make\n",
        )

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert not result["testing_document"]["sections"]["Canonical Commands"]
        assert "testing_sections_missing" in {
            item["code"] for item in result["findings"]
        }

    def test_contract_marker_outside_contract_section_does_not_enroll(self) -> None:
        self.write_make_contract()
        self.enroll("make")
        document = self.repository.joinpath("TESTING.md")
        content = document.read_text(encoding="utf-8")
        content = content.replace(
            "Contract: aquarium-test-contract/v2\nProfile: make",
            "This repository is not enrolled.\nProfile: make",
        ).replace("None.\n", "Rejected contract: aquarium-test-contract/v2\n")
        document.write_text(content, encoding="utf-8")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert not result["testing_document"]["contract_registered"]
        assert "testing_contract_unregistered" in {
            item["code"] for item in result["findings"]
        }

    def test_bun_test_requires_typescript_framework_waiver(self) -> None:
        self.write_bun_package()
        package = json.loads(
            (self.repository / "package.json").read_text(encoding="utf-8")
        )
        package["devDependencies"].pop("vitest")
        package["scripts"]["test:unit"] = "bun test tests/unit"
        package["scripts"]["test:int"] = "bun test tests/integration"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "typescript")

        assert result["structural_status"] == "unverifiable"
        assert framework["detected"] == ["bun-test"]
        assert framework["waiver_required"]

    def test_vitest_dependency_without_vitest_runners_is_not_canonical(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] = "echo unit"
        package["scripts"]["test:int"] = "echo integration"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "typescript")

        assert result["structural_status"] == "unverifiable"
        assert framework["unit_int_parser"] == "generic"
        assert framework["waiver_required"]

    def test_bun_script_command_make_reverse_edge_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += " && command make auxiliary"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]
        assert "bun_make_cycle" in {item["code"] for item in result["findings"]}

    def test_bun_script_command_substitution_is_fail_closed(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:e2e"] = "$(printf make) test-e2e"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:e2e"]

    def test_bun_script_opaque_shell_expansions_are_fail_closed(self) -> None:
        commands = (
            "`printf make` test-e2e",
            '"$MAKE" test-e2e',
            '"$RUNNER" test-e2e',
            "${RUNNER-make} test-e2e",
            "${RUNNER:=make} test-e2e",
            "${RUNNER%foo} test-e2e",
            "${RUNNER#prefix} test-e2e",
            'set -- m a k e; IFS=; "$*" test-e2e',
            'set -- make; "$@" test-e2e',
            'RUNNER=make; "$0" test-e2e',
        )
        for command in commands:
            with case(command=command):
                self.write_bun_package()
                package = json.loads(
                    self.repository.joinpath("package.json").read_text(encoding="utf-8")
                )
                package["scripts"]["test:e2e"] = command
                self.write("package.json", json.dumps(package))
                self.write_bun_adapter()
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "nonconforming"
                assert result["bun"]["make_cycles"] == ["test:e2e"]

    def test_bun_script_env_make_reverse_edge_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += " && env MODE=test make auxiliary"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_absolute_make_reverse_edge_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += " && /usr/bin/make auxiliary"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_wrapped_make_reverse_edge_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += " && time make test-unit"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_quoted_make_reverse_edge_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += " && sh -c 'make test-unit'"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_make_alias_reverse_edge_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += (
            " && MAKE_CMD=make sh -c '$MAKE_CMD test-unit'"
        )
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_quote_joined_make_alias_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += (
            " && MAKE_CMD=m'ak'e sh -c '$MAKE_CMD test-unit'"
        )
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_empty_quote_joined_make_is_rejected(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += ' && ma""ke auxiliary'
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_semicolon_alias_and_backslash_make_are_rejected(self) -> None:
        for command in ("M=make; sh -c '$M test-unit'", r"m\ake test-unit"):
            with case(command=command):
                self.write_bun_package()
                package = json.loads(
                    self.repository.joinpath("package.json").read_text(encoding="utf-8")
                )
                package["scripts"]["test:unit"] += f" && {command}"
                self.write("package.json", json.dumps(package))
                self.write_bun_adapter()
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "nonconforming"
                assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_bun_script_extended_make_assignments_are_rejected(self) -> None:
        for command in (
            "M=make>/dev/null && $M test-unit",
            r"M=make\  && $M test-unit",
            "M=${TOOL:-make} && $M test-unit",
        ):
            with case(command=command):
                self.write_bun_package()
                package = json.loads(
                    self.repository.joinpath("package.json").read_text(encoding="utf-8")
                )
                package["scripts"]["test:unit"] += f" && {command}"
                self.write("package.json", json.dumps(package))
                self.write_bun_adapter()
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "nonconforming"
                assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_vitest_runner_that_swallows_failure_is_not_canonical(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += " || true"
        package["scripts"]["test:int"] += " || true"
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "typescript")

        assert result["structural_status"] == "unverifiable"
        assert framework["unit_int_parser"] == "generic"
        assert framework["waiver_required"]

    def test_python_pipeline_runner_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit | tee unit.log"
        )
        content = content.replace(
            "test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int | tee int.log"
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_unresolved_python_make_variable_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = "PYTHON := echo\n" + makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\t$(PYTHON) -m pytest unit"
        )
        content = content.replace(
            "test-int:\n\t@true", "test-int:\n\t$(PYTHON) -m pytest int"
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    @pytest.mark.parametrize(
        ("assignments", "parser"),
        [
            ("RUNNER := false\nPYTHON := $(RUNNER)\nRUNNER := python3\n", "generic"),
            ("RUNNER := python3\nPYTHON := $(RUNNER)\nRUNNER := false\n", "pytest"),
            ("RUNNER := false\nPYTHON = $(RUNNER)\nRUNNER := python3\n", "pytest"),
            ("RUNNER := python3\nPYTHON = $(RUNNER)\nRUNNER := false\n", "generic"),
            (
                "RUNNER := python3\nPYTHON :=\nPYTHON += $(RUNNER)\nRUNNER := false\n",
                "pytest",
            ),
            (
                "RUNNER := false\nPYTHON =\nPYTHON += $(RUNNER)\nRUNNER := python3\n",
                "pytest",
            ),
            ("PYTHON := $(LATER)\nLATER := python3\n", "generic"),
            (
                (
                    "ifeq ($(MODE),one)\nRUNNER := python3\nelse\nRUNNER := python3\n"
                    "endif\nPYTHON := $(RUNNER)\nRUNNER := false\n"
                ),
                "pytest",
            ),
            (
                (
                    "ifeq ($(MODE),one)\nRUNNER := python3\nelse\nRUNNER := false\n"
                    "endif\nPYTHON := $(RUNNER)\nRUNNER := python3\n"
                ),
                "generic",
            ),
        ],
    )
    def test_python_make_assignment_timing_controls_parser(
        self, assignments: str, parser: str
    ) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = assignments + makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\t$(PYTHON) -m pytest unit"
        ).replace("test-int:\n\t@true", "test-int:\n\t$(PYTHON) -m pytest int")
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert self.framework(result, "python")["unit_int_parser"] == parser
        assert result["structural_status"] == (
            "conforming" if parser == "pytest" else "unverifiable"
        )

    def test_override_python_make_variable_is_resolved(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = "PYTHON := python3\noverride PYTHON := echo\n" + makefile.read_text(
            encoding="utf-8"
        )
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\t$(PYTHON) -m pytest unit"
        ).replace("test-int:\n\t@true", "test-int:\n\t$(PYTHON) -m pytest int")
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_sensitive_python_file_is_not_read_for_framework_detection(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = "PYTHON := python3\n" + makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\t$(PYTHON) -m pytest unit"
        )
        content = content.replace(
            "test-int:\n\t@true", "test-int:\n\t$(PYTHON) -m pytest int"
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write(".env.test.py", "import unittest\ncredential = 'must-not-read'\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert self.framework(result, "python")["detected"] == ["pytest"]

    def test_plural_sensitive_python_file_is_not_read(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = "PYTHON := python3\n" + makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\t$(PYTHON) -m pytest unit"
        ).replace("test-int:\n\t@true", "test-int:\n\t$(PYTHON) -m pytest int")
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write("credentials.py", "import unittest\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "conforming"
        assert self.framework(result, "python")["detected"] == ["pytest"]

    def test_pytest_information_only_command_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest --help")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest --help")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_pytest_funcargs_alias_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace(
                "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest --funcargs"
            )
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest --funcargs")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_inspection_output_redacts_make_recipes_and_bun_commands(self) -> None:
        secret = "AQUARIUM_QA_SYNTHETIC_PROOF"
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += f" --token={secret}"
        package["packageManager"] = secret
        package["engines"] = {"bun": secret}
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace(".PHONY:", f"include config.mk?token={secret}\n\n.PHONY:")
            .replace(
                "test-e2e:\n\tbun run test:e2e",
                f"test-e2e: prerequisite-{secret}\n\tAPI_TOKEN={secret} bun run test:e2e",
            ),
            encoding="utf-8",
        )
        self.enroll("make")

        serialized = json.dumps(inspect_testing.inspect_repository(self.repository))

        assert secret not in serialized
        assert "recipe" not in serialized.replace("recipe_command_count", "")

    def test_symlinked_pytest_configuration_is_rejected(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        external = self.repository.parent / "external-pytest.ini"
        external.write_text("[pytest]\naddopts = --funcargs\n", encoding="utf-8")
        self.repository.joinpath("pytest.ini").symlink_to(external)
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert "root_authority_symlinked" in {
            item["code"] for item in result["findings"]
        }

    def test_pytest_prefixed_module_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest-fake unit")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest.fake int")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_opaque_pytest_shell_expansion_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            "PYTEST_ADDOPTS := $(shell printf --collect-only)\n"
            + makefile.read_text(encoding="utf-8")
        )
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit"
        ).replace(
            "test-int:\n\t@true",
            "test-int:\n\tpython3 -m pytest $$(printf --collect$${EMPTY}-only)",
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_pytest_collection_alias_is_not_canonical(self) -> None:
        for option in ("--co", "--collectonly", "-V"):
            with case(option=option):
                self.write_make_contract()
                makefile = self.repository / "Makefile"
                content = (
                    makefile.read_text(encoding="utf-8")
                    .replace(
                        "test-unit:\n\t@true",
                        f"test-unit:\n\tpython3 -m pytest {option}",
                    )
                    .replace(
                        "test-int:\n\t@true",
                        f"test-int:\n\tpython3 -m pytest {option}",
                    )
                )
                makefile.write_text(content, encoding="utf-8")
                self.write("requirements.txt", "pytest==9.1.1\n")
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "unverifiable"
                assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_pytest_fixtures_command_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest --fixtures"
        ).replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest --fixtures")
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_pytest_addopts_collect_only_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = "export PYTEST_ADDOPTS := --collect-only\n" + makefile.read_text(
            encoding="utf-8"
        ).replace(
            "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest tests"
        ).replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest tests")
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]
        assert parsers["test-unit"] == parsers["test-int"] == "generic"

    def test_pytest_ini_collect_only_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest tests")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest tests")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write("pytest.ini", "[pytest]\naddopts = --collect-only\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]
        assert parsers["test-unit"] == parsers["test-int"] == "generic"

    def test_quoted_pyproject_collect_only_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest tests")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest tests")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write(
            "pyproject.toml",
            '[tool.pytest.ini_options]\naddopts = "--collect-only"\n',
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"

    def test_multiline_pyproject_collect_only_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest tests")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest tests")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.write(
            "pyproject.toml",
            '[tool.pytest.ini_options]\naddopts = [\n  "--collect-only",\n]\n',
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"

    def test_quote_joined_pytest_control_option_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace(
                "test-unit:\n\t@true",
                'test-unit:\n\tpython3 -m pytest --collect"-only"',
            )
            .replace(
                "test-int:\n\t@true", 'test-int:\n\tpython3 -m pytest --collect"-only"'
            )
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"

    def test_quote_joined_static_pytest_controls_are_not_canonical(self) -> None:
        for authority, content in (
            ("Makefile", 'export PYTEST_ADDOPTS := --collect""-only\n'),
            (
                "pyproject.toml",
                '[tool.pytest.ini_options]\naddopts = "--collect\\"\\"-only"\n',
            ),
        ):
            with case(authority=authority):
                self.write_make_contract()
                makefile = self.repository / "Makefile"
                make_content = (
                    makefile.read_text(encoding="utf-8")
                    .replace(
                        "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest tests"
                    )
                    .replace(
                        "test-int:\n\t@true", "test-int:\n\tpython3 -m pytest tests"
                    )
                )
                if authority == "Makefile":
                    make_content = content + make_content
                else:
                    self.write(authority, content)
                makefile.write_text(make_content, encoding="utf-8")
                self.write("requirements.txt", "pytest==9.1.1\n")
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "unverifiable"

    def test_additive_pytest_addopts_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = "PYTEST_ADDOPTS += --collect-only\n" + makefile.read_text(
            encoding="utf-8"
        ).replace(
            "test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest tests"
        ).replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest tests")
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"

    def test_pytest_cache_and_setup_only_commands_are_not_canonical(self) -> None:
        for option in ("--cache-show", "--setup-plan", "--setup-only"):
            with case(option=option):
                self.write_make_contract()
                makefile = self.repository / "Makefile"
                content = (
                    makefile.read_text(encoding="utf-8")
                    .replace(
                        "test-unit:\n\t@true",
                        f"test-unit:\n\tpython3 -m pytest {option}",
                    )
                    .replace(
                        "test-int:\n\t@true", f"test-int:\n\tpython3 -m pytest {option}"
                    )
                )
                makefile.write_text(content, encoding="utf-8")
                self.write("requirements.txt", "pytest==9.1.1\n")
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "unverifiable"

    def test_pytest_control_option_before_shell_operator_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace(
                "test-unit:\n\t@true",
                "test-unit:\n\tpython3 -m pytest --collect-only&& true",
            )
            .replace(
                "test-int:\n\t@true", "test-int:\n\tpython3 -m pytest --collect-only"
            )
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"

    def test_pytest_redirection_is_not_execution_proof(self) -> None:
        for command in (
            "python3 -m pytest tests >/dev/null",
            "python3 -m pytest --collect-only>/dev/null",
        ):
            with case(command=command):
                self.write_make_contract()
                makefile = self.repository / "Makefile"
                content = (
                    makefile.read_text(encoding="utf-8")
                    .replace("test-unit:\n\t@true", f"test-unit:\n\t{command}")
                    .replace("test-int:\n\t@true", f"test-int:\n\t{command}")
                )
                makefile.write_text(content, encoding="utf-8")
                self.write("requirements.txt", "pytest==9.1.1\n")
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "unverifiable"

    def test_pytest_parameter_default_is_not_execution_proof(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        command = "python3 -m pytest ${OPTS:---collect-only} tests"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", f"test-unit:\n\t{command}")
            .replace("test-int:\n\t@true", f"test-int:\n\t{command}")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"

    def test_bun_parameter_default_script_is_fail_closed(self) -> None:
        self.write_bun_package()
        package = json.loads(
            self.repository.joinpath("package.json").read_text(encoding="utf-8")
        )
        package["scripts"]["test:unit"] += (
            " && MAKE_CMD=m${X:-a}ke sh -c '$MAKE_CMD test-unit'"
        )
        self.write("package.json", json.dumps(package))
        self.write_bun_adapter()
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert result["bun"]["make_cycles"] == ["test:unit"]

    def test_continued_collection_only_command_does_not_prove_execution(self) -> None:
        self.write_make_contract(
            {
                "test-unit": "python3 -m pytest \\\n  --collect-only",
                "test-int": "python3 -m pytest tests",
            }
        )
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["status"] == "waiver_required"

    def test_dynamic_make_authorities_are_unverifiable(self) -> None:
        additions = (
            ".RECIPEPREFIX := >\n",
            "test-%: BUN = true\n",
            "$(eval test-unit: ; @true)\n",
            "DYNAMIC := $(eval test-unit: ; @true)\n",
            "ifeq ($(MODE),fast)\ntest-unit: ; @true\nendif\n",
            "define MAKEFLAGS\n-i\nendef\n",
            "MAKE := true\n",
            "export PYTEST_ADDOPTS\n",
            "undefine MAKE\n",
        )
        for addition in additions:
            with case(addition=addition):
                self.write_make_contract()
                makefile = self.repository / "Makefile"
                makefile.write_text(
                    addition + makefile.read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "unverifiable"

    def test_recipe_eval_cannot_prove_fail_fast(self) -> None:
        self.write_make_contract(
            {"test-prepare": "$(eval SHELL := /usr/bin/true)\nfalse"}
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert result["make"]["aggregate_mode"] == "unverifiable"

    def test_symlinked_legacy_lock_authority_is_rejected(self) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        self.write("bun.lock", "lockfileVersion = 1\n")
        external = self.repository.parent / "external-pnpm-lock.yaml"
        external.write_text("lockfileVersion: 9\n", encoding="utf-8")
        self.repository.joinpath("pnpm-lock.yaml").symlink_to(external)
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert "root_authority_symlinked" in {
            item["code"] for item in result["findings"]
        }

    def test_ansi_quoted_pytest_option_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace(
                "test-unit:\n\t@true",
                "test-unit:\n\tpython3 -m pytest $'--collect\\x2donly'",
            )
            .replace(
                "test-int:\n\t@true",
                'test-int:\n\tpython3 -m pytest $"--collect-only"',
            )
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_unresolved_pytest_addopts_expansion_is_not_canonical(self) -> None:
        for value in ("--collect$()-only", "--collect$(UNDEFINED)-only"):
            with case(value=value):
                self.write_make_contract()
                makefile = self.repository / "Makefile"
                makefile.write_text(
                    f"export PYTEST_ADDOPTS := {value}\n"
                    + makefile.read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
                self.write("requirements.txt", "pytest==9.1.1\n")
                self.enroll("make")

                result = inspect_testing.inspect_repository(self.repository)

                assert result["structural_status"] == "unverifiable"

    def test_symlinked_requirements_authority_is_reported(self) -> None:
        self.write_make_contract()
        external = self.repository.parent / "requirements.txt"
        external.write_text("pytest==9.1.1\n", encoding="utf-8")
        self.repository.joinpath("requirements.txt").symlink_to(external)
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert "root_authority_symlinked" in {
            item["code"] for item in result["findings"]
        }

    def test_background_pytest_command_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = (
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tpython3 -m pytest unit &")
            .replace("test-int:\n\t@true", "test-int:\n\tpython3 -m pytest int &")
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "python")["unit_int_parser"] == "generic"

    def test_make_runner_with_error_ignore_prefix_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository.joinpath("Makefile")
        content = makefile.read_text(encoding="utf-8")
        content = content.replace("test-unit:\n\t@true", "test-unit:\n\t-pytest unit")
        content = content.replace(
            "test-int:\n\t@true", "test-int:\n\t-pytest integration"
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("requirements.txt", "pytest==9.1.1\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "python")

        assert result["structural_status"] == "unverifiable"
        assert framework["unit_int_parser"] == "generic"

    def test_rust_without_cargo_test_runner_is_not_canonical(self) -> None:
        self.write_make_contract()
        self.write("Cargo.toml", '[package]\nname = "fixture"\nversion = "0.1.0"\n')
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "rust")

        assert result["structural_status"] == "unverifiable"
        assert framework["unit_int_parser"] == "generic"
        assert framework["waiver_required"]

    @pytest.mark.parametrize("separator", ["\n\t", " && "])
    def test_rust_with_cargo_test_runners_is_canonical(self, separator: str) -> None:
        self.write_make_contract()
        makefile = self.repository.joinpath("Makefile")
        content = makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true",
            "test-unit:\n\tcargo test --lib" + separator + "cargo test --bins",
        )
        content = content.replace(
            "test-int:\n\t@true", "test-int:\n\tcargo test --test integration"
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("Cargo.toml", '[package]\nname = "fixture"\nversion = "0.1.0"\n')
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "rust")

        assert result["structural_status"] == "conforming"
        assert framework["unit_int_parser"] == "cargo-test"
        assert not framework["waiver_required"]

    def test_cargo_no_run_is_not_canonical(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            .replace("test-unit:\n\t@true", "test-unit:\n\tcargo test --no-run")
            .replace("test-int:\n\t@true", "test-int:\n\tcargo test --no-run"),
            encoding="utf-8",
        )
        self.write("Cargo.toml", '[package]\nname = "fixture"\nversion = "0.1.0"\n')
        self.write("Cargo.lock", "# fixture\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"

    def test_rust_runner_variable_must_resolve_to_cargo(self) -> None:
        self.write_make_contract()
        makefile = self.repository / "Makefile"
        content = "CARGO := echo\n" + makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\t$(CARGO) test --lib"
        ).replace("test-int:\n\t@true", "test-int:\n\t$(CARGO) test --test integration")
        makefile.write_text(content, encoding="utf-8")
        self.write("Cargo.toml", '[package]\nname = "fixture"\nversion = "0.1.0"\n')
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert self.framework(result, "rust")["unit_int_parser"] == "generic"

    def test_bun_adapter_variable_must_resolve_to_bun(self) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        makefile = self.repository / "Makefile"
        makefile.write_text(
            "BUN := echo\n"
            + makefile.read_text(encoding="utf-8").replace("bun run", "$(BUN) run"),
            encoding="utf-8",
        )
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] != "conforming"
        assert self.framework(result, "typescript")["status"] == "waiver_required"

    def test_legacy_bun_lock_requires_waiver_even_with_bun_lock(self) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        self.write("bun.lockb", "legacy")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "unverifiable"
        assert "bun_legacy_lock_waiver_required" in {
            item["code"] for item in result["findings"]
        }

    def test_dart_and_flutter_experimental_gaori_parsers_are_explicit(self) -> None:
        self.write_make_contract()
        makefile = self.repository.joinpath("Makefile")
        content = makefile.read_text(encoding="utf-8")
        content = content.replace(
            "test-unit:\n\t@true", "test-unit:\n\tdart test test/unit"
        )
        content = content.replace(
            "test-int:\n\t@true", "test-int:\n\tdart test test/integration"
        )
        makefile.write_text(content, encoding="utf-8")
        self.write("pubspec.yaml", "dev_dependencies:\n  test: ^1.25.0\n")
        self.enroll("make")

        dart_result = inspect_testing.inspect_repository(self.repository)
        dart = self.framework(dart_result, "dart")

        assert dart["status"] == "canonical"
        assert dart["unit_int_parser"] == "dart-test"
        assert dart["parser_support"] == "experimental"

        self.write(
            "pubspec.yaml",
            """\
            dependencies:
              flutter:
                sdk: flutter
            dev_dependencies:
              flutter_test:
                sdk: flutter
              patrol: ^4.0.0
            """,
        )
        content = makefile.read_text(encoding="utf-8").replace(
            "dart test", "flutter test"
        )
        makefile.write_text(content, encoding="utf-8")

        flutter_result = inspect_testing.inspect_repository(self.repository)
        flutter = self.framework(flutter_result, "flutter")

        assert flutter["status"] == "canonical"
        assert flutter["unit_int_parser"] == "flutter-test"
        assert flutter["e2e_parser"] == "generic"
        assert flutter["e2e_parser_support"] == "supported"

        content = makefile.read_text(encoding="utf-8").replace(
            "test-e2e:\n\t@true", "test-e2e:\n\tpatrol test"
        )
        makefile.write_text(content, encoding="utf-8")
        patrol_result = inspect_testing.inspect_repository(self.repository)
        flutter = self.framework(patrol_result, "flutter")
        assert flutter["e2e_parser"] == "patrol"
        assert flutter["e2e_parser_support"] == "experimental"
        assert (
            patrol_result["frameworks"]["gaori"]["parser_availability"]
            == "not_evaluated"
        )

    def test_dart_dependency_without_runner_is_not_canonical(self) -> None:
        self.write_make_contract()
        self.write("pubspec.yaml", "dev_dependencies:\n  test: ^1.25.0\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        framework = self.framework(result, "dart")

        assert result["structural_status"] == "unverifiable"
        assert framework["status"] == "waiver_required"
        assert framework["unit_int_parser"] == "generic"

    @pytest.mark.parametrize("runner", ["dart", "patrol"])
    @pytest.mark.parametrize(
        "suffix", [" --help", " && other-test", " || true", " &", "\n\tother-test"]
    )
    def test_experimental_parser_requires_unmixed_test_output(
        self, runner: str, suffix: str
    ) -> None:
        self.write_make_contract()
        if runner == "dart":
            self.write("pubspec.yaml", "dev_dependencies:\n  test: ^1.25.0\n")
            stages = ("test-unit", "test-int")
        else:
            self.write(
                "pubspec.yaml",
                "dependencies:\n  flutter:\n    sdk: flutter\n"
                "dev_dependencies:\n  flutter_test:\n    sdk: flutter\n  patrol: ^4.0.0\n",
            )
            stages = ("test-e2e",)
        makefile = self.repository / "Makefile"
        content = makefile.read_text(encoding="utf-8")
        for stage in stages:
            content = content.replace(
                f"{stage}:\n\t@true", f"{stage}:\n\t{runner} test{suffix}"
            )
        makefile.write_text(content, encoding="utf-8")
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        entry = self.framework(result, "dart" if runner == "dart" else "flutter")
        field = "unit_int_parser" if runner == "dart" else "e2e_parser"
        assert entry[field] == "generic"

    def test_runner_formatting_preserves_execution_and_parser(self) -> None:
        self.write("pubspec.yaml", "dev_dependencies:\n  test: ^1.25.0\n")
        self.write_make_contract(
            {
                "test-unit": "@'dart'  test \\\n  'tests/unit' # unit suite",
                "test-int": 'dart\t"test" tests/integration',
            }
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["structural_status"] == "conforming"
        assert self.framework(result, "dart")["unit_int_parser"] == "dart-test"

    def test_package_script_with_another_command_has_mixed_output(self) -> None:
        self.write("pubspec.yaml", "dev_dependencies:\n  test: ^1.25.0\n")
        self.write(
            "package.json",
            json.dumps(
                {
                    "scripts": {
                        "test:unit": "dart test\nother-test",
                        "test:int": "dart test",
                    }
                }
            ),
        )
        result = inspect_testing.inspect_repository(self.repository)
        assert self.framework(result, "dart")["unit_int_parser"] == "generic"

    @pytest.mark.parametrize("runner", ["dart", "patrol"])
    @pytest.mark.parametrize(
        "indirect_output", ["prerequisite", "conditional", "include", "unrelated"]
    )
    def test_parser_requires_complete_make_stage_output(
        self, runner: str, indirect_output: str
    ) -> None:
        self.write_make_contract()
        if runner == "dart":
            self.write("pubspec.yaml", "dev_dependencies:\n  test: ^1.25.0\n")
            stages = ("test-unit", "test-int")
        else:
            self.write(
                "pubspec.yaml",
                "dependencies:\n  flutter:\n    sdk: flutter\n"
                "dev_dependencies:\n  flutter_test:\n    sdk: flutter\n  patrol: ^4.0.0\n",
            )
            stages = ("test-e2e",)
        makefile = self.repository / "Makefile"
        content = makefile.read_text(encoding="utf-8")
        if runner == "patrol":
            for stage in ("test-unit", "test-int"):
                content = content.replace(
                    f"{stage}:\n\t@true", f"{stage}:\n\tflutter test"
                )
        for stage in stages:
            content = content.replace(
                f"{stage}:\n\t@true", f"{stage}:\n\t{runner} test"
            )
        stage = stages[0]
        if indirect_output == "prerequisite":
            content = content.replace(f"{stage}:\n", f"{stage}: other-output\n")
        elif indirect_output == "conditional":
            content = content.replace(
                f"{stage}:\n\t{runner} test",
                f"{stage}:\n\t{runner} test\nifeq (1,1)\n\t@echo extra\nendif",
            )
        elif indirect_output == "include":
            content += "\ninclude extra.mk\n"
            self.write("extra.mk", f"{stage}: other-output\n")
        else:
            content += "\nunrelated: other-output\n"
        content += "\n.PHONY: other-output\nother-output:\n\t@echo extra\n"
        makefile.write_text(content, encoding="utf-8")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        entry = self.framework(result, "dart" if runner == "dart" else "flutter")
        field = "unit_int_parser" if runner == "dart" else "e2e_parser"
        expected = "dart-test" if runner == "dart" else "patrol"
        assert entry[field] == (
            expected if indirect_output == "unrelated" else "generic"
        )
        if indirect_output != "unrelated":
            assert (
                result["frameworks"]["gaori"]["stage_parser_defaults"][stage]
                == "generic"
            )
        if indirect_output in {"prerequisite", "unrelated"}:
            assert result["structural_status"] == "conforming"

    def test_python_stage_parser_does_not_override_unproven_make_output(self) -> None:
        self.write_make_contract()
        self.write("pyproject.toml", "[tool.pytest.ini_options]\n")
        self.write("requirements.txt", "pytest==9.1.1\n")
        makefile = self.repository / "Makefile"
        content = makefile.read_text(encoding="utf-8")
        for stage in ("test-unit", "test-int"):
            content = content.replace(
                f"{stage}:\n\t@true", f"{stage}:\n\tpython3 -m pytest tests"
            )
        content = content.replace("test-unit:\n", "test-unit: other-output\n")
        content += "\n.PHONY: other-output\nother-output:\n\t@echo extra\n"
        makefile.write_text(content, encoding="utf-8")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        parsers = result["frameworks"]["gaori"]["stage_parser_defaults"]
        assert self.framework(result, "python")["unit_int_parser"] == "generic"
        assert parsers["test-unit"] == "generic"
        assert parsers["test-int"] == "pytest"

    def test_included_targets_are_unverifiable_not_assumed_missing(self) -> None:
        self.write("Makefile", "include tests.mk\n")
        self.enroll("make")

        result = inspect_testing.inspect_repository(self.repository)
        target_finding = next(
            item
            for item in result["findings"]
            if item["code"] == "make_targets_missing"
        )

        assert result["structural_status"] == "nonconforming"
        assert target_finding["severity"] == "unverifiable"

    def test_missing_testing_document_does_not_enroll_repository(self) -> None:
        self.write_make_contract()

        result = inspect_testing.inspect_repository(self.repository)

        assert result["structural_status"] == "nonconforming"
        assert not result["testing_document"]["contract_registered"]
        assert "testing_document_missing" in {
            item["code"] for item in result["findings"]
        }

    def test_cli_returns_structured_error_for_missing_repository(self) -> None:
        missing = self.repository.resolve() / "missing"

        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--repository", str(missing)],
            check=False,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)

        assert completed.returncode == 2
        assert payload["schema_version"] == "aquarium-test-setup-inspection-error.v1"
        assert payload["error"]["code"] == "repository_not_found"

    def test_cli_does_not_reflect_unknown_argument_values(self) -> None:
        secret = "QA20_SYNTHETIC_SECRET"

        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--repository", ".", f"--api-token={secret}"],
            check=False,
            capture_output=True,
            text=True,
        )

        assert completed.returncode == 2
        assert secret not in completed.stdout

    def test_typescript_make_owner_does_not_require_bun_aggregate(self) -> None:
        self.write_bun_package()
        package = json.loads((self.repository / "package.json").read_text())
        del package["scripts"]["test"]
        self.write("package.json", json.dumps(package))
        self.write_make_contract(
            {"test-unit": "bun run test:unit", "test-int": "bun run test:int"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["selected_profile"] == "make"
        assert not {"bun_scripts_missing", "bun_aggregate_invalid"}.intersection(
            row["code"] for row in result["findings"]
        )
        assert result["make"]["aggregate_mode"] == "recursive_recipe"
        assert result["structural_status"] == "conforming"

    def test_declared_typescript_adapter_profile_is_preserved(self) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        self.enroll("typescript-bun")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["structural_status"] == "nonconforming"
        assert "retired_profile_migration_required" in {
            row["code"] for row in result["findings"]
        }

    def test_nested_manifest_candidates_require_semantic_role_inspection(self) -> None:
        self.write("apps/api/go.mod", "module example.com/api\n")
        self.write("tools/product/Cargo.toml", '[package]\nname="product"\n')
        self.write("scripts/product/pyproject.toml", '[project]\nname="product"\n')
        for name in ("tests", "docs", "vendor", "generated"):
            self.write(f"{name}/fixture/go.mod", "module example.com/fixture\n")
        result = inspect_testing.product_workspaces(self.repository)
        assert [row["path"] for row in result["modules"]] == [
            "apps/api",
            "scripts/product",
            "tools/product",
        ]
        assert not result["discovery_complete"]
        assert all(
            row["handlers"] == "requires-source-inspection" for row in result["modules"]
        )

    @pytest.mark.parametrize("tool", ['"value"', "[]"])
    def test_unexpected_pyproject_tool_shape_is_unverified(self, tool) -> None:
        self.write("apps/product/pyproject.toml", f"tool={tool}\n")
        result = inspect_testing.product_workspaces(self.repository)
        assert result["unverified_paths"] == ["apps/product"]
        assert result["modules"] == []

    @pytest.mark.parametrize(
        "failure", [None, "test-prepare", "test-unit", "test-int", "test-e2e"]
    )
    def test_recursive_make_is_serial_exactly_once_and_failfast_under_j(
        self, failure
    ) -> None:
        stages = list(inspect_testing.MAKE_STAGES)
        self.write_make_contract(
            {
                stage: f"@printf '%s\\n' {stage} >> events\n"
                + ("@false" if stage == failure else "@true")
                for stage in stages
            }
        )
        completed = subprocess.run(
            ["make", "-j8", "test"],
            cwd=self.repository,
            capture_output=True,
            text=True,
            check=False,
        )
        expected = stages if failure is None else stages[: stages.index(failure) + 1]
        assert (self.repository / "events").read_text().splitlines() == expected
        assert (completed.returncode == 0) == (failure is None)

    def test_workspace_role_gap_preserves_known_root_output_mapping(self) -> None:
        self.write_make_contract({"test-unit": "cargo test", "test-int": "cargo test"})
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.write("apps/api/go.mod", "module example.com/api\n")
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["frameworks"]["gaori"]["stage_parser_defaults"] == {
            "test": "generic",
            "test-prepare": "generic",
            "test-unit": "cargo-test",
            "test-int": "cargo-test",
            "test-e2e": "inspect_e2e_runner",
        }
        assert "workspace_handlers_unverified" in {
            row["code"] for row in result["findings"]
        }

    def test_nested_helper_candidate_cannot_displace_enrolled_root_adapter(
        self,
    ) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        self.write("tools/helper/Cargo.toml", '[package]\nname="helper"\n')
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["selected_profile"] == "make"
        assert result["structural_status"] != "conforming"
        assert "workspace_handlers_unverified" in {
            row["code"] for row in result["findings"]
        }

    @pytest.mark.parametrize(
        "kind",
        [
            "prerequisite",
            "nested-prerequisite",
            "make-aggregate",
            "make-stage",
            "bun-aggregate",
            "bun-stage",
            "bun-repeat",
        ],
    )
    def test_common_stage_reentry_is_rejected_without_executing_project(
        self, kind
    ) -> None:
        self.write_bun_package()
        self.write_make_contract(
            {"test-unit": "bun run test:unit", "test-int": "bun run test:int"}
        )
        path = self.repository / "Makefile"
        content = path.read_text()
        if kind == "prerequisite":
            content = content.replace("test-int:", "test-int: test-unit")
        elif kind == "nested-prerequisite":
            content = (
                content.replace("test-int:", "test-int: helper")
                + "\nhelper: test-unit\n"
            )
        else:
            command = {
                "make-aggregate": "$(MAKE) test",
                "make-stage": "$(MAKE) test-int",
                "bun-aggregate": "bun run test",
                "bun-stage": "bun run test:int",
                "bun-repeat": "bun run test:unit",
            }[kind]
            content = content.replace(
                "test-unit:\n\tbun run test:unit",
                "test-unit:\n\tbun run test:unit && " + command,
            )
        path.write_text(content)
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["structural_status"] == "nonconforming"
        assert "make_stage_reentry" in {row["code"] for row in result["findings"]}

    @pytest.mark.parametrize(
        "command", ["bun run test", "bun run test:int", "bun run helper"]
    )
    def test_bun_stage_cycles_are_rejected_in_make_owned_mode(self, command) -> None:
        self.write_bun_package()
        package = json.loads((self.repository / "package.json").read_text())
        package["scripts"]["test:unit"] = command
        package["scripts"]["helper"] = "bun run test:unit"
        self.write("package.json", json.dumps(package))
        self.write_make_contract(
            {"test-unit": "bun run test:unit", "test-int": "bun run test:int"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert "bun_stage_reentry" in {row["code"] for row in result["findings"]}
        assert result["structural_status"] == "nonconforming"

    @pytest.mark.parametrize("command", ["@true", "./scripts/run-tests.sh"])
    def test_unreachable_vitest_scripts_do_not_prove_make_owned_stage(
        self, command
    ) -> None:
        self.write_bun_package()
        self.write_make_contract({"test-unit": command, "test-int": "bun run test:int"})
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert self.framework(result, "typescript")["status"] == "waiver_required"
        assert result["structural_status"] != "conforming"
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"]
            == "generic"
        )

    @pytest.mark.parametrize(
        "declared",
        ["typescript-bun"],
    )
    def test_declared_profile_must_match_aggregate_mode(self, declared) -> None:
        self.write_bun_package()
        self.write_make_contract(
            {"test-unit": "bun run test:unit", "test-int": "bun run test:int"}
        )
        self.enroll(declared)
        result = inspect_testing.inspect_repository(self.repository)
        assert "retired_profile_migration_required" in {
            row["code"] for row in result["findings"]
        }
        assert result["structural_status"] == "nonconforming"

    def test_unenrolled_correct_bun_adapter_proposes_existing_ownership(self) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        result = inspect_testing.inspect_repository(self.repository)
        assert result["selected_profile"] == "make"
        assert result["make"]["aggregate_mode"] == "recursive_recipe"
        assert "testing_document_missing" in {row["code"] for row in result["findings"]}
        assert not result["testing_document"]["contract_registered"]

    @pytest.mark.parametrize("manifest", ["go.mod", "Cargo.toml", "pubspec.yaml"])
    @pytest.mark.parametrize("runner", ["unittest discover", "nose2"])
    def test_non_python_product_retains_python_harness_waiver_detection(
        self, manifest, runner
    ) -> None:
        self.write(manifest, "fixture\n")
        self.write("tests/e2e/test_cli.py", "import unittest\n")
        self.write_make_contract({"test-e2e": f"python3 -m {runner} tests/e2e"})
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert "python" not in result["detected_languages"]
        assert self.framework(result, "python")["status"] == "waiver_required"
        assert "framework_waiver_required" in {
            row["code"] for row in result["findings"]
        }

    def test_product_python_discovery_uses_repository_relative_exclusions(self) -> None:
        self.repository = self.repository / "build" / "product"
        self.repository.mkdir(parents=True)
        self.write("src/service.py", "def run(): return True\n")
        assert inspect_testing.detect_languages(self.repository, None) == ["python"]

    @pytest.mark.parametrize(
        "source,language",
        [("main.c", "c"), ("main.rb", "ruby"), ("main.js", "javascript")],
    )
    def test_unsupported_product_candidates_remain_unverified(
        self, source, language
    ) -> None:
        self.write(source, "fixture\n")
        self.write_make_contract()
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert language in result["product_workspaces"]["unsupported_languages"]
        assert "product_discovery_unverified" in {
            row["code"] for row in result["findings"]
        }
        assert result["structural_status"] == "unverifiable"

    def test_no_supported_product_language_cannot_conform(self) -> None:
        self.write_make_contract()
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["detected_languages"] == []
        assert result["structural_status"] == "unverifiable"
        assert "product_discovery_unverified" in {
            row["code"] for row in result["findings"]
        }

    def test_symlinked_workspace_is_recorded_without_reading_target(
        self, monkeypatch
    ) -> None:
        outside = self.repository.parent / "outside"
        outside.mkdir()
        target = outside / "pyproject.toml"
        target.write_text('[project]\nname="private"\n')
        (self.repository / "linked").symlink_to(outside, target_is_directory=True)
        original = Path.read_text

        def guarded(path, *args, **kwargs):
            assert path.resolve() != target
            return original(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", guarded)
        result = inspect_testing.product_workspaces(self.repository)
        assert result["modules"] == []
        assert result["unverified_paths"] == ["linked"]

    def test_nested_typescript_and_dart_candidates_do_not_require_root_bun(
        self,
    ) -> None:
        self.write("go.mod", "module example.com/product\n")
        self.write("package.json", '{"devDependencies":{"husky":"1.0.0"}}')
        self.write("web/tsconfig.json", "{}")
        self.write("mobile/pubspec.yaml", "name: product\n")
        self.write_make_contract()
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["product_workspaces"]["modules"] == [
            {
                "path": "mobile",
                "languages": ["dart"],
                "handlers": "requires-source-inspection",
            },
            {
                "path": "web",
                "languages": ["typescript"],
                "handlers": "requires-source-inspection",
            },
        ]
        assert not {
            "bun_version_unpinned",
            "bun_lock_missing",
            "package_json_missing",
        }.intersection(row["code"] for row in result["findings"])

    def test_root_typescript_without_package_reports_missing_manifest(self) -> None:
        self.write("tsconfig.json", "{}")
        self.write_make_contract()
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert "package_json_missing" in {row["code"] for row in result["findings"]}

    def test_make_owned_typescript_preserves_reverse_make_call_rejection(self) -> None:
        self.write_bun_package()
        package = json.loads((self.repository / "package.json").read_text())
        package["scripts"]["test:unit"] = "make test-unit"
        self.write("package.json", json.dumps(package))
        self.write_make_contract(
            {"test-unit": "bun run test:unit", "test-int": "bun run test:int"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert "bun_make_cycle" in {row["code"] for row in result["findings"]}
        assert result["structural_status"] == "nonconforming"

    @pytest.mark.parametrize("duplicate", ["definition", "aggregate-call"])
    def test_duplicate_stage_definition_or_aggregate_call_does_not_conform(
        self, duplicate
    ) -> None:
        self.write_make_contract()
        path = self.repository / "Makefile"
        content = path.read_text()
        if duplicate == "definition":
            content += "\ntest-unit:\n\t@true\n"
            code = "make_targets_ambiguous"
        else:
            content = content.replace(
                "$(MAKE) test-unit", "$(MAKE) test-unit\n\t$(MAKE) test-unit"
            )
            code = "make_aggregate_order_unverifiable"
        path.write_text(content)
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert code in {row["code"] for row in result["findings"]}
        assert result["structural_status"] != "conforming"

    @pytest.mark.parametrize("prefix", ["bun run --no-install", "bun --no-install run"])
    def test_native_bun_no_install_policy_preserves_handler_reachability(
        self, prefix
    ) -> None:
        self.write_bun_package()
        self.write_make_contract(
            {"test-unit": f"{prefix} test:unit", "test-int": f"{prefix} test:int"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["structural_status"] == "conforming"
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"]
            == "vitest"
        )

    def test_native_bun_no_install_flag_does_not_hide_aggregate_reentry(self) -> None:
        self.write_bun_package()
        self.write_make_contract(
            {"test-unit": "bun run --no-install test", "test-int": "bun run test:int"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert "make_stage_reentry" in {row["code"] for row in result["findings"]}

    def test_non_python_integration_legacy_harness_keeps_its_layer_scope(self) -> None:
        self.write_ginkgo_make_contract()
        self.write_ginkgo_evidence()
        path = self.repository / "Makefile"
        path.write_text(
            path.read_text().replace(
                "test-int:\n\tginkgo -race ./...",
                "test-int:\n\tginkgo -race ./... && python3 -m unittest tests.legacy",
            )
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["detected_languages"] == ["go"]
        assert self.framework(result, "go")["status"] == "canonical"
        assert self.framework(result, "python")["legacy_stages"] == ["test-int"]
        assert self.framework(result, "python")["status"] == "waiver_required"
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-int"]
            == "generic"
        )

    def test_non_typescript_product_checks_reachable_bun_edges_without_root_pins(
        self,
    ) -> None:
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.write(
            "package.json",
            json.dumps(
                {"scripts": {"test:unit": "bun run test", "test": "bun run test:unit"}}
            ),
        )
        self.write_make_contract(
            {"test-unit": "cargo test && bun run test:unit", "test-int": "cargo test"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        codes = {row["code"] for row in result["findings"]}
        assert "bun_stage_reentry" in codes
        assert not {"bun_version_unpinned", "bun_lock_missing"}.intersection(codes)
        assert result["structural_status"] == "nonconforming"

    def test_python_e2e_harness_output_does_not_change_go_unit_output_family(
        self,
    ) -> None:
        self.write_ginkgo_make_contract()
        self.write_ginkgo_evidence()
        self.write("requirements-dev.txt", "pytest>=8.0\n")
        path = self.repository / "Makefile"
        path.write_text(
            path.read_text().replace(
                "test-e2e:\n\t@true", "test-e2e:\n\tpython3 -m pytest tests/e2e"
            )
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["structural_status"] == "conforming"
        assert self.framework(result, "python")["stages"] == ["test-e2e"]
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"]
            == "ginkgo"
        )
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-e2e"]
            == "pytest"
        )

    def test_nested_make_delegation_needs_source_review_without_claiming_root_recursion(
        self,
    ) -> None:
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.write_make_contract(
            {
                "test-unit": "cargo test && $(MAKE) -C member test-unit",
                "test-int": "cargo test",
            }
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        codes = {row["code"] for row in result["findings"]}
        assert "make_stage_directory_unverifiable" in codes
        assert "make_stage_reentry" not in codes
        assert result["structural_status"] == "unverifiable"

    @pytest.mark.parametrize(
        "command",
        [
            "cd member && $(MAKE) test-unit",
            "cd -- member && $(MAKE) test-unit",
            "$(MAKE) -Cmember test-unit",
            "$(MAKE) --directory=member test-unit",
            "$(MAKE) --directory member test-unit",
            "cd member && bun run test",
        ],
    )
    def test_nested_stage_directory_context_stays_unverified(self, command) -> None:
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.write_make_contract({"test-unit": command, "test-int": "cargo test"})
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        codes = {row["code"] for row in result["findings"]}
        assert "make_stage_directory_unverifiable" in codes
        assert "make_stage_reentry" not in codes
        assert result["structural_status"] == "unverifiable"

    @pytest.mark.parametrize(
        "command",
        [
            "cd member\n$(MAKE) test-unit",
            "$(MAKE) -C member test-unit && $(MAKE) test-unit",
            "$(MAKE) -Cmember test-unit\n$(MAKE) test-unit",
            "cd . && $(MAKE) test-unit",
            "$(MAKE) -C member test-unit && bun run test:unit && bun run test:unit",
        ],
    )
    def test_nested_directory_elsewhere_cannot_hide_root_reentry(self, command) -> None:
        self.write_bun_package()
        self.write_make_contract({"test-unit": command, "test-int": "bun run test:int"})
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert "make_stage_reentry" in {row["code"] for row in result["findings"]}
        assert result["structural_status"] == "nonconforming"

    @pytest.mark.parametrize(
        "name",
        [
            "eslint.config.js",
            ".eslintrc.js",
            "prettier.config.js",
            ".prettierrc.js",
            "vite.config.js",
            "vitest.config.js",
            "rollup.config.js",
            "webpack.config.js",
            "postcss.config.js",
            "tailwind.config.js",
        ],
    )
    def test_typescript_javascript_tool_config_is_not_a_product(self, name) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        self.write(name, "export default {};\n")
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["product_workspaces"]["unsupported_languages"] == []
        assert result["structural_status"] == "conforming"

    @pytest.mark.parametrize(
        "path",
        [
            "main.js",
            "apps/service/main.js",
            "tools/main.js",
            "scripts/main.js",
            "custom.config.js",
        ],
    )
    def test_tool_config_does_not_hide_real_or_unknown_javascript_products(
        self, path
    ) -> None:
        self.write_bun_package()
        self.write_bun_adapter()
        self.write("eslint.config.js", "export default {};\n")
        self.write(path, "export function run() {}\n")
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert "javascript" in result["product_workspaces"]["unsupported_languages"]
        assert "product_discovery_unverified" in {
            row["code"] for row in result["findings"]
        }
        assert result["structural_status"] == "unverifiable"

    def test_javascript_tool_config_symlink_keeps_unverified_ownership(self) -> None:
        outside = self.repository.parent / "outside.js"
        outside.write_text("Private external configuration.\n")
        (self.repository / "eslint.config.js").symlink_to(outside)
        result = inspect_testing.product_workspaces(self.repository)
        assert result["unverified_paths"] == ["eslint.config.js"]

    @pytest.mark.parametrize(
        "authority",
        [
            "missing",
            "declared",
            "setup-cfg",
            "setup-py",
            "symlink",
            "malformed",
            "sensitive",
        ],
    )
    def test_non_python_pytest_harness_requires_safe_declaration(
        self, authority
    ) -> None:
        self.write("Cargo.toml", '[package]\nname="product"\n')
        self.write_make_contract(
            {
                "test-unit": "cargo test",
                "test-int": "cargo test",
                "test-e2e": "python3 -m pytest tests/e2e",
            }
        )
        if authority == "declared":
            self.write("requirements-dev.txt", "pytest>=8.0\n")
        elif authority == "setup-cfg":
            self.write("setup.cfg", "[options]\ninstall_requires=\n    pytest>=8.0\n")
        elif authority == "setup-py":
            self.write("setup.py", 'setup(tests_require=["pytest>=8.0"])\n')
        elif authority == "symlink":
            outside = self.repository.parent / "outside.txt"
            outside.write_text("pytest>=8.0\n")
            (self.repository / "requirements-dev.txt").symlink_to(outside)
        elif authority == "malformed":
            self.write("pyproject.toml", "[tool.pytest.ini_options\n")
        elif authority == "sensitive":
            self.write("requirements-secret.txt", "pytest>=8.0\n")
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert result["detected_languages"] == ["rust"]
        assert self.framework(result, "python")["status"] == (
            "canonical"
            if authority in {"declared", "setup-cfg", "setup-py"}
            else "waiver_required"
        )
        assert (
            "framework_waiver_required" in {row["code"] for row in result["findings"]}
        ) is (authority not in {"declared", "setup-cfg", "setup-py"})

    @pytest.mark.parametrize(
        "path,content",
        [
            ("pyproject.toml", '[project]\nname="python-product"\n'),
            ("setup.cfg", "[metadata]\nname=python-product\n"),
            ("setup.py", 'setup(name="python-product")\n'),
            ("service.py", "def run(): return True\n"),
        ],
    )
    def test_python_product_metadata_or_source_survives_harness_role_detection(
        self, path, content
    ) -> None:
        self.write("Cargo.toml", '[package]\nname="rust-product"\n')
        self.write("requirements-dev.txt", "pytest>=8.0\n")
        self.write(path, content)
        assert inspect_testing.detect_languages(self.repository, None) == [
            "python",
            "rust",
        ]

    @pytest.mark.parametrize("logging", ["echo starting", "printf '%s\\n' starting"])
    @pytest.mark.parametrize("location", ["make", "bun"])
    def test_vitest_framework_classification_with_literal_logging(
        self, logging, location
    ) -> None:
        self.write_bun_package()
        unit = "bun run test:unit"
        if location == "make":
            unit = "@" + logging + "\n" + unit
        else:
            package = json.loads((self.repository / "package.json").read_text())
            package["scripts"]["test:unit"] = (
                logging + " && " + package["scripts"]["test:unit"]
            )
            self.write("package.json", json.dumps(package))
        self.write_make_contract({"test-unit": unit, "test-int": "bun run test:int"})
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert self.framework(result, "typescript")["status"] == "canonical"
        assert result["structural_status"] == "conforming"
        assert "framework_waiver_required" not in {
            row["code"] for row in result["findings"]
        }
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"]
            == "generic"
        )
        assert (
            result["frameworks"]["gaori"]["stage_parser_defaults"]["test-int"]
            == "vitest"
        )

    @pytest.mark.parametrize(
        "extra",
        [
            "./scripts/run-other-tests.sh",
            "true",
            "echo $(RUN_TESTS)",
            "printf '%s\\n' \"$MESSAGE\"",
        ],
    )
    def test_vitest_framework_does_not_ignore_unknown_noop_or_dynamic_commands(
        self, extra
    ) -> None:
        self.write_bun_package()
        self.write_make_contract(
            {"test-unit": extra + "\nbun run test:unit", "test-int": "bun run test:int"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert self.framework(result, "typescript")["status"] == "waiver_required"
        assert result["structural_status"] != "conforming"

    def test_literal_logging_without_a_reached_test_handler_cannot_conform(
        self,
    ) -> None:
        self.write_bun_package()
        self.write_make_contract(
            {"test-unit": "@echo starting", "test-int": "bun run test:int"}
        )
        self.enroll("make")
        result = inspect_testing.inspect_repository(self.repository)
        assert self.framework(result, "typescript")["status"] == "waiver_required"
        assert result["structural_status"] != "conforming"

    def test_gaori_config_presence_is_inspected_statically_without_cli_execution(
        self,
    ) -> None:
        self.write_make_contract()
        self.enroll("make")
        self.write(".gaori/tester.yaml", "version: 2\ncommands: {}\n")
        with mock.patch("subprocess.run", side_effect=AssertionError("unexpected CLI")):
            result = inspect_testing.inspect_repository(self.repository)
        gaori = result["frameworks"]["gaori"]
        assert gaori["config_present"] is True
        assert gaori["parser_availability"] == "not_evaluated"


def test_explicit_run_prepared_substages_aggregate_preserves_order_and_enrollment(
    tmp_path: Path,
) -> None:
    (tmp_path / "requirements.txt").write_text("pytest>=9.1.1\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\naddopts = ["--strict-config"]\n', encoding="utf-8"
    )
    (tmp_path / "Makefile").write_text(
        ".NOTPARALLEL:\n"
        ".PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release fmt\n"
        "test:\n\t@python3 -I -B tests/run_prepared.py --repository . --stage test --substages $(MAKE) -- test-prepare test-unit test-int test-e2e\n"
        "test-prepare:\n\t@python3 -I -B tests/run_prepared.py --repository . --stage test-prepare --no-mise -- true\n"
        "test-unit:\n\t@python3 -I -B tests/run_prepared.py --repository . --stage test-unit --no-mise -- python3 -m pytest tests/unit\n"
        "test-int:\n\t@python3 -I -B tests/run_prepared.py --repository . --stage test-int --no-mise -- python3 -m pytest tests/int\n"
        "test-e2e:\n\t@python3 -I -B tests/run_prepared.py --repository . --stage test-e2e --no-mise -- python3 -m pytest tests/e2e\n"
        'test-deploy:\n\t@echo "not applicable"\n'
        'test-release:\n\t@echo "not applicable"\n'
        "fmt:\n\t@true\n",
        encoding="utf-8",
    )
    (tmp_path / "TESTING.md").write_text(
        "# Testing\n\n## Contract\nContract: aquarium-test-contract/v2\nProfile: make\n\n"
        "## Canonical Commands\nok\n\n## Stage Mapping\nok\n\n## Test Frameworks\nok\n\n"
        "## Gaori Mapping\nok\n\n## E2E Environment\nok\n\n## Language Diagnostics\nok\n\n## Legacy Waivers\nNone.\n",
        encoding="utf-8",
    )
    gaori_dir = tmp_path / ".gaori"
    gaori_dir.mkdir()
    (gaori_dir / "tester.yaml").write_text(
        "version: 2\ncommands:\n"
        '  base:\n    command: ["make", "test"]\n    parser: generic\n    timeout_sec: 1200\n'
        '  prepare:\n    command: ["make", "test-prepare"]\n    parser: generic\n    timeout_sec: 300\n'
        '  unit:\n    command: ["make", "test-unit"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  int:\n    command: ["make", "test-int"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  e2e:\n    command: ["make", "test-e2e"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  deploy:\n    command: ["make", "test-deploy"]\n    parser: generic\n    timeout_sec: 300\n'
        '  test-release:\n    command: ["make", "test-release"]\n    parser: generic\n    timeout_sec: 300\n'
        "redaction:\n  patterns:\n    - name: secret\n      regex: 'secret=\\S+'\n      replace: 'secret=<redacted>'\n",
        encoding="utf-8",
    )
    (tmp_path / ".gitignore").write_text(
        "/.gaori/*\n!.gaori/tester.yaml\n/release/\n", encoding="utf-8"
    )
    result = inspect_testing.inspect_repository(tmp_path)
    assert result["structural_status"] == "conforming"
    assert result["make"]["stage_timing_enrolled"] is True
    assert result["make"]["aggregate_mode"] == "recursive_recipe"
    assert result["make"]["aggregate_recursive_calls"] == [
        "test-prepare",
        "test-unit",
        "test-int",
        "test-e2e",
    ]
    assert (
        result["frameworks"]["gaori"]["stage_parser_defaults"]["test-unit"] == "pytest"
    )


def test_dieted_release_contract_and_standalone_timeout_budget(
    tmp_path: Path,
) -> None:
    (tmp_path / "requirements.txt").write_text("pytest>=9.1.1\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\naddopts = ["--strict-config"]\n', encoding="utf-8"
    )
    mk = tmp_path / "Makefile"
    base_mk = (
        ".NOTPARALLEL:\n"
        ".PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release release-preflight release fmt\n"
        "test:\n\t@$(MAKE) --no-print-directory test-prepare\n\t@$(MAKE) --no-print-directory test-unit\n"
        "\t@$(MAKE) --no-print-directory test-int\n\t@$(MAKE) --no-print-directory test-e2e\n"
        "test-prepare:\n\t@true\n"
        "test-unit:\n\tpython3 -m pytest tests/unit\n"
        "test-int:\n\tpython3 -m pytest tests/int\n"
        "test-e2e:\n\tpython3 -m pytest tests/e2e\n"
        'test-deploy:\n\t@echo "not applicable"\n'
        'test-release:\n\t@echo "not applicable"\n'
        "release-preflight:\n\t@true\n"
        "release:\n\t@$(MAKE) --no-print-directory release-preflight\n"
        '\t@./scripts/release-pack.sh --release-dir "$(RELEASE_DIR)"\n'
        "fmt:\n\t@true\n"
    )
    mk.write_text(base_mk, encoding="utf-8")
    (tmp_path / "TESTING.md").write_text(
        "# Testing\n\n## Contract\nContract: aquarium-test-contract/v2\nProfile: make\n\n"
        "## Canonical Commands\nok\n\n## Stage Mapping\nok\n\n## Test Frameworks\nok\n\n"
        "## Gaori Mapping\nok\n\n## E2E Environment\nok\n\n## Language Diagnostics\nok\n\n## Legacy Waivers\nNone.\n",
        encoding="utf-8",
    )
    gaori_dir = tmp_path / ".gaori"
    gaori_dir.mkdir()
    (gaori_dir / "tester.yaml").write_text(
        "version: 2\ncommands:\n"
        '  base:\n    command: ["make", "test"]\n    parser: generic\n    timeout_sec: 1200\n'
        '  prepare:\n    command: ["make", "test-prepare"]\n    parser: generic\n    timeout_sec: 300\n'
        '  unit:\n    command: ["make", "test-unit"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  int:\n    command: ["make", "test-int"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  e2e:\n    command: ["make", "test-e2e"]\n    parser: pytest\n    timeout_sec: 300\n'
        '  deploy:\n    command: ["make", "test-deploy"]\n    parser: generic\n    timeout_sec: 300\n'
        '  test-release:\n    command: ["make", "test-release"]\n    parser: generic\n    timeout_sec: 300\n'
        '  release:\n    command: ["make", "release"]\n    parser: generic\n    timeout_sec: 300\n'
        "redaction:\n  patterns:\n    - name: secret\n      regex: 'secret=\\S+'\n      replace: 'secret=<redacted>'\n",
        encoding="utf-8",
    )
    (tmp_path / ".gitignore").write_text(
        "/.gaori/*\n!.gaori/tester.yaml\n/release/\n", encoding="utf-8"
    )
    ok_res = inspect_testing.inspect_repository(tmp_path)
    assert ok_res["structural_status"] == "conforming"
    assert ok_res["findings"] == []

    mk.write_text(
        base_mk.replace(
            "release:\n\t@$(MAKE) --no-print-directory release-preflight\n",
            "release:\n\t@$(MAKE) --no-print-directory release-preflight\n"
            "\t@$(MAKE) --no-print-directory test-deploy\n",
        ),
        encoding="utf-8",
    )
    bad_codes = {
        f["code"] for f in inspect_testing.inspect_repository(tmp_path)["findings"]
    }
    assert "release_aggregate_invalid" in bad_codes
