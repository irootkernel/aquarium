"""Prepare and collect attended Herdr runtime observations in one held Job."""

import ctypes
import hashlib
import json
import os
import shutil
import sys
import tarfile
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile, TemporaryDirectory

SUITE = "herdr-runtimes"
WORK = "herdr-runtimes-work"
SCOPE = "Automated export checks cover guest restoration and native cleanup/export integrity. The operator records the host-baseline comparison before final acceptance."
CASE_IDS = (
    "standalone-core",
    "handler-checkpoints",
    "repeat-continuity",
    "observer-timeout",
    "caller-refusal",
    "mixed-squad",
    "zcode-core-support",
    "zcode-role-refusal",
    "restoration",
)
STAGE = "stage-evidence.json"
INDEX = "case-evidence.json"
ARCHIVE = "originals.tar"
MANIFEST = "originals.manifest.json"
RESTORATION = ("consumer-cleanup.json", "consumer-result.json", "inventories.json")
RECOVERED_INVENTORY = "consumer-inventories.json"
OUTPUTS = (
    "prepared.json",
    "candidate.json",
    INDEX,
    *RESTORATION,
    ARCHIVE,
    MANIFEST,
    STAGE,
    "result.json",
)


def physical(path):
    if path.resolve() != path:
        raise ValueError(f"Unsafe Herdr evidence path: {path.name}")
    return path


def document(path):
    value = json.loads(physical(path).read_bytes())
    if not isinstance(value, dict):
        raise TypeError(f"Expected a JSON object: {path.name}")
    return value


