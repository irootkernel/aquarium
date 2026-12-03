"""Observe a separately authorized manual Podway upgrade and restoration.

The operator owns installation, original-writer settlement, runtime discard and
native skill execution. These phases never install, reset or dispatch an agent.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import tarfile
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import recipe_lib as lib

# Complete 1:1 accounting of all 6 retired `epic-role-procedures` groups (36 keys):
# the 4 core role/procedure groups (26 keys) consolidated into `podway-upgrade` +
# adaptive unit checks, plus the 2 cross-suite groups (`rendered-ui-consumer` 5 keys
# and `retained-and-opt-out-upgrade` 5 keys) consolidated into `squad-channel` /
# `podway-upgrade` Store 15/16 + `consumer-cleanup`.
CONSOLIDATED_ROLE_PROCEDURE_GROUPS: dict[str, dict[str, str]] = {
    "handler-admission-and-roles": {
        "exact-packaged-both": "podway-upgrade:skill-discovery",
        "independent-te-continuity-ee": "podway-upgrade:epic-startup",
        "bounded-to-so": "podway-upgrade:task-startup",
        "no-task-phase": "podway-upgrade:task-startup",
        "host-denial-held": "podway-upgrade:skill-discovery",
        "foreign-and-busy-refused": "podway-upgrade:skill-discovery",
    },
    "planning-member-validation": {
        "exact-approved-start-and-begin": "podway-upgrade:task-startup",
        "uncertain-begin-no-double-start": "podway-upgrade:skill-discovery",
        "exact-member-commit": "podway-upgrade:task-startup",
        "substantive-roster-gate": "podway-upgrade:epic-startup",
        "qualified-validation-successor": "podway-upgrade:epic-startup",
        "actual-closeout-acceptance": "podway-upgrade:epic-startup",
    },
    "criteria-and-roadmap-promotion": {
        "superseded-citation-refused": "podway-upgrade:epic-startup",
        "resolved-current-citation": "podway-upgrade:epic-startup",
        "roadmap-only-git-original": "podway-upgrade:epic-startup",
        "exact-postimage-record-commit": "podway-upgrade:epic-startup",
        "unchanged-ee-zero-dispatch": "podway-upgrade:epic-startup",
        "verified-live-and-historical-proof": "podway-upgrade:epic-startup",
        "unexpected-drift-held": "podway-upgrade:epic-startup",
    },
    "verification-and-review-reuse": {
        "first-independent-integration": "podway-upgrade:task-startup",
        "selected-technical-route": "podway-upgrade:task-startup",
        "same-target-no-repeat": "podway-upgrade:task-startup",
        "changed-missing-unknown-due": "podway-upgrade:epic-startup",
        "receipt-input-delta": "podway-upgrade:epic-startup",
        "shared-identity-checked": "podway-upgrade:skill-discovery",
        "herdr-original-ordinal-recovery": "podway-upgrade:epic-startup",
    },
    "rendered-ui-consumer": {
        "unchanged-filter-and-transition-reuse": "squad-channel:rendered-ui-consumer",
        "changed-transition-destination-focus-state": "squad-channel:rendered-ui-consumer",
        "browser-unavailable-before-and-during": "squad-channel:rendered-ui-consumer",
        "documentation-no-impact": "squad-channel:rendered-ui-consumer",
        "stale-or-authored-capture-refused": "squad-channel:rendered-ui-consumer",
    },
    "retained-and-opt-out-upgrade": {
        "released-retained-baseline": "squad-channel:retained-and-opt-out-upgrade",
        "preserved-retained-role-and-source": "squad-channel:retained-and-opt-out-upgrade",
        "opt-out-no-podway": "squad-channel:retained-and-opt-out-upgrade",
        "isolated-fresh-gen2": "squad-channel:retained-and-opt-out-upgrade",
        "consumer-restoration": "podway-upgrade:consumer-restoration",
    },
}


def _materialize_binary(
    root: Path,
    relative: str,
    archive_member: str,
    archive_sha256: str | None,
    binary_sha256: str | None,
    label: str,
) -> Path:
    """Derive a pinned Podway executable from its admitted official archive."""
    payload = root / relative
    destination = payload / "bin/podway"
    archive = payload / "archive.tar.gz"
    for path in (root / "dependencies", payload, destination.parent):
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise lib.RecipeError(f"{label} release directory is unsafe")
    if archive.is_symlink() or not archive.is_file():
        raise lib.RecipeError(f"{label} archive is not a regular sealed file")
    if lib.sha256_file(archive) != archive_sha256:
        raise lib.RecipeError(f"{label} archive differs from its pinned hash")
    if destination.is_symlink():
        raise lib.RecipeError(f"{label} executable must not be a symlink")
    if destination.exists():
        if (
            not destination.is_file()
            or stat.S_IMODE(destination.stat().st_mode) != 0o755
            or lib.sha256_file(destination) != binary_sha256
        ):
            raise lib.RecipeError(f"existing {label} executable differs from its pin")
        return destination
    try:
        with tarfile.open(archive, "r:gz") as package:
            members = [
                member
                for member in package.getmembers()
                if member.name == archive_member
            ]
            if len(members) != 1 or not members[0].isfile():
                raise lib.RecipeError(
                    f"archive must contain one regular {label} executable"
                )
            source = package.extractfile(members[0])
            if source is None:
                raise lib.RecipeError(f"{label} executable cannot be read")
            with source:
                data = source.read()
    except tarfile.TarError as error:
        raise lib.RecipeError(f"{label} archive cannot be decoded") from error
    if hashlib.sha256(data).hexdigest() != binary_sha256:
        raise lib.RecipeError(f"extracted {label} executable differs from its pin")
    destination.parent.mkdir(mode=0o755, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".podway-", dir=destination.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), 0o755)
            os.fsync(stream.fileno())
        os.link(temporary, destination)
    finally:
        os.unlink(temporary)
    return destination


def materialize_candidate_binary(root: Path, release: dict[str, Any]) -> Path:
    """Derive the pinned candidate executable from the admitted official archive."""
    relative = "dependencies/podway-0.2.19"
    if release.get("payload_root") != relative:
        raise lib.RecipeError("candidate release path differs from the sealed contract")
    return _materialize_binary(
        root,
        relative,
        "podway-0.2.19-aarch64-apple-darwin/bin/podway",
        release.get("archive_sha256"),
        release.get("binary_sha256"),
        "candidate",
    )


def materialize_previous_binary(root: Path, release: dict[str, Any]) -> Path:
    """Derive the pinned previous executable from the admitted official archive."""
    relative = "dependencies/podway-0.2.17"
    if release.get("previous_payload_root") != relative:
        raise lib.RecipeError("previous release path differs from the sealed contract")
    previous = release.get("previous_release") or {}
    return _materialize_binary(
        root,
        relative,
        "podway-0.2.17-aarch64-apple-darwin/bin/podway",
        previous.get("archive_sha256"),
        previous.get("binary_sha256"),
        "previous",
    )


def observe_tools(context: Any, stage: str) -> dict[str, Any]:
    profile = context.profile("stable" if stage == "prior" else "podway-candidate")
    components = {row["name"]: row for row in profile["components"]}
    executable = Path(lib.context_value("AQUARIUM_GUEST_PODWAY"))
    if executable.is_symlink() or not executable.is_file():
        raise lib.RecipeError(
            "Podway must be a regular installed executable", "incomplete"
        )
    actual = "sha256:" + lib.sha256_file(executable)
    if actual != components["podway"]["executable_sha256"]:
        raise lib.RecipeError(
            "installed Podway differs from the selected profile; it was not executed",
            "incomplete",
        )
    installed_digests = {}
    names = ("use-podway", "create-podway-procedure")
    scoped_candidate = (
        stage == "candidate" and components["podway"]["version"] == "v0.2.19"
    )
    for name in names:
        skill = context.home / ".agents/skills" / name
        pin = components.get(name)
        if scoped_candidate or pin is not None:
            if pin is None:
                raise lib.RecipeError(f"candidate profile lacks {name}", "incomplete")
            digest = lib.skill_tree_digest(context.checkout, skill)
            if digest != pin["skill_tree"]["sha256"]:
                raise lib.RecipeError(
                    f"installed {name} tree differs from the selected profile",
                    "incomplete",
                )
            installed_digests[name] = digest
        elif name == "create-podway-procedure":
            # A pre-existing authoring skill has no Podway baseline pin.
            # Retain its actual identity for exact rollback.
            if skill.is_symlink():
                raise lib.RecipeError(f"unsafe installed {name} tree", "incomplete")
            installed_digests[name] = (
                lib.skill_tree_digest(context.checkout, skill)
                if skill.exists()
                else None
            )
    generation = (
        []
        if components["podway"]["version"] == "v0.2.14"
        else ["--contract-generation", "2"]
    )
    output = lib.run(
        [str(executable), *generation, "--json", "version", "--identity"], timeout=30
    )
    identity = json.loads(output.stdout)
    result = identity.get("result", {})
    if (
        output.returncode
        or identity.get("schema") != "podway.output/v4"
        or result.get("schema") != "podway.version-result/v2"
        or result.get("version") != components["podway"]["version"]
    ):
        raise lib.RecipeError("installed Podway identity is unavailable", "incomplete")
    if stage == "candidate":
        release = context.inputs["podway_upgrade"]
        if any(
            result.get(key) != release[key]
            for key in ("source_commit", "contract_manifest_digest")
        ):
            raise lib.RecipeError(
                "candidate Podway source or manifest differs", "incomplete"
            )
    if (
        scoped_candidate
        and release.get("paired_skill_tree_sha256") != installed_digests
    ):
        raise lib.RecipeError(
            "candidate Podway paired skill identities differ", "incomplete"
        )
    return {
        "identity": identity,
        "binary_sha256": actual,
        "skill_tree_sha256": installed_digests["use-podway"],
        "paired_skill_tree_sha256": installed_digests,
    }


def restoration_state(skills: dict[str, Any]) -> dict[str, Any]:
    configuration = skills.get("effective_configuration")
    scopes = skills.get("scopes")
    rules = (
        [
            row
            for row in scopes
            if isinstance(row, dict) and row.get("scope") == "codex-rules"
        ]
        if isinstance(scopes, list)
        else []
    )
    if (
        not isinstance(configuration, dict)
        or not isinstance(configuration.get("marketplaces"), dict)
        or not isinstance(configuration.get("installed_plugin"), dict)
        or len(rules) != 1
    ):
        raise lib.RecipeError(
            "restoration needs native configuration, registration and rules observations",
            "incomplete",
        )
    return {"configuration": configuration, "rules": rules[0]}


def run(
    context: Any,
    phase: str,
    skill_identity: Callable[[str], dict[str, Any]],
    *,
    suite: str = "podway-upgrade",
) -> int:
    lib.verify_guest_identity()
    lib.verify_sealed_inputs(context.root)
    release = context.inputs.get("podway_upgrade")
    if not isinstance(release, dict) or release.get("contract_generation") != 2:
        raise lib.RecipeError(
            "manual Podway upgrade requires its sealed release input", "incomplete"
        )
    lib.guard(context.root)
    results = lib.results_directory(suite)
    targets = {
        "prepare": "prepared.json",
        "candidate": "candidate.json",
        "consumer-cleanup": "consumer-cleanup.json",
    }
    if phase not in targets:
        raise lib.RecipeError(f"unknown podway-upgrade phase: {phase}")
    if phase == "consumer-cleanup":
        aggregate_path = results / "inventories.json"
        aggregate = lib.read_json_safe(aggregate_path)
        if not aggregate_path.exists():
            aggregate = {
                "schema": "aquarium.vm-suite-inventories/v1",
                "inventories": {},
            }
        if (
            not isinstance(aggregate, dict)
            or aggregate.get("schema") != "aquarium.vm-suite-inventories/v1"
            or not isinstance(aggregate.get("inventories"), dict)
            or not isinstance(aggregate.get("failed_cleanup_observations", []), list)
        ):
            # The driver's generic error handler rewrites malformed aggregates.
            result = {
                "schema": lib.RESULT_SCHEMA,
                "suite": suite,
                "outcome": "incomplete",
                "consumer_cleanup": "unverified",
                "candidate": context.inputs["candidate"],
                "problem": "preserve the invalid cleanup history",
            }
            lib.write_document(results / "result.json", result)
            print(json.dumps(result))
            return lib.OUTCOME_EXITS["incomplete"]
    target = results / targets[phase]
    if target.exists():
        raise lib.RecipeError(
            "preserve the existing phase observation; do not recapture it", "incomplete"
        )
    binding = {
        "job": context.job,
        "suite": suite,
        "candidate_sha": context.inputs["candidate"]["git_sha"],
        "stable_profile_sha256": context.profile_digest("stable"),
        "candidate_profile_sha256": context.profile_digest("podway-candidate"),
    }
    baseline_path = results / "prepared.json"
    baseline = None
    if phase != "prepare":
        if not baseline_path.is_file() or baseline_path.is_symlink():
            raise lib.RecipeError("prepare the released baseline first", "incomplete")
        baseline = lib.read_json_safe(baseline_path)
        if (
            not isinstance(baseline, dict)
            or baseline.get("phase") != "prepare"
            or any(baseline.get(key) != value for key, value in binding.items())
        ):
            raise lib.RecipeError(
                "baseline belongs to another Job, candidate or profile", "incomplete"
            )
    candidate_path = results / "candidate.json"
    candidate_observed = candidate_path.exists() or candidate_path.is_symlink()
    if phase == "consumer-cleanup" and candidate_observed:
        observed_candidate = lib.read_json_safe(candidate_path)
        if (
            candidate_path.is_symlink()
            or not isinstance(observed_candidate, dict)
            or any(
                observed_candidate.get(key) != value for key, value in binding.items()
            )
            or observed_candidate.get("phase") != "candidate"
        ):
            raise lib.RecipeError(
                "existing installed candidate observation differs from its binding",
                "incomplete",
            )
    stage = "candidate" if phase == "candidate" else "prior"
    tools = observe_tools(context, stage)
    skills = skill_identity(stage)
    if skills.get("comparisons", {}).get("all_passed") is not True:
        raise lib.RecipeError(
            "installed skill identity comparison failed", "incomplete"
        )
    current_state = restoration_state(skills)
    inventory = context.snapshot(
        suite,
        "candidate"
        if stage == "candidate"
        else "before"
        if phase == "prepare"
        else "post_cleanup",
        profile="podway-candidate" if stage == "candidate" else "stable",
    )
    document = {
        **binding,
        "phase": phase,
        "tools": tools,
        "skills": skills,
        "inventory": inventory,
        "consolidated_role_procedure_groups": {
            group: dict(checks)
            for group, checks in CONSOLIDATED_ROLE_PROCEDURE_GROUPS.items()
        },
        "functional_cases": "unverified; supply original observations through native manual completion",
    }
    if phase == "consumer-cleanup":
        before = baseline

        def codex_cache(scope: str, path: str) -> bool:
            prefix = ".codex/plugins/cache/"
            if scope != "codex-plugin-cache" or not path.startswith(prefix):
                return False
            marketplace = path.removeprefix(prefix).split("/", 1)[0]
            return bool(marketplace) and marketplace != context.marketplace

        all_changes = lib.postcondition_violations(
            before["inventory"], inventory, lambda _scope, _path: False
        )
        problems = lib.postcondition_violations(
            before["inventory"], inventory, codex_cache
        )
        document["codex_owned_cache_observations"] = [
            change for change in all_changes if change not in set(problems)
        ]
        if restoration_state(before.get("skills", {})) != current_state:
            problems.append(
                "effective configuration, native registration or Codex rules differ from the baseline"
            )
        # Identity envelopes include fresh request IDs and timestamps.
        for key in ("binary_sha256", "skill_tree_sha256", "paired_skill_tree_sha256"):
            if before["tools"].get(key) != tools.get(key):
                problems.append(f"restored {key} differs from the baseline")
        if problems:
            aggregate.setdefault("failed_cleanup_observations", []).append(
                {**document, "violations": problems}
            )
            lib.write_document(aggregate_path, aggregate)
            raise lib.RecipeError(
                "consumer restoration failed: " + "; ".join(problems), "incomplete"
            )
        document["consumer_cleanup"] = "verified"
        document["candidate_verification"] = (
            "observed" if candidate_observed else "unobserved"
        )
    lib.write_document(target, document)
    if phase == "consumer-cleanup":
        return lib.finish(
            suite,
            "pass",
            {
                "phase": phase,
                "scope": "consumer restoration only",
                "candidate_verification": document["candidate_verification"],
                "functional_cases": "not assessed; native manual completion owns their verdict",
            },
            consumer_cleanup="verified",
        )
    return 0
