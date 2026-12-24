#!/usr/bin/env python3
"""Read-only, stdlib-only Aquarium ecosystem tool-adoption auditor."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "aquarium-tool-adoption-audit/v1"
SUPPORTED_TOOLS = (
    "podway",
    "mulgae",
    "gaori",
    "sorage",
    "sanho",
    "dolgorae",
    "haepari",
    "haeryong",
    "herdr-zcode",
)
SUPPORTED_MODES = ("baseline", "post-change")
HOST_MANIFESTS = {
    "agy": "plugins/aquarium/.antigravity-plugin/plugin.json",
    "claude": "plugins/aquarium/.claude-plugin/plugin.json",
    "codex": "plugins/aquarium/.codex-plugin/plugin.json",
    "zcode": "plugins/aquarium/.zcode-plugin/plugin.json",
}
REQUIRED_ADMISSION_FILES = (
    *HOST_MANIFESTS.values(),
    "docs/roadmap/README.md",
    "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py",
)

MAX_AGENTS_MD_BYTES = 12_288
MAX_SKILL_BODY_BYTES = 24_000
MAX_SKILL_DESCRIPTION_CHARS = 1_024
ZCODE_LISTING_TRUNCATION_CHARS = 250
ZCODE_METADATA_BUDGET_CHARS = 20_000

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)
LOCAL_SCHEMA_RE = re.compile(r"aquarium-dev-setup-inspection\.v\d+")
GLOBAL_SCHEMA_RE = re.compile(r"aquarium-dev-setup-global-inspection\.v\d+")
SEMVER_RE = re.compile(
    r"\Av?(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
    r"(?:[-+][0-9A-Za-z.-]+)?\Z"
)
SHORT_SCHEMA_RE = re.compile(r"\Av(?:0|[1-9][0-9]*)\Z")
FULL_LOCAL_SCHEMA_RE = re.compile(
    r"\Aaquarium-dev-setup-inspection\.v(?:0|[1-9][0-9]*)\Z"
)
FULL_GLOBAL_SCHEMA_RE = re.compile(
    r"\Aaquarium-dev-setup-global-inspection\.v(?:0|[1-9][0-9]*)\Z"
)
EPIC_ID_RE = re.compile(r"\bEPIC-(\d+)\b")
TASK_ID_RE = re.compile(r"\bTASK-(\d+)\b")
GIT_COMMIT_SHA_RE = re.compile(r"\A[0-9a-f]{40,64}\Z")
TRUSTED_COUNT_HINT_RE = re.compile(
    r"(?i)(?:all\s+|the\s+|\*\*|and\s+)?`?(\d+)`?\s+"
    r"(?:canonical\s+(?:trusted|paired-skill)|claude\s+absolute)"
)

INSPECT_TOOLS_PATH = "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
INSPECT_GLOBAL_TOOLS_PATH = (
    "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
)
INSPECT_VERSIONS_PATH = "plugins/aquarium/skills/version/scripts/inspect_versions.py"
STATUS_CONTRACT_PATH = "plugins/aquarium/tools/aquarium-status/status_contract.py"

INSPECT_TOOLS_SYMBOLS = (
    "SCHEMA_VERSION",
    "SUPPORTED_HOSTS",
    "CANONICAL_TRUSTED_SKILLS",
    "OPTIONAL_CANONICAL_SKILLS",
    "PODWAY_MINIMUM_VERSION",
    "MULGAE_MINIMUM_VERSION",
    "MULGAE_NATIVE_CONTRACT",
    "GAORI_READ_SCHEMAS",
    "GAORI_FLAT_SCHEMAS",
    "GAORI_ERROR_SCHEMA",
    "HAEPARI_CAPABILITIES",
    "SORAGE_DOCTOR_CATALOG",
    "PODWAY_SKILL_FILES",
    "MULGAE_SKILL_FILES",
    "GAORI_SKILL_FILES",
    "SORAGE_SKILL_FILES",
    "SANHO_SKILL_FILES",
    "DOLGORAE_SKILL_FILES",
    "HAEPARI_SKILL_FILES",
    "HAERYONG_SKILL_FILES",
    "HERDR_ZCODE_SKILL_FILES",
)
INSPECT_GLOBAL_TOOLS_SYMBOLS = (
    "SCHEMA_VERSION",
    "SUPPORTED_HOSTS",
    "GLOBAL_COMPONENTS",
    "EXTERNAL_SKILL_BODY_ADVISORY_BYTES",
    "ZCODE_DESCRIPTION_DROP_CHARS",
    "ZCODE_METADATA_BUDGET_CHARS",
    "HERDR_ZCODE_DESKTOP_MINIMUM",
    "HERDR_ZCODE_NODE_MINIMUM",
    "PODWAY_SKILL_COMMIT",
)
INSPECT_VERSIONS_SYMBOLS = ("REPOSITORIES", "HERDR_ZCODE_REPOSITORY")
STATUS_CONTRACT_SYMBOLS = ("LEDGER_SCHEMA", "COMPONENTS")

TRUSTED_SKILL_HINT_FILES = (
    "plugins/aquarium/skills/dev-setup-global/SKILL.md",
    "plugins/aquarium/skills/dev-setup-global/references/host-companions.md",
    "plugins/aquarium/hosts/claude/adapter.md",
)

BASE_INSPECTORS = (
    INSPECT_TOOLS_PATH,
    INSPECT_GLOBAL_TOOLS_PATH,
    INSPECT_VERSIONS_PATH,
)
BASE_CONTRACTS_AND_SKILLS = (
    "plugins/aquarium/references/tool-catalog.md",
    "plugins/aquarium/references/sorage-collaboration.md",
    "plugins/aquarium/skills/dev-setup/SKILL.md",
    "plugins/aquarium/skills/dev-setup/references/component-configuration.md",
    "plugins/aquarium/skills/dev-setup/references/agents-guidance.md",
    "plugins/aquarium/skills/dev-setup-global/SKILL.md",
    "plugins/aquarium/skills/dev-setup-global/references/host-companions.md",
    "plugins/aquarium/skills/version/SKILL.md",
    "plugins/aquarium/hosts/claude/adapter.md",
)
BASE_CANONICAL_AND_PUBLIC_DOCS = (
    "docs/specs/tool-integrations.md",
    "docs/specs/local-interfaces.md",
    "plugins/aquarium/references/production-status.md",
    "AGENTS.md",
    "README.md",
    "README.ko.md",
    "PRIVACY.md",
    "TERMS.md",
    "TESTING.md",
    "CHANGELOG.md",
)
BASE_TESTS_AND_COMPAT = (
    "tests/test_inspect_tools.py",
    "tests/test_inspect_global_tools.py",
    "tests/unit/test_version_inspection_unit.py",
    "tests/unit/test_host_profiles_and_companions_unit.py",
)

TOOL_SPECIFIC_TOUCHPOINTS: dict[str, dict[str, tuple[str, ...]]] = {
    "podway": {
        "inspectors": (
            STATUS_CONTRACT_PATH,
            "plugins/aquarium/shared/adaptive_native_runtime.py",
            "plugins/aquarium/shared/adaptive_admission.py",
        ),
        "contracts_and_skills": (
            "plugins/aquarium/references/podway-integration.md",
            "plugins/aquarium/references/adaptive-procedures.md",
            "plugins/aquarium/references/adaptive-execution.md",
            "plugins/aquarium/references/haepari-integration.md",
            "plugins/aquarium/references/agent-orchestration.md",
            "plugins/aquarium/skills/task-handler/SKILL.md",
            "plugins/aquarium/skills/task-handler/references/contract-and-resume.md",
        ),
        "canonical_and_public_docs": (
            "docs/architecture/workflow-runtime.md",
            "docs/specs/workflow-contracts.md",
            "docs/specs/capabilities.md",
            "docs/ops/release-policy.md",
            "docs/ops/haepari-vm-verification.md",
            "docs/implementation-tips/changing-procedures.md",
        ),
        "tests_and_compat": (
            "tests/verify_podway_compatibility.py",
            "tests/unit/test_verify_podway_compatibility_unit.py",
            "tests/unit/test_podway_upgrade_unit.py",
            "tests/unit/test_podway_release_bundle_unit.py",
            "tests/podway_runtime_qualification.py",
            "tests/unit/test_adaptive_native_runtime_v3_unit.py",
            "tests/unit/test_adaptive_admission_v3_unit.py",
            "tests/unit/test_adaptive_bundles_unit.py",
            "tests/unit/test_adaptive_execution_unit.py",
            "tests/unit/test_adaptive_preparation_v3_unit.py",
            "tests/unit/test_adaptive_recovery_matrix_unit.py",
            "tests/unit/test_adaptive_supersede_v3_unit.py",
            "tests/unit/test_vm_host_bundle_unit.py",
            "tests/unit/test_vm_host_wrapper_unit.py",
            "tests/unit/test_vm_recipes_unit.py",
            "tests/unit/test_vm_acceptance_unit.py",
            "tests/unit/test_vm_adaptive_cases_unit.py",
            "tests/unit/test_vm_guest_simulation_unit.py",
            "tests/unit/fixtures/podway_gen2_forward_contract.json",
            "tests/unit/fixtures/vm_simulation/fake_podway.py",
        ),
        "vm_suites": (
            "tests/vm/host_suites.json",
            "tests/vm/README.md",
            "tests/vm/release-acceptance.md",
            "tests/vm/host_bundle.py",
            "tests/vm/host_wrapper.py",
            "tests/vm/run_acceptance.py",
            "tests/vm/adaptive_cases.py",
            "tests/vm/recipes/manual_cases.py",
            "tests/vm/recipes/guest_main.py",
            "tests/vm/recipes/podway_upgrade.py",
            "tests/vm/recipes/release_orchestration.py",
            "tests/vm/recipes/scenarios/podway-upgrade.md",
            "tests/vm/recipes/scenarios/release-acceptance.md",
            "tests/vm/recipes/scenarios/release-orchestration.md",
            "tests/vm/recipes/scenarios/squad-channel.md",
            "tests/vm/recipes/scenarios/herdr-runtimes.md",
        ),
    },
    "mulgae": {
        "inspectors": (
            "plugins/aquarium/skills/mulgae-review/scripts/prepare_requirements.py",
            STATUS_CONTRACT_PATH,
        ),
        "contracts_and_skills": (
            "plugins/aquarium/references/mulgae-review-contract.md",
            "plugins/aquarium/references/review-routing-contract.md",
            "plugins/aquarium/skills/mulgae-review/SKILL.md",
            "plugins/aquarium/assets/podway/procedures/aquarium-goal-default-v3.yaml",
            "plugins/aquarium/assets/podway/procedures/aquarium-task-default-v3.yaml",
            "plugins/aquarium/assets/podway/procedures/aquarium-validation-default-v3.yaml",
            "plugins/aquarium/assets/adaptive/reusable/common-epic-goal-v3.fragment.yaml",
            "plugins/aquarium/assets/adaptive/reusable/common-epic-validation-v3.fragment.yaml",
            "plugins/aquarium/assets/adaptive/reusable/epic-handler-goal-default-v3.yaml",
            "plugins/aquarium/assets/adaptive/reusable/epic-handler-validation-default-v3.yaml",
            "plugins/aquarium/assets/adaptive/reusable/epic-squad-goal-default-v3.yaml",
            "plugins/aquarium/assets/adaptive/reusable/epic-squad-validation-default-v3.yaml",
            "plugins/aquarium/assets/adaptive/reusable/technical-review-v3.fragment.json",
        ),
        "canonical_and_public_docs": (
            "docs/specs/review-routing.md",
            "docs/specs/workflow-contracts.md",
        ),
        "tests_and_compat": (
            "tests/unit/test_mulgae_adoption_unit.py",
            "tests/unit/test_mulgae_requirements_unit.py",
            "tests/unit/test_vm_host_bundle_unit.py",
            "tests/unit/test_vm_host_wrapper_unit.py",
            "tests/unit/test_vm_recipes_unit.py",
        ),
        "vm_suites": (
            "tests/vm/host_suites.json",
            "tests/vm/README.md",
            "tests/vm/host_bundle.py",
            "tests/vm/host_wrapper.py",
            "tests/vm/recipes/mulgae_adoption.py",
            "tests/vm/recipes/mulgae_payload.py",
            "tests/vm/recipes/scenarios/mulgae-adoption.md",
        ),
    },
    "gaori": {
        "inspectors": (
            "plugins/aquarium/skills/test-setup/scripts/inspect_testing.py",
            STATUS_CONTRACT_PATH,
        ),
        "contracts_and_skills": (
            "plugins/aquarium/references/gaori-integration.md",
            "plugins/aquarium/skills/test-setup/SKILL.md",
            "plugins/aquarium/skills/test-setup/references/contract.md",
            "plugins/aquarium/skills/test-setup/references/profiles.md",
            "plugins/aquarium/skills/test-setup/references/optimization-and-seams.md",
        ),
        "canonical_and_public_docs": (
            "docs/architecture/verification.md",
            "docs/specs/safety-and-evidence.md",
        ),
        "tests_and_compat": (
            "tests/verify_gaori_compatibility.py",
            "tests/unit/test_verify_gaori_compatibility_unit.py",
            "tests/test_inspect_testing.py",
            "tests/unit/test_inspect_testing_unit.py",
        ),
        "vm_suites": (),
    },
    "sorage": {
        "inspectors": (
            STATUS_CONTRACT_PATH,
            "plugins/aquarium/shared/adaptive_channel.py",
        ),
        "contracts_and_skills": (
            "plugins/aquarium/references/epic-squad-collaboration.md",
            "plugins/aquarium/references/epic-squad-execution.md",
            "plugins/aquarium/references/epic-squad-native.md",
            "plugins/aquarium/references/workflow-roles.md",
            "plugins/aquarium/skills/epic-squad/SKILL.md",
            "plugins/aquarium/skills/dev-setup-bundle/SKILL.md",
            "plugins/aquarium/skills/dev-setup-bundle/references/manifest.md",
        ),
        "canonical_and_public_docs": (
            "docs/specs/capabilities.md",
            "docs/specs/workflow-contracts.md",
            "docs/specs/safety-and-evidence.md",
            "docs/ops/haepari-vm-verification.md",
        ),
        "tests_and_compat": (
            "tests/unit/test_vm_squad_unit.py",
            "tests/unit/test_vm_recipes_unit.py",
            "tests/unit/test_vm_host_bundle_unit.py",
            "tests/unit/test_adaptive_channel_unit.py",
            "tests/unit/test_adaptive_channel_v3_unit.py",
        ),
        "vm_suites": (
            "tests/vm/host_suites.json",
            "tests/vm/README.md",
            "tests/vm/recipes/sorage_adoption.py",
            "tests/vm/recipes/squad_channel.py",
            "tests/vm/recipes/scenarios/sorage-adoption.md",
            "tests/vm/recipes/scenarios/squad-channel.md",
        ),
    },
    "sanho": {
        "inspectors": (STATUS_CONTRACT_PATH,),
        "contracts_and_skills": ("plugins/aquarium/skills/task-commit/SKILL.md",),
        "canonical_and_public_docs": ("docs/specs/safety-and-evidence.md",),
        "tests_and_compat": ("tests/verify_sanho_compatibility.py",),
        "vm_suites": (),
    },
    "dolgorae": {
        "inspectors": (STATUS_CONTRACT_PATH,),
        "contracts_and_skills": (
            "plugins/aquarium/references/dolgorae-review-contract.md",
            "plugins/aquarium/references/review-routing-contract.md",
            "plugins/aquarium/references/review-contract.md",
        ),
        "canonical_and_public_docs": (
            "docs/specs/review-routing.md",
            "docs/specs/capabilities.md",
        ),
        "tests_and_compat": (),
        "vm_suites": (),
    },
    "haepari": {
        "inspectors": (STATUS_CONTRACT_PATH,),
        "contracts_and_skills": ("plugins/aquarium/references/haepari-integration.md",),
        "canonical_and_public_docs": ("docs/ops/haepari-vm-verification.md",),
        "tests_and_compat": (
            "tests/unit/test_vm_host_wrapper_unit.py",
            "tests/unit/test_vm_host_bundle_unit.py",
            "tests/unit/test_vm_recipes_unit.py",
            "tests/unit/test_vm_acceptance_unit.py",
            "tests/test_vm_profiles.py",
        ),
        "vm_suites": (
            "tests/vm/host_suites.json",
            "tests/vm/README.md",
            "tests/vm/host_wrapper.py",
            "tests/vm/host_bundle.py",
            "tests/vm/run_acceptance.py",
            "tests/vm/recipes/guest_main.py",
            "tests/vm/recipes/mulgae_adoption.py",
            "tests/vm/profiles/validate_profiles.py",
            "tests/vm/recipes/scenarios/release-acceptance.md",
            "tests/vm/recipes/scenarios/release-orchestration.md",
            "tests/vm/recipes/scenarios/herdr-runtimes.md",
            "tests/vm/recipes/scenarios/project-setup.md",
            "tests/vm/recipes/scenarios/mulgae-adoption.md",
        ),
    },
    "haeryong": {
        "inspectors": (
            STATUS_CONTRACT_PATH,
            "plugins/aquarium/skills/dev-setup-bundle/scripts/normalize_manifest.py",
        ),
        "contracts_and_skills": (
            "plugins/aquarium/references/haeryong-integration.md",
        ),
        "canonical_and_public_docs": (
            "docs/specs/capabilities.md",
            "docs/specs/workflow-contracts.md",
            "docs/specs/production-status.md",
            "docs/specs/safety-and-evidence.md",
            "docs/architecture/components.md",
        ),
        "tests_and_compat": (
            "tests/unit/test_haeryong_adoption_unit.py",
            "tests/unit/test_vm_host_bundle_unit.py",
            "tests/unit/test_vm_host_wrapper_unit.py",
            "tests/unit/test_vm_recipes_unit.py",
            "tests/test_normalize_manifest.py",
            "tests/unit/test_aquarium_status_unit.py",
            "tests/test_aquarium_status_integration.py",
            "tests/e2e/test_aquarium_status_cli.py",
        ),
        "vm_suites": (
            "tests/vm/host_suites.json",
            "tests/vm/README.md",
            "tests/vm/host_bundle.py",
            "tests/vm/host_wrapper.py",
            "tests/vm/recipes/guest_main.py",
            "tests/vm/recipes/manual_cases.py",
            "tests/vm/recipes/selected_host.py",
            "tests/vm/recipes/haeryong_adoption.py",
            "tests/vm/fixtures/haeryong-adoption/cases.json",
            "tests/vm/recipes/scenarios/haeryong-adoption.md",
        ),
    },
    "herdr-zcode": {
        "inspectors": (),
        "contracts_and_skills": (
            "plugins/aquarium/references/herdr-supervision.md",
            "plugins/aquarium/references/herdr-migration.md",
            "plugins/aquarium/references/mulgae-review-contract.md",
            "plugins/aquarium/references/epic-squad-native.md",
        ),
        "canonical_and_public_docs": (
            "docs/ops/herdr-migration.md",
            "docs/specs/review-routing.md",
            "docs/implementation-tips/qualifying-herdr-review.md",
        ),
        "tests_and_compat": (
            "tests/unit/test_mulgae_adoption_unit.py",
            "tests/unit/test_vm_host_bundle_unit.py",
            "tests/unit/test_vm_host_wrapper_unit.py",
            "tests/unit/test_vm_recipes_unit.py",
        ),
        "vm_suites": (
            "tests/vm/host_suites.json",
            "tests/vm/README.md",
            "tests/vm/host_bundle.py",
            "tests/vm/host_wrapper.py",
            "tests/vm/recipes/mulgae_adoption.py",
            "tests/vm/recipes/mulgae_payload.py",
            "tests/vm/recipes/herdr_runtimes.py",
            "tests/vm/recipes/scenarios/mulgae-adoption.md",
            "tests/vm/recipes/scenarios/herdr-runtimes.md",
        ),
    },
}


class AuditError(Exception):
    """Structured fail-closed error resulting in exit code 2."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class _StaticEvalError(Exception):
    """Raised when an AST expression is not a supported static literal."""


class JsonArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that raises AuditError instead of writing raw stderr."""

    def error(self, message: str) -> None:
        raise AuditError("invalid_arguments", message)


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def _validate_base_ref(value: str) -> str:
    if (
        not value
        or value.startswith("-")
        or _has_control_chars(value)
        or any(ch.isspace() for ch in value)
    ):
        raise AuditError("invalid_arguments", f"invalid --base-ref: {value!r}")
    return value


def _normalize_previous_version(value: str) -> str:
    if not SEMVER_RE.fullmatch(value):
        raise AuditError(
            "invalid_arguments", f"invalid --previous-version semver: {value!r}"
        )
    return value.removeprefix("v")


def _normalize_previous_schema(value: str, *, kind: str) -> str:
    prefix = (
        "aquarium-dev-setup-global-inspection"
        if kind == "global"
        else "aquarium-dev-setup-inspection"
    )
    full_re = FULL_GLOBAL_SCHEMA_RE if kind == "global" else FULL_LOCAL_SCHEMA_RE
    if SHORT_SCHEMA_RE.fullmatch(value):
        return f"{prefix}.{value}"
    if full_re.fullmatch(value):
        return value
    raise AuditError(
        "invalid_arguments",
        f"invalid --previous-{kind}-schema value: {value!r}",
    )


def _decode_utf8(data: bytes, *, context: str) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeError as error:
        raise AuditError(
            "invalid_utf8", f"invalid UTF-8 output from {context}"
        ) from error


def _read_text(path: Path, rel_path: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeError as error:
        raise AuditError(
            "invalid_utf8", f"file is not valid UTF-8: {rel_path}"
        ) from error
    except OSError as error:
        raise AuditError("io_error", f"cannot read file {rel_path}: {error}") from error


def _read_bytes(path: Path, rel_path: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise AuditError("io_error", f"cannot read file {rel_path}: {error}") from error


def _iter_dir(path: Path, rel_path: str) -> list[Path]:
    try:
        return sorted(path.iterdir(), key=lambda entry: entry.name)
    except OSError as error:
        raise AuditError(
            "io_error", f"cannot scan directory {rel_path}: {error}"
        ) from error


def _parse_nul_paths(data: bytes, *, context: str) -> list[str]:
    decoded = _decode_utf8(data, context=context)
    return [item for item in decoded.split("\0") if item]


def _parse_ls_files_stage(data: bytes) -> list[str]:
    decoded = _decode_utf8(data, context="git ls-files --stage")
    paths: list[str] = []
    for entry in decoded.split("\0"):
        if not entry:
            continue
        _, sep, path = entry.partition("\t")
        if not sep or not path:
            raise AuditError(
                "git_command_failed", "malformed git ls-files --stage output"
            )
        paths.append(path)
    return paths


def _parse_porcelain_worktree_modified(data: bytes) -> list[str]:
    decoded = _decode_utf8(data, context="git status --porcelain=v1")
    paths: list[str] = []
    for entry in decoded.split("\0"):
        if not entry:
            continue
        if len(entry) < 4 or entry[2] != " ":
            raise AuditError(
                "git_command_failed", "malformed git status --porcelain=v1 output"
            )
        if entry[1] != " ":
            paths.append(entry[3:])
    return paths


def _run_git(
    repo_root: Path,
    args: list[str],
    *,
    stdin_bytes: bytes | None = None,
    literal_pathspecs: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    environment = {
        "PATH": os.environ.get("PATH", ""),
        "LANG": "C",
        "LC_ALL": "C",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_PAGER": "cat",
    }
    if literal_pathspecs:
        environment["GIT_LITERAL_PATHSPECS"] = "1"
    base_cmd = [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.preloadindex=false",
        "-c",
        "diff.autoRefreshIndex=false",
        "-C",
        str(repo_root),
    ]
    try:
        config = subprocess.run(
            [
                *base_cmd,
                "config",
                "--null",
                "--name-only",
                "--get-regexp",
                r"^filter\..*\.(clean|smudge|process|required)$",
            ],
            check=False,
            capture_output=True,
            env=environment,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise AuditError(
            "git_command_failed", f"git filter config check failed: {error}"
        ) from error
    if config.returncode not in {0, 1}:
        raise AuditError(
            "git_command_failed", "git filter configuration could not be read"
        )
    keys = sorted(
        {
            key
            for key in _decode_utf8(config.stdout, context="git filter config").split(
                "\0"
            )
            if key
        }
    )
    environment["GIT_CONFIG_COUNT"] = str(len(keys))
    for index, key in enumerate(keys):
        environment[f"GIT_CONFIG_KEY_{index}"] = key
        environment[f"GIT_CONFIG_VALUE_{index}"] = (
            "false" if key.endswith(".required") else ""
        )

    try:
        return subprocess.run(
            [*base_cmd, *args],
            input=stdin_bytes,
            capture_output=True,
            check=False,
            env=environment,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise AuditError(
            "git_command_failed", f"git command failed: {error}"
        ) from error


def safe_repo_path(repo_root: Path, rel_path: str) -> Path:
    """Resolve rel_path strictly inside repo_root while rejecting symlinks."""
    if (
        not rel_path
        or "\\" in rel_path
        or _has_control_chars(rel_path)
        or rel_path.startswith("/")
    ):
        raise AuditError("path_escape", f"unsafe relative path: {rel_path!r}")
    parts = rel_path.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise AuditError(
            "path_escape", f"path traversal is not permitted: {rel_path!r}"
        )
    current = repo_root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise AuditError("path_escape", f"symlink is not permitted: {rel_path}")
    resolved = current.resolve(strict=False)
    if resolved != repo_root and repo_root not in resolved.parents:
        raise AuditError("path_escape", f"path escapes repository root: {rel_path}")
    return current


def resolve_repository_root(raw_path: str) -> Path:
    """Validate and canonicalize an Aquarium source repository root."""
    if not raw_path or _has_control_chars(raw_path):
        raise AuditError(
            "invalid_arguments", "repository path must be a non-empty string"
        )
    candidate = Path(raw_path)
    if candidate.is_symlink():
        raise AuditError("path_escape", "repository root must not be a symlink")
    if not candidate.exists() or not candidate.is_dir():
        raise AuditError(
            "not_aquarium_repository",
            f"repository path does not exist or is not a directory: {raw_path}",
        )
    repo_root = candidate.resolve(strict=True)
    top = _run_git(repo_root, ["rev-parse", "--show-toplevel"])
    if top.returncode != 0:
        raise AuditError(
            "not_aquarium_repository",
            "target path is not a Git repository",
        )
    try:
        git_root = Path(top.stdout.decode("utf-8").strip()).resolve(strict=True)
    except (OSError, UnicodeError) as error:
        raise AuditError(
            "not_aquarium_repository", "cannot resolve canonical Git root"
        ) from error
    if git_root != repo_root:
        raise AuditError(
            "not_aquarium_repository",
            "target path must be the canonical Git repository root",
        )

    missing: list[str] = []
    for rel in REQUIRED_ADMISSION_FILES:
        target = safe_repo_path(repo_root, rel)
        if not target.is_file():
            missing.append(rel)
    if missing:
        raise AuditError(
            "not_aquarium_repository",
            f"missing required Aquarium repository files: {', '.join(missing)}",
        )
    return repo_root


def _eval_static_ast(node: ast.AST, env: dict[str, Any] | None = None) -> Any:
    """Evaluate safe static Python AST expressions without importing/executing code."""
    local_env = env or {}
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (str, int, float, bool, type(None))):
            return node.value
        raise _StaticEvalError("unsupported constant type")
    if isinstance(node, ast.Name):
        if node.id in local_env:
            return local_env[node.id]
        raise _StaticEvalError(f"unresolved name: {node.id}")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        operand = _eval_static_ast(node.operand, local_env)
        if type(operand) in (int, float):
            return operand if isinstance(node.op, ast.UAdd) else -operand
        raise _StaticEvalError("unsupported unary operand")
    if isinstance(node, ast.Tuple):
        return tuple(_eval_static_ast(item, local_env) for item in node.elts)
    if isinstance(node, ast.List):
        return [_eval_static_ast(item, local_env) for item in node.elts]
    if isinstance(node, ast.Set):
        try:
            return {_eval_static_ast(item, local_env) for item in node.elts}
        except TypeError as error:
            raise _StaticEvalError("unhashable set element") from error
    if isinstance(node, ast.Dict):
        result: dict[Any, Any] = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                unpacked = _eval_static_ast(value_node, local_env)
                if not isinstance(unpacked, dict):
                    raise _StaticEvalError("dict unpacking requires a dict")
                result.update(unpacked)
            else:
                key = _eval_static_ast(key_node, local_env)
                val = _eval_static_ast(value_node, local_env)
                try:
                    result[key] = val
                except TypeError as error:
                    raise _StaticEvalError("unhashable dict key") from error
        return result
    if isinstance(node, ast.DictComp):
        if len(node.generators) != 1:
            raise _StaticEvalError(
                "only single-generator dict comprehensions supported"
            )
        gen = node.generators[0]
        if gen.is_async or gen.ifs or not isinstance(gen.target, ast.Name):
            raise _StaticEvalError("unsupported dict comprehension generator")
        iterable = _eval_static_ast(gen.iter, local_env)
        if not isinstance(iterable, (list, tuple, set, frozenset)):
            raise _StaticEvalError(
                "dict comprehension iterable must be static collection"
            )
        result = {}
        for item in iterable:
            child_env = {**local_env, gen.target.id: item}
            key = _eval_static_ast(node.key, child_env)
            val = _eval_static_ast(node.value, child_env)
            try:
                result[key] = val
            except TypeError as error:
                raise _StaticEvalError("unhashable dict key") from error
        return result
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for part in node.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                parts.append(part.value)
            elif (
                isinstance(part, ast.FormattedValue)
                and part.conversion == -1
                and part.format_spec is None
            ):
                val = _eval_static_ast(part.value, local_env)
                if isinstance(val, bool) or not isinstance(val, (str, int)):
                    raise _StaticEvalError("unsupported f-string formatted value")
                parts.append(str(val))
            else:
                raise _StaticEvalError("unsupported JoinedStr element")
        return "".join(parts)
    if isinstance(node, ast.Call):
        if (
            isinstance(node.func, ast.Name)
            and node.func.id in {"frozenset", "set", "tuple", "list"}
            and not node.keywords
            and len(node.args) <= 1
        ):
            if not node.args:
                if node.func.id == "frozenset":
                    return frozenset()
                if node.func.id == "set":
                    return set()
                return () if node.func.id == "tuple" else []
            inner = _eval_static_ast(node.args[0], local_env)
            if not isinstance(inner, (list, tuple, set, frozenset)):
                raise _StaticEvalError(
                    "collection constructor requires static iterable"
                )
            if node.func.id == "frozenset":
                try:
                    return frozenset(inner)
                except TypeError as error:
                    raise _StaticEvalError("unhashable frozenset element") from error
            if node.func.id == "set":
                try:
                    return set(inner)
                except TypeError as error:
                    raise _StaticEvalError("unhashable set element") from error
            if node.func.id == "tuple":
                return tuple(inner)
            return list(inner)
        raise _StaticEvalError("unsupported call expression")
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = _eval_static_ast(node.left, local_env)
        right = _eval_static_ast(node.right, local_env)
        if isinstance(left, (set, frozenset)) and isinstance(right, (set, frozenset)):
            return frozenset(left) | frozenset(right)
        if isinstance(left, dict) and isinstance(right, dict):
            return {**left, **right}
        raise _StaticEvalError("unsupported BitOr operands")
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError) as error:
        raise _StaticEvalError("literal_eval failed") from error


def _to_json_value(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_to_json_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        items = [_to_json_value(item) for item in value]
        return sorted(items, key=lambda item: (type(item).__name__, str(item)))
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise _StaticEvalError("non-string dict key")
            result[key] = _to_json_value(item)
        return result
    raise _StaticEvalError(
        f"non-JSON-serializable static value: {type(value).__name__}"
    )


def extract_module_constants(
    repo_root: Path, rel_path: str, symbol_names: tuple[str, ...]
) -> dict[str, Any]:
    """Extract requested top-level module constants via AST only."""
    result: dict[str, Any] = {name: "unknown" for name in symbol_names}
    target = safe_repo_path(repo_root, rel_path)
    if not target.is_file():
        return result
    source = _read_text(target, rel_path)
    try:
        tree = ast.parse(source, filename=rel_path)
    except (SyntaxError, ValueError, RecursionError):
        return result

    requested = set(symbol_names)
    assignments: dict[str, ast.AST | None] = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            for target_node in stmt.targets:
                if isinstance(target_node, ast.Name) and target_node.id in requested:
                    assignments[target_node.id] = stmt.value
        elif (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and stmt.target.id in requested
            and stmt.value is not None
        ):
            assignments[stmt.target.id] = stmt.value
        elif (
            isinstance(stmt, ast.AugAssign)
            and isinstance(stmt.target, ast.Name)
            and stmt.target.id in requested
        ):
            assignments[stmt.target.id] = None

    for name in symbol_names:
        value_node = assignments.get(name)
        if value_node is None:
            result[name] = "unknown"
            continue
        try:
            evaluated = _eval_static_ast(value_node)
            result[name] = _to_json_value(evaluated)
        except (_StaticEvalError, RecursionError):
            result[name] = "unknown"
    return result


def collect_ast_constants(repo_root: Path) -> dict[str, dict[str, Any]]:
    inspect_tools = extract_module_constants(
        repo_root, INSPECT_TOOLS_PATH, INSPECT_TOOLS_SYMBOLS
    )
    trusted = inspect_tools.get("CANONICAL_TRUSTED_SKILLS")
    inspect_tools["CANONICAL_TRUSTED_SKILLS_COUNT"] = (
        len(trusted) if isinstance(trusted, list) else "unknown"
    )

    inspect_global = extract_module_constants(
        repo_root, INSPECT_GLOBAL_TOOLS_PATH, INSPECT_GLOBAL_TOOLS_SYMBOLS
    )
    global_components = inspect_global.get("GLOBAL_COMPONENTS")
    inspect_global["GLOBAL_COMPONENTS_COUNT"] = (
        len(global_components) if isinstance(global_components, list) else "unknown"
    )

    inspect_versions = extract_module_constants(
        repo_root, INSPECT_VERSIONS_PATH, INSPECT_VERSIONS_SYMBOLS
    )
    status_contract = extract_module_constants(
        repo_root, STATUS_CONTRACT_PATH, STATUS_CONTRACT_SYMBOLS
    )
    status_components = status_contract.get("COMPONENTS")
    status_contract["COMPONENTS_COUNT"] = (
        len(status_components) if isinstance(status_components, list) else "unknown"
    )

    return {
        "inspect_tools": inspect_tools,
        "inspect_global_tools": inspect_global,
        "inspect_versions": inspect_versions,
        "status_contract": status_contract,
    }


def scan_roadmap(repo_root: Path) -> dict[str, Any]:
    roadmap_path = safe_repo_path(repo_root, "docs/roadmap/README.md")
    text = _read_text(roadmap_path, "docs/roadmap/README.md")
    epic_numbers = [int(match) for match in EPIC_ID_RE.findall(text)]
    task_numbers = [int(match) for match in TASK_ID_RE.findall(text)]

    archive_dir = safe_repo_path(repo_root, "docs/roadmap/archive")
    if archive_dir.is_dir():
        for child in _iter_dir(archive_dir, "docs/roadmap/archive"):
            if child.name.endswith(".md"):
                rel = f"docs/roadmap/archive/{child.name}"
                checked = safe_repo_path(repo_root, rel)
                if checked.is_file():
                    archive_text = _read_text(checked, rel)
                    epic_numbers.extend(
                        int(match) for match in EPIC_ID_RE.findall(archive_text)
                    )
                    task_numbers.extend(
                        int(match) for match in TASK_ID_RE.findall(archive_text)
                    )

    max_epic = max(epic_numbers) if epic_numbers else 0
    max_task = max(task_numbers) if task_numbers else 0

    active_release_dossiers: list[str] = []
    todo_dir = safe_repo_path(repo_root, "docs/todo")
    if todo_dir.is_dir():
        for child in _iter_dir(todo_dir, "docs/todo"):
            if child.name.startswith("TODO-RELEASE") and child.name.endswith(".md"):
                rel = f"docs/todo/{child.name}"
                checked = safe_repo_path(repo_root, rel)
                if checked.is_file():
                    active_release_dossiers.append(rel)

    return {
        "max_epic_number": max_epic,
        "next_epic_id": f"EPIC-{max_epic + 1:03d}",
        "max_task_number": max_task,
        "next_task_id": f"TASK-{max_task + 1:03d}",
        "active_release_dossiers": active_release_dossiers,
    }


def _parse_yaml_scalar(raw: str) -> Any:
    stripped = raw.strip()
    if stripped == "true":
        return True
    if stripped == "false":
        return False
    if len(stripped) >= 2 and stripped[0] == '"' and stripped[-1] == '"':
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return stripped[1:-1]
    if len(stripped) >= 2 and stripped[0] == "'" and stripped[-1] == "'":
        return stripped[1:-1].replace("''", "'")
    return stripped


def parse_skill_frontmatter(text: str) -> tuple[dict[str, Any] | None, str]:
    """Parse minimal YAML frontmatter (name, description, disable-model-invocation)."""
    match = FRONTMATTER_RE.match(text)
    if match is None:
        return None, text
    raw_meta = match.group(1)
    body = text[match.end() :]
    lines = raw_meta.splitlines()
    data: dict[str, Any] = {}
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        if line[0].isspace():
            idx += 1
            continue
        key, sep, rest = line.partition(":")
        if not sep:
            idx += 1
            continue
        key = key.strip()
        value_part = rest.strip()
        if value_part in {"|", "|-", "|+", ">", ">-", ">+"}:
            style = value_part[0]
            block_lines: list[str] = []
            idx += 1
            indent: int | None = None
            while idx < len(lines):
                next_line = lines[idx]
                if not next_line.strip():
                    block_lines.append("")
                    idx += 1
                    continue
                leading = len(next_line) - len(next_line.lstrip(" "))
                if leading == 0:
                    break
                if indent is None:
                    indent = leading
                block_lines.append(next_line[min(indent, leading) :])
                idx += 1
            if style == "|":
                data[key] = "\n".join(block_lines).strip()
            else:
                data[key] = " ".join(
                    part.strip() for part in block_lines if part.strip()
                )
            continue

        # Multi-line continuation for unquoted or quoted scalars.
        combined = value_part
        idx += 1
        while idx < len(lines):
            next_line = lines[idx]
            if not next_line or not next_line[0].isspace():
                break
            combined = f"{combined} {next_line.strip()}".strip()
            idx += 1
        data[key] = _parse_yaml_scalar(combined)
    return data, body


def check_four_host_manifest_parity(
    repo_root: Path, findings: list[dict[str, Any]]
) -> dict[str, Any]:
    manifests: dict[str, dict[str, Any]] = {}
    versions: set[str] = set()
    all_names_aquarium = True
    parse_errors = False

    for host, rel in HOST_MANIFESTS.items():
        path = safe_repo_path(repo_root, rel)
        raw_text = _read_text(path, rel)
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as error:
            parse_errors = True
            manifests[host] = {
                "path": rel,
                "valid_json": False,
                "name": None,
                "version": None,
            }
            findings.append(
                {
                    "check": "four_host_manifest_parity",
                    "severity": "error",
                    "path": rel,
                    "message": f"{host} manifest is not valid JSON: {error}",
                }
            )
            continue

        if not isinstance(payload, dict):
            parse_errors = True
            manifests[host] = {
                "path": rel,
                "valid_json": False,
                "name": None,
                "version": None,
            }
            findings.append(
                {
                    "check": "four_host_manifest_parity",
                    "severity": "error",
                    "path": rel,
                    "message": f"{host} manifest root must be a JSON object",
                }
            )
            continue

        name = payload.get("name")
        version = payload.get("version")
        manifests[host] = {
            "path": rel,
            "valid_json": True,
            "name": name,
            "version": version,
        }
        if name != "aquarium":
            all_names_aquarium = False
            findings.append(
                {
                    "check": "four_host_manifest_parity",
                    "severity": "error",
                    "path": rel,
                    "message": f"{host} manifest name must be 'aquarium', got {name!r}",
                }
            )
        if not isinstance(version, str) or not version.strip():
            parse_errors = True
            findings.append(
                {
                    "check": "four_host_manifest_parity",
                    "severity": "error",
                    "path": rel,
                    "message": f"{host} manifest version must be a non-empty string",
                }
            )
        else:
            versions.add(version)

    version_parity = not parse_errors and len(versions) == 1
    if not parse_errors and len(versions) > 1:
        findings.append(
            {
                "check": "four_host_manifest_parity",
                "severity": "error",
                "path": "plugins/aquarium",
                "message": f"four host manifests disagree on version: {sorted(versions)}",
            }
        )

    ok = not parse_errors and all_names_aquarium and version_parity
    return {
        "status": "ok" if ok else "findings",
        "manifests": manifests,
        "name_parity": all_names_aquarium and not parse_errors,
        "version_parity": version_parity,
        "version": next(iter(versions)) if version_parity else None,
    }


def check_agents_md_byte_budget(
    repo_root: Path, findings: list[dict[str, Any]]
) -> dict[str, Any]:
    path = safe_repo_path(repo_root, "AGENTS.md")
    if not path.is_file():
        findings.append(
            {
                "check": "agents_md_byte_budget",
                "severity": "error",
                "path": "AGENTS.md",
                "message": "AGENTS.md is missing",
            }
        )
        return {
            "status": "findings",
            "path": "AGENTS.md",
            "present": False,
            "bytes": None,
            "limit_bytes": MAX_AGENTS_MD_BYTES,
            "remaining_bytes": None,
            "within_budget": False,
        }

    raw = _read_bytes(path, "AGENTS.md")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        findings.append(
            {
                "check": "agents_md_byte_budget",
                "severity": "error",
                "path": "AGENTS.md",
                "message": "AGENTS.md is not valid UTF-8",
            }
        )
        return {
            "status": "findings",
            "path": "AGENTS.md",
            "present": True,
            "bytes": len(raw),
            "limit_bytes": MAX_AGENTS_MD_BYTES,
            "remaining_bytes": MAX_AGENTS_MD_BYTES - len(raw),
            "within_budget": False,
        }

    size = len(raw)
    within = size <= MAX_AGENTS_MD_BYTES
    if not within:
        findings.append(
            {
                "check": "agents_md_byte_budget",
                "severity": "error",
                "path": "AGENTS.md",
                "message": (
                    f"AGENTS.md is {size} UTF-8 bytes, exceeding "
                    f"{MAX_AGENTS_MD_BYTES}-byte ceiling"
                ),
            }
        )
    return {
        "status": "ok" if within else "findings",
        "path": "AGENTS.md",
        "present": True,
        "bytes": size,
        "limit_bytes": MAX_AGENTS_MD_BYTES,
        "remaining_bytes": MAX_AGENTS_MD_BYTES - size,
        "within_budget": within,
    }


def check_skill_budgets(
    repo_root: Path, findings: list[dict[str, Any]]
) -> dict[str, Any]:
    skills_dir = safe_repo_path(repo_root, "plugins/aquarium/skills")
    if not skills_dir.is_dir():
        findings.append(
            {
                "check": "skill_budgets",
                "severity": "error",
                "path": "plugins/aquarium/skills",
                "message": "plugins/aquarium/skills directory is missing",
            }
        )
        return {
            "status": "findings",
            "skill_count": 0,
            "body_limit_bytes": MAX_SKILL_BODY_BYTES,
            "description_limit_chars": MAX_SKILL_DESCRIPTION_CHARS,
            "zcode_listing_truncation_chars": ZCODE_LISTING_TRUNCATION_CHARS,
            "combined_plugin_description_chars": 0,
            "zcode_metadata_budget_chars": ZCODE_METADATA_BUDGET_CHARS,
            "zcode_metadata_budget_metric_scope": "partial_advisory_plugin_only",
            "zcode_metadata_budget_note": (
                "Partial advisory metric covering Aquarium plugin skills only; "
                "ZCode's 20,000-char skills.metadataBudget also includes "
                "user-local ~/.agents/skills/ and ~/.zcode/skills/."
            ),
            "zcode_listing_truncated_skills": [],
            "skills": [],
        }

    entries: list[dict[str, Any]] = []
    truncated_skills: list[str] = []
    combined_desc_chars = 0
    has_errors = False

    skill_dirs = [
        entry
        for entry in _iter_dir(skills_dir, "plugins/aquarium/skills")
        if entry.is_dir() or entry.is_symlink()
    ]
    for skill_dir in skill_dirs:
        rel_dir = f"plugins/aquarium/skills/{skill_dir.name}"
        checked_dir = safe_repo_path(repo_root, rel_dir)
        if not checked_dir.is_dir():
            continue
        rel_skill = f"{rel_dir}/SKILL.md"
        skill_path = safe_repo_path(repo_root, rel_skill)
        if not skill_path.is_file():
            has_errors = True
            findings.append(
                {
                    "check": "skill_budgets",
                    "severity": "error",
                    "path": rel_skill,
                    "message": f"missing SKILL.md for skill {skill_dir.name}",
                }
            )
            continue

        text = _read_text(skill_path, rel_skill)
        meta, body = parse_skill_frontmatter(text)
        body_bytes = len(body.encode("utf-8"))
        if meta is None:
            has_errors = True
            findings.append(
                {
                    "check": "skill_budgets",
                    "severity": "error",
                    "path": rel_skill,
                    "message": f"missing YAML frontmatter in {rel_skill}",
                }
            )
            entries.append(
                {
                    "skill": skill_dir.name,
                    "path": rel_skill,
                    "body_bytes": body_bytes,
                    "body_within_budget": body_bytes < MAX_SKILL_BODY_BYTES,
                    "description_chars": 0,
                    "description_within_budget": False,
                    "zcode_listing_truncation_advisory": False,
                    "disable_model_invocation": False,
                }
            )
            continue

        description = meta.get("description")
        desc_str = description if isinstance(description, str) else ""
        desc_chars = len(desc_str)
        combined_desc_chars += desc_chars
        body_ok = body_bytes < MAX_SKILL_BODY_BYTES
        desc_ok = bool(desc_str.strip()) and desc_chars <= MAX_SKILL_DESCRIPTION_CHARS
        zcode_truncated = desc_chars > ZCODE_LISTING_TRUNCATION_CHARS
        if zcode_truncated:
            truncated_skills.append(skill_dir.name)

        if not body_ok:
            has_errors = True
            findings.append(
                {
                    "check": "skill_budgets",
                    "severity": "error",
                    "path": rel_skill,
                    "message": (
                        f"{skill_dir.name} body is {body_bytes} decimal bytes "
                        f"(must be < {MAX_SKILL_BODY_BYTES})"
                    ),
                }
            )
        if not desc_ok:
            has_errors = True
            findings.append(
                {
                    "check": "skill_budgets",
                    "severity": "error",
                    "path": rel_skill,
                    "message": (
                        f"{skill_dir.name} description is invalid or exceeds "
                        f"{MAX_SKILL_DESCRIPTION_CHARS} chars ({desc_chars})"
                    ),
                }
            )

        entries.append(
            {
                "skill": skill_dir.name,
                "path": rel_skill,
                "body_bytes": body_bytes,
                "body_within_budget": body_ok,
                "description_chars": desc_chars,
                "description_within_budget": desc_ok,
                "zcode_listing_truncation_advisory": zcode_truncated,
                "disable_model_invocation": meta.get("disable-model-invocation")
                is True,
            }
        )

    if combined_desc_chars > ZCODE_METADATA_BUDGET_CHARS:
        findings.append(
            {
                "check": "skill_budgets",
                "severity": "advisory",
                "path": "plugins/aquarium/skills",
                "message": (
                    f"combined plugin skill description chars ({combined_desc_chars}) "
                    f"exceed ZCode metadata budget ({ZCODE_METADATA_BUDGET_CHARS})"
                ),
            }
        )

    return {
        "status": "ok" if not has_errors else "findings",
        "skill_count": len(entries),
        "body_limit_bytes": MAX_SKILL_BODY_BYTES,
        "description_limit_chars": MAX_SKILL_DESCRIPTION_CHARS,
        "zcode_listing_truncation_chars": ZCODE_LISTING_TRUNCATION_CHARS,
        "combined_plugin_description_chars": combined_desc_chars,
        "zcode_metadata_budget_chars": ZCODE_METADATA_BUDGET_CHARS,
        "zcode_metadata_budget_metric_scope": "partial_advisory_plugin_only",
        "zcode_metadata_budget_note": (
            "Partial advisory metric covering Aquarium plugin skills only; "
            "ZCode's 20,000-char skills.metadataBudget also includes "
            "user-local ~/.agents/skills/ and ~/.zcode/skills/."
        ),
        "zcode_listing_truncated_skills": sorted(truncated_skills),
        "skills": entries,
    }


def _scan_schema_ids(
    repo_root: Path, rel_path: str, pattern: re.Pattern[str]
) -> tuple[bool, list[str]]:
    target = safe_repo_path(repo_root, rel_path)
    if not target.is_file():
        return False, []
    text = _read_text(target, rel_path)
    return True, sorted(set(pattern.findall(text)))


def check_schema_version_consistency(
    repo_root: Path,
    ast_constants: dict[str, dict[str, Any]],
    findings: list[dict[str, Any]],
) -> dict[str, Any]:
    expected_local = ast_constants["inspect_tools"].get("SCHEMA_VERSION", "unknown")
    expected_global = ast_constants["inspect_global_tools"].get(
        "SCHEMA_VERSION", "unknown"
    )
    has_errors = False
    targets: dict[str, dict[str, Any]] = {}

    exact_checks = (
        (
            "dev_setup_skill",
            "plugins/aquarium/skills/dev-setup/SKILL.md",
            LOCAL_SCHEMA_RE,
            expected_local,
        ),
        (
            "dev_setup_global_skill",
            "plugins/aquarium/skills/dev-setup-global/SKILL.md",
            GLOBAL_SCHEMA_RE,
            expected_global,
        ),
        (
            "host_companions_reference",
            "plugins/aquarium/skills/dev-setup-global/references/host-companions.md",
            GLOBAL_SCHEMA_RE,
            expected_global,
        ),
        (
            "production_status_reference",
            "plugins/aquarium/references/production-status.md",
            GLOBAL_SCHEMA_RE,
            expected_global,
        ),
    )

    for key, rel, pattern, expected in exact_checks:
        present, observed = _scan_schema_ids(repo_root, rel, pattern)
        if expected == "unknown":
            has_errors = True
            findings.append(
                {
                    "check": "schema_version_consistency",
                    "severity": "error",
                    "path": rel,
                    "message": (
                        f"cannot verify schema consistency for {rel}: "
                        "expected schema constant is 'unknown'"
                    ),
                }
            )
            targets[key] = {
                "path": rel,
                "present": present,
                "expected": "unknown",
                "observed": observed,
                "status": "unverifiable",
            }
            continue
        if not present:
            has_errors = True
            findings.append(
                {
                    "check": "schema_version_consistency",
                    "severity": "error",
                    "path": rel,
                    "message": f"expected schema reference file is missing: {rel}",
                }
            )
            targets[key] = {
                "path": rel,
                "present": False,
                "expected": expected,
                "observed": [],
                "status": "findings",
            }
            continue

        mismatched = [item for item in observed if item != expected]
        missing_expected = expected not in observed
        ok = not mismatched and not missing_expected
        if not ok:
            has_errors = True
            findings.append(
                {
                    "check": "schema_version_consistency",
                    "severity": "error",
                    "path": rel,
                    "message": (
                        f"schema drift in {rel}: expected {expected!r}, "
                        f"observed {observed!r}"
                    ),
                }
            )
        targets[key] = {
            "path": rel,
            "present": True,
            "expected": expected,
            "observed": observed,
            "status": "ok" if ok else "findings",
        }

    # If host-companions.md mentions any local schema IDs, verify they match expected_local.
    hc_rel = "plugins/aquarium/skills/dev-setup-global/references/host-companions.md"
    hc_present, hc_local_observed = _scan_schema_ids(repo_root, hc_rel, LOCAL_SCHEMA_RE)
    if hc_present and hc_local_observed:
        if expected_local == "unknown":
            has_errors = True
            findings.append(
                {
                    "check": "schema_version_consistency",
                    "severity": "error",
                    "path": hc_rel,
                    "message": (
                        f"cannot verify local schema consistency in {hc_rel}: "
                        "expected local schema constant is 'unknown'"
                    ),
                }
            )
            targets["host_companions_local_schema"] = {
                "path": hc_rel,
                "present": True,
                "expected": "unknown",
                "observed": hc_local_observed,
                "status": "unverifiable",
            }
        else:
            mismatched_local = [
                item for item in hc_local_observed if item != expected_local
            ]
            if mismatched_local:
                has_errors = True
                findings.append(
                    {
                        "check": "schema_version_consistency",
                        "severity": "error",
                        "path": hc_rel,
                        "message": (
                            f"local schema drift in {hc_rel}: expected {expected_local!r}, "
                            f"observed {hc_local_observed!r}"
                        ),
                    }
                )
            targets["host_companions_local_schema"] = {
                "path": hc_rel,
                "present": True,
                "expected": expected_local,
                "observed": hc_local_observed,
                "status": "ok" if not mismatched_local else "findings",
            }

    # Check set membership in tests/vm/recipes/mulgae_adoption.py where historical
    # schemas (.v9-.v13) are intentionally admitted alongside the active schema.
    mulgae_rel = "tests/vm/recipes/mulgae_adoption.py"
    mulgae_present, mulgae_observed = _scan_schema_ids(
        repo_root, mulgae_rel, GLOBAL_SCHEMA_RE
    )
    if expected_global == "unknown":
        has_errors = True
        findings.append(
            {
                "check": "schema_version_consistency",
                "severity": "error",
                "path": mulgae_rel,
                "message": (
                    f"cannot verify admitted global schema set in {mulgae_rel}: "
                    "expected global schema constant is 'unknown'"
                ),
            }
        )
        targets["mulgae_adoption_set_membership"] = {
            "path": mulgae_rel,
            "present": mulgae_present,
            "expected_member": "unknown",
            "admitted_set": mulgae_observed,
            "member_present": None,
            "status": "unverifiable",
        }
    elif not mulgae_present:
        has_errors = True
        findings.append(
            {
                "check": "schema_version_consistency",
                "severity": "error",
                "path": mulgae_rel,
                "message": f"expected schema reference file is missing: {mulgae_rel}",
            }
        )
        targets["mulgae_adoption_set_membership"] = {
            "path": mulgae_rel,
            "present": False,
            "expected_member": expected_global,
            "admitted_set": [],
            "member_present": False,
            "status": "absent",
        }
    else:
        member_present = expected_global in mulgae_observed
        if not member_present:
            has_errors = True
            findings.append(
                {
                    "check": "schema_version_consistency",
                    "severity": "error",
                    "path": mulgae_rel,
                    "message": (
                        f"active global schema {expected_global!r} is missing from "
                        f"admitted schema set in {mulgae_rel}: {mulgae_observed!r}"
                    ),
                }
            )
        targets["mulgae_adoption_set_membership"] = {
            "path": mulgae_rel,
            "present": True,
            "expected_member": expected_global,
            "admitted_set": mulgae_observed,
            "member_present": member_present,
            "status": "ok" if member_present else "findings",
        }

    return {
        "status": "ok" if not has_errors else "findings",
        "expected_local_schema": expected_local,
        "expected_global_schema": expected_global,
        "targets": targets,
    }


def check_trusted_skills_count_references(
    repo_root: Path, ast_constants: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    ast_count = ast_constants["inspect_tools"].get(
        "CANONICAL_TRUSTED_SKILLS_COUNT", "unknown"
    )
    advisory_locations: list[dict[str, Any]] = []
    for rel in TRUSTED_SKILL_HINT_FILES:
        target = safe_repo_path(repo_root, rel)
        if not target.is_file():
            continue
        lines = _read_text(target, rel).splitlines()
        for line_no, line in enumerate(lines, start=1):
            counts = [int(match) for match in TRUSTED_COUNT_HINT_RE.findall(line)]
            if not counts:
                continue
            matches_ast = (
                all(count == ast_count for count in counts)
                if isinstance(ast_count, int)
                else None
            )
            advisory_locations.append(
                {
                    "path": rel,
                    "line": line_no,
                    "observed_counts": counts,
                    "matches_ast_count": matches_ast,
                }
            )

    return {
        "status": "ok",
        "advisory_only": True,
        "canonical_trusted_skills_count": ast_count,
        "advisory_locations": advisory_locations,
    }


def _resolve_head_commit(repo_root: Path) -> str | None:
    """Resolve HEAD to a commit SHA, returning None only for a truly unborn HEAD."""
    head = _run_git(repo_root, ["rev-parse", "--verify", "--quiet", "HEAD^{commit}"])
    if head.returncode == 0:
        resolved = _decode_utf8(head.stdout, context="git rev-parse HEAD").strip()
        if not GIT_COMMIT_SHA_RE.fullmatch(resolved):
            raise AuditError("git_command_failed", "HEAD is corrupt or invalid")
        return resolved
    if head.returncode != 1:
        raise AuditError("git_command_failed", "HEAD is corrupt or invalid")

    sym = _run_git(repo_root, ["symbolic-ref", "-q", "HEAD"])
    if sym.returncode != 0:
        raise AuditError("git_command_failed", "HEAD is corrupt or invalid")
    target_ref = _decode_utf8(sym.stdout, context="git symbolic-ref HEAD").strip()
    if not target_ref.startswith("refs/heads/"):
        raise AuditError("git_command_failed", "HEAD is corrupt or invalid")

    ref_check = _run_git(repo_root, ["rev-parse", "--verify", "--quiet", target_ref])
    if ref_check.returncode != 1 or ref_check.stderr:
        raise AuditError("git_command_failed", "HEAD is corrupt or invalid")
    for_each = _run_git(repo_root, ["for-each-ref", target_ref])
    if for_each.returncode != 0 or for_each.stdout.strip():
        raise AuditError("git_command_failed", "HEAD is corrupt or invalid")
    return None


def check_ignored_runtime_leakage(
    repo_root: Path, findings: list[dict[str, Any]]
) -> dict[str, Any]:
    ls_res = _run_git(repo_root, ["ls-files", "-ci", "--exclude-standard", "-z"])
    if ls_res.returncode != 0:
        raise AuditError(
            "git_command_failed", "git ls-files -ci --exclude-standard failed"
        )

    tracked_ignored = sorted(
        set(_parse_nul_paths(ls_res.stdout, context="git ls-files -ci"))
    )

    head_commit = _resolve_head_commit(repo_root)
    if head_commit is not None:
        staged_res = _run_git(
            repo_root,
            [
                "diff-index",
                "--cached",
                "--name-only",
                "-z",
                "--diff-filter=AM",
                head_commit,
                "--",
            ],
        )
        if staged_res.returncode != 0:
            raise AuditError(
                "git_command_failed", "git diff-index --cached failed for HEAD"
            )
        staged_paths = _parse_nul_paths(
            staged_res.stdout, context="git diff-index --cached"
        )
    else:
        stage_res = _run_git(repo_root, ["ls-files", "--stage", "-z"])
        if stage_res.returncode != 0:
            raise AuditError("git_command_failed", "git ls-files --stage failed")
        staged_paths = _parse_ls_files_stage(stage_res.stdout)

    staged_ignored: list[str] = []
    if staged_paths:
        # `git check-ignore` rejects GIT_LITERAL_PATHSPECS=1; prefixing repo-relative
        # paths with "./" neutralizes leading pathspec magic (e.g. ":(bad", ":?foo").
        staged_stdin = b"\0".join(f"./{path}".encode() for path in staged_paths) + b"\0"
        ignore_res = _run_git(
            repo_root,
            ["check-ignore", "--no-index", "--stdin", "-z"],
            stdin_bytes=staged_stdin,
            literal_pathspecs=False,
        )
        # git check-ignore exits 0 when matches exist, 1 when none match.
        if ignore_res.returncode not in {0, 1}:
            raise AuditError("git_command_failed", "git check-ignore failed")
        if ignore_res.returncode == 0:
            staged_ignored = sorted(
                {
                    item.removeprefix("./")
                    for item in _parse_nul_paths(
                        ignore_res.stdout, context="git check-ignore"
                    )
                }
            )

    leaked = sorted(set(tracked_ignored) | set(staged_ignored))
    for rel in leaked:
        findings.append(
            {
                "check": "ignored_runtime_leakage",
                "severity": "error",
                "path": rel,
                "message": f"ignored runtime or cache file is tracked/staged in Git: {rel}",
            }
        )

    return {
        "status": "ok" if not leaked else "findings",
        "tracked_ignored_files": tracked_ignored,
        "staged_ignored_files": staged_ignored,
        "leaked_files": leaked,
    }


def build_tool_touchpoints(tool: str) -> dict[str, tuple[str, ...]]:
    specific = TOOL_SPECIFIC_TOUCHPOINTS[tool]

    def _merge(base: tuple[str, ...], extra: tuple[str, ...]) -> tuple[str, ...]:
        seen: set[str] = set()
        merged: list[str] = []
        for item in (*base, *extra):
            if item not in seen:
                seen.add(item)
                merged.append(item)
        return tuple(merged)

    return {
        "inspectors": _merge(BASE_INSPECTORS, specific["inspectors"]),
        "contracts_and_skills": _merge(
            BASE_CONTRACTS_AND_SKILLS, specific["contracts_and_skills"]
        ),
        "canonical_and_public_docs": _merge(
            BASE_CANONICAL_AND_PUBLIC_DOCS, specific["canonical_and_public_docs"]
        ),
        "tests_and_compat": _merge(BASE_TESTS_AND_COMPAT, specific["tests_and_compat"]),
        "vm_suites": specific["vm_suites"],
    }


def _resolve_base_ref(repo_root: Path, base_ref: str) -> str:
    verify = _run_git(
        repo_root, ["rev-parse", "--verify", "--quiet", f"{base_ref}^{{commit}}"]
    )
    if verify.returncode != 0:
        raise AuditError(
            "invalid_base_ref",
            f"--base-ref does not resolve to a commit: {base_ref}",
        )
    resolved = _decode_utf8(verify.stdout, context="git rev-parse --verify").strip()
    if not GIT_COMMIT_SHA_RE.fullmatch(resolved):
        raise AuditError(
            "invalid_base_ref",
            f"--base-ref resolved to an invalid commit SHA: {base_ref}",
        )
    return resolved


def _collect_worktree_modified_files(repo_root: Path) -> set[str]:
    wt_res = _run_git(
        repo_root,
        [
            "status",
            "--porcelain=v1",
            "-z",
            "-uno",
            "--no-renames",
            "--ignore-submodules=dirty",
            "--",
        ],
    )
    if wt_res.returncode != 0:
        raise AuditError("git_command_failed", "git status --porcelain=v1 failed")
    return set(_parse_porcelain_worktree_modified(wt_res.stdout))


def _collect_changed_files(
    repo_root: Path, base_ref: str | None, resolved_base_ref: str | None = None
) -> tuple[str | None, set[str]]:
    changed: set[str] = set()
    resolved_ref: str | None = resolved_base_ref
    if base_ref is not None:
        if resolved_ref is None:
            resolved_ref = _resolve_base_ref(repo_root, base_ref)
        diff_res = _run_git(
            repo_root,
            ["diff-index", "--cached", "--name-only", "-z", resolved_ref, "--"],
        )
        if diff_res.returncode != 0:
            raise AuditError(
                "git_command_failed",
                f"git diff-index --cached failed for --base-ref: {base_ref}",
            )
        changed.update(
            _parse_nul_paths(diff_res.stdout, context="git diff-index --cached")
        )
    else:
        resolved_ref = _resolve_head_commit(repo_root)
        if resolved_ref is not None:
            diff_res = _run_git(
                repo_root,
                ["diff-index", "--cached", "--name-only", "-z", resolved_ref, "--"],
            )
            if diff_res.returncode != 0:
                raise AuditError(
                    "git_command_failed", "git diff-index --cached failed for HEAD"
                )
            changed.update(
                _parse_nul_paths(diff_res.stdout, context="git diff-index --cached")
            )
        else:
            stage_res = _run_git(repo_root, ["ls-files", "--stage", "-z"])
            if stage_res.returncode != 0:
                raise AuditError("git_command_failed", "git ls-files --stage failed")
            changed.update(_parse_ls_files_stage(stage_res.stdout))

    changed.update(_collect_worktree_modified_files(repo_root))

    untracked = _run_git(
        repo_root, ["ls-files", "--others", "--exclude-standard", "-z"]
    )
    if untracked.returncode != 0:
        raise AuditError(
            "git_command_failed", "git ls-files --others --exclude-standard failed"
        )
    changed.update(_parse_nul_paths(untracked.stdout, context="git ls-files --others"))
    return resolved_ref, changed


def check_touchpoint_coverage(
    repo_root: Path, tool: str, mode: str, base_ref: str | None
) -> dict[str, Any]:
    resolved_base_ref = (
        _resolve_base_ref(repo_root, base_ref) if base_ref is not None else None
    )
    touchpoints = build_tool_touchpoints(tool)
    if mode != "post-change":
        categories_baseline: dict[str, list[dict[str, str]]] = {}
        for category, paths in touchpoints.items():
            items = []
            for rel in paths:
                target = safe_repo_path(repo_root, rel)
                items.append(
                    {"path": rel, "state": "present" if target.is_file() else "absent"}
                )
            categories_baseline[category] = items
        return {
            "status": "skipped",
            "reason": "baseline_mode",
            "base_ref": base_ref,
            "categories": categories_baseline,
        }

    resolved_ref, changed_files = _collect_changed_files(
        repo_root, base_ref, resolved_base_ref
    )
    categories: dict[str, dict[str, Any]] = {}
    for category, paths in touchpoints.items():
        rows: list[dict[str, str]] = []
        counts = {"changed": 0, "unchanged": 0, "absent": 0}
        for rel in paths:
            target = safe_repo_path(repo_root, rel)
            if not target.is_file():
                state = "absent"
            elif rel in changed_files:
                state = "changed"
            else:
                state = "unchanged"
            counts[state] += 1
            rows.append({"path": rel, "state": state})
        categories[category] = {
            "counts": counts,
            "files": rows,
        }

    return {
        "status": "ok",
        "base_ref": base_ref or "HEAD",
        "resolved_base_commit": resolved_ref,
        "changed_files_total": len(changed_files),
        "categories": categories,
    }


def _iter_active_roadmap_lines(text: str) -> list[tuple[int, str]]:
    """Yield (1-based line_no, line) from active (non-Completed/Cancelled) roadmap sections."""
    lines = text.splitlines()
    # Identify each ## EPIC-... heading and whether its status is Completed or Cancelled.
    heading_indices = [
        idx for idx, line in enumerate(lines) if line.startswith("## EPIC-")
    ]
    inactive_sections: set[int] = set()
    for pos, start in enumerate(heading_indices):
        end = heading_indices[pos + 1] if pos + 1 < len(heading_indices) else len(lines)
        for line in lines[start:end]:
            if line.startswith("**Status:**"):
                if re.search(r"\*\*Status:\*\*\s*`?(?:Completed|Cancelled)`?", line):
                    inactive_sections.add(start)
                break

    active: list[tuple[int, str]] = []
    in_inactive_section = False
    for idx, line in enumerate(lines):
        if line.startswith("## EPIC-"):
            in_inactive_section = idx in inactive_sections
        if in_inactive_section:
            continue
        if line.lstrip().startswith("|") and re.search(
            r"\|\s*`?(?:Completed|Cancelled)`?\s*\|", line
        ):
            continue
        active.append((idx + 1, line))
    return active


def check_stale_reference_scan(
    repo_root: Path,
    tool: str,
    *,
    previous_version: str | None,
    previous_global_schema: str | None,
    previous_local_schema: str | None,
    findings: list[dict[str, Any]],
) -> dict[str, Any]:
    token_specs: list[tuple[str, str, re.Pattern[str]]] = []
    version_boundary_end = r"(?!(?:[0-9A-Za-z]|\.[0-9]))"
    schema_boundary_end = r"(?!(?:[0-9A-Za-z_-]|\.[0-9A-Za-z]))"
    if previous_version is not None:
        token_specs.append(
            (
                previous_version,
                "version",
                re.compile(
                    rf"(?<![0-9A-Za-z.])v?{re.escape(previous_version)}{version_boundary_end}"
                ),
            )
        )
        semver_tuple = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", previous_version)
        if semver_tuple is not None:
            major, minor, patch = semver_tuple.groups()
            token_specs.append(
                (
                    f"({major}, {minor}, {patch})",
                    "version",
                    re.compile(rf"\(\s*{major}\s*,\s*{minor}\s*,\s*{patch}\s*,?\s*\)"),
                )
            )
    if previous_global_schema is not None:
        token_specs.append(
            (
                previous_global_schema,
                "schema",
                re.compile(
                    rf"(?<![0-9A-Za-z._-]){re.escape(previous_global_schema)}{schema_boundary_end}"
                ),
            )
        )
    if previous_local_schema is not None:
        token_specs.append(
            (
                previous_local_schema,
                "schema",
                re.compile(
                    rf"(?<![0-9A-Za-z._-]){re.escape(previous_local_schema)}{schema_boundary_end}"
                ),
            )
        )

    excluded_paths = [
        "CHANGELOG.md",
        "docs/architecture-decision-records/",
        "docs/roadmap/README.md (completed/cancelled sections)",
        "docs/roadmap/archive/",
        "tests/vm/recipes/mulgae_adoption.py (schema tokens)",
    ]
    if not token_specs:
        return {
            "status": "skipped",
            "reason": "no_previous_tokens_requested",
            "tokens": [],
            "excluded_paths": excluded_paths,
            "matches": [],
        }

    touchpoints = build_tool_touchpoints(tool)
    candidates: list[str] = []
    seen: set[str] = set()
    for category_paths in touchpoints.values():
        for rel in category_paths:
            if rel == "CHANGELOG.md" or rel.startswith(
                ("docs/architecture-decision-records/", "docs/roadmap/archive/")
            ):
                continue
            if rel not in seen:
                seen.add(rel)
                candidates.append(rel)
    if "docs/roadmap/README.md" not in seen:
        candidates.append("docs/roadmap/README.md")

    matches: list[dict[str, Any]] = []
    for rel in candidates:
        target = safe_repo_path(repo_root, rel)
        if not target.is_file():
            continue
        text = _read_text(target, rel)
        if rel == "docs/roadmap/README.md":
            numbered_lines = _iter_active_roadmap_lines(text)
        else:
            numbered_lines = list(enumerate(text.splitlines(), start=1))
        for line_no, line in numbered_lines:
            for label, kind, pattern in token_specs:
                if kind == "schema" and rel == "tests/vm/recipes/mulgae_adoption.py":
                    continue
                for found in pattern.finditer(line):
                    match_entry = {
                        "path": rel,
                        "line": line_no,
                        "token": found.group(0),
                    }
                    matches.append(match_entry)
                    findings.append(
                        {
                            "check": "stale_reference_scan",
                            "severity": "error",
                            "path": rel,
                            "line": line_no,
                            "token": found.group(0),
                            "message": (
                                f"stale reference {found.group(0)!r} "
                                f"(target {label!r}) found at {rel}:{line_no}"
                            ),
                        }
                    )

    return {
        "status": "ok" if not matches else "findings",
        "tokens": [label for label, _, _ in token_specs],
        "excluded_paths": excluded_paths,
        "matches": matches,
    }


def run_audit(argv: list[str] | None = None) -> tuple[int, dict[str, Any]]:
    parser = JsonArgumentParser(
        prog="audit_tool_adoption.py",
        description=__doc__,
    )
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--mode", default="baseline")
    parser.add_argument("--base-ref", default=None)
    parser.add_argument("--previous-version", default=None)
    parser.add_argument("--previous-global-schema", default=None)
    parser.add_argument("--previous-local-schema", default=None)

    try:
        args = parser.parse_args(argv)
        if args.tool not in SUPPORTED_TOOLS:
            raise AuditError(
                "unsupported_tool",
                f"unsupported tool {args.tool!r}; expected one of: {', '.join(SUPPORTED_TOOLS)}",
            )
        if args.mode not in SUPPORTED_MODES:
            raise AuditError(
                "invalid_arguments",
                f"invalid --mode {args.mode!r}; expected one of: {', '.join(SUPPORTED_MODES)}",
            )
        base_ref = (
            _validate_base_ref(args.base_ref) if args.base_ref is not None else None
        )
        prev_version = (
            _normalize_previous_version(args.previous_version)
            if args.previous_version is not None
            else None
        )
        prev_global_schema = (
            _normalize_previous_schema(args.previous_global_schema, kind="global")
            if args.previous_global_schema is not None
            else None
        )
        prev_local_schema = (
            _normalize_previous_schema(args.previous_local_schema, kind="local")
            if args.previous_local_schema is not None
            else None
        )

        repo_root = resolve_repository_root(args.repository)
        script_path = Path(__file__).resolve()
        expected_local = (
            repo_root
            / "plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py"
        ).resolve(strict=False)
        auditor_origin = {
            "script_path": str(script_path),
            "kind": (
                "checkout_local"
                if script_path == expected_local
                else "external_or_installed"
            ),
        }

        ast_constants = collect_ast_constants(repo_root)
        roadmap = scan_roadmap(repo_root)
        findings: list[dict[str, Any]] = []

        checks = {
            "four_host_manifest_parity": check_four_host_manifest_parity(
                repo_root, findings
            ),
            "agents_md_byte_budget": check_agents_md_byte_budget(repo_root, findings),
            "skill_budgets": check_skill_budgets(repo_root, findings),
            "schema_version_consistency": check_schema_version_consistency(
                repo_root, ast_constants, findings
            ),
            "trusted_skills_count_references": check_trusted_skills_count_references(
                repo_root, ast_constants
            ),
            "ignored_runtime_leakage": check_ignored_runtime_leakage(
                repo_root, findings
            ),
            "touchpoint_coverage": check_touchpoint_coverage(
                repo_root, args.tool, args.mode, base_ref
            ),
            "stale_reference_scan": check_stale_reference_scan(
                repo_root,
                args.tool,
                previous_version=prev_version,
                previous_global_schema=prev_global_schema,
                previous_local_schema=prev_local_schema,
                findings=findings,
            ),
        }

        status = (
            "findings"
            if any(item.get("severity") != "advisory" for item in findings)
            else "ok"
        )
        report = {
            "schema_version": SCHEMA_VERSION,
            "status": status,
            "auditor_origin": auditor_origin,
            "tool": args.tool,
            "mode": args.mode,
            "repository": str(repo_root),
            "ast_constants": ast_constants,
            "roadmap": roadmap,
            "checks": checks,
            "findings": findings,
        }
        json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False)
        return 0, report
    except AuditError as error:
        return 2, {
            "schema_version": SCHEMA_VERSION,
            "error": {
                "code": error.code,
                "message": error.message,
            },
        }
    except UnicodeError as error:
        return 2, {
            "schema_version": SCHEMA_VERSION,
            "error": {
                "code": "invalid_utf8",
                "message": f"UTF-8 decoding failed: {error}",
            },
        }
    except (ValueError, TypeError, RecursionError, MemoryError) as error:
        return 2, {
            "schema_version": SCHEMA_VERSION,
            "error": {
                "code": "invalid_input",
                "message": f"input parsing or validation failed: {error}",
            },
        }
    except subprocess.SubprocessError as error:
        return 2, {
            "schema_version": SCHEMA_VERSION,
            "error": {
                "code": "git_command_failed",
                "message": f"subprocess failed: {error}",
            },
        }
    except OSError as error:
        return 2, {
            "schema_version": SCHEMA_VERSION,
            "error": {
                "code": "io_error",
                "message": f"filesystem I/O error: {error}",
            },
        }


def main(argv: list[str] | None = None) -> int:
    code, payload = run_audit(argv)
    try:
        rendered = json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False)
    except (ValueError, RecursionError, MemoryError, TypeError) as error:
        code = 2
        rendered = json.dumps(
            {
                "schema_version": SCHEMA_VERSION,
                "error": {
                    "code": "invalid_input",
                    "message": f"output serialization failed: {error}",
                },
            },
            indent=2,
            ensure_ascii=True,
            allow_nan=False,
        )
    print(rendered)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
