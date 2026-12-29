"""Capture installed Sorage identities and restoration inside one manual Job."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import uuid
from pathlib import Path
from typing import Any

import recipe_lib as lib
from tree_digest import TreeDigestError, inventory_entries

TARGET_VERSION = "v0.2.0"

# Published GitHub Release darwin-arm64 ad-hoc signed binary digest (irootkernel/sorage v0.2.0).
RELEASE_SHA256 = "613ec442042baae5345d7363f4306e643be551b2d021f1cfd8f93446e4b7059a"

# Published v0.2.0 aquarium-skill-tree-sha256/v1 digests for all five Sorage skills.
RELEASE_SKILL_TREE_SHA256S: dict[str, str] = {
    "use-sorage": "17cc34ae24b4ec3e4a6c1e3e354102c1e12c929c629fc317a354edcf70f50e4c",
    "start-exchange": (
        "2ff5c7c4b88249f7adf83c6fa657b766754271a62933f3711468800aae11020a"
    ),
    "join-exchange": (
        "b6dfc2fd91c90967e5477ea473fca48b7d5ebdce7891dc7e120d9fbdf9a00ffe"
    ),
    "supervise-channel": (
        "9c0480f824f3a5219d51456969f0e3b5955a4d9b972326b03e78adb65268501b"
    ),
    "report-channel": (
        "ae38b858ed4ee4aaa9df53566899b20f189f95f7bf5a4d27550cc6a45fb05939"
    ),
}
RELEASE_SKILL_TREE_SHA256 = RELEASE_SKILL_TREE_SHA256S["use-sorage"]

# Published prior-release GitHub Release binary digests verified in baseline/rollback drills.
PRIOR_RELEASE_SHA256S: dict[str, str] = {
    "v0.1.4": "838555333dac99483ed58fab5e6a79276d0ce712c69c2cd22ab64b9290c64eb6",
    "v0.1.5": "d50fbfe17271982a90c66e36a816e7e8da2ac751d26422bee4a7b07c39f74677",
    "v0.1.6": "31e2a3ec197b03ce4c3f99779cd271c7482d78e1e0da3169d3ffc074b595b228",
}

PRIOR_RELEASE_SKILL_TREE_SHA256S: dict[str, dict[str, str | None]] = {
    "v0.1.4": {
        "use-sorage": (
            "15594b776f18229209eb3998df3eb209bcedb6776acd595037784596d962d628"
        ),
        "start-exchange": None,
        "join-exchange": None,
        "supervise-channel": None,
        "report-channel": None,
    },
    "v0.1.5": {
        "use-sorage": (
            "3767a6954d4dc56f6ff6d3339b618a39f2d7e4e14fb9649029b4250d947219b3"
        ),
        "start-exchange": (
            "d38ddbcdbac9e42358e1f9d5f0aa3100bfb224f263fc1023ab555b9a7c2f6040"
        ),
        "join-exchange": (
            "f8f069337395fc054def4162dffdec0ebcc4c46d17f2b06afe1006d0ab2fa47c"
        ),
        "supervise-channel": None,
        "report-channel": None,
    },
    "v0.1.6": {
        "use-sorage": (
            "8677abbf5edca8b68d70cca92e414572c7d91ba99f0285fa20f26e1c8a87e204"
        ),
        "start-exchange": (
            "d38ddbcdbac9e42358e1f9d5f0aa3100bfb224f263fc1023ab555b9a7c2f6040"
        ),
        "join-exchange": (
            "f8f069337395fc054def4162dffdec0ebcc4c46d17f2b06afe1006d0ab2fa47c"
        ),
        "supervise-channel": None,
        "report-channel": None,
    },
}


def storage_inventory() -> dict[str, Any]:
    """Read the exact approved roots after writers have been stopped."""
    entries = []
    roots = []
    for variable, scope in (
        ("SORAGE_HOME", "sorage-home"),
        ("AQUARIUM_VM_SORAGE_VAULT", "sorage-vault"),
    ):
        raw = os.environ.get(variable, "")
        path = Path(raw)
        if not raw or not path.is_absolute() or path.is_symlink() or not path.is_dir():
            raise lib.RecipeError(
                f"{variable} must name the approved absolute regular directory",
                "incomplete",
            )
        roots.append(str(path.resolve()))
        try:
            entries.extend(inventory_entries(path, scope, scope))
        except TreeDigestError as error:
            raise lib.RecipeError(
                "unsafe Sorage storage inventory", "incomplete"
            ) from error
    return {
        "roots_sha256": hashlib.sha256(json.dumps(roots).encode()).hexdigest(),
        "entries": entries,
    }


def _read_native_version(executable: str) -> str:
    result = lib.run([executable, "version", "--json"], timeout=30)
    try:
        version = json.loads(result.stdout)
    except (ValueError, TypeError) as error:
        raise lib.RecipeError(
            "installed Sorage identity is invalid", "incomplete"
        ) from error
    if (
        result.returncode
        or not isinstance(version, dict)
        or version.get("name") != "sorage"
        or not isinstance(version.get("version"), str)
        or not version["version"]
    ):
        raise lib.RecipeError("installed Sorage identity is invalid", "incomplete")
    return version["version"]


def classify_published_release(
    version: str,
    binary_sha256: str,
    skill_tree_sha256s: dict[str, str | None],
) -> dict[str, Any]:
    """Verify an observed installation against published v0.1.4/v0.1.5/v0.1.6/v0.2.0 pins."""
    published_binaries = {**PRIOR_RELEASE_SHA256S, TARGET_VERSION: RELEASE_SHA256}
    published_skills = {
        **PRIOR_RELEASE_SKILL_TREE_SHA256S,
        TARGET_VERSION: RELEASE_SKILL_TREE_SHA256S,
    }
    expected_binary = published_binaries.get(version)
    expected_skills = published_skills.get(version)
    binary_matches = expected_binary is not None and binary_sha256 == expected_binary
    skills_match = expected_skills is not None and skill_tree_sha256s == expected_skills
    if version == TARGET_VERSION:
        release_role = "target"
    elif version in PRIOR_RELEASE_SHA256S:
        release_role = "prior"
    else:
        release_role = "other"
    return {
        "release_role": release_role,
        "published_release_known": expected_binary is not None,
        "binary_matches_published": binary_matches,
        "skills_match_published": skills_match,
        "matched_release": version if (binary_matches and skills_match) else None,
        "prior_release_match": (
            version if (release_role == "prior" and binary_matches) else None
        ),
    }


def observe_prior_release(
    binary_path: Path, expected_version: str | None = None
) -> dict[str, Any]:
    """Verify a published prior-release binary (v0.1.4, v0.1.5, or v0.1.6) before executing it."""
    if (
        not binary_path.is_absolute()
        or binary_path.is_symlink()
        or not binary_path.is_file()
    ):
        raise lib.RecipeError(
            "a regular absolute prior Sorage executable is required", "incomplete"
        )
    if expected_version is not None and expected_version not in PRIOR_RELEASE_SHA256S:
        raise lib.RecipeError(
            f"unsupported prior Sorage release version: {expected_version}",
            "incomplete",
        )
    digest = lib.sha256_file(binary_path)
    matched_version = next(
        (
            release
            for release, expected_digest in PRIOR_RELEASE_SHA256S.items()
            if digest == expected_digest
        ),
        None,
    )
    if matched_version is None or (
        expected_version is not None and matched_version != expected_version
    ):
        raise lib.RecipeError(
            "prior Sorage binary identity differs from published prior releases; "
            "it was not executed",
            "incomplete",
        )
    observed_version = _read_native_version(str(binary_path))
    if observed_version != matched_version:
        raise lib.RecipeError(
            f"prior Sorage version {observed_version} does not match pinned "
            f"{matched_version} digest",
            "incomplete",
        )
    return {
        "version": observed_version,
        "binary_sha256": digest,
        "published_prior_release": True,
    }


def observe_installation(context: Any, candidate: bool = False) -> dict[str, Any]:
    """Observe the installed Sorage binary and all five canonical Sorage skills.

    Shared by ``squad_channel.py`` (imported at ``squad_channel.py:8``): when
    ``candidate=True``, both ``sorage-adoption`` and ``squad-channel`` require
    the published ``v0.2.0`` binary digest and all five ``v0.2.0`` skill trees
    (``use-sorage``, ``start-exchange``, ``join-exchange``,
    ``supervise-channel``, ``report-channel``) installed in the VM.
    """
    selected = shutil.which("sorage")
    if not selected or Path(selected).is_symlink():
        raise lib.RecipeError(
            "a regular installed Sorage executable is required", "incomplete"
        )
    digest = lib.sha256_file(Path(selected))
    if candidate and digest != RELEASE_SHA256:
        raise lib.RecipeError(
            "candidate Sorage binary identity differs; it was not executed",
            "incomplete",
        )
    observed_version = _read_native_version(selected)
    skill_digests: dict[str, str | None] = {}
    skills_root = context.home / ".agents/skills"
    for name, expected_digest in RELEASE_SKILL_TREE_SHA256S.items():
        skill = skills_root / name
        if skill.is_symlink() or (skill.exists() and not skill.is_dir()):
            raise lib.RecipeError(
                f"installed Sorage skill is unsafe: {name}", "incomplete"
            )
        if candidate:
            if not skill.is_dir():
                raise lib.RecipeError(
                    f"installed Sorage skill is missing: {name}", "incomplete"
                )
            skill_digest = lib.skill_tree_digest(context.checkout, skill)
            if skill_digest != expected_digest:
                raise lib.RecipeError(
                    f"installed Sorage skill {name} differs from the complete "
                    "release tree",
                    "incomplete",
                )
            skill_digests[name] = skill_digest
        elif skill.is_dir():
            skill_digests[name] = lib.skill_tree_digest(context.checkout, skill)
        else:
            skill_digests[name] = None
    return {
        "version": observed_version,
        "binary_sha256": digest,
        "skill_tree_sha256": skill_digests["use-sorage"],
        "skill_tree_sha256s": skill_digests,
        "published_release": classify_published_release(
            observed_version, digest, skill_digests
        ),
    }


def observe(context: Any, candidate: bool = False) -> dict[str, Any]:
    return {
        **observe_installation(context, candidate=candidate),
        "storage_inventory": storage_inventory(),
    }


def _candidate_capture_valid(installed: Any, candidate: str) -> bool:
    installed_tools = installed.get("tools") if isinstance(installed, dict) else None
    inventory = installed.get("inventory") if isinstance(installed, dict) else None
    return (
        isinstance(installed_tools, dict)
        and installed.get("candidate_sha") == candidate
        and installed.get("capture") == "candidate"
        and installed_tools.get("version") == TARGET_VERSION
        and installed_tools.get("binary_sha256") == RELEASE_SHA256
        and installed_tools.get("skill_tree_sha256") == RELEASE_SKILL_TREE_SHA256
        and installed_tools.get("skill_tree_sha256s") == RELEASE_SKILL_TREE_SHA256S
        and isinstance(inventory, list)
        and bool(inventory)
        and all(isinstance(row, dict) for row in inventory)
    )


def run(context: Any, phase: str) -> int:
    lib.verify_guest_identity()
    lib.verify_sealed_inputs(context.root)
    lib.guard(context.root)
    if phase == "ready":
        results = lib.results_directory("sorage-adoption")
        target = results / "ready.json"
        if target.exists():
            raise lib.RecipeError(
                "preserve the original readiness observation", "incomplete"
            )
        lib.write_document(
            target,
            {
                "candidate_sha": context.inputs["candidate"]["git_sha"],
                "state": "awaiting authorized manual preparation",
            },
        )
        return 0
    if phase not in {"prepare", "candidate", "rollback-drill", "consumer-cleanup"}:
        raise lib.RecipeError("unknown Sorage observation phase")
    results = lib.results_directory("sorage-adoption")
    baseline = lib.read_json_safe(results / "prepare.json")
    candidate = context.inputs["candidate"]["git_sha"]
    if phase != "prepare" and (
        not isinstance(baseline, dict) or baseline.get("candidate_sha") != candidate
    ):
        raise lib.RecipeError(
            "the original candidate-bound baseline is required", "incomplete"
        )
    if phase == "rollback-drill":
        raw_binary = os.environ.get("AQUARIUM_VM_SORAGE_PRIOR_BINARY", "")
        expected_version = (
            os.environ.get("AQUARIUM_VM_SORAGE_PRIOR_VERSION", "").strip() or None
        )
        if not raw_binary:
            raise lib.RecipeError(
                "AQUARIUM_VM_SORAGE_PRIOR_BINARY is required for rollback-drill",
                "incomplete",
            )
        prior = observe_prior_release(Path(raw_binary), expected_version)
        capture = f"rollback-drill-{prior['version']}"
        target = results / f"{capture}.json"
        if target.exists():
            raise lib.RecipeError(
                "preserve the original rollback-drill observation", "incomplete"
            )
        lib.write_document(
            target,
            {
                "candidate_sha": candidate,
                "capture": capture,
                "prior_release": prior,
                "published_prior_release_pins": dict(PRIOR_RELEASE_SHA256S),
                "storage_inventory": storage_inventory(),
                "functional_cases": (
                    "unverified; native manual completion owns their verdict"
                ),
            },
        )
        return 0
    target = results / f"{phase}.json"
    if target.exists():
        raise lib.RecipeError("preserve the original phase observation", "incomplete")
    if phase == "consumer-cleanup":
        installed = lib.read_json_safe(results / "candidate.json")
        if not _candidate_capture_valid(installed, candidate):
            raise lib.RecipeError(
                "a valid candidate-bound installed observation is required "
                "before restoration",
                "incomplete",
            )
    tools = observe(context, candidate=phase == "candidate")
    if phase == "candidate" and (
        tools["version"] != TARGET_VERSION
        or tools["binary_sha256"] != RELEASE_SHA256
        or tools["skill_tree_sha256s"] != RELEASE_SKILL_TREE_SHA256S
    ):
        raise lib.RecipeError(
            f"installed Sorage differs from the official {TARGET_VERSION} binary "
            "or skills",
            "incomplete",
        )
    aggregate_path = results / "inventories.json"
    aggregate = lib.read_json_safe(aggregate_path)
    if aggregate_path.exists() and (
        not isinstance(aggregate, dict)
        or aggregate.get("schema") != "aquarium.vm-suite-inventories/v1"
        or not isinstance(aggregate.get("inventories"), dict)
    ):
        raise lib.RecipeError("preserve the invalid inventory history", "incomplete")
    capture = (
        phase if phase != "consumer-cleanup" else f"consumer-cleanup-{uuid.uuid4().hex}"
    )
    inventory = context.snapshot(
        "sorage-adoption",
        phase,
        profile="candidate" if phase == "candidate" else "stable",
        capture=capture,
    )
    document = {
        "candidate_sha": candidate,
        "capture": capture,
        "tools": tools,
        "published_prior_release_pins": dict(PRIOR_RELEASE_SHA256S),
        "inventory": inventory,
        "functional_cases": "unverified; native manual completion owns their verdict",
    }
    if phase == "consumer-cleanup":
        problems = lib.postcondition_violations(
            baseline["inventory"], inventory, lambda _scope, _path: False
        )
        if baseline["tools"] != tools:
            problems.append("Sorage binary or skill differs from baseline")
        if problems:
            lib.write_document(
                results / f"{capture}.json", {**document, "violations": problems}
            )
            raise lib.RecipeError(
                "consumer restoration failed: " + "; ".join(problems), "incomplete"
            )
        document["consumer_cleanup"] = "verified"
    lib.write_document(target, document)
    if phase == "consumer-cleanup":
        return lib.finish(
            "sorage-adoption",
            "pass",
            {"scope": "consumer restoration only", "functional_cases": "unverified"},
            consumer_cleanup="verified",
        )
    return 0
