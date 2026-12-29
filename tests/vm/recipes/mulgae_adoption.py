"""Offline identity, custody and evidence for a held Mulgae adoption Job."""

from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import stat
import tempfile
import tomllib
import uuid
from datetime import UTC, datetime
from pathlib import Path

import mulgae_payload as payload
import recipe_lib as lib
from tree_digest import inventory_entries

SUITE = payload.SUITE
RESULTS = f"results/{SUITE}"
CUSTODY = ".local/state/aquarium-vm/mulgae-adoption"
WORK = ("fixtures", "scratch", "providers")
PHASES = {
    "ready",
    "prepare",
    "candidate",
    "prepare-payload",
    "register-owned",
    "register-consumer",
    "settle-consumer",
    "record-case",
    "record-git-sentinel",
    "preserve-path",
    "consumer-cleanup",
    "stage-evidence",
    "complete-template",
    "verify-completion",
}
NATIVE_FILES = {
    "cancel.json",
    "cancel.lock",
    "exit.json",
    "guest.json",
    "haepari",
    "intent.json",
    "launch.json",
    "launch.lock",
    "native-diagnostic.json",
    "outcome.json",
    "output.log",
    "request.json",
    "run.lock",
    "start.json",
}
STAGE_FILES = (
    "case-evidence.tar",
    "case-evidence.manifest.json",
    "case-index.json",
    "stage-evidence.json",
)


def refuse(message):
    raise lib.RecipeError(message, "incomplete")


def validate_directory_chain(path):
    # The nearest existing directory also proves every ancestor above it.
    for ancestor in (path, *path.parents):
        if os.path.lexists(ancestor):
            payload.physical(ancestor)
            return


def emit(path, value, *, exclusive=False):
    raw = payload.canonical(value) + b"\n"
    validate_directory_chain(path.parent)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload.physical(path.parent)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=".mulgae-", delete=False
    ) as stream:
        temp = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            if exclusive:
                os.link(temp, path)
            else:
                temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def read(path):
    root = payload.physical(path.parent)
    return payload.document(payload.read(root, path.name)[0])


def binding(context):
    return {
        "job": context.job,
        "candidate": context.inputs["candidate"],
        "profile_id": context.profile(payload.PROFILE)["profile_id"],
        "profile_sha256": context.inputs["mulgae_adoption"]["profile_sha256"],
    }


def prevalidate(context, phase):
    if phase not in PHASES:
        refuse("unknown Mulgae adoption phase")
    lib.verify_guest_identity()
    root = payload.physical(context.root)
    saved = payload.read(root, "operator-parent-context.json")[0]
    active = os.environ.get("HAEPARI_PARENT_CONTEXT", "")
    if not active or json.loads(active) != json.loads(saved):
        refuse("guest Job/lease differs from the saved native parent context")
    parent = json.loads(saved)[0]
    if (
        parent["job_id"] != context.job["job_id"]
        or str(parent["lease_generation"]) != context.job["lease_generation"]
    ):
        refuse("guest Job/lease identity differs")
    _, _, inventory = custody_path(context)
    inputs_member = next(
        (
            entry
            for entry in inventory["entries"]
            if entry["path"] == "harness/inputs.json"
        ),
        None,
    )
    if inputs_member is None:
        refuse("native Job seal lacks the original harness inputs")
    verify_native_input(root, inputs_member)
    lib.verify_sealed_inputs(root)
    data = context.inputs["mulgae_adoption"]
    for name, key in (
        ("profile/stable.json", "stable_profile_sha256"),
        (f"profile/{payload.PROFILE}.json", "profile_sha256"),
        ("checkout.bundle", "checkout_bundle_sha256"),
    ):
        if payload.file_digest(root, name) != payload.sha_pin(data[key]):
            refuse(f"sealed {name} differs")
    if data["payload_root"] != payload.PAYLOAD:
        refuse("Mulgae delivery root differs")
    source = payload.physical(root / payload.PAYLOAD)
    if payload.inventory(source) != data["files"].keys() or any(
        payload.file_digest(source, name) != payload.sha_pin(pin)
        for name, pin in data["files"].items()
    ):
        refuse("sealed Mulgae input inventory differs")
    results = root / RESULTS
    validate_directory_chain(results)
    if phase == "ready" and os.path.lexists(results / "ready.json"):
        refuse("preserve the original ready observation")
    if phase == "ready" and not os.path.lexists(root / "checkout"):
        heads = lib.run(
            ["git", "bundle", "list-heads", str(root / "checkout.bundle"), "HEAD"]
        )
        wanted = context.inputs["candidate"]["git_sha"]
        if heads.returncode or heads.stdout.split() != [wanted, "HEAD"]:
            refuse("sealed Git bundle does not advertise the candidate HEAD")
    lib.guard(root, clean_checkout=True, bootstrap=phase == "ready")
    ready = results / "ready.json"
    if phase != "ready" and read(ready).get("binding") != binding(context):
        refuse("original candidate-bound ready receipt is required")
    return results, source


def identity(path):
    st = path.lstat()
    if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
        refuse("unsafe custody entry")
    item = {
        "device": st.st_dev,
        "inode": st.st_ino,
        "directory": stat.S_ISDIR(st.st_mode),
    }
    if stat.S_ISREG(st.st_mode):
        if st.st_nlink != 1:
            refuse("custody files must have one physical link")
        item["sha256"] = payload.file_digest(path.parent, path.name)
    return item


def native_job(context):
    workspace = payload.physical(context.root)
    job = workspace.parent
    if workspace.name != "workspace" or job.name != context.job["job_id"]:
        refuse("guest workspace is not inside its native Haepari Job root")
    owner = read(job / "guest.json")
    native = owner["request"]["identity"]
    parent = json.loads(payload.read(workspace, "operator-parent-context.json")[0])[0]
    inventory = payload.document(base64.b64decode(owner["inventory"], validate=True))
    if (
        owner["schema"]
        not in {
            "haepari.guest-request/v1",
            "haepari.guest-request/v2",
            "haepari.guest-request/v3",
            "haepari.guest-request/v4",
        }
        or owner["job_root"] != str(job.parent)
        or native["JobID"] != context.job["job_id"]
        or str(native["LeaseGeneration"]) != context.job["lease_generation"]
        or native["Nonce"] != parent["nonce"]
        or owner["input_digest"] != inventory["tree_sha256"]
        or owner["profile_digest"].removeprefix("sha256:")
        != context.inputs["mulgae_adoption"]["profile_sha256"]
    ):
        refuse("native guest Job directory receipt differs")
    return job, inventory


def verify_native_input(workspace, entry):
    name = payload.relative(entry["path"])
    raw, executable = payload.read(workspace, name)
    if (
        payload.digest(raw) != payload.sha_pin(entry["sha256"].removeprefix("sha256:"))
        or len(raw) != entry["size"]
        or executable is not entry["executable"]
    ):
        refuse(f"native workspace input differs from the sealed original: {name}")
    return name


def physical_tree(root):
    """Enumerate directories and single-link ordinary files without following links."""
    payload.physical(root)

    def unreadable(error):
        raise error

    for directory, children, files in os.walk(
        root, onerror=unreadable, followlinks=False
    ):
        for name in (*children, *files):
            path = Path(directory) / name
            mode = path.lstat()
            if not (
                stat.S_ISDIR(mode.st_mode)
                or stat.S_ISREG(mode.st_mode)
                and mode.st_nlink == 1
            ):
                refuse(f"unsafe custody or staging entry: {path.relative_to(root)}")
            yield path


