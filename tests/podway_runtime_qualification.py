"""Exercise official Podway binaries in disposable release-qualification runtimes."""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha1
from pathlib import Path
from typing import Any, Self
from uuid import uuid4

import yaml

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "plugins/aquarium/shared"
sys.path.insert(0, str(SHARED))
from adaptive_admission import NativeClient, read_pair_package, source_records
from adaptive_bundles import (
    MULTI_REPO_PROVENANCE_SCHEMA,
    BundleError,
    normalize_repository_provenance,
    publication_lock,
    publish_bundle,
    resolve_bundle,
    sha256,
)
from adaptive_definitions import (
    BASE_V3,
    GROUP_V1,
    canonical_json,
    definition_id,
    native_document,
    pair_key,
)
from adaptive_design import scoped_apply_documents, scoped_diff_approval
from adaptive_execution import (
    handler_review_facts,
    scoped_apply,
    scoped_group_list,
    scoped_item,
    scoped_review_carryover,
    scoped_scalar,
    scoped_store_journal,
    work_identity,
)
from adaptive_finalization import (
    apply_owner_effect,
    scoped_git_images,
    scoped_stage,
    scoped_task_commit,
    scoped_write_records,
)
from adaptive_native_runtime import disposition_request
from adaptive_qualification import qualify

OUTPUT_SCHEMA = "podway.output/v4"
ERROR_SCHEMA = "podway.error/v2"
OBSERVATION_SCHEMA = "podway.observation-result/v8"
EXPECTED_VERSION = "v0.2.20"
EXPECTED_STORE_GENERATION = 18
RELEASE_SOURCE_COMMIT = "d323777460080b2a31f52cf3cbf589067d5f7b78"
RELEASE_BINARY_SHA256 = (
    "06e7ca77e1ea660d90e9363547652861d085f350d1f571801a267e78a09da490"
)
RELEASE_BUILD_IDENTITY = (
    "sha256:caf5526b8d177c5a4c60626857109f4d30989ab318900db3d00d89f5ff786b38"
)
COMMAND_TIMEOUT_SECONDS = 20
# The delegated Task scenario needs 150 loop iterations and about 576s; allow
# room for required rework coverage and variation in native command latency.
RUN_TIMEOUT_SECONDS = 900
GOAL_RUNTIME_TIMEOUT_SECONDS = 1800
MAX_GRAPH_STEPS = 192
MAX_PARALLEL_RUNTIMES = 4
CONTRACT_MANIFEST_DIGEST = (
    "sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804"
)


class RuntimeQualificationError(RuntimeError):
    """One bounded external-artifact runtime assertion failed."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def checkout_input(repository: Path, relative: Path) -> Path:
    path = repository / relative
    if relative.is_absolute() or ".." in relative.parts or path.resolve() != path:
        raise RuntimeQualificationError(f"unsafe checkout input: {relative}")
    if not path.is_file():
        raise RuntimeQualificationError(f"missing checkout input: {relative}")
    return path


def disposable_checkout(repository: Path) -> None:
    temporary_root = Path("/tmp").resolve()
    git = repository / ".git"
    podway = repository / ".podway"
    if (
        repository != repository.resolve()
        or repository != Path.cwd()
        or repository == temporary_root
        or not repository.is_relative_to(temporary_root)
        or not git.is_dir()
        or git.is_symlink()
        or any(path.is_symlink() for path in git.rglob("*"))
        or any(
            (git / name).exists() for name in ("commondir", "objects/info/alternates")
        )
        or podway.is_symlink()
        or any(
            os.path.lexists(podway / name) for name in ("runtime", "procedures/.local")
        )
    ):
        raise RuntimeQualificationError(
            "use an independent physical /tmp checkout without imported Podway runtime state"
        )


def _check_git_metadata(repository: Path) -> None:
    """Accept only the local core settings of a standalone, offline copy."""
    git = repository / ".git"
    for relative in (
        "commondir",
        "gitdir",
        "config.worktree",
        "objects/info/alternates",
        "objects/info/http-alternates",
        "info/grafts",
        "worktrees",
    ):
        if os.path.lexists(git / relative):
            raise RuntimeQualificationError(
                f"external Git metadata is forbidden: {relative}"
            )
    config = git / "config"
    if not config.is_file() or config.is_symlink() or config.stat().st_nlink != 1:
        raise RuntimeQualificationError("Git config must be an owned regular file")
    settings = {
        "repositoryformatversion": {"0"},
        "filemode": {"true"},
        "bare": {"false"},
        "logallrefupdates": {"true", "false"},
        "ignorecase": {"true", "false"},
        "precomposeunicode": {"true", "false"},
        "symlinks": {"true", "false"},
    }
    core = False
    seen = set()
    for line in config.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if not line or line.startswith(("#", ";")):
            continue
        if not core and line == "[core]":
            core = True
            continue
        match = re.fullmatch(r"([a-z]+)\s*=\s*([a-z0-9]+)", line)
        if not core or match is None:
            raise RuntimeQualificationError("unsafe local Git config")
        key, value = match.groups()
        if key in seen or value not in settings.get(key, ()):
            raise RuntimeQualificationError(f"unsafe local Git config key: {key}")
        seen.add(key)
    if not core or not {"repositoryformatversion", "bare", "filemode"} <= seen:
        raise RuntimeQualificationError("incomplete standalone Git config")
    hooks = git / "hooks"
    if hooks.is_dir() and any(
        not path.name.endswith(".sample") for path in hooks.iterdir()
    ):
        raise RuntimeQualificationError("local Git hooks are forbidden")


def check_repository(repository: Path) -> tuple[str, str]:
    """Admit only a physical, independently owned and clean fixture checkout."""
    disposable_checkout(repository)
    _check_git_metadata(repository)
    with tempfile.TemporaryDirectory(
        dir=Path("/tmp").resolve(), prefix="aquarium-podway-git-"
    ) as directory:
        environment = fixture_environment(Path(directory))

        def git(*args):
            return bounded_process(
                ["git", *args],
                cwd=repository,
                environment=environment,
                expected_exit=None,
            )

        location = git(
            "rev-parse", "--show-toplevel", "--absolute-git-dir", "--git-common-dir"
        )
        if location.returncode or location.stdout.decode().splitlines() != [
            str(repository),
            str(repository / ".git"),
            ".git",
        ]:
            raise RuntimeQualificationError(
                "compatibility requires an independent physical Git checkout"
            )
        head = git("rev-parse", "HEAD", "HEAD^{tree}")
        identities = head.stdout.decode().splitlines()
        if (
            head.returncode
            or len(identities) != 2
            or any(
                re.fullmatch(r"[0-9a-f]{40}", identity) is None
                for identity in identities
            )
        ):
            raise RuntimeQualificationError(
                "cannot bind compatibility evidence to Aquarium Git"
            )
        index = git("ls-files", "-v", "-z")
        if index.returncode or any(
            not row.startswith(b"H ") for row in index.stdout.split(b"\0") if row
        ):
            raise RuntimeQualificationError(
                "Aquarium Git index hides paths or is unreadable"
            )
        status = git("status", "--porcelain=v1", "--untracked-files=all")
        if status.returncode or status.stdout:
            raise RuntimeQualificationError(
                "cannot bind compatibility evidence to a dirty Aquarium worktree"
            )
        return identities[0], identities[1]


def fixture_environment(directory: Path) -> dict[str, str]:
    home, temporary = directory / "home", directory / "tmp"
    for path in (home, temporary):
        path.mkdir(mode=0o700, exist_ok=True)
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(temporary),
        "XDG_CONFIG_HOME": str(home / "config"),
        "XDG_CACHE_HOME": str(home / "cache"),
        "XDG_DATA_HOME": str(home / "data"),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }


def process_for_payload(code: int, payload: Any) -> subprocess.CompletedProcess[bytes]:
    return subprocess.CompletedProcess([], code, json.dumps(payload).encode(), b"")


def release_identity(completed: subprocess.CompletedProcess[bytes]) -> dict[str, Any]:
    identity = output_result(completed, "version", "podway.version-result/v2")
    if (
        identity.get("product") != "podway"
        or identity.get("version") != EXPECTED_VERSION
        or identity.get("target") != "aarch64-apple-darwin"
        or identity.get("source_commit") != RELEASE_SOURCE_COMMIT
        or identity.get("contract_manifest_schema") != "podway.contract-manifest/v2"
        or identity.get("contract_manifest_digest") != CONTRACT_MANIFEST_DIGEST
        or identity.get("build_identity") != RELEASE_BUILD_IDENTITY
    ):
        raise RuntimeQualificationError(
            f"CLI does not match the official {EXPECTED_VERSION} identity"
        )
    return identity


def bounded_process(
    arguments: list[str],
    *,
    cwd: Path,
    environment: dict[str, str] | None = None,
    stdin: bytes | None = None,
    timeout_seconds: float = COMMAND_TIMEOUT_SECONDS,
    expected_exit: int | None = 0,
) -> subprocess.CompletedProcess[bytes]:
    try:
        completed = subprocess.run(
            arguments,
            cwd=cwd,
            env=environment,
            input=stdin,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeQualificationError(
            f"command failed before completion: {Path(arguments[0]).name}: "
            f"{type(error).__name__}"
        ) from error
    if expected_exit is not None and completed.returncode != expected_exit:
        stdout = completed.stdout.decode("utf-8", errors="replace")[:1000]
        stderr = completed.stderr.decode("utf-8", errors="replace")[:1000]
        raise RuntimeQualificationError(
            f"command exited {completed.returncode}, expected {expected_exit}: "
            f"{Path(arguments[0]).name}; stdout={stdout!r}; stderr={stderr!r}"
        )
    return completed


def json_payload(completed: subprocess.CompletedProcess[bytes]) -> dict[str, Any]:
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        stdout = completed.stdout.decode("utf-8", errors="replace")[:1000]
        stderr = completed.stderr.decode("utf-8", errors="replace")[:1000]
        raise RuntimeQualificationError(
            "Podway did not return one JSON value: "
            f"stdout={stdout!r}; stderr={stderr!r}"
        ) from error
    if not isinstance(payload, dict):
        raise RuntimeQualificationError("Podway JSON output must be an object")
    return payload


def output_result(
    completed: subprocess.CompletedProcess[bytes],
    command: str,
    result_schema: str,
) -> dict[str, Any]:
    payload = json_payload(completed)
    result = payload.get("result")
    if (
        payload.get("schema") != OUTPUT_SCHEMA
        or payload.get("command") != command
        or not isinstance(result, dict)
        or result.get("schema") != result_schema
    ):
        raise RuntimeQualificationError(
            f"unexpected {command} result envelope or schema: "
            f"command={payload.get('command')!r}; "
            f"result_schema={result.get('schema') if isinstance(result, dict) else None!r}"
        )
    return result


def mutation_observation(completed, command, mutation_schema):
    """Validate a combined response; submission history remains caller-owned."""
    result = output_result(completed, command, "podway.mutation-observation-result/v2")
    mutation = result.get("mutation_result")
    observation = result.get("observation")
    sequence = result.get("workspace_sequence")
    if (
        completed.returncode != 0
        or not isinstance(mutation, dict)
        or mutation.get("schema") != mutation_schema
        or not isinstance(observation, dict)
        or observation.get("schema") != OBSERVATION_SCHEMA
        or type(sequence) is not int
        or not 0 <= sequence <= 2**64 - 1
    ):
        raise RuntimeQualificationError("combined mutation observation is incompatible")
    return observation


def error_code(completed: subprocess.CompletedProcess[bytes]) -> str:
    payload = json_payload(completed)
    code = payload.get("code")
    if payload.get("schema") != ERROR_SCHEMA or not isinstance(code, str):
        raise RuntimeQualificationError("Podway failure did not use podway.error/v2")
    return code


def workspace_removal_result(
    completed: subprocess.CompletedProcess[bytes],
    worktree_root: str,
    workspace_uuid: str | None,
) -> dict[str, Any]:
    result = output_result(
        completed, "workspace.remove", "podway.workspace-removal-result/v2"
    )
    if result != {
        "schema": "podway.workspace-removal-result/v2",
        "worktree_root": worktree_root,
        "workspace_uuid": workspace_uuid,
        "podway_directory_removed": workspace_uuid is not None,
        "already_absent": workspace_uuid is None,
    } or any(
        type(result.get(field)) is not bool
        for field in (
            "podway_directory_removed",
            "already_absent",
        )
    ):
        raise RuntimeQualificationError(
            "workspace removal did not return the exact expected result"
        )
    return result


def private_directory(path: Path) -> None:
    path.mkdir(mode=0o700)
    path.chmod(0o700)


LOCAL = Path(".podway/procedures/.local")
GOAL = {
    "goal": "Exercise the approved runtime fixture.",
    "criteria": [
        {"id": "first", "statement": "Return approved work."},
        {"id": "second", "statement": "Keep closeout authority exact."},
    ],
}


class GoalRuntimeFixture:
    def __init__(self, directory, binary, trace, *, family="goal"):
        self.directory = directory
        self.directory.mkdir()
        self.environment = fixture_environment(directory)
        self.binary = binary
        self.trace = trace
        self.calls = 0
        self.role_reservations = {}
        self.family = family
        self.entrypoint = {
            "goal": "epic-handler",
            "task": "task-handler",
            "validation": "epic-validator",
        }[family]
        owner = f"aquarium:{self.entrypoint}"
        self.git("-c", "init.defaultBranch=main", "init", "-q")
        self.git(
            "-c",
            "user.name=Aquarium Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "--allow-empty",
            "-qm",
            "Fixture baseline",
        )
        self.initialization_key = f"fixture-init-{uuid4()}"
        self.native("init", "--idempotency-key", self.initialization_key)
        self.client = NativeClient(
            directory, binary, environment=self.environment, generation=3
        )
        self.workspace = self.native("workspace", "show")["workspace"]["uuid"]
        record = next(
            row
            for _, row in source_records(generation=3)
            if row["base"]["id"] == f"aquarium-{family}-v3"
        )
        base, group, self.binding = read_pair_package(record)
        (directory / LOCAL).mkdir(exist_ok=True)
        self.base = self.write("base.yaml", base)
        self.group = self.write("group.yaml", group)
        self.binding_file = self.write("binding.json", canonical_json(self.binding))
        self.fixture_evidence = self.write(
            "fixture-evidence.json", b'{"kind":"synthetic-store-18-smoke-evidence"}'
        )
        self.candidate = sha256(self.fixture_evidence.read_bytes())
        pair = definition_id(self.binding)
        keys = pair_key(self.binding)
        self.packet = {
            "workspace": self.workspace,
            "bundle_id": pair,
            "pairs": {pair: {"base_key": list(keys[0]), "group_key": list(keys[1])}},
            "journal_root": str(LOCAL / "requests"),
            "pending_operations": [],
            "reservations": {},
            "writers": [],
            "review_receipts": [],
            "working_copy_basis": {
                "descriptor": "Fixture candidate",
                "digest": self.candidate,
            },
            "remaining_review_authority": "work-unit",
            "candidate": self.candidate,
            "workflow_owner": owner,
            "consumed_grants": [],
        }
        self.assignment = {
            "schema": "aquarium.assignment/v3",
            "role": "executor",
            "purpose": "Store 18 fixture",
            "instructions": "Operate one disposable fixture.",
            "checkpoint": "fixture",
            "work": {
                "repository": str(directory),
                "workflow_owner": owner,
            },
            "target": {
                "procedure_plan": {
                    "generation": 3,
                    "family": family,
                    "entrypoint": self.entrypoint,
                }
            },
            "authority": {
                "allowed": ["fixture runtime operations"],
                "excluded": ["external operations"],
                "review": {"route": "mulgae"},
                "preparation": {
                    "native_authoring": True,
                    "roots": [".podway/procedures"],
                    "write_root": ".podway/procedures",
                },
            },
            "native": {"harness": "fixture"},
            "procedure": None,
            "evidence": [],
            "gaps": [],
            "deliverables": ["Smoke evidence"],
            "success_criteria": ["Current fenced native state"],
        }
        self.manage(
            "inspect",
            "--graph",
            "--source",
            str(self.base),
            "--group",
            str(self.group),
            "--binding",
            str(self.binding_file),
        )
        retained = self.manage(
            "retain",
            "--source",
            str(self.base),
            "--group",
            str(self.group),
            "--binding",
            str(self.binding_file),
            "--write-root",
            ".podway/procedures",
        )
        assert retained["bundle_id"] == pair
        self.database = next(
            path
            for path in (directory / ".podway/runtime").rglob("*")
            if path.is_file() and path.read_bytes()[:16] == b"SQLite format 3\x00"
        )
        with closing(
            sqlite3.connect(self.database.as_uri() + "?mode=ro", uri=True)
        ) as database:
            assert database.execute("pragma user_version").fetchone() == (
                EXPECTED_STORE_GENERATION,
            )

    def write(self, name, data):
        path = self.directory / LOCAL / name
        path.write_bytes(data)
        return path

    def pin(self, name, value):
        raw = canonical_json(value)
        file = self.write(name, raw)
        return {
            "path": file.relative_to(self.directory).as_posix(),
            "bytes": len(raw),
            "sha256": sha256(raw),
            "media_type": "application/json",
        }

    def git(self, *args):
        return subprocess.run(
            ["git", *args],
            cwd=self.directory,
            env=self.environment,
            check=True,
            capture_output=True,
            timeout=15,
        ).stdout

    def native(self, *args, error=None):
        result = subprocess.run(
            [
                str(self.binary),
                "--contract-generation",
                "2",
                "--worktree",
                str(self.directory),
                "--json",
                *args,
            ],
            cwd=self.directory,
            env=self.environment,
            capture_output=True,
            timeout=15,
            check=False,
        )
        value = json.loads(result.stdout)
        if error is not None:
            if result.returncode == 0 or value.get("code") != error:
                raise RuntimeQualificationError(f"expected native {error}: {value}")
        elif result.returncode:
            raise RuntimeError((args, value))
        return value

    def manage(
        self,
        action,
        *args,
        failure=None,
        lose_response=False,
        native_refusal=None,
        external_start_race=False,
    ):
        self.calls += 1
        qualification = self.write(
            "qualification.json",
            canonical_json({"assignment": self.assignment, "v3_runtime": self.packet}),
        )
        launcher = [str(SHARED / "manage_adaptive_procedure.py")]
        if lose_response:
            launcher = [
                "-c",
                """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
from adaptive_native_runtime import NativeRuntimeClient, BundleError
from manage_adaptive_procedure import main
execute = NativeRuntimeClient.execute
def drop(self, request):
    execute(self, request)
    Path('.podway/procedures/.local/lost-native-stdout').write_text(request.digest)
    raise BundleError('runtime-failure', 'Injected response loss after real Podway success')
NativeRuntimeClient.execute = drop
raise SystemExit(main())
""",
                str(SHARED),
            ]
        if native_refusal:
            launcher = [
                "-c",
                """
import json, sys
from dataclasses import replace
sys.path.insert(0, sys.argv.pop(1))
code = sys.argv.pop(1)
import adaptive_execution as execution
from adaptive_definitions import canonical_json
from manage_adaptive_procedure import main
build = execution.scoped_build_request
def refused_request(*args):
    request, metadata = build(*args)
    value = json.loads(request.stdin)
    identity = json.loads(request.identity)
    if code == 'SESSION_REVISION_CONFLICT':
        value['context']['cursor']['session_revision'] += 1
        identity['fences']['session_revision'] += 1
    elif code == 'ITEM_REVISION_CONFLICT':
        value['operations'][0]['expected_item_revision'] += 1
        identity['body'][0]['expected_item_revision'] += 1
    elif code == 'REQUEST_INVALID':
        value['unexpected_field'] = True
    else:
        raise AssertionError(code)
    return replace(request, stdin=canonical_json(value), identity=canonical_json(identity)), metadata
execution.scoped_build_request = refused_request
raise SystemExit(main())
""",
                str(SHARED),
                native_refusal,
            ]
        if external_start_race:
            launcher = [
                "-c",
                """
import sys
sys.path.insert(0, sys.argv.pop(1))
from adaptive_native_runtime import NativeRuntimeClient
from manage_adaptive_procedure import main

execute = NativeRuntimeClient.execute
def race(self, request):
    args = list(request.argv)
    args.remove("--with-observation")
    args[args.index("--idempotency-key") + 1] = "external-start"
    self.client.read(args, "session.start", None)
    self.client.read(
        ["begin", "--goal", "External race", "--criterion", "one=Close fixture",
         "--idempotency-key", "external-begin"], "session.begin", None,
    )
    self.client.read(
        ["cancel", "--reason", "External terminal change", "--idempotency-key",
         "external-cancel"], "session.cancel", None,
    )
    self.client.read(
        ["disposition", "not-required", "--reason", "External owner disposition",
         "--idempotency-key", "external-disposition"], "session.terminal_disposition", None,
    )
    return execute(self, request)

