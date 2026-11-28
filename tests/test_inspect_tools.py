from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
GLOBAL_SCRIPT_DIRECTORY = ROOT / "plugins/aquarium/skills/dev-setup-global/scripts"
sys.path.insert(0, str(GLOBAL_SCRIPT_DIRECTORY))
SCRIPT = ROOT / "plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py"
GLOBAL_SCRIPT = (
    ROOT / "plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py"
)
MULGAE_MCP_FIXTURES = ROOT / "tests/fixtures/codex-mcp-get-mulgae.json"
TASK_V14_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-task-v14.yaml"
TASK_V15_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-task-v15.yaml"
TASK_V16_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-task-v16.yaml"
TASK_V17_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-task-v17.yaml"
TASK_V21_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-task-v21.yaml"
GOAL_V18_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-goal-v18.yaml"
GOAL_V19_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-goal-v19.yaml"
GOAL_V23_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-goal-v23.yaml"
GOAL_V24_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-goal-v24.yaml"
VALIDATION_V17_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-validation-v17.yaml"
VALIDATION_V18_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-validation-v18.yaml"
VALIDATION_V22_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-validation-v22.yaml"
VALIDATION_V23_PROCEDURE_FIXTURE = ROOT / "tests/fixtures/aquarium-validation-v23.yaml"
# macOS may delay first execution of freshly written fixture binaries while
# performing local trust checks. Timeout-specific tests pass shorter values.
NORMAL_PROBE_TIMEOUT_SECONDS = 30.0
SORAGE_CONFIG = (ROOT / "tests/fixtures/sorage-v0.1.2-config.yaml").read_text(
    encoding="utf-8"
)

sys.path.insert(0, str(SCRIPT.parent))

import inspect_tools


class InspectToolsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary_directory.name)
        self.repository = self.base / "repository"
        self.bin_directory = self.base / "bin"
        self.home = self.base / "home"
        self.codex_home = self.base / "codex"
        self.repository.mkdir()
        self.bin_directory.mkdir()
        self.home.mkdir()
        self.codex_home.mkdir()
        self.environment = os.environ.copy()
        self.environment.update(
            {
                "HOME": str(self.home),
                "CODEX_HOME": str(self.codex_home),
                "PATH": f"{self.bin_directory}:/usr/bin:/bin",
                "HAEPARI_HOME": "",
            }
        )
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test User")
        (self.repository / "tracked.txt").write_text("initial\n", encoding="utf-8")
        self.git("add", "tracked.txt")
        self.git("commit", "--quiet", "-m", "Initial")

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def git(
        self, *arguments: str, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *arguments],
            cwd=self.repository,
            env=self.environment,
            check=check,
            capture_output=True,
            text=True,
        )

    def run_script(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments],
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

    def inspect(
        self,
        repository: Path | None = None,
        timeout_seconds: float = NORMAL_PROBE_TIMEOUT_SECONDS,
        include_podway: bool = False,
        include_sorage: bool = False,
        require_mulgae_mcp: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        arguments = [
            "--repository",
            str(repository or self.repository),
            "--timeout-seconds",
            str(timeout_seconds),
        ]
        if include_podway:
            arguments.append("--include-podway")
        if include_sorage:
            arguments.append("--include-sorage")
        if require_mulgae_mcp:
            arguments.append("--require-mulgae-mcp")
        return self.run_script(*arguments)

    def inspect_global(
        self, timeout_seconds: float = NORMAL_PROBE_TIMEOUT_SECONDS
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(GLOBAL_SCRIPT),
                "--repository",
                str(self.repository),
                "--timeout-seconds",
                str(timeout_seconds),
            ],
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

    def inspect_ouroboros_probe(
        self, timeout_seconds: float = 30.0
    ) -> subprocess.CompletedProcess[str]:
        # Exercise the shared launcher/doctor leaf; global v2 aggregation has its
        # own multi-home tests in test_inspect_global_tools.py.
        code = (
            "import json, sys; from pathlib import Path; "
            "sys.path.insert(0, sys.argv[1]); import inspect_tools; "
            "print(json.dumps({'tools': {'ouroboros': "
            "inspect_tools.inspect_ouroboros(Path('/'), float(sys.argv[2]))}}))"
        )
        return subprocess.run(
            [sys.executable, "-c", code, str(SCRIPT.parent), str(timeout_seconds)],
            env=self.environment,
            capture_output=True,
            text=True,
            check=False,
        )

    def mulgae_mcp_fixture(self, name: str) -> dict[str, object]:
        fixtures = json.loads(MULGAE_MCP_FIXTURES.read_text(encoding="utf-8"))
        replacements = {
            "<mulgae>": str(self.bin_directory / "mulgae"),
            "<repository>": str(self.repository),
            "<wrong-repository>": str(self.base / "wrong-repository"),
            "<wrong-command>": str(self.bin_directory / "wrong-mulgae"),
        }

        def replace(value: object) -> object:
            if isinstance(value, str):
                return replacements.get(value, value)
            if isinstance(value, list):
                return [replace(item) for item in value]
            if isinstance(value, dict):
                return {key: replace(item) for key, item in value.items()}
            return value

        result = replace(fixtures[name])
        self.assertIsInstance(result, dict)
        return result

    def dolgorae_capabilities(self, version: str = "0.1.2") -> dict[str, object]:
        return {
            "dolgorae_version": version,
            "machine_protocol_version": 1,
            "event_protocol_version": 1,
            "rpc_protocol_version": 1,
            "timeline_protocol_version": 1,
            "event_projection_version": 1,
            "grpc_error_detail_version": 1,
            "minimum_rpc_client_version": 1,
            "maximum_rpc_client_version": 1,
            "rpc_descriptor_sha256": "3" * 64,
            "controller_carrier_root": "home/.dolgorae/controller-carriers",
            "controller_credential": {
                "schema_id": "https://dolgorae.local/schema/controller-credential/v1",
                "schema_version": 1,
                "schema_sha256": "1" * 64,
                "accepted_kinds": ["workflow_orchestrator"],
                "capability_byte_length": 32,
                "capability_encoding": "base64url_no_padding",
                "same_uid": True,
                "regular_file": True,
                "symlinks": "forbidden",
                "create_exclusive": True,
                "maximum_file_bytes": 4096,
                "client_descendant_pattern": "<client>/<installation-id>/",
                "normalized_principal": "kind+subject_id_else_kind+instance_id",
                "initial_generation": 1,
            },
            "artifact_bounds": {
                "maximum_artifact_bytes": 33_554_432,
                "maximum_chunk_bytes": 1_048_576,
                "maximum_inline_response_bytes": 1_048_576,
                "digest": "sha256",
                "exact_byte_length": True,
                "visibility_classes": ["observer", "controller_only"],
            },
            "supported_transports": ["machine_cli"],
            "profile_launch_mode": "dolgorae_owned_direct_executable",
            "control_modes": ["managed_agent"],
            "execution_lanes": ["shared_readonly"],
            "lane_capabilities": {
                "shared_readonly": {
                    "writer_support": False,
                    "codex_mode": "plan",
                    "command_execution": "bounded_best_effort",
                }
            },
            "features": {
                name: True
                for name in (
                    "controller_binding",
                    "operator_capability",
                    "operator_controller_reset",
                    "profile_diagnostics",
                    "profile_membership_repair",
                    "profile_server_migration",
                    "worker_controller_revalidation",
                )
            },
            "interactions": {
                "maximum_response_bytes": 1_048_576,
                "maximum_safe_payload_bytes": 8_388_608,
            },
        }

    def write_fake_dolgorae(
        self,
        capabilities: dict[str, object],
        version: str = "0.1.2",
    ) -> tuple[Path, str]:
        executable = self.bin_directory / "dolgorae"
        executable.write_text(
            f"""#!{sys.executable}
import json
import sys
if sys.argv[1:] == ["version", "--json"]:
    print(json.dumps({{"name": "dolgorae", "version": "v{version}"}}))
    raise SystemExit(0)
elif sys.argv[1:] == ["runtime", "capabilities"]:
    data = {capabilities!r}
    command = "runtime.capabilities"
else:
    raise SystemExit(2)
print(json.dumps({{"schema_version": 2, "ok": True, "command": command, "invocation_id": "019d0000-0000-7000-8000-000000000000", "data": data}}))
""",
            encoding="utf-8",
        )
        executable.chmod(0o700)
        return executable, hashlib.sha256(executable.read_bytes()).hexdigest()

    def install_fake_tools(
        self,
        malformed_sanho: bool = False,
        sanho_version: str = "v0.2.10",
        sanho_doctor_warnings: int = 0,
        mulgae_version: str = "v0.1.28",
        mulgae_output_schema: str = "mulgae-command-result.v26",
        mulgae_doctor_schema: str = "mulgae-doctor-result.v9",
        mulgae_config_version: int = 5,
        mulgae_provider_families: tuple[str, ...] = (
            "zcode",
            "grok",
        ),
        mulgae_configured_families: tuple[str, ...] = ("zcode",),
        mulgae_application_compatibility_case: str = "valid",
        mulgae_doctor_case: str = "ready",
        mulgae_mcp_mode: str | None = None,
        mulgae_mcp_global: bool = False,
        go_version: str = "go1.27.1",
        gaori_version: str = "v0.1.20",
        gaori_config_ok: bool = True,
        malformed_gaori_config: bool = False,
        slow_gaori_config: bool = False,
        gaori_mcp_mode: str | None = None,
        gaori_mcp_global: bool = False,
        mcp_neutral_failure: bool = False,
        mcp_neutral_mixed_missing: bool = False,
        mcp_list_mode: str = "valid",
        slow_gaori: bool = False,
        failing_mulgae_providers: bool = False,
        podway_version: str = "v0.2.17",
        podway_identity_ok: bool = True,
        podway_writer_mismatch: bool = False,
        podway_doctor_ok: bool = True,
        podway_active_session: bool = False,
        podway_prepared_session: bool = False,
        podway_procedure_ok: bool = True,
        podway_output_schema: str = "podway.output/v4",
        podway_status_result_schema: str = "podway.status-result/v5",
        podway_legacy_state: bool = False,
        ouroboros_version: str | None = None,
        ouroboros_version_ok: bool = True,
        ouroboros_codex_doctor_ok: bool = True,
        ouroboros_mcp_doctor_ok: bool = True,
        ouroboros_mcp_doctor_malformed: bool = False,
        ouroboros_mcp_mode: str | None = None,
    ) -> None:
        mulgae_mcp_fixture_names = {
            "configured": "required_true",
            "required-true": "required_true",
            "not-required": "required_false",
            "required-false": "required_false",
            "required-absent": "required_absent",
            "wrong-repo": "wrong_args",
            "wrong-args": "wrong_args",
            "wrong-cwd": "wrong_cwd",
            "disabled": "disabled",
            "non-stdio": "non_stdio",
            "missing-command": "wrong_command",
            "wrong-command": "wrong_command",
            "insufficient-timeout": "startup_timeout",
            "startup-timeout": "startup_timeout",
            "tool-timeout": "tool_timeout",
            "higher-timeout": "higher_timeout",
            "invalid-required": "invalid_required",
        }
        mulgae_mcp_result = (
            self.mulgae_mcp_fixture(mulgae_mcp_fixture_names[mulgae_mcp_mode])
            if mulgae_mcp_mode not in {None, "missing", "silent-failure"}
            else None
        )
        source = textwrap.dedent(
            f"""\
            #!{sys.executable}
            import json
            import os
            import pathlib
            import subprocess
            import sys
            import time

            name = pathlib.Path(sys.argv[0]).name
            arguments = sys.argv[1:]
            if name == "go":
                if arguments == ["env", "-json", "GOVERSION", "GOOS", "GOARCH"]:
                    print(json.dumps({{"GOVERSION": {go_version!r}, "GOOS": "darwin", "GOARCH": "arm64"}}))
                    raise SystemExit(0)
                raise SystemExit(2)
            if name == "sanho":
                if arguments == ["version", "--json"]:
                    print("not-json" if {malformed_sanho!r} else json.dumps({{"name": "sanho", "version": {sanho_version!r}}}))
                    raise SystemExit(0)
                if arguments == ["status", "--json"]:
                    print(json.dumps({{
                        "project": "secret-project",
                        "workspace_id": "secret:/private/workspace",
                        "canonical": {{"publication_url": "git@example.invalid:private/docs.git"}},
                        "relation": {{"known": True, "behind": 1, "ahead": 0}},
                        "publication": {{"known": True, "pending": False}},
                        "sync_preview": {{"known": True, "clean": False, "conflicts": ["secret.md"]}},
                        "working_copy": {{"known": True, "docs_clean": True}},
                        "local_readiness": {{
                            "sync": {{"ready": True, "blocked_by": []}},
                            "pull": {{"ready": False, "blocked_by": ["local_docs_changed"]}},
                        }},
                        "sync_in_progress": False,
                    }}))
                    raise SystemExit(0)
                if arguments == ["preflight", "--json"]:
                    checks = [{{"id": name, "severity": "ok", "message": "PRIVATE"}} for name in {inspect_tools.SORAGE_PREFLIGHT_CHECKS!r}]
                    print(json.dumps({{"ok": True, "data": {{"contractVersion": 1, "status": "compatible", "checks": checks}}}}))
                    raise SystemExit(0)
                if arguments == ["doctor", "--json"]:
                    print(json.dumps({{
                        "workspace": "/private/workspace",
                        "checks": [{{"name": "hooks", "severity": "warning" if {sanho_doctor_warnings!r} else "ok", "detail": "secret detail /private/workspace"}}],
                        "warnings": {sanho_doctor_warnings!r},
                    }}))
                    raise SystemExit(0)
                print(json.dumps({{"state": "ready"}}))
                raise SystemExit(0)
            if name == "mulgae":
                if arguments == ["version", "--json"]:
                    print(json.dumps({{"name": "mulgae", "version": {mulgae_version!r}}}))
                    raise SystemExit(0)
                project_config = pathlib.Path.cwd() / ".mulgae/config.yaml"
                local_config = pathlib.Path.cwd() / ".mulgae/local.yaml"
                project_present = project_config.is_file()
                local_present = local_config.is_file()
                project_supported = project_present and "version: {mulgae_config_version}" in project_config.read_text(encoding="utf-8")
                local_supported = local_present and "version: {mulgae_config_version}" in local_config.read_text(encoding="utf-8")
                local_secure = local_present and local_config.stat().st_mode & 0o777 == 0o600
                local_tracked = local_present and subprocess.run(
                    ["git", "ls-files", "--error-unmatch", ".mulgae/local.yaml"],
                    check=False, capture_output=True, text=True,
                ).returncode == 0
                config_ready = project_supported and local_supported and local_secure and not local_tracked
                if arguments == ["doctor", "--output", "json"]:
                    doctor_case = "binary_missing" if {failing_mulgae_providers!r} else {mulgae_doctor_case!r}
                    diagnostic = lambda status, *reasons: {{"status": status, "reason_codes": list(reasons)}}
                    compatible = lambda status, eligibility, compatibility, reason, version="", minimum="0.2.0", latest="0.2.0": {{
                        "status": status,
                        "observed_version": version,
                        "eligibility": eligibility,
                        "compatibility": compatibility,
                        "minimum_version": minimum,
                        "verified_latest": latest,
                        "reason_code": reason,
                    }}
                    not_applicable_cli = compatible("not_applicable", "not_evaluated", "not_observed", "", minimum="", latest="")
                    not_applicable_application = compatible("not_applicable", "not_evaluated", "not_observed", "", minimum="", latest="")
                    application_compatible = compatible("verified", "eligible", "verified", "zcode_application_version_supported", "4.0.0", "3.18.2", "4.0.0")
                    application_required = {inspect_tools.numbered_schema_at_least(mulgae_doctor_schema, "mulgae-doctor-result.v", 9)!r}
                    application_case = {mulgae_application_compatibility_case!r}

                    def add_application_compatibility(row, configured):
                        if not application_required:
                            return row
                        if configured and application_case == "missing":
                            return row
                        if configured and application_case == "invalid":
                            row["application_compatible"] = {{"status": "verified"}}
                        else:
                            row["application_compatible"] = application_compatible if configured else not_applicable_application
                        return row

                    def not_observed_row(family):
                        return add_application_compatibility({{
                            "family": family, "configured": False, "referenced_by_roles": [],
                            "state": "not_observed", "reason": "config_not_ready",
                            "binary_available": diagnostic("not_applicable"),
                            "cli_compatible": not_applicable_cli,
                        }}, False)

                    invalid_identity = doctor_case in {{"identity_invalid", "role_invalid"}} and project_present and local_present
                    retired_config = doctor_case == "config_retired" and project_present and local_present
                    unsafe_config_reasons = {{
                        "credential_key": "config_credential_key_detected",
                        "credential_value": "config_credential_value_detected",
                        "native_home": "native_home_mismatch",
                        "target_private_config": "target_private_config_forbidden",
                        "target_private_namespace": "target_private_namespace_forbidden",
                    }}
                    schema_invalid = project_present and local_present and not (project_supported and local_supported)
                    local_invalid = project_supported and local_supported and not config_ready
                    if not project_present:
                        config_reason = "config_missing"
                        config_status = "missing"
                        config_locality = "not_observed"
                        config_v3 = diagnostic("failed", config_reason)
                        local_configuration = diagnostic("not_applicable")
                        provider_identity = diagnostic("not_applicable")
                    elif not local_present:
                        config_reason = "local_config_missing"
                        config_status = "missing"
                        config_locality = "verified"
                        config_v3 = diagnostic("unverifiable", config_reason)
                        local_configuration = diagnostic("failed", config_reason)
                        provider_identity = diagnostic("unverifiable", config_reason)
                    elif invalid_identity:
                        config_reason = "config_provider_identity_invalid" if doctor_case == "identity_invalid" else "config_role_mapping_invalid"
                        config_status = "invalid"
                        config_locality = "verified"
                        config_v3 = diagnostic("failed", config_reason)
                        local_configuration = diagnostic("verified")
                        provider_identity = diagnostic("failed", config_reason)
                    elif retired_config:
                        config_reason = "config_provider_retired"
                        config_status = "invalid"
                        config_locality = "verified"
                        config_v3 = diagnostic("failed", config_reason)
                        local_configuration = diagnostic("verified")
                        provider_identity = diagnostic("unverifiable", config_reason)
                    elif doctor_case in unsafe_config_reasons and config_ready:
                        config_reason = unsafe_config_reasons[doctor_case]
                        config_status = "unsafe"
                        config_locality = "rejected" if doctor_case.startswith("target_private_") else "verified"
                        if doctor_case.startswith("credential_"):
                            config_v3 = diagnostic("failed", config_reason)
                            provider_identity = diagnostic("unverifiable", config_reason)
                        elif doctor_case == "native_home":
                            config_v3 = diagnostic("verified")
                            provider_identity = diagnostic("verified")
                        else:
                            config_v3 = diagnostic("unverifiable", "config_not_observed_due_to_locality")
                            provider_identity = diagnostic("not_applicable")
                        local_configuration = diagnostic("failed", config_reason)
                    elif doctor_case == "config_drifted" and config_ready:
                        config_reason = "config_locality_drifted"
                        config_status = "drifted"
                        config_locality = "drifted"
                        config_v3 = diagnostic("unverifiable", "config_not_observed_due_to_locality")
                        local_configuration = diagnostic("failed", config_reason)
                        provider_identity = diagnostic("not_applicable")
                    elif schema_invalid:
                        config_reason = "config_yaml_invalid"
                        config_status = "invalid"
                        config_locality = "verified"
                        config_v3 = diagnostic("failed", config_reason)
                        local_configuration = diagnostic("verified")
                        provider_identity = diagnostic("unverifiable", config_reason)
                    elif local_invalid:
                        config_reason = "config_locality_unsafe"
                        config_status = "unsafe"
                        config_locality = "rejected"
                        config_v3 = diagnostic("unverifiable", "config_not_observed_due_to_locality")
                        local_configuration = diagnostic("failed", config_reason)
                        provider_identity = diagnostic("not_applicable")
                    else:
                        config_reason = ""
                        config_status = "ready"
                        config_locality = "verified"
                        config_v3 = diagnostic("verified")
                        local_configuration = diagnostic("verified")
                        provider_identity = diagnostic("verified")

                    native_home_identity = ""
                    provenance_state = ""
                    if config_status == "ready":
                        native_home_identity = "verified"
                        provenance_state = "accepted"
                    elif doctor_case == "native_home":
                        native_home_identity = "mismatch"
                        provenance_state = "accepted"

                    provider_issue = doctor_case if config_ready and not invalid_identity else ""
                    binary = diagnostic("verified")
                    cli = compatible("verified", "eligible", "verified", "provider_cli_version_supported", "0.2.0")
                    provider_state = "eligible"
                    provider_reason = "zcode_application_version_supported" if application_required else "provider_cli_version_supported"
                    if provider_issue in {{"binary_missing", "binary_nonexecutable"}}:
                        provider_reason = "provider_executable_missing" if provider_issue == "binary_missing" else "provider_executable_not_executable"
                        binary = diagnostic("failed", provider_reason)
                        cli = not_applicable_cli
                        provider_state = "unavailable"
                    elif provider_issue in {{"cli_below", "cli_malformed", "cli_failure", "cli_timeout"}}:
                        details = {{
                            "cli_below": ("failed", "ineligible", "below_minimum", "provider_cli_version_below_minimum", "0.1.0"),
                            "cli_malformed": ("failed", "ineligible", "malformed", "provider_cli_version_malformed", ""),
                            "cli_failure": ("unverifiable", "not_evaluated", "not_observed", "provider_cli_version_command_failed", ""),
                            "cli_timeout": ("unverifiable", "not_evaluated", "not_observed", "provider_cli_version_timeout", ""),
                        }}[provider_issue]
                        cli = compatible(*details)
                        provider_state = "unavailable"
                        provider_reason = details[3]
                    elif provider_issue == "newer":
                        cli = compatible("verified", "eligible", "newer_than_verified", "provider_cli_version_newer_than_verified", "9.9.9")
                        provider_reason = "provider_cli_version_newer_than_verified"

                    config_observed = config_ready and not invalid_identity and config_status == "ready"
                    if config_observed:
                        inventory = []
                        for family in {mulgae_provider_families!r}:
                            if family not in {mulgae_configured_families!r}:
                                inventory.append(add_application_compatibility({{"family": family, "configured": False, "referenced_by_roles": [], "state": "not_configured", "reason": "not_configured", "binary_available": diagnostic("not_applicable"), "cli_compatible": not_applicable_cli}}, False))
                            elif family == "zcode":
                                inventory.append(add_application_compatibility({{"family": family, "configured": True, "referenced_by_roles": ["logic"], "state": provider_state, "reason": provider_reason, "binary_available": binary, "cli_compatible": cli, "executable": "/private/zcode"}}, True))
                            else:
                                grok_cli = compatible("verified", "eligible", "verified", "provider_cli_version_supported", "1.0.89", "1.0.89", "1.0.89")
                                inventory.append(add_application_compatibility({{"family": family, "configured": True, "referenced_by_roles": ["security"], "state": "eligible", "reason": "provider_cli_version_supported", "binary_available": diagnostic("verified"), "cli_compatible": grok_cli}}, False))
                    else:
                        inventory = [not_observed_row(family) for family in {mulgae_provider_families!r}]
                    ready = config_observed and provider_state == "eligible"
                    readiness_reason = "" if ready else "provider_offline_readiness_failed" if config_observed else config_reason
                    readiness_state = "ready" if ready else "unsafe" if config_status in {{"unsafe", "drifted"}} else "unverified"
                    readiness_exit = 0 if ready else 8 if readiness_state == "unsafe" else 4
                    readiness = {{"state": readiness_state, "exit_code": readiness_exit, "reason_codes": [] if ready else [readiness_reason]}}
                    print(json.dumps({{
                        "schema_version": {mulgae_output_schema!r},
                        "request": {{"project_root": "/private/repository", "request_id": "secret-request"}},
                        "reasons": [] if ready else [{{"code": "readiness_unverified", "message": "secret detail /private/home"}}],
                        "result": {{
                            "kind": "diagnosed",
                            "readiness": readiness_state,
                            "doctor": {{
                                "schema_version": {mulgae_doctor_schema!r},
                                "checked_at": "2026-11-27T00:00:00Z",
                                "project_root_uri": ".",
                                "config": {{
                                    "status": config_status,
                                    "uri": ".mulgae/config.yaml",
                                    "authority": "project_local",
                                    "locality": config_locality,
                                    "native_home_identity": native_home_identity,
                                    "provenance_state": provenance_state,
                                    "reason_codes": [] if config_status == "ready" else [config_reason],
                                    "sha256": "sha256:" + "a" * 64,
                                    "checkout_head_oid": "b" * 40,
                                    "index_entries_sha256": "sha256:" + "c" * 64,
                                    "target_commit_oids": ["b" * 40],
                                }},
                                "config_v3": config_v3,
                                "local_configuration": local_configuration,
                                "provider_identity": provider_identity,
                                "configured_provider_ids": [row["family"] for row in inventory if row["configured"]],
                                "provider_inventory": inventory,
                                "assignment": {{"state": "ready" if ready else "unavailable" if config_observed else "not_observed", "resilience": "ready" if ready else "unavailable" if config_observed else "not_observed"}},
                                "readiness": readiness,
                                "configured_readiness": readiness,
                                "role_route_readiness": readiness,
                                "platform_evidence": [{{"cell": "darwin-arm64", "native": True}}],
                                "tools_lock": {{"state": "not_observed"}},
                                "diagnostics": [] if ready else [{{
                                    "code": readiness_reason, "category": "readiness",
                                    "message": "secret detail /private/home", "redacted": True
                                }}],
                                "provider_stdout": "secret complete stdout",
                                "provider_stderr": "secret complete stderr",
                            }},
                        }},
                    }}))
                    raise SystemExit(readiness_exit)
                raise SystemExit(2)
            if name == "gaori":
                if arguments == ["version", "--json"]:
                    if {slow_gaori!r}:
                        time.sleep(4)
                    print(json.dumps({{"name": "gaori", "version": {gaori_version!r}}}))
                    raise SystemExit(0)
                if arguments == ["--json", "config", "check"]:
                    if {slow_gaori_config!r}:
                        time.sleep(4)
                    print("not-json" if {malformed_gaori_config!r} else json.dumps({{"schema_version": 2, "commands": ["unit"], "rules": {{"active": 0}}}}))
                    raise SystemExit(0 if {gaori_config_ok!r} else 2)
                raise SystemExit(2)
            if name == "ooo":
                if arguments == ["--version"]:
                    print("Ouroboros version " + {ouroboros_version!r})
                    raise SystemExit(0 if {ouroboros_version_ok!r} else 1)
                if arguments == ["codex", "doctor"]:
                    print("Codex integration OK" if {ouroboros_codex_doctor_ok!r} else "Codex integration degraded")
                    raise SystemExit(0 if {ouroboros_codex_doctor_ok!r} else 1)
                if arguments == ["mcp", "doctor", "--json"]:
                    print("not-json" if {ouroboros_mcp_doctor_malformed!r} else json.dumps([{{"name": "runtime", "status": "pass" if {ouroboros_mcp_doctor_ok!r} else "fail"}}]))
                    raise SystemExit(0 if {ouroboros_mcp_doctor_ok!r} else 1)
                raise SystemExit(2)
            if name == "codex":
                if arguments == ["--version"]:
                    print("codex-cli 0.149.0")
                    raise SystemExit(0)
                repository_path = pathlib.Path({str(self.repository)!r}).resolve()
                local_codex_home = repository_path / ".codex"
                active_codex_home = pathlib.Path(os.environ.get("CODEX_HOME", "")).resolve()
                isolated_local = active_codex_home == local_codex_home
                effective_lookup = pathlib.Path.cwd().resolve() == repository_path and not isolated_local
                if arguments == ["mcp", "list", "--json"]:
                    if {mcp_list_mode!r} == "failure":
                        raise SystemExit(2)
                    if {mcp_list_mode!r} == "malformed":
                        print("not-json")
                        raise SystemExit(0)
                    registrations = []
                    for server, mode, global_registration in (
                        ("mulgae", {mulgae_mcp_mode!r}, {mulgae_mcp_global!r}),
                        ("gaori", {gaori_mcp_mode!r}, {gaori_mcp_global!r}),
                        ("ouroboros", {ouroboros_mcp_mode!r}, True),
                    ):
                        local_config = local_codex_home / "config.toml"
                        local_registration = local_config.is_file() and f"[mcp_servers.{{server}}]" in local_config.read_text(encoding="utf-8")
                        visible = local_registration if isolated_local or effective_lookup and local_registration else global_registration
                        if mode == "missing":
                            visible = False
                        elif mode in {{"silent-failure", "probe-failure", "timeout"}}:
                            visible = True
                        if visible:
                            registrations.append({{"name": server}})
                    if {mcp_list_mode!r} == "duplicate" and registrations:
                        registrations.append(registrations[0])
                    elif {mcp_list_mode!r} == "non-object-entry":
                        registrations.append("invalid")
                    elif {mcp_list_mode!r} == "nameless-entry":
                        registrations.append({{}})
                    print(json.dumps(registrations))
                    raise SystemExit(0)
                if len(arguments) != 4 or arguments[:2] != ["mcp", "get"] or arguments[3] != "--json":
                    raise SystemExit(2)
                server = arguments[2]
                mode = (
                    {mulgae_mcp_mode!r}
                    if server == "mulgae"
                    else {gaori_mcp_mode!r}
                    if server == "gaori"
                    else {ouroboros_mcp_mode!r}
                )
                global_registration = (
                    {mulgae_mcp_global!r}
                    if server == "mulgae"
                    else {gaori_mcp_global!r}
                    if server == "gaori"
                    else True
                )
                local_config = local_codex_home / "config.toml"
                local_registration = local_config.is_file() and f"[mcp_servers.{{server}}]" in local_config.read_text(encoding="utf-8")
                use_global_registration = not isolated_local and not (effective_lookup and local_registration)
                if server in {{"mulgae", "gaori"}}:
                    neutral_lookup = not isolated_local and not effective_lookup
                    if {mcp_neutral_mixed_missing!r} and neutral_lookup:
                        print("neutral configuration failed", file=sys.stderr)
                        print(f"Error: No MCP server named '{{server}}' found.", file=sys.stderr)
                        raise SystemExit(1)
                    if {mcp_neutral_failure!r} and neutral_lookup:
                        print("neutral configuration failed", file=sys.stderr)
                        raise SystemExit(1)
                    if isolated_local and not local_registration:
                        print(f"Error: No MCP server named '{{server}}' found.", file=sys.stderr)
                        raise SystemExit(1)
                    if use_global_registration and not global_registration:
                        print(f"Error: No MCP server named '{{server}}' found.", file=sys.stderr)
                        raise SystemExit(1)
                if mode == "missing":
                    print(f"Error: No MCP server named '{{server}}' found.", file=sys.stderr)
                    raise SystemExit(1)
                if mode == "silent-failure":
                    raise SystemExit(1)
                if mode == "timeout":
                    time.sleep(4)
                if mode == "probe-failure":
                    print("secret registration failure", file=sys.stderr)
                    raise SystemExit(2)
                repository = {str(self.repository)!r} if mode != "wrong-repo" else "/tmp/wrong-repo"
                if server == "mulgae":
                    result = {mulgae_mcp_result!r}
                    if use_global_registration:
                        result["transport"]["args"] = ["mcp"]
                        result["transport"]["cwd"] = None
                    print(json.dumps(result))
                    raise SystemExit(0)
                if server == "ouroboros":
                    if mode == "malformed":
                        print("not-json")
                        raise SystemExit(0)
                    if isinstance(mode, str) and mode.startswith("isolated"):
                        args = ["--isolated", "--python", ">=3.12", "--from", "ouroboros-ai[mcp]", "ouroboros", "mcp", "serve"]
                        env = {{"OUROBOROS_AGENT_RUNTIME": "codex", "OUROBOROS_LLM_BACKEND": "codex"}}
                        if mode == "isolated-pinned":
                            args[4] = "ouroboros-ai[mcp]==" + {ouroboros_version!r}
                        elif mode == "isolated-suffix":
                            args.extend(["--runtime", "codex", "--llm-backend", "codex"])
                            env = {{}}
                        elif mode == "isolated-legacy-selector":
                            env["OUROBOROS_RUNTIME"] = "codex"
                        elif mode == "isolated-missing-flag":
                            args.pop(0)
                        elif mode == "isolated-wrong-python":
                            args[2] = ">=3.11"
                        elif mode == "isolated-wrong-package":
                            args[4] = "ouroboros-ai"
                        elif mode == "isolated-unsupported-pin":
                            args[4] = "ouroboros-ai[mcp]==0.50.9"
                        elif mode == "isolated-old-pin":
                            args[4] = "ouroboros-ai[mcp]==0.51.0"
                        elif mode == "isolated-extra-arg":
                            args.append("--unexpected")
                        elif mode == "isolated-missing-env":
                            env = {{}}
                        elif mode == "isolated-conflicting-env":
                            env["OUROBOROS_LLM_BACKEND"] = "claude"
                        elif mode == "isolated-nested-env":
                            env["_OUROBOROS_NESTED"] = "1"
                        elif mode == "isolated-extra-env":
                            env["UV_INDEX_URL"] = "https://example.invalid/simple"
                        result = {{
                            "name": "ouroboros",
                            "enabled": True,
                            "transport": {{
                                "type": "http" if mode == "isolated-non-stdio" else "stdio",
                                "command": "missing-uvx" if mode == "isolated-wrong-command" else "ooo" if mode == "isolated-imposter-command" else "uvx",
                                "args": args,
                                "env": env,
                            }},
                        }}
                    else:
                        result = {{
                            "name": "wrong-name" if mode == "wrong-name" else "ouroboros",
                            "transport": {{
                                "type": "http" if mode == "non-stdio" else "stdio",
                                "command": "wrong-ooo" if mode == "wrong-command" else "ooo",
                                "args": ["serve"] if mode == "wrong-args" else ["mcp", "serve"],
                            }},
                        }}
                    if mode != "enabled-absent":
                        result["enabled"] = "yes" if mode == "enabled-invalid" else mode != "disabled"
                    print(json.dumps(result))
                    raise SystemExit(0)
                result = {{
                    "name": "gaori",
                    "enabled": mode != "disabled",
                    "transport": {{
                        "type": "http" if mode == "non-stdio" else "stdio",
                        "command": "/tmp/missing-gaori" if mode == "missing-command" else {str(self.bin_directory / "wrong-gaori")!r} if mode == "wrong-command" else {str(self.bin_directory / "gaori")!r},
                        "args": (["--unexpected"] if mode == "extra-arg" else []) + ["--repo", repository, "mcp"],
                        "env": {{"SECRET_TOKEN": "must-not-leak"}},
                        "env_vars": [],
                        "cwd": None,
                    }},
                }}
                if use_global_registration:
                    result["transport"]["args"] = ["mcp"]
                if mode != "timeout-absent":
                    result["tool_timeout_sec"] = (
                        "3601"
                        if mode == "timeout-invalid"
                        else 0
                        if mode == "timeout-zero"
                        else True
                        if mode == "timeout-boolean"
                        else 3600
                        if mode == "tool-timeout"
                        else 3602
                        if mode == "higher-timeout"
                        else 3601
                    )
                print(json.dumps(result))
                raise SystemExit(0)
            if name == "podway":
                if arguments[:2] != ["--contract-generation", "2"]:
                    raise SystemExit(2)
                arguments = arguments[2:]
                if arguments[:1] == ["--worktree"]:
                    arguments = arguments[2:]
                if arguments == ["version", "--json"]:
                    print(json.dumps({{"name": "podway", "version": {podway_version!r}}}))
                    raise SystemExit(0)
                if arguments == ["--json", "version", "--identity"]:
                    identity = dict(schema="podway.version-result/v2", product="podway", version={podway_version!r}, target="aarch64-apple-darwin", build_identity="sha256:" + "a" * 64, source_commit="b" * 40, contract_manifest_schema="podway.contract-manifest/v2", contract_manifest_digest="sha256:" + "c" * 64 if {podway_identity_ok!r} else "invalid")
                    print(json.dumps(dict(schema={podway_output_schema!r}, command="version", result=identity)))
                    raise SystemExit(0)
                if arguments == ["preflight", "--json"]:
                    checks = [{{"id": name, "severity": "ok", "message": "PRIVATE"}} for name in {inspect_tools.SORAGE_PREFLIGHT_CHECKS!r}]
                    print(json.dumps({{"ok": True, "data": {{"contractVersion": 1, "status": "compatible", "checks": checks}}}}))
                    raise SystemExit(0)
                if arguments == ["doctor", "--json"]:
                    if {podway_legacy_state!r} or {podway_writer_mismatch!r}:
                        print(json.dumps(dict(schema="podway.error/v2", command="workspace.doctor", code="WORKSPACE_CONTRACT_MISMATCH" if {podway_writer_mismatch!r} else "LEGACY_RUNTIME_STATE_UNSUPPORTED")))
                        raise SystemExit(5)
                    print(json.dumps(dict(schema={podway_output_schema!r}, command="workspace.doctor", result=dict(healthy={podway_doctor_ok!r}))))
                    raise SystemExit(0 if {podway_doctor_ok!r} else 1)
                if arguments == ["--json", "status"]:
                    if {podway_legacy_state!r} or {podway_writer_mismatch!r}:
                        print(json.dumps(dict(schema="podway.error/v2", command="session.status", code="WORKSPACE_CONTRACT_MISMATCH" if {podway_writer_mismatch!r} else "LEGACY_RUNTIME_STATE_UNSUPPORTED")))
                        raise SystemExit(5)
                    if {podway_active_session!r}:
                        status = dict(
                            schema={podway_status_result_schema!r},
                            procedure=dict(schema="podway.procedure/v2", id="aquarium-task-v2", version="1", digest="sha256:procedure"),
                            session=dict(id="00000000-0000-4000-8000-000000000001", lifecycle="prepared" if {podway_prepared_session!r} else "running", revision=0 if {podway_prepared_session!r} else 7),
                            current=None if {podway_prepared_session!r} else dict(node=dict(graph_node_id="verify")),
                            item_values=[] if {podway_prepared_session!r} else [dict(value="sensitive evidence")],
                        )
                        if {podway_status_result_schema!r} in ("podway.status-result/v5", "podway.compact-status-result/v5"):
                            status["delegation"] = {{"state": "awaiting_acceptance", "reason": "receipt_required", "safe_next_action": "accept"}}
                        if not {podway_prepared_session!r}:
                            status.update(goal_revision=2, goal=dict(statement="sensitive goal text"))
                        print(json.dumps(dict(schema={podway_output_schema!r}, command="session.status", result=status)))
                        raise SystemExit(0)
                    print(json.dumps({{"schema": "podway.error/v2", "command": "session.status", "code": "SESSION_NOT_FOUND", "retryable": False, "exit_code": 1, "details": {{}}}}))
                    raise SystemExit(1)
                if arguments[:4] == ["--json", "procedure", "check", "--warnings-as-errors"]:
                    print(json.dumps({{"schema": {podway_output_schema!r}, "command": "procedure.check", "result": {{"schema": "podway.procedure-diagnostics-result/v1", "valid": {podway_procedure_ok!r}, "digest": "sha256:procedure"}}}}))
                    raise SystemExit(0 if {podway_procedure_ok!r} else 1)
                if len(arguments) == 4 and arguments[:3] == ["--json", "procedure", "preview"]:
                    import yaml
                    document = yaml.safe_load(pathlib.Path(arguments[3]).read_bytes())
                    procedure_id = next(
                        (line.split(":", 1)[1].strip() for line in pathlib.Path(arguments[3]).read_text(encoding="utf-8").splitlines() if line.startswith("id:")),
                        "",
                    )
                    nodes = document.get("graph", {{}}).get("nodes", [])
                    valid = {podway_procedure_ok!r} and bool(nodes)
                    placements = [node["id"] for node in nodes if "delegation" in node]
                    result = {{"schema": "podway.procedure-preview-result/v2" if placements else "podway.procedure-preview-result/v1", "admissible": valid, "procedure_id": procedure_id}}
                    if placements:
                        result.update(delegated_placements=placements, delegated_placement_count=len(placements))
                    print(json.dumps({{"schema": {podway_output_schema!r}, "command": "procedure.preview", "result": result}}))
                    raise SystemExit(0 if valid else 1)
                raise SystemExit(2)
            raise SystemExit(2)
            """
        )
        names = ["go", "sanho", "mulgae", "gaori", "podway"]
        if ouroboros_version is not None:
            names.append("ooo")
        if (
            gaori_mcp_mode is not None
            or mulgae_mcp_mode is not None
            or ouroboros_mcp_mode is not None
        ):
            names.append("codex")
        if gaori_mcp_mode == "wrong-command":
            names.append("wrong-gaori")
        if ouroboros_mcp_mode == "wrong-command":
            names.append("wrong-ooo")
        if isinstance(ouroboros_mcp_mode, str) and ouroboros_mcp_mode.startswith(
            "isolated"
        ):
            names.append("uvx")
        for name in names:
            executable = self.bin_directory / name
            executable.write_text(source, encoding="utf-8")
            executable.chmod(0o755)

    def install_lora_skill(self, name: str, root: Path | None = None) -> Path:
        skill_directory = (root or self.codex_home / "skills") / name
        skill_directory.mkdir(parents=True)
        skill_directory.joinpath("SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Test skill.\n---\n", encoding="utf-8"
        )
        return skill_directory

    def write_project_mcp_config(
        self, name: str, *, startup: int = 30, timeout: int | None = None
    ) -> None:
        self.repository.joinpath(".codex").mkdir(exist_ok=True)
        if name == "mulgae":
            args = ["mcp", "--project-root", str(self.repository)]
            cwd = f"cwd = {json.dumps(str(self.repository))}\n"
            tool_timeout = timeout or 7501
        else:
            args = ["--repo", str(self.repository), "mcp"]
            cwd = ""
            tool_timeout = timeout or 3601
        self.repository.joinpath(".codex/config.toml").write_text(
            f"[mcp_servers.{name}]\n"
            f"command = {json.dumps(str(self.bin_directory / name))}\n"
            f"args = {json.dumps(args)}\n"
            f"{cwd}"
            "enabled = true\n"
            + ("required = true\n" if name == "mulgae" else "")
            + (f"startup_timeout_sec = {startup}\n" if name == "mulgae" else "")
            + f"tool_timeout_sec = {tool_timeout}\n",
            encoding="utf-8",
        )

    def install_deslop_skill(
        self,
        root: Path | None = None,
        name: str = "deslop",
        include_license: bool = True,
    ) -> Path:
        skill_directory = (root or self.codex_home / "skills") / "deslop"
        skill_directory.mkdir(parents=True)
        skill_directory.joinpath("SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Test skill.\n---\n", encoding="utf-8"
        )
        if include_license:
            skill_directory.joinpath("LICENSE").write_text(
                "MIT License\n", encoding="utf-8"
            )
        return skill_directory

    def install_humanizer_skill(
        self,
        root: Path | None = None,
        *,
        name: str = "humanizer",
        version: str = "2.11.1",
        include_license: bool = True,
    ) -> Path:
        skill_directory = (root or self.home / ".agents/skills") / "humanizer"
        skill_directory.mkdir(parents=True)
        skill_directory.joinpath("SKILL.md").write_text(
            "---\n"
            f"name: {name}\n"
            "description: Test skill.\n"
            "metadata:\n"
            f'  version: "{version}"\n'
            "---\n",
            encoding="utf-8",
        )
        if include_license:
            skill_directory.joinpath("LICENSE").write_text(
                "MIT License\n", encoding="utf-8"
            )
        return skill_directory

    def install_im_not_ai_skill(
        self,
        root: Path | None = None,
        *,
        name: str = "humanize-korean",
        include_license: bool = True,
    ) -> Path:
        skill_directory = (root or self.codex_home / "skills") / "humanize-korean"
        skill_directory.mkdir(parents=True)
        for relative_path in inspect_tools.HUMANIZE_KOREAN_SKILL_FILES:
            path = skill_directory / relative_path
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative_path == "SKILL.md":
                path.write_text(
                    f"---\nname: {name}\ndescription: Test skill.\n---\n",
                    encoding="utf-8",
                )
            elif relative_path == "LICENSE":
                if include_license:
                    path.write_text("MIT License\n", encoding="utf-8")
            else:
                path.write_text(f"# {path.name}\n", encoding="utf-8")
        return skill_directory

    def install_agent_skill(
        self,
        skill_name: str,
        root: Path | None = None,
        complete: bool = True,
        frontmatter_name: str | None = None,
    ) -> None:
        skill_directory = (root or self.codex_home / "skills") / skill_name
        skill_directory.joinpath("references").mkdir(parents=True)
        skill_directory.joinpath("SKILL.md").write_text(
            f"---\nname: {frontmatter_name or skill_name}\ndescription: Test skill.\n---\n",
            encoding="utf-8",
        )
        references = (
            ("lifecycle", "authoring", "recovery") if complete else ("lifecycle",)
        )
        for reference in references:
            skill_directory.joinpath("references", f"{reference}.md").write_text(
                f"# {reference}\n", encoding="utf-8"
            )

    def install_sanho_skill(
        self, root: Path | None = None, complete: bool = True, name: str = "use-sanho"
    ) -> None:
        skill_root = (root or self.codex_home / "skills") / "use-sanho"
        skill_root.joinpath("references").mkdir(parents=True, exist_ok=True)
        skill_root.joinpath("SKILL.md").write_text(
            f"---\nname: {name}\ndescription: test\n---\n", encoding="utf-8"
        )
        references = (
            ("authoring.md", "inspection.md", "lifecycle.md", "recovery.md")
            if complete
            else ("lifecycle.md",)
        )
        for reference in references:
            skill_root.joinpath("references", reference).write_text(
                f"# {reference}\n", encoding="utf-8"
            )

    def install_gaori_skill(
        self, root: Path | None = None, complete: bool = True, name: str = "use-gaori"
    ) -> None:
        skill_root = (root or self.codex_home / "skills") / "use-gaori"
        skill_root.joinpath("references").mkdir(parents=True, exist_ok=True)
        skill_root.joinpath("SKILL.md").write_text(
            f"---\nname: {name}\ndescription: test\n---\n", encoding="utf-8"
        )
        references = (
            (
                "authoring.md",
                "existing-logs.md",
                "fallbacks.md",
                "lifecycle.md",
                "recovery.md",
                "retention.md",
            )
            if complete
            else ("lifecycle.md",)
        )
        for reference in references:
            skill_root.joinpath("references", reference).write_text(
                f"# {reference}\n", encoding="utf-8"
            )

    def install_mulgae_skill(
        self, root: Path | None = None, complete: bool = True, name: str = "use-mulgae"
    ) -> None:
        self.install_agent_skill(
            "use-mulgae", root=root, complete=complete, frontmatter_name=name
        )
        if complete:
            references = (root or self.codex_home / "skills") / "use-mulgae/references"
            for filename in ("legacy.md", "verified-reads.md"):
                references.joinpath(filename).write_text(
                    f"# {filename}\n", encoding="utf-8"
                )

    def install_podway_skill(
        self, root: Path | None = None, complete: bool = True, name: str = "use-podway"
    ) -> None:
        skill_root = (root or self.codex_home / "skills") / "use-podway"
        skill_root.joinpath("references").mkdir(parents=True, exist_ok=True)
        skill_root.joinpath("SKILL.md").write_text(
            f"---\nname: {name}\ndescription: test\n---\n", encoding="utf-8"
        )
        if complete:
            for reference in (
                "delegation.md",
                "lifecycle.md",
                "goal.md",
                "recovery.md",
            ):
                skill_root.joinpath("references", reference).write_text(
                    f"# {reference}\n", encoding="utf-8"
                )

    def install_sorage_skill(
        self, root: Path | None = None, name: str = "use-sorage"
    ) -> None:
        skill_root = (root or self.codex_home / "skills") / "use-sorage"
        skill_root.mkdir(parents=True, exist_ok=True)
        skill_root.joinpath("SKILL.md").write_text(
            f"---\nname: {name}\ndescription: test\n---\n", encoding="utf-8"
        )
        for relative in inspect_tools.SORAGE_SKILL_FILES[1:]:
            target = skill_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("Policy reference", encoding="utf-8")

    def install_fake_sorage(
        self,
        *,
        version: str = "v0.1.4",
        initialized: bool = True,
        registered: bool = True,
        project_status: str = "active",
        binding_kind: str = "git_repository",
        malformed: bool = False,
        blocking: bool = False,
        doctor_checks: list[dict[str, object]] | None = None,
        doctor_exit_code: int | None = None,
        project_data: object | None = None,
        project_error: str | None = None,
    ) -> None:
        if doctor_checks is None:
            severity = "blocking" if blocking else "ok"
            doctor_checks = [
                {
                    "id": check_id,
                    "severity": severity if check_id == "home.permissions" else "ok",
                    "message": "SORAGE_DOCTOR_PRIVATE_MESSAGE",
                    **(
                        {"recovery": {"suggestedCommand": "sorage init --reconfigure"}}
                        if blocking and check_id == "home.permissions"
                        else {}
                    ),
                }
                for check_id in inspect_tools.SORAGE_DOCTOR_CATALOG
            ]
        if not initialized:
            doctor_checks = [
                {
                    "id": check_id,
                    "severity": "blocking",
                    "message": "SORAGE_DOCTOR_PRIVATE_MESSAGE",
                    "recovery": {"suggestedCommand": "sorage init"},
                }
                for check_id in inspect_tools.SORAGE_DOCTOR_CATALOG
            ]
        effective_doctor_exit_code = (
            doctor_exit_code
            if doctor_exit_code is not None
            else 1
            if not initialized or blocking
            else 0
        )
        executable = self.bin_directory / "sorage"
        executable.write_text(
            textwrap.dedent(
                f"""\
                #!{sys.executable}
                import json
                import sys
                from pathlib import Path

                arguments = sys.argv[1:]
                if arguments == ["version", "--json"]:
                    print("not-json" if {malformed!r} else json.dumps({{"name": "sorage", "version": {version!r}}}))
                    raise SystemExit(0)
                if arguments == ["config", "validate", "--json"]:
                    print(json.dumps({{"ok": True, "data": {{"valid": True}}}}))
                    raise SystemExit(0)
                if arguments == ["preflight", "--json"]:
                    checks = [{{"id": name, "severity": "ok", "message": "PRIVATE"}} for name in {inspect_tools.SORAGE_PREFLIGHT_CHECKS!r}]
                    print(json.dumps({{"ok": True, "data": {{"contractVersion": 1, "status": "compatible", "checks": checks}}}}))
                    raise SystemExit(0)
                if arguments == ["doctor", "--json"]:
                    checks = {doctor_checks!r}
                    print(json.dumps({{"ok": True, "data": {{"checks": checks}}, "meta": {{"requestId": "secret"}}}}))
                    raise SystemExit({effective_doctor_exit_code!r})
                if len(arguments) == 5 and arguments[:3] == ["project", "resolve", "--path"] and arguments[4] == "--json":
                    Path({str(self.base / "sorage-project-resolve-path")!r}).write_text(arguments[3], encoding="utf-8")
                    if {project_error is not None!r}:
                        print(json.dumps({{"ok": False, "error": {{"code": {project_error!r}, "message": "SORAGE_PROJECT_PRIVATE_MESSAGE"}}}}), file=sys.stderr)
                        raise SystemExit(2)
                    if {project_data is not None!r}:
                        data = {project_data!r}
                    elif not {registered!r}:
                        data = {{"kind": "unregistered_workspace", "directory": "/private/repository", "workspaceKey": "secret"}}
                    else:
                        data = {{
                            "kind": "registered_project",
                            "project": {{"slug": "example", "status": {project_status!r}, "displayName": "Private Name"}},
                            "binding": {{"bindingKind": {binding_kind!r}, "directory": "/private/repository/.git"}},
                        }}
                    print(json.dumps({{"ok": True, "data": data, "meta": {{"requestId": "secret"}}}}))
                    raise SystemExit(0)
                raise SystemExit(2)
                """
            ),
            encoding="utf-8",
        )
        executable.chmod(0o755)

    def assert_sorage_private_fields_absent(self, payload: dict[str, object]) -> None:
        rendered = json.dumps(payload)
        for private_value in (
            "SORAGE_DOCTOR_PRIVATE_MESSAGE",
            "SORAGE_PROJECT_PRIVATE_MESSAGE",
            "Private Name",
            "/private/repository",
            "secret",
        ):
            self.assertNotIn(private_value, rendered)

    def install_mulgae_config(
        self,
        local_mode: int = 0o600,
        track_local: bool = False,
        version: int = 5,
    ) -> None:
        self.repository.joinpath(".mulgae").mkdir(exist_ok=True)
        self.repository.joinpath(".mulgae/config.yaml").write_text(
            f"version: {version}\n",
            encoding="utf-8",
        )
        self.repository.joinpath(".mulgae/local.yaml").write_text(
            f"version: {version}\n", encoding="utf-8"
        )
        self.repository.joinpath(".mulgae/local.yaml").chmod(local_mode)
        self.repository.joinpath(".gitignore").write_text(
            "/.mulgae/*\n!/.mulgae/config.yaml\n", encoding="utf-8"
        )
        if track_local:
            self.git("add", "-f", ".mulgae/local.yaml")

    def install_managed_podway_procedures(self, tracked: bool = True) -> None:
        source = ROOT / "plugins/aquarium/assets/podway/procedures"
        target = self.repository / ".podway/procedures"
        target.mkdir(parents=True, exist_ok=True)
        self.repository.joinpath(".podway/config.yaml").write_text(
            "schema: podway.workspace/v1\n", encoding="utf-8"
        )
        self.repository.joinpath(".podway/.gitignore").write_text(
            "runtime/\n", encoding="utf-8"
        )
        for procedure in source.glob("*.yaml"):
            shutil.copyfile(procedure, target / procedure.name)
        if tracked:
            self.git(
                "add",
                ".podway/config.yaml",
                ".podway/.gitignore",
                ".podway/procedures",
            )

    def install_podway_v025_workarounds(self) -> None:
        self.install_managed_podway_procedures(tracked=False)
        procedures = self.repository / ".podway/procedures"
        goal = procedures / "aquarium-goal-v2.yaml"
        goal.write_text(
            goal.read_text(encoding="utf-8").replace(
                "        max_total_length: 1000000\n", "", 1
            ),
            encoding="utf-8",
        )
        for name in ("aquarium-task-v2.yaml", "aquarium-validation-v2.yaml"):
            procedure = procedures / name
            procedure.write_text(
                procedure.read_text(encoding="utf-8").replace(
                    "        max_item_length: 1200\n"
                    "        max_total_length: 1000000\n",
                    "        max_item_length: 1000\n",
                    1,
                ),
                encoding="utf-8",
            )
        self.git(
            "add",
            ".podway/config.yaml",
            ".podway/.gitignore",
            ".podway/procedures",
        )

    def test_toolchain_discovery_is_explicit_and_preserves_declarations(self) -> None:
        source = '[tools]\npython="3.12.8"\n'
        path = self.repository / "mise.toml"
        path.write_text(source)
        default = json.loads(self.inspect().stdout)
        self.assertNotIn("project_toolchains", default)
        selected = self.run_script(
            "--repository", str(self.repository), "--include-project-toolchains"
        )
        self.assertEqual(selected.returncode, 0, selected.stderr)
        diagnosis = json.loads(selected.stdout)["project_toolchains"]
        self.assertEqual(diagnosis["local_action"], "reconcile-existing")
        self.assertEqual(diagnosis["declarations"][0]["versions"], ["3.12.8"])
        self.assertEqual(path.read_text(), source)

    def test_project_mise_refusal_uses_requested_root_instead_of_process_cwd(
        self,
    ) -> None:
        requested = self.repository / "nested"
        requested.mkdir()
        unrelated = self.base / "unrelated-cwd"
        unrelated.mkdir()
        binary = self.bin_directory / "mise"
        binary.write_text("Non-executed version fixture.\n")
        selected = self.repository / "mise"
        selected.symlink_to(binary)
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch.object(Path, "cwd", return_value=unrelated),
            mock.patch.object(
                inspect_tools,
                "resolve_repository",
                return_value=self.repository.resolve(),
            ) as resolve,
            mock.patch.object(inspect_tools, "repository_inventory", return_value={}),
            mock.patch.object(inspect_tools, "inspect_sanho", return_value={}),
            mock.patch.object(inspect_tools, "inspect_mulgae", return_value={}),
            mock.patch.object(inspect_tools, "inspect_gaori", return_value={}),
            mock.patch.object(inspect_tools, "inspect_sorage", return_value={}),
            mock.patch.object(
                inspect_tools.shutil,
                "which",
                side_effect=lambda name: str(selected) if name == "mise" else None,
            ),
            mock.patch.object(inspect_tools, "run_command") as run,
        ):
            result = inspect_tools.inspect(
                str(requested), 1, include_project_toolchains=True
            )
        resolve.assert_called_once_with(str(requested), 1)
        run.assert_not_called()
        assert (
            result["project_toolchains"]["mise"]["selection_state"]
            == "unsafe-repository-executable"
        )

    def test_missing_tools_are_a_successful_inventory_and_do_not_mutate_repository(
        self,
    ) -> None:
        before = self.git("status", "--porcelain=v1").stdout
        completed = self.inspect()
        after = self.git("status", "--porcelain=v1").stdout
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stderr, "")
        self.assertEqual(before, after)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], "aquarium-dev-setup-inspection.v25")
        self.assertEqual(
            payload["repository"]["worktree"],
            {"conflicted": 0, "staged": 0, "unstaged": 0, "untracked": 0},
        )
        self.assertEqual(
            set(payload["trusted_global_skills"]),
            {
                "use-sanho",
                "use-dolgorae",
                "use-mulgae",
                "use-herdr-zcode",
                "use-gaori",
                "use-gaori-status",
                "use-sorage",
                "use-podway",
                "use-haepari",
                "lore-commits",
                "lore-query",
                "deslop",
                "humanizer",
                "humanize-korean",
            },
        )
        self.assertTrue(
            all(
                skill["verification_scope"] == "presence_only"
                for skill in payload["trusted_global_skills"].values()
            )
        )
        self.assertFalse(payload["trusted_global_skills"]["use-herdr-zcode"]["present"])
        self.assertEqual(set(payload["tools"]), {"sanho", "mulgae", "gaori", "sorage"})
        self.assertEqual(payload["tools"]["sanho"]["status"], "missing")
        self.assertFalse(payload["tools"]["sanho"]["agent_skill"]["present"])
        self.assertEqual(payload["tools"]["mulgae"]["status"], "missing")
        self.assertFalse(payload["tools"]["mulgae"]["agent_skill"]["present"])
        self.assertEqual(
            payload["tools"]["mulgae"]["mcp_registration"]["status"], "unavailable"
        )
        self.assertFalse(payload["tools"]["gaori"]["agent_skill"]["present"])
        self.assertEqual(payload["tools"]["sorage"]["status"], "missing")
        self.assertEqual(
            payload["tools"]["sorage"]["readiness_status"], "not_applicable"
        )
        self.assertEqual(
            payload["tools"]["gaori"]["mcp_registration"]["status"], "unavailable"
        )
        self.assertNotIn("podway", payload["tools"])

    def test_sorage_supports_only_stable_v01_releases(self) -> None:
        for version, supported in (
            ("v0.1.0", False),
            ("v0.1.1", False),
            ("v0.1.2", False),
            ("v0.1.3", False),
            ("v0.1.4", True),
            ("0.1.4", True),
            ("v0.1.4-rc.1", False),
            ("v0.1.4+build", False),
            ("v0.1.01", False),
            ("v0.1.10", True),
            ("0.1.99", True),
            ("v0.1.2-rc.1", False),
            ("v0.0.9", False),
            ("v0.2.0", False),
        ):
            with self.subTest(version=version):
                self.assertEqual(
                    inspect_tools.supported_sorage_version(version), supported
                )

    def test_sorage_v013_stops_before_readiness_probes(self) -> None:
        self.install_fake_sorage(version="v0.1.3")
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
            mock.patch.object(inspect_tools, "sorage_preflight") as preflight,
            mock.patch.object(
                inspect_tools, "json_probe", wraps=inspect_tools.json_probe
            ) as calls,
        ):
            tool = inspect_tools.inspect_sorage(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS, True
            )
        self.assertEqual(tool["status"], "degraded")
        self.assertFalse(tool["version_supported"])
        self.assertFalse(tool["probes"]["doctor"]["attempted"])
        self.assertFalse(tool["probes"]["project_resolve"]["attempted"])
        self.assertEqual(
            [call.args[0][1] for call in calls.call_args_list], ["version"]
        )
        preflight.assert_not_called()

    def test_sorage_stderr_refusal_preserves_native_code(self) -> None:
        raw = {
            "attempted": True,
            "ok": False,
            "exit_code": 75,
            "timed_out": False,
            "stdout": "",
            "stderr": json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "STORAGE_INSPECTION_UNAVAILABLE",
                        "message": "PRIVATE",
                    },
                }
            ),
        }
        with mock.patch.object(inspect_tools, "run_command", return_value=raw):
            normalized, state = inspect_tools.sorage_preflight(
                "sorage", self.repository, 1
            )
        self.assertEqual(state, "unverifiable")
        self.assertEqual(normalized["error_code"], "STORAGE_INSPECTION_UNAVAILABLE")
        self.assertNotIn("PRIVATE", json.dumps(normalized))

    def test_sorage_accepts_released_doctor_catalog_and_rejects_old_catalog(
        self,
    ) -> None:
        envelope = json.loads(
            (ROOT / "tests/fixtures/sorage-v0.1.3-doctor.json").read_text()
        )
        probe = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": envelope,
        }
        normalized, initialized, blocking = inspect_tools.normalize_sorage_doctor(probe)
        self.assertTrue(normalized["contract_valid"])
        self.assertTrue(initialized)
        self.assertEqual(blocking, 0)
        envelope["data"]["checks"] = [
            row
            for row in envelope["data"]["checks"]
            if row["id"] != "content.checksums"
        ]
        self.assertFalse(
            inspect_tools.normalize_sorage_doctor(probe)[0]["contract_valid"]
        )

    def test_sorage_native_preflight_statuses_and_privacy(self) -> None:
        for status, code in inspect_tools.SORAGE_PREFLIGHT_EXITS.items():
            probe = {
                "attempted": True,
                "ok": code == 0,
                "exit_code": code,
                "timed_out": False,
                "result": {
                    "ok": True,
                    "data": {
                        "contractVersion": 1,
                        "status": status,
                        "checks": [
                            {"id": name, "severity": "warning", "message": "PRIVATE"}
                            for name in inspect_tools.SORAGE_PREFLIGHT_CHECKS
                        ],
                    },
                },
            }
            with (
                self.subTest(status=status),
                mock.patch.object(
                    inspect_tools, "json_probe", return_value=probe
                ) as call,
            ):
                normalized, actual = inspect_tools.sorage_preflight(
                    "/bin/sorage", self.repository, 1
                )
                self.assertEqual(actual, status)
                self.assertTrue(normalized["contract_valid"])
                self.assertNotIn("PRIVATE", json.dumps(normalized))
                call.assert_called_once_with(
                    ["/bin/sorage", "preflight", "--json"],
                    self.repository,
                    1,
                    error_json_on_stderr=True,
                )
                probe["exit_code"] = 1
                self.assertFalse(
                    inspect_tools.sorage_preflight("/bin/sorage", self.repository, 1)[
                        0
                    ]["contract_valid"]
                )

    def test_sorage_preflight_malformed_reports_are_unverifiable(self) -> None:
        base = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": {
                "ok": True,
                "data": {
                    "contractVersion": 1,
                    "status": "compatible",
                    "checks": [
                        {"id": name, "severity": "ok", "message": "private explanation"}
                        for name in inspect_tools.SORAGE_PREFLIGHT_CHECKS
                    ],
                },
            },
        }
        import copy

        for change in (
            "status",
            "contract",
            "catalog",
            "severity",
            "message",
            "timeout",
        ):
            probe = copy.deepcopy(base)
            data = probe["result"]["data"]
            if change == "status":
                data["status"] = []
            if change == "contract":
                data["contractVersion"] = True
            if change == "catalog":
                data["checks"].reverse()
            if change == "severity":
                data["checks"][0]["severity"] = []
            if change == "message":
                data["checks"][0]["message"] = " "
            if change == "timeout":
                probe["timed_out"] = True
            with (
                self.subTest(change=change),
                mock.patch.object(inspect_tools, "json_probe", return_value=probe),
            ):
                normalized, status = inspect_tools.sorage_preflight(
                    "sorage", self.repository, 1
                )
                self.assertFalse(normalized["contract_valid"])
                self.assertEqual(status, "unverifiable")

    def test_sorage_native_refusals_never_open_doctor_or_resolve(self) -> None:
        self.install_fake_sorage()
        for state in inspect_tools.SORAGE_PREFLIGHT_EXITS:
            if state == "compatible":
                continue
            for confirmed in (False, True):
                with (
                    self.subTest(state=state, confirmed=confirmed),
                    mock.patch.object(
                        inspect_tools,
                        "sorage_preflight",
                        return_value=({"contract_valid": True}, state),
                    ),
                    mock.patch.object(
                        inspect_tools, "json_probe", wraps=inspect_tools.json_probe
                    ) as calls,
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                    mock.patch.dict(os.environ, self.environment, clear=True),
                ):
                    tool = inspect_tools.inspect_sorage(
                        self.repository, 1, True, upgrade_preflight_complete=confirmed
                    )
                    self.assertFalse(tool["probes"]["doctor"]["attempted"])
                    self.assertFalse(tool["probes"]["project_resolve"]["attempted"])
                    self.assertEqual(
                        [c.args[0][1] for c in calls.call_args_list], ["version"]
                    )

    def test_sorage_mcp_uses_same_command_in_both_scopes(self) -> None:
        executable = self.bin_directory / "sorage"
        executable.write_text("stub", encoding="utf-8")
        executable.chmod(0o755)
        registration = {
            "ok": True,
            "result": {
                "enabled": True,
                "transport": {
                    "type": "stdio",
                    "command": str(executable),
                    "args": ["mcp"],
                },
            },
        }
        for scope in ("global", "local"):
            self.assertEqual(
                inspect_tools.classify_sorage_mcp_scope(
                    registration, str(executable), self.repository, scope
                )["status"],
                "configured",
            )
        registration["result"]["transport"]["args"] = [
            "--repo",
            str(self.repository),
            "mcp",
        ]
        self.assertEqual(
            inspect_tools.classify_sorage_mcp_scope(
                registration, str(executable), self.repository, "local"
            )["status"],
            "degraded",
        )

    def test_sorage_mcp_reports_home_mismatch_without_private_paths(self) -> None:
        selected = self.base / "sorage"
        selected.write_text("binary")
        selected.chmod(0o755)
        home = str(self.base / "private-installation")
        probe = {
            "ok": True,
            "result": {
                "enabled": True,
                "transport": {
                    "type": "stdio",
                    "command": str(selected),
                    "args": ["mcp"],
                },
            },
        }
        with mock.patch.dict(os.environ, {"SORAGE_HOME": home}):
            for raw, expected in (
                (home, "configured"),
                (home + "-other", "degraded"),
                ("relative", "degraded"),
                ("/bad\x00home", "degraded"),
            ):
                probe["result"]["transport"]["env"] = {"SORAGE_HOME": raw}
                report = inspect_tools.classify_sorage_mcp_scope(
                    probe, str(selected), self.repository, "global"
                )
                self.assertEqual(report["status"], expected)
                self.assertNotIn(home, json.dumps(report))

    def test_sorage_custom_home_requires_explicit_matching_mcp_environment(
        self,
    ) -> None:
        selected = self.base / "sorage"
        selected.write_text("binary")
        selected.chmod(0o755)
        home = str(self.base / "private-installation")
        probe = {
            "ok": True,
            "result": {
                "enabled": True,
                "transport": {
                    "type": "stdio",
                    "command": str(selected),
                    "args": ["mcp"],
                },
            },
        }
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            for scope in ("global", "local"):
                with mock.patch.dict(os.environ, {"SORAGE_HOME": home}):
                    self.assertEqual(
                        inspect_tools.classify_sorage_mcp_scope(
                            probe, str(selected), self.repository, scope
                        )["status"],
                        "degraded",
                    )
                    probe["result"]["transport"]["env"] = {"SORAGE_HOME": home}
                    self.assertEqual(
                        inspect_tools.classify_sorage_mcp_scope(
                            probe, str(selected), self.repository, scope
                        )["status"],
                        "configured",
                    )
                    del probe["result"]["transport"]["env"]
                with mock.patch.dict(
                    os.environ, {"SORAGE_HOME": str(self.home / ".sorage")}
                ):
                    self.assertEqual(
                        inspect_tools.classify_sorage_mcp_scope(
                            probe, str(selected), self.repository, scope
                        )["status"],
                        "configured",
                    )

    def test_sorage_default_inventory_defers_native_readiness_probes(self) -> None:
        self.install_fake_sorage()
        sorage = json.loads(self.inspect().stdout)["tools"]["sorage"]
        platform_supported = platform.system() == "Darwin" and platform.machine() in {
            "arm64",
            "aarch64",
        }
        self.assertEqual(
            sorage["status"], "installed" if platform_supported else "degraded"
        )
        self.assertEqual(
            sorage["readiness_status"],
            "not_inspected" if platform_supported else "degraded",
        )
        expected_reason = (
            "not_requested" if platform_supported else "unsupported_runtime"
        )
        self.assertEqual(sorage["probes"]["doctor"]["reason"], expected_reason)
        self.assertEqual(sorage["probes"]["project_resolve"]["reason"], expected_reason)

    def test_sorage_helper_default_defers_native_readiness_probes(self) -> None:
        self.install_fake_sorage()
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(sorage["readiness_status"], "not_inspected")
        self.assertEqual(sorage["probes"]["doctor"]["reason"], "not_requested")
        self.assertEqual(sorage["probes"]["project_resolve"]["reason"], "not_requested")

    def test_sorage_explicit_readiness_rejects_malformed_version_json(self) -> None:
        self.install_fake_sorage(malformed=True)
        sorage = json.loads(self.inspect(include_sorage=True).stdout)["tools"]["sorage"]
        self.assertEqual(sorage["status"], "degraded")
        self.assertEqual(sorage["probes"]["version"]["error_code"], "invalid_json")
        self.assertEqual(sorage["probes"]["doctor"]["reason"], "unsupported_runtime")

    def test_sorage_v011_never_opens_native_readiness(self) -> None:
        self.install_fake_sorage(version="v0.1.1")
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )
        self.assertEqual(sorage["status"], "degraded")
        self.assertFalse(sorage["version_supported"])
        self.assertEqual(sorage["probes"]["doctor"]["reason"], "unsupported_runtime")
        self.assertEqual(
            sorage["probes"]["project_resolve"]["reason"], "unsupported_runtime"
        )
        self.assertFalse(self.base.joinpath("sorage-project-resolve-path").exists())

    def test_sorage_explicit_readiness_runs_native_probes_when_supported(
        self,
    ) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill(root=self.home / ".agents/skills")
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/\n", encoding="utf-8"
        )
        sorage = json.loads(self.inspect(include_sorage=True).stdout)["tools"]["sorage"]
        platform_supported = platform.system() == "Darwin" and platform.machine() in {
            "arm64",
            "aarch64",
        }
        if platform_supported:
            self.assertEqual(
                self.base.joinpath("sorage-project-resolve-path").read_text(
                    encoding="utf-8"
                ),
                str(self.repository.resolve()),
            )
            self.assertEqual(sorage["status"], "configured")
            self.assertEqual(sorage["readiness_status"], "ready")
            self.assertEqual(sorage["initialization_status"], "initialized")
            self.assertNotIn("reason", sorage["probes"]["doctor"])
            self.assertNotIn("reason", sorage["probes"]["project_resolve"])
        else:
            self.assertEqual(sorage["status"], "degraded")
            self.assertEqual(sorage["readiness_status"], "degraded")
            self.assertEqual(
                sorage["probes"]["doctor"]["reason"], "unsupported_runtime"
            )
            self.assertEqual(
                sorage["probes"]["project_resolve"]["reason"],
                "unsupported_runtime",
            )

    def test_sorage_ready_requires_registered_git_project_skill_and_ignore(
        self,
    ) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill()
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/\n", encoding="utf-8"
        )
        self.repository.joinpath(".sorage").mkdir()
        self.repository.joinpath(".sorage/INBOX.md").write_text(
            "derived\n", encoding="utf-8"
        )
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )

        self.assertEqual(sorage["status"], "configured")
        self.assertEqual(sorage["readiness_status"], "ready")
        self.assertEqual(sorage["initialization_status"], "initialized")
        self.assertTrue(sorage["configuration"][0]["ignored"])
        self.assertFalse(sorage["configuration"][0]["tracked"])
        self.assertFalse(sorage["configuration"][0]["unignored"])
        self.assertEqual(
            sorage["project_registration"],
            {
                "status": "registered",
                "project_slug": "example",
                "project_status": "active",
                "binding_kind": "git_repository",
            },
        )
        self.assert_sorage_private_fields_absent(sorage)

    def test_sorage_local_exclude_does_not_satisfy_repository_ignore_policy(
        self,
    ) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill()
        self.repository.joinpath(".git/info/exclude").write_text(
            ".sorage/\n", encoding="utf-8"
        )
        self.repository.joinpath(".sorage").mkdir()
        self.repository.joinpath(".sorage/INBOX.md").write_text(
            "derived\n", encoding="utf-8"
        )

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )

        self.assertEqual(sorage["status"], "installed")
        self.assertEqual(sorage["readiness_status"], "degraded")
        self.assertFalse(sorage["configuration"][0]["ignored"])

    def test_sorage_global_exclude_does_not_satisfy_repository_ignore_policy(
        self,
    ) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill()
        excludes_file = self.base / "global-excludes"
        excludes_file.write_text(".sorage/\n", encoding="utf-8")
        self.git("config", "core.excludesFile", str(excludes_file))
        self.repository.joinpath(".sorage").mkdir()
        self.repository.joinpath(".sorage/INBOX.md").write_text(
            "derived\n", encoding="utf-8"
        )

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )

        self.assertEqual(sorage["status"], "installed")
        self.assertEqual(sorage["readiness_status"], "degraded")
        self.assertFalse(sorage["configuration"][0]["ignored"])

    def test_sorage_nested_gitignore_does_not_satisfy_repository_policy(
        self,
    ) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill()
        self.repository.joinpath(".sorage").mkdir()
        self.repository.joinpath(".sorage/.gitignore").write_text(
            "*\n", encoding="utf-8"
        )
        probe = inspect_tools.run_command(
            ["git", "check-ignore", "--verbose", "--no-index", "-z", "--stdin"],
            self.repository,
            NORMAL_PROBE_TIMEOUT_SECONDS,
            input_text=".sorage/\0",
        )
        self.assertTrue(probe["ok"])
        self.assertEqual(probe["stdout"].split("\0")[0], ".sorage/.gitignore")

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )

        self.assertEqual(sorage["status"], "installed")
        self.assertEqual(sorage["readiness_status"], "degraded")
        self.assertFalse(sorage["configuration"][0]["ignored"])

    def test_sorage_root_rule_remediates_nested_gitignore_policy(self) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill()
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/\n", encoding="utf-8"
        )
        self.repository.joinpath(".sorage").mkdir()
        self.repository.joinpath(".sorage/.gitignore").write_text(
            "*\n", encoding="utf-8"
        )

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )

        self.assertEqual(sorage["status"], "configured")
        self.assertEqual(sorage["readiness_status"], "ready")
        self.assertTrue(sorage["configuration"][0]["ignored"])

    def test_sorage_negated_root_ignore_does_not_satisfy_repository_policy(
        self,
    ) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill()
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/**\n!.sorage/**\n", encoding="utf-8"
        )
        self.repository.joinpath(".sorage").mkdir()
        self.repository.joinpath(".sorage/INBOX.md").write_text(
            "derived\n", encoding="utf-8"
        )

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )

        self.assertEqual(sorage["status"], "installed")
        self.assertEqual(sorage["readiness_status"], "degraded")
        self.assertFalse(sorage["configuration"][0]["ignored"])

    def test_sorage_root_ignore_probe_does_not_run_the_generic_probe(self) -> None:
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/\n", encoding="utf-8"
        )

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.shutil, "which", return_value=None),
            mock.patch.object(
                inspect_tools,
                "ignored_by_git",
                side_effect=AssertionError("generic ignore probe must not run"),
            ),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )

        self.assertTrue(sorage["configuration"][0]["ignored"])

    def test_sorage_root_ignore_probe_parses_colon_digits_in_pattern(self) -> None:
        self.repository.joinpath(".gitignore").write_text(
            "[.:1:]sorage/\n", encoding="utf-8"
        )

        self.assertTrue(
            inspect_tools.ignored_by_root_gitignore(
                self.repository, ".sorage/", NORMAL_PROBE_TIMEOUT_SECONDS
            )
        )

    def test_sorage_root_ignore_probe_rejects_ambiguous_exclude_source(
        self,
    ) -> None:
        excludes_file = self.repository / ".gitignore:5:x"
        excludes_file.write_text(".sorage/\n", encoding="utf-8")
        self.git("config", "core.excludesFile", str(excludes_file))

        self.assertFalse(
            inspect_tools.ignored_by_root_gitignore(
                self.repository, ".sorage/", NORMAL_PROBE_TIMEOUT_SECONDS
            )
        )

    def test_sorage_invalid_or_duplicate_skills_block_readiness(self) -> None:
        for case in ("invalid", "duplicate"):
            with self.subTest(case=case):
                for root in (
                    self.codex_home / "skills",
                    self.home / ".agents/skills",
                ):
                    shutil.rmtree(root / "use-sorage", ignore_errors=True)
                if case == "invalid":
                    self.install_sorage_skill(name="wrong-name")
                else:
                    self.install_sorage_skill()
                    self.install_sorage_skill(root=self.home / ".agents/skills")
                self.install_fake_sorage()
                self.repository.joinpath(".gitignore").write_text(
                    ".sorage/\n", encoding="utf-8"
                )
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                ):
                    sorage = inspect_tools.inspect_sorage(
                        self.repository,
                        NORMAL_PROBE_TIMEOUT_SECONDS,
                        include_readiness=True,
                    )
                self.assertEqual(sorage["agent_skill"]["status"], "degraded")
                self.assertEqual(
                    sorage["agent_skill"]["duplicate"], case == "duplicate"
                )
                self.assertEqual(sorage["status"], "installed")
                self.assertEqual(sorage["readiness_status"], "degraded")

    def test_default_sorage_readiness_trusts_canonical_skill_presence(self) -> None:
        self.install_fake_sorage()
        self.install_sorage_skill(root=self.home / ".agents/skills", name="wrong-name")
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/\n", encoding="utf-8"
        )
        self.repository.joinpath(".sorage").mkdir()

        completed = self.inspect(include_sorage=True)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        sorage = json.loads(completed.stdout)["tools"]["sorage"]
        self.assertEqual(sorage["readiness_status"], "ready")
        self.assertEqual(
            sorage["agent_skill"],
            {
                "canonical_path": str(self.home / ".agents/skills/use-sorage"),
                "present": True,
                "verification_scope": "presence_only",
            },
        )

    def test_dangling_canonical_sorage_skill_does_not_satisfy_readiness(self) -> None:
        self.install_fake_sorage()
        skill_root = self.home / ".agents/skills"
        skill_root.mkdir(parents=True)
        skill_root.joinpath("use-sorage").symlink_to(
            self.base / "missing-use-sorage", target_is_directory=True
        )
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/\n", encoding="utf-8"
        )
        self.repository.joinpath(".sorage").mkdir()

        completed = self.inspect(include_sorage=True)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertFalse(payload["trusted_global_skills"]["use-sorage"]["present"])
        sorage = payload["tools"]["sorage"]
        self.assertEqual(sorage["status"], "installed")
        self.assertEqual(sorage["readiness_status"], "degraded")

    def test_sorage_reports_initialization_and_registration_requirements(self) -> None:
        cases = (
            (
                {"initialized": False},
                "initialization_required",
                "not_initialized",
                "not_inspected",
            ),
            (
                {"registered": False},
                "registration_required",
                "initialized",
                "unregistered",
            ),
        )
        for arguments, readiness, initialization, registration in cases:
            with self.subTest(readiness=readiness):
                self.install_fake_sorage(**arguments)
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                ):
                    sorage = inspect_tools.inspect_sorage(
                        self.repository,
                        NORMAL_PROBE_TIMEOUT_SECONDS,
                        include_readiness=True,
                    )
                self.assertEqual(sorage["readiness_status"], readiness)
                self.assertEqual(sorage["initialization_status"], initialization)
                self.assertEqual(sorage["project_registration"]["status"], registration)
                self.assertEqual(sorage["status"], "installed")
                self.assert_sorage_private_fields_absent(sorage)

    def test_sorage_separates_cli_health_from_project_readiness(self) -> None:
        cases = (
            (
                {"blocking": True},
                "degraded",
                {
                    "status": "not_inspected",
                    "project_slug": None,
                    "project_status": None,
                    "binding_kind": None,
                },
            ),
            (
                {"project_status": "archived"},
                "installed",
                {
                    "status": "registered",
                    "project_slug": "example",
                    "project_status": "archived",
                    "binding_kind": "git_repository",
                },
            ),
            (
                {"binding_kind": "directory"},
                "installed",
                {
                    "status": "registered",
                    "project_slug": "example",
                    "project_status": "active",
                    "binding_kind": "directory",
                },
            ),
        )
        for arguments, status, project_registration in cases:
            with self.subTest(arguments=arguments):
                self.install_fake_sorage(**arguments)
                self.install_sorage_skill()
                self.repository.joinpath(".gitignore").write_text(
                    ".sorage/\n", encoding="utf-8"
                )
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                ):
                    sorage = inspect_tools.inspect_sorage(
                        self.repository,
                        NORMAL_PROBE_TIMEOUT_SECONDS,
                        include_readiness=True,
                    )
                self.assertEqual(sorage["status"], status)
                self.assertEqual(sorage["readiness_status"], "degraded")
                self.assertEqual(sorage["project_registration"], project_registration)
                self.assert_sorage_private_fields_absent(sorage)
                if arguments.get("blocking"):
                    self.assertEqual(
                        sorage["probes"]["project_resolve"]["reason"],
                        "doctor_blocking",
                    )

    def test_sorage_all_blocking_repair_catalog_is_not_uninitialized(self) -> None:
        repair_checks = [
            {
                "id": check_id,
                "severity": "blocking",
                "message": "repair required",
                "recovery": {"suggestedCommand": "sorage init --reconfigure"},
            }
            for check_id in inspect_tools.SORAGE_DOCTOR_CATALOG
        ]
        self.install_fake_sorage(
            doctor_checks=repair_checks,
            doctor_exit_code=1,
        )
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )

        self.assertEqual(sorage["initialization_status"], "initialized")
        self.assertEqual(sorage["project_registration"]["status"], "not_inspected")
        self.assertEqual(sorage["status"], "degraded")
        self.assertEqual(sorage["readiness_status"], "degraded")
        self.assertEqual(
            sorage["probes"]["project_resolve"]["reason"], "doctor_blocking"
        )

    def test_sorage_doctor_warnings_do_not_block_readiness(self) -> None:
        warning_ids = {"daemon.reachable", "service.installed", "backup.schedule"}
        doctor_checks = [
            {
                "id": check_id,
                "severity": "warning" if check_id in warning_ids else "ok",
                "message": "safe",
            }
            for check_id in inspect_tools.SORAGE_DOCTOR_CATALOG
        ]
        self.install_fake_sorage(doctor_checks=doctor_checks)
        self.install_sorage_skill()
        self.repository.joinpath(".gitignore").write_text(
            ".sorage/\n", encoding="utf-8"
        )
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )
        self.assertEqual(sorage["status"], "configured")
        self.assertEqual(sorage["readiness_status"], "ready")
        self.assertEqual(sorage["probes"]["doctor"]["result"]["warning_count"], 3)

    def test_sorage_rejects_malformed_doctor_contracts(self) -> None:
        valid_checks = [
            {"id": check_id, "severity": "ok", "message": "safe"}
            for check_id in inspect_tools.SORAGE_DOCTOR_CATALOG
        ]
        cases = {
            "partial_catalog": valid_checks[:-1],
            "wrong_order": [valid_checks[1], valid_checks[0], *valid_checks[2:]],
            "invalid_severity": [
                *valid_checks[:2],
                {"id": "config.lock", "severity": "fatal", "message": "safe"},
                *valid_checks[3:],
            ],
            "non_string_severity": [
                *valid_checks[:2],
                {"id": "config.lock", "severity": [], "message": "safe"},
                *valid_checks[3:],
            ],
            "invalid_recovery": [
                {**valid_checks[0], "recovery": {"suggestedCommand": ""}},
                *valid_checks[1:],
            ],
        }
        for name, checks in cases.items():
            with self.subTest(name=name):
                self.install_fake_sorage(doctor_checks=checks)
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                ):
                    sorage = inspect_tools.inspect_sorage(
                        self.repository,
                        NORMAL_PROBE_TIMEOUT_SECONDS,
                        include_readiness=True,
                    )
                self.assertEqual(sorage["status"], "degraded")
                self.assertEqual(sorage["initialization_status"], "unverifiable")
                self.assertEqual(
                    sorage["project_registration"]["status"], "not_inspected"
                )
                self.assertFalse(sorage["probes"]["doctor"]["contract_valid"])

    def test_sorage_rejects_invalid_project_fields_without_aborting(self) -> None:
        cases = {
            "path_bearing_slug": {
                "kind": "registered_project",
                "project": {"slug": "private/path", "status": "active"},
                "binding": {"bindingKind": "git_repository"},
            },
            "uppercase_slug": {
                "kind": "registered_project",
                "project": {"slug": "Project", "status": "active"},
                "binding": {"bindingKind": "git_repository"},
            },
            "project_status": {
                "kind": "registered_project",
                "project": {"slug": "example", "status": []},
                "binding": {"bindingKind": "git_repository"},
            },
            "binding_kind": {
                "kind": "registered_project",
                "project": {"slug": "example", "status": "active"},
                "binding": {"bindingKind": {}},
            },
        }
        for name, project_data in cases.items():
            with self.subTest(name=name):
                self.install_fake_sorage(project_data=project_data)
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                ):
                    sorage = inspect_tools.inspect_sorage(
                        self.repository,
                        NORMAL_PROBE_TIMEOUT_SECONDS,
                        include_readiness=True,
                    )
                self.assertEqual(sorage["status"], "degraded")
                self.assertEqual(sorage["readiness_status"], "degraded")
                self.assertEqual(
                    sorage["project_registration"]["status"], "unverifiable"
                )
                self.assertFalse(sorage["probes"]["project_resolve"]["contract_valid"])

    def test_sorage_accepts_native_unicode_project_slug_shape(self) -> None:
        probe = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": {
                "ok": True,
                "data": {
                    "kind": "registered_project",
                    "project": {"slug": "웹-앱", "status": "active"},
                    "binding": {"bindingKind": "git_repository"},
                },
            },
        }
        normalized, resolution = inspect_tools.normalize_sorage_project_resolution(
            probe
        )
        self.assertTrue(normalized["contract_valid"])
        self.assertEqual(resolution["project_slug"], "웹-앱")

    def test_sorage_rejects_doctor_exit_code_mismatch(self) -> None:
        self.install_fake_sorage(doctor_exit_code=1)
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            sorage = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )
        self.assertEqual(sorage["status"], "degraded")
        self.assertFalse(sorage["probes"]["doctor"]["contract_valid"])

    def test_sorage_requires_dictionary_envelopes_and_nonempty_error_codes(
        self,
    ) -> None:
        base = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
        }
        list_data = {**base, "result": {"ok": True, "data": []}}
        normalized, data = inspect_tools.sorage_envelope_data(list_data)
        self.assertFalse(normalized["contract_valid"])
        self.assertIsNone(data)

        empty_error = {
            **base,
            "ok": False,
            "exit_code": 2,
            "result": {"ok": False, "error": {"code": ""}},
        }
        normalized, data = inspect_tools.sorage_envelope_data(empty_error)
        self.assertFalse(normalized["contract_valid"])
        self.assertEqual(normalized["error_code"], "invalid_error")
        self.assertIsNone(data)

        for code in ("private/path", "lowercase", "A" * 65):
            with self.subTest(code=code):
                unsafe_error = {
                    **base,
                    "ok": False,
                    "exit_code": 2,
                    "result": {"ok": False, "error": {"code": code}},
                }
                normalized, data = inspect_tools.sorage_envelope_data(unsafe_error)
                self.assertFalse(normalized["contract_valid"])
                self.assertEqual(normalized["error_code"], "invalid_error")
                self.assertIsNone(data)

        symbolic_error = {
            **base,
            "ok": False,
            "exit_code": 2,
            "result": {"ok": False, "error": {"code": "AMBIGUOUS_PROJECT"}},
        }
        normalized, data = inspect_tools.sorage_envelope_data(symbolic_error)
        self.assertTrue(normalized["contract_valid"])
        self.assertEqual(normalized["error_code"], "AMBIGUOUS_PROJECT")
        self.assertIsNone(data)

    def test_sorage_version_uses_the_bare_v01_contract(self) -> None:
        base = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
        }
        bare = {**base, "result": {"name": "sorage", "version": "v0.1.2"}}
        enveloped = {
            **base,
            "result": {
                "ok": True,
                "data": {"name": "sorage", "version": "v0.1.2"},
            },
        }
        self.assertTrue(inspect_tools.normalize_sorage_version(bare)["contract_valid"])
        self.assertFalse(
            inspect_tools.normalize_sorage_version(enveloped)["contract_valid"]
        )

    def test_sorage_directory_ignore_tracking_and_symlinks_block_readiness(
        self,
    ) -> None:
        cases = (
            "missing_skill",
            "marker_only",
            "partial_ignore",
            "symlinked",
            "descendant_symlinked",
            "tracked",
        )
        for case in cases:
            with self.subTest(case=case):
                self.install_fake_sorage()
                if case != "missing_skill":
                    self.install_sorage_skill()
                if case == "marker_only":
                    self.repository.joinpath(".gitignore").write_text(
                        ".sorage/INBOX.md\n", encoding="utf-8"
                    )
                elif case == "partial_ignore":
                    self.repository.joinpath(".gitignore").write_text(
                        ".sorage/*\n!.sorage/notes.md\n", encoding="utf-8"
                    )
                    self.repository.joinpath(".sorage").mkdir()
                    self.repository.joinpath(".sorage/notes.md").write_text(
                        "not derived\n", encoding="utf-8"
                    )
                else:
                    self.repository.joinpath(".gitignore").write_text(
                        ".sorage/\n", encoding="utf-8"
                    )
                if case == "tracked":
                    self.repository.joinpath(".sorage").mkdir()
                    self.repository.joinpath(".sorage/INBOX.md").write_text(
                        "derived\n", encoding="utf-8"
                    )
                    self.git("add", "-f", ".sorage/INBOX.md")
                elif case == "symlinked":
                    external = self.base / "external-sorage"
                    external.mkdir()
                    self.repository.joinpath(".sorage").symlink_to(
                        external, target_is_directory=True
                    )
                elif case == "descendant_symlinked":
                    self.repository.joinpath(".sorage").mkdir()
                    external = self.base / "external-marker"
                    external.write_text("derived\n", encoding="utf-8")
                    self.repository.joinpath(".sorage/INBOX.md").symlink_to(external)
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                ):
                    sorage = inspect_tools.inspect_sorage(
                        self.repository,
                        NORMAL_PROBE_TIMEOUT_SECONDS,
                        include_readiness=True,
                    )
                self.assertEqual(sorage["status"], "installed")
                self.assertEqual(sorage["readiness_status"], "degraded")
                if case == "marker_only":
                    self.assertFalse(sorage["configuration"][0]["ignored"])
                if case == "partial_ignore":
                    self.assertTrue(sorage["configuration"][0]["unignored"])
                    self.repository.joinpath(".sorage/notes.md").unlink()
                    self.repository.joinpath(".sorage").rmdir()
                if case == "tracked":
                    self.assertTrue(sorage["configuration"][0]["ignored"])
                    self.assertTrue(sorage["configuration"][0]["tracked"])
                if case == "symlinked":
                    self.assertTrue(sorage["configuration"][0]["symlinked"])
                    self.repository.joinpath(".sorage").unlink()
                if case == "descendant_symlinked":
                    self.assertTrue(sorage["configuration"][0]["tree_symlinked"])
                    self.repository.joinpath(".sorage/INBOX.md").unlink()
                    self.repository.joinpath(".sorage").rmdir()

    def test_sorage_rejects_invalid_project_resolution_and_unsupported_runtime(
        self,
    ) -> None:
        self.install_fake_sorage(project_data=[])
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            invalid_resolution = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )
        self.assertEqual(invalid_resolution["status"], "degraded")
        self.assertEqual(
            invalid_resolution["project_registration"]["status"], "unverifiable"
        )

        for error_code in (
            "AMBIGUOUS_PROJECT",
            "BINDING_DUPLICATE",
            "PROJECT_SLUG_CONFLICT",
            "VAULT_CONTAINMENT",
        ):
            with self.subTest(error_code=error_code):
                self.install_fake_sorage(project_error=error_code)
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools.platform, "system", return_value="Darwin"
                    ),
                    mock.patch.object(
                        inspect_tools.platform, "machine", return_value="arm64"
                    ),
                ):
                    native_error = inspect_tools.inspect_sorage(
                        self.repository,
                        NORMAL_PROBE_TIMEOUT_SECONDS,
                        include_readiness=True,
                    )
                self.assertEqual(native_error["status"], "installed")
                self.assertEqual(native_error["readiness_status"], "resolution_error")
                self.assertEqual(
                    native_error["project_registration"]["status"], "unverifiable"
                )
                self.assertTrue(
                    native_error["probes"]["project_resolve"]["contract_valid"]
                )
                self.assertEqual(
                    native_error["probes"]["project_resolve"]["error_code"],
                    error_code,
                )
                self.assert_sorage_private_fields_absent(native_error)

        self.install_fake_sorage(version="v0.2.0")
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Linux"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="x86_64"),
        ):
            unsupported = inspect_tools.inspect_sorage(
                self.repository,
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_readiness=True,
            )
        self.assertEqual(unsupported["status"], "degraded")
        self.assertEqual(
            unsupported["probes"]["doctor"]["reason"], "unsupported_runtime"
        )

    def test_dolgorae_requires_supported_machine_binary(self) -> None:
        capabilities = self.dolgorae_capabilities()
        _executable, digest = self.write_fake_dolgorae(capabilities)
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools, "is_arm64_macho", return_value=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            tool = inspect_tools.inspect_dolgorae(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )

        self.assertEqual(tool["status"], "installed")
        self.assertEqual(tool["version"], "0.1.2")
        self.assertTrue(tool["version_supported"])
        self.assertTrue(tool["identity_stable"])
        self.assertTrue(tool["arm64_macho"])
        self.assertTrue(tool["capabilities_compatible"])
        self.assertEqual(tool["executable_sha256"], digest)
        canonical = (
            json.dumps(capabilities, sort_keys=True, separators=(",", ":")).encode()
            + b"\n"
        )
        self.assertEqual(
            tool["capability_sha256"], hashlib.sha256(canonical).hexdigest()
        )

    def test_dolgorae_rejects_invalid_version_json(self) -> None:
        self.write_fake_dolgorae(self.dolgorae_capabilities())
        valid = {"name": "dolgorae", "version": "v0.1.2"}
        cases = [
            {"name": "other", "version": "v0.1.2"},
            {"name": "dolgorae"},
            valid | {"extra": True},
            {"name": "dolgorae", "version": 2},
            {"name": "dolgorae", "version": "0.1.2"},
            {"name": "dolgorae", "version": "vv0.1.2"},
            {"name": "dolgorae", "version": "v0.01.2"},
            {"name": "dolgorae", "version": "v0.1.2+"},
            {"schema_version": 1, "ok": True, "data": {"text": "dolgorae 0.1.1"}},
        ]
        outputs = [(json.dumps(case), 0, "") for case in cases]
        outputs.extend(
            [
                (json.dumps(valid) + json.dumps(valid), 0, ""),
                ('{"name":"other","name":"dolgorae","version":"v0.1.2"}', 0, ""),
                (json.dumps(valid), 5, ""),
                (json.dumps(valid), 0, "unexpected diagnostic"),
                ("dolgorae v0.1.2\n", 0, ""),
            ]
        )
        real_run = inspect_tools.run_command
        for output, exit_code, stderr in outputs:
            with self.subTest(output=output, exit_code=exit_code, stderr=stderr):

                def run(
                    command,
                    *args,
                    output=output,
                    exit_code=exit_code,
                    stderr=stderr,
                    **kwargs,
                ):
                    result = real_run(command, *args, **kwargs)
                    if command[1:] == ["version", "--json"]:
                        result.update(
                            stdout=output,
                            stderr=stderr,
                            exit_code=exit_code,
                            ok=exit_code == 0,
                        )
                    return result

                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(inspect_tools, "run_command", side_effect=run),
                ):
                    result = inspect_tools.inspect_dolgorae(
                        self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertIsNone(result["version"])
                self.assertEqual(result["status"], "degraded")

    def test_dolgorae_inspection_detects_executable_drift_after_probes(self) -> None:
        capabilities = self.dolgorae_capabilities()
        executable, _digest = self.write_fake_dolgorae(capabilities)
        real_run_command = inspect_tools.run_command
        probe_count = 0

        def run_and_replace(
            *arguments: object, **keywords: object
        ) -> dict[str, object]:
            nonlocal probe_count
            result = real_run_command(*arguments, **keywords)
            probe_count += 1
            if probe_count == 2:
                executable.write_text("replaced\n", encoding="utf-8")
            return result

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools, "is_arm64_macho", return_value=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
            mock.patch.object(
                inspect_tools, "run_command", side_effect=run_and_replace
            ),
        ):
            tool = inspect_tools.inspect_dolgorae(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )

        self.assertEqual(tool["status"], "degraded")
        self.assertFalse(tool["identity_stable"])

    def test_dolgorae_v010_and_prereleases_are_not_supported(self) -> None:
        self.assertFalse(inspect_tools.supported_dolgorae_version("0.1.0"))
        self.assertFalse(inspect_tools.supported_dolgorae_version("v0.1.1"))
        self.assertFalse(inspect_tools.supported_dolgorae_version("v0.1.3-rc.1"))
        self.assertFalse(inspect_tools.supported_dolgorae_version("v0.2.0"))
        self.assertTrue(inspect_tools.supported_dolgorae_version("v0.1.2"))
        self.assertTrue(inspect_tools.supported_dolgorae_version("0.1.99"))

    def test_dolgorae_capability_contract_rejects_incompatible_fields(self) -> None:
        mutations: list[tuple[str, tuple[str, ...], object]] = [
            ("version", ("dolgorae_version",), "0.1.3"),
            ("minimum_rpc_client", ("minimum_rpc_client_version",), 2),
            ("maximum_rpc_client", ("maximum_rpc_client_version",), 0),
            ("rpc_descriptor", ("rpc_descriptor_sha256",), "invalid"),
            (
                "carrier_root",
                ("controller_carrier_root",),
                "home/.dolgorae/other",
            ),
            ("transport", ("supported_transports",), []),
            ("launch_mode", ("profile_launch_mode",), "other"),
            ("control_mode", ("control_modes",), []),
            ("execution_lane", ("execution_lanes",), []),
            (
                "writer_support",
                ("lane_capabilities", "shared_readonly", "writer_support"),
                True,
            ),
            (
                "codex_mode",
                ("lane_capabilities", "shared_readonly", "codex_mode"),
                "default",
            ),
            (
                "command_execution",
                ("lane_capabilities", "shared_readonly", "command_execution"),
                "unbounded",
            ),
            ("credential_object", ("controller_credential",), {}),
            (
                "credential_schema_id",
                ("controller_credential", "schema_id"),
                "other",
            ),
            (
                "credential_schema_version",
                ("controller_credential", "schema_version"),
                2,
            ),
            (
                "credential_schema_digest",
                ("controller_credential", "schema_sha256"),
                "invalid",
            ),
            (
                "credential_byte_length",
                ("controller_credential", "capability_byte_length"),
                31,
            ),
            (
                "credential_encoding",
                ("controller_credential", "capability_encoding"),
                "base64",
            ),
            ("credential_same_uid", ("controller_credential", "same_uid"), False),
            (
                "credential_regular_file",
                ("controller_credential", "regular_file"),
                False,
            ),
            (
                "credential_symlinks",
                ("controller_credential", "symlinks"),
                "allowed",
            ),
            (
                "credential_exclusive",
                ("controller_credential", "create_exclusive"),
                False,
            ),
            (
                "credential_maximum_bytes",
                ("controller_credential", "maximum_file_bytes"),
                0,
            ),
            (
                "credential_descendant_pattern",
                ("controller_credential", "client_descendant_pattern"),
                "other",
            ),
            (
                "credential_principal",
                ("controller_credential", "normalized_principal"),
                "other",
            ),
            (
                "credential_generation",
                ("controller_credential", "initial_generation"),
                0,
            ),
            (
                "credential_kind",
                ("controller_credential", "accepted_kinds"),
                [],
            ),
            ("artifact_bounds_object", ("artifact_bounds",), {}),
            ("artifact_digest", ("artifact_bounds", "digest"), "other"),
            (
                "artifact_exact_length",
                ("artifact_bounds", "exact_byte_length"),
                False,
            ),
            (
                "artifact_maximum",
                ("artifact_bounds", "maximum_artifact_bytes"),
                0,
            ),
            (
                "artifact_chunk_maximum",
                ("artifact_bounds", "maximum_chunk_bytes"),
                0,
            ),
            (
                "artifact_inline_maximum",
                ("artifact_bounds", "maximum_inline_response_bytes"),
                0,
            ),
            (
                "artifact_visibility",
                ("artifact_bounds", "visibility_classes"),
                ["observer"],
            ),
            ("features_object", ("features",), {}),
            ("interactions_object", ("interactions",), {}),
            (
                "interaction_response_maximum",
                ("interactions", "maximum_response_bytes"),
                0,
            ),
            (
                "interaction_payload_maximum",
                ("interactions", "maximum_safe_payload_bytes"),
                0,
            ),
        ]
        mutations.extend(
            (f"protocol_{field}", (field,), 2)
            for field in (
                "machine_protocol_version",
                "event_protocol_version",
                "rpc_protocol_version",
                "timeline_protocol_version",
                "event_projection_version",
                "grpc_error_detail_version",
            )
        )
        mutations.extend(
            (f"feature_{field}", ("features", field), False)
            for field in (
                "controller_binding",
                "operator_capability",
                "operator_controller_reset",
                "profile_diagnostics",
                "profile_membership_repair",
                "profile_server_migration",
                "worker_controller_revalidation",
            )
        )

        self.assertFalse(inspect_tools.dolgorae_capabilities_compatible([], "0.1.2"))
        for name, path, replacement in mutations:
            with self.subTest(name=name):
                capabilities = copy.deepcopy(self.dolgorae_capabilities())
                container = capabilities
                for component in path[:-1]:
                    nested = container[component]
                    self.assertIsInstance(nested, dict)
                    container = nested
                container[path[-1]] = replacement
                self.assertFalse(
                    inspect_tools.dolgorae_capabilities_compatible(
                        capabilities, "0.1.2"
                    )
                )

        integer_fields = (
            ("machine_protocol_version",),
            ("event_protocol_version",),
            ("rpc_protocol_version",),
            ("timeline_protocol_version",),
            ("event_projection_version",),
            ("grpc_error_detail_version",),
            ("minimum_rpc_client_version",),
            ("controller_credential", "schema_version"),
            ("controller_credential", "initial_generation"),
            ("controller_credential", "capability_byte_length"),
            ("controller_credential", "maximum_file_bytes"),
        )
        for path in integer_fields:
            for wrong_type in (True, 1.0):
                with self.subTest(path=path, wrong_type=wrong_type):
                    capabilities = copy.deepcopy(self.dolgorae_capabilities())
                    container = capabilities
                    for component in path[:-1]:
                        container = container[component]
                    expected = container[path[-1]]
                    container[path[-1]] = (
                        float(expected) if type(wrong_type) is float else wrong_type
                    )
                    self.assertFalse(
                        inspect_tools.dolgorae_capabilities_compatible(
                            capabilities, "0.1.2"
                        )
                    )

        widened_rpc_range = self.dolgorae_capabilities()
        widened_rpc_range["maximum_rpc_client_version"] = 2
        self.assertTrue(
            inspect_tools.dolgorae_capabilities_compatible(widened_rpc_range, "0.1.2")
        )

    def test_dolgorae_machine_envelope_rejects_structural_drift(self) -> None:
        envelope = {
            "schema_version": 2,
            "ok": True,
            "command": "runtime.capabilities",
            "invocation_id": "019d0000-0000-7000-8000-000000000000",
            "data": self.dolgorae_capabilities(),
        }
        raw_probe = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "stdout": "",
            "stderr": "",
        }
        probe = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": envelope,
        }
        self.assertTrue(
            inspect_tools.valid_dolgorae_envelope(
                probe, raw_probe, "runtime.capabilities"
            )
        )

        mutations = {
            "unknown key": lambda item: item.__setitem__("extra", True),
            "schema": lambda item: item.__setitem__("schema_version", 1),
            "float schema": lambda item: item.__setitem__("schema_version", 2.0),
            "not ok": lambda item: item.__setitem__("ok", False),
            "command": lambda item: item.__setitem__("command", "other"),
            "invocation": lambda item: item.__setitem__("invocation_id", "invalid"),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                changed_probe = copy.deepcopy(probe)
                mutate(changed_probe["result"])
                self.assertFalse(
                    inspect_tools.valid_dolgorae_envelope(
                        changed_probe, raw_probe, "runtime.capabilities"
                    )
                )

        contaminated = copy.deepcopy(raw_probe)
        contaminated["stderr"] = "unexpected"
        self.assertFalse(
            inspect_tools.valid_dolgorae_envelope(
                probe, contaminated, "runtime.capabilities"
            )
        )

    def test_dolgorae_inspection_rejects_incompatible_capabilities(self) -> None:
        capabilities = self.dolgorae_capabilities()
        capabilities["controller_carrier_root"] = "home/.dolgorae/other"
        self.write_fake_dolgorae(capabilities)
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools, "is_arm64_macho", return_value=True),
            mock.patch.object(inspect_tools.platform, "system", return_value="Darwin"),
            mock.patch.object(inspect_tools.platform, "machine", return_value="arm64"),
        ):
            tool = inspect_tools.inspect_dolgorae(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )

        self.assertEqual(tool["status"], "degraded")
        self.assertFalse(tool["capabilities_compatible"])
        self.assertEqual(
            tool["probes"]["capabilities"]["error_code"],
            "incompatible_capabilities",
        )

    def test_dolgorae_inspection_distinguishes_unknown_and_unsupported_versions(
        self,
    ) -> None:
        for version in ("invalid", "0.1.0", "0.1.1"):
            with self.subTest(version=version):
                self.write_fake_dolgorae(
                    self.dolgorae_capabilities(version), version=version
                )
                with mock.patch.dict(os.environ, self.environment, clear=True):
                    tool = inspect_tools.inspect_dolgorae(
                        self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(tool["status"], "degraded")
                self.assertFalse(tool["version_supported"])
                if version == "invalid":
                    self.assertEqual(
                        tool["probes"]["version"]["error_code"],
                        "unexpected_version_envelope",
                    )
                    self.assertEqual(
                        tool["probes"]["capabilities"]["error_code"],
                        "version_unknown",
                    )

    def test_dolgorae_inspection_preserves_version_probe_failures(self) -> None:
        self.write_fake_dolgorae(self.dolgorae_capabilities())
        for stdout, execution_error, expected_code in (
            ("not-json", None, "invalid_json"),
            ('{"name":"dolgorae"} trailing', None, "invalid_json"),
            ('{"name":"a","name":"b"}', None, "invalid_json"),
            ("{} {}", None, "invalid_json"),
            ("", "execution_failed", "execution_failed"),
            ("{}", None, "unexpected_version_envelope"),
        ):
            with self.subTest(stdout=stdout, execution_error=execution_error):
                raw_probe = {
                    "attempted": True,
                    "ok": execution_error is None,
                    "exit_code": 0 if execution_error is None else None,
                    "timed_out": False,
                    "stdout": stdout,
                    "stderr": "",
                }
                if execution_error:
                    raw_probe["error_code"] = execution_error
                with (
                    mock.patch.dict(os.environ, self.environment, clear=True),
                    mock.patch.object(
                        inspect_tools, "run_command", return_value=raw_probe
                    ),
                ):
                    tool = inspect_tools.inspect_dolgorae(
                        self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(tool["status"], "degraded")
                self.assertEqual(tool["probes"]["version"]["error_code"], expected_code)
                self.assertIsNone(tool["version"])

    def test_dolgorae_inspection_preserves_capabilities_probe_failure(self) -> None:
        executable = self.bin_directory / "dolgorae"
        executable.write_text(
            f"""#!{sys.executable}
import json
import sys
if sys.argv[1:] == ["version", "--json"]:
    print(json.dumps({{"name": "dolgorae", "version": "v0.1.2"}}))
elif sys.argv[1:] == ["runtime", "capabilities"]:
    print("not-json")
else:
    raise SystemExit(2)
""",
            encoding="utf-8",
        )
        executable.chmod(0o700)
        with mock.patch.dict(os.environ, self.environment, clear=True):
            tool = inspect_tools.inspect_dolgorae(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )

        self.assertEqual(tool["status"], "degraded")
        self.assertEqual(tool["probes"]["capabilities"]["error_code"], "invalid_json")

    def test_dolgorae_inspection_skips_unsafe_executable(self) -> None:
        unsafe_bin = self.home / ".aquarium-dev/bin"
        unsafe_bin.mkdir(parents=True)
        executable, _digest = self.write_fake_dolgorae(self.dolgorae_capabilities())
        executable.replace(unsafe_bin / "dolgorae")
        unsafe_environment = self.environment | {"PATH": f"{unsafe_bin}:/usr/bin:/bin"}
        with (
            mock.patch.dict(os.environ, unsafe_environment, clear=True),
            mock.patch.object(inspect_tools, "run_command") as run_command,
        ):
            tool = inspect_tools.inspect_dolgorae(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )

        run_command.assert_not_called()
        self.assertEqual(tool["status"], "degraded")
        self.assertFalse(tool["safe_location"])
        self.assertEqual(tool["probes"]["version"]["reason"], "executable_unsafe")
        self.assertEqual(tool["probes"]["capabilities"]["reason"], "executable_unsafe")

    def test_dolgorae_inspection_skips_symlinked_executable(self) -> None:
        target = self.base / "dolgorae-target"
        executable, _digest = self.write_fake_dolgorae(self.dolgorae_capabilities())
        executable.replace(target)
        (self.bin_directory / "dolgorae").symlink_to(target)
        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools, "run_command") as run_command,
        ):
            tool = inspect_tools.inspect_dolgorae(
                self.repository, NORMAL_PROBE_TIMEOUT_SECONDS
            )

        run_command.assert_not_called()
        self.assertTrue(tool["symlinked"])
        self.assertEqual(tool["status"], "degraded")
        self.assertEqual(tool["probes"]["version"]["reason"], "executable_unsafe")

    def test_dolgorae_arm64_macho_detection(self) -> None:
        arm64 = self.base / "arm64"
        arm64_dylib = self.base / "arm64-dylib"
        x86_64 = self.base / "x86_64"
        short = self.base / "short"
        arm64.write_bytes(
            b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01\x00\x00\x00\x00\x02\x00\x00\x00"
        )
        arm64_dylib.write_bytes(
            b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01\x00\x00\x00\x00\x06\x00\x00\x00"
        )
        x86_64.write_bytes(
            b"\xcf\xfa\xed\xfe\x07\x00\x00\x01\x00\x00\x00\x00\x02\x00\x00\x00"
        )
        short.write_bytes(b"\xcf\xfa")

        self.assertTrue(inspect_tools.is_arm64_macho(arm64))
        self.assertFalse(inspect_tools.is_arm64_macho(arm64_dylib))
        self.assertFalse(inspect_tools.is_arm64_macho(x86_64))
        self.assertFalse(inspect_tools.is_arm64_macho(short))
        self.assertFalse(inspect_tools.is_arm64_macho(self.base / "missing"))

    def test_removed_global_flags_are_rejected(self) -> None:
        for flag in ("--verify-dolgorae-release", "--include-ouroboros"):
            with self.subTest(flag=flag):
                output = io.StringIO()
                with (
                    mock.patch.object(
                        sys,
                        "argv",
                        [
                            "inspect_tools.py",
                            "--repository",
                            str(self.repository),
                            flag,
                        ],
                    ),
                    mock.patch.object(sys, "stdout", output),
                ):
                    exit_code = inspect_tools.main()

                self.assertEqual(exit_code, 2)
                self.assertEqual(
                    json.loads(output.getvalue())["error"]["code"],
                    "invalid_arguments",
                )

    def test_inspector_cli_routes_sorage_preflight_confirmation(self) -> None:
        output = io.StringIO()
        result = {"schema_version": inspect_tools.SCHEMA_VERSION}
        with (
            mock.patch.object(
                sys,
                "argv",
                [
                    "inspect_tools.py",
                    "--repository",
                    str(self.repository),
                    "--include-sorage",
                    "--sorage-upgrade-preflight-complete",
                ],
            ),
            mock.patch.object(inspect_tools, "inspect", return_value=result) as inspect,
            mock.patch.object(sys, "stdout", output),
        ):
            exit_code = inspect_tools.main()

        self.assertEqual(exit_code, 0)
        inspect.assert_called_once_with(
            str(self.repository),
            10.0,
            include_podway=False,
            include_sorage=True,
            sorage_upgrade_preflight_complete=True,
            require_mulgae_mcp=False,
            expected_mulgae_mcp=None,
            expected_gaori_mcp=None,
            expected_sorage_mcp=None,
            include_haepari=False,
            haepari_resource=None,
            include_project_toolchains=False,
        )
        self.assertEqual(json.loads(output.getvalue()), result)

    def test_configured_tools_are_normalized_without_config_contents(self) -> None:
        self.install_fake_tools()
        self.repository.joinpath(".sanho.json").write_text(
            "secret-value\n", encoding="utf-8"
        )
        self.repository.joinpath(".sanho_base.json").write_text(
            "{}\n", encoding="utf-8"
        )
        self.repository.joinpath(".mulgae").mkdir()
        self.repository.joinpath(".mulgae/config.yaml").write_text(
            "version: 5\ncredential: hidden\n",
            encoding="utf-8",
        )
        self.repository.joinpath(".mulgae/local.yaml").write_text(
            "version: 5\nnative_home: /private/home\n", encoding="utf-8"
        )
        self.repository.joinpath(".mulgae/local.yaml").chmod(0o600)
        self.repository.joinpath(".gaori").mkdir()
        self.repository.joinpath(".gaori/tester.yaml").write_text(
            "schema_version: 2\n", encoding="utf-8"
        )
        self.repository.joinpath(".gaori/tester/rules").mkdir(parents=True)
        self.repository.joinpath(".gaori/tester/rules/generic-v1.yaml").write_text(
            "id: generic-v1\n", encoding="utf-8"
        )
        self.repository.joinpath(".gitignore").write_text(
            ".sanho.json\n.sanho_base.json\n/.mulgae/*\n!/.mulgae/config.yaml\n"
            ".gaori/*\n!.gaori/tester.yaml\n!.gaori/tester/\n"
            ".gaori/tester/*\n!.gaori/tester/rules/\n"
            ".gaori/tester/rules/*\n!.gaori/tester/rules/*.yaml\n",
            encoding="utf-8",
        )
        for name in ("lore-commits", "lore-query", "lore-setup"):
            self.install_lora_skill(name)
        self.install_deslop_skill()
        completed = self.inspect()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertNotIn("secret-value", completed.stdout)
        self.assertNotIn("credential: hidden", completed.stdout)
        tools = json.loads(completed.stdout)["tools"]
        self.assertEqual(tools["sanho"]["version"], "v0.2.10")
        self.assertTrue(tools["sanho"]["version_supported"])
        self.assertEqual(tools["sanho"]["status"], "configured")
        self.assertFalse(tools["sanho"]["agent_skill"]["present"])
        self.assertNotIn("secret-project", completed.stdout)
        self.assertNotIn("git@example.invalid", completed.stdout)
        self.assertNotIn("secret detail", completed.stdout)
        self.assertNotIn("secret complete stdout", completed.stdout)
        self.assertNotIn("secret complete stderr", completed.stdout)
        self.assertNotIn("/private/codex-home", completed.stdout)
        self.assertNotIn("/private/personal", completed.stdout)
        self.assertNotIn("/private/work", completed.stdout)
        self.assertEqual(
            tools["sanho"]["probes"]["status"]["result"]["sync_preview"][
                "conflict_count"
            ],
            1,
        )
        self.assertEqual(tools["mulgae"]["version"], "v0.1.28")
        self.assertTrue(tools["mulgae"]["version_supported"])
        expected_mulgae_status = (
            "configured"
            if platform.system() == "Darwin"
            and platform.machine() in {"arm64", "aarch64"}
            else "degraded"
        )
        self.assertEqual(tools["mulgae"]["status"], expected_mulgae_status)
        self.assertFalse(tools["mulgae"]["agent_skill"]["present"])
        self.assertEqual(tools["mulgae"]["mcp_registration"]["status"], "unavailable")
        mulgae_configuration = {
            entry["path"]: entry for entry in tools["mulgae"]["configuration"]
        }
        self.assertFalse(mulgae_configuration[".mulgae/config.yaml"]["ignored"])
        self.assertTrue(mulgae_configuration[".mulgae/local.yaml"]["ignored"])
        self.assertTrue(mulgae_configuration[".mulgae/local.yaml"]["mode_0600"])
        self.assertTrue(mulgae_configuration[".mulgae/runtime/"]["ignored"])
        self.assertEqual(set(tools["mulgae"]["probes"]), {"version", "doctor"})
        self.assertEqual(
            tools["mulgae"]["health"]["configured_readiness"]["state"], "ready"
        )
        self.assertEqual(tools["mulgae"]["health"]["config_v3"]["status"], "verified")
        zcode = tools["mulgae"]["provider_inventory"][0]
        self.assertEqual(zcode["binary_available"]["status"], "verified")
        self.assertEqual(zcode["cli_compatible"]["eligibility"], "eligible")
        self.assertEqual(tools["gaori"]["version"], "v0.1.20")
        self.assertTrue(tools["gaori"]["version_supported"])
        self.assertEqual(tools["gaori"]["status"], "configured")
        self.assertFalse(tools["gaori"]["agent_skill"]["present"])
        self.assertEqual(tools["gaori"]["mcp_registration"]["status"], "unavailable")
        self.assertTrue(tools["gaori"]["probes"]["config_check"]["ok"])
        gaori_configuration = {
            entry["path"]: entry for entry in tools["gaori"]["configuration"]
        }
        self.assertFalse(gaori_configuration[".gaori/tester.yaml"]["ignored"])
        self.assertFalse(gaori_configuration[".gaori/tester/rules/"]["ignored"])
        self.assertTrue(gaori_configuration[".gaori/toolchain.yaml"]["ignored"])

    def test_deslop_installation_with_extra_file_is_degraded(self) -> None:
        skill_directory = self.install_deslop_skill()
        skill_directory.joinpath("EXTRA.txt").write_text(
            "unexpected\n", encoding="utf-8"
        )

        deslop = json.loads(self.inspect_global().stdout)["tools"]["deslop"]

        self.assertEqual(deslop["status"], "degraded")
        self.assertFalse(deslop["installed"])
        self.assertEqual(
            deslop["agent_skill"]["installations"][0]["unexpected_entries"],
            ["EXTRA.txt"],
        )

    def test_deslop_invalid_frontmatter_is_degraded(self) -> None:
        self.install_deslop_skill(name="wrong-name")
        deslop = json.loads(self.inspect_global().stdout)["tools"]["deslop"]
        self.assertEqual(deslop["status"], "degraded")
        self.assertFalse(deslop["installed"])
        self.assertFalse(deslop["agent_skill"]["installations"][0]["frontmatter_valid"])

    def test_deslop_incomplete_installation_is_degraded(self) -> None:
        (self.codex_home / "skills/deslop").mkdir(parents=True)
        deslop = json.loads(self.inspect_global().stdout)["tools"]["deslop"]
        self.assertEqual(deslop["status"], "degraded")
        self.assertFalse(deslop["installed"])
        self.assertFalse(
            deslop["agent_skill"]["installations"][0]["skill_file_present"]
        )

    def test_deslop_installation_without_license_is_degraded(self) -> None:
        self.install_deslop_skill(include_license=False)
        deslop = json.loads(self.inspect_global().stdout)["tools"]["deslop"]
        self.assertEqual(deslop["status"], "degraded")
        self.assertFalse(deslop["installed"])
        self.assertFalse(
            deslop["agent_skill"]["installations"][0]["license_file_present"]
        )

    def test_deslop_duplicate_installations_are_degraded(self) -> None:
        self.install_deslop_skill()
        self.install_deslop_skill(root=self.home / ".agents/skills")
        deslop = json.loads(self.inspect_global().stdout)["tools"]["deslop"]
        self.assertEqual(deslop["status"], "degraded")
        self.assertFalse(deslop["installed"])
        self.assertTrue(deslop["agent_skill"]["duplicate"])
        self.assertEqual(len(deslop["agent_skill"]["installations"]), 2)

    def test_deslop_symlink_installation_is_degraded(self) -> None:
        source = self.install_deslop_skill(root=self.base / "source-skills")
        target_root = self.codex_home / "skills"
        target_root.mkdir(parents=True, exist_ok=True)
        target_root.joinpath("deslop").symlink_to(source, target_is_directory=True)
        deslop = json.loads(self.inspect_global().stdout)["tools"]["deslop"]
        self.assertEqual(deslop["status"], "degraded")
        self.assertFalse(deslop["installed"])
        self.assertTrue(deslop["agent_skill"]["installations"][0]["symlinked"])

    def test_repository_trusts_korean_skill_presence_in_codex_home(self) -> None:
        target = self.codex_home / "skills/humanize-korean"
        target.mkdir(parents=True)

        skill = json.loads(self.inspect().stdout)["trusted_global_skills"][
            "humanize-korean"
        ]

        self.assertEqual(skill["canonical_path"], str(target))
        self.assertTrue(skill["present"])
        self.assertEqual(skill["verification_scope"], "presence_only")

    def test_writing_skill_installations_are_structurally_unverifiable(self) -> None:
        self.install_humanizer_skill()
        self.install_im_not_ai_skill()

        tools = json.loads(self.inspect_global().stdout)["tools"]

        humanizer = tools["humanizer"]
        self.assertTrue(humanizer["installed"])
        self.assertEqual(humanizer["status"], "unverifiable")
        self.assertEqual(humanizer["version"], "2.11.1")
        self.assertTrue(humanizer["version_supported"])
        self.assertEqual(humanizer["supported_range"], ">=2.11.1")
        self.assertEqual(
            humanizer["expected_target"],
            str(self.home / ".agents/skills/humanizer"),
        )
        self.assertEqual(
            humanizer["agent_skill"]["installations"][0]["unexpected_entries"],
            [],
        )

        im_not_ai = tools["im-not-ai"]
        self.assertTrue(im_not_ai["installed"])
        self.assertEqual(im_not_ai["status"], "unverifiable")
        self.assertIsNone(im_not_ai["version"])
        self.assertIsNone(im_not_ai["version_supported"])
        self.assertEqual(im_not_ai["supported_range"], ">=2.3.2")
        self.assertEqual(
            im_not_ai["expected_target"],
            str(self.codex_home / "skills/humanize-korean"),
        )
        self.assertEqual(
            im_not_ai["agent_skill"]["installations"][0]["unexpected_entries"],
            [],
        )

    def test_writing_skill_extra_missing_and_symlinked_files(self) -> None:
        humanizer = self.install_humanizer_skill()
        humanizer.joinpath("README.md").write_text("extra\n", encoding="utf-8")
        im_not_ai = self.install_im_not_ai_skill()
        im_not_ai.joinpath("references/future.md").write_text(
            "release-owned\n", encoding="utf-8"
        )

        tools = json.loads(self.inspect_global().stdout)["tools"]

        self.assertEqual(tools["humanizer"]["status"], "unverifiable")
        self.assertTrue(tools["humanizer"]["installed"])
        self.assertEqual(
            tools["humanizer"]["agent_skill"]["installations"][0]["unexpected_entries"],
            [],
        )
        self.assertEqual(tools["im-not-ai"]["status"], "unverifiable")
        self.assertTrue(tools["im-not-ai"]["installed"])
        self.assertEqual(
            tools["im-not-ai"]["agent_skill"]["installations"][0]["unexpected_entries"],
            [],
        )

        shutil.rmtree(self.codex_home / "skills/humanize-korean")
        self.install_im_not_ai_skill(include_license=False)
        im_not_ai = json.loads(self.inspect_global().stdout)["tools"]["im-not-ai"]
        self.assertEqual(im_not_ai["status"], "degraded")
        self.assertFalse(im_not_ai["installed"])

        shutil.rmtree(self.codex_home / "skills/humanize-korean")
        source = self.install_im_not_ai_skill(root=self.base / "source-skills")
        (self.codex_home / "skills").mkdir(parents=True, exist_ok=True)
        (self.codex_home / "skills/humanize-korean").symlink_to(
            source, target_is_directory=True
        )
        im_not_ai = json.loads(self.inspect_global().stdout)["tools"]["im-not-ai"]
        self.assertEqual(im_not_ai["status"], "degraded")
        self.assertTrue(im_not_ai["agent_skill"]["installations"][0]["symlinked"])

    def test_writing_skill_duplicates_and_invalid_frontmatter_are_degraded(
        self,
    ) -> None:
        self.install_humanizer_skill(name="wrong-name")
        self.install_humanizer_skill(root=self.codex_home / "skills")

        humanizer = json.loads(self.inspect_global().stdout)["tools"]["humanizer"]

        self.assertEqual(humanizer["status"], "degraded")
        self.assertFalse(humanizer["installed"])
        self.assertTrue(humanizer["agent_skill"]["duplicate"])
        self.assertTrue(
            any(
                not installation["frontmatter_valid"]
                for installation in humanizer["agent_skill"]["installations"]
            )
        )

    def test_humanizer_active_home_candidate_and_korean_shared_copy(self) -> None:
        humanizer_target = self.install_humanizer_skill(
            root=self.codex_home / "skills", version="3.0.0"
        )
        self.install_im_not_ai_skill(root=self.home / ".agents/skills")

        tools = json.loads(self.inspect_global().stdout)["tools"]

        self.assertEqual(tools["humanizer"]["status"], "unverifiable")
        self.assertTrue(tools["humanizer"]["installed"])
        self.assertEqual(tools["humanizer"]["expected_target"], str(humanizer_target))
        self.assertEqual(tools["im-not-ai"]["status"], "degraded")
        self.assertFalse(tools["im-not-ai"]["installed"])

        trusted = json.loads(self.inspect().stdout)["trusted_global_skills"][
            "humanizer"
        ]
        self.assertEqual(trusted["canonical_path"], str(humanizer_target))
        self.assertTrue(trusted["present"])

    def test_humanizer_active_default_home_candidate(self) -> None:
        target = self.install_humanizer_skill(root=self.home / ".codex/skills")
        self.environment.pop("CODEX_HOME")

        humanizer = json.loads(self.inspect_global().stdout)["tools"]["humanizer"]

        self.assertEqual(humanizer["expected_target"], str(target))
        self.assertTrue(humanizer["installed"])

    def test_humanizer_accepts_stable_versions_at_or_above_minimum(self) -> None:
        for version, supported in (
            ("2.11.0", False),
            ("2.11.1", True),
            ("3.0.0", True),
            ("3.0.0rc1", False),
        ):
            with self.subTest(version=version):
                shutil.rmtree(
                    self.home / ".agents/skills/humanizer", ignore_errors=True
                )
                self.install_humanizer_skill(version=version)
                humanizer = json.loads(self.inspect_global().stdout)["tools"][
                    "humanizer"
                ]
                self.assertEqual(humanizer["installed"], supported)
                self.assertEqual(humanizer["version_supported"], supported)

    def test_humanizer_other_codex_home_is_independent(self) -> None:
        self.install_humanizer_skill(root=self.codex_home / "skills")
        other_home = self.home / ".codex-work"
        self.install_humanizer_skill(root=other_home / "skills")
        (self.home / ".codex-linked").symlink_to(other_home, target_is_directory=True)

        humanizer = json.loads(self.inspect_global().stdout)["tools"]["humanizer"]

        self.assertFalse(humanizer["agent_skill"]["duplicate"])
        self.assertTrue(humanizer["installed"])

    def test_humanizer_active_and_shared_copies_are_duplicate(self) -> None:
        self.install_humanizer_skill(root=self.codex_home / "skills")
        self.install_humanizer_skill()

        humanizer = json.loads(self.inspect_global().stdout)["tools"]["humanizer"]

        self.assertTrue(humanizer["agent_skill"]["duplicate"])
        self.assertFalse(humanizer["installed"])

    def test_humanizer_rejects_extra_symlink(self) -> None:
        skill = self.install_humanizer_skill(version="3.0.0")
        skill.joinpath("reference.md").symlink_to(skill / "SKILL.md")

        humanizer = json.loads(self.inspect_global().stdout)["tools"]["humanizer"]

        self.assertEqual(humanizer["status"], "degraded")
        self.assertEqual(
            humanizer["agent_skill"]["installations"][0]["unexpected_entries"],
            ["reference.md"],
        )

    def test_humanizer_rejects_unreadable_extra_directory(self) -> None:
        skill = self.install_humanizer_skill(version="3.0.0")

        def incomplete_walk(directory, *, followlinks, onerror):
            yield directory, ["reference"], ["SKILL.md", "LICENSE"]
            onerror(PermissionError("reference directory is unreadable"))

        with mock.patch("inspect_tools.os.walk", side_effect=incomplete_walk):
            result = inspect_tools.inspect_writing_skill(
                skill_name="humanizer",
                expected_files=inspect_tools.HUMANIZER_SKILL_FILES,
                expected_target=skill,
                minimum_version=inspect_tools.HUMANIZER_MINIMUM_VERSION,
                roots=(skill.parent,),
            )

        self.assertFalse(result["installed"])
        self.assertEqual(result["status"], "degraded")
        self.assertEqual(
            result["agent_skill"]["installations"][0]["unexpected_entries"],
            ["<unsafe-or-unreadable>"],
        )

    def test_writing_skill_version_reader_rejects_a_special_skill_file(self) -> None:
        skill_directory = self.home / ".agents/skills/humanizer"
        skill_directory.mkdir(parents=True)
        skill_directory.joinpath("SKILL.md").mkdir()
        skill_directory.joinpath("LICENSE").write_text(
            "MIT License\n", encoding="utf-8"
        )

        with mock.patch(
            "inspect_tools.frontmatter_version",
            side_effect=AssertionError("unsafe version read"),
        ) as version_reader:
            humanizer = json.loads(self.inspect_global().stdout)["tools"]["humanizer"]

        version_reader.assert_not_called()
        self.assertFalse(humanizer["installed"])
        self.assertEqual(humanizer["status"], "degraded")

    def test_im_not_ai_target_uses_active_codex_home(self) -> None:
        self.install_im_not_ai_skill()

        im_not_ai = json.loads(self.inspect_global().stdout)["tools"]["im-not-ai"]

        self.assertEqual(
            im_not_ai["expected_target"],
            str(self.codex_home / "skills/humanize-korean"),
        )
        self.assertTrue(im_not_ai["installed"])

    def test_im_not_ai_defaults_to_dot_codex_home(self) -> None:
        self.install_im_not_ai_skill(root=self.home / ".codex/skills")
        self.environment.pop("CODEX_HOME")

        im_not_ai = json.loads(self.inspect_global().stdout)["tools"]["im-not-ai"]

        self.assertEqual(
            im_not_ai["expected_target"],
            str(self.home / ".codex/skills/humanize-korean"),
        )
        self.assertTrue(im_not_ai["installed"])

    def test_im_not_ai_other_codex_home_is_independent(self) -> None:
        self.install_im_not_ai_skill()
        self.install_im_not_ai_skill(root=self.home / ".codex/skills")

        im_not_ai = json.loads(self.inspect_global().stdout)["tools"]["im-not-ai"]

        self.assertTrue(im_not_ai["installed"])
        self.assertFalse(im_not_ai["agent_skill"]["duplicate"])

    def test_im_not_ai_shared_copy_is_duplicate(self) -> None:
        self.install_im_not_ai_skill()
        self.install_im_not_ai_skill(root=self.home / ".agents/skills")

        im_not_ai = json.loads(self.inspect_global().stdout)["tools"]["im-not-ai"]

        self.assertFalse(im_not_ai["installed"])
        self.assertEqual(im_not_ai["status"], "degraded")
        self.assertTrue(im_not_ai["agent_skill"]["duplicate"])

    def test_im_not_ai_target_resolves_relative_codex_home(self) -> None:
        relative_home = Path("relative-codex")
        self.install_im_not_ai_skill(root=self.base / relative_home / "skills")
        self.environment["CODEX_HOME"] = str(relative_home)

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(inspect_tools.Path, "cwd", return_value=self.base),
        ):
            im_not_ai = inspect_tools.inspect_im_not_ai()

        self.assertEqual(
            im_not_ai["expected_target"],
            str(self.base / relative_home / "skills/humanize-korean"),
        )
        self.assertTrue(im_not_ai["installed"])
        self.assertEqual(im_not_ai["status"], "unverifiable")

    def test_symlinked_writing_skill_root_is_not_walked(self) -> None:
        external_home = self.base / "external-codex"
        self.install_im_not_ai_skill(root=external_home / "skills")
        symlink_home = self.base / "codex-link"
        symlink_home.symlink_to(external_home, target_is_directory=True)
        self.environment["CODEX_HOME"] = str(symlink_home)

        im_not_ai = json.loads(self.inspect_global().stdout)["tools"]["im-not-ai"]

        installation = im_not_ai["agent_skill"]["installations"][0]
        self.assertTrue(installation["symlinked"])
        self.assertEqual(installation["unexpected_entries"], ["<unsafe-or-unreadable>"])

    def test_symlinked_codex_home_is_not_traversed_for_skills(self) -> None:
        external_home = self.base / "external-codex"
        self.install_gaori_skill(root=external_home / "skills")
        symlink_home = self.base / "codex-link"
        symlink_home.symlink_to(external_home, target_is_directory=True)
        self.environment["CODEX_HOME"] = str(symlink_home)

        skill = json.loads(self.inspect_global().stdout)["tools"]["gaori"][
            "paired_skill"
        ]

        self.assertEqual(skill["status"], "degraded")
        installation = skill["installations"][0]
        self.assertTrue(installation["symlinked"])
        self.assertFalse(installation["frontmatter_valid"])
        self.assertTrue(all(item["sha256"] is None for item in installation["files"]))

    def test_deep_symlinked_codex_home_ancestor_is_not_traversed(self) -> None:
        external_home = self.base / "external-codex"
        self.install_gaori_skill(root=external_home / "nested/skills")
        linked_parent = self.base / "linked-parent"
        linked_parent.symlink_to(external_home, target_is_directory=True)
        self.environment["CODEX_HOME"] = str(linked_parent / "nested")

        skill = json.loads(self.inspect_global().stdout)["tools"]["gaori"][
            "paired_skill"
        ]

        self.assertEqual(skill["status"], "degraded")
        installation = skill["installations"][0]
        self.assertTrue(installation["symlinked"])
        self.assertTrue(all(item["sha256"] is None for item in installation["files"]))

    def test_codex_home_symlink_before_dotdot_is_not_normalized_away(self) -> None:
        external = self.base / "external-codex"
        (external / "child").mkdir(parents=True)
        self.install_gaori_skill(root=external / "skills")
        self.install_gaori_skill(root=self.base / "skills")
        jump = self.base / "jump"
        jump.symlink_to(external / "child", target_is_directory=True)
        self.environment["CODEX_HOME"] = str(jump / "..")

        skill = json.loads(self.inspect_global().stdout)["tools"]["gaori"][
            "paired_skill"
        ]

        self.assertEqual(skill["status"], "degraded")
        self.assertTrue(skill["installations"][0]["symlinked"])
        self.assertTrue(
            all(item["sha256"] is None for item in skill["installations"][0]["files"])
        )

    def test_matching_managed_procedures_are_ready_only_on_supported_platform(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        completed = self.inspect(include_podway=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        podway = json.loads(completed.stdout)["tools"]["podway"]
        platform_supported = platform.system() == "Darwin" and platform.machine() in {
            "arm64",
            "aarch64",
        }
        self.assertTrue(
            all(item["matches_source"] for item in podway["managed_procedures"])
        )
        self.assertTrue(
            all(
                item["source_state"] == "canonical"
                for item in podway["managed_procedures"]
            )
        )
        self.assertTrue(
            all(
                item["handler_contract_status"] == "compatible"
                and item["handler_contract_reasons"] == []
                for item in podway["managed_procedures"]
            )
        )
        self.assertEqual(
            podway["migration_kinds"],
            {"product_rename": False, "runtime_contract": False},
        )
        self.assertEqual(
            podway["readiness_status"],
            "ready" if platform_supported else "degraded",
        )
        self.assertEqual(
            podway["status"], "configured" if platform_supported else "degraded"
        )

    def test_help_and_default_inspection_work_without_site_packages(self) -> None:
        help_result = subprocess.run(
            [sys.executable, "-S", str(SCRIPT), "--help"],
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("--repository", help_result.stdout)

        inspection = subprocess.run(
            [
                sys.executable,
                "-S",
                str(SCRIPT),
                "--repository",
                str(self.repository),
            ],
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(inspection.returncode, 0, inspection.stderr)
        self.assertEqual(
            json.loads(inspection.stdout)["schema_version"],
            "aquarium-dev-setup-inspection.v25",
        )

    def test_missing_pyyaml_degrades_only_podway_handler_checks(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
            mock.patch("inspect_tools.yaml", None),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertTrue(
            all(
                entry["handler_contract_status"] == "not_checked"
                and entry["handler_contract_reasons"] == ["pyyaml_unavailable"]
                for entry in podway["managed_procedures"]
            )
        )
        for entry in podway["managed_procedures"]:
            self.assertNotIn("ready", entry["review_route_readiness"].values())

    def test_review_routes_require_complete_qualified_declarations(self) -> None:
        canonical = (
            inspect_tools.PODWAY_SOURCE_DIRECTORY / "aquarium-task-v2.yaml"
        ).read_bytes()
        document = yaml.safe_load(canonical)
        declarations = [
            item
            for definition in document["node_definitions"].values()
            for item in definition.get("items", [])
            if item["id"] == "review-route"
        ]
        declarations[0]["choices"].remove("subagent-review")
        content = yaml.safe_dump(document).encode()
        self.assertEqual(
            inspect_tools.inspect_podway_review_routes(content, qualified=True)[
                "subagent-review"
            ],
            "unavailable",
        )
        status, _ = inspect_tools.inspect_podway_handler_contract(
            "aquarium-task-v2.yaml", content, canonical
        )
        self.assertEqual(status, "incompatible")
        for malformed in (None, b"[", b"null", b"node_definitions: {}"):
            with self.subTest(content=malformed):
                self.assertEqual(
                    set(
                        inspect_tools.inspect_podway_review_routes(
                            malformed, qualified=True
                        ).values()
                    ),
                    {"unverified"},
                )

        self.assertEqual(
            set(inspect_tools.inspect_podway_review_routes(canonical).values()),
            {"unverified"},
        )
        declarations[0]["choices"] = ["mulgae", {}]
        self.assertEqual(
            set(
                inspect_tools.inspect_podway_review_routes(
                    yaml.safe_dump(document).encode(), qualified=True
                ).values()
            ),
            {"unverified"},
        )

    def test_retired_review_cli_choice_is_not_an_alias(self) -> None:
        for route, expected in (("subagent-review", 0), ("independent-review", 2)):
            with self.subTest(route=route):
                result = subprocess.run(
                    [
                        sys.executable,
                        "-S",
                        str(SCRIPT),
                        "--podway-review-route",
                        route,
                        "--help",
                    ],
                    env=self.environment,
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, expected)

    def test_prior_review_sources_keep_identity_without_current_route_readiness(
        self,
    ) -> None:
        for family, version in (("task", 32), ("goal", 35), ("validation", 34)):
            with self.subTest(family=family):
                source = (
                    ROOT / f"tests/fixtures/aquarium-{family}-v{version}.yaml"
                ).read_bytes()
                name = f"aquarium-{family}-v2.yaml"
                self.assertIn(
                    hashlib.sha256(source).hexdigest(),
                    inspect_tools.PODWAY_PRIOR_CANONICAL_SHA256[name],
                )
                readiness = inspect_tools.inspect_podway_review_routes(
                    source, qualified=True
                )
                self.assertEqual(readiness["subagent-review"], "unavailable")
                self.assertEqual(readiness["herdr"], "ready")
                self.assertNotIn("independent-review", readiness)

    def test_retired_orca_snapshots_do_not_admit_herdr(self) -> None:
        for kind, version in (("task", 22), ("goal", 25), ("validation", 24)):
            with self.subTest(kind=kind):
                content = (
                    ROOT / "tests/fixtures" / f"aquarium-{kind}-v{version}.yaml"
                ).read_bytes()
                historical = yaml.safe_load(content)
                declarations = [
                    item
                    for definition in historical["node_definitions"].values()
                    for item in definition.get("items", [])
                    if item["id"] == "review-route"
                ]
                self.assertTrue(declarations)
                self.assertTrue(all("orca" in item["choices"] for item in declarations))
                self.assertTrue(
                    all("herdr" not in item["choices"] for item in declarations)
                )
                self.assertEqual(
                    inspect_tools.inspect_podway_review_routes(content, qualified=True),
                    {
                        "mulgae": "ready",
                        "herdr": "unavailable",
                        "subagent-review": "unavailable",
                        "waived": "ready",
                    },
                )

    def test_rejected_native_procedure_never_admits_review_routes(self) -> None:
        self.install_fake_tools(podway_procedure_ok=False)
        self.install_managed_podway_procedures()
        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        self.assertEqual(podway["readiness_status"], "degraded")
        for entry in podway["managed_procedures"]:
            self.assertNotIn("ready", entry["review_route_readiness"].values())

    def test_session_not_found_is_ready_in_an_initialized_workspace(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(
            podway["probes"]["session_status"],
            {
                "attempted": True,
                "ok": False,
                "exit_code": 1,
                "timed_out": False,
                "error_code": "SESSION_NOT_FOUND",
                "output_schema": "podway.error/v2",
            },
        )
        self.assertEqual(podway["readiness_status"], "ready")
        self.assertEqual(podway["status"], "configured")

    def test_managed_procedure_checks_report_validity_without_payload(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            managed = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )["managed_procedures"]
        self.assertEqual(
            [entry["path"] for entry in managed],
            [
                ".podway/procedures/aquarium-task-v2.yaml",
                ".podway/procedures/aquarium-goal-v2.yaml",
                ".podway/procedures/aquarium-validation-v2.yaml",
                ".podway/procedures/aquarium-design-v2.yaml",
                ".podway/procedures/aquarium-war-room-v2.yaml",
            ],
        )
        for entry in managed:
            with self.subTest(path=entry["path"]):
                if Path(entry["path"]).stem in {
                    "aquarium-task-v2",
                    "aquarium-goal-v2",
                    "aquarium-validation-v2",
                }:
                    self.assertEqual(
                        entry["review_route_readiness"],
                        dict.fromkeys(
                            ("mulgae", "herdr", "subagent-review", "waived"),
                            "ready",
                        ),
                    )
                else:
                    self.assertEqual(entry["review_route_readiness"], {})
                self.assertEqual(
                    entry["check"],
                    {
                        "attempted": True,
                        "ok": True,
                        "exit_code": 0,
                        "timed_out": False,
                        "output_schema": "podway.output/v4",
                        "result_schema": "podway.procedure-diagnostics-result/v1",
                        "valid": True,
                    },
                )
                self.assertEqual(
                    entry["preview"],
                    {
                        "attempted": True,
                        "ok": True,
                        "exit_code": 0,
                        "timed_out": False,
                        "output_schema": "podway.output/v4",
                        "result_schema": "podway.procedure-preview-result/v1",
                        "admissible": True,
                        "procedure_id": Path(entry["path"]).stem,
                    },
                )

    def test_symlinked_managed_procedure_is_never_hashed_or_checked(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures(tracked=False)
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        external = self.base / "external-procedure.yaml"
        external.write_bytes(
            (
                ROOT / "plugins/aquarium/assets/podway/procedures/aquarium-task-v2.yaml"
            ).read_bytes()
        )
        target.unlink()
        target.symlink_to(external)

        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )

        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertTrue(entry["symlinked"])
        self.assertFalse(entry["present"])
        self.assertEqual(entry["source_state"], "unsafe")
        self.assertIsNone(entry["installed_sha256"])
        self.assertNotIn("check", entry)
        self.assertEqual(set(entry["review_route_readiness"].values()), {"unverified"})

    def test_partial_or_invalid_managed_procedures_are_degraded(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        managed = self.repository / ".podway/procedures"
        managed.joinpath("aquarium-task-v2.yaml").write_text(
            "schema: drifted\n", encoding="utf-8"
        )
        managed.joinpath("aquarium-goal-v2.yaml").unlink()
        completed = self.inspect(include_podway=True)
        podway = json.loads(completed.stdout)["tools"]["podway"]
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")
        states = {entry["path"]: entry for entry in podway["managed_procedures"]}
        self.assertEqual(
            states[".podway/procedures/aquarium-task-v2.yaml"]["source_state"],
            "invalid",
        )
        self.assertIn("check", states[".podway/procedures/aquarium-task-v2.yaml"])
        self.assertEqual(
            states[".podway/procedures/aquarium-goal-v2.yaml"]["source_state"],
            "missing",
        )
        self.assertFalse(podway["migration_required"])

    def test_valid_same_id_customization_is_ready_and_not_overwritten(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        customized = target.read_text(encoding="utf-8").replace(
            "Record the approved plan and its authority boundary.",
            "Record the locally customized plan and its authority boundary.",
            1,
        )
        target.write_text(customized, encoding="utf-8")
        before = target.read_bytes()

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )
        self.assertEqual(entry["source_state"], "valid_customization")
        self.assertEqual(entry["handler_contract_status"], "compatible")
        self.assertEqual(entry["handler_contract_reasons"], [])
        self.assertEqual(entry["update_explanation"], "local_customization")
        self.assertFalse(entry["matches_source"])
        self.assertEqual(entry["preview"]["procedure_id"], "aquarium-task-v2")
        self.assertEqual(podway["readiness_status"], "ready")
        self.assertEqual(podway["status"], "configured")
        self.assertEqual(target.read_bytes(), before)
        self.assertFalse(
            (self.repository / ".podway/procedure-ownership.json").exists()
        )

    def test_valid_same_id_customization_missing_handler_contract_is_degraded(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        target.write_text(
            target.read_text(encoding="utf-8").replace(
                "id: pending-low-dispositions",
                "id: custom-pending-low-dispositions",
                1,
            ),
            encoding="utf-8",
        )
        before = target.read_bytes()

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )
        self.assertEqual(entry["source_state"], "valid_customization")
        self.assertEqual(entry["handler_contract_status"], "incompatible")
        self.assertIn(
            "missing_required_items:low-disposition-record:pending-low-dispositions",
            entry["handler_contract_reasons"],
        )
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")
        self.assertEqual(target.read_bytes(), before)

    def test_review_completion_and_owner_items_are_handler_contracts(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        cases = (
            (
                "aquarium-task-v2.yaml",
                "review-record",
                "completion-assessment-summary",
            ),
            (
                "aquarium-task-v2.yaml",
                "review-record",
                "implementation-rework-obligations",
            ),
            (
                "aquarium-task-v2.yaml",
                "review-checkpoint-record",
                "prior-review-route",
            ),
            (
                "aquarium-goal-v2.yaml",
                "evidence-record",
                "completion-unmet-criteria",
            ),
            (
                "aquarium-validation-v2.yaml",
                "final-review-record",
                "completion-unverified-criteria",
            ),
        )
        for name, definition_id, item_id in cases:
            with self.subTest(procedure=name, item=item_id):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                definition = document["node_definitions"][definition_id]
                definition["items"] = [
                    item for item in definition["items"] if item["id"] != item_id
                ]

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(
                    f"missing_required_items:{definition_id}:{item_id}", reasons
                )

    def test_review_modes_are_handler_choice_contracts(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        cases = (
            (
                "aquarium-task-v2.yaml",
                "review-record",
                "confirmation-only",
            ),
            (
                "aquarium-goal-v2.yaml",
                "evidence-record",
                "confirmation-only",
            ),
            (
                "aquarium-validation-v2.yaml",
                "final-review-record",
                "confirmation-only",
            ),
        )
        for name, definition_id, removed_choice in cases:
            with self.subTest(procedure=name, choice=removed_choice):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                definition = document["node_definitions"][definition_id]
                review_mode = next(
                    item for item in definition["items"] if item["id"] == "review-mode"
                )
                review_mode["choices"].remove(removed_choice)

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(
                    f"missing_required_choices:{definition_id}:review-mode",
                    reasons,
                )

    def test_assessment_kinds_are_handler_choice_contracts(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        cases = (
            ("aquarium-task-v2.yaml", "review-record"),
            ("aquarium-goal-v2.yaml", "evidence-record"),
            ("aquarium-validation-v2.yaml", "final-review-record"),
        )
        for name, definition_id in cases:
            with self.subTest(procedure=name):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                definition = document["node_definitions"][definition_id]
                assessment_kind = next(
                    item
                    for item in definition["items"]
                    if item["id"] == "assessment-kind"
                )
                assessment_kind["choices"].remove("remediation-confirmation")

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(
                    f"missing_required_choices:{definition_id}:assessment-kind",
                    reasons,
                )

    def test_goal_and_validation_waits_require_low_blocker_evidence(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        for name in ("aquarium-goal-v2.yaml", "aquarium-validation-v2.yaml"):
            with self.subTest(procedure=name):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                wait = next(
                    node
                    for node in document["graph"]["nodes"]
                    if node["id"] == "await-user-direction"
                )
                wait["evidence_from"] = [
                    source
                    for source in wait["evidence_from"]
                    if source["node"] != "record-low-disposition"
                ]

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(
                    "missing_required_evidence:await-user-direction:"
                    "record-low-disposition:after-target,"
                    "record-low-disposition:current-blocking-findings,"
                    "record-low-disposition:low-disposition-summary,"
                    "record-low-disposition:pending-local-corrections,"
                    "record-low-disposition:source-review-basis",
                    reasons,
                )

    def test_completion_and_direction_evidence_are_handler_contracts(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        cases = (
            (
                "aquarium-task-v2.yaml",
                "await-user-direction",
                "review",
                "completion-assessment-summary",
            ),
            (
                "aquarium-task-v2.yaml",
                "await-user-direction",
                "review",
                "completion-unmet-criteria",
            ),
            (
                "aquarium-task-v2.yaml",
                "await-user-direction",
                "review",
                "completion-unverified-criteria",
            ),
            (
                "aquarium-task-v2.yaml",
                "assess-goal",
                "review",
                "completion-assessment-summary",
            ),
            (
                "aquarium-goal-v2.yaml",
                "confirm-goal-assessment-core",
                "record-evidence",
                "finding-count-consistency",
            ),
            (
                "aquarium-validation-v2.yaml",
                "await-user-direction",
                "final-review",
                "completion-unverified-criteria",
            ),
            (
                "aquarium-validation-v2.yaml",
                "assess-goal",
                "await-user-direction",
                "direction-summary",
            ),
        )
        for name, node_id, source_id, item_id in cases:
            with self.subTest(procedure=name, node=node_id, item=item_id):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                node = next(
                    entry
                    for entry in document["graph"]["nodes"]
                    if entry["id"] == node_id
                )
                for source in node["evidence_from"]:
                    if source["node"] == source_id and item_id in source.get(
                        "items", []
                    ):
                        source["items"].remove(item_id)
                        break
                else:
                    self.fail(f"missing test fixture evidence {source_id}:{item_id}")

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(
                    f"missing_required_evidence:{node_id}:{source_id}:{item_id}",
                    reasons,
                )

    def test_compatibility_serial_gate_evidence_is_a_handler_contract(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        cases = (
            ("aquarium-task-v2.yaml", "review", "record-plan"),
            (
                "aquarium-task-v2.yaml",
                "confirm-review-route-binding",
                "review",
            ),
            (
                "aquarium-task-v2.yaml",
                "decide-mulgae-review-operation",
                "review",
            ),
            (
                "aquarium-goal-v2.yaml",
                "confirm-review-route-binding",
                "complete-work",
            ),
            (
                "aquarium-goal-v2.yaml",
                "confirm-first-route-evidence",
                "record-evidence",
            ),
            (
                "aquarium-goal-v2.yaml",
                "confirm-waived-finding-validity",
                "record-evidence",
            ),
            (
                "aquarium-validation-v2.yaml",
                "confirm-final-review-route-binding",
                "capture-baseline",
            ),
            (
                "aquarium-validation-v2.yaml",
                "confirm-assessed-final-review-provenance",
                "final-review",
            ),
        )
        for name, node_id, source_id in cases:
            with self.subTest(procedure=name, node=node_id, source=source_id):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                node = next(
                    entry
                    for entry in document["graph"]["nodes"]
                    if entry["id"] == node_id
                )
                source = next(
                    entry
                    for entry in node["evidence_from"]
                    if entry["node"] == source_id
                )
                source["node"] = "removed-contract-source"

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertTrue(
                    any(
                        reason.startswith(
                            f"missing_required_evidence:{node_id}:{source_id}:"
                        )
                        for reason in reasons
                    ),
                    reasons,
                )

    def test_serial_review_gate_nodes_and_routes_are_handler_contracts(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        node_cases = (
            ("aquarium-task-v2.yaml", "validate-review-route-entry"),
            ("aquarium-task-v2.yaml", "enter-mulgae-review-route"),
            ("aquarium-task-v2.yaml", "decide-mulgae-review-operation"),
            ("aquarium-task-v2.yaml", "confirm-first-review-evidence"),
            ("aquarium-task-v2.yaml", "confirm-incomplete-mulgae-provenance"),
            ("aquarium-task-v2.yaml", "choose-review-route-direction"),
            ("aquarium-task-v2.yaml", "authorize-current-review-route-resume"),
            ("aquarium-goal-v2.yaml", "decide-planned-mulgae-review-operation"),
            ("aquarium-goal-v2.yaml", "decide-changed-waiver-review-operation"),
            ("aquarium-goal-v2.yaml", "confirm-first-route-evidence"),
            ("aquarium-goal-v2.yaml", "confirm-waived-finding-validity"),
            ("aquarium-goal-v2.yaml", "choose-terminal-review-route-direction"),
            ("aquarium-validation-v2.yaml", "confirm-final-review-route-binding"),
            ("aquarium-validation-v2.yaml", "confirm-assessed-final-review-provenance"),
            ("aquarium-validation-v2.yaml", "determine-final-backend-applicability"),
            ("aquarium-validation-v2.yaml", "choose-settled-route-direction"),
        )
        for name, node_id in node_cases:
            with self.subTest(procedure=name, node=node_id):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                document["graph"]["nodes"] = [
                    node for node in document["graph"]["nodes"] if node["id"] != node_id
                ]

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(f"missing_required_nodes:{node_id}", reasons)

        route_cases = (
            (
                "aquarium-task-v2.yaml",
                "classify-review-route-change",
                "unsettled",
                "authorize-incomplete-review-route",
            ),
            (
                "aquarium-task-v2.yaml",
                "authorize-planned-review-route",
                "planned-mulgae",
                "enter-mulgae-review-route",
            ),
            (
                "aquarium-task-v2.yaml",
                "confirm-review-route-binding",
                "mulgae",
                "decide-mulgae-review-operation",
            ),
            (
                "aquarium-task-v2.yaml",
                "decide-mulgae-review-operation",
                "unsettled",
                "confirm-incomplete-review-evidence",
            ),
            (
                "aquarium-task-v2.yaml",
                "confirm-first-review-evidence",
                "waived",
                "confirm-waived-provenance",
            ),
            (
                "aquarium-task-v2.yaml",
                "decide-backend-check",
                "non-failing",
                "evaluator-review",
            ),
            (
                "aquarium-task-v2.yaml",
                "choose-review-route-direction",
                "continue",
                "prepare-review",
            ),
            (
                "aquarium-task-v2.yaml",
                "validate-review-route-entry",
                "resumed",
                "authorize-current-review-route-resume",
            ),
            (
                "aquarium-task-v2.yaml",
                "authorize-current-review-route-resume",
                "mulgae",
                "enter-mulgae-review-route",
            ),
            (
                "aquarium-goal-v2.yaml",
                "confirm-review-route-binding",
                "changed-waiver",
                "decide-changed-waiver-review-operation",
            ),
            (
                "aquarium-goal-v2.yaml",
                "decide-changed-waiver-review-operation",
                "unsuccessful",
                "confirm-incomplete-route-evidence",
            ),
            (
                "aquarium-goal-v2.yaml",
                "confirm-extra-assessment-ordinal",
                "invalid-extra",
                "record-evidence",
            ),
            (
                "aquarium-goal-v2.yaml",
                "confirm-first-route-evidence",
                "waived",
                "confirm-waived-finding-validity",
            ),
            (
                "aquarium-goal-v2.yaml",
                "choose-terminal-review-route-direction",
                "change-route",
                "complete-work",
            ),
            (
                "aquarium-validation-v2.yaml",
                "decide-final-review-operation",
                "unassessed",
                "confirm-unassessed-final-review-provenance",
            ),
            (
                "aquarium-validation-v2.yaml",
                "confirm-final-assessment-ordinal",
                "invalid",
                "record-incomplete",
            ),
            (
                "aquarium-validation-v2.yaml",
                "determine-final-backend-applicability",
                "not-required",
                "confirm-final-review-findings",
            ),
            (
                "aquarium-validation-v2.yaml",
                "choose-settled-route-direction",
                "recover",
                "final-review",
            ),
        )
        for name, node_id, option_id, destination in route_cases:
            with self.subTest(procedure=name, node=node_id, option=option_id):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                node = next(
                    item for item in document["graph"]["nodes"] if item["id"] == node_id
                )
                self.assertEqual(node["routes"][option_id]["to"], destination)
                node["routes"][option_id]["to"] = "closeout"

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(
                    f"incompatible_route:{node_id}:{option_id}",
                    reasons,
                )

    def test_task_resume_authorization_rejects_structural_bypasses(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        canonical = procedures.joinpath("aquarium-task-v2.yaml").read_bytes()

        mutations = (
            ("missing-authorization", None, None),
            (
                "cross-provider-rewire",
                "authorize-current-review-route-resume",
                ("mulgae", "enter-herdr-review-route"),
            ),
            (
                "direct-review-bypass",
                "validate-review-route-entry",
                ("resumed", "review"),
            ),
        )
        for name, node_id, route_mutation in mutations:
            with self.subTest(mutation=name):
                document = yaml.safe_load(canonical)
                if node_id is None:
                    document["graph"]["nodes"] = [
                        node
                        for node in document["graph"]["nodes"]
                        if node["id"] != "authorize-current-review-route-resume"
                    ]
                else:
                    option, destination = route_mutation
                    node = next(
                        item
                        for item in document["graph"]["nodes"]
                        if item["id"] == node_id
                    )
                    node["routes"][option]["to"] = destination

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    "aquarium-task-v2.yaml",
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                expected = (
                    "missing_required_nodes:authorize-current-review-route-resume"
                    if node_id is None
                    else f"incompatible_route:{node_id}:{route_mutation[0]}"
                )
                self.assertIn(expected, reasons)

    def test_task_direction_matrix_items_and_check_are_handler_contracts(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        canonical = procedures.joinpath("aquarium-task-v2.yaml").read_bytes()
        cases = (
            ("review-route-direction-record", "route-transition-admission"),
            ("review-checkpoint-record", "route-direction-continuity"),
        )
        for definition_id, item_id in cases:
            for field in (
                "operation_id",
                "operation_digest",
                "required",
                "required_when",
            ):
                with self.subTest(definition=definition_id, item=item_id, field=field):
                    document = yaml.safe_load(canonical)
                    item = next(
                        candidate
                        for candidate in document["node_definitions"][definition_id][
                            "items"
                        ]
                        if candidate["id"] == item_id
                    )
                    if field == "required_when" and field not in item:
                        continue
                    item[field] = (
                        "sha256:" + "0" * 64
                        if field == "operation_digest"
                        else "changed-operation"
                        if field == "operation_id"
                        else not item[field]
                        if field == "required"
                        else [{"item": "route-authorization-basis", "equals": "waived"}]
                    )

                    status, reasons = inspect_tools.inspect_podway_handler_contract(
                        "aquarium-task-v2.yaml",
                        yaml.safe_dump(document, sort_keys=False).encode(),
                        canonical,
                    )

                    self.assertEqual(status, "incompatible")
                    self.assertIn(
                        f"incompatible_check_result:{definition_id}:{item_id}",
                        reasons,
                    )

        for item_id in (
            "checkpoint-requested-direction",
            "route-direction-continuity",
        ):
            with self.subTest(removed_item=item_id):
                document = yaml.safe_load(canonical)
                items = document["node_definitions"]["review-checkpoint-record"][
                    "items"
                ]
                document["node_definitions"]["review-checkpoint-record"]["items"] = [
                    item for item in items if item["id"] != item_id
                ]

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    "aquarium-task-v2.yaml",
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertTrue(
                    any(
                        reason.startswith(
                            "missing_required_items:review-checkpoint-record:"
                        )
                        and item_id in reason
                        for reason in reasons
                    ),
                    reasons,
                )

    def test_task_direction_matrix_rewire_is_not_compatible(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        canonical = procedures.joinpath("aquarium-task-v2.yaml").read_bytes()
        document = yaml.safe_load(canonical)
        definition = document["node_definitions"][
            "incomplete-review-route-authorization-decision"
        ]
        option = next(
            option
            for option in definition["options"]
            if option["id"] == "changed-waiver"
        )
        direction_guard = next(
            guard
            for guard in option["guards"]
            if guard["evidence"].get("item") == "checkpoint-requested-direction"
        )
        direction_guard["equals"] = "switch-route"

        status, reasons = inspect_tools.inspect_podway_handler_contract(
            "aquarium-task-v2.yaml",
            yaml.safe_dump(document, sort_keys=False).encode(),
            canonical,
        )

        self.assertEqual(status, "unqualified")
        self.assertEqual(reasons, ["unrecognized_semantic_customization"])

    def test_goal_and_validation_closeout_graph_is_a_handler_contract(self) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        removed_nodes = (
            ("aquarium-goal-v2.yaml", "assess-goal"),
            ("aquarium-goal-v2.yaml", "record-outcome"),
            ("aquarium-goal-v2.yaml", "approve-stopped-closeout"),
            ("aquarium-goal-v2.yaml", "stopped-closeout"),
            ("aquarium-validation-v2.yaml", "assess-stopped-goal"),
            ("aquarium-validation-v2.yaml", "record-stopped-outcome"),
            ("aquarium-validation-v2.yaml", "approve-closeout"),
            ("aquarium-validation-v2.yaml", "closeout"),
        )
        for name, node_id in removed_nodes:
            with self.subTest(procedure=name, removed_node=node_id):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                document["graph"]["nodes"] = [
                    node for node in document["graph"]["nodes"] if node["id"] != node_id
                ]

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(f"missing_required_nodes:{node_id}", reasons)

        rewired_routes = (
            (
                "aquarium-goal-v2.yaml",
                "confirm-goal-assessment-core",
                "ready",
                "stopped-closeout",
            ),
            (
                "aquarium-goal-v2.yaml",
                "assess-stopped-goal",
                "stopped",
                "closeout",
            ),
            (
                "aquarium-goal-v2.yaml",
                "approve-closeout",
                "approved",
                "stopped-closeout",
            ),
            (
                "aquarium-validation-v2.yaml",
                "assess-goal",
                "achieved",
                "stopped-closeout",
            ),
            (
                "aquarium-validation-v2.yaml",
                "approve-stopped-closeout",
                "approved",
                "closeout",
            ),
        )
        for name, node_id, option_id, destination in rewired_routes:
            with self.subTest(procedure=name, rewired_node=node_id, option=option_id):
                canonical = procedures.joinpath(name).read_bytes()
                document = yaml.safe_load(canonical)
                node = next(
                    item for item in document["graph"]["nodes"] if item["id"] == node_id
                )
                node["routes"][option_id]["to"] = destination

                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )

                self.assertEqual(status, "incompatible")
                self.assertIn(f"incompatible_route:{node_id}:{option_id}", reasons)

        canonical = procedures.joinpath("aquarium-validation-v2.yaml").read_bytes()
        document = yaml.safe_load(canonical)
        node = next(
            item
            for item in document["graph"]["nodes"]
            if item["id"] == "confirm-stopped-goal-assessment-core"
        )
        self.assertEqual(
            node["routes"]["ready"]["to"], "prepare-stopped-validation-assessment"
        )
        node["routes"]["ready"]["to"] = "closeout"
        status, reasons = inspect_tools.inspect_podway_handler_contract(
            "aquarium-validation-v2.yaml",
            yaml.safe_dump(document, sort_keys=False).encode(),
            canonical,
        )
        self.assertEqual(status, "incompatible")
        self.assertIn(
            "incompatible_route:confirm-stopped-goal-assessment-core:ready", reasons
        )

    def test_every_managed_procedure_requires_instructions_on_used_actions(
        self,
    ) -> None:
        procedures = ROOT / "plugins/aquarium/assets/podway/procedures"
        for canonical_path in sorted(procedures.glob("aquarium-*-v2.yaml")):
            with self.subTest(procedure=canonical_path.name):
                canonical = canonical_path.read_bytes()
                document = yaml.safe_load(canonical)
                used = {node["use"] for node in document["graph"]["nodes"]}
                action_id = next(
                    definition_id
                    for definition_id in used
                    if document["node_definitions"][definition_id].get("type")
                    == "action"
                )
                malformed_values = {
                    "missing": None,
                    "null": None,
                    "empty-list": [],
                    "blank-member": [""],
                    "scalar": "perform the action",
                }
                for case, malformed in malformed_values.items():
                    with self.subTest(procedure=canonical_path.name, case=case):
                        candidate = copy.deepcopy(document)
                        if case == "missing":
                            candidate["node_definitions"][action_id].pop("instructions")
                        else:
                            candidate["node_definitions"][action_id]["instructions"] = (
                                malformed
                            )
                        customized = yaml.safe_dump(candidate, sort_keys=False).encode()

                        status, reasons = inspect_tools.inspect_podway_handler_contract(
                            canonical_path.name, customized, canonical
                        )

                        self.assertEqual(status, "incompatible")
                        self.assertIn(
                            f"missing_action_instructions:{action_id}",
                            reasons,
                        )

    def test_malformed_nested_procedure_shapes_return_bounded_reasons(self) -> None:
        canonical_path = (
            ROOT / "plugins/aquarium/assets/podway/procedures/aquarium-task-v2.yaml"
        )
        canonical = canonical_path.read_bytes()
        base = yaml.safe_load(canonical)
        cases = []

        document = copy.deepcopy(base)
        document["node_definitions"]["low-disposition-record"]["items"] = 1
        cases.append(("malformed_items:low-disposition-record", document))

        document = copy.deepcopy(base)
        malformed_index = len(
            document["node_definitions"]["low-disposition-record"]["items"]
        )
        document["node_definitions"]["low-disposition-record"]["items"].append(1)
        cases.append(
            (f"malformed_item:low-disposition-record:{malformed_index}", document)
        )

        document = copy.deepcopy(base)
        coverage_item = next(
            item
            for item in document["node_definitions"]["low-disposition-record"]["items"]
            if item["id"] == "coverage-relationship"
        )
        coverage_item["choices"] = "same-as-review"
        cases.append(
            ("malformed_choices:low-disposition-record:coverage-relationship", document)
        )

        evidence_node = next(
            node for node in base["graph"]["nodes"] if node.get("evidence_from")
        )
        evidence_node_id = evidence_node["id"]

        document = copy.deepcopy(base)
        node = next(
            item
            for item in document["graph"]["nodes"]
            if item["id"] == evidence_node_id
        )
        node["evidence_from"] = "record-plan"
        cases.append((f"malformed_evidence_from:{evidence_node_id}", document))

        document = copy.deepcopy(base)
        node = next(
            item
            for item in document["graph"]["nodes"]
            if item["id"] == evidence_node_id
        )
        node["evidence_from"].append("record-plan")
        cases.append(
            (
                (
                    f"malformed_evidence_source:{evidence_node_id}:"
                    f"{len(node['evidence_from']) - 1}"
                ),
                document,
            )
        )

        document = copy.deepcopy(base)
        node = next(
            item
            for item in document["graph"]["nodes"]
            if item["id"] == evidence_node_id
        )
        node["evidence_from"][0]["items"] = "plan-summary"
        cases.append((f"malformed_evidence_items:{evidence_node_id}:0", document))

        for expected_reason, document in cases:
            with self.subTest(reason=expected_reason):
                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    canonical_path.name,
                    yaml.safe_dump(document, sort_keys=False).encode(),
                    canonical,
                )
                self.assertEqual(status, "incompatible")
                self.assertIn(expected_reason, reasons)

    def test_malformed_nested_customization_does_not_collapse_inspection(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        document = yaml.safe_load(target.read_text(encoding="utf-8"))
        document["node_definitions"]["low-disposition-record"]["items"] = 1
        target.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
        before = target.read_bytes()

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )
        self.assertEqual(entry["handler_contract_status"], "incompatible")
        self.assertIn(
            "malformed_items:low-disposition-record",
            entry["handler_contract_reasons"],
        )
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(target.read_bytes(), before)

    def test_valid_unrecognized_semantic_customization_is_unqualified(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        target.write_text(
            target.read_text(encoding="utf-8").replace(
                "    items:\n      - id: plan-summary",
                "    items:\n"
                "      - id: local-note\n"
                "        label: Local note\n"
                "        type: text\n"
                "        required: false\n"
                "        max_length: 100\n"
                "      - id: plan-summary",
                1,
            ),
            encoding="utf-8",
        )
        before = target.read_bytes()

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )
        self.assertEqual(entry["source_state"], "valid_customization")
        self.assertEqual(entry["handler_contract_status"], "unqualified")
        self.assertEqual(
            entry["handler_contract_reasons"],
            ["unrecognized_semantic_customization"],
        )
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(target.read_bytes(), before)

    def test_valid_wrong_id_content_is_invalid(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        target.write_text(
            target.read_text(encoding="utf-8").replace(
                "id: aquarium-task-v2", "id: custom-task-v2", 1
            ),
            encoding="utf-8",
        )

        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )
        self.assertEqual(entry["source_state"], "invalid")
        self.assertEqual(entry["preview"]["procedure_id"], "custom-task-v2")
        self.assertEqual(podway["readiness_status"], "degraded")

    def test_prior_canonical_digest_preserves_readiness_and_local_bytes(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        prior_digests = {
            "aquarium-task-v2.yaml": "fac0b829ad7ec179ad02d8d098e633cfed44659ee1d93ae36cdb806a9110236a",
            "aquarium-goal-v2.yaml": "967bf58ee75d3647c8fba3317cade43050cd3a8f39372a51b26cf56692075c21",
            "aquarium-validation-v2.yaml": "cc21bb59f494db3b2d0f2096809e6163aa0c98ead61c4cbdd6ad31a0dc403163",
        }
        managed = self.repository.resolve() / ".podway/procedures"
        before = {name: (managed / name).read_bytes() for name in prior_digests}
        file_sha256 = inspect_tools.file_sha256

        def installed_digest(path: Path) -> str | None:
            if path.parent == managed and path.name in prior_digests:
                return prior_digests[path.name]
            return file_sha256(path)

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
            mock.patch("inspect_tools.file_sha256", side_effect=installed_digest),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        for entry in podway["managed_procedures"]:
            name = Path(entry["path"]).name
            if name not in prior_digests:
                continue
            with self.subTest(procedure=name):
                self.assertEqual(entry["update_explanation"], "prior_canonical")
                self.assertEqual(entry["source_state"], "valid_customization")
                self.assertFalse(entry["matches_source"])
                self.assertEqual((managed / name).read_bytes(), before[name])
        self.assertEqual(podway["readiness_status"], "ready")
        self.assertEqual(podway["status"], "configured")
        self.assertFalse(podway["migration_required"])

    def test_shape_v3_prior_canonical_preserves_bytes_and_reports_current_support(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        prior = {}
        for name in ("design", "war-room"):
            target = self.repository / f".podway/procedures/aquarium-{name}-v2.yaml"
            prior[name] = (
                ROOT / f"tests/fixtures/aquarium-{name}-v3.yaml"
            ).read_bytes()
            target.write_bytes(prior[name])
        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        for name in ("design", "war-room"):
            entry = next(
                item
                for item in podway["managed_procedures"]
                if item["path"].endswith(f"aquarium-{name}-v2.yaml")
            )
            self.assertEqual(entry["update_explanation"], "prior_canonical")
            self.assertEqual(entry["handler_contract_status"], "incompatible")
            self.assertEqual(
                (
                    self.repository / f".podway/procedures/aquarium-{name}-v2.yaml"
                ).read_bytes(),
                prior[name],
            )
        self.assertEqual(podway["readiness_status"], "degraded")

    def test_direct_and_delegated_status_contracts_keep_the_same_outer_envelope(
        self,
    ) -> None:
        for schema in (
            "podway.status-result/v5",
            "podway.compact-status-result/v5",
        ):
            with self.subTest(schema=schema):
                self.install_fake_tools(
                    podway_active_session=True, podway_status_result_schema=schema
                )
                self.install_managed_podway_procedures()
                podway = json.loads(self.inspect(include_podway=True).stdout)["tools"][
                    "podway"
                ]
                status = podway["probes"]["session_status"]
                self.assertTrue(status["ok"])
                self.assertEqual(status["output_schema"], "podway.output/v4")
                self.assertEqual(status["result_schema"], schema)
                self.assertEqual(podway["readiness_status"], "ready")

    def test_status_rejects_malformed_native_delegation_state(self) -> None:
        self.install_fake_tools(
            podway_active_session=True,
            podway_status_result_schema="podway.status-result/v5",
        )
        self.install_managed_podway_procedures()
        original_probe = inspect_tools.json_probe
        for state in ({}, {"state": ""}, {"state": 1}):
            with self.subTest(state=state):

                def session_probe(command, repository, timeout, state=state):
                    probe = original_probe(command, repository, timeout)
                    if probe.get("result", {}).get("command") == "session.status":
                        probe["result"]["result"]["delegation"] = state
                    return probe

                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                    mock.patch("inspect_tools.json_probe", side_effect=session_probe),
                ):
                    podway = inspect_tools.inspect_podway(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(podway["readiness_status"], "degraded")

    def test_historical_delegated_preview_requires_its_exact_declared_placements(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        for family, version in (
            ("task", 30),
            ("goal", 33),
            ("validation", 32),
            ("design", 10),
            ("war-room", 10),
        ):
            target = (
                self.repository / ".podway/procedures" / f"aquarium-{family}-v2.yaml"
            )
            target.write_bytes(
                (
                    ROOT / "tests/fixtures" / f"aquarium-{family}-v{version}.yaml"
                ).read_bytes()
            )
        original_probe = inspect_tools.json_probe
        for case in ("direct-schema", "missing", "count", "placement"):
            with self.subTest(case=case):

                def preview_probe(command, repository, timeout, case=case):
                    probe = original_probe(command, repository, timeout)
                    if probe.get("result", {}).get("command") == "procedure.preview":
                        payload = probe["result"]["result"]
                        if case == "direct-schema":
                            payload["schema"] = "podway.procedure-preview-result/v1"
                        elif case == "missing":
                            payload.pop("delegated_placements")
                        elif case == "count":
                            payload["delegated_placement_count"] += 1
                        else:
                            payload["delegated_placements"][-1] = "unknown-placement"
                    return probe

                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                    mock.patch("inspect_tools.json_probe", side_effect=preview_probe),
                ):
                    podway = inspect_tools.inspect_podway(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(podway["readiness_status"], "degraded")
                self.assertTrue(
                    all(
                        entry["source_state"] == "unverifiable"
                        for entry in podway["managed_procedures"]
                    )
                )

    def test_all_prior_required_snapshots_keep_bytes_without_current_readiness(
        self,
    ) -> None:
        predecessors = {
            "task": 25,
            "goal": 28,
            "validation": 27,
            "design": 5,
            "war-room": 5,
        }
        for family, version in predecessors.items():
            with self.subTest(family=family):
                name = f"aquarium-{family}-v2.yaml"
                old_path = ROOT / f"tests/fixtures/aquarium-{family}-v{version}.yaml"
                before = old_path.read_bytes()
                status, reasons = inspect_tools.inspect_podway_handler_contract(
                    name,
                    before,
                    (inspect_tools.PODWAY_SOURCE_DIRECTORY / name).read_bytes(),
                )
                self.assertEqual(status, "incompatible")
                self.assertTrue(
                    any(
                        reason.startswith("incompatible_delegation:")
                        for reason in reasons
                    )
                )
                self.assertIn(
                    hashlib.sha256(before).hexdigest(),
                    inspect_tools.PODWAY_PRIOR_CANONICAL_SHA256[name],
                )
                self.assertEqual(old_path.read_bytes(), before)

    def test_actual_task_v14_is_preserved_without_current_handler_readiness(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        legacy_bytes = TASK_V14_PROCEDURE_FIXTURE.read_bytes()
        self.assertEqual(
            hashlib.sha256(legacy_bytes).hexdigest(),
            "27758a88c1c2c0e696bb5e14d68f37c6588215a5ea6f1ee85fef7dcd3de991aa",
        )
        target.write_bytes(legacy_bytes)

        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )

        self.assertEqual(entry["update_explanation"], "prior_canonical")
        self.assertEqual(entry["source_state"], "valid_customization")
        self.assertEqual(entry["handler_contract_status"], "incompatible")
        self.assertTrue(entry["handler_contract_reasons"])
        self.assertFalse(entry["matches_source"])
        self.assertEqual(target.read_bytes(), legacy_bytes)
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")
        self.assertEqual(
            entry["review_route_readiness"],
            {
                "mulgae": "unverified",
                "herdr": "unverified",
                "subagent-review": "unverified",
                "waived": "unverified",
            },
        )

    def test_tampered_task_v14_is_not_admitted_as_prior_canonical(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        legacy = TASK_V14_PROCEDURE_FIXTURE.read_text(encoding="utf-8")
        target.write_text(
            legacy.replace(
                "Deliver one approved roadmap task through the complete Aquarium evidence workflow.",
                "Deliver one tampered roadmap task through the complete Aquarium evidence workflow.",
                1,
            ),
            encoding="utf-8",
        )

        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )

        self.assertEqual(entry["update_explanation"], "local_customization")
        self.assertEqual(entry["source_state"], "valid_customization")
        self.assertEqual(entry["handler_contract_status"], "incompatible")
        self.assertTrue(entry["handler_contract_reasons"])
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")

    def test_actual_task_v15_prior_canonical_preserves_bytes_without_current_readiness(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        legacy_bytes = TASK_V15_PROCEDURE_FIXTURE.read_bytes()
        self.assertEqual(
            hashlib.sha256(legacy_bytes).hexdigest(),
            "0f32062f6a28202f3a8ad16dde36039a9b0db5d91f80268330e3019feb418824",
        )
        target.write_bytes(legacy_bytes)

        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )

        self.assertEqual(entry["update_explanation"], "prior_canonical")
        self.assertEqual(entry["source_state"], "valid_customization")
        self.assertEqual(entry["handler_contract_status"], "incompatible")
        self.assertTrue(entry["handler_contract_reasons"])
        self.assertFalse(entry["matches_source"])
        self.assertEqual(target.read_bytes(), legacy_bytes)
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")

    def test_tampered_task_v15_is_not_admitted_as_prior_canonical(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        target = self.repository / ".podway/procedures/aquarium-task-v2.yaml"
        legacy = TASK_V15_PROCEDURE_FIXTURE.read_text(encoding="utf-8")
        target.write_text(
            legacy.replace(
                "Deliver one approved roadmap task through the complete Aquarium evidence workflow.",
                "Deliver one tampered roadmap task through the complete Aquarium evidence workflow.",
                1,
            ),
            encoding="utf-8",
        )

        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        entry = next(
            item
            for item in podway["managed_procedures"]
            if item["path"].endswith("aquarium-task-v2.yaml")
        )

        self.assertEqual(entry["update_explanation"], "local_customization")
        self.assertEqual(entry["source_state"], "valid_customization")
        self.assertEqual(entry["handler_contract_status"], "incompatible")
        self.assertTrue(entry["handler_contract_reasons"])
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")

    def test_prior_goal_and_validation_preserve_bytes_but_require_current_contract(
        self,
    ) -> None:
        fixtures = {
            "aquarium-goal-v2.yaml": (
                GOAL_V18_PROCEDURE_FIXTURE,
                "967bf58ee75d3647c8fba3317cade43050cd3a8f39372a51b26cf56692075c21",
            ),
            "aquarium-validation-v2.yaml": (
                VALIDATION_V17_PROCEDURE_FIXTURE,
                "cc21bb59f494db3b2d0f2096809e6163aa0c98ead61c4cbdd6ad31a0dc403163",
            ),
        }
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        managed = self.repository / ".podway/procedures"
        source = ROOT / "plugins/aquarium/assets/podway/procedures"

        for name, (fixture, expected_digest) in fixtures.items():
            with self.subTest(procedure=name):
                legacy_bytes = fixture.read_bytes()
                self.assertEqual(
                    hashlib.sha256(legacy_bytes).hexdigest(), expected_digest
                )
                target = managed / name
                target.write_bytes(legacy_bytes)

                podway = json.loads(self.inspect(include_podway=True).stdout)["tools"][
                    "podway"
                ]
                entry = next(
                    item
                    for item in podway["managed_procedures"]
                    if item["path"].endswith(name)
                )

                self.assertEqual(entry["update_explanation"], "prior_canonical")
                self.assertEqual(entry["source_state"], "valid_customization")
                self.assertEqual(entry["handler_contract_status"], "incompatible")
                self.assertTrue(entry["handler_contract_reasons"])
                self.assertFalse(entry["matches_source"])
                self.assertEqual(target.read_bytes(), legacy_bytes)
                self.assertEqual(podway["readiness_status"], "degraded")
                target.write_bytes(source.joinpath(name).read_bytes())

    def test_latest_prior_canonical_snapshots_are_exact_and_tamper_bounded(
        self,
    ) -> None:
        fixtures = {
            "aquarium-task-v2.yaml": (
                TASK_V21_PROCEDURE_FIXTURE,
                "d56c421dd964f3aa83279da879245042f8135e9792af7171b9e49ecfd0cc6339",
            ),
            "aquarium-goal-v2.yaml": (
                GOAL_V24_PROCEDURE_FIXTURE,
                "0bdb966f8ee054a0312c536edbf42e6d81f0a6da35d8cd6bac4d3e13f1e0c2d7",
            ),
            "aquarium-validation-v2.yaml": (
                VALIDATION_V23_PROCEDURE_FIXTURE,
                "0c040e6f0bd70c169b22a58a3930ec9287879a84d44a907c8ce6e5297c9966b1",
            ),
        }
        cases = [(name, *case) for name, case in fixtures.items()]
        cases.extend(
            (
                f"aquarium-{kind}-v2.yaml",
                ROOT / "tests/fixtures" / f"aquarium-{kind}-v{version}.yaml",
                digest,
            )
            for kind, version, digest in (
                (
                    "task",
                    22,
                    "087555f42fd748066fce3820f32436cbd048ce78b79f440c570a8f0ac3bd1838",
                ),
                (
                    "goal",
                    25,
                    "c17020907a437817b8a3c139a510e1cecf73b7f23e82240a58adb9a8c32aff39",
                ),
                (
                    "validation",
                    24,
                    "e8048c5146a1d4ec17ca4811f6b76fa82d316bbe682b4198155b42d83586774f",
                ),
                (
                    "task",
                    23,
                    "bc5ab9bcb7b7aa665280e41819ad84465be41777c04d4e8c6bf8daf5a4a6c895",
                ),
                (
                    "goal",
                    26,
                    "46ada0b0482a86ad71c09d5a5cf35c8e47f025584b87af0d4d1444b84953c0de",
                ),
                (
                    "validation",
                    25,
                    "16ccd090b0cf02ecb0420b6b58c5e8af14c56cc77e6407114d69a40e36ed7c50",
                ),
                (
                    "design",
                    4,
                    "0f24c740ab09d4668036b26ca0958b705b35d3eb8e73fdab77553245f1a6a624",
                ),
                (
                    "war-room",
                    4,
                    "d151627d3f4dc4d58b9ac35ad9dc67f627bbf39b6f475a3817458fc926adb8ad",
                ),
                (
                    "task",
                    28,
                    "6f5ff6992aeca1a9cb6fcf28ca39d3dc2b778f087ec6016b5720b652d865ebbe",
                ),
                (
                    "goal",
                    31,
                    "f286964245e92c7fbedd9aa6d187a8afba3253f63c81c434d9fcd003683a292f",
                ),
                (
                    "validation",
                    30,
                    "acf7498f908955a8f61632c70d57667e792d4989521f70686086e08f29879a52",
                ),
                (
                    "design",
                    8,
                    "2c01c3665e555b947d4098d19a79abbc4129daa1ce1d53427325c3e76a553bb3",
                ),
                (
                    "war-room",
                    8,
                    "5bd3bd87eb508961d654eb66e5c210b647681d1a61e33c37fd3ae2a8d97ea65e",
                ),
            )
        )
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        managed = self.repository / ".podway/procedures"
        source = ROOT / "plugins/aquarium/assets/podway/procedures"

        for name, fixture, expected_digest in cases:
            with self.subTest(procedure=name, snapshot=fixture.name, case="exact"):
                legacy_bytes = fixture.read_bytes()
                self.assertEqual(
                    hashlib.sha256(legacy_bytes).hexdigest(), expected_digest
                )
                target = managed / name
                target.write_bytes(legacy_bytes)
                podway = json.loads(self.inspect(include_podway=True).stdout)["tools"][
                    "podway"
                ]
                entry = next(
                    item
                    for item in podway["managed_procedures"]
                    if item["path"].endswith(name)
                )
                self.assertEqual(entry["update_explanation"], "prior_canonical")
                self.assertEqual(entry["handler_contract_status"], "incompatible")
                self.assertEqual(podway["readiness_status"], "degraded")
                self.assertEqual(
                    entry["review_route_readiness"],
                    {}
                    if name in {"aquarium-design-v2.yaml", "aquarium-war-room-v2.yaml"}
                    else dict.fromkeys(
                        ("mulgae", "herdr", "subagent-review", "waived"),
                        "unverified",
                    ),
                )
                self.assertEqual(target.read_bytes(), legacy_bytes)

            with self.subTest(procedure=name, snapshot=fixture.name, case="tampered"):
                target.write_text(
                    fixture.read_text(encoding="utf-8").replace(
                        "purpose: ", "purpose: Tampered ", 1
                    ),
                    encoding="utf-8",
                )
                tampered_bytes = target.read_bytes()
                podway = json.loads(self.inspect(include_podway=True).stdout)["tools"][
                    "podway"
                ]
                entry = next(
                    item
                    for item in podway["managed_procedures"]
                    if item["path"].endswith(name)
                )
                self.assertEqual(entry["update_explanation"], "local_customization")
                self.assertEqual(entry["handler_contract_status"], "incompatible")
                self.assertEqual(podway["readiness_status"], "degraded")
                self.assertEqual(
                    entry["review_route_readiness"],
                    {}
                    if name in {"aquarium-design-v2.yaml", "aquarium-war-room-v2.yaml"}
                    else dict.fromkeys(
                        ("mulgae", "herdr", "subagent-review", "waived"),
                        "unverified",
                    ),
                )
                self.assertEqual(target.read_bytes(), tampered_bytes)
                target.write_bytes(source.joinpath(name).read_bytes())

    def test_tampered_goal_v18_and_validation_v17_are_not_prior_canonical(
        self,
    ) -> None:
        fixtures = {
            "aquarium-goal-v2.yaml": GOAL_V18_PROCEDURE_FIXTURE,
            "aquarium-validation-v2.yaml": VALIDATION_V17_PROCEDURE_FIXTURE,
        }
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        managed = self.repository / ".podway/procedures"
        source = ROOT / "plugins/aquarium/assets/podway/procedures"

        for name, fixture in fixtures.items():
            with self.subTest(procedure=name):
                legacy = fixture.read_text(encoding="utf-8")
                target = managed / name
                target.write_text(
                    legacy.replace("purpose: ", "purpose: Tampered ", 1),
                    encoding="utf-8",
                )

                podway = json.loads(self.inspect(include_podway=True).stdout)["tools"][
                    "podway"
                ]
                entry = next(
                    item
                    for item in podway["managed_procedures"]
                    if item["path"].endswith(name)
                )

                self.assertEqual(entry["update_explanation"], "local_customization")
                self.assertEqual(entry["handler_contract_status"], "incompatible")
                self.assertNotEqual(entry["handler_contract_reasons"], [])
                self.assertEqual(podway["readiness_status"], "degraded")
                target.write_bytes(source.joinpath(name).read_bytes())

    def test_unknown_current_goal_and_validation_digests_are_not_prior_canonical(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        managed = self.repository / ".podway/procedures"

        for name in ("aquarium-goal-v2.yaml", "aquarium-validation-v2.yaml"):
            with self.subTest(procedure=name):
                target = managed / name
                canonical = target.read_text(encoding="utf-8")
                target.write_text(
                    canonical.replace("description: ", "description: Customized ", 1),
                    encoding="utf-8",
                )

                podway = json.loads(self.inspect(include_podway=True).stdout)["tools"][
                    "podway"
                ]
                entry = next(
                    item
                    for item in podway["managed_procedures"]
                    if item["path"].endswith(name)
                )

                self.assertEqual(entry["update_explanation"], "local_customization")
                self.assertNotEqual(entry["update_explanation"], "prior_canonical")
                self.assertEqual(entry["handler_contract_status"], "compatible")
                target.write_text(canonical, encoding="utf-8")

    def test_historical_task_required_delegation_bindings_are_handler_contracts(
        self,
    ) -> None:
        name = "aquarium-task-v2.yaml"
        canonical = (ROOT / "tests/fixtures/aquarium-task-v30.yaml").read_bytes()
        for node_id in (
            "record-plan",
            "implement",
            "judge-plan",
            "judge-review",
            "judge-task",
        ):
            for field in (
                None,
                "binding_ref",
                "role_ref",
                "role_snapshot_digest",
                "max_rounds",
                "after_accept",
            ):
                with self.subTest(node=node_id, field=field):
                    document = yaml.safe_load(canonical)
                    placement = next(
                        node
                        for node in document["graph"]["nodes"]
                        if node["id"] == node_id
                    )
                    if field is None:
                        del placement["delegation"]
                    elif field == "max_rounds":
                        placement["delegation"][field] = 1
                    else:
                        placement["delegation"][field] = "changed"
                    status, reasons = inspect_tools.inspect_podway_handler_contract(
                        name,
                        yaml.safe_dump(document, sort_keys=False).encode(),
                        canonical,
                    )
                    self.assertEqual(status, "incompatible")
                    self.assertTrue(reasons)
        prior = (ROOT / "tests/fixtures/aquarium-task-v24.yaml").read_bytes()
        status, reasons = inspect_tools.inspect_podway_handler_contract(
            name, prior, canonical
        )
        self.assertEqual(status, "incompatible")
        self.assertTrue(reasons)

    def test_historical_goal_required_delegation_bindings_and_prior_direct_snapshot(
        self,
    ) -> None:
        name = "aquarium-goal-v2.yaml"
        canonical = (ROOT / "tests/fixtures/aquarium-goal-v33.yaml").read_bytes()
        document = yaml.safe_load(canonical)
        placements = [
            node["id"] for node in document["graph"]["nodes"] if "delegation" in node
        ]
        self.assertEqual(len(placements), 8)
        for node_id in placements:
            for field in (
                None,
                "binding_ref",
                "role_ref",
                "role_snapshot_digest",
                "max_rounds",
                "after_accept",
            ):
                with self.subTest(node=node_id, field=field):
                    changed = yaml.safe_load(canonical)
                    placement = next(
                        node
                        for node in changed["graph"]["nodes"]
                        if node["id"] == node_id
                    )
                    if field is None:
                        del placement["delegation"]
                    elif field == "max_rounds":
                        placement["delegation"][field] = 1
                    else:
                        placement["delegation"][field] = "changed"
                    status, reasons = inspect_tools.inspect_podway_handler_contract(
                        name,
                        yaml.safe_dump(changed, sort_keys=False).encode(),
                        canonical,
                    )
                    self.assertEqual(status, "incompatible")
                    self.assertIn("incompatible_delegation:" + node_id, reasons)
        prior = (ROOT / "tests/fixtures/aquarium-goal-v27.yaml").read_bytes()
        self.assertEqual(
            hashlib.sha256(prior).hexdigest(),
            "99048bb6dba1e44446f986cb7afe0704aa05fb71177ad3cc3950aa781979506a",
        )
        status, reasons = inspect_tools.inspect_podway_handler_contract(
            name, prior, canonical
        )
        self.assertEqual(status, "incompatible")
        self.assertIn("incompatible_delegation:complete-work", reasons)
        self.assertIn(
            hashlib.sha256(prior).hexdigest(),
            inspect_tools.PODWAY_PRIOR_CANONICAL_SHA256[name],
        )

    def test_historical_validation_required_delegation_bindings_and_prior_direct_snapshot(
        self,
    ) -> None:
        name = "aquarium-validation-v2.yaml"
        canonical = (ROOT / "tests/fixtures/aquarium-validation-v32.yaml").read_bytes()
        document = yaml.safe_load(canonical)
        placements = [
            node["id"] for node in document["graph"]["nodes"] if "delegation" in node
        ]
        self.assertEqual(len(placements), 12)
        for node_id in placements:
            for field in (
                None,
                "binding_ref",
                "role_ref",
                "role_snapshot_digest",
                "max_rounds",
                "after_accept",
            ):
                with self.subTest(node=node_id, field=field):
                    changed = yaml.safe_load(canonical)
                    placement = next(
                        node
                        for node in changed["graph"]["nodes"]
                        if node["id"] == node_id
                    )
                    if field is None:
                        del placement["delegation"]
                    elif field == "max_rounds":
                        placement["delegation"][field] = 1
                    else:
                        placement["delegation"][field] = "changed"
                    status, reasons = inspect_tools.inspect_podway_handler_contract(
                        name,
                        yaml.safe_dump(changed, sort_keys=False).encode(),
                        canonical,
                    )
                    self.assertEqual(status, "incompatible")
                    self.assertIn("incompatible_delegation:" + node_id, reasons)
        prior = (ROOT / "tests/fixtures/aquarium-validation-v26.yaml").read_bytes()
        self.assertEqual(
            hashlib.sha256(prior).hexdigest(),
            "c036abf9ef161b2e8a52e8dbd5e88f8565d1010dd9becfcfa33fd54d4b72d29e",
        )
        status, reasons = inspect_tools.inspect_podway_handler_contract(
            name, prior, canonical
        )
        self.assertEqual(status, "incompatible")
        self.assertIn("incompatible_delegation:audit", reasons)
        self.assertIn(
            hashlib.sha256(prior).hexdigest(),
            inspect_tools.PODWAY_PRIOR_CANONICAL_SHA256[name],
        )

    def test_historical_design_diagnosis_required_bindings_preserve_prior_direct_snapshots(
        self,
    ) -> None:
        for kind, count, digest in (
            (
                "design",
                14,
                "0f24c740ab09d4668036b26ca0958b705b35d3eb8e73fdab77553245f1a6a624",
            ),
            (
                "war-room",
                15,
                "d151627d3f4dc4d58b9ac35ad9dc67f627bbf39b6f475a3817458fc926adb8ad",
            ),
        ):
            name = f"aquarium-{kind}-v2.yaml"
            canonical = (
                ROOT / "tests/fixtures" / f"aquarium-{kind}-v10.yaml"
            ).read_bytes()
            document = yaml.safe_load(canonical)
            placements = [
                node["id"]
                for node in document["graph"]["nodes"]
                if "delegation" in node
            ]
            self.assertEqual(len(placements), count)
            for node_id in placements:
                for field in (
                    None,
                    "binding_ref",
                    "role_ref",
                    "role_snapshot_digest",
                    "max_rounds",
                    "after_accept",
                ):
                    with self.subTest(procedure=kind, node=node_id, field=field):
                        changed = yaml.safe_load(canonical)
                        node = next(
                            value
                            for value in changed["graph"]["nodes"]
                            if value["id"] == node_id
                        )
                        if field is None:
                            del node["delegation"]
                        else:
                            node["delegation"][field] = (
                                1 if field == "max_rounds" else "changed"
                            )
                        status, reasons = inspect_tools.inspect_podway_handler_contract(
                            name,
                            yaml.safe_dump(changed, sort_keys=False).encode(),
                            canonical,
                        )
                        self.assertEqual(status, "incompatible")
                        self.assertIn("incompatible_delegation:" + node_id, reasons)
            prior = (ROOT / f"tests/fixtures/aquarium-{kind}-v4.yaml").read_bytes()
            self.assertEqual(hashlib.sha256(prior).hexdigest(), digest)
            self.assertIn(digest, inspect_tools.PODWAY_PRIOR_CANONICAL_SHA256[name])
            status, reasons = inspect_tools.inspect_podway_handler_contract(
                name, prior, canonical
            )
            self.assertEqual(status, "incompatible")
            entry = "capture-context" if kind == "design" else "capture-baseline"
            self.assertIn("incompatible_delegation:" + entry, reasons)

    def test_ordinary_canonical_rejects_formal_relabel_and_preserves_history(
        self,
    ) -> None:
        for family, version in (
            ("task", 30),
            ("goal", 33),
            ("validation", 32),
            ("design", 10),
            ("war-room", 10),
        ):
            name = f"aquarium-{family}-v2.yaml"
            canonical = (
                ROOT / "plugins/aquarium/assets/podway/procedures" / name
            ).read_bytes()
            status, reasons = inspect_tools.inspect_podway_handler_contract(
                name, canonical, canonical
            )
            self.assertEqual((status, reasons), ("compatible", []))
            self.assertEqual(inspect_tools.podway_delegated_placements(canonical), [])
            prior = (
                ROOT / "tests/fixtures" / f"aquarium-{family}-v{version}.yaml"
            ).read_bytes()
            self.assertIn(
                hashlib.sha256(prior).hexdigest(),
                inspect_tools.PODWAY_PRIOR_CANONICAL_SHA256[name],
            )
            status, reasons = inspect_tools.inspect_podway_handler_contract(
                name, prior, canonical
            )
            self.assertEqual(status, "incompatible")
            self.assertTrue(reasons)
            original = yaml.safe_load(prior)
            declaration = next(
                n["delegation"] for n in original["graph"]["nodes"] if "delegation" in n
            )
            changed = yaml.safe_load(canonical)
            node = next(
                n
                for n in changed["graph"]["nodes"]
                if changed["node_definitions"][n["use"]]["type"] == "action"
            )
            node["delegation"] = declaration
            status, reasons = inspect_tools.inspect_podway_handler_contract(
                name, yaml.safe_dump(changed, sort_keys=False).encode(), canonical
            )
            self.assertEqual(status, "incompatible")
            self.assertIn("incompatible_delegation:" + node["id"], reasons)

    def test_prior_canonical_identities_are_bounded_update_explanations(self) -> None:
        self.assertEqual(
            inspect_tools.PODWAY_PRIOR_CANONICAL_SHA256,
            {
                "aquarium-task-v2.yaml": {
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-task-v33.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-task-v32.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-task-v31.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-task-v30.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-task-v29.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-task-v28.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-task-v27.yaml").read_bytes()
                    ).hexdigest(),
                    "529c046037db1d3d0ec72a6e5829cca5e777be7e8d4058cac0dd498c18715042",
                    "9034dc4a36ce991cc75ee5b4f8f1a15f21649e435651621acc5463ad8a9b0efc",
                    "44992bc7e1efc048b2041e448bcdbc3dcedb3d1f70815b1ac379404a6c830e39",
                    "bc5ab9bcb7b7aa665280e41819ad84465be41777c04d4e8c6bf8daf5a4a6c895",
                    "087555f42fd748066fce3820f32436cbd048ce78b79f440c570a8f0ac3bd1838",
                    "6a76bbc00cc8fca87a26acbfe00688c0302addef06a8494f875b2e6bd6e032d9",
                    "27758a88c1c2c0e696bb5e14d68f37c6588215a5ea6f1ee85fef7dcd3de991aa",
                    "aa916a0e0dfa49384da1bb1affede4af58dd4dbc43e17f248d69537db6aeda52",
                    "76fbe6842b178524d8c19ce17a58d1eb1fffa13dac07e9a9ae57fe98474194a6",
                    "ff32214898ddb5a737e7a4c55447a16976d42da34b70cacc11c3b286d695cc77",
                    "6bb336f321a83bba429c4173942eb977000014c627245839b3434da7d1055602",
                    "c666f17cf41e8a9403f610f89b0b7397352d8ac6e2e5e05e1c268fc0e6ece3d9",
                    "0ae730df9ca5854ff61b02679e3ac58aa4508ee35c5a09ba76c35e7d0ef3d45d",
                    "b703da6c798801a396d144be1c9c71e0fdb05c95e9e293386bf83c0d238ef927",
                    "35adb91998294f3c271e4ca7cba5ee1c8b94ce1265a828ff92cd206bc68d6e9c",
                    "fb3d9a05dca7b09e34164b7a3022f0ab3fc2c742d1a3771064ac9174d0de43e7",
                    "fac0b829ad7ec179ad02d8d098e633cfed44659ee1d93ae36cdb806a9110236a",
                    "a1661abed9aac01e10cd0475707d8e8f6e060eeaf6cc495ceb9f4b1ea91ef516",
                    "0f32062f6a28202f3a8ad16dde36039a9b0db5d91f80268330e3019feb418824",
                    "a003e94b26e4d4702d6bb6a7f8f0cfb98a5df61a62c358cae3660cba917f18f3",
                    "ecbd6b3388746eac2fb03e2971a518d210e15567975f930ce9bd7db89b165203",
                    "fd08ef0db9bf78d3557dd4c89c3f600c864b57930a01491e3ea2dc39a0985655",
                    "865c6c6a6c4e7784e296d16bf261fd125524d773329f3344cc63cfc7b7e12d63",
                    "d56c421dd964f3aa83279da879245042f8135e9792af7171b9e49ecfd0cc6339",
                },
                "aquarium-goal-v2.yaml": {
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-goal-v36.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-goal-v35.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-goal-v34.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-goal-v33.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-goal-v32.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-goal-v31.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-goal-v30.yaml").read_bytes()
                    ).hexdigest(),
                    "430c5423c1ddea224561970e7e5ba5c6d1b7c62c03887e9eee888e6c648a4635",
                    "f4ad2b0e66be4f141c73ff8c325c494c212dba269be499dfddca26b47540e0e2",
                    "99048bb6dba1e44446f986cb7afe0704aa05fb71177ad3cc3950aa781979506a",
                    "46ada0b0482a86ad71c09d5a5cf35c8e47f025584b87af0d4d1444b84953c0de",
                    "c17020907a437817b8a3c139a510e1cecf73b7f23e82240a58adb9a8c32aff39",
                    "0bdb966f8ee054a0312c536edbf42e6d81f0a6da35d8cd6bac4d3e13f1e0c2d7",
                    "a022cef14eb4f9112336c6dc20d35ebeb0abf7f08d586fc148353cb75a0d5986",
                    "b215c60ad2555d9d7f4f970fb80541278b340e93536ff32ce3ea656fadf21c4d",
                    "99dfe92a75accee69717154a13ea18b6e25a493e2674d78543f3780b8993a375",
                    "2921280e4a57e02896efb126abbd56829b6a2c99867d357ecc98413aadd15b7b",
                    "5150a2ad3b33823a8935bd445155054bb0de037436c2d4121ae0892bd94e08c4",
                    "f6d456438ba69a06fb322e4c2220bb824233c2ab239df1f68157c139ebb3a8c5",
                    "7bf4460688335c1d1985fc1171313ac42ba7f82a64d8bc8733826a4fdd116e38",
                    "90411e16758cb79a01294e008d9a091a52b341fc1e9bb968ce9521fed2910ec3",
                    "8ca12a8ba36e9dd035bc70c903b8a5a0a9e4fd6db00cf75e2448f66082ab6ac6",
                    "42eee85a406f46c3c7c40a467bfa1764d1e0b3042247b0604564ea20547f8d96",
                    "97e73a08bb10167dc93da803ba899f19388affec000b4b3014a4e032ca57569b",
                    "9ee8fb5c63ca3129e1a104c54c2e0dde0beb7939b70ab7da66431cde4ba490c7",
                    "0a9753d144c46db9e6ea81c9355545c76455a66c66f22352448d7e3d650391e7",
                    "967bf58ee75d3647c8fba3317cade43050cd3a8f39372a51b26cf56692075c21",
                    "fd247c06de794254d5785c84520e1feaa570ce273559208946a28bc84b057163",
                    "bf0eaa45855755136f9fc439ec654c6351cbec5cb1d7b50999c104bf0dda56b2",
                    "67b2faa3736b4e1a9c8264c20d39968c6f47e6e194d73ae8f49044f7561d154f",
                    "a7b1d024de777e5535e71fa86d1bb23ce31ff69ffec1e0be20829a88ae3b2b94",
                },
                "aquarium-validation-v2.yaml": {
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-validation-v35.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-validation-v34.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-validation-v33.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-validation-v32.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-validation-v31.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-validation-v30.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-validation-v29.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    "cb5cad2c4d29f72f365b7a4f95274f9cfe9d1cf112154daf529b0c4efdae5867",
                    "75d083e2812ea3cdee6774970bf5a2335607903468cb7c7554834c05d2a30e6c",
                    "c036abf9ef161b2e8a52e8dbd5e88f8565d1010dd9becfcfa33fd54d4b72d29e",
                    "16ccd090b0cf02ecb0420b6b58c5e8af14c56cc77e6407114d69a40e36ed7c50",
                    "e8048c5146a1d4ec17ca4811f6b76fa82d316bbe682b4198155b42d83586774f",
                    "0c040e6f0bd70c169b22a58a3930ec9287879a84d44a907c8ce6e5297c9966b1",
                    "78e14eff9899b2507b4a5a6f91c5353e84da792f284eb127bfe30cb8c37235e9",
                    "a9d59ad628e77a0f3131b4dcb9bb40fc3d83bb4c35ec077666caf4379c49a7a0",
                    "d3108415bc54a96c200a1189149c514428f53367eae3778c4440d23f8b55a800",
                    "2d1e9995216ac4fcdf3b08baba80a31662485fc4daa3f0bfd42e4f1ff2f4c788",
                    "423655c9d8b14c97820f36738c1ef32905bc26452113c69d886058f2bb54f8b3",
                    "bc454955ef56d9607a9128a085177eb8557f8b24774cba59ddca3c0db88428e8",
                    "45192a644087b811eb34952576798ae4f3e85ebdf87c77fc8dc097d3c8bb2f50",
                    "9f3c0a0628f6ea820dbffee2355b949a2d2459e595ea3044d9aa53d81482eb5c",
                    "53a20b71169bb206237474342f9c33f205e347f82686a7729b1c6447312523df",
                    "aa89b01cd7007563861789304f11853e969fa0312676b8a256013dee808b7904",
                    "46a30dc2747ccd1985d50fce95c232b38e5e566326ad9f518a388647bdadb63f",
                    "cc21bb59f494db3b2d0f2096809e6163aa0c98ead61c4cbdd6ad31a0dc403163",
                    "4c355c2ec35caed6e454d32364fb8d849f1a02f3772879e314e15fc20c42469b",
                    "0a70a6e7d8dc39c88a37b425256ec9b1be88d9326cd3d9a170a4aeac7e4eddef",
                    "170f0eb407c03c590f7f56314287c684ba2bd083c3e1f47831a14bf5eabe4647",
                    "17e76602d597a761720f44341de8ab33508be6dfe4bbe8ba3eaa395ea6ef9f97",
                },
                "aquarium-design-v2.yaml": {
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-design-v11.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-design-v10.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-design-v9.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-design-v8.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-design-v7.yaml").read_bytes()
                    ).hexdigest(),
                    "3003bd1afb18d43c4f3d636572b78db5b911171e0eeb6add4b1bc2c7014511ae",
                    "15afa90fbf532baf8cfc5c3bd25d0aa8dc6e64a0b2b262e03dac1c4f25af580c",
                    "0f24c740ab09d4668036b26ca0958b705b35d3eb8e73fdab77553245f1a6a624",
                    "3ec77c9593427753d51b21a12c2c067554aff751f4dbc2632dada0762853dc58",
                    "4ec653b2b4d740d77bcd4826f40288d9fadd7d696a3939c197b9789dbba824b6",
                    "7582829afbb5c188c349e8f57c486a8de5eae2327e331680d7ccc09e1c6ecda8",
                },
                "aquarium-war-room-v2.yaml": {
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-war-room-v11.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (
                            ROOT / "tests/fixtures/aquarium-war-room-v10.yaml"
                        ).read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-war-room-v9.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-war-room-v8.yaml").read_bytes()
                    ).hexdigest(),
                    hashlib.sha256(
                        (ROOT / "tests/fixtures/aquarium-war-room-v7.yaml").read_bytes()
                    ).hexdigest(),
                    "2a665a79048c7a4bb239ba348d77fc8d578e0edf82d50d301bae7843f48a18a8",
                    "96b5972a45e8288539e63972cd34f1a1868f334f5b60f494d3105fb0ea8d2436",
                    "d151627d3f4dc4d58b9ac35ad9dc67f627bbf39b6f475a3817458fc926adb8ad",
                    "422f063e6aa126cdb49590e1565f0927f07a70b4d7f02c574d5bebb9839bcd2b",
                    "ca9f2363107b315e829ba9f0357d35cbc242d07fbbf5a4702868bbb781dee1cb",
                    "c8ce6585a735eb3a159a6f14f40d3dd413cc33812b254e10703c76b3d49dddd9",
                },
            },
        )

    def test_exact_podway_v025_workarounds_are_migration_eligible(self) -> None:
        self.install_fake_tools(podway_version="v0.2.5")
        self.install_podway_v025_workarounds()

        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]

        states = {
            Path(entry["path"]).name: entry for entry in podway["managed_procedures"]
        }
        for name in (
            "aquarium-task-v2.yaml",
            "aquarium-goal-v2.yaml",
            "aquarium-validation-v2.yaml",
        ):
            self.assertEqual(states[name]["source_state"], "valid_customization")
            self.assertEqual(
                states[name]["update_explanation"], "podway_v0.2.5_workaround"
            )
            self.assertFalse(states[name]["matches_source"])
            self.assertIn("check", states[name])
        for name in ("aquarium-design-v2.yaml", "aquarium-war-room-v2.yaml"):
            self.assertEqual(states[name]["source_state"], "canonical")
        self.assertEqual(
            podway["migration_kinds"],
            {"product_rename": False, "runtime_contract": False},
        )
        self.assertFalse(podway["migration_required"])
        self.assertEqual(podway["readiness_status"], "degraded")

    def test_renamed_managed_procedures_require_explicit_migration(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        legacy = self.repository / ".podway/procedures/root-kernel-task-v2.yaml"
        legacy.write_text("schema: podway.procedure/v2\n", encoding="utf-8")
        completed = self.inspect(include_podway=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        podway = json.loads(completed.stdout)["tools"]["podway"]
        self.assertTrue(podway["migration_required"])
        self.assertEqual(
            podway["migration_kinds"],
            {"product_rename": True, "runtime_contract": False},
        )
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")
        self.assertEqual(
            [
                entry["path"]
                for entry in podway["legacy_managed_procedures"]
                if entry["present"]
            ],
            [".podway/procedures/root-kernel-task-v2.yaml"],
        )

    def test_managed_procedures_without_initialized_workspace_are_degraded(
        self,
    ) -> None:
        self.install_fake_tools()
        source = ROOT / "plugins/aquarium/assets/podway/procedures"
        target = self.repository / ".podway/procedures"
        target.mkdir(parents=True)
        for procedure in source.glob("*.yaml"):
            shutil.copyfile(procedure, target / procedure.name)
        completed = self.inspect(include_podway=True)
        podway = json.loads(completed.stdout)["tools"]["podway"]
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")

    def test_invalid_podway_identity_is_degraded(self) -> None:
        self.install_fake_tools(podway_version="v0.3.0", podway_identity_ok=False)
        self.install_managed_podway_procedures()
        completed = self.inspect(include_podway=True)
        podway = json.loads(completed.stdout)["tools"]["podway"]
        self.assertTrue(podway["version_supported"])
        self.assertIsNone(podway["identity"])
        self.assertEqual(podway["readiness_status"], "degraded")

    def test_podway_writer_mismatch_preserves_native_diagnosis(self) -> None:
        self.install_fake_tools(podway_writer_mismatch=True)
        self.install_managed_podway_procedures()
        podway = json.loads(self.inspect(include_podway=True).stdout)["tools"]["podway"]
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(
            podway["probes"]["doctor"]["error_code"], "WORKSPACE_CONTRACT_MISMATCH"
        )
        self.assertEqual(
            podway["probes"]["session_status"]["error_code"],
            "WORKSPACE_CONTRACT_MISMATCH",
        )
        self.assertTrue(podway["migration_required"])
        self.assertTrue(podway["migration_kinds"]["runtime_contract"])
        self.assertFalse(podway["legacy_state_detected"])

    def test_podway_migration_shape_without_config_or_cli(self) -> None:
        self.install_fake_tools()
        for installed in (True, False):
            with self.subTest(installed=installed):
                if not installed:
                    (self.bin_directory / "podway").unlink()
                podway = json.loads(self.inspect(include_podway=True).stdout)["tools"][
                    "podway"
                ]
                self.assertEqual(
                    podway["migration_kinds"],
                    {"product_rename": False, "runtime_contract": False},
                )

    def test_podway_identity_rejects_missing_extra_or_failed_result(self) -> None:
        identity = {
            "schema": "podway.version-result/v2",
            "product": "podway",
            "version": "v0.2.17",
            "target": "aarch64-apple-darwin",
            "build_identity": "sha256:" + "a" * 64,
            "source_commit": None,
            "contract_manifest_schema": "podway.contract-manifest/v2",
            "contract_manifest_digest": "sha256:" + "b" * 64,
        }
        probe = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": {
                "schema": "podway.output/v4",
                "command": "version",
                "result": identity,
            },
        }
        normalized, result = inspect_tools.normalize_podway_identity(probe)
        self.assertTrue(normalized["ok"])
        self.assertEqual(result, identity)
        for missing, extra, failed in (
            (True, False, False),
            (False, True, False),
            (False, False, True),
        ):
            with self.subTest(missing=missing, extra=extra, failed=failed):
                invalid = copy.deepcopy(probe)
                if missing:
                    del invalid["result"]["result"]["source_commit"]
                if extra:
                    invalid["result"]["result"]["private_metadata"] = "private-value"
                if failed:
                    invalid["ok"] = False
                    invalid["exit_code"] = 1
                normalized, result = inspect_tools.normalize_podway_identity(invalid)
                self.assertFalse(normalized["ok"])
                self.assertIsNone(result)

    def test_podway_minimum_has_no_upper_bound(self) -> None:
        for version, supported in (
            ("v0.2.0", False),
            ("v0.2.2", False),
            ("v0.2.3", False),
            ("v0.2.4", False),
            ("v0.2.5", False),
            ("v0.2.6", False),
            ("v0.2.7", False),
            ("v0.2.7-rc.1", False),
            ("v0.2.8", False),
            ("v0.2.9", False),
            ("0.2.9", False),
            ("v0.2.9-rc.1", False),
            ("v0.2.10", False),
            ("0.2.10", False),
            ("v0.2.11", False),
            ("0.2.11", False),
            ("v0.2.11-rc.1", False),
            ("v0.2.12", False),
            ("0.2.12", False),
            ("v0.2.13", False),
            ("v0.2.15", False),
            ("v0.2.16", False),
            ("v0.2.17", True),
            ("v0.2.14", False),
            ("0.2.17", True),
            ("v0.2.17-rc.1", False),
            ("v1.0.0", True),
            ("v0.2.12-rc.1", False),
            ("0.2.99", True),
            ("v0.3.0", True),
        ):
            with self.subTest(version=version):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(
                    podway_version=version,
                )
                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                ):
                    podway = inspect_tools.inspect_podway(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(podway["version_supported"], supported)
                self.assertEqual(
                    podway["status"], "installed" if supported else "degraded"
                )

    def test_podway_rejects_older_outer_and_status_contracts(self) -> None:
        cases = (
            {"podway_output_schema": "podway.output/v2"},
            {
                "podway_active_session": True,
                "podway_status_result_schema": "podway.status-result/v2",
            },
        )
        for options in cases:
            with self.subTest(options=options):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(**options)
                self.install_managed_podway_procedures()
                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                ):
                    podway = inspect_tools.inspect_podway(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(podway["readiness_status"], "degraded")
                self.assertEqual(podway["status"], "degraded")

    def test_legacy_procedure_state_is_reported_without_recovery_mutation(self) -> None:
        self.install_fake_tools(podway_legacy_state=True)
        self.install_managed_podway_procedures()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertTrue(podway["legacy_state_detected"])
        self.assertEqual(
            podway["probes"]["doctor"]["error_code"],
            "LEGACY_RUNTIME_STATE_UNSUPPORTED",
        )
        self.assertEqual(podway["readiness_status"], "degraded")

    def test_podway_skill_is_independent_from_cli_and_readiness(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        self.install_podway_skill(root=self.home / ".agents/skills")
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(podway["status"], "configured")
        self.assertEqual(podway["agent_skill"]["status"], "configured")
        installation = podway["agent_skill"]["installations"][0]
        self.assertTrue(installation["frontmatter_valid"])
        self.assertTrue(all(item["present"] for item in installation["files"]))

    def test_partial_invalid_or_duplicate_podway_skills_are_degraded(self) -> None:
        for case in ("partial", "missing-delegation", "invalid", "duplicate"):
            with self.subTest(case=case):
                for root in (self.codex_home / "skills", self.home / ".agents/skills"):
                    shutil.rmtree(root / "use-podway", ignore_errors=True)
                if case == "partial":
                    self.install_podway_skill(complete=False)
                elif case == "missing-delegation":
                    self.install_podway_skill()
                    (
                        self.codex_home / "skills/use-podway/references/delegation.md"
                    ).unlink()
                elif case == "invalid":
                    self.install_podway_skill(name="wrong-name")
                else:
                    self.install_podway_skill()
                    self.install_podway_skill(root=self.home / ".agents/skills")
                podway = json.loads(self.inspect_global().stdout)["tools"]["podway"]
                self.assertEqual(podway["paired_skill"]["status"], "degraded")
                self.assertEqual(
                    podway["paired_skill"]["duplicate"], case == "duplicate"
                )
                if case == "missing-delegation":
                    installation = podway["paired_skill"]["installations"][0]
                    self.assertEqual(
                        [
                            item["path"]
                            for item in installation["files"]
                            if not item["present"]
                        ],
                        ["references/delegation.md"],
                    )

    def test_unhealthy_identity_doctor_or_procedure_is_degraded(self) -> None:
        cases = (
            {"podway_identity_ok": False},
            {"podway_doctor_ok": False},
            {"podway_procedure_ok": False},
        )
        for options in cases:
            with self.subTest(options=options):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(**options)
                self.install_managed_podway_procedures()
                completed = self.inspect(include_podway=True)
                podway = json.loads(completed.stdout)["tools"]["podway"]
                self.assertEqual(podway["readiness_status"], "degraded")
                self.assertEqual(podway["status"], "degraded")

    def test_active_session_inventory_exposes_state_without_identity(self) -> None:
        self.install_fake_tools(podway_active_session=True)
        self.install_managed_podway_procedures()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        session = podway["probes"]["session_status"]["result"]
        self.assertTrue(session["procedure_present"])
        self.assertTrue(session["procedure_schema_valid"])
        self.assertTrue(session["current_graph_node_present"])
        self.assertEqual(session["session_lifecycle"], "running")
        self.assertEqual(session["goal_revision"], 2)
        self.assertEqual(podway["readiness_status"], "ready")
        self.assertNotIn("sensitive goal text", json.dumps(podway))
        self.assertNotIn("sensitive evidence", json.dumps(podway))

    def test_prepared_session_inventory_has_no_cursor_or_goal(self) -> None:
        self.install_fake_tools(
            podway_active_session=True,
            podway_prepared_session=True,
        )
        self.install_managed_podway_procedures()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        session = podway["probes"]["session_status"]["result"]
        self.assertTrue(session["session_present"])
        self.assertEqual(session["session_lifecycle"], "prepared")
        self.assertEqual(session["session_revision"], 0)
        self.assertFalse(session["current_graph_node_present"])
        self.assertIsNone(session["goal_revision"])
        self.assertEqual(podway["readiness_status"], "ready")

    def test_malformed_json_and_timeout_degrade_only_the_affected_probes(self) -> None:
        self.install_mulgae_config()
        self.install_fake_tools(
            malformed_sanho=True, slow_gaori=True, failing_mulgae_providers=True
        )
        completed = self.inspect(timeout_seconds=3.5)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        tools = json.loads(completed.stdout)["tools"]
        self.assertEqual(
            tools["sanho"]["probes"]["version"]["error_code"], "invalid_json"
        )
        self.assertIsNone(tools["sanho"]["version"])
        self.assertEqual(tools["sanho"]["status"], "degraded")
        self.assertTrue(tools["gaori"]["probes"]["version"]["timed_out"])
        self.assertIsNone(tools["gaori"]["version"])
        self.assertEqual(tools["gaori"]["status"], "degraded")
        self.assertEqual(tools["mulgae"]["version"], "v0.1.28")
        self.assertFalse(tools["mulgae"]["probes"]["doctor"]["ok"])
        self.assertEqual(tools["mulgae"]["probes"]["doctor"]["exit_code"], 4)
        self.assertEqual(
            tools["mulgae"]["health"]["config_v3"]["reason_codes"],
            [],
        )

    def test_sanho_version_support_and_doctor_warnings_are_explicit(self) -> None:
        cases = (
            ("v0.2.5", False, "degraded"),
            ("v0.2.6", False, "degraded"),
            ("v0.2.7", False, "degraded"),
            ("v0.2.7-rc.1", False, "degraded"),
            ("v0.2.8", False, "degraded"),
            ("0.2.8", False, "degraded"),
            ("v0.2.8-rc.1", False, "degraded"),
            ("v0.2.9", False, "degraded"),
            ("0.2.9", False, "degraded"),
            ("v0.2.9-rc.1", False, "degraded"),
            ("v0.2.10", True, "configured"),
            ("0.2.10", True, "configured"),
            ("v0.2.10-rc.1", False, "degraded"),
            ("v0.2.10+build.1", False, "degraded"),
            ("v0.2.11", True, "configured"),
            ("v0.2.99", True, "configured"),
            ("v0.2.110", True, "configured"),
            ("v0.2.010", False, "degraded"),
            ("not-a-version", False, "degraded"),
            ("v0.3.0", False, "degraded"),
        )
        self.repository.joinpath(".sanho.json").write_text("{}\n", encoding="utf-8")
        for version, supported, status in cases:
            with self.subTest(version=version):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(sanho_version=version)
                sanho = json.loads(self.inspect().stdout)["tools"]["sanho"]
                self.assertEqual(sanho["version_supported"], supported)
                self.assertEqual(sanho["status"], status)
                global_sanho = json.loads(self.inspect_global().stdout)["tools"][
                    "sanho"
                ]["cli"]
                self.assertEqual(global_sanho["version_supported"], supported)
                self.assertEqual(
                    global_sanho["status"],
                    "installed" if supported else "degraded",
                )

        for executable in self.bin_directory.iterdir():
            executable.unlink()
        self.install_fake_tools(sanho_doctor_warnings=1)
        sanho = json.loads(self.inspect().stdout)["tools"]["sanho"]
        self.assertEqual(sanho["probes"]["doctor"]["result"]["warnings"], 1)
        self.assertEqual(sanho["status"], "degraded")

    def test_sanho_skill_is_reported_independently_from_cli_health(self) -> None:
        self.install_fake_tools()
        self.repository.joinpath(".sanho.json").write_text("{}\n", encoding="utf-8")
        self.install_sanho_skill(root=self.home / ".agents/skills")
        sanho = json.loads(self.inspect_global().stdout)["tools"]["sanho"]
        self.assertEqual(sanho["cli"]["status"], "installed")
        self.assertEqual(sanho["paired_skill"]["status"], "configured")
        installation = sanho["paired_skill"]["installations"][0]
        self.assertTrue(installation["frontmatter_valid"])
        self.assertTrue(all(item["present"] for item in installation["files"]))
        self.assertTrue(all(item["sha256"] for item in installation["files"]))
        self.assertEqual(
            [item["path"] for item in installation["files"]],
            [
                "SKILL.md",
                "references/authoring.md",
                "references/inspection.md",
                "references/lifecycle.md",
                "references/recovery.md",
            ],
        )

    def test_partial_invalid_or_duplicate_sanho_skills_are_degraded(self) -> None:
        cases = ("partial", "legacy", "invalid", "duplicate")
        for case in cases:
            with self.subTest(case=case):
                for root in (self.codex_home / "skills", self.home / ".agents/skills"):
                    shutil.rmtree(root / "use-sanho", ignore_errors=True)
                if case == "partial":
                    self.install_sanho_skill(complete=False)
                elif case == "legacy":
                    self.install_agent_skill(
                        "use-sanho", root=self.home / ".agents/skills"
                    )
                elif case == "invalid":
                    self.install_sanho_skill(name="wrong-name")
                else:
                    self.install_sanho_skill()
                    self.install_sanho_skill(root=self.home / ".agents/skills")
                skill = json.loads(self.inspect_global().stdout)["tools"]["sanho"][
                    "paired_skill"
                ]
                self.assertEqual(skill["status"], "degraded")
                self.assertEqual(skill["duplicate"], case == "duplicate")

    def test_mulgae_version_support_has_a_stable_minimum_without_an_upper_bound(
        self,
    ) -> None:
        cases = (
            ("v0.1.14", False, "degraded"),
            ("v0.1.15", False, "degraded"),
            ("v0.1.16", False, "degraded"),
            ("v0.1.17", False, "degraded"),
            ("v0.1.18", False, "degraded"),
            ("v0.1.19", False, "degraded"),
            ("v0.1.20", False, "degraded"),
            ("v0.1.21", False, "degraded"),
            ("0.1.21", False, "degraded"),
            ("v0.1.22", False, "degraded"),
            ("0.1.22", False, "degraded"),
            ("v0.1.021", False, "degraded"),
            ("v0.1.0021", False, "degraded"),
            ("v0.1.21-rc.1", False, "degraded"),
            ("v0.1.022", False, "degraded"),
            ("v0.1.22-rc.1", False, "degraded"),
            ("v0.1.23", False, "degraded"),
            ("0.1.23", False, "degraded"),
            ("v0.1.23+build.1", False, "degraded"),
            ("v0.1.24", False, "degraded"),
            ("0.1.24", False, "degraded"),
            ("v0.1.24+build.1", False, "degraded"),
            ("v0.1.25", False, "degraded"),
            ("v0.1.26", False, "degraded"),
            ("0.1.26", False, "degraded"),
            ("v0.1.27", False, "degraded"),
            ("0.1.27", False, "degraded"),
            ("v0.1.27+build.1", False, "degraded"),
            ("v0.1.28", True, "installed"),
            ("0.1.28", True, "installed"),
            ("v0.1.28+build.1", True, "installed"),
            ("v0.1.28+darwin-arm64", True, "installed"),
            ("v0.1.28-rc.1", False, "degraded"),
            ("0.1.99", True, "installed"),
            ("v0.2.0", True, "installed"),
            ("v1.0.0", True, "installed"),
            ("v0.1.23-rc.1", False, "degraded"),
            ("v0.1.26-rc.1", False, "degraded"),
            ("v0.1.27-rc.1", False, "degraded"),
            ("v0.2.0-rc.1", False, "degraded"),
            ("v1.0.0-alpha.1", False, "degraded"),
            ("v0.1.23+", False, "degraded"),
            ("v0.1.23+build..1", False, "degraded"),
        )
        for version, supported, status in cases:
            with self.subTest(version=version):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(mulgae_version=version)
                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                ):
                    mulgae = inspect_tools.inspect_mulgae(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(mulgae["version_supported"], supported)
                self.assertEqual(mulgae["status"], status)
                if not supported:
                    self.assertEqual(
                        mulgae["health"]["doctor_contract"], "not_observed"
                    )
                    self.assertEqual(
                        mulgae["health"]["configured_readiness"]["reason_codes"],
                        ["unsupported_native_version"],
                    )
                    self.assertEqual(
                        mulgae["health"]["role_route_readiness"]["reason_codes"],
                        ["unsupported_native_version"],
                    )

    def test_mulgae_numeric_contracts_have_no_integer_conversion_limit(self) -> None:
        huge_component = "9" * 4301
        version = f"v{huge_component}.0.0"
        command_schema = f"mulgae-command-result.v{huge_component}"
        doctor_schema = f"mulgae-doctor-result.v{huge_component}"

        self.assertTrue(inspect_tools.supported_mulgae_version(version))
        self.assertTrue(
            inspect_tools.numbered_schema_at_least(
                command_schema, "mulgae-command-result.v", 26
            )
        )
        self.assertTrue(
            inspect_tools.numbered_schema_at_least(
                doctor_schema, "mulgae-doctor-result.v", 9
            )
        )
        self.assertTrue(
            inspect_tools.supported_mulgae_go_version(f"go{huge_component}.0.0")
        )

        self.install_fake_tools(
            mulgae_version=version,
            mulgae_output_schema=command_schema,
            mulgae_doctor_schema=doctor_schema,
        )
        self.install_mulgae_config()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            mulgae = inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        self.assertTrue(mulgae["version_supported"])
        self.assertEqual(mulgae["probes"]["doctor"]["doctor_capability"], "supported")
        self.assertEqual(mulgae["status"], "configured")

    def test_mulgae_v0128_both_providers_are_configured(self) -> None:
        self.install_fake_tools(mulgae_configured_families=("zcode", "grok"))
        self.install_mulgae_config()
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertTrue(mulgae["version_supported"])
        self.assertEqual(mulgae["status"], "configured")
        self.assertEqual(
            [
                (row["family"], row["configured"], row["state"])
                for row in mulgae["provider_inventory"]
            ],
            [("zcode", True, "eligible"), ("grok", True, "eligible")],
        )
        grok = mulgae["provider_inventory"][1]
        self.assertEqual(grok["cli_compatible"]["observed_version"], "1.0.89")
        self.assertEqual(grok["application_compatible"]["status"], "not_applicable")
        self.assertEqual(grok["application_compatible"]["eligibility"], "not_evaluated")
        self.assertEqual(
            mulgae["health"]["prerequisite_gaps"], {"herdr_zcode": [], "herdr_core": []}
        )
        self.assertNotIn("prerequisite_continuations", mulgae["health"])

    def test_mulgae_go_installation_floor(self) -> None:
        for version, supported in (
            ("go1.26.6", False),
            ("go1.27.0", False),
            ("go1.27.1", True),
            ("go1.28.0", True),
        ):
            with self.subTest(version=version):
                self.assertEqual(
                    inspect_tools.supported_mulgae_go_version(version), supported
                )
        self.install_fake_tools(go_version="go1.27.1")
        with mock.patch.dict(os.environ, self.environment):
            prerequisite = inspect_tools.inspect_mulgae_installation_prerequisites(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )["go"]
        self.assertEqual(prerequisite["minimum"], "go1.27.1")
        self.assertTrue(prerequisite["supported"])

    def test_mulgae_version_probe_failure_is_not_an_unsupported_version(self) -> None:
        self.install_fake_tools()
        original_json_probe = inspect_tools.json_probe
        version_failure: dict[str, object]

        def fail_mulgae_version_probe(
            arguments: list[str],
            repository: Path,
            timeout_seconds: float,
            environment_overrides: dict[str, str] | None = None,
        ) -> dict[str, object]:
            command = [Path(arguments[0]).name, *arguments[1:]]
            if command == ["mulgae", "version", "--json"]:
                return version_failure.copy()
            if command == ["mulgae", "doctor", "--output", "json"]:
                self.fail("Doctor must not run after the Mulgae version probe fails")
            return original_json_probe(
                arguments, repository, timeout_seconds, environment_overrides
            )

        failure_cases = (
            {
                "attempted": True,
                "ok": False,
                "exit_code": 0,
                "timed_out": False,
                "error_code": "invalid_json",
            },
            {
                "attempted": True,
                "ok": False,
                "exit_code": None,
                "timed_out": False,
                "error_code": "execution_failed",
            },
            {
                "attempted": True,
                "ok": False,
                "exit_code": None,
                "timed_out": True,
            },
        )
        for version_failure in failure_cases:
            for configuration_present in (False, True):
                shutil.rmtree(self.repository / ".mulgae", ignore_errors=True)
                if configuration_present:
                    self.install_mulgae_config()
                with self.subTest(
                    error_code=version_failure.get("error_code"),
                    timed_out=version_failure["timed_out"],
                    configuration_present=configuration_present,
                ):
                    with (
                        mock.patch.dict(os.environ, self.environment),
                        mock.patch(
                            "inspect_tools.platform.system", return_value="Darwin"
                        ),
                        mock.patch(
                            "inspect_tools.platform.machine", return_value="arm64"
                        ),
                        mock.patch.object(
                            inspect_tools,
                            "json_probe",
                            side_effect=fail_mulgae_version_probe,
                        ),
                    ):
                        mulgae = inspect_tools.inspect_mulgae(
                            self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                        )

                    self.assertEqual(mulgae["status"], "degraded")
                    self.assertFalse(mulgae["version_supported"])
                    self.assertEqual(
                        mulgae["probes"]["version"]["timed_out"],
                        version_failure["timed_out"],
                    )
                    if "error_code" in version_failure:
                        self.assertEqual(
                            mulgae["probes"]["version"]["error_code"],
                            version_failure["error_code"],
                        )
                    else:
                        self.assertNotIn("error_code", mulgae["probes"]["version"])
                    self.assertEqual(
                        mulgae["health"]["doctor_contract"], "not_observed"
                    )
                    self.assertEqual(
                        mulgae["health"]["configured_readiness"]["reason_codes"],
                        ["doctor_contract_not_observed"],
                    )
                    self.assertEqual(
                        mulgae["health"]["role_route_readiness"]["reason_codes"],
                        ["doctor_contract_not_observed"],
                    )
                    expected_doctor_reason = (
                        "version_probe_failed"
                        if configuration_present
                        else "configuration_missing"
                    )
                    self.assertEqual(
                        mulgae["probes"]["doctor"]["reason"], expected_doctor_reason
                    )

    def test_mulgae_config_v5_pair_and_private_policy_are_verified(self) -> None:
        self.install_fake_tools()
        self.install_mulgae_config()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            mulgae = inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(mulgae["status"], "configured")
        configuration = {entry["path"]: entry for entry in mulgae["configuration"]}
        self.assertFalse(configuration[".mulgae/config.yaml"]["ignored"])
        self.assertTrue(configuration[".mulgae/local.yaml"]["ignored"])
        self.assertFalse(configuration[".mulgae/local.yaml"]["tracked"])
        self.assertTrue(configuration[".mulgae/local.yaml"]["mode_0600"])
        self.assertTrue(configuration[".mulgae/runtime/"]["ignored"])

        self.repository.joinpath(".mulgae/local.yaml").chmod(0o644)
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            insecure = inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(insecure["status"], "degraded")

        self.repository.joinpath(".mulgae/local.yaml").chmod(0o600)
        self.git("add", "-f", ".mulgae/local.yaml")
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            tracked = inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(tracked["status"], "degraded")

    def test_mulgae_doctor_v9_dimensions_are_independent_and_observable(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_mulgae_config()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            mulgae = inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(mulgae["status"], "configured")
        health = mulgae["health"]
        self.assertEqual(health["mulgae_cli_compatibility"], "compatible")
        self.assertEqual(health["doctor_contract"], "supported")
        for name in ("config_v3", "local_configuration", "provider_identity"):
            self.assertEqual(health[name], {"status": "verified", "reason_codes": []})
        self.assertEqual(health["configured_readiness"]["state"], "ready")
        self.assertEqual(health["role_route_readiness"]["state"], "ready")
        self.assertNotIn("provider_static_admission", health)
        self.assertNotIn("live_review", health)
        self.assertNotIn("review_qualified", health)

    def test_mulgae_v0128_contract_and_provider_inventory_are_supported(self) -> None:
        self.install_fake_tools()
        self.install_mulgae_config(version=5)
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            mulgae = inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(mulgae["status"], "configured")
        self.assertEqual(
            mulgae["probes"]["doctor"]["output_schema"],
            "mulgae-command-result.v26",
        )
        self.assertEqual(
            mulgae["probes"]["doctor"]["result_schema"],
            "mulgae-doctor-result.v9",
        )
        self.assertEqual(
            [row["family"] for row in mulgae["provider_inventory"]],
            ["zcode", "grok"],
        )
        self.assertEqual(
            mulgae["provider_inventory"][0]["cli_compatible"]["eligibility"],
            "eligible",
        )
        self.assertEqual(
            mulgae["provider_inventory"][0]["application_compatible"],
            {
                "status": "verified",
                "observed_version": "4.0.0",
                "eligibility": "eligible",
                "compatibility": "verified",
                "minimum_version": "3.18.2",
                "verified_latest": "4.0.0",
                "reason_code": "zcode_application_version_supported",
            },
        )
        self.assertEqual(
            mulgae["provider_inventory"][0]["reason"],
            "zcode_application_version_supported",
        )
        not_applicable_application = {
            "status": "not_applicable",
            "observed_version": "",
            "eligibility": "not_evaluated",
            "compatibility": "not_observed",
            "minimum_version": "",
            "verified_latest": "",
            "reason_code": "",
        }
        for provider in mulgae["provider_inventory"][1:]:
            self.assertEqual(
                provider["application_compatible"], not_applicable_application
            )
            self.assertEqual(provider["reason"], "not_configured")

    def test_mulgae_doctor_requires_valid_application_compatibility(self) -> None:
        for application_case in ("missing", "invalid"):
            with self.subTest(application_case=application_case):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                shutil.rmtree(self.repository / ".mulgae", ignore_errors=True)
                self.install_fake_tools(
                    mulgae_application_compatibility_case=application_case,
                )
                self.install_mulgae_config(version=5)
                mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
                self.assertEqual(mulgae["status"], "degraded")
                self.assertEqual(mulgae["health"]["doctor_contract"], "invalid")
                self.assertEqual(
                    mulgae["health"]["configured_readiness"]["reason_codes"],
                    ["doctor_contract_invalid"],
                )
                self.assertEqual(mulgae["provider_inventory"], [])

    def test_mulgae_supported_doctor_preserves_drifted_config(self) -> None:
        self.install_fake_tools(mulgae_doctor_case="config_drifted")
        self.install_mulgae_config()
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
        config = mulgae["probes"]["doctor"]["result"]["doctor"]["config"]
        self.assertEqual(config["status"], "drifted")
        self.assertEqual(config["locality"], "drifted")
        self.assertEqual(config["reason_codes"], ["config_locality_drifted"])
        self.assertNotIn("provenance_state", config)

    def test_mulgae_doctor_preserves_retired_provider_reason(self) -> None:
        self.install_fake_tools(
            mulgae_doctor_case="config_retired",
        )
        self.install_mulgae_config(version=5)
        pair = [
            self.repository / ".mulgae" / path for path in ("config.yaml", "local.yaml")
        ]
        before = [path.read_bytes() for path in pair]
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertEqual([path.read_bytes() for path in pair], before)
        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
        config = mulgae["probes"]["doctor"]["result"]["doctor"]["config"]
        self.assertEqual(config["status"], "invalid")
        self.assertEqual(config["reason_codes"], ["config_provider_retired"])
        self.assertNotIn("provenance_state", config)
        self.assertEqual(
            mulgae["health"]["provider_identity"],
            {
                "status": "unverifiable",
                "reason_codes": ["config_provider_retired"],
            },
        )

    def test_mulgae_doctor_accepts_additive_bounded_config_reason_codes(self) -> None:
        self.install_fake_tools()
        self.install_mulgae_config()
        raw = subprocess.run(
            ["mulgae", "doctor", "--output", "json"],
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(raw.returncode, 0)
        envelope = json.loads(raw.stdout)
        config = envelope["result"]["doctor"]["config"]
        contract = inspect_tools.mulgae_native_contract("v0.1.28")

        config["reason_codes"] = ["future_config_reason"]
        normalized = inspect_tools.normalize_mulgae_doctor(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": envelope,
            },
            contract,
        )
        self.assertEqual(
            normalized["result"]["doctor"]["config"]["reason_codes"],
            ["future_config_reason"],
        )

        mixed_envelope = copy.deepcopy(envelope)
        mixed_envelope["result"]["doctor"]["config"]["reason_codes"] = [
            "config_credential_value_detected",
            "has-hyphen",
            "future_config_reason",
        ]
        normalized = inspect_tools.normalize_mulgae_doctor(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": mixed_envelope,
            },
            contract,
        )
        self.assertEqual(
            normalized["result"]["doctor"]["config"]["reason_codes"],
            ["config_credential_value_detected", "future_config_reason"],
        )

        for invalid_reason in ("", "Uppercase", "has-hyphen", "x" * 65, 42):
            with self.subTest(invalid_reason=invalid_reason):
                invalid_envelope = copy.deepcopy(envelope)
                invalid_envelope["result"]["doctor"]["config"]["reason_codes"] = [
                    invalid_reason
                ]
                normalized = inspect_tools.normalize_mulgae_doctor(
                    {
                        "attempted": True,
                        "ok": True,
                        "exit_code": 0,
                        "timed_out": False,
                        "result": invalid_envelope,
                    },
                    contract,
                )
                self.assertEqual(normalized["doctor_capability"], "supported")
                self.assertNotIn(
                    "reason_codes",
                    normalized["result"]["doctor"]["config"],
                )

    def test_mulgae_supported_doctor_preserves_unsafe_config_reasons(self) -> None:
        cases = (
            ("credential_key", "config_credential_key_detected", "verified"),
            ("credential_value", "config_credential_value_detected", "verified"),
            ("native_home", "native_home_mismatch", "verified"),
            (
                "target_private_config",
                "target_private_config_forbidden",
                "rejected",
            ),
            (
                "target_private_namespace",
                "target_private_namespace_forbidden",
                "rejected",
            ),
        )
        for doctor_case, reason, locality in cases:
            with self.subTest(doctor_case=doctor_case):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                shutil.rmtree(self.repository / ".mulgae", ignore_errors=True)
                self.install_fake_tools(mulgae_doctor_case=doctor_case)
                self.install_mulgae_config()
                if doctor_case == "native_home":
                    raw = subprocess.run(
                        ["mulgae", "doctor", "--output", "json"],
                        cwd=self.repository,
                        env=self.environment,
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(raw.returncode, 8)
                    raw_config = json.loads(raw.stdout)["result"]["doctor"]["config"]
                    self.assertEqual(raw_config["native_home_identity"], "mismatch")
                    self.assertEqual(raw_config["provenance_state"], "accepted")
                mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
                self.assertEqual(mulgae["status"], "degraded")
                self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
                config = mulgae["probes"]["doctor"]["result"]["doctor"]["config"]
                self.assertEqual(config["status"], "unsafe")
                self.assertEqual(config["locality"], locality)
                self.assertEqual(config["reason_codes"], [reason])
                if doctor_case == "native_home":
                    self.assertEqual(config["provenance_state"], "accepted")
                else:
                    self.assertNotIn("provenance_state", config)

    def test_mulgae_setup_inspection_uses_only_non_runtime_probes(self) -> None:
        self.install_fake_tools()
        self.install_mulgae_config()
        commands: list[list[str]] = []
        run_command = inspect_tools.run_command

        def record_command(
            arguments: list[str],
            cwd: Path,
            timeout_seconds: float,
            environment_overrides: dict[str, str] | None = None,
        ) -> dict[str, object]:
            commands.append(arguments)
            return run_command(arguments, cwd, timeout_seconds, environment_overrides)

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
            mock.patch("inspect_tools.run_command", side_effect=record_command),
        ):
            inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )

        mulgae_arguments = {
            tuple(arguments[1:])
            for arguments in commands
            if Path(arguments[0]).name == "mulgae"
        }
        self.assertEqual(
            mulgae_arguments,
            {
                ("version", "--json"),
                ("doctor", "--output", "json"),
            },
        )
        self.assertFalse(any(Path(arguments[0]).name == "go" for arguments in commands))

    def test_mulgae_shared_only_config_reports_local_bootstrap_gap(self) -> None:
        self.install_fake_tools()
        self.repository.joinpath(".mulgae").mkdir()
        self.repository.joinpath(".mulgae/config.yaml").write_text(
            "version: 5\n", encoding="utf-8"
        )
        self.repository.joinpath(".gitignore").write_text(
            "/.mulgae/*\n!/.mulgae/config.yaml\n", encoding="utf-8"
        )
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(mulgae["probes"]["doctor"]["reason"], "configuration_missing")
        self.assertEqual(mulgae["health"]["doctor_contract"], "not_observed")

    def test_mulgae_pre_v5_pairs_are_rejected_without_mutation(self) -> None:
        self.install_fake_tools()
        for version in (1, 2, 3, 4):
            with self.subTest(version=version):
                self.install_mulgae_config(version=version)
                paths = [
                    self.repository / ".mulgae" / name
                    for name in ("config.yaml", "local.yaml")
                ]
                before = [(path.read_bytes(), path.stat().st_mode) for path in paths]
                mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
                self.assertEqual(mulgae["status"], "degraded")
                config = mulgae["probes"]["doctor"]["result"]["doctor"]["config"]
                self.assertEqual(config["reason_codes"], ["config_yaml_invalid"])
                self.assertEqual(
                    before, [(path.read_bytes(), path.stat().st_mode) for path in paths]
                )

    def test_mulgae_retired_ignore_file_is_preserved_outside_configuration(
        self,
    ) -> None:
        self.install_fake_tools()
        path = self.repository / ".mulgaeignore"
        path.write_text("/AGENTS.md\n")
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertNotIn(
            ".mulgaeignore", [entry["path"] for entry in mulgae["configuration"]]
        )
        self.assertEqual(path.read_text(), "/AGENTS.md\n")

    def test_mulgae_legacy_command_envelope_is_unsupported_not_fabricated(self) -> None:
        for schema in (
            "mulgae-command-result.v4",
            "mulgae-command-result.v5",
            "mulgae-command-result.v6",
            "mulgae-command-result.v7",
            "mulgae-command-result.v8",
            "mulgae-command-result.v11",
            "mulgae-command-result.v012",
            "mulgae-command-result.v12-rc",
            "mulgae-command-result.v12.0",
            "mulgae-command-result.v17",
            "mulgae-command-result.v18",
            "mulgae-command-result.v19",
            "mulgae-command-result.v22",
            "mulgae-command-result.v019",
            "mulgae-command-result.v23-rc",
            "mulgae-command-result.v25",
            "mulgae-command-result.v26-rc",
        ):
            with self.subTest(schema=schema):
                self.install_fake_tools(mulgae_output_schema=schema)
                self.install_mulgae_config()
                mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
                self.assertEqual(mulgae["status"], "degraded")
                probe = mulgae["probes"]["doctor"]
                self.assertTrue(probe["ok"])
                self.assertEqual(probe["error_code"], "unsupported_output_schema")
                self.assertEqual(mulgae["health"]["doctor_contract"], "not_observed")
                self.assertEqual(
                    mulgae["health"]["config_v3"],
                    {
                        "status": "unverifiable",
                        "reason_codes": ["unsupported_output_schema"],
                    },
                )

    def test_mulgae_contract_uses_minimum_schemas_without_an_upper_bound(self) -> None:
        cases = (
            ("v0.1.27", 26, "9", "unsupported_native_version", "degraded"),
            ("v0.1.28", 25, "9", "unsupported_output_schema", "degraded"),
            ("v0.1.28", 26, "8", None, "degraded"),
            ("v0.1.28", 26, "09", None, "degraded"),
            ("v0.1.28", 26, "9.0", None, "degraded"),
            ("v0.1.28", 26, "9", None, "configured"),
            ("v0.1.28+build.1", 26, "9", None, "configured"),
            ("v0.2.0", 27, "10", None, "configured"),
        )
        for (
            version,
            command_version,
            doctor_version,
            error,
            status,
        ) in cases:
            with self.subTest(
                version=version, command=command_version, doctor=doctor_version
            ):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                shutil.rmtree(self.repository / ".mulgae", ignore_errors=True)
                self.install_fake_tools(
                    mulgae_version=version,
                    mulgae_output_schema=f"mulgae-command-result.v{command_version}",
                    mulgae_doctor_schema=f"mulgae-doctor-result.v{doctor_version}",
                )
                self.install_mulgae_config()
                mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
                self.assertEqual(mulgae["status"], status)
                probe = mulgae["probes"]["doctor"]
                self.assertEqual(
                    "prerequisite_gaps" in mulgae["health"], status == "configured"
                )
                if error:
                    self.assertEqual(probe["error_code"], error)
                    self.assertEqual(
                        mulgae["health"]["doctor_contract"], "not_observed"
                    )
                    self.assertEqual(
                        mulgae["health"]["config_v3"]["reason_codes"], [error]
                    )
                    self.assertEqual(
                        mulgae["health"]["configured_readiness"]["reason_codes"],
                        [error],
                    )
                    self.assertEqual(
                        mulgae["health"]["role_route_readiness"]["reason_codes"],
                        [error],
                    )
                elif status == "degraded":
                    self.assertEqual(probe["doctor_capability"], "unsupported")
                    self.assertEqual(mulgae["health"]["doctor_contract"], "unsupported")
                    self.assertEqual(
                        mulgae["health"]["configured_readiness"]["reason_codes"],
                        ["doctor_contract_unsupported"],
                    )
                else:
                    self.assertEqual(probe["doctor_capability"], "supported")

    def test_mulgae_global_and_repository_contract_boundaries_are_distinct(
        self,
    ) -> None:
        self.install_fake_tools(
            mulgae_version="v0.1.28",
            mulgae_output_schema="mulgae-command-result.v25",
            mulgae_doctor_schema="mulgae-doctor-result.v9",
        )
        global_mulgae = json.loads(self.inspect_global().stdout)["tools"]["mulgae"]
        self.assertTrue(global_mulgae["cli"]["version_supported"])
        self.assertNotIn("error_code", global_mulgae["cli"]["version_probe"])

        self.install_mulgae_config()
        repository_mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertEqual(repository_mulgae["status"], "degraded")
        self.assertEqual(
            repository_mulgae["probes"]["doctor"]["error_code"],
            "unsupported_output_schema",
        )

    def test_mulgae_future_provider_family_is_preserved(self) -> None:
        self.install_fake_tools(
            mulgae_version="v0.2.0",
            mulgae_output_schema="mulgae-command-result.v27",
            mulgae_doctor_schema="mulgae-doctor-result.v10",
            mulgae_provider_families=("zcode", "grok", "future_provider"),
        )
        self.install_mulgae_config()
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertEqual(mulgae["status"], "configured")
        self.assertEqual(
            [row["family"] for row in mulgae["provider_inventory"]],
            ["zcode", "grok", "future_provider"],
        )

    def test_mulgae_provider_inventory_accepts_native_reorder_and_retirement(
        self,
    ) -> None:
        self.install_fake_tools()
        self.install_mulgae_config()
        raw = subprocess.run(
            ["mulgae", "doctor", "--output", "json"],
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )
        envelope = json.loads(raw.stdout)
        doctor = envelope["result"]["doctor"]
        zcode, grok = doctor["provider_inventory"]
        grok.update(configured=True, referenced_by_roles=["security"], state="future")
        doctor["provider_inventory"] = [grok, zcode]
        doctor["configured_provider_ids"] = ["grok", "zcode"]

        normalized = inspect_tools.normalize_mulgae_doctor(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": envelope,
            },
            inspect_tools.mulgae_native_contract("v0.1.28"),
        )
        self.assertEqual(normalized["doctor_capability"], "supported")
        safe_doctor = normalized["result"]["doctor"]
        self.assertEqual(
            [row["family"] for row in safe_doctor["provider_inventory"]],
            ["grok", "zcode"],
        )
        self.assertEqual(safe_doctor["configured_provider_ids"], ["grok", "zcode"])
        self.assertEqual(safe_doctor["provider_inventory"][0]["state"], "not_observed")
        self.assertEqual(safe_doctor["provider_inventory"][1]["state"], "eligible")

        mismatched = copy.deepcopy(envelope)
        mismatched["result"]["doctor"]["configured_provider_ids"] = [
            "zcode",
            "grok",
        ]
        normalized = inspect_tools.normalize_mulgae_doctor(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": mismatched,
            },
            inspect_tools.mulgae_native_contract("v0.1.28"),
        )
        self.assertEqual(normalized["doctor_capability"], "invalid")

    def test_mulgae_provider_inventory_enforces_bounded_canonical_shape(self) -> None:
        diagnostic = {"status": "not_applicable", "reason_codes": []}
        compatibility = {
            "status": "not_applicable",
            "observed_version": "",
            "eligibility": "not_evaluated",
            "compatibility": "not_observed",
            "minimum_version": "",
            "verified_latest": "",
            "reason_code": "",
        }

        def row(family: str, roles: list[str] | None = None) -> dict[str, object]:
            return {
                "family": family,
                "configured": False,
                "referenced_by_roles": roles or [],
                "state": "not_configured",
                "reason": "not_configured",
                "binary_available": diagnostic,
                "cli_compatible": compatibility,
                "application_compatible": compatibility,
            }

        fields = ("cli_compatible", "application_compatible")
        self.assertEqual(
            inspect_tools.normalize_mulgae_provider_inventory(
                [row("future-provider", ["future-role"])], fields
            )[0]["referenced_by_roles"],
            ["future-role"],
        )
        invalid_inventories = (
            [],
            [row("grok"), row("grok")],
            [row("grok", ["logic", "logic"])],
            [row("Grok")],
            [row("has space")],
            [row("x" * 65)],
            [row(f"provider-{index}") for index in range(65)],
        )
        for inventory in invalid_inventories:
            with self.subTest(inventory_size=len(inventory)):
                self.assertIsNone(
                    inspect_tools.normalize_mulgae_provider_inventory(inventory, fields)
                )

    def test_mulgae_skill_is_independent_from_cli_and_mcp_health(self) -> None:
        self.install_mulgae_skill(root=self.home / ".agents/skills")
        mulgae = json.loads(self.inspect_global().stdout)["tools"]["mulgae"]
        self.assertEqual(mulgae["cli"]["status"], "missing")
        self.assertEqual(mulgae["paired_skill"]["status"], "configured")
        self.assertEqual(mulgae["global_mcp"]["status"], "unavailable")
        installation = mulgae["paired_skill"]["installations"][0]
        self.assertTrue(installation["frontmatter_valid"])
        self.assertIn("/.agents/skills/use-mulgae", installation["path"])
        self.assertTrue(all(item["present"] for item in installation["files"]))
        self.assertTrue(all(item["sha256"] for item in installation["files"]))

    def test_partial_invalid_or_duplicate_mulgae_skills_are_degraded(self) -> None:
        for case in ("partial", "missing_verified_reads", "invalid", "duplicate"):
            with self.subTest(case=case):
                for root in (self.codex_home / "skills", self.home / ".agents/skills"):
                    shutil.rmtree(root / "use-mulgae", ignore_errors=True)
                if case == "partial":
                    self.install_mulgae_skill(complete=False)
                elif case == "missing_verified_reads":
                    self.install_mulgae_skill()
                    (
                        self.codex_home
                        / "skills/use-mulgae/references/verified-reads.md"
                    ).unlink()
                elif case == "invalid":
                    self.install_mulgae_skill(name="wrong-name")
                else:
                    self.install_mulgae_skill()
                    self.install_mulgae_skill(root=self.home / ".agents/skills")
                skill = json.loads(self.inspect_global().stdout)["tools"]["mulgae"][
                    "paired_skill"
                ]
                self.assertEqual(skill["status"], "degraded")
                self.assertEqual(skill["duplicate"], case == "duplicate")

    def test_mulgae_mcp_registration_is_scoped_and_sanitized(self) -> None:
        self.write_project_mcp_config("mulgae")
        self.install_fake_tools(mulgae_mcp_mode="configured")
        completed = self.inspect()
        self.assertNotIn("must-not-leak", completed.stdout)
        registration = json.loads(completed.stdout)["tools"]["mulgae"][
            "mcp_registration"
        ]
        self.assertEqual(registration["status"], "configured")
        self.assertEqual(registration["preferred_scope"], "global")
        self.assertEqual(registration["effective_scope"], "local")
        self.assertTrue(registration["local_confirmation_required"])
        self.assertEqual(
            registration["recommendation"],
            "confirm_local_intent_or_migrate_to_global",
        )
        local = registration["local"]
        self.assertEqual(registration["global"]["status"], "missing")
        self.assertTrue(local["enabled"])
        self.assertTrue(local["stdio"])
        self.assertTrue(local["repository_bound"])
        self.assertTrue(local["arguments_match"])
        self.assertTrue(local["cwd_bound"])
        self.assertTrue(local["required"])
        self.assertEqual(local["required_verification"], "verified")
        self.assertEqual(local["required_output_capability"], "reported")
        self.assertIsNone(local["compatibility_reason"])
        self.assertEqual(registration["codex_version"], "0.149.0")
        self.assertTrue(local["binary_matches_selected"])
        self.assertEqual(local["startup_timeout_sec"], 30)
        self.assertEqual(local["tool_timeout_sec"], 7501)

    def test_mulgae_mcp_registration_accepts_larger_timeouts(self) -> None:
        self.write_project_mcp_config("mulgae", startup=31, timeout=7502)
        self.install_fake_tools(mulgae_mcp_mode="higher-timeout")
        registration = json.loads(self.inspect().stdout)["tools"]["mulgae"][
            "mcp_registration"
        ]
        self.assertEqual(registration["status"], "configured")
        self.assertEqual(registration["local"]["startup_timeout_sec"], 31)
        self.assertEqual(registration["local"]["tool_timeout_sec"], 7502)

    def test_global_mcp_registration_is_preferred_without_local_entry(self) -> None:
        self.repository.joinpath(".codex").mkdir()
        self.repository.joinpath(".codex/config.toml").write_text(
            '[mcp_servers.other]\ncommand = "other"\nargs = []\n',
            encoding="utf-8",
        )
        self.install_fake_tools(
            mulgae_mcp_mode="configured",
            mulgae_mcp_global=True,
            gaori_mcp_mode="configured",
            gaori_mcp_global=True,
        )

        tools = json.loads(self.inspect().stdout)["tools"]
        for name in ("mulgae", "gaori"):
            registration = tools[name]["mcp_registration"]
            self.assertEqual(registration["status"], "configured")
            self.assertEqual(registration["preferred_scope"], "global")
            self.assertEqual(registration["effective_scope"], "global")
            self.assertEqual(registration["global"]["status"], "configured")
            self.assertEqual(registration["local"]["status"], "missing")
            self.assertFalse(registration["local_confirmation_required"])
            self.assertEqual(registration["recommendation"], "none")

    def test_local_mcp_overrides_global_and_requires_confirmation(self) -> None:
        for name in ("mulgae", "gaori"):
            with self.subTest(name=name):
                shutil.rmtree(self.repository / ".codex", ignore_errors=True)
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.write_project_mcp_config(name)
                self.install_fake_tools(
                    mulgae_mcp_mode="configured" if name == "mulgae" else None,
                    mulgae_mcp_global=name == "mulgae",
                    gaori_mcp_mode="configured" if name == "gaori" else None,
                    gaori_mcp_global=name == "gaori",
                )

                registration = json.loads(self.inspect().stdout)["tools"][name][
                    "mcp_registration"
                ]

                self.assertEqual(registration["status"], "configured")
                self.assertEqual(registration["effective_scope"], "local")
                self.assertEqual(registration["global"]["status"], "configured")
                self.assertEqual(registration["local"]["status"], "configured")
                self.assertTrue(registration["local_confirmation_required"])
                self.assertEqual(
                    registration["recommendation"],
                    "confirm_or_remove_local_registration",
                )

    def test_requested_mcp_scope_uses_effective_registration(self) -> None:
        self.write_project_mcp_config("mulgae")
        self.install_fake_tools(
            mulgae_mcp_mode="configured",
            mulgae_mcp_global=True,
            gaori_mcp_mode="configured",
            gaori_mcp_global=True,
        )
        base = ["--repository", str(self.repository)]
        global_request = json.loads(
            self.run_script(*base, "--expected-mulgae-mcp", "global").stdout
        )
        self.assertEqual(
            global_request["requested_mcp"]["mulgae"]["status"], "scope_mismatch"
        )
        local_request = json.loads(
            self.run_script(*base, "--expected-mulgae-mcp", "local").stdout
        )
        self.assertEqual(local_request["requested_mcp"]["mulgae"]["status"], "ready")
        unrequested = json.loads(
            self.run_script(*base, "--expected-mulgae-mcp", "none").stdout
        )
        self.assertEqual(
            unrequested["requested_mcp"]["mulgae"]["status"], "not_requested"
        )
        self.assertEqual(
            unrequested["requested_mcp"]["mulgae"]["effective_scope"], "local"
        )
        gaori_local = json.loads(
            self.run_script(*base, "--expected-gaori-mcp", "local").stdout
        )
        self.assertEqual(
            gaori_local["requested_mcp"]["gaori"]["status"], "scope_mismatch"
        )
        self.assertEqual(
            gaori_local["requested_mcp"]["gaori"]["effective_scope"], "global"
        )

    def test_invalid_global_mcp_registration_is_degraded(self) -> None:
        self.install_fake_tools(
            mulgae_mcp_mode="disabled",
            mulgae_mcp_global=True,
            gaori_mcp_mode="disabled",
            gaori_mcp_global=True,
        )

        tools = json.loads(self.inspect().stdout)["tools"]

        for name in ("mulgae", "gaori"):
            with self.subTest(name=name):
                registration = tools[name]["mcp_registration"]
                self.assertEqual(registration["status"], "degraded")
                self.assertEqual(registration["effective_scope"], "global")
                self.assertEqual(registration["global"]["status"], "degraded")
                self.assertEqual(
                    registration["recommendation"], "continue_with_dev_setup_global"
                )

    def test_global_mcp_probe_failure_uses_structured_scope_inventory(self) -> None:
        self.write_project_mcp_config("mulgae")
        self.install_fake_tools(mulgae_mcp_mode="configured", mulgae_mcp_global=False)

        registration = json.loads(self.inspect().stdout)["tools"]["mulgae"][
            "mcp_registration"
        ]

        self.assertEqual(registration["status"], "configured")
        self.assertEqual(registration["global"]["status"], "missing")
        self.assertEqual(registration["local"]["status"], "configured")

    def test_repository_resolution_ignores_ambient_git_redirection(self) -> None:
        other = self.base / "other-repository"
        other.mkdir()
        subprocess.run(
            ["git", "init", "--quiet"],
            cwd=other,
            env=self.environment,
            check=True,
        )
        self.environment["GIT_DIR"] = str(other / ".git")
        self.environment["GIT_WORK_TREE"] = str(other)

        completed = self.inspect()
        result = json.loads(completed.stdout)

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(Path(result["repository"]["root"]), self.repository.resolve())

    def test_mulgae_mcp_arbitrary_exit_one_is_degraded(self) -> None:
        self.write_project_mcp_config("mulgae")
        self.install_fake_tools(mulgae_mcp_mode="silent-failure")

        registration = json.loads(self.inspect().stdout)["tools"]["mulgae"][
            "mcp_registration"
        ]

        self.assertEqual(registration["status"], "degraded")
        self.assertEqual(registration["reason"], "registration_probe_failed")

    def test_structured_mcp_presence_distinguishes_absence_from_failure(self) -> None:
        base = {
            "attempted": True,
            "ok": False,
            "exit_code": 1,
            "timed_out": False,
        }

        self.assertEqual(
            inspect_tools.classify_ouroboros_registration(
                {**base, "presence": "missing"}, None
            )["status"],
            "missing",
        )
        for presence in ("present", "unverifiable"):
            with self.subTest(presence=presence):
                self.assertEqual(
                    inspect_tools.classify_ouroboros_registration(
                        {**base, "presence": presence}, None
                    )["status"],
                    "degraded",
                )

    def test_mcp_registration_probe_uses_remaining_budget_for_inventory(self) -> None:
        direct_failure = {
            "attempted": True,
            "ok": False,
            "exit_code": 1,
            "timed_out": False,
            "stdout": "",
            "stderr": "arbitrary diagnostic wording",
        }
        inventory = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": [],
        }
        with (
            mock.patch.object(
                inspect_tools, "run_command", return_value=direct_failure
            ),
            mock.patch.object(
                inspect_tools, "json_probe", return_value=inventory
            ) as listing,
            mock.patch.object(
                inspect_tools.time, "monotonic", side_effect=(100.0, 100.25)
            ),
        ):
            probe = inspect_tools.mcp_registration_probe(
                "/usr/local/bin/codex", "mulgae", Path("/"), 1.0
            )

        self.assertEqual(probe["presence"], "missing")
        self.assertEqual(listing.call_args.args[2], 0.75)

    def test_mcp_registration_probe_preserves_malformed_success(self) -> None:
        malformed_success = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "stdout": "not-json",
            "stderr": "",
        }
        with (
            mock.patch.object(
                inspect_tools, "run_command", return_value=malformed_success
            ),
            mock.patch.object(inspect_tools, "json_probe") as listing,
        ):
            probe = inspect_tools.mcp_registration_probe(
                "/usr/local/bin/codex", "ouroboros", Path("/"), 1.0
            )

        self.assertTrue(probe["response_invalid"])
        self.assertEqual(probe["error_code"], "invalid_json")
        self.assertNotIn("presence", probe)
        listing.assert_not_called()
        classified = inspect_tools.classify_ouroboros_registration(probe, None)
        self.assertEqual(classified["status"], "degraded")
        self.assertEqual(classified["probe"]["reason"], "registration_invalid_json")

    def test_mcp_registration_probe_does_not_start_inventory_after_budget(self) -> None:
        direct_failure = {
            "attempted": True,
            "ok": False,
            "exit_code": 1,
            "timed_out": False,
            "stdout": "",
            "stderr": "",
        }
        with (
            mock.patch.object(
                inspect_tools, "run_command", return_value=direct_failure
            ),
            mock.patch.object(inspect_tools, "json_probe") as listing,
            mock.patch.object(
                inspect_tools.time, "monotonic", side_effect=(100.0, 101.5)
            ),
        ):
            probe = inspect_tools.mcp_registration_probe(
                "/usr/local/bin/codex", "mulgae", Path("/"), 1.0
            )

        self.assertEqual(probe["presence"], "unverifiable")
        listing.assert_not_called()

    def test_mcp_registration_timeout_never_starts_a_second_probe(self) -> None:
        timed_out = {
            "attempted": True,
            "ok": False,
            "exit_code": None,
            "timed_out": True,
            "stdout": "",
            "stderr": "",
        }
        with (
            mock.patch.object(inspect_tools, "run_command", return_value=timed_out),
            mock.patch.object(inspect_tools, "json_probe") as listing,
        ):
            probe = inspect_tools.mcp_registration_probe(
                "/usr/local/bin/codex", "mulgae", Path("/"), 1.0
            )

        self.assertEqual(probe["presence"], "unverifiable")
        listing.assert_not_called()

    def test_global_mcp_adapter_owns_probe_and_classifier_signatures(self) -> None:
        probe = {
            "attempted": True,
            "ok": False,
            "exit_code": 1,
            "timed_out": False,
            "presence": "missing",
        }
        with (
            mock.patch.object(
                inspect_tools.shutil, "which", return_value="/usr/local/bin/codex"
            ),
            mock.patch.object(
                inspect_tools, "mcp_registration_probe", return_value=probe
            ) as registration_probe,
            mock.patch.object(
                inspect_tools,
                "classify_gaori_mcp_scope",
                return_value={"status": "missing"},
            ) as classifier,
        ):
            result = inspect_tools.inspect_global_mcp_scope(
                "gaori", "/usr/local/bin/gaori", Path("/tmp/repository"), 2.0
            )

        self.assertEqual(result["status"], "missing")
        registration_probe.assert_called_once_with(
            "/usr/local/bin/codex", "gaori", Path("/"), 2.0
        )
        classifier.assert_called_once_with(
            probe, "/usr/local/bin/gaori", Path("/tmp/repository"), "global"
        )

    def test_normalized_probe_drops_untrusted_json_fields(self) -> None:
        raw = {
            "attempted": True,
            "ok": True,
            "exit_code": 0,
            "timed_out": False,
            "result": {
                "version": "0.2.7",
                "credential": "AQUARIUM_QA_SYNTHETIC_SECRET",
            },
        }

        normalized = inspect_tools.normalized_probe(raw)

        self.assertNotIn("result", normalized)
        self.assertNotIn("credential", json.dumps(normalized))

    def test_json_probe_rejects_nonfinite_constants(self) -> None:
        for constant in ("NaN", "Infinity", "-Infinity", "1e309"):
            with self.subTest(constant=constant):
                probe = inspect_tools.parse_json_probe(
                    {
                        "attempted": True,
                        "ok": True,
                        "exit_code": 0,
                        "timed_out": False,
                        "stdout": f'{{"value":{constant}}}',
                    }
                )

                self.assertFalse(probe["ok"])
                self.assertEqual(probe["error_code"], "invalid_json")

        duplicate = inspect_tools.parse_json_probe(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "stdout": '{"version":"0.2.6","version":"0.2.7"}',
            }
        )

        self.assertFalse(duplicate["ok"])
        self.assertEqual(duplicate["error_code"], "invalid_json")

    def test_sanho_doctor_severities_follow_native_contract(self) -> None:
        for severity, warnings, valid in (
            ("ok", 0, True),
            ("info", 0, True),
            ("warning", 1, True),
            ("warning", 0, False),
            ("info", 1, False),
            ("error", 0, False),
        ):
            with self.subTest(severity=severity, warnings=warnings):
                result = inspect_tools.normalize_sanho_doctor(
                    {
                        "attempted": True,
                        "ok": True,
                        "exit_code": 0,
                        "timed_out": False,
                        "result": {
                            "warnings": warnings,
                            "checks": [
                                {
                                    "name": "base-derivation",
                                    "severity": severity,
                                    "detail": "private synthetic detail",
                                }
                            ],
                        },
                    }
                )
                self.assertEqual(result["contract_valid"], valid)
                self.assertNotIn("private synthetic detail", json.dumps(result))

    def test_sanho_normalizers_emit_only_typed_aggregate_evidence(self) -> None:
        secret = "QA21_SYNTHETIC_SECRET"
        status = inspect_tools.normalize_sanho_status(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": {
                    "relation": {"known": True, "behind": secret, "ahead": 0},
                    "local_readiness": {
                        "sync": {"ready": False, "blocked_by": [secret]},
                        "pull": {"ready": False, "blocked_by": [secret]},
                    },
                },
            }
        )
        doctor = inspect_tools.normalize_sanho_doctor(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": {
                    "warnings": 0,
                    "checks": [{"name": secret, "severity": secret}],
                },
            }
        )

        self.assertFalse(status["contract_valid"])
        self.assertFalse(doctor["contract_valid"])
        self.assertNotIn(secret, json.dumps({"status": status, "doctor": doctor}))

    def test_untrusted_mulgae_and_podway_fields_are_not_reflected(self) -> None:
        secret = "QA21_SYNTHETIC_SECRET"
        mulgae = inspect_tools.normalize_mulgae_doctor(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": {
                    "schema_version": "mulgae-command-result.v26",
                    "result": {
                        "kind": secret,
                        "readiness": secret,
                        "diagnostic_summary": {
                            "component": secret,
                            "phase": secret,
                            "provider_session_fingerprint": secret,
                        },
                        "doctor": {
                            "schema_version": "mulgae-doctor-result.v9",
                            "config": {"status": secret, "uri": secret},
                        },
                    },
                },
            },
            inspect_tools.mulgae_native_contract("v0.1.28"),
        )
        podway, _ = inspect_tools.normalize_podway_envelope(
            {
                "attempted": True,
                "ok": False,
                "exit_code": 1,
                "timed_out": False,
                "result": {"schema": "podway.error/v2", "code": secret},
            },
            "session.status",
        )

        self.assertNotIn(secret, json.dumps({"mulgae": mulgae, "podway": podway}))
        self.assertEqual(podway["error_code"], "unrecognized_podway_error")

    def test_global_mcp_probe_ignores_diagnostic_wording(self) -> None:
        self.write_project_mcp_config("mulgae")
        self.install_fake_tools(
            mulgae_mcp_mode="configured", mcp_neutral_mixed_missing=True
        )

        registration = json.loads(self.inspect().stdout)["tools"]["mulgae"][
            "mcp_registration"
        ]

        self.assertEqual(registration["status"], "configured")
        self.assertEqual(registration["global"]["status"], "missing")
        self.assertEqual(registration["local"]["status"], "configured")

    def test_mcp_list_failure_or_invalid_shape_does_not_prove_absence(self) -> None:
        self.write_project_mcp_config("mulgae")
        for mode in (
            "failure",
            "malformed",
            "duplicate",
            "non-object-entry",
            "nameless-entry",
        ):
            with self.subTest(mode=mode):
                self.install_fake_tools(mulgae_mcp_mode="missing", mcp_list_mode=mode)
                registration = json.loads(self.inspect().stdout)["tools"]["mulgae"][
                    "mcp_registration"
                ]
                self.assertEqual(registration["global"]["status"], "degraded")

    def test_symlinked_mulgae_and_codex_configuration_skip_owning_probes(self) -> None:
        external = self.base / "external-config"
        external.mkdir()
        external.joinpath("config.yaml").write_text("version: 3\n", encoding="utf-8")
        external.joinpath("local.yaml").write_text("providers: {}\n", encoding="utf-8")
        external.joinpath("config.toml").write_text(
            "[mcp_servers.mulgae]\n", encoding="utf-8"
        )
        self.repository.joinpath(".mulgae").mkdir()
        self.repository.joinpath(".mulgae/config.yaml").symlink_to(
            external / "config.yaml"
        )
        self.repository.joinpath(".mulgae/local.yaml").symlink_to(
            external / "local.yaml"
        )
        self.repository.joinpath(".codex").mkdir()
        self.repository.joinpath(".codex/config.toml").symlink_to(
            external / "config.toml"
        )
        self.install_fake_tools(mulgae_mcp_mode="configured")

        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]

        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(
            mulgae["probes"]["doctor"]["reason"], "configuration_symlinked"
        )
        self.assertIsNone(mulgae["configuration"][1]["mode"])
        self.assertEqual(
            mulgae["mcp_registration"]["reason"],
            "project_configuration_symlinked",
        )

    def test_mulgae_mcp_registration_mismatch_is_degraded(self) -> None:
        self.repository.joinpath(".codex").mkdir()
        self.repository.joinpath(".codex/config.toml").write_text(
            "[mcp_servers.mulgae]\n", encoding="utf-8"
        )
        modes = (
            "wrong-args",
            "wrong-cwd",
            "disabled",
            "required-false",
            "non-stdio",
            "wrong-command",
            "startup-timeout",
            "tool-timeout",
        )
        for mode in modes:
            with self.subTest(mode=mode):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(mulgae_mcp_mode=mode)
                registration = json.loads(
                    self.inspect(timeout_seconds=NORMAL_PROBE_TIMEOUT_SECONDS).stdout
                )["tools"]["mulgae"]["mcp_registration"]
                self.assertEqual(registration["status"], "degraded")
                self.assertEqual(
                    registration["local"]["reason"], "registration_mismatch"
                )

    def test_mulgae_mcp_absent_required_is_compatible_but_unverifiable(self) -> None:
        self.write_project_mcp_config("mulgae")
        self.install_fake_tools(mulgae_mcp_mode="required-absent")
        registration = json.loads(self.inspect().stdout)["tools"]["mulgae"][
            "mcp_registration"
        ]
        self.assertEqual(registration["status"], "configured")
        local = registration["local"]
        self.assertIsNone(local["required"])
        self.assertEqual(local["required_verification"], "unverifiable")
        self.assertEqual(local["required_output_capability"], "not_reported")
        self.assertEqual(local["compatibility_reason"], "required_unverifiable")
        self.assertNotIn("reason", local)

    def test_mulgae_mcp_invalid_required_type_fails_closed(self) -> None:
        self.repository.joinpath(".codex").mkdir()
        self.repository.joinpath(".codex/config.toml").write_text(
            "[mcp_servers.mulgae]\n", encoding="utf-8"
        )
        self.install_fake_tools(mulgae_mcp_mode="invalid-required")
        registration = json.loads(self.inspect().stdout)["tools"]["mulgae"][
            "mcp_registration"
        ]
        self.assertEqual(registration["status"], "degraded")
        self.assertEqual(registration["reason"], "invalid_registration_result")
        self.assertEqual(registration["local"]["required_output_capability"], "invalid")

    def test_mulgae_mcp_absence_is_not_cli_degradation(self) -> None:
        self.install_fake_tools(mulgae_mcp_mode="missing")
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertEqual(mulgae["mcp_registration"]["status"], "missing")
        self.assertEqual(mulgae["mcp_registration"]["reason"], "registration_not_found")
        self.assertEqual(mulgae["mcp_registration"]["codex_version"], "0.149.0")
        self.assertEqual(
            mulgae["mcp_registration"]["recommendation"],
            "continue_with_dev_setup_global",
        )
        self.assertEqual(mulgae["probes"]["doctor"]["reason"], "configuration_missing")
        if platform.system() == "Darwin" and platform.machine() in {"arm64", "aarch64"}:
            self.assertEqual(mulgae["status"], "installed")

    def test_mulgae_mcp_is_status_gating_only_when_selected(self) -> None:
        self.install_fake_tools(mulgae_mcp_mode="missing")
        self.install_mulgae_config()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            optional = inspect_tools.inspect_mulgae(
                self.repository.resolve(),
                NORMAL_PROBE_TIMEOUT_SECONDS,
                require_mcp=False,
            )
            required = inspect_tools.inspect_mulgae(
                self.repository.resolve(),
                NORMAL_PROBE_TIMEOUT_SECONDS,
                require_mcp=True,
            )
        self.assertEqual(optional["status"], "configured")
        self.assertFalse(optional["mcp_required_for_status"])
        self.assertEqual(required["status"], "degraded")
        self.assertTrue(required["mcp_required_for_status"])

    def test_unrequested_degraded_mulgae_mcp_does_not_block_cli_readiness(self) -> None:
        self.install_fake_tools(mulgae_mcp_mode="disabled", mulgae_mcp_global=True)
        self.install_mulgae_config()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            ordinary = inspect_tools.inspect_mulgae(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
            unrequested = inspect_tools.inspect_mulgae(
                self.repository.resolve(),
                NORMAL_PROBE_TIMEOUT_SECONDS,
                expected_mcp_scope="none",
            )
            explicit = inspect_tools.inspect_mulgae(
                self.repository.resolve(),
                NORMAL_PROBE_TIMEOUT_SECONDS,
                expected_mcp_scope="global",
            )
            required = inspect_tools.inspect_mulgae(
                self.repository.resolve(),
                NORMAL_PROBE_TIMEOUT_SECONDS,
                require_mcp=True,
                expected_mcp_scope="none",
            )
        self.assertEqual(unrequested["mcp_registration"]["status"], "degraded")
        self.assertEqual(ordinary["status"], "degraded")
        self.assertEqual(unrequested["status"], "configured")
        self.assertEqual(explicit["status"], "degraded")
        self.assertEqual(required["status"], "degraded")
        self.assertEqual(
            inspect_tools.assess_requested_mcp_scope(
                unrequested["mcp_registration"], "none"
            )["status"],
            "not_requested",
        )
        self.assertEqual(
            inspect_tools.assess_requested_mcp_scope(
                explicit["mcp_registration"], "global"
            )["status"],
            "registration_degraded",
        )

    def test_gaori_version_support_and_config_check_are_explicit(self) -> None:
        cases = (
            ("0.1.11", False, "degraded"),
            ("0.1.12", False, "degraded"),
            ("0.1.13", False, "degraded"),
            ("0.1.14", False, "degraded"),
            ("0.1.15", False, "degraded"),
            ("0.1.16", False, "degraded"),
            ("v0.1.16", False, "degraded"),
            ("0.1.17", False, "degraded"),
            ("v0.1.17", False, "degraded"),
            ("0.1.18", False, "degraded"),
            ("v0.1.18", False, "degraded"),
            ("v0.1.19", False, "degraded"),
            ("0.1.20", True, "configured"),
            ("v0.1.20", True, "configured"),
            ("v0.1.21", True, "configured"),
            ("v0.1.20-rc.1", False, "degraded"),
            ("v0.1.020", False, "degraded"),
            ("v0.1.17-rc.1", False, "degraded"),
            ("v0.1.18-rc.1", False, "degraded"),
            ("v0.1.018", False, "degraded"),
            ("vv0.1.18", False, "degraded"),
            ("v0.1.14-rc.1", False, "degraded"),
            ("v0.1.99", True, "configured"),
            ("0.2.0", False, "degraded"),
        )
        self.repository.joinpath(".gaori").mkdir()
        self.repository.joinpath(".gaori/tester.yaml").write_text(
            "version: 2\n", encoding="utf-8"
        )
        for version, supported, status in cases:
            with self.subTest(version=version):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(gaori_version=version)
                gaori = json.loads(self.inspect().stdout)["tools"]["gaori"]
                self.assertEqual(gaori["version_supported"], supported)
                self.assertEqual(gaori["status"], status)
                self.assertTrue(gaori["probes"]["config_check"]["attempted"])

        for executable in self.bin_directory.iterdir():
            executable.unlink()
        self.install_fake_tools(gaori_config_ok=False)
        gaori = json.loads(self.inspect().stdout)["tools"]["gaori"]
        self.assertFalse(gaori["probes"]["config_check"]["ok"])
        self.assertEqual(gaori["status"], "degraded")

        for executable in self.bin_directory.iterdir():
            executable.unlink()
        self.install_fake_tools(malformed_gaori_config=True)
        gaori = json.loads(self.inspect().stdout)["tools"]["gaori"]
        self.assertEqual(gaori["probes"]["config_check"]["error_code"], "invalid_json")
        self.assertEqual(gaori["status"], "degraded")

        for executable in self.bin_directory.iterdir():
            executable.unlink()
        self.install_fake_tools(slow_gaori_config=True)
        gaori = json.loads(self.inspect(timeout_seconds=0.5).stdout)["tools"]["gaori"]
        self.assertTrue(gaori["probes"]["config_check"]["timed_out"])
        self.assertEqual(gaori["status"], "degraded")

    def test_symlinked_gaori_configuration_is_not_probed(self) -> None:
        self.repository.joinpath(".gaori").mkdir()
        external = self.base / "credentials.yaml"
        external.write_text("credential-marker: secret\n", encoding="utf-8")
        self.repository.joinpath(".gaori/tester.yaml").symlink_to(external)
        self.install_fake_tools()

        completed = self.inspect()
        gaori = json.loads(completed.stdout)["tools"]["gaori"]
        configuration = gaori["configuration"][0]

        self.assertFalse(configuration["present"])
        self.assertTrue(configuration["symlinked"])
        self.assertFalse(gaori["probes"]["config_check"]["attempted"])
        self.assertNotIn("credential-marker", completed.stdout)

    def test_symlinked_gaori_rules_are_not_probed(self) -> None:
        self.repository.joinpath(".gaori/tester").mkdir(parents=True)
        self.repository.joinpath(".gaori/tester.yaml").write_text(
            "version: 2\n", encoding="utf-8"
        )
        external = self.base / "external-rules"
        external.mkdir()
        external.joinpath("example.yaml").write_text(
            "credential-marker: secret\n", encoding="utf-8"
        )
        self.repository.joinpath(".gaori/tester/rules").symlink_to(
            external, target_is_directory=True
        )
        self.install_fake_tools()

        completed = self.inspect()
        gaori = json.loads(completed.stdout)["tools"]["gaori"]

        self.assertFalse(gaori["probes"]["config_check"]["attempted"])
        self.assertEqual(
            gaori["probes"]["config_check"]["reason"], "configuration_symlinked"
        )
        self.assertNotIn("credential-marker", completed.stdout)

    def test_symlinked_gaori_rule_file_is_not_probed(self) -> None:
        rules = self.repository / ".gaori/tester/rules"
        rules.mkdir(parents=True)
        self.repository.joinpath(".gaori/tester.yaml").write_text(
            "version: 2\n", encoding="utf-8"
        )
        external = self.base / "external-rule.yaml"
        external.write_text("credential-marker: secret\n", encoding="utf-8")
        rules.joinpath("external.yaml").symlink_to(external)
        self.install_fake_tools()

        completed = self.inspect()
        gaori = json.loads(completed.stdout)["tools"]["gaori"]

        self.assertTrue(gaori["configuration"][1]["tree_symlinked"])
        self.assertFalse(gaori["probes"]["config_check"]["attempted"])
        self.assertNotIn("credential-marker", completed.stdout)

    def test_symlinked_gaori_toolchain_is_not_probed(self) -> None:
        self.repository.joinpath(".gaori").mkdir()
        self.repository.joinpath(".gaori/tester.yaml").write_text(
            "version: 2\n", encoding="utf-8"
        )
        external = self.base / "external-toolchain.yaml"
        external.write_text("credential-marker: secret\n", encoding="utf-8")
        self.repository.joinpath(".gaori/toolchain.yaml").symlink_to(external)
        self.install_fake_tools()

        completed = self.inspect()
        gaori = json.loads(completed.stdout)["tools"]["gaori"]

        self.assertFalse(gaori["probes"]["config_check"]["attempted"])
        self.assertNotIn("credential-marker", completed.stdout)

    def test_gaori_skill_is_independent_from_cli_and_mcp_health(self) -> None:
        self.install_gaori_skill(root=self.home / ".agents/skills")
        gaori = json.loads(self.inspect_global().stdout)["tools"]["gaori"]
        self.assertEqual(gaori["cli"]["status"], "missing")
        self.assertEqual(gaori["paired_skill"]["status"], "configured")
        self.assertEqual(gaori["global_mcp"]["status"], "unavailable")
        installation = gaori["paired_skill"]["installations"][0]
        self.assertTrue(installation["frontmatter_valid"])
        self.assertTrue(all(item["present"] for item in installation["files"]))
        self.assertTrue(all(item["sha256"] for item in installation["files"]))
        self.assertEqual(
            [item["path"] for item in installation["files"]],
            [
                "SKILL.md",
                "references/authoring.md",
                "references/existing-logs.md",
                "references/fallbacks.md",
                "references/lifecycle.md",
                "references/recovery.md",
                "references/retention.md",
            ],
        )

    def test_partial_invalid_or_duplicate_gaori_skills_are_degraded(self) -> None:
        for case in ("partial", "legacy", "invalid", "duplicate"):
            with self.subTest(case=case):
                for root in (self.codex_home / "skills", self.home / ".agents/skills"):
                    shutil.rmtree(root / "use-gaori", ignore_errors=True)
                if case == "partial":
                    self.install_gaori_skill(complete=False)
                elif case == "legacy":
                    self.install_agent_skill(
                        "use-gaori", root=self.home / ".agents/skills"
                    )
                elif case == "invalid":
                    self.install_gaori_skill(name="wrong-name")
                else:
                    self.install_gaori_skill()
                    self.install_gaori_skill(root=self.home / ".agents/skills")
                skill = json.loads(self.inspect_global().stdout)["tools"]["gaori"][
                    "paired_skill"
                ]
                self.assertEqual(skill["status"], "degraded")
                self.assertEqual(skill["duplicate"], case == "duplicate")

    def test_gaori_mcp_registration_is_scoped_and_sanitized(self) -> None:
        self.write_project_mcp_config("gaori")
        self.install_fake_tools(gaori_mcp_mode="configured")
        completed = self.inspect()
        self.assertNotIn("must-not-leak", completed.stdout)
        registration = json.loads(completed.stdout)["tools"]["gaori"][
            "mcp_registration"
        ]
        self.assertEqual(registration["status"], "configured")
        self.assertEqual(registration["preferred_scope"], "global")
        self.assertEqual(registration["effective_scope"], "local")
        local = registration["local"]
        self.assertTrue(local["enabled"])
        self.assertTrue(local["stdio"])
        self.assertTrue(local["repository_bound"])
        self.assertTrue(local["command_resolvable"])
        self.assertTrue(local["binary_matches_selected"])
        self.assertEqual(local["tool_timeout_sec"], 3601)

    def test_gaori_mcp_registration_accepts_larger_timeout(self) -> None:
        self.write_project_mcp_config("gaori", timeout=3602)
        self.install_fake_tools(gaori_mcp_mode="higher-timeout")
        registration = json.loads(self.inspect().stdout)["tools"]["gaori"][
            "mcp_registration"
        ]
        self.assertEqual(registration["status"], "configured")
        self.assertEqual(registration["local"]["tool_timeout_sec"], 3602)

    def test_gaori_mcp_registration_does_not_assume_command_duration(self) -> None:
        self.write_project_mcp_config("gaori")
        for mode, timeout in (("tool-timeout", 3600), ("timeout-absent", None)):
            with self.subTest(mode=mode):
                self.install_fake_tools(gaori_mcp_mode=mode)
                registration = json.loads(self.inspect().stdout)["tools"]["gaori"][
                    "mcp_registration"
                ]
                self.assertEqual(registration["status"], "configured")
                self.assertEqual(registration["local"]["tool_timeout_sec"], timeout)

    def test_gaori_mcp_registration_mismatch_is_degraded(self) -> None:
        self.repository.joinpath(".codex").mkdir()
        self.repository.joinpath(".codex/config.toml").write_text(
            "[mcp_servers.gaori]\n", encoding="utf-8"
        )
        for mode in (
            "wrong-repo",
            "disabled",
            "non-stdio",
            "missing-command",
            "wrong-command",
            "timeout-zero",
            "timeout-boolean",
            "timeout-invalid",
            "extra-arg",
        ):
            with self.subTest(mode=mode):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(gaori_mcp_mode=mode)
                registration = json.loads(self.inspect().stdout)["tools"]["gaori"][
                    "mcp_registration"
                ]
                self.assertEqual(registration["status"], "degraded")
                local = registration["local"]
                self.assertEqual(local["reason"], "registration_mismatch")
                if mode == "wrong-command":
                    self.assertTrue(local["command_resolvable"])
                    self.assertFalse(local["binary_matches_selected"])
                if mode == "extra-arg":
                    self.assertFalse(local["arguments_match"])

    def test_symlinked_paired_skill_is_degraded(self) -> None:
        source = self.base / "source-skill"
        self.install_gaori_skill(root=source)
        target_root = self.codex_home / "skills"
        target_root.mkdir(parents=True, exist_ok=True)
        target_root.joinpath("use-gaori").symlink_to(
            source / "use-gaori", target_is_directory=True
        )

        skill = json.loads(self.inspect_global().stdout)["tools"]["gaori"][
            "paired_skill"
        ]

        self.assertEqual(skill["status"], "degraded")
        self.assertTrue(skill["installations"][0]["symlinked"])

    def test_symlinked_paired_skill_ancestor_is_not_read(self) -> None:
        self.install_gaori_skill()
        skill_directory = self.codex_home / "skills/use-gaori"
        shutil.rmtree(skill_directory / "references")
        external = self.base / "sensitive"
        external.mkdir()
        for name in (
            "authoring.md",
            "existing-logs.md",
            "fallbacks.md",
            "lifecycle.md",
            "recovery.md",
            "retention.md",
        ):
            external.joinpath(name).write_text(
                "credential-value-must-not-be-read\n", encoding="utf-8"
            )
        skill_directory.joinpath("references").symlink_to(
            external, target_is_directory=True
        )

        completed = self.inspect_global()
        skill = json.loads(completed.stdout)["tools"]["gaori"]["paired_skill"]

        self.assertNotIn("credential-value-must-not-be-read", completed.stdout)
        self.assertEqual(skill["status"], "degraded")
        references = [
            entry
            for entry in skill["installations"][0]["files"]
            if entry["path"].startswith("references/")
        ]
        self.assertTrue(all(entry["symlinked"] for entry in references))
        self.assertTrue(all(entry["sha256"] is None for entry in references))

    def test_gaori_mcp_absence_is_not_cli_degradation(self) -> None:
        self.install_fake_tools(gaori_mcp_mode="missing")
        gaori = json.loads(self.inspect().stdout)["tools"]["gaori"]
        self.assertEqual(gaori["status"], "installed")
        self.assertEqual(gaori["mcp_registration"]["status"], "missing")
        self.assertEqual(gaori["mcp_registration"]["reason"], "registration_not_found")
        self.assertEqual(
            gaori["mcp_registration"]["recommendation"],
            "continue_with_dev_setup_global",
        )

    def test_worktree_counts_staged_unstaged_and_untracked_files(self) -> None:
        self.repository.joinpath("tracked.txt").write_text("staged\n", encoding="utf-8")
        self.git("add", "tracked.txt")
        self.repository.joinpath("tracked.txt").write_text(
            "unstaged\n", encoding="utf-8"
        )
        self.repository.joinpath("untracked.txt").write_text("new\n", encoding="utf-8")
        completed = self.inspect()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        counts = json.loads(completed.stdout)["repository"]["worktree"]
        self.assertEqual(
            counts, {"conflicted": 0, "staged": 1, "unstaged": 1, "untracked": 1}
        )

    def test_renamed_files_are_counted_once_as_staged(self) -> None:
        self.git("mv", "tracked.txt", "renamed.txt")
        completed = self.inspect()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        counts = json.loads(completed.stdout)["repository"]["worktree"]
        self.assertEqual(
            counts, {"conflicted": 0, "staged": 1, "unstaged": 0, "untracked": 0}
        )

    def test_repository_reports_root_branch_and_upstream_state(self) -> None:
        default_branch = self.git("branch", "--show-current").stdout.strip()
        completed = self.inspect()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        repository = json.loads(completed.stdout)["repository"]
        self.assertEqual(repository["root"], str(self.repository.resolve()))
        self.assertEqual(repository["branch"], default_branch)
        self.assertIsNone(repository["upstream"])
        self.git("branch", "other")
        self.git("branch", "--set-upstream-to=other", default_branch)
        tracking = json.loads(self.inspect().stdout)["repository"]
        self.assertEqual(tracking["branch"], default_branch)
        self.assertEqual(tracking["upstream"], "other")
        self.git("checkout", "--quiet", "--detach")
        head = self.git("rev-parse", "--short", "HEAD").stdout.strip()
        detached = json.loads(self.inspect().stdout)["repository"]
        self.assertEqual(detached["branch"], head)
        self.assertIsNone(detached["upstream"])

    def test_invalid_lora_frontmatter_is_degraded(self) -> None:
        self.install_lora_skill("lore-commits")
        invalid_directory = self.codex_home / "skills" / "lore-query"
        invalid_directory.mkdir(parents=True)
        invalid_directory.joinpath("SKILL.md").write_text(
            "---\nname: wrong-name\ndescription: Test skill.\n---\n", encoding="utf-8"
        )
        completed = self.inspect_global()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        lora = json.loads(completed.stdout)["tools"]["lora"]
        self.assertEqual(lora["status"], "degraded")
        self.assertFalse(lora["installed"])
        self.assertFalse(lora["skills"]["lore-query"]["frontmatter_valid"])

    def test_incomplete_lora_installation_is_degraded(self) -> None:
        self.install_lora_skill("lore-commits")
        (self.codex_home / "skills/lore-query").mkdir(parents=True)
        lora = json.loads(self.inspect_global().stdout)["tools"]["lora"]
        self.assertEqual(lora["status"], "degraded")
        self.assertFalse(lora["installed"])
        self.assertFalse(
            lora["skills"]["lore-query"]["installations"][0]["skill_file_present"]
        )

    def test_duplicate_lora_installation_is_degraded(self) -> None:
        for name in ("lore-commits", "lore-query"):
            self.install_lora_skill(name)
        self.install_lora_skill("lore-query", root=self.home / ".agents/skills")
        lora = json.loads(self.inspect_global().stdout)["tools"]["lora"]
        self.assertEqual(lora["status"], "degraded")
        self.assertFalse(lora["installed"])
        self.assertTrue(lora["skills"]["lore-query"]["duplicate"])
        self.assertEqual(len(lora["skills"]["lore-query"]["installations"]), 2)

    def test_symlinked_lora_installation_is_degraded(self) -> None:
        self.install_lora_skill("lore-commits")
        source = self.install_lora_skill("lore-query", root=self.base / "source-skills")
        target_root = self.codex_home / "skills"
        target_root.mkdir(parents=True, exist_ok=True)
        target_root.joinpath("lore-query").symlink_to(source, target_is_directory=True)
        lora = json.loads(self.inspect_global().stdout)["tools"]["lora"]
        self.assertEqual(lora["status"], "degraded")
        self.assertFalse(lora["installed"])
        self.assertTrue(lora["skills"]["lore-query"]["symlinked"])

    def test_conflicted_files_are_counted_separately(self) -> None:
        default_branch = self.git("branch", "--show-current").stdout.strip()
        self.git("checkout", "--quiet", "-b", "other")
        self.repository.joinpath("tracked.txt").write_text("other\n", encoding="utf-8")
        self.git("commit", "--quiet", "-am", "Other")
        self.git("checkout", "--quiet", default_branch)
        self.repository.joinpath("tracked.txt").write_text(
            "default\n", encoding="utf-8"
        )
        self.git("commit", "--quiet", "-am", "Default")
        self.git("merge", "other", check=False)
        completed = self.inspect()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        counts = json.loads(completed.stdout)["repository"]["worktree"]
        self.assertEqual(counts["conflicted"], 1)
        self.assertEqual(counts["staged"], 0)
        self.assertEqual(counts["unstaged"], 0)

    def test_invalid_and_non_git_paths_return_structured_errors(self) -> None:
        invalid = self.inspect(self.base / "missing")
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(
            json.loads(invalid.stdout)["error"]["code"], "invalid_repository_path"
        )
        non_git = self.base / "not-git"
        non_git.mkdir()
        outside = self.inspect(non_git)
        self.assertEqual(outside.returncode, 2)
        self.assertEqual(
            json.loads(outside.stdout)["error"]["code"], "not_a_git_repository"
        )

    def test_missing_repository_argument_returns_a_json_error_envelope(self) -> None:
        completed = self.run_script()
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], "aquarium-dev-setup-inspection.v25")
        self.assertEqual(payload["error"]["code"], "invalid_arguments")
        self.assertTrue(payload["error"]["message"].strip())

    def test_unknown_argument_value_is_not_reflected(self) -> None:
        secret = "QA20_SYNTHETIC_SECRET"

        completed = self.run_script(
            "--repository", str(self.repository), f"--api-token={secret}"
        )

        self.assertEqual(completed.returncode, 2)
        self.assertNotIn(secret, completed.stdout)

    def test_untrusted_version_and_go_fields_are_omitted(self) -> None:
        secret = "QA20_SYNTHETIC_SECRET"
        self.install_fake_tools(
            sanho_version=secret,
            mulgae_version=secret,
            gaori_version=secret,
            go_version=secret,
        )

        completed = self.inspect()

        self.assertEqual(completed.returncode, 0)
        self.assertNotIn(secret, completed.stdout)

    def test_non_positive_timeout_is_rejected_before_inspection(self) -> None:
        for timeout_seconds in (0, float("nan"), float("inf"), 1e308):
            with self.subTest(timeout_seconds=timeout_seconds):
                completed = self.inspect(timeout_seconds=timeout_seconds)
                self.assertEqual(completed.returncode, 2)
                error = json.loads(completed.stdout)["error"]
                self.assertEqual(error["code"], "invalid_arguments")
                self.assertTrue(error["message"].strip())

    def test_oversized_mcp_timeout_is_not_a_supported_number(self) -> None:
        self.assertFalse(inspect_tools.finite_number(10**400))

    def test_execution_failures_are_reported_without_json_parsing(self) -> None:
        with mock.patch(
            "inspect_tools.subprocess.run", side_effect=OSError("boom")
        ) as patched_run:
            raw_probe = inspect_tools.run_command(["anything"], self.repository, 1.0)
        self.assertEqual(patched_run.call_count, 1)
        self.assertTrue(raw_probe["attempted"])
        self.assertFalse(raw_probe["ok"])
        self.assertIsNone(raw_probe["exit_code"])
        self.assertFalse(raw_probe["timed_out"])
        self.assertEqual(raw_probe["error_code"], "execution_failed")
        self.assertEqual(raw_probe["error_type"], "OSError")
        probe = inspect_tools.parse_json_probe(raw_probe)
        self.assertEqual(probe["error_code"], "execution_failed")
        self.assertNotIn("result", probe)

    def test_invalid_utf8_probe_output_is_replaced_and_classified(self) -> None:
        raw_probe = inspect_tools.run_command(
            [
                sys.executable,
                "-c",
                "import os; os.write(1, b'\\xff')",
            ],
            self.repository,
            1.0,
        )

        self.assertTrue(raw_probe["ok"])
        self.assertEqual(raw_probe["stdout"], "\ufffd")
        probe = inspect_tools.parse_json_probe(raw_probe)
        self.assertFalse(probe["ok"])
        self.assertEqual(probe["error_code"], "invalid_json")

    def test_mulgae_doctor_v9_provider_outcomes_gate_offline_readiness(self) -> None:
        self.install_mulgae_config()
        cases = (
            ("ready", "configured", "verified", "eligible", "verified"),
            (
                "newer",
                "configured",
                "verified",
                "eligible",
                "newer_than_verified",
            ),
            ("binary_missing", "degraded", "failed", "not_evaluated", "not_observed"),
            (
                "binary_nonexecutable",
                "degraded",
                "failed",
                "not_evaluated",
                "not_observed",
            ),
            ("cli_below", "degraded", "verified", "ineligible", "below_minimum"),
            ("cli_malformed", "degraded", "verified", "ineligible", "malformed"),
            (
                "cli_failure",
                "degraded",
                "verified",
                "not_evaluated",
                "not_observed",
            ),
            (
                "cli_timeout",
                "degraded",
                "verified",
                "not_evaluated",
                "not_observed",
            ),
        )
        for case, status, binary, eligibility, compatibility in cases:
            with self.subTest(case=case):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(mulgae_doctor_case=case)
                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                ):
                    mulgae = inspect_tools.inspect_mulgae(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(mulgae["status"], status)
                zcode = mulgae["provider_inventory"][0]
                self.assertEqual(zcode["binary_available"]["status"], binary)
                self.assertEqual(zcode["cli_compatible"]["eligibility"], eligibility)
                self.assertEqual(
                    zcode["cli_compatible"]["compatibility"], compatibility
                )

    def test_mulgae_doctor_v9_rejects_invalid_identity_and_role_mapping(self) -> None:
        self.install_mulgae_config()
        for case, reason in (
            ("identity_invalid", "config_provider_identity_invalid"),
            ("role_invalid", "config_role_mapping_invalid"),
        ):
            with self.subTest(case=case):
                for executable in self.bin_directory.iterdir():
                    executable.unlink()
                self.install_fake_tools(mulgae_doctor_case=case)
                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                ):
                    mulgae = inspect_tools.inspect_mulgae(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertEqual(mulgae["status"], "degraded")
                self.assertEqual(
                    mulgae["health"]["provider_identity"],
                    {"status": "failed", "reason_codes": [reason]},
                )

    def test_mulgae_legacy_doctor_fields_are_unsupported_not_failed(self) -> None:
        self.install_fake_tools(mulgae_doctor_schema="mulgae-doctor-result.v1")
        self.install_mulgae_config()
        mulgae = json.loads(self.inspect().stdout)["tools"]["mulgae"]
        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(mulgae["health"]["doctor_contract"], "unsupported")
        self.assertEqual(
            mulgae["health"]["config_v3"],
            {
                "status": "unverifiable",
                "reason_codes": ["doctor_contract_unsupported"],
            },
        )
        self.assertNotIn("provider_static_admission", mulgae["health"])
        self.assertNotIn("live_review", mulgae["health"])

    def test_mulgae_doctor_v9_missing_required_dimensions_is_invalid(self) -> None:
        normalized = inspect_tools.normalize_mulgae_doctor(
            {
                "attempted": True,
                "ok": True,
                "exit_code": 0,
                "timed_out": False,
                "result": {
                    "schema_version": "mulgae-command-result.v26",
                    "result": {
                        "kind": "diagnosed",
                        "doctor": {"schema_version": "mulgae-doctor-result.v9"},
                    },
                },
            },
            inspect_tools.mulgae_native_contract("v0.1.28"),
        )
        self.assertEqual(normalized["doctor_capability"], "invalid")
        self.assertNotIn("doctor", normalized["result"])

    def mulgae_doctor_probe(self) -> dict:
        self.install_fake_tools(mulgae_configured_families=("zcode", "grok"))
        self.install_mulgae_config()
        raw = subprocess.run(
            ["mulgae", "doctor", "--output", "json"],
            cwd=self.repository,
            env=self.environment,
            check=True,
            capture_output=True,
            text=True,
        )
        return {
            "attempted": True,
            "ok": True,
            "exit_code": raw.returncode,
            "timed_out": False,
            "result": json.loads(raw.stdout),
        }

    def inspect_with_mulgae_doctor(self, doctor_probe: dict) -> dict:
        json_probe = inspect_tools.json_probe

        def probe(arguments, *args, **kwargs):
            if Path(arguments[0]).name == "mulgae" and arguments[1:] == [
                "doctor",
                "--output",
                "json",
            ]:
                return doctor_probe
            return json_probe(arguments, *args, **kwargs)

        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
            mock.patch.object(inspect_tools, "json_probe", side_effect=probe),
        ):
            return inspect_tools.inspect(
                str(self.repository), NORMAL_PROBE_TIMEOUT_SECONDS
            )["tools"]

    def test_mulgae_prerequisite_allowlist_covers_each_doctor_location(self) -> None:
        probe = self.mulgae_doctor_probe()
        contract = inspect_tools.mulgae_native_contract("v0.1.28")
        families = {
            "herdr_zcode": (
                "herdr_zcode_missing",
                "herdr_zcode_unsafe_identity",
                "herdr_zcode_observation_failed",
                "herdr_zcode_cli_observation_failed",
                "herdr_zcode_desktop_observation_failed",
            ),
            "herdr_core": (
                "herdr_core_missing",
                "herdr_core_unsafe_identity",
                "herdr_core_observation_failed",
            ),
        }
        locations = (
            ("provider_inventory", 0, "reason"),
            ("provider_inventory", 0, "binary_available", "reason_codes"),
            ("provider_inventory", 0, "cli_compatible", "reason_code"),
            ("provider_inventory", 0, "application_compatible", "reason_code"),
            ("readiness", "reason_codes"),
            ("diagnostics",),
        )
        for family, codes in families.items():
            for code in codes:
                for path in locations:
                    with self.subTest(code=code, path=path):
                        case = copy.deepcopy(probe)
                        doctor = case["result"]["result"]["doctor"]
                        node = doctor
                        for key in path[:-1]:
                            node = node[key]
                        if path[0] == "diagnostics":
                            node[path[-1]] = [{"code": code}]
                        elif path[-1] == "reason_codes":
                            node[path[-1]] = [code]
                            if path[0] == "readiness":
                                node["state"] = "degraded"
                        else:
                            node[path[-1]] = code
                        normalized = inspect_tools.normalize_mulgae_doctor(
                            case, contract
                        )
                        self.assertEqual(normalized["doctor_capability"], "supported")
                        gaps = inspect_tools.mulgae_prerequisite_gaps(
                            normalized["result"]["doctor"],
                            inspect_tools.mulgae_reason_codes(doctor["diagnostics"]),
                        )
                        expected = {
                            name: [code] if name == family else [] for name in families
                        }
                        self.assertEqual(gaps, expected)

    def test_mulgae_retains_composite_prerequisite_gaps_and_redacts_diagnostics(
        self,
    ) -> None:
        probe = self.mulgae_doctor_probe()
        probe.update(ok=False, exit_code=4)
        doctor = probe["result"]["result"]["doctor"]
        doctor["readiness"] = doctor["configured_readiness"] = {
            "state": "unverified",
            "exit_code": 4,
            "reason_codes": ["provider_offline_readiness_failed"],
        }
        grok = doctor["provider_inventory"][1]
        grok.update(
            state="unavailable",
            reason="provider_cli_version_below_minimum",
            binary_available={
                "status": "failed",
                "reason_codes": ["herdr_core_missing"],
            },
        )
        grok["cli_compatible"].update(
            status="failed",
            eligibility="ineligible",
            compatibility="below_minimum",
            observed_version="1.0.88",
            reason_code="provider_cli_version_below_minimum",
        )
        doctor["diagnostics"] = [
            {
                "code": code,
                "category": "readiness",
                "redacted": True,
                "message": "SECRET_MESSAGE",
                "path": "/private/SECRET_PATH",
                "details": ["SECRET_DETAILS"],
            }
            for code in (
                "herdr_zcode_observation_failed",
                "herdr_zcode_missing",
                "herdr_zcode_observation_failed",
                "herdr_zcode_future",
                ["herdr_core_observation_failed"],
            )
        ]
        doctor["provider_stdout"] = "SECRET_STDOUT"
        doctor["provider_stderr"] = "SECRET_STDERR"
        mulgae = self.inspect_with_mulgae_doctor(probe)["mulgae"]
        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
        self.assertEqual(mulgae["probes"]["doctor"]["exit_code"], 4)
        self.assertEqual(
            mulgae["health"]["prerequisite_gaps"],
            {
                "herdr_zcode": [
                    "herdr_zcode_missing",
                    "herdr_zcode_observation_failed",
                ],
                "herdr_core": ["herdr_core_missing"],
            },
        )
        self.assertEqual(
            mulgae["health"]["prerequisite_continuations"],
            {
                "herdr_zcode": {
                    "skill": "aquarium:dev-setup-global",
                    "component": "herdr-zcode",
                }
            },
        )
        self.assertNotIn("SECRET_", json.dumps(mulgae))

    def test_mulgae_single_prerequisite_family_routes_only_herdr_zcode(self) -> None:
        for code, family in (
            ("herdr_zcode_unsafe_identity", "herdr_zcode"),
            ("herdr_core_missing", "herdr_core"),
            ("herdr_zcode_future", None),
        ):
            with self.subTest(code=code):
                probe = self.mulgae_doctor_probe()
                probe["result"]["result"]["doctor"]["diagnostics"] = [{"code": code}]
                health = self.inspect_with_mulgae_doctor(probe)["mulgae"]["health"]
                self.assertEqual(
                    health["prerequisite_gaps"],
                    {
                        key: [code] if key == family else []
                        for key in ("herdr_zcode", "herdr_core")
                    },
                )
                if family == "herdr_zcode":
                    self.assertEqual(
                        health["prerequisite_continuations"],
                        {
                            "herdr_zcode": {
                                "skill": "aquarium:dev-setup-global",
                                "component": "herdr-zcode",
                            }
                        },
                    )
                else:
                    self.assertNotIn("prerequisite_continuations", health)

    def test_mulgae_doctor_bad_scalar_types_are_invalid_and_isolated(self) -> None:
        probe = self.mulgae_doctor_probe()
        contract = inspect_tools.mulgae_native_contract("v0.1.28")
        paths = (
            ("provider_inventory", 0, "state"),
            ("provider_inventory", 0, "binary_available", "status"),
            ("provider_inventory", 0, "cli_compatible", "status"),
            ("provider_inventory", 0, "cli_compatible", "eligibility"),
            ("provider_inventory", 0, "application_compatible", "status"),
            ("provider_inventory", 0, "application_compatible", "compatibility"),
            ("readiness", "state"),
            ("readiness", "exit_code"),
            ("configured_readiness", "state"),
            ("role_route_readiness", "exit_code"),
            ("config", "status"),
            ("config", "locality"),
            ("config", "provenance_state"),
            ("assignment", "state"),
            ("platform_evidence", 0, "cell"),
        )
        for path in paths:
            for value in ([], {}):
                with self.subTest(path=path, value=value):
                    case = copy.deepcopy(probe)
                    node = case["result"]["result"]["doctor"]
                    for key in path[:-1]:
                        node = node[key]
                    node[path[-1]] = value
                    normalized = inspect_tools.normalize_mulgae_doctor(case, contract)
                    self.assertEqual(normalized["doctor_capability"], "invalid")
        probe["result"]["result"]["doctor"]["provider_inventory"][0]["state"] = []
        tools = self.inspect_with_mulgae_doctor(probe)
        self.assertEqual(tools["mulgae"]["health"]["doctor_contract"], "invalid")
        self.assertNotIn("prerequisite_gaps", tools["mulgae"]["health"])
        self.assertNotIn("prerequisite_continuations", tools["mulgae"]["health"])
        self.assertEqual(tools["sanho"]["version"], "v0.2.10")
        self.assertEqual(tools["gaori"]["version"], "v0.1.20")

    def test_mulgae_doctor_readiness_pairs_and_process_exit_must_agree(self) -> None:
        probe = self.mulgae_doctor_probe()
        contract = inspect_tools.mulgae_native_contract("v0.1.28")
        for state, exit_code, process_exit, reasons, expected in (
            ("degraded", 0, 0, ["diagnostic_gap"], "supported"),
            ("unverified", 4, 4, ["diagnostic_gap"], "supported"),
            ("unsafe", 8, 8, ["diagnostic_gap"], "supported"),
            ("ready", False, 0, [], "invalid"),
            ("ready", 0.0, 0, [], "invalid"),
            ("ready", 0, 0, ["diagnostic_gap"], "invalid"),
            ("degraded", 0, 0, [], "invalid"),
            ("unverified", 8, 8, ["diagnostic_gap"], "invalid"),
            ("unsafe", 8, 0, ["diagnostic_gap"], "invalid"),
        ):
            with self.subTest(
                state=state, exit_code=exit_code, process_exit=process_exit
            ):
                case = copy.deepcopy(probe)
                case.update(ok=process_exit == 0, exit_code=process_exit)
                case["result"]["result"]["doctor"]["readiness"] = {
                    "state": state,
                    "exit_code": exit_code,
                    "reason_codes": reasons,
                }
                normalized = inspect_tools.normalize_mulgae_doctor(case, contract)
                self.assertEqual(normalized["doctor_capability"], expected)

    def test_mulgae_configured_readiness_cannot_override_conflicting_doctor_evidence(
        self,
    ) -> None:
        probe = self.mulgae_doctor_probe()
        for conflict in (
            "unavailable",
            "unknown",
            "none_configured",
            "retired",
            "invalid",
            "unsafe",
            "unsafe_readiness",
        ):
            with self.subTest(conflict=conflict):
                case = copy.deepcopy(probe)
                doctor = case["result"]["result"]["doctor"]
                if conflict in {"unavailable", "unknown"}:
                    doctor["provider_inventory"][1]["state"] = conflict
                elif conflict == "none_configured":
                    doctor["configured_provider_ids"] = []
                    for row in doctor["provider_inventory"]:
                        row.update(configured=False, state="not_configured")
                elif conflict == "retired":
                    doctor["config"]["reason_codes"] = ["config_provider_retired"]
                elif conflict in {"invalid", "unsafe"}:
                    doctor["config"]["status"] = conflict
                else:
                    case.update(ok=False, exit_code=8)
                    doctor["readiness"] = {
                        "state": "unsafe",
                        "exit_code": 8,
                        "reason_codes": ["herdr_zcode_unsafe_identity"],
                    }
                mulgae = self.inspect_with_mulgae_doctor(case)["mulgae"]
                self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
                self.assertEqual(
                    mulgae["health"]["configured_readiness"]["state"], "ready"
                )
                self.assertEqual(mulgae["status"], "degraded")
                if conflict == "unknown":
                    self.assertEqual(
                        mulgae["provider_inventory"][1]["state"], "not_observed"
                    )
                elif conflict == "unsafe_readiness":
                    self.assertEqual(
                        mulgae["health"]["prerequisite_gaps"]["herdr_zcode"],
                        ["herdr_zcode_unsafe_identity"],
                    )

    def test_mulgae_preserves_failed_local_configuration_when_doctor_reports_ready(
        self,
    ) -> None:
        probe = self.mulgae_doctor_probe()
        doctor = probe["result"]["result"]["doctor"]
        doctor["local_configuration"] = {
            "status": "failed",
            "reason_codes": ["local_configuration_invalid"],
        }

        mulgae = self.inspect_with_mulgae_doctor(probe)["mulgae"]

        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
        self.assertEqual(
            mulgae["health"]["local_configuration"], doctor["local_configuration"]
        )

    def test_mulgae_preserves_failed_checks_on_configured_eligible_provider(
        self,
    ) -> None:
        probe = self.mulgae_doctor_probe()
        for check, changes in (
            (
                "binary_available",
                {"status": "failed", "reason_codes": ["binary_missing"]},
            ),
            ("cli_compatible", {"status": "failed", "eligibility": "ineligible"}),
            (
                "application_compatible",
                {"status": "failed", "eligibility": "ineligible"},
            ),
        ):
            with self.subTest(check=check):
                case = copy.deepcopy(probe)
                row = case["result"]["result"]["doctor"]["provider_inventory"][0]
                row[check].update(changes)

                mulgae = self.inspect_with_mulgae_doctor(case)["mulgae"]

                self.assertEqual(mulgae["status"], "degraded")
                self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
                self.assertEqual(mulgae["provider_inventory"][0]["state"], "eligible")
                self.assertEqual(mulgae["provider_inventory"][0][check], row[check])

    def test_mulgae_grok_application_compatibility_is_required(self) -> None:
        probe = self.mulgae_doctor_probe()
        grok = probe["result"]["result"]["doctor"]["provider_inventory"][1]
        del grok["application_compatible"]

        mulgae = self.inspect_with_mulgae_doctor(probe)["mulgae"]

        self.assertEqual(mulgae["status"], "degraded")
        self.assertEqual(mulgae["health"]["doctor_contract"], "invalid")
        self.assertNotIn("prerequisite_gaps", mulgae["health"])

    def test_mulgae_top_level_degraded_blocks_configured_on_successful_process(
        self,
    ) -> None:
        probe = self.mulgae_doctor_probe()
        doctor = probe["result"]["result"]["doctor"]
        doctor["readiness"] = {
            "state": "degraded",
            "exit_code": 0,
            "reason_codes": ["doctor_degraded"],
        }

        mulgae = self.inspect_with_mulgae_doctor(probe)["mulgae"]
        normalized = mulgae["probes"]["doctor"]

        self.assertTrue(normalized["ok"])
        self.assertEqual(normalized["exit_code"], 0)
        self.assertEqual(mulgae["health"]["doctor_contract"], "supported")
        self.assertEqual(mulgae["health"]["configured_readiness"]["state"], "ready")
        self.assertEqual(
            normalized["result"]["doctor"]["readiness"], doctor["readiness"]
        )
        self.assertEqual(mulgae["status"], "degraded")

    def test_mulgae_rejected_schema_versions_do_not_reflect_raw_values(self) -> None:
        probe = self.mulgae_doctor_probe()
        contract = inspect_tools.mulgae_native_contract("v0.1.28")
        for schema_source, field, sentinel in (
            (
                "command",
                "output_schema",
                "mulgae-command-result.v26/SECRET_COMMAND_PATH",
            ),
            ("doctor", "result_schema", "mulgae-doctor-result.v9/SECRET_DOCTOR_PATH"),
        ):
            with self.subTest(schema_source=schema_source):
                case = copy.deepcopy(probe)
                envelope = case["result"]
                target = (
                    envelope
                    if schema_source == "command"
                    else envelope["result"]["doctor"]
                )
                target["schema_version"] = sentinel
                normalized = inspect_tools.normalize_mulgae_doctor(case, contract)
                self.assertNotIn(field, normalized)
                self.assertNotIn(sentinel, json.dumps(normalized))
                if schema_source == "command":
                    self.assertEqual(
                        normalized["error_code"], "unsupported_output_schema"
                    )
                else:
                    self.assertEqual(normalized["doctor_capability"], "unsupported")

    def test_default_inspection_does_not_call_podway_inspector(self) -> None:
        with mock.patch("inspect_tools.inspect_podway") as podway_inspector:
            payload = inspect_tools.inspect(
                str(self.repository), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        podway_inspector.assert_not_called()
        self.assertNotIn("podway", payload["tools"])

    def test_default_inspection_never_calls_global_skill_inspector(self) -> None:
        skill_root = self.home / ".agents/skills"
        for name in (
            "use-sanho",
            "use-dolgorae",
            "use-mulgae",
            "use-herdr-zcode",
            "use-gaori",
            "use-sorage",
            "use-podway",
            "use-haepari",
        ):
            directory = skill_root / name
            directory.mkdir(parents=True)
            directory.joinpath("SKILL.md").write_text(
                "invalid global content\n", encoding="utf-8"
            )

        with (
            mock.patch.dict(os.environ, self.environment, clear=True),
            mock.patch.object(
                inspect_tools,
                "inspect_agent_skill",
                side_effect=AssertionError("global skill content was inspected"),
            ) as skill_inspector,
        ):
            payload = inspect_tools.inspect(
                str(self.repository),
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_podway=True,
                include_haepari=True,
            )

        skill_inspector.assert_not_called()
        self.assertEqual(
            payload["trusted_global_skills"]["use-herdr-zcode"],
            {
                "canonical_path": str(skill_root / "use-herdr-zcode"),
                "present": True,
                "verification_scope": "presence_only",
            },
        )
        self.assertEqual(
            payload["trusted_global_skills"]["use-dolgorae"],
            {
                "canonical_path": str(skill_root / "use-dolgorae"),
                "present": True,
                "verification_scope": "presence_only",
            },
        )
        for tool, skill in (
            ("sanho", "use-sanho"),
            ("mulgae", "use-mulgae"),
            ("gaori", "use-gaori"),
            ("sorage", "use-sorage"),
            ("podway", "use-podway"),
            ("haepari", "use-haepari"),
        ):
            self.assertEqual(
                payload["tools"][tool]["agent_skill"],
                payload["trusted_global_skills"][skill],
            )

    def test_default_inspection_does_not_call_ouroboros_inspector(self) -> None:
        with mock.patch("inspect_tools.inspect_ouroboros") as ouroboros_inspector:
            payload = inspect_tools.inspect(
                str(self.repository), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        ouroboros_inspector.assert_not_called()
        self.assertNotIn("ouroboros", payload["tools"])

    def test_default_inspection_does_not_call_haepari_inspector(self) -> None:
        with mock.patch("inspect_tools.inspect_haepari") as haepari_inspector:
            payload = inspect_tools.inspect(
                str(self.repository), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        haepari_inspector.assert_not_called()
        self.assertNotIn("haepari", payload["tools"])

    def test_haepari_resource_requires_include_haepari(self) -> None:
        completed = self.run_script(
            "--repository",
            str(self.repository),
            "--haepari-resource",
            "sample-vm",
        )
        self.assertEqual(completed.returncode, 2)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["error"]["code"], "invalid_arguments")

    def install_fake_haepari(self, responses: dict[str, object]) -> None:
        executable = self.bin_directory / "haepari"
        executable.write_text(
            "#!/usr/bin/env python3\n"
            "import hashlib, json, os, sys\n"
            'key = " ".join(sys.argv[1:])\n'
            'responses = json.loads(os.environ.get("FAKE_HAEPARI_RESPONSES", "{}"))\n'
            "response = responses.get(key)\n"
            "if response is None:\n"
            "    sys.stderr.write('unsupported command\\n')\n"
            "    sys.exit(2)\n"
            "if '__stdout__' in response:\n"
            "    sys.stdout.write(response['__stdout__'])\n"
            "    sys.exit(response.get('__exit__', 0))\n"
            "payload = {k: v for k, v in response.items()"
            " if k not in ('__exit__', '__stderr__', '__stdout__')}\n"
            "if '__stderr__' in response:\n"
            "    sys.stderr.write(response['__stderr__'])\n"
            'self_digest = "sha256:" + hashlib.sha256('
            'open(sys.argv[0], "rb").read()).hexdigest()\n'
            'print(json.dumps(payload).replace("__SELF_DIGEST__", self_digest))\n'
            "exit_code = response.get('__exit__', 0)\n"
            "if exit_code:\n"
            "    sys.exit(exit_code)\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)
        self.environment["FAKE_HAEPARI_RESPONSES"] = json.dumps(responses)

    def haepari_version_response(self) -> dict[str, object]:
        return {
            "schema": "haepari.envelope/v1",
            "operation": "version",
            "ok": True,
            "data": {
                "version": "0.1.0",
                "go_version": "go1.27.1",
                "platform": "darwin/arm64",
                "source_revision": "fc3b975f" + "0" * 32,
                "source_modified": False,
                "executable_sha256": "__SELF_DIGEST__",
            },
        }

    def haepari_capabilities_response(self) -> dict[str, object]:
        return {
            "schema": "haepari.envelope/v1",
            "operation": "capabilities",
            "ok": True,
            "data": {
                "compiled_backends": ["local"],
                "qualified_backends": [],
                "protocol_versions": ["managed-execution/v1"],
                "capabilities": [
                    "managed-execution/v1",
                    "durable-observation/v1",
                    "advisory-lock/v1",
                    "managed-recovery/v1",
                    "artifact-delivery/v1",
                    "evidence-retention/v1",
                ],
            },
        }

    def haepari_projection_response(
        self,
        installation_id: str | None = "local-0011223344556677",
        operation: str = "operator.projection",
    ) -> dict[str, object]:
        data: dict[str, object] = {
            "schema": "haepari.operator-diagnostic/v1",
            "view": "diagnostic",
            "section": "queue",
            "observed_at": "2026-10-23T00:00:00Z",
            "any_unknown_occupancy": False,
            "current_config": {
                "status": "present",
                "revision": 1,
                "document_digest": "b" * 64,
                "values_digest": "c" * 64,
                "global_limit": 2,
                "host_macos_guest_limit": 1,
            },
            "page": {"limit": 1, "more": False},
            "resources": [],
        }
        if installation_id is not None:
            data["installation_id"] = installation_id
        return {
            "schema": "haepari.envelope/v1",
            "operation": operation,
            "ok": True,
            "data": data,
        }

    def haepari_resources_response(
        self,
        *,
        operation: str = "resources.list",
        more: object = False,
        include_more_key: bool = True,
        include_target: bool = True,
    ) -> dict[str, object]:
        resources: list[dict[str, object]] = []
        if include_target:
            resources.append(
                {
                    "resource_id": "sample-vm",
                    "kind": "utm-macos",
                    "configuration_digest": "a" * 64,
                    "config_revision": 1,
                    "availability_revision": 1,
                    "availability": "available",
                    "reason": "",
                    "capacity": 1,
                    "occupancy": 0,
                    "lease_generation": 0,
                    "idle_since": "2026-10-23T00:00:00Z",
                }
            )
        data: dict[str, object] = {"resources": resources}
        if include_more_key:
            data["more"] = more
        if more is True:
            data["next_cursor"] = "sample-cursor"
        return {
            "schema": "haepari.envelope/v1",
            "operation": operation,
            "ok": True,
            "data": data,
        }

    def haepari_doctor_response(
        self,
        *,
        ready: bool,
        gaps: list[dict[str, str]] | None = None,
        installation_id: str | None = "local-0011223344556677",
        resource_id: str = "sample-vm",
        projected_resource_id: str | None = "sample-vm",
        operation: str = "doctor",
        exit_code: int = 0,
    ) -> dict[str, object]:
        data: dict[str, object] = {
            "schema": "haepari.doctor/v1",
            "resource_id": resource_id,
            "resource": {
                "resource_id": projected_resource_id,
                "kind": "utm-macos",
                "configuration_digest": "a" * 64,
                "config_revision": 2,
                "availability_revision": 1,
                "availability": "available",
                "reason": "",
                "capacity": 1,
                "occupancy": 0,
                "lease_generation": 0,
            },
            "observed_at": "2026-10-23T00:00:00Z",
            "ready": ready,
            "gaps": gaps or [],
        }
        if installation_id is not None:
            data["installation_id"] = installation_id
        response: dict[str, object] = {
            "schema": "haepari.envelope/v1",
            "operation": operation,
            "ok": True,
            "data": data,
        }
        if exit_code:
            response["__exit__"] = exit_code
        return response

    def run_haepari_inspection(
        self,
        responses: dict[str, object],
        *,
        controller_home: str = "",
        haepari_resource: str | None = None,
        symlinked: bool = False,
        with_executable: bool = True,
    ) -> dict[str, object]:
        if with_executable or symlinked:
            self.install_fake_haepari(responses)
        else:
            self.environment["FAKE_HAEPARI_RESPONSES"] = json.dumps(responses)
        if symlinked:
            target = self.bin_directory / "haepari.real"
            target.write_text(
                (self.bin_directory / "haepari").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            target.chmod(0o755)
            (self.bin_directory / "haepari").unlink()
            (self.bin_directory / "haepari").symlink_to(target)
        environment = dict(self.environment)
        environment["HAEPARI_HOME"] = controller_home
        with (
            mock.patch.dict(os.environ, environment, clear=True),
            mock.patch.object(inspect_tools, "is_arm64_macho", return_value=True),
        ):
            payload = inspect_tools.inspect(
                str(self.repository),
                NORMAL_PROBE_TIMEOUT_SECONDS,
                include_haepari=True,
                haepari_resource=haepari_resource,
            )
        return payload["tools"]["haepari"]

    def test_haepari_missing_cli_with_a_resource_reports_missing(self) -> None:
        for controller_home, controller_status in (
            (str(self.base / "haepari-home"), "executable_missing"),
            ("", "home_unselected"),
        ):
            with self.subTest(controller_status=controller_status):
                tool = self.run_haepari_inspection(
                    self.haepari_base_responses(),
                    controller_home=controller_home,
                    haepari_resource="sample-vm",
                    with_executable=False,
                )
                self.assertEqual(tool["status"], "missing")
                self.assertEqual(tool["controller"]["status"], controller_status)
                self.assertEqual(
                    tool["resources"]["status"],
                    "executable_missing"
                    if controller_status == "executable_missing"
                    else "controller_home_unselected",
                )
                resource = tool["resource"]
                self.assertEqual(resource["status"], "executable_missing")
                self.assertEqual(resource["probe"]["reason"], "executable_missing")
                self.assertEqual(
                    tool["probes"]["version"]["reason"], "executable_missing"
                )

    def haepari_base_responses(self) -> dict[str, object]:
        return {
            "version --json": self.haepari_version_response(),
            "capabilities --json": self.haepari_capabilities_response(),
        }

    def test_include_haepari_reports_separate_readiness_dimensions(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=True
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["status"], "installed")
        self.assertEqual(tool["version"], "0.1.0")
        self.assertTrue(tool["version_supported"])
        self.assertTrue(tool["capabilities_compatible"])
        self.assertEqual(
            tool["backend_capabilities"],
            {
                "capabilities": [
                    "managed-execution/v1",
                    "durable-observation/v1",
                    "advisory-lock/v1",
                    "managed-recovery/v1",
                    "artifact-delivery/v1",
                    "evidence-retention/v1",
                ],
                "compiled_backends": ["local"],
                "qualified_backends": [],
                "protocol_versions": ["managed-execution/v1"],
            },
        )
        self.assertEqual(tool["controller"]["status"], "reachable")
        self.assertEqual(
            tool["controller"]["installation_id"], "local-0011223344556677"
        )
        self.assertEqual(tool["resources"]["status"], "inventoried")
        self.assertFalse(tool["resources"]["more"])
        self.assertEqual(
            tool["resources"]["resources"],
            [
                {
                    "resource_id": "sample-vm",
                    "kind": "utm-macos",
                    "config_revision": 1,
                }
            ],
        )
        resource = tool["resource"]
        self.assertEqual(resource["status"], "ready")
        self.assertTrue(resource["ready"])
        self.assertEqual(resource["gaps"], [])
        self.assertEqual(resource["config_revision"], 2)
        self.assertEqual(resource["installation_id"], "local-0011223344556677")
        self.assertEqual(resource["probe"]["exit_code"], 0)

    def test_haepari_doctor_projection_identity_mismatch_is_reported(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=True, installation_id="local-fedcba9876543210"
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["resource"]["status"], "installation_id_mismatch")

    def test_haepari_missing_installation_identity_is_unobserved(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=True, installation_id=None
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["resource"]["status"], "installation_id_unobserved")
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response(installation_id=None)
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=True
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["controller"]["status"], "installation_id_unobserved")
        self.assertEqual(tool["resource"]["status"], "installation_id_unobserved")

    def test_haepari_doctor_for_another_resource_is_an_identity_mismatch(
        self,
    ) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=True,
                    resource_id="other-vm",
                    projected_resource_id="sample-vm",
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["resource"]["status"], "resource_identity_mismatch")
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=True,
                    resource_id="sample-vm",
                    projected_resource_id="other-vm",
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["resource"]["status"], "resource_identity_mismatch")

    def test_haepari_not_ready_doctor_reports_gap_codes(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=False,
                    gaps=[
                        {
                            "code": "vm_not_started",
                            "message": "selected VM is not running",
                        }
                    ],
                    exit_code=2,
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        resource = tool["resource"]
        self.assertEqual(resource["status"], "not_ready")
        self.assertFalse(resource["ready"])
        self.assertEqual(resource["gaps"], ["vm_not_started"])
        self.assertEqual(resource["config_revision"], 2)
        self.assertEqual(resource["probe"]["exit_code"], 2)
        self.assertEqual(resource["probe"]["ok"], False)

    def test_haepari_partial_inventory_does_not_claim_absence(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(
                    more=True, include_target=False
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["resources"]["status"], "partial")
        self.assertTrue(tool["resources"]["more"])
        self.assertEqual(tool["resources"]["resources"], [])
        self.assertEqual(
            tool["resource"]["status"], "resource_unknown_partial_inventory"
        )

    def test_haepari_unknown_resource_is_reported(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="other-vm",
        )
        self.assertEqual(tool["resource"]["status"], "resource_unknown")
        self.assertEqual(tool["resource"]["probe"]["reason"], "resource_unknown")

    def test_haepari_unavailable_inventory_is_not_a_registration_absence(
        self,
    ) -> None:
        cases: dict[str, object] = {
            "transport": {"__exit__": 6},
            "wrong-operation": self.haepari_resources_response(operation="resources"),
            "missing-more": self.haepari_resources_response(include_more_key=False),
            "invalid-json": {"__stdout__": "not json"},
        }
        for name, resources_response in cases.items():
            with self.subTest(name=name):
                tool = self.run_haepari_inspection(
                    {
                        **self.haepari_base_responses(),
                        "doctor --projection --section queue --limit 1 --json": (
                            self.haepari_projection_response()
                        ),
                        "resources list --json": resources_response,
                        "doctor --resource sample-vm --json": (
                            self.haepari_doctor_response(ready=True)
                        ),
                    },
                    controller_home=str(self.base / "haepari-home"),
                    haepari_resource="sample-vm",
                )
                self.assertEqual(tool["resources"]["status"], "inventory_unavailable")
                resource = tool["resource"]
                self.assertEqual(resource["status"], "inventory_unavailable")
                self.assertEqual(resource["probe"]["reason"], "inventory_unavailable")
                self.assertIsNone(resource["ready"])

    def test_haepari_resource_without_a_controller_reports_unavailable_inventory(
        self,
    ) -> None:
        for controller_home, resources_status in (
            ("", "controller_home_unselected"),
            (str(self.base / "haepari-home"), "controller_unreachable"),
        ):
            with self.subTest(resources_status=resources_status):
                responses = dict(self.haepari_base_responses())
                if resources_status == "controller_unreachable":
                    responses[
                        "doctor --projection --section queue --limit 1 --json"
                    ] = {"__exit__": 6}
                tool = self.run_haepari_inspection(
                    responses,
                    controller_home=controller_home,
                    haepari_resource="sample-vm",
                )
                self.assertEqual(tool["resources"]["status"], resources_status)
                self.assertEqual(tool["resource"]["status"], "inventory_unavailable")
                self.assertEqual(tool["resource"]["probe"]["reason"], resources_status)

    def test_haepari_doctor_envelope_failure_is_unavailable(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": {"__exit__": 6},
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["resource"]["status"], "doctor_unavailable")

    def test_haepari_probes_reject_foreign_operations(self) -> None:
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response(operation="doctor.projection")
                ),
            },
            controller_home=str(self.base / "haepari-home"),
        )
        self.assertEqual(tool["controller"]["status"], "controller_unreachable")
        tool = self.run_haepari_inspection(
            {
                **self.haepari_base_responses(),
                "doctor --projection --section queue --limit 1 --json": (
                    self.haepari_projection_response()
                ),
                "resources list --json": self.haepari_resources_response(),
                "doctor --resource sample-vm --json": self.haepari_doctor_response(
                    ready=True, operation="doctor.report"
                ),
            },
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
        )
        self.assertEqual(tool["resource"]["status"], "doctor_unavailable")

    def test_haepari_rejected_executable_skips_dependent_probes(self) -> None:
        tool = self.run_haepari_inspection(
            self.haepari_base_responses(),
            controller_home=str(self.base / "haepari-home"),
            haepari_resource="sample-vm",
            symlinked=True,
        )
        self.assertEqual(tool["status"], "degraded")
        self.assertEqual(tool["probes"]["version"]["reason"], "executable_unsafe")
        self.assertEqual(tool["controller"]["status"], "executable_unsafe")
        self.assertEqual(tool["controller"]["probe"]["reason"], "executable_unsafe")
        self.assertEqual(tool["resources"]["status"], "executable_unsafe")
        self.assertEqual(tool["resource"]["status"], "executable_unsafe")
        self.assertEqual(tool["resource"]["probe"]["reason"], "executable_unsafe")

    def test_haepari_controller_gap_keeps_other_dimensions_visible(self) -> None:
        tool = self.run_haepari_inspection(
            self.haepari_base_responses(),
            controller_home="",
        )
        self.assertEqual(tool["status"], "installed")
        self.assertEqual(tool["controller"]["status"], "home_unselected")
        self.assertEqual(tool["resources"]["status"], "controller_home_unselected")
        self.assertNotIn("resource", tool)

    def test_ouroboros_supports_stable_versions_at_or_above_minimum(self) -> None:
        expected = {
            "0.51.0": False,
            "0.51.1": True,
            "v0.51.9": True,
            "0.50.9": False,
            "0.52.0": True,
            "0.53.0": True,
            "0.54.4": True,
            "1.0.0": True,
            "0.53.0rc1": False,
        }
        for version, supported in expected.items():
            with self.subTest(version=version):
                self.assertEqual(
                    inspect_tools.supported_ouroboros_version(version), supported
                )

    def test_ouroboros_version_parser_removes_terminal_formatting(self) -> None:
        output = "\x1b[1mOuroboros\x1b[0m version \x1b[1m0.51\x1b[0m.\x1b[1m1\x1b[0m\n"
        self.assertEqual(inspect_tools.ouroboros_version_from_output(output), "0.51.1")

    def test_ouroboros_version_parser_accepts_newer_major(self) -> None:
        output = "runtime 9.9.9\nOuroboros version 1.0.0\n"
        version = inspect_tools.ouroboros_version_from_output(output)
        self.assertEqual(version, "1.0.0")
        self.assertTrue(inspect_tools.supported_ouroboros_version(version))

    def test_installed_ouroboros_reports_configured_components(self) -> None:
        self.install_fake_tools(
            ouroboros_version="0.51.1", ouroboros_mcp_mode="configured"
        )
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertEqual(ouroboros["version"], "0.51.1")
        self.assertTrue(ouroboros["version_supported"])
        self.assertEqual(ouroboros["codex_integration"]["status"], "configured")
        self.assertEqual(ouroboros["mcp_runtime"]["status"], "configured")
        self.assertEqual(ouroboros["mcp_registration"]["status"], "configured")
        self.assertEqual(ouroboros["status"], "configured")
        self.assertNotIn("name", ouroboros)

    def test_ouroboros_accepts_canonical_isolated_launchers(self) -> None:
        for mode in (
            "isolated",
            "isolated-pinned",
            "isolated-suffix",
            "isolated-legacy-selector",
        ):
            with self.subTest(mode=mode):
                self.install_fake_tools(
                    ouroboros_version="0.51.15",
                    ouroboros_mcp_doctor_ok=False,
                    ouroboros_mcp_mode=mode,
                )
                completed = self.inspect_ouroboros_probe()
                self.assertEqual(completed.returncode, 0, completed.stderr)
                ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
                self.assertEqual(ouroboros["mcp_registration"]["status"], "configured")
                self.assertEqual(ouroboros["mcp_runtime"]["status"], "configured")
                self.assertEqual(
                    ouroboros["mcp_runtime"]["probe"]["reason"],
                    "isolated_launcher_configured",
                )
                self.assertEqual(ouroboros["status"], "configured")

    def test_ouroboros_accepts_newer_matching_isolated_pin(self) -> None:
        self.install_fake_tools(
            ouroboros_version="0.54.4", ouroboros_mcp_mode="isolated-pinned"
        )
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertTrue(ouroboros["version_supported"])
        self.assertEqual(ouroboros["runtime_package"]["status"], "pinned")
        self.assertEqual(ouroboros["status"], "configured")

    def test_ouroboros_accepts_isolated_launcher_without_base_cli(self) -> None:
        self.install_fake_tools(ouroboros_mcp_mode="isolated")
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertFalse(ouroboros["installed"])
        self.assertEqual(ouroboros["status"], "missing")
        self.assertEqual(ouroboros["mcp_registration"]["status"], "configured")
        self.assertEqual(ouroboros["mcp_runtime"]["status"], "configured")
        self.assertEqual(
            ouroboros["mcp_runtime"]["probe"]["reason"],
            "isolated_launcher_configured",
        )

    def test_ouroboros_rejects_noncanonical_isolated_launchers(self) -> None:
        modes = (
            "isolated-missing-flag",
            "isolated-wrong-command",
            "isolated-imposter-command",
            "isolated-wrong-python",
            "isolated-wrong-package",
            "isolated-unsupported-pin",
            "isolated-old-pin",
            "isolated-extra-arg",
            "isolated-missing-env",
            "isolated-conflicting-env",
            "isolated-nested-env",
            "isolated-extra-env",
            "isolated-non-stdio",
        )
        for mode in modes:
            with self.subTest(mode=mode):
                self.install_fake_tools(
                    ouroboros_version="0.51.15", ouroboros_mcp_mode=mode
                )
                completed = self.inspect_ouroboros_probe()
                self.assertEqual(completed.returncode, 0, completed.stderr)
                ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
                self.assertEqual(ouroboros["mcp_registration"]["status"], "degraded")
                self.assertEqual(
                    ouroboros["mcp_registration"]["probe"]["reason"],
                    "registration_mismatch",
                )
                self.assertEqual(ouroboros["status"], "degraded")

    def test_ouroboros_skips_base_runtime_probe_for_launcher_mismatch(self) -> None:
        self.install_fake_tools(
            ouroboros_version="0.51.15",
            ouroboros_mcp_doctor_malformed=True,
            ouroboros_mcp_mode="isolated-wrong-package",
        )
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertEqual(ouroboros["mcp_registration"]["status"], "degraded")
        self.assertEqual(ouroboros["mcp_runtime"]["status"], "unverifiable")
        self.assertFalse(ouroboros["mcp_runtime"]["probe"]["attempted"])
        self.assertEqual(
            ouroboros["mcp_runtime"]["probe"]["reason"],
            "registration_not_supported_launcher",
        )

    def test_installed_ouroboros_keeps_component_failures_independent(self) -> None:
        cases = (
            ("codex", False, True, "degraded", "configured"),
            ("mcp", True, False, "configured", "degraded"),
        )
        for name, codex_ok, mcp_ok, codex_status, mcp_status in cases:
            with self.subTest(component=name):
                self.install_fake_tools(
                    ouroboros_version="0.51.1",
                    ouroboros_codex_doctor_ok=codex_ok,
                    ouroboros_mcp_doctor_ok=mcp_ok,
                    ouroboros_mcp_mode="configured",
                )
                completed = self.inspect_ouroboros_probe()
                self.assertEqual(completed.returncode, 0, completed.stderr)
                ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
                self.assertEqual(ouroboros["codex_integration"]["status"], codex_status)
                self.assertEqual(ouroboros["mcp_runtime"]["status"], mcp_status)
                self.assertEqual(ouroboros["mcp_registration"]["status"], "configured")
                self.assertEqual(ouroboros["status"], "degraded")

    def test_ouroboros_version_failures_and_unsupported_versions_degrade(self) -> None:
        for version, version_ok in (("0.51.0", True), ("0.51.1", False)):
            with self.subTest(version=version, version_ok=version_ok):
                self.install_fake_tools(
                    ouroboros_version=version,
                    ouroboros_version_ok=version_ok,
                    ouroboros_mcp_mode="configured",
                )
                completed = self.inspect_ouroboros_probe()
                self.assertEqual(completed.returncode, 0, completed.stderr)
                ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
                self.assertFalse(ouroboros["version_supported"])
                self.assertEqual(ouroboros["probes"]["version"]["ok"], version_ok)
                self.assertEqual(ouroboros["status"], "degraded")

    def test_ouroboros_malformed_mcp_doctor_json_degrades_runtime(self) -> None:
        self.install_fake_tools(
            ouroboros_version="0.51.1",
            ouroboros_mcp_doctor_malformed=True,
            ouroboros_mcp_mode="configured",
        )
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertEqual(ouroboros["mcp_runtime"]["status"], "degraded")
        self.assertEqual(
            ouroboros["mcp_runtime"]["probe"]["error_code"], "invalid_json"
        )
        self.assertEqual(ouroboros["status"], "degraded")

    def test_ouroboros_registration_requires_explicit_enabled_true(self) -> None:
        expected_reasons = {
            "disabled": "registration_disabled",
            "enabled-absent": "registration_enabled_missing",
            "enabled-invalid": "registration_enabled_invalid",
            "malformed": "registration_invalid_json",
        }
        for mode, reason in expected_reasons.items():
            with self.subTest(mode=mode):
                self.install_fake_tools(
                    ouroboros_version="0.51.1", ouroboros_mcp_mode=mode
                )
                completed = self.inspect_ouroboros_probe()
                self.assertEqual(completed.returncode, 0, completed.stderr)
                ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
                self.assertEqual(ouroboros["mcp_registration"]["status"], "degraded")
                self.assertEqual(
                    ouroboros["mcp_registration"]["probe"]["reason"], reason
                )
                self.assertEqual(ouroboros["status"], "degraded")

    def test_ouroboros_registration_requires_exact_stdio_command(self) -> None:
        for mode in ("wrong-name", "non-stdio", "wrong-command", "wrong-args"):
            with self.subTest(mode=mode):
                self.install_fake_tools(
                    ouroboros_version="0.51.1", ouroboros_mcp_mode=mode
                )
                completed = self.inspect_ouroboros_probe()
                registration = json.loads(completed.stdout)["tools"]["ouroboros"][
                    "mcp_registration"
                ]
                self.assertEqual(registration["status"], "degraded")
                self.assertEqual(
                    registration["probe"]["reason"], "registration_mismatch"
                )

    def test_ouroboros_registration_missing_is_distinct_from_probe_failure(
        self,
    ) -> None:
        for mode, status, reason in (
            ("missing", "missing", "registration_not_found"),
            ("probe-failure", "degraded", "registration_probe_failed"),
            ("timeout", "degraded", "registration_probe_timed_out"),
        ):
            with self.subTest(mode=mode):
                self.install_fake_tools(
                    ouroboros_version="0.51.1", ouroboros_mcp_mode=mode
                )
                completed = self.inspect_ouroboros_probe(
                    timeout_seconds=(
                        0.05 if mode == "timeout" else NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertNotIn("secret registration failure", completed.stdout)
                ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
                registration = ouroboros["mcp_registration"]
                self.assertEqual(registration["status"], status)
                self.assertEqual(registration["probe"]["reason"], reason)
                self.assertEqual(ouroboros["mcp_runtime"]["status"], "unverifiable")
                self.assertEqual(ouroboros["mcp_runtime"]["probe"]["reason"], reason)

    def test_missing_ouroboros_still_inspects_codex_registration(self) -> None:
        self.install_fake_tools(ouroboros_mcp_mode="configured")
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertFalse(ouroboros["installed"])
        self.assertEqual(ouroboros["status"], "missing")
        self.assertEqual(ouroboros["mcp_registration"]["status"], "degraded")
        self.assertEqual(ouroboros["mcp_runtime"]["status"], "unverifiable")
        self.assertEqual(
            ouroboros["mcp_runtime"]["probe"]["reason"],
            "registration_not_supported_launcher",
        )
        self.assertEqual(ouroboros["probes"]["version"]["reason"], "executable_missing")

    def test_missing_ouroboros_keeps_invalid_isolated_runtime_unverifiable(
        self,
    ) -> None:
        for mode in (
            "isolated-unsupported-pin",
            "isolated-nested-env",
            "isolated-extra-arg",
        ):
            with self.subTest(mode=mode):
                self.install_fake_tools(ouroboros_mcp_mode=mode)
                completed = self.inspect_ouroboros_probe()
                self.assertEqual(completed.returncode, 0, completed.stderr)
                ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
                self.assertFalse(ouroboros["installed"])
                self.assertEqual(ouroboros["mcp_registration"]["status"], "degraded")
                self.assertEqual(ouroboros["mcp_runtime"]["status"], "unverifiable")
                self.assertEqual(
                    ouroboros["mcp_runtime"]["probe"]["reason"],
                    "registration_not_supported_launcher",
                )

    def test_installed_ouroboros_reports_registration_unverifiable_without_codex(
        self,
    ) -> None:
        self.install_fake_tools(ouroboros_version="0.51.1")
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertEqual(ouroboros["mcp_registration"]["status"], "unverifiable")
        self.assertEqual(
            ouroboros["mcp_registration"]["probe"]["reason"],
            "codex_executable_missing",
        )
        self.assertEqual(ouroboros["mcp_runtime"]["status"], "unverifiable")
        self.assertEqual(
            ouroboros["mcp_runtime"]["probe"]["reason"],
            "codex_executable_missing",
        )
        self.assertEqual(ouroboros["status"], "degraded")

    def test_explicit_ouroboros_inspection_reports_independent_components(self) -> None:
        completed = self.inspect_ouroboros_probe()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        ouroboros = json.loads(completed.stdout)["tools"]["ouroboros"]
        self.assertEqual(ouroboros["supported_range"], ">=0.51.1")
        self.assertEqual(ouroboros["status"], "missing")
        self.assertEqual(ouroboros["codex_integration"]["status"], "missing")
        self.assertEqual(ouroboros["mcp_runtime"]["status"], "missing")
        self.assertEqual(ouroboros["mcp_registration"]["status"], "unverifiable")
        self.assertEqual(ouroboros["probes"]["version"]["reason"], "executable_missing")

    def test_supported_platform_readiness_is_verified_on_any_host(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        self.assertEqual(
            podway["platform"],
            {"system": "Darwin", "machine": "arm64", "supported": True},
        )
        self.assertTrue(podway["version_supported"])
        self.assertIsNotNone(podway["identity"])
        self.assertEqual(podway["readiness_status"], "ready")
        self.assertEqual(podway["status"], "configured")

    def test_untracked_managed_procedures_have_degraded_readiness(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures(tracked=False)
        with (
            mock.patch.dict(os.environ, self.environment),
            mock.patch("inspect_tools.platform.system", return_value="Darwin"),
            mock.patch("inspect_tools.platform.machine", return_value="arm64"),
        ):
            podway = inspect_tools.inspect_podway(
                self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
            )
        for entry in podway["managed_procedures"]:
            self.assertTrue(entry["present"])
            self.assertTrue(entry["matches_source"])
            self.assertFalse(entry["tracked"])
        self.assertEqual(podway["readiness_status"], "degraded")
        self.assertEqual(podway["status"], "degraded")

    def test_untracked_podway_configuration_has_degraded_readiness(self) -> None:
        self.install_fake_tools()
        self.install_managed_podway_procedures()
        for relative_path in (".podway/config.yaml", ".podway/.gitignore"):
            with self.subTest(path=relative_path):
                self.git("rm", "--cached", relative_path)
                with (
                    mock.patch.dict(os.environ, self.environment),
                    mock.patch("inspect_tools.platform.system", return_value="Darwin"),
                    mock.patch("inspect_tools.platform.machine", return_value="arm64"),
                ):
                    podway = inspect_tools.inspect_podway(
                        self.repository.resolve(), NORMAL_PROBE_TIMEOUT_SECONDS
                    )
                self.assertTrue(self.repository.joinpath(relative_path).is_file())
                self.assertTrue(podway["probes"]["doctor"]["ok"])
                self.assertTrue(
                    all(entry["tracked"] for entry in podway["managed_procedures"])
                )
                self.assertEqual(podway["readiness_status"], "degraded")
                self.assertEqual(podway["status"], "degraded")
                for entry in podway["managed_procedures"]:
                    self.assertTrue(
                        all(
                            status == "unverified"
                            for status in entry["review_route_readiness"].values()
                        )
                    )
                self.git("add", relative_path)


if __name__ == "__main__":
    unittest.main()
