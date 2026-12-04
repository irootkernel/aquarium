"""Execute manually authorized, guest-only upgrade and startup acceptance."""

from __future__ import annotations

import sys
import tempfile

sys.dont_write_bytecode = True

import argparse
import base64
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import stat
import subprocess
from pathlib import Path
from types import SimpleNamespace

HOST_MANIFEST_PATHS = (
    ".antigravity-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".zcode-plugin/plugin.json",
)

REQUEST_SCHEMA = "aquarium.vm-acceptance-request/v1"
PROCEDURES = tuple(
    f"aquarium-{name}-v2.yaml"
    for name in ("task", "goal", "validation", "design", "war-room")
)
SCOPED_PROCEDURES = tuple(
    f"aquarium-{name}{suffix}-v3.yaml"
    for name in ("task", "goal", "validation", "design", "war-room")
    for suffix in ("", "-default")
)
CASE_IDS = {"task": "VM-TASK-START-01", "epic": "VM-EPIC-START-01"}
FIXTURES = ("task", "epic", "preservation")
CRITERIA = {
    "uppercase-default": "--uppercase prints HELLO, WORLD! followed by one newline.",
    "uppercase-name": "--uppercase Ada prints HELLO, ADA! followed by one newline.",
    "existing-behavior": "Default and named greetings retain their original bytes.",
}


class GateError(RuntimeError):
    def __init__(self, message, outcome="incomplete"):
        super().__init__(message)
        self.outcome = outcome


def require(condition, message, outcome="incomplete"):
    if not condition:
        raise GateError(message, outcome)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _resolve_plugin_manifests(plugin_root):
    # VM guest runs copy only run_acceptance.py without plugins/aquarium/shared/;
    # use the shared resolver when run in-repo and keep this fallback for isolated guests.
    shared_path = (
        Path(__file__).resolve().parents[2]
        / "plugins/aquarium/shared/plugin_manifest.py"
    )
    if shared_path.is_file():
        spec = importlib.util.spec_from_file_location(
            "aquarium_acceptance_plugin_manifest", shared_path
        )
        if spec is not None and spec.loader is not None:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            try:
                return module.resolve_plugin_manifests(plugin_root)
            except module.ManifestError as error:
                raise GateError(str(error), "fail") from error

    root = Path(plugin_root)
    try:
        root_info = root.lstat()
    except OSError as error:
        raise GateError(f"unsafe or missing plugin root: {root}", "fail") from error
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise GateError(f"unsafe or missing plugin root: {root}", "fail")
    manifests = {}
    for relative in HOST_MANIFEST_PATHS:
        parts = Path(relative).parts
        parent = root / parts[0]
        try:
            parent_info = parent.lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise GateError(
                f"cannot inspect manifest directory {relative}", "fail"
            ) from error
        if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(parent_info.st_mode):
            raise GateError(
                f"manifest directory must be a directory: {relative}", "fail"
            )
        path = parent / parts[1]
        try:
            file_info = path.lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise GateError(f"cannot inspect manifest {relative}", "fail") from error
        if stat.S_ISLNK(file_info.st_mode) or not stat.S_ISREG(file_info.st_mode):
            raise GateError(f"manifest must be a regular file: {relative}", "fail")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as error:
            raise GateError(f"invalid manifest JSON: {relative}", "fail") from error
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("name"), str)
            or not data["name"].strip()
            or not isinstance(data.get("version"), str)
            or not data["version"].strip()
        ):
            raise GateError(f"invalid manifest identity: {relative}", "fail")
        manifests[relative] = data
    if not manifests:
        raise GateError("no host plugin manifest found", "fail")
    names = {item["name"] for item in manifests.values()}
    versions = {item["version"] for item in manifests.values()}
    if len(names) != 1 or len(versions) != 1:
        raise GateError("host plugin manifests disagree", "fail")
    return SimpleNamespace(
        name=next(iter(names)),
        version=next(iter(versions)),
        manifests=manifests,
    )


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def write_once_json(path, value):
    encoded = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        require(path.read_text() == encoded, "immutable observation changed", "fail")
    else:
        with path.open("x") as stream:
            stream.write(encoded)


def command(argv, cwd=None, *, check=True):
    result = subprocess.run(
        [str(part) for part in argv],
        cwd=cwd,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        capture_output=True,
        text=True,
        check=False,
    )
    if check:
        require(result.returncode == 0, f"command failed: {argv}: {result.stderr}")
    return result


def sha256(path):
    return "sha256:" + hashlib.sha256(Path(path).read_bytes()).hexdigest()


def matches_sha256(path, digest):
    expected = sha256(path)
    return digest in (expected, expected.removeprefix("sha256:"))


def files(root):
    root = Path(root)
    require(
        root.is_dir() and not root.is_symlink(), f"unsafe or missing directory: {root}"
    )
    result = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), f"symlink in payload: {path}")
        if path.is_dir():
            continue
        require(path.is_file(), f"nonregular payload: {path}")
        result[path.relative_to(root).as_posix()] = sha256(path)
    return result


def plugin_files(root):
    payload = files(root)
    for relative in list(payload):
        path = Path(root) / relative
        if path.parent.name != "__pycache__" or path.suffix != ".pyc":
            continue
        try:
            source = Path(importlib.util.source_from_cache(str(path)))
        except ValueError:
            continue
        if source.is_file() and source.suffix == ".py":
            del payload[relative]
    return payload


def artifact_digest(root):
    digest = hashlib.sha256()
    for name, value in sorted(files(root).items()):
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(bytes.fromhex(value.removeprefix("sha256:")) + b"\n")
    return "sha256:" + digest.hexdigest()


def guest_guard(expected_uuid):
    require(
        platform.system() == "Darwin", "a dedicated macOS guest is required", "fail"
    )
    flag = command(["/usr/sbin/sysctl", "-n", "kern.hv_vmm_present"], check=False)
    require(flag.returncode == 0, "native hypervisor identity is unavailable")
    require(flag.stdout.strip() == "1", "physical-host execution is rejected", "fail")
    require(
        isinstance(expected_uuid, str) and expected_uuid.strip(),
        "expected guest UUID is required",
    )
    identity = command(["/usr/sbin/ioreg", "-rd1", "-c", "IOPlatformExpertDevice"])
    match = re.search(r'"IOPlatformUUID"\s*=\s*"([^"]+)"', identity.stdout)
    require(match is not None, "guest hardware UUID is unavailable")
    require(
        match[1].casefold() == expected_uuid.casefold(),
        "dedicated guest identity mismatch",
        "fail",
    )
    return {"platform": "Darwin", "hypervisor_present": 1, "hardware_uuid": match[1]}


def load_request(path):
    request = read_json(path)
    require(
        request.get("schema") == REQUEST_SCHEMA,
        f"request schema must be {REQUEST_SCHEMA}",
    )
    require(
        request.get("suite", "release") in {"release", "adaptive-development"},
        "unknown VM suite",
    )
    # This guard precedes directory creation, local imports and native dispatch.
    identity = guest_guard(request.get("expected_guest_uuid"))
    authority = request.get("authority", {})
    require(
        authority.get("kind") in {"explicit-vm-test", "release-handler"},
        "VM execution authority is missing",
    )
    require(
        authority.get("reference") and authority.get("observer"),
        "authority reference and observer are required",
    )
    root = Path(request["run_root"])
    require(
        root.is_absolute() and not root.is_symlink(),
        "run_root must be an absolute regular directory",
    )
    for parent in root.parents:
        require(not parent.is_symlink(), "run_root has a symlink ancestor")
    require(
        not root.is_relative_to(Path(__file__).resolve().parents[2]),
        "keep run outputs outside the candidate source checkout",
    )
    host = request.get("host") or (
        "agy"
        if "agy" in request.get("tools", {}) and "codex" not in request.get("tools", {})
        else "codex"
    )
    for name in (host, "podway", "python"):
        executable = Path(request["tools"][name])
        require(
            executable.is_absolute()
            and executable.is_file()
            and os.access(executable, os.X_OK),
            f"missing {name} executable",
        )
    return request, root, identity


def fixture_path(request, root, name):
    """Current-generation fixtures are separate from retained writer state."""
    return (
        root
        / ("candidate-fixtures" if request.get("separate_candidate_fixtures") else "")
        / name
    )