def native_scope_clear(context, root, results):
    job, inputs = native_job(context)
    for child in job.iterdir():
        if child != context.root:
            if child.name not in NATIVE_FILES:
                refuse("preserved work remains inside the native Job directory")
            payload.physical(child, directory=False)
    allowed = {verify_native_input(context.root, entry) for entry in inputs["entries"]}
    host_trees = context.inputs.get("host_artifact_tree_sha256")
    if isinstance(host_trees, dict):
        for host_name in sorted(host_trees):
            archive_rel = f"host-artifacts/{host_name}.tar.gz"
            unpacked_rel = f"host-artifacts/{host_name}"
            if archive_rel in allowed and os.path.lexists(context.root / unpacked_rel):
                unpacked = lib.ensure_host_artifact(
                    context.root, host_name, context.inputs
                )
                allowed.add(unpacked_rel)
                allowed.update(
                    path.relative_to(context.root).as_posix()
                    for path in physical_tree(unpacked)
                )
    allowed.add("operator-parent-context.json")
    allowed.update(
        "checkout/" + name for name in read(results / "ready.json")["checkout_paths"]
    )
    allowed.update(f"{RESULTS}/{name}" for name in payload.OUTPUTS)
    allowed.add(f"{RESULTS}/manual-complete-template.json")
    for receipt in (root / "receipts").glob("case-*.json"):
        allowed.update(read(receipt)["evidence_references"])
    for receipt in (root / "receipts").glob("*.json"):
        copy = results / "originals" / receipt.name
        if copy.is_file() and payload.file_digest(
            results, f"originals/{receipt.name}"
        ) == payload.file_digest(root, f"receipts/{receipt.name}"):
            allowed.add(f"{RESULTS}/originals/{receipt.name}")
    allowed.update(
        parent.as_posix() for name in tuple(allowed) for parent in Path(name).parents
    )
    for path in physical_tree(context.root):
        name = path.relative_to(context.root).as_posix()
        if name not in allowed:
            refuse(f"preserved work remains inside the native Job directory: {name}")


def custody_path(context):
    base = payload.physical(context.home)
    if not all(
        isinstance(context.job[key], str)
        and context.job[key]
        and all(c.isascii() and (c.isalnum() or c in "-_.") for c in context.job[key])
        for key in ("job_id", "lease_generation")
    ):
        refuse("invalid external custody identity")
    root = base / CUSTODY / f"{context.job['job_id']}-{context.job['lease_generation']}"
    job, inventory = native_job(context)
    if root.is_relative_to(job) or job.is_relative_to(root):
        refuse("external custody overlaps Haepari Job deletion scope")
    for ancestor in (root, *root.parents):
        if os.path.lexists(ancestor):
            payload.physical(ancestor)
            break
    return base, root, inventory


def custody(context, *, create=False):
    base, root, _ = custody_path(context)
    for current in reversed(root.parents):
        if current == base or not current.is_relative_to(base):
            continue
        if create and not os.path.lexists(current):
            current.mkdir(mode=0o700)
        payload.physical(current)
    created = create and not os.path.lexists(root)
    if created:
        root.mkdir(mode=0o700)
    payload.physical(root)
    st = root.lstat()
    if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
        refuse("external custody ownership or mode differs")
    marker = {"binding": binding(context), "anchor": identity(root)}
    if created:
        for name in (*WORK, "receipts", "recovery"):
            (root / name).mkdir(mode=0o700)
        emit(
            root / "ownership.json",
            {
                **marker,
                "entries": {name: identity(root / name) for name in WORK},
                "consumers": {},
                "creators": {},
                "mutable": {},
                "deleted": [],
                "preserved": {},
                "git_sentinels": {},
            },
            exclusive=True,
        )
    ledger = read(root / "ownership.json")
    if any(ledger.get(key) != val for key, val in marker.items()):
        refuse("external custody ledger belongs to another Job")
    return root, ledger


def scan_work(root):
    return {
        path.relative_to(root).as_posix(): identity(path)
        for name in WORK
        if os.path.lexists(root / name)
        for path in (root / name, *physical_tree(root / name))
    }


def work_ownership(ledger, actual):
    expected = dict(ledger["entries"])
    for name, anchor in ledger.get("mutable", {}).items():
        if actual.get(name) != anchor or expected.get(name) != anchor:
            refuse("mutable disposable directory ownership changed")
        for child, entry in actual.items():
            if child.startswith(name + "/"):
                expected.setdefault(child, entry)
    return expected


def cleanup_custody(root, ledger):
    verify_settlement(root, ledger)
    verify_git_sentinels(root, ledger)
    actual = scan_work(root)
    expected = work_ownership(ledger, actual)
    if actual != expected or any(
        name in actual for name in ledger.get("preserved", {})
    ):
        refuse("external fixture/scratch contains unregistered or replaced entries")
    for name in sorted(expected, key=lambda name: (-name.count("/"), name)):
        path = root / name
        entry = expected[name]
        if identity(path) != entry:
            refuse("owned path changed before removal")
        if entry["directory"]:
            path.rmdir()
        else:
            path.unlink()
        ledger["entries"].pop(name, None)
        ledger["creators"].pop(name, None)
        ledger.get("mutable", {}).pop(name, None)
        ledger["deleted"].append(name)
        emit(root / "ownership.json", ledger)
    if scan_work(root):
        refuse("external fixture/scratch was not empty after cleanup")
    ledger["git_sentinels"] = {}
    emit(root / "ownership.json", ledger)


def native_settlement(root, consumer, receipt):
    def original(kind):
        entry = receipt["originals"][kind]
        path = payload.relative(entry["path"])
        if not path.startswith("recovery/") or entry.keys() != {"path", "sha256"}:
            refuse("native settlement originals must be in external recovery custody")
        raw = payload.read(root, path)[0]
        if payload.digest(raw) != payload.sha_pin(entry["sha256"]):
            refuse("native consumer settlement evidence differs")
        return payload.document(raw)

    def timestamp(value):
        return (
            isinstance(value, str) and datetime.fromisoformat(value).tzinfo is not None
        )

    try:
        if receipt.keys() != {"name", "originals"} or receipt["originals"].keys() != {
            "invocation",
            "run",
            "coordination",
            "release",
        }:
            refuse("native terminal, drain and release originals are required")
        invocation = original("invocation")
        run = original("run")
        coordination = original("coordination")
        owner = original("release")
        native_release = owner["data"]["receipt"]
        current = owner["data"]["current"]
        identity_keys = ("session_id", "run_id")
        grant_keys = ("installation_id", "lock_id", "grant_id", "generation")
        if (
            not all(
                all(document[key] == consumer[key] for key in identity_keys)
                for document in (invocation, run, coordination)
            )
            or invocation["schema_version"] != "mulgae-runtime-invocation-status.v2"
            or invocation["invocation_id"] != consumer["invocation_id"]
            or invocation["process_state"]
            not in {"succeeded", "failed", "timed_out", "cancelled", "blocked"}
            or not timestamp(invocation["completed_at"])
            or run["schema_version"]
            not in {
                "mulgae-runtime-run-status.v3",
                "mulgae-runtime-run-status.v4",
                "mulgae-runtime-run-status.v5",
            }
            or run["state"] not in {"completed", "degraded", "failed", "cancelled"}
            or not timestamp(run["completed_at"])
            or coordination["local_drain_state"] != "verified"
            or coordination["installation_id"] != consumer["installation_id"]
            or coordination["resource_id"] != consumer["lock_id"]
            or owner["schema"] != "haepari.envelope/v1"
            or owner["operation"] != "lock.release"
            or owner["ok"] is not True
            or native_release["operation"] != "release"
            or native_release.get("force", False) is not False
            or not timestamp(native_release["recorded_at"])
            or current["state"] != "released"
            or not timestamp(current["ended_at"])
            or type(current["generation"]) is not int
            or not all(
                current[key] == consumer[key] for key in (*grant_keys, "request_id")
            )
            or not all(
                native_release[key] == current[key]
                for key in ("request_id", "grant_id", "state")
            )
        ):
            refuse(
                "native consumer invocation, terminal state, drain or release differs"
            )
        observed = coordination["observed_request"]
        if type(observed["generation"]) is not int or not all(
            observed[key] == consumer[key] for key in (*grant_keys, "request_id")
        ):
            refuse("native coordination grant or controller differs")
        if coordination["schema_version"] in {
            "mulgae-haepari-lock-intent.v2",
            "mulgae-haepari-lock-intent.v4",
        }:
            if (
                observed["state"] != "released"
                or coordination["observed_receipt"] != native_release
            ):
                refuse("native owned-lock release differs from Mulgae's observation")
            if coordination["schema_version"] == "mulgae-haepari-lock-intent.v4":
                refs = coordination.get("context_refs")
                if type(coordination.get("send_attribution")) is not bool or (
                    refs is not None
                    and (
                        not isinstance(refs, list)
                        or not all(isinstance(r, str) and r for r in refs)
                    )
                ):
                    refuse("native v4 coordination attribution fields are invalid")
        elif coordination["schema_version"] == "mulgae-haepari-lock-intent.v3":
            if observed["state"] != "granted" or not all(
                coordination["borrowed_grant"][key] == consumer[key]
                for key in grant_keys
            ):
                refuse("native borrowed grant differs from the owner release")
        else:
            refuse("unsupported native coordination receipt")
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as error:
        raise lib.RecipeError(
            "native consumer settlement evidence is invalid or differs", "incomplete"
        ) from error