NativeRuntimeClient.execute = race
raise SystemExit(main())
""",
                str(SHARED),
            ]
        result = subprocess.run(
            [
                sys.executable,
                "-E",
                "-s",
                "-B",
                *launcher,
                action,
                "--generation",
                "3",
                "--repository",
                str(self.directory),
                "--root",
                ".podway/procedures",
                "--entrypoint",
                self.entrypoint,
                "--qualification",
                str(qualification),
                "--podway",
                str(self.binary),
                *args,
            ],
            cwd=self.directory,
            env=self.environment,
            capture_output=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
        try:
            value = json.loads(result.stdout)
        except ValueError as error:
            raise RuntimeError((action, result.stderr.decode())) from error
        if failure:
            assert result.returncode == 2 and value["status"] == failure, value
        elif result.returncode:
            raise RuntimeError((self.directory.name, action, self.calls, value))
        return value

    def observation(self):
        return self.client.observe(if_workspace_uuid=self.workspace)

    def settle(self, cursor):
        basis = self.packet["working_copy_basis"]
        records = {
            "admission": {"surfaces": []},
            "dispatch": {"operations": {}},
            "channel": {"operations": {}, "pending": []},
            "continuation": {
                "operations": {},
                "pending": [],
                "active_writer": None,
                "candidate": self.candidate,
                "working_copy_basis": basis,
                "cursor": cursor,
            },
        }
        self.assignment["native"]["settlement_ledgers"] = {
            key: self.pin(
                f"settlement-{key}.json",
                {
                    "work": self.assignment["work"],
                    "workspace": self.workspace,
                    **record,
                },
            )
            for key, record in records.items()
        }
        self.packet["settlement"] = {
            "cursor": cursor,
            "workspace": self.workspace,
            "inventory": {
                surface: {
                    "state": "unused",
                    "reference": "Fixture dispatch ledger",
                    "reservations": [],
                }
                for surface in ("native", "herdr-tui", "herdr-core", "herdr-zcode")
            },
            "pending_operations": [],
            "active_writer": None,
            "candidate": self.candidate,
            "working_copy_basis": basis,
            "operations": {},
        }

    def record_role_original(self, expected, operation, body, key):
        frame = {
            "repository": str(self.directory),
            "workspace": self.workspace,
            "attempt": expected["cursor"]["attempt"],
            "goal_revision": expected["cursor"]["goal_revision"],
            "operation_digest": operation["digest"],
            "role": operation["role"],
            "candidate": self.candidate,
        }
        actor = {
            "route": "native",
            "runtime_session": "fixture-runtime",
            "public_handle": f"fixture-{operation['role']}",
        }
        issued = {
            "assignment": self.assignment | {"native": {"harness": "fixture"}},
            "frame": frame,
            "actor": actor,
            "operation": key,
        }
        if (
            operation["role"] == "executor"
            and frame["attempt"]["node"] in {"implement", "deliver-work"}
            and not self.packet["writers"]
        ):
            issued["assignment"]["authority"] = self.assignment["authority"] | {
                "effects": ["work"]
            }
            self.packet["writers"] = [actor["public_handle"]]
        self.retain_role(issued, {"issued": issued, "records": body["operations"]})
        self.packet["recording_assignment"] = {
            "reservation": key,
            "attempt": frame["attempt"],
            "operation_digest": operation["digest"],
            "role": operation["role"],
        }

    def retain_role(self, issued, response=None):
        key, actor = issued["operation"], issued["actor"]
        request = {"reference": key, "bytes": canonical_json(issued).decode()}
        reservation = {
            "assignment": issued["assignment"],
            "instance": actor,
            "scoped_frame": issued["frame"],
            "request": request,
        }
        if response is not None:
            report = canonical_json(response).decode()
            reservation["original"] = {
                "body": report,
                "receipt": {"reference": key, "body_sha256": sha256(report.encode())},
                "instance": actor,
                "request": request,
                "media_type": "application/json",
                "status": "complete",
            }
            reservation["settlement"] = {
                "request": request,
                "instance": actor,
                "ready": True,
                "basis": "current-observation",
                "operation": {"reference": key, "settled": True, "status": "completed"},
                "outputs": [],
                "modifying_descendants": [],
            }
        self.role_reservations[key] = reservation
        self.assignment["native"]["scoped_role_ledger"] = self.pin(
            "scoped-role-ledger.json",
            {"workspace": self.workspace, "reservations": self.role_reservations},
        )

    def apply(
        self,
        command,
        data=None,
        *,
        source="coordinator",
        check_lookup=False,
        failure=None,
        stale=None,
        lose_response=False,
        native_refusal=None,
        external_start_race=False,
        **extra,
    ):
        context = self.manage("context")
        assert "mutation_templates" not in json.dumps(context)
        expected = context["expected"]
        if (
            command
            in {
                "session.start",
                "session.start_replace",
                "session.begin",
                "session.terminal_disposition",
            }
            or command == "goal.revise"
            and data.get("reactivate")
        ):
            expected["operation"] = None
        if stale:
            expected["cursor"] = stale
        body = data or {}
        key = f"fixture-{self.calls}-{command}"
        application = {
            "schema": "aquarium.adaptive-apply-input/v1",
            "command": command,
            "expected": expected,
            "input": body,
            "idempotency_key": key,
        }
        authorization = {
            "command": command,
            "expected": expected,
            "input_digest": sha256(canonical_json(body)),
            "source": source,
            "reference": "Fixture authorization of this exact request",
            "consumed": False,
            "scope": "in-scope",
            **extra,
        }
        self.packet["authorizations"] = [authorization]
        self.settle(expected["cursor"])
        if (
            context.get("operation")
            and command == "item.record_many"
            and context["operation"]["role"] != "coordinator"
        ):
            operation = context["operation"]
            self.record_role_original(expected, operation, body, key)
        path = self.write("apply.json", canonical_json(application))
        args = ["--operation-input", str(path)]
        if (
            command == "session.start_replace"
            or command == "session.start"
            and expected["cursor"]
        ):
            consent = self.write(
                "consent.json",
                canonical_json(
                    {
                        name: authorization[name]
                        for name in ("reference", "expected", "input_digest", "source")
                    }
                ),
            )
            args.extend(("--consent", str(consent)))
        value = self.manage(
            "apply",
            *args,
            failure=failure,
            lose_response=lose_response,
            native_refusal=native_refusal,
            external_start_race=external_start_race,
        )
        if lose_response:
            marker = self.directory / LOCAL / "lost-native-stdout"
            assert marker.read_text() == value["request_digest"]
            assert (
                value["cursor"]["session_revision"]
                == expected["cursor"]["session_revision"] + 1
            )
            marker.unlink()
        if failure:
            refusal = {}
            if native_refusal:
                journal = scoped_store_journal(self.directory, self.workspace)
                name = sha256(key.encode()).split(":")[1] + ".json.state"
                state = json.loads((journal / name).read_bytes())
                assert state["status"] == "refused" and state["code"] == failure
                assert not self.native("outcome", "lookup", "--idempotency-key", key)[
                    "result"
                ]["found"]
                assert self.observation()["cursor"] == expected["cursor"]
                refusal = {
                    "journal_state": state["status"],
                    "native_exit_status": state["details"]["native_exit_status"],
                }
            if external_start_race:
                journal = scoped_store_journal(self.directory, self.workspace)
                name = sha256(key.encode()).split(":")[1] + ".json.state"
                state = json.loads((journal / name).read_bytes())
                assert state["status"] == "incident" and state["code"] == failure
                details = state["details"]
                assert details["pre_start"]["archive_ids"] == []
                assert details["post_start"]["archive_ids"] == [
                    details["archived_predecessor"]["session_id"]
                ]
                assert (
                    self.observation()["cursor"]["session"]
                    == details["prepared_session"]
                )
                refusal = {
                    "journal_state": "incident",
                    "external_auto_archive_verified": True,
                }
            self.trace.append(
                {
                    "fixture": self.directory.name,
                    "command": command,
                    "refusal": value["status"],
                    **refusal,
                }
            )
            return value
        if check_lookup:
            lookup = self.native("outcome", "lookup", "--idempotency-key", key)[
                "result"
            ]
            assert lookup["outcome"]["request_digest"] == value["request_digest"], (
                command,
                key,
                lookup["outcome"]["request_digest"],
                value["request_digest"],
            )
            assert lookup["outcome"]["scope"] == value["outcome_scope"]
            # Discard the calling-process response and recover with the original input.
            recovered = self.manage("apply", *args)
            assert recovered == {**value, "status": "recovered"}, (value, recovered)
        self.trace.append(
            {
                "fixture": self.directory.name,
                "command": command,
                "session": value["cursor"]["session"],
                "revision": value["cursor"]["session_revision"],
                "goal_revision": value["cursor"]["goal_revision"],
                "group": value["cursor"]["selected_group"],
                "node": (value["cursor"]["attempt"] or {}).get("node"),
                "lifecycle": value["lifecycle"],
                "request_digest": value["request_digest"],
                "outcome_scope": value["outcome_scope"],
                "lookup_verified": check_lookup,
                **({"response_loss_injected": True} if lose_response else {}),
                **(
                    {"execution_status": value["execution_status"]}
                    if "execution_status" in value
                    else {}
                ),
            }
        )
        return value

    def start(self):
        self.apply(
            "session.start",
            {"title": "Disposable Goal", "existing": "absent"},
            source="user",
            check_lookup=True,
        )
        self.apply("session.begin", GOAL, check_lookup=True)

    def record(
        self, values=None, *, check_lookup=False, native_refusal=None, failure=None
    ):
        view = self.observation()
        index = {item["id"]: item for item in view["guidance"]["definition"]["items"]}
        current = {item["item"]: item["revision"] for item in view["items"]}
        rows = []
        for name, value in (
            values or {name: None for name, spec in index.items() if spec["required"]}
        ).items():
            kind = index[name]["type"]
            if kind == "artifact":
                record = {
                    "type": kind,
                    "path": (
                        value if isinstance(value, Path) else self.fixture_evidence
                    )
                    .relative_to(self.directory)
                    .as_posix(),
                    "media_type": "application/json",
                }
            elif kind == "check_result":
                basis = {
                    "descriptor": "Fixture candidate and scope",
                    "digest": self.candidate,
                }
                record = {
                    "type": kind,
                    "operation_id": index[name]["operation_id"],
                    "operation_digest": index[name]["operation_digest"],
                    "input_basis": basis,
                    "executor": {"name": "aquarium-fixture", "version": "1"},
                    "outcome": value.get("outcome", "pass")
                    if isinstance(value, dict)
                    else value or "pass",
                    "summary": "Disposable fixture evidence",
                    "output_digest": value["output_digest"]
                    if isinstance(value, dict)
                    else self.candidate,
                }
                if name.endswith("plan-assessment-check"):
                    cursor = view["cursor"]
                    attempt = cursor["attempt"]["attempt"]
                    evaluator = "fixture-independent-plan-evaluator"
                    operation = f"fixture-{attempt}-{name}"
                    common = {
                        "target": {
                            "design_attempt": attempt,
                            "input_basis": basis,
                            "check_item": name,
                        },
                        "native": {"public_handle": evaluator, "operation": operation},
                        "checkpoint": "plan",
                        "work": {
                            "repository": str(self.directory),
                            "assignment_scope": "plan",
                        },
                    }
                    issued = common | {
                        "schema": "aquarium.assignment/v3",
                        "role": "evaluator",
                        "success_criteria": ["fixture-plan"],
                    }
                    assignment = self.pin(f"{attempt}-{name}-assignment.json", issued)
                    origin = {
                        "assignment": issued,
                        "frame": {
                            "issuer": "coordinator",
                            "repository": str(self.directory),
                            "workspace": self.workspace,
                            "attempt": cursor["attempt"],
                            "goal_revision": cursor["goal_revision"],
                            "role": "evaluator",
                            "assignment_sha256": assignment["sha256"],
                        },
                        "operation": operation,
                        "actor": {
                            "route": "native",
                            "runtime_session": "fixture-runtime",
                            "public_handle": evaluator,
                        },
                    }
                    report = common | {
                        "schema": "aquarium.evaluator-assessment/v3",
                        "assignment": assignment,
                        "issued": origin,
                        "verdict": "pass",
                        "checkpoint_result": "pass",
                        "authority": {"effects": []},
                        "criteria": [{"id": "fixture-plan", "state": "met"}],
                        "findings": [],
                    }
                    original = self.pin(f"{attempt}-{name}-report.json", report)
                    self.retain_role(origin, report)
                    record["output_digest"] = original["sha256"]
                    self.packet.setdefault("plan_assessments", {})[name] = {
                        "design_attempt": attempt,
                        "input_basis": basis,
                        "output_digest": original["sha256"],
                        "evaluator": evaluator,
                        "operation": operation,
                        "assignment": assignment,
                        "original": original,
                    }
            else:
                record = {"type": kind, "value": value}
            rows.append(
                {
                    "item_id": name,
                    "expected_item_revision": current[name],
                    "record": record,
                }
            )
        return self.apply(
            "item.record_many",
            {"operations": rows},
            check_lookup=check_lookup,
            failure=failure or native_refusal,
            native_refusal=native_refusal,
        )

    def action(self, values=None):
        self.record(values)
        return self.apply("session.complete")

    def decide(self, option, *, source="coordinator", **extra):
        return self.apply(
            "session.decide",
            {
                "option": option,
                "reason": "The current fixture evidence admits this route.",
            },
            source=source,
            **extra,
        )

    def activate(self, count, predecessor=None, *, failure=None, assessment_fault=None):
        self.record(
            {
                "scope-evidence": None,
                "team-roster": None,
                "consumed-review-ordinals": count,
                "remaining-review-authority": "work-unit"
                if count < 3
                else "confirmation"
                if count == 3
                else "direction-required",
                "plan-assessment-check": None,
            },
            check_lookup=True,
        )
        if assessment_fault:
            assessment_fault(self.packet["plan_assessments"]["plan-assessment-check"])
        before = self.observation()["cursor"] if failure else None
        result = self.apply(
            "group.activate",
            {
                "group_bundle_id": self.packet["bundle_id"],
                "predecessor": predecessor,
                "prior_work": []
                if predecessor is None
                else [
                    {
                        "group_execution_id": predecessor,
                        "choice": "revalidate",
                        "rationale": "Confirm the original candidate against the revised plan.",
                    }
                ],
            },
            check_lookup=failure is None,
            failure=failure,
        )
        if failure and self.observation()["cursor"] != before:
            raise RuntimeQualificationError(
                "refused Group activation changed the cursor"
            )
        return result

    def work(self, *, stop=False):
        if self.family == "validation":
            self.action({"audit-basis": None, "audit-basis-confirmed": True})
            self.action(
                {
                    "assessment-verdict": "incomplete" if stop else "success",
                    "assessment-stage": "not-scored",
                    "assessment-score": 0,
                }
            )
            self.decide("request-direction" if stop else "acceptable")
            return
        self.action()
        if self.family == "task":
            self.action()
            self.action({"verification-evidence": None, "verification-state": "passed"})
        else:
            self.action()
        self.action(
            {
                "assessment-verdict": "incomplete" if stop else "success",
                "assessment-stage": "not-scored",
                "assessment-score": 0,
            }
        )
        if self.family == "task":
            self.record({"followup-kind": "none"})
        self.decide("request-direction" if stop else "acceptable")
        if self.family == "task" and not stop:
            self.action()

    def review(
        self,
        ordinal,
        *,
        provider="mulgae",
        direction="standard",
        fail=False,
        status=None,
        refusal=None,
        decision=None,
        source=None,
    ):
        if status is None:
            status = "approved" if provider == "waived" else "completed"
        review_attempt = self.observation()["cursor"]["attempt"]
        original = {
            "provider": provider,
            "ordinal": ordinal,
            "candidate": self.candidate,
            "operation": f"fixture-review-{ordinal}-{provider}",
            "status": status,
        }
        if provider == "waived":
            original["source"] = source or "user"
        if provider == "mulgae" and status == "completed":
            original["publication_receipt"] = f"fixture-mulgae-publication-{ordinal}"
            original["settlement_receipt"] = self.pin(
                f"review-{ordinal}-settlement.json",
                {
                    "schema": "aquarium.technical-review-settlement/v1",
                    "status": "settled",
                    "publication": "committed",
                    "attempt": review_attempt,
                    "publication_receipt": original["publication_receipt"],
                    "findings_digest": sha256(canonical_json([])),
                    **{
                        field: original[field]
                        for field in ("candidate", "provider", "operation", "ordinal")
                    },
                },
            )
        pin = self.pin(f"review-{ordinal}-{provider}-original.json", original)
        review = self.write(
            f"review-{ordinal}-{provider}.json",
            canonical_json(original | {"attempt": review_attempt, "original": pin}),
        )
        route_ok = status == ("approved" if provider == "waived" else "completed")
        records = {
            "review-evidence": review,
            "review-summary": f"Synthetic {status} {provider} technical review",
            "review-ordinal": ordinal,
            "review-route-binding-check": {
                "output_digest": pin["sha256"],
                "outcome": "pass" if route_ok else "inconclusive",
            },
            "review-direction": direction,
        }
        if refusal:
            before = self.observation()
            result = self.record(records, failure=refusal)
            assert self.observation() == before
            assert "exact ordinal" in result["message"]
            return result
        self.action(records)
        self.packet["review_receipts"].append(
            {
                "attempt": review_attempt,
                "ordinal": ordinal,
                "operation": original["operation"],
                "provider": provider,
                "candidate": self.candidate,
            }
        )
        producer = self.observation()["cursor"]["attempt"]
        verdict = (
            "failure"
            if fail
            else "rework"
            if decision in {"correct-work-unit", "await-direction", "budget-exhausted"}
            else "success"
        )
        self.record(
            {
                "assessment-verdict": verdict,
                "assessment-stage": "scored" if fail else "not-scored",
                "assessment-score": 85 if fail else 0,
            }
        )
        before = self.observation()
        self.apply("session.complete")
        if not fail:
            extra = (
                {"id": f"fixture-rework-{ordinal}"}
                if decision == "correct-work-unit"
                else {}
            )
            return self.decide(decision or "reviewed", **extra)
        self.packet["phase_assessment"] = {
            "producer": producer,
            "candidate": self.candidate,
            "original_digest": self.candidate,
            "components": {"structural": 45, "correction": 25, "progress": 15},
            "structural_defect": "Fixture work is bound to the wrong execution order.",
        }
        self.packet["decision_entry"] = {
            "next_decision_entry": before["next_decision_entry"],
            "node": "decide-final-review"
            if self.family == "validation"
            else "decide-review",
            "scope": producer["scope"],
            "session": producer["session"],
            "goal_revision": before["cursor"]["goal_revision"],
        }
        return self.apply(
            "group.replan",
            {"option": "replan", "reason": "Replace the fixture Group in scope."},
            check_lookup=True,
        )

    def stop_and_base_replan(self, *, anchor):
        """Exercise the managed stop -> Base approve-closeout (replan-requested) fallback."""
        self.action(
            {
                "user-direction": "stop",
                "scope-unchanged": "in-scope",
                "direction-evidence": None,
            }
        )
        self.decide("stop", source="user")
        stopped = self.finish_group("stopped")
        assert stopped["execution_status"] == "stopped"
        self.action()
        self.action(
            {
                "evaluator-assessment": None,
                "evaluator-applicability": "fail",
                "evaluator-unmet-criteria": 1,
                "evaluator-unverified-criteria": 0,
                "evaluator-final-outcome": "not-achieved",
            }
        )
        self.decide("record-nonachievement")
        self.action()
        self.apply(
            "goal.assess_criteria",
            {
                "assessments": [
                    {
                        "criterion": row["id"],
                        "status": "unsatisfied",
                        "reason": "Stopped pending Base replan for route change.",
                        "citations": [],
                    }
                    for row in GOAL["criteria"]
                ]
            },
            source="evaluator",
            check_lookup=True,
        )
        self.decide("not-achieved")
        self.action(
            {
                "verify-achieved-status": "not-passed",
                "current-goal-outcome": "not-achieved",
                "closeout-candidate-binding": "fail",
                "closeout-direction": "replan-requested",
                "closeout-basis": None,
                "acceptance-source": "user",
                "scope-unchanged": "in-scope",
            }
        )
        active = self.observation()
        prior_group = active["cursor"]["selected_group"]
        self.packet["decision_entry"] = {
            "next_decision_entry": active["decision_entry"],
            "node": "approve-closeout",
            "scope": {"kind": "base"},
            "session": active["cursor"]["session"],
            "goal_revision": active["cursor"]["goal_revision"],
        }
        replan = self.apply(
            "group.replan",
            {
                "option": "replan-requested",
                "reason": "Replan within scope after disputed review stop.",
            },
            source="user",
            check_lookup=True,
        )
        assert replan["receipt"]["execution_id"] == prior_group
        assert replan["cursor"]["attempt"]["node"] == anchor
        return prior_group

    def finish_group(self, status):
        values = {
            "execution-status": status,
            "completion-boundary": "pass" if status == "completed" else "fail",
            "review-route-binding-check": "pass"
            if status == "completed"
            else "inconclusive",
            "candidate-evidence": None,
            "hardening-disposition": "none",
        }
        if status == "completed":
            values.update(
                {
                    "candidate-digest": self.candidate,
                    "verification-evidence": None,
                    "review-evidence": None,
                }
            )
        else:
            values["stop-evidence"] = None
        self.record(values)
        return self.apply("group.return", check_lookup=True)

    def proof(self, *, direction="approved"):
        self.action()
        self.action(
            {
                "evaluator-assessment": None,
                "evaluator-applicability": None,
                "evaluator-unmet-criteria": 0,
                "evaluator-unverified-criteria": 0,
                "evaluator-final-outcome": "achieved",
            }
        )
        self.decide("verify-achieved")
        self.action()
        for criterion in GOAL["criteria"]:
            row = {
                "criterion": criterion["id"],
                "status": "satisfied",
                "reason": "Applicable original fixture proof.",
                "citations": [{"kind": "local", "node": "goal-commit-proof"}],
            }
            self.apply(
                "goal.assess_criteria",
                {"assessments": [row]},
                source="evaluator",
                check_lookup=True,
            )
        self.decide("achieved")
        self.action(
            {
                "verify-achieved-status": "passed",
                "current-goal-outcome": "achieved",
                "closeout-candidate-binding": None,
                "closeout-direction": direction,
                "closeout-basis": None,
                "acceptance-source": "user",
                "scope-unchanged": "in-scope",
                "accepted-target": self.candidate,
            }
        )

    def owner_effect(self, cursor, grant, kind, perform):
        self.settle(cursor)
        self.assignment["native"]["scoped_effect_grants"] = self.pin(
            "owner-grants.json",
            {
                "workspace": self.workspace,
                "work": self.assignment["work"],
                "grants": {grant["id"]: grant} if "id" in grant else {},
            },
        )
        return apply_owner_effect(
            self.client,
            roots=[".podway/procedures"],
            entrypoint="epic-handler",
            qualification={"assignment": self.assignment, "v3_runtime": self.packet},
            expected=cursor,
            grant_id=grant.get("id"),
            kind=kind,
            perform=perform,
        )

    def closeout(self, label="fixture"):
        decision = self.observation()["cursor"]["attempt"]
        self.decide("approved", source="user")
        self.record()
        cursor = self.observation()["cursor"]
        approval = {
            "decision_attempt": decision,
            "active_attempt": cursor["attempt"],
            "option": "approved",
            "candidate": self.candidate,
            "trace": [decision, cursor["attempt"]],
        }
        self.packet["effect_approval"] = approval
        postimage = self.directory / "approved-closeout.txt"
        paths = [postimage.name]
        raw = f"Approved {label} record\n".encode()

        def git_object(kind, contents):
            return sha1(f"{kind} {len(contents)}\0".encode() + contents).digest()

        target_tree = git_object(
            "tree",
            b"100644 " + postimage.name.encode() + b"\0" + git_object("blob", raw),
        ).hex()
        baseline = scoped_git_images(self.directory, paths)
        scope = {"target": self.candidate, "paths": paths, "attempt": cursor["attempt"]}
        stage = scope | {
            "id": f"{label}-stage",
            "kind": "stage",
            "before": baseline,
            "operation": f"{label}-owner-stage",
        }
        retry_cursor = cursor | {
            "attempt": cursor["attempt"] | {"attempt": decision["attempt"]}
        }

        def forbidden(*_):
            raise AssertionError("Stale effect owner executed a write")

        try:
            self.owner_effect(retry_cursor, stage, "stage", forbidden)
        except ValueError:
            assert scoped_git_images(self.directory, paths) == baseline
        else:
            raise AssertionError("Stale effect owner was accepted")
        records = scope | {
            "id": f"{label}-records",
            "kind": "records",
            "before": baseline,
            "after": {postimage.name: sha256(raw)},
            "operation": f"{label}-owner-records",
        }
        self.owner_effect(
            cursor, records, "records", lambda: postimage.write_bytes(raw)
        )
        stage["before"] = scoped_git_images(self.directory, paths)
        self.owner_effect(
            cursor, stage, "stage", lambda selected: self.git("add", "--", *selected)
        )
        trailers = {
            "Aquarium-Workflow": "aquarium:epic-handler",
            "Aquarium-Epic": "EPIC-050",
            "Aquarium-Task": "none",
        }
        commit_grant = scope | {
            "id": f"{label}-closeout",
            "kind": "commit",
            "parent": baseline["head"],
            "tree": target_tree,
            "before": scoped_git_images(self.directory, paths),
            "trailers": trailers,
            "operation": f"{label}-owner-commit",
        }

        def task_commit():
            self.git(
                "-c",
                "user.name=Aquarium Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "core.hooksPath=/dev/null",
                "commit",
                "-qm",
                "Fixture closeout",
                "-m",
                "\n".join(f"{key}: {value}" for key, value in trailers.items()),
            )

        verified, receipt = self.owner_effect(
            cursor, commit_grant, "commit", task_commit
        )
        self.packet["effect_grants"] = {f"{label}-closeout": verified}
        self.packet["effect_receipts"] = [receipt]
        commit = receipt["commit"]
        self.packet["consumed_grants"].extend(
            [
                f"{label}-records",
                f"{label}-stage",
                f"{label}-closeout",
            ]
        )
        assert self.apply("session.complete")["lifecycle"] == "completed"
        return commit

    def stopped_base_closeout(self):
        paths = ["approved-closeout.txt"]
        baseline = scoped_git_images(self.directory, paths)
        self.action()
        self.action(
            {
                "evaluator-assessment": None,
                "evaluator-applicability": "fail",
                "evaluator-unmet-criteria": 2,
                "evaluator-unverified-criteria": 0,
                "evaluator-final-outcome": "not-achieved",
            }
        )
        self.apply(
            "session.decide",
            {"option": "verify-achieved", "reason": "Deliberate incorrect proof"},
            failure="authority-required",
        )
        self.decide("record-nonachievement")
        self.action()
        self.apply(
            "goal.assess_criteria",
            {
                "assessments": [
                    {
                        "criterion": row["id"],
                        "status": "unsatisfied",
                        "reason": "Stopped before delivery.",
                        "citations": [],
                    }
                    for row in GOAL["criteria"]
                ]
            },
            source="evaluator",
            check_lookup=True,
        )
        self.decide("not-achieved")
        self.action(
            {
                "verify-achieved-status": "not-passed",
                "current-goal-outcome": "not-achieved",
                "closeout-candidate-binding": "fail",
                "closeout-direction": "stopped",
                "closeout-basis": None,
                "acceptance-source": "user",
                "scope-unchanged": "in-scope",
            }
        )
        self.decide("stopped", source="user")
        context = self.manage("context")
        assert all("effect" not in affordance for affordance in context["affordances"])
        cursor = self.observation()["cursor"]

        def forbidden(*_):
            raise AssertionError("Stopped closeout granted a Writer")

        try:
            self.owner_effect(
                cursor,
                {"paths": paths, "operation": "stopped-test"},
                "stage",
                forbidden,
            )
        except ValueError:
            pass
        else:
            raise AssertionError("Stopped closeout authorized an effect")
        self.record()
        assert self.apply("session.complete")["lifecycle"] == "completed"
        assert scoped_git_images(self.directory, paths) == baseline


def prove_exhausted_review_budget(case, predecessor):
    original = case.observation()["cursor"]
    refused = case.activate(0, predecessor, failure="invalid-input")
    if refused["message"] != "Anchor review carryover differs from retained history":
        raise RuntimeQualificationError(
            f"reset review budget refused for the wrong reason: {refused}"
        )

    selected = case.activate(4, predecessor)["cursor"]
    active = case.observation()
    anchor = original["attempt"]
    recorded = {
        name: scoped_scalar(scoped_item(case.client, active, anchor, name)["value"])
        for name in ("consumed-review-ordinals", "remaining-review-authority")
    }
    if recorded != {
        "consumed-review-ordinals": 4,
        "remaining-review-authority": "direction-required",
    } or selected["selected_group"] in {None, predecessor}:
        raise RuntimeQualificationError(
            "replacement did not retain the exhausted review budget"
        )

    case.work()
    denied_ordinal = case.review(5, refusal="authority-required")
    # Record a direction-only checkpoint, without dispatching a provider or
    # adding a technical review receipt. The zero ordinal spends no slot.
    case.action(
        {
            "review-evidence": None,
            "review-summary": "Four original reviews consumed. Fresh direction is required.",
            "review-ordinal": 0,
            "review-route-binding-check": "pass",
            "review-direction": "direction-required",
        }
    )
    case.action(
        {
            "assessment-verdict": "rework",
            "assessment-stage": "not-scored",
            "assessment-score": 0,
        }
    )
    before = case.observation()
    cursor = before["cursor"]
    key = "out-of-budget-fifth-review"
    refused_extra = case.native(
        "decide",
        "--option",
        "correct-work-unit",
        "--reason",
        "Attempt another work-unit correction and technical review without a new grant.",
        "--if-workspace-uuid",
        case.workspace,
        "--if-cursor",
        json.dumps(cursor),
        "--idempotency-key",
        key,
        error="OPTION_GUARD_UNSATISFIED",
    )
    details = refused_extra["details"]
    unmet = [
        (predicate["item"], predicate["source"], predicate["state"])
        for predicate in details["predicates"]
        if predicate["state"] != "met"
    ]
    if (
        before["decision_entry"] != 1
        or details["option"] != "correct-work-unit"
        or details["decision"] != cursor["attempt"]
        or details["state"] != "unmet"
        or unmet != [("consumed-review-ordinals", anchor, "unmet")]
        or case.observation() != before
        or case.native("outcome", "lookup", "--idempotency-key", key)["result"]["found"]
        or [row["ordinal"] for row in case.packet["review_receipts"]] != [1, 2, 3, 4]
    ):
        raise RuntimeQualificationError(
            "out-of-budget review refusal changed the live review state"
        )
    direction = case.decide("budget-exhausted")["cursor"]["attempt"]["node"]
    if direction != "await-user-direction":
        raise RuntimeQualificationError(
            "exhausted review budget did not wait for fresh direction"
        )
    case.action(
        {
            "user-direction": "fix-and-review",
            "scope-unchanged": "in-scope",
            "direction-evidence": None,
        }
    )
    for source, ordinal in (("coordinator", 5), ("user", 6)):
        before_grant = case.observation()
        case.apply(
            "session.decide",
            {
                "option": "fix-and-review",
                "reason": "Attempt to authorize an extra review.",
            },
            source=source,
            id="fixture-wrong-next-review",
            review_ordinal=ordinal,
            failure="authority-required",
        )
        assert case.observation() == before_grant
    case.apply(
        "session.decide",
        {
            "option": "fix-and-review",
            "reason": "Approve one correction and review ordinal five.",
        },
        source="user",
        id="fixture-next-review-five",
        review_ordinal=5,
        check_lookup=True,
    )
    case.work()
    case.review(5)
    assert [row["ordinal"] for row in case.packet["review_receipts"]] == [1, 2, 3, 4, 5]
    return {
        "requested_review_ordinal": 5,
        "consumed_review_ordinals": [1, 2, 3, 4],
        "remaining_review_authority": recorded["remaining-review-authority"],
        "remaining_review_slots": 0,
        "replacement_group": selected["selected_group"],
        "replacement_decision_entry": before["decision_entry"],
        "counter_reset_refusal": refused["message"],
        "extra_review_refusal": refused_extra["code"],
        "completed_ordinal_five_refusal": denied_ordinal["status"],
        "completed_ordinal_five_with_user_grant": True,
        "guard_details": details,
        "refusal_preserved_cursor_and_outcome": True,
        "destination": direction,
    }


def exercise_task_failed_review_replan(root, binary):
    trace = []
    case = GoalRuntimeFixture(
        root / "runtime-task-review-replan", binary, trace, family="task"
    )
    case.start()
    case.activate(
        0,
        failure="authority-required",
        assessment_fault=lambda pin: pin.pop("assignment"),
    )
    case.activate(
        0,
        failure="missing",
        assessment_fault=lambda pin: (
            case.directory / pin["original"]["path"]
        ).unlink(),
    )
    first = case.activate(0)["cursor"]["selected_group"]
    old_report = case.packet["plan_assessments"]["plan-assessment-check"]["original"]
    case.work()
    case.review(5, refusal="authority-required")
    replan = case.review(0, fail=True, status="incomplete")
    assert replan["consumed"] == 0
    assert replan["cursor"]["attempt"]["node"] == "record-plan"
    writers = case.packet["writers"]
    assert writers
    case.packet["writers"] = []
    omitted = case.activate(0, first, failure="authority-required")
    assert "omits a retained Writer" in omitted["message"]
    case.packet["writers"] = writers
    case.activate(
        0,
        first,
        failure="authority-required",
        assessment_fault=lambda pin: pin.update(original=old_report),
    )
    replacement = case.activate(0, first)["cursor"]["selected_group"]
    assert replacement not in {first, None}
    case.work()
    case.review(1)
    assert [entry["ordinal"] for entry in case.packet["review_receipts"]] == [0, 1]
    trace.append({"incomplete_review_consumed": 0, "replacement_group": replacement})
    return trace


def exercise_goal_runtime(root: Path, binary: Path) -> dict[str, Any]:
    revised_goal = {
        "goal": "Verify historical authority remains consumed.",
        "criteria": GOAL["criteria"],
        "reason": "Start a bounded follow-up.",
        "reactivate": True,
    }

    def raced_start():
        trace = []
        raced = GoalRuntimeFixture(root / "runtime-start-race", binary, trace)
        raced.apply(
            "session.start",
            {"title": "Raced first start", "existing": "absent"},
            source="user",
            failure="stale-observation",
            external_start_race=True,
        )
        raced.apply("session.begin", GOAL, failure="stale-observation")
        return trace

    def disposed_start():
        trace = []
        disposed = GoalRuntimeFixture(root / "runtime-disposed-start", binary, trace)
        disposed.start()
        disposed.apply("session.cancel", {"reason": "End this fixture"}, source="user")
        disposed.apply(
            "session.terminal_disposition",
            {"kind": "not_required", "reason": "No additional effects"},
            source="user",
        )
        old_terminal = disposed.observation()["cursor"]
        fenced = disposed.apply(
            "session.start",
            {"title": "Fenced successor", "existing": "archive-disposed"},
            source="user",
            check_lookup=True,
        )
        archived = disposed.native("archive", "list")["result"]
        if (
            fenced["cursor"]["session"] == old_terminal["session"]
            or archived["schema"] != "podway.session-archive-list-result/v2"
            or archived["count"] != 1
            or archived["truncated"] is not False
            or archived["sessions"] != [archived["oldest"]]
            or archived["oldest"]["session_id"] != old_terminal["session"]
        ):
            raise RuntimeQualificationError(
                "fenced start did not retain the old session in archive"
            )
        trace.append({"archive_list": archived})
        return trace

    def review_and_consumed_grant():
        trace = []
        main_case = GoalRuntimeFixture(root / "runtime-goal", binary, trace)
        identity = main_case.client.successor_identity()
        assert (
            identity["version"] == EXPECTED_VERSION
            and identity["source_commit"] == RELEASE_SOURCE_COMMIT
            and identity["contract_manifest_digest"] == CONTRACT_MANIFEST_DIGEST
        )
        main_case.start()
        predecessor = None
        for ordinal in range(1, 5):
            current = main_case.activate(ordinal - 1, predecessor)["cursor"]
            if predecessor is not None:
                prior_work = main_case.native(
                    "group",
                    "prior-work",
                    "--session",
                    current["session"],
                    "--execution",
                    current["selected_group"],
                    "--definition-digest",
                    current["attempt"]["scope"]["definition_digest"],
                )["result"]
                assert (
                    prior_work["schema"]
                    == "podway.successor-history-prior-work-result/v1"
                )
                assert prior_work["total"] == len(prior_work["rows"]) == 1
                [carried] = prior_work["rows"]
                assert carried["source"]["group"]["execution"] == predecessor
                assert carried["choice"] == "revalidate"
            main_case.work()
            if ordinal < 4:
                replan = main_case.review(ordinal, fail=True)
                assert replan["consumed"] == ordinal
                assert replan["cursor"]["attempt"]["node"] == "record-goal-plan"
                predecessor = current["selected_group"]
            else:
                main_case.review(ordinal)
        assert [row["ordinal"] for row in main_case.packet["review_receipts"]] == [
            1,
            2,
            3,
            4,
        ]
        assert main_case.finish_group("completed")["execution_status"] == "completed"
        main_case.proof()
        commit = main_case.closeout()
        reactivated = main_case.apply(
            "goal.revise",
            revised_goal,
            source="user",
            historical_effects_reconciled=True,
            no_new_commit_effect=True,
            check_lookup=True,
        )
        assert (
            reactivated["cursor"]["goal_revision"] == 2
            and main_case.git("rev-parse", "HEAD").decode().strip() == commit
        )
        trace.append(
            {
                "review_budget_exhaustion": prove_exhausted_review_budget(
                    main_case, current["selected_group"]
                )
            }
        )
        return trace

    def fresh_grant():
        trace = []
        fresh = GoalRuntimeFixture(root / "runtime-fresh-reactivation", binary, trace)
        fresh.start()
        first_fresh = fresh.activate(0)["cursor"]["selected_group"]
        fresh.work()
        fresh.review(1)
        fresh.finish_group("completed")
        fresh.proof()
        old_tip = fresh.closeout()
        prior = fresh.observation()["cursor"]
        fresh.apply(
            "goal.revise",
            revised_goal,
            source="user",
            historical_effects_reconciled=True,
            fresh_commit_grants=["fixture-closeout"],
            failure="invalid-input",
        )
        assert fresh.observation()["cursor"] == prior
        revised = fresh.apply(
            "goal.revise",
            revised_goal,
            source="user",
            check_lookup=True,
            historical_effects_reconciled=True,
            fresh_commit_grants=["next-closeout"],
        )
        assert revised["cursor"]["attempt"]["node"] == "record-goal-plan"
        assert fresh.git("rev-parse", "HEAD").decode().strip() == old_tip
        fresh.activate(1, first_fresh)
        fresh.work()
        fresh.review(2)
        fresh.finish_group("completed")
        fresh.proof()
        new_tip = fresh.closeout("next")
        assert new_tip != old_tip
        assert fresh.git("rev-parse", "HEAD^").decode().strip() == old_tip
        assert (
            fresh.git("show", f"{old_tip}:approved-closeout.txt")
            == b"Approved fixture record\n"
        )
        return trace

    def scope_escalation():
        trace = []
        scope = GoalRuntimeFixture(root / "runtime-scope-escalation", binary, trace)
        scope.start()
        scope.activate(0)
        current = scope.observation()["cursor"]
        git_before = scoped_git_images(scope.directory, ["approved-closeout.txt"])
        scope.packet["scope_change"] = {
            "scope": "out-of-scope",
            "source": "user",
            "cursor": current,
            "candidate": scope.candidate,
            "reference": "Fixture mandate excludes the proposed design",
        }
        escalation = scope.manage("context")
        assert escalation["status"] == "await-direction"
        assert escalation["escalation"]["routes"] == [
            "goal.revise",
            "new-feature",
            "refactor",
        ]
        assert all(
            row.get("command")
            not in {"group.replan", "session.rework", "group.activate"}
            for row in escalation["affordances"]
        )
        scope.apply(
            "group.replan",
            {"reason": "Attempt to expand scope", "option": "replan"},
            failure="scope-escalation-required",
        )
        assert scope.observation()["cursor"] == current
        assert (
            scoped_git_images(scope.directory, ["approved-closeout.txt"]) == git_before
        )
        return trace

    def stopped_goal():
        trace = []
        stopped = GoalRuntimeFixture(root / "runtime-stopped", binary, trace)
        stopped.start()
        stopped.activate(0)
        stopped.work(stop=True)
        stopped.action(
            {
                "user-direction": "stop",
                "scope-unchanged": "in-scope",
                "direction-evidence": None,
            }
        )
        stopped.decide("stop", source="user")
        assert stopped.finish_group("stopped")["execution_status"] == "stopped"
        stopped.stopped_base_closeout()
        return trace

    def start_replacement():
        trace = []
        replaced = GoalRuntimeFixture(root / "runtime-supersede", binary, trace)
        replaced.start()
        old = replaced.observation()
        assert not any(
            row["command"] == "session.start_replace"
            for row in old["mutation_templates"]
        )
        successor = replaced.apply(
            "session.start_replace",
            {
                "title": "Prepared successor",
                "reason": "Preserve the running fixture.",
                "successor_bundle_id": replaced.packet["bundle_id"],
            },
            source="user",
            check_lookup=True,
        )
        assert (
            successor["lifecycle"] == "prepared"
            and successor["cursor"]["session"] != old["cursor"]["session"]
        )
        return trace

    def base_replan():
        trace = []
        base = GoalRuntimeFixture(root / "runtime-base-replan", binary, trace)
        base.start()
        original = base.activate(0)["cursor"]["selected_group"]
        base.work()
        base.review(1)
        base.finish_group("completed")
        base.proof(direction="replan-requested")
        active = base.observation()
        base.packet["decision_entry"] = {
            "next_decision_entry": active["decision_entry"],
            "node": "approve-closeout",
            "scope": {"kind": "base"},
            "session": active["cursor"]["session"],
            "goal_revision": active["cursor"]["goal_revision"],
        }
        assert (
            base.apply(
                "group.replan",
                {
                    "option": "replan-requested",
                    "reason": "Change the plan within scope.",
                },
                source="user",
                check_lookup=True,
            )["receipt"]["execution_id"]
            == original
        )
        return trace

    def running_goal_revise():
        trace = []
        running = GoalRuntimeFixture(root / "runtime-running-revise", binary, trace)
        running.start()
        for refusal in (
            "SESSION_REVISION_CONFLICT",
            "ITEM_REVISION_CONFLICT",
            "REQUEST_INVALID",
        ):
            running.record({"scope-evidence": None}, native_refusal=refusal)
            assert (
                running.record({"scope-evidence": None}, check_lookup=True)["status"]
                == "applied"
            )
        prior = running.observation()["cursor"]
        running.activate(0)
        running.apply(
            "session.block",
            {"reason": "Old cursor"},
            stale=prior,
            failure="GROUP_SELECTION_STALE",
        )
        current = running.observation()["cursor"]
        running.apply(
            "session.block",
            {"reason": "Old revision in the current Group"},
            stale=current | {"session_revision": current["session_revision"] - 1},
            failure="stale-observation",
        )
        running.apply(
            "goal.revise",
            {**revised_goal, "reactivate": False},
            source="user",
            check_lookup=True,
            lose_response=True,
        )
        return trace

    cases = (
        raced_start,
        disposed_start,
        review_and_consumed_grant,
        lambda: exercise_task_failed_review_replan(root, binary),
        fresh_grant,
        scope_escalation,
        stopped_goal,
        start_replacement,
        base_replan,
        running_goal_revise,
    )
    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_RUNTIMES) as executor:
        trace = [
            entry for case in executor.map(lambda case: case(), cases) for entry in case
        ]
    return {
        "store_generation": EXPECTED_STORE_GENERATION,
        "trace": trace,
        "additional_cases": [
            "fresh-reactivation-grant",
            "scope-escalation",
            "review-budget-three-plus-one",
            "task-incomplete-review-replan-and-fresh-anchor-assessment",
        ],
        "cases": [
            "first-start-external-auto-archive-incident",
            "explicit-disposed-archive-fenced-start",
            "native-definitive-refusals-allow-fresh-requests",
            "response-loss-after-native-commit",
            "stopped-base-zero-effect-closeout",
            "group-replan-and-carryover",
            "completed-conditional-return",
            "fixture-owner-closeout",
            "goal-reactivation",
            "stopped-conditional-return",
            "preserve-start",
            "base-replan",
            "stale-cursor",
            "running-goal-revision",
            "same-key-outcome-recovery",
        ],
    }


class ScopedRuntime:
    """Drive scoped native contracts with an isolated binary and Git fixture."""

    def __init__(self, binary: Path, procedures: Path, run_index: int):
        self.binary = binary
        self.procedures = procedures
        self.run_index = run_index
        self.root = None
        self.command_sequence = 0

    def __enter__(self) -> Self:
        try:
            return self._enter()
        except BaseException as error:
            self.__exit__(type(error), error, error.__traceback__)
            raise

    def _enter(self) -> Self:
        uid = os.geteuid()
        root = Path(
            tempfile.mkdtemp(
                prefix=f"podway-release-{uid}-",
                dir=Path("/tmp").resolve(),
            )
        )
        self.root = root
        root.chmod(0o700)
        self.deadline = time.monotonic() + RUN_TIMEOUT_SECONDS
        self.sandbox = root / "sandbox"
        temporary = root / "tmp"
        snapshot = root / "snapshot"
        for directory in (self.sandbox, temporary, snapshot):
            private_directory(directory)
        self.snapshot_binary = snapshot / "podway"
        shutil.copyfile(self.binary, self.snapshot_binary)
        self.snapshot_binary.chmod(0o755)
        if sha256_file(self.snapshot_binary) != sha256_file(self.binary):
            raise RuntimeQualificationError("CLI snapshot changed artifact bytes")
        self.environment = fixture_environment(root)
        release_identity(self.raw(["--json", "version", "--identity"]))
        bounded_process(
            ["git", "init", "-q"], cwd=self.sandbox, environment=self.environment
        )
        bounded_process(
            ["git", "config", "user.name", "Aquarium Qualification"],
            cwd=self.sandbox,
            environment=self.environment,
        )
        bounded_process(
            ["git", "config", "user.email", "aquarium@example.invalid"],
            cwd=self.sandbox,
            environment=self.environment,
        )
        bounded_process(
            ["git", "commit", "--allow-empty", "-q", "-m", "qualification fixture"],
            cwd=self.sandbox,
            environment=self.environment,
        )
        self.init_arguments = [
            "--json",
            "init",
            "--idempotency-key",
            self.next_key("init"),
        ]
        self.init_response = self.raw(self.init_arguments)
        initialized = output_result(
            self.init_response,
            "workspace.init",
            "podway.workspace-init-result/v2",
        )
        if initialized.get("initialized") is not True:
            raise RuntimeQualificationError("isolated workspace did not initialize")
        installed = self.sandbox / ".podway" / "procedures"
        installed.mkdir(parents=True, exist_ok=True)
        local = self.sandbox / LOCAL
        local.mkdir(exist_ok=True)
        (local / ".gitignore").write_text("*\n")
        for source in self.procedures.glob("*.yaml"):
            target = installed / source.name
            target.write_bytes(source.read_bytes())
            if target.read_bytes() != source.read_bytes():
                raise RuntimeQualificationError(
                    "canonical Procedure copy changed bytes"
                )
        return self

    def __exit__(self, exc_type, exc, traceback) -> bool:
        if self.root is not None:
            shutil.rmtree(self.root)
            if self.root.exists():
                raise RuntimeQualificationError(
                    "qualification root survived cleanup"
                ) from exc
        return False

    def raw(
        self,
        arguments: list[str],
        *,
        stdin: bytes | None = None,
        expected_exit: int | None = 0,
        timeout_seconds: float = COMMAND_TIMEOUT_SECONDS,
    ) -> subprocess.CompletedProcess[bytes]:
        assert self.snapshot_binary is not None
        assert self.sandbox is not None
        assert self.environment is not None
        assert self.deadline is not None
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeQualificationError(
                "isolated runtime exceeded overall deadline"
            )
        return bounded_process(
            [str(self.snapshot_binary), "--contract-generation", "2", *arguments],
            cwd=self.sandbox,
            environment=self.environment,
            stdin=stdin,
            timeout_seconds=min(timeout_seconds, remaining),
            expected_exit=expected_exit,
        )

    def next_key(self, label: str) -> str:
        self.command_sequence += 1
        return f"qualification-{self.run_index}-{self.command_sequence}-{label}"

    def exercise_workspace_removal(self) -> dict[str, Any]:
        assert self.sandbox is not None
        podway_directory = self.sandbox / ".podway"
        git_directory = self.sandbox / ".git"
        sentinel = self.sandbox / "workspace-removal-sentinel.txt"
        sentinel_contents = b"preserve the Git worktree\n"
        sentinel.write_bytes(sentinel_contents)

        shown = json_payload(self.raw(["--json", "workspace", "show"]))
        workspace = shown.get("workspace")
        workspace_uuid = workspace.get("uuid") if isinstance(workspace, dict) else None
        if (
            shown.get("schema") != OUTPUT_SCHEMA
            or shown.get("command") != "workspace.show"
            or not isinstance(workspace_uuid, str)
        ):
            raise RuntimeQualificationError(
                "workspace show omitted the initialized workspace identity"
            )

        mismatched_uuid = str(uuid.uuid4())
        while mismatched_uuid == workspace_uuid:
            mismatched_uuid = str(uuid.uuid4())
        mismatch = self.raw(
            [
                "--json",
                "workspace",
                "remove",
                "--force",
                "--if-workspace-uuid",
                mismatched_uuid,
                "--yes",
                "--idempotency-key",
                self.next_key("rejected-removal"),
            ],
            expected_exit=None,
        )
        if (
            mismatch.returncode == 0
            or error_code(mismatch) != "WORKSPACE_UUID_MISMATCH"
        ):
            raise RuntimeQualificationError(
                "workspace removal did not reject a mismatched UUID fence"
            )
        if not podway_directory.is_dir():
            raise RuntimeQualificationError(
                "mismatched workspace removal changed Podway state"
            )

        removal_arguments = [
            "--json",
            "workspace",
            "remove",
            "--force",
            "--if-workspace-uuid",
            workspace_uuid,
            "--yes",
            "--idempotency-key",
            str(uuid.uuid4()),
        ]
        workspace_removal_result(
            self.raw(removal_arguments), str(self.sandbox.resolve()), workspace_uuid
        )
        if (
            podway_directory.exists()
            or not self.sandbox.is_dir()
            or not git_directory.exists()
            or sentinel.read_bytes() != sentinel_contents
        ):
            raise RuntimeQualificationError(
                "workspace removal did not preserve the Git worktree boundary"
            )

        replay = workspace_removal_result(
            self.raw(removal_arguments), str(self.sandbox.resolve()), None
        )
        if (
            podway_directory.exists()
            or not self.sandbox.is_dir()
            or not git_directory.exists()
            or sentinel.read_bytes() != sentinel_contents
        ):
            raise RuntimeQualificationError(
                "workspace removal replay did not preserve the verified terminal state"
            )

        return {
            "result_schema": "podway.workspace-removal-result/v2",
            "uuid_mismatch_rejected": True,
            "initial_removal_passed": True,
            "replay_result": replay,
            "replay_postcondition_verified": True,
            "podway_directory_absent": True,
            "git_worktree_preserved": True,
        }

    def call(self, *args, payload=None, error=None, expected_exit=None, human=False):
        if self.sandbox is None:
            raise RuntimeQualificationError("fixture has no worktree")
        local = args[0] in {"procedure", "version", "help", "preset"}
        worktree = [] if local else ["--worktree", str(self.sandbox)]
        argv = [*worktree, *([] if human else ["--json"]), *args]
        process = self.raw(
            argv,
            stdin=json.dumps(payload).encode() if payload is not None else None,
            expected_exit=expected_exit if error else 0,
        )
        if human:
            return process.stdout.decode()
        result = json_payload(process)
        if error:
            if (
                process.returncode == 0
                or (expected_exit is not None and process.returncode != expected_exit)
                or result.get("schema") != ERROR_SCHEMA
                or result.get("code") != error
            ):
                raise RuntimeQualificationError(
                    f"expected {error} for {args[0]}: {result}"
                )
        elif result.get("schema") != OUTPUT_SCHEMA:
            raise RuntimeQualificationError(
                f"expected native output for {args[0]}: {result}"
            )
        return result

    def observation(self):
        envelope = self.call("observe")
        if envelope["result"].get("schema") != "podway.observation-result/v8":
            raise RuntimeQualificationError("scoped observation must use v8")
        return envelope

    def context(self, observation):
        cursor = observation["result"]["cursor"].copy()
        del cursor["session"]
        return {
            "workspace_uuid": observation["workspace"]["uuid"],
            "cursor": cursor,
            "idempotency_key": self.next_key("scoped"),
        }

    def mutate(self, *args, observation=None, error=None):
        current = observation or self.observation()
        return self.call(
            *args,
            "--if-workspace-uuid",
            current["workspace"]["uuid"],
            "--if-cursor",
            json.dumps(current["result"]["cursor"]),
            "--idempotency-key",
            self.next_key("mutate"),
            error=error,
        )

    def record_items(
        self, records, *, observation=None, error=None, with_observation=False
    ):
        current = observation or self.observation()
        revisions = {
            item["item"]: item["revision"] for item in current["result"]["items"]
        }
        args = ["record", "--stdin"]
        if with_observation:
            args.append("--with-observation")
        result = self.call(
            *args,
            payload={
                "schema": "podway.scoped-item-record-many-input/v1",
                "context": self.context(current),
                "operations": [
                    {
                        "item_id": item,
                        "expected_item_revision": revisions[item],
                        "record": value,
                    }
                    for item, value in records.items()
                ],
            },
            error=error,
        )
        if with_observation and not error:
            mutation_observation(
                process_for_payload(0, result),
                "item.record_many",
                result["result"]["mutation_result"]["schema"],
            )
        return result

    def preview_source(self, path):
        result = self.call("procedure", "preview", str(path))["result"]
        assert result["schema"] == "podway.successor-authoring-result/v1"
        assert result["admissible"] is True
        return result

    def start_pair(
        self,
        base,
        group,
        *,
        criteria=(),
        contained_absolute=False,
        context_refs=(),
        existing_cursor=None,
    ):
        hands = {}
        assert self.sandbox is not None
        for source in (base, group):
            (self.sandbox / source.name).write_bytes(source.read_bytes())
        relative = self.preview_source(base.name)
        argv_path = base.name
        if contained_absolute:
            argv_path = str(self.sandbox / base.name)
            absolute = self.preview_source(argv_path)
            assert absolute["digest"] == relative["digest"]
            invalid = self.call(
                "start",
                "--dry-run",
                "--procedure",
                argv_path,
                "--expect-procedure-digest",
                "sha256:" + "0" * 64,
                "--task",
                "Scoped contract fixture",
                error="PROCEDURE_DIGEST_MISMATCH",
            )
            assert (
                invalid["details"]["schema"]
                == "podway.procedure-digest-mismatch-details/v3"
            )
            assert invalid["details"].get("recovery")
            hands.update(
                contained_absolute_path={"digest": absolute["digest"]},
                digest_mismatch_recovery=invalid["details"],
            )
            self.call(
                "start",
                "--dry-run",
                "--procedure",
                argv_path,
                "--expect-procedure-digest",
                relative["digest"],
                "--task",
                "Scoped contract fixture",
            )
            self.call("observe", error="SESSION_NOT_FOUND")
        start_args = [
            "start",
            "--procedure",
            argv_path,
            "--expect-procedure-digest",
            relative["digest"],
            "--task",
            "Scoped contract fixture",
            "--idempotency-key",
            self.next_key("start"),
        ]
        if existing_cursor is not None:
            shown = self.call("workspace", "show")
            start_args.extend(
                [
                    "--if-workspace-uuid",
                    shown["workspace"]["uuid"],
                    "--if-session-id",
                    existing_cursor["session"],
                    "--if-session-revision",
                    str(existing_cursor["session_revision"]),
                ]
            )
        else:
            start_args.append("--with-observation")
        for ref in context_refs:
            start_args.extend(["--context-ref", ref])
        started = self.call(*start_args)
        if existing_cursor is not None:
            if (
                started["result"].get("schema")
                != "podway.successor-session-start-result/v1"
            ):
                raise RuntimeQualificationError(
                    f"archive-on-start returned unexpected result: {started}"
                )
            prepared = self.observation()["result"]
        else:
            prepared = mutation_observation(
                process_for_payload(0, started),
                "session.start",
                "podway.successor-session-start-result/v1",
            )
        assert prepared["lifecycle"] == "prepared"
        begin = ["begin", "--with-observation"]
        if criteria:
            begin.extend(["--goal", "Verify the scoped caller fixture."])
            for identifier in criteria:
                begin.extend(
                    [
                        "--criterion",
                        f"{identifier}=Verify {identifier} from current fixture evidence.",
                    ]
                )
        began = self.mutate(*begin)
        running = mutation_observation(
            process_for_payload(0, began),
            "session.begin",
            "podway.successor-cursor-mutation-result/v1",
        )
        assert running["lifecycle"] == "running"
        return hands

    def activate_group(self, group):
        observation = self.observation()
        plan = next(
            json.loads(template["stdin_template"])["plan"]
            for template in observation["result"]["mutation_templates"]
            if template["command"] == "group.activate"
        )
        preview = self.preview_source(group.name)
        request = {
            "schema": "podway.group-activate-input/v1",
            "context": self.context(observation),
            "source": {
                "kind": "document",
                "format": "yaml",
                "source": group.read_text(),
            },
            "expected_definition": preview["digest"],
            "plan": plan,
            "working_copy_basis": {
                "descriptor": "Scoped synthetic work",
                "digest": sha256(group.read_bytes()),
            },
            "prior_work": [],
        }
        result = self.call("group", "activate", "--stdin", payload=request)["result"]
        assert result["schema"] == "podway.successor-group-boundary-result/v1"
        return self.observation()

    def finish_group(self):
        result = self.mutate("group", "return")["result"]
        assert result["schema"] == "podway.successor-group-boundary-result/v1"
        return result

    def assess_scoped(self, criteria, status, *, citations):
        current = self.observation()
        result = self.call(
            "goal",
            "assess-criteria",
            "--stdin",
            "--with-observation",
            payload={
                "schema": "podway.scoped-criterion-assessment-input/v1",
                "context": self.context(current),
                "actor": "fixture-evaluator",
                "assessments": [
                    {
                        "criterion": identifier,
                        "status": status,
                        "reason": "Assess the synthetic fixture output.",
                        "citations": citations,
                    }
                    for identifier in criteria
                ],
            },
        )
        return mutation_observation(
            process_for_payload(0, result),
            "goal.assess_criteria",
            result["result"]["mutation_result"]["schema"],
        )


def text_value(value):
    return {"type": "text", "value": value}


def exercise_scoped_retry(runtime):
    original_value = "The superseded fixture result stays in history."
    runtime.record_items({"result": text_value(original_value)})
    before = runtime.observation()["result"]["cursor"]
    runtime.mutate("retry", "--reason", "Verify the result in a clean attempt.")
    current = runtime.observation()["result"]
    after = current["cursor"]
    assert after["attempt"]["node"] == before["attempt"]["node"]
    assert after["attempt"]["attempt"] != before["attempt"]["attempt"]
    assert after["selected_group"] == before["selected_group"]
    assert not next(row for row in current["items"] if row["item"] == "result")[
        "recorded"
    ]
    original = runtime.call(
        "history",
        "item",
        "--session",
        before["session"],
        "--attempt",
        json.dumps(before["attempt"]),
        "--item",
        "result",
    )["result"]
    assert original["schema"] == "podway.successor-history-item-result/v1"
    assert original["data"] == original_value
    args = (
        "history",
        "attempts",
        "--session",
        after["session"],
        "--definition-digest",
        after["attempt"]["scope"]["definition_digest"],
        "--group-execution",
        after["selected_group"],
        "--limit",
        "1",
    )
    first = runtime.call(*args)["result"]
    assert first["schema"] == "podway.successor-history-attempts-result/v1"
    assert first["total"] == 2 and first["next_page_token"]
    second = runtime.call(*args, "--page-token", first["next_page_token"])["result"]
    assert second["total"] == 2 and second["next_page_token"] is None
    [prior, retained] = first["rows"] + second["rows"]
    assert {prior["attempt"]["attempt"], retained["attempt"]["attempt"]} == {
        before["attempt"]["attempt"],
        after["attempt"]["attempt"],
    }
    assert runtime.observation()["result"]["cursor"] == after
    return {"new_attempt": True, "prior_item_retained": True, "history_pages": 2}


def exercise_scoped_evidence(runtime, first, value, criteria):
    evidence = ("evidence", "read", "--source", "@execution-result", "--item", "result")
    token = first["next_page_token"]
    if not token or first["offset"] != 0:
        raise RuntimeQualificationError("wide scoped evidence did not paginate")
    pages = [first]
    while pages[-1]["next_page_token"] and len(pages) < 16:
        previous = pages[-1]
        page = runtime.call(*evidence, "--page-token", previous["next_page_token"])[
            "result"
        ]
        if (
            page["schema"] != first["schema"]
            or page["detail"] != first["detail"]
            or page["total"] != len(value)
            or page["offset"] != previous["offset"] + previous["size"]
            or page["size"] != len(page["data"])
        ):
            raise RuntimeQualificationError(
                "scoped evidence continuation changed identity or range"
            )
        pages.append(page)
    if (
        pages[-1]["next_page_token"] is not None
        or pages[-1]["truncated"]
        or "".join(page["data"] for page in pages) != value
    ):
        raise RuntimeQualificationError("scoped evidence did not reassemble")

    envelope = runtime.observation()
    before = envelope["result"]
    args = ("goal", "assess-criteria", "--stdin", "--with-observation")
    valid = [
        {
            "criterion": name,
            "status": "satisfied",
            "reason": "The current execution result proves the synthetic criterion.",
            "citations": [{"kind": "execution_result"}],
        }
        for name in criteria
    ]
    errors = []
    context = runtime.context(envelope)
    for change, code in (
        (
            {"citations": [{"kind": "item", "item": "undeclared"}]},
            "CRITERION_CITATION_INVALID",
        ),
        ({"criterion": "undeclared"}, "REQUEST_INVALID"),
    ):
        request = {
            "schema": "podway.scoped-criterion-assessment-input/v1",
            "context": context,
            "actor": "fixture-evaluator",
            "assessments": [*valid[:-1], valid[-1] | change],
        }
        refusal = runtime.call(*args, payload=request, error=code)
        if runtime.observation()["result"] != before:
            raise RuntimeQualificationError(
                "rejected criterion batch changed the domain state"
            )
        lookup = runtime.call(
            "outcome",
            "lookup",
            "--idempotency-key",
            request["context"]["idempotency_key"],
        )["result"]
        if lookup["found"]:
            raise RuntimeQualificationError(
                "rejected criterion batch retained an outcome"
            )
        errors.append(refusal["code"])
    request["assessments"] = valid
    applied = runtime.call(*args, payload=request)
    after = runtime.observation()["result"]
    if after["cursor"]["session_revision"] != before["cursor"]["session_revision"] + 1:
        raise RuntimeQualificationError(
            "corrected assessment did not commit a single batch"
        )
    if runtime.call(*args, payload=request) != applied:
        raise RuntimeQualificationError("same-key criterion replay changed the receipt")
    lookup = runtime.call(
        "outcome", "lookup", "--idempotency-key", request["context"]["idempotency_key"]
    )["result"]
    if (
        lookup["outcome"]["response"] != applied
        or runtime.observation()["result"] != after
    ):
        raise RuntimeQualificationError(
            "same-key replay changed the current assessment"
        )
    refusal = runtime.call(
        *evidence, "--page-token", token, error="HISTORY_PAGE_TOKEN_STALE"
    )
    if runtime.observation()["result"] != after:
        raise RuntimeQualificationError(
            "stale evidence page request changed the current cursor"
        )
    return (
        {
            "pages": len(pages),
            "sha256": sha256(value.encode()),
            "stale_page_refusal": refusal["code"],
        },
        {
            "atomic_refusals": errors,
            "same_key_reused_after_both_refusals": True,
            "replay_verified": True,
            "outcome_lookup_verified": True,
        },
    )


def exercise_settings_and_cleanup(binary, sources):
    class FailureProbe(Exception):
        pass

    runtime = ScopedRuntime(binary, sources, 316)
    try:
        with runtime:
            config = runtime.sandbox / ".podway/config.yaml"
            original = config.read_bytes()
            user = Path(runtime.environment["HOME"]) / ".config/podway/config.yaml"
            user.parent.mkdir(parents=True)

            def expect(enabled, source):
                result = runtime.call("integration", "show", "dolgorae")["result"]
                if result != {
                    "schema": "podway.integration-settings-result/v1",
                    "integration": "dolgorae",
                    "enabled": enabled,
                    "source": source,
                }:
                    raise RuntimeQualificationError(
                        "native integration precedence changed"
                    )

            expect(False, "default")
            user.write_text(
                "schema: podway.user-config/v1\nintegrations:\n  dolgorae:\n    enabled: true\n"
            )
            expect(True, "user")
            project = yaml.safe_load(original)
            project["schema"] = "podway.workspace/v3"
            project["integrations"] = {"dolgorae": {"enabled": False}}
            config.write_text(yaml.safe_dump(project))
            expected = config.read_bytes()
            expect(False, "project")
            runtime.call("doctor")
            user.write_text("invalid: true\n")
            runtime.call("integration", "show", "dolgorae", error="USER_CONFIG_INVALID")
            runtime.call("doctor")
            if config.read_bytes() != expected:
                raise RuntimeQualificationError(
                    "read operations rewrote the fixture's configuration"
                )
            raise FailureProbe
    except FailureProbe:
        if runtime.root.exists():
            raise RuntimeQualificationError("fixture survived the injected failure")
    return {
        "precedence": ["default", "user", "project"],
        "invalid_user_refusal": "USER_CONFIG_INVALID",
        "project_bytes_preserved": True,
        "failure_path_cleanup": True,
    }


def exercise_agent_pair(binary, sources):
    base = sources / "agent-interaction-v3.yaml"
    group = sources / "agent-interaction-default-v3.yaml"
    cases = []
    hands = {}
    for index, (count, status, option) in enumerate(
        (
            (1, "unsatisfied", "not-achieved"),
            (3, "satisfied", "achieved"),
            (16, "not_applicable", "superseded"),
        )
    ):
        with ScopedRuntime(binary, sources, index) as runtime:
            criteria = [f"c{index}" for index in range(count)]
            start_facts = runtime.start_pair(
                base, group, criteria=criteria, contained_absolute=index == 0
            )
            if index == 0:
                hands.update(start_facts)
                config = yaml.safe_load(
                    (runtime.sandbox / ".podway/config.yaml").read_bytes()
                )
                if "default_preset" in config:
                    raise RuntimeQualificationError("init persisted a default_preset")
                human_next = runtime.call("next", human=True)
                human_status = runtime.call("status", human=True)
                if (
                    "plan" not in human_next.lower()
                    or "running" not in human_status.lower()
                ):
                    raise RuntimeQualificationError(
                        "human status/next lost its live guidance"
                    )
                scaffold = runtime.call(
                    "procedure", "scaffold", "--template", "minimal"
                )["result"]
                document = yaml.safe_load(scaffold["document"])
                if (
                    scaffold["schema"] != "podway.successor-authoring-result/v1"
                    or document["id"] != "custom-procedure-v3"
                    or document["schema"] != "podway.procedure/v3"
                ):
                    raise RuntimeQualificationError(
                        "minimal scaffold differs from the v3 contract"
                    )
                (runtime.sandbox / "scaffold.yaml").write_text(scaffold["document"])
                checked = runtime.call(
                    "procedure", "check", "--warnings-as-errors", "scaffold.yaml"
                )
                if checked["result"]["valid"] is not True:
                    raise RuntimeQualificationError(
                        "minimal v3 scaffold failed native check"
                    )
                hands.update(
                    default_preset_absent=True,
                    human_status_next={"status": human_status, "next": human_next},
                    minimal_scaffold={
                        "id": document["id"],
                        "schema": document["schema"],
                    },
                )
            runtime.record_items({"scope": text_value("Synthetic caller fixture")})
            runtime.activate_group(group)
            before = runtime.call(
                "evidence", "read", "--source", "@plan", "--item", "scope"
            )
            assert before["result"]["schema"] == "podway.scoped-evidence-read-result/v1"
            retry = None
            if index == 0:
                runtime.mutate(
                    "block", "--reason", "Confirm changed fixture readiness."
                )
                runtime.mutate("complete", error="BLOCKERS_PRESENT")
                runtime.mutate("unblock", "--all")
                retry = exercise_scoped_retry(runtime)
            value = "🧪" * 65536 if index == 1 else "Synthetic outcome"
            runtime.record_items({"result": text_value(value)}, with_observation=True)
            runtime.finish_group()
            current = runtime.call(
                "evidence", "read", "--source", "@execution-result", "--item", "result"
            )
            assert (
                current["result"]["schema"] == "podway.scoped-evidence-read-result/v1"
            )
            citations = [{"kind": "execution_result"}] if status == "satisfied" else []
            evidence = None
            assessment = None
            if index == 1:
                evidence, assessment = exercise_scoped_evidence(
                    runtime, current["result"], value, criteria
                )
            else:
                runtime.assess_scoped(criteria, status, citations=citations)
            runtime.mutate(
                "decide",
                "--option",
                option,
                "--reason",
                "The recorded criterion results support the selected outcome.",
            )
            runtime.mutate("complete")
            assert runtime.observation()["result"]["lifecycle"] == "completed"
            cases.append(
                {
                    "criteria": count,
                    "criterion_status": status,
                    "outcome": option,
                    "citations": len(citations),
                    **({"retry": retry} if retry else {}),
                    **(
                        {
                            "evidence_pagination": evidence,
                            "criterion_atomic_replay": assessment,
                        }
                        if evidence
                        else {}
                    ),
                }
            )
    return cases, hands


def exercise_delegated_pair(binary, sources, *, stale=False):
    base = sources / "delegated-example-v3.yaml"
    group = sources / "delegated-example-default-v3.yaml"
    with ScopedRuntime(binary, sources, 0) as runtime:
        runtime.start_pair(base, group)
        runtime.record_items({"scope": text_value("Synthetic delegated input")})
        runtime.activate_group(group)
        packaged = runtime.call("delegation", "package")["result"]
        assert packaged["schema"] == "podway.delegation-package-result/v2"
        package = packaged["package"]
        assert package["schema"] == "podway.delegation-work-package/v2"
        declared = yaml.safe_load(group.read_bytes())["graph"]["nodes"][0]["delegation"]
        role = b"Review only the scoped synthetic input. Return the exact review result. Perform no external actions.\n"
        assert sha256(role) == declared["role_snapshot_digest"]
        output = "Synthetic reviewer output"
        runtime.record_items({"result": text_value(output)})
        runtime.mutate("complete", error="DELEGATION_RECEIPT_REQUIRED")
        current = runtime.observation()
        assert package["target"] == current["result"]["cursor"]["attempt"]
        execution = {
            "adapter_id": "aquarium.synthetic-qualification",
            "adapter_version": "v1",
            "primary_host": "external",
            "scope_kind": "fixture",
            "scope_ref": "aquarium-delegated-example",
            "supervisor_ref": "fixture-primary",
            "worker_ref": "fixture-worker",
            "task_ref": "fixture-review",
            "agent_configuration_digest": sha256(role),
            "accepted_task_digest": packaged["package_digest"],
            **{
                key: declared[key]
                for key in ("binding_ref", "role_ref", "role_snapshot_digest")
            },
        }
        accept = {
            "schema": "podway.delegation-accept-input/v2",
            "context": runtime.context(current),
            "package_digest": packaged["package_digest"],
            "execution": execution,
            "rounds_used": 1,
            "result_digest": sha256(output.encode()),
            "summary": "Synthetic review was accepted by the fixture primary.",
            "worker_disposition": "idle",
            "accepted": True,
        }
        for changes in (
            {"execution": {**execution, "role_ref": "other-role"}},
            {"execution": {**execution, "role_snapshot_digest": sha256(b"other")}},
            {"rounds_used": declared["max_rounds"] + 1},
            {"worker_disposition": "released"},
        ):
            runtime.call(
                "delegation",
                "accept",
                "--stdin",
                payload={**accept, **changes, "context": runtime.context(current)},
                error="DELEGATION_BINDING_MISMATCH",
            )
        response = runtime.call("delegation", "accept", "--stdin", payload=accept)
        assert response["result"]["schema"] == "podway.delegation-accept-result/v3"
        assert (
            runtime.call("delegation", "accept", "--stdin", payload=accept) == response
        )
        after_accept = runtime.observation()["result"]["cursor"]
        assert after_accept["attempt"] == current["result"]["cursor"]["attempt"]
        target = package["target"]
        keys = ("--session", target["session"], "--attempt", target["attempt"])

        def receipt():
            result = runtime.call("delegation", "receipt", *keys)["result"]
            assert result["schema"] == "podway.delegation-receipt-result/v2"
            assert result["receipt"]["schema"] == "podway.delegation-receipt/v2"
            return result

        accepted = receipt()
        assert accepted["acceptance_state"] == "accepted"
        assert accepted["receipt"]["receipt_id"] == response["result"]["receipt_id"]
        runtime.record_items({"result": text_value(output)})
        assert receipt()["acceptance_state"] == "accepted"
        if stale:
            runtime.record_items(
                {"note": text_value("The accepted fixture scope changed.")}
            )
            assert receipt()["acceptance_state"] == "stale"
            runtime.mutate("complete", error="DELEGATION_RECEIPT_STALE")
            assert (
                runtime.call("delegation", "accept", "--stdin", payload=accept)
                == response
            )
            return {
                "receipt_state": "stale",
                "completion_refused": True,
                "original_replay": True,
            }
        runtime.mutate("complete")
        runtime.record_items({"result": text_value(output)})
        runtime.finish_group()
        runtime.mutate("complete")
        assert runtime.observation()["result"]["lifecycle"] == "completed"
        assert receipt()["applicability"] == "historical"
        return {
            "package_digest": packaged["package_digest"],
            "role_digest": declared["role_snapshot_digest"],
            "receipt_schema": accepted["receipt"]["schema"],
            "receipt_id": accepted["receipt"]["receipt_id"],
        }


STORE_15_WRITERS = {
    "v0.2.13": "sha256:dc47bcc5449f7c2e60c920c5b820eb793405b5f2d2f573346ee326f90264d2aa",
    "v0.2.14": "sha256:c699977dd232891041f4063d66295b94004702875855baace876f8a7e0c6391d",
    "v0.2.15": "sha256:293cfcf7bcaebb55b55b9e7cabb5842df228dbd9afacea5d1ae78474c25ae01b",
    "v0.2.16": "sha256:57cb8463f0f24033f9bd0437ed1943e77b21b754a888e654bd847bec13f4b91d",
    "v0.2.17": "sha256:f5e56e344a79022766fb69af7991c60d57e7793495b2599c1c3d3ef296309100",
}
STORE_16_WRITERS = {
    "v0.2.18": "sha256:689a35e3bb5c4551d40d8c57dd723cca4a8b5657e15af08181b6f971551d2e4d",
    "v0.2.19": "sha256:5adf1b330eadafaf6f5e72f3741d0289c76a6d1753fb39a88ee0fd3ccae0c5ea",
}


def store_preimage(root: Path) -> dict:
    image = {}
    paths = [*root.joinpath(".podway").rglob("*"), root / "outside.txt"]
    for path in sorted(paths):
        if path.is_file():
            state = path.stat()
            image[path.relative_to(root).as_posix()] = (
                state.st_dev,
                state.st_ino,
                state.st_mode,
                sha256_file(path),
            )
    return image


def exercise_store_refusals(binary, sources):
    specifications = [
        ("generation-13", 13, None),
        *((version, 15, digest) for version, digest in STORE_15_WRITERS.items()),
        *((version, 16, digest) for version, digest in STORE_16_WRITERS.items()),
        ("generation-17", 17, None),
        ("v0.2.19", 18, STORE_16_WRITERS["v0.2.19"]),
    ]
    results = []
    for index, (writer, generation, manifest) in enumerate(specifications):
        with ScopedRuntime(binary, sources, index) as runtime:
            root = runtime.sandbox
            (root / "outside.txt").write_text("Preserve unrelated fixture work.\n")
            database = root / ".podway/runtime/state.sqlite3"
            if generation < 16:
                for sidecar in database.parent.glob("state.sqlite3*"):
                    sidecar.unlink()
                dump = sources / f"generation-{generation}-populated.sql"
            with closing(sqlite3.connect(database)) as connection:
                if generation < 16:
                    connection.executescript(dump.read_text())
                    connection.execute(f"PRAGMA user_version={generation}")
                elif generation < 18:
                    connection.execute(f"PRAGMA user_version={generation}")
                if manifest and writer != "v0.2.17":
                    connection.execute(
                        "UPDATE writer_contract SET contract_manifest_digest=? WHERE singleton=1",
                        [manifest],
                    )
                if manifest and connection.execute(
                    "SELECT contract_manifest_digest FROM writer_contract"
                ).fetchone() != (manifest,):
                    raise RuntimeQualificationError(
                        "Materialized writer contract differs from its release pin"
                    )
                if connection.execute("PRAGMA user_version").fetchone() != (
                    generation,
                ):
                    raise RuntimeQualificationError(
                        f"{writer}: materialized Store generation differs from {generation}"
                    )
                old_uuid = connection.execute(
                    "SELECT workspace_uuid FROM workspace_state WHERE singleton=1"
                ).fetchone()[0]
                connection.commit()
                checkpoint = connection.execute(
                    "PRAGMA wal_checkpoint(TRUNCATE)"
                ).fetchone()
                if checkpoint[0] != 0:
                    raise RuntimeQualificationError(
                        f"{writer}: materialized Store WAL checkpoint is busy"
                    )
            shm = database.with_name(database.name + "-shm")
            if shm.exists():
                raise RuntimeQualificationError(
                    f"precondition: unexpected SHM for {writer}"
                )
            before = store_preimage(root)
            expected = (
                "LEGACY_RUNTIME_STATE_UNSUPPORTED"
                if generation < 18
                else "WORKSPACE_CONTRACT_MISMATCH"
            )
            for arguments in (
                ("status",),
                ("observe",),
                ("doctor",),
                ("init", "--idempotency-key", runtime.next_key("refused-init")),
            ):
                if shm.exists():
                    raise RuntimeQualificationError(
                        f"{writer} {arguments[0]} did not start SHM-free"
                    )
                error_payload = runtime.call(
                    *arguments, error=expected, expected_exit=5
                )
                if error_payload.get("exit_code") != 5:
                    raise RuntimeQualificationError(
                        f"{writer} {arguments[0]}: expected exit_code 5, got {error_payload.get('exit_code')}"
                    )
                details = error_payload["details"]
                if generation < 18:
                    if (
                        details["schema"]
                        != "podway.legacy-runtime-state-unsupported-details/v4"
                        or details["store_schema_version"] != generation
                    ):
                        raise RuntimeQualificationError(
                            f"{writer} {arguments[0]}: legacy refusal misidentified its Store"
                        )
                else:
                    if (
                        details["schema"]
                        != "podway.workspace-contract-mismatch-details/v2"
                        or details["actual_contract_manifest_digest"] != manifest
                        or details["expected_contract_manifest_digest"]
                        != CONTRACT_MANIFEST_DIGEST
                        or details["actual_product_version"] != writer
                    ):
                        raise RuntimeQualificationError(
                            f"{writer} {arguments[0]}: contract refusal misidentified the released writer"
                        )
                if shm.exists() or store_preimage(root) != before:
                    raise RuntimeQualificationError(
                        f"{writer} {arguments[0]} refusal changed its SHM-free preimage"
                    )
            fenced = runtime.raw(
                [
                    "--json",
                    "reset",
                    "--all",
                    "--yes",
                    "--if-workspace-uuid",
                    old_uuid,
                    "--idempotency-key",
                    runtime.next_key("refused-fenced-reset"),
                ],
                expected_exit=None,
            )
            if fenced.returncode == 0 or error_code(fenced) not in {
                expected,
                "WORKSPACE_ID_CONFLICT",
            }:
                raise RuntimeQualificationError(
                    f"{writer}: fenced reset did not refuse the incompatible Store"
                )
            if shm.exists() or store_preimage(root) != before:
                raise RuntimeQualificationError(
                    f"{writer}: fenced reset refusal changed the SHM-free preimage"
                )
            retained = {
                path: row
                for path, row in before.items()
                if not path.startswith(".podway/runtime/")
            }
            # This destructive authorization applies only to this independently
            # materialized incompatible fixture. The fenced refusal is final.
            reset = runtime.call(
                "reset",
                "--all",
                "--yes",
                "--idempotency-key",
                runtime.next_key("approved-unfenced-reset"),
            )
            fresh_uuid = reset["workspace"]["uuid"]
            if (
                reset["command"] != "workspace.reset_all"
                or reset["result"]
                != {
                    "reset": True,
                    "revision": 0,
                    "workspace_uuid": fresh_uuid,
                }
                or fresh_uuid == old_uuid
            ):
                raise RuntimeQualificationError(
                    f"{writer}: authorized unfenced reset did not create a fresh workspace"
                )
            runtime.call("observe", error="SESSION_NOT_FOUND")
            if runtime.call("archive", "list")["result"]["count"] != 0:
                raise RuntimeQualificationError(
                    f"{writer}: authorized unfenced reset retained archived sessions"
                )
            after = store_preimage(root)
            if not all(after.get(path) == image for path, image in retained.items()):
                raise RuntimeQualificationError(
                    f"{writer}: authorized reset changed a file outside the Store"
                )
            results.append(
                {
                    "writer": writer,
                    "generation": generation,
                    "writer_manifest": manifest,
                    "refusal": expected,
                    "details_schema": details["schema"],
                    "shm_free_before_and_after_refusal": True,
                    "bytes_and_inodes_preserved": True,
                    "fenced_reset_refused": True,
                    "authorized_unfenced_reset": True,
                }
            )
    return results


def exercise_xrefs(binary, sources):
    """Qualify Podway v0.2.20 XREFS (--context-ref, AQUARIUM_CONTEXT, context show)."""
    with ScopedRuntime(binary, sources, 0) as runtime:
        profile = output_result(
            runtime.raw(["--json", "version", "--read-schemas"]),
            "version",
            "podway.read-profile-result/v1",
        )
        if (
            profile.get("version") != EXPECTED_VERSION
            or profile.get("contract_manifest_digest") != CONTRACT_MANIFEST_DIGEST
            or not isinstance(profile.get("errors"), list)
            or not profile["errors"]
        ):
            raise RuntimeQualificationError("read-schemas profile differs from v0.2.20")
        routes = {
            (row.get("route"), row.get("command")): row
            for row in profile.get("read_schemas", [])
            if isinstance(row, dict)
        }
        context_route = routes.get(("session.context", "context show"))
        archive_v2 = routes.get(("session.archive_list", "archive list"))
        archive_v3 = routes.get(("session.archive_list", "archive list --limit"))
        if (
            not context_route
            or context_route.get("remote") is not True
            or not any(
                variant.get("schema") == "podway.session-context-result/v1"
                for variant in context_route.get("variants", [])
            )
            or not archive_v2
            or not any(
                variant.get("schema") == "podway.session-archive-list-result/v2"
                for variant in archive_v2.get("variants", [])
            )
            or not archive_v3
            or not any(
                variant.get("schema") == "podway.session-archive-list-result/v3"
                for variant in archive_v3.get("variants", [])
            )
        ):
            raise RuntimeQualificationError(
                "read-schemas missing session.context or archive list v2/v3 signals"
            )

        client = NativeClient(
            runtime.sandbox,
            runtime.snapshot_binary,
            environment=runtime.environment,
            generation=3,
        )
        if client.supports_context_refs() is not True:
            raise RuntimeQualificationError(
                "NativeClient did not detect session.context capability"
            )

        # Explicit invalid and >16 refs must fail closed with REQUEST_INVALID (exit 2)
        # even on --dry-run before workspace mutation.
        for label, extra in (
            ("invalid-ref", ["--context-ref", "badref"]),
            (
                "too-many-refs",
                [
                    flag
                    for index in range(17)
                    for flag in ("--context-ref", f"aq:aquarium:task:TASK-{index}")
                ],
            ),
        ):
            rejected = runtime.raw(
                [
                    "--workspace",
                    str(runtime.sandbox),
                    "--json",
                    "start",
                    "--dry-run",
                    "--preset",
                    "small-change-v3",
                    "--task",
                    f"XREFS {label}",
                    *extra,
                ],
                expected_exit=2,
            )
            if error_code(rejected) != "REQUEST_INVALID":
                raise RuntimeQualificationError(
                    f"XREFS {label} was not refused with REQUEST_INVALID"
                )

        # Valid explicit refs (including duplicate explicit ref deduplicated natively)
        # merged with bounded ambient AQUARIUM_CONTEXT.
        explicit_ref = "aq:aquarium:initiative:INIT-001"
        ambient_ref = "aq:aquarium:epic:EPIC-058"
        start_key = runtime.next_key("xrefs-start")
        ambient_env = {
            **runtime.environment,
            "AQUARIUM_CONTEXT": json.dumps({"v": 1, "refs": [ambient_ref]}),
        }
        start_argv = [
            str(runtime.snapshot_binary),
            "--contract-generation",
            "2",
            "--workspace",
            str(runtime.sandbox),
            "--json",
            "start",
            "--preset",
            "small-change-v3",
            "--task",
            "XREFS qualification",
            "--context-ref",
            explicit_ref,
            "--context-ref",
            explicit_ref,
            "--idempotency-key",
            start_key,
        ]
        started_proc = bounded_process(
            start_argv, cwd=runtime.sandbox, environment=ambient_env
        )
        if started_proc.stderr:
            raise RuntimeQualificationError(
                f"valid AQUARIUM_CONTEXT emitted unexpected stderr: {started_proc.stderr!r}"
            )
        started = json_payload(started_proc)
        workspace_uuid = started["workspace"]["uuid"]
        sequence_after_start = started["workspace"]["latest_workspace_sequence"]
        session_id = started["result"]["session_id"]

        # Context refs must stay out of request digest/idempotency: replaying the same
        # idempotency key with a different --context-ref returns the original session.
        replay = json_payload(
            runtime.raw(
                [
                    "--workspace",
                    str(runtime.sandbox),
                    "--json",
                    "start",
                    "--preset",
                    "small-change-v3",
                    "--task",
                    "XREFS qualification",
                    "--context-ref",
                    "aq:aquarium:initiative:INIT-999",
                    "--idempotency-key",
                    start_key,
                ]
            )
        )
        if replay["result"]["session_id"] != session_id:
            raise RuntimeQualificationError(
                "changing --context-ref broke same-key start idempotency"
            )

        # Write-free context show ignores ambient AQUARIUM_CONTEXT, does not advance
        # latest_workspace_sequence, and leaves all Store files byte-identical.
        malformed_env = {**runtime.environment, "AQUARIUM_CONTEXT": "not-json"}
        pre_current_show = store_preimage(runtime.sandbox)
        ctx_proc = bounded_process(
            [
                str(runtime.snapshot_binary),
                "--contract-generation",
                "2",
                "--workspace",
                str(runtime.sandbox),
                "--json",
                "context",
                "show",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-session-id",
                session_id,
            ],
            cwd=runtime.sandbox,
            environment=malformed_env,
        )
        if ctx_proc.stderr:
            raise RuntimeQualificationError(
                f"context show read AQUARIUM_CONTEXT: {ctx_proc.stderr!r}"
            )
        ctx_payload = json_payload(ctx_proc)
        ctx_result = output_result(
            ctx_proc, "session.context", "podway.session-context-result/v1"
        )
        expected_refs = [explicit_ref, ambient_ref]
        if (
            ctx_payload["workspace"]["latest_workspace_sequence"]
            != sequence_after_start
            or ctx_result["session_location"] != "current"
            or ctx_result["session"] != session_id
            or ctx_result["session_ref"] != f"aq:podway:session:{session_id}"
            or ctx_result["context_refs"] != expected_refs
        ):
            raise RuntimeQualificationError(
                f"unexpected current context show result: {ctx_result}"
            )
        helper_current = client.context_show(
            if_workspace_uuid=workspace_uuid, if_session_id=session_id
        )
        if helper_current != ctx_result:
            raise RuntimeQualificationError(
                "NativeClient.context_show differed from direct CLI output"
            )
        if store_preimage(runtime.sandbox) != pre_current_show:
            raise RuntimeQualificationError(
                "current context show modified Podway store files or sidecars"
            )

        def assert_no_context_ref_leaks(phase: str, keys: tuple[str, ...]) -> None:
            for probe_args in (
                ["--workspace", str(runtime.sandbox), "--json", "observe"],
                ["--workspace", str(runtime.sandbox), "observe"],
                ["--workspace", str(runtime.sandbox), "--json", "status", "--compact"],
                ["--workspace", str(runtime.sandbox), "--json", "status", "--verbose"],
                *(
                    [
                        "--workspace",
                        str(runtime.sandbox),
                        "--json",
                        "outcome",
                        "lookup",
                        "--idempotency-key",
                        key,
                    ]
                    for key in keys
                ),
            ):
                text = runtime.raw(probe_args).stdout.decode("utf-8")
                if explicit_ref in text or ambient_ref in text:
                    raise RuntimeQualificationError(
                        f"context_refs leaked into {phase} {' '.join(probe_args[3:])} output"
                    )

        def assert_sqlite_journal_isolated(phase: str) -> None:
            database = runtime.sandbox / ".podway/runtime/state.sqlite3"
            context_hits = 0
            non_context_tables = 0
            with closing(
                sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
            ) as connection:
                tables = [
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                    ).fetchall()
                ]
                for table in tables:
                    quoted = '"' + table.replace('"', '""') + '"'
                    rows = connection.execute(f"SELECT * FROM {quoted}").fetchall()
                    is_context_table = "context" in table.lower()
                    if not is_context_table:
                        non_context_tables += 1
                    for row in rows:
                        rendered = " ".join(
                            str(cell) for cell in row if cell is not None
                        )
                        if explicit_ref in rendered or ambient_ref in rendered:
                            if is_context_table:
                                context_hits += 1
                            else:
                                raise RuntimeQualificationError(
                                    f"context_refs leaked into {phase} SQLite table {table}"
                                )
            if non_context_tables == 0 or context_hits == 0:
                raise RuntimeQualificationError(
                    f"XREFS SQLite isolation check failed in {phase}: non_context={non_context_tables}, context_hits={context_hits}"
                )

        # Context refs must not leak into prepared or active observe, compact/verbose status,
        # outcome lookup, or SQLite journal/session tables.
        assert_no_context_ref_leaks("prepared", (start_key,))

        # Begin -> verify active-state and SQLite isolation -> cancel -> disposition ->
        # archive -> write-free context show --archived --session.
        begin_key = runtime.next_key("xrefs-begin")
        runtime.call("begin", "--idempotency-key", begin_key)
        assert_no_context_ref_leaks("active", (start_key, begin_key))
        assert_sqlite_journal_isolated("active")
        runtime.call(
            "cancel",
            "--reason",
            "Archive XREFS qualification session.",
            "--idempotency-key",
            runtime.next_key("xrefs-cancel"),
        )
        runtime.call(
            "disposition",
            "not-required",
            "--reason",
            "Disposable qualification fixture.",
            "--idempotency-key",
            runtime.next_key("xrefs-disposition"),
        )
        archived_env = runtime.call(
            "archive", "--idempotency-key", runtime.next_key("xrefs-archive")
        )
        sequence_after_archive = archived_env["workspace"]["latest_workspace_sequence"]
        assert_sqlite_journal_isolated("archived")
        pre_archived_show = store_preimage(runtime.sandbox)
        archived_proc = runtime.raw(
            [
                "--workspace",
                str(runtime.sandbox),
                "--json",
                "context",
                "show",
                "--archived",
                "--session",
                session_id,
                "--if-workspace-uuid",
                workspace_uuid,
            ]
        )
        archived_payload = json_payload(archived_proc)
        archived_direct = output_result(
            archived_proc, "session.context", "podway.session-context-result/v1"
        )
        archived_ctx = client.context_show(
            session=session_id, archived=True, if_workspace_uuid=workspace_uuid
        )
        if (
            archived_payload["workspace"]["latest_workspace_sequence"]
            != sequence_after_archive
            or archived_direct != archived_ctx
            or archived_ctx["session_location"] != "archived"
            or archived_ctx["context_refs"] != expected_refs
        ):
            raise RuntimeQualificationError(
                f"archived context show mismatch: {archived_ctx}"
            )
        if store_preimage(runtime.sandbox) != pre_archived_show:
            raise RuntimeQualificationError(
                "archived context show modified Podway store files or sidecars"
            )

        # Malformed ambient AQUARIUM_CONTEXT fails open on non-dry-run start with one
        # fixed stderr diagnostic line while retaining explicit --context-ref.
        fail_open_proc = bounded_process(
            [
                str(runtime.snapshot_binary),
                "--contract-generation",
                "2",
                "--workspace",
                str(runtime.sandbox),
                "--json",
                "start",
                "--preset",
                "small-change-v3",
                "--task",
                "XREFS malformed ambient",
                "--context-ref",
                explicit_ref,
                "--idempotency-key",
                runtime.next_key("xrefs-malformed-ambient"),
            ],
            cwd=runtime.sandbox,
            environment=malformed_env,
        )
        stderr_lines = [
            line
            for line in fail_open_proc.stderr.decode("utf-8").splitlines()
            if line.strip()
        ]
        if stderr_lines != ["podway: ignored AQUARIUM_CONTEXT (reason=invalid_json)"]:
            raise RuntimeQualificationError(
                f"unexpected malformed AQUARIUM_CONTEXT diagnostic: {stderr_lines!r}"
            )
        second_ctx = client.context_show()
        if second_ctx["context_refs"] != [explicit_ref]:
            raise RuntimeQualificationError(
                f"malformed ambient corrupted explicit refs: {second_ctx}"
            )

        return {
            "read_profile_context_route": True,
            "invalid_and_overflow_refused": True,
            "request_digest_excluded": True,
            "prompt_and_journal_isolated": True,
            "current_and_archived_context_show": True,
            "ambient_merge_and_fail_open_verified": True,
            "recorded_refs": expected_refs,
        }


def exercise_dirws(binary, sources):
    """Qualify Podway v0.2.20 DIRWS standalone non-Git directory workspaces."""
    temp_root = Path("/tmp").resolve()
    with tempfile.TemporaryDirectory(
        dir=temp_root, prefix="aquarium-podway-dirws-"
    ) as directory:
        root = Path(directory).resolve()
        root.chmod(0o700)
        environment = fixture_environment(root)
        standalone = root / "standalone-workspace"
        caller_cwd = root / "caller-cwd"
        git_enclosing = root / "enclosing-git"
        git_nested = git_enclosing / "nested-dir"
        for path in (standalone, caller_cwd, git_enclosing, git_nested):
            private_directory(path)
        bounded_process(
            ["git", "init", "-q"], cwd=git_enclosing, environment=environment
        )
        symlink_leaf = root / "standalone-link"
        symlink_leaf.symlink_to(standalone)
        sentinel = standalone / "dirws-sentinel.txt"
        sentinel_bytes = b"preserve standalone directory files\n"
        sentinel.write_bytes(sentinel_bytes)

        def run_cli(args, *, expected_exit: int | None = 0):
            return bounded_process(
                [str(binary), "--contract-generation", "2", "--json", *args],
                cwd=caller_cwd,
                environment=environment,
                expected_exit=expected_exit,
            )

        # Fail-closed refusals before initialization.
        for label, target, expected_code, expected_rc in (
            ("symlink-leaf", str(symlink_leaf), "WORKSPACE_PATH_UNSAFE", 5),
            ("filesystem-root", "/", "WORKSPACE_PATH_UNSAFE", 5),
            ("enclosing-git", str(git_nested), "WORKSPACE_INIT_CONFLICT", 5),
        ):
            refused = run_cli(
                [
                    "init",
                    "--workspace-kind",
                    "directory",
                    "--workspace",
                    target,
                    "--idempotency-key",
                    f"dirws-refuse-{label}",
                ],
                expected_exit=expected_rc,
            )
            if error_code(refused) != expected_code:
                raise RuntimeQualificationError(
                    f"DIRWS {label} returned unexpected error: {json_payload(refused)}"
                )
        if (standalone / ".podway").exists() or (git_nested / ".podway").exists():
            raise RuntimeQualificationError("refused DIRWS init created .podway state")

        mutual = run_cli(
            [
                "--workspace",
                str(standalone),
                "--worktree",
                str(standalone),
                "workspace",
                "show",
            ],
            expected_exit=2,
        )
        if error_code(mutual) != "REQUEST_INVALID":
            raise RuntimeQualificationError(
                "--workspace and --worktree mutual exclusion was not enforced"
            )

        # Initialize standalone directory workspace from unrelated caller_cwd.
        init_proc = run_cli(
            [
                "init",
                "--workspace-kind",
                "directory",
                "--workspace",
                str(standalone),
                "--idempotency-key",
                "dirws-init-1",
            ]
        )
        init_result = output_result(
            init_proc, "workspace.init", "podway.workspace-init-result/v2"
        )
        if init_result != {
            "schema": "podway.workspace-init-result/v2",
            "initialized": True,
            "revision": 0,
        }:
            raise RuntimeQualificationError(
                f"unexpected DIRWS init result: {init_result}"
            )
        config = yaml.safe_load((standalone / ".podway/config.yaml").read_bytes())
        if (
            config.get("schema") != "podway.workspace/v4"
            or config.get("workspace_kind") != "directory"
            or (standalone / ".podway/.gitignore").exists()
        ):
            raise RuntimeQualificationError(
                f"DIRWS init config or gitignore contract differs: {config}"
            )
        database = standalone / ".podway/runtime/state.sqlite3"
        with closing(
            sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
        ) as connection:
            if connection.execute("PRAGMA user_version").fetchone() != (
                EXPECTED_STORE_GENERATION,
            ):
                raise RuntimeQualificationError("DIRWS init did not create Store 18")

        # workspace show from caller_cwd verifies workspace_kind and directory_root_fingerprint.
        show_proc = run_cli(["--workspace", str(standalone), "workspace", "show"])
        show_payload = json_payload(show_proc)
        show_result = show_payload["result"]
        workspace_uuid = show_payload["workspace"]["uuid"]
        fingerprint = show_result.get("directory_root_fingerprint")
        if (
            show_result.get("workspace_kind") != "directory"
            or show_result.get("schema_generation") != 18
            or show_result.get("contract_manifest_digest") != CONTRACT_MANIFEST_DIGEST
            or show_result.get("root_rebind_required") is not False
            or not isinstance(fingerprint, str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", fingerprint) is None
        ):
            raise RuntimeQualificationError(
                f"unexpected DIRWS workspace show result: {show_result}"
            )

        # Copy synthetic agent-interaction pair and execute full cross-cwd lifecycle:
        # start -> status/observe -> begin -> record/group/decide/complete -> disposition -> archive.
        base_file = standalone / ".podway/procedures/agent-interaction-v3.yaml"
        group_file = standalone / ".podway/procedures/agent-interaction-default-v3.yaml"
        base_file.write_bytes((sources / "agent-interaction-v3.yaml").read_bytes())
        group_file.write_bytes(
            (sources / "agent-interaction-default-v3.yaml").read_bytes()
        )
        base_preview = output_result(
            bounded_process(
                [
                    str(binary),
                    "--contract-generation",
                    "2",
                    "--json",
                    "procedure",
                    "preview",
                    ".podway/procedures/agent-interaction-v3.yaml",
                ],
                cwd=standalone,
                environment=environment,
            ),
            "procedure.preview",
            "podway.successor-authoring-result/v1",
        )
        group_preview = output_result(
            bounded_process(
                [
                    str(binary),
                    "--contract-generation",
                    "2",
                    "--json",
                    "procedure",
                    "preview",
                    ".podway/procedures/agent-interaction-default-v3.yaml",
                ],
                cwd=standalone,
                environment=environment,
            ),
            "procedure.preview",
            "podway.successor-authoring-result/v1",
        )

        dirws_ref = "aq:aquarium:initiative:INIT-DIRWS"
        started = json_payload(
            run_cli(
                [
                    "--workspace",
                    str(standalone),
                    "start",
                    "--procedure",
                    ".podway/procedures/agent-interaction-v3.yaml",
                    "--expect-procedure-digest",
                    base_preview["digest"],
                    "--task",
                    "DIRWS cross-cwd lifecycle",
                    "--context-ref",
                    dirws_ref,
                    "--idempotency-key",
                    "dirws-start-1",
                ]
            )
        )
        session_id = started["result"]["session_id"]

        # Verify status and NativeClient(..., workspace_kind="directory") cross-cwd observation.
        compact = json_payload(
            run_cli(["--workspace", str(standalone), "status", "--compact"])
        )
        if compact["result"]["schema"] != "podway.scoped-compact-status-result/v1":
            raise RuntimeQualificationError("DIRWS compact status schema differs")
        client = NativeClient(
            standalone,
            binary,
            environment=environment,
            generation=3,
            workspace_kind="directory",
        )
        observed = client.observe(if_workspace_uuid=workspace_uuid)
        if (
            observed["schema"] != OBSERVATION_SCHEMA
            or observed["lifecycle"] != "prepared"
            or observed["cursor"]["session"] != session_id
        ):
            raise RuntimeQualificationError(
                f"NativeClient directory observe failed: {observed}"
            )

        def call_stdin(args, payload):
            return json_payload(
                bounded_process(
                    [
                        str(binary),
                        "--contract-generation",
                        "2",
                        "--workspace",
                        str(standalone),
                        "--json",
                        *args,
                    ],
                    cwd=caller_cwd,
                    environment=environment,
                    stdin=json.dumps(payload).encode("utf-8"),
                )
            )

        def current_state():
            obs = client.observe(if_workspace_uuid=workspace_uuid)
            stdin_cursor = dict(obs["cursor"])
            stdin_cursor.pop("session", None)
            return obs, obs["cursor"], stdin_cursor

        run_cli(
            [
                "--workspace",
                str(standalone),
                "begin",
                "--goal",
                "Verify DIRWS full lifecycle.",
                "--criterion",
                "c1=Complete and archive in a standalone directory workspace.",
                "--idempotency-key",
                "dirws-begin-1",
            ]
        )
        obs, _, stdin_cursor = current_state()
        scope_rev = obs["items"][0]["revision"]
        call_stdin(
            ["record", "--stdin"],
            {
                "schema": "podway.scoped-item-record-many-input/v1",
                "context": {
                    "workspace_uuid": workspace_uuid,
                    "cursor": stdin_cursor,
                    "idempotency_key": "dirws-record-scope",
                },
                "operations": [
                    {
                        "item_id": "scope",
                        "expected_item_revision": scope_rev,
                        "record": text_value(
                            "Standalone directory qualification input"
                        ),
                    }
                ],
            },
        )
        obs, _, stdin_cursor = current_state()
        plan = next(
            json.loads(template["stdin_template"])["plan"]
            for template in obs["mutation_templates"]
            if template["command"] == "group.activate"
        )
        basis_digest = sha256(sentinel_bytes)
        call_stdin(
            ["group", "activate", "--stdin"],
            {
                "schema": "podway.group-activate-input/v1",
                "context": {
                    "workspace_uuid": workspace_uuid,
                    "cursor": stdin_cursor,
                    "idempotency_key": "dirws-activate-1",
                },
                "source": {
                    "kind": "document",
                    "format": "yaml",
                    "source": group_file.read_text(encoding="utf-8"),
                },
                "expected_definition": group_preview["digest"],
                "plan": plan,
                "working_copy_basis": {
                    "descriptor": "Standalone directory fixture",
                    "digest": basis_digest,
                },
                "prior_work": [],
            },
        )
        obs, _, stdin_cursor = current_state()
        result_rev = obs["items"][0]["revision"]
        call_stdin(
            ["record", "--stdin"],
            {
                "schema": "podway.scoped-item-record-many-input/v1",
                "context": {
                    "workspace_uuid": workspace_uuid,
                    "cursor": stdin_cursor,
                    "idempotency_key": "dirws-record-result",
                },
                "operations": [
                    {
                        "item_id": "result",
                        "expected_item_revision": result_rev,
                        "record": text_value(
                            "Standalone directory qualification output"
                        ),
                    }
                ],
            },
        )
        _, raw_cursor, _ = current_state()
        run_cli(
            [
                "--workspace",
                str(standalone),
                "group",
                "return",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-cursor",
                json.dumps(raw_cursor),
                "--idempotency-key",
                "dirws-return-1",
            ]
        )
        _, _, stdin_cursor = current_state()
        call_stdin(
            ["goal", "assess-criteria", "--stdin"],
            {
                "schema": "podway.scoped-criterion-assessment-input/v1",
                "context": {
                    "workspace_uuid": workspace_uuid,
                    "cursor": stdin_cursor,
                    "idempotency_key": "dirws-assess-1",
                },
                "actor": "fixture-evaluator",
                "assessments": [
                    {
                        "criterion": "c1",
                        "status": "satisfied",
                        "reason": "DIRWS fixture evidence recorded.",
                        "citations": [{"kind": "execution_result"}],
                    }
                ],
            },
        )
        _, raw_cursor, _ = current_state()
        run_cli(
            [
                "--workspace",
                str(standalone),
                "decide",
                "--option",
                "achieved",
                "--reason",
                "Standalone directory lifecycle criteria met.",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-cursor",
                json.dumps(raw_cursor),
                "--idempotency-key",
                "dirws-decide-1",
            ]
        )
        _, raw_cursor, _ = current_state()
        run_cli(
            [
                "--workspace",
                str(standalone),
                "complete",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-cursor",
                json.dumps(raw_cursor),
                "--idempotency-key",
                "dirws-complete-1",
            ]
        )
        completed_obs = client.observe(if_workspace_uuid=workspace_uuid)
        if completed_obs["lifecycle"] != "completed":
            raise RuntimeQualificationError(
                f"DIRWS session did not complete: {completed_obs['lifecycle']}"
            )
        run_cli(
            [
                "--workspace",
                str(standalone),
                "disposition",
                "not-required",
                "--reason",
                "Disposable DIRWS qualification.",
                "--idempotency-key",
                "dirws-disposition-1",
            ]
        )
        run_cli(
            [
                "--workspace",
                str(standalone),
                "archive",
                "--idempotency-key",
                "dirws-archive-1",
            ]
        )
        archived_ctx = client.context_show(
            session=session_id, archived=True, if_workspace_uuid=workspace_uuid
        )
        if archived_ctx["context_refs"] != [dirws_ref]:
            raise RuntimeQualificationError(
                f"DIRWS archived context show lost ref: {archived_ctx}"
            )

        # Fenced workspace remove from caller_cwd (mismatched UUID refused first, then removed,
        # then idempotently replayed with already_absent=True while preserving outside files).
        wrong_uuid = str(uuid4())
        while wrong_uuid == workspace_uuid:
            wrong_uuid = str(uuid4())
        wrong_remove = run_cli(
            [
                "--workspace",
                str(standalone),
                "workspace",
                "remove",
                "--force",
                "--if-workspace-uuid",
                wrong_uuid,
                "--yes",
                "--idempotency-key",
                "dirws-remove-wrong",
            ],
            expected_exit=None,
        )
        if (
            wrong_remove.returncode == 0
            or error_code(wrong_remove) != "WORKSPACE_UUID_MISMATCH"
        ):
            raise RuntimeQualificationError(
                "DIRWS workspace remove did not reject wrong UUID fence"
            )
        remove_args = [
            "--workspace",
            str(standalone),
            "workspace",
            "remove",
            "--force",
            "--if-workspace-uuid",
            workspace_uuid,
            "--yes",
            "--idempotency-key",
            "dirws-remove-1",
        ]
        workspace_removal_result(run_cli(remove_args), str(standalone), workspace_uuid)
        if (
            (standalone / ".podway").exists()
            or not standalone.is_dir()
            or sentinel.read_bytes() != sentinel_bytes
        ):
            raise RuntimeQualificationError(
                "DIRWS workspace remove did not preserve outside directory files"
            )
        replay = workspace_removal_result(run_cli(remove_args), str(standalone), None)
        if sentinel.read_bytes() != sentinel_bytes:
            raise RuntimeQualificationError(
                "DIRWS workspace remove replay changed outside directory files"
            )

        return {
            "workspace_kind": "directory",
            "config_schema": "podway.workspace/v4",
            "directory_root_fingerprint": fingerprint,
            "cross_cwd_lifecycle_completed_and_archived": True,
            "refusals_verified": [
                "symlink-leaf:WORKSPACE_PATH_UNSAFE",
                "filesystem-root:WORKSPACE_PATH_UNSAFE",
                "enclosing-git:WORKSPACE_INIT_CONFLICT",
                "workspace-worktree-mutual-exclusion:REQUEST_INVALID",
            ],
            "workspace_removal_replay": replay,
        }


def exercise_reset_lifecycle(binary, sources):
    with ScopedRuntime(binary, sources, 0) as runtime:
        start = runtime.call(
            "start",
            "--preset",
            "small-change-v3",
            "--task",
            "Reset guard fixture",
            "--idempotency-key",
            runtime.next_key("reset-fixture-start"),
        )
        workspace = start["workspace"]["uuid"]
        cursor = runtime.observation()["result"]["cursor"]
        fences = (
            "--if-workspace-uuid",
            workspace,
            "--if-session-id",
            cursor["session"],
            "--if-session-revision",
            str(cursor["session_revision"]),
        )
        preview = runtime.call("reset", "--dry-run", *fences)["result"]
        if (
            preview["schema"] != "podway.successor-session-reset-result/v1"
            or preview["eligible"] is not True
            or preview["reset"] is not False
        ):
            raise RuntimeQualificationError(
                "session reset preview did not show an eligible, unmodified session"
            )
        applied = runtime.call(
            "reset", *fences, "--idempotency-key", runtime.next_key("session-reset")
        )["result"]
        if applied["schema"] != preview["schema"] or applied["reset"] is not True:
            raise RuntimeQualificationError(
                "authorized session reset did not apply with the previewed contract"
            )
        runtime.call("observe", error="SESSION_NOT_FOUND")
        arguments = (
            "reset",
            "--all",
            "--yes",
            "--idempotency-key",
            runtime.next_key("fenced-reset"),
        )
        runtime.call(
            *arguments,
            "--if-workspace-uuid",
            str(uuid4()),
            error="WORKSPACE_UUID_MISMATCH",
        )
        if runtime.call("workspace", "show")["workspace"]["uuid"] != workspace:
            raise RuntimeQualificationError(
                "wrong-UUID reset refusal changed workspace identity"
            )
        reset = runtime.call(*arguments, "--if-workspace-uuid", workspace)
        if reset["workspace"]["uuid"] == workspace:
            raise RuntimeQualificationError(
                "authorized fenced reset kept the old workspace UUID"
            )
        if runtime.call(*arguments, "--if-workspace-uuid", workspace) != reset:
            raise RuntimeQualificationError(
                "same-key fenced reset replay changed its receipt"
            )
        lookup = runtime.call("outcome", "lookup", "--idempotency-key", arguments[-1])[
            "result"
        ]
        if not lookup["found"] or lookup["outcome"]["response"] != reset:
            raise RuntimeQualificationError(
                "same-key outcome lookup did not recover the fenced reset receipt"
            )
        if runtime.call("archive", "list")["result"]["count"] != 0:
            raise RuntimeQualificationError(
                "authorized fenced reset retained archived sessions"
            )
        return {
            "session_reset_schema": applied["schema"],
            "fenced_workspace_reset": reset["command"],
            "outcome_recovery": True,
            "empty_archive": True,
        }


PAIR_ROUTES = {
    "aquarium-goal": {
        "decide-work": "acceptable",
        "decide-review": "reviewed",
        "goal-proof-decision": "verify-achieved",
        "approve-closeout": "approved",
    },
    "aquarium-task": {
        "decide-verification": "acceptable",
        "decide-review": "reviewed",
        "task-proof-decision": "verify-achieved",
        "approve-closeout": "approved",
    },
    "aquarium-validation": {
        "decide-audit": "acceptable",
        "decide-final-review": "reviewed",
        "validation-proof-decision": "verify-achieved",
        "approve-closeout": "approved",
    },
    "aquarium-design": {
        "decide-discovery": "adequate",
        "decide-quality": "ready",
        "approve-diff": "approved",
        "approve-application": "approved",
    },
    "aquarium-war-room": {
        "decide-investigation": "sufficient",
        "decide-cause-and-scope": "diagnosis-only",
        "decide-quality": "ready",
        "approve-diff": "approved",
        "approve-documentation": "approved",
    },
}
EPIC_GOAL_ROUTE = {
    "task-ui-route": "not-required",
    "task-result-decision": "ready",
    "task-first-view-decision": "review-ready",
    "task-review-policy": "provider",
    "task-route": "reviewed",
    "task-goal-proof-decision": "verify-achieved",
    "task-commit-decision": "approved",
    "task-postcommit-decision": "verified",
}
EPIC_VALIDATION_ROUTE = {
    "epic-evidence-decision": "readable",
    "epic-ui-route": "not-required",
    "epic-integration-decision": "ready",
    "epic-first-view-decision": "review-ready",
    "epic-review-policy": "provider",
    "epic-route": "reviewed",
    "epic-goal-proof-decision": "verify-achieved",
    "epic-correction-commit-decision": "no-correction-effect-due",
    "epic-master-decision": "approved",
    "epic-record-decision": "approved",
    "epic-postcommit-decision": "verified",
    "epic-whole-epic-confirmation-decision": "confirmed",
}
INITIATIVE_ROUTE = {
    "decide-stage-completion": "proceed-e2e",
    "decide-e2e-outcome": "ready",
    "master-final-acceptance": "approved",
}
QUALIFICATION_SCENARIOS = (
    "store18_runtime",
    "xrefs",
    "dirws",
    "auto_dossier_transition",
    "initiative_dirws_coexistence",
    "disputed_review_escape_hatch",
    "workflow_pairs",
    "agent_interaction",
    "hands_checks",
    "integration_settings",
    "delegated_example",
    "delegated_stale_receipt",
    "upgrade_scenarios",
    "reset_lifecycle",
    "workspace_removal",
)


def pair_guard_values(base, group, options):
    """Use the selected scenario's declared constraints to construct typed input."""
    boundary = base["execution_group"]
    terminal = next(
        node["id"] for node in group["graph"]["nodes"] if node.get("terminal")
    )
    required = {}
    for layer, document in (("base", base), ("group", group)):
        for node in document["graph"]["nodes"]:
            option = options.get(node["id"])
            if not option:
                continue
            definitions = document["node_definitions"][node["use"]]
            selection = next(
                row for row in definitions["options"] if row["id"] == option
            )
            for guard in selection.get("guards", ()):
                ref = guard["evidence"]
                location = {
                    "local": (layer, ref.get("node")),
                    "plan": ("base", boundary["anchor"]),
                    "execution_result": ("group", terminal),
                }[ref["scope"]]
                required.setdefault((*location, ref["item"]), []).append(guard)
    return required


