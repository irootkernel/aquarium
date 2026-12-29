#!/usr/bin/env python3
"""Inspect local Aquarium development-tool state without mutating it."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError as error:
    if error.name != "yaml":
        raise
    yaml = None  # type: ignore[assignment]

SCHEMA_VERSION = "aquarium-dev-setup-inspection.v29"
SUPPORTED_HOSTS = ("agy", "claude", "codex", "zcode")
CANONICAL_TRUSTED_SKILLS = (
    "use-sanho",
    "use-dolgorae",
    "use-mulgae",
    "use-herdr-zcode",
    "use-gaori",
    "use-gaori-status",
    "use-sorage",
    "start-exchange",
    "join-exchange",
    "supervise-channel",
    "report-channel",
    "use-podway",
    "create-podway-procedure",
    "use-haepari",
    "use-haeryong",
    "lore-commits",
    "lore-query",
    "deslop",
    "humanizer",
    "humanize-korean",
    "stack-diagram",
)
OPTIONAL_CANONICAL_SKILLS = frozenset(
    {
        "use-dolgorae",
        "use-haepari",
        "use-herdr-zcode",
        "use-haeryong",
        "stack-diagram",
    }
)
AGY_GAORI_MCP_TIMEOUT_SEC = 1800
ZCODE_MULGAE_MCP_TIMEOUT_MS = 7_501_000
ZCODE_GAORI_MCP_TIMEOUT_MS = 1_800_000
ZCODE_MCP_ALLOWED_KEYS = frozenset(
    {
        "type",
        "command",
        "args",
        "cwd",
        "env",
        "environment",
        "enabled",
        "enable",
        "timeoutMs",
        "alwaysLoad",
        "isolation",
        "protocolVersion",
    }
)
ZCODE_MCP_STRIPPED_OR_INVALID_KEYS = frozenset(
    {
        "timeout",
        "startup_timeout_sec",
        "timeoutSeconds",
        "lazyLoad",
        "eager",
        "disabled",
    }
)
DOLGORAE_INVOCATION_ID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
)
MULGAE_MINIMUM_VERSION = (0, 1, 29)
MULGAE_NATIVE_CONTRACT: dict[str, Any] = {
    "minimum_command_schema": 27,
    "minimum_doctor_schema": 9,
    "provider_compatibility_fields": (
        "cli_compatible",
        "application_compatible",
    ),
}
MULGAE_PREREQUISITE_CODES = {
    "herdr_zcode": {
        "herdr_zcode_missing",
        "herdr_zcode_unsafe_identity",
        "herdr_zcode_observation_failed",
        "herdr_zcode_cli_observation_failed",
        "herdr_zcode_desktop_observation_failed",
    },
    "herdr_core": {
        "herdr_core_missing",
        "herdr_core_unsafe_identity",
        "herdr_core_observation_failed",
    },
}
MULGAE_MCP_TOOL_TIMEOUT_SEC = 7501
MAX_COMMAND_TIMEOUT_SECONDS = 86_400.0
PODWAY_MINIMUM_VERSION = (0, 2, 20)
HERDR_ZCODE_MINIMUM_VERSION = (0, 2, 1)
CONFLICT_STATUSES = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}
CANONICAL_NUMERIC_COMPONENT = r"(?:0|[1-9][0-9]*)"
CANONICAL_SEMVER = re.compile(
    rf"v?{CANONICAL_NUMERIC_COMPONENT}\."
    rf"{CANONICAL_NUMERIC_COMPONENT}\."
    rf"{CANONICAL_NUMERIC_COMPONENT}(?:[-+][0-9A-Za-z.-]+)?"
)
HERDR_ZCODE_NUMERIC_VERSION = (
    rf"{CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}\."
    rf"{CANONICAL_NUMERIC_COMPONENT}"
)
HERDR_ZCODE_PRERELEASE_ID = (
    rf"(?:{CANONICAL_NUMERIC_COMPONENT}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
)
HERDR_ZCODE_SEMVER = re.compile(
    rf"v?{HERDR_ZCODE_NUMERIC_VERSION}"
    rf"(?:-{HERDR_ZCODE_PRERELEASE_ID}(?:\.{HERDR_ZCODE_PRERELEASE_ID})*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
HERDR_ZCODE_PROBE_ENV_REMOVE = frozenset(
    {
        "NODE_OPTIONS",
        "NODE_PATH",
        "ELECTRON_RUN_AS_NODE",
        "NVM_DIR",
        "HERDR_ZCODE_APP_BUNDLE",
        "BASH_ENV",
        "ENV",
        "PERL5OPT",
        "PERL5LIB",
        "PERLLIB",
        "PERL_UNICODE",
        "PERL5DB",
        "PERL5DB_CMD",
        "PERL_USE_UNSAFE_INC",
    }
)
HERDR_ZCODE_PATH_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
SORAGE_ERROR_CODE = re.compile(r"[A-Z][A-Z0-9_]{0,63}")
DOLGORAE_SKILL_FILES = (
    "SKILL.md",
    "references/configuration.md",
    "references/lifecycle.md",
    "references/recovery.md",
)
SANHO_SKILL_FILES = (
    "SKILL.md",
    "references/authoring.md",
    "references/inspection.md",
    "references/lifecycle.md",
    "references/recovery.md",
)
GAORI_SKILL_FILES = (
    "SKILL.md",
    "references/authoring.md",
    "references/existing-logs.md",
    "references/fallbacks.md",
    "references/lifecycle.md",
    "references/recovery.md",
    "references/retention.md",
)
GAORI_STATUS_SKILL_FILES = ("SKILL.md",)
GAORI_READ_SCHEMAS: dict[str, str] = {
    "config check": "gaori.config-check/v1",
    "excerpt": "gaori.excerpt/v1",
    "parsers catalog": "gaori.parsers-catalog/v1",
    "parsers detect": "gaori.parsers-detect/v1",
    "parsers list": "gaori.parsers-list/v1",
    "runs estimate": "gaori.runs-estimate/v1",
    "runs list": "gaori.runs-list/v1",
    "runs show": "gaori.runs-show/v1",
    "runs stats": "gaori.runs-stats/v1",
}
GAORI_FLAT_SCHEMAS: dict[str, str] = {
    "runs estimate": "gaori-command-estimate.v1",
    "runs stats": "gaori-command-stats.v1",
}
GAORI_ERROR_SCHEMA = "gaori.error/v1"
GAORI_ERROR_CODE_RE = re.compile(r"[a-z][a-z0-9_]{0,63}")
MULGAE_SKILL_FILES = (
    "SKILL.md",
    "references/lifecycle.md",
    "references/authoring.md",
    "references/recovery.md",
    "references/legacy.md",
    "references/verified-reads.md",
)
HERDR_ZCODE_SKILL_FILES = ("SKILL.md", "references/herdr-core.md")
PODWAY_SKILL_FILES = (
    "SKILL.md",
    "references/delegation.md",
    "references/lifecycle.md",
    "references/goal.md",
    "references/recovery.md",
)
SORAGE_SKILL_FILES = (
    "SKILL.md",
    "references/handoffs.md",
    "references/project-memos.md",
)
SORAGE_START_EXCHANGE_SKILL_FILES = (
    "SKILL.md",
    "references/exchange-loop.md",
)
SORAGE_JOIN_EXCHANGE_SKILL_FILES = (
    "SKILL.md",
    "references/exchange-loop.md",
)
SORAGE_SUPERVISE_CHANNEL_SKILL_FILES = ("SKILL.md",)
SORAGE_REPORT_CHANNEL_SKILL_FILES = ("SKILL.md",)
HAEPARI_SKILL_FILES = ("SKILL.md",)
HAERYONG_SKILL_FILES = ("SKILL.md",)
STACK_DIAGRAM_SKILL_FILES = (
    "SKILL.md",
    "LICENSE",
    "assets/fonts/Geist.woff2",
    "assets/fonts/JetBrainsMono.woff2",
    "assets/fonts/OFL-Geist.txt",
    "assets/fonts/OFL-JetBrainsMono.txt",
    "assets/fonts/README.md",
    "assets/generic/browser.svg",
    "assets/generic/device.svg",
    "assets/generic/internet.svg",
    "assets/generic/server.svg",
    "assets/generic/user.svg",
    "assets/template.html",
    "references/geometry.md",
    "references/tsx.md",
    "scripts/build.py",
    "scripts/fetch_icons.py",
    "scripts/render_png.py",
    "scripts/share.py",
)
HAERYONG_ENVELOPE_ALLOWED_KEYS = frozenset({"data", "error", "request_id", "warnings"})
HAERYONG_PROTOCOL_ERRORS = frozenset(
    {
        "invalid_envelope",
        "invalid_request_id",
        "invalid_warnings",
        "invalid_data",
        "haeryong_error",
    }
)
HAEPARI_CAPABILITIES = (
    "managed-execution/v1",
    "durable-observation/v1",
    "advisory-lock/v1",
    "managed-recovery/v1",
    "artifact-delivery/v1",
    "evidence-retention/v1",
    "job-evidence-recovery/v1",
    "persistent-guest-identity/v1",
    "attribution/v1",
    "observer-reads/v1",
    "controller-observation/v1",
    "observer-profile/v1",
)
SORAGE_DOCTOR_CATALOG = (
    "home.permissions",
    "config.schema",
    "config.lock",
    "vault.marker",
    "vault.gitattributes",
    "vault.writable",
    "db.integrity",
    "db.pendingIntents",
    "db.migrations",
    "artifacts.checksums",
    "content.checksums",
    "bindings.exist",
    "bindings.nested",
    "bindings.ambiguous",
    "daemon.reachable",
    "daemon.port",
    "token.permissions",
    "service.installed",
    "backup.schedule",
    "git.state",
    "platform.tcc",
)


SORAGE_PREFLIGHT_CHECKS = (
    "home.state",
    "source.snapshot",
    "config.schema",
    "db.schema",
    "db.integrity",
    "vault.marker",
    "installation.identity",
    "upgrade.preparation",
)
SORAGE_PREFLIGHT_EXITS = {
    "fresh": 0,
    "compatible": 0,
    "upgrade_required": 78,
    "recovery_required": 78,
    "unsupported": 78,
    "unverifiable": 75,
}


def sorage_preflight(
    executable: str, cwd: Path, timeout: float
) -> tuple[dict[str, Any], str]:
    probe = json_probe(
        [executable, "preflight", "--json"], cwd, timeout, error_json_on_stderr=True
    )
    normalized, data = sorage_envelope_data(probe)
    status = data.get("status") if data else None
    checks = data.get("checks") if data else None
    valid = (
        data is not None
        and type(data.get("contractVersion")) is int
        and data["contractVersion"] == 1
        and isinstance(status, str)
        and status in SORAGE_PREFLIGHT_EXITS
        and type(probe.get("exit_code")) is int
        and probe["exit_code"] == SORAGE_PREFLIGHT_EXITS[status]
        and not probe.get("timed_out")
        and isinstance(checks, list)
        and len(checks) == len(SORAGE_PREFLIGHT_CHECKS)
        and all(
            isinstance(row, dict)
            and row.get("id") == expected
            and isinstance(row.get("severity"), str)
            and row["severity"] in {"ok", "warning", "blocking"}
            and isinstance(row.get("message"), str)
            and bool(row["message"].strip())
            for row, expected in zip(checks, SORAGE_PREFLIGHT_CHECKS, strict=False)
        )
    )
    normalized["contract_valid"] = bool(valid)
    if not valid:
        return normalized, "unverifiable"
    normalized["result"] = {
        "status": status,
        "counts": {
            severity: sum(row["severity"] == severity for row in checks)
            for severity in ("ok", "warning", "blocking")
        },
    }
    return normalized, status


def sorage_upgrade_skip_reason(state: str, preflight_complete: bool) -> str | None:
    if state == "compatible":
        return None
    if state == "fresh":
        return "initialization_required"
    if state == "upgrade_required":
        return (
            "upgrade_migration_required"
            if preflight_complete
            else "upgrade_preflight_required"
        )
    if state == "recovery_required":
        return "installation_recovery_required"
    if state == "unsupported":
        return "unsupported_storage"
    return "upgrade_state_unverifiable"


HUMANIZER_SKILL_FILES = (
    "SKILL.md",
    "LICENSE",
)
HUMANIZER_MINIMUM_VERSION = "2.11.1"
HUMANIZE_KOREAN_SKILL_FILES = (
    "SKILL.md",
    "LICENSE",
    "references/ai-tell-taxonomy.md",
    "references/baseline.json",
    "references/baseline_v2.json",
    "references/design-notes.md",
    "references/diagnosis-rules.md",
    "references/empirical-validation.md",
    "references/metrics.py",
    "references/metrics_v2.py",
    "references/quick-rules.footer.md",
    "references/quick-rules.header.md",
    "references/quick-rules.md",
    "references/rewriting-playbook.md",
    "references/scholarship.md",
    "references/web-service-spec.md",
)
IM_NOT_AI_MINIMUM_VERSION = "2.3.2"
PODWAY_FAMILIES = ("task", "goal", "validation", "design", "war-room")
PODWAY_PAIRS = tuple(
    (f"aquarium-{family}-v3.yaml", f"aquarium-{family}-default-v3.yaml")
    for family in PODWAY_FAMILIES
)
PODWAY_PROCEDURES = tuple(name for pair in PODWAY_PAIRS for name in pair)
LEGACY_V2_PODWAY_PROCEDURES = tuple(
    f"aquarium-{family}-v2.yaml" for family in PODWAY_FAMILIES
)

LEGACY_PODWAY_PROCEDURES = (
    "root-kernel-task-v2.yaml",
    "root-kernel-goal-v2.yaml",
    "root-kernel-validation-v2.yaml",
)
PODWAY_SOURCE_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "assets" / "podway" / "procedures"
)
OUROBOROS_UVX_MCP_ARGS = (
    "--isolated",
    "--python",
    ">=3.12",
    "--from",
    "ouroboros-ai[mcp]",
    "ouroboros",
    "mcp",
    "serve",
)
OUROBOROS_CODEX_MCP_SUFFIX = (
    "--runtime",
    "codex",
    "--llm-backend",
    "codex",
)
OUROBOROS_CODEX_MCP_ENV = {
    "OUROBOROS_AGENT_RUNTIME": "codex",
    "OUROBOROS_LLM_BACKEND": "codex",
}
OUROBOROS_RUNTIME_SELECTOR_KEYS = {
    *OUROBOROS_CODEX_MCP_ENV,
    "OUROBOROS_RUNTIME",
}
OUROBOROS_MCP_PACKAGE = re.compile(
    rf"ouroboros-ai\[mcp\](?:==({CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}))?"
)


class InspectionError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = 2) -> None:
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise InspectionError("invalid_arguments", "invalid command-line arguments")


def strict_json_loads(content: str) -> Any:
    def object_from_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def reject_constant(_value: str) -> None:
        raise ValueError("invalid JSON constant")

    def finite_float(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("non-finite JSON number")
        return parsed

    return json.loads(
        content,
        object_pairs_hook=object_from_pairs,
        parse_constant=reject_constant,
        parse_float=finite_float,
    )


def finite_number(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def run_command(
    arguments: list[str],
    cwd: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
    input_text: str | None = None,
) -> dict[str, Any]:
    environment = os.environ.copy()
    for name in tuple(environment):
        if name.startswith("GIT_"):
            del environment[name]
    environment["LANG"] = "C"
    environment["LC_ALL"] = "C"
    if environment_overrides:
        environment.update(environment_overrides)
    try:
        completed = subprocess.run(
            arguments,
            cwd=cwd,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_seconds,
            input=input_text,
        )
    except subprocess.TimeoutExpired:
        return {
            "attempted": True,
            "ok": False,
            "exit_code": None,
            "timed_out": True,
            "stdout": "",
            "stderr": "",
        }
    except OSError as error:
        return {
            "attempted": True,
            "ok": False,
            "exit_code": None,
            "timed_out": False,
            "stdout": "",
            "stderr": "",
            "error_code": "execution_failed",
            "error_type": type(error).__name__,
        }
    return {
        "attempted": True,
        "ok": completed.returncode == 0,
        "exit_code": completed.returncode,
        "timed_out": False,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def skipped_probe(reason: str) -> dict[str, Any]:
    return {
        "attempted": False,
        "ok": False,
        "exit_code": None,
        "timed_out": False,
        "reason": reason,
    }


def parse_json_probe(raw_probe: dict[str, Any]) -> dict[str, Any]:
    probe = {
        key: raw_probe[key] for key in ("attempted", "ok", "exit_code", "timed_out")
    }
    if raw_probe.get("error_code"):
        probe["error_code"] = raw_probe["error_code"]
        return probe
    if not raw_probe["attempted"] or raw_probe["timed_out"]:
        return probe
    try:
        probe["result"] = strict_json_loads(raw_probe["stdout"])
    except (json.JSONDecodeError, ValueError):
        probe["ok"] = False
        probe["error_code"] = "invalid_json"
    return probe


def json_probe(
    arguments: list[str],
    repository: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
    *,
    error_json_on_stderr: bool = False,
) -> dict[str, Any]:
    raw = (
        run_command(arguments, repository, timeout_seconds)
        if environment_overrides is None
        else run_command(arguments, repository, timeout_seconds, environment_overrides)
    )
    # Sorage emits failure envelopes on stderr; completed preflight reports
    # remain on stdout even when their status has a nonzero exit code.
    if error_json_on_stderr and not raw["ok"] and not raw["stdout"].strip():
        raw = {**raw, "stdout": raw["stderr"]}
    return parse_json_probe(raw)


def herdr_zcode_numeric_version(value: Any) -> str | None:
    if isinstance(value, str) and re.fullmatch(HERDR_ZCODE_NUMERIC_VERSION, value):
        return value
    return None


def herdr_zcode_semver(value: Any) -> str | None:
    if isinstance(value, str) and HERDR_ZCODE_SEMVER.fullmatch(value):
        return value
    return None


def herdr_zcode_stable_core(value: str) -> str | None:
    return herdr_zcode_numeric_version(value.removeprefix("v").partition("+")[0])


def herdr_zcode_version_at_least(
    value: str | None, minimum: tuple[int, int, int]
) -> bool:
    core = herdr_zcode_stable_core(value) if value else None
    return core is not None and canonical_numeric_components_at_least(
        tuple(core.split(".")), minimum
    )


def herdr_zcode_version_from_payload(payload: Any) -> str | None:
    if isinstance(payload, dict) and payload.get("name") == "herdr-zcode":
        return herdr_zcode_semver(payload.get("version"))
    return None


def herdr_zcode_probe_environment() -> dict[str, str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in HERDR_ZCODE_PROBE_ENV_REMOVE
        and not key.upper().startswith("NPM_CONFIG_")
    }
    environment["PATH"] = os.pathsep.join(
        entry
        for entry in environment.get("PATH", "").split(os.pathsep)
        if herdr_zcode_absolute_path(entry)
    )
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        environment.update(project_toolchain_inspector().NO_INSTALL)
    finally:
        sys.dont_write_bytecode = previous_bytecode
    environment["NPM_CONFIG_UPDATE_NOTIFIER"] = "false"
    return environment


def herdr_zcode_absolute_path(value: Any) -> bool:
    return (
        isinstance(value, str)
        and value.startswith("/")
        and not HERDR_ZCODE_PATH_CONTROL.search(value)
    )


def herdr_zcode_canonical_launcher() -> Path | None:
    try:
        path = Path.home() / ".local/bin/herdr-zcode"
    except (OSError, RuntimeError):
        return None
    return path if herdr_zcode_absolute_path(str(path)) else None


def herdr_zcode_executable(
    path: Path, canonical: Path | None = None
) -> tuple[Path | None, str | None]:
    if not herdr_zcode_absolute_path(str(path)):
        return None, "unsafe_executable"
    try:
        if canonical is not None and path.name == canonical.name:
            parent = path.parent.resolve(strict=True)
            try:
                canonical_parent = canonical.parent.resolve(strict=True)
            except (OSError, RuntimeError):
                canonical_parent = None
            if parent == canonical_parent:
                path = canonical
        resolved = path.resolve(strict=True)
        mode = resolved.stat().st_mode
        if not stat.S_ISREG(mode) or not os.access(resolved, os.X_OK):
            return None, "unsafe_executable"
        if path == canonical:
            prefix = path.parent.parent.resolve(strict=True)
            if path.parent.resolve(strict=True) != prefix / "bin":
                return None, "unsafe_executable"
            if path.is_symlink() and resolved != (
                prefix / "lib/node_modules/herdr-zcode/bin/herdr-zcode"
            ):
                return None, "unsafe_executable"
    except (OSError, RuntimeError, ValueError):
        return None, "unsafe_executable"
    return path, None


def herdr_zcode_find_on_path(
    command: str, environment: dict[str, str], canonical: Path | None = None
) -> tuple[Path | None, str | None]:
    search_path = environment["PATH"]
    try:
        selected = shutil.which(command, path=search_path) if search_path else None
    except (OSError, RuntimeError, ValueError):
        return None, "unsafe_executable"
    if selected is None:
        return None, "executable_missing"
    return herdr_zcode_executable(Path(selected), canonical)


def herdr_zcode_probe(
    executable: Path | None,
    arguments: tuple[str, ...],
    timeout: float,
    environment: dict[str, str],
    *,
    skip_reason: str | None,
    json_output: bool = True,
    desktop_refusal: bool = False,
) -> tuple[dict[str, Any], Any]:
    probe = {
        "attempted": executable is not None,
        "ok": False,
        "exit_code": None,
        "timed_out": False,
        "reason": skip_reason,
    }
    if executable is None:
        return probe, None
    try:
        completed = subprocess.run(
            [str(executable), *arguments],
            cwd="/",
            env={**environment, "PATH": environment["PATH"] or "/usr/bin:/bin"},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {**probe, "timed_out": True, "reason": "timeout"}, None
    except (OSError, ValueError):
        return {**probe, "reason": "execution_failed"}, None
    probe["exit_code"] = completed.returncode
    if completed.returncode:
        probe["reason"] = "nonzero_exit"
        if completed.returncode != 1 or not desktop_refusal:
            return probe, None
    try:
        output = completed.stdout.decode("utf-8", errors="strict")
    except UnicodeError:
        return {**probe, "reason": "invalid_utf8"}, None
    if not json_output:
        return {**probe, "ok": True}, output.strip()
    try:
        payload = strict_json_loads(output)
    except (ValueError, RecursionError):
        return {**probe, "reason": "invalid_json"}, None
    if not isinstance(payload, dict):
        return {**probe, "reason": "invalid_response"}, None
    return {**probe, "ok": completed.returncode == 0}, payload


def version_from_probe(probe: dict[str, Any]) -> str | None:
    result = probe.get("result")
    version = result.get("version") if isinstance(result, dict) else None
    if isinstance(version, str) and CANONICAL_SEMVER.fullmatch(version):
        return version
    return None


def normalized_version(version: str | None) -> str | None:
    if not version:
        return None
    return version.removeprefix("v")


def codex_version_from_output(output: str) -> str | None:
    match = re.search(
        r"\bcodex(?:-cli)?\s+v?(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)\b", output
    )
    return match.group(1) if match else None


def supported_podway_version(version: str | None) -> bool:
    if not version:
        return False
    major, minor, patch = PODWAY_MINIMUM_VERSION
    match = re.fullmatch(
        rf"v?{major}\.{minor}\.({CANONICAL_NUMERIC_COMPONENT})",
        version,
    )
    return bool(
        match and canonical_numeric_components_at_least((match.group(1),), (patch,))
    )


def podway_handler_structure(value: Any) -> Any:
    prose_keys = {
        "criteria",
        "description",
        "evidence_guidance",
        "help",
        "instructions",
        "intent",
        "label",
        "name",
        "objective",
        "prompt",
        "purpose",
        "title",
    }
    if isinstance(value, dict):
        return {
            key: podway_handler_structure(item)
            for key, item in value.items()
            if key not in prose_keys
        }
    if isinstance(value, list):
        return [podway_handler_structure(item) for item in value]
    return value


def inspect_podway_review_routes(base, group, *, qualified):
    """Verify the scoped check against the shipped v3 operation signature."""
    routes = dict.fromkeys(
        ("mulgae", "herdr", "subagent-review", "waived"), "unverified"
    )
    if not qualified:
        return routes
    path = (
        Path(__file__).resolve().parents[3]
        / "assets/adaptive/capability-signatures-v3.json"
    )
    signature = json.loads(path.read_bytes())["aquarium.shared.review-route-binding/v3"]
    field = "review-route-binding-check"
    expected = {
        key: value
        for key, value in signature["fields"][field].items()
        if key not in {"relation", "scopes"}
    }
    definitions = group["node_definitions"]
    for items in (
        base["execution_group"]["result_items"],
        [
            item
            for node in group["graph"]["nodes"]
            for item in definitions[node["use"]].get("items", [])
        ],
    ):
        checks = [item for item in items if item.get("id") == field]
        if not checks or any(
            any(item.get(key) != value for key, value in expected.items())
            for item in checks
        ):
            return routes
    return dict.fromkeys(routes, "ready")


def podway_document(content, schema, name):
    if yaml is None or content is None:
        return None
    try:
        document = yaml.safe_load(content)
    except (UnicodeError, yaml.YAMLError):
        return None
    if (
        not isinstance(document, dict)
        or document.get("schema") != schema
        or document.get("id") != Path(name).stem
        or not isinstance(document.get("version"), str)
    ):
        return None
    return document


def podway_pair_interface(base, group):
    try:
        base_nodes, group_nodes = base["graph"]["nodes"], group["graph"]["nodes"]
        if not all(
            isinstance(nodes, list) and all(isinstance(node, dict) for node in nodes)
            for nodes in (base_nodes, group_nodes)
        ):
            return False
        contract = base["execution_group"]
        anchor = next(node for node in base_nodes if node["id"] == contract["anchor"])
        (terminal,) = (node for node in group_nodes if node.get("terminal") is True)
        anchor_definition = base["node_definitions"][anchor["use"]]
        terminal_definition = group["node_definitions"][terminal["use"]]
        items = {item["id"]: item for item in anchor_definition["items"]}
        return (
            anchor_definition["type"] == terminal_definition["type"] == "action"
            and "skip" not in anchor
            and anchor["next"] == contract["success_return"]
            and [items[name] for name in contract["plan_inputs"]]
            == group["plan_inputs"]
            and contract["result_items"] == terminal_definition["items"]
            and "next" not in terminal
        )
    except (KeyError, TypeError, ValueError, StopIteration):
        return False


def supported_sanho_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.2\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 10)


def supported_dolgorae_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.1\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 2)


def supported_gaori_version(version: str | None) -> bool:
    if not isinstance(version, str) or not version:
        return False
    match = re.fullmatch(rf"v?0\.(1|2)\.({CANONICAL_NUMERIC_COMPONENT})", version)
    if not match:
        return False
    if match.group(1) == "2":
        return True
    return canonical_numeric_components_at_least((match.group(2),), (20,))


def parse_gaori_error_envelope(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict) or payload.get("schema") != GAORI_ERROR_SCHEMA:
        return None
    tool_version = payload.get("tool_version")
    error = payload.get("error")
    if (
        not isinstance(tool_version, str)
        or not CANONICAL_SEMVER.fullmatch(tool_version)
        or not isinstance(error, dict)
    ):
        return None
    code = error.get("code")
    retryable = error.get("retryable")
    if (
        not isinstance(code, str)
        or not GAORI_ERROR_CODE_RE.fullmatch(code)
        or type(retryable) is not bool
    ):
        return None
    return {
        "schema": GAORI_ERROR_SCHEMA,
        "tool_version": tool_version,
        "code": code,
        "retryable": retryable,
    }


def decode_gaori_read_payload(command: str, payload: Any) -> dict[str, Any]:
    expected_schema = GAORI_READ_SCHEMAS.get(command)
    if expected_schema is None:
        return {
            "ok": False,
            "mode": "invalid",
            "data": None,
            "envelope": None,
            "error": None,
            "error_code": "unknown_command",
        }
    if not isinstance(payload, dict):
        return {
            "ok": False,
            "mode": "invalid",
            "data": None,
            "envelope": None,
            "error": None,
            "error_code": "invalid_payload",
        }
    if "schema" not in payload:
        return {
            "ok": True,
            "mode": "flat",
            "data": payload,
            "envelope": None,
            "error": None,
            "error_code": None,
        }
    schema = payload.get("schema")
    if schema == GAORI_ERROR_SCHEMA:
        parsed_error = parse_gaori_error_envelope(payload)
        return {
            "ok": False,
            "mode": "error",
            "data": None,
            "envelope": None,
            "error": parsed_error,
            "error_code": (
                parsed_error["code"]
                if parsed_error is not None
                else "invalid_error_envelope"
            ),
        }
    if schema == expected_schema:
        tool_version = payload.get("tool_version")
        data = payload.get("data")
        source = payload.get("source")
        page = payload.get("page")
        valid_source = source is None or (
            isinstance(source, dict)
            and (
                "revision" not in source
                or source["revision"] is None
                or isinstance(source["revision"], str)
            )
        )
        valid_page = page is None or (
            isinstance(page, dict)
            and (
                "next_cursor" not in page
                or page["next_cursor"] is None
                or isinstance(page["next_cursor"], str)
            )
        )
        expected_flat = GAORI_FLAT_SCHEMAS.get(command)
        valid_inner_schema = (
            expected_flat is None
            or not isinstance(data, dict)
            or "schema" not in data
            or data.get("schema") == expected_flat
        )
        if (
            not isinstance(tool_version, str)
            or not CANONICAL_SEMVER.fullmatch(tool_version)
            or not isinstance(data, dict)
            or not valid_source
            or not valid_page
            or not valid_inner_schema
        ):
            return {
                "ok": False,
                "mode": "invalid",
                "data": None,
                "envelope": None,
                "error": None,
                "error_code": "invalid_envelope",
            }
        envelope: dict[str, Any] = {
            "schema": expected_schema,
            "tool_version": tool_version,
        }
        if source is not None:
            envelope["source"] = source
        if page is not None:
            envelope["page"] = page
        return {
            "ok": True,
            "mode": "envelope",
            "data": data,
            "envelope": envelope,
            "error": None,
            "error_code": None,
        }
    expected_flat = GAORI_FLAT_SCHEMAS.get(command)
    if expected_flat is not None and schema == expected_flat:
        return {
            "ok": True,
            "mode": "flat",
            "data": payload,
            "envelope": None,
            "error": None,
            "error_code": None,
        }
    if isinstance(schema, str) and schema in GAORI_READ_SCHEMAS.values():
        error_code = "wrong_command_schema"
    elif isinstance(schema, str) and schema.strip():
        error_code = "unsupported_schema"
    else:
        error_code = "invalid_schema"
    return {
        "ok": False,
        "mode": "invalid",
        "data": None,
        "envelope": None,
        "error": None,
        "error_code": error_code,
    }


def normalize_gaori_version_probe(probe: dict[str, Any]) -> dict[str, Any]:
    result = probe.get("result")
    if isinstance(result, dict) and result.get("schema") == GAORI_ERROR_SCHEMA:
        version_error = parse_gaori_error_envelope(result)
        probe["ok"] = False
        if not probe.get("error_code"):
            probe["error_code"] = (
                version_error["code"]
                if version_error is not None
                else "invalid_error_envelope"
            )
    return normalized_probe(probe)


def gaori_version_from_probe(probe: dict[str, Any]) -> str | None:
    result = probe.get("result")
    if not isinstance(result, dict):
        return None
    if result.get("schema") == GAORI_ERROR_SCHEMA:
        return None
    if "name" in result and result.get("name") != "gaori":
        return None
    return version_from_probe(probe)


def canonical_numeric_components_at_least(
    components: tuple[str, ...], minimum: tuple[int, ...] | tuple[str, ...]
) -> bool:
    if len(components) != len(minimum):
        return False
    observed_key = tuple((len(component), component) for component in components)
    minimum_key = tuple(
        (len(minimum_component), minimum_component)
        for minimum_component in map(str, minimum)
    )
    return observed_key >= minimum_key


def supported_mulgae_version(version: str | None) -> bool:
    if not version:
        return False
    major, minor, patch = MULGAE_MINIMUM_VERSION
    match = re.fullmatch(
        rf"v?{major}\.{minor}\.({CANONICAL_NUMERIC_COMPONENT})"
        r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
        version,
    )
    return bool(
        match and canonical_numeric_components_at_least((match.group(1),), (patch,))
    )


def supported_herdr_zcode_version(version: str | None) -> bool:
    if not isinstance(version, str) or not version:
        return False
    major, minor, patch = HERDR_ZCODE_MINIMUM_VERSION
    match = re.fullmatch(
        rf"v?{major}\.{minor}\.({CANONICAL_NUMERIC_COMPONENT})"
        r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
        version,
    )
    return bool(
        match and canonical_numeric_components_at_least((match.group(1),), (patch,))
    )


def mulgae_native_contract(version: str | None) -> dict[str, Any] | None:
    return MULGAE_NATIVE_CONTRACT if supported_mulgae_version(version) else None


def supported_sorage_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.2\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 0)


def supported_haepari_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.1\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 2)


def supported_haeryong_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(rf"v?0\.1\.({CANONICAL_NUMERIC_COMPONENT})", version)
    return bool(match and int(match.group(1)) >= 0)


def parse_haeryong_envelope(
    payload: Any,
    *,
    allow_list_data: bool = False,
) -> tuple[bool, Any, str | None]:
    if not isinstance(payload, dict):
        return False, None, "invalid_envelope"
    keys = set(payload)
    if (
        not {"data", "error", "request_id"} <= keys
        or not keys <= HAERYONG_ENVELOPE_ALLOWED_KEYS
    ):
        return False, None, "invalid_envelope"
    request_id = payload.get("request_id")
    if not isinstance(request_id, str) or not request_id.strip():
        return False, None, "invalid_request_id"
    if (
        "warnings" in payload
        and payload["warnings"] is not None
        and not isinstance(payload["warnings"], list)
    ):
        return False, None, "invalid_warnings"
    error = payload.get("error")
    if error is not None:
        if isinstance(error, dict) and isinstance(error.get("code"), str):
            code = error["code"].strip()
            if re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}", code):
                return False, None, code
        return False, None, "haeryong_error"
    data = payload.get("data")
    if isinstance(data, dict) or (allow_list_data and isinstance(data, list)):
        return True, data, None
    return False, None, "invalid_data"


def haeryong_version_from_envelope(payload: Any) -> dict[str, str] | None:
    ok, data, _ = parse_haeryong_envelope(payload)
    if not ok or data is None:
        return None
    binary = data.get("binary")
    target = data.get("target")
    if (
        not isinstance(binary, str)
        or not CANONICAL_SEMVER.fullmatch(binary)
        or target != "darwin/arm64"
    ):
        return None
    result: dict[str, str] = {
        "binary": normalized_version(binary) or binary,
        "target": target,
    }
    skill = data.get("skill")
    if isinstance(skill, str) and skill.strip():
        result["skill"] = skill.strip()
    skill_sha256 = data.get("skill_sha256")
    if isinstance(skill_sha256, str) and re.fullmatch(r"[0-9a-f]{64}", skill_sha256):
        result["skill_sha256"] = skill_sha256
    return result


def supported_mulgae_go_version(version: str | None) -> bool:
    if not version:
        return False
    match = re.fullmatch(
        rf"go({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})",
        version,
    )
    return bool(
        match and canonical_numeric_components_at_least(match.groups(), (1, 27, 1))
    )


def supported_ouroboros_version(version: str | None) -> bool:
    return supported_stable_version(version, (0, 51, 1))


def supported_stable_version(
    version: str | None, minimum: tuple[int, int, int]
) -> bool:
    if not version:
        return False
    match = re.fullmatch(
        rf"v?({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})\."
        rf"({CANONICAL_NUMERIC_COMPONENT})",
        version,
    )
    return bool(match and tuple(map(int, match.groups())) >= minimum)


def ouroboros_version_from_output(output: str) -> str | None:
    plain = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", output)
    match = re.search(
        r"\bOuroboros\b.*?\bversion\s+v?(\d+\.\d+\.\d+)\b",
        plain,
        re.IGNORECASE | re.DOTALL,
    )
    return match.group(1) if match else None


def file_sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def file_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def git_output(repository: Path, timeout_seconds: float, *arguments: str) -> str | None:
    probe = run_command(["git", *arguments], repository, timeout_seconds)
    if not probe["ok"]:
        return None
    return probe["stdout"].strip()


def resolve_repository(requested_path: str, timeout_seconds: float) -> Path:
    candidate = Path(requested_path).expanduser().resolve()
    if not candidate.is_dir():
        raise InspectionError(
            "invalid_repository_path", "repository path must be an existing directory"
        )
    root = git_output(candidate, timeout_seconds, "rev-parse", "--show-toplevel")
    if not root:
        raise InspectionError(
            "not_a_git_repository", "repository path is not inside a Git worktree"
        )
    return Path(root).resolve()


def worktree_counts(repository: Path, timeout_seconds: float) -> dict[str, int]:
    probe = run_command(
        ["git", "--no-optional-locks", "status", "--porcelain=v1", "-z"],
        repository,
        timeout_seconds,
    )
    if not probe["ok"]:
        raise InspectionError("git_status_failed", "unable to inspect Git worktree", 1)
    entries = probe["stdout"].split("\0")
    counts = {"staged": 0, "unstaged": 0, "untracked": 0, "conflicted": 0}
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if not entry:
            continue
        status = entry[:2]
        if status == "??":
            counts["untracked"] += 1
            continue
        if status in CONFLICT_STATUSES:
            counts["conflicted"] += 1
        else:
            if status[0] != " ":
                counts["staged"] += 1
            if status[1] != " ":
                counts["unstaged"] += 1
        if "R" in status or "C" in status:
            index += 1
    return counts


def repository_inventory(repository: Path, timeout_seconds: float) -> dict[str, Any]:
    branch = git_output(
        repository, timeout_seconds, "symbolic-ref", "--quiet", "--short", "HEAD"
    )
    if branch is None:
        branch = git_output(repository, timeout_seconds, "rev-parse", "--short", "HEAD")
    upstream = git_output(
        repository,
        timeout_seconds,
        "rev-parse",
        "--abbrev-ref",
        "--symbolic-full-name",
        "@{upstream}",
    )
    return {
        "root": str(repository),
        "branch": branch,
        "upstream": upstream,
        "worktree": worktree_counts(repository, timeout_seconds),
    }


def ignored_by_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "check-ignore", "--quiet", "--", relative_path],
        repository,
        timeout_seconds,
    )
    return probe["exit_code"] == 0


def ignored_by_root_gitignore(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "check-ignore", "--verbose", "--no-index", "-z", "--stdin"],
        repository,
        timeout_seconds,
        input_text=f"{relative_path}\0",
    )
    if not probe["ok"]:
        return False
    fields = probe["stdout"].split("\0")
    if len(fields) != 5 or fields[-1] or not fields[1].isdigit():
        return False
    source_text, _, pattern, pathname, _ = fields
    if pathname != relative_path or pattern.startswith("!"):
        return False
    source = Path(source_text)
    if not source.is_absolute():
        source = repository / source
    return os.path.normpath(source) == os.path.normpath(repository / ".gitignore")


def tracked_by_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "ls-files", "--error-unmatch", "--", relative_path],
        repository,
        timeout_seconds,
    )
    return probe["exit_code"] == 0


def tracked_under_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "ls-files", "--", relative_path], repository, timeout_seconds
    )
    return bool(probe["ok"] and probe.get("stdout", "").strip())


def untracked_under_git(
    repository: Path, relative_path: str, timeout_seconds: float
) -> bool:
    probe = run_command(
        ["git", "ls-files", "--others", "--exclude-standard", "--", relative_path],
        repository,
        timeout_seconds,
    )
    return bool(probe["ok"] and probe.get("stdout", "").strip())


def configuration_entry(
    repository: Path,
    relative_path: str,
    timeout_seconds: float,
    ignore_probe_path: str | None = None,
    ignored: bool | None = None,
) -> dict[str, Any]:
    path = repository.joinpath(relative_path)
    present, symlinked = safe_managed_file_state(path, repository)
    if relative_path.endswith("/") and not symlinked:
        present = path.is_dir()
    return {
        "path": relative_path,
        "present": present,
        "symlinked": symlinked,
        "ignored": (
            ignored
            if ignored is not None
            else ignored_by_git(
                repository, ignore_probe_path or relative_path, timeout_seconds
            )
        ),
    }


def base_tool(
    name: str, catalog_status: str = "active", setup_supported: bool = True
) -> dict[str, Any]:
    executable = shutil.which(name)
    return {
        "catalog_status": catalog_status,
        "setup_supported": setup_supported,
        "installed": executable is not None,
        "executable": str(Path(executable).resolve()) if executable else None,
        "version": None,
        "status": "installed" if executable else "missing",
        "configuration": [],
        "probes": {},
    }


def normalized_probe(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = {
        key: probe[key] for key in ("attempted", "ok", "exit_code", "timed_out")
    }
    if probe.get("error_code"):
        normalized["error_code"] = probe["error_code"]
    if probe.get("reason"):
        normalized["reason"] = probe["reason"]
    return normalized


def resolved_executable(command: Any) -> Path | None:
    if not isinstance(command, str) or not command:
        return None
    try:
        candidate = Path(command).expanduser()
        if candidate.is_absolute():
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate.resolve()
            return None
        discovered = shutil.which(command)
        return Path(discovered).resolve() if discovered else None
    except (OSError, ValueError, RuntimeError):
        return None


def ouroboros_direct_launcher_matches(
    transport: Any, ouroboros_executable: str | None
) -> bool:
    if not isinstance(transport, dict) or not ouroboros_executable:
        return False
    resolved_command = resolved_executable(transport.get("command"))
    return bool(
        transport.get("type") == "stdio"
        and transport.get("args") == ["mcp", "serve"]
        and resolved_command
        and resolved_command == Path(ouroboros_executable).resolve()
    )


def ouroboros_isolated_launcher_matches(transport: Any) -> bool:
    if not isinstance(transport, dict) or transport.get("type") != "stdio":
        return False
    resolved_command = resolved_executable(transport.get("command"))
    selected_uvx = shutil.which("uvx")
    if not resolved_command or not selected_uvx:
        return False
    if resolved_command != Path(selected_uvx).resolve():
        return False

    args = transport.get("args")
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        return False
    normalized_args = list(args)
    if len(normalized_args) < 5:
        return False
    package_match = OUROBOROS_MCP_PACKAGE.fullmatch(normalized_args[4])
    if not package_match:
        return False
    pinned_version = package_match.group(1)
    if pinned_version and not supported_ouroboros_version(pinned_version):
        return False
    normalized_args[4] = "ouroboros-ai[mcp]"

    env = transport.get("env", {})
    if not isinstance(env, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in env.items()
    ):
        return False
    if "_OUROBOROS_NESTED" in env:
        return False
    if set(env) - (OUROBOROS_RUNTIME_SELECTOR_KEYS | {"CODEX_HOME"}):
        return False
    if any(
        env.get(key) not in {None, "codex"} for key in OUROBOROS_RUNTIME_SELECTOR_KEYS
    ):
        return False

    normalized = tuple(normalized_args)
    if normalized == OUROBOROS_UVX_MCP_ARGS:
        return all(
            env.get(key) == value for key, value in OUROBOROS_CODEX_MCP_ENV.items()
        )
    return normalized == (*OUROBOROS_UVX_MCP_ARGS, *OUROBOROS_CODEX_MCP_SUFFIX)


def classify_ouroboros_registration(
    registration_probe: dict[str, Any], ouroboros_executable: str | None
) -> dict[str, Any]:
    probe = {
        key: registration_probe[key]
        for key in ("attempted", "ok", "exit_code", "timed_out")
    }
    if not registration_probe["ok"]:
        missing = registration_probe.get("presence") == "missing"
        if registration_probe.get("error_code") and (
            registration_probe["error_code"] != "invalid_json"
            or registration_probe.get("response_invalid")
        ):
            probe["error_code"] = registration_probe["error_code"]
        probe["reason"] = (
            "registration_not_found"
            if missing
            else "registration_probe_timed_out"
            if registration_probe["timed_out"]
            else "registration_invalid_json"
            if registration_probe.get("response_invalid")
            else "registration_probe_failed"
        )
        return {
            "status": "missing" if missing else "degraded",
            "probe": probe,
        }

    result = registration_probe.get("result")
    if not isinstance(result, dict):
        probe["reason"] = "registration_result_invalid"
        return {"status": "degraded", "probe": probe}
    transport = result.get("transport")
    direct_registration_matches = bool(
        result.get("name") == "ouroboros"
        and result.get("enabled") is True
        and ouroboros_direct_launcher_matches(transport, ouroboros_executable)
    )
    isolated_registration_matches = bool(
        result.get("name") == "ouroboros"
        and result.get("enabled") is True
        and ouroboros_isolated_launcher_matches(transport)
    )
    if direct_registration_matches or isolated_registration_matches:
        return {"status": "configured", "probe": probe}
    if result.get("enabled") is True:
        probe["reason"] = "registration_mismatch"
        return {"status": "degraded", "probe": probe}
    if result.get("enabled") is False:
        probe["reason"] = "registration_disabled"
    elif "enabled" not in result:
        probe["reason"] = "registration_enabled_missing"
    else:
        probe["reason"] = "registration_enabled_invalid"
    return {"status": "degraded", "probe": probe}


def selected_fields(value: Any, names: tuple[str, ...]) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    return {name: value[name] for name in names if name in value}


def normalize_sanho_status(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = normalized_probe(probe)
    result = probe.get("result")
    if not isinstance(result, dict) or isinstance(result.get("error"), dict):
        return normalized
    safe: dict[str, Any] = {}
    relation = result.get("relation")
    if (
        isinstance(relation, dict)
        and isinstance(relation.get("known"), bool)
        and all(
            isinstance(relation.get(name), int)
            and not isinstance(relation.get(name), bool)
            and relation[name] >= 0
            for name in ("behind", "ahead")
        )
    ):
        safe["relation"] = selected_fields(relation, ("known", "behind", "ahead"))
    for name, fields in (
        ("publication", ("known", "pending")),
        ("working_copy", ("known", "docs_clean")),
    ):
        source = result.get(name)
        if isinstance(source, dict) and all(
            isinstance(source.get(field), bool) for field in fields
        ):
            safe[name] = selected_fields(source, fields)
    raw_preview = result.get("sync_preview")
    preview = {}
    if isinstance(raw_preview, dict) and all(
        isinstance(raw_preview.get(field), bool) for field in ("known", "clean")
    ):
        preview = selected_fields(raw_preview, ("known", "clean"))
    if isinstance(raw_preview, dict) and isinstance(raw_preview.get("conflicts"), list):
        preview["conflict_count"] = len(raw_preview["conflicts"])
    if preview:
        safe["sync_preview"] = preview
    readiness = result.get("local_readiness")
    if isinstance(readiness, dict):
        safe_readiness = {}
        for operation in ("sync", "pull"):
            source = readiness.get(operation)
            if (
                isinstance(source, dict)
                and isinstance(source.get("ready"), bool)
                and isinstance(source.get("blocked_by"), list)
            ):
                safe_readiness[operation] = {
                    "ready": source["ready"],
                    "blocked_by_count": len(source["blocked_by"]),
                }
        if safe_readiness:
            safe["local_readiness"] = safe_readiness
    if isinstance(result.get("sync_in_progress"), bool):
        safe["sync_in_progress"] = result["sync_in_progress"]
    normalized["contract_valid"] = {
        "relation",
        "publication",
        "working_copy",
        "sync_preview",
        "local_readiness",
        "sync_in_progress",
    }.issubset(safe)
    if safe:
        normalized["result"] = safe
    return normalized


def normalize_sanho_doctor(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = normalized_probe(probe)
    result = probe.get("result")
    if not isinstance(result, dict) or isinstance(result.get("error"), dict):
        return normalized
    safe: dict[str, Any] = {}
    if (
        isinstance(result.get("warnings"), int)
        and not isinstance(result.get("warnings"), bool)
        and result["warnings"] >= 0
    ):
        safe["warnings"] = result["warnings"]
    checks = result.get("checks")
    checks_valid = False
    if isinstance(checks, list):
        checks_valid = all(
            isinstance(check, dict)
            and isinstance(check.get("name"), str)
            and bool(check["name"])
            and check.get("severity") in {"ok", "info", "warning"}
            for check in checks
        )
        if checks_valid:
            safe["check_count"] = len(checks)
            safe["warning_check_count"] = sum(
                1 for check in checks if check.get("severity") == "warning"
            )
    normalized["contract_valid"] = (
        "warnings" in safe
        and checks_valid
        and safe["warnings"] == safe.get("warning_check_count")
    )
    if safe:
        normalized["result"] = safe
    return normalized


def sorage_envelope_data(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    if not isinstance(envelope, dict) or not isinstance(envelope.get("ok"), bool):
        normalized["contract_valid"] = False
        return normalized, None
    if envelope["ok"] is False:
        error = envelope.get("error")
        code = error.get("code") if isinstance(error, dict) else None
        valid_code = isinstance(code, str) and bool(SORAGE_ERROR_CODE.fullmatch(code))
        normalized["contract_valid"] = valid_code
        normalized["error_code"] = code if valid_code else "invalid_error"
        return normalized, None
    data = envelope.get("data")
    normalized["contract_valid"] = isinstance(data, dict)
    return normalized, data if isinstance(data, dict) else None


def normalize_sorage_version(probe: dict[str, Any]) -> dict[str, Any]:
    normalized = normalized_probe(probe)
    result = probe.get("result")
    version = result.get("version") if isinstance(result, dict) else None
    normalized["contract_valid"] = bool(
        probe.get("ok")
        and isinstance(result, dict)
        and result.get("name") == "sorage"
        and isinstance(version, str)
        and CANONICAL_SEMVER.fullmatch(version)
    )
    if normalized["contract_valid"]:
        normalized["result"] = {"name": "sorage", "version": version}
    return normalized


def normalize_sorage_doctor(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], bool | None, int | None]:
    normalized, data = sorage_envelope_data(probe)
    if data is None:
        return normalized, None, None
    checks = data.get("checks")
    if not isinstance(checks, list) or len(checks) != len(SORAGE_DOCTOR_CATALOG):
        normalized["contract_valid"] = False
        return normalized, None, None
    counts = {"ok": 0, "warning": 0, "blocking": 0}
    for expected_id, check in zip(SORAGE_DOCTOR_CATALOG, checks, strict=False):
        if not isinstance(check, dict):
            normalized["contract_valid"] = False
            return normalized, None, None
        check_id = check.get("id")
        severity = check.get("severity")
        message = check.get("message")
        recovery = check.get("recovery")
        if (
            check_id != expected_id
            or not isinstance(severity, str)
            or severity not in counts
            or not isinstance(message, str)
            or not message
            or (
                recovery is not None
                and (
                    not isinstance(recovery, dict)
                    or not isinstance(recovery.get("suggestedCommand"), str)
                    or not recovery["suggestedCommand"]
                )
            )
        ):
            normalized["contract_valid"] = False
            return normalized, None, None
        counts[severity] += 1
    not_initialized = all(
        check["severity"] == "blocking"
        and isinstance(check.get("recovery"), dict)
        and check["recovery"].get("suggestedCommand") == "sorage init"
        for check in checks
    )
    expected_exit_code = 1 if counts["blocking"] else 0
    if probe.get("timed_out") or probe.get("exit_code") != expected_exit_code:
        normalized["contract_valid"] = False
        return normalized, None, None
    normalized["contract_valid"] = True
    normalized["result"] = {
        "check_count": len(checks),
        "ok_count": counts["ok"],
        "warning_count": counts["warning"],
        "blocking_count": counts["blocking"],
    }
    return normalized, not not_initialized, counts["blocking"]


def valid_sorage_project_slug(value: Any) -> bool:
    return bool(
        isinstance(value, str)
        and value
        and value == value.lower()
        and not value.startswith("-")
        and not value.endswith("-")
        and all(character == "-" or character.isalnum() for character in value)
    )


def normalize_sorage_project_resolution(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized, data = sorage_envelope_data(probe)
    if data is None or not probe.get("ok"):
        if data is not None:
            normalized["contract_valid"] = False
        return normalized, None
    kind = data.get("kind")
    if kind == "unregistered_workspace":
        normalized["contract_valid"] = True
        normalized["result"] = {"kind": kind}
        return normalized, normalized["result"]
    if kind != "registered_project":
        normalized["contract_valid"] = False
        return normalized, None
    project = data.get("project")
    binding = data.get("binding")
    if not isinstance(project, dict) or not isinstance(binding, dict):
        normalized["contract_valid"] = False
        return normalized, None
    slug = project.get("slug")
    project_status = project.get("status")
    binding_kind = binding.get("bindingKind")
    if (
        not valid_sorage_project_slug(slug)
        or not isinstance(project_status, str)
        or project_status not in {"active", "archived"}
        or not isinstance(binding_kind, str)
        or binding_kind not in {"git_repository", "directory"}
    ):
        normalized["contract_valid"] = False
        return normalized, None
    result = {
        "kind": kind,
        "project_slug": slug,
        "project_status": project_status,
        "binding_kind": binding_kind,
    }
    normalized["contract_valid"] = True
    normalized["result"] = result
    return normalized, result


def skill_root_symlinked(root: Path) -> bool:
    try:
        anchor = Path(os.path.commonpath((Path.home(), root)))
        relative = root.relative_to(anchor)
    except (ValueError, OSError):
        return True
    current = anchor
    if current.is_symlink():
        return True
    for part in relative.parts:
        if part == "..":
            current = current.parent
            continue
        if part == ".":
            continue
        current = current / part
        if current.is_symlink():
            return True
    return False


def safe_skill_file_state(directory: Path, relative_path: str) -> tuple[bool, bool]:
    if skill_root_symlinked(directory.parent):
        return False, True
    current = directory
    if current.is_symlink():
        return False, True
    for part in Path(relative_path).parts:
        current = current / part
        if current.is_symlink():
            return False, True
    return current.is_file(), False


def safe_managed_file_state(path: Path, boundary: Path) -> tuple[bool, bool]:
    try:
        relative = path.relative_to(boundary)
    except ValueError:
        return False, True
    current = boundary
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return False, True
    return current.is_file(), False


def managed_directory_tree_symlinked(path: Path, boundary: Path) -> bool:
    _, symlinked = safe_managed_file_state(path, boundary)
    if symlinked:
        return True
    if not path.is_dir():
        return False
    try:
        for root, directories, files in os.walk(path, followlinks=False):
            root_path = Path(root)
            if any((root_path / name).is_symlink() for name in directories + files):
                return True
    except OSError:
        return True
    return False


def backup_roots() -> dict[str, str]:
    base = Path.home() / ".aquarium" / "backups"
    return {
        "skills": str(base / "skills"),
        "plugins": str(base / "plugins"),
    }


def resolve_host_profile(explicit_host: str | None = None) -> str:
    if explicit_host is not None:
        if explicit_host not in SUPPORTED_HOSTS:
            raise InspectionError(
                "invalid_arguments",
                f"--host must be one of {', '.join(SUPPORTED_HOSTS)}",
            )
        return explicit_host
    env_hosts: list[str] = []
    if os.environ.get("CODEX_HOME", "").strip():
        env_hosts.append("codex")
    if os.environ.get("CLAUDE_CONFIG_DIR", "").strip():
        env_hosts.append("claude")
    if len(env_hosts) == 1:
        return env_hosts[0]
    home = Path.home()
    found_markers: list[str] = []
    for candidate_host, marker in (
        ("agy", home / ".gemini" / "config"),
        ("claude", home / ".claude"),
        ("codex", home / ".codex"),
        ("zcode", home / ".zcode"),
    ):
        try:
            if marker.exists():
                found_markers.append(candidate_host)
        except OSError:
            continue
    if len(found_markers) == 1:
        return found_markers[0]
    return "codex"


def effective_claude_config_dir() -> Path:
    raw = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    root = Path(raw).expanduser() if raw else Path.home() / ".claude"
    return root if root.is_absolute() else Path.cwd() / root


def effective_claude_json_path() -> Path:
    raw = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    if raw:
        return effective_claude_config_dir() / ".claude.json"
    return Path.home() / ".claude.json"


def effective_zcode_storage_dir() -> Path:
    raw = os.environ.get("ZCODE_STORAGE_DIR", "").strip()
    root = Path(raw).expanduser() if raw else Path.home() / ".zcode"
    return root if root.is_absolute() else Path.cwd() / root


def effective_zcode_cli_dir(storage_dir: Path | None = None) -> Path:
    base = storage_dir if storage_dir is not None else effective_zcode_storage_dir()
    return base if base.name == "cli" else base / "cli"


def effective_zcode_config_path(storage_dir: Path | None = None) -> Path:
    return effective_zcode_cli_dir(storage_dir) / "config.json"


def effective_zcode_plugins_dir(storage_dir: Path | None = None) -> Path:
    return effective_zcode_cli_dir(storage_dir) / "plugins"


def inspect_zcode_legacy_orphans(
    storage_dir: Path | None = None,
) -> dict[str, Any]:
    plugins_dir = effective_zcode_plugins_dir(storage_dir)
    orphans: list[dict[str, str]] = []

    marketplace_dir = plugins_dir / "marketplaces" / "aquarium-for-glm"
    if marketplace_dir.exists() or marketplace_dir.is_symlink():
        orphans.append({"kind": "marketplace_dir", "path": str(marketplace_dir)})

    cache_dir = plugins_dir / "cache" / "aquarium-for-glm"
    if cache_dir.exists() or cache_dir.is_symlink():
        orphans.append({"kind": "cache_dir", "path": str(cache_dir)})

    known_path = plugins_dir / "known_marketplaces.json"
    if (
        not skill_root_symlinked(plugins_dir)
        and not known_path.is_symlink()
        and known_path.is_file()
    ):
        try:
            known_doc = json.loads(known_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            known_doc = None
        if isinstance(known_doc, dict):
            marketplaces = (
                known_doc.get("marketplaces")
                if isinstance(known_doc.get("marketplaces"), dict)
                else known_doc
            )
            if isinstance(marketplaces, dict):
                for key in sorted(marketplaces):
                    if "aquarium-for-glm" in str(key):
                        orphans.append(
                            {
                                "kind": "known_marketplace_entry",
                                "path": str(known_path),
                                "key": str(key),
                            }
                        )

    installed_path = plugins_dir / "installed_plugins.json"
    if (
        not skill_root_symlinked(plugins_dir)
        and not installed_path.is_symlink()
        and installed_path.is_file()
    ):
        try:
            installed_doc = json.loads(installed_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            installed_doc = None
        if isinstance(installed_doc, dict):
            plugins_map = (
                installed_doc.get("plugins")
                if isinstance(installed_doc.get("plugins"), dict)
                else installed_doc
            )
            if isinstance(plugins_map, dict):
                for key in sorted(plugins_map):
                    if "aquarium-for-glm" in str(key):
                        orphans.append(
                            {
                                "kind": "installed_plugin_entry",
                                "path": str(installed_path),
                                "key": str(key),
                            }
                        )
        elif isinstance(installed_doc, list):
            for item in installed_doc:
                if isinstance(item, str) and "aquarium-for-glm" in item:
                    orphans.append(
                        {
                            "kind": "installed_plugin_entry",
                            "path": str(installed_path),
                            "key": item,
                        }
                    )
                elif isinstance(item, dict):
                    item_id = str(item.get("id") or item.get("name") or "")
                    item_mkt = str(item.get("marketplace") or "")
                    if "aquarium-for-glm" in item_id or "aquarium-for-glm" in item_mkt:
                        orphans.append(
                            {
                                "kind": "installed_plugin_entry",
                                "path": str(installed_path),
                                "key": item_id or item_mkt,
                            }
                        )

    migration_commands = (
        [
            "zcode plugins uninstall aquarium@aquarium-for-glm --force",
            "zcode plugins marketplace remove aquarium-for-glm",
            "zcode plugins marketplace add <repo-root>",
            "zcode plugins install aquarium@root-kernel",
        ]
        if orphans
        else []
    )
    return {
        "host": "zcode",
        "plugins_dir": str(plugins_dir),
        "status": "degraded" if orphans else "clean",
        "reason": "legacy_aquarium_for_glm_present" if orphans else None,
        "orphans": orphans,
        "migration_commands": migration_commands,
    }


def inspect_zcode_hook_trust(repository: Path) -> dict[str, Any]:
    workspace_configs = (
        repository / ".zcode" / "config.json",
        repository / "zcode.json",
    )
    workspace_hooks_present = False
    hook_config_paths: list[str] = []
    for cfg_path in workspace_configs:
        present, symlinked = safe_managed_file_state(cfg_path, repository)
        if symlinked:
            return {
                "host": "zcode",
                "status": "unverifiable",
                "reason": "project_configuration_symlinked",
                "workspace_hooks_present": None,
                "trust_file": None,
            }
        if not present:
            continue
        try:
            doc = json.loads(cfg_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            return {
                "host": "zcode",
                "status": "unverifiable",
                "reason": "invalid_json",
                "workspace_hooks_present": None,
                "trust_file": None,
            }
        if isinstance(doc, dict) and doc.get("hooks"):
            workspace_hooks_present = True
            hook_config_paths.append(str(cfg_path))

    if not workspace_hooks_present:
        return {
            "host": "zcode",
            "status": "not_applicable",
            "reason": "no_workspace_hooks",
            "workspace_hooks_present": False,
            "trust_file": None,
        }

    # zcode.cjs resolves workspace-hook-trust-v1.json from ~/.zcode/cli/config.json storage.dir,
    # ignoring ZCODE_STORAGE_DIR; read JSON directly without invoking `zcode hooks trust`.
    storage_root = Path.home() / ".zcode"
    user_config_path = storage_root / "cli" / "config.json"
    if (
        not skill_root_symlinked(user_config_path.parent)
        and not user_config_path.is_symlink()
        and user_config_path.is_file()
    ):
        try:
            user_doc = json.loads(user_config_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            user_doc = None
        if isinstance(user_doc, dict):
            storage_block = user_doc.get("storage")
            if isinstance(storage_block, dict):
                raw_dir = storage_block.get("dir")
                if isinstance(raw_dir, str) and raw_dir.strip():
                    candidate_root = Path(raw_dir.strip()).expanduser()
                    storage_root = (
                        candidate_root
                        if candidate_root.is_absolute()
                        else (Path.home() / candidate_root)
                    )

    trust_path = storage_root / "security" / "workspace-hook-trust-v1.json"
    if skill_root_symlinked(trust_path.parent) or trust_path.is_symlink():
        return {
            "host": "zcode",
            "status": "unsafe",
            "reason": "trust_file_symlinked",
            "workspace_hooks_present": True,
            "hook_config_paths": hook_config_paths,
            "trust_file": str(trust_path),
        }
    if not trust_path.exists():
        return {
            "host": "zcode",
            "status": "missing",
            "reason": "trust_store_not_found",
            "workspace_hooks_present": True,
            "hook_config_paths": hook_config_paths,
            "trust_file": str(trust_path),
        }
    if not trust_path.is_file():
        return {
            "host": "zcode",
            "status": "unsafe",
            "reason": "trust_file_not_regular_file",
            "workspace_hooks_present": True,
            "hook_config_paths": hook_config_paths,
            "trust_file": str(trust_path),
        }
    try:
        trust_doc = json.loads(trust_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return {
            "host": "zcode",
            "status": "unverifiable",
            "reason": "invalid_json",
            "workspace_hooks_present": True,
            "hook_config_paths": hook_config_paths,
            "trust_file": str(trust_path),
        }
    if not isinstance(trust_doc, dict):
        return {
            "host": "zcode",
            "status": "unverifiable",
            "reason": "invalid_trust_store",
            "workspace_hooks_present": True,
            "hook_config_paths": hook_config_paths,
            "trust_file": str(trust_path),
        }
    entries = (
        trust_doc.get("records")
        if isinstance(trust_doc.get("records"), (list, dict))
        else trust_doc.get("workspaces")
    )
    entry_count = len(entries) if isinstance(entries, (dict, list)) else 0
    workspace_trusted: bool | None = None
    try:
        repo_canonical = str(repository.resolve())
    except OSError:
        repo_canonical = str(repository)
    repo_raw = str(repository)
    if isinstance(entries, dict):
        matched = False
        for ws_key, ws_val in entries.items():
            if not isinstance(ws_key, str):
                continue
            try:
                key_canonical = str(Path(ws_key).expanduser().resolve())
            except OSError:
                key_canonical = ws_key
            if key_canonical == repo_canonical or ws_key == repo_raw:
                if isinstance(ws_val, dict) and "trusted" in ws_val:
                    matched = bool(ws_val.get("trusted"))
                else:
                    matched = True
                break
        workspace_trusted = matched
    elif isinstance(entries, list):
        matched = False
        for rec in entries:
            if not isinstance(rec, dict):
                continue
            ws_candidate = (
                rec.get("workspacePath")
                or rec.get("workspace")
                or rec.get("path")
                or rec.get("root")
            )
            if not isinstance(ws_candidate, str):
                continue
            try:
                rec_canonical = str(Path(ws_candidate).expanduser().resolve())
            except OSError:
                rec_canonical = ws_candidate
            if rec_canonical == repo_canonical or ws_candidate == repo_raw:
                matched = bool(rec.get("trusted", True))
                break
        workspace_trusted = matched
    return {
        "host": "zcode",
        "status": "present",
        "workspace_hooks_present": True,
        "hook_config_paths": hook_config_paths,
        "trust_file": str(trust_path),
        "entry_count": entry_count,
        "workspace_trusted": workspace_trusted,
    }


def inspect_claude_skill_links() -> dict[str, Any]:
    skills_dir = effective_claude_config_dir() / "skills"
    canonical_root = Path.home() / ".agents" / "skills"
    backup_root = Path.home() / ".aquarium" / "backups" / "skills"
    skills: dict[str, dict[str, Any]] = {}
    for name in CANONICAL_TRUSTED_SKILLS:
        link_path = skills_dir / name
        canonical_path = canonical_root / name
        expected_target = str(canonical_path)
        raw_target: str | None = None
        is_abs: bool | None = None
        if link_path.is_symlink():
            try:
                raw_target = os.readlink(link_path)
            except OSError:
                raw_target = None
            if raw_target is None:
                state = "broken_symlink"
            else:
                is_abs = os.path.isabs(raw_target)
                if not is_abs:
                    state = "relative_symlink"
                elif os.path.normpath(raw_target) != os.path.normpath(expected_target):
                    state = "wrong_target_symlink"
                elif not Path(raw_target).is_dir():
                    state = "broken_symlink"
                else:
                    state = "linked"
        elif link_path.exists():
            state = "regular_copy"
        elif (
            name in OPTIONAL_CANONICAL_SKILLS
            and not canonical_path.exists()
            and not canonical_path.is_symlink()
        ):
            state = "not_installed"
        else:
            state = "missing"
        skills[name] = {
            "path": str(link_path),
            "expected_target": expected_target,
            "raw_target": raw_target,
            "is_absolute": is_abs,
            "state": state,
            "backup_destination": str(backup_root),
        }
    active_states = [
        entry["state"] for entry in skills.values() if entry["state"] != "not_installed"
    ]
    if active_states and all(state == "linked" for state in active_states):
        status = "configured"
    elif active_states and all(state == "missing" for state in active_states):
        status = "missing"
    else:
        status = "degraded"
    return {
        "host": "claude",
        "skills_dir": str(skills_dir),
        "canonical_root": str(canonical_root),
        "backup_root": str(backup_root),
        "status": status,
        "skills": skills,
    }


def inspect_codex_hooks_feature(codex_home: Path | None = None) -> dict[str, Any]:
    if codex_home is None:
        raw_home = os.environ.get("CODEX_HOME", "").strip()
        try:
            home = Path(raw_home).expanduser() if raw_home else Path.home() / ".codex"
            if not home.is_absolute():
                home = Path.cwd() / home
        except (OSError, ValueError, RuntimeError):
            return {
                "status": "unverifiable",
                "reason": "home_resolution_failed",
                "value": None,
                "key": None,
                "deprecated_key_present": False,
            }
    else:
        home = codex_home
    config_path = home / "config.toml"
    if skill_root_symlinked(home) or config_path.is_symlink():
        return {
            "status": "unsafe",
            "reason": "configuration_symlinked",
            "config_path": str(config_path),
            "value": None,
            "key": None,
            "deprecated_key_present": False,
        }
    if not config_path.exists():
        return {
            "status": "config_missing",
            "config_path": str(config_path),
            "value": None,
            "key": None,
            "deprecated_key_present": False,
        }
    if not config_path.is_file():
        return {
            "status": "unsafe",
            "reason": "configuration_not_regular_file",
            "config_path": str(config_path),
            "value": None,
            "key": None,
            "deprecated_key_present": False,
        }
    try:
        data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        return {
            "status": "unverifiable",
            "reason": "invalid_toml",
            "config_path": str(config_path),
            "value": None,
            "key": None,
            "deprecated_key_present": False,
        }
    features = data.get("features")
    if not isinstance(features, dict):
        return {
            "status": "omitted",
            "config_path": str(config_path),
            "value": None,
            "key": None,
            "deprecated_key_present": False,
        }
    deprecated_present = "codex_hooks" in features
    legacy_value = (
        features.get("codex_hooks")
        if isinstance(features.get("codex_hooks"), bool)
        else None
    )
    if "hooks" in features:
        hooks_value = features["hooks"]
        if not isinstance(hooks_value, bool):
            return {
                "status": "degraded",
                "reason": "invalid_hooks_value",
                "config_path": str(config_path),
                "value": None,
                "key": "hooks",
                "deprecated_key_present": deprecated_present,
            }
        return {
            "status": "enabled" if hooks_value else "disabled",
            "config_path": str(config_path),
            "value": hooks_value,
            "key": "hooks",
            "deprecated_key_present": deprecated_present,
            **(
                {"legacy_value": legacy_value}
                if deprecated_present and legacy_value is not None
                else {}
            ),
        }
    if deprecated_present:
        return {
            "status": "deprecated_key_only",
            "reason": "deprecated_codex_hooks_key",
            "config_path": str(config_path),
            "value": None,
            "legacy_value": legacy_value,
            "key": "codex_hooks",
            "deprecated_key_present": True,
        }
    return {
        "status": "omitted",
        "config_path": str(config_path),
        "value": None,
        "key": None,
        "deprecated_key_present": False,
    }


def detect_sibling_dir_shadowing(root: Path, target_name: str) -> list[dict[str, str]]:
    if skill_root_symlinked(root):
        return []
    collisions: list[dict[str, str]] = []
    try:
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        return []
    try:
        with os.scandir(root_fd) as entries:
            for entry in entries:
                if not entry.name.startswith(".") or entry.name in {".", ".."}:
                    continue
                try:
                    mode = entry.stat(follow_symlinks=False).st_mode
                except OSError:
                    continue
                if not stat.S_ISDIR(mode):
                    continue
                try:
                    child_fd = os.open(
                        entry.name,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=root_fd,
                    )
                except OSError:
                    continue
                try:
                    try:
                        skill_fd = os.open(
                            "SKILL.md",
                            os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                            dir_fd=child_fd,
                        )
                    except OSError:
                        continue
                    with os.fdopen(skill_fd, "rb") as stream:
                        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                            continue
                        content = stream.read(262_144).decode("utf-8", errors="strict")
                except (OSError, UnicodeError):
                    continue
                finally:
                    os.close(child_fd)
                if frontmatter_name_from_text(content) == target_name:
                    collisions.append(
                        {
                            "path": str(root / entry.name),
                            "name": target_name,
                            "root": str(root),
                        }
                    )
    except OSError:
        return []
    finally:
        os.close(root_fd)
    return sorted(collisions, key=lambda item: item["path"])


def inspect_agent_skill(
    name: str,
    required_files: tuple[str, ...],
    roots: tuple[Path, ...] | None = None,
) -> dict[str, Any]:
    scanned_roots = list(roots) if roots is not None else skill_roots()
    installations: list[dict[str, Any]] = []
    shadowed: list[str] = []
    for root in scanned_roots:
        for collision in detect_sibling_dir_shadowing(root, name):
            if collision["path"] not in shadowed:
                shadowed.append(collision["path"])
        directory = root / name
        if skill_root_symlinked(root):
            installations.append(
                {
                    "path": str(directory),
                    "symlinked": True,
                    "frontmatter_valid": False,
                    "files": [
                        {
                            "path": relative_path,
                            "present": False,
                            "symlinked": True,
                            "sha256": None,
                        }
                        for relative_path in required_files
                    ],
                }
            )
            continue
        if not directory.exists() and not directory.is_symlink():
            continue
        files = []
        for relative_path in required_files:
            path = directory / relative_path
            present, symlinked = safe_skill_file_state(directory, relative_path)
            files.append(
                {
                    "path": relative_path,
                    "present": present,
                    "symlinked": symlinked,
                    "sha256": file_sha256(path) if present else None,
                }
            )
        skill_entry = next(entry for entry in files if entry["path"] == "SKILL.md")
        skill_path = directory / "SKILL.md"
        installations.append(
            {
                "path": str(directory),
                "symlinked": any(entry["symlinked"] for entry in files),
                "frontmatter_valid": bool(skill_entry["present"])
                and frontmatter_name(skill_path) == name,
                "files": files,
            }
        )
    if shadowed:
        status = "degraded"
    elif not installations:
        status = "missing"
    elif (
        len(installations) == 1
        and not installations[0]["symlinked"]
        and installations[0]["frontmatter_valid"]
        and all(entry["present"] for entry in installations[0]["files"])
        and not any(entry["symlinked"] for entry in installations[0]["files"])
    ):
        status = "configured"
    else:
        status = "degraded"
    result: dict[str, Any] = {
        "status": status,
        "present": bool(installations),
        "duplicate": len(installations) > 1,
        "installations": installations,
        "shadowed_by_sibling_dirs": sorted(shadowed),
    }
    if shadowed:
        result["reason"] = "shadowed_by_sibling_dir"
    return result


def inspect_sanho_skill() -> dict[str, Any]:
    return inspect_agent_skill("use-sanho", SANHO_SKILL_FILES)


def agent_skill_ready(agent_skill: dict[str, Any]) -> bool:
    if agent_skill.get("verification_scope") == "presence_only":
        return agent_skill.get("present") is True
    return agent_skill.get("status") == "configured"


def podway_runtime_error_details(code, details):
    if not isinstance(details, dict):
        return None
    if code == "LEGACY_RUNTIME_STATE_UNSUPPORTED":
        schema = details.get("schema")
        schema_max = (
            {
                "podway.legacy-runtime-state-unsupported-details/v2": 15,
                "podway.legacy-runtime-state-unsupported-details/v3": 16,
                "podway.legacy-runtime-state-unsupported-details/v4": 17,
            }.get(schema)
            if isinstance(schema, str)
            else None
        )
        version = details.get("store_schema_version")
        markers = details.get("markers")
        valid = (
            schema_max is not None
            and "store_schema_version" in details
            and (version is None or type(version) is int and 1 <= version <= schema_max)
            and isinstance(markers, list)
            and all(isinstance(marker, str) for marker in markers)
            and len(set(markers)) == len(markers)
            and set(markers)
            <= {
                "reset.marker",
                "workspace-removal.marker",
                "mode-switch.json",
                "development-v2.marker",
            }
            and isinstance(details.get("recovery"), dict)
        )
        return details if valid else None
    if code == "WORKSPACE_CONTRACT_MISMATCH":
        version = details.get("actual_product_version")
        valid = (
            details.get("schema") == "podway.workspace-contract-mismatch-details/v2"
            and "actual_product_version" in details
            and (
                version is None
                or isinstance(version, str)
                and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version)
            )
            and all(
                isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
                for digest in (
                    details.get("expected_contract_manifest_digest"),
                    details.get("actual_contract_manifest_digest"),
                )
            )
            and isinstance(details.get("recovery"), dict)
        )
        return details if valid else None
    return details


def normalize_podway_envelope(
    probe: dict[str, Any],
    command: str,
    result_schemas: tuple[str, ...] = (),
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    if not isinstance(envelope, dict):
        return normalized, None
    schema = envelope.get("schema")
    if schema == "podway.error/v2":
        normalized["ok"] = False
        code = envelope.get("code")
        if code in {
            "SESSION_NOT_FOUND",
            "LEGACY_RUNTIME_STATE_UNSUPPORTED",
            "WORKSPACE_CONTRACT_MISMATCH",
            "WORKSPACE_SCHEMA_UNSUPPORTED",
            "WORKSPACE_STATE_UNREADABLE",
            "WORKSPACE_CONFIG_INVALID",
            "WORKSPACE_NOT_INITIALIZED",
            "WORKSPACE_ID_CONFLICT",
            "WORKSPACE_UUID_MISMATCH",
            "WORKSPACE_BUSY",
            "WORKSPACE_MAINTENANCE",
            "WORKSPACE_PATH_UNSAFE",
            "COMMAND_RETIRED",
            "CRITERION_CITATION_INVALID",
            "REQUEST_INVALID",
        }:
            normalized["error_code"] = code
        else:
            normalized["error_code"] = "unrecognized_podway_error"
        normalized["output_schema"] = schema
        if code in {
            "WORKSPACE_CONTRACT_MISMATCH",
            "LEGACY_RUNTIME_STATE_UNSUPPORTED",
            "CRITERION_CITATION_INVALID",
        }:
            details = podway_runtime_error_details(code, envelope.get("details"))
            if details is not None:
                normalized["native_details"] = details
        return normalized, None
    if schema != "podway.output/v4":
        normalized["ok"] = False
        normalized["error_code"] = "unexpected_output_schema"
        return normalized, None
    normalized["output_schema"] = schema
    if envelope.get("command") != command:
        normalized["ok"] = False
        normalized["error_code"] = "unexpected_command"
        return normalized, None
    payload = envelope.get("result")
    if not isinstance(payload, dict):
        normalized["ok"] = False
        normalized["error_code"] = "invalid_result"
        return normalized, None
    result_schema = payload.get("schema")
    if result_schemas and result_schema not in result_schemas:
        normalized["ok"] = False
        normalized["error_code"] = "unexpected_result_schema"
        return normalized, None
    if isinstance(result_schema, str):
        normalized["result_schema"] = result_schema
    return normalized, payload


def normalize_podway_identity(
    probe: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized, identity = normalize_podway_envelope(
        probe, "version", ("podway.version-result/v2",)
    )
    if identity is None or not normalized["ok"]:
        return normalized, None
    source = identity.get("source_commit")
    valid = bool(
        set(identity)
        == {
            "schema",
            "product",
            "version",
            "target",
            "build_identity",
            "source_commit",
            "contract_manifest_schema",
            "contract_manifest_digest",
        }
        and identity.get("product") == "podway"
        and isinstance(identity.get("version"), str)
        and len(identity["version"]) <= 64
        and supported_podway_version(identity["version"])
        and identity.get("target") == "aarch64-apple-darwin"
        and identity.get("contract_manifest_schema") == "podway.contract-manifest/v2"
        and all(
            isinstance(identity.get(field), str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", identity[field])
            for field in ("build_identity", "contract_manifest_digest")
        )
        and (source is None or isinstance(source, str) and 1 <= len(source) <= 64)
    )
    if not valid:
        normalized["ok"] = False
        normalized["error_code"] = "invalid_podway_identity"
        return normalized, None
    return normalized, identity


def inspect_sanho(
    repository: Path,
    timeout_seconds: float,
    agent_skill: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = base_tool("sanho")
    tool["version_supported"] = False
    tool["agent_skill"] = (
        agent_skill if agent_skill is not None else inspect_sanho_skill()
    )
    tool["configuration"] = [
        configuration_entry(repository, ".sanho.json", timeout_seconds),
        configuration_entry(repository, ".sanho_base.json", timeout_seconds),
    ]
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        return tool
    version_probe = json_probe(
        [tool["executable"], "version", "--json"], repository, timeout_seconds
    )
    tool["probes"]["version"] = normalized_probe(version_probe)
    tool["version"] = version_from_probe(version_probe)
    tool["version_supported"] = supported_sanho_version(tool["version"])
    if not version_probe["ok"] or not tool["version_supported"]:
        tool["status"] = "degraded"
    if any(entry["symlinked"] for entry in tool["configuration"]):
        tool["probes"]["status"] = skipped_probe("configuration_symlinked")
        tool["probes"]["doctor"] = skipped_probe("configuration_symlinked")
        tool["status"] = "degraded"
        return tool
    if not tool["configuration"][0]["present"]:
        tool["probes"]["status"] = skipped_probe("configuration_missing")
        tool["probes"]["doctor"] = skipped_probe("configuration_missing")
        return tool
    status_probe = json_probe(
        [tool["executable"], "status", "--json"], repository, timeout_seconds
    )
    doctor_probe = json_probe(
        [tool["executable"], "doctor", "--json"], repository, timeout_seconds
    )
    normalized_status = normalize_sanho_status(status_probe)
    normalized_doctor = normalize_sanho_doctor(doctor_probe)
    tool["probes"].update({"status": normalized_status, "doctor": normalized_doctor})
    doctor_result = normalized_doctor.get("result")
    no_doctor_warnings = (
        isinstance(doctor_result, dict) and doctor_result.get("warnings") == 0
    )
    tool["status"] = (
        "configured"
        if version_probe["ok"]
        and tool["version_supported"]
        and normalized_status["ok"]
        and normalized_doctor["ok"]
        and normalized_status.get("contract_valid") is True
        and normalized_doctor.get("contract_valid") is True
        and no_doctor_warnings
        else "degraded"
    )
    return tool


def valid_dolgorae_envelope(
    probe: dict[str, Any], raw_probe: dict[str, Any], command: str
) -> bool:
    envelope = probe.get("result")
    return bool(
        probe["ok"]
        and not raw_probe["stderr"]
        and isinstance(envelope, dict)
        and set(envelope)
        == {"schema_version", "ok", "command", "invocation_id", "data"}
        and type(envelope.get("schema_version")) is int
        and envelope["schema_version"] == 2
        and envelope.get("ok") is True
        and envelope.get("command") == command
        and isinstance(envelope.get("invocation_id"), str)
        and DOLGORAE_INVOCATION_ID_RE.fullmatch(envelope["invocation_id"])
    )


def dolgorae_capabilities_compatible(data: Any, version: str) -> bool:
    if not isinstance(data, dict):
        return False
    protocol_fields = (
        "machine_protocol_version",
        "event_protocol_version",
        "rpc_protocol_version",
        "timeline_protocol_version",
        "event_projection_version",
        "grpc_error_detail_version",
    )
    credential = data.get("controller_credential")
    bounds = data.get("artifact_bounds")
    lanes = data.get("lane_capabilities")
    shared = lanes.get("shared_readonly") if isinstance(lanes, dict) else None
    features = data.get("features")
    interactions = data.get("interactions")
    required_features = (
        "controller_binding",
        "operator_capability",
        "operator_controller_reset",
        "profile_diagnostics",
        "profile_membership_repair",
        "profile_server_migration",
        "worker_controller_revalidation",
    )
    return bool(
        data.get("dolgorae_version") == version
        and all(
            type(data.get(field)) is int and data[field] == 1
            for field in protocol_fields
        )
        and type(data.get("minimum_rpc_client_version")) is int
        and data.get("minimum_rpc_client_version") == 1
        and isinstance(data.get("maximum_rpc_client_version"), int)
        and not isinstance(data["maximum_rpc_client_version"], bool)
        and data["maximum_rpc_client_version"] >= 1
        and isinstance(data.get("rpc_descriptor_sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", data["rpc_descriptor_sha256"])
        and data.get("controller_carrier_root") == "home/.dolgorae/controller-carriers"
        and isinstance(data.get("supported_transports"), list)
        and "machine_cli" in data["supported_transports"]
        and data.get("profile_launch_mode") == "dolgorae_owned_direct_executable"
        and isinstance(data.get("control_modes"), list)
        and "managed_agent" in data["control_modes"]
        and isinstance(data.get("execution_lanes"), list)
        and "shared_readonly" in data["execution_lanes"]
        and isinstance(shared, dict)
        and shared.get("writer_support") is False
        and shared.get("codex_mode") == "plan"
        and shared.get("command_execution") == "bounded_best_effort"
        and isinstance(credential, dict)
        and credential.get("schema_id")
        == "https://dolgorae.local/schema/controller-credential/v1"
        and type(credential.get("schema_version")) is int
        and credential.get("schema_version") == 1
        and isinstance(credential.get("schema_sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", credential["schema_sha256"])
        and type(credential.get("capability_byte_length")) is int
        and credential.get("capability_byte_length") == 32
        and credential.get("capability_encoding") == "base64url_no_padding"
        and credential.get("same_uid") is True
        and credential.get("regular_file") is True
        and credential.get("symlinks") == "forbidden"
        and credential.get("create_exclusive") is True
        and type(credential.get("maximum_file_bytes")) is int
        and credential.get("maximum_file_bytes") == 4096
        and credential.get("client_descendant_pattern") == "<client>/<installation-id>/"
        and credential.get("normalized_principal")
        == "kind+subject_id_else_kind+instance_id"
        and type(credential.get("initial_generation")) is int
        and credential.get("initial_generation") == 1
        and isinstance(credential.get("accepted_kinds"), list)
        and "workflow_orchestrator" in credential["accepted_kinds"]
        and isinstance(bounds, dict)
        and bounds.get("digest") == "sha256"
        and bounds.get("exact_byte_length") is True
        and all(
            isinstance(bounds.get(field), int)
            and not isinstance(bounds[field], bool)
            and bounds[field] > 0
            for field in (
                "maximum_artifact_bytes",
                "maximum_chunk_bytes",
                "maximum_inline_response_bytes",
            )
        )
        and isinstance(bounds.get("visibility_classes"), list)
        and {"observer", "controller_only"}.issubset(bounds["visibility_classes"])
        and isinstance(features, dict)
        and all(features.get(field) is True for field in required_features)
        and isinstance(interactions, dict)
        and all(
            isinstance(interactions.get(field), int)
            and not isinstance(interactions[field], bool)
            and interactions[field] > 0
            for field in ("maximum_response_bytes", "maximum_safe_payload_bytes")
        )
    )


def is_arm64_macho(path: Path) -> bool:
    try:
        with path.open("rb") as executable:
            header = executable.read(16)
            return bool(
                header[:8] == b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01"
                and header[12:16] == b"\x02\x00\x00\x00"
            )
    except OSError:
        return False


def inspect_dolgorae(
    repository: Path,
    timeout_seconds: float,
) -> dict[str, Any]:
    discovered = shutil.which("dolgorae")
    tool = base_tool("dolgorae")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["symlinked"] = bool(discovered and Path(discovered).is_symlink())
    tool["regular_file"] = False
    tool["safe_location"] = False
    tool["arm64_macho"] = False
    tool["executable_sha256"] = None
    tool["file_identity"] = None
    tool["identity_stable"] = False
    tool["capability_sha256"] = None
    tool["capabilities_compatible"] = False
    if not discovered:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["capabilities"] = skipped_probe("executable_missing")
        return tool

    executable = Path(discovered)
    try:
        executable_stat = executable.stat()
        tool["regular_file"] = stat.S_ISREG(executable_stat.st_mode)
        resolved_executable = executable.resolve()
        home = Path.home().resolve()
        tool["safe_location"] = bool(
            executable.is_absolute()
            and not resolved_executable.is_relative_to(home / ".aquarium")
            and not resolved_executable.is_relative_to(home / ".aquarium-dev")
        )
        if (
            not tool["symlinked"]
            and tool["regular_file"]
            and tool["safe_location"]
            and os.access(executable, os.X_OK)
        ):
            digest = hashlib.sha256(executable.read_bytes()).hexdigest()
            tool["executable_sha256"] = digest
            tool["arm64_macho"] = is_arm64_macho(executable)
            tool["file_identity"] = {
                "device": executable_stat.st_dev,
                "inode": executable_stat.st_ino,
            }
    except OSError:
        pass

    if (
        tool["symlinked"]
        or not tool["regular_file"]
        or not tool["safe_location"]
        or not os.access(executable, os.X_OK)
    ):
        tool["probes"]["version"] = skipped_probe("executable_unsafe")
        tool["probes"]["capabilities"] = skipped_probe("executable_unsafe")
        tool["status"] = "degraded"
        return tool

    raw_version_probe = run_command(
        [str(executable.resolve()), "version", "--json"], repository, timeout_seconds
    )
    version_probe = parse_json_probe(raw_version_probe)
    normalized_probe_result = normalized_probe(version_probe)
    version_result = version_probe.get("result")
    valid_envelope = bool(
        version_probe["ok"]
        and not raw_version_probe["stderr"]
        and isinstance(version_result, dict)
        and set(version_result) == {"name", "version"}
        and version_result.get("name") == "dolgorae"
        and isinstance(version_result.get("version"), str)
        and re.fullmatch(
            rf"v{CANONICAL_NUMERIC_COMPONENT}\.{CANONICAL_NUMERIC_COMPONENT}"
            rf"\.{CANONICAL_NUMERIC_COMPONENT}(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
            r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
            version_result["version"],
        )
    )
    if valid_envelope:
        tool["version"] = version_result["version"].removeprefix("v")
    if not valid_envelope:
        normalized_probe_result["ok"] = False
        if "error_code" not in normalized_probe_result:
            normalized_probe_result["error_code"] = "unexpected_version_envelope"
    tool["probes"]["version"] = normalized_probe_result
    tool["version_supported"] = supported_dolgorae_version(tool["version"])

    raw_capabilities_probe = run_command(
        [str(executable.resolve()), "runtime", "capabilities"],
        repository,
        timeout_seconds,
    )
    capabilities_probe = parse_json_probe(raw_capabilities_probe)
    normalized_capabilities = normalized_probe(capabilities_probe)
    capability_envelope = capabilities_probe.get("result")
    capability_data = (
        capability_envelope.get("data")
        if isinstance(capability_envelope, dict)
        else None
    )
    valid_capabilities_envelope = valid_dolgorae_envelope(
        capabilities_probe, raw_capabilities_probe, "runtime.capabilities"
    )
    valid_capabilities = bool(
        tool["version"]
        and valid_capabilities_envelope
        and dolgorae_capabilities_compatible(capability_data, tool["version"])
    )
    if valid_capabilities:
        canonical = (
            json.dumps(capability_data, sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
            + b"\n"
        )
        tool["capability_sha256"] = hashlib.sha256(canonical).hexdigest()
        tool["capabilities_compatible"] = True
    else:
        normalized_capabilities["ok"] = False
        if "error_code" not in normalized_capabilities:
            if not valid_capabilities_envelope:
                normalized_capabilities["error_code"] = (
                    "unexpected_capabilities_envelope"
                )
            elif not tool["version"]:
                normalized_capabilities["error_code"] = "version_unknown"
            else:
                normalized_capabilities["error_code"] = "incompatible_capabilities"
    tool["probes"]["capabilities"] = normalized_capabilities
    try:
        final_stat = executable.stat()
        initial_identity = tool["file_identity"]
        tool["identity_stable"] = bool(
            isinstance(initial_identity, dict)
            and final_stat.st_dev == initial_identity["device"]
            and final_stat.st_ino == initial_identity["inode"]
            and hashlib.sha256(executable.read_bytes()).hexdigest()
            == tool["executable_sha256"]
        )
    except OSError:
        tool["identity_stable"] = False
    tool["status"] = (
        "installed"
        if valid_envelope
        and tool["version_supported"]
        and tool["platform"]["supported"]
        and tool["arm64_macho"]
        and tool["identity_stable"]
        and valid_capabilities
        else "degraded"
    )
    return tool


def valid_haepari_envelope(
    probe: dict[str, Any], raw_probe: dict[str, Any], operation: str
) -> bool:
    envelope = probe.get("result")
    return bool(
        probe["ok"]
        and not raw_probe["stderr"]
        and isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == operation
        and envelope.get("ok") is True
        and isinstance(envelope.get("data"), dict)
    )


def haepari_capabilities_compatible(data: Any) -> bool:
    if not isinstance(data, dict):
        return False
    capabilities = data.get("capabilities")
    compiled = data.get("compiled_backends")
    qualified = data.get("qualified_backends")
    protocols = data.get("protocol_versions")
    return bool(
        isinstance(capabilities, list)
        and set(HAEPARI_CAPABILITIES).issubset(capabilities)
        and isinstance(compiled, list)
        and "local" in compiled
        and isinstance(qualified, list)
        and isinstance(protocols, list)
        and "managed-execution/v1" in protocols
    )


def inspect_haepari_cli(repository: Path, timeout_seconds: float) -> dict[str, Any]:
    discovered = shutil.which("haepari")
    tool = base_tool("haepari")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["symlinked"] = bool(discovered and Path(discovered).is_symlink())
    tool["regular_file"] = False
    tool["safe_location"] = False
    tool["arm64_macho"] = False
    tool["executable_sha256"] = None
    tool["reported_executable_sha256"] = None
    tool["validated_executable"] = None
    tool["file_identity"] = None
    tool["identity_stable"] = False
    tool["capabilities_compatible"] = False
    if not discovered:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["capabilities"] = skipped_probe("executable_missing")
        return tool

    executable = Path(discovered)
    try:
        executable_stat = executable.stat()
        tool["regular_file"] = stat.S_ISREG(executable_stat.st_mode)
        resolved_executable = executable.resolve()
        home = Path.home().resolve()
        tool["safe_location"] = bool(
            executable.is_absolute()
            and not resolved_executable.is_relative_to(home / ".aquarium")
            and not resolved_executable.is_relative_to(home / ".aquarium-dev")
        )
        if (
            not tool["symlinked"]
            and tool["regular_file"]
            and tool["safe_location"]
            and os.access(executable, os.X_OK)
        ):
            digest = hashlib.sha256(executable.read_bytes()).hexdigest()
            tool["executable_sha256"] = digest
            tool["arm64_macho"] = is_arm64_macho(executable)
            tool["file_identity"] = {
                "device": executable_stat.st_dev,
                "inode": executable_stat.st_ino,
            }
    except OSError:
        pass

    if (
        tool["symlinked"]
        or not tool["regular_file"]
        or not tool["safe_location"]
        or not os.access(executable, os.X_OK)
    ):
        tool["probes"]["version"] = skipped_probe("executable_unsafe")
        tool["probes"]["capabilities"] = skipped_probe("executable_unsafe")
        tool["status"] = "degraded"
        return tool

    resolved = str(executable.resolve())
    tool["validated_executable"] = resolved
    raw_version_probe = run_command(
        [resolved, "version", "--json"], repository, timeout_seconds
    )
    version_probe = parse_json_probe(raw_version_probe)
    normalized_version_result = normalized_probe(version_probe)
    version_envelope = version_probe.get("result")
    version_data = (
        version_envelope.get("data") if isinstance(version_envelope, dict) else None
    )
    valid_version = bool(
        valid_haepari_envelope(version_probe, raw_version_probe, "version")
        and isinstance(version_data, dict)
        and isinstance(version_data.get("version"), str)
        and CANONICAL_SEMVER.fullmatch(version_data["version"])
        and version_data.get("platform") == "darwin/arm64"
        and isinstance(version_data.get("executable_sha256"), str)
        and re.fullmatch(r"sha256:[0-9a-f]{64}", version_data["executable_sha256"])
    )
    if valid_version:
        tool["version"] = normalized_version(version_data["version"])
        tool["reported_executable_sha256"] = version_data["executable_sha256"]
    else:
        normalized_version_result["ok"] = False
        if "error_code" not in normalized_version_result:
            normalized_version_result["error_code"] = "unexpected_version_envelope"
    tool["probes"]["version"] = normalized_version_result
    tool["version_supported"] = supported_haepari_version(tool["version"])
    executable_digest_matches = bool(
        valid_version
        and tool["executable_sha256"] is not None
        and version_data["executable_sha256"] == "sha256:" + tool["executable_sha256"]
    )
    if valid_version and not executable_digest_matches:
        normalized_version_result["ok"] = False
        if "error_code" not in normalized_version_result:
            normalized_version_result["error_code"] = "executable_digest_mismatch"

    raw_capabilities_probe = run_command(
        [resolved, "capabilities", "--json"], repository, timeout_seconds
    )
    capabilities_probe = parse_json_probe(raw_capabilities_probe)
    normalized_capabilities = normalized_probe(capabilities_probe)
    capabilities_envelope = capabilities_probe.get("result")
    capabilities_data = (
        capabilities_envelope.get("data")
        if isinstance(capabilities_envelope, dict)
        else None
    )
    valid_capabilities_envelope = valid_haepari_envelope(
        capabilities_probe, raw_capabilities_probe, "capabilities"
    )
    valid_capabilities = bool(
        tool["version"]
        and valid_capabilities_envelope
        and haepari_capabilities_compatible(capabilities_data)
    )
    if not valid_capabilities:
        normalized_capabilities["ok"] = False
        if "error_code" not in normalized_capabilities:
            if not valid_capabilities_envelope:
                normalized_capabilities["error_code"] = (
                    "unexpected_capabilities_envelope"
                )
            elif not tool["version"]:
                normalized_capabilities["error_code"] = "version_unknown"
            else:
                normalized_capabilities["error_code"] = "incompatible_capabilities"
    tool["probes"]["capabilities"] = normalized_capabilities
    tool["capabilities_compatible"] = valid_capabilities
    if valid_capabilities_envelope and isinstance(capabilities_data, dict):
        observed: dict[str, Any] = {}
        for field in (
            "capabilities",
            "compiled_backends",
            "qualified_backends",
            "protocol_versions",
        ):
            value = capabilities_data.get(field)
            if isinstance(value, list) and all(isinstance(item, str) for item in value):
                observed[field] = value
        if observed:
            tool["backend_capabilities"] = observed
    try:
        final_stat = executable.stat()
        initial_identity = tool["file_identity"]
        tool["identity_stable"] = bool(
            isinstance(initial_identity, dict)
            and final_stat.st_dev == initial_identity["device"]
            and final_stat.st_ino == initial_identity["inode"]
            and hashlib.sha256(executable.read_bytes()).hexdigest()
            == tool["executable_sha256"]
        )
    except OSError:
        tool["identity_stable"] = False
    tool["status"] = (
        "installed"
        if valid_version
        and tool["version_supported"]
        and tool["platform"]["supported"]
        and tool["arm64_macho"]
        and tool["identity_stable"]
        and executable_digest_matches
        and valid_capabilities
        else "degraded"
    )
    return tool


def inspect_haeryong_cli(repository: Path, timeout_seconds: float) -> dict[str, Any]:
    discovered = shutil.which("haeryong")
    tool = base_tool("haeryong")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["symlinked"] = bool(discovered and Path(discovered).is_symlink())
    tool["regular_file"] = False
    tool["safe_location"] = False
    tool["arm64_macho"] = False
    tool["executable_sha256"] = None
    tool["validated_executable"] = None
    tool["file_identity"] = None
    tool["identity_stable"] = False
    tool["reported_skill_version"] = None
    tool["reported_skill_sha256"] = None
    if not discovered:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        return tool

    executable = Path(discovered)
    try:
        executable_stat = executable.stat()
        tool["regular_file"] = stat.S_ISREG(executable_stat.st_mode)
        resolved_executable = executable.resolve()
        home = Path.home().resolve()
        tool["safe_location"] = bool(
            executable.is_absolute()
            and not resolved_executable.is_relative_to(home / ".aquarium")
            and not resolved_executable.is_relative_to(home / ".aquarium-dev")
        )
        if (
            not tool["symlinked"]
            and tool["regular_file"]
            and tool["safe_location"]
            and os.access(executable, os.X_OK)
        ):
            digest = hashlib.sha256(executable.read_bytes()).hexdigest()
            tool["executable_sha256"] = digest
            tool["arm64_macho"] = is_arm64_macho(executable)
            tool["file_identity"] = {
                "device": executable_stat.st_dev,
                "inode": executable_stat.st_ino,
            }
    except OSError:
        pass

    if (
        tool["symlinked"]
        or not tool["regular_file"]
        or not tool["safe_location"]
        or not os.access(executable, os.X_OK)
    ):
        tool["probes"]["version"] = skipped_probe("executable_unsafe")
        tool["status"] = "degraded"
        return tool

    resolved = str(executable.resolve())
    tool["validated_executable"] = resolved
    raw_version_probe = run_command(
        [resolved, "version", "--json"], repository, timeout_seconds
    )
    version_probe = parse_json_probe(raw_version_probe)
    normalized_version_result = normalized_probe(version_probe)
    parsed = (
        haeryong_version_from_envelope(version_probe.get("result"))
        if version_probe.get("ok")
        else None
    )
    valid_version = parsed is not None
    if valid_version:
        tool["version"] = parsed["binary"]
        tool["reported_skill_version"] = parsed.get("skill")
        tool["reported_skill_sha256"] = parsed.get("skill_sha256")
    else:
        normalized_version_result["ok"] = False
        if "error_code" not in normalized_version_result:
            _, _, env_error = parse_haeryong_envelope(version_probe.get("result"))
            normalized_version_result["error_code"] = (
                env_error or "unexpected_version_envelope"
            )
    tool["probes"]["version"] = normalized_version_result
    tool["version_supported"] = supported_haeryong_version(tool["version"])
    try:
        final_stat = executable.stat()
        initial_identity = tool["file_identity"]
        tool["identity_stable"] = bool(
            isinstance(initial_identity, dict)
            and final_stat.st_dev == initial_identity["device"]
            and final_stat.st_ino == initial_identity["inode"]
            and hashlib.sha256(executable.read_bytes()).hexdigest()
            == tool["executable_sha256"]
        )
    except OSError:
        tool["identity_stable"] = False
    tool["status"] = (
        "installed"
        if valid_version
        and tool["version_supported"]
        and tool["platform"]["supported"]
        and tool["arm64_macho"]
        and tool["identity_stable"]
        else "degraded"
    )
    return tool


def _validate_haeryong_profile(profile: str | None) -> str | None:
    if profile is None:
        return None
    if (
        not isinstance(profile, str)
        or not profile
        or profile.startswith("-")
        or any(
            character.isspace() or ord(character) < 32 or ord(character) == 127
            for character in profile
        )
    ):
        raise InspectionError(
            "invalid_arguments",
            "--haeryong-profile must be a non-empty profile name without leading '-', whitespace, or control characters",
        )
    return profile


def _haeryong_profile_args(profile: str | None) -> list[str]:
    return ["--profile", profile] if profile is not None else []


def haeryong_service_status_state(
    validated_executable: str,
    repository: Path,
    timeout_seconds: float,
    profile: str | None = None,
) -> dict[str, Any]:
    probe = json_probe(
        [
            validated_executable,
            "service",
            "status",
            *_haeryong_profile_args(profile),
            "--json",
        ],
        repository,
        timeout_seconds,
    )
    normalized = normalized_probe(probe)
    raw_result = probe.get("result")
    if raw_result is None:
        if (
            not probe.get("timed_out")
            and normalized.get("error_code") == "invalid_json"
        ):
            normalized["ok"] = False
            return {
                "status": "invalid_response",
                "profile": profile,
                "running": None,
                "installed": None,
                "error_code": "invalid_json",
                "probe": normalized,
            }
        return {
            "status": "unavailable",
            "profile": profile,
            "running": None,
            "installed": None,
            "probe": normalized,
        }
    ok, data, env_error = parse_haeryong_envelope(raw_result)
    if probe.get("ok") and ok and isinstance(data, dict):
        raw_running = data.get("running")
        storage = data.get("storage")
        if isinstance(raw_running, bool):
            running: bool | None = raw_running
        elif (
            data.get("control_ready") is True
            and isinstance(storage, dict)
            and storage.get("ready") is True
        ):
            running = True
        else:
            running = None
        installed = (
            data.get("installed") if isinstance(data.get("installed"), bool) else None
        )
        if running is True:
            status = "running"
        elif running is False:
            status = "stopped"
        else:
            status = "observed"
        return {
            "status": status,
            "profile": profile,
            "running": running,
            "installed": installed,
            "probe": normalized,
        }
    normalized["ok"] = False
    if env_error:
        normalized.setdefault("error_code", env_error)
    if probe.get("timed_out"):
        status = "unavailable"
    elif env_error in HAERYONG_PROTOCOL_ERRORS:
        status = "invalid_response"
    else:
        status = "not_configured"
    result: dict[str, Any] = {
        "status": status,
        "profile": profile,
        "running": None,
        "installed": None,
        "probe": normalized,
    }
    if env_error:
        result["error_code"] = env_error
    return result


def haeryong_daemon_status_state(
    validated_executable: str,
    repository: Path,
    timeout_seconds: float,
    profile: str | None = None,
) -> dict[str, Any]:
    probe = json_probe(
        [
            validated_executable,
            "status",
            *_haeryong_profile_args(profile),
            "--json",
        ],
        repository,
        timeout_seconds,
    )
    normalized = normalized_probe(probe)
    raw_result = probe.get("result")
    if raw_result is None:
        if (
            not probe.get("timed_out")
            and normalized.get("error_code") == "invalid_json"
        ):
            normalized["ok"] = False
            return {
                "status": "invalid_response",
                "profile": profile,
                "connected": None,
                "ai_enabled": None,
                "features": None,
                "error_code": "invalid_json",
                "probe": normalized,
            }
        return {
            "status": "unavailable",
            "profile": profile,
            "connected": None,
            "ai_enabled": None,
            "features": None,
            "probe": normalized,
        }
    ok, data, env_error = parse_haeryong_envelope(raw_result)
    if probe.get("ok") and ok and isinstance(data, dict):
        if isinstance(data.get("connected"), bool):
            connected = data["connected"]
        elif isinstance(data.get("authenticated"), bool):
            connected = data["authenticated"]
        elif (
            "control_ready" in data
            and "storage" in data
            and not any(
                key in data
                for key in (
                    "provider",
                    "ai",
                    "ai_enabled",
                    "connected",
                    "authenticated",
                )
            )
        ):
            connected = False
        else:
            connected = True
        ai_section = data.get("ai")
        provider_section = data.get("provider")
        if isinstance(ai_section, dict) and isinstance(ai_section.get("enabled"), bool):
            ai_enabled: bool | None = ai_section["enabled"]
        elif isinstance(data.get("ai_enabled"), bool):
            ai_enabled = data["ai_enabled"]
        elif isinstance(provider_section, dict) and isinstance(
            provider_section.get("enabled"), bool
        ):
            ai_enabled = provider_section["enabled"]
        else:
            ai_enabled = None
        raw_features = data.get("features")
        features = (
            {
                key: value
                for key, value in raw_features.items()
                if isinstance(key, str)
                and re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}", key)
                and isinstance(value, bool)
            }
            if isinstance(raw_features, dict)
            else None
        )
        return {
            "status": "connected" if connected else "not_connected",
            "profile": profile,
            "connected": connected,
            "ai_enabled": ai_enabled,
            "features": features,
            "probe": normalized,
        }
    normalized["ok"] = False
    if env_error:
        normalized.setdefault("error_code", env_error)
    if probe.get("timed_out"):
        status = "unavailable"
    elif env_error in HAERYONG_PROTOCOL_ERRORS:
        status = "invalid_response"
    else:
        status = "not_connected"
    result: dict[str, Any] = {
        "status": status,
        "profile": profile,
        "connected": False if status == "not_connected" else None,
        "ai_enabled": None,
        "features": None,
        "probe": normalized,
    }
    if env_error:
        result["error_code"] = env_error
    return result


def _haeryong_collection_items(data: Any, key: str) -> list[Any] | None:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for candidate in (key, "items"):
            value = data.get(candidate)
            if isinstance(value, list):
                return value
    return None


def haeryong_projects_state(
    validated_executable: str,
    repository: Path,
    timeout_seconds: float,
    profile: str | None = None,
) -> dict[str, Any]:
    probe = json_probe(
        [
            validated_executable,
            "projects",
            "list",
            *_haeryong_profile_args(profile),
            "--json",
        ],
        repository,
        timeout_seconds,
    )
    normalized = normalized_probe(probe)
    raw_result = probe.get("result")
    if raw_result is None:
        if (
            not probe.get("timed_out")
            and normalized.get("error_code") == "invalid_json"
        ):
            normalized["ok"] = False
            return {
                "status": "invalid_response",
                "count": None,
                "repository_registered": None,
                "error_code": "invalid_json",
                "probe": normalized,
            }
        return {
            "status": "unavailable",
            "count": None,
            "repository_registered": None,
            "probe": normalized,
        }
    ok, data, env_error = parse_haeryong_envelope(raw_result, allow_list_data=True)
    if probe.get("ok") and ok:
        items = _haeryong_collection_items(data, "projects")
        if items is None:
            normalized["ok"] = False
            normalized["error_code"] = "invalid_data"
            return {
                "status": "invalid_response",
                "count": None,
                "repository_registered": None,
                "error_code": "invalid_data",
                "probe": normalized,
            }
        repo_resolved = str(repository.resolve())
        saw_path = False
        matched = False
        matched_project_id: str | None = None
        matched_project_id_invalid = False
        for item in items:
            if not isinstance(item, dict):
                continue
            for path_key in (
                "root_path",
                "repo_path",
                "git_root",
                "path",
                "worktree_path",
            ):
                candidate = item.get(path_key)
                if not isinstance(candidate, str) or not candidate:
                    continue
                saw_path = True
                if "\x00" in candidate:
                    continue
                candidate_path = Path(candidate)
                if not candidate_path.is_absolute():
                    continue
                try:
                    if str(candidate_path.resolve()) == repo_resolved:
                        matched = True
                        break
                except (OSError, ValueError, RuntimeError):
                    if candidate == repo_resolved:
                        matched = True
                        break
            if matched:
                raw_id = item.get("project_id") or item.get("id")
                if (
                    isinstance(raw_id, str)
                    and raw_id.strip()
                    and not raw_id.strip().startswith("-")
                    and not any(
                        ch.isspace() or ord(ch) < 32 or ord(ch) == 127
                        for ch in raw_id.strip()
                    )
                ):
                    matched_project_id = raw_id.strip()
                else:
                    matched_project_id_invalid = True
                break
        repository_registered: bool | None = (
            True if matched else (False if saw_path or not items else None)
        )
        return {
            "status": "observed",
            "count": len(items),
            "repository_registered": repository_registered,
            "probe": normalized,
            "_matched_project_id": matched_project_id,
            "_matched_project_id_invalid": matched_project_id_invalid,
        }
    normalized["ok"] = False
    if env_error:
        normalized.setdefault("error_code", env_error)
    if probe.get("timed_out"):
        status = "unavailable"
    elif env_error in HAERYONG_PROTOCOL_ERRORS:
        status = "invalid_response"
    else:
        status = "error"
    result: dict[str, Any] = {
        "status": status,
        "count": None,
        "repository_registered": None,
        "probe": normalized,
    }
    if env_error:
        result["error_code"] = env_error
    return result


def haeryong_sources_state(
    validated_executable: str,
    repository: Path,
    timeout_seconds: float,
    profile: str | None = None,
    project_id: str | None = None,
    *,
    projects_status: str = "observed",
    repository_registered: bool | None = False,
    project_id_invalid: bool = False,
) -> dict[str, Any]:
    if projects_status != "observed":
        return {
            "status": "not_observed",
            "count": None,
            "probe": skipped_probe("projects_not_observed"),
        }
    if project_id_invalid:
        return {
            "status": "invalid_response",
            "count": None,
            "error_code": "invalid_project_id",
            "probe": skipped_probe("invalid_project_id"),
        }
    if not project_id:
        if repository_registered is None:
            return {
                "status": "not_observed",
                "count": None,
                "probe": skipped_probe("project_binding_unobserved"),
            }
        return {
            "status": "not_registered",
            "count": 0,
            "probe": skipped_probe("no_registered_project"),
        }
    probe = json_probe(
        [
            validated_executable,
            "sources",
            "status",
            "--project",
            project_id,
            *_haeryong_profile_args(profile),
            "--json",
        ],
        repository,
        timeout_seconds,
    )
    normalized = normalized_probe(probe)
    raw_result = probe.get("result")
    if raw_result is None:
        if (
            not probe.get("timed_out")
            and normalized.get("error_code") == "invalid_json"
        ):
            normalized["ok"] = False
            return {
                "status": "invalid_response",
                "count": None,
                "error_code": "invalid_json",
                "probe": normalized,
            }
        return {
            "status": "unavailable",
            "count": None,
            "probe": normalized,
        }
    ok, data, env_error = parse_haeryong_envelope(raw_result, allow_list_data=True)
    if probe.get("ok") and ok:
        items = _haeryong_collection_items(data, "sources")
        if items is not None:
            count = len(items)
        elif isinstance(data, dict):
            raw_count = data.get("count")
            if raw_count is not None:
                if (
                    isinstance(raw_count, int)
                    and not isinstance(raw_count, bool)
                    and raw_count >= 0
                ):
                    count = raw_count
                else:
                    normalized["ok"] = False
                    normalized["error_code"] = "invalid_data"
                    return {
                        "status": "invalid_response",
                        "count": None,
                        "error_code": "invalid_data",
                        "probe": normalized,
                    }
            else:
                list_keys = [
                    key
                    for key in ("approved", "pending", "entries")
                    if isinstance(data.get(key), list)
                ]
                if not list_keys:
                    normalized["ok"] = False
                    normalized["error_code"] = "invalid_data"
                    return {
                        "status": "invalid_response",
                        "count": None,
                        "error_code": "invalid_data",
                        "probe": normalized,
                    }
                count = sum(len(data[key]) for key in list_keys)
        else:
            normalized["ok"] = False
            normalized["error_code"] = "invalid_data"
            return {
                "status": "invalid_response",
                "count": None,
                "error_code": "invalid_data",
                "probe": normalized,
            }
        return {
            "status": "observed",
            "count": count,
            "probe": normalized,
        }
    normalized["ok"] = False
    if env_error:
        normalized.setdefault("error_code", env_error)
    if probe.get("timed_out"):
        status = "unavailable"
    elif env_error in HAERYONG_PROTOCOL_ERRORS:
        status = "invalid_response"
    else:
        status = "error"
    result: dict[str, Any] = {
        "status": status,
        "count": None,
        "probe": normalized,
    }
    if env_error:
        result["error_code"] = env_error
    return result


def inspect_haeryong(
    repository: Path,
    timeout_seconds: float,
    *,
    profile: str | None = None,
    agent_skill: dict[str, Any] | None = None,
) -> dict[str, Any]:
    validated_profile = _validate_haeryong_profile(profile)
    tool = inspect_haeryong_cli(repository, timeout_seconds)
    resolved_skill = (
        agent_skill
        if agent_skill is not None
        else trusted_skill_presence("use-haeryong")
    )
    tool["agent_skill"] = resolved_skill
    tool["profile"] = validated_profile
    skill_present = agent_skill_ready(resolved_skill)

    if not tool["installed"] and not skill_present:
        tool["status"] = "out_of_scope"
        tool["global_skill_readiness"] = "out_of_scope"
        tool["readiness_status"] = "out_of_scope"
        tool["service"] = {
            "status": "out_of_scope",
            "profile": validated_profile,
            "running": None,
            "installed": None,
            "probe": skipped_probe("out_of_scope"),
        }
        tool["daemon_status"] = {
            "status": "out_of_scope",
            "profile": validated_profile,
            "connected": None,
            "ai_enabled": None,
            "features": None,
            "probe": skipped_probe("out_of_scope"),
        }
        tool["projects"] = {
            "status": "out_of_scope",
            "count": None,
            "repository_registered": None,
            "probe": skipped_probe("out_of_scope"),
        }
        tool["sources"] = {
            "status": "out_of_scope",
            "count": None,
            "probe": skipped_probe("out_of_scope"),
        }
        tool["probes"]["service_status"] = tool["service"]["probe"]
        tool["probes"]["status"] = tool["daemon_status"]["probe"]
        tool["probes"]["projects"] = tool["projects"]["probe"]
        tool["probes"]["sources"] = tool["sources"]["probe"]
        tool.pop("validated_executable", None)
        return tool

    tool["global_skill_readiness"] = "ready" if skill_present else "degraded"
    validated = tool.get("validated_executable")
    skip_reason: str | None = None
    if not tool["installed"]:
        skip_reason = "executable_missing"
    elif (
        not isinstance(validated, str)
        or not validated
        or tool.get("identity_stable") is False
        or not tool.get("arm64_macho")
    ):
        skip_reason = "executable_unsafe"
    elif not tool["platform"]["supported"]:
        skip_reason = "unsupported_platform"
    elif not tool.get("version_supported"):
        skip_reason = "unsupported_version"

    if skip_reason is not None:
        tool["service"] = {
            "status": skip_reason,
            "profile": validated_profile,
            "running": None,
            "installed": None,
            "probe": skipped_probe(skip_reason),
        }
        tool["daemon_status"] = {
            "status": skip_reason,
            "profile": validated_profile,
            "connected": None,
            "ai_enabled": None,
            "features": None,
            "probe": skipped_probe(skip_reason),
        }
        tool["projects"] = {
            "status": skip_reason,
            "count": None,
            "repository_registered": None,
            "probe": skipped_probe(skip_reason),
        }
        tool["sources"] = {
            "status": skip_reason,
            "count": None,
            "probe": skipped_probe(skip_reason),
        }
        tool["readiness_status"] = skip_reason
    else:
        assert isinstance(validated, str)
        service = haeryong_service_status_state(
            validated, repository, timeout_seconds, profile=validated_profile
        )
        daemon_status = haeryong_daemon_status_state(
            validated, repository, timeout_seconds, profile=validated_profile
        )
        tool["service"] = service
        tool["daemon_status"] = daemon_status
        if daemon_status["status"] == "connected":
            projects = haeryong_projects_state(
                validated, repository, timeout_seconds, profile=validated_profile
            )
            matched_project_id = projects.pop("_matched_project_id", None)
            matched_project_id_invalid = bool(
                projects.pop("_matched_project_id_invalid", False)
            )
            sources = haeryong_sources_state(
                validated,
                repository,
                timeout_seconds,
                profile=validated_profile,
                project_id=matched_project_id,
                projects_status=projects["status"],
                repository_registered=projects.get("repository_registered"),
                project_id_invalid=matched_project_id_invalid,
            )
        else:
            projects = {
                "status": "not_connected",
                "count": None,
                "repository_registered": None,
                "probe": skipped_probe("not_connected"),
            }
            sources = {
                "status": "not_connected",
                "count": None,
                "probe": skipped_probe("not_connected"),
            }
        tool["projects"] = projects
        tool["sources"] = sources
        if "invalid_response" in {
            service["status"],
            daemon_status["status"],
            projects["status"],
            sources["status"],
        }:
            tool["readiness_status"] = "degraded"
        elif daemon_status["status"] == "connected":
            tool["readiness_status"] = (
                "ready"
                if projects["status"] == "observed"
                and sources["status"] in {"observed", "not_registered", "not_observed"}
                and tool["global_skill_readiness"] == "ready"
                else "degraded"
            )
        elif service["status"] == "stopped":
            tool["readiness_status"] = "stopped"
        elif (
            service["status"] == "not_configured"
            or daemon_status["status"] == "not_connected"
        ):
            tool["readiness_status"] = "not_configured"
        else:
            tool["readiness_status"] = "unavailable"

    tool["probes"]["service_status"] = tool["service"]["probe"]
    tool["probes"]["status"] = tool["daemon_status"]["probe"]
    tool["probes"]["projects"] = tool["projects"]["probe"]
    tool["probes"]["sources"] = tool["sources"]["probe"]
    tool.pop("validated_executable", None)
    return tool


def haepari_selected_home() -> str | None:
    selected = os.environ.get("HAEPARI_HOME")
    return selected if isinstance(selected, str) and selected else None


def haepari_controller_state(
    cli_tool: dict[str, Any], repository: Path, timeout_seconds: float
) -> dict[str, Any]:
    selected_home = haepari_selected_home()
    state: dict[str, Any] = {
        "selected_home": selected_home,
        "reachable": None,
        "installation_id": None,
        "status": "home_unselected",
        "probe": None,
    }
    if not selected_home:
        state["probe"] = skipped_probe("controller_home_unselected")
        return state
    if not cli_tool.get("installed"):
        state["status"] = "executable_missing"
        state["probe"] = skipped_probe("executable_missing")
        return state
    validated_executable = cli_tool.get("validated_executable")
    if not isinstance(validated_executable, str) or not validated_executable:
        state["status"] = "executable_unsafe"
        state["probe"] = skipped_probe("executable_unsafe")
        return state
    raw_probe = run_command(
        [
            validated_executable,
            "doctor",
            "--projection",
            "--section",
            "queue",
            "--limit",
            "1",
            "--json",
        ],
        repository,
        timeout_seconds,
    )
    probe = parse_json_probe(raw_probe)
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    data = envelope.get("data") if isinstance(envelope, dict) else None
    valid = bool(
        probe["ok"]
        and not raw_probe["stderr"]
        and isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == "operator.projection"
        and envelope.get("ok") is True
        and isinstance(data, dict)
        and data.get("schema") == "haepari.operator-diagnostic/v1"
    )
    installation_id = None
    if (
        valid
        and isinstance(data.get("installation_id"), str)
        and data["installation_id"]
    ):
        installation_id = data["installation_id"]
    state["probe"] = normalized
    if valid:
        state["reachable"] = True
        state["installation_id"] = installation_id
        state["status"] = (
            "reachable" if installation_id else "installation_id_unobserved"
        )
    else:
        state["reachable"] = False
        state["status"] = "controller_unreachable"
    return state


def haepari_resources_state(
    validated_executable: str | None, repository: Path, timeout_seconds: float
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "status": "executable_unsafe",
        "resources": None,
        "more": None,
        "probe": None,
    }
    if not isinstance(validated_executable, str) or not validated_executable:
        state["probe"] = skipped_probe("executable_unsafe")
        return state
    probe = json_probe(
        [validated_executable, "resources", "list", "--json"],
        repository,
        timeout_seconds,
    )
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    data = envelope.get("data") if isinstance(envelope, dict) else None
    valid = bool(
        probe["ok"]
        and isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == "resources.list"
        and envelope.get("ok") is True
        and isinstance(data, dict)
        and isinstance(data.get("resources"), list)
        and isinstance(data.get("more"), bool)
    )
    if not valid:
        # A failed, malformed, or non-native inventory page is not evidence of
        # an absent registration.
        state["status"] = "inventory_unavailable"
        state["probe"] = normalized
        return state
    resources = []
    for entry in data["resources"]:
        if isinstance(entry, dict) and isinstance(entry.get("resource_id"), str):
            row = {"resource_id": entry["resource_id"]}
            if isinstance(entry.get("kind"), str):
                row["kind"] = entry["kind"]
            config_revision = entry.get("config_revision")
            if isinstance(config_revision, int) and not isinstance(
                config_revision, bool
            ):
                row["config_revision"] = config_revision
            resources.append(row)
    more = data["more"]
    state["resources"] = resources
    state["more"] = more
    state["status"] = "partial" if more is True else "inventoried"
    state["probe"] = normalized
    return state


def haepari_resource_state(
    validated_executable: str | None,
    repository: Path,
    timeout_seconds: float,
    resource_id: str,
    resources_state: dict[str, Any],
    controller_installation_id: str | None,
    cli_installed: bool,
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "id": resource_id,
        "status": "executable_unsafe",
        "ready": None,
        "gaps": None,
        "config_revision": None,
        "installation_id": None,
        "probe": None,
    }
    # Gate exactly as the controller gates itself: a CLI that is not installed
    # and one that failed the safety checks are distinct, probe-free gaps.
    if not cli_installed:
        state["status"] = "executable_missing"
        state["probe"] = skipped_probe("executable_missing")
        return state
    if not isinstance(validated_executable, str) or not validated_executable:
        state["probe"] = skipped_probe("executable_unsafe")
        return state
    inventory_status = resources_state.get("status")
    if inventory_status not in ("inventoried", "partial"):
        # Without a valid inventory, absence cannot be established, so the
        # doctor probe never runs.
        state["status"] = "inventory_unavailable"
        reason = inventory_status if isinstance(inventory_status, str) else "unknown"
        state["probe"] = skipped_probe(reason)
        return state
    inventory = resources_state.get("resources")
    known = bool(
        isinstance(inventory, list)
        and any(
            isinstance(row, dict) and row.get("resource_id") == resource_id
            for row in inventory
        )
    )
    if not known:
        state["status"] = (
            "resource_unknown_partial_inventory"
            if resources_state.get("more") is True
            else "resource_unknown"
        )
        state["probe"] = skipped_probe(state["status"])
        return state
    raw_probe = run_command(
        [validated_executable, "doctor", "--resource", resource_id, "--json"],
        repository,
        timeout_seconds,
    )
    probe = parse_json_probe(raw_probe)
    normalized = normalized_probe(probe)
    envelope = probe.get("result")
    data = envelope.get("data") if isinstance(envelope, dict) else None
    valid_envelope = bool(
        isinstance(envelope, dict)
        and envelope.get("schema") == "haepari.envelope/v1"
        and envelope.get("operation") == "doctor"
        and envelope.get("ok") is True
        and isinstance(data, dict)
        and data.get("schema") == "haepari.doctor/v1"
    )
    # A diagnostic gap makes `doctor --resource` exit 2 while still printing a
    # valid envelope, so exit 0 and 2 both carry readiness.
    acceptable_exit = bool(
        not raw_probe["timed_out"]
        and raw_probe["exit_code"] in (0, 2)
        and not raw_probe["stderr"]
    )
    state["probe"] = normalized
    if not (acceptable_exit and valid_envelope):
        state["status"] = "doctor_unavailable"
        return state
    installation_id = None
    if isinstance(data.get("installation_id"), str) and data["installation_id"]:
        installation_id = data["installation_id"]
    state["installation_id"] = installation_id
    resource_projection = data.get("resource")
    if (
        isinstance(resource_projection, dict)
        and isinstance(resource_projection.get("config_revision"), int)
        and not isinstance(resource_projection["config_revision"], bool)
    ):
        state["config_revision"] = resource_projection["config_revision"]
    if isinstance(data.get("ready"), bool):
        state["ready"] = data["ready"]
    gaps = data.get("gaps")
    if isinstance(gaps, list):
        state["gaps"] = [
            gap["code"]
            for gap in gaps
            if isinstance(gap, dict) and isinstance(gap.get("code"), str)
        ]
    resource_identity = data.get("resource_id")
    if isinstance(resource_projection, dict):
        projected_identity = resource_projection.get("resource_id")
    else:
        projected_identity = None
    if installation_id is None or controller_installation_id is None:
        state["status"] = "installation_id_unobserved"
    elif installation_id != controller_installation_id:
        state["status"] = "installation_id_mismatch"
    elif resource_identity != resource_id or projected_identity != resource_id:
        state["status"] = "resource_identity_mismatch"
    elif state["ready"] is True:
        state["status"] = "ready"
    else:
        state["status"] = "not_ready"
    return state


def inspect_haepari(
    repository: Path,
    timeout_seconds: float,
    *,
    resource_id: str | None = None,
    agent_skill: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = inspect_haepari_cli(repository, timeout_seconds)
    if agent_skill is not None:
        tool["agent_skill"] = agent_skill
    controller = haepari_controller_state(tool, repository, timeout_seconds)
    tool["controller"] = controller
    skipped_resources_status = {
        "home_unselected": "controller_home_unselected",
        "executable_missing": "executable_missing",
        "executable_unsafe": "executable_unsafe",
        "controller_unreachable": "controller_unreachable",
    }.get(controller["status"])
    if skipped_resources_status is not None:
        tool["resources"] = {
            "status": skipped_resources_status,
            "resources": None,
            "more": None,
            "probe": skipped_probe(skipped_resources_status),
        }
    else:
        tool["resources"] = haepari_resources_state(
            tool.get("validated_executable"), repository, timeout_seconds
        )
    if resource_id is not None:
        tool["resource"] = haepari_resource_state(
            tool.get("validated_executable"),
            repository,
            timeout_seconds,
            resource_id,
            tool["resources"],
            controller.get("installation_id"),
            bool(tool.get("installed")),
        )
    # The validated path is internal coordination between the CLI inspection
    # and the dependent probes; the public member exposes `executable` and the
    # per-probe statuses instead.
    tool.pop("validated_executable", None)
    return tool


def normalize_mulgae_command_envelope(
    probe: dict[str, Any],
    contract: dict[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    normalized = normalized_probe(probe)
    if contract is None:
        normalized["error_code"] = "unsupported_native_version"
        return normalized, None
    envelope = probe.get("result")
    if not isinstance(envelope, dict):
        return normalized, None
    schema = envelope.get("schema_version")
    if numbered_schema_at_least(schema, "mulgae-command-result.v", 0):
        normalized["output_schema"] = schema
    if not numbered_schema_at_least(
        schema,
        "mulgae-command-result.v",
        contract["minimum_command_schema"],
    ):
        normalized["error_code"] = "unsupported_output_schema"
        return normalized, None
    return normalized, envelope


def numbered_schema_at_least(value: Any, prefix: str, minimum: int) -> bool:
    if not isinstance(value, str):
        return False
    match = re.fullmatch(rf"{re.escape(prefix)}({CANONICAL_NUMERIC_COMPONENT})", value)
    return bool(
        match
        and canonical_numeric_components_at_least(
            (match.group(1),),
            (minimum,),
        )
    )


def valid_mulgae_reason_code(value: Any) -> bool:
    return (
        isinstance(value, str)
        and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value) is not None
    )


def mulgae_reason_codes(entries: Any) -> list[str]:
    if not isinstance(entries, list):
        return []
    return [
        entry["code"]
        for entry in entries
        if isinstance(entry, dict) and valid_mulgae_reason_code(entry.get("code"))
    ]


def normalize_mulgae_diagnostic_check(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    status = value.get("status")
    reason_codes = value.get("reason_codes")
    if not isinstance(status, str) or status not in {
        "verified",
        "failed",
        "unverifiable",
        "not_applicable",
    }:
        return None
    if not isinstance(reason_codes, list) or not all(
        valid_mulgae_reason_code(reason) for reason in reason_codes
    ):
        return None
    return {"status": status, "reason_codes": reason_codes}


def normalize_mulgae_readiness(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    state = value.get("state")
    exit_code = value.get("exit_code")
    reason_codes = value.get("reason_codes")
    exits = {"ready": 0, "degraded": 0, "unverified": 4, "unsafe": 8}
    if (
        not isinstance(state, str)
        or type(exit_code) is not int
        or exits.get(state) != exit_code
        or not isinstance(reason_codes, list)
        or bool(reason_codes) != (state != "ready")
        or not all(valid_mulgae_reason_code(reason) for reason in reason_codes)
    ):
        return None
    return {"state": state, "exit_code": exit_code, "reason_codes": reason_codes}


def normalize_mulgae_cli_compatibility(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    status = value.get("status")
    if not isinstance(status, str) or status not in {
        "verified",
        "failed",
        "unverifiable",
        "not_applicable",
    }:
        return None
    fields = (
        "observed_version",
        "eligibility",
        "compatibility",
        "minimum_version",
        "verified_latest",
        "reason_code",
    )
    if not all(isinstance(value.get(field), str) for field in fields):
        return None
    if value["eligibility"] not in {"eligible", "ineligible", "not_evaluated"}:
        return None
    if value["compatibility"] not in {
        "verified",
        "newer_than_verified",
        "below_minimum",
        "malformed",
        "not_observed",
    }:
        return None
    version_pattern = r"(?:|\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)"
    if any(
        re.fullmatch(version_pattern, value[field]) is None
        for field in ("observed_version", "minimum_version", "verified_latest")
    ):
        return None
    if (
        value["reason_code"]
        and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value["reason_code"]) is None
    ):
        return None
    return {"status": status, **{field: value[field] for field in fields}}


def normalize_mulgae_provider_inventory(
    value: Any,
    compatibility_fields: tuple[str, ...],
) -> list[dict[str, Any]] | None:
    if not isinstance(value, list) or not value or len(value) > 64:
        return None
    inventory: list[dict[str, Any]] = []
    families: set[str] = set()
    for row in value:
        if not isinstance(row, dict):
            return None
        family = row.get("family")
        configured = row.get("configured")
        referenced_by_roles = row.get("referenced_by_roles")
        state = row.get("state")
        reason = row.get("reason")
        binary_available = normalize_mulgae_diagnostic_check(
            row.get("binary_available")
        )
        compatibility = {
            field: normalize_mulgae_cli_compatibility(row.get(field))
            for field in compatibility_fields
        }
        if (
            not isinstance(family, str)
            or re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", family) is None
            or family in families
            or not isinstance(configured, bool)
            or not isinstance(referenced_by_roles, list)
            or len(referenced_by_roles) > 64
            or not all(
                isinstance(role, str)
                and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", role) is not None
                for role in referenced_by_roles
            )
            or len(set(referenced_by_roles)) != len(referenced_by_roles)
            or not isinstance(state, str)
            or not valid_mulgae_reason_code(reason)
            or binary_available is None
            or any(value is None for value in compatibility.values())
        ):
            return None
        families.add(family)
        inventory.append(
            {
                "family": family,
                "configured": configured,
                "referenced_by_roles": referenced_by_roles,
                "state": state
                if state
                in {"eligible", "unavailable", "not_configured", "not_observed"}
                else "not_observed",
                "reason": reason,
                "binary_available": binary_available,
                **compatibility,
            }
        )
    return inventory


def normalize_mulgae_doctor_payload(
    doctor: dict[str, Any], compatibility_fields: tuple[str, ...], process_exit: Any
) -> dict[str, Any] | None:
    raw_config = doctor.get("config")
    if not isinstance(raw_config, dict):
        return None
    config: dict[str, Any] = {}
    for name, allowed in (
        ("status", {"ready", "missing", "invalid", "unsafe", "drifted"}),
        ("locality", {"verified", "rejected", "not_observed", "drifted"}),
        ("provenance_state", {"accepted", "rejected", "not_observed"}),
    ):
        if name in raw_config:
            value = raw_config[name]
            if not isinstance(value, str):
                return None
            if value in allowed:
                config[name] = value
    if "reason_codes" in raw_config:
        reasons = raw_config["reason_codes"]
        if not isinstance(reasons, list):
            return None
        safe_reasons = [code for code in reasons if valid_mulgae_reason_code(code)]
        if not reasons or safe_reasons:
            config["reason_codes"] = safe_reasons

    inventory = normalize_mulgae_provider_inventory(
        doctor.get("provider_inventory"), compatibility_fields
    )
    configured = doctor.get("configured_provider_ids")
    if inventory is None or configured != [
        row["family"] for row in inventory if row["configured"]
    ]:
        return None
    safe: dict[str, Any] = {
        "schema_version": doctor["schema_version"],
        "provider_inventory": inventory,
        "configured_provider_ids": configured,
    }
    if config:
        safe["config"] = config
    for name in ("config_v3", "local_configuration", "provider_identity"):
        check = normalize_mulgae_diagnostic_check(doctor.get(name))
        if check is None:
            return None
        safe[name] = check
    for name in ("readiness", "configured_readiness", "role_route_readiness"):
        readiness = normalize_mulgae_readiness(doctor.get(name))
        if readiness is None:
            return None
        safe[name] = readiness
    if type(process_exit) is not int or safe["readiness"]["exit_code"] != process_exit:
        return None

    if "assignment" in doctor:
        raw_assignment = doctor["assignment"]
        if not isinstance(raw_assignment, dict):
            return None
        assignment = {}
        for name in ("state", "resilience"):
            if name in raw_assignment:
                value = raw_assignment[name]
                if not isinstance(value, str):
                    return None
                if value in {"ready", "unavailable", "not_observed"}:
                    assignment[name] = value
        if assignment:
            safe["assignment"] = assignment

    if "platform_evidence" in doctor:
        platform_evidence = doctor["platform_evidence"]
        if not isinstance(platform_evidence, list):
            return None
        cells = []
        for evidence in platform_evidence:
            if not isinstance(evidence, dict):
                return None
            cell, native = evidence.get("cell"), evidence.get("native")
            if not isinstance(cell, str) or not isinstance(native, bool):
                return None
            if cell in {"darwin-arm64", "darwin-amd64", "linux-amd64", "linux-arm64"}:
                cells.append({"cell": cell, "native": native})
        safe["platform_evidence"] = cells
    return safe


def normalize_mulgae_doctor(
    probe: dict[str, Any], contract: dict[str, Any] | None
) -> dict[str, Any]:
    normalized, envelope = normalize_mulgae_command_envelope(probe, contract)
    if envelope is None or contract is None:
        return normalized
    result = envelope.get("result")
    if isinstance(result, dict):
        normalized["result"] = {}
        normalized["doctor_capability"] = "unsupported"
        doctor = result.get("doctor")
        if isinstance(doctor, dict):
            schema = doctor.get("schema_version")
            if numbered_schema_at_least(schema, "mulgae-doctor-result.v", 0):
                normalized["result_schema"] = schema
            if not numbered_schema_at_least(
                schema, "mulgae-doctor-result.v", contract["minimum_doctor_schema"]
            ):
                return normalized
            safe = normalize_mulgae_doctor_payload(
                doctor,
                contract["provider_compatibility_fields"],
                normalized["exit_code"],
            )
            if safe is None:
                normalized["doctor_capability"] = "invalid"
                return normalized
            normalized["doctor_capability"] = "supported"
            normalized["result"] = {"doctor": safe}
    reason_codes = mulgae_reason_codes(envelope.get("reasons"))
    if reason_codes:
        normalized["reason_codes"] = reason_codes
    return normalized


def mulgae_prerequisite_gaps(
    doctor: dict[str, Any], diagnostic_codes: list[str]
) -> dict[str, list[str]]:
    codes = set(diagnostic_codes)
    codes.update(doctor["readiness"]["reason_codes"])
    for row in doctor["provider_inventory"]:
        codes.add(row["reason"])
        codes.update(row["binary_available"]["reason_codes"])
        codes.add(row["cli_compatible"]["reason_code"])
        codes.add(row["application_compatible"]["reason_code"])
    return {
        family: sorted(allowed & codes)
        for family, allowed in MULGAE_PREREQUISITE_CODES.items()
    }


def mulgae_provider_offline_ready(row: dict[str, Any]) -> bool:
    cli = row["cli_compatible"]
    application = row["application_compatible"]
    return (
        row["state"] == "eligible"
        and row["binary_available"]["status"] == "verified"
        and cli["status"] == "verified"
        and cli["eligibility"] == "eligible"
        and (
            (
                application["status"] == "verified"
                and application["eligibility"] == "eligible"
            )
            or (
                row["family"] != "zcode"
                and application["status"] == "not_applicable"
                and application["eligibility"] == "not_evaluated"
            )
        )
    )


def mulgae_offline_ready(doctor: dict[str, Any], reason_codes: list[str]) -> bool:
    retired = "config_provider_retired"
    configured = [row for row in doctor["provider_inventory"] if row["configured"]]
    return (
        doctor.get("config", {}).get("status") == "ready"
        and doctor["local_configuration"]["status"] == "verified"
        and retired not in reason_codes
        and not any(
            retired in dimension.get("reason_codes", [])
            for dimension in doctor.values()
            if isinstance(dimension, dict)
        )
        and doctor["readiness"]["state"] == "ready"
        and doctor["configured_readiness"]["state"] == "ready"
        and bool(configured)
        and all(mulgae_provider_offline_ready(row) for row in configured)
    )


def inspect_mulgae_installation_prerequisites(
    repository: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    go_executable = shutil.which("go")
    prerequisite: dict[str, Any] = {
        "go": {
            "installed": go_executable is not None,
            "version": None,
            "supported": False,
            "minimum": "go1.27.1",
        }
    }
    if not go_executable:
        prerequisite["go"]["probe"] = skipped_probe("executable_missing")
        return prerequisite
    probe = json_probe(
        [go_executable, "env", "-json", "GOVERSION", "GOOS", "GOARCH"],
        repository,
        timeout_seconds,
        environment_overrides,
    )
    normalized = normalized_probe(probe)
    result = probe.get("result")
    if isinstance(result, dict):
        version = result.get("GOVERSION")
        safe_result: dict[str, str] = {}
        if isinstance(version, str) and re.fullmatch(
            rf"go{CANONICAL_NUMERIC_COMPONENT}\."
            rf"{CANONICAL_NUMERIC_COMPONENT}(?:\."
            rf"{CANONICAL_NUMERIC_COMPONENT})?(?:[-+][0-9A-Za-z.-]+)?",
            version,
        ):
            prerequisite["go"]["version"] = version
            prerequisite["go"]["supported"] = supported_mulgae_go_version(version)
            safe_result["GOVERSION"] = version
        goos = result.get("GOOS")
        if goos in {
            "aix",
            "android",
            "darwin",
            "dragonfly",
            "freebsd",
            "illumos",
            "ios",
            "js",
            "linux",
            "netbsd",
            "openbsd",
            "plan9",
            "solaris",
            "wasip1",
            "windows",
        }:
            safe_result["GOOS"] = goos
        goarch = result.get("GOARCH")
        if goarch in {
            "386",
            "amd64",
            "arm",
            "arm64",
            "loong64",
            "mips",
            "mips64",
            "mips64le",
            "mipsle",
            "ppc64",
            "ppc64le",
            "riscv64",
            "s390x",
            "wasm",
        }:
            safe_result["GOARCH"] = goarch
        normalized["result"] = safe_result
    prerequisite["go"]["probe"] = normalized
    return prerequisite


def mulgae_configuration_entry(
    repository: Path, relative_path: str, timeout_seconds: float
) -> dict[str, Any]:
    entry = configuration_entry(repository, relative_path, timeout_seconds)
    entry["tracked"] = tracked_by_git(repository, relative_path, timeout_seconds)
    if relative_path == ".mulgae/local.yaml":
        entry["mode"] = None
        if entry["present"]:
            try:
                entry["mode"] = oct(
                    repository.joinpath(relative_path).stat().st_mode & 0o777
                )
            except OSError:
                pass
        entry["mode_0600"] = entry["mode"] == "0o600"
    return entry


def mcp_registration_probe(
    codex_executable: str,
    name: str,
    cwd: Path,
    timeout_seconds: float,
    environment_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    started_at = time.monotonic()
    raw = run_command(
        [codex_executable, "mcp", "get", name, "--json"],
        cwd,
        timeout_seconds,
        environment_overrides,
    )
    probe = parse_json_probe(raw)
    probe["response_invalid"] = bool(
        raw["ok"] and probe.get("error_code") == "invalid_json"
    )
    if probe["ok"] or probe["response_invalid"]:
        return probe
    if probe["timed_out"]:
        probe["presence"] = "unverifiable"
        return probe

    remaining_seconds = timeout_seconds - (time.monotonic() - started_at)
    if remaining_seconds <= 0:
        probe["presence"] = "unverifiable"
        return probe

    list_probe = json_probe(
        [codex_executable, "mcp", "list", "--json"],
        cwd,
        remaining_seconds,
        environment_overrides,
    )
    registrations = list_probe.get("result")
    if not list_probe["ok"] or not isinstance(registrations, list):
        probe["presence"] = "unverifiable"
        return probe

    names: list[str] = []
    for registration in registrations:
        if not isinstance(registration, dict):
            probe["presence"] = "unverifiable"
            return probe
        registered_name = registration.get("name")
        if not isinstance(registered_name, str) or not registered_name:
            probe["presence"] = "unverifiable"
            return probe
        names.append(registered_name)
    if len(names) != len(set(names)):
        probe["presence"] = "unverifiable"
        return probe
    probe["presence"] = "present" if name in names else "missing"
    return probe


def resolve_mcp_command(command: Any) -> Path | None:
    if not isinstance(command, str) or not command:
        return None
    candidate = Path(command).expanduser()
    if (
        candidate.is_absolute()
        and candidate.is_file()
        and os.access(candidate, os.X_OK)
    ):
        return candidate.resolve()
    if not candidate.is_absolute():
        discovered = shutil.which(command)
        if discovered:
            return Path(discovered).resolve()
    return None


def missing_mcp_scope(reason: str = "registration_not_found") -> dict[str, Any]:
    return {"status": "missing", "reason": reason}


def failed_mcp_scope(probe: dict[str, Any]) -> dict[str, Any]:
    if probe.get("presence") == "missing":
        return missing_mcp_scope()
    return {
        "status": "degraded",
        "reason": (
            "registration_probe_timed_out"
            if probe["timed_out"]
            else "registration_probe_failed"
        ),
    }


def classify_mulgae_mcp_scope(
    probe: dict[str, Any],
    mulgae_executable: str | None,
    repository: Path,
    scope: str,
) -> dict[str, Any]:
    if not probe["ok"]:
        return failed_mcp_scope(probe)
    result = probe.get("result")
    transport = result.get("transport") if isinstance(result, dict) else None
    if not isinstance(result, dict) or not isinstance(transport, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}

    if "required" not in result:
        required = None
        required_verification = "unverifiable"
        required_output_capability = "not_reported"
        compatibility_reason = "required_unverifiable"
    elif isinstance(result["required"], bool):
        required = result["required"]
        required_verification = "verified" if required else "mismatch"
        required_output_capability = "reported"
        compatibility_reason = None
    else:
        return {
            "status": "degraded",
            "reason": "invalid_registration_result",
            "required_output_capability": "invalid",
        }

    resolved_command = resolve_mcp_command(transport.get("command"))
    args = transport.get("args")
    arguments_match = False
    repository_bound = scope == "global"
    if isinstance(args, list) and all(isinstance(argument, str) for argument in args):
        if scope == "global":
            arguments_match = args == ["mcp"]
        elif len(args) == 3 and args[:2] == ["mcp", "--project-root"]:
            try:
                repository_bound = Path(args[2]).expanduser().resolve() == repository
            except OSError:
                repository_bound = False
            arguments_match = repository_bound

    raw_cwd = transport.get("cwd", result.get("cwd"))
    if scope == "global":
        cwd_bound = raw_cwd in {None, ""}
    else:
        try:
            cwd_bound = (
                isinstance(raw_cwd, str)
                and Path(raw_cwd).expanduser().resolve() == repository
            )
        except OSError:
            cwd_bound = False
    startup_timeout = result.get("startup_timeout_sec")
    tool_timeout = result.get("tool_timeout_sec")
    binary_matches = bool(
        resolved_command
        and mulgae_executable
        and resolved_command == Path(mulgae_executable).resolve()
    )
    registration = {
        "status": "degraded",
        "enabled": result.get("enabled") is True,
        "stdio": transport.get("type") == "stdio",
        "repository_bound": repository_bound,
        "arguments_match": arguments_match,
        "cwd_bound": cwd_bound,
        "required": required,
        "required_verification": required_verification,
        "required_output_capability": required_output_capability,
        "compatibility_reason": compatibility_reason,
        "command_resolvable": resolved_command is not None,
        "binary_matches_selected": binary_matches,
        "startup_timeout_sec": startup_timeout,
        "tool_timeout_sec": tool_timeout,
    }
    if (
        registration["enabled"]
        and registration["stdio"]
        and arguments_match
        and cwd_bound
        and required_verification in {"verified", "unverifiable"}
        and binary_matches
        and finite_number(startup_timeout)
        and startup_timeout >= 30
        and finite_number(tool_timeout)
        and tool_timeout >= MULGAE_MCP_TOOL_TIMEOUT_SEC
    ):
        registration["status"] = "configured"
    else:
        registration["reason"] = "registration_mismatch"
    return registration


def mcp_recommendation(global_status: str, local_present: bool) -> str:
    if local_present:
        if global_status == "configured":
            return "confirm_or_remove_local_registration"
        return "confirm_local_intent_or_migrate_to_global"
    if global_status == "configured":
        return "none"
    return "continue_with_dev_setup_global"


def effective_mcp_registration(
    global_registration: dict[str, Any],
    local_registration: dict[str, Any],
    local_symlinked: bool,
    effective_probe: dict[str, Any],
) -> tuple[str, str, str | None]:
    if local_symlinked:
        return "unverifiable", "unverifiable", "project_configuration_symlinked"
    selected_scope = (
        "local"
        if local_registration["status"] != "missing"
        else "global"
        if global_registration["status"] != "missing"
        else "none"
    )
    if selected_scope == "none":
        if effective_probe.get("presence") == "missing":
            return "missing", "none", "registration_not_found"
        if not effective_probe["ok"]:
            return "degraded", "unverifiable", "effective_registration_probe_failed"
        return "degraded", "unverifiable", "unexpected_effective_registration"

    selected = local_registration if selected_scope == "local" else global_registration
    if selected["status"] != "configured":
        return selected["status"], selected_scope, selected.get("reason")
    if not effective_probe["ok"] or effective_probe.get("result") != selected.get(
        "_result"
    ):
        return "degraded", selected_scope, "effective_registration_mismatch"
    return selected["status"], selected_scope, selected.get("reason")


def assess_requested_mcp_scope(
    registration: dict[str, Any], requested_scope: str
) -> dict[str, Any]:
    effective_scope = registration["effective_scope"]
    if requested_scope == "none":
        return {"status": "not_requested", "effective_scope": effective_scope}
    if effective_scope == "unverifiable":
        status = "unverifiable"
    elif effective_scope != requested_scope:
        status = "scope_mismatch"
    elif registration["status"] == "configured":
        status = "ready"
    else:
        status = "registration_degraded"
    return {
        "status": status,
        "requested_scope": requested_scope,
        "effective_scope": effective_scope,
    }


def inspect_mulgae_mcp(
    repository: Path,
    mulgae_executable: str | None,
    timeout_seconds: float,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    if host == "agy":
        return inspect_agy_scoped_mcp("mulgae", repository, mulgae_executable)
    if host == "claude":
        return inspect_claude_scoped_mcp("mulgae", repository, mulgae_executable)
    if host == "zcode":
        return inspect_zcode_scoped_mcp("mulgae", repository, mulgae_executable)
    project_config_present, project_config_symlinked = safe_managed_file_state(
        repository / ".codex" / "config.toml", repository
    )
    registration: dict[str, Any] = {
        "status": "missing",
        "preferred_scope": "global",
        "effective_scope": "none",
        "local_confirmation_required": None,
        "codex_version": None,
    }
    codex_executable = shutil.which("codex")
    if not codex_executable:
        registration.update(
            {
                "status": "unavailable",
                "effective_scope": "unverifiable",
                "reason": "codex_executable_missing",
                "global": {"status": "unavailable"},
                "local": {
                    "status": "unverifiable"
                    if project_config_symlinked
                    else "unavailable",
                    "project_config_present": project_config_present,
                    "project_config_symlinked": project_config_symlinked,
                },
            }
        )
        return registration
    version_probe = run_command(
        [codex_executable, "--version"], repository, timeout_seconds
    )
    if version_probe["ok"]:
        registration["codex_version"] = codex_version_from_output(
            version_probe["stdout"]
        )
    neutral_cwd = Path(repository.anchor)
    global_probe = mcp_registration_probe(
        codex_executable, "mulgae", neutral_cwd, timeout_seconds
    )
    global_registration = classify_mulgae_mcp_scope(
        global_probe, mulgae_executable, repository, "global"
    )
    if global_probe["ok"]:
        global_registration["_result"] = global_probe.get("result")

    if project_config_symlinked:
        local_registration = {
            "status": "unverifiable",
            "reason": "project_configuration_symlinked",
        }
    elif not project_config_present:
        local_registration = missing_mcp_scope("project_configuration_missing")
    else:
        local_probe = mcp_registration_probe(
            codex_executable,
            "mulgae",
            neutral_cwd,
            timeout_seconds,
            {"CODEX_HOME": str(repository / ".codex")},
        )
        local_registration = classify_mulgae_mcp_scope(
            local_probe, mulgae_executable, repository, "local"
        )
        if local_probe["ok"]:
            local_registration["_result"] = local_probe.get("result")
    local_registration.update(
        {
            "project_config_present": project_config_present,
            "project_config_symlinked": project_config_symlinked,
        }
    )

    effective_probe = mcp_registration_probe(
        codex_executable, "mulgae", repository, timeout_seconds
    )
    status, effective_scope, reason = effective_mcp_registration(
        global_registration,
        local_registration,
        project_config_symlinked,
        effective_probe,
    )
    global_registration.pop("_result", None)
    local_registration.pop("_result", None)
    local_confirmable = (
        None if project_config_symlinked else local_registration["status"] != "missing"
    )
    registration.update(
        {
            "status": status,
            "effective_scope": effective_scope,
            "local_confirmation_required": local_confirmable,
            "global": global_registration,
            "local": local_registration,
            "recommendation": (
                "resolve_symlinked_local_configuration"
                if project_config_symlinked
                else mcp_recommendation(
                    global_registration["status"],
                    bool(local_confirmable),
                )
            ),
        }
    )
    if reason:
        registration["reason"] = reason
    return registration


def inspect_mulgae(
    repository: Path,
    timeout_seconds: float,
    require_mcp: bool = False,
    expected_mcp_scope: str | None = None,
    agent_skill: dict[str, Any] | None = None,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    tool = base_tool("mulgae")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    tool["agent_skill"] = (
        agent_skill
        if agent_skill is not None
        else inspect_agent_skill("use-mulgae", MULGAE_SKILL_FILES)
    )
    tool["configuration"] = [
        mulgae_configuration_entry(repository, ".mulgae/config.yaml", timeout_seconds),
        mulgae_configuration_entry(repository, ".mulgae/local.yaml", timeout_seconds),
        configuration_entry(
            repository,
            ".mulgae/runtime/",
            timeout_seconds,
            ".mulgae/runtime/example",
        ),
        configuration_entry(repository, ".codex/config.toml", timeout_seconds),
    ]
    tool["mcp_registration"] = inspect_mulgae_mcp(
        repository, tool["executable"], timeout_seconds, host=host
    )
    unavailable_check = {"status": "not_applicable", "reason_codes": []}
    unavailable_readiness = {
        "state": "unverified",
        "exit_code": 4,
        "reason_codes": ["doctor_contract_not_observed"],
    }
    tool["provider_inventory"] = []
    tool["mcp_required_for_status"] = require_mcp
    tool["health"] = {
        "mulgae_cli_compatibility": (
            "unavailable" if not tool["installed"] else "unverifiable"
        ),
        "doctor_contract": "not_observed",
        "config_v3": unavailable_check.copy(),
        "local_configuration": unavailable_check.copy(),
        "provider_identity": unavailable_check.copy(),
        "configured_readiness": unavailable_readiness.copy(),
        "role_route_readiness": unavailable_readiness.copy(),
        "mcp_registration": tool["mcp_registration"]["status"],
    }
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["doctor"] = skipped_probe("executable_missing")
        return tool
    version_probe = json_probe(
        [tool["executable"], "version", "--json"], repository, timeout_seconds
    )
    tool["probes"]["version"] = normalized_probe(version_probe)
    tool["version"] = version_from_probe(version_probe)
    mulgae_contract = mulgae_native_contract(tool["version"])
    tool["version_supported"] = mulgae_contract is not None
    unavailable_readiness["reason_codes"] = [
        "doctor_contract_not_observed"
        if not version_probe["ok"] or mulgae_contract
        else "unsupported_native_version"
    ]
    tool["health"]["configured_readiness"] = unavailable_readiness.copy()
    tool["health"]["role_route_readiness"] = unavailable_readiness.copy()
    project_config, local_config = tool["configuration"][:2]
    unsafe_configuration = any(
        entry["symlinked"] for entry in (project_config, local_config)
    )
    missing_configuration = not all(
        entry["present"] for entry in (project_config, local_config)
    )
    if unsafe_configuration or missing_configuration:
        tool["probes"]["doctor"] = skipped_probe(
            "configuration_symlinked"
            if unsafe_configuration
            else "configuration_missing"
        )
        tool["health"]["mulgae_cli_compatibility"] = (
            "compatible"
            if version_probe["ok"]
            and tool["version_supported"]
            and tool["platform"]["supported"]
            else "incompatible"
        )
        both_missing = not project_config["present"] and not local_config["present"]
        tool["status"] = (
            "installed"
            if both_missing
            and not unsafe_configuration
            and tool["health"]["mulgae_cli_compatibility"] == "compatible"
            else "degraded"
        )
        return tool
    if not version_probe["ok"]:
        tool["probes"]["doctor"] = skipped_probe("version_probe_failed")
        tool["health"]["mulgae_cli_compatibility"] = "incompatible"
        tool["status"] = "degraded"
        return tool
    doctor_probe = json_probe(
        [tool["executable"], "doctor", "--output", "json"],
        repository,
        timeout_seconds,
    )
    normalized_doctor = normalize_mulgae_doctor(doctor_probe, mulgae_contract)
    tool["probes"]["doctor"] = normalized_doctor

    both_missing = not project_config["present"] and not local_config["present"]
    doctor_result = normalized_doctor.get("result")
    doctor_payload = (
        doctor_result.get("doctor") if isinstance(doctor_result, dict) else None
    )
    mulgae_cli_compatible = (
        version_probe["ok"]
        and tool["version_supported"]
        and tool["platform"]["supported"]
    )
    health = tool["health"]
    health["mulgae_cli_compatibility"] = (
        "compatible" if mulgae_cli_compatible else "incompatible"
    )
    doctor_supported = normalized_doctor.get("doctor_capability") == "supported"
    doctor_command_ok = normalized_doctor["ok"]
    doctor_capability = normalized_doctor.get("doctor_capability")
    command_error = normalized_doctor.get("error_code")
    if command_error in {"unsupported_native_version", "unsupported_output_schema"}:
        health["doctor_contract"] = "not_observed"
    elif doctor_capability in {"supported", "unsupported", "invalid"}:
        health["doctor_contract"] = doctor_capability
    else:
        health["doctor_contract"] = "not_observed"
    offline_ready = False
    if doctor_supported and isinstance(doctor_payload, dict):
        diagnostic_codes = mulgae_reason_codes(
            doctor_probe["result"]["result"]["doctor"].get("diagnostics")
        )
        gaps = mulgae_prerequisite_gaps(doctor_payload, diagnostic_codes)
        health["prerequisite_gaps"] = gaps
        if gaps["herdr_zcode"]:
            health["prerequisite_continuations"] = {
                "herdr_zcode": {
                    "skill": "aquarium:dev-setup-global",
                    "component": "herdr-zcode",
                }
            }
        offline_ready = mulgae_offline_ready(
            doctor_payload, diagnostic_codes + normalized_doctor.get("reason_codes", [])
        )
        for name in (
            "config_v3",
            "local_configuration",
            "provider_identity",
            "configured_readiness",
            "role_route_readiness",
        ):
            value = doctor_payload.get(name)
            if isinstance(value, dict):
                health[name] = value
        inventory = doctor_payload.get("provider_inventory")
        if isinstance(inventory, list):
            tool["provider_inventory"] = inventory
    else:
        if command_error in {"unsupported_native_version", "unsupported_output_schema"}:
            capability_reason = command_error
        elif health["doctor_contract"] == "invalid":
            capability_reason = "doctor_contract_invalid"
        elif health["doctor_contract"] == "unsupported":
            capability_reason = "doctor_contract_unsupported"
        else:
            capability_reason = "doctor_contract_not_observed"
        unsupported = {
            "status": "unverifiable",
            "reason_codes": [capability_reason],
        }
        health["config_v3"] = unsupported.copy()
        health["local_configuration"] = unsupported.copy()
        health["provider_identity"] = unsupported.copy()
        unsupported_readiness = {
            "state": "unverified",
            "exit_code": 4,
            "reason_codes": [capability_reason],
        }
        health["configured_readiness"] = unsupported_readiness.copy()
        health["role_route_readiness"] = unsupported_readiness.copy()

    mcp_status = tool["mcp_registration"]["status"]
    mcp_blocks = (expected_mcp_scope != "none" and mcp_status == "degraded") or (
        require_mcp and mcp_status != "configured"
    )
    if (
        mulgae_cli_compatible
        and doctor_supported
        and doctor_command_ok
        and offline_ready
        and not mcp_blocks
    ):
        tool["status"] = "configured"
    elif (
        both_missing
        and mulgae_cli_compatible
        and doctor_supported
        and doctor_command_ok
        and not mcp_blocks
    ):
        tool["status"] = "installed"
    else:
        tool["status"] = "degraded"
    return tool


def inspect_sorage(
    repository: Path,
    timeout_seconds: float,
    include_readiness: bool = False,
    agent_skill: dict[str, Any] | None = None,
    upgrade_preflight_complete: bool = False,
    *,
    start_exchange_skill: dict[str, Any] | None = None,
    join_exchange_skill: dict[str, Any] | None = None,
    supervise_channel_skill: dict[str, Any] | None = None,
    report_channel_skill: dict[str, Any] | None = None,
    host: str = "codex",
) -> dict[str, Any]:
    tool = base_tool("sorage")
    tool["version_supported"] = False
    tool["platform"] = {
        "system": platform.system(),
        "machine": platform.machine(),
        "supported": platform.system() == "Darwin"
        and platform.machine() in {"arm64", "aarch64"},
    }
    skills = {
        "use-sorage": (
            agent_skill
            if agent_skill is not None
            else inspect_agent_skill("use-sorage", SORAGE_SKILL_FILES)
        ),
        "start-exchange": (
            start_exchange_skill
            if start_exchange_skill is not None
            else trusted_skill_presence("start-exchange")
        ),
        "join-exchange": (
            join_exchange_skill
            if join_exchange_skill is not None
            else trusted_skill_presence("join-exchange")
        ),
        "supervise-channel": (
            supervise_channel_skill
            if supervise_channel_skill is not None
            else trusted_skill_presence("supervise-channel")
        ),
        "report-channel": (
            report_channel_skill
            if report_channel_skill is not None
            else trusted_skill_presence("report-channel")
        ),
    }
    tool["agent_skill"] = skills["use-sorage"]
    tool["agent_skills"] = skills
    tool["global_skill_readiness"] = (
        "ready"
        if all(agent_skill_ready(entry) for entry in skills.values())
        else "degraded"
    )
    tool["mcp_registration"] = inspect_sorage_mcp(
        repository, tool["executable"], timeout_seconds, host=host
    )
    configuration = configuration_entry(
        repository,
        ".sorage/",
        timeout_seconds,
        ignored=ignored_by_root_gitignore(repository, ".sorage/", timeout_seconds),
    )
    configuration["tracked"] = tracked_under_git(repository, ".sorage", timeout_seconds)
    configuration["unignored"] = untracked_under_git(
        repository, ".sorage", timeout_seconds
    )
    configuration["tree_symlinked"] = managed_directory_tree_symlinked(
        repository / ".sorage", repository
    )
    tool["configuration"] = [configuration]
    tool["initialization_status"] = "not_applicable"
    tool["project_registration"] = {
        "status": "not_applicable",
        "project_slug": None,
        "project_status": None,
        "binding_kind": None,
    }
    tool["readiness_status"] = "not_applicable"
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["doctor"] = skipped_probe("executable_missing")
        tool["probes"]["project_resolve"] = skipped_probe("executable_missing")
        return tool

    version_probe = json_probe(
        [tool["executable"], "version", "--json"],
        repository,
        timeout_seconds,
        error_json_on_stderr=True,
    )
    tool["probes"]["version"] = normalize_sorage_version(version_probe)
    version_result = version_probe.get("result")
    tool["version"] = (
        version_from_probe(version_probe)
        if isinstance(version_result, dict) and version_result.get("name") == "sorage"
        else None
    )
    tool["version_supported"] = supported_sorage_version(tool["version"])
    compatible = bool(
        version_probe["ok"]
        and tool["probes"]["version"]["contract_valid"]
        and tool["version_supported"]
        and tool["platform"]["supported"]
    )
    if not compatible:
        tool["probes"]["doctor"] = skipped_probe("unsupported_runtime")
        tool["probes"]["project_resolve"] = skipped_probe("unsupported_runtime")
        tool["status"] = "degraded"
        tool["readiness_status"] = "degraded"
        return tool

    if not include_readiness:
        tool["probes"]["doctor"] = skipped_probe("not_requested")
        tool["probes"]["project_resolve"] = skipped_probe("not_requested")
        tool["initialization_status"] = "not_inspected"
        tool["project_registration"]["status"] = "not_inspected"
        tool["readiness_status"] = "not_inspected"
        return tool

    preflight_probe, upgrade_state = sorage_preflight(
        tool["executable"], repository, timeout_seconds
    )
    tool["probes"]["preflight"] = preflight_probe
    reason = sorage_upgrade_skip_reason(upgrade_state, upgrade_preflight_complete)
    if reason is not None:
        tool["probes"]["doctor"] = skipped_probe(reason)
        tool["probes"]["project_resolve"] = skipped_probe(reason)
        tool["initialization_status"] = "not_inspected"
        tool["project_registration"]["status"] = "not_inspected"
        tool["readiness_status"] = "not_inspected"
        if upgrade_state == "fresh":
            tool["initialization_status"] = "not_initialized"
            tool["readiness_status"] = "initialization_required"
            tool["status"] = "installed"
        elif upgrade_state in {"unsupported", "unverifiable"}:
            tool["status"] = "degraded"
        return tool

    doctor_probe = json_probe(
        [tool["executable"], "doctor", "--json"],
        repository,
        timeout_seconds,
        error_json_on_stderr=True,
    )
    normalized_doctor, initialized, blocking_count = normalize_sorage_doctor(
        doctor_probe
    )
    tool["probes"]["doctor"] = normalized_doctor
    if initialized is False:
        tool["initialization_status"] = "not_initialized"
        tool["probes"]["project_resolve"] = skipped_probe("not_initialized")
        tool["project_registration"]["status"] = "not_inspected"
        tool["status"] = "installed"
        tool["readiness_status"] = "initialization_required"
        return tool
    if initialized is not True or blocking_count is None:
        tool["initialization_status"] = "unverifiable"
        tool["probes"]["project_resolve"] = skipped_probe("initialization_unverifiable")
        tool["project_registration"]["status"] = "not_inspected"
        tool["status"] = "degraded"
        tool["readiness_status"] = "degraded"
        return tool

    tool["initialization_status"] = "initialized"
    if blocking_count:
        tool["probes"]["project_resolve"] = skipped_probe("doctor_blocking")
        tool["project_registration"]["status"] = "not_inspected"
        tool["status"] = "degraded"
        tool["readiness_status"] = "degraded"
        return tool

    resolution_probe = json_probe(
        [
            tool["executable"],
            "project",
            "resolve",
            "--path",
            str(repository),
            "--json",
        ],
        repository,
        timeout_seconds,
        error_json_on_stderr=True,
    )
    normalized_resolution, resolution = normalize_sorage_project_resolution(
        resolution_probe
    )
    tool["probes"]["project_resolve"] = normalized_resolution
    if resolution is None:
        tool["project_registration"]["status"] = "unverifiable"
        if normalized_resolution.get("contract_valid"):
            tool["status"] = "installed"
            tool["readiness_status"] = "resolution_error"
        else:
            tool["status"] = "degraded"
            tool["readiness_status"] = "degraded"
        return tool
    if resolution["kind"] == "unregistered_workspace":
        tool["project_registration"]["status"] = "unregistered"
        tool["status"] = "installed"
        tool["readiness_status"] = "registration_required"
        return tool

    tool["project_registration"] = {
        "status": "registered",
        "project_slug": resolution["project_slug"],
        "project_status": resolution["project_status"],
        "binding_kind": resolution["binding_kind"],
    }
    ready = bool(
        resolution["project_status"] == "active"
        and resolution["binding_kind"] == "git_repository"
        and agent_skill_ready(tool["agent_skill"])
        and configuration["ignored"]
        and not configuration["tracked"]
        and not configuration["unignored"]
        and not configuration["symlinked"]
        and not configuration["tree_symlinked"]
    )
    tool["status"] = "configured" if ready else "installed"
    tool["readiness_status"] = "ready" if ready else "degraded"
    return tool


def classify_gaori_mcp_scope(
    probe: dict[str, Any],
    gaori_executable: str | None,
    repository: Path,
    scope: str,
) -> dict[str, Any]:
    if not probe["ok"]:
        return failed_mcp_scope(probe)
    result = probe.get("result")
    transport = result.get("transport") if isinstance(result, dict) else None
    if not isinstance(result, dict) or not isinstance(transport, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}

    args = transport.get("args")
    repository_bound = scope == "global"
    arguments_match = False
    if isinstance(args, list) and all(isinstance(argument, str) for argument in args):
        if scope == "global":
            arguments_match = args == ["mcp"]
        elif len(args) == 3 and args[0] == "--repo" and args[2] == "mcp":
            try:
                repository_bound = Path(args[1]).expanduser().resolve() == repository
            except OSError:
                repository_bound = False
            arguments_match = repository_bound
    raw_cwd = transport.get("cwd", result.get("cwd"))
    cwd_unbound = raw_cwd in {None, ""}
    resolved_command = resolve_mcp_command(transport.get("command"))
    tool_timeout = result.get("tool_timeout_sec")
    binary_matches = bool(
        resolved_command
        and gaori_executable
        and resolved_command == Path(gaori_executable).resolve()
    )
    registration = {
        "status": "degraded",
        "enabled": result.get("enabled") is True,
        "stdio": transport.get("type") == "stdio",
        "repository_bound": repository_bound,
        "arguments_match": arguments_match,
        "cwd_unbound": cwd_unbound,
        "command_resolvable": resolved_command is not None,
        "binary_matches_selected": binary_matches,
        "tool_timeout_sec": tool_timeout,
    }
    if (
        registration["enabled"]
        and registration["stdio"]
        and arguments_match
        and cwd_unbound
        and binary_matches
        and (tool_timeout is None or (finite_number(tool_timeout) and tool_timeout > 0))
    ):
        registration["status"] = "configured"
    else:
        registration["reason"] = "registration_mismatch"
    return registration


def classify_sorage_mcp_scope(
    probe: dict[str, Any], executable: str | None, repository: Path, scope: str
) -> dict[str, Any]:
    if not probe["ok"]:
        return failed_mcp_scope(probe)
    result = probe.get("result")
    transport = result.get("transport") if isinstance(result, dict) else None
    if not isinstance(transport, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}
    command = resolve_mcp_command(transport.get("command"))
    env = transport.get("env", {})
    if env is None:
        env = {}
    if not isinstance(env, dict):
        return {"status": "degraded", "reason": "invalid_registration_result"}
    # A custom CLI home needs an explicit matching server environment.
    # Default registration remains configuration evidence, not live attachment proof.
    try:
        expected_home = Path(
            os.environ.get("SORAGE_HOME") or Path.home() / ".sorage"
        ).expanduser()
        raw_home = env.get("SORAGE_HOME")
        home_matches = (
            (repository / expected_home).resolve()
            == (Path.home() / ".sorage").resolve()
            if raw_home is None
            else (
                isinstance(raw_home, str)
                and Path(raw_home).is_absolute()
                and Path(raw_home).resolve() == (repository / expected_home).resolve()
            )
        )
    except (OSError, RuntimeError, ValueError):
        home_matches = False
    timeout = result.get("tool_timeout_sec")
    valid = (
        result.get("enabled") is True
        and transport.get("type") == "stdio"
        and transport.get("args") == ["mcp"]
        and command is not None
        and executable is not None
        and command == Path(executable).resolve()
        and home_matches is not False
        and (timeout is None or (finite_number(timeout) and timeout > 0))
    )
    return {
        "status": "configured" if valid else "degraded",
        "installation_matches_selected": home_matches,
        **({} if valid else {"reason": "registration_mismatch"}),
    }


def load_agy_mcp_config(
    config_path: Path, boundary: Path | None = None
) -> tuple[dict[str, Any] | None, str | None, bool]:
    if boundary is not None:
        present, symlinked = safe_managed_file_state(config_path, boundary)
        if symlinked:
            return None, "configuration_symlinked", False
        if not present:
            return None, "registration_not_found", False
    else:
        if skill_root_symlinked(config_path.parent) or config_path.is_symlink():
            return None, "configuration_symlinked", False
        if not config_path.exists():
            return None, "registration_not_found", False
        if not config_path.is_file():
            return None, "configuration_not_regular_file", False
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None, "invalid_json", False
    if not isinstance(data, dict):
        return None, "invalid_registration_result", False
    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        return None, "invalid_registration_result", False
    has_type_name = any(
        isinstance(entry, dict) and "$typeName" in entry for entry in servers.values()
    )
    return servers, None, has_type_name


def classify_agy_mcp_entry(
    name: str,
    server: Any,
    executable: str | None,
    repository: Path,
    scope: str,
    *,
    config_path: Path,
    config_has_type_name: bool = False,
) -> dict[str, Any]:
    if not isinstance(server, dict):
        return {
            "status": "degraded",
            "host": "agy",
            "config_path": str(config_path),
            "reason": "invalid_registration_result",
        }
    disabled = server.get("disabled") is True
    if disabled:
        return {
            "status": "degraded",
            "host": "agy",
            "config_path": str(config_path),
            "enabled": False,
            "reason": "registration_disabled",
            "preserves_type_name": config_has_type_name or "$typeName" in server,
        }
    resolved_command = resolve_mcp_command(server.get("command"))
    binary_matches = bool(
        resolved_command
        and executable
        and resolved_command == Path(executable).resolve()
    )
    args = server.get("args")
    args_list = (
        args
        if isinstance(args, list) and all(isinstance(item, str) for item in args)
        else None
    )
    raw_cwd = server.get("cwd")
    env = server.get("env")
    if env is None:
        env = {}
    if not isinstance(env, dict):
        return {
            "status": "degraded",
            "host": "agy",
            "config_path": str(config_path),
            "reason": "invalid_registration_result",
        }
    lazy_flag = server.get("lazyLoad")
    eager_flag = server.get("eager")
    lazy_load = not (lazy_flag is False or eager_flag is True)
    timeout = server.get("timeoutSeconds")
    has_type_name = "$typeName" in server
    base: dict[str, Any] = {
        "status": "degraded",
        "host": "agy",
        "config_path": str(config_path),
        "enabled": True,
        "command_resolvable": resolved_command is not None,
        "binary_matches_selected": binary_matches,
        "lazy_load": lazy_load,
        "timeout_seconds": timeout,
        "has_type_name": has_type_name,
        "preserves_type_name": config_has_type_name or has_type_name,
    }
    if name == "mulgae":
        args_ok = False
        cwd_ok = True
        if args_list is not None:
            if scope == "global":
                args_ok = args_list == ["mcp"]
                cwd_ok = raw_cwd in {None, ""}
            else:
                if args_list == ["mcp"]:
                    args_ok = True
                    try:
                        cwd_ok = (
                            raw_cwd in {None, ""}
                            or isinstance(raw_cwd, str)
                            and Path(raw_cwd).expanduser().resolve() == repository
                        )
                    except OSError:
                        cwd_ok = False
                elif len(args_list) == 3 and args_list[:2] == [
                    "mcp",
                    "--project-root",
                ]:
                    try:
                        args_ok = (
                            Path(args_list[2]).expanduser().resolve() == repository
                        )
                    except OSError:
                        args_ok = False
        env_vars = server.get("env_vars", server.get("envVars", []))
        raw_haepari = env.get("HAEPARI_HOME")
        haepari_env_valid = raw_haepari is None or (
            isinstance(raw_haepari, str) and bool(raw_haepari.strip())
        )
        haepari_configured = bool(
            (isinstance(raw_haepari, str) and raw_haepari.strip())
            or (isinstance(env_vars, list) and "HAEPARI_HOME" in env_vars)
        )
        timeout_ok = finite_number(timeout) and timeout >= MULGAE_MCP_TOOL_TIMEOUT_SEC
        base.update(
            {
                "arguments_match": args_ok,
                "cwd_bound": cwd_ok,
                "haepari_home_configured": haepari_configured,
                "timeout_sufficient": timeout_ok,
            }
        )
        if (
            binary_matches
            and args_ok
            and cwd_ok
            and lazy_load
            and timeout_ok
            and haepari_env_valid
        ):
            base["status"] = "configured"
        else:
            base["reason"] = (
                "lazy_load_disabled"
                if not lazy_load
                else "timeout_below_minimum"
                if not timeout_ok
                else "registration_mismatch"
            )
        return base
    if name == "gaori":
        args_ok = False
        cwd_ok = True
        if args_list is not None:
            if scope == "global":
                args_ok = args_list == ["mcp"]
                cwd_ok = raw_cwd in {None, ""}
            else:
                if args_list == ["mcp"]:
                    args_ok = True
                    try:
                        cwd_ok = (
                            raw_cwd in {None, ""}
                            or isinstance(raw_cwd, str)
                            and Path(raw_cwd).expanduser().resolve() == repository
                        )
                    except OSError:
                        cwd_ok = False
                elif (
                    len(args_list) == 3
                    and args_list[0] == "--repo"
                    and args_list[2] == "mcp"
                ):
                    try:
                        args_ok = (
                            Path(args_list[1]).expanduser().resolve() == repository
                        )
                    except OSError:
                        args_ok = False
        timeout_ok = timeout == -1 or (
            finite_number(timeout) and timeout >= AGY_GAORI_MCP_TIMEOUT_SEC
        )
        base.update(
            {
                "arguments_match": args_ok,
                "cwd_bound": cwd_ok,
                "timeout_sufficient": timeout_ok,
            }
        )
        if binary_matches and args_ok and cwd_ok and lazy_load and timeout_ok:
            base["status"] = "configured"
        else:
            base["reason"] = (
                "lazy_load_disabled"
                if not lazy_load
                else "timeout_below_minimum"
                if not timeout_ok
                else "registration_mismatch"
            )
        return base
    if name == "sorage":
        args_ok = args_list == ["mcp"]
        try:
            expected_home = Path(
                os.environ.get("SORAGE_HOME") or Path.home() / ".sorage"
            ).expanduser()
            raw_home = env.get("SORAGE_HOME")
            home_matches = (
                (repository / expected_home).resolve()
                == (Path.home() / ".sorage").resolve()
                if raw_home is None
                else (
                    isinstance(raw_home, str)
                    and Path(raw_home).is_absolute()
                    and Path(raw_home).resolve()
                    == (repository / expected_home).resolve()
                )
            )
        except (OSError, RuntimeError, ValueError):
            home_matches = False
        timeout_ok = (
            timeout is None or timeout == -1 or (finite_number(timeout) and timeout > 0)
        )
        base.update(
            {
                "arguments_match": args_ok,
                "installation_matches_selected": home_matches,
                "mandatory_lazy_load": True,
            }
        )
        if binary_matches and args_ok and lazy_load and home_matches and timeout_ok:
            base["status"] = "configured"
        else:
            base["reason"] = (
                "lazy_load_required" if not lazy_load else "registration_mismatch"
            )
        return base
    raise ValueError(f"unsupported AGY MCP component: {name}")


def inspect_agy_global_mcp_scope(
    name: str, executable: str | None, root: Path
) -> dict[str, Any]:
    config_path = Path.home() / ".gemini" / "config" / "mcp_config.json"
    servers, error_reason, has_type_name = load_agy_mcp_config(config_path)
    if error_reason is not None:
        if error_reason == "registration_not_found":
            return {
                "status": "missing",
                "host": "agy",
                "config_path": str(config_path),
                "reason": error_reason,
            }
        return {
            "status": "unverifiable"
            if error_reason == "configuration_symlinked"
            else "degraded",
            "host": "agy",
            "config_path": str(config_path),
            "reason": error_reason,
        }
    assert servers is not None
    if name not in servers:
        return {
            "status": "missing",
            "host": "agy",
            "config_path": str(config_path),
            "reason": "registration_not_found",
            "preserves_type_name": has_type_name,
        }
    return classify_agy_mcp_entry(
        name,
        servers[name],
        executable,
        root,
        "global",
        config_path=config_path,
        config_has_type_name=has_type_name,
    )


def inspect_agy_scoped_mcp(
    name: str, repository: Path, executable: str | None
) -> dict[str, Any]:
    global_reg = inspect_agy_global_mcp_scope(name, executable, repository)
    workspace_path = repository / ".agents" / "mcp_config.json"
    workspace_present, workspace_symlinked = safe_managed_file_state(
        workspace_path, repository
    )
    if workspace_symlinked:
        local_reg: dict[str, Any] = {
            "status": "unverifiable",
            "host": "agy",
            "config_path": str(workspace_path),
            "reason": "project_configuration_symlinked",
        }
    elif not workspace_present:
        local_reg = {
            "status": "missing",
            "host": "agy",
            "config_path": str(workspace_path),
            "reason": "project_configuration_missing",
        }
    else:
        servers, error_reason, has_type_name = load_agy_mcp_config(
            workspace_path, boundary=repository
        )
        if error_reason is not None:
            local_reg = {
                "status": "degraded",
                "host": "agy",
                "config_path": str(workspace_path),
                "reason": error_reason,
            }
        elif servers is None or name not in servers:
            local_reg = {
                "status": "missing",
                "host": "agy",
                "config_path": str(workspace_path),
                "reason": "registration_not_found",
                "preserves_type_name": has_type_name,
            }
        else:
            local_reg = classify_agy_mcp_entry(
                name,
                servers[name],
                executable,
                repository,
                "local",
                config_path=workspace_path,
                config_has_type_name=has_type_name,
            )
    local_reg.update(
        {
            "project_config_present": workspace_present,
            "project_config_symlinked": workspace_symlinked,
        }
    )
    if workspace_symlinked:
        status, effective_scope, reason = (
            "unverifiable",
            "unverifiable",
            "project_configuration_symlinked",
        )
    elif local_reg["status"] != "missing":
        status, effective_scope, reason = (
            local_reg["status"],
            "local",
            local_reg.get("reason"),
        )
    elif global_reg["status"] != "missing":
        status, effective_scope, reason = (
            global_reg["status"],
            "global",
            global_reg.get("reason"),
        )
    else:
        status, effective_scope, reason = (
            "missing",
            "none",
            "registration_not_found",
        )
    result: dict[str, Any] = {
        "status": status,
        "host": "agy",
        "preferred_scope": "global",
        "effective_scope": effective_scope,
        "local_confirmation_required": None
        if workspace_symlinked
        else local_reg["status"] != "missing",
        "global": global_reg,
        "local": local_reg,
    }
    if reason:
        result["reason"] = reason
    return result


def _load_json_dict(
    config_path: Path, boundary: Path | None = None
) -> tuple[dict[str, Any] | None, str | None]:
    if boundary is not None:
        present, symlinked = safe_managed_file_state(config_path, boundary)
        if symlinked:
            return None, "configuration_symlinked"
        if not present:
            return None, "registration_not_found"
    else:
        if skill_root_symlinked(config_path.parent) or config_path.is_symlink():
            return None, "configuration_symlinked"
        if not config_path.exists():
            return None, "registration_not_found"
        if not config_path.is_file():
            return None, "configuration_not_regular_file"
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None, "invalid_json"
    if not isinstance(data, dict):
        return None, "invalid_registration_result"
    return data, None


def _mcp_server_is_disabled(server: Any) -> bool:
    if not isinstance(server, dict):
        return False
    return (
        server.get("disabled") is True
        or server.get("enabled") is False
        or server.get("enable") is False
    )


def _mcp_command_signature(server: Any) -> tuple[str, tuple[str, ...]] | None:
    if not isinstance(server, dict) or _mcp_server_is_disabled(server):
        return None
    command = server.get("command")
    if not isinstance(command, str) or not command.strip():
        return None
    raw_args = server.get("args")
    if raw_args is None:
        args_list: list[str] = []
    elif isinstance(raw_args, list) and all(isinstance(item, str) for item in raw_args):
        args_list = list(raw_args)
    else:
        return None
    resolved = resolve_mcp_command(command)
    normalized_cmd = str(resolved) if resolved is not None else command.strip()
    return normalized_cmd, tuple(args_list)


def _claude_entry_matches_component(
    key: str, server: Any, name: str, executable: str | None
) -> bool:
    if key == name or key == f"plugin:{name}:{name}" or key.endswith(f":{name}"):
        return True
    if not isinstance(server, dict):
        return False
    command = server.get("command")
    resolved = resolve_mcp_command(command)
    if executable and resolved is not None:
        try:
            if resolved == Path(executable).resolve():
                return True
        except OSError:
            pass
    if isinstance(command, str) and command.strip():
        base = Path(command.strip()).name
        args = server.get("args")
        if base == name and isinstance(args, list) and "mcp" in args:
            return True
    return False


def _collect_claude_mcp_candidates(
    name: str,
    executable: str | None,
    repository: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    claude_json = effective_claude_json_path()
    claude_dir = effective_claude_config_dir()
    entries: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    global_sources = (
        claude_json,
        claude_dir / "settings.json",
        claude_dir / ".mcp.json",
    )
    claude_json_doc: dict[str, Any] | None = None
    for path in global_sources:
        doc, err = _load_json_dict(path)
        if err is not None:
            if err != "registration_not_found":
                errors.append({"scope": "global", "source": str(path), "reason": err})
            continue
        assert doc is not None
        if path == claude_json:
            claude_json_doc = doc
        servers = doc.get("mcpServers")
        if isinstance(servers, dict):
            for key, server in servers.items():
                if _claude_entry_matches_component(key, server, name, executable):
                    entries.append(
                        {
                            "scope": "global",
                            "source": str(path),
                            "key": key,
                            "server": server,
                            "signature": _mcp_command_signature(server),
                            "kind": "mcp_server",
                        }
                    )
        enabled_plugins = doc.get("enabledPlugins")
        if isinstance(enabled_plugins, dict):
            for plugin_key, enabled in enabled_plugins.items():
                if enabled is True and (
                    plugin_key == name or plugin_key.startswith(f"{name}@")
                ):
                    entries.append(
                        {
                            "scope": "global",
                            "source": str(path),
                            "key": f"plugin:{plugin_key}",
                            "server": {"plugin": plugin_key, "enabled": True},
                            "signature": None,
                            "kind": "plugin",
                        }
                    )

    if repository is not None:
        repo_mcp = repository / ".mcp.json"
        doc, err = _load_json_dict(repo_mcp, boundary=repository)
        if err is not None:
            if err != "registration_not_found":
                errors.append(
                    {
                        "scope": "local",
                        "source": str(repo_mcp),
                        "reason": (
                            "project_configuration_symlinked"
                            if err == "configuration_symlinked"
                            else err
                        ),
                    }
                )
        elif doc is not None:
            servers = doc.get("mcpServers")
            if isinstance(servers, dict):
                for key, server in servers.items():
                    if _claude_entry_matches_component(key, server, name, executable):
                        entries.append(
                            {
                                "scope": "local",
                                "source": str(repo_mcp),
                                "key": key,
                                "server": server,
                                "signature": _mcp_command_signature(server),
                                "kind": "mcp_server",
                            }
                        )
        if claude_json_doc is not None and isinstance(
            claude_json_doc.get("projects"), dict
        ):
            repo_resolved = repository.resolve()
            for proj_path_raw, proj_cfg in claude_json_doc["projects"].items():
                if not isinstance(proj_path_raw, str) or not isinstance(proj_cfg, dict):
                    continue
                try:
                    if Path(proj_path_raw).expanduser().resolve() != repo_resolved:
                        continue
                except OSError:
                    continue
                servers = proj_cfg.get("mcpServers")
                if isinstance(servers, dict):
                    for key, server in servers.items():
                        if _claude_entry_matches_component(
                            key, server, name, executable
                        ):
                            entries.append(
                                {
                                    "scope": "local",
                                    "source": str(claude_json),
                                    "key": key,
                                    "server": server,
                                    "signature": _mcp_command_signature(server),
                                    "kind": "mcp_server",
                                }
                            )

    return entries, errors


def _find_claude_duplicate_entries(
    entries: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], str | None]:
    enabled_entries = [
        entry
        for entry in entries
        if entry["kind"] == "plugin" or not _mcp_server_is_disabled(entry["server"])
    ]
    if len(enabled_entries) <= 1:
        return [], None
    sig_groups: dict[tuple[str, tuple[str, ...]], list[dict[str, Any]]] = {}
    scope_groups: dict[str, list[dict[str, Any]]] = {}
    for entry in enabled_entries:
        scope_groups.setdefault(entry["scope"], []).append(entry)
        if entry["signature"] is not None:
            sig_groups.setdefault(entry["signature"], []).append(entry)

    dup_items: list[dict[str, Any]] = []
    seen_ids: set[tuple[str, str, str]] = set()
    has_sig_dup = False
    for group in sig_groups.values():
        if len(group) > 1:
            has_sig_dup = True
            for item in group:
                marker = (item["scope"], item["source"], item["key"])
                if marker not in seen_ids:
                    seen_ids.add(marker)
                    dup_items.append(
                        {
                            "scope": item["scope"],
                            "source": item["source"],
                            "key": item["key"],
                            "signature": [
                                item["signature"][0],
                                *item["signature"][1],
                            ],
                        }
                    )
    for group in scope_groups.values():
        if len(group) > 1:
            for item in group:
                marker = (item["scope"], item["source"], item["key"])
                if marker not in seen_ids:
                    seen_ids.add(marker)
                    dup_items.append(
                        {
                            "scope": item["scope"],
                            "source": item["source"],
                            "key": item["key"],
                            **(
                                {
                                    "signature": [
                                        item["signature"][0],
                                        *item["signature"][1],
                                    ]
                                }
                                if item["signature"] is not None
                                else {}
                            ),
                        }
                    )
    if not dup_items:
        return [], None
    reason = "duplicate_mcp_signature" if has_sig_dup else "duplicate_mcp_registration"
    return dup_items, reason


def classify_claude_mcp_entry(
    name: str,
    server: Any,
    executable: str | None,
    repository: Path,
    scope: str,
    *,
    config_path: str,
    entry_key: str,
    kind: str = "mcp_server",
) -> dict[str, Any]:
    if kind == "plugin":
        return {
            "status": "configured",
            "host": "claude",
            "config_path": config_path,
            "entry_key": entry_key,
            "enabled": True,
            "launcher_kind": "plugin",
        }
    if not isinstance(server, dict):
        return {
            "status": "degraded",
            "host": "claude",
            "config_path": config_path,
            "entry_key": entry_key,
            "reason": "invalid_registration_result",
        }
    if _mcp_server_is_disabled(server):
        return {
            "status": "degraded",
            "host": "claude",
            "config_path": config_path,
            "entry_key": entry_key,
            "enabled": False,
            "reason": "registration_disabled",
        }
    transport_type = server.get("type")
    if transport_type is not None and transport_type != "stdio":
        return {
            "status": "degraded",
            "host": "claude",
            "config_path": config_path,
            "entry_key": entry_key,
            "enabled": True,
            "reason": "unsupported_transport",
        }
    resolved_command = resolve_mcp_command(server.get("command"))
    binary_matches = bool(
        resolved_command
        and executable
        and resolved_command == Path(executable).resolve()
    )
    args = server.get("args")
    args_list = (
        args
        if isinstance(args, list) and all(isinstance(item, str) for item in args)
        else None
    )
    raw_cwd = server.get("cwd")
    env = server.get("env")
    if env is None:
        env = {}
    if not isinstance(env, dict):
        return {
            "status": "degraded",
            "host": "claude",
            "config_path": config_path,
            "entry_key": entry_key,
            "reason": "invalid_registration_result",
        }
    base: dict[str, Any] = {
        "status": "degraded",
        "host": "claude",
        "config_path": config_path,
        "entry_key": entry_key,
        "enabled": True,
        "command_resolvable": resolved_command is not None,
        "binary_matches_selected": binary_matches,
    }
    if name == "mulgae":
        args_ok = False
        cwd_ok = True
        if args_list is not None:
            if scope == "global":
                args_ok = args_list == ["mcp"]
                cwd_ok = raw_cwd in {None, ""}
            else:
                if args_list == ["mcp"]:
                    args_ok = True
                    try:
                        cwd_ok = (
                            raw_cwd in {None, ""}
                            or isinstance(raw_cwd, str)
                            and Path(raw_cwd).expanduser().resolve() == repository
                        )
                    except OSError:
                        cwd_ok = False
                elif len(args_list) == 3 and args_list[:2] == [
                    "mcp",
                    "--project-root",
                ]:
                    try:
                        args_ok = (
                            Path(args_list[2]).expanduser().resolve() == repository
                        )
                    except OSError:
                        args_ok = False
        raw_haepari = env.get("HAEPARI_HOME")
        haepari_env_valid = raw_haepari is None or (
            isinstance(raw_haepari, str) and bool(raw_haepari.strip())
        )
        base.update(
            {
                "arguments_match": args_ok,
                "cwd_bound": cwd_ok,
                "haepari_home_configured": isinstance(raw_haepari, str)
                and bool(raw_haepari.strip()),
            }
        )
        if binary_matches and args_ok and cwd_ok and haepari_env_valid:
            base["status"] = "configured"
        else:
            base["reason"] = "registration_mismatch"
        return base
    if name == "gaori":
        args_ok = False
        cwd_ok = True
        if args_list is not None:
            if scope == "global":
                args_ok = args_list == ["mcp"]
                cwd_ok = raw_cwd in {None, ""}
            else:
                if args_list == ["mcp"]:
                    args_ok = True
                    try:
                        cwd_ok = (
                            raw_cwd in {None, ""}
                            or isinstance(raw_cwd, str)
                            and Path(raw_cwd).expanduser().resolve() == repository
                        )
                    except OSError:
                        cwd_ok = False
                elif (
                    len(args_list) == 3
                    and args_list[0] == "--repo"
                    and args_list[2] == "mcp"
                ):
                    try:
                        args_ok = (
                            Path(args_list[1]).expanduser().resolve() == repository
                        )
                    except OSError:
                        args_ok = False
        base.update({"arguments_match": args_ok, "cwd_bound": cwd_ok})
        if binary_matches and args_ok and cwd_ok:
            base["status"] = "configured"
        else:
            base["reason"] = "registration_mismatch"
        return base
    if name == "sorage":
        args_ok = args_list == ["mcp"]
        try:
            expected_home = Path(
                os.environ.get("SORAGE_HOME") or Path.home() / ".sorage"
            ).expanduser()
            raw_home = env.get("SORAGE_HOME")
            home_matches = (
                (repository / expected_home).resolve()
                == (Path.home() / ".sorage").resolve()
                if raw_home is None
                else (
                    isinstance(raw_home, str)
                    and Path(raw_home).is_absolute()
                    and Path(raw_home).resolve()
                    == (repository / expected_home).resolve()
                )
            )
        except (OSError, RuntimeError, ValueError):
            home_matches = False
        base.update(
            {
                "arguments_match": args_ok,
                "installation_matches_selected": home_matches,
            }
        )
        if binary_matches and args_ok and home_matches:
            base["status"] = "configured"
        else:
            base["reason"] = "registration_mismatch"
        return base
    raise ValueError(f"unsupported Claude MCP component: {name}")


def inspect_claude_global_mcp_scope(
    name: str, executable: str | None, root: Path
) -> dict[str, Any]:
    entries, errors = _collect_claude_mcp_candidates(name, executable, repository=None)
    duplicates, dup_reason = _find_claude_duplicate_entries(entries)
    if duplicates:
        return {
            "status": "degraded",
            "host": "claude",
            "reason": dup_reason,
            "duplicates": duplicates,
        }
    if not entries:
        if errors:
            first_err = errors[0]
            return {
                "status": "unverifiable"
                if first_err["reason"] == "configuration_symlinked"
                else "degraded",
                "host": "claude",
                "config_path": first_err["source"],
                "reason": first_err["reason"],
            }
        return {
            "status": "missing",
            "host": "claude",
            "config_path": str(effective_claude_json_path()),
            "reason": "registration_not_found",
        }
    entry = entries[0]
    return classify_claude_mcp_entry(
        name,
        entry["server"],
        executable,
        root,
        "global",
        config_path=entry["source"],
        entry_key=entry["key"],
        kind=entry["kind"],
    )


def inspect_claude_scoped_mcp(
    name: str, repository: Path, executable: str | None
) -> dict[str, Any]:
    entries, errors = _collect_claude_mcp_candidates(
        name, executable, repository=repository
    )
    global_entries = [item for item in entries if item["scope"] == "global"]
    local_entries = [item for item in entries if item["scope"] == "local"]
    global_errors = [item for item in errors if item["scope"] == "global"]
    local_errors = [item for item in errors if item["scope"] == "local"]

    repo_mcp_present, repo_mcp_symlinked = safe_managed_file_state(
        repository / ".mcp.json", repository
    )

    global_dups, global_dup_reason = _find_claude_duplicate_entries(global_entries)
    if global_dups:
        global_reg: dict[str, Any] = {
            "status": "degraded",
            "host": "claude",
            "reason": global_dup_reason,
            "duplicates": global_dups,
        }
    elif global_entries:
        ge = global_entries[0]
        global_reg = classify_claude_mcp_entry(
            name,
            ge["server"],
            executable,
            repository,
            "global",
            config_path=ge["source"],
            entry_key=ge["key"],
            kind=ge["kind"],
        )
    elif global_errors:
        fe = global_errors[0]
        global_reg = {
            "status": "unverifiable"
            if fe["reason"] == "configuration_symlinked"
            else "degraded",
            "host": "claude",
            "config_path": fe["source"],
            "reason": fe["reason"],
        }
    else:
        global_reg = {
            "status": "missing",
            "host": "claude",
            "config_path": str(effective_claude_json_path()),
            "reason": "registration_not_found",
        }

    local_dups, local_dup_reason = _find_claude_duplicate_entries(local_entries)
    if repo_mcp_symlinked:
        local_reg: dict[str, Any] = {
            "status": "unverifiable",
            "host": "claude",
            "config_path": str(repository / ".mcp.json"),
            "reason": "project_configuration_symlinked",
        }
    elif local_dups:
        local_reg = {
            "status": "degraded",
            "host": "claude",
            "reason": local_dup_reason,
            "duplicates": local_dups,
        }
    elif local_entries:
        le = local_entries[0]
        local_reg = classify_claude_mcp_entry(
            name,
            le["server"],
            executable,
            repository,
            "local",
            config_path=le["source"],
            entry_key=le["key"],
            kind=le["kind"],
        )
    elif local_errors:
        fe = local_errors[0]
        local_reg = {
            "status": "unverifiable"
            if fe["reason"] == "project_configuration_symlinked"
            else "degraded",
            "host": "claude",
            "config_path": fe["source"],
            "reason": fe["reason"],
        }
    else:
        local_reg = {
            "status": "missing",
            "host": "claude",
            "config_path": str(repository / ".mcp.json"),
            "reason": "project_configuration_missing"
            if not repo_mcp_present
            else "registration_not_found",
        }
    local_reg.update(
        {
            "project_config_present": repo_mcp_present,
            "project_config_symlinked": repo_mcp_symlinked,
        }
    )

    cross_dups, cross_dup_reason = _find_claude_duplicate_entries(entries)
    if repo_mcp_symlinked:
        status, effective_scope, reason = (
            "unverifiable",
            "unverifiable",
            "project_configuration_symlinked",
        )
    elif cross_dups:
        status, effective_scope, reason = (
            "degraded",
            "local" if local_entries else "global",
            cross_dup_reason,
        )
    elif local_reg["status"] != "missing":
        status, effective_scope, reason = (
            local_reg["status"],
            "local",
            local_reg.get("reason"),
        )
    elif global_reg["status"] != "missing":
        status, effective_scope, reason = (
            global_reg["status"],
            "global",
            global_reg.get("reason"),
        )
    else:
        status, effective_scope, reason = (
            "missing",
            "none",
            "registration_not_found",
        )
    result: dict[str, Any] = {
        "status": status,
        "host": "claude",
        "preferred_scope": "global",
        "effective_scope": effective_scope,
        "local_confirmation_required": None
        if repo_mcp_symlinked
        else local_reg["status"] != "missing",
        "global": global_reg,
        "local": local_reg,
    }
    if cross_dups:
        result["duplicates"] = cross_dups
    if reason:
        result["reason"] = reason
    return result


def load_zcode_mcp_config(
    config_path: Path, boundary: Path | None = None
) -> tuple[dict[str, Any] | None, str | None]:
    doc, err = _load_json_dict(config_path, boundary=boundary)
    if err is not None:
        return None, err
    assert doc is not None
    mcp_block = doc.get("mcp")
    if mcp_block is None:
        return {}, None
    if not isinstance(mcp_block, dict):
        return None, "invalid_registration_result"
    servers = mcp_block.get("servers")
    if servers is None:
        return {}, None
    if not isinstance(servers, dict):
        return None, "invalid_registration_result"
    return servers, None


def classify_zcode_mcp_entry(
    name: str,
    server: Any,
    executable: str | None,
    repository: Path,
    scope: str,
    *,
    config_path: Path,
) -> dict[str, Any]:
    if not isinstance(server, dict):
        return {
            "status": "degraded",
            "host": "zcode",
            "config_path": str(config_path),
            "reason": "invalid_registration_result",
        }
    unknown_keys = sorted(set(server.keys()) - ZCODE_MCP_ALLOWED_KEYS)
    stripped_keys = sorted(set(server.keys()) & ZCODE_MCP_STRIPPED_OR_INVALID_KEYS)
    if server.get("enabled") is False or server.get("enable") is False:
        out: dict[str, Any] = {
            "status": "degraded",
            "host": "zcode",
            "config_path": str(config_path),
            "enabled": False,
            "reason": "registration_disabled",
        }
        if unknown_keys:
            out["invalid_keys"] = unknown_keys
        if stripped_keys:
            out["stripped_keys"] = stripped_keys
        return out
    transport_type = server.get("type")
    type_ok = transport_type is None or transport_type == "stdio"
    isolation = server.get("isolation")
    isolation_ok = isolation is None or isolation in {"session", "workspace"}
    protocol_version = server.get("protocolVersion")
    protocol_ok = protocol_version is None or protocol_version in {
        "auto",
        "legacy",
        "2026-07-28",
    }
    resolved_command = resolve_mcp_command(server.get("command"))
    binary_matches = bool(
        resolved_command
        and executable
        and resolved_command == Path(executable).resolve()
    )
    args = server.get("args")
    args_list = (
        args
        if isinstance(args, list) and all(isinstance(item, str) for item in args)
        else None
    )
    raw_cwd = server.get("cwd")
    raw_env = server.get("env", server.get("environment"))
    if raw_env is None:
        env: dict[str, Any] = {}
        env_ok = True
    elif isinstance(raw_env, dict) and all(
        isinstance(k, str) and isinstance(v, str) for k, v in raw_env.items()
    ):
        env = raw_env
        env_ok = True
    else:
        env = {}
        env_ok = False
    always_load = server.get("alwaysLoad")
    always_load_valid = always_load is None or isinstance(always_load, bool)
    timeout_ms = server.get("timeoutMs")
    timeout_type_valid = timeout_ms is None or (
        type(timeout_ms) is int and timeout_ms > 0
    )

    schema_ok = (
        not unknown_keys
        and type_ok
        and isolation_ok
        and protocol_ok
        and env_ok
        and always_load_valid
        and timeout_type_valid
    )
    base: dict[str, Any] = {
        "status": "degraded",
        "host": "zcode",
        "config_path": str(config_path),
        "enabled": True,
        "command_resolvable": resolved_command is not None,
        "binary_matches_selected": binary_matches,
        "timeout_ms": timeout_ms,
        "always_load": always_load,
        "strict_schema_valid": schema_ok,
    }
    if unknown_keys:
        base["invalid_keys"] = unknown_keys
    if stripped_keys:
        base["stripped_keys"] = stripped_keys

    if name == "mulgae":
        args_ok = False
        cwd_ok = True
        if args_list is not None:
            if scope == "global":
                args_ok = args_list == ["mcp"]
                cwd_ok = raw_cwd in {None, ""}
            else:
                if args_list == ["mcp"]:
                    args_ok = True
                    try:
                        cwd_ok = (
                            raw_cwd in {None, ""}
                            or isinstance(raw_cwd, str)
                            and Path(raw_cwd).expanduser().resolve() == repository
                        )
                    except OSError:
                        cwd_ok = False
                elif len(args_list) == 3 and args_list[:2] == [
                    "mcp",
                    "--project-root",
                ]:
                    try:
                        args_ok = (
                            Path(args_list[2]).expanduser().resolve() == repository
                        )
                    except OSError:
                        args_ok = False
        raw_haepari = env.get("HAEPARI_HOME")
        haepari_configured = isinstance(raw_haepari, str) and bool(raw_haepari.strip())
        timeout_ok = (
            type(timeout_ms) is int and timeout_ms >= ZCODE_MULGAE_MCP_TIMEOUT_MS
        )
        base.update(
            {
                "arguments_match": args_ok,
                "cwd_bound": cwd_ok,
                "haepari_home_configured": haepari_configured,
                "timeout_sufficient": timeout_ok,
            }
        )
        if (
            schema_ok
            and binary_matches
            and args_ok
            and cwd_ok
            and timeout_ok
            and haepari_configured
        ):
            base["status"] = "configured"
        elif unknown_keys:
            base["reason"] = "invalid_strict_mcp_keys"
        elif not timeout_ok:
            base["reason"] = "timeout_below_minimum"
        elif not haepari_configured:
            base["reason"] = "haepari_home_missing"
        else:
            base["reason"] = "registration_mismatch"
        return base

    if name == "gaori":
        args_ok = False
        cwd_ok = True
        if args_list is not None:
            if scope == "global":
                args_ok = args_list == ["mcp"]
                cwd_ok = raw_cwd in {None, ""}
            else:
                if args_list == ["mcp"]:
                    args_ok = True
                    try:
                        cwd_ok = (
                            raw_cwd in {None, ""}
                            or isinstance(raw_cwd, str)
                            and Path(raw_cwd).expanduser().resolve() == repository
                        )
                    except OSError:
                        cwd_ok = False
                elif (
                    len(args_list) == 3
                    and args_list[0] == "--repo"
                    and args_list[2] == "mcp"
                ):
                    try:
                        args_ok = (
                            Path(args_list[1]).expanduser().resolve() == repository
                        )
                    except OSError:
                        args_ok = False
        timeout_ok = (
            type(timeout_ms) is int and timeout_ms >= ZCODE_GAORI_MCP_TIMEOUT_MS
        )
        base.update(
            {
                "arguments_match": args_ok,
                "cwd_bound": cwd_ok,
                "timeout_sufficient": timeout_ok,
            }
        )
        if schema_ok and binary_matches and args_ok and cwd_ok and timeout_ok:
            base["status"] = "configured"
        elif unknown_keys:
            base["reason"] = "invalid_strict_mcp_keys"
        elif not timeout_ok:
            base["reason"] = "timeout_below_minimum"
        else:
            base["reason"] = "registration_mismatch"
        return base

    if name == "sorage":
        args_ok = args_list == ["mcp"]
        try:
            expected_home = Path(
                os.environ.get("SORAGE_HOME") or Path.home() / ".sorage"
            ).expanduser()
            raw_home = env.get("SORAGE_HOME")
            home_matches = (
                (repository / expected_home).resolve()
                == (Path.home() / ".sorage").resolve()
                if raw_home is None
                else (
                    isinstance(raw_home, str)
                    and Path(raw_home).is_absolute()
                    and Path(raw_home).resolve()
                    == (repository / expected_home).resolve()
                )
            )
        except (OSError, RuntimeError, ValueError):
            home_matches = False
        always_load_ok = always_load is False
        base.update(
            {
                "arguments_match": args_ok,
                "installation_matches_selected": home_matches,
                "mandatory_always_load_false": True,
            }
        )
        if schema_ok and binary_matches and args_ok and always_load_ok and home_matches:
            base["status"] = "configured"
        elif unknown_keys:
            base["reason"] = "invalid_strict_mcp_keys"
        elif not always_load_ok:
            base["reason"] = "always_load_must_be_false"
        else:
            base["reason"] = "registration_mismatch"
        return base
    raise ValueError(f"unsupported ZCode MCP component: {name}")


def inspect_zcode_global_mcp_scope(
    name: str, executable: str | None, root: Path
) -> dict[str, Any]:
    config_path = effective_zcode_config_path()
    servers, error_reason = load_zcode_mcp_config(config_path)
    if error_reason is not None:
        if error_reason == "registration_not_found":
            return {
                "status": "missing",
                "host": "zcode",
                "config_path": str(config_path),
                "reason": error_reason,
            }
        return {
            "status": "unverifiable"
            if error_reason == "configuration_symlinked"
            else "degraded",
            "host": "zcode",
            "config_path": str(config_path),
            "reason": error_reason,
        }
    assert servers is not None
    if name not in servers:
        return {
            "status": "missing",
            "host": "zcode",
            "config_path": str(config_path),
            "reason": "registration_not_found",
        }
    return classify_zcode_mcp_entry(
        name, servers[name], executable, root, "global", config_path=config_path
    )


def inspect_zcode_scoped_mcp(
    name: str, repository: Path, executable: str | None
) -> dict[str, Any]:
    global_reg = inspect_zcode_global_mcp_scope(name, executable, repository)
    local_candidates = (
        repository / ".zcode" / "config.json",
        repository / "zcode.json",
    )
    any_present = False
    any_symlinked = False
    local_reg: dict[str, Any] | None = None
    first_error: dict[str, Any] | None = None

    for cfg_path in local_candidates:
        present, symlinked = safe_managed_file_state(cfg_path, repository)
        if symlinked:
            any_symlinked = True
            local_reg = {
                "status": "unverifiable",
                "host": "zcode",
                "config_path": str(cfg_path),
                "reason": "project_configuration_symlinked",
            }
            break
        if not present:
            continue
        any_present = True
        servers, error_reason = load_zcode_mcp_config(cfg_path, boundary=repository)
        if error_reason is not None:
            if first_error is None:
                first_error = {
                    "status": "degraded",
                    "host": "zcode",
                    "config_path": str(cfg_path),
                    "reason": error_reason,
                }
            continue
        if servers is not None and name in servers:
            local_reg = classify_zcode_mcp_entry(
                name,
                servers[name],
                executable,
                repository,
                "local",
                config_path=cfg_path,
            )
            break

    if local_reg is None:
        if first_error is not None:
            local_reg = first_error
        else:
            local_reg = {
                "status": "missing",
                "host": "zcode",
                "config_path": str(local_candidates[0]),
                "reason": "project_configuration_missing"
                if not any_present
                else "registration_not_found",
            }
    local_reg.update(
        {
            "project_config_present": any_present,
            "project_config_symlinked": any_symlinked,
        }
    )

    if any_symlinked:
        status, effective_scope, reason = (
            "unverifiable",
            "unverifiable",
            "project_configuration_symlinked",
        )
    elif local_reg["status"] != "missing":
        status, effective_scope, reason = (
            local_reg["status"],
            "local",
            local_reg.get("reason"),
        )
    elif global_reg["status"] != "missing":
        status, effective_scope, reason = (
            global_reg["status"],
            "global",
            global_reg.get("reason"),
        )
    else:
        status, effective_scope, reason = (
            "missing",
            "none",
            "registration_not_found",
        )
    result: dict[str, Any] = {
        "status": status,
        "host": "zcode",
        "preferred_scope": "global",
        "effective_scope": effective_scope,
        "local_confirmation_required": None
        if any_symlinked
        else local_reg["status"] != "missing",
        "global": global_reg,
        "local": local_reg,
    }
    if reason:
        result["reason"] = reason
    return result


def inspect_global_mcp_scope(
    name: str,
    executable: str | None,
    root: Path,
    timeout_seconds: float,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    if host == "agy":
        return inspect_agy_global_mcp_scope(name, executable, root)
    if host == "claude":
        return inspect_claude_global_mcp_scope(name, executable, root)
    if host == "zcode":
        return inspect_zcode_global_mcp_scope(name, executable, root)
    codex_executable = shutil.which("codex")
    if not codex_executable:
        return {"status": "unavailable", "reason": "codex_executable_missing"}
    classifiers = {
        "mulgae": classify_mulgae_mcp_scope,
        "gaori": classify_gaori_mcp_scope,
        "sorage": classify_sorage_mcp_scope,
    }
    classifier = classifiers.get(name)
    if classifier is None:
        raise ValueError(f"unsupported global MCP component: {name}")
    probe = mcp_registration_probe(
        codex_executable, name, Path(root.anchor), timeout_seconds
    )
    return classifier(probe, executable, root, "global")


def inspect_scoped_mcp(
    name: str,
    classifier: Any,
    repository: Path,
    executable: str | None,
    timeout_seconds: float,
) -> dict[str, Any]:
    project_config_present, project_config_symlinked = safe_managed_file_state(
        repository / ".codex" / "config.toml", repository
    )
    registration: dict[str, Any] = {
        "status": "missing",
        "preferred_scope": "global",
        "effective_scope": "none",
        "local_confirmation_required": None,
    }
    codex_executable = shutil.which("codex")
    if not codex_executable:
        registration.update(
            {
                "status": "unavailable",
                "effective_scope": "unverifiable",
                "reason": "codex_executable_missing",
                "global": {"status": "unavailable"},
                "local": {
                    "status": "unverifiable"
                    if project_config_symlinked
                    else "unavailable",
                    "project_config_present": project_config_present,
                    "project_config_symlinked": project_config_symlinked,
                },
            }
        )
        return registration

    neutral_cwd = Path(repository.anchor)
    global_probe = mcp_registration_probe(
        codex_executable, name, neutral_cwd, timeout_seconds
    )
    global_registration = classifier(global_probe, executable, repository, "global")
    if global_probe["ok"]:
        global_registration["_result"] = global_probe.get("result")

    if project_config_symlinked:
        local_registration = {
            "status": "unverifiable",
            "reason": "project_configuration_symlinked",
        }
    elif not project_config_present:
        local_registration = missing_mcp_scope("project_configuration_missing")
    else:
        local_probe = mcp_registration_probe(
            codex_executable,
            name,
            neutral_cwd,
            timeout_seconds,
            {"CODEX_HOME": str(repository / ".codex")},
        )
        local_registration = classifier(local_probe, executable, repository, "local")
        if local_probe["ok"]:
            local_registration["_result"] = local_probe.get("result")
    local_registration.update(
        {
            "project_config_present": project_config_present,
            "project_config_symlinked": project_config_symlinked,
        }
    )

    effective_probe = mcp_registration_probe(
        codex_executable, name, repository, timeout_seconds
    )
    status, effective_scope, reason = effective_mcp_registration(
        global_registration,
        local_registration,
        project_config_symlinked,
        effective_probe,
    )
    global_registration.pop("_result", None)
    local_registration.pop("_result", None)
    local_confirmable = (
        None if project_config_symlinked else local_registration["status"] != "missing"
    )
    registration.update(
        {
            "status": status,
            "effective_scope": effective_scope,
            "local_confirmation_required": local_confirmable,
            "global": global_registration,
            "local": local_registration,
            "recommendation": (
                "resolve_symlinked_local_configuration"
                if project_config_symlinked
                else mcp_recommendation(
                    global_registration["status"],
                    bool(local_confirmable),
                )
            ),
        }
    )
    if reason:
        registration["reason"] = reason
    return registration


def inspect_gaori_mcp(
    repository: Path,
    executable: str | None,
    timeout_seconds: float,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    if host == "agy":
        return inspect_agy_scoped_mcp("gaori", repository, executable)
    if host == "claude":
        return inspect_claude_scoped_mcp("gaori", repository, executable)
    if host == "zcode":
        return inspect_zcode_scoped_mcp("gaori", repository, executable)
    return inspect_scoped_mcp(
        "gaori", classify_gaori_mcp_scope, repository, executable, timeout_seconds
    )


def inspect_sorage_mcp(
    repository: Path,
    executable: str | None,
    timeout_seconds: float,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    if host == "agy":
        return inspect_agy_scoped_mcp("sorage", repository, executable)
    if host == "claude":
        return inspect_claude_scoped_mcp("sorage", repository, executable)
    if host == "zcode":
        return inspect_zcode_scoped_mcp("sorage", repository, executable)
    return inspect_scoped_mcp(
        "sorage", classify_sorage_mcp_scope, repository, executable, timeout_seconds
    )


def inspect_gaori(
    repository: Path,
    timeout_seconds: float,
    agent_skill: dict[str, Any] | None = None,
    *,
    host: str = "codex",
) -> dict[str, Any]:
    tool = base_tool("gaori")
    tool["version_supported"] = False
    tool["agent_skill"] = (
        agent_skill
        if agent_skill is not None
        else inspect_agent_skill("use-gaori", GAORI_SKILL_FILES)
    )
    tool["configuration"] = [
        configuration_entry(repository, ".gaori/tester.yaml", timeout_seconds),
        configuration_entry(
            repository,
            ".gaori/tester/rules/",
            timeout_seconds,
            ".gaori/tester/rules/example.yaml",
        ),
        configuration_entry(repository, ".gaori/toolchain.yaml", timeout_seconds),
        configuration_entry(repository, ".codex/config.toml", timeout_seconds),
    ]
    tool["configuration"][1]["tree_symlinked"] = managed_directory_tree_symlinked(
        repository / ".gaori/tester/rules", repository
    )
    tool["mcp_registration"] = inspect_gaori_mcp(
        repository, tool["executable"], timeout_seconds, host=host
    )
    if not tool["installed"]:
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["probes"]["config_check"] = skipped_probe("executable_missing")
        return tool
    version_probe = json_probe(
        [tool["executable"], "version", "--json"], repository, timeout_seconds
    )
    tool["probes"]["version"] = normalize_gaori_version_probe(version_probe)
    tool["version"] = gaori_version_from_probe(version_probe)
    tool["version_supported"] = supported_gaori_version(tool["version"])
    if not version_probe["ok"] or not tool["version_supported"]:
        tool["status"] = "degraded"
    if (
        any(entry["symlinked"] for entry in tool["configuration"][:3])
        or tool["configuration"][1]["tree_symlinked"]
    ):
        tool["probes"]["config_check"] = skipped_probe("configuration_symlinked")
        tool["status"] = "degraded"
        return tool
    if not tool["configuration"][0]["present"]:
        tool["probes"]["config_check"] = skipped_probe("configuration_missing")
        return tool
    config_probe = json_probe(
        [tool["executable"], "--json", "config", "check"],
        repository,
        timeout_seconds,
    )
    if config_probe["ok"]:
        decoded_config = decode_gaori_read_payload(
            "config check", config_probe.get("result")
        )
        if not decoded_config["ok"]:
            config_probe["ok"] = False
            config_probe["error_code"] = decoded_config["error_code"]
        elif (
            "schema_version" in decoded_config["data"]
            and type(decoded_config["data"]["schema_version"]) is not int
        ):
            config_probe["ok"] = False
            config_probe["error_code"] = "invalid_config_check"
    elif not config_probe.get("error_code") and "result" in config_probe:
        config_error = parse_gaori_error_envelope(config_probe["result"])
        if config_error is not None:
            config_probe["error_code"] = config_error["code"]
        elif (
            isinstance(config_probe["result"], dict)
            and config_probe["result"].get("schema") == GAORI_ERROR_SCHEMA
        ):
            config_probe["error_code"] = "invalid_error_envelope"
    tool["probes"]["config_check"] = normalized_probe(config_probe)
    tool["status"] = (
        "configured"
        if version_probe["ok"] and tool["version_supported"] and config_probe["ok"]
        else "degraded"
    )
    return tool


def skill_roots() -> list[Path]:
    candidates: list[Path] = []
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        try:
            candidates.append(Path(codex_home).expanduser().joinpath("skills"))
        except (OSError, ValueError, RuntimeError):
            pass
    candidates.extend(
        [Path.home().joinpath(".codex/skills"), Path.home().joinpath(".agents/skills")]
    )
    roots: list[Path] = []
    for candidate in candidates:
        lexical = candidate if candidate.is_absolute() else Path.cwd() / candidate
        if lexical not in roots:
            roots.append(lexical)
    return roots


def humanizer_skill_roots() -> tuple[Path, ...]:
    return tuple(
        dict.fromkeys((effective_codex_skill_root(), Path.home() / ".agents/skills"))
    )


def effective_codex_skill_root() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    root = Path(codex_home).expanduser() if codex_home else Path.home() / ".codex"
    return (root if root.is_absolute() else Path.cwd() / root) / "skills"


def humanizer_expected_target() -> Path:
    shared = Path.home() / ".agents/skills/humanizer"
    active = effective_codex_skill_root() / "humanizer"
    if (active.exists() or active.is_symlink()) and not (
        shared.exists() or shared.is_symlink()
    ):
        return active
    return shared


def frontmatter_name_from_text(content: str) -> str | None:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", content, re.DOTALL)
    if not match:
        return None
    name_match = re.search(
        r"^name:\s*[\"']?([^\"'#\r\n]+?)[\"']?\s*$", match.group(1), re.MULTILINE
    )
    return name_match.group(1).strip() if name_match else None


def frontmatter_name(skill_path: Path) -> str | None:
    try:
        content = skill_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    return frontmatter_name_from_text(content)


def frontmatter_version(skill_path: Path) -> str | None:
    try:
        content = skill_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", content, re.DOTALL)
    if not match:
        return None
    version_match = re.search(
        r"^(?:  )?version:\s*[\"']?([^\"'#\n]+?)[\"']?\s*$",
        match.group(1),
        re.MULTILINE,
    )
    return version_match.group(1).strip() if version_match else None


def unexpected_skill_entries(
    directory: Path, expected_files: tuple[str, ...], allow_extra: bool = False
) -> list[str]:
    expected_file_set = set(expected_files)
    expected_directories = {
        str(parent)
        for relative_path in expected_files
        for parent in Path(relative_path).parents
        if str(parent) != "."
    }
    actual_files: set[str] = set()
    actual_directories: set[str] = set()
    unsafe_entries: set[str] = set()
    walk_errors: list[OSError] = []
    if directory.is_symlink() or not directory.is_dir():
        return ["<unsafe-or-unreadable>"]
    try:
        for root, directories, files in os.walk(
            directory, followlinks=False, onerror=walk_errors.append
        ):
            root_path = Path(root)
            retained_directories = []
            for name in directories:
                path = root_path / name
                relative = str(path.relative_to(directory))
                if path.is_symlink():
                    unsafe_entries.add(relative)
                else:
                    actual_directories.add(relative)
                    retained_directories.append(name)
            directories[:] = retained_directories
            for name in files:
                path = root_path / name
                relative = str(path.relative_to(directory))
                if path.is_symlink() or not path.is_file():
                    unsafe_entries.add(relative)
                else:
                    actual_files.add(relative)
    except OSError:
        return ["<unsafe-or-unreadable>"]
    if walk_errors:
        return ["<unsafe-or-unreadable>"]
    if allow_extra:
        return sorted(unsafe_entries)
    return sorted(
        unsafe_entries
        | (actual_files - expected_file_set)
        | (actual_directories - expected_directories)
    )


def inspect_writing_skill(
    *,
    skill_name: str,
    expected_files: tuple[str, ...],
    expected_target: Path | None,
    supported_release: str | None = None,
    minimum_version: str | None = None,
    require_version: bool = True,
    roots: tuple[Path, ...] | None = None,
) -> dict[str, Any]:
    agent_skill = inspect_agent_skill(skill_name, expected_files, roots)
    for installation in agent_skill["installations"]:
        installation["unexpected_entries"] = (
            ["<unsafe-or-unreadable>"]
            if installation["symlinked"]
            else unexpected_skill_entries(
                Path(installation["path"]),
                expected_files,
                allow_extra=minimum_version is not None,
            )
        )
    structurally_ready = bool(
        agent_skill["status"] == "configured"
        and len(agent_skill["installations"]) == 1
        and Path(agent_skill["installations"][0]["path"]) == expected_target
        and all(
            not installation["unexpected_entries"]
            for installation in agent_skill["installations"]
        )
    )
    version = None
    if (
        len(agent_skill["installations"]) == 1
        and not agent_skill["installations"][0]["symlinked"]
    ):
        installation = agent_skill["installations"][0]
        skill_entry = next(
            entry for entry in installation["files"] if entry["path"] == "SKILL.md"
        )
        if skill_entry["present"] and not skill_entry["symlinked"]:
            version = frontmatter_version(Path(installation["path"]) / "SKILL.md")
    version_supported = None
    if minimum_version is not None and (version is not None or require_version):
        version_supported = supported_stable_version(
            version, tuple(map(int, minimum_version.split(".")))
        )
    ready = structurally_ready and (version_supported is not False)
    result = {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": ready,
        "complete_tree_verified": False,
        "verification_scope": "structure_only",
        "expected_target": str(expected_target)
        if expected_target is not None
        else None,
        **(
            {"supported_range": f">={minimum_version}"}
            if minimum_version is not None
            else {"supported_release": supported_release}
        ),
        "executable": None,
        "version": version,
        "version_supported": version_supported,
        "status": (
            "unverifiable"
            if ready or expected_target is None
            else ("missing" if agent_skill["status"] == "missing" else "degraded")
        ),
        "agent_skill": agent_skill,
        "configuration": [],
        "probes": {},
    }
    if agent_skill.get("reason") == "shadowed_by_sibling_dir":
        result["reason"] = "shadowed_by_sibling_dir"
    return result


def inspect_humanizer() -> dict[str, Any]:
    return inspect_writing_skill(
        skill_name="humanizer",
        expected_files=HUMANIZER_SKILL_FILES,
        expected_target=humanizer_expected_target(),
        minimum_version=HUMANIZER_MINIMUM_VERSION,
        roots=humanizer_skill_roots(),
    )


def inspect_im_not_ai() -> dict[str, Any]:
    canonical_root = Path.home() / ".agents/skills"
    target = canonical_root / "humanize-korean"
    codex_root: Path | None = None
    codex_unresolvable = False
    try:
        codex_root = effective_codex_skill_root()
    except (OSError, ValueError, RuntimeError):
        codex_unresolvable = True
    roots: tuple[Path, ...] = (
        (canonical_root, codex_root)
        if codex_root is not None and codex_root != canonical_root
        else (canonical_root,)
    )
    result = inspect_writing_skill(
        skill_name="humanize-korean",
        expected_files=HUMANIZE_KOREAN_SKILL_FILES,
        expected_target=target,
        minimum_version=IM_NOT_AI_MINIMUM_VERSION,
        require_version=False,
        roots=roots,
    )
    legacy_candidates = [
        entry["path"]
        for entry in result["agent_skill"]["installations"]
        if entry["path"] != str(target)
    ]
    result["legacy_migration_candidates"] = legacy_candidates
    if codex_unresolvable:
        result["legacy_codex_home_unresolvable"] = True
    if legacy_candidates and "reason" not in result:
        result["reason"] = (
            "duplicate_with_legacy_codex_home"
            if any(
                entry["path"] == str(target)
                for entry in result["agent_skill"]["installations"]
            )
            else "legacy_codex_home_copy"
        )
    return result


def inspect_lora() -> dict[str, Any]:
    expected_names = ("lore-commits", "lore-query", "lore-setup")
    skills: dict[str, dict[str, Any]] = {}
    scanned_roots = skill_roots()
    for name in expected_names:
        installations: list[dict[str, Any]] = []
        shadowed: list[str] = []
        for root in scanned_roots:
            for collision in detect_sibling_dir_shadowing(root, name):
                if collision["path"] not in shadowed:
                    shadowed.append(collision["path"])
            skill_directory = root.joinpath(name)
            skill_path = skill_directory.joinpath("SKILL.md")
            if skill_root_symlinked(root):
                installations.append(
                    {
                        "location": str(skill_directory),
                        "skill_file_present": False,
                        "frontmatter_valid": False,
                        "symlinked": True,
                    }
                )
                continue
            if not (skill_directory.exists() or skill_directory.is_symlink()):
                continue
            skill_file_present, symlinked = safe_skill_file_state(
                skill_directory, "SKILL.md"
            )
            installations.append(
                {
                    "location": str(skill_directory),
                    "skill_file_present": skill_file_present,
                    "frontmatter_valid": skill_file_present
                    and frontmatter_name(skill_path) == name,
                    "symlinked": symlinked,
                }
            )
        skills[name] = {
            "present": bool(installations),
            "duplicate": len(installations) > 1,
            "locations": [entry["location"] for entry in installations],
            "frontmatter_valid": bool(installations)
            and all(entry["frontmatter_valid"] for entry in installations),
            "symlinked": any(entry["symlinked"] for entry in installations),
            "installations": installations,
            "shadowed_by_sibling_dirs": sorted(shadowed),
        }
    required_shadowed = any(
        skills[name]["shadowed_by_sibling_dirs"]
        for name in ("lore-commits", "lore-query")
    )
    required_ready = not required_shadowed and all(
        len(skills[name]["installations"]) == 1
        and skills[name]["installations"][0]["location"]
        == str(Path.home() / ".agents/skills" / name)
        and skills[name]["installations"][0]["skill_file_present"]
        and skills[name]["frontmatter_valid"]
        and not skills[name]["symlinked"]
        for name in ("lore-commits", "lore-query")
    )
    any_present = any(skill["present"] for skill in skills.values())
    result: dict[str, Any] = {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": required_ready,
        "complete_tree_verified": False,
        "verification_scope": "structure_only",
        "executable": None,
        "version": None,
        "status": "degraded"
        if required_shadowed
        else (
            "unverifiable"
            if required_ready
            else ("degraded" if any_present else "missing")
        ),
        "skills": skills,
        "lore_setup_present": skills["lore-setup"]["present"],
        "configuration": [],
        "probes": {},
    }
    if required_shadowed:
        result["reason"] = "shadowed_by_sibling_dir"
    return result


def inspect_deslop() -> dict[str, Any]:
    name = "deslop"
    expected_entries = {"SKILL.md", "LICENSE"}
    installations: list[dict[str, Any]] = []
    shadowed: list[str] = []
    for root in skill_roots():
        for collision in detect_sibling_dir_shadowing(root, name):
            if collision["path"] not in shadowed:
                shadowed.append(collision["path"])
        skill_directory = root.joinpath(name)
        skill_path = skill_directory.joinpath("SKILL.md")
        if skill_root_symlinked(root):
            installations.append(
                {
                    "location": str(skill_directory),
                    "skill_file_present": False,
                    "license_file_present": False,
                    "frontmatter_valid": False,
                    "symlinked": True,
                    "unexpected_entries": [],
                }
            )
            continue
        if not (skill_directory.exists() or skill_directory.is_symlink()):
            continue
        skill_file_present, skill_symlinked = safe_skill_file_state(
            skill_directory, "SKILL.md"
        )
        license_file_present, license_symlinked = safe_skill_file_state(
            skill_directory, "LICENSE"
        )
        symlinked = skill_symlinked or license_symlinked
        try:
            unexpected_entries = sorted(
                entry.name
                for entry in skill_directory.iterdir()
                if entry.name not in expected_entries
            )
        except OSError:
            unexpected_entries = ["<unreadable>"]
        installations.append(
            {
                "location": str(skill_directory),
                "skill_file_present": skill_file_present,
                "license_file_present": license_file_present,
                "frontmatter_valid": skill_file_present
                and frontmatter_name(skill_path) == name,
                "symlinked": symlinked,
                "unexpected_entries": unexpected_entries,
            }
        )

    ready = (
        not shadowed
        and len(installations) == 1
        and installations[0]["location"] == str(Path.home() / ".agents/skills/deslop")
        and installations[0]["skill_file_present"]
        and installations[0]["license_file_present"]
        and installations[0]["frontmatter_valid"]
        and not installations[0]["symlinked"]
        and not installations[0]["unexpected_entries"]
    )
    result: dict[str, Any] = {
        "catalog_status": "active",
        "setup_supported": True,
        "installed": ready,
        "complete_tree_verified": False,
        "verification_scope": "structure_only",
        "executable": None,
        "version": None,
        "status": "degraded"
        if shadowed
        else (
            "unverifiable" if ready else ("degraded" if installations else "missing")
        ),
        "agent_skill": {
            "present": bool(installations),
            "duplicate": len(installations) > 1,
            "installations": installations,
            "shadowed_by_sibling_dirs": sorted(shadowed),
        },
        "configuration": [],
        "probes": {},
    }
    if shadowed:
        result["reason"] = "shadowed_by_sibling_dir"
    return result


def inspect_ouroboros_cli(repository: Path, timeout_seconds: float) -> dict[str, Any]:
    tool = base_tool("ooo")
    tool["version_supported"] = False
    tool["probes"]["version"] = skipped_probe("executable_missing")
    if tool["installed"]:
        version_raw = run_command(
            [tool["executable"], "--version"], repository, timeout_seconds
        )
        tool["version"] = ouroboros_version_from_output(
            f"{version_raw.get('stdout', '')}\n{version_raw.get('stderr', '')}"
        )
        tool["version_supported"] = version_raw["ok"] and supported_ouroboros_version(
            tool["version"]
        )
        tool["probes"]["version"] = {
            key: version_raw[key]
            for key in ("attempted", "ok", "exit_code", "timed_out")
        }
    return tool


def inspect_ouroboros(
    repository: Path,
    timeout_seconds: float,
    *,
    codex_home: Path | None = None,
    cli_observation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tool = (
        dict(cli_observation)
        if cli_observation is not None
        else inspect_ouroboros_cli(repository, timeout_seconds)
    )
    tool["supported_range"] = ">=0.51.1"
    environment = {"CODEX_HOME": str(codex_home)} if codex_home else None
    tool["home_binding"] = {
        "status": "unverifiable",
        "reason": "registration_unavailable",
    }
    tool["runtime_package"] = {"status": "unverifiable", "version": None}
    if codex_home is not None and codex_home.exists() and not codex_home.is_dir():
        reason = "home_not_a_directory"
        tool["status"] = "degraded"
        for key in ("codex_integration", "mcp_registration", "mcp_runtime"):
            tool[key] = {"status": "unverifiable", "probe": skipped_probe(reason)}
        tool["home_binding"] = {"status": "unverifiable", "reason": reason}
        tool["runtime_package"] = {
            "status": "unverifiable",
            "version": None,
            "reason": reason,
        }
        return tool
    codex = shutil.which("codex")
    direct_runtime_configured = False
    isolated_runtime_configured = False
    if codex:
        registration_probe = mcp_registration_probe(
            str(Path(codex).resolve()),
            "ouroboros",
            repository,
            timeout_seconds,
            environment,
        )
        tool["mcp_registration"] = classify_ouroboros_registration(
            registration_probe, tool["executable"]
        )
        registration_result = registration_probe.get("result")
        registration_transport = (
            registration_result.get("transport")
            if isinstance(registration_result, dict)
            else None
        )
        if isinstance(registration_transport, dict):
            registered_env = registration_transport.get("env", {})
            registered_home = (
                registered_env.get("CODEX_HOME")
                if isinstance(registered_env, dict)
                else None
            )
            if codex_home is not None:
                if registered_home is None:
                    tool["home_binding"] = {
                        "status": "unverifiable",
                        "reason": "home_not_explicit",
                    }
                elif (
                    isinstance(registered_home, str)
                    and Path(registered_home).is_absolute()
                ):
                    try:
                        matches = (
                            Path(registered_home).resolve() == codex_home.resolve()
                        )
                        if not matches:
                            try:
                                matches = Path(registered_home).samefile(codex_home)
                            except FileNotFoundError:
                                matches = False
                        tool["home_binding"] = {
                            "status": "configured" if matches else "degraded",
                            "reason": "home_matches" if matches else "home_mismatch",
                        }
                    except (OSError, ValueError, RuntimeError):
                        tool["home_binding"] = {
                            "status": "degraded",
                            "reason": "home_invalid",
                        }
                else:
                    tool["home_binding"] = {
                        "status": "degraded",
                        "reason": "home_invalid",
                    }
            args = registration_transport.get("args", [])
            if isinstance(args, list) and len(args) > 4 and isinstance(args[4], str):
                package = OUROBOROS_MCP_PACKAGE.fullmatch(args[4])
                if package:
                    tool["runtime_package"] = {
                        "status": "pinned" if package.group(1) else "unverifiable",
                        "version": package.group(1),
                    }
        direct_runtime_configured = tool["mcp_registration"][
            "status"
        ] == "configured" and ouroboros_direct_launcher_matches(
            registration_transport, tool["executable"]
        )
        isolated_runtime_configured = tool["mcp_registration"][
            "status"
        ] == "configured" and ouroboros_isolated_launcher_matches(
            registration_transport
        )
    else:
        tool["mcp_registration"] = {
            "status": "unverifiable",
            "probe": skipped_probe("codex_executable_missing"),
        }

    if not tool["installed"]:
        tool["version_supported"] = False
        tool["probes"]["version"] = skipped_probe("executable_missing")
        tool["codex_integration"] = {
            "status": "missing",
            "probe": skipped_probe("executable_missing"),
        }
        if isolated_runtime_configured:
            runtime_probe = normalized_probe(registration_probe)
            runtime_probe["reason"] = "isolated_launcher_configured"
            tool["mcp_runtime"] = {
                "status": "configured",
                "probe": runtime_probe,
            }
        elif codex:
            registration_reason = (
                tool["mcp_registration"].get("probe", {}).get("reason")
            )
            runtime_reason = (
                "registration_not_supported_launcher"
                if registration_reason in {None, "registration_mismatch"}
                else registration_reason
            )
            tool["mcp_runtime"] = {
                "status": "unverifiable",
                "probe": skipped_probe(runtime_reason),
            }
        else:
            tool["mcp_runtime"] = {
                "status": "missing",
                "probe": skipped_probe("executable_missing"),
            }
        return tool

    codex_doctor = run_command(
        [tool["executable"], "codex", "doctor"],
        repository,
        timeout_seconds,
        environment_overrides=environment,
    )
    tool["codex_integration"] = {
        "status": "configured" if codex_doctor["ok"] else "degraded",
        "probe": {
            key: codex_doctor[key]
            for key in ("attempted", "ok", "exit_code", "timed_out")
        },
    }

    if isolated_runtime_configured:
        runtime_probe = normalized_probe(registration_probe)
        runtime_probe["reason"] = "isolated_launcher_configured"
        tool["mcp_runtime"] = {
            "status": "configured",
            "probe": runtime_probe,
        }
    elif direct_runtime_configured:
        mcp_doctor = json_probe(
            [tool["executable"], "mcp", "doctor", "--json"],
            repository,
            timeout_seconds,
            environment_overrides=environment,
        )
        tool["mcp_runtime"] = {
            "status": "configured" if mcp_doctor["ok"] else "degraded",
            "probe": normalized_probe(mcp_doctor),
        }
    else:
        registration_reason = tool["mcp_registration"].get("probe", {}).get("reason")
        runtime_reason = (
            "registration_not_supported_launcher"
            if registration_reason in {None, "registration_mismatch"}
            else registration_reason
        )
        tool["mcp_runtime"] = {
            "status": "unverifiable",
            "probe": skipped_probe(runtime_reason),
        }

    if direct_runtime_configured:
        tool["runtime_package"] = {"status": "selected_cli", "version": tool["version"]}
    if (
        tool["runtime_package"]["status"] == "pinned"
        and tool["runtime_package"]["version"] != tool["version"]
    ):
        tool["runtime_package"]["status"] = "different"
    components_ready = (
        tool["version_supported"]
        and (codex_home is None or tool["home_binding"]["status"] == "configured")
        and tool["codex_integration"]["status"] == "configured"
        and tool["mcp_runtime"]["status"] == "configured"
        and tool["mcp_registration"]["status"] == "configured"
    )
    tool["status"] = "configured" if components_ready else "degraded"
    return tool


def trusted_skill_presence(name: str) -> dict[str, Any]:
    path = Path.home() / ".agents" / "skills" / name
    return {
        "canonical_path": str(path),
        "present": path.exists(),
        "verification_scope": "presence_only",
    }


def podway_version_from_probe(probe):
    payload = probe.get("result")
    return (
        version_from_probe(probe)
        if isinstance(payload, dict) and payload.get("name") == "podway"
        else None
    )


def podway_status_cursor(workspace, cursor, base_digest):
    uuid_pattern = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"

    def valid_uuid(value):
        return isinstance(value, str) and re.fullmatch(uuid_pattern, value) is not None

    goal, selected, attempt = (
        cursor.get(key) for key in ("goal_revision", "selected_group", "attempt")
    )
    return (
        valid_uuid(workspace)
        and valid_uuid(cursor.get("session"))
        and type(cursor.get("session_revision")) is int
        and cursor["session_revision"] >= 0
        and {"goal_revision", "attempt", "selected_group"} <= cursor.keys()
        and (goal is None or type(goal) is int and goal >= 1)
        and (selected is None or valid_uuid(selected))
        and (
            attempt is None
            or isinstance(attempt, dict)
            and valid_uuid(attempt.get("attempt"))
            and attempt.get("session") == cursor["session"]
            and attempt.get("base_digest") == base_digest
        )
    )


def inspect_podway(
    repository: Path,
    timeout_seconds: float,
    agent_skill: dict[str, Any] | None = None,
    executable: str | None = None,
    *,
    authoring_skill: dict[str, Any] | None = None,
    check_managed: bool = True,
) -> dict[str, Any]:
    tool = base_tool("podway")
    if executable is not None:
        tool.update(executable=executable, installed=True)
    skills = {
        "use-podway": agent_skill
        if agent_skill is not None
        else trusted_skill_presence("use-podway"),
        "create-podway-procedure": authoring_skill
        if authoring_skill is not None
        else trusted_skill_presence("create-podway-procedure"),
    }
    skill_ready = all(agent_skill_ready(entry) for entry in skills.values())
    tool.update(
        agent_skill=skills["use-podway"],
        agent_skills=skills,
        global_skill_readiness="ready" if skill_ready else "degraded",
        platform={
            "system": platform.system(),
            "machine": platform.machine(),
            "supported": platform.system() == "Darwin"
            and platform.machine() in {"arm64", "aarch64"},
        },
    )

    def inventory(name):
        path = repository / ".podway/procedures" / name
        relative = str(path.relative_to(repository))
        present, symlinked = safe_managed_file_state(path, repository)
        return {
            "path": relative,
            "present": present,
            "symlinked": symlinked,
            "tracked": present
            and tracked_by_git(repository, relative, timeout_seconds),
        }

    product_legacy = [inventory(name) for name in LEGACY_PODWAY_PROCEDURES]
    procedure_legacy = [inventory(name) for name in LEGACY_V2_PODWAY_PROCEDURES]
    migration = {
        "product_rename": any(
            row["present"] or row["symlinked"] for row in product_legacy
        ),
        "procedure_v3": any(
            row["present"] or row["symlinked"] for row in procedure_legacy
        ),
        "runtime_contract": False,
    }
    configuration = [
        configuration_entry(repository, name, timeout_seconds)
        for name in (".podway/config.yaml", ".podway/.gitignore", ".podway/runtime/")
    ]
    tool.update(
        configuration=configuration,
        managed_procedures=[],
        managed_pairs=[],
        legacy_managed_procedures=product_legacy + procedure_legacy,
        migration_kinds=migration,
        legacy_state_detected=False,
        version_supported=False,
        identity=None,
        readiness_status="not_configured",
    )
    command = [tool["executable"], "--contract-generation", "2"]

    def probe(arguments):
        return json_probe(command + arguments, repository, timeout_seconds)

    version_probe = (
        probe(["version", "--json"])
        if tool["installed"]
        else skipped_probe("executable_missing")
    )
    tool["probes"]["version"] = normalized_probe(version_probe)
    tool["version"] = podway_version_from_probe(version_probe)
    tool["version_supported"] = supported_podway_version(tool["version"])
    supported = tool["version_supported"] and tool["platform"]["supported"]
    reason = "executable_missing" if not tool["installed"] else "unsupported_version"
    identity_probe, identity = normalize_podway_identity(
        probe(["--json", "version", "--identity"])
        if supported
        else skipped_probe(reason)
    )
    tool["probes"]["identity"] = identity_probe
    tool["identity"] = identity
    identity_ok = bool(
        version_probe["ok"]
        and identity_probe["ok"]
        and identity is not None
        and normalized_version(identity["version"])
        == normalized_version(tool["version"])
    )

    initialized = configuration[0]["present"]
    doctor = session = skipped_probe(
        "workspace_not_initialized" if identity_ok else reason
    )
    doctor_ok = not initialized
    native_session_ok = not initialized
    session_procedure = lifecycle = None
    if initialized and identity_ok:
        scope = ["--worktree", str(repository), "--json"]
        doctor, doctor_data = normalize_podway_envelope(
            probe(scope + ["doctor"]), "workspace.doctor"
        )
        doctor_ok = bool(
            doctor["ok"] and doctor_data and doctor_data.get("healthy") is True
        )
        if doctor_data is not None:
            doctor["result"] = {"healthy": doctor_ok}
        session, status = normalize_podway_envelope(
            probe(scope + ["status"]),
            "session.status",
            (
                "podway.observation-result/v7",
                "podway.scoped-compact-status-result/v1",
                "podway.scoped-verbose-status-result/v1",
            ),
        )
        native_session_ok = session.get("error_code") == "SESSION_NOT_FOUND"
        if (
            status is not None
            and status["schema"] == "podway.scoped-verbose-status-result/v1"
        ):
            status = status.get("observation")
            if (
                not isinstance(status, dict)
                or status.get("schema") != "podway.observation-result/v7"
            ):
                status = None
                session.update(ok=False, error_code="invalid_result")
        if status is not None:
            base, cursor = status.get("base"), status.get("cursor")
            if isinstance(base, dict) and isinstance(cursor, dict):
                fields = ("id", "version", "digest")
                item = {field: base.get(field) for field in fields}
                lifecycle = status.get("lifecycle")
                native_session_ok = bool(
                    session["ok"]
                    and all(isinstance(item[key], str) and item[key] for key in fields)
                    and re.fullmatch(r"[a-z][a-z0-9-]{0,63}", item["id"])
                    and re.fullmatch(r"sha256:[0-9a-f]{64}", item["digest"])
                    and podway_status_cursor(
                        status.get("workspace"), cursor, item["digest"]
                    )
                    and lifecycle in {"prepared", "running", "completed", "cancelled"}
                )
                if native_session_ok:
                    session_procedure = item
                session["result"] = {
                    "procedure_present": True,
                    "procedure_schema_valid": native_session_ok,
                    "session_present": True,
                    "session_lifecycle": lifecycle,
                    "session_revision": cursor.get("session_revision"),
                    "goal_revision": cursor.get("goal_revision"),
                    "current_graph_node_present": isinstance(
                        cursor.get("attempt"), dict
                    ),
                }
        if status is not None and not native_session_ok:
            session.update(ok=False, error_code="invalid_result")
        codes = {row.get("error_code") for row in (doctor, session)}
        migration["runtime_contract"] = bool(
            codes & {"LEGACY_RUNTIME_STATE_UNSUPPORTED", "WORKSPACE_CONTRACT_MISMATCH"}
        )
        tool["legacy_state_detected"] = "LEGACY_RUNTIME_STATE_UNSUPPORTED" in codes
    tool["probes"].update(doctor=doctor, session_status=session)
    healthy = identity_ok and doctor_ok and native_session_ok
    tool["runtime_readiness"] = {
        "state": "ready"
        if initialized and healthy
        else ("degraded" if tool["installed"] else "unavailable"),
        "session_procedure": session_procedure,
        "session_lifecycle": lifecycle,
        "session_contract_supported": native_session_ok
        if initialized and identity_ok
        else None,
    }
    tool["migration_required"] = any(migration.values())

    def member(name, schema):
        row = inventory(name)
        source = PODWAY_SOURCE_DIRECTORY / name
        source_present, source_unsafe = safe_managed_file_state(
            source, PODWAY_SOURCE_DIRECTORY
        )
        source_bytes = file_bytes(source) if source_present else None
        target_bytes = file_bytes(repository / row["path"]) if row["present"] else None
        source_hash = file_sha256(source) if source_present else None
        target_hash = file_sha256(repository / row["path"]) if row["present"] else None
        matches = source_hash is not None and source_hash == target_hash
        document = podway_document(target_bytes, schema, name)
        canonical = podway_document(source_bytes, schema, name)
        structure_ok = bool(
            document is not None
            and canonical is not None
            and podway_handler_structure(document)
            == podway_handler_structure(canonical)
        )
        if row["symlinked"] or source_unsafe or not source_present:
            state, explanation = "unsafe", "unsafe"
        elif not row["present"]:
            state, explanation = "missing", "missing"
        else:
            state = "unverifiable"
            explanation = "current_canonical" if matches else "local_customization"
        row.update(
            source_sha256=source_hash,
            installed_sha256=target_hash,
            matches_source=matches,
            source_state=state,
            update_explanation=explanation,
            expected_procedure_id=Path(name).stem,
            handler_contract_status="not_checked"
            if yaml is None
            else ("compatible" if structure_ok else "incompatible"),
            handler_contract_reasons=["pyyaml_unavailable"]
            if yaml is None
            else ([] if structure_ok else ["unexpected_scoped_structure"]),
            delegated_placements=[],
        )
        if identity_ok and state == "unverifiable":

            def author(verb, *flags):
                return normalize_podway_envelope(
                    probe(["--json", "procedure", verb, *flags, "--", row["path"]]),
                    f"procedure.{verb}",
                    ("podway.successor-authoring-result/v1",),
                )

            check, checked = author("check", "--warnings-as-errors")
            row["check"] = check
            if check["ok"] and checked is not None:
                preview, projected = author("preview")
                row["preview"] = preview
                if (
                    preview["ok"]
                    and projected
                    and document
                    and checked.get("document_schema")
                    == projected.get("document_schema")
                    == schema
                    and checked.get("valid") is True
                    and projected.get("document_id") == row["expected_procedure_id"]
                    and projected.get("document_version") == document["version"]
                    and checked.get("file") == projected.get("file") == row["path"]
                    and projected.get("admissible") is True
                    and projected.get("checks")
                    == {"validate": True, "vet": True, "lint": True}
                    and isinstance(projected.get("digest"), str)
                    and re.fullmatch(r"sha256:[0-9a-f]{64}", projected["digest"])
                    and checked.get("digest") == projected["digest"]
                    and (
                        projected.get("start_argv")
                        == [
                            "podway",
                            "start",
                            "--procedure",
                            projected.get("file"),
                            "--expect-procedure-digest",
                            projected["digest"],
                            "--task",
                            "<task>",
                        ]
                        if schema == "podway.procedure/v3"
                        else "start_argv" not in projected
                    )
                    and target_bytes == file_bytes(repository / row["path"])
                ):
                    row["source_state"] = (
                        "canonical" if matches else "valid_customization"
                    )
                    row["native_digest"] = projected["digest"]
                elif projected is not None:
                    row["source_state"] = "invalid"
            elif checked is not None:
                row["source_state"] = "invalid"
        return row, document

    if check_managed:
        tracked_configuration = all(
            row["present"] and tracked_by_git(repository, row["path"], timeout_seconds)
            for row in configuration[:2]
        )
        for base_name, group_name in PODWAY_PAIRS:
            base, base_doc = member(base_name, "podway.procedure/v3")
            group, group_doc = member(group_name, "podway.execution-group/v1")
            compatible = podway_pair_interface(base_doc, group_doc)
            pair_ready = compatible and all(
                value["tracked"]
                and value["handler_contract_status"] == "compatible"
                and value["source_state"] in {"canonical", "valid_customization"}
                for value in (base, group)
            )
            route_readiness = inspect_podway_review_routes(
                base_doc,
                group_doc,
                qualified=pair_ready
                and healthy
                and tracked_configuration
                and not migration["product_rename"],
            )
            for row in (base, group):
                row["review_route_readiness"] = route_readiness.copy()
            tool["managed_procedures"].extend((base, group))
            tool["managed_pairs"].append(
                {
                    "base": base["path"],
                    "group": group["path"],
                    "interface_compatible": compatible,
                    "status": "ready" if pair_ready else "degraded",
                }
            )
        ready = (
            healthy
            and all(pair["status"] == "ready" for pair in tool["managed_pairs"])
            and tracked_configuration
            and not migration["product_rename"]
        )
        has_files = any(
            row["present"] or row["symlinked"] for row in tool["managed_procedures"]
        )
        if ready:
            tool["readiness_status"] = "ready"
        elif has_files or tool["migration_required"]:
            tool["readiness_status"] = "degraded"
        if tool["installed"] or has_files or tool["migration_required"]:
            tool["status"] = (
                "configured"
                if ready and skill_ready
                else "installed"
                if healthy
                and not has_files
                and not tool["migration_required"]
                and skill_ready
                else "degraded"
            )
    return tool


def selected_podway_customizations(repository, family):
    """Read the selected family's managed bytes without probing other pairs."""
    family = "war-room" if family == "diagnosis" else family
    if family not in PODWAY_FAMILIES:
        return []
    paths = PODWAY_PAIRS[PODWAY_FAMILIES.index(family)]
    adopted = []
    for name in paths:
        relative = Path(".podway/procedures") / name
        target = repository / relative
        packaged = PODWAY_SOURCE_DIRECTORY / name
        if (
            safe_managed_file_state(target, repository)[0]
            and safe_managed_file_state(packaged, PODWAY_SOURCE_DIRECTORY)[0]
            and file_bytes(target) != file_bytes(packaged)
        ):
            adopted.append(
                {"path": str(relative), "update_explanation": "local_customization"}
            )
    return adopted