def controller_process(pid):
    if type(pid) is not int or pid <= 1:
        refuse("isolated controller PID is invalid")
    probe = lib.run(
        ["/bin/ps", "-ww", "-p", str(pid), "-o", "lstart=", "-o", "command="],
        env={"LC_ALL": "C", "TZ": "UTC0"},
        timeout=10,
    )
    if probe.returncode == 0:
        rows = probe.stdout.strip().splitlines()
        if len(rows) == 1:
            fields = rows[0].split(maxsplit=5)
            if len(fields) == 6:
                try:
                    start = datetime.strptime(
                        " ".join(fields[:5]), "%a %b %d %H:%M:%S %Y"
                    ).replace(tzinfo=UTC)
                except ValueError:
                    refuse("isolated controller start identity is unobservable")
                return start.isoformat(), fields[5]
    # ps can lose the process or fail to inspect it. Only ESRCH proves absence.
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return None
    except PermissionError:
        pass
    refuse("isolated controller exit or start identity is unobservable")


def verify_settlement(root, ledger):
    for name, consumer in ledger["consumers"].items():
        receipt = consumer.get("settlement")
        if not isinstance(receipt, dict) or receipt.get("name") != name:
            refuse(f"consumer settlement unconfirmed: {name}")
        if read(root / "receipts" / f"{name}-settlement.json") != receipt:
            refuse("original settlement receipt differs")
        native_settlement(root, consumer, receipt)
        start = consumer.get("controller_start")
        if not isinstance(start, str) or not start:
            refuse("isolated controller start identity was not recorded")
        controller = controller_process(consumer.get("controller_pid"))
        if controller is not None and controller[0] == start:
            refuse(f"isolated controller process is still present: {name}")
        for pid in consumer["pids"]:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                continue
            except PermissionError:
                refuse("consumer exit could not be observed")
            refuse(f"consumer process is still present: {name}")


def verify_custody(context, root, ledger):
    job, _ = native_job(context)
    for target in (root, *physical_tree(root)):
        physical = payload.physical(target, directory=target.is_dir())
        if physical.is_relative_to(job):
            refuse("preserved work remains inside the native Job directory")
    native_scope_clear(context, root, context.root / RESULTS)
    verify_settlement(root, ledger)
    verify_git_sentinels(root, ledger)
    work = scan_work(root)
    expected = work_ownership(ledger, work)
    if not expected.keys() <= work.keys():
        refuse("registered custody entry is missing")
    for relative, actual in work.items():
        if expected.get(relative) != actual and relative not in ledger["preserved"]:
            refuse("external custody contains unresolved residue")
    for relative, receipt in ledger["preserved"].items():
        if custody_member(root, relative) != receipt:
            refuse("preserved recovery identity differs")


def custody_member(root, name):
    target = root / payload.relative(name)
    item = identity(target)
    if item["directory"]:
        payload.physical(target)
        item["files"] = {
            relative: payload.file_digest(target, relative)
            for relative in payload.inventory(target)
        }
    else:
        item["sha256"] = payload.file_digest(root, name)
    return item


def git_sentinel(root, name):
    project = payload.physical(root / payload.relative(name))
    git_dir = payload.physical(project / ".git")
    probe = lib.run(
        [
            "git",
            "-c",
            "core.fsmonitor=false",
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--no-renames",
        ],
        cwd=project,
        env={
            **{
                key: value
                for key, value in os.environ.items()
                if not key.startswith("GIT_")
            },
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
        },
        timeout=30,
    )
    if probe.returncode:
        refuse("protected fixture Git state is unobservable")
    return {
        "head": payload.file_digest(git_dir, "HEAD"),
        "index": payload.file_digest(git_dir, "index"),
        "status": payload.digest(probe.stdout.encode()),
        "files": inventory_entries(project, "fixture", ""),
    }


def verify_git_sentinels(root, ledger):
    for name, expected in ledger["git_sentinels"].items():
        if git_sentinel(root, name) != expected:
            refuse("protected fixture Git state drifted")


def snapshot(context):
    # Exclude only this Job's custody. Its own proof is tied to the external ledger.
    relative_custody = (
        f"{CUSTODY}/{context.job['job_id']}-{context.job['lease_generation']}"
    )
    entries = [
        row
        for row in context.inventory_entries()
        if row["relative_path"] != relative_custody
        and not row["relative_path"].startswith(relative_custody + "/")
    ]
    for relative in (".local/bin", ".local/lib/node_modules"):
        path = context.home / relative
        if path.is_symlink() or path.is_file():
            st = path.lstat()
            raw = (
                (b"aquarium-symlink/v1\0" + os.readlink(path).encode())
                if path.is_symlink()
                else path.read_bytes()
            )
            entries.append(
                {
                    "installation_scope": "mulgae-protected",
                    "relative_path": relative,
                    "sha256": payload.digest(raw),
                    "executable": bool(st.st_mode & 0o111)
                    if not path.is_symlink()
                    else False,
                }
            )
        elif path.exists():
            entries.extend(inventory_entries(path, "mulgae-protected", relative))
    return entries


def observe(context):
    path = shutil.which("mulgae")
    if path is None:
        return {"version": None}
    binary = Path(path).resolve(strict=True)
    pin = lib.sha256_file(binary)
    probe = lib.run([str(binary), "version", "--json"], timeout=30)
    result = payload.document(probe.stdout.encode())
    if (
        probe.returncode
        or result.get("name") != "mulgae"
        or lib.sha256_file(binary) != pin
    ):
        refuse("installed Mulgae version or executable identity is unavailable")
    tree = context.home / ".agents/skills/use-mulgae"
    return {
        "version": result.get("version"),
        "binary_sha256": pin,
        "skill_tree_sha256": lib.skill_tree_digest(context.checkout, tree),
    }


def installed_start(context):
    try:
        return observe(context)
    except (OSError, KeyError, TypeError, ValueError, lib.RecipeError):
        return {
            "version": None,
            "status": "unobserved",
            "reason": "installed_mulgae_identity_unavailable",
        }


def semver_rank(version):
    if not isinstance(version, str):
        refuse("live Mulgae version is unverified")
    match = re.fullmatch(
        r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
        r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
        r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
        version,
    )
    if match is None or any(
        item.isascii() and item.isdigit() and item.startswith("0") and len(item) > 1
        for item in (match[4] or "").split(".")
    ):
        refuse("live Mulgae version is not valid SemVer")
    return (*map(int, match.groups()[:3]), match[4] is None)


def already_upgraded(tools):
    try:
        return semver_rank(tools.get("version")) >= semver_rank(payload.NEW)
    except lib.RecipeError:
        return False


def prepare_payload(context, root, ledger, results, source, tag):
    data = context.inputs["mulgae_adoption"]
    if tag == "candidate":
        phase = read(results / "prepare.json")
        if phase["status"] != "verified":
            refuse("candidate payload requires a verified released baseline")
        expected = phase["tools"]
        info = data["target"]
    else:
        expected = read(results / "ready.json")["tools"]
        info = data["baseline"]
        if (
            not info
            or context.established_plugin_version()
            == context.dev_version.removeprefix("v")
        ):
            refuse(
                "previous payload is unavailable or would replace an upgraded installation"
            )
    name = f"scratch/{tag}-mulgae"
    destinations(root, (name,))
    verify_existing_owned(root, ledger, name)
    with io.BytesIO() as data_stream:
        payload.unpack_binary(
            source, info, data_stream, "" if tag == "candidate" else "baseline/"
        )
        live = installed_start(context)
        if already_upgraded(live) or (
            live.get("version") is not None
            and semver_rank(live["version"]) > semver_rank(payload.OLD)
        ):
            refuse("payload preparation would replace a newer installed Mulgae")
        if live != expected or live.get("status") == "unobserved":
            refuse("installed Mulgae identity changed after the verified observation")
        created = create_member(root, name, data_stream.getbuffer(), mode=0o700)
    adopt_created(root, ledger, created)
    emit(root / "ownership.json", ledger)
    print(json.dumps({"path": str(root / name), "sha256": info["binary_sha256"]}))


