"""Project inputs and recoverable evidence captures in one existing manual VM Job."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import recipe_lib as lib
import setup_fixture

SUITE = "project-setup"
CASES = (
    "released-baseline",
    "installed-discovery",
    "existing-project",
    "polyglot-project",
    "planning-only",
    "scoped-failure",
    "fresh-adoption",
    "docs-bootstrap",
    "approvals-and-refresh",
    "standalone-and-bundle",
    "recording-and-attribution",
    "consumer-cleanup",
)
MEMBERS = ("observation.json", "before.json", "after.json")
OBSERVABLE_SCOPE = "sealed plugin/complete skills, effective Codex configuration and Context snapshot roots"
MANUAL_SCOPE = "mise/Sanho executables and stores, other global effects, native handle settlement and manual skill outcomes"


def contained(path: Path, root: Path) -> None:
    if not path.is_relative_to(root) or path != path.resolve():
        raise lib.RecipeError("unsafe project setup evidence path", "incomplete")


def read_document(path: Path, root: Path) -> dict:
    contained(path, root)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise lib.RecipeError(
            f"invalid JSON record: {path.name}", "incomplete"
        ) from error
    if not isinstance(value, dict) or not value:
        raise lib.RecipeError(f"empty or invalid object: {path.name}", "incomplete")
    return value


def inventory(entries: Any) -> list:
    if not isinstance(entries, list) or not entries:
        raise lib.RecipeError("nonempty inventory required", "incomplete")
    for entry in entries:
        if not isinstance(entry, dict) or not all(
            isinstance(entry.get(key), str) and entry[key]
            for key in ("installation_scope", "relative_path", "sha256")
        ):
            raise lib.RecipeError("invalid inventory entry", "incomplete")
    lib.postcondition_violations(entries, entries, lambda _scope, _path: False)
    return entries


def aggregate_guard(results: Path) -> None:
    path = results / "inventories.json"
    if not path.exists():
        return
    value = read_document(path, results)
    if value.get("schema") != "aquarium.vm-suite-inventories/v1" or not isinstance(
        value.get("inventories"), dict
    ):
        raise lib.RecipeError("preserve invalid inventory history", "incomplete")
    for record in value["inventories"].values():
        if not isinstance(record, dict) or record.get("schema") != lib.INVENTORY_SCHEMA:
            raise lib.RecipeError("preserve invalid inventory capture", "incomplete")
        inventory(record.get("entries"))


def previous(results: Path, phase: str, candidate: str) -> dict:
    value = read_document(results / f"{phase}.json", results)
    if (
        value.get("candidate_sha") != candidate
        or value.get("outcome") != "pass"
        or not isinstance(value.get("selected_capture"), str)
        or not value["selected_capture"]
    ):
        raise lib.RecipeError(
            f"successful candidate-bound {phase} capture required", "incomplete"
        )
    selected = results / value["selected_capture"]
    original = read_document(selected, results)
    if original != {
        key: item
        for key, item in value.items()
        if key not in {"selected_capture", "attempts"}
    }:
        raise lib.RecipeError("selected capture differs from original", "incomplete")
    inventory(value.get("inventory"))
    if (
        not isinstance(value.get("skills"), dict)
        or not isinstance(value["skills"].get("comparisons"), dict)
        or value["skills"]["comparisons"].get("all_passed") is not True
        or not isinstance(value.get("state"), dict)
        or not value["state"]
    ):
        raise lib.RecipeError(f"original {phase} identity required", "incomplete")
    return value


def observe(context: Any, stage: str) -> tuple[dict, dict]:
    import guest_main
    from podway_upgrade import restoration_state

    skills = guest_main.skill_identity_document(context, stage)
    if skills.get("comparisons", {}).get("all_passed") is not True:
        raise lib.RecipeError(
            "installed skills differ from sealed profile", "incomplete"
        )
    return skills, restoration_state(skills)


def case_records(results: Path, case: str, candidate: str) -> list[str]:
    source = results / "cases" / case
    contained(source, results)
    present = []
    for name in MEMBERS:
        path = source / name
        contained(path, results)
        if not path.exists():
            continue
        value = read_document(path, results)
        if value.get("candidate_sha") != candidate or len(value) < 2:
            raise lib.RecipeError(
                "case record must identify this candidate and observations",
                "incomplete",
            )
        if name == "observation.json" and (
            not isinstance(value.get("observations"), list) or not value["observations"]
        ):
            raise lib.RecipeError(
                "case observations required; meaning remains manual", "incomplete"
            )
        present.append(name)
    return present


def publish_capture(results: Path, phase: str, capture: str, document: dict) -> None:
    target = results / "captures" / phase / f"{capture}.json"
    lib.write_document(target, document)
    current = results / f"{phase}.json"
    old = read_document(current, results) if current.exists() else {}
    attempts = old.get("attempts", [])
    if not isinstance(attempts, list):
        raise lib.RecipeError("preserve invalid phase history", "incomplete")
    pending = current.with_name(f"{phase}.{capture}.partial")
    lib.write_document(
        pending,
        {
            **document,
            "selected_capture": str(target.relative_to(results)),
            "attempts": [*attempts, str(target.relative_to(results))],
        },
    )
    pending.replace(current)


def finish(results: Path, context: Any, document: dict, code: int) -> int:
    target = results / "result.json"
    old = read_document(target, results) if target.exists() else {}
    history = old.pop("history", [])
    if not isinstance(history, list):
        raise lib.RecipeError("preserve invalid result history", "incomplete")
    if old:
        history.append(old)
    lib.write_document(
        target,
        {
            "schema": lib.RESULT_SCHEMA,
            "suite": SUITE,
            "candidate": context.inputs["candidate"],
            "consumer_cleanup": "unverified",
            "manual_scope": MANUAL_SCOPE,
            **document,
            "history": history,
        },
    )
    return code


def declaration(results: Path, candidate: str) -> tuple[list, set, dict, dict]:
    document = read_document(results / "retained-state.json", results)
    if document.get("candidate_sha") != candidate:
        raise lib.RecipeError("candidate-bound retained state required", "incomplete")
    wanted = inventory(document.get("inventory"))
    changes = document.get("approved_changes", [])
    if not isinstance(changes, list) or any(
        not isinstance(row, dict)
        or not all(
            isinstance(row.get(key), str) and row[key]
            for key in ("installation_scope", "relative_path", "approval_reference")
        )
        for row in changes
    ):
        raise lib.RecipeError(
            "concrete approved inventory changes required", "incomplete"
        )
    allowed = {(row["installation_scope"], row["relative_path"]) for row in changes}
    expected_state = document.get("state")
    if not isinstance(expected_state, dict) or not expected_state:
        raise lib.RecipeError("declared candidate configuration required", "incomplete")
    approval = document.get("configuration_change_approval")
    if approval is not None and (not isinstance(approval, str) or not approval.strip()):
        raise lib.RecipeError(
            "configuration approval must be an evidence reference", "incomplete"
        )
    return wanted, allowed, expected_state, document


def retained(
    context: Any, installed: dict, actual: list, state: dict, declared: tuple
) -> list[str]:
    wanted, allowed, expected_state, document = declared
    violations = lib.postcondition_violations(
        installed["inventory"], wanted, lambda scope, path: (scope, path) in allowed
    )
    violations += lib.postcondition_violations(
        wanted, actual, lambda _scope, _path: False
    )
    if expected_state != installed["state"] and not document.get(
        "configuration_change_approval"
    ):
        violations.append("retained configuration change has no approval reference")
    if state != expected_state:
        violations.append("current candidate configuration differs from declaration")
    worlds = context.root / "project-setup-worlds"
    contained(worlds, context.root)
    if worlds.exists():
        violations.append("run-owned project worlds remain")
    return violations


def publish_archive(target: Path, payload: Path, manifest: dict, root: Path) -> None:
    from release_orchestration import publish_archive_pair

    pending = target.with_name(target.name + ".partial")
    metadata = target.with_suffix(".manifest.json")
    pending_metadata = metadata.with_name(metadata.name + ".partial")
    for path in (
        target,
        metadata,
        pending,
        pending_metadata,
        target.with_name(target.name + ".previous"),
        metadata.with_name(metadata.name + ".previous"),
    ):
        contained(path, root)
    shutil.copyfile(payload, pending)
    lib.write_document(pending_metadata, manifest)
    publish_archive_pair(target, pending, pending_metadata)


def manual_consumer_cleanup(results: Path, candidate: str, cleanup: dict) -> dict:
    report = {"consumer_cleanup": "unverified", "manual_consumer_assessment": {}}
    provenance = report["manual_consumer_assessment"]
    provenance["source"] = "cases/consumer-cleanup/observation.json"
    try:
        record = read_document(results / provenance["source"], results)
    except lib.RecipeError as error:
        provenance["problem"] = str(error)
        return report
    assessment = record.get("manual_consumer_assessment")
    provenance["assessment"] = assessment
    if cleanup.get("observable_cleanup") != "verified":
        provenance["problem"] = "helper-observable cleanup is not verified"
    elif not isinstance(assessment, dict):
        provenance["problem"] = "original full manual consumer assessment missing"
    elif (
        record.get("candidate_sha") != candidate
        or assessment.get("candidate_sha") != candidate
        or assessment.get("cleanup_capture") != cleanup.get("selected_capture")
    ):
        provenance["problem"] = (
            "manual assessment is not bound to current candidate/cleanup capture"
        )
    elif (
        assessment.get("coverage") != "full"
        or not all(
            isinstance(assessment.get(key), str) and assessment[key].strip()
            for key in ("observer", "assessment_reference")
        )
        or not isinstance(assessment.get("evidence_references"), list)
        or not assessment["evidence_references"]
        or not all(
            isinstance(item, str) and item.strip()
            for item in assessment["evidence_references"]
        )
    ):
        provenance["problem"] = (
            "full manual coverage and original assessment/evidence provenance required"
        )
    elif not isinstance(assessment.get("consumer_cleanup"), str) or assessment[
        "consumer_cleanup"
    ] not in {"verified", "failed", "unverified"}:
        provenance["problem"] = "manual consumer cleanup outcome is invalid"
    else:
        report["consumer_cleanup"] = assessment["consumer_cleanup"]
        provenance["assurance"] = (
            "Caller assessment recorded; semantic truth remains with the actual manual operator and evaluator."
        )
    return report


def stage(context: Any, results: Path, candidate: str, capture: str) -> dict:
    directory = results / "staging" / capture
    contained(directory, results)
    if directory.exists():
        raise lib.RecipeError("preserve original staging attempt", "incomplete")
    contained(results / "evidence", results)
    directory.mkdir(parents=True)
    manifests = {}
    problems = []
    for case in CASES:
        source = results / "cases" / case
        try:
            present = case_records(results, case, candidate)
            pending = directory / f"{case}.tar.partial"
            manifest = lib.stage_evidence_archive(
                pending, source, present, list(MEMBERS)
            )
            lib.write_document(directory / f"{case}.manifest.json", manifest)
            pending.rename(directory / f"{case}.tar")
            manifests[case] = manifest
            if manifest["missing_required"]:
                problems.append(f"{case}: missing original records")
        except lib.RecipeError as error:
            problems.append(f"{case}: {error}")
            manifests[case] = lib.stage_evidence_archive(
                directory / f"{case}.tar", directory, [], list(MEMBERS)
            )
    try:
        cleanup = previous(results, "consumer-cleanup", candidate)
        if cleanup.get("observable_cleanup") != "verified":
            problems.append("observable consumer cleanup is not verified")
    except lib.RecipeError as error:
        cleanup = {}
        problems.append(str(error))
    (results / "evidence").mkdir(exist_ok=True)
    for case in CASES:
        publish_archive(
            results / "evidence" / f"{case}.tar",
            directory / f"{case}.tar",
            manifests[case],
            results,
        )
    return {
        "cases": manifests,
        "problems": problems,
        "outcome": "incomplete" if problems else "pass",
        "observable_cleanup": cleanup.get("observable_cleanup"),
        **manual_consumer_cleanup(results, candidate, cleanup),
    }


def run(context: Any, phase: str, capture: str = "initial") -> int:
    lib.verify_guest_identity()
    lib.verify_sealed_inputs(context.root)
    lib.guard(context.root)
    results = lib.results_directory(SUITE)
    candidate = context.inputs["candidate"]["git_sha"]
    # Unsafe originals and malformed histories are refused without writing there.
    try:
        contained(results, context.root)
        for relative in ("cases", "evidence", "captures", "staging"):
            contained(results / relative, results)
        aggregate_guard(results)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", capture):
            raise lib.RecipeError("select a regular capture identifier", "incomplete")
        target = results / "captures" / phase / f"{capture}.json"
        contained(target, results)
        if target.exists():
            raise lib.RecipeError(
                "preserve original capture; choose a new capture ID", "incomplete"
            )
        for name in (phase, "result"):
            path = results / f"{name}.json"
            if path.exists():
                prior = read_document(path, results)
                if not isinstance(
                    prior.get("history" if name == "result" else "attempts", []), list
                ):
                    raise lib.RecipeError(
                        "preserve invalid capture/result history", "incomplete"
                    )
        for case in CASES:
            contained(results / "cases" / case, results)
    except lib.RecipeError as error:
        print(
            json.dumps(
                {"outcome": "incomplete", "problem": str(error), "writes": "none"}
            )
        )
        return 2
    document = {
        "candidate_sha": candidate,
        "capture": capture,
        "functional_cases": "unverified",
        "observable_scope": OBSERVABLE_SCOPE,
    }
    try:
        if phase == "ready":
            document.update(
                outcome="pass",
                state="awaiting released baseline and authorized installation",
            )
        elif phase == "stage-evidence":
            document.update(stage(context, results, candidate, capture))
        elif phase in {"prepare", "candidate", "consumer-final", "consumer-cleanup"}:
            if phase != "prepare":
                previous(results, "prepare", candidate)
                if set(case_records(results, "released-baseline", candidate)) != set(
                    MEMBERS
                ):
                    raise lib.RecipeError(
                        "valid original released baseline records required",
                        "incomplete",
                    )
            installed = (
                previous(results, "candidate", candidate)
                if phase.startswith("consumer-")
                else None
            )
            if phase == "consumer-cleanup":
                previous(results, "consumer-final", candidate)
            declared = (
                declaration(results, candidate) if installed is not None else None
            )
            skills, state = observe(
                context, "prior" if phase == "prepare" else "candidate"
            )
            if phase == "prepare":
                setup_fixture.projects(context.checkout)
                read_document(
                    context.checkout
                    / "tests/vm/fixtures/project-setup/development-bundle.json",
                    context.checkout,
                )
            entries = inventory(
                context.snapshot(
                    SUITE,
                    phase,
                    profile="stable" if phase == "prepare" else "candidate",
                    capture=f"{phase}-{capture}",
                )
            )
            document.update(
                skills=skills, state=state, inventory=entries, outcome="pass"
            )
            if phase == "prepare":
                worlds = context.root / "project-setup-worlds" / capture
                contained(worlds, context.root)
                if worlds.exists():
                    raise lib.RecipeError(
                        "preserve original worlds; choose a new capture ID",
                        "incomplete",
                    )
                worlds.mkdir(parents=True)
                document["worlds"] = str(worlds)
                document["fixtures"] = setup_fixture.seed_variants(
                    context.checkout, worlds
                )
            if installed is not None:
                document["violations"] = retained(
                    context, installed, entries, state, declared
                )
                if document["violations"]:
                    document["outcome"] = "incomplete"
                document["observable_cleanup"] = (
                    "failed" if document["violations"] else "verified"
                )
        else:
            raise lib.RecipeError("unknown project setup phase", "incomplete")
    except (lib.RecipeError, OSError, ValueError) as error:
        document.update(outcome="incomplete", problem=str(error))
    publish_capture(results, phase, capture, document)
    code = finish(results, context, document, 0 if document["outcome"] == "pass" else 2)
    if phase == "stage-evidence":
        members = ["stage-evidence.json", "result.json"]
        for directory in (results / "captures", results / "staging"):
            for path in directory.rglob("*"):
                contained(path, results)
                if path.is_file():
                    members.append(path.relative_to(results).as_posix())
        pending = results / f"history.{capture}.tar.partial"
        contained(pending, results)
        history = lib.stage_evidence_archive(pending, results, members, members)
        history["archive"] = "history.tar"
        publish_archive(results / "history.tar", pending, history, results)
        pending.unlink()
    return code