def digest(path):
    with physical(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def member_path(name, case=None):
    path = PurePosixPath(name)
    if (
        len(path.parts) < 3
        or path.parts[0] != "originals"
        or path.parts[1] not in CASE_IDS
        or (case is not None and path.parts[1] != case)
        or path.as_posix() != name
        or ".." in path.parts
        or "\\" in name
    ):
        raise ValueError("Original must be under originals/<case>/")
    return name


def archive_members(path, manifest):
    if (
        manifest["schema"] != "aquarium.vm-evidence-archive/v1"
        or manifest["archive"] != ARCHIVE
        or manifest.get("archive_present") is not True
        or manifest["sha256"] != digest(path)
        or manifest["missing_required"]
    ):
        raise ValueError("Herdr originals archive differs from its manifest")
    listed = {
        member_path(row["path"]): (row["size"], row["sha256"])
        for row in manifest["members"]
    }
    if len(listed) != len(manifest["members"]):
        raise ValueError("Duplicate original in manifest")
    members = {}
    with tarfile.open(physical(path), "r:") as payload:
        for member in payload:
            name = member_path(member.name)
            if not member.isfile() or name in members:
                raise ValueError("Unsafe or duplicate archive member")
            with payload.extractfile(member) as stream:
                members[name] = (
                    member.size,
                    hashlib.file_digest(stream, "sha256").hexdigest(),
                )
    if members != listed or manifest["required"] != sorted(members):
        raise ValueError("Herdr original member differs from its pin")
    return members


def require_binding(value, binding):
    if any(value.get(key) != expected for key, expected in binding.items()):
        raise ValueError("Herdr evidence belongs to another Job, candidate or profile")


def case_outcomes(index, binding, members):
    require_binding(index, binding)
    cases = index["cases"]
    if not isinstance(cases, dict) or cases.keys() - set(CASE_IDS):
        raise ValueError("Unknown Herdr runtime case")
    outcomes = {}
    for case, attempts in cases.items():
        if not isinstance(attempts, list) or not attempts:
            raise ValueError("Herdr runtime case lacks its capture")
        for capture in attempts:
            outcome, reason, pins = (
                capture["outcome"],
                capture["reason"],
                capture["originals"],
            )
            if (
                outcome not in ("pass", "fail", "unverified")
                or not isinstance(reason, str)
                or (outcome != "pass" and not reason.strip())
                or not isinstance(pins, dict)
                or (outcome != "unverified" and not pins)
            ):
                raise ValueError(
                    "Herdr case needs an outcome, originals or an exact gap"
                )
            for name, pin in pins.items():
                if members.get(member_path(name, case)) != (
                    pin["bytes"],
                    pin["sha256"],
                ):
                    raise ValueError("Herdr case original differs from its capture pin")
        outcomes[case] = outcome
    return outcomes


def phase_receipt(path, binding):
    receipt = document(path)
    require_binding(receipt["skills"]["herdr_runtime_binding"], binding)
    if receipt["candidate_sha"] != binding["candidate"]["git_sha"]:
        raise ValueError("Herdr phase receipt belongs to another candidate")
    return receipt


def matches_restoration(prepared, cleanup, inventory):
    return (
        cleanup["phase"] == "consumer-cleanup"
        and inventory["phase"] == "post_cleanup"
        and cleanup["consumer_cleanup"] == "verified"
        and cleanup["codex_owned_cache_observations"] == []
        and prepared["inventory"] == inventory["entries"] == cleanup["inventory"]
    )


def restoration_verified(results, binding, *, inventory_name="inventories.json"):
    candidate = physical(results / "candidate.json")
    if candidate.exists():
        phase_receipt(candidate, binding)
    prepared = phase_receipt(results / "prepared.json", binding)
    cleanup = phase_receipt(results / "consumer-cleanup.json", binding)
    receipt = document(results / "consumer-result.json")
    inventories = document(results / inventory_name)
    require_binding(receipt, binding)
    require_binding(inventories, binding)
    inventory = inventories["inventories"]["post_cleanup"]
    require_binding(inventory["herdr_runtime_binding"], binding)
    return (
        matches_restoration(prepared, cleanup, inventory)
        and receipt["suite"] == SUITE
        and receipt["phase"] == "consumer-cleanup"
        and receipt["outcome"] == "pass"
        and receipt["consumer_cleanup"] == "verified"
        and receipt["cleanup_sha256"] == digest(results / "consumer-cleanup.json")
        and receipt["inventories_sha256"] == digest(results / inventory_name)
    )


def recover_cleanup(work, binding, stable_profile_digest):
    from recipe_lib import RESULT_SCHEMA

    prepared = phase_receipt(work / "prepared.json", binding)
    cleanup = phase_receipt(work / "consumer-cleanup.json", binding)
    if physical(work / "consumer-result.json").exists():
        if not restoration_verified(work, binding, inventory_name=RECOVERED_INVENTORY):
            raise ValueError("Guest restoration evidence differs from its receipt")
        return
    snapshot = document(work / "inventory-post_cleanup.json")
    require_binding(snapshot["herdr_runtime_binding"], binding)
    if (
        snapshot["phase"] != "post_cleanup"
        or snapshot["profile_digest"] != stable_profile_digest
    ):
        raise ValueError("Restored guest inventory lacks its stable profile pin")
    if not matches_restoration(prepared, cleanup, snapshot):
        raise ValueError("Guest inventory differs from its released baseline")

    # Keep the shared recipe's aggregate intact even if its write was interrupted.
    try:
        inventories = document(work / "inventories.json")
    except (FileNotFoundError, json.JSONDecodeError):
        inventories = {"schema": "aquarium.vm-suite-inventories/v1", "inventories": {}}
    path = work / RECOVERED_INVENTORY
    if "job" in inventories:
        require_binding(inventories, binding)
    inventories["inventories"]["post_cleanup"] = snapshot
    publish(path, {**inventories, **binding})
    # The durable observation and snapshot precede the generic aggregate result.
    publish(
        work / "consumer-result.json",
        {
            **binding,
            "schema": RESULT_SCHEMA,
            "suite": SUITE,
            "phase": "consumer-cleanup",
            "outcome": "pass",
            "consumer_cleanup": "verified",
            "cleanup_sha256": digest(work / "consumer-cleanup.json"),
            "inventories_sha256": digest(path),
        },
    )


def verify_export(results, binding, consumed, required_outputs, native):
    if set(required_outputs) != {f"results/{SUITE}/{name}" for name in OUTPUTS}:
        return False
    require_binding(consumed, binding)
    stage = document(results / STAGE)
    require_binding(stage, binding)
    observed = physical(results / "candidate.json").is_file()
    present = set(OUTPUTS)
    if not observed:
        if (
            native.get("final_verdict") not in {"FAIL", "INCOMPLETE"}
            or consumed.get("candidate_verification") != "unobserved"
        ):
            return False
        present.remove("candidate.json")
    if consumed["evidence_sha256"] != {
        name: digest(results / name) for name in present if name != "result.json"
    } or stage["evidence_sha256"] != {
        name: digest(results / name)
        for name in present
        if name not in (STAGE, "result.json")
    }:
        return False
    members = archive_members(results / ARCHIVE, document(results / MANIFEST))
    outcomes = case_outcomes(document(results / INDEX), binding, members)
    restored = restoration_verified(results, binding)
    expected = stage_outcome(outcomes, restored)
    if not observed and expected == "pass":
        expected = "incomplete"
    return (
        stage["state"] == "collected"
        and stage["outcome"] == consumed["outcome"] == expected
        and consumed["consumer_cleanup"] == ("verified" if restored else "unverified")
        and (
            native["final_verdict"] != "PASS"
            or (
                expected == "pass"
                and native.get("cleanup_outcome") == "verified"
                and native.get("evidence_completeness") == "complete"
            )
        )
    )


def stage_outcome(outcomes, restored):
    if "fail" in outcomes.values():
        return "fail"
    if (
        outcomes.keys() == set(CASE_IDS)
        and set(outcomes.values()) == {"pass"}
        and restored
    ):
        return "pass"
    return "incomplete"


def publish(path, value):
    from recipe_lib import write_document

    pending = physical(path.with_suffix(".json.pending"))
    write_document(pending, value)
    pending.replace(physical(path))


def case_index(results, binding):
    path = results / INDEX
    return document(path) if physical(path).exists() else {**binding, "cases": {}}


def capture(results, binding, case, *, restoration_failure=None, restored=False):
    if case not in CASE_IDS:
        raise ValueError("Select one declared Herdr runtime case")
    observation = (
        document(results / "observations" / f"{case}.json")
        if restoration_failure is None
        else restoration_failure
    )
    require_binding(observation, {**binding, "case": case})
    files = observation["files"]
    if not isinstance(files, list) or len(files) != len(set(files)):
        raise ValueError("Herdr observation needs a unique original file list")
    members = {}
    for name in files:
        path = physical(results / member_path(name, case))
        members[name] = (path.stat().st_size, digest(path))
    current = {
        "outcome": observation["outcome"],
        "reason": observation.get("reason", ""),
        "originals": {
            name: {"bytes": size, "sha256": sha}
            for name, (size, sha) in members.items()
        },
    }
    case_outcomes({**binding, "cases": {case: [current]}}, binding, members)
    index = case_index(results, binding)
    require_binding(index, binding)
    history = index["cases"].setdefault(case, [])
    if history:
        if history[-1] == current:
            return 0
        previous = history[-1]["outcome"]
        if (
            previous != "unverified"
            and restoration_failure is None
            and not (restored and case == "restoration" and previous == "fail")
        ):
            raise ValueError("Preserve the existing observed case")
    history.append(current)
    publish(results / INDEX, index)
    return 0


def read_restoration_original(path):
    try:
        raw = physical(path).read_bytes()
        value = json.loads(raw)
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return {}, b""
    return (value, raw) if isinstance(value, dict) else ({}, b"")


def recorded_restoration_violations(receipt, binding, *, failed=False):
    require_binding(receipt["skills"]["herdr_runtime_binding"], binding)
    require_binding(
        receipt,
        {"phase": "consumer-cleanup", "candidate_sha": binding["candidate"]["git_sha"]},
    )
    fields = (
        ["violations", "codex_owned_cache_observations"]
        if failed
        else ["codex_owned_cache_observations"]
    )
    violations = []
    for field in fields:
        problems = receipt[field]
        if (
            not isinstance(problems, list)
            or (field == "violations" and not problems)
            or not all(
                isinstance(problem, str) and problem.strip() for problem in problems
            )
        ):
            raise ValueError("Failed restoration lacks its recorded violations")
        violations.extend(problems)
    return violations


def pin_restoration_original(work, label, raw):
    name = f"originals/restoration/{label}-{hashlib.sha256(raw).hexdigest()}.json"
    original = physical(work / name)
    if not original.exists():
        original.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".restoration-failure-", dir=work) as folder:
            draft = Path(folder) / "original.json"
            draft.write_bytes(raw)
            draft.replace(original)
    elif original.read_bytes() != raw:
        raise ValueError("Recorded restoration failure differs from its original")
    return name