def prepare_candidate_fixtures(request, root, *, prepare=None):
    """Publish copied Git work only after every fixture is ready."""
    require(
        not request.get("separate_candidate_fixtures"),
        "candidate fixtures already prepared",
    )
    destination = root / "candidate-fixtures"
    require(
        not destination.exists() and not destination.is_symlink(),
        "preserve existing candidate fixtures",
    )
    with tempfile.TemporaryDirectory(prefix=".candidate-fixtures-", dir=root) as work:
        staged = Path(work) / destination.name
        staged.mkdir()
        for name in FIXTURES:
            source = root / name
            target = staged / name
            target.mkdir()
            shutil.copytree(source / ".git", target / ".git", symlinks=True)
            names = set(git(source, "ls-files", "-z").split("\0")) | set(
                git(source, "ls-files", "--others", "--exclude-standard", "-z").split(
                    "\0"
                )
            )
            for relative in sorted(names - {""}):
                path = source / relative
                require(
                    path.is_file() and not path.is_symlink(),
                    "unsafe candidate fixture input",
                )
                output = target / relative
                output.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, output)
            if prepare is not None:
                prepare(target)
        staged.rename(destination)
    return destination


def podway_version(request):
    return request.get("podway_version") or request.get("baseline_combination", {}).get(
        "podway"
    )


def managed_procedures(request):
    return SCOPED_PROCEDURES if podway_version(request) == "v0.2.19" else PROCEDURES


def podway_generation_options(request):
    generation = request.get("podway_contract_generation", 1)
    require(
        type(generation) is int and generation in (1, 2),
        "select Podway contract generation 1 or 2 explicitly",
    )
    require(
        podway_version(request) != "v0.2.19" or generation == 2,
        "the v0.2.19 writer requires explicit contract generation 2",
    )
    # Generation 1 is retained for released baselines and their original writer.
    return [] if generation == 1 else ["--contract-generation", "2"]


def versions(request, plugin):
    observed = {"aquarium": _resolve_plugin_manifests(plugin).version}
    for name, executable in request["tools"].items():
        if name == "python":
            continue
        argv = (
            [
                executable,
                *podway_generation_options(request),
                "--json",
                "version",
                "--identity",
            ]
            if name == "podway"
            else [executable, "--version"]
        )
        output = command(argv).stdout.strip()
        if name == "podway":
            envelope = json.loads(output)
            require(
                envelope.get("schema") == "podway.output/v4"
                and envelope["result"].get("schema") == "podway.version-result/v2",
                "Podway version identity is unavailable",
            )
            observed[name] = envelope["result"]["version"]
        elif name == "agy":
            require(bool(output), "unsupported native version output: agy")
            observed[name] = (
                output.removeprefix("agy ") if output.startswith("agy ") else output
            )
        else:
            prefix = "codex-cli " if name == "codex" else name + " "
            require(
                output.startswith(prefix), f"unsupported native version output: {name}"
            )
            observed[name] = output.removeprefix(prefix)
    return observed


def _active_host(request):
    return request.get("host") or (
        "agy"
        if "agy" in request.get("tools", {}) and "codex" not in request.get("tools", {})
        else "codex"
    )


def _baseline_request(request):
    if request.get("baseline_host") == "codex" and request.get("baseline_codex"):
        return {
            **request,
            "host": "codex",
            "tools": {**request["tools"], "codex": request["baseline_codex"]},
        }
    return request


def _collect_native(request, cwd, identifier, *, stream_log=None, stream_logs=None):
    from native_observation import ObservationError, collect, collect_agy_observation

    host = _active_host(request)
    try:
        if host == "agy":
            guest_home = Path(
                os.environ.get("AQUARIUM_GUEST_HOME")
                or os.environ.get("HOME")
                or str(Path.home())
            )
            return collect_agy_observation(
                str(identifier),
                cwd=Path(cwd),
                agy=request["tools"].get("agy"),
                home=guest_home,
                stream_log=stream_log,
                stream_logs=stream_logs,
            )
        return collect(request["tools"]["codex"], cwd, identifier)
    except ObservationError as error:
        raise GateError(str(error)) from error


def _operation_stream_logs(directory, handle):
    """Return chronological `<prefix>.jsonl` logs in `directory` belonging to `handle`."""
    if not directory.is_dir():
        return []
    matched = []
    for log_path in sorted(directory.glob("*.jsonl")):
        receipt_path = log_path.with_suffix(".invocation.json")
        receipt_id = (
            read_json(receipt_path).get("thread_id") if receipt_path.is_file() else None
        )
        observed_id = thread_id(log_path, missing_ok=True)
        if handle in {receipt_id, observed_id}:
            matched.append(log_path)
    return matched


def installed_plugin(request, marketplace, plugin):
    marketplace = Path(marketplace).resolve()
    if _active_host(request) == "agy":
        native = json.loads(
            command([request["tools"]["agy"], "plugin", "list", "--json"]).stdout
        )
        rows = (
            native
            if isinstance(native, list)
            else native.get("plugins", native.get("installed", []))
            if isinstance(native, dict)
            else []
        )
        matches = [
            row
            for row in (rows if isinstance(rows, list) else [])
            if isinstance(row, dict) and row.get("name") == "aquarium"
        ]
        require(len(matches) == 1, "native installed Aquarium identity is unavailable")
        row = matches[0]
        expected = _resolve_plugin_manifests(plugin).version
        require(
            row.get("installed", True) is True
            and row.get("enabled", True) is True
            and row.get("version") == expected,
            "native Aquarium installation is disabled or has another version",
            "fail",
        )
        source_root = (
            marketplace
            if (marketplace / ".antigravity-plugin/plugin.json").is_file()
            or (marketplace / "skills").is_dir()
            else marketplace / "plugins/aquarium"
        )
        require(
            files(source_root) == plugin_files(plugin),
            "native registered source and installed cache bytes differ",
            "fail",
        )
        return row
    catalog = read_json(marketplace / ".agents/plugins/marketplace.json")
    native = json.loads(
        command(
            [
                request["tools"]["codex"],
                "plugin",
                "list",
                "--marketplace",
                catalog["name"],
                "--json",
            ]
        ).stdout
    )
    matches = [
        row
        for row in native["installed"]
        if row.get("name") == "aquarium"
        and row.get("marketplaceName") == catalog["name"]
    ]
    require(len(matches) == 1, "native installed Aquarium identity is unavailable")
    row = matches[0]
    expected = _resolve_plugin_manifests(plugin).version
    require(
        row.get("installed") is True
        and row.get("enabled") is True
        and row.get("version") == expected,
        "native Aquarium installation is disabled or has another version",
        "fail",
    )
    source = row.get("source", {})
    require(
        source.get("source") == "local"
        and Path(source.get("path", "")).resolve() == marketplace / "plugins/aquarium",
        "native Aquarium source differs from the selected marketplace",
        "fail",
    )
    origin = row.get("marketplaceSource", {})
    require(
        origin.get("sourceType") and origin.get("source"),
        "native marketplace origin is unavailable",
    )
    if origin["sourceType"] == "local":
        require(
            Path(origin["source"]).resolve() == marketplace,
            "native local marketplace registration differs from selected source",
            "fail",
        )
    require(
        files(marketplace / "plugins/aquarium") == plugin_files(plugin),
        "native registered source and installed cache bytes differ",
        "fail",
    )
    return row


def discover(
    request, fixture, plugin, *, skills=("dev-setup", "task-handler", "epic-handler")
):
    from native_observation import ObservationError, discover_agy
    from native_observation import discover as native_discover

    host = request.get("host") or (
        "agy"
        if "agy" in request.get("tools", {}) and "codex" not in request.get("tools", {})
        else "codex"
    )
    if host == "agy":
        try:
            result = discover_agy(
                request["tools"]["agy"], Path(fixture), plugin_target=Path(plugin)
            )
        except ObservationError as error:
            raise GateError(str(error)) from error
        require(
            result["plugin_list"]["exit_code"] == 0
            and result["plugin_validate"]["exit_code"] == 0,
            "AGY native plugin discovery or strict validation failed",
            "fail",
        )
        plugin_root = Path(plugin).resolve()
        for name in skills:
            skill_md = (plugin_root / "skills" / name / "SKILL.md").resolve()
            require(
                skill_md.is_file() and skill_md.is_relative_to(plugin_root),
                f"installed skill unavailable: {name}",
            )
        return result

    try:
        result = native_discover(request["tools"]["codex"], fixture)
    except ObservationError as error:
        raise GateError(str(error)) from error
    available = {
        skill["name"]: skill for row in result["data"] for skill in row["skills"]
    }
    for name in skills:
        skill = available.get(f"aquarium:{name}", {})
        require(skill.get("enabled") is True, f"installed skill unavailable: {name}")
        path = Path(skill["path"]).resolve()
        require(
            path.is_relative_to(Path(plugin).resolve()),
            f"stale or shadowed installed skill: {name}",
            "fail",
        )
    return result


def git(root, *arguments):
    return command(["git", "-C", root, *arguments]).stdout


def seed(request, root):
    template = Path(__file__).parent / "fixtures/greeting"
    for name in ("task", "epic"):
        target = fixture_path(request, root, name)
        require(not target.exists(), f"fixture already exists; preserve it: {target}")
        shutil.copytree(template, target)
        git(target, "init", "-q")
        git(target, "config", "user.name", "VM Fixture")
        git(target, "config", "user.email", "vm-fixture@example.invalid")
        git(target, "add", ".")
        git(target, "commit", "-qm", "[TEST] Establish greeting fixture")
    return {
        "outcome": "prepared",
        "next": "Run released installed dev-setup for task, epic and preservation; then capture baseline.",
    }


