"""Collect simultaneous four-host qualification evidence in one manual Job."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import manual_cases
import recipe_lib as lib

SUITE = "four-host-qualification"
HOST_NAMES = ("agy", "claude", "codex", "zcode")
HOST_ENV_VARS = {
    "agy": "AQUARIUM_GUEST_AGY",
    "claude": "AQUARIUM_GUEST_CLAUDE",
    "codex": "AQUARIUM_GUEST_CODEX",
    "zcode": "AQUARIUM_GUEST_ZCODE",
}
CASE_IDS = (
    "four-host-coexistence-discovery",
    "prior-edition-replacement",
    "commit-gate-enforcement",
    "direct-execution",
    "delegated-execution",
    "zero-drift-restoration",
)
REQUIRED_FIXTURE_FILES = frozenset({"docs/roadmap/README.md", "checks.json"})


def observe_host_binaries(context: Any) -> dict[str, dict[str, Any]]:
    """Verify all four host CLIs exist as absolute executables and record versions."""
    hosts: dict[str, dict[str, Any]] = {}
    for host in HOST_NAMES:
        binary = getattr(context, host, "") or lib.optional_context_value(
            HOST_ENV_VARS[host]
        )
        if not binary or not binary.startswith("/"):
            raise lib.RecipeError(
                f"four-host-qualification requires absolute {HOST_ENV_VARS[host]}",
                "incomplete",
            )
        path = Path(binary)
        if not path.is_file():
            raise lib.RecipeError(
                f"four-host-qualification host binary is missing: {host}",
                "incomplete",
            )
        version = lib.run([binary, "--version"], timeout=60)
        hosts[host] = {
            "executable": binary,
            "version": (version.stdout or version.stderr).strip(),
            "exit_code": version.returncode,
        }
    return hosts


def observe_sealed_host_artifacts(context: Any) -> dict[str, str]:
    """Pin each sealed host-specific candidate payload under host-artifacts/<host>."""
    digests: dict[str, str] = {}
    expected_digests = context.inputs.get("host_artifact_tree_sha256")
    for host in HOST_NAMES:
        root = context.root / "host-artifacts" / host
        if not root.is_dir():
            raise lib.RecipeError(
                f"missing sealed {host} candidate artifact under host-artifacts/{host}",
                "incomplete",
            )
        digest = lib.tree_sha256_from_directory(root)
        if (
            isinstance(expected_digests, dict)
            and host in expected_digests
            and digest != expected_digests[host]
        ):
            raise lib.RecipeError(
                f"sealed {host} candidate artifact digest differs from inputs.json",
                "incomplete",
            )
        digests[host] = digest
    return digests


def observe_environment(context: Any, phase: str) -> dict[str, Any]:
    candidate = phase == "candidate"
    expected = context.dev_version if candidate else context.inputs["prior"]["version"]
    version = context.established_plugin_version()
    if version != expected.removeprefix("v"):
        raise lib.RecipeError(
            f"{phase} needs the sealed Aquarium installation on primary host",
            "incomplete",
        )
    hosts = observe_host_binaries(context)
    codex_hooks = lib.inspect_codex_hooks_config(context.home)
    result: dict[str, Any] = {
        "aquarium": {
            "primary_host": getattr(context, "host", "agy"),
            "version": version,
            "codex_hooks": codex_hooks,
        },
        "hosts": {name: {"version": row["version"]} for name, row in hosts.items()},
    }
    if candidate:
        result["host_artifacts"] = observe_sealed_host_artifacts(context)
    return result


def run(context: Any, phase: str, case: str | None = None) -> int:
    return manual_cases.run(
        context,
        phase,
        case,
        suite=SUITE,
        case_ids=CASE_IDS,
        observe_environment=observe_environment,
        profile_name="candidate",
        require_podway=False,
        baseline_check="four-host-baseline",
        required_fixture_files=REQUIRED_FIXTURE_FILES,
        env_identity_keys=("aquarium", "hosts"),
    )