def guest_prerequisites(context):
    # Discovery only. The installed global inspector owns CLI/Desktop eligibility.
    home = context.home
    path = os.pathsep.join(
        entry
        for entry in os.environ.get("PATH", "").split(os.pathsep)
        if entry.startswith("/")
    )
    return {
        "path_candidates": {
            name: shutil.which(name, path=path) is not None
            for name in ("node", "npm", "hc", "grok")
        },
        "node_26_7_0_candidate": (
            home / ".nvm/versions/node/v26.7.0/bin/node"
        ).is_file(),
        "canonical_desktop_present": Path("/Applications/ZCode.app").is_dir(),
        "provider_account": "unobserved",
    }


def _active_host(context):
    return "agy" if getattr(context, "host", None) == "agy" else "codex"


def plugin_verified(context, profile_name):
    expected = next(
        component
        for component in context.profile(profile_name)["components"]
        if component["name"] == "aquarium-plugin"
    )
    version = expected["version"].removeprefix("v")
    if context.established_plugin_version() != version:
        return False
    host = _active_host(context)
    path = (
        context.installed_plugin_dir(version)
        if callable(getattr(context, "installed_plugin_dir", None))
        else lib.installed_plugin_dir(context.home, host, context.marketplace, version)
    )
    payload.physical(path)
    relative = "prior-artifact" if profile_name == "stable" else "artifact"
    agy_sealed = (
        lib.ensure_host_artifact(context.root, "agy", context.inputs) / "plugin"
        if profile_name != "stable"
        and host == "agy"
        and lib.has_sealed_host_artifact(context.root, "agy", context.inputs)
        else None
    )
    if agy_sealed is not None and agy_sealed.is_dir():
        sealed = agy_sealed
    else:
        sealed = context.root / relative / "plugins/aquarium"
    return (
        lib.skill_tree_digest(context.checkout, path / "skills")
        == expected["skill_tree"]["sha256"]
        and payload.inventory(path) == payload.inventory(sealed)
        and all(
            payload.read(path, name) == payload.read(sealed, name)
            for name in payload.inventory(sealed)
        )
    )


def installed_helper(context, skill, script, *arguments):
    version = context.dev_version.removeprefix("v")
    host = _active_host(context)
    directory = (
        context.installed_plugin_dir(version)
        if callable(getattr(context, "installed_plugin_dir", None))
        else lib.installed_plugin_dir(context.home, host, context.marketplace, version)
    )
    executable = payload.physical(
        directory / "skills" / skill / "scripts" / script, directory=False
    )
    return lib.run(
        [context.python, "-B", str(executable), *arguments], cwd=Path("/"), timeout=90
    )


def observe_candidate(context):
    data = context.inputs["mulgae_adoption"]
    tools = observe(context)
    home = context.home
    package = home / ".local/lib/node_modules/herdr-zcode"
    exact_package = (
        package.is_dir()
        and not package.is_symlink()
        and payload.inventory(package) == data["package_files"].keys()
        and all(
            payload.file_digest(package, name) == sha
            for name, sha in data["package_files"].items()
        )
    )
    plugin = plugin_verified(context, payload.PROFILE)
    global_tool = {}
    version_observed = False
    if plugin and exact_package:
        result = installed_helper(
            context,
            "dev-setup-global",
            "inspect_global_tools.py",
            "--component",
            "herdr-zcode",
        )
        if result.returncode == 0:
            report = payload.document(result.stdout.encode())
            if report.get("schema_version") in {
                "aquarium-dev-setup-global-inspection.v9",
                "aquarium-dev-setup-global-inspection.v10",
                "aquarium-dev-setup-global-inspection.v11",
                "aquarium-dev-setup-global-inspection.v12",
                "aquarium-dev-setup-global-inspection.v13",
            }:
                global_tool = report.get("tools", {}).get("herdr-zcode", {})
        result = installed_helper(
            context, "version", "inspect_versions.py", "--offline"
        )
        if result.returncode == 0:
            report = payload.document(result.stdout.encode())
            version_observed = (
                report.get("schema") == "aquarium-version-report/v1"
                and len(report.get("components", [])) == 19
                and any(
                    row.get("name") == "herdr-zcode"
                    and row["local"].get("status") == "observed"
                    and row["local"].get("version")
                    == payload.HERDR_TAG.removeprefix("v")
                    and row["latest"].get("status") == "not_requested"
                    for row in report["components"]
                )
            )
    cli = global_tool.get("cli", {})
    skill = global_tool.get("paired_skill", {})
    skill_ok = (
        skill.get("status") == "configured"
        and {row["path"]: row["sha256"] for row in skill["files"]}
        == payload.HERDR_SKILL
    )
    canonical = global_tool.get("selection_state") == "path_matches_canonical"
    verified = (
        plugin
        and exact_package
        and skill_ok
        and canonical
        and cli.get("status") == "installed"
        and cli.get("version") == payload.HERDR_TAG.removeprefix("v")
        and version_observed
        and tools
        == {
            "version": payload.NEW,
            "binary_sha256": data["target"]["binary_sha256"],
            "skill_tree_sha256": payload.RELEASES[payload.NEW][2],
        }
    )
    return {
        "tools": tools,
        "plugin": plugin,
        "package": exact_package,
        "skill": skill_ok,
        "herdr_zcode": global_tool,
        "offline_version_observed": version_observed,
        "status": "verified" if verified else "unobserved",
    }


def approved_marketplace(context, kind):
    target = lib.marketplace_dir(context.home, kind)
    if not os.path.lexists(target):
        return False
    payload.physical(target)
    identity_row = context.inputs["candidate" if kind == "artifact" else "prior"]
    owner = lib.read_owner_sidecar(context.home, kind)
    uses_legacy_prior = (
        kind == "prior-artifact"
        and callable(getattr(context, "uses_legacy_codex_prior", None))
        and context.uses_legacy_codex_prior()
    )
    if _active_host(context) == "agy" and not uses_legacy_prior:
        sealed_envelope = context.root / kind
        if (
            lib.tree_sha256_from_directory(sealed_envelope)
            != identity_row["artifact_tree_sha256"]
        ):
            return False
        if callable(getattr(context, "agy_source_dir", None)):
            expected_source = context.agy_source_dir(kind)
        else:
            host_pkg = (
                lib.ensure_host_artifact(context.root, "agy", context.inputs) / "plugin"
                if kind == "artifact"
                and lib.has_sealed_host_artifact(context.root, "agy", context.inputs)
                else None
            )
            expected_source = (
                host_pkg
                if host_pkg is not None and host_pkg.is_dir()
                else sealed_envelope / "plugins/aquarium"
            )
        if not expected_source.is_dir():
            return False
        expected_digest = lib.tree_sha256_from_directory(expected_source)
    else:
        expected_digest = identity_row["artifact_tree_sha256"]
    return (
        owner
        == {
            "schema": lib.OWNERSHIP_SCHEMA,
            "kind": kind,
            "job_id": context.job["job_id"],
            "artifact_tree_sha256": expected_digest,
        }
        and lib.tree_sha256_from_directory(target) == expected_digest
    )


