"""Exact release inputs shared by the Mulgae adoption host and guest."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import stat
import subprocess
import tarfile
from pathlib import Path

SUITE = "mulgae-adoption"
PROFILE = "mulgae-candidate"
PAYLOAD = "dependencies/mulgae-adoption"
BINARY = "mulgae-darwin-arm64.gz"
MODULE = "github.com/irootkernel/mulgae"
OLD = "v0.1.27"
NEW = "v0.1.28"
RELEASES = {
    OLD: (
        "c611e2ba16d0f0e873e948b2251f5bc5bda84cad",
        "01a202819ec58cf1adbb4d88dcf92ab0bc85d446",
        "a3d11762fa5f1069df60cd64ef9cf2efd538e8e1ebd1b60e61a717c7e4697085",
    ),
    NEW: (
        "6f2b3d5568e6654f8d734320334d35233eba3e0d",
        "7a3f7dbd262f8c0c5e567bd02668f20b6517f268",
        "365a93a6cbb6fd8bd54533efaf9de3ebedb9d076955dac39e6aa60fdd3489f47",
    ),
}
SKILL = {
    "SKILL.md",
    *(
        "references/" + name + ".md"
        for name in ("authoring", "legacy", "lifecycle", "recovery", "verified-reads")
    ),
}
HERDR_TAG = "v0.2.0"
HERDR_COMMIT = "d10f50e1843674462dc1fefdb4de184b800af92c"
HERDR_ARCHIVE = "herdr-zcode-0.2.0.tgz"
HERDR_ARCHIVE_SIZE = 62933
HERDR_ARCHIVE_SHA = "9bca9ae6132e26b43c31c3329c287f98b375ee9905aca32eddb0521c21e53511"
HERDR_SUMS_SHA = "9bd94319827a015439b16d47437c76a6ba97e860a74e7c51774fdc232a140676"
HERDR_SKILL_COMMIT = "cb623084638b1e7f51fa08cdbf37f1c46838d217"
HERDR_SKILL = {
    "SKILL.md": "f764400b83555eac9b883f5bd24c25ab64303a007da30b72b18ffa55aea3d653",
    "references/herdr-core.md": "82e59c37dea243dab7cf8e3a0c9ca2740335c0aae7fc05d4e896053a20ea085a",
}
CORPUS_SHA = "5f20e981585db86a1a1a8b5fb31cfd6f5c4d22aa43940d69f96b0dec345b8ed9"
CORPUS_CASES = {
    "retired-kimi": "f82ef3f338e47f5f7676c44b9fe5706c30fad465c15c2c0234b09bdcf7c5adc1",
    "composite-mixed-v1": "c2140381f8d7678ae9b02267cdc4d2a35a673a6b4e65db7c3649f09eaefe0b13",
    "ordinary-v2": "5068be8cd3c450aad0f9b6c96f364cb7829a750975cd38d144af12d08177cc6c",
}
CASES = (
    "released-baseline",
    "installed-discovery",
    "herdr-zcode-installation",
    "retired-provider-migration",
    "provider-prerequisites",
    "native-lock-exclusions",
    "native-input",
    "native-results",
    "completion-review",
    "failure-recovery",
    "consumer-cleanup",
)
OUTPUTS = (
    "ready.json",
    "prepare.json",
    "candidate.json",
    "inventories.json",
    "consumer-cleanup.json",
    "case-index.json",
    "case-evidence.tar",
    "case-evidence.manifest.json",
    "stage-evidence.json",
    "result.json",
)


def sha_pin(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("invalid SHA-256 pin")
    return value


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def document(raw):
    def pairs(items):
        result = dict(items)
        if len(result) != len(items):
            raise ValueError("duplicate JSON key")
        return result

    def invalid(_):
        raise ValueError("non-finite JSON constant")

    value = json.loads(
        raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid
    )
    if not isinstance(value, dict):
        raise TypeError("expected a JSON object")
    return value


def relative(value):
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or any(ord(c) < 32 for c in value)
    ):
        raise ValueError("unsafe relative path")
    if any(part in {"", ".", ".."} for part in value.split("/")):
        raise ValueError("unsafe relative path")
    return value


def physical(raw, *, directory=True):
    spelling = os.fspath(raw)
    if not spelling.startswith("/") or spelling == "/":
        raise ValueError("input requires a physical absolute path")
    parts = relative(spelling[1:]).split("/")
    current = Path("/")
    for index, part in enumerate(parts):
        current /= part
        mode = current.lstat().st_mode
        valid = stat.S_ISDIR if directory or index < len(parts) - 1 else stat.S_ISREG
        if not valid(mode):
            raise ValueError("unsafe linked or nonregular input path")
    return current


def inventory(root):
    result = set()
    directories = []
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        relative(name)
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            directories.append(name)
        elif stat.S_ISREG(mode):
            result.add(name)
        else:
            raise ValueError("unsafe payload entry")
    if any(
        not any(name.startswith(directory + "/") for name in result)
        for directory in directories
    ):
        raise ValueError("unexpected empty payload directory")
    return result


def read(root, name):
    """Open every component without following links, including source ancestors."""
    parts = (*root.parts[1:], *relative(name).split("/"))
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            child = os.open(
                part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd
            )
            os.close(fd)
            fd = child
        child = os.open(
            parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
        )
        with os.fdopen(child, "rb") as stream:
            mode = os.fstat(stream.fileno()).st_mode
            if not stat.S_ISREG(mode):
                raise ValueError("unsafe payload member")
            return stream.read(), bool(mode & 0o111)
    finally:
        os.close(fd)


def file_digest(root, name):
    return digest(read(root, name)[0])


def skill_digest(root, prefix, names):
    hashed = hashlib.sha256(b"aquarium-skill-tree-sha256/v1\0")
    for name in sorted(names):
        raw, executable = read(root, f"{prefix}/{name}")
        hashed.update(f"{name}\t{int(executable)}\t{digest(raw)}\n".encode())
    return hashed.hexdigest()


def corpus(root):
    raw, _ = read(root, "historical/corpus.json")
    if digest(raw) != sha_pin(CORPUS_SHA):
        raise ValueError("Mulgae historical index differs")
    selected = {}
    for case in document(raw)["cases"]:
        name = case["id"]
        if name not in CORPUS_CASES:
            continue
        if name in selected or digest(canonical(case)) != sha_pin(CORPUS_CASES[name]):
            raise ValueError("Mulgae historical case differs")
        seen = set()
        for row in case["files"]:
            logical = relative(row["path"])
            pin = sha_pin(row["sha256"].removeprefix("sha256:"))
            if logical in seen or row["data"] != f"bytes/{pin}":
                raise ValueError("unsafe historical case inventory")
            seen.add(logical)
            member, _ = read(root, f"historical/{row['data']}")
            if digest(member) != pin or len(member) != row["byte_length"]:
                raise ValueError("historical case bytes differ")
        selected[name] = case
    if selected.keys() != CORPUS_CASES.keys():
        raise ValueError("Mulgae historical case is missing")
    return selected


def provenance(root, tag, prefix=""):
    value = document(read(root, prefix + "provenance.json")[0])
    commit, skill_tree, skill_sha = RELEASES[tag]
    pins = {
        "mulgae_tag": tag,
        "mulgae_tag_commit": commit,
        "mulgae_module": MODULE,
        "platform": "darwin-arm64",
        "mulgae_skill_git_tree": skill_tree,
        "mulgae_skill_tree_sha256": sha_pin(skill_sha),
    }
    if tag == NEW:
        pins.update(herdr_zcode_tag=HERDR_TAG, herdr_zcode_tag_commit=HERDR_COMMIT)
    if value.keys() != pins.keys() | {
        "mulgae_module_sum",
        "go_version",
        "binary_gzip_sha256",
        "binary_sha256",
        "binary_size",
    } or any(value[k] != v for k, v in pins.items()):
        raise ValueError("Mulgae release provenance differs")
    go = re.fullmatch(r"go(\d+)\.(\d+)\.(\d+)", value["go_version"])
    if not go or tuple(map(int, go.groups())) < (1, 27, 1):
        raise ValueError("Mulgae build requires Go 1.27.1 or later")
    if not re.fullmatch(r"h1:[A-Za-z0-9+/]{43}=", value["mulgae_module_sum"]):
        raise ValueError("invalid Go module checksum")
    sha_pin(value["binary_gzip_sha256"])
    sha_pin(value["binary_sha256"])
    if type(value["binary_size"]) is not int or value["binary_size"] <= 0:
        raise ValueError("invalid Mulgae binary size")
    if skill_digest(root, prefix + "skills/use-mulgae", SKILL) != skill_sha:
        raise ValueError("Mulgae paired skill differs from its release")
    return value


def unpack_binary(root, value, destination, prefix=""):
    """Check the compressed and raw identities before exposing an executable."""
    import io

    raw, _ = read(root, prefix + BINARY)
    if digest(raw) != value["binary_gzip_sha256"]:
        raise ValueError("compressed Mulgae binary differs")
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as archive:
        head = archive.read(8)
        if head != bytes.fromhex("cffaedfe0c000001"):
            raise ValueError("Mulgae binary is not native arm64 Mach-O")
        hashed = hashlib.sha256(head)
        size = len(head)
        destination.write(head)
        while chunk := archive.read(
            min(1 << 20, max(1, value["binary_size"] - size + 1))
        ):
            size += len(chunk)
            if size > value["binary_size"]:
                raise ValueError("Mulgae binary exceeds its declared size")
            hashed.update(chunk)
            destination.write(chunk)
    if size != value["binary_size"] or hashed.hexdigest() != value["binary_sha256"]:
        raise ValueError("decompressed Mulgae binary differs")


def verify_go_build(path, value):
    probe = subprocess.run(
        ["go", "version", "-m", str(path)],
        env={**os.environ, "GOTOOLCHAIN": "local", "GOWORK": "off"},
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    lines = probe.stdout.splitlines()
    rows = [line.split() for line in lines[1:] if line.strip()]
    required = {
        ("path",): [MODULE],
        ("mod",): [MODULE, value["mulgae_tag"], value["mulgae_module_sum"]],
        ("build", "GOOS"): ["GOOS=darwin"],
        ("build", "GOARCH"): ["GOARCH=arm64"],
    }
    actual = {key: [] for key in required}
    for kind, *fields in rows:
        if (kind,) in actual:
            actual[(kind,)].append(fields)
        elif kind == "build" and fields and (kind, fields[0].split("=")[0]) in actual:
            actual[(kind, fields[0].split("=")[0])].append(fields)
    if (
        not lines
        or lines[0] != f"{path}: {value['go_version']}"
        or actual != {key: [value] for key, value in required.items()}
    ):
        raise ValueError("Mulgae executable Go build provenance differs")


def herdr_package(root):
    import io

    raw, _ = read(root, HERDR_ARCHIVE)
    sums, _ = read(root, "SHA256SUMS")
    if (
        len(raw) != HERDR_ARCHIVE_SIZE
        or digest(raw) != sha_pin(HERDR_ARCHIVE_SHA)
        or digest(sums) != sha_pin(HERDR_SUMS_SHA)
        or sums != f"{HERDR_ARCHIVE_SHA}  {HERDR_ARCHIVE}\n".encode()
    ):
        raise ValueError("herdr-zcode official archive or checksum differs")
    files = {}
    seen = set()
    spellings = {}
    regular = set()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for item in archive:
            name = relative(item.name)
            alias = name.casefold()
            if (
                alias in seen
                or not name.startswith("package/")
                or not (item.isfile() or item.isdir())
            ):
                raise ValueError("unsafe herdr-zcode archive inventory")
            parts = name.split("/")
            parents = {"/".join(parts[:index]) for index in range(1, len(parts))}
            if regular & parents or item.isfile() and name in spellings.values():
                raise ValueError("unsafe herdr-zcode archive inventory")
            for path in (*parents, name):
                if spellings.setdefault(path.casefold(), path) != path:
                    raise ValueError("unsafe herdr-zcode archive inventory")
            seen.add(alias)
            if item.isfile():
                regular.add(name)
                with archive.extractfile(item) as stream:
                    files[name.removeprefix("package/")] = digest(stream.read())
        if "package.json" not in files:
            raise ValueError("missing herdr-zcode package metadata")
        meta = document(archive.extractfile("package/package.json").read())
    scripts = meta.get("scripts", {})
    engines = meta.get("engines")
    if (
        meta.get("name") != "herdr-zcode"
        or meta.get("version") != "0.2.0"
        or meta.get("private") is not True
        or meta.get("license") != "UNLICENSED"
        or meta.get("bin") != {"herdr-zcode": "bin/herdr-zcode"}
        or not isinstance(engines, dict)
        or engines.get("node") != ">=20"
        or any(
            meta.get(key)
            for key in (
                "dependencies",
                "optionalDependencies",
                "peerDependencies",
                "bundledDependencies",
                "bundleDependencies",
            )
        )
        or not isinstance(scripts, dict)
        or set(scripts) & {"preinstall", "install", "postinstall", "prepare"}
        or "bin/herdr-zcode" not in files
    ):
        raise ValueError("unsupported herdr-zcode npm package")
    return files


def verify_tar(archive, manifest, collected=None):
    members = manifest["members"]
    if (
        manifest["archive"] != "case-evidence.tar"
        or manifest["schema"] != "aquarium.vm-evidence-archive/v1"
        or manifest["algorithm"] != "sha256"
        or manifest["archive_present"] is not True
        or manifest["missing_required"]
        or digest(archive.read_bytes()) != sha_pin(manifest["sha256"])
    ):
        raise ValueError("Mulgae evidence archive binding differs")
    rows = {}
    folded = set()
    prefix = f"results/{SUITE}/"
    for row in members:
        name = relative(row["path"])
        sha_pin(row["sha256"])
        if (
            not name.startswith(prefix)
            or name.casefold() in folded
            or type(row["size"]) is not int
            or row["size"] < 0
        ):
            raise ValueError("unsafe evidence archive member")
        rows[name] = row
        folded.add(name.casefold())
    if set(manifest["required"]) != rows.keys():
        raise ValueError("Mulgae scoped evidence inventory differs")
    seen = set()
    with tarfile.open(archive, "r:") as stream:
        for member in stream:
            row = rows.get(member.name)
            if (
                not row
                or not member.isfile()
                or member.name in seen
                or member.size != row["size"]
            ):
                raise ValueError("unexpected Mulgae tar member")
            raw = stream.extractfile(member).read()
            if len(raw) != row["size"] or digest(raw) != row["sha256"]:
                raise ValueError("Mulgae tar member bytes differ")
            if (
                collected is not None
                and "/originals/" not in member.name
                and raw != read(collected, member.name.removeprefix(prefix))[0]
            ):
                raise ValueError("archived and collected Mulgae receipts differ")
            seen.add(member.name)
    if seen != rows.keys():
        raise ValueError("Mulgae tar members are missing")
    return rows


def verify_final_outputs(root, result):
    """Verify the exact Mulgae receipts after native collection or before submit."""
    keys = ("job", "candidate", "profile_id", "profile_sha256")
    bind = {key: result[key] for key in keys}
    stage = document(read(root, "stage-evidence.json")[0])
    if (
        result["schema"] != "aquarium.vm-suite-result/v1"
        or result["suite"] != SUITE
        or stage.get("status") != "verified"
        or stage.get("binding") != bind
        or stage.get("final") is not True
        or file_digest(root, "stage-evidence.json") != sha_pin(result["stage_sha256"])
        or stage["files"].keys()
        != (set(OUTPUTS) - {"result.json", "stage-evidence.json"})
    ):
        raise ValueError("final Mulgae evidence is stale or unbound")
    for name, pin in stage["files"].items():
        if file_digest(root, name) != sha_pin(pin):
            raise ValueError("collected Mulgae evidence differs from final staging")
    manifest = document(read(root, "case-evidence.manifest.json")[0])
    index = document(read(root, "case-index.json")[0])
    for value in (manifest, index):
        if value.get("status") != "verified" or value.get("binding") != bind:
            raise ValueError("Mulgae evidence index or manifest binding differs")
    rows = verify_tar(root / "case-evidence.tar", manifest, root)
    prefix = f"results/{SUITE}/"
    if (
        not {
            prefix + name
            for name in (
                "ready.json",
                "prepare.json",
                "candidate.json",
                "inventories.json",
                "consumer-cleanup.json",
                "case-index.json",
            )
        }
        <= rows.keys()
    ):
        raise ValueError("Mulgae archive lacks final dispositions")
    if index["cases"].keys() != set(CASES):
        raise ValueError("Mulgae scenario set differs")
    statuses = {}
    for name, entry in index["cases"].items():
        status = entry["status"]
        references = entry["evidence_references"]
        if (
            status not in {"pass", "fail", "unobserved"}
            or not isinstance(references, list)
            or any(ref not in rows for ref in references)
            or status != "unobserved"
            and not references
        ):
            raise ValueError("Mulgae scenario observation is unbound")
        statuses[name] = status
    if statuses != result["case_statuses"]:
        raise ValueError("Mulgae scenario dispositions differ")
    candidate = document(read(root, "candidate.json")[0])
    cleanup = document(read(root, "consumer-cleanup.json")[0])
    allowed = {"verified", "not_run", "unobserved", "rejected", "failed"}
    for value in (candidate, cleanup):
        status = value["status"]
        if value.get("binding") != bind or status not in allowed:
            raise ValueError("Mulgae phase receipt differs")
        if status in {"rejected", "failed"}:
            attempt = value["attempt"]
            if rows[attempt["path"]]["sha256"] != sha_pin(attempt["sha256"]):
                raise ValueError("Mulgae original refusal receipt differs")
    consumer = cleanup["consumer_cleanup"]
    expected = {
        "verified": ("verified", "pass"),
        "not_run": ("unverified", "unobserved"),
        "unobserved": ("unverified", "unobserved"),
        "rejected": ("failed", "fail"),
        "failed": ("failed", "fail"),
    }
    if (consumer, statuses["consumer-cleanup"]) != expected[
        cleanup["status"]
    ] or consumer != result["consumer_cleanup"]:
        raise ValueError("Mulgae consumer cleanup disposition differs")
    if cleanup["status"] == "verified" and (
        candidate["status"] != "verified"
        or cleanup.get("cleanup_policy") != "retain-upgraded"
        or cleanup.get("candidate_sha256") != stage["files"]["candidate.json"]
        or cleanup.get("remaining_disposable") != []
    ):
        raise ValueError("retained Mulgae installation receipt differs")
    outcome = "fail" if "fail" in statuses.values() else "incomplete"
    if (
        set(statuses.values()) == {"pass"}
        and consumer == "verified"
        and candidate["status"] == "verified"
    ):
        outcome = "pass"
    if result["outcome"] != outcome:
        raise ValueError("Mulgae suite outcome differs from observed evidence")
    return outcome