def fixture_value(spec, guards, fixture_digest):
    kind, item = spec["type"], spec["id"]
    scalar = {
        "confirm": True,
        "text": fixture_digest
        if (item == "accepted-target" or item.endswith(("-digest", "-sha256")))
        else "Current bounded fixture evidence.",
        "choice": spec.get("choices", ["pass"])[0],
        "integer": spec.get("minimum", 0),
        "list": ["Retain original fixture evidence."],
        "check_result": "pass"
        if "pass" in spec.get("accepted_outcomes", [])
        else spec.get("accepted_outcomes", ["pass"])[0],
    }.get(kind)
    for guard in guards:
        if "equals" in guard:
            scalar = guard["equals"]
        elif "not_equals" in guard and scalar == guard["not_equals"]:
            if kind == "integer":
                scalar += 1
            elif kind == "confirm":
                scalar = not scalar
            elif kind == "choice":
                scalar = next(choice for choice in spec["choices"] if choice != scalar)
            elif kind == "check_result":
                scalar = next(
                    choice
                    for choice in ("pass", "fail", "inconclusive")
                    if choice != scalar
                )
        elif "at_least" in guard:
            scalar = max(scalar, guard["at_least"])
        elif "at_most" in guard:
            scalar = min(scalar, guard["at_most"])
        elif guard.get("empty"):
            scalar = [] if kind == "list" else ""
    if kind == "artifact":
        return {
            "type": kind,
            "path": "fixture-evidence.json",
            "media_type": "application/json",
        }
    if kind == "check_result":
        return {
            "type": kind,
            "operation_id": spec["operation_id"],
            "operation_digest": spec["operation_digest"],
            "input_basis": {
                "descriptor": "Current synthetic case input",
                "digest": fixture_digest,
            },
            "executor": {"name": "aquarium-fixture", "version": "1"},
            "outcome": scalar,
            "summary": "The fixture supplied the selected qualification outcome.",
            "output_digest": fixture_digest,
        }
    return {"type": kind, "value": scalar}