def observe(request, repository, *, optional=False):
    output = command(
        [
            request["tools"]["podway"],
            *podway_generation_options(request),
            "--worktree",
            repository,
            "--json",
            "observe",
        ],
        check=False,
    )
    payload = json.loads(output.stdout)
    if optional and payload.get("code") in {
        "SESSION_NOT_FOUND",
        "WORKSPACE_NOT_INITIALIZED",
    }:
        return None
    require(
        output.returncode == 0 and payload.get("schema") == "podway.output/v4",
        "Podway observation unavailable",
    )
    result = payload["result"]
    require(
        result.get("schema")
        == (
            "podway.observation-result/v8"
            if podway_version(request) == "v0.2.19"
            else "podway.observation-result/v6"
            if request.get("podway_contract_generation", 1) == 2
            else "podway.observation-result/v5"
        ),
        "unsupported Podway observation",
    )
    return result


def snapshot(request, repository, plugin):
    tracked = git(repository, "ls-files", "-z").split("\0")
    untracked = git(
        repository, "ls-files", "--others", "--exclude-standard", "-z"
    ).split("\0")
    protected = {}
    custom = {}
    managed = {}
    for name in set(tracked + untracked) - {""}:
        path = repository / name
        require(
            path.is_file() and not path.is_symlink(), f"unsafe baseline file: {path}"
        )
        if name.startswith(".podway/procedures/") and path.name in managed_procedures(
            request
        ):
            source = Path(plugin) / "assets/podway/procedures" / path.name
            digest = sha256(path)
            managed[name] = digest
            if source.is_file() and sha256(source) != digest:
                custom[name] = digest
        else:
            protected[name] = sha256(path)
    return {
        "git_head": git(repository, "rev-parse", "HEAD").strip(),
        "git_status": git(repository, "status", "--porcelain=v1"),
        "index": git(repository, "ls-files", "--stage"),
        "protected": protected,
        "custom": custom,
        "managed": managed,
        "observation": observe(request, repository, optional=True),
    }


def baseline(request, root):
    require(
        not (root / "baseline.json").exists(),
        "baseline already captured; preserve its original observation",
    )
    plugin = Path(request["released_plugin_root"])
    observed = versions(request, plugin)
    require(
        observed == request["baseline_combination"],
        "guest released baseline differs from selected host combination",
    )
    require(
        "dev" not in observed["aquarium"], "baseline plugin must be a released version"
    )
    snapshots = {}
    setup = {}
    baseline_req = _baseline_request(request)
    for name in ("task", "epic", "preservation"):
        repository = fixture_path(request, root, name)
        require((repository / ".git").exists(), f"missing baseline repository: {name}")
        for procedure in managed_procedures(request):
            path = repository / ".podway/procedures" / procedure
            require(
                path.is_file() and not path.is_symlink(),
                f"missing released managed source: {path}",
            )
            command(
                [
                    request["tools"]["podway"],
                    *podway_generation_options(request),
                    "--json",
                    "procedure",
                    "check",
                    "--warnings-as-errors",
                    path,
                ],
                cwd=repository,
            )
        snapshots[name] = snapshot(request, repository, plugin)
        setup[name] = verify_setup(
            baseline_req, root, name, request["baseline_setup"][name], plugin=plugin
        )
    preservation = snapshots["preservation"]
    require(
        preservation["custom"], "preservation fixture needs a customized managed source"
    )
    require(
        preservation["observation"] is not None,
        "preservation fixture needs a released admitted session",
    )
    require(
        preservation["git_status"].strip(),
        "preservation fixture needs meaningful existing Git work",
    )
    result = {
        "schema": "aquarium.vm-baseline/v1",
        "podway_contract_generation": request.get("podway_contract_generation", 1),
        "combination": observed,
        "installed_plugin": installed_plugin(
            baseline_req, request["released_marketplace_root"], plugin
        ),
        "released_plugin_files": plugin_files(plugin),
        "cache_projection": "shipped payload; source-associated Python bytecode excluded",
        "fixtures": snapshots,
        "discovery": discover(
            baseline_req, fixture_path(request, root, "task"), plugin
        ),
        "authority": request["authority"],
        "setup": setup,
    }
    write_json(root / "baseline.json", result)
    return {
        "outcome": "baseline-captured",
        "baseline_sha256": sha256(root / "baseline.json"),
        "next": "Install the exact candidate through the authorized native path; then run make test-vm.",
    }


def verify_candidate(candidate, driver_path=None):
    source = Path(candidate["source_root"])
    require(source.is_absolute(), "candidate source_root must be absolute")
    require(
        git(source, "rev-parse", "HEAD").strip() == candidate["git_sha"],
        "test checkout HEAD differs from candidate",
        "fail",
    )
    require(
        not git(source, "status", "--porcelain=v1").strip(),
        "candidate test checkout is not clean",
    )
    actual_driver = Path(driver_path or __file__).resolve()
    require(
        actual_driver == (source / "tests/vm/run_acceptance.py").resolve(),
        "run the committed candidate-matched guest driver",
        "fail",
    )
    artifact = Path(candidate["artifact_root"])
    manifest = read_json(candidate["artifact_manifest"])
    require(
        manifest.get("schema") == "aquarium-dev-artifact-manifest/v1"
        and manifest.get("git_sha") == candidate["git_sha"],
        "artifact manifest has the wrong candidate",
    )
    require(
        artifact_digest(artifact) == manifest.get("sha256"),
        "candidate artifact digest mismatch",
        "fail",
    )
    packaged = artifact / "plugins/aquarium"
    expected_installed = (
        Path(candidate["host_artifact_root"])
        if candidate.get("host_artifact_root")
        else packaged
    )
    installed = Path(candidate["installed_plugin_root"])
    require(
        files(expected_installed) == plugin_files(installed),
        "installed candidate bytes differ from artifact",
        "fail",
    )
    package_manifests = _resolve_plugin_manifests(packaged)
    require(
        "v" + package_manifests.version == manifest["development_version"],
        "installed version differs from artifact manifest",
        "fail",
    )
    if expected_installed != packaged:
        host_manifests = _resolve_plugin_manifests(expected_installed)
        require(
            host_manifests.version == package_manifests.version,
            "host-built plugin version differs from candidate artifact",
            "fail",
        )
    entries = git(
        source,
        "ls-tree",
        "-r",
        "--name-only",
        "HEAD",
        "--",
        ".agents/plugins/marketplace.json",
        "plugins/aquarium",
    ).splitlines()
    require(
        set(entries) == set(files(artifact)),
        "artifact inventory differs from committed plugin sources",
        "fail",
    )
    host_manifest_paths = {
        f"plugins/aquarium/{rel}": rel for rel in HOST_MANIFEST_PATHS
    }
    for name in entries:
        committed = subprocess.check_output(
            ["git", "-C", str(source), "show", f"HEAD:{name}"]
        )
        delivered = (artifact / name).read_bytes()
        if name in host_manifest_paths:
            relative = host_manifest_paths[name]
            original = json.loads(committed)
            expected_version = f"{original['version']}-dev.{candidate['git_sha'][:12]}"
            package_manifest = package_manifests.manifests[relative]
            require(
                package_manifest["version"] == expected_version,
                "development version does not bind the candidate",
                "fail",
            )
            original["version"] = expected_version
            require(
                original == package_manifest,
                "candidate plugin metadata changed beyond its development version",
                "fail",
            )
        else:
            require(
                committed == delivered,
                f"artifact differs from committed source: {name}",
                "fail",
            )
    return {
        "git_sha": candidate["git_sha"],
        "artifact_sha256": manifest["sha256"],
        "installed_plugin_root": str(installed),
    }


def protected_index(value, paths):
    return sorted(
        line for line in value.splitlines() if line.split("\t", 1)[-1] in paths
    )


