"""Shared manual case preparation, capture, staging and restoration helpers."""

from __future__ import annotations

import hashlib
import json
import re
import tarfile
from pathlib import PurePosixPath
from subprocess import SubprocessError

import recipe_lib as lib
import selected_host
from podway_upgrade import observe_tools
from release_orchestration import publish_archive_pair, recover_archive_pair

MAX_ORIGINAL_FILES = 256
MAX_ORIGINAL_BYTES = 64 * 1024 * 1024
STAGED_RECEIPTS = (
    "prepared.json",
    "fixture.json",
    "released-baseline.json",
    "candidate.json",
)
DEFAULT_FIXTURE_FILES = frozenset(
    {"docs/roadmap/README.md", "checks.json", "list.html", "details.html"}
)


def load_cases(
    checkout,
    revision,
    *,
    suite,
    case_ids,
    required_fixture_files=DEFAULT_FIXTURE_FILES,
):
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise lib.RecipeError("The fixture requires the sealed candidate Git identity")
    manifest_path = f"tests/vm/fixtures/{suite}/cases.json"
    original_blob = lib.run(
        ["git", "show", f"{revision}:{manifest_path}"], cwd=checkout
    )
    file = checkout / manifest_path
    if (
        original_blob.returncode
        or file.resolve() != file
        or file.read_bytes() != original_blob.stdout.encode()
    ):
        raise lib.RecipeError("The fixture manifest differs from the sealed candidate")
    manifest = json.loads(original_blob.stdout)
    cases = manifest.get("cases", {})
    fixture = manifest.get("fixture", {})
    if (
        manifest.get("schema") != f"aquarium.{suite}-cases/v1"
        or tuple(cases) != tuple(case_ids)
        or any(
            not isinstance(checks, list)
            or not checks
            or any(not isinstance(check, str) or not check for check in checks)
            or len(set(checks)) != len(checks)
            for checks in cases.values()
        )
        or not isinstance(fixture, dict)
        or (
            required_fixture_files is not None
            and set(fixture) != set(required_fixture_files)
        )
        or not fixture
        or any(not isinstance(body, str) or not body for body in fixture.values())
    ):
        raise lib.RecipeError(f"Invalid {suite} case matrix")
    return manifest, hashlib.sha256(file.read_bytes()).hexdigest()


def physical(path):
    if path.resolve() != path:
        raise lib.RecipeError(f"Unsafe manual fixture or evidence path: {path}")
    return path