def registration_snapshot(context):
    if _active_host(context) == "agy":
        agy_bin = getattr(context, "agy", "") or lib.optional_context_value(
            "AQUARIUM_GUEST_AGY"
        )
        installed_row = lib.installed_aquarium_agy(agy_bin) if agy_bin else None
        agy_dir = context.home / ".gemini/config"
        config_data: dict[str, object] = {}
        for name in ("config.json", "mcp_config.json"):
            if os.path.lexists(agy_dir / name):
                raw = payload.read(agy_dir, name)[0].decode()
                config_data[name] = json.loads(raw) if raw.strip() else None
        protected = json.dumps({"host": "agy", "config": config_data}, sort_keys=True)
        plugin_root = lib.agy_plugin_root(context.home)
        raw_source = (
            installed_row.get("source")
            if isinstance(installed_row, dict)
            and isinstance(installed_row.get("source"), str)
            and installed_row["source"].startswith("/")
            else None
        )
        if (
            raw_source is None
            and installed_row is not None
            and callable(getattr(context, "primary_host_registration", None))
        ):
            candidate_source = context.primary_host_registration()
            if isinstance(candidate_source, str) and candidate_source:
                raw_source = candidate_source
        source = (
            raw_source
            if raw_source is not None
            else str(plugin_root)
            if plugin_root.is_dir()
            else None
        )
        # Derive source_type and last_updated_sha256 from actual observed local
        # ownership sidecar and installed plugin manifest rather than fixed constants.
        source_type = None
        if isinstance(source, str) and source.startswith("/"):
            source_type = "local"
        observed_stamp: dict[str, object] = {}
        for kind in ("artifact", "prior-artifact"):
            sidecar = lib.read_owner_sidecar(context.home, kind)
            if sidecar is not None:
                observed_stamp[f"owner:{kind}"] = sidecar
        for manifest_rel in (
            ".antigravity-plugin/plugin.json",
            ".codex-plugin/plugin.json",
        ):
            manifest_path = plugin_root / manifest_rel
            if manifest_path.is_file() and not manifest_path.is_symlink():
                try:
                    observed_stamp[manifest_rel] = json.loads(
                        manifest_path.read_text(encoding="utf-8")
                    )
                except (OSError, UnicodeError, ValueError) as error:
                    raise lib.RecipeError(
                        f"installed AGY plugin manifest is unreadable ({manifest_rel}): {error}"
                    ) from error
        last_updated_digest = payload.digest(
            json.dumps(observed_stamp, sort_keys=True).encode()
        )
        return {
            "protected_sha256": payload.digest(protected.encode()),
            "source": source,
            "configured_source": source,
            "source_type": source_type,
            "last_updated_sha256": last_updated_digest,
            "plugin_enabled": installed_row is not None,
        }
    rows = lib.marketplace_registrations(context.codex, strict=True)
    selected = rows.pop(context.marketplace, None)
    if selected is not None and not isinstance(selected, str):
        raise lib.RecipeError("native marketplace registration identity is unverified")
    directory = context.home / ".codex"
    config = "config.toml"
    document = (
        tomllib.loads(payload.read(directory, config)[0].decode())
        if os.path.lexists(directory / config)
        else {}
    )
    plugin_id = f"aquarium@{context.marketplace}"
    marketplaces = document.get("marketplaces", {})
    plugins = document.get("plugins", {})
    row = marketplaces.pop(context.marketplace, {})
    plugin = plugins.get(plugin_id, {})
    enabled = plugin.pop("enabled", None)
    if not plugin:
        plugins.pop(plugin_id, None)
    source = row.pop("source", None)
    source_type = row.pop("source_type", None)
    updated = row.pop("last_updated", None)
    if row:
        marketplaces[context.marketplace] = row
    for name in ("marketplaces", "plugins"):
        if document.get(name) == {}:
            del document[name]
    protected = json.dumps(
        {"config": document, "native": rows},
        sort_keys=True,
        default=lambda value: {
            "toml_type": type(value).__name__,
            "value": value.isoformat(),
        },
    )
    return {
        "protected_sha256": payload.digest(protected.encode()),
        "source": selected,
        "configured_source": source,
        "source_type": source_type,
        "last_updated_sha256": payload.digest(str(updated).encode()),
        "plugin_enabled": enabled,
    }


def upgrade_violations(context, before, inventory, registration, kind):
    approved = approved_marketplace(context, kind)
    violations = lib.postcondition_violations(
        before["inventory"],
        inventory,
        lambda scope, path: allowed_upgrade(
            context, scope, path, kind if approved else None
        ),
    )
    previous = before["registration"]
    if registration != previous and (
        previous["protected_sha256"] != registration["protected_sha256"]
        or not approved
        or registration["source"] != str(lib.marketplace_dir(context.home, kind))
        or registration["configured_source"] != registration["source"]
        or registration["source_type"] != "local"
        or registration["plugin_enabled"] is not True
    ):
        violations.append(
            {
                "problem": "native marketplace readback or protected configuration differs"
            }
        )
    return violations


def allowed_upgrade(context, scope, path, marketplace_kind):
    host = _active_host(context)
    plugin_dir = f".codex/plugins/cache/{context.marketplace}/aquarium/"
    versions = {"0.1.24", context.dev_version.removeprefix("v")}
    if host == "codex":
        for version in versions:
            if path.startswith(plugin_dir + version + "/"):
                return True
    return (
        path in {".local/bin/mulgae", ".local/bin/herdr-zcode"}
        or path.startswith(
            (
                ".agents/skills/use-mulgae/",
                ".agents/skills/use-herdr-zcode/",
                ".local/lib/node_modules/herdr-zcode/",
            )
        )
        or marketplace_kind is not None
        and (
            path.startswith(f".aquarium-vm-marketplaces/{marketplace_kind}/")
            or path == f".aquarium-vm-marketplaces/{marketplace_kind}.owner.json"
            or (host == "agy" and path.startswith(".gemini/config/plugins/aquarium/"))
            or (host == "codex" and path == ".codex/config.toml")
        )
    )


def note_attempt(root, results, label, value):
    name = f"{label}-{uuid.uuid4().hex}.json"
    payload.physical(root / "receipts")
    copy = f"originals/{name}"
    emit(root / "receipts" / name, value, exclusive=True)
    destinations(results, (copy,))
    create_member(results, copy, payload.read(root, f"receipts/{name}")[0])
    return name


def required_cases(root, results, prepare, candidate, cleanup):
    index = {}
    for name in payload.CASES:
        path = root / "receipts" / f"case-{name}.json"
        case = (
            read(path)
            if path.is_file()
            else {
                "status": "unobserved",
                "reason": "original manual observation unavailable",
                "evidence_references": [],
            }
        )
        if name in {"released-baseline", "installed-discovery"}:
            if prepare.get("status") != "verified":
                case = {
                    "status": "unobserved",
                    "reason": "released upgrade transition unobserved",
                    "evidence_references": [],
                }
            elif (
                name == "installed-discovery" and candidate.get("status") != "verified"
            ):
                case = {
                    "status": "unobserved",
                    "reason": "exact candidate installation unobserved",
                    "evidence_references": [],
                }
        if name == "consumer-cleanup":
            status = cleanup["status"]
            outcome = (
                "pass"
                if status == "verified"
                else "fail"
                if status in {"rejected", "failed"}
                else "unobserved"
            )
            case = {
                "status": outcome,
                "reason": cleanup.get("reason"),
                "evidence_references": [f"{RESULTS}/consumer-cleanup.json"],
            }
        index[name] = case
    return index


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def recover_stage(results):
    journal = results / ".stage-pending"
    if not os.path.lexists(journal):
        return
    payload.physical(journal)
    expected = {f"{name}.partial" for name in STAGE_FILES}
    entries = {path.name for path in journal.iterdir()}
    if not expected <= entries or entries - expected - {".publish"}:
        refuse("staged evidence transaction is incomplete")
    marker = read(journal / "stage-evidence.json.partial")
    for name in STAGE_FILES[:-1]:
        if payload.file_digest(journal, f"{name}.partial") != payload.sha_pin(
            marker["files"][name]
        ):
            refuse("staged evidence transaction digest differs")
    manifest = read(journal / "case-evidence.manifest.json.partial")
    index = read(journal / "case-index.json.partial")
    archive = journal / "case-evidence.tar.partial"
    members = payload.verify_tar(archive, manifest)
    if (
        marker["status"] != "verified"
        or any(
            value["binding"] != marker["binding"] or value["status"] != "verified"
            for value in (manifest, index)
        )
        or any(
            row["sha256"] != marker["files"].get(name.removeprefix(RESULTS + "/"))
            for name, row in members.items()
            if "/originals/" not in name
        )
    ):
        refuse("staged evidence transaction bindings differ")
    # The commit marker is absent during the update. Retain the verified
    # pending bytes until the last name and directory entries are durable.
    marker_path = results / STAGE_FILES[-1]
    marker_path.unlink(missing_ok=True)
    sync_directory(results)
    for name in STAGE_FILES:
        copy = journal / ".publish"
        copy.unlink(missing_ok=True)
        raw = payload.read(journal, f"{name}.partial")[0]
        create_member(journal, ".publish", raw)
        with copy.open("rb") as stream:
            os.fsync(stream.fileno())
        copy.replace(results / name)
        sync_directory(results)
    done = results / ".stage-committed"
    journal.replace(done)
    sync_directory(results)
    shutil.rmtree(done)