def verify_preservation(request, root, original, installed):
    observed = {}
    for name, before in original["fixtures"].items():
        repository = fixture_path(request, root, name)
        preserved = {**before["protected"], **before["custom"]}
        if podway_version(request) == "v0.2.19" and request.get(
            "separate_candidate_fixtures"
        ):
            preserved.update(before["managed"])
        for relative, expected in preserved.items():
            path = repository / relative
            require(
                path.is_file() and not path.is_symlink() and sha256(path) == expected,
                f"upgrade changed preserved bytes: {name}/{relative}",
                "fail",
            )
        require(
            git(repository, "rev-parse", "HEAD").strip() == before["git_head"],
            f"upgrade changed preserved Git HEAD: {name}",
            "fail",
        )
        require(
            protected_index(git(repository, "ls-files", "--stage"), preserved)
            == protected_index(before["index"], preserved),
            f"upgrade changed preserved Git staging: {name}",
            "fail",
        )
        for filename in managed_procedures(request):
            relative = ".podway/procedures/" + filename
            if relative not in before["custom"]:
                expected = Path(installed) / "assets/podway/procedures" / filename
                require(
                    sha256(repository / relative) == sha256(expected),
                    f"managed update is incomplete: {name}/{filename}",
                )
        if before["observation"] is not None:
            legacy_request = {
                **request,
                "tools": request.get("baseline_tools", request["tools"]),
            }
            if request.get("separate_candidate_fixtures"):
                legacy_request["podway_version"] = original.get(
                    "combination", request.get("baseline_combination", {})
                ).get("podway")
                legacy_request["podway_contract_generation"] = original.get(
                    "podway_contract_generation", 1
                )
            after = observe(
                legacy_request,
                root / name
                if request.get("separate_candidate_fixtures")
                else repository,
            )
            old_status = before["observation"]["status"]
            for key in ("id", "revision", "lifecycle"):
                require(
                    after["status"]["session"].get(key)
                    == old_status["session"].get(key),
                    f"upgrade changed admitted session {key}",
                    "fail",
                )
            require(
                after["status"]["procedure"]["digest"]
                == old_status["procedure"]["digest"],
                "upgrade changed immutable Procedure snapshot",
                "fail",
            )
        observed[name] = snapshot(request, repository, installed)
    return observed


