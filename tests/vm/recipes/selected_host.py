"""One native verification host per manual Job, independent of the developer's CLI."""

from __future__ import annotations

import os
from pathlib import Path
from subprocess import SubprocessError
from typing import Any

SUITE = "single-host-qualification"
SUITES = (SUITE, "haeryong-adoption")
CONFIG_ENV = {"claude": "CLAUDE_CONFIG_DIR", "zcode": "ZCODE_STORAGE_DIR"}
CASE_IDS = (
    "installation-discovery",
    "commit-gate-enforcement",
    "direct-execution",
    "delegated-execution",
    "zero-drift-restoration",
)
# Native turns are manually observed. Never infer one from plugin discovery,
# the hook subprocess, or Haeryong's non-AI CLI checks.
LIVE_CHECKS = {
    SUITE: {
        "direct-execution": "native-skill-turn",
        "delegated-execution": "native-child-turn",
    },
    "haeryong-adoption": {"local-non-ai-drafts-smoke": "native-draft-turn"},
}


def valid_turn(suite: str, receipt: dict[str, Any], host: str) -> bool:
    """Reconcile the operator's native observation with the pinned original."""
    case = receipt.get("case")
    if case is not None and not isinstance(case, str):
        return False
    observations = receipt.get("observations")
    if not isinstance(observations, dict) or not observations:
        return False
    states = []
    for row in observations.values():
        if not isinstance(row, dict) or row.get("status") not in (
            "pass",
            "fail",
            "unobserved",
        ):
            return False
        states.append(row["status"])
    outcome = (
        "fail"
        if "fail" in states
        else "incomplete"
        if "unobserved" in states
        else "pass"
    )
    if receipt.get("outcome") != outcome:
        return False
    check = LIVE_CHECKS[suite].get(case)
    if not check:
        return True
    if check not in observations:
        return False
    row = observations[check]
    if row["status"] == "unobserved":
        return True
    turn = receipt.get("execution")
    if not isinstance(turn, dict) or turn.get("observed_host") != host:
        return False
    if turn.get("authenticated") is not True:
        return False
    keys = ["session_id", "model", "effort"]
    # A failed attempt can end before a child or draft is created.
    if case == "delegated-execution" and (
        row["status"] == "pass" or "child_id" in turn
    ):
        keys.append("child_id")
        if turn.get("child_id") == turn.get("session_id"):
            return False
    if case == "local-non-ai-drafts-smoke" and (
        row["status"] == "pass" or "draft_id" in turn
    ):
        keys.append("draft_id")
    for key in keys:
        value = turn.get(key)
        if not isinstance(value, str) or not value.strip():
            return False
        if key.endswith("_id") and (
            value != value.strip() or value.lower() == "unknown"
        ):
            return False
    path = f"results/{suite}/originals/{case}.native"
    refs = row.get("evidence")
    return isinstance(refs, list) and any(
        isinstance(ref, dict)
        and ref.get("path") == path
        and type(ref.get("bytes")) is int
        and ref["bytes"] > 0
        for ref in refs
    )


def requested_host(context: Any) -> str:
    import recipe_lib as lib

    host = context.inputs.get("requested_host")
    if (
        not isinstance(host, str)
        or host not in lib.SUPPORTED_HOST_ARTIFACTS
        or context.host != host
    ):
        raise lib.RecipeError(
            "Guest host differs from the sealed request", "incomplete"
        )
    return host


def config_root(context: Any) -> Path:
    """Resolve the same physical guest directory for all phases and the native CLI."""
    import recipe_lib as lib

    host = requested_host(context)
    name = CONFIG_ENV[host]
    default = context.home / f".{host}"
    # Explicit CLAUDE_CONFIG_DIR changes the MCP file even at ~/.claude.
    override = os.environ.get(name)
    root = Path(override) if override is not None else default
    if (
        override != context.inputs.get("config_root")
        or root == context.home
        or not root.is_relative_to(context.home)
        or root.resolve() != root
    ):
        raise lib.RecipeError(f"Unsafe or mismatched {name} in guest", "incomplete")
    return root


def plugin_root(context: Any) -> Path:
    root = config_root(context)
    return root / ("cli/plugins" if context.host == "zcode" else "plugins")