def stage(context, root, results, *, final=False):
    # A process can die after commit and before removing its private journal.
    done = results / ".stage-committed"
    if os.path.lexists(done):
        payload.physical(done)
        shutil.rmtree(done)
    recover_stage(results)
    build = results / ".stage-building"
    if os.path.lexists(build):
        payload.physical(build)
        shutil.rmtree(build)
    build.mkdir(mode=0o700)
    prepare = (
        read(results / "prepare.json") if (results / "prepare.json").is_file() else {}
    )
    candidate = (
        read(results / "candidate.json")
        if (results / "candidate.json").is_file()
        else {}
    )
    cleanup = (
        read(results / "consumer-cleanup.json")
        if (results / "consumer-cleanup.json").is_file()
        else {"status": "not_run"}
    )
    index = {
        "binding": binding(context),
        "status": "verified",
        "cases": required_cases(root, results, prepare, candidate, cleanup),
    }
    pending_index = build / "case-index.json.partial"
    emit(pending_index, index)
    pending = build / "case-evidence.tar.partial"
    originals = results / "originals"
    names = [
        f"{RESULTS}/{name}"
        for name in (
            "ready.json",
            "prepare.json",
            "candidate.json",
            "consumer-cleanup.json",
            "inventories.json",
        )
        if (results / name).is_file()
    ]
    if originals.is_dir():
        names.extend(
            f"{RESULTS}/originals/{name}" for name in payload.inventory(originals)
        )
    # The archive helper reads source paths. Use the pending index and give it its final member name.
    pending_index_name = f"{RESULTS}/{build.name}/{pending_index.name}"
    manifest = lib.stage_evidence_archive(
        pending,
        context.root,
        [*names, pending_index_name],
        [*names, pending_index_name],
        aliases={pending_index_name: f"{RESULTS}/case-index.json"},
    )
    manifest.update(
        status="verified", binding=binding(context), sha256=lib.sha256_file(pending)
    )
    payload.verify_tar(pending, manifest)
    pm = build / "case-evidence.manifest.json.partial"
    emit(pm, manifest)
    marker_files = {
        name.removeprefix(RESULTS + "/").removesuffix(".partial"): lib.sha256_file(
            context.root / name
        )
        for name in names
        if "/originals/" not in name
    }
    marker_files.update(
        {
            "case-index.json": lib.sha256_file(pending_index),
            "case-evidence.tar": lib.sha256_file(pending),
            "case-evidence.manifest.json": lib.sha256_file(pm),
        }
    )
    marker = {
        "binding": binding(context),
        "status": "verified",
        "final": final,
        "files": marker_files,
    }
    emit(build / "stage-evidence.json.partial", marker)
    with pending.open("rb") as stream:
        os.fsync(stream.fileno())
    sync_directory(build)
    build.replace(results / ".stage-pending")
    sync_directory(results)
    recover_stage(results)
    return index


def latest_refusal(root):
    records = root / "receipts"
    payload.physical(records)
    return {
        name: payload.file_digest(records, name)
        for name in sorted(payload.inventory(records))
        if name.startswith("completion-refusal-")
    }


def finalization(context, root, ledger, results, *, renew=False):
    if not os.path.lexists(results / "result.json"):
        for name in (".stage-building", ".stage-committed"):
            path = results / name
            if os.path.lexists(path):
                payload.physical(path)
                shutil.rmtree(path)
        recover_stage(results)
    try:
        verify_custody(context, root, ledger)
    except (lib.RecipeError, ValueError, OSError, TypeError, KeyError) as error:
        note_attempt(
            root,
            results,
            "completion-refusal",
            {"binding": binding(context), "reason": str(error)},
        )
        raise
    result = results / "result.json"
    if result.exists():
        # Only the external admission can be renewed after a refusal.
        validate_final(context, results)
        admit(context, root, results, renew=renew)
        return
    prepare = read(results / "prepare.json")
    phase_default = {
        "binding": binding(context),
        "status": "not_run",
        "reason": prepare.get("reason", "admitted capture did not run"),
    }
    if not (results / "candidate.json").exists():
        emit(results / "candidate.json", phase_default, exclusive=True)
    cleanup = results / "consumer-cleanup.json"
    if not cleanup.exists():
        attempts = sorted(
            (root / "receipts").glob("consumer-cleanup-*.json"),
            key=lambda path: path.stat().st_mtime_ns,
        )
        value = {**phase_default, "consumer_cleanup": "unverified"}
        if attempts:
            attempt = attempts[-1]
            value.update(
                status="rejected",
                consumer_cleanup="failed",
                reason=read(attempt)["reason"],
                attempt={
                    "path": f"{RESULTS}/originals/{attempt.name}",
                    "sha256": lib.sha256_file(attempt),
                },
            )
        emit(cleanup, value, exclusive=True)
    index = stage(context, root, results, final=True)
    rows = [
        {
            "id": name,
            "status": row["status"],
            "evidence_references": row["evidence_references"],
        }
        for name, row in index["cases"].items()
    ]
    cleanup_state = read(cleanup)["consumer_cleanup"]
    statuses = {row["status"] for row in rows}
    candidate = read(results / "candidate.json")
    outcome = "fail" if "fail" in statuses else "incomplete"
    if (
        statuses == {"pass"}
        and cleanup_state == "verified"
        and candidate["status"] == "verified"
    ):
        outcome = "pass"
    completion = {
        "schema": "haepari.manual-result/v1",
        "job_id": context.job["job_id"],
        "profile_id": binding(context)["profile_id"],
        "profile_digest": binding(context)["profile_sha256"],
        "scenarios": rows,
    }
    template_path = results / "manual-complete-template.json"
    if template_path.exists():
        if read(template_path) != completion:
            refuse("preserve interrupted conflicting completion template")
    else:
        emit(template_path, completion, exclusive=True)
    output = {
        "schema": lib.RESULT_SCHEMA,
        "suite": SUITE,
        **binding(context),
        "consumer_cleanup": cleanup_state,
        "outcome": outcome,
        "case_statuses": {row["id"]: row["status"] for row in rows},
        "stage_sha256": lib.sha256_file(results / "stage-evidence.json"),
        "template_sha256": lib.sha256_file(results / "manual-complete-template.json"),
    }
    payload.verify_final_outputs(results, output)
    emit(result, output, exclusive=True)
    admit(context, root, results)


def admission_evidence(context, root, results, result):
    return {
        "binding": binding(context),
        "result_sha256": lib.sha256_file(results / "result.json"),
        "template_sha256": result["template_sha256"],
        "refusals": latest_refusal(root),
        "ledger_sha256": lib.sha256_file(root / "ownership.json"),
    }


def admit(context, root, results, *, renew=False):
    result = read(results / "result.json")
    path = root / "receipts/admission.json"
    evidence = admission_evidence(context, root, results, result)
    if path.exists() and not renew:
        prior = read(path)
        if all(prior.get(key) == value for key, value in evidence.items()):
            return
    new = {**evidence, "generation": uuid.uuid4().hex}
    emit(path.parent / f"admission-{new['generation']}.json", new, exclusive=True)
    emit(path, new)