def capture_failed_restoration(work, binding):
    if physical(work / "consumer-result.json").exists():
        return False

    aggregate, inventory = read_restoration_original(work / "inventories.json")
    cleanup, receipt = read_restoration_original(work / "consumer-cleanup.json")
    violations = []
    originals = {}
    for failure in aggregate.get("failed_cleanup_observations", []):
        violations.extend(
            recorded_restoration_violations(failure, binding, failed=True)
        )
        originals["failed-cleanup"] = inventory
    if cleanup.get("codex_owned_cache_observations"):
        violations.extend(recorded_restoration_violations(cleanup, binding))
        originals["failed-cleanup-receipt"] = receipt
    if not violations:
        return False

    candidate = physical(work / "candidate.json")
    if candidate.exists():
        phase_receipt(candidate, binding)
    else:
        phase_receipt(work / "prepared.json", binding)
    capture(
        work,
        binding,
        "restoration",
        restoration_failure={
            **binding,
            "case": "restoration",
            "outcome": "fail",
            "reason": "consumer restoration failed: "
            + "; ".join(dict.fromkeys(violations)),
            "files": [
                pin_restoration_original(work, label, raw)
                for label, raw in originals.items()
            ],
        },
    )
    return True


def commit_checkpoint(draft, results):
    # A single directory exchange keeps the previous checkpoint visible until
    # every replacement file is ready. Haepari collects regular files by path.
    if not results.exists():
        draft.rename(results)
        return
    library = ctypes.CDLL(None, use_errno=True)
    symbol = {"darwin": "renameatx_np", "linux": "renameat2"}.get(sys.platform)
    rename = getattr(library, symbol, None) if symbol else None
    if rename is None:
        raise ValueError("Atomic Herdr checkpoint exchange is unavailable")
    rename.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    ]
    rename.restype = ctypes.c_int
    parent = os.open(results.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        # RENAME_SWAP on macOS, RENAME_EXCHANGE on Linux.
        if rename(
            parent, os.fsencode(draft.name), parent, os.fsencode(results.name), 2
        ):
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
    finally:
        os.close(parent)


def stage_evidence(results, binding):
    import recipe_lib as lib

    work = physical(results.with_name(WORK))
    stage_path = physical(results / STAGE)
    previous = document(stage_path) if stage_path.exists() else None
    if previous is not None:
        require_binding(previous, binding)
    attempts = previous["attempts"] if previous is not None else []
    capture_failed_restoration(work, binding)
    index = case_index(work, binding)
    files = []
    for path in physical(work / "originals").rglob("*"):
        physical(path)
        if not path.is_dir():
            if not path.is_file():
                raise ValueError("Herdr originals must be regular files")
            files.append(member_path(path.relative_to(work).as_posix()))

    with TemporaryDirectory(
        prefix=".herdr-runtime-checkpoint-", dir=results.parent
    ) as folder:
        draft = Path(folder)
        lib.write_document(draft / INDEX, index)
        manifest = lib.stage_evidence_archive(draft / ARCHIVE, work, files, files)
        outcomes = case_outcomes(
            index, binding, archive_members(draft / ARCHIVE, manifest)
        )
        for name in ("prepared.json", "candidate.json"):
            if physical(work / name).exists():
                shutil.copyfile(work / name, draft / name)
                phase_receipt(draft / name, binding)
        restored = False
        if physical(work / "consumer-result.json").exists():
            for name in RESTORATION:
                source = RECOVERED_INVENTORY if name == "inventories.json" else name
                shutil.copyfile(physical(work / source), draft / name)
            restored = restoration_verified(draft, binding)
        outcome = stage_outcome(outcomes, restored)
        candidate_observed = (draft / "candidate.json").is_file()
        if outcome == "pass" and not candidate_observed:
            outcome = "incomplete"
        pins = {
            name: digest(draft / name) for name in OUTPUTS if (draft / name).is_file()
        }
        attempt = {
            "state": "collected",
            "outcome": outcome,
            "gaps": [case for case in CASE_IDS if outcomes.get(case) != "pass"]
            + (
                []
                if restored or outcomes.get("restoration") == "fail"
                else ["guest restoration unverified"]
            ),
            "case_gaps": {
                case: index["cases"][case][-1]["reason"]
                for case, state in outcomes.items()
                if state != "pass"
            },
            "evidence_sha256": pins,
        }
        lib.write_document(
            draft / STAGE, {**binding, **attempt, "attempts": [*attempts, attempt]}
        )
        result = {
            **binding,
            "schema": lib.RESULT_SCHEMA,
            "suite": SUITE,
            "scope": SCOPE,
            "outcome": outcome,
            "consumer_cleanup": "verified" if restored else "unverified",
            "candidate_verification": "observed"
            if candidate_observed
            else "unobserved",
            "evidence_sha256": {**pins, STAGE: digest(draft / STAGE)},
        }
        lib.write_document(draft / "result.json", result)
        commit_checkpoint(draft, results)
    print(json.dumps(result))
    return lib.OUTCOME_EXITS[outcome]


def seed_fixtures(context, fixture):
    import recipe_lib as lib
    from manual_cases import seed_squad_fixture

    revision = context.inputs["candidate"]["git_sha"]
    source = lib.run(
        ["git", "show", f"{revision}:tests/vm/fixtures/squad-channel/cases.json"],
        cwd=context.checkout,
    )
    if source.returncode:
        raise ValueError("Sealed Herdr fixture source could not be read")
    files = json.loads(source.stdout)["fixture"]
    seed_squad_fixture(physical(fixture / "review"), {"list.html": files["list.html"]})
    seed_squad_fixture(physical(fixture / "squad"), files)


class RestorationContext:
    """Record the Job binding before the shared cleanup publishes its receipt."""

    def __init__(self, context, work, binding):
        self.context = context
        self.work = work
        self.binding = binding

    def __getattr__(self, name):
        return getattr(self.context, name)

    def snapshot(self, suite, phase, profile):
        from recipe_lib import record_inventory

        entries = self.context.snapshot(suite, phase, profile)
        path = self.work / f"inventory-{phase}.json"
        snapshot = {**document(path), "herdr_runtime_binding": self.binding}
        publish(path, snapshot)
        record_inventory(suite, phase, snapshot)
        return entries


def prepare_cleanup_retry(receipt, binding):
    try:
        observed = document(receipt)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
        observed = {}
    required = {
        "candidate_sha",
        "phase",
        "skills",
        "inventory",
        "consumer_cleanup",
        "codex_owned_cache_observations",
    }
    skills = observed.get("skills")
    if (
        required <= observed.keys()
        and isinstance(skills, dict)
        and "herdr_runtime_binding" in skills
        and isinstance(observed["inventory"], list)
        and isinstance(observed["codex_owned_cache_observations"], list)
    ):
        if observed["codex_owned_cache_observations"] and capture_failed_restoration(
            receipt.parent, binding
        ):
            # The case index pins the exact receipt before retry clears the active path.
            receipt.unlink()
        return
    with NamedTemporaryFile(
        dir=receipt.parent, prefix=receipt.name + ".", suffix=".partial", delete=False
    ) as preserved:
        backup = Path(preserved.name)
    receipt.replace(backup)


def run_cleanup(driver, context, skills, receipt):
    native_lib = driver.lib

    class CleanupReceiptWriter:
        def __getattr__(self, name):
            return getattr(native_lib, name)

        def write_document(self, path, value):
            if path == receipt:
                publish(path, value)
                return path
            return native_lib.write_document(path, value)

    # Scope atomic publication to this suite's shared-recipe call.
    driver.lib = CleanupReceiptWriter()
    try:
        return driver.run(context, "consumer-cleanup", skills, suite=WORK)
    finally:
        driver.lib = native_lib


def run(context, phase, case=None):
    import podway_upgrade
    import recipe_lib as lib
    from guest_main import skill_identity_document
    from squad_channel import verify_installed_payload

    try:
        lib.guard(context.root)
        lib.verify_sealed_inputs(context.root)
        candidate = context.inputs["candidate"]
        if (
            candidate.get("source_mode", "committed") != "worktree"
            and candidate.get("dirty_harness_snapshot") is not False
        ):
            raise ValueError("Herdr runtime qualification needs the clean candidate")
        results = physical(context.root / "results" / SUITE)
        fixture = physical(context.root / "fixtures" / SUITE)
        binding = {
            "job": context.job,
            "candidate": candidate,
            "profile_sha256": context.profile_digest("podway-candidate"),
        }
        work = physical(results.with_name(WORK))
        identity = physical(work / "binding.json")
        if phase == "prepare" and not identity.exists():
            publish(identity, binding)
        require_binding(document(identity), binding)
        if phase in ("prepare", "candidate", "consumer-cleanup"):
            receipt_name = {
                "prepare": "prepared.json",
                "candidate": "candidate.json",
                "consumer-cleanup": "consumer-cleanup.json",
            }[phase]
            receipt = physical(work / receipt_name)
            if (
                phase == "consumer-cleanup"
                and receipt.exists()
                and not physical(work / "consumer-result.json").exists()
            ):
                prepare_cleanup_retry(receipt, binding)
            if phase == "prepare" and not receipt.exists():
                seed_fixtures(context, fixture)
            if not receipt.exists():
                if phase == "consumer-cleanup":
                    capture_failed_restoration(work, binding)
                active = phase == "candidate"
                version = (
                    context.dev_version
                    if active
                    else context.inputs["prior"]["version"]
                ).removeprefix("v")
                if context.established_plugin_version() != version:
                    raise ValueError(
                        "Herdr phase needs the sealed installed Aquarium version"
                    )
                host = "agy" if getattr(context, "host", None) == "agy" else "codex"
                installed = (
                    context.installed_plugin_dir(version)
                    if callable(getattr(context, "installed_plugin_dir", None))
                    else lib.installed_plugin_dir(
                        context.home, host, context.marketplace, version
                    )
                )
                agy_bundle = (
                    lib.ensure_host_artifact(context.root, "agy", context.inputs)
                    / "plugin"
                    if active
                    and host == "agy"
                    and lib.has_sealed_host_artifact(
                        context.root, "agy", context.inputs
                    )
                    else None
                )
                if agy_bundle is not None and agy_bundle.is_dir():
                    bundle = agy_bundle
                else:
                    bundle = (
                        context.root
                        / ("artifact" if active else "prior-artifact")
                        / "plugins/aquarium"
                    )
                verify_installed_payload(bundle, installed)

                def skills(stage):
                    return {
                        **skill_identity_document(
                            context, stage, candidate_profile="podway-candidate"
                        ),
                        "herdr_runtime_binding": binding,
                    }

                if phase == "consumer-cleanup":
                    status = run_cleanup(
                        podway_upgrade,
                        RestorationContext(context, work, binding),
                        skills,
                        receipt,
                    )
                else:
                    status = podway_upgrade.run(context, phase, skills, suite=WORK)
                if status:
                    return status
            phase_receipt(receipt, binding)
            if phase == "consumer-cleanup":
                recover_cleanup(work, binding, context.profile_digest("stable"))
            return 0
        if phase == "stage-evidence":
            return stage_evidence(results, binding)
        if phase == "capture":
            if case == "restoration":
                if capture_failed_restoration(work, binding):
                    return 0
                if not restoration_verified(
                    work, binding, inventory_name=RECOVERED_INVENTORY
                ):
                    raise ValueError(
                        "Guest restoration evidence differs from its receipt"
                    )
                return capture(work, binding, case, restored=True)
            phase_receipt(work / "candidate.json", binding)
            return capture(work, binding, case)
        raise ValueError(f"Unknown Herdr runtimes phase: {phase}")
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError) as error:
        raise lib.RecipeError(str(error), "incomplete") from error