def inspect_selected_podway(
    repository,
    timeout_seconds,
    *,
    source=None,
    group=None,
    roots=(),
    entrypoint=None,
    route=None,
    resume=False,
    bootstrap=None,
    customization_basis=None,
    executable=None,
    binding_path=None,
    qualification=None,
    graph=False,
    package_locator=None,
):
    """Inspect only the selected pair and its native session."""
    result = {
        "schema_version": SCHEMA_VERSION,
        "inspection_scope": "selected-podway",
        "tools": {},
    }
    shared = Path(__file__).resolve().parents[3] / "shared"
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(shared))
    try:
        from adaptive_admission import (
            NativeClient,
            check_selected_pair,
            installed_package,
            known_source,
            read_pair_package,
            selected_pair_graph,
            selected_pair_review,
        )
        from adaptive_bundles import (
            BundleError,
            resolve_bundle,
            roots_for,
        )
        from adaptive_definitions import (
            BASE_V3,
            GROUP_V1,
            definition_id,
            member_key,
            native_document,
            pair_key,
        )
        from adaptive_entrypoint import generation_for
        from adaptive_execution import (
            invocation_assignment,
            joined_pair_graph,
            scoped_live_pair,
            scoped_original_sources,
            scoped_pair,
            scoped_runtime_preflight,
        )
        from adaptive_native_runtime import NativeRuntimeClient
        from adaptive_suitability import qualify_prepared

        repository = Path(repository).resolve()
        if qualification is not None and not resume:
            assignment = invocation_assignment(qualification)
            plan = assignment["target"]["procedure_plan"]
            generation_for(plan.get("generation", 3))
            if (
                plan.get("entrypoint") != entrypoint
                or Path(assignment["work"]["repository"]).resolve() != repository
            ):
                raise BundleError("incompatible", "Selected invocation differs")
            if (
                route is not None
                and assignment["authority"]["review"].get("route") != route
            ):
                raise BundleError(
                    "route-unavailable",
                    "Selected review route differs from its assignment",
                )
        searched = roots_for(repository, roots)
        review_routes = {"mulgae", "herdr", "subagent-review", "waived"}
        if entrypoint == "epic-squad":
            review_routes.add("not-required")
        review_routes.add("not-applicable")
        if route is not None and route not in review_routes:
            raise BundleError(
                "route-unavailable",
                "Review route is unavailable for the selected entrypoint",
            )
        if resume:
            if any((source, group, binding_path, graph, package_locator)):
                raise BundleError(
                    "invalid-arguments", "Resume uses only the retained pair"
                )
            assignment, packet, _ = scoped_runtime_preflight(
                repository,
                searched,
                entrypoint,
                qualification,
                route=route,
                bootstrap=bootstrap,
            )
        elif package_locator is None:
            paths, (base_raw, group_raw, _), binding = check_selected_pair(
                repository, source, group, binding_path, entrypoint
            )
            if any(
                not any(path.is_relative_to(root) for root in searched)
                for path in paths
            ):
                raise BundleError(
                    "unsafe", "Selected pair is outside the approved roots"
                )
            if qualification is None:
                selected_pair_review(binding, entrypoint, route)
        else:
            base_raw, group_raw, binding = read_pair_package(
                installed_package(package_locator)
            )
        if qualification is not None and route is None:
            route = assignment["authority"]["review"].get("route")
        tool = inspect_podway(
            repository,
            timeout_seconds,
            executable=executable,
            check_managed=False,
        )
        result["tools"]["podway"] = tool
        result["repository"] = repository_inventory(repository, timeout_seconds)
        if tool["runtime_readiness"]["state"] != "ready":
            raise BundleError(
                "runtime-unavailable",
                "Native CLI/workspace/session health is not established",
                {
                    "runtime_readiness": tool["runtime_readiness"],
                    "probes": tool["probes"],
                    "migration_kinds": tool["migration_kinds"],
                },
            )
        client = NativeClient(repository, tool["executable"], timeout_seconds)
        observation = client.health()
        if resume:
            if observation is None:
                raise BundleError(
                    "missing-session", "There is no selected native session to resume"
                )
            runtime = NativeRuntimeClient(client)
            workspace = runtime.workspace(packet["workspace"])
            if observation["workspace"] != workspace:
                raise BundleError(
                    "session-conflict", "Observed session belongs to another Store"
                )
            reader = scoped_original_sources(client, assignment, packet, observation)
            pair = scoped_pair(
                repository,
                searched,
                client,
                qualification,
                assignment,
                packet,
                packet["bundle_id"],
                bootstrap=bootstrap,
                source_reader=reader,
            )
            if tuple(pair["base_key"]) != member_key(observation["base"]):
                raise BundleError(
                    "session-conflict",
                    "Observed Base differs from the retained definition",
                )
            pair = scoped_live_pair(
                repository,
                searched,
                runtime,
                qualification,
                assignment,
                packet,
                pair,
                observation,
                reader,
            )
            selection = {
                "binding": pair["binding"],
                "base_key": pair["base_key"],
                "group_key": pair["group_key"],
                "retention": {
                    key: pair.get(key) for key in ("bundle_id", "path", "aliases")
                },
                "retention_status": "resolved",
                "session_mode": "selected-resume",
            }
            review = selected_pair_review(pair["binding"], entrypoint, route)
        else:
            keys = pair_key(binding)
            selected_id = definition_id(binding)
            retained = resolve_bundle(
                repository,
                searched,
                keys,
                native_identity=client.pair_identity,
                generation=3,
                bundle_id=selected_id,
            )
            if retained["status"] not in {"missing", "resolved"}:
                raise BundleError(
                    retained["status"],
                    "Selected pair retention could not be verified",
                    retained,
                )
            review = selected_pair_review(binding, entrypoint, route)
            known = package_locator is not None
            if not known:
                try:
                    record, _ = known_source(base_raw, group_source=group_raw)
                    _, _, registered = read_pair_package(record)
                    known = registered == binding
                except BundleError as error:
                    if error.code != "not-established":
                        raise
            if known:
                pair = selected_pair_graph(
                    repository,
                    source,
                    group,
                    binding_path,
                    client=client,
                    entrypoint=entrypoint,
                    package_locator=package_locator,
                    qualification=qualification,
                )
            else:
                prepared = (
                    assignment["target"].get("prepared_definition")
                    if qualification is not None
                    else None
                )
                if (
                    not isinstance(prepared, dict)
                    or prepared.get("bundle_id") != selected_id
                ):
                    raise BundleError(
                        "assessment-required",
                        "Selected pair needs independent suitability approval",
                    )
                suitability = qualify_prepared(
                    repository,
                    assignment,
                    client=client,
                    assessment=qualification.get("assessment"),
                    source_path=source,
                    group_path=group,
                    binding_path=binding_path,
                    combined_task_plan=qualification.get("combined_task_plan", False),
                )
                if suitability["status"] not in {"qualified", "qualified-known"}:
                    raise BundleError(
                        "assessment-required",
                        "Selected pair needs independent suitability approval",
                        suitability,
                    )
                pair = {
                    "bundle_id": selected_id,
                    "base_key": keys[0],
                    "group_key": keys[1],
                    "binding": suitability["binding"],
                    "structural": suitability["structural"],
                    "documents": {
                        "base": native_document(base_raw, BASE_V3),
                        "group": native_document(group_raw, GROUP_V1),
                    },
                }
            if pair["binding"] != binding:
                raise BundleError(
                    "source-drift", "Selected pair changed during inspection"
                )
            selection = {
                "binding": pair["binding"],
                "base_key": pair["base_key"],
                "group_key": pair["group_key"],
                "bundle_id": pair["bundle_id"],
                "session_mode": "source-inspection",
                "source": str(source) if source else None,
                "group": str(group) if group else None,
                "customization_basis": customization_basis,
                "retention_status": retained["status"],
                "retention": {
                    key: retained.get(key)
                    for key in ("bundle_id", "path", "aliases", "diagnostics")
                },
            }
            if graph:
                selection["graph"] = joined_pair_graph(pair)
        adopted = selected_podway_customizations(repository, pair["binding"]["family"])
        if (
            adopted
            and not resume
            and not (
                isinstance(customization_basis, str) and customization_basis.strip()
            )
        ):
            raise BundleError(
                "not-established",
                "Selected alternative requires the adopted-customization disposition",
                {"adopted_customizations": adopted},
            )
        conflict = observation is not None and (
            member_key(observation["base"]) != tuple(selection["base_key"])
            or not resume
            and observation.get("selection") is not None
            and observation["selection"]["definition_digest"]
            != selection["group_key"][2]
        )
        result["selected_procedure"] = {
            **selection,
            "status": "session-conflict" if conflict else "ready",
            "adopted_customizations": adopted,
            "provider_readiness": "owned-by-selected-review-route",
            "review_route": review,
            "work_identity_reconciliation_required": observation is not None,
            "session": {
                "state": observation["lifecycle"] if observation else "none",
                "cursor": observation["cursor"] if observation else None,
                "definition_conflict": conflict,
                "work_identity_reconciliation_required": observation is not None,
            },
            "interpreter": sys.executable,
        }
    except ModuleNotFoundError as error:
        result["selected_procedure"] = {
            "status": "missing-prerequisite",
            "dependency": error.name,
            "continuation": {
                "skill": "aquarium:dev-setup-global",
                "component": "aquarium-python",
            },
            "interpreter": sys.executable,
        }
    except (ValueError, KeyError, TypeError, OSError) as error:
        result["selected_procedure"] = {
            "status": getattr(error, "code", "corrupt"),
            "message": str(error),
            "details": getattr(error, "details", {}),
            "interpreter": sys.executable,
        }
    finally:
        sys.path.remove(str(shared))
        sys.dont_write_bytecode = previous_bytecode
    return result