def validate_final(context, results):
    if os.path.lexists(results / ".stage-pending"):
        refuse("staged evidence transaction has not settled")
    result = read(results / "result.json")
    if any(result.get(key) != value for key, value in binding(context).items()):
        refuse("final Mulgae evidence belongs to another Job")
    payload.verify_final_outputs(results, result)
    template = results / "manual-complete-template.json"
    if lib.sha256_file(template) != result["template_sha256"]:
        refuse("immutable completion template changed")
    return result, read(template)


def verify_completion(context, root, ledger, results):
    """Read back current custody and the immutable template without any write."""
    admission = read(root / "receipts/admission.json")
    generation = admission.get("generation")
    if (
        not isinstance(generation, str)
        or len(generation) != 32
        or any(ch not in "0123456789abcdef" for ch in generation)
        or read(root / "receipts" / f"admission-{generation}.json") != admission
    ):
        refuse("invalid completion admission generation")
    try:
        verify_custody(context, root, ledger)
        output, template = validate_final(context, results)
        current = admission_evidence(context, root, results, output)
        if admission != {**current, "generation": generation}:
            refuse("stale completion admission or newer refusal")
    except (lib.RecipeError, OSError, KeyError, ValueError, TypeError):
        print(
            json.dumps(
                {
                    "status": "refused",
                    "binding": binding(context),
                    "generation": generation,
                }
            )
        )
        return 2
    print(
        json.dumps(
            {
                "binding": binding(context),
                "admission": admission,
                "template": template,
                "status": "verified",
            }
        )
    )
    return 0


def request(root, fixture):
    return payload.document(payload.read(root, payload.relative(fixture))[0])


def destinations(root, names):
    """Preflight every existing ancestor before opening any destination."""
    payload.physical(root)
    for name in names:
        path = root
        parts = payload.relative(name).split("/")
        for part in parts[:-1]:
            path /= part
            if not os.path.lexists(path):
                break
            payload.physical(path)
        if os.path.lexists(root / name):
            refuse(f"refusing to adopt or overwrite a pre-existing path: {name}")


def create_member(root, name, data, *, mode=0o600):
    """Create exclusively, using a no-follow descriptor for every ancestor."""
    components = (*root.parts[1:], *payload.relative(name).split("/"))
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    created = []
    try:
        for index, component in enumerate(components[:-1]):
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            try:
                current = os.open(component, flags, dir_fd=fd)
            except FileNotFoundError:
                if index < len(root.parts) - 1:
                    raise
                os.mkdir(component, mode=0o700, dir_fd=fd)
                created.append(Path("/", *components[: index + 1]))
                current = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = current
        if data is None:
            os.mkdir(components[-1], mode=0o700, dir_fd=fd)
        else:
            out = os.open(
                components[-1],
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                mode,
                dir_fd=fd,
            )
            with os.fdopen(out, "wb") as stream:
                stream.write(data)
        return [*created, root / name]
    finally:
        os.close(fd)


def adopt_created(root, ledger, created, consumer=None):
    for path in created:
        name = path.relative_to(root).as_posix()
        ledger["entries"][name] = identity(path)
        ledger["creators"][name] = consumer


def verify_existing_owned(root, ledger, name):
    for parent in Path(name).parents:
        relative = parent.as_posix()
        if relative == ".":
            break
        if not os.path.lexists(root / relative):
            continue
        if ledger["entries"].get(relative) == identity(root / relative):
            continue
        if relative not in ledger["entries"] and any(
            relative.startswith(anchor + "/") and identity(root / anchor) == owned
            for anchor, owned in ledger.get("mutable", {}).items()
        ):
            continue
        refuse(f"disposable ancestor lacks its creation-time ownership: {relative}")


def register(root, ledger, phase, fixture):
    if phase == "register-owned":
        record = request(root, fixture)
        required = {"path", "consumer", "source"}
        if (
            not required <= record.keys() <= required | {"mutable"}
            or type(record.get("mutable", False)) is not bool
        ):
            refuse("ownership requires a path, registered consumer and optional source")
        name = payload.relative(record["path"])
        if name.split("/")[0] not in WORK or "/" not in name:
            refuse("owned path must be under a disposable work root")
        consumer = record["consumer"]
        if consumer is not None and (
            consumer not in ledger["consumers"]
            or ledger["consumers"][consumer].get("settlement")
        ):
            refuse("ownership requires a registered, active consumer")
        destinations(root, (name,))
        verify_existing_owned(root, ledger, name)
        source = record["source"]
        if record.get("mutable") and source is not None:
            refuse(
                "mutable disposable ownership requires a newly created empty directory"
            )
        if source is not None:
            source = payload.relative(source)
            if not source.startswith("recovery/"):
                refuse("owned fixtures require an original external recovery source")
            origin = root / source
            if origin.is_dir():
                prepared = [(name, None, False)]
                for target in sorted(physical_tree(origin)):
                    raw, executable = (
                        (None, False)
                        if target.is_dir()
                        else payload.read(origin, target.relative_to(origin).as_posix())
                    )
                    prepared.append(
                        (
                            f"{name}/{target.relative_to(origin).as_posix()}",
                            raw,
                            executable,
                        )
                    )
            else:
                raw, executable = payload.read(root, source)
                prepared = [(name, raw, executable)]
        else:
            prepared = [(name, None, False)]
        for target, raw, executable in prepared:
            created = create_member(
                root, target, raw, mode=0o700 if executable else 0o600
            )
            adopt_created(root, ledger, created, consumer or "harness")
            if record.get("mutable"):
                ledger.setdefault("mutable", {})[name] = ledger["entries"][name]
            emit(root / "ownership.json", ledger)
        return
    else:
        record = request(root, fixture)
        name = payload.relative(record["name"])
        if "/" in name:
            refuse("invalid consumer name")
        if phase == "register-consumer":
            identifiers = {
                "name",
                "session_id",
                "run_id",
                "invocation_id",
                "installation_id",
                "lock_id",
                "request_id",
                "grant_id",
            }
            if (
                name in ledger["consumers"]
                or record.keys()
                != identifiers | {"pids", "generation", "controller_pid"}
                or not all(
                    isinstance(record[key], str) and record[key] for key in identifiers
                )
                or type(record["generation"]) is not int
                or record["generation"] < 1
                or not isinstance(record["pids"], list)
                or not record["pids"]
                or not all(type(pid) is int and pid > 1 for pid in record["pids"])
            ):
                refuse("invalid or duplicate consumer registration")
            controller = controller_process(record["controller_pid"])
            if controller is None or not re.search(
                r"(?:^|/)haepari\s+daemon\s+run(?:\s|$)", controller[1]
            ):
                refuse("isolated Haepari controller is not observable at registration")
            ledger["consumers"][name] = {**record, "controller_start": controller[0]}
        else:
            consumer = ledger["consumers"].get(name)
            if not consumer or "settlement" in consumer:
                refuse("consumer settlement receipt differs")
            native_settlement(root, consumer, record)
            emit(root / "receipts" / f"{name}-settlement.json", record, exclusive=True)
            consumer["settlement"] = record
    emit(root / "ownership.json", ledger)