def report_history(runtime, group, anchor, anchor_item):
    result = runtime.observation()["result"]
    session = result["cursor"]["session"]
    digest = result["base"]["digest"]
    history = (
        ("group", "list"),
        ("group", "show", "--execution", group),
        ("history", "dag", "--definition-digest", digest),
        ("history", "attempts", "--definition-digest", digest),
        ("history", "blockers", "--attempt", json.dumps(anchor)),
        ("history", "item", "--attempt", json.dumps(anchor), "--item", anchor_item),
        ("history", "goal-revisions"),
    )
    return {
        " ".join(command[:2]): runtime.call(*command, "--session", session)["result"][
            "schema"
        ]
        for command in history
    }


def settled_owner_packet(observation, candidate, grant, approval):
    cursor = observation["cursor"]
    workspace = observation["workspace"]
    basis = {"descriptor": "Verified disposable Git candidate", "digest": candidate}
    continuation = {
        "operations": {},
        "pending": [],
        "active_writer": None,
        "cursor": cursor,
        "candidate": candidate,
        "working_copy_basis": basis,
    }
    return {
        "workspace": workspace,
        "candidate": candidate,
        "working_copy_basis": basis,
        "consumed_grants": [],
        "reservations": {},
        "pending_operations": [],
        "_retained_effect_grants": {grant["id"]: grant},
        "_retained_settlement": {
            "admission": {"surfaces": []},
            "dispatch": {"operations": {}},
            "channel": {"operations": {}, "pending": []},
            "continuation": continuation,
        },
        "effect_approval": approval,
        "settlement": {
            "cursor": cursor,
            "workspace": workspace,
            "candidate": candidate,
            "working_copy_basis": basis,
            "pending_operations": [],
            "active_writer": None,
            "operations": {},
            "inventory": {
                surface: {
                    "state": "unused",
                    "reference": "Fixture dispatch ledger",
                    "reservations": [],
                }
                for surface in ("native", "herdr-tui", "herdr-core", "herdr-zcode")
            },
        },
    }