def oracle(python, repository, *, uppercase=True, repeat=False):
    examples = [([], "Hello, world!\n"), (["Ada"], "Hello, Ada!\n")]
    if uppercase:
        examples += [
            (["--uppercase"], "HELLO, WORLD!\n"),
            (["--uppercase", "Ada"], "HELLO, ADA!\n"),
        ]
    if repeat:
        examples += [
            (["--repeat", "3", "Ada"], "Hello, Ada!\n" * 3),
            (["--uppercase", "--repeat", "2", "Ada"], "HELLO, ADA!\n" * 2),
        ]
    outcomes = []
    for arguments, expected in examples:
        result = command(
            [python, "-B", repository / "greet.py", *arguments],
            cwd=repository,
            check=False,
        )
        outcomes.append(
            {
                "arguments": arguments,
                "exit": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        )
        require(
            result.returncode == 0 and result.stdout == expected,
            f"greeting oracle failed: {arguments}: {result.stdout!r}",
            "fail",
        )
    if repeat:
        for value in ("0", "-1", "invalid"):
            result = command(
                [python, "-B", repository / "greet.py", "--repeat", value],
                cwd=repository,
                check=False,
            )
            require(
                result.returncode != 0,
                f"invalid repeat count was accepted: {value}",
                "fail",
            )
    return outcomes


def _load_native_observation():
    try:
        import native_observation

        return native_observation
    except ModuleNotFoundError:
        sibling = Path(__file__).resolve().with_name("native_observation.py")
        spec = importlib.util.spec_from_file_location(
            "aquarium_acceptance_native_observation", sibling
        )
        if spec is None or spec.loader is None:
            raise GateError(f"native_observation module unavailable: {sibling}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


def _write_agy_last_message(request, repository, jsonl_path, last_path, identifier):
    text = ""
    try:
        observation = _load_native_observation()
        parsed = observation.parse_agy_stream_jsonl(jsonl_path)
        items = observation._normalize_agy_items(parsed["events"])
        finals = [
            item.get("text", "")
            for item in items
            if item.get("type") == "agentMessage"
            and item.get("phase") == "final_answer"
            and item.get("text")
        ]
        if finals:
            text = "\n".join(finals)
        else:
            messages = [
                item.get("text", "")
                for item in items
                if item.get("type") == "agentMessage" and item.get("text")
            ]
            if messages:
                text = messages[-1]
        if not text and identifier:
            observed = _collect_native(
                request, repository, identifier, stream_log=jsonl_path
            )
            text = final_text(observed["root"])
    except (GateError, OSError, ValueError, RuntimeError):
        text = text or ""
    last_path.write_text(text)


def thread_id(log, *, missing_ok=False):
    extract = _load_native_observation().extract_agy_conversation_id
    for line in Path(log).read_text().splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(item, dict):
            continue
        if item.get("type") == "thread.started" and item.get("thread_id"):
            return item["thread_id"]
        value = extract(item)
        if value:
            return value
    if missing_ok:
        return None
    raise GateError(f"native invocation has no public thread handle: {log}")


def save_setup_observation(root, name, phase, observation):
    encoded = json.dumps(observation, indent=2, ensure_ascii=False) + "\n"
    digest = hashlib.sha256(encoded.encode()).hexdigest()
    path = root / "setup-observations" / phase / name / f"{digest}.json"
    write_once_json(path, observation)
    return {"public_observation": str(path), "observation_sha256": "sha256:" + digest}


def verify_setup(
    request,
    root,
    name,
    handle,
    *,
    plugin,
    before=None,
    observation=None,
    stream_logs=None,
):
    handle_path = Path(handle)
    stream_log = handle_path if handle_path.is_file() else None
    identifier = thread_id(handle) if handle_path.is_file() else handle
    if observation is None:
        observation = _collect_native(
            request,
            fixture_path(request, root, name),
            identifier,
            stream_log=stream_log,
            stream_logs=stream_logs,
        )
    actual = observation["root"]
    require(
        Path(actual["metadata"]["cwd"]).resolve()
        == (fixture_path(request, root, name)).resolve(),
        "setup used the wrong fixture",
        "fail",
    )
    inputs = [item for item in actual["items"] if item.get("type") == "userMessage"]
    require(
        "aquarium:dev-setup" in json.dumps(inputs),
        "setup has no actual installed dev-setup invocation",
    )
    require(
        actual["turns"]
        and actual["turns"][-1]["status"] == "completed"
        and not any(turn["status"] == "inProgress" for turn in actual["turns"]),
        "setup invocation has unfinished work",
    )
    require(final_text(actual).strip(), "setup returned no actual result")
    if before is not None:
        require(
            sha256(before["public_observation"]) == before["observation_sha256"],
            "original setup observation changed",
            "fail",
        )
    turns = [
        turn
        for turn in actual["turns"]
        if turn["status"] == "completed" and turn.get("error") is None
    ]
    if before is not None and before["thread_id"] == actual["metadata"]["id"]:
        turns = [
            turn for turn in turns if turn["id"] not in before["completed_turn_ids"]
        ]
    require(
        turns, "managed update has no new completed public operation after baseline"
    )
    items = [item for turn in turns for item in turn.get("items", [])]
    if before is not None and before["thread_id"] == actual["metadata"]["id"]:
        items = [item for item in items if item["id"] not in before["item_ids"]]
    if before is not None:
        current_inputs = [
            item
            for item in actual["items"]
            if item.get("type") == "userMessage"
            and (
                before["thread_id"] != actual["metadata"]["id"]
                or item["id"] not in before["item_ids"]
            )
        ]
        require(
            "aquarium:dev-setup" in json.dumps(current_inputs),
            "candidate setup lacks an actual current-phase installed dev-setup invocation",
        )
    commands = [
        item
        for item in items
        if item.get("type") == "commandExecution"
        and item.get("status") == "completed"
        and item.get("exitCode") == 0
    ]
    source = str(Path(plugin).resolve())
    require(
        any(source + "/" in str(item.get("command", "")) for item in commands),
        "setup lacks actual execution against the selected installed source",
    )
    phase = "update" if before is not None else "baseline"
    capture = save_setup_observation(root, name, phase, observation)
    return {
        "thread_id": actual["metadata"]["id"],
        "completed_turn_ids": [
            turn["id"] for turn in actual["turns"] if turn["status"] == "completed"
        ],
        "item_ids": [item["id"] for item in actual["items"]],
        "installed_source": source,
        "managed_sources": image_hashes(
            managed_image(fixture_path(request, root, name), request), request
        ),
        **capture,
    }


def invoke(
    request, root, case, prompt, *, reply=None, resume_thread=None, repository=None
):
    directory = root / "operations" / case
    previous = sorted(directory.glob("*.invocation.json")) if directory.exists() else []
    logs = sorted(directory.glob("*.jsonl")) if directory.exists() else []
    require(
        len(logs) == len(previous),
        f"uncertain previous invocation; reconcile its existing public log before dispatch: {logs}",
    )
    if previous and reply is None:
        receipt = read_json(previous[-1])
        require(
            receipt.get("exit") == 0,
            f"previous native invocation failed; reconcile its existing handle: {receipt}",
        )
        return receipt["thread_id"]
    require(
        reply is None or previous,
        "cannot resume a case without an actual native handle",
    )
    require(not (resume_thread and previous), "initial resume already dispatched")
    directory.mkdir(parents=True, exist_ok=True)
    prefix = directory / f"{len(previous):03d}"
    repository = repository or fixture_path(
        request,
        root,
        (
            "epic"
            if "epic" in case
            else "preservation"
            if "preservation" in case
            else "task"
        ),
    )
    resumed = resume_thread
    if reply is not None:
        resumed = read_json(previous[-1])["thread_id"]
        require(
            resumed, "existing native handle is unavailable; reconcile without replay"
        )
    value = prompt if reply is None else reply
    if _active_host(request) == "agy":
        from native_observation import agy_headless_argv

        extra = list(request.get("agy_args", []))
        if resume_thread is not None:
            extra.extend(["--resume", resume_thread])
        elif reply is not None:
            extra.extend(["--resume", resumed])
        argv = agy_headless_argv(
            request["tools"]["agy"], value, mode="auto", extra_args=tuple(extra)
        )
    else:
        argv = [
            request["tools"]["codex"],
            "exec",
            "--json",
            *request.get("codex_args", []),
            "--add-dir",
            str(root / (case + "-capture"))
            if case.startswith("adaptive-")
            else str(root / case)
            if case.endswith("-startup")
            else str(root),
            "--output-last-message",
            str(prefix) + ".last",
        ]
        if resume_thread is not None:
            argv += ["resume", resume_thread, "-"]
        elif reply is None:
            argv += ["-C", str(repository), "-"]
        else:
            argv += ["resume", resumed, "-"]
    Path(str(prefix) + ".input").write_text(value)
    with (
        Path(str(prefix) + ".jsonl").open("w") as stdout,
        Path(str(prefix) + ".stderr").open("w") as stderr,
    ):
        run_kwargs = {
            "cwd": repository,
            "stdout": stdout,
            "stderr": stderr,
            "text": True,
            "env": {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        }
        if _active_host(request) == "agy":
            run_kwargs["stdin"] = subprocess.DEVNULL
        else:
            run_kwargs["input"] = value
        process = subprocess.run(argv, check=False, **run_kwargs)
    observed_id = thread_id(str(prefix) + ".jsonl", missing_ok=True)
    if _active_host(request) == "agy":
        _write_agy_last_message(
            request,
            repository,
            Path(str(prefix) + ".jsonl"),
            Path(str(prefix) + ".last"),
            observed_id or resumed,
        )
    receipt = {
        "argv": argv,
        "exit": process.returncode,
        "input_sha256": sha256(str(prefix) + ".input"),
        "observer": request["authority"]["observer"],
        "thread_id": observed_id or resumed,
        "handle_source": "cli-event"
        if observed_id
        else "known-resume"
        if resumed
        else "unavailable",
    }
    write_json(Path(str(prefix) + ".invocation.json"), receipt)
    require(
        process.returncode == 0,
        f"native invocation failed; preserve and reconcile {receipt['thread_id']}",
    )
    require(
        receipt["thread_id"],
        "native invocation has no public handle; reconcile without replay",
    )
    return receipt["thread_id"]


def managed_image(repository, request=None):
    image = {}
    for filename in managed_procedures(request or {}):
        path = repository / ".podway/procedures" / filename
        if (
            podway_version(request or {}) == "v0.2.19"
            and not path.exists()
            and not path.is_symlink()
        ):
            image[filename] = {"sha256": None, "bytes_base64": None}
            continue
        require(
            path.is_file() and not path.is_symlink(), "managed target is unavailable"
        )
        content = path.read_bytes()
        image[filename] = {
            "sha256": "sha256:" + hashlib.sha256(content).hexdigest(),
            "bytes_base64": base64.b64encode(content).decode("ascii"),
        }
    return image


def image_hashes(image, request=None):
    hashes = {}
    require(
        set(image) == set(managed_procedures(request or {})),
        "managed image inventory differs",
    )
    for filename, entry in image.items():
        if podway_version(request or {}) == "v0.2.19" and entry == {
            "sha256": None,
            "bytes_base64": None,
        }:
            hashes[filename] = None
            continue
        content = base64.b64decode(entry["bytes_base64"], validate=True)
        digest = "sha256:" + hashlib.sha256(content).hexdigest()
        require(digest == entry["sha256"], "captured managed bytes changed", "fail")
        hashes[filename] = digest
    return hashes


def update_binding(request, root):
    candidate = request["candidate"]
    installed = Path(candidate["installed_plugin_root"])
    marketplace = candidate.get("marketplace_root", candidate["artifact_root"])
    native = installed_plugin(request, marketplace, installed)
    return {
        "candidate": verify_candidate(candidate),
        "baseline_sha256": sha256(root / "baseline.json"),
        "combination": versions(request, installed),
        "installed_plugin": native,
    }


def setup_after(directory, prefix):
    path = directory / (prefix + ".setup-after.json")
    after = read_json(path)
    reconciled = sorted(directory.glob(prefix + ".reconciled-*.json"))
    if reconciled:
        after = read_json(reconciled[-1])
        require(
            after["original_after_sha256"] == sha256(path),
            "original setup capture changed",
            "fail",
        )
    basis = after.get("setup") or after.get("settlement")
    if basis:
        require(
            sha256(basis["public_observation"]) == basis["observation_sha256"],
            "setup observation changed",
            "fail",
        )
    return after


def reconcile_setup(request, root, name, binding, original):
    directory = root / "operations" / (name + "-setup")
    receipts = sorted(directory.glob("*.invocation.json"))
    require(receipts, "setup has no owned invocation to reconcile")
    prefix = receipts[-1].name.removesuffix(".invocation.json")
    receipt = read_json(receipts[-1])
    before = read_json(directory / (prefix + ".setup-before.json"))
    original_after = directory / (prefix + ".setup-after.json")
    after = read_json(original_after)
    require(
        before["binding"] == after["binding"] == binding,
        "setup reconciliation has another candidate or baseline",
    )
    require(
        receipt.get("thread_id"),
        "setup has no existing public handle; do not replay unknown work",
    )
    require(
        image_hashes(managed_image(fixture_path(request, root, name), request), request)
        == image_hashes(after["managed_image"], request),
        "managed targets changed after the captured operation",
    )
    matched_logs = _operation_stream_logs(directory, receipt["thread_id"])
    observation = _collect_native(
        request,
        fixture_path(request, root, name),
        receipt["thread_id"],
        stream_logs=matched_logs or [directory / (prefix + ".jsonl")],
    )
    actual = observation["root"]
    require(
        actual["metadata"]["id"] == receipt["thread_id"]
        and Path(actual["metadata"]["cwd"]).resolve()
        == (fixture_path(request, root, name)).resolve(),
        "setup reconciliation used another native operation",
        "fail",
    )
    capture = save_setup_observation(root, name, "recovery", observation)
    verify_settlement(observation, allow_failed=True)
    prior = before.get("basis", original["setup"][name])
    prior_turns = read_json(prior["public_observation"])["root"]["turns"]
    new_turns = [
        turn
        for turn in actual["turns"]
        if actual["metadata"]["id"] != prior["thread_id"]
        or turn["id"] not in {item["id"] for item in prior_turns}
    ]
    require(
        new_turns
        or image_hashes(after["managed_image"], request)
        == image_hashes(before["managed_image"], request),
        "managed bytes changed without an observed native turn",
    )
    settled = {
        "thread_id": actual["metadata"]["id"],
        "completed_turn_ids": [
            turn["id"] for turn in actual["turns"] if turn["status"] == "completed"
        ],
        "native_status": actual["turns"][-1]["status"] if new_turns else "no-new-turn",
        **capture,
    }
    recovered = {
        **after,
        "thread_id": receipt["thread_id"],
        "invocation_exit": receipt["exit"],
        "original_after_sha256": sha256(original_after),
        "settlement": settled,
    }
    recovered.pop("setup", None)
    if any(turn["status"] == "completed" for turn in new_turns):
        try:
            recovered["setup"] = verify_setup(
                request,
                root,
                name,
                receipt["thread_id"],
                plugin=request["candidate"]["installed_plugin_root"],
                before=original["setup"][name],
                observation=observation,
            )
        except GateError as error:
            recovered.pop("setup", None)
            recovered["reconciliation_problem"] = str(error)
    ordinal = len(list(directory.glob(prefix + ".reconciled-*.json")))
    write_once_json(directory / f"{prefix}.reconciled-{ordinal:03d}.json", recovered)
    return recovered


def verify_managed_update(request, root, name, binding, original):
    directory = root / "operations" / (name + "-setup")
    receipts = sorted(directory.glob("*.invocation.json"))
    require(receipts, "candidate setup needs a captured native operation window")
    require(
        len(list(directory.glob("*.setup-before.json")))
        == len(list(directory.glob("*.setup-after.json")))
        == len(receipts),
        "candidate setup has an uncertain operation; preserve and reconcile it without replay",
    )
    baseline_sources = original["setup"][name]["managed_sources"]
    expected = {
        filename: baseline_sources.get(filename)
        for filename in managed_procedures(request)
    }
    basis = original["setup"][name]
    windows = []
    for receipt_path in receipts:
        prefix = receipt_path.name.removesuffix(".invocation.json")
        before_path = directory / (prefix + ".setup-before.json")
        after_path = directory / (prefix + ".setup-after.json")
        before = read_json(before_path)
        after = setup_after(directory, prefix)
        receipt = read_json(receipt_path)
        require(
            before["binding"] == after["binding"] == binding,
            "setup window has another candidate or baseline",
        )
        require(
            image_hashes(before["managed_image"], request) == expected,
            "unexplained managed change before native setup",
        )
        require(
            receipt["thread_id"] == after["thread_id"],
            "native setup handle differs from captured operation",
        )
        require(
            receipt["input_sha256"] == sha256(directory / (prefix + ".input")),
            "setup input changed",
            "fail",
        )
        current = after.get("setup") or after.get("settlement")
        require(
            current,
            "setup public observation is incomplete; reconcile its existing handle",
        )
        require(
            sha256(current["public_observation"]) == current["observation_sha256"],
            "setup capture changed",
            "fail",
        )
        if after.get("setup"):
            require(
                current["thread_id"] != basis["thread_id"]
                or set(current["completed_turn_ids"])
                - set(basis["completed_turn_ids"]),
                "setup window has no new completed native operation",
            )
        else:
            require(after.get("settlement"), "failed setup operation is not settled")
        expected = image_hashes(after["managed_image"], request)
        basis = current
        windows.append(
            {
                "before": str(before_path),
                "after": str(after_path),
                "invocation_exit": receipt["exit"],
                "settlement": after.get("settlement"),
            }
        )
    require(
        receipt["exit"] == 0 and after.get("setup"),
        "final candidate setup needs a successful native operation and assessment",
    )
    installed = Path(request["candidate"]["installed_plugin_root"])
    custom = original["fixtures"][name]["custom"]
    target = {
        filename: custom.get(".podway/procedures/" + filename)
        or sha256(installed / "assets/podway/procedures" / filename)
        for filename in managed_procedures(request)
    }
    require(
        expected == target,
        f"candidate setup for {name} needs an actual operator decision or further work; resume {basis['thread_id']}",
    )
    require(
        image_hashes(managed_image(fixture_path(request, root, name), request), request)
        == expected,
        "managed targets changed outside captured native setup",
    )
    current = verify_setup(
        request,
        root,
        name,
        basis["thread_id"],
        plugin=installed,
        before=original["setup"][name],
        stream_logs=_operation_stream_logs(directory, basis["thread_id"]) or None,
    )
    verify_settlement(read_json(current["public_observation"]))
    return {"thread_id": basis["thread_id"], "windows": windows, "setup": current}


def setup_update(request, root, name, *, reply=None, resume_thread=None):
    binding = update_binding(request, root)
    original = read_json(root / "baseline.json")
    directory = root / "operations" / (name + "-setup")
    receipts = sorted(directory.glob("*.invocation.json"))
    require(
        len(list(directory.glob("*.setup-before.json")))
        == len(list(directory.glob("*.setup-after.json")))
        == len(receipts),
        "uncertain setup window requires reconciliation before dispatch",
    )
    if receipts and reply is None:
        return {
            "outcome": "managed-update-observed",
            **verify_managed_update(request, root, name, binding, original),
        }
    require(reply is None or receipts, "setup reply has no owned native handle")
    require(
        resume_thread is None or resume_thread == original["setup"][name]["thread_id"],
        "initial setup resume must use its actual released baseline handle",
    )
    baseline_sources = original["setup"][name]["managed_sources"]
    expected = {
        filename: baseline_sources.get(filename)
        for filename in managed_procedures(request)
    }
    if receipts:
        last = setup_after(
            directory, receipts[-1].name.removesuffix(".invocation.json")
        )
        if not (last.get("setup") or last.get("settlement")):
            last = reconcile_setup(request, root, name, binding, original)
        require(
            last["binding"] == binding
            and (last.get("setup") or last.get("settlement")),
            "previous setup window is unresolved",
        )
        expected = image_hashes(last["managed_image"], request)
    image = managed_image(fixture_path(request, root, name), request)
    require(
        image_hashes(image, request) == expected,
        "unexplained managed change before native setup",
    )
    discovery = discover(
        request,
        fixture_path(request, root, name),
        request["candidate"]["installed_plugin_root"],
    )
    prefix = directory / f"{len(receipts):03d}"
    basis = (
        (last.get("setup") or last["settlement"])
        if receipts
        else original["setup"][name]
    )
    write_once_json(
        Path(str(prefix) + ".setup-before.json"),
        {
            "binding": binding,
            "managed_image": image,
            "discovery": discovery,
            "basis": basis,
        },
    )
    prompt = f"""Invoke the normally discovered installed $aquarium:dev-setup for {fixture_path(request, root, name)}, scoped only to Podway managed configuration and sources.
Use the current installed source and normal concrete proposal/approval boundary.
The authorized fixture operator is {request["authority"]["observer"]}; existing scope authority is {request["authority"]["reference"]}.
Preserve custom sources, original admitted sessions, Git work and reports. Ask
for any actual required decision; this request does not accept an unseen proposal.
Settle native agents and return the actual result. Do not commit or publish.
"""
    after = {"binding": binding}
    try:
        identifier = invoke(
            request,
            root,
            name + "-setup",
            prompt,
            reply=reply,
            resume_thread=resume_thread,
        )
        after["thread_id"] = identifier
        current = verify_setup(
            request,
            root,
            name,
            identifier,
            plugin=request["candidate"]["installed_plugin_root"],
            before=original["setup"][name],
            stream_logs=_operation_stream_logs(directory, identifier) or None,
        )
        require(
            current["thread_id"] != basis["thread_id"]
            or set(current["completed_turn_ids"]) - set(basis["completed_turn_ids"]),
            "setup window has no new completed native operation",
        )
        verify_settlement(read_json(current["public_observation"]))
        after["setup"] = current
    except Exception as error:
        after["problem"] = str(error)
        raise
    finally:
        receipt_path = Path(str(prefix) + ".invocation.json")
        if receipt_path.exists():
            receipt = read_json(receipt_path)
            after["thread_id"] = receipt["thread_id"]
            after["invocation_exit"] = receipt["exit"]
        after["managed_image"] = managed_image(
            fixture_path(request, root, name), request
        )
        write_once_json(Path(str(prefix) + ".setup-after.json"), after)
    return {
        "outcome": "managed-update-observed",
        **verify_managed_update(request, root, name, binding, original),
    }


def final_text(child):
    return "\n".join(
        item.get("text", "")
        for item in child["items"]
        if item.get("type") == "agentMessage" and item.get("phase") == "final_answer"
    )


def correlate_child(observation, handle):
    by_id = {child["metadata"]["id"]: child for child in observation["descendants"]}
    links = [
        item
        for item in observation["root"]["items"]
        if item.get("type") == "subAgentActivity"
    ]
    for child in observation["descendants"]:
        links.extend(
            item for item in child["items"] if item.get("type") == "subAgentActivity"
        )
    matching = {
        item["agentThreadId"]
        for item in links
        if handle in (item["agentThreadId"], item["agentPath"])
    }
    require(
        len(matching) == 1,
        f"role handle lacks one actual public native child: {handle}",
    )
    identifier = matching.pop()
    require(identifier in by_id, f"child result is missing: {identifier}")
    child = by_id[identifier]
    parents = {observation["root"]["metadata"]["id"], *by_id}
    require(
        child["metadata"]["parentThreadId"] in parents,
        "native child parent mismatch",
        "fail",
    )
    require(
        any(
            item["agentThreadId"] == identifier and item["kind"] == "completed"
            for item in links
        ),
        f"native child completion is unavailable: {identifier}",
    )
    require(
        child["turns"]
        and child["turns"][-1]["status"] == "completed"
        and child["turns"][-1].get("error") is None,
        f"child turn is incomplete: {identifier}",
    )
    require(final_text(child).strip(), f"child returned no actual result: {identifier}")
    return child


def verify_settlement(observation, *, allow_failed=False):
    actors = [observation["root"], *observation["descendants"]]
    terminal = {"completed", "failed", "interrupted"} if allow_failed else {"completed"}
    require(
        all(
            actor["turns"] and actor["turns"][-1]["status"] in terminal
            for actor in actors
        ),
        "cleanup cannot establish latest native turn completion",
    )
    require(
        not any(
            turn["status"] == "inProgress"
            for actor in actors
            for turn in actor["turns"]
        ),
        "cleanup has an active native turn",
    )
    activities = [
        item
        for actor in actors
        for item in actor["items"]
        if item.get("type") == "subAgentActivity"
    ]
    started = {
        item["agentThreadId"] for item in activities if item["kind"] == "started"
    }
    completed = {
        item["agentThreadId"] for item in activities if item["kind"] == "completed"
    }
    require(started.issubset(completed), "cleanup has unsettled native descendants")


def returned_report(child, path, schema):
    document = read_json(path)
    require(document.get("schema") == schema, f"missing {schema} report")
    text = final_text(child)
    decoder = json.JSONDecoder()
    for position, character in enumerate(text):
        if character != "{":
            continue
        try:
            candidate, _ = decoder.raw_decode(text[position:])
        except json.JSONDecodeError:
            continue
        if candidate == document:
            return document
    digest = sha256(path).removeprefix("sha256:")
    require(
        str(path) in text
        and re.search(r"(?<![\w:])(?:sha256:)?" + digest + r"(?![\w:])", text),
        f"actual child output does not bind report bytes: {path}",
    )
    return document


def case_artifact(directory, value):
    require(
        directory.is_dir() and not directory.is_symlink(),
        "case artifact directory is unavailable",
    )
    require(
        isinstance(value, (str, os.PathLike)),
        "startup artifact path is unavailable",
    )
    path = Path(value)
    require(
        path.is_absolute()
        and path.is_file()
        and not path.is_symlink()
        and path.resolve().is_relative_to(directory.resolve()),
        "startup artifact belongs outside its case directory",
    )
    return path


def assignment_criterion_ids(assignment):
    work = assignment["work"]
    require(isinstance(work, dict), "assignment work is unavailable")
    identifiers = set()
    for domain in ("criteria", "original_criteria"):
        if domain not in work:
            continue
        records = work[domain]
        if isinstance(records, list):
            require(
                all(
                    isinstance(row, dict)
                    and isinstance(row.get("id"), str)
                    and row["id"]
                    and (
                        domain != "original_criteria"
                        or (
                            isinstance(
                                row.get("source") or row.get("canonical_source"), str
                            )
                            and bool(row.get("source") or row.get("canonical_source"))
                        )
                    )
                    for row in records
                ),
                "assignment criterion records are invalid",
            )
            identifiers.update(row["id"] for row in records)
        elif isinstance(records, dict):
            require(
                bool(records)
                and all(
                    isinstance(key, str) and key and isinstance(value, str) and value
                    for key, value in records.items()
                ),
                "assignment criterion records are invalid",
            )
            identifiers.update(records)
        else:
            raise GateError("assignment criterion records are invalid")
    for domain in ("original_smoke_criteria", "smoke_criteria"):
        mapping = work.get(domain, {})
        require(
            isinstance(mapping, dict)
            and all(
                isinstance(key, str) and key and isinstance(value, str) and value
                for key, value in mapping.items()
            ),
            "assignment criterion mapping is invalid",
        )
        identifiers.update(mapping)
    legacy = assignment.get("success_criteria")
    require(isinstance(legacy, list), "assignment success criteria are invalid")
    for entry in legacy:
        if isinstance(entry, str):
            identifiers.add(entry)
            if ":" in entry:
                prefix = entry.split(":", 1)[0].strip()
                if prefix and not any(ch.isspace() for ch in prefix):
                    identifiers.add(prefix)
        elif (
            isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"]
        ):
            identifiers.add(entry["id"])
        else:
            raise GateError("assignment success criteria are invalid")
    return identifiers


def validate_native_case(observation, evidence, repository, case_root):
    paths = {
        key: case_artifact(case_root, evidence[key])
        for key in (
            "executor_assignment",
            "evaluator_assignment",
            "executor_result",
            "evaluator_assessment",
        )
    }
    executor = correlate_child(observation, evidence["executor_agent"])
    evaluator = correlate_child(observation, evidence["evaluator_agent"])
    require(
        executor["metadata"]["id"] != evaluator["metadata"]["id"],
        "Executor cannot assess itself as Evaluator",
        "fail",
    )
    for role in ("executor", "evaluator"):
        assignment = read_json(paths[role + "_assignment"])
        require(
            assignment.get("schema") == "aquarium.assignment/v3"
            and assignment.get("role") == role,
            f"missing original {role} assignment",
        )
        require(
            str(repository) in json.dumps(assignment["work"]),
            f"{role} assignment has the wrong repository",
            "fail",
        )
        require(
            set(CRITERIA).issubset(assignment_criterion_ids(assignment)),
            f"{role} assignment omits original smoke criteria",
        )
    handoff = returned_report(
        executor, paths["executor_result"], "aquarium.executor-handoff/v3"
    )
    assessment = returned_report(
        evaluator, paths["evaluator_assessment"], "aquarium.evaluator-assessment/v3"
    )
    require(
        handoff.get("changed_artifacts") and handoff.get("results"),
        "Executor report lacks actual delivery/check results",
    )
    require(
        any(
            item.get("type") in {"commandExecution", "fileChange"}
            for item in executor["items"]
        ),
        "Executor has no actual execution or file-change observation",
    )
    for report in (handoff, assessment):
        require(
            matches_sha256(
                repository / "greet.py", report.get("target", {}).get("greet_sha256")
            ),
            "role report does not identify the current greeting source",
            "fail",
        )
    rows = {row["id"]: row for row in assessment.get("criteria", [])}
    require(set(CRITERIA).issubset(rows), "Evaluator omitted original due criteria")
    for identifier in CRITERIA:
        row = rows[identifier]
        require(
            (row.get("source") or row.get("canonical_source") or row.get("sources"))
            and row.get("evidence"),
            f"Evaluator lacks original source/evidence for {identifier}",
        )
        state = row.get("state", row.get("assessment"))
        require(
            state == "met",
            f"Evaluator did not establish {identifier}: {state}",
            "fail" if state == "unmet" else "incomplete",
        )
    require(
        assessment.get("checkpoint_result") == "pass",
        "delivery assessment did not pass",
        "fail",
    )
    # Global future obligations may remain unverified during this partial smoke.
    return {
        "executor_thread": executor["metadata"]["id"],
        "evaluator_thread": evaluator["metadata"]["id"],
    }


def verify_startup_state(name, current):
    expected = {
        "task": ("aquarium-task-v2", "document"),
        "epic": ("aquarium-goal-v2", "record-evidence"),
    }
    scoped = current.get("schema") == "podway.observation-result/v8"
    if scoped:
        expected = {
            "task": ("aquarium-task-v3", "document"),
            "epic": ("aquarium-goal-v3", "review-work"),
        }
    procedure, node = expected[name]
    require(
        (current["base"]["id"] if scoped else current["status"]["procedure"]["id"])
        == procedure,
        f"{name} startup entered the wrong Procedure",
        "fail",
    )
    actual = (
        current["cursor"]["attempt"]["node"]
        if scoped
        else current["guidance"]["node"]["graph_node_id"]
    )
    require(
        actual == node,
        f"{name} first delivery semantic progression is unverified at node {actual}",
    )


def startup_procedure_selection(name, version):
    family = {"task": "task", "epic": "goal"}[name]
    stem = f"aquarium-{family}"
    if version == "v0.2.19":
        return (
            f"Select the released {stem}-v3.yaml Base and "
            f"{stem}-default-v3.yaml Group for this fixed regression. "
            "Start the Base, then activate the matching Group at the approved Anchor."
        )
    return f"Select the released canonical {stem}-v2 source for this historical writer."


def smoke(request, root, name):
    repository = fixture_path(request, root, name)
    case_root = root / (name + "-startup")
    require(not case_root.is_symlink(), "case artifact directory is a symlink")
    case_root.mkdir(parents=True, exist_ok=True)
    evidence_file = case_root / "startup-evidence.json"
    handler = (
        "task-handler for TASK-001" if name == "task" else "epic-handler for EPIC-001"
    )
    review_mode = (
        "native AGY three-agent Independent Review"
        if _active_host(request) == "agy"
        else "native Codex three-agent Independent Review"
    )
    prompt = f"""Invoke the normally discovered installed $aquarium:{handler} in {repository}.
Use the original roadmap/dossier and normal approval boundaries. The authorized
fixture operator is {request["authority"]["observer"]}; scope authority is
{request["authority"]["reference"]}. Select {review_mode}. Ask for the ready plan/exact-result decisions when required; do not
infer approval or Master acceptance from this prompt.
This release smoke requests actual first-member uppercase delivery, refinement,
checks, independent Evaluator assessment and the first semantic progression. Stop
at a safe partial boundary after that delivery assessment; do not claim full
Task/Epic completion, execute the repeat member, commit or publish.
{startup_procedure_selection(name, podway_version(request))}
Original due smoke criterion IDs and meanings: {json.dumps(CRITERIA)}.
Preserve every applicable original criterion and future global gap in ordinary
v3 reports. Save original Executor/Evaluator assignments and actual JSON role reports
under {case_root}. Keep this case's evidence and every assignment/report inside
that directory; preserve other cases' files. Each role's actual final result must include its complete JSON
report or its report path and sha256 digest, for this test's result collection.
Write {evidence_file} with executor_agent and evaluator_agent (available native paths
or UUIDs), executor_assignment, evaluator_assignment, executor_result, evaluator_assessment
(absolute artifact paths). These files and assertions alone cannot prove work;
the test independently reads public native child results, artifacts and Podway.
Settle your native agents before returning and retain the unfinished workflow
truthfully. Missing telemetry, child user messages or formal accepted-task
digests are not ordinary startup requirements.
The Coordinator saves the returned reports; the Evaluator remains report-only. Include
the actual current greet.py SHA-256 as target.greet_sha256 in each delivery
report, so this test can compare the assessed bytes without native attestation.
"""
    identifier = invoke(request, root, name + "-startup", prompt)
    op_dir = root / "operations" / (name + "-startup")
    matched_logs = _operation_stream_logs(op_dir, identifier)
    observation = _collect_native(
        request,
        repository,
        identifier,
        stream_logs=matched_logs or None,
    )
    write_json(root / f"{name}-native-observation.json", observation)
    require(
        evidence_file.is_file(),
        f"{CASE_IDS[name]} needs operator reply or missing evidence; resume actual thread {identifier}",
    )
    actors = validate_native_case(
        observation,
        read_json(case_artifact(case_root, evidence_file)),
        repository,
        case_root,
    )
    outcomes = oracle(request["tools"]["python"], repository)
    source_before_checks = sha256(repository / "greet.py")
    checks = command(["make", "test"], cwd=repository, check=False)
    write_json(
        root / f"{name}-checks.json",
        {
            "exit": checks.returncode,
            "stdout": checks.stdout,
            "stderr": checks.stderr,
            "oracle": outcomes,
        },
    )
    require(checks.returncode == 0, f"{name} fixture Make gate failed", "fail")
    require(
        sha256(repository / "greet.py") == source_before_checks,
        "fixture formatting changed the assessed source; obtain fresh applicable assessment",
    )
    current = observe(request, repository)
    verify_startup_state(name, current)
    verify_settlement(observation)
    return {
        "id": CASE_IDS[name],
        "outcome": "pass",
        "actors": actors,
        "podway": current,
        "cleanup": "native invocation and reader ended; completed child work observed; partial fixture retained for inspection",
    }


def run_gate(request, root):
    candidate = request["candidate"]
    binding = verify_candidate(candidate)
    original = read_json(root / "baseline.json")
    require(
        original.get("schema") == "aquarium.vm-baseline/v1",
        "released baseline was not captured",
    )
    installed = Path(candidate["installed_plugin_root"])
    marketplace = Path(candidate.get("marketplace_root", candidate["artifact_root"]))
    expected_marketplace = Path(
        candidate.get("host_artifact_root", candidate["artifact_root"])
    )
    require(
        files(marketplace) == files(expected_marketplace),
        "registered marketplace payload differs from the candidate artifact",
        "fail",
    )
    result = {
        "schema": "aquarium.vm-acceptance-result/v1",
        "candidate": binding,
        "baseline_sha256": sha256(root / "baseline.json"),
        "combination": versions(request, installed),
        "installed_plugin": installed_plugin(request, marketplace, installed),
        "cache_projection": "shipped payload; source-associated Python bytecode excluded",
        "authority": request["authority"],
        "cases": [],
    }
    update_identity = {
        key: result[key]
        for key in ("candidate", "baseline_sha256", "combination", "installed_plugin")
    }
    try:
        upgrade_path = root / "upgrade-observation.json"
        if upgrade_path.exists():
            upgrade = read_json(upgrade_path)
            require(
                upgrade["candidate"] == binding
                and upgrade["baseline_sha256"] == result["baseline_sha256"]
                and upgrade["combination"] == result["combination"],
                "upgrade evidence belongs to another candidate/baseline/combination",
            )
            require(
                set(upgrade["fixtures"]) == set(original["fixtures"]),
                "upgrade lacks original post-update preservation observations",
            )
            # Smoke changes Task/Epic intentionally; the preservation repo stays intact.
            verify_preservation(
                request,
                root,
                {
                    **original,
                    "fixtures": {"preservation": original["fixtures"]["preservation"]},
                },
                installed,
            )
        else:
            preserved = verify_preservation(request, root, original, installed)
            upgrade = {
                "id": "VM-UPGRADE-01",
                "outcome": "pass",
                "candidate": binding,
                "baseline_sha256": result["baseline_sha256"],
                "combination": result["combination"],
                "fixtures": preserved,
                "setup": {
                    name: verify_managed_update(
                        request, root, name, update_identity, original
                    )
                    for name in FIXTURES
                },
                "discovery": discover(
                    request, fixture_path(request, root, "task"), installed
                ),
            }
            write_json(upgrade_path, upgrade)
        result["cases"].append(upgrade)
        for name in CASE_IDS:
            result["cases"].append(smoke(request, root, name))
        result["outcome"] = "pass"
    except GateError as error:
        result["outcome"] = error.outcome
        result["problem"] = str(error)
        result["cleanup"] = (
            "preserved owned artifacts and existing native handles; unresolved work is not claimed settled"
        )
    write_json(root / "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "operation",
        choices=(
            "guard",
            "seed",
            "seed-development",
            "development",
            "baseline",
            "setup",
            "reconcile",
            "run",
            "reply",
        ),
    )
    parser.add_argument("--request", default=os.environ.get("AQUARIUM_VM_REQUEST"))
    parser.add_argument(
        "--case",
        choices=(
            "task-startup",
            "epic-startup",
            *(name + "-setup" for name in FIXTURES),
            "adaptive-task",
            "adaptive-epic",
            "adaptive-validation",
            "adaptive-feature",
            "adaptive-project",
            "adaptive-refactor",
            "adaptive-diagnosis",
        ),
    )
    parser.add_argument("--fixture", choices=FIXTURES)
    parser.add_argument("--resume-thread")
    parser.add_argument("--reply-file", type=Path)
    args = parser.parse_args()
    root = None
    try:
        require(args.request, "AQUARIUM_VM_REQUEST or --request is required")
        request, root, identity = load_request(args.request)
        if args.operation == "guard":
            result = {"outcome": "guest-verified", "identity": identity}
        elif args.operation == "seed":
            result = seed(request, root)
        elif args.operation in {"seed-development", "development"}:
            import adaptive_cases

            result = (
                adaptive_cases.seed(sys.modules[__name__], request, root)
                if args.operation == "seed-development"
                else adaptive_cases.run(sys.modules[__name__], request, root)
            )
        elif args.operation == "baseline":
            result = baseline(request, root)
        elif args.operation == "setup":
            require(args.fixture, "setup requires a fixture")
            result = setup_update(
                request, root, args.fixture, resume_thread=args.resume_thread
            )
        elif args.operation == "reconcile":
            require(args.fixture, "reconcile requires a fixture")
            binding = update_binding(request, root)
            original = read_json(root / "baseline.json")
            reconcile_setup(request, root, args.fixture, binding, original)
            result = {
                "outcome": "managed-update-observed",
                **verify_managed_update(request, root, args.fixture, binding, original),
            }
        elif args.operation == "reply":
            require(
                args.case and args.reply_file,
                "reply requires case and an actual operator reply file",
            )
            if args.case.endswith("-setup"):
                result = setup_update(
                    request,
                    root,
                    args.case.removesuffix("-setup"),
                    reply=args.reply_file.read_text(),
                )
            else:
                identifier = invoke(
                    request,
                    root,
                    args.case,
                    "",
                    reply=args.reply_file.read_text(),
                    repository=root / args.case
                    if args.case.startswith("adaptive-")
                    else None,
                )
                result = {"outcome": "reply-delivered", "thread_id": identifier}
        else:
            require(
                request.get("suite") != "adaptive-development",
                "run/test-vm requires the release suite; use development explicitly",
            )
            result = run_gate(request, root)
    except Exception as error:  # noqa: BLE001 - classify malformed report shapes at the CLI boundary
        result = {
            "schema": "aquarium.vm-adaptive-result/v1"
            if args.operation in {"development", "seed-development"}
            else "aquarium.vm-acceptance-result/v1",
            "outcome": getattr(error, "outcome", "incomplete"),
            "problem": str(error),
        }
    if args.operation in {"run", "development"} and root is not None:
        write_json(
            root
            / (
                "adaptive-result.json"
                if args.operation == "development"
                else "result.json"
            ),
            result,
        )
    print(json.dumps(result, ensure_ascii=False))
    return {"fail": 1, "incomplete": 2}.get(result["outcome"], 0)


if __name__ == "__main__":
    raise SystemExit(main())