def run(context, phase, fixture=None):
    results, source = prevalidate(context, phase)
    bind = binding(context)
    if phase == "ready":
        root, _ = custody(context, create=True)
        emit(
            results / "ready.json",
            {
                "binding": bind,
                "status": "verified",
                "inventory": snapshot(context),
                "registration": registration_snapshot(context),
                "tools": installed_start(context),
                "prerequisites": guest_prerequisites(context),
                "custody": root.name,
                "checkout_paths": sorted(
                    path.relative_to(context.root / "checkout").as_posix()
                    for path in physical_tree(context.root / "checkout")
                )
                if (context.root / "checkout").is_dir()
                else [],
            },
            exclusive=True,
        )
        return 0
    root, ledger = custody(context)
    existing_inventory = results / "inventories.json"
    if os.path.lexists(existing_inventory):
        aggregate = read(existing_inventory)
        if aggregate.get(
            "schema"
        ) != "aquarium.vm-suite-inventories/v1" or not isinstance(
            aggregate.get("inventories"), dict
        ):
            refuse("preserve invalid inventory history")
    if phase == "verify-completion":
        return verify_completion(context, root, ledger, results)
    if phase != "complete-template" and (results / "result.json").exists():
        refuse("preserve the finalized suite evidence")
    if phase in {"prepare", "candidate", "consumer-cleanup"} and os.path.lexists(
        results / f"{phase}.json"
    ):
        refuse("preserve the original phase receipt")
    if phase == "prepare":
        tools = installed_start(context)
        baseline_info = context.inputs["mulgae_adoption"].get("baseline")
        expected_version = payload.OLD if baseline_info is not None else payload.NEW
        expected = {
            "version": expected_version,
            "binary_sha256": context.inputs["mulgae_adoption"][
                "baseline_binary_sha256"
            ],
            "skill_tree_sha256": payload.RELEASES[expected_version][2],
        }
        status = (
            "verified"
            if tools == expected and plugin_verified(context, "stable")
            else "unobserved"
        )
        retained = (
            baseline_info is not None and already_upgraded(tools)
        ) or context.established_plugin_version() == context.dev_version.removeprefix(
            "v"
        )
        reason = (
            None
            if status == "verified"
            else "already-upgraded transition"
            if retained
            else "verified released baseline unavailable"
        )
        inventory = snapshot(context)
        registration = registration_snapshot(context)
        starting = read(results / "ready.json")
        if upgrade_violations(
            context, starting, inventory, registration, "prior-artifact"
        ):
            status, retained, reason = (
                "unobserved",
                False,
                "protected state drifted during preparation",
            )
        emit(
            results / "prepare.json",
            {
                "binding": bind,
                "status": status,
                "tools": tools,
                "retained_only": retained,
                "inventory": inventory,
                "registration": registration,
                "reason": reason,
            },
            exclusive=True,
        )
        inventory_receipt(context, results, "prepare", "stable", inventory)
        return 0
    if phase == "record-git-sentinel":
        name = payload.relative(fixture)
        if not name.startswith("fixtures/") or name in ledger["git_sentinels"]:
            refuse("invalid or already recorded fixture sentinel")
        if name not in ledger["creators"] or ledger["entries"].get(name) != identity(
            root / name
        ):
            refuse("Git sentinel must have a creation-bound fixture")
        ledger["git_sentinels"][name] = git_sentinel(root, name)
        emit(root / "ownership.json", ledger)
        return 0
    if phase == "stage-evidence":
        stage(context, root, results)
        return 0
    if phase == "complete-template":
        if fixture not in {None, "renew-admission"}:
            refuse("invalid completion admission selection")
        finalization(context, root, ledger, results, renew=fixture == "renew-admission")
        return 0
    if phase == "prepare-payload":
        tag = fixture or "candidate"
        if tag not in {"candidate", "baseline"}:
            refuse("unknown Mulgae executable selection")
        prepare_payload(context, root, ledger, results, source, tag)
        return 0
    prepare = read(results / "prepare.json")
    if prepare.get("status") != "verified" and not prepare.get("retained_only"):
        refuse("original released baseline or retained-only disposition required")
    if phase == "candidate":
        verify_git_sentinels(root, ledger)
        observed = observe_candidate(context)
        inventory = snapshot(context)
        registration = registration_snapshot(context)
        gaps = upgrade_violations(context, prepare, inventory, registration, "artifact")
        if gaps:
            observed.update(
                status="unobserved",
                reason="protected configuration or Git state differs",
                violations=gaps,
            )
        emit(
            results / "candidate.json",
            {
                "binding": bind,
                **observed,
                "inventory": inventory,
                "registration": registration,
            },
            exclusive=True,
        )
        inventory_receipt(context, results, "candidate", payload.PROFILE, inventory)
    elif phase == "consumer-cleanup":
        candidate = read(results / "candidate.json")
        if (results / "consumer-cleanup.json").exists():
            refuse("preserve original cleanup receipt")
        try:
            observed = observe_candidate(context)
            if candidate["status"] != "verified" or any(
                candidate.get(key) != value for key, value in observed.items()
            ):
                refuse("retained upgrade was not verified or has drifted")
            inventory = snapshot(context)
            if (
                lib.postcondition_violations(
                    candidate["inventory"], inventory, lambda *_: False
                )
                or registration_snapshot(context) != candidate["registration"]
            ):
                refuse("protected state drifted after the candidate capture")
            cleanup_custody(root, ledger)
            inventory = snapshot(context)
            if (
                lib.postcondition_violations(
                    candidate["inventory"], inventory, lambda *_: False
                )
                or registration_snapshot(context) != candidate["registration"]
            ):
                refuse("protected state drifted during consumer cleanup")
            remaining = scan_work(root)
            if remaining:
                refuse("disposable work reappeared after cleanup")
        except (OSError, lib.RecipeError) as error:
            note_attempt(
                root,
                results,
                "consumer-cleanup",
                {
                    "binding": bind,
                    "reason": str(error),
                    "status": "rejected",
                    "consumer_cleanup": "failed",
                },
            )
            raise
        receipt = {
            "binding": bind,
            "status": "verified",
            "consumer_cleanup": "verified",
            "cleanup_policy": "retain-upgraded",
            "inventory": inventory,
            "candidate_sha256": lib.sha256_file(results / "candidate.json"),
            "ledger_sha256": lib.sha256_file(root / "ownership.json"),
            "protected_inventory_sha256": payload.digest(payload.canonical(inventory)),
            "settlement_sha256": payload.digest(payload.canonical(ledger["consumers"])),
            "post_custody_inventory_sha256": payload.digest(
                payload.canonical(remaining)
            ),
            "remaining_disposable": sorted(remaining),
        }
        inventory_receipt(
            context, results, "consumer-cleanup", payload.PROFILE, inventory
        )
        emit(results / "consumer-cleanup.json", receipt, exclusive=True)
    elif phase in {"register-owned", "register-consumer", "settle-consumer"}:
        register(root, ledger, phase, fixture)
    elif phase == "preserve-path":
        name = payload.relative(fixture)
        if name.split("/")[0] not in {*WORK, "recovery"} or name in ledger["preserved"]:
            refuse("invalid or already registered recovery custody path")
        ledger["preserved"][name] = custody_member(root, name)
        emit(root / "ownership.json", ledger)
    elif phase == "record-case":
        record_case(root, results, fixture)
    return 0


def inventory_receipt(context, results, phase, profile, inventory):
    path = results / "inventories.json"
    data = (
        read(path)
        if path.exists()
        else {"schema": "aquarium.vm-suite-inventories/v1", "inventories": {}}
    )
    if data.get("schema") != "aquarium.vm-suite-inventories/v1" or not isinstance(
        data.get("inventories"), dict
    ):
        refuse("preserve invalid inventory history")
    if phase in data["inventories"]:
        refuse("preserve original phase inventory")
    data["inventories"][phase] = {
        "schema": lib.INVENTORY_SCHEMA,
        "phase": phase,
        "entries": inventory,
        "profile_digest": context.profile_digest(profile),
        "recipe_digest": lib.sha256_file(Path(__file__)),
    }
    emit(path, data)


def record_case(root, results, fixture):
    record = request(root, fixture)
    name = record.get("id")
    outcome = record.get("status")
    if (
        name not in payload.CASES
        or name == "consumer-cleanup"
        or outcome not in {"pass", "fail", "unobserved"}
        or not isinstance(record.get("reason"), str)
        or record.keys() != {"id", "status", "reason", "originals"}
        or not isinstance(record["originals"], list)
        or outcome != "unobserved"
        and not record["originals"]
    ):
        refuse("invalid original case disposition")
    receipt = root / "receipts" / f"case-{name}.json"
    if os.path.lexists(receipt):
        refuse("preserve original manual case receipt")
    payload.physical(receipt.parent)
    prepared = {
        f"originals/{name}/{payload.relative(relative)}": payload.read(root, relative)[
            0
        ]
        for relative in record["originals"]
    }
    if len(prepared) != len(record["originals"]):
        refuse("duplicate original case evidence")
    destinations(results, prepared)
    references = []
    for relative, raw in prepared.items():
        create_member(results, relative, raw)
        references.append(f"{RESULTS}/{relative}")
    emit(
        receipt,
        {
            "status": outcome,
            "reason": record["reason"],
            "evidence_references": references,
        },
        exclusive=True,
    )