def apply_fixture_document(
    runtime, source_attempt, proposal, approval, assignment, family, candidate
):
    repository = runtime.sandbox
    observation = runtime.observation()["result"]
    cursor = observation["cursor"]
    paths = sorted(proposal["targets"])
    before = scoped_git_images(repository, paths)
    product = repository / "product.txt"

    def product_image():
        return (product.stat().st_ino, product.stat().st_mode, product.read_bytes())

    fingerprint = product_image()
    grant = {
        "id": "fixture-documents",
        "kind": "document",
        "paths": paths,
        "before": before,
        "target": candidate,
        "attempt": cursor["attempt"],
        "operation": "fixture-apply-documents",
        "after": {name: row["after"] for name, row in proposal["targets"].items()},
    }
    packet = settled_owner_packet(
        observation,
        candidate,
        grant,
        {
            "decision_attempt": source_attempt,
            "active_attempt": cursor["attempt"],
            "option": "approved",
            "candidate": candidate,
            "trace": [source_attempt, cursor["attempt"]],
        },
    )
    client = NativeClient(
        repository, runtime.snapshot_binary, environment=runtime.environment
    )
    refusals = []
    if not proposal.get("no_change"):
        refusals.append(
            (
                "changed-diff",
                proposal | {"diff": proposal["diff"] + "\n"},
                approval,
                grant,
                "Document approval is not current",
            )
        )
    if family == "diagnosis":
        product_proposal = {
            "diff": "Proposed product modification",
            "targets": {
                product.name: {"before": sha256(fingerprint[2]), "after": candidate}
            },
        }
        product_grant = grant | {
            "paths": [product.name],
            "before": scoped_git_images(repository, [product.name]),
            "after": {product.name: candidate},
        }
        refusals.append(
            (
                "product-path",
                product_proposal,
                approval | {"proposal": product_proposal},
                product_grant,
                "War Room can apply only canonical Markdown under docs/",
            )
        )
        if not proposal.get("no_change"):
            smuggled = proposal | {
                "diff": proposal["diff"]
                + "diff --git a/product.txt b/product.txt\n"
                + "--- a/product.txt\n+++ b/product.txt\n@@ -1 +1 @@\n"
                + "-"
                + fingerprint[2].decode()
                + "+Unauthorized product change\n"
            }
            refusals.append(
                (
                    "smuggled-product-path",
                    smuggled,
                    approval | {"proposal": smuggled},
                    grant,
                    "Document diff touches a path outside the approved targets",
                )
            )
    refused = []
    for kind, changed, proposed_approval, proposed_grant, message in refusals:

        def forbidden(_targets, failure=kind):
            raise RuntimeQualificationError(f"{failure} invoked the document Writer")

        try:
            scoped_apply_documents(
                client,
                observation,
                packet
                | {"_retained_effect_grants": {proposed_grant["id"]: proposed_grant}},
                proposed_grant,
                changed,
                proposed_approval,
                expected=cursor,
                write_documents=forbidden,
            )
        except BundleError as error:
            if error.code != "authority-required" or str(error) != message:
                raise
            refused.append(kind)
        else:
            raise RuntimeQualificationError(f"{kind} admitted a document write")
        if (
            scoped_git_images(repository, paths) != before
            or product_image() != fingerprint
            or runtime.observation()["result"]["cursor"] != cursor
        ):
            raise RuntimeQualificationError(
                "Refused document write changed the preimage"
            )

    def write(targets):
        if proposal.get("no_change") or targets != proposal["targets"]:
            raise RuntimeQualificationError(
                "checked-applier changed the approved path set"
            )
        bounded_process(
            ["git", "apply", "-"],
            cwd=repository,
            environment=runtime.environment,
            stdin=proposal["diff"].encode(),
        )

    scoped_diff_approval(
        repository, assignment, family, sha256(proposal["diff"].encode())
    )
    admitted, receipt = scoped_apply_documents(
        client,
        observation,
        packet,
        grant,
        proposal,
        approval,
        expected=cursor,
        write_documents=write,
    )
    if (
        receipt["postimages"] != grant["after"]
        or bool(receipt.get("no_change")) != bool(proposal.get("no_change"))
        or not admitted.get("consumed_by")
    ):
        raise RuntimeQualificationError(
            "document writer did not reconcile its approved Git postimages"
        )
    return {
        "refused_changed_diff": "changed-diff" in refused,
        "refused_product_path": "product-path" in refused,
        "refused_smuggled_product_path": "smuggled-product-path" in refused,
        "refusals_preserved_preimages": True,
        "owner_receipt": receipt,
    }


def attempts(runtime, cursor):
    scope = cursor["attempt"]["scope"]
    group = scope.get("group_execution_id")
    digest = scope["definition_digest"] if group else cursor["attempt"]["base_digest"]
    return runtime.call(
        "history",
        "attempts",
        "--session",
        cursor["session"],
        "--definition-digest",
        digest,
        *(("--group-execution", group) if group else ()),
    )["result"]["rows"]


def decision_history(runtime, cursor, result, option, prior, repeated):
    after = result["cursor"]
    rows = attempts(runtime, after)
    [decision] = [row for row in rows if row["attempt"] == cursor["attempt"]]
    if (
        result["operation"] != "session.decide"
        or decision["decision"]["option"] != option
        or after["selected_group"] != cursor["selected_group"]
    ):
        raise RuntimeQualificationError(
            "native Decision receipt did not bind the selected transition"
        )
    old = [
        row["attempt"]["attempt"] for row in prior if row["attempt"]["node"] == repeated
    ]
    now = [row for row in rows if row["attempt"]["node"] == repeated]
    if not old:
        raise RuntimeQualificationError(f"no original {repeated} attempt")
    fresh = [row for row in now if row["attempt"]["attempt"] not in old]
    facts = {
        "decision_attempt": cursor["attempt"]["attempt"],
        "destination": after["attempt"]["node"],
        "before_attempt": old[-1],
        "additional_attempts": len(fresh),
    }
    if after["attempt"]["node"] == repeated:
        if (
            len(fresh) != 1
            or fresh[0]["attempt"] != after["attempt"]
            or not any(
                row["attempt"]["attempt"] == old[-1] and row["validity"] == "stale"
                for row in now
            )
        ):
            raise RuntimeQualificationError(f"native history did not rework {repeated}")
        facts.update(effect="rework", after_attempt=after["attempt"]["attempt"])
    else:
        if (
            fresh
            or {row["attempt"]["attempt"] for row in now} != set(old)
            or decision["validity"] != "valid"
        ):
            raise RuntimeQualificationError(
                f"native advance opened an unexpected {repeated} attempt"
            )
        facts.update(effect="advance", after_attempt=old[-1])
    return facts


def base_replan(runtime, observation, anchor, option, expected_digest):
    before = observation["result"]["cursor"]
    group = before["selected_group"]
    query = ("group", "show", "--session", before["session"], "--execution", group)
    original = runtime.call(*query)["result"]["group"]
    result = runtime.call(
        "group",
        "replan",
        "--stdin",
        payload={
            "schema": "podway.group-replan-input/v1",
            "context": runtime.context(observation),
            "option": option,
            "reason": "The fixture authorizes a new in-scope draft.",
            "working_copy_basis": {
                "descriptor": "Original candidate",
                "digest": expected_digest,
            },
            "feedback": "Retain the previous draft and re-evaluate before replacement.",
        },
    )["result"]
    after = runtime.observation()["result"]["cursor"]
    retained = runtime.call(*query)["result"]["group"]
    if (
        result["schema"] != "podway.successor-group-replan-result/v1"
        or after["selected_group"] is not None
        or after["attempt"]["node"] != anchor
        or after["attempt"]["scope"] != {"kind": "base"}
        or retained["summary"]["execution"] != group
        or retained["summary"]["outcome"] != original["summary"]["outcome"]
        or retained["closure"]["cause"] != "replan"
        or retained["closure"]["source"] != before["attempt"]
        or original["summary"]["outcome"] != "completed"
    ):
        raise RuntimeQualificationError(
            "native Base replan did not retain the completed Group and return to its Anchor: "
            f"{result['schema']}, {after}, {original['summary']}, {retained['summary']}, "
            f"{retained['closure']}"
        )
    return {
        "effect": "replan",
        "destination": anchor,
        "node": before["attempt"]["node"],
        "option": option,
        "prior_execution": group,
        "selection_cleared": True,
        "completed_group_retained": True,
        "receipt_schema": result["schema"],
    }


def packaged_closeout_effect(
    runtime,
    base_id,
    candidate,
    master,
    *,
    kind,
    closeout_path="approved-closeout.md",
    closeout_epic="EPIC-050",
    closeout_task="TASK-239",
):
    repository = runtime.sandbox
    observation = runtime.observation()["result"]
    cursor = observation["cursor"]
    validation = "validation" in base_id
    workflow = "epic-squad" if "-squad-" in base_id else "epic-handler"
    decision_node = (
        ("epic-master-decision" if kind == "records" else "epic-record-decision")
        if validation
        else "task-commit-decision"
    )
    rows = attempts(runtime, cursor)
    [decision] = [
        row
        for row in rows
        if row["attempt"]["node"] == decision_node
        and (row["decision"] or {}).get("option") == "approved"
    ]
    lineage = [
        row["attempt"]
        for row in rows
        if row["trace_sequence"] >= decision["trace_sequence"]
    ]
    approval = {
        "decision_attempt": decision["attempt"],
        "active_attempt": cursor["attempt"],
        "option": "approved",
        "candidate": candidate,
        "trace": lineage,
    }
    client = NativeClient(
        repository, runtime.snapshot_binary, environment=runtime.environment
    )
    path = closeout_path
    raw = (
        b"Approved fixture closeout.\n"
        if closeout_path == "approved-closeout.md"
        else f"Approved fixture closeout for {closeout_epic}/{closeout_task}.\n".encode()
    )
    paths = [path]

    def invoke(grant, owner, callback, *, perform):
        packet = settled_owner_packet(observation, candidate, grant, approval)
        if validation:
            packet["master_acceptance"] = master
        admitted, receipt = owner(
            client, observation, packet, grant, expected=cursor, **{callback: perform}
        )
        if not admitted.get("consumed_by") or receipt["attempt"] != cursor["attempt"]:
            raise RuntimeQualificationError(
                "packaged effect did not consume its exact attempt grant"
            )
        try:
            owner(
                client,
                observation,
                packet,
                grant,
                expected=cursor,
                **{callback: forbidden},
            )
        except BundleError as error:
            if error.code not in {"authority-required", "source-drift"}:
                raise
        else:
            raise RuntimeQualificationError(
                "packaged effect owner repeated its one-time grant"
            )
        return receipt

    def forbidden(*_args):
        raise RuntimeQualificationError(
            "A refused packaged effect reached its owner callback"
        )

    def git(*args):
        return bounded_process(
            ["git", *args], cwd=repository, environment=runtime.environment
        ).stdout

    def grant(name):
        prefix = (
            "fixture-"
            if closeout_path == "approved-closeout.md"
            else f"fixture-{closeout_epic}-{closeout_task}-"
        )
        return {
            "id": prefix + name,
            "kind": name,
            "paths": paths,
            "target": candidate,
            "attempt": cursor["attempt"],
            "before": scoped_git_images(repository, paths),
            "operation": prefix + name + "-owner",
        }

    if kind == "records":
        intended = grant("records") | {"after": {path: sha256(raw)}}
        packet = settled_owner_packet(observation, candidate, intended, approval)
        if validation:
            packet["master_acceptance"] = master | {"paths": ["unapproved.md"]}
        before = scoped_git_images(repository, paths)
        try:
            scoped_write_records(
                client,
                observation,
                packet,
                intended if validation else intended | {"attempt": decision["attempt"]},
                expected=cursor,
                write_records=forbidden,
            )
        except BundleError as error:
            if error.code != ("invalid-input" if validation else "authority-required"):
                raise
        else:
            raise RuntimeQualificationError(
                "scope-mismatched packaged record write was admitted"
            )
        if scoped_git_images(repository, paths) != before:
            raise RuntimeQualificationError(
                "refused packaged record write changed Git state"
            )
        receipt = invoke(
            intended,
            scoped_write_records,
            "write_records",
            perform=lambda: (repository / path).write_bytes(raw),
        )
        return {"kind": kind, "scope_mismatch_refused": True, "receipt": receipt}

    staged = invoke(
        grant("stage"),
        scoped_stage,
        "stage",
        perform=lambda names: git("add", "--", *names),
    )
    head = git("rev-parse", "HEAD").decode().strip()
    tree = (
        fixture_commit_tree(path, raw)
        if closeout_path == "approved-closeout.md"
        else git("write-tree").decode().strip()
    )
    trailers = {
        "Aquarium-Workflow": f"aquarium:{workflow}",
        "Aquarium-Epic": closeout_epic,
        "Aquarium-Task": "none" if validation else closeout_task,
    }
    commit = grant("commit") | {"parent": head, "tree": tree, "trailers": trailers}
    receipt = invoke(
        commit,
        scoped_task_commit,
        "task_commit",
        perform=lambda: git(
            "commit",
            "-qm",
            "Approved fixture closeout",
            "-m",
            "\n".join(f"{key}: {value}" for key, value in trailers.items()),
        ),
    )
    if git("rev-parse", "HEAD^{tree}", "HEAD^").decode().splitlines() != [tree, head]:
        raise RuntimeQualificationError(
            "packaged commit changed the admitted tree or original parent"
        )
    if git("show", f"HEAD:{path}") != raw:
        raise RuntimeQualificationError(
            "packaged commit did not retain the approved document"
        )
    return {"kind": kind, "stage_receipt": staged, "commit_receipt": receipt}