def project_toolchain_inspector():
    source = Path(__file__).with_name("project_toolchains.py")
    spec = importlib.util.spec_from_file_location("aquarium_project_toolchains", source)
    module = importlib.util.module_from_spec(spec)
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return module


def inspect_mise(timeout_seconds):
    return project_toolchain_inspector().inspect_mise(
        base_tool,
        run_command,
        timeout_seconds,
    )


def inspect_project_toolchains(repository, timeout_seconds):
    return project_toolchain_inspector().inspect_project(
        repository, safe_managed_file_state, run_command, base_tool, timeout_seconds
    )


def _load_codegraph_probe() -> Any:
    module = sys.modules.get("aquarium_codegraph_probe")
    if module is not None:
        return module
    target = Path(__file__).resolve().parents[3] / "shared/probe_codegraph.py"
    spec = importlib.util.spec_from_file_location("aquarium_codegraph_probe", target)
    if spec is None or spec.loader is None:
        raise InspectionError("inspector_unavailable", "codegraph probe is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules["aquarium_codegraph_probe"] = module
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop("aquarium_codegraph_probe", None)
        raise
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return module


def inspect(
    requested_path: str,
    timeout_seconds: float,
    include_podway: bool = False,
    include_sorage: bool = False,
    sorage_upgrade_preflight_complete: bool = False,
    require_mulgae_mcp: bool = False,
    expected_mulgae_mcp: str | None = None,
    expected_gaori_mcp: str | None = None,
    expected_sorage_mcp: str | None = None,
    include_haepari: bool = False,
    haepari_resource: str | None = None,
    include_haeryong: bool = False,
    haeryong_profile: str | None = None,
    include_codegraph: bool = False,
    include_project_toolchains: bool = False,
    host: str | None = None,
) -> dict[str, Any]:
    active_host = resolve_host_profile(host)
    repository = resolve_repository(requested_path, timeout_seconds)
    canonical_skills_root = Path.home() / ".agents/skills"
    trusted_global_skills = {
        name: {
            "canonical_path": str(path),
            "present": path.exists(),
            "verification_scope": "presence_only",
        }
        for name, path in (
            (
                skill_name,
                humanizer_expected_target()
                if skill_name == "humanizer"
                else canonical_skills_root / skill_name,
            )
            for skill_name in CANONICAL_TRUSTED_SKILLS
        )
    }
    tools = {
        "sanho": inspect_sanho(
            repository,
            timeout_seconds,
            agent_skill=trusted_global_skills.get("use-sanho"),
        ),
        "mulgae": inspect_mulgae(
            repository,
            timeout_seconds,
            require_mcp=require_mulgae_mcp,
            expected_mcp_scope=expected_mulgae_mcp,
            agent_skill=trusted_global_skills.get("use-mulgae"),
            host=active_host,
        ),
        "gaori": inspect_gaori(
            repository,
            timeout_seconds,
            agent_skill=trusted_global_skills.get("use-gaori"),
            host=active_host,
        ),
        "sorage": inspect_sorage(
            repository,
            timeout_seconds,
            include_readiness=include_sorage,
            agent_skill=trusted_global_skills.get("use-sorage"),
            start_exchange_skill=trusted_global_skills.get("start-exchange"),
            join_exchange_skill=trusted_global_skills.get("join-exchange"),
            supervise_channel_skill=trusted_global_skills.get("supervise-channel"),
            report_channel_skill=trusted_global_skills.get("report-channel"),
            upgrade_preflight_complete=sorage_upgrade_preflight_complete,
            host=active_host,
        ),
    }
    if include_podway:
        tools["podway"] = inspect_podway(
            repository,
            timeout_seconds,
            agent_skill=trusted_global_skills["use-podway"],
            authoring_skill=trusted_global_skills["create-podway-procedure"],
        )
    if include_haepari:
        tools["haepari"] = inspect_haepari(
            repository,
            timeout_seconds,
            resource_id=haepari_resource,
            agent_skill=trusted_global_skills.get("use-haepari"),
        )
    if include_haeryong:
        tools["haeryong"] = inspect_haeryong(
            repository,
            timeout_seconds,
            profile=haeryong_profile,
            agent_skill=trusted_global_skills.get("use-haeryong"),
        )
    if include_codegraph:
        tools["codegraph"] = _load_codegraph_probe().probe_codegraph(
            repository=repository,
            host=active_host,
            timeout=timeout_seconds,
        )
    requested_mcp = {
        name: assess_requested_mcp_scope(tools[name]["mcp_registration"], scope)
        for name, scope in (
            ("mulgae", expected_mulgae_mcp),
            ("gaori", expected_gaori_mcp),
            ("sorage", expected_sorage_mcp),
        )
        if scope is not None
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "host": active_host,
        "repository": repository_inventory(repository, timeout_seconds),
        **(
            {
                "project_toolchains": inspect_project_toolchains(
                    repository, timeout_seconds
                )
            }
            if include_project_toolchains
            else {}
        ),
        "trusted_global_skills": trusted_global_skills,
        "tools": tools,
        **(
            {"host_hooks": inspect_zcode_hook_trust(repository)}
            if active_host == "zcode"
            else {}
        ),
        **({"requested_mcp": requested_mcp} if requested_mcp else {}),
    }


def parse_arguments() -> argparse.Namespace:
    parser = JsonArgumentParser(description=__doc__)
    parser.add_argument(
        "--host",
        choices=SUPPORTED_HOSTS,
        default=None,
        help="Target host profile (agy, claude, codex, zcode); auto-detected when omitted",
    )
    parser.add_argument(
        "--include-project-toolchains",
        action="store_true",
        help="Include project-local toolchain discovery for general or mise-scoped setup",
    )
    parser.add_argument(
        "--repository", required=True, help="Path inside the Git worktree to inspect"
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=10.0,
        help="Timeout for each read-only command",
    )
    parser.add_argument(
        "--include-sorage",
        action="store_true",
        help="Include explicitly selected Sorage readiness diagnostics",
    )
    parser.add_argument(
        "--sorage-upgrade-preflight-complete",
        action="store_true",
        help="Confirm that the selected older Sorage installation passed backup and restore preflight",
    )
    parser.add_argument(
        "--include-podway",
        action="store_true",
        help="Include explicitly requested Podway readiness diagnostics",
    )
    parser.add_argument(
        "--include-haepari",
        action="store_true",
        help="Include explicitly requested Haepari readiness diagnostics",
    )
    parser.add_argument(
        "--haepari-resource",
        help="One registered Haepari resource id narrowed onto --include-haepari",
    )
    parser.add_argument(
        "--include-haeryong",
        action="store_true",
        help="Include explicitly requested Haeryong readiness diagnostics",
    )
    parser.add_argument(
        "--haeryong-profile",
        help="Optional Haeryong profile name narrowed onto --include-haeryong",
    )
    parser.add_argument(
        "--include-codegraph",
        action="store_true",
        help="Include explicitly requested optional CodeGraph readiness diagnostics",
    )
    parser.add_argument(
        "--require-mulgae-mcp",
        action="store_true",
        help="Require an explicitly selected Mulgae MCP registration for status",
    )
    parser.add_argument("--expected-mulgae-mcp", choices=("global", "local", "none"))
    parser.add_argument("--expected-gaori-mcp", choices=("global", "local", "none"))
    parser.add_argument("--expected-sorage-mcp", choices=("global", "local", "none"))
    selected = parser.add_mutually_exclusive_group()
    selected.add_argument(
        "--selected-podway-source",
        help="Inspect one explicit selected Procedure without other provider probes",
    )
    selected.add_argument(
        "--resume-selected-podway",
        action="store_true",
        help="Resolve the existing selected session by its native tuple",
    )
    parser.add_argument(
        "--podway-root",
        action="append",
        default=[],
        help="One approved searched Procedure root; supply every root",
    )
    parser.add_argument(
        "--podway-entrypoint",
        choices=(
            "task-handler",
            "epic-handler",
            "epic-squad",
            "epic-validator",
            "new-feature",
            "new-project",
            "refactor",
            "war-room",
        ),
    )
    parser.add_argument(
        "--podway-review-route",
        choices=(
            "mulgae",
            "herdr",
            "subagent-review",
            "waived",
            "not-required",
            "not-applicable",
        ),
    )
    parser.add_argument(
        "--podway-bootstrap",
        help="Additional selected binding locator to cross-check on resume",
    )
    parser.add_argument(
        "--podway-customization-basis",
        help="Existing approved envelope's adopted-customization obligation disposition",
    )
    parser.add_argument("--podway-group", help="Exact selected Execution Group source")
    parser.add_argument(
        "--podway-binding", help="Exact selected adaptive binding JSON path"
    )
    parser.add_argument(
        "--podway-qualification",
        help="Ordinary assignment/assessment context JSON path",
    )
    arguments = parser.parse_args()
    if arguments.selected_podway_source or arguments.resume_selected_podway:
        if arguments.include_project_toolchains:
            raise InspectionError(
                "invalid_arguments",
                "Selected Podway inspection excludes project toolchain discovery",
            )
        if not arguments.podway_root or not arguments.podway_entrypoint:
            raise InspectionError(
                "invalid_arguments",
                "Selected admission needs all approved --podway-root values and --podway-entrypoint",
            )
        if arguments.selected_podway_source and not (
            arguments.podway_group and arguments.podway_binding
        ):
            raise InspectionError(
                "invalid_arguments", "Selection requires Base, Group and binding"
            )
        if arguments.resume_selected_podway and (
            arguments.podway_group or arguments.podway_binding
        ):
            raise InspectionError(
                "invalid_arguments", "Resume uses the retained Group and binding"
            )
    elif (
        arguments.podway_group
        or arguments.podway_root
        or arguments.podway_entrypoint
        or arguments.podway_review_route
        or arguments.podway_bootstrap
        or arguments.podway_customization_basis
        or arguments.podway_binding
        or arguments.podway_qualification
    ):
        raise InspectionError(
            "invalid_arguments",
            "Selected-source arguments require selected admission or resume",
        )
    if arguments.sorage_upgrade_preflight_complete and not arguments.include_sorage:
        raise InspectionError(
            "invalid_arguments",
            "--sorage-upgrade-preflight-complete requires --include-sorage",
        )
    if arguments.haepari_resource and not arguments.include_haepari:
        raise InspectionError(
            "invalid_arguments",
            "--haepari-resource requires --include-haepari",
        )
    if arguments.haeryong_profile is not None:
        if not arguments.include_haeryong:
            raise InspectionError(
                "invalid_arguments",
                "--haeryong-profile requires --include-haeryong",
            )
        _validate_haeryong_profile(arguments.haeryong_profile)
    if (
        not math.isfinite(arguments.timeout_seconds)
        or arguments.timeout_seconds <= 0
        or arguments.timeout_seconds > MAX_COMMAND_TIMEOUT_SECONDS
    ):
        raise InspectionError(
            "invalid_arguments",
            f"--timeout-seconds must be greater than zero and at most {MAX_COMMAND_TIMEOUT_SECONDS:g}",
        )
    return arguments


def emit(payload: dict[str, Any]) -> None:
    json.dump(payload, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


def main() -> int:
    try:
        arguments = parse_arguments()
        if arguments.selected_podway_source or arguments.resume_selected_podway:
            result = inspect_selected_podway(
                resolve_repository(arguments.repository, arguments.timeout_seconds),
                arguments.timeout_seconds,
                source=arguments.selected_podway_source,
                group=arguments.podway_group,
                roots=arguments.podway_root,
                entrypoint=arguments.podway_entrypoint,
                route=arguments.podway_review_route,
                resume=arguments.resume_selected_podway,
                bootstrap=arguments.podway_bootstrap,
                customization_basis=arguments.podway_customization_basis,
                binding_path=arguments.podway_binding,
                qualification=json.loads(
                    Path(arguments.podway_qualification).read_text()
                )
                if arguments.podway_qualification
                else None,
            )
            emit(result)
            return 0 if result["selected_procedure"]["status"] == "ready" else 2
        extra_kwargs: dict[str, Any] = {}
        if arguments.host is not None:
            extra_kwargs["host"] = arguments.host
        emit(
            inspect(
                arguments.repository,
                arguments.timeout_seconds,
                include_podway=arguments.include_podway,
                include_sorage=arguments.include_sorage,
                sorage_upgrade_preflight_complete=arguments.sorage_upgrade_preflight_complete,
                require_mulgae_mcp=arguments.require_mulgae_mcp,
                expected_mulgae_mcp=arguments.expected_mulgae_mcp,
                expected_gaori_mcp=arguments.expected_gaori_mcp,
                expected_sorage_mcp=arguments.expected_sorage_mcp,
                include_haepari=arguments.include_haepari,
                haepari_resource=arguments.haepari_resource,
                include_haeryong=arguments.include_haeryong,
                haeryong_profile=arguments.haeryong_profile,
                include_codegraph=arguments.include_codegraph,
                include_project_toolchains=arguments.include_project_toolchains,
                **extra_kwargs,
            )
        )
        return 0
    except InspectionError as error:
        emit(
            {
                "schema_version": SCHEMA_VERSION,
                "error": {"code": error.code, "message": str(error)},
            }
        )
        return error.exit_code
    except Exception as error:  # noqa: BLE001 - keep the CLI error boundary JSON-only
        emit(
            {
                "schema_version": SCHEMA_VERSION,
                "error": {
                    "code": "inspection_failed",
                    "message": "unexpected local inspection failure",
                    "type": type(error).__name__,
                },
            }
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