def registered_plugin(context: Any) -> dict[str, Any] | None:
    """Read only the selected Claude/ZCode guest's marketplace registration."""
    import recipe_lib as lib

    path = plugin_root(context) / "installed_plugins.json"
    if path.resolve() != path:
        raise lib.RecipeError("Unsafe installed plugin registry")
    if not path.exists():
        return None
    document = lib.read_json_safe(path)
    entries = document.get("plugins", document) if isinstance(document, dict) else None
    if not isinstance(entries, dict):
        raise lib.RecipeError("Unreadable installed plugin registry", "incomplete")
    key = f"aquarium@{context.marketplace}"
    if key not in entries:
        return None
    row = entries[key]
    if isinstance(row, list):
        if not row:
            return None
        if len(row) == 1:
            row = row[0]
    if (
        not isinstance(row, dict)
        or not isinstance(row.get("version"), str)
        or not row["version"]
    ):
        raise lib.RecipeError("Ambiguous Aquarium registration", "incomplete")
    if "installPath" in row:
        expected = context.installed_plugin_dir(row["version"])
        if row["installPath"] != str(expected):
            raise lib.RecipeError(
                "Aquarium registration points outside the selected cache", "incomplete"
            )
    return row


def observe_environment(context: Any, phase: str) -> dict[str, Any]:
    """Verify the selected guest CLI and its installed package at each boundary."""
    import recipe_lib as lib

    host = requested_host(context)
    binary = context.require_host_binary(host)
    try:
        version = lib.run([binary, "--version"], timeout=60)
    except (OSError, SubprocessError) as error:
        raise lib.RecipeError(f"Cannot run {host} CLI", "incomplete") from error
    cli_version = (version.stdout or version.stderr).strip()
    if version.returncode or not cli_version:
        raise lib.RecipeError(f"Cannot identify {host} CLI", "incomplete")
    candidate = phase == "candidate"
    expected = context.dev_version if candidate else context.inputs["prior"]["version"]
    installed = context.established_plugin_version()
    identity = {"primary_host": host, "host_version": cli_version, "version": installed}
    if host in CONFIG_ENV:
        identity["config_root"] = str(config_root(context))
        identity["config_explicit"] = "config_root" in context.inputs
    if (
        not candidate
        and installed is None
        and host == "agy"
        and not context.prior_supports_agy()
    ):
        # The pre-AGY release lives in the Codex cache. Verify its bytes without
        # launching another CLI or treating that release as an AGY installation.
        from squad_channel import verify_installed_payload

        prior = context.root / "prior-artifact/plugins/aquarium"
        release = expected.removeprefix("v")
        cache = lib.installed_plugin_dir(
            context.home, "codex", context.marketplace, release
        )
        if not (
            prior / ".codex-plugin/plugin.json"
        ).is_file() or not cache.is_relative_to(context.home):
            raise lib.RecipeError("Missing or unsafe legacy baseline", "incomplete")
        verify_installed_payload(prior, cache)
        identity["legacy_codex_version"] = release
    elif installed != expected.removeprefix("v") and not (
        not candidate and host in CONFIG_ENV and installed is None
    ):
        raise lib.RecipeError(
            f"{phase} needs the sealed Aquarium installation on {host}", "incomplete"
        )
    if candidate:
        from squad_channel import verify_installed_payload

        artifact = lib.ensure_host_artifact(context.root, host, context.inputs)
        source = artifact / (
            "plugin" if host == "agy" else "marketplace/plugins/aquarium"
        )
        target = context.installed_plugin_dir(installed)
        # Hosts can add their own metadata. Check every shipped file, not those additions.
        if (
            not source.is_dir()
            or not target.is_dir()
            or target.resolve() != target
            or not target.is_relative_to(context.home)
        ):
            raise lib.RecipeError("Missing or unsafe installed candidate", "incomplete")
        verify_installed_payload(source, target)
        identity["artifact_sha256"] = context.inputs["host_artifact_tree_sha256"][host]
    return {"aquarium": identity}


def run(context: Any, phase: str, case: str | None = None) -> int:
    import manual_cases

    return manual_cases.run(
        context,
        phase,
        case,
        suite=SUITE,
        case_ids=CASE_IDS,
        observe_environment=observe_environment,
        profile_name="candidate",
        require_podway=False,
        baseline_check="selected-host-baseline",
        required_fixture_files={"docs/roadmap/README.md", "checks.json"},
        env_identity_keys=("aquarium",),
    )