def fixture_commit_tree(path, contents):
    blob = sha1(f"blob {len(contents)}\0".encode() + contents).digest()
    tree = b"100644 " + path.encode() + b"\0" + blob
    return sha1(f"tree {len(tree)}\0".encode() + tree).hexdigest()


def record_packaged_effect(runtime, cursor, item, evidence):
    path = f"{item}.json"
    raw = canonical_json(evidence)
    (runtime.sandbox / path).write_bytes(raw)
    runtime.record_items(
        {item: {"type": "artifact", "path": path, "media_type": "application/json"}}
    )
    history = runtime.call(
        "history",
        "item",
        "--session",
        cursor["session"],
        "--attempt",
        json.dumps(cursor["attempt"]),
        "--item",
        item,
    )["result"]
    if (
        history["schema"] != "podway.successor-history-item-result/v1"
        or history["detail"]["source_attempt"]["attempt"] != cursor["attempt"]
        or history["data"]["digest"] != sha256(raw)
    ):
        raise RuntimeQualificationError(
            f"runtime did not retain the Git owner evidence for {item}"
        )
    return history["data"]["digest"]


def drive_pair(
    runtime,
    base,
    group,
    options,
    *,
    remediation=None,
    branch=None,
    stop_at=None,
    no_change=False,
    context_refs=(),
    existing_cursor=None,
    complete_stopped=False,
    before_terminal_complete=None,
    closeout_path="approved-closeout.md",
    closeout_epic="EPIC-050",
    closeout_task="TASK-239",
):
    """Assert actual native placements and returns for one explicitly selected route."""
    base_doc, group_doc = (
        yaml.safe_load(source.read_bytes()) for source in (base, group)
    )
    boundary = base_doc["execution_group"]
    documents = {"base": base_doc, "group": group_doc}
    placements = {
        layer: {node["id"]: node for node in document["graph"]["nodes"]}
        for layer, document in documents.items()
    }
    runtime.start_pair(
        base,
        group,
        criteria=("proof",),
        context_refs=context_refs,
        existing_cursor=existing_cursor,
    )
    initial = b'{"scenario":"Scoped native qualification"}\n'
    evidence = runtime.sandbox / "fixture-evidence.json"
    evidence.write_bytes(initial)
    digest = sha256(initial)
    trace = []
    expected_node = base_doc["graph"]["entry"]
    group_id = None
    anchor = None
    remediation_pending = remediation
    approval_required = "approve-diff" in placements["base"]
    packaged = base.stem.startswith("epic-")
    master = None
    commit_evidence = None
    product = runtime.sandbox / "product.txt"
    document = runtime.sandbox / "docs/approved.md"
    product_image = b"Original fixture product\n"
    proposal = None
    if approval_required:
        assert not product.exists() and not document.exists()
        product.write_bytes(product_image)
        patch = (
            ""
            if no_change
            else (
                "diff --git a/docs/approved.md b/docs/approved.md\n"
                "new file mode 100644\n"
                "--- /dev/null\n"
                "+++ b/docs/approved.md\n"
                "@@ -0,0 +1 @@\n"
                f"+{initial.decode()}"
            )
        )
        (runtime.sandbox / "proposal.diff").write_text(patch)
        proposal = {
            "diff": patch,
            "targets": {
                document.relative_to(runtime.sandbox).as_posix(): {
                    "before": None,
                    "after": digest,
                }
            },
        }
        if no_change:
            proposal.update(
                no_change=True, targets={}, reason="The diagnosed behavior is expected."
            )
        family = "design" if base.stem == "aquarium-design-v3" else "diagnosis"
        approval = {"source": "user", "decision": "approved", "proposal": proposal}
        document_assignment = {
            "target": {family: {"proposal": proposal}},
            "authority": {"document_approval": approval},
        }
    approved = False
    for _ in range(MAX_GRAPH_STEPS):
        observation = runtime.observation()
        result = observation["result"]
        cursor = result["cursor"]
        attempt = cursor["attempt"]
        if attempt["node"] != expected_node:
            raise RuntimeQualificationError(
                f"{base.stem}: expected {expected_node}, got {attempt['node']}"
            )
        node = attempt["node"]
        layer = (
            "group"
            if cursor["selected_group"] and node in placements["group"]
            else "base"
        )
        placement = placements[layer][node]
        definition = documents[layer]["node_definitions"][placement["use"]]
        active = options
        if branch:
            active = {**options, branch[0]: branch[1]}
        if stop_at:
            final_approval = (
                "approve-application" if family == "design" else "approve-documentation"
            )
            active = active | {final_approval: "stopped"}
            if stop_at == "approve-diff":
                active["approve-diff"] = "stopped"
        if remediation_pending:
            active = {
                **options,
                "decide-audit": "remediation-needed",
                "decide-remediation-return": remediation_pending,
            }
        constraints = pair_guard_values(base_doc, group_doc, active)
        fields = definition.get("items", [])
        if placement.get("skip", {}).get("allowed") and node == "refine":
            failed = runtime.raw(
                [
                    "--json",
                    "skip",
                    "--if-workspace-uuid",
                    observation["workspace"]["uuid"],
                    "--if-cursor",
                    json.dumps(cursor),
                    "--idempotency-key",
                    runtime.next_key("no-reason"),
                ],
                expected_exit=None,
            )
            assert (
                failed.returncode != 0
                and runtime.observation()["result"]["cursor"] == cursor
            )
            runtime.mutate(
                "skip",
                "--reason",
                "The current verified fixture has no refinement obligation.",
            )
            expected_node = placement["next"]
            trace.append({"node": node, "operation": "skip", "reason_required": True})
            continue
        records = {}
        for spec in fields:
            identifier = spec["id"]
            guards = constraints.get((layer, node, identifier), ())
            required = spec.get("required", False) or bool(guards)
            for term in spec.get("required_when", []):
                controlled = records.get(term["item"], {}).get(
                    term.get("field", "value")
                )
                required |= ("equals" in term and controlled == term["equals"]) or (
                    "not_equals" in term and controlled != term["not_equals"]
                )
            if required:
                record = fixture_value(spec, guards, digest)
                if stop_at and identifier == "application-status":
                    record["value"] = "stopped"
                elif proposal and identifier == "proposed-diff":
                    record.update(path="proposal.diff", media_type="text/plain")
                elif proposal and identifier in {
                    "proposed-diff-digest",
                    "approved-diff-digest",
                }:
                    record["value"] = sha256(proposal["diff"].encode())
                elif identifier == "no-unapproved-product-diff":
                    assert product.read_bytes() == product_image
                elif (
                    packaged
                    and identifier == "closeout-resolution-evidence"
                    and node == "epic-master-acceptance"
                ):
                    path = "approved-closeout.md"
                    master = {
                        "source": "user",
                        "decision": "accepted",
                        "mode": "new-commit",
                        "session": cursor["session"],
                        "goal_revision": cursor["goal_revision"],
                        "candidate": digest,
                        "paths": [path],
                        "tree": fixture_commit_tree(
                            path, b"Approved fixture closeout.\n"
                        ),
                    }
                    (runtime.sandbox / "master-acceptance.json").write_bytes(
                        canonical_json(master)
                    )
                    record["path"] = "master-acceptance.json"
                records[identifier] = record
        if records:
            runtime.record_items(records)
        if node == boundary["anchor"] and layer == "base":
            anchor = attempt
            activated = runtime.activate_group(group)
            group_id = activated["result"]["cursor"]["selected_group"]
            expected_node = group_doc["graph"]["entry"]
            trace.append(
                {"node": node, "operation": "group.activate", "group": group_id}
            )
        elif definition["type"] == "decision":
            if definition.get("assessment", {}).get("target") == "session_goal":
                if stop_at and complete_stopped:
                    runtime.assess_scoped(["proof"], "unsatisfied", citations=[])
                    current = runtime.observation()["result"]["cursor"]
                    refused = runtime.mutate(
                        "decide",
                        "--option",
                        "achieved",
                        "--reason",
                        "A stopped approve-diff path cannot achieve the design goal.",
                        error="GOAL_ASSESSMENT_OUTCOME_NOT_ALLOWED",
                    )
                    assert runtime.observation()["result"]["cursor"] == current
                    assert (
                        not document.exists() and product.read_bytes() == product_image
                    )
                    trace.append({"node": node, "refused_achievement": refused["code"]})
                    option = "not-achieved"
                else:
                    runtime.assess_scoped(["proof"], "satisfied", citations=[])
                    if stop_at:
                        current = runtime.observation()["result"]["cursor"]
                        refused = runtime.mutate(
                            "decide",
                            "--option",
                            "achieved",
                            "--reason",
                            "The completed Group alone cannot establish application.",
                            error="OPTION_GUARD_UNSATISFIED",
                        )
                        assert runtime.observation()["result"]["cursor"] == current
                        assert (
                            not document.exists()
                            and product.read_bytes() == product_image
                        )
                        trace.append(
                            {"node": node, "refused_achievement": refused["code"]}
                        )
                        return trace, report_history(
                            runtime, group_id, anchor, boundary["plan_inputs"][0]
                        )
                    option = "achieved"
            else:
                option = active[node]
            if node == "approve-diff" and option == "approved":
                assert proposal and not document.exists()
                assert product.read_bytes() == product_image
            current = runtime.observation()
            before_decide = current["result"]["cursor"]
            if branch == (node, option) and option == "replan-requested":
                if node not in boundary["replan_decisions"]:
                    raise RuntimeQualificationError(
                        "case is missing a declared Base replan"
                    )
                trace.append(
                    base_replan(runtime, current, boundary["anchor"], option, digest)
                )
                return trace, report_history(
                    runtime, group_id, anchor, boundary["plan_inputs"][0]
                )
            if node == "approve-diff" and option == "approved":
                diff_approval_attempt = before_decide["attempt"]
                scoped_diff_approval(
                    runtime.sandbox,
                    document_assignment,
                    family,
                    sha256(proposal["diff"].encode()),
                )
            repeated = (
                "audit"
                if node == "decide-remediation-return"
                else "apply-documents"
                if option == "retry-application"
                else None
            )
            prior_attempts = attempts(runtime, before_decide) if repeated else None
            result = runtime.mutate(
                "decide",
                "--option",
                option,
                "--reason",
                "Current typed evidence admits the selected fixture route.",
            )["result"]
            route = placement["routes"][option]
            expected_node = route["to"]
            trace.append(
                {
                    "node": node,
                    "option": option,
                    "effect": route["effect"],
                    "destination": expected_node,
                }
            )
            if node == "approve-diff":
                approved = option == "approved"
            if repeated:
                facts = decision_history(
                    runtime, before_decide, result, option, prior_attempts, repeated
                )
                expected_effect = (
                    "advance" if option == "direction-required" else "rework"
                )
                if (
                    facts["effect"] != expected_effect
                    or facts["destination"] != expected_node
                ):
                    raise RuntimeQualificationError(
                        "native rework or direction evidence differs from the selected case"
                    )
                trace[-1].update(facts)
                if option == "retry-application":
                    return trace, report_history(
                        runtime, group_id, anchor, boundary["plan_inputs"][0]
                    )
            if node == "decide-remediation-return":
                after = runtime.observation()["result"]["cursor"]
                if (
                    after["selected_group"] != before_decide["selected_group"]
                    or after["attempt"]["node"] != expected_node
                ):
                    raise RuntimeQualificationError(
                        "Validation changed Group or reached the wrong route"
                    )
                if option == "direction-required":
                    if expected_node != "await-user-direction":
                        raise RuntimeQualificationError(
                            "Validation did not wait for direction"
                        )
                    return trace, report_history(
                        runtime, group_id, anchor, boundary["plan_inputs"][0]
                    )
                if expected_node != "audit":
                    raise RuntimeQualificationError(
                        "settled remediation did not restart audit"
                    )
                remediation_pending = None
        elif placement.get("terminal") and layer == "group":
            runtime.finish_group()
            expected_node = boundary["success_return"]
            trace.append({"node": node, "operation": "group.return", "group": group_id})
        else:
            if packaged and node in {
                "epic-apply-records",
                "task-apply-records",
                "task-commit",
                "epic-closeout-commit",
            }:
                kind = "records" if node.endswith("-apply-records") else "commit"
                effect = packaged_closeout_effect(
                    runtime,
                    base.stem,
                    digest,
                    master,
                    kind=kind,
                    closeout_path=closeout_path,
                    closeout_epic=closeout_epic,
                    closeout_task=closeout_task,
                )
                evidence_item = {
                    "task-apply-records": "approved-record-evidence",
                    "task-commit": "verified-commit-reference",
                    "epic-apply-records": "applied-record-evidence",
                    "epic-closeout-commit": "closeout-commit-receipt",
                }[node]
                evidence_digest = record_packaged_effect(
                    runtime, cursor, evidence_item, effect
                )
                effect["native_history"] = {
                    "item": evidence_item,
                    "digest": evidence_digest,
                }
                trace.append({"node": node, "git_owner_effect": effect})
                if kind == "commit":
                    commit_evidence = effect["commit_receipt"]
            if packaged and node in {"task-postcommit", "epic-postcommit"}:
                head = (
                    bounded_process(
                        ["git", "rev-parse", "HEAD"],
                        cwd=runtime.sandbox,
                        environment=runtime.environment,
                    )
                    .stdout.decode()
                    .strip()
                )
                if not commit_evidence or commit_evidence["commit"] != head:
                    raise RuntimeQualificationError(
                        "packaged postcommit did not preserve the exact verified Git owner result"
                    )
                readback_digest = record_packaged_effect(
                    runtime, cursor, "postcommit-evidence", commit_evidence
                )
                trace.append(
                    {
                        "node": node,
                        "git_commit_readback": head,
                        "native_history": readback_digest,
                    }
                )
            if (
                approval_required
                and layer == "base"
                and node in {"document", "apply-documents"}
                and not stop_at
            ):
                if not approved or document.exists():
                    raise RuntimeQualificationError(
                        "document owner lacks its approved preimage"
                    )
                effect = apply_fixture_document(
                    runtime,
                    diff_approval_attempt,
                    proposal,
                    approval,
                    document_assignment,
                    family,
                    digest,
                )
                trace.append({"node": node, "document_effect": effect})
                receipt = runtime.sandbox / "fixture-application-receipt.json"
                receipt.write_bytes(canonical_json(effect["owner_receipt"]))
                runtime.record_items(
                    {
                        "applied-evidence": {
                            "type": "artifact",
                            "path": receipt.name,
                            "media_type": "application/json",
                        }
                    }
                )
            if (
                placement.get("terminal")
                and layer == "base"
                and before_terminal_complete is not None
            ):
                before_terminal_complete(runtime, node)
            try:
                runtime.mutate("complete")
            except RuntimeQualificationError as error:
                latest = runtime.observation()["result"]
                raise RuntimeQualificationError(
                    f"{base.name}:{node}: recorded={list(records)} ready={latest.get('readiness') or latest.get('guidance', {}).get('readiness')}: {error}"
                ) from error
            trace.append({"node": node, "operation": "complete"})
            if placement.get("terminal"):
                if runtime.observation()["result"]["lifecycle"] != "completed":
                    raise RuntimeQualificationError(
                        "native completion did not finish the session"
                    )
                if approval_required and (
                    product.read_bytes() != product_image
                    or (document.read_bytes() if document.exists() else None)
                    != (None if no_change or stop_at else initial)
                ):
                    raise RuntimeQualificationError(
                        "document closeout changed the approved Git scope"
                    )
                return trace, report_history(
                    runtime, group_id, anchor, boundary["plan_inputs"][0]
                )
            expected_node = placement["next"]
    raise RuntimeQualificationError(f"pair exceeded the native step bound: {base.name}")


def exercise_workflow_pairs(binary, repository):
    managed = repository / "plugins/aquarium/assets/podway/procedures"
    packaged = repository / "plugins/aquarium/assets/adaptive/reusable"
    cases = []
    for name, options in PAIR_ROUTES.items():
        cases.append((managed, name, options, None, None))
    for owner in ("handler", "squad"):
        cases.extend(
            (
                (packaged, f"epic-{owner}-goal", EPIC_GOAL_ROUTE, None, None),
                (
                    packaged,
                    f"epic-{owner}-validation",
                    EPIC_VALIDATION_ROUTE,
                    None,
                    None,
                ),
            )
        )
    for branch in ("settled", "direction-required"):
        cases.append(
            (
                managed,
                "aquarium-validation",
                PAIR_ROUTES["aquarium-validation"],
                branch,
                None,
            )
        )
    for name, node, option in (
        ("aquarium-design", "approve-diff", "replan-requested"),
        ("aquarium-design", "approve-application", "replan-requested"),
        ("aquarium-design", "approve-application", "retry-application"),
        ("aquarium-war-room", "approve-diff", "replan-requested"),
        ("aquarium-war-room", "approve-documentation", "replan-requested"),
    ):
        cases.append((managed, name, PAIR_ROUTES[name], None, (node, option)))
    for name in ("aquarium-design", "aquarium-war-room"):
        for boundary in ("approve-diff", "application"):
            cases.append(
                (managed, name, PAIR_ROUTES[name], None, (boundary, "stopped"))
            )
    cases.append(
        (
            managed,
            "aquarium-war-room",
            PAIR_ROUTES["aquarium-war-room"],
            None,
            ("document", "no-change"),
        )
    )

    def run_case(index, case):
        directory, name, options, remediation, branch = case
        base = directory / f"{name}-v3.yaml"
        group = directory / f"{name}-default-v3.yaml"
        stop_at = branch[0] if branch and branch[1] == "stopped" else None
        no_change = branch == ("document", "no-change")
        with ScopedRuntime(binary, directory, index) as runtime:
            trace, history = drive_pair(
                runtime,
                base,
                group,
                options,
                remediation=remediation,
                branch=None if stop_at or no_change else branch,
                stop_at=stop_at,
                no_change=no_change,
            )
        return {
            "pair": name,
            "remediation": remediation,
            "branch": branch,
            "trace": trace,
            "history": history,
        }

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_RUNTIMES) as executor:
        jobs = [
            executor.submit(run_case, index, case) for index, case in enumerate(cases)
        ]
        try:
            return [job.result() for job in jobs]
        except BaseException:
            for job in jobs:
                job.cancel()
            raise


def qualify_runtime(binary: Path, repository: Path) -> dict[str, Any]:
    if sys.flags.optimize:
        raise RuntimeQualificationError(
            "runtime qualification requires Python without optimization"
        )
    check_repository(repository)
    if (
        binary != binary.resolve(strict=True)
        or sha256_file(binary) != RELEASE_BINARY_SHA256
    ):
        raise RuntimeQualificationError(
            f"runtime requires the exact physical {EXPECTED_VERSION} executable"
        )
    fixtures = Path("tests/fixtures/podway")
    for name in (
        "generation-13-populated.sql",
        "generation-15-populated.sql",
        "agent-interaction-v3.yaml",
        "agent-interaction-default-v3.yaml",
        "delegated-example-v3.yaml",
        "delegated-example-default-v3.yaml",
    ):
        checkout_input(repository, fixtures / name)
    temp = Path("/tmp").resolve()
    with tempfile.TemporaryDirectory(
        dir=temp, prefix="aquarium-podway-runtime-"
    ) as directory:
        working = Path(directory)
        native = bounded_process(
            [
                sys.executable,
                "-B",
                str(Path(__file__).resolve()),
                str(working),
                str(binary),
            ],
            cwd=repository,
            environment=fixture_environment(working),
            timeout_seconds=GOAL_RUNTIME_TIMEOUT_SECONDS + RUN_TIMEOUT_SECONDS,
            expected_exit=None,
        )
        if native.returncode:
            raise RuntimeQualificationError(
                f"Scoped runtime failed: {native.stderr.decode(errors='replace').strip()}"
            )
        result = json_payload(native)
    if working.exists():
        raise RuntimeQualificationError("runtime fixture survived cleanup")
    return result


def exercise_auto_dossier_transition(binary, repository):
    """Qualify aquarium-design-v3 Auto-Dossier -> archive -> T01 and semantic-gap abort."""
    managed = repository / "plugins/aquarium/assets/podway/procedures"
    packaged = repository / "plugins/aquarium/assets/adaptive/reusable"
    design_base = managed / "aquarium-design-v3.yaml"
    design_group = managed / "aquarium-design-default-v3.yaml"
    epic_ref = "aq:aquarium:epic:EPIC-059"

    def run_committed_transition(run_index: int, owner: str) -> dict[str, Any]:
        t01_base = packaged / f"epic-{owner}-goal-v3.yaml"
        t01_group = packaged / f"epic-{owner}-goal-default-v3.yaml"
        with ScopedRuntime(binary, managed, run_index) as runtime:
            committed: dict[str, str] = {}

            def commit_before_closeout(rt: ScopedRuntime, terminal_node: str) -> None:
                pre_complete = rt.observation()["result"]
                if (
                    terminal_node != "closeout"
                    or pre_complete["lifecycle"] != "running"
                    or pre_complete["cursor"]["attempt"]["node"] != "closeout"
                ):
                    raise RuntimeQualificationError(
                        f"auto-dossier {owner}: expected running closeout before commit: {pre_complete}"
                    )
                dossier_path = rt.sandbox / "docs/approved.md"
                if not dossier_path.is_file():
                    raise RuntimeQualificationError(
                        f"auto-dossier {owner}: applied fixture dossier is missing"
                    )
                bounded_process(
                    ["git", "add", "docs/approved.md"],
                    cwd=rt.sandbox,
                    environment=rt.environment,
                )
                bounded_process(
                    ["git", "commit", "-q", "-m", "[DOC] Commit fixture Auto-Dossier"],
                    cwd=rt.sandbox,
                    environment=rt.environment,
                )
                sha = (
                    bounded_process(
                        ["git", "rev-parse", "HEAD"],
                        cwd=rt.sandbox,
                        environment=rt.environment,
                    )
                    .stdout.decode("utf-8")
                    .strip()
                )
                if re.fullmatch(r"[0-9a-f]{40}", sha) is None:
                    raise RuntimeQualificationError(
                        f"auto-dossier {owner}: invalid sandbox commit SHA: {sha!r}"
                    )
                committed["commit_sha"] = sha

            drive_pair(
                runtime,
                design_base,
                design_group,
                PAIR_ROUTES["aquarium-design"],
                context_refs=(epic_ref,),
                before_terminal_complete=commit_before_closeout,
            )
            completed_env = runtime.observation()
            completed = completed_env["result"]
            if completed["lifecycle"] != "completed":
                raise RuntimeQualificationError(
                    f"auto-dossier {owner}: design session did not complete"
                )
            commit_sha = committed.get("commit_sha", "")
            head_after = (
                bounded_process(
                    ["git", "rev-parse", "HEAD"],
                    cwd=runtime.sandbox,
                    environment=runtime.environment,
                )
                .stdout.decode("utf-8")
                .strip()
            )
            if not commit_sha or commit_sha != head_after:
                raise RuntimeQualificationError(
                    f"auto-dossier {owner}: pre-closeout commit SHA drifted or missing"
                )
            workspace_uuid = completed_env["workspace"]["uuid"]
            design_session_id = completed["cursor"]["session"]
            design_revision = completed["cursor"]["session_revision"]
            runtime.call(
                "disposition",
                "handed-off",
                "--summary",
                f"Committed Auto-Dossier for {owner} EPIC-059.",
                "--reference",
                f"git:{commit_sha}",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-session-id",
                design_session_id,
                "--if-session-revision",
                str(design_revision),
                "--idempotency-key",
                runtime.next_key(f"auto-dossier-{owner}-handed-off"),
            )
            disposed = runtime.observation()["result"]
            if disposed["lifecycle"] != "completed":
                raise RuntimeQualificationError(
                    f"auto-dossier {owner}: disposed design lifecycle drifted"
                )
            runtime.call(
                "archive",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-session-id",
                design_session_id,
                "--if-session-revision",
                str(disposed["cursor"]["session_revision"]),
                "--idempotency-key",
                runtime.next_key(f"auto-dossier-{owner}-archive"),
            )
            runtime.call("observe", error="SESSION_NOT_FOUND")
            client = NativeClient(
                runtime.sandbox,
                runtime.snapshot_binary,
                environment=runtime.environment,
                generation=3,
            )
            archived_ctx = client.context_show(
                session=design_session_id,
                archived=True,
                if_workspace_uuid=workspace_uuid,
            )
            if archived_ctx["session_location"] != "archived" or archived_ctx[
                "context_refs"
            ] != [epic_ref]:
                raise RuntimeQualificationError(
                    f"auto-dossier {owner}: archived context_refs mismatch: {archived_ctx}"
                )
            runtime.start_pair(
                t01_base,
                t01_group,
                criteria=("proof",),
                context_refs=(epic_ref,),
            )
            t01_obs = runtime.observation()["result"]
            expected_base_id = f"aquarium-epic-{owner}-goal-v3"
            if (
                t01_obs["lifecycle"] != "running"
                or t01_obs["base"]["id"] != expected_base_id
                or t01_obs["cursor"]["session"] == design_session_id
            ):
                raise RuntimeQualificationError(
                    f"auto-dossier {owner}: T01 session failed clean handoff: {t01_obs}"
                )
            archived_list = runtime.call("archive", "list")["result"]
            if archived_list["count"] != 1 or not any(
                row.get("session_id") == design_session_id
                for row in archived_list.get("sessions", [])
            ):
                raise RuntimeQualificationError(
                    f"auto-dossier {owner}: archive list missing design session"
                )
            return {
                "owner": owner,
                "design_session_id": design_session_id,
                "commit_sha": commit_sha,
                "committed_before_closeout": True,
                "archived_context_refs": archived_ctx["context_refs"],
                "t01_base_id": t01_obs["base"]["id"],
                "t01_session_id": t01_obs["cursor"]["session"],
                "t01_lifecycle": t01_obs["lifecycle"],
                "zero_collision": True,
            }

    def run_semantic_gap_abort(run_index: int) -> dict[str, Any]:
        with ScopedRuntime(binary, managed, run_index) as runtime:
            initial_head = (
                bounded_process(
                    ["git", "rev-parse", "HEAD"],
                    cwd=runtime.sandbox,
                    environment=runtime.environment,
                )
                .stdout.decode("utf-8")
                .strip()
            )
            drive_pair(
                runtime,
                design_base,
                design_group,
                PAIR_ROUTES["aquarium-design"],
                stop_at="approve-diff",
                context_refs=(epic_ref,),
                complete_stopped=True,
            )
            aborted_env = runtime.observation()
            aborted = aborted_env["result"]
            if aborted["lifecycle"] != "completed":
                raise RuntimeQualificationError(
                    "semantic-gap abort: design session did not reach completed"
                )
            dossier_path = runtime.sandbox / "docs/approved.md"
            head_after = (
                bounded_process(
                    ["git", "rev-parse", "HEAD"],
                    cwd=runtime.sandbox,
                    environment=runtime.environment,
                )
                .stdout.decode("utf-8")
                .strip()
            )
            if dossier_path.exists() or head_after != initial_head:
                raise RuntimeQualificationError(
                    "semantic-gap abort: repository was modified despite approve-diff stop"
                )
            workspace_uuid = aborted_env["workspace"]["uuid"]
            aborted_session_id = aborted["cursor"]["session"]
            aborted_revision = aborted["cursor"]["session_revision"]
            runtime.call(
                "disposition",
                "not-required",
                "--reason",
                "Semantic-gap abort at approve-diff; zero repository edits applied; escalating to full Design.",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-session-id",
                aborted_session_id,
                "--if-session-revision",
                str(aborted_revision),
                "--idempotency-key",
                runtime.next_key("auto-dossier-abort-not-required"),
            )
            disposed = runtime.observation()["result"]
            runtime.call(
                "archive",
                "--if-workspace-uuid",
                workspace_uuid,
                "--if-session-id",
                aborted_session_id,
                "--if-session-revision",
                str(disposed["cursor"]["session_revision"]),
                "--idempotency-key",
                runtime.next_key("auto-dossier-abort-archive"),
            )
            runtime.call("observe", error="SESSION_NOT_FOUND")
            client = NativeClient(
                runtime.sandbox,
                runtime.snapshot_binary,
                environment=runtime.environment,
                generation=3,
            )
            archived_ctx = client.context_show(
                session=aborted_session_id,
                archived=True,
                if_workspace_uuid=workspace_uuid,
            )
            if archived_ctx["session_location"] != "archived" or archived_ctx[
                "context_refs"
            ] != [epic_ref]:
                raise RuntimeQualificationError(
                    f"semantic-gap abort: archived context_refs mismatch: {archived_ctx}"
                )
            runtime.start_pair(
                design_base,
                design_group,
                criteria=("proof",),
                context_refs=(epic_ref,),
            )
            successor = runtime.observation()["result"]
            if (
                successor["lifecycle"] != "running"
                or successor["base"]["id"] != "aquarium-design-v3"
                or successor["cursor"]["session"] == aborted_session_id
            ):
                raise RuntimeQualificationError(
                    f"semantic-gap abort: successor session failed clean slot start: {successor}"
                )
            return {
                "aborted_session_id": aborted_session_id,
                "zero_repository_edits": True,
                "archived_context_refs": archived_ctx["context_refs"],
                "successor_session_id": successor["cursor"]["session"],
                "successor_lifecycle": successor["lifecycle"],
                "slot_released": True,
            }

    handler_transition = run_committed_transition(0, "handler")
    squad_transition = run_committed_transition(1, "squad")
    semantic_gap_abort = run_semantic_gap_abort(2)
    return {
        "committed_handler_t01_zero_collision": handler_transition["zero_collision"],
        "committed_squad_t01_zero_collision": squad_transition["zero_collision"],
        "semantic_gap_abort_slot_released": semantic_gap_abort["slot_released"],
        "handler_transition": handler_transition,
        "squad_transition": squad_transition,
        "semantic_gap_abort": semantic_gap_abort,
    }