def seed(directory, files):
    physical(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for relative, contents in files.items():
        file = physical(directory / relative)
        file.parent.mkdir(parents=True, exist_ok=True)
        if file.exists():
            if not file.is_file() or file.read_bytes() != contents.encode():
                raise lib.RecipeError("Preserve the existing manual fixture")
        else:
            with file.open("x", encoding="utf-8") as stream:
                stream.write(contents)


def seed_squad_fixture(directory, files):
    """Resume an unborn or already seeded Git fixture in the held Job."""
    seed(directory, files)
    git_dir = physical(directory / ".git")

    def git(*arguments, allow_failure=False):
        result = lib.run(["git", *arguments], cwd=directory)
        if result.returncode and not allow_failure:
            raise lib.RecipeError("Could not establish the sealed Squad Git fixture")
        return result

    if not git_dir.exists():
        git("init", "--initial-branch=main")
    if (
        not git_dir.is_dir()
        or git("rev-parse", "--absolute-git-dir").stdout.strip() != str(git_dir)
        or git("symbolic-ref", "HEAD").stdout.strip() != "refs/heads/main"
    ):
        raise lib.RecipeError("Squad fixture has a foreign Git root")

    subject = "Create sealed Squad scenario fixture"
    tracked = set(git("ls-files", "-z").stdout.rstrip("\0").split("\0")) - {""}
    untracked = set(
        git("ls-files", "--others", "-z").stdout.rstrip("\0").split("\0")
    ) - {""}
    if tracked | untracked != files.keys() or git("diff", "--name-only").stdout:
        raise lib.RecipeError("Squad fixture differs from its sealed seed")

    head = git("rev-parse", "--verify", "HEAD", allow_failure=True)
    if head.returncode == 0:
        if (
            untracked
            or git("diff", "--cached", "--name-only").stdout
            or len(git("rev-list", "--parents", "-n", "1", "HEAD").stdout.split()) != 1
            or git("show", "-s", "--format=%s", "HEAD").stdout.strip() != subject
        ):
            raise lib.RecipeError("Preserve the original Squad fixture history")
        return

    git("add", "--", *files)
    git(
        "-c",
        "user.name=Aquarium VM",
        "-c",
        "user.email=aquarium-vm@example.invalid",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-m",
        subject,
    )


def publish(path, document):
    physical(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if lib.read_json_safe(path) != document:
            raise lib.RecipeError(f"Preserve the original receipt: {path.name}")
        return
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")


def original(path, binding):
    value = lib.read_json_safe(physical(path))
    if not isinstance(value, dict) or any(
        value.get(key) != expected for key, expected in binding.items()
    ):
        raise lib.RecipeError(f"Missing or foreign original receipt: {path.name}")
    return value


def verify_case(root, receipt, checks, *, suite):
    rows = receipt.get("observations")
    if (
        not isinstance(rows, dict)
        or set(rows) != set(checks)
        or receipt.get("outcome") not in {"pass", "fail", "incomplete"}
    ):
        raise lib.RecipeError("Manual case lacks its observation inventory")
    if suite in selected_host.SUITES and not selected_host.valid_turn(
        suite, receipt, receipt["requested_host"]
    ):
        raise lib.RecipeError(
            "Missing or mismatched native execution evidence", "incomplete"
        )
    originals = {}
    for row in rows.values():
        refs = row.get("evidence") if isinstance(row, dict) else None
        if (
            not isinstance(refs, list)
            or (
                not refs
                and (
                    suite
                    not in {
                        "squad-channel",
                        "four-host-qualification",
                        *selected_host.SUITES,
                    }
                    or row.get("status") != "unobserved"
                )
            )
            or row.get("status") not in {"pass", "fail", "unobserved"}
            or (receipt["outcome"] == "pass" and row["status"] != "pass")
        ):
            raise lib.RecipeError("Manual case lacks original per-check evidence")
        for ref in refs:
            if not isinstance(ref, dict) or not isinstance(ref.get("path"), str):
                raise lib.RecipeError("Invalid manual evidence reference")
            relative = PurePosixPath(ref["path"])
            if (
                relative.is_absolute()
                or relative.parts[:3] != ("results", suite, "originals")
                or ".." in relative.parts
                or relative.as_posix() != ref["path"]
            ):
                raise lib.RecipeError("Manual evidence must belong to this Job")
            path = physical(root / relative)
            size = ref.get("bytes")
            if type(size) is not int or not 0 <= size <= MAX_ORIGINAL_BYTES:
                raise lib.RecipeError(
                    "Original evidence exceeds the suite export bounds"
                )
            if (
                not path.is_file()
                or path.stat().st_size != size
                or lib.sha256_file(path) != ref.get("sha256")
            ):
                raise lib.RecipeError("Original manual evidence differs from its pin")
            originals[ref["path"]] = (size, ref["sha256"])
    return originals


def case_originals(root, results, name, binding, checks, *, suite):
    path = physical(results / "originals" / f"{name}.json")
    if path.is_file() and path.stat().st_size > MAX_ORIGINAL_BYTES:
        raise lib.RecipeError("Original receipt exceeds the suite export bounds")
    receipt = original(path, binding)
    files = verify_case(root, receipt, checks, suite=suite)
    files[path.relative_to(root).as_posix()] = (
        path.stat().st_size,
        lib.sha256_file(path),
    )
    return receipt, files


def stage_originals(root, results, files):
    if (
        len(files) > MAX_ORIGINAL_FILES
        or sum(size for size, _ in files.values()) > MAX_ORIGINAL_BYTES
    ):
        raise lib.RecipeError("Original evidence exceeds the suite export bounds")
    archive = physical(results / "originals.tar")
    manifest = physical(archive.with_suffix(".manifest.json"))
    pending = physical(archive.with_suffix(".tar.partial"))
    pending_manifest = physical(manifest.with_suffix(".json.partial"))
    recover_archive_pair(archive)
    document = lib.stage_evidence_archive(pending, root, list(files), list(files))
    archived = {
        row["path"]: (row["size"], row["sha256"]) for row in document["members"]
    }
    if archived != files:
        raise lib.RecipeError("Manual originals changed during export")
    with tarfile.open(pending, "r:") as payload:
        for member in payload:
            with payload.extractfile(member) as stream:
                if (
                    hashlib.file_digest(stream, "sha256").hexdigest()
                    != files[member.name][1]
                ):
                    raise lib.RecipeError("Manual originals changed during export")
    if manifest.exists():
        if lib.read_json_safe(manifest) != document:
            raise lib.RecipeError("Preserve the staged original evidence archive")
        pending.unlink()
    else:
        lib.write_document(pending_manifest, document)
        publish_archive_pair(archive, pending, pending_manifest)
    return {
        "archive_sha256": document["sha256"],
        "manifest_sha256": lib.sha256_file(manifest),
    }


def check_staged_pin(path, pin):
    path = physical(path)
    if not path.is_file() or lib.sha256_file(path) != pin:
        raise lib.RecipeError(
            f"Staged manual suite output differs from its pin: {path.name}"
        )


def staged_outcomes(results, staged, binding, *, suite, case_ids):
    cases = staged.get("cases")
    receipts = staged.get("receipts")
    archives = staged.get("originals")
    if (
        not isinstance(cases, dict)
        or cases.keys() != set(case_ids)
        or not isinstance(receipts, dict)
        or receipts.keys() != set(STAGED_RECEIPTS)
        or not isinstance(archives, dict)
        or archives.keys() != {"archive_sha256", "manifest_sha256"}
    ):
        raise lib.RecipeError("Staged manual suite output inventory differs")
    for name, pin in {
        **receipts,
        "originals.tar": archives["archive_sha256"],
        "originals.manifest.json": archives["manifest_sha256"],
    }.items():
        check_staged_pin(results / name, pin)
    states = set()
    with tarfile.open(results / "originals.tar", "r:") as archive:
        members = {member.name: member for member in archive}
        for case, row in cases.items():
            if (
                not isinstance(row, dict)
                or row.keys() != {"outcome", "sha256"}
                or row["outcome"] not in ("pass", "fail", "incomplete", "unobserved")
            ):
                raise lib.RecipeError(f"Invalid staged case inventory: {case}")
            path = results / f"{case}.json"
            check_staged_pin(path, row["sha256"])
            expected = {**binding, "case": case, "outcome": row["outcome"]}
            receipt = original(path, expected)
            if row["outcome"] == "unobserved" and receipt != expected:
                raise lib.RecipeError(
                    f"Unobserved case carries unexpected evidence: {case}"
                )
            name = f"results/{suite}/originals/{case}.json"
            if row["outcome"] == "unobserved":
                if name in members:
                    raise lib.RecipeError(
                        f"Unobserved case has an archived receipt: {case}"
                    )
            else:
                member = members.get(name)
                if member is None or not member.isfile():
                    raise lib.RecipeError(f"Archived case receipt is missing: {case}")
                with archive.extractfile(member) as raw:
                    if json.load(raw) != receipt:
                        raise lib.RecipeError(
                            f"Captured receipt differs from its archived original: {case}"
                        )
            states.add(row["outcome"])
    return states


def run(
    context,
    phase,
    case=None,
    *,
    suite,
    case_ids,
    observe_environment=None,
    profile_name="podway-candidate",
    require_podway=True,
    baseline_check="released-retained-and-opt-out",
    required_fixture_files=DEFAULT_FIXTURE_FILES,
    env_identity_keys=("aquarium", "podway_release"),
):
    label = suite
    lib.guard(context.root)
    lib.verify_sealed_inputs(context.root)
    candidate = context.inputs["candidate"]
    allow_worktree = candidate.get("source_mode") == "worktree" and suite not in {
        "four-host-qualification",
        "haeryong-adoption",
    }
    if not allow_worktree and candidate.get("dirty_harness_snapshot") is not False:
        raise lib.RecipeError(f"{label} qualification requires the clean candidate")
    cases, manifest_digest = load_cases(
        context.checkout,
        candidate["git_sha"],
        suite=suite,
        case_ids=case_ids,
        required_fixture_files=required_fixture_files,
    )
    results = physical(context.root / "results" / suite)
    fixture = physical(context.root / "fixtures" / suite)
    binding = {
        "job": context.job,
        "candidate": candidate,
        "fixture": str(fixture),
        "fixture_sha256": manifest_digest,
        "profile_sha256": context.profile_digest(profile_name),
    }
    selectable = suite in selected_host.SUITES
    if selectable:
        binding["requested_host"] = selected_host.requested_host(context)
        if phase == "prepare":
            # The operator installs this package before the candidate checkpoint.
            lib.ensure_host_artifact(
                context.root, binding["requested_host"], context.inputs
            )
    scoped = (
        require_podway
        and context.inputs.get("podway_upgrade", {}).get("version") == "v0.2.20"
    )
    separate_fixtures = scoped or observe_environment is not None
    baseline_fixture = fixture / "released" if separate_fixtures else fixture
    candidate_fixture = fixture / "gen2" if separate_fixtures else fixture
    fixture_paths = {
        "released": str(baseline_fixture),
        "generation_2": str(candidate_fixture),
    }
    if separate_fixtures:
        binding["fixture_paths"] = fixture_paths
    prepared = results / "prepared.json"
    if phase == "prepare":
        if not observe_environment:
            seed(baseline_fixture, cases["fixture"])
        if prepared.exists():
            original(prepared, binding)
            original(results / "fixture.json", binding)
            return 0
        tools = observe_tools(context, "prior") if require_podway else None
        environment = (
            observe_environment(context, "released-baseline")
            if observe_environment
            else {}
        )
        if observe_environment:
            seed_squad_fixture(baseline_fixture, cases["fixture"])
        publish(
            results / "fixture.json", {**binding, "paths": sorted(cases["fixture"])}
        )
        prepared_doc = {
            **binding,
            "phase": phase,
            "inventory": context.inventory_entries(),
            **environment,
        }
        if tools is not None:
            prepared_doc["podway_tools"] = tools
        publish(prepared, prepared_doc)
        return 0

    baseline = original(prepared, binding)
    original(results / "fixture.json", binding)
    if phase == "released-baseline":
        if not selectable and context.established_plugin_version() != context.inputs[
            "prior"
        ]["version"].removeprefix("v"):
            raise lib.RecipeError(
                "Capture the sealed released baseline before replacement"
            )
        observations, _ = case_originals(
            context.root,
            results,
            phase,
            binding,
            [baseline_check],
            suite=suite,
        )
        if observations["outcome"] != "pass":
            raise lib.RecipeError(f"Released {label} baseline was not established")
        if observe_environment:
            current = {**observe_environment(context, phase)}
            if require_podway:
                prior_tools = observe_tools(context, "prior")
                current["podway_release"] = {
                    key: prior_tools[key]
                    for key in ("binary_sha256", "skill_tree_sha256")
                }
            original_identity = {**baseline}
            if require_podway:
                original_identity["podway_release"] = {
                    key: baseline["podway_tools"][key]
                    for key in current["podway_release"]
                }
            if any(current[key] != original_identity.get(key) for key in current):
                raise lib.RecipeError(
                    "Released Aquarium or host tool identity changed before baseline capture"
                )
            observations = {**observations, **current}
        publish(results / "released-baseline.json", observations)
        return 0

    original(results / "released-baseline.json", binding)
    if phase == "candidate":
        if (results / "candidate.json").exists():
            original(results / "candidate.json", binding)
            return 0
        if (
            not selectable
            and context.established_plugin_version()
            != context.dev_version.removeprefix("v")
        ):
            raise lib.RecipeError("The sealed candidate installation is not observed")
        environment = observe_environment(context, phase) if observe_environment else {}
        tools = observe_tools(context, "candidate") if require_podway else None
        if observe_environment:
            seed_squad_fixture(candidate_fixture, cases["fixture"])
        elif scoped:
            if (candidate_fixture / ".podway/runtime").exists():
                raise lib.RecipeError("Preserve the existing candidate runtime fixture")
            seed(candidate_fixture, cases["fixture"])
        candidate_doc = {
            **binding,
            "phase": phase,
            "inventory": context.inventory_entries(),
            **environment,
        }
        if tools is not None:
            candidate_doc["podway_tools"] = tools
        publish(results / "candidate.json", candidate_doc)
        return 0

    candidate_receipt = original(results / "candidate.json", binding)
    if phase == "capture":
        if case not in cases["cases"]:
            raise lib.RecipeError(f"Select one declared {label} manual case")
        receipt, _ = case_originals(
            context.root,
            results,
            case,
            {**binding, "case": case},
            cases["cases"][case],
            suite=suite,
        )
        publish(results / f"{case}.json", receipt)
        return 0

    if phase == "stage-evidence":
        receipt, files = case_originals(
            context.root,
            results,
            "released-baseline",
            binding,
            [baseline_check],
            suite=suite,
        )
        released = original(results / "released-baseline.json", binding)
        if observe_environment:
            released = {
                key: value
                for key, value in released.items()
                if key not in set(env_identity_keys)
            }
        if receipt != released:
            raise lib.RecipeError("Released baseline original differs from its capture")
        rows = {}
        unobserved = {}
        for case_id, checks in cases["cases"].items():
            path = physical(results / f"{case_id}.json")
            case_binding = {**binding, "case": case_id}
            marker = {**case_binding, "outcome": "unobserved"}
            captured = original(path, case_binding) if path.exists() else None
            if captured is None or captured == marker:
                unobserved[case_id] = marker
                continue
            receipt, originals = case_originals(
                context.root, results, case_id, case_binding, checks, suite=suite
            )
            if receipt != captured:
                raise lib.RecipeError(
                    f"Manual original differs from its capture: {case_id}"
                )
            files.update(originals)
            rows[case_id] = {
                "outcome": receipt["outcome"],
                "sha256": lib.sha256_file(path),
            }
        export = stage_originals(context.root, results, files)
        for case_id, marker in unobserved.items():
            path = results / f"{case_id}.json"
            publish(path, marker)
            rows[case_id] = {"outcome": "unobserved", "sha256": lib.sha256_file(path)}
        publish(
            results / "stage-evidence.json",
            {
                **binding,
                "cases": rows,
                "originals": export,
                "receipts": {
                    name: lib.sha256_file(physical(results / name))
                    for name in STAGED_RECEIPTS
                },
            },
        )
        return 0

    if phase == "consumer-cleanup":
        stage = results / "stage-evidence.json"
        staged = original(stage, binding)
        stage_pin = lib.sha256_file(stage)
        states = staged_outcomes(
            results, staged, binding, suite=suite, case_ids=case_ids
        )
        actual = context.inventory_entries()
        problems = lib.postcondition_violations(
            baseline["inventory"], actual, lambda *_: False
        )
        tools = None
        if require_podway:
            try:
                tools = observe_tools(context, "prior")
            except (lib.RecipeError, OSError, ValueError, SubprocessError) as error:
                problems.append(
                    f"Restored Podway identity could not be verified: {error}"
                )
            if tools is not None:
                # Native identity envelopes carry fresh request IDs and timestamps.
                for key in ("binary_sha256", "skill_tree_sha256"):
                    if tools[key] != baseline["podway_tools"][key]:
                        problems.append(
                            f"Restored Podway {key} differs from the baseline"
                        )
        restored = {}
        if observe_environment:
            try:
                restored = observe_environment(context, phase)
                if any(restored[key] != baseline.get(key) for key in restored):
                    problems.append(
                        "Restored Aquarium or host registration differs from the baseline"
                    )
            except (lib.RecipeError, OSError, ValueError, SubprocessError) as error:
                problems.append(f"Restored installation could not be verified: {error}")
        cleanup = "verified" if not problems else "unverified"
        cleanup_doc = {
            **binding,
            "consumer_cleanup": cleanup,
            "stage_evidence_sha256": stage_pin,
            "violations": problems,
            **restored,
        }
        if require_podway:
            cleanup_doc["podway_tools"] = tools
        publish(results / "consumer-cleanup.json", cleanup_doc)
        publish(
            results / "inventories.json",
            {
                "before": baseline["inventory"],
                "candidate": candidate_receipt["inventory"],
                "after": actual,
            },
        )
        outcome = (
            "fail"
            if problems or "fail" in states
            else "pass"
            if states == {"pass"}
            else "incomplete"
        )
        publish(
            results / "result.json",
            {
                **binding,
                "schema": lib.RESULT_SCHEMA,
                "suite": suite,
                "outcome": outcome,
                "consumer_cleanup": cleanup,
                "evidence_sha256": {
                    "stage-evidence.json": stage_pin,
                    **{
                        name: lib.sha256_file(physical(results / name))
                        for name in ("consumer-cleanup.json", "inventories.json")
                    },
                },
                "scope": "Manual evidence collection and consumer restoration",
            },
        )
        return lib.OUTCOME_EXITS[outcome]
    raise lib.RecipeError(f"Unknown {label} scenario phase: {phase}")