def exercise_initiative_dirws_coexistence(binary, repository):
    """Qualify aquarium-initiative-v3 in DIRWS alongside multi-Epic XREFS Git worktree."""
    packaged = repository / "plugins/aquarium/assets/adaptive/reusable"
    init_base = packaged / "initiative-v3.yaml"
    init_group = packaged / "initiative-default-v3.yaml"
    init_binding_path = packaged / "initiative-v3.binding.json"
    init_base_raw = init_base.read_bytes()
    init_group_raw = init_group.read_bytes()
    init_binding = json.loads(init_binding_path.read_bytes())

    goal_base = packaged / "epic-handler-goal-v3.yaml"
    goal_group = packaged / "epic-handler-goal-default-v3.yaml"
    val_base = packaged / "epic-handler-validation-v3.yaml"
    val_group = packaged / "epic-handler-validation-default-v3.yaml"
    val_binding_path = packaged / "epic-handler-validation-v3.binding.json"
    val_base_raw = val_base.read_bytes()
    val_group_raw = val_group.read_bytes()
    val_binding = json.loads(val_binding_path.read_bytes())

    init_ref = "aq:aquarium:initiative:INIT-060"
    epic_a_ref = "aq:aquarium:epic:EPIC-A01"
    epic_b_ref = "aq:aquarium:epic:EPIC-B01"

    temp_root = Path("/tmp").resolve()
    with tempfile.TemporaryDirectory(
        dir=temp_root, prefix="aquarium-podway-initiative-"
    ) as directory:
        root = Path(directory).resolve()
        root.chmod(0o700)
        environment = fixture_environment(root)
        dirws = root / "initiative_podways" / "INIT-060"
        caller_cwd = root / "caller-cwd"
        private_directory(dirws.parent)
        private_directory(dirws)
        private_directory(caller_cwd)

        sentinel = dirws / "initiative-sentinel.txt"
        sentinel_bytes = b"preserve DIRWS initiative files outside .podway\n"
        sentinel.write_bytes(sentinel_bytes)

        def run_dirws(args, *, stdin=None, expected_exit: int | None = 0):
            return bounded_process(
                [str(binary), "--contract-generation", "2", "--json", *args],
                cwd=caller_cwd,
                environment=environment,
                stdin=stdin,
                expected_exit=expected_exit,
            )

        # 1. Initialize standalone non-Git DIRWS workspace from unrelated caller_cwd.
        init_res = output_result(
            run_dirws(
                [
                    "init",
                    "--workspace-kind",
                    "directory",
                    "--workspace",
                    str(dirws),
                    "--idempotency-key",
                    "init-coex-dirws-init",
                ]
            ),
            "workspace.init",
            "podway.workspace-init-result/v2",
        )
        if init_res.get("initialized") is not True or (dirws / ".git").exists():
            raise RuntimeQualificationError(
                f"initiative DIRWS init contract failed: {init_res}"
            )
        dirws_config = yaml.safe_load((dirws / ".podway/config.yaml").read_bytes())
        if (
            dirws_config.get("schema") != "podway.workspace/v4"
            or dirws_config.get("workspace_kind") != "directory"
            or (dirws / ".podway/.gitignore").exists()
        ):
            raise RuntimeQualificationError(
                f"initiative DIRWS config or gitignore drifted: {dirws_config}"
            )
        with closing(
            sqlite3.connect(
                (dirws / ".podway/runtime/state.sqlite3").as_uri() + "?mode=ro",
                uri=True,
            )
        ) as connection:
            if connection.execute("PRAGMA user_version").fetchone() != (
                EXPECTED_STORE_GENERATION,
            ):
                raise RuntimeQualificationError(
                    "initiative DIRWS did not initialize Store 18"
                )
        dirws_show = json_payload(
            run_dirws(["--workspace", str(dirws), "workspace", "show"])
        )
        dirws_ws = dirws_show["workspace"]["uuid"]

        # 2. Exercise non-Git adaptive_bundles.py retention, mode, and flock hygiene on DIRWS.
        dirws_client = NativeClient(
            dirws,
            binary,
            environment=environment,
            generation=3,
            workspace_kind="directory",
        )

        def qualify_pair_doc(raw, binding_doc, *, group_source):
            checked = qualify(
                native_document(raw, BASE_V3),
                binding_doc,
                group=native_document(group_source, GROUP_V1),
            )
            if checked["status"] != "compatible":
                raise RuntimeQualificationError(
                    f"bundle qualification failed: {checked['issues']}"
                )

        published_init = publish_bundle(
            dirws,
            [".podway/procedures"],
            ".podway/procedures",
            init_base_raw,
            init_binding,
            qualify=qualify_pair_doc,
            native_identity=dirws_client.pair_identity,
            generation=3,
            group_source=init_group_raw,
            workspace_kind="directory",
        )
        init_bundle_id = definition_id(init_binding)
        local_root = dirws / ".podway/procedures/.local"
        bundle_dir = local_root / init_bundle_id
        if (
            published_init["status"] != "resolved"
            or published_init["bundle_id"] != init_bundle_id
            or (local_root / ".gitignore").exists()
            or stat.S_IMODE(local_root.stat().st_mode) != 0o700
            or stat.S_IMODE(bundle_dir.stat().st_mode) != 0o700
            or any(
                stat.S_IMODE((bundle_dir / member).stat().st_mode) != 0o600
                for member in ("procedure.yaml", "group.yaml", "binding.json")
            )
        ):
            raise RuntimeQualificationError(
                f"DIRWS non-Git bundle retention hygiene failed: {published_init}"
            )
        resolved_init = resolve_bundle(
            dirws,
            [".podway/procedures"],
            pair_key(init_binding),
            native_identity=dirws_client.pair_identity,
            generation=3,
            workspace_kind="directory",
        )
        if resolved_init["status"] != "resolved":
            raise RuntimeQualificationError(
                f"DIRWS resolve_bundle failed: {resolved_init}"
            )
        holder_fd = os.open(dirws, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(holder_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                with publication_lock(
                    dirws, workspace_kind="directory", lock_timeout=0.05
                ):
                    raise RuntimeQualificationError(
                        "DIRWS publication_lock succeeded while flock was held"
                    )
            except BundleError as busy_error:
                if busy_error.code != "workspace-busy":
                    raise RuntimeQualificationError(
                        f"DIRWS publication_lock returned unexpected code: {busy_error.code}"
                    ) from busy_error
        finally:
            os.close(holder_fd)
        with publication_lock(dirws, workspace_kind="directory", lock_timeout=0.5):
            pass

        # 3. Start aquarium-initiative-v3 in DIRWS from caller_cwd and advance to execute-epic-stages.
        init_rel_base = (
            Path(published_init["path"]).relative_to(dirws) / "procedure.yaml"
        ).as_posix()
        init_rel_group = (
            Path(published_init["path"]).relative_to(dirws) / "group.yaml"
        ).as_posix()
        init_base_key, init_group_key = pair_key(init_binding)
        init_evidence_bytes = b'{"initiative":"INIT-060","stage":"coexistence"}\n'
        init_evidence_file = dirws / "fixture-evidence.json"
        init_evidence_file.write_bytes(init_evidence_bytes)
        init_evidence_digest = sha256(init_evidence_bytes)

        started_init = json_payload(
            run_dirws(
                [
                    "--workspace",
                    str(dirws),
                    "start",
                    "--procedure",
                    init_rel_base,
                    "--expect-procedure-digest",
                    init_base_key[2],
                    "--task",
                    "INIT-060 DIRWS+XREFS coexistence",
                    "--context-ref",
                    init_ref,
                    "--idempotency-key",
                    "init-coex-start",
                ]
            )
        )
        init_session_id = started_init["result"]["session_id"]
        run_dirws(
            [
                "--workspace",
                str(dirws),
                "begin",
                "--goal",
                "Verify cross-project Initiative execution in DIRWS alongside Git worktrees.",
                "--criterion",
                "c1=Complete DIRWS Initiative lifecycle with concurrent multi-Epic Git worktree.",
                "--idempotency-key",
                "init-coex-begin",
            ]
        )

        dirws_step = 0

        def dirws_key(label: str) -> str:
            nonlocal dirws_step
            dirws_step += 1
            return f"init-coex-{dirws_step}-{label}"

        def dirws_state():
            obs = dirws_client.observe(if_workspace_uuid=dirws_ws)
            stdin_cursor = dict(obs["cursor"])
            stdin_cursor.pop("session", None)
            return obs, obs["cursor"], stdin_cursor

        def dirws_stdin(args, payload):
            return json_payload(
                run_dirws(
                    ["--workspace", str(dirws), *args],
                    stdin=json.dumps(payload).encode("utf-8"),
                )
            )

        def dirws_record(items_map: dict[str, dict[str, Any]], label: str) -> None:
            obs, _, stdin_cursor = dirws_state()
            revisions = {row["item"]: row["revision"] for row in obs["items"]}
            dirws_stdin(
                ["record", "--stdin"],
                {
                    "schema": "podway.scoped-item-record-many-input/v1",
                    "context": {
                        "workspace_uuid": dirws_ws,
                        "cursor": stdin_cursor,
                        "idempotency_key": dirws_key(label),
                    },
                    "operations": [
                        {
                            "item_id": item_id,
                            "expected_item_revision": revisions[item_id],
                            "record": value,
                        }
                        for item_id, value in items_map.items()
                    ],
                },
            )

        def dirws_mutate(*args, label: str) -> dict[str, Any]:
            _, raw_cursor, _ = dirws_state()
            return json_payload(
                run_dirws(
                    [
                        "--workspace",
                        str(dirws),
                        *args,
                        "--if-workspace-uuid",
                        dirws_ws,
                        "--if-cursor",
                        json.dumps(raw_cursor),
                        "--idempotency-key",
                        dirws_key(label),
                    ]
                )
            )

        artifact_ref = {
            "type": "artifact",
            "path": init_evidence_file.name,
            "media_type": "application/json",
        }
        dirws_record(
            {
                "initiative-envelope": artifact_ref,
                "repo-baselines": artifact_ref,
                "provisioning-profiles": artifact_ref,
            },
            "anchor-items",
        )
        obs, _, stdin_cursor = dirws_state()
        anchor_plan = next(
            json.loads(template["stdin_template"])["plan"]
            for template in obs["mutation_templates"]
            if template["command"] == "group.activate"
        )
        dirws_stdin(
            ["group", "activate", "--stdin"],
            {
                "schema": "podway.group-activate-input/v1",
                "context": {
                    "workspace_uuid": dirws_ws,
                    "cursor": stdin_cursor,
                    "idempotency_key": dirws_key("activate"),
                },
                "source": {
                    "kind": "document",
                    "format": "yaml",
                    "source": (dirws / init_rel_group).read_text(encoding="utf-8"),
                },
                "expected_definition": init_group_key[2],
                "plan": anchor_plan,
                "working_copy_basis": {
                    "descriptor": "DIRWS Initiative workspace",
                    "digest": sha256(sentinel_bytes),
                },
                "prior_work": [],
            },
        )
        running_init, _, _ = dirws_state()
        if (
            running_init["lifecycle"] != "running"
            or running_init["cursor"]["attempt"]["node"] != "execute-epic-stages"
            or dirws_client.context_show(
                session=init_session_id, if_workspace_uuid=dirws_ws
            )["context_refs"]
            != [init_ref]
        ):
            raise RuntimeQualificationError(
                f"aquarium-initiative-v3 did not reach execute-epic-stages cleanly: {running_init}"
            )

        # 4. Concurrently run child Git worktree multi-Epic sequence linked via XREFS --context-ref.
        with ScopedRuntime(binary, packaged, 90) as child_runtime:
            child_repo = child_runtime.sandbox
            assert child_repo is not None
            child_ws = child_runtime.call("workspace", "show")["workspace"]["uuid"]
            if child_ws == dirws_ws or (dirws / ".git").exists():
                raise RuntimeQualificationError(
                    "DIRWS workspace collided with child Git worktree"
                )
            child_client = NativeClient(
                child_repo,
                child_runtime.snapshot_binary,
                environment=child_runtime.environment,
                generation=3,
            )

            # Publish epic-handler-validation-v3 in child_repo for real scoped_apply later.
            published_val = publish_bundle(
                child_repo,
                [".podway/procedures"],
                ".podway/procedures",
                val_base_raw,
                val_binding,
                qualify=qualify_pair_doc,
                native_identity=child_client.pair_identity,
                generation=3,
                group_source=val_group_raw,
                workspace_kind="git_worktree",
            )
            val_bundle_id = published_val["bundle_id"]
            val_base_key, val_group_key = pair_key(val_binding)

            # 4a. Epic A (EPIC-A01 / TASK-A01) completes and is disposed handed_off (left unarchived).
            drive_pair(
                child_runtime,
                goal_base,
                goal_group,
                EPIC_GOAL_ROUTE,
                context_refs=(init_ref, epic_a_ref),
                closeout_path="epic-a-closeout.md",
                closeout_epic="EPIC-A01",
                closeout_task="TASK-A01",
            )
            epic_a_terminal_env = child_runtime.observation()
            epic_a_terminal = epic_a_terminal_env["result"]
            if (
                epic_a_terminal["lifecycle"] != "completed"
                or (epic_a_terminal.get("goal") or {}).get("outcome") != "achieved"
            ):
                raise RuntimeQualificationError(
                    f"Epic A Goal did not complete as achieved: {epic_a_terminal}"
                )
            epic_a_cursor = epic_a_terminal["cursor"]
            epic_a_session_id = epic_a_cursor["session"]
            epic_a_groups = child_client.group_list(
                epic_a_session_id, if_workspace_uuid=child_ws
            )["rows"]
            if (
                not epic_a_groups
                or epic_a_cursor.get("goal_revision") is None
                or epic_a_cursor.get("selected_group") is not None
            ):
                raise RuntimeQualificationError(
                    f"Epic A terminal state missing completed group or goal_revision: {epic_a_cursor}"
                )
            epic_a_group_exec = epic_a_groups[-1]["execution"]
            epic_a_sha, epic_a_parent, epic_a_tree = (
                bounded_process(
                    ["git", "rev-parse", "HEAD", "HEAD^", "HEAD^{tree}"],
                    cwd=child_repo,
                    environment=child_runtime.environment,
                )
                .stdout.decode("utf-8")
                .splitlines()
            )

            def pin_child(name: str, body: dict[str, Any]) -> dict[str, Any]:
                raw = canonical_json(body)
                target = child_repo / name
                target.write_bytes(raw)
                return {
                    "path": name,
                    "media_type": "application/json",
                    "sha256": sha256(raw),
                    "bytes": len(raw),
                }

            commit_a_pin = pin_child(
                "commit-a01.json",
                {
                    "task": "TASK-A01",
                    "epic": "EPIC-A01",
                    "workflow": "aquarium:epic-handler",
                    "reconciled_diff": True,
                    "reconciled_identity": True,
                    "commit": epic_a_sha,
                    "parent": epic_a_parent,
                    "tree": epic_a_tree,
                },
            )
            terminal_a_pin = pin_child("terminal-a01.json", epic_a_terminal_env)
            disp_a_payload = {
                "kind": "handed_off",
                "reference": commit_a_pin["path"],
                "summary": "Verified Epic A final member held In Review pre-Validation.",
            }
            disp_a_req = disposition_request(
                "session.terminal_disposition",
                child_ws,
                child_runtime.next_key("epic-a-handed-off"),
                epic_a_cursor,
                disp_a_payload,
            )
            epic_a_disp_env = child_runtime.call(*disp_a_req.argv)
            disp_a_pin = pin_child("disposition-a01.json", epic_a_disp_env)
            epic_a_disposed_obs = child_runtime.observation()["result"]
            epic_a_disposed_cursor = epic_a_disposed_obs["cursor"]

            # Confirm DIRWS Initiative session is untouched while child Git worktree progressed.
            mid_init, _, _ = dirws_state()
            if (
                mid_init["cursor"]["session"] != init_session_id
                or mid_init["cursor"]["attempt"]["node"] != "execute-epic-stages"
            ):
                raise RuntimeQualificationError(
                    "DIRWS Initiative session drifted during child Epic A execution"
                )

            # 4b. Epic B (EPIC-B01 / TASK-B01) executes in the SAME repo, archiving Epic A on start.
            drive_pair(
                child_runtime,
                goal_base,
                goal_group,
                EPIC_GOAL_ROUTE,
                context_refs=(init_ref, epic_b_ref),
                existing_cursor=epic_a_disposed_cursor,
                closeout_path="epic-b-closeout.md",
                closeout_epic="EPIC-B01",
                closeout_task="TASK-B01",
            )
            epic_b_terminal = child_runtime.observation()["result"]
            epic_b_cursor = epic_b_terminal["cursor"]
            epic_b_session_id = epic_b_cursor["session"]
            if epic_b_session_id == epic_a_session_id:
                raise RuntimeQualificationError(
                    "Epic B did not create a distinct session after archiving Epic A"
                )
            epic_b_sha = (
                bounded_process(
                    ["git", "rev-parse", "HEAD"],
                    cwd=child_repo,
                    environment=child_runtime.environment,
                )
                .stdout.decode("utf-8")
                .strip()
            )
            child_runtime.call(
                "disposition",
                "handed-off",
                "--summary",
                "Verified Epic B final member in same repo.",
                "--reference",
                f"git:{epic_b_sha}",
                "--if-workspace-uuid",
                child_ws,
                "--if-session-id",
                epic_b_session_id,
                "--if-session-revision",
                str(epic_b_cursor["session_revision"]),
                "--idempotency-key",
                child_runtime.next_key("epic-b-handed-off"),
            )
            epic_b_disposed_obs = child_runtime.observation()["result"]
            epic_b_disposed_cursor = epic_b_disposed_obs["cursor"]

            archived_after_b = child_runtime.call("archive", "list")["result"]
            if archived_after_b["count"] != 1 or not any(
                row.get("session_id") == epic_a_session_id
                for row in archived_after_b.get("sessions", [])
            ):
                raise RuntimeQualificationError(
                    f"Epic B start did not archive Epic A session: {archived_after_b}"
                )
            epic_a_archived_ctx = child_client.context_show(
                session=epic_a_session_id,
                archived=True,
                if_workspace_uuid=child_ws,
            )
            if epic_a_archived_ctx["session_location"] != "archived" or set(
                epic_a_archived_ctx["context_refs"]
            ) != {init_ref, epic_a_ref}:
                raise RuntimeQualificationError(
                    f"Epic A archived XREFS mismatch: {epic_a_archived_ctx}"
                )

            # Verify multi-repo provenance separation between child_repo and DIRWS.
            provenance = normalize_repository_provenance(
                [
                    {
                        "repository": str(child_repo),
                        "head_sha": epic_b_sha,
                        "epic_id": "EPIC-A01",
                        "commits": [epic_a_sha, epic_b_sha],
                        "evidence": [
                            {
                                "repository": str(child_repo),
                                "path": commit_a_pin["path"],
                                "sha256": commit_a_pin["sha256"],
                            }
                        ],
                    }
                ],
                dirws_workspace=dirws,
            )
            if provenance["schema"] != MULTI_REPO_PROVENANCE_SCHEMA:
                raise RuntimeQualificationError(
                    f"unexpected provenance schema: {provenance}"
                )
            try:
                normalize_repository_provenance(
                    [
                        {
                            "repository": str(dirws),
                            "head_sha": epic_a_sha,
                            "epic_id": "EPIC-A01",
                            "evidence": [],
                        }
                    ],
                    dirws_workspace=dirws,
                )
            except BundleError as overlap_error:
                if overlap_error.code != "unsafe":
                    raise RuntimeQualificationError(
                        f"unexpected overlap error code: {overlap_error.code}"
                    ) from overlap_error
            else:
                raise RuntimeQualificationError(
                    "normalize_repository_provenance did not refuse DIRWS overlap"
                )

            # 4c. Per ADR-0016 §7, advance Initiative through ready-for-e2e and Tier-2 pass
            # BEFORE starting post-Tier-2 child Epic Validation, verifying Epic B stays intact.
            dirws_record(
                {
                    "stage-execution-evidence": artifact_ref,
                    "stage-status": {"type": "choice", "value": "ready-for-e2e"},
                },
                "execute-epic-stages",
            )
            dirws_mutate("complete", label="complete-stages")
            dirws_mutate(
                "decide",
                "--option",
                INITIATIVE_ROUTE["decide-stage-completion"],
                "--reason",
                "All participating child Epics reached pre-Validation In Review.",
                label="decide-stage-completion",
            )
            dirws_record(
                {
                    "e2e-outcome": {"type": "choice", "value": "pass"},
                    "e2e-verification": artifact_ref,
                    "unverified-carryover": artifact_ref,
                },
                "cross-project-e2e",
            )
            dirws_mutate("complete", label="complete-e2e")
            dirws_mutate(
                "decide",
                "--option",
                INITIATIVE_ROUTE["decide-e2e-outcome"],
                "--reason",
                "Tier-2 cross-project E2E verification and teardown passed.",
                label="decide-e2e-outcome",
            )
            dirws_record(
                {
                    "execution-status": {"type": "choice", "value": "completed"},
                    "repo-evidence": artifact_ref,
                    "e2e-verification": artifact_ref,
                    "unverified-carryover": artifact_ref,
                },
                "return-group-result",
            )
            dirws_mutate("group", "return", label="group-return")

            pre_val_child_obs = child_runtime.observation()["result"]
            pre_val_archived = child_runtime.call("archive", "list")["result"]
            if (
                pre_val_child_obs["lifecycle"] != "completed"
                or pre_val_child_obs["lifecycle_guidance"].get(
                    "current_terminal_disposition"
                )
                is not True
                or pre_val_child_obs["cursor"] != epic_b_disposed_cursor
                or pre_val_archived["count"] != 1
            ):
                raise RuntimeQualificationError(
                    "Epic B completed+handed_off cursor did not remain intact until Tier-2 passed"
                )

            # 4d. Post-Tier-2 Epic A Validation start via real adaptive_execution.scoped_apply
            # against real Podway v0.2.20 archives (archiving Epic B only now).
            req_doc = child_repo / "epic-a-requirements.md"
            req_bytes = b"Verify Epic A archived-predecessor Validation start.\n"
            req_doc.write_bytes(req_bytes)
            plan_text = "Approved Epic A member plan"
            assignment: dict[str, Any] = {
                "schema": "aquarium.assignment/v3",
                "role": "executor",
                "purpose": "Start Epic A Validation from archived predecessor proof",
                "instructions": "Verify archived Epic A member and start Validation.",
                "checkpoint": "execute",
                "procedure": None,
                "native": {"workspace": child_ws},
                "evidence": [],
                "gaps": [],
                "deliverables": ["Epic A Validation session"],
                "work": {
                    "repository": str(child_repo),
                    "roadmap": "docs/roadmap/README.md",
                    "epic": "EPIC-A01",
                    "task": None,
                    "workflow_owner": "aquarium:epic-handler",
                    "requirement_sources": [
                        {
                            "id": "epic-a-req",
                            "path": req_doc.name,
                            "sha256": sha256(req_bytes),
                        }
                    ],
                },
                "target": {
                    "plan": plan_text,
                    "procedure_plan": {
                        "generation": 3,
                        "family": "validation",
                        "entrypoint": "epic-handler",
                        "mode": "prepare",
                        "review": {"route": "subagent-review"},
                        "discovery_roots": [".podway/procedures"],
                    },
                },
                "authority": {
                    "allowed": ["execute"],
                    "excluded": [],
                    "review": {"route": "subagent-review"},
                    "preparation": {
                        "native_authoring": True,
                        "roots": [".podway/procedures"],
                        "write_root": ".podway/procedures",
                    },
                    "user_directions": [],
                },
                "success_criteria": [
                    "Verify Epic A archived-predecessor Validation start."
                ],
            }
            scoped_work = work_identity(assignment)
            members_spec = [{"task": "TASK-A01", "scope": "substantive"}]
            assignment["authority"]["user_directions"] = [
                {
                    "source": "user",
                    "decision": "approved",
                    "plan": plan_text,
                    "work": scoped_work,
                    "members": members_spec,
                }
            ]
            roster_pin = pin_child(
                "roster-a01.json",
                {
                    "plan": plan_text,
                    "work": scoped_work,
                    "members": [
                        {
                            **members_spec[0],
                            "group_execution": epic_a_group_exec,
                            "terminal": terminal_a_pin,
                            "disposition": disp_a_pin,
                            "commit": commit_a_pin,
                        }
                    ],
                },
            )
            basis = {
                "descriptor": "Child Git worktree after Epic B",
                "digest": sha256(epic_b_sha.encode("utf-8")),
            }
            settlement_records = {
                "admission": {"surfaces": []},
                "dispatch": {"operations": {}},
                "channel": {"operations": {}, "pending": []},
                "continuation": {
                    "operations": {},
                    "pending": [],
                    "active_writer": None,
                    "candidate": epic_b_sha,
                    "working_copy_basis": basis,
                    "cursor": epic_b_disposed_cursor,
                },
            }
            assignment["native"]["settlement_ledgers"] = {
                name: pin_child(
                    f"settlement-{name}.json",
                    {
                        "work": assignment["work"],
                        "workspace": child_ws,
                        **record,
                    },
                )
                for name, record in settlement_records.items()
            }
            val_expected = {
                "workspace_uuid": child_ws,
                "cursor": epic_b_disposed_cursor,
                "bundle_id": val_bundle_id,
                "operation": None,
            }
            val_start_data = {
                "title": "Epic A Validation",
                "existing": "archive-disposed",
                "context_refs": [init_ref, epic_a_ref],
            }
            val_input_digest = sha256(canonical_json(val_start_data))
            val_consent = {
                "source": "user",
                "reference": "approved-epic-a-validation-start",
                "expected": val_expected,
                "input_digest": val_input_digest,
            }
            val_operation = {
                "schema": "aquarium.adaptive-apply-input/v1",
                "command": "session.start",
                "expected": val_expected,
                "input": val_start_data,
                "idempotency_key": child_runtime.next_key("epic-a-validation-start"),
            }
            packet: dict[str, Any] = {
                "workspace": child_ws,
                "bundle_id": val_bundle_id,
                "journal_root": str(LOCAL / "requests"),
                "pending_operations": [],
                "reservations": {},
                "writers": [],
                "review_receipts": [],
                "consumed_grants": [],
                "workflow_owner": "aquarium:epic-handler",
                "candidate": epic_b_sha,
                "working_copy_basis": basis,
                "pairs": {
                    val_bundle_id: {
                        "base_key": list(val_base_key),
                        "group_key": list(val_group_key),
                    }
                },
                "handler_member_roster": roster_pin,
                "validation_predecessor": {
                    "archived": True,
                    "cursor": epic_a_cursor,
                    "approval": "approved-epic-a-validation-start",
                    "task": "TASK-999",
                    "disposition_request": disp_a_req.pending(),
                },
                "authorizations": [
                    {
                        "source": "user",
                        "reference": "approved-epic-a-validation-start",
                        "expected": val_expected,
                        "input_digest": val_input_digest,
                        "command": "session.start",
                        "consumed": False,
                        "members": ["TASK-A01"],
                    }
                ],
                "settlement": {
                    "cursor": epic_b_disposed_cursor,
                    "workspace": child_ws,
                    "inventory": {
                        surface: {
                            "state": "unused",
                            "reference": "Fixture dispatch ledger",
                            "reservations": [],
                        }
                        for surface in (
                            "native",
                            "herdr-tui",
                            "herdr-core",
                            "herdr-zcode",
                        )
                    },
                    "pending_operations": [],
                    "active_writer": None,
                    "candidate": epic_b_sha,
                    "working_copy_basis": basis,
                    "operations": {},
                },
            }
            qualification = {"assignment": assignment, "v3_runtime": packet}

            # Negative control: mismatched predecessor task is refused fail-closed before mutation.
            try:
                scoped_apply(
                    child_repo,
                    [".podway/procedures"],
                    "epic-handler",
                    qualification,
                    child_client,
                    val_operation,
                    consent=val_consent,
                )
            except BundleError as pred_error:
                if "Archived Validation predecessor" not in str(pred_error):
                    raise RuntimeQualificationError(
                        f"negative control failed for unexpected reason: {pred_error}"
                    ) from pred_error
                if (
                    child_runtime.observation()["result"]["cursor"]
                    != epic_b_disposed_cursor
                ):
                    raise RuntimeQualificationError(
                        "refused archived Validation start mutated the active child session"
                    ) from None
            else:
                raise RuntimeQualificationError(
                    "invalid archived Validation predecessor task was not refused"
                )

            # Positive proof: real scoped_apply starts Epic A Validation from real Podway v0.2.20 archive.
            packet["validation_predecessor"]["task"] = "TASK-A01"
            val_started = scoped_apply(
                child_repo,
                [".podway/procedures"],
                "epic-handler",
                qualification,
                child_client,
                val_operation,
                consent=val_consent,
            )
            val_obs = child_runtime.observation()["result"]
            epic_a_val_session_id = val_obs["cursor"]["session"]
            if (
                val_obs["lifecycle"] != "prepared"
                or val_obs["base"]["id"] != "aquarium-epic-handler-validation-v3"
                or epic_a_val_session_id in {epic_a_session_id, epic_b_session_id}
                or val_started["cursor"]["session"] != epic_a_val_session_id
            ):
                raise RuntimeQualificationError(
                    f"Epic A archived-predecessor Validation start failed: {val_obs}"
                )
            val_ctx = child_client.context_show(
                session=epic_a_val_session_id, if_workspace_uuid=child_ws
            )
            if set(val_ctx["context_refs"]) != {init_ref, epic_a_ref}:
                raise RuntimeQualificationError(
                    f"Epic A Validation XREFS mismatch: {val_ctx}"
                )
            archived_after_val = child_runtime.call("archive", "list")["result"]
            archived_ids = {
                row.get("session_id") for row in archived_after_val.get("sessions", [])
            }
            if archived_after_val["count"] != 2 or not {
                epic_a_session_id,
                epic_b_session_id,
            }.issubset(archived_ids):
                raise RuntimeQualificationError(
                    f"expected both Epic A and Epic B archived after Validation start: {archived_after_val}"
                )

            # 5. Complete aquarium-initiative-v3 Base in DIRWS from caller_cwd and remove DIRWS workspace.
            dirws_record(
                {
                    "acceptance-basis": artifact_ref,
                    "master-acceptance-direction": {
                        "type": "choice",
                        "value": "approved",
                    },
                    "acceptance-binding": {"type": "choice", "value": "exact"},
                    "scope-unchanged": {"type": "choice", "value": "in-scope"},
                    "acceptance-evidence": artifact_ref,
                },
                "initiative-result-basis",
            )
            dirws_mutate("complete", label="complete-result-basis")
            init_base_doc = yaml.safe_load(init_base_raw)
            applicability_spec = next(
                spec
                for spec in init_base_doc["node_definitions"]["initiative-assessment"][
                    "items"
                ]
                if spec["id"] == "evaluator-applicability"
            )
            dirws_record(
                {
                    "evaluator-assessment": artifact_ref,
                    "evaluator-applicability": fixture_value(
                        applicability_spec, (), init_evidence_digest
                    ),
                    "evaluator-unmet-criteria": {"type": "integer", "value": 0},
                    "evaluator-unverified-criteria": {"type": "integer", "value": 0},
                    "evaluator-final-outcome": {"type": "choice", "value": "achieved"},
                },
                "initiative-assessment",
            )
            dirws_mutate("complete", label="complete-assessment")
            dirws_mutate(
                "decide",
                "--option",
                INITIATIVE_ROUTE["master-final-acceptance"],
                "--reason",
                "Master verified exact per-repo commit SHAs and Tier-2 proof.",
                label="master-final-acceptance",
            )
            _, _, stdin_cursor = dirws_state()
            dirws_stdin(
                ["goal", "assess-criteria", "--stdin"],
                {
                    "schema": "podway.scoped-criterion-assessment-input/v1",
                    "context": {
                        "workspace_uuid": dirws_ws,
                        "cursor": stdin_cursor,
                        "idempotency_key": dirws_key("assess-criteria"),
                    },
                    "actor": "fixture-evaluator",
                    "assessments": [
                        {
                            "criterion": "c1",
                            "status": "satisfied",
                            "reason": "DIRWS Initiative and multi-Epic XREFS coexistence verified.",
                            "citations": [{"kind": "execution_result"}],
                        }
                    ],
                },
            )
            dirws_mutate(
                "decide",
                "--option",
                "achieved",
                "--reason",
                "Initiative criteria achieved.",
                label="assess-goal",
            )
            dirws_record({"closeout-evidence": artifact_ref}, "closeout")
            dirws_mutate("complete", label="complete-closeout")
            completed_init, _, _ = dirws_state()
            if (
                completed_init["lifecycle"] != "completed"
                or (completed_init.get("goal") or {}).get("outcome") != "achieved"
            ):
                raise RuntimeQualificationError(
                    f"aquarium-initiative-v3 did not finish as completed/achieved: {completed_init}"
                )
            run_dirws(
                [
                    "--workspace",
                    str(dirws),
                    "disposition",
                    "not-required",
                    "--reason",
                    "Disposable DIRWS Initiative qualification completed.",
                    "--idempotency-key",
                    dirws_key("disposition"),
                ]
            )
            run_dirws(
                [
                    "--workspace",
                    str(dirws),
                    "archive",
                    "--idempotency-key",
                    dirws_key("archive"),
                ]
            )
            archived_init_ctx = dirws_client.context_show(
                session=init_session_id, archived=True, if_workspace_uuid=dirws_ws
            )
            if archived_init_ctx["context_refs"] != [init_ref]:
                raise RuntimeQualificationError(
                    f"archived DIRWS Initiative lost XREFS: {archived_init_ctx}"
                )

            # Remove DIRWS workspace and verify child Git worktree + external sentinel remain intact.
            workspace_removal_result(
                run_dirws(
                    [
                        "--workspace",
                        str(dirws),
                        "workspace",
                        "remove",
                        "--force",
                        "--if-workspace-uuid",
                        dirws_ws,
                        "--yes",
                        "--idempotency-key",
                        dirws_key("remove"),
                    ]
                ),
                str(dirws),
                dirws_ws,
            )
            if (
                (dirws / ".podway").exists()
                or sentinel.read_bytes() != sentinel_bytes
                or child_runtime.observation()["result"]["cursor"]["session"]
                != epic_a_val_session_id
            ):
                raise RuntimeQualificationError(
                    "DIRWS workspace removal disturbed sentinel or child Git worktree session"
                )

            return {
                "dirws_initiative_v3_completed_and_archived": True,
                "dirws_child_worktree_zero_collision": True,
                "dirws_non_git_bundle_hygiene_verified": True,
                "multi_epic_archived_validation_start_verified": True,
                "multi_epic_invalid_predecessor_refused": True,
                "dirws_workspace_uuid": dirws_ws,
                "child_workspace_uuid": child_ws,
                "initiative_session_id": init_session_id,
                "epic_a_goal_session_id": epic_a_session_id,
                "epic_b_goal_session_id": epic_b_session_id,
                "epic_a_validation_session_id": epic_a_val_session_id,
                "epic_a_commit_sha": epic_a_sha,
                "epic_b_commit_sha": epic_b_sha,
                "provenance_schema": provenance["schema"],
                "archived_child_session_count": archived_after_val["count"],
            }


def _drive_packaged_escape_hatch(
    binary: Path,
    packaged_dir: Path,
    run_index: int,
    *,
    pair_name: str,
    options: dict[str, str],
    namespace: str,
    anchor_consumed: int,
    route_decision: str,
    next_policy: str,
    next_authority: str,
    next_provider: str,
    next_route: str,
    next_direction: str,
) -> dict[str, Any]:
    """Qualify zero-diff ordinal 4 -> ordinal 5 in-Group fix-and-review on a packaged pair."""
    base = packaged_dir / f"{pair_name}-v3.yaml"
    group = packaged_dir / f"{pair_name}-default-v3.yaml"
    base_doc = yaml.safe_load(base.read_bytes())
    group_doc = yaml.safe_load(group.read_bytes())
    boundary = base_doc["execution_group"]
    documents = {"base": base_doc, "group": group_doc}
    placements = {
        layer: {node["id"]: node for node in document["graph"]["nodes"]}
        for layer, document in documents.items()
    }
    policy_basis_node = f"{namespace}-review-policy-basis"
    policy_decision_node = f"{namespace}-review-policy"
    record_node = f"{namespace}-record"
    route_node = f"{namespace}-route"
    user_dir_node = f"{namespace}-user-direction"
    dir_decision_node = f"{namespace}-direction-decision"

    with ScopedRuntime(binary, packaged_dir, run_index) as runtime:
        runtime.start_pair(base, group, criteria=("proof",))
        initial = b'{"scenario":"Disputed Mulgae CI/verdict escape hatch"}\n'
        evidence = runtime.sandbox / "fixture-evidence.json"
        evidence.write_bytes(initial)
        digest = sha256(initial)
        work_ref = {"repository": str(runtime.sandbox), "workflow_owner": pair_name}
        finding_digest = sha256(canonical_json([]))
        expected_node = base_doc["graph"]["entry"]
        group_id = None
        master = None
        commit_evidence = None
        review_pass = 0
        first_ordinal = anchor_consumed + 1
        second_ordinal = anchor_consumed + 2
        first_review_facts = None
        second_review_facts = None

        for _ in range(MAX_GRAPH_STEPS):
            observation = runtime.observation()
            result = observation["result"]
            cursor = result["cursor"]
            attempt = cursor["attempt"]
            if attempt["node"] != expected_node:
                raise RuntimeQualificationError(
                    f"{pair_name}: expected {expected_node}, got {attempt['node']}"
                )
            node = attempt["node"]
            layer = (
                "group"
                if cursor["selected_group"] and node in placements["group"]
                else "base"
            )
            placement = placements[layer][node]
            definition = documents[layer]["node_definitions"][placement["use"]]
            active = dict(options)
            if review_pass == 0:
                active[policy_decision_node] = "provider"
                active[route_node] = route_decision
                active[dir_decision_node] = "fix-and-review"
            else:
                active[policy_decision_node] = next_policy
                active[route_node] = "reviewed"
            constraints = pair_guard_values(base_doc, group_doc, active)
            fields = definition.get("items", [])
            records = {}
            for spec in fields:
                identifier = spec["id"]
                guards = constraints.get((layer, node, identifier), ())
                required = spec.get("required", False) or bool(guards)
                for term in spec.get("required_when", []):
                    controlled = records.get(term["item"], {}).get(
                        term.get("field", "value")
                    )
                    required |= ("equals" in term and controlled == term["equals"]) or (
                        "not_equals" in term and controlled != term["not_equals"]
                    )
                if not required:
                    continue
                record = fixture_value(spec, guards, digest)
                if node == boundary["anchor"] and layer == "base":
                    if identifier == "consumed-review-ordinals":
                        record["value"] = anchor_consumed
                    elif identifier == "remaining-review-authority":
                        record["value"] = (
                            "confirmation"
                            if anchor_consumed == 3
                            else "direction-required"
                        )
                elif node == policy_basis_node:
                    if identifier == "review-policy":
                        record["value"] = (
                            "provider" if review_pass == 0 else next_policy
                        )
                    elif identifier == "review-authority":
                        record["value"] = (
                            "provider-current" if review_pass == 0 else next_authority
                        )
                    elif identifier == "review-provider":
                        record["value"] = (
                            "mulgae" if review_pass == 0 else next_provider
                        )
                elif node == record_node:
                    if identifier == "review-ordinal":
                        record["value"] = (
                            first_ordinal if review_pass == 0 else second_ordinal
                        )
                    elif identifier == "review-direction":
                        record["value"] = (
                            "direction-required" if review_pass == 0 else "standard"
                        )
                elif node == user_dir_node:
                    if identifier == "user-direction":
                        record["value"] = "fix-and-review"
                    elif identifier == "scope-unchanged":
                        record["value"] = "in-scope"
                elif (
                    identifier == "closeout-resolution-evidence"
                    and node == "epic-master-acceptance"
                ):
                    path = "approved-closeout.md"
                    master = {
                        "source": "user",
                        "decision": "accepted",
                        "mode": "new-commit",
                        "session": cursor["session"],
                        "goal_revision": cursor["goal_revision"],
                        "candidate": digest,
                        "paths": [path],
                        "tree": fixture_commit_tree(
                            path, b"Approved fixture closeout.\n"
                        ),
                    }
                    (runtime.sandbox / "master-acceptance.json").write_bytes(
                        canonical_json(master)
                    )
                    record["path"] = "master-acceptance.json"
                records[identifier] = record

            if node == record_node:
                scope = {
                    "work": work_ref,
                    "goal_revision": cursor["goal_revision"],
                    "candidate": digest,
                    "finding_digest": finding_digest,
                    "permitted_delta": [],
                }
                if review_pass == 0:
                    first_payload = {
                        "technical_review": {
                            "route": "mulgae",
                            "state": "complete",
                            "ordinal": first_ordinal,
                            "operation": f"{pair_name}-mulgae-{first_ordinal}",
                            "producer": "mulgae-v0.1.28",
                            "checked_target": digest,
                            "direction": "planned",
                            "kind": "remediation-confirmation",
                            "mode": "confirmation-only",
                            "goal_revision": cursor["goal_revision"],
                            "work": work_ref,
                            "terminal_receipt": {
                                "operation": f"{pair_name}-mulgae-{first_ordinal}",
                                "state": "complete",
                                "settled": True,
                                "checked_target": digest,
                            },
                        }
                    }
                    first_kwargs: dict[str, Any] = {}
                    if first_ordinal > 4:
                        first_payload["previous_review"] = {
                            "goal_revision": cursor["goal_revision"],
                            "work": work_ref,
                            "ordinal": anchor_consumed,
                            "route": "mulgae",
                            "settled": True,
                        }
                        first_payload["confirmation_authority"] = (
                            f"master-ordinal-{first_ordinal}-{pair_name}"
                        )
                        first_kwargs["confirmation"] = lambda auth, orig_scope, op: (
                            f"{auth}:{orig_scope['ordinal']}:{op}"
                        )
                    first_review_facts = handler_review_facts(
                        {
                            "effective_route": "mulgae",
                            "prior_ordinal": anchor_consumed,
                            "review_scope": scope,
                        },
                        first_payload,
                        "mulgae",
                        "fresh",
                        **first_kwargs,
                    )
                    assert first_review_facts["assessment-ordinal"] == first_ordinal
                else:
                    outcome = "waived" if next_route == "waived" else "complete"
                    basis = {
                        "effective_route": next_route,
                        "prior_ordinal": first_ordinal,
                        "review_scope": scope,
                    }
                    receipt = {
                        "route": next_route,
                        "state": outcome,
                        "ordinal": second_ordinal,
                        "operation": f"{pair_name}-{next_route}-{second_ordinal}",
                        "producer": "coordinator"
                        if next_route == "waived"
                        else f"{next_route}-adapter",
                        "checked_target": digest,
                        "direction": next_direction,
                        "route_authority": (
                            f"master-fix-and-review-{pair_name}-{second_ordinal}"
                        ),
                        "kind": "remediation-confirmation",
                        "mode": "confirmation-only",
                        "goal_revision": cursor["goal_revision"],
                        "work": work_ref,
                        "terminal_receipt": {
                            "operation": f"{pair_name}-{next_route}-{second_ordinal}",
                            "state": outcome,
                            "settled": True,
                            "checked_target": digest,
                        },
                    }
                    if next_route == "waived":
                        basis["waiver_authority"] = (
                            f"master-waive-{pair_name}-{second_ordinal}"
                        )
                        receipt["provenance"] = "coordinator-waiver"
                        receipt["authority"] = basis["waiver_authority"]
                    second_review_facts = handler_review_facts(
                        basis,
                        {
                            "technical_review": receipt,
                            "previous_review": {
                                "goal_revision": cursor["goal_revision"],
                                "work": work_ref,
                                "ordinal": first_ordinal,
                                "route": "mulgae",
                                "settled": True,
                            },
                            "confirmation_authority": (
                                f"master-ordinal-{second_ordinal}-{pair_name}"
                            ),
                        },
                        next_route,
                        "fresh",
                        confirmation=lambda auth, orig_scope, op: (
                            f"{auth}:{orig_scope['ordinal']}:{op}"
                        ),
                    )
                    assert second_review_facts["assessment-ordinal"] == second_ordinal
                    assert second_review_facts["route-direction"] == next_direction
                    assert second_review_facts["review-route"] == next_route
                    assert second_review_facts["candidate"] == digest

            if records:
                runtime.record_items(records)
            if node == boundary["anchor"] and layer == "base":
                activated = runtime.activate_group(group)
                group_id = activated["result"]["cursor"]["selected_group"]
                expected_node = group_doc["graph"]["entry"]
            elif definition["type"] == "decision":
                if definition.get("assessment", {}).get("target") == "session_goal":
                    runtime.assess_scoped(["proof"], "satisfied", citations=[])
                    option = "achieved"
                else:
                    option = active[node]
                runtime.mutate(
                    "decide",
                    "--option",
                    option,
                    "--reason",
                    "Current typed evidence admits the disputed-CI escape hatch.",
                )
                expected_node = placement["routes"][option]["to"]
                if node == dir_decision_node and option == "fix-and-review":
                    assert (
                        runtime.observation()["result"]["cursor"]["selected_group"]
                        == group_id
                    )
                    review_pass = 1
            elif placement.get("terminal") and layer == "group":
                runtime.finish_group()
                expected_node = boundary["success_return"]
            else:
                if node in {
                    "epic-apply-records",
                    "task-apply-records",
                    "task-commit",
                    "epic-closeout-commit",
                }:
                    kind = "records" if node.endswith("-apply-records") else "commit"
                    effect = packaged_closeout_effect(
                        runtime,
                        base.stem,
                        digest,
                        master,
                        kind=kind,
                    )
                    evidence_item = {
                        "task-apply-records": "approved-record-evidence",
                        "task-commit": "verified-commit-reference",
                        "epic-apply-records": "applied-record-evidence",
                        "epic-closeout-commit": "closeout-commit-receipt",
                    }[node]
                    record_packaged_effect(runtime, cursor, evidence_item, effect)
                    if kind == "commit":
                        commit_evidence = effect["commit_receipt"]
                if node in {"task-postcommit", "epic-postcommit"}:
                    assert commit_evidence is not None
                    record_packaged_effect(
                        runtime, cursor, "postcommit-evidence", commit_evidence
                    )
                runtime.mutate("complete")
                if placement.get("terminal"):
                    assert runtime.observation()["result"]["lifecycle"] == "completed"
                    assert first_review_facts is not None
                    assert second_review_facts is not None
                    return {
                        "pair": pair_name,
                        "anchor_consumed": anchor_consumed,
                        "route_decision": route_decision,
                        "next_route": next_route,
                        "next_direction": next_direction,
                        "zero_diff_in_group": True,
                        "disputed_ordinal": first_review_facts["assessment-ordinal"],
                        "escape_ordinal": second_review_facts["assessment-ordinal"],
                        "same_group_id": group_id,
                    }
                expected_node = placement["next"]
        raise RuntimeQualificationError(
            f"packaged escape hatch exceeded step bound: {pair_name}"
        )


def exercise_disputed_review_escape_hatch(
    binary: Path, repository: Path, root: Path
) -> dict[str, Any]:
    """Qualify zero-diff switch-route/waived in-Group fix-and-review across packaged and managed v3 pairs."""
    packaged = repository / "plugins/aquarium/assets/adaptive/reusable"
    packaged_specs = (
        (
            "epic-handler-goal",
            EPIC_GOAL_ROUTE,
            "task",
            3,
            "await-direction",
            "provider",
            "provider-current",
            "herdr",
            "herdr",
            "switch-route",
        ),
        (
            "epic-handler-validation",
            EPIC_VALIDATION_ROUTE,
            "epic",
            4,
            "budget-exhausted",
            "waiver",
            "waiver-current",
            "none",
            "waived",
            "waive",
        ),
        (
            "epic-squad-goal",
            EPIC_GOAL_ROUTE,
            "task",
            3,
            "await-direction",
            "waiver",
            "waiver-current",
            "none",
            "waived",
            "waive",
        ),
        (
            "epic-squad-validation",
            EPIC_VALIDATION_ROUTE,
            "epic",
            4,
            "budget-exhausted",
            "provider",
            "provider-current",
            "subagent",
            "subagent-review",
            "switch-route",
        ),
    )

    def run_packaged():
        results = {}
        for idx, spec in enumerate(packaged_specs, 100):
            (
                pair_name,
                options,
                namespace,
                anchor_consumed,
                route_decision,
                next_policy,
                next_authority,
                next_provider,
                next_route,
                next_direction,
            ) = spec
            results[pair_name] = _drive_packaged_escape_hatch(
                binary,
                packaged,
                idx,
                pair_name=pair_name,
                options=options,
                namespace=namespace,
                anchor_consumed=anchor_consumed,
                route_decision=route_decision,
                next_policy=next_policy,
                next_authority=next_authority,
                next_provider=next_provider,
                next_route=next_route,
                next_direction=next_direction,
            )
        return results

    def managed_task_in_group_switch_and_waive():
        trace = []
        case = GoalRuntimeFixture(
            root / "runtime-task-escape-in-group", binary, trace, family="task"
        )
        case.start()
        group_id = case.activate(0)["cursor"]["selected_group"]
        case.work()
        assert (
            case.review(
                1,
                provider="mulgae",
                direction="direction-required",
                decision="await-direction",
            )["cursor"]["attempt"]["node"]
            == "await-user-direction"
        )
        case.action(
            {
                "user-direction": "fix-and-review",
                "scope-unchanged": "in-scope",
                "direction-evidence": None,
            }
        )
        case.apply(
            "session.decide",
            {
                "option": "fix-and-review",
                "reason": "Master authorizes zero-diff switch-route to herdr.",
            },
            source="user",
            id="task-escape-switch-2",
        )
        case.assignment["authority"]["review"]["route"] = "herdr"
        case.work()
        assert (
            case.review(
                2,
                provider="herdr",
                direction="direction-required",
                decision="await-direction",
            )["cursor"]["attempt"]["node"]
            == "await-user-direction"
        )
        case.action(
            {
                "user-direction": "fix-and-review",
                "scope-unchanged": "in-scope",
                "direction-evidence": None,
            }
        )
        case.apply(
            "session.decide",
            {
                "option": "fix-and-review",
                "reason": "Master authorizes zero-diff waiver at ordinal 3.",
            },
            source="user",
            id="task-escape-waive-3",
        )
        case.assignment["authority"]["review"]["route"] = "waived"
        case.work()
        case.review(3, provider="waived", direction="standard", decision="reviewed")
        assert case.observation()["cursor"]["selected_group"] == group_id
        assert case.finish_group("completed")["execution_status"] == "completed"
        obs = case.observation()
        total = scoped_review_carryover(
            case.client,
            obs,
            scoped_group_list(case.client, obs),
            case.packet | {"_review_route": "waived"},
            total=True,
        )
        assert total == 3
        return {
            "family": "task",
            "in_group_switch_route": True,
            "in_group_waived": True,
            "providers": [row["provider"] for row in case.packet["review_receipts"]],
            "ordinals": [row["ordinal"] for row in case.packet["review_receipts"]],
            "zero_diff": len(
                {row["candidate"] for row in case.packet["review_receipts"]}
            )
            == 1,
            "carryover_total": total,
        }

    def managed_task_ordinal_4_to_5():
        trace = []
        case = GoalRuntimeFixture(
            root / "runtime-task-escape-ord4-5", binary, trace, family="task"
        )
        case.start()
        group_id = case.activate(0)["cursor"]["selected_group"]
        for ordinal in (1, 2, 3):
            case.work()
            case.review(
                ordinal,
                provider="mulgae",
                direction="standard",
                decision="correct-work-unit",
            )
        case.work()
        assert (
            case.review(
                4,
                provider="mulgae",
                direction="direction-required",
                decision="await-direction",
            )["cursor"]["attempt"]["node"]
            == "await-user-direction"
        )
        case.action(
            {
                "user-direction": "fix-and-review",
                "scope-unchanged": "in-scope",
                "direction-evidence": None,
            }
        )
        case.apply(
            "session.decide",
            {
                "option": "fix-and-review",
                "reason": "Master authorizes zero-diff ordinal 5 switch-route to herdr.",
            },
            source="user",
            id="task-escape-ord5-herdr",
            review_ordinal=5,
            check_lookup=True,
        )
        case.assignment["authority"]["review"]["route"] = "herdr"
        case.work()
        case.review(5, provider="herdr", direction="standard", decision="reviewed")
        assert case.observation()["cursor"]["selected_group"] == group_id
        assert case.finish_group("completed")["execution_status"] == "completed"
        obs = case.observation()
        total = scoped_review_carryover(
            case.client,
            obs,
            scoped_group_list(case.client, obs),
            case.packet | {"_review_route": "herdr"},
            total=True,
        )
        assert total == 5
        return {
            "family": "task",
            "ordinal_4_to_5_in_group_switch_route": True,
            "providers": [row["provider"] for row in case.packet["review_receipts"]],
            "ordinals": [row["ordinal"] for row in case.packet["review_receipts"]],
            "zero_diff": len(
                {row["candidate"] for row in case.packet["review_receipts"]}
            )
            == 1,
            "carryover_total": total,
        }

    def managed_task_stop_base_replan():
        trace = []
        case = GoalRuntimeFixture(
            root / "runtime-task-escape-base-replan", binary, trace, family="task"
        )
        case.start()
        case.activate(0)
        case.work()
        assert (
            case.review(
                1,
                provider="mulgae",
                direction="direction-required",
                decision="await-direction",
            )["cursor"]["attempt"]["node"]
            == "await-user-direction"
        )
        prior_group = case.stop_and_base_replan(anchor="record-plan")
        case.assignment["authority"]["review"]["route"] = "subagent-review"
        replacement = case.activate(1, prior_group)["cursor"]["selected_group"]
        assert replacement not in {None, prior_group}
        case.work()
        case.review(
            2, provider="subagent-review", direction="standard", decision="reviewed"
        )
        assert case.finish_group("completed")["execution_status"] == "completed"
        obs = case.observation()
        total = scoped_review_carryover(
            case.client,
            obs,
            scoped_group_list(case.client, obs),
            case.packet | {"_review_route": "subagent-review"},
            total=True,
        )
        assert total == 2
        return {
            "family": "task",
            "ordinals_1_3_stop_base_replan": True,
            "anchor": "record-plan",
            "providers": [row["provider"] for row in case.packet["review_receipts"]],
            "ordinals": [row["ordinal"] for row in case.packet["review_receipts"]],
            "carryover_total": total,
        }

    def managed_validation_escape_and_replan():
        trace = []
        case = GoalRuntimeFixture(
            root / "runtime-validation-escape", binary, trace, family="validation"
        )
        case.start()
        group_id = case.activate(0)["cursor"]["selected_group"]
        case.work()
        assert (
            case.review(
                1,
                provider="mulgae",
                direction="direction-required",
                decision="await-direction",
            )["cursor"]["attempt"]["node"]
            == "await-user-direction"
        )
        case.action(
            {
                "user-direction": "fix-and-review",
                "scope-unchanged": "in-scope",
                "direction-evidence": None,
            }
        )
        case.apply(
            "session.decide",
            {
                "option": "fix-and-review",
                "reason": "Master authorizes zero-diff switch-route to subagent-review.",
            },
            source="user",
            id="val-escape-switch-2",
        )
        case.assignment["authority"]["review"]["route"] = "subagent-review"
        case.work()
        assert (
            case.review(
                2,
                provider="subagent-review",
                direction="direction-required",
                decision="await-direction",
            )["cursor"]["attempt"]["node"]
            == "await-user-direction"
        )
        assert case.observation()["cursor"]["selected_group"] == group_id
        prior_group = case.stop_and_base_replan(anchor="capture-baseline")
        case.assignment["authority"]["review"]["route"] = "waived"
        replacement = case.activate(2, prior_group)["cursor"]["selected_group"]
        assert replacement not in {None, prior_group}
        case.work()
        case.review(3, provider="waived", direction="standard", decision="reviewed")
        assert case.finish_group("completed")["execution_status"] == "completed"
        obs = case.observation()
        total = scoped_review_carryover(
            case.client,
            obs,
            scoped_group_list(case.client, obs),
            case.packet | {"_review_route": "waived"},
            total=True,
        )
        assert total == 3
        return {
            "family": "validation",
            "in_group_switch_route": True,
            "ordinals_1_3_stop_base_replan": True,
            "anchor": "capture-baseline",
            "providers": [row["provider"] for row in case.packet["review_receipts"]],
            "ordinals": [row["ordinal"] for row in case.packet["review_receipts"]],
            "zero_diff": len(
                {row["candidate"] for row in case.packet["review_receipts"]}
            )
            == 1,
            "carryover_total": total,
        }

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_RUNTIMES) as executor:
        packaged_future = executor.submit(run_packaged)
        task_in_group_future = executor.submit(managed_task_in_group_switch_and_waive)
        task_ord45_future = executor.submit(managed_task_ordinal_4_to_5)
        task_replan_future = executor.submit(managed_task_stop_base_replan)
        validation_future = executor.submit(managed_validation_escape_and_replan)
        return {
            "packaged": packaged_future.result(),
            "managed_task_in_group": task_in_group_future.result(),
            "managed_task_ordinal_4_to_5": task_ord45_future.result(),
            "managed_task_stop_base_replan": task_replan_future.result(),
            "managed_validation": validation_future.result(),
        }


def collect_runtime(binary, repository, fixture):
    sources = repository / "tests/fixtures/podway"
    goal = exercise_goal_runtime(fixture, binary)
    with ScopedRuntime(binary, sources, 0) as runtime:
        removal = runtime.exercise_workspace_removal()
    callers, hands = exercise_agent_pair(binary, sources)
    return {
        "execution_model": "direct",
        "contract_manifest_digest": CONTRACT_MANIFEST_DIGEST,
        "podway_source_commit": RELEASE_SOURCE_COMMIT,
        "runtime_procedure_count": len(PAIR_ROUTES),
        "store18_runtime": goal,
        "xrefs": exercise_xrefs(binary, sources),
        "dirws": exercise_dirws(binary, sources),
        "auto_dossier_transition": exercise_auto_dossier_transition(binary, repository),
        "initiative_dirws_coexistence": exercise_initiative_dirws_coexistence(
            binary, repository
        ),
        "disputed_review_escape_hatch": exercise_disputed_review_escape_hatch(
            binary, repository, fixture
        ),
        "workflow_pairs": exercise_workflow_pairs(binary, repository),
        "agent_interaction": callers,
        "hands_checks": hands,
        "integration_settings": exercise_settings_and_cleanup(binary, sources),
        "delegated_example": exercise_delegated_pair(binary, sources),
        "delegated_stale_receipt": exercise_delegated_pair(binary, sources, stale=True),
        "upgrade_scenarios": exercise_store_refusals(binary, sources),
        "reset_lifecycle": exercise_reset_lifecycle(binary, sources),
        "workspace_removal": removal,
    }


if __name__ == "__main__":
    if sys.flags.optimize:
        raise SystemExit("runtime qualification requires Python without optimization")
    check_repository(ROOT)
    fixture, executable = map(Path, sys.argv[1:])
    if (
        fixture != fixture.resolve(strict=True)
        or fixture.parent != Path("/tmp").resolve()
        or not fixture.name.startswith("aquarium-podway-runtime-")
    ):
        raise SystemExit("Goal runtime requires an owned physical fixture directory")
    if (
        executable != executable.resolve(strict=True)
        or sha256_file(executable) != RELEASE_BINARY_SHA256
    ):
        raise SystemExit(f"Goal runtime requires the exact {EXPECTED_VERSION} binary")
    print(json.dumps(collect_runtime(executable, ROOT, fixture)))
