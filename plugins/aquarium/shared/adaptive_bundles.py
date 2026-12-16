"""Ignored, self-contained Procedure bundles and exact native-key lookup."""

import contextlib
import ctypes
import errno
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
import uuid
from pathlib import Path

from adaptive_definitions import (
    BASE_V3,
    BINDING_V3,
    GROUP_V1,
    DefinitionError,
    canonical_json,
    definition_id,
    member_key,
    native_document,
    native_key,
    pair_key,
    parse_definition,
)
from adaptive_entrypoint import (
    WORKSPACE_KINDS,
    resolve_cli_workspace_target,
)
from adaptive_entrypoint import (
    validate_directory_workspace_path as _validate_directory_workspace_path,
)

MULTI_REPO_PROVENANCE_SCHEMA = "aquarium.multi-repo-provenance/v1"
_COMMIT_SHA_RE = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_EPIC_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_SHA256_DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}")


def _check_private_directory_mode(mode, label):
    if not stat.S_ISDIR(mode) or stat.S_IMODE(mode) != 0o700:
        raise BundleError(
            "unsafe",
            f"Directory workspace path must have strict 0700 permissions: {label}",
        )


def _check_private_file_mode(mode, label):
    if not stat.S_ISREG(mode) or stat.S_IMODE(mode) != 0o600:
        raise BundleError(
            "unsafe",
            f"Directory workspace file must have strict 0600 permissions: {label}",
        )


def check_directory_bundle_permissions(repository, path, *, generation=3):
    """Verify strict 0700 directory and 0600 regular-file modes on a DIRWS bundle."""
    repository = validate_directory_workspace_path(repository)
    with directory(repository, repository) as root_fd:
        _check_private_directory_mode(os.fstat(root_fd).st_mode, repository)
    path = contained(repository, path)
    with directory(repository, path.parent) as parent_fd:
        _check_private_directory_mode(os.fstat(parent_fd).st_mode, path.parent)
    with directory(repository, path) as bundle_fd:
        _check_private_directory_mode(os.fstat(bundle_fd).st_mode, path)
        for name in bundle_members(generation):
            try:
                member_fd = os.open(
                    name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=bundle_fd
                )
            except OSError as exc:
                raise BundleError(
                    "missing" if exc.errno == errno.ENOENT else "unsafe",
                    f"Cannot verify DIRWS bundle member: {path / name}",
                ) from exc
            try:
                _check_private_file_mode(os.fstat(member_fd).st_mode, path / name)
            finally:
                os.close(member_fd)


class BundleError(ValueError):
    def __init__(self, code, message, details=None):
        super().__init__(message)
        self.code = code
        self.details = {} if details is None else details


def validate_directory_workspace_path(path):
    """Fail-closed directory workspace guards raising BundleError."""
    return _validate_directory_workspace_path(path, error_cls=BundleError)


def resolve_workspace_target(
    *, repository=None, workspace=None, worktree=None, workspace_kind=None
):
    """Resolve CLI workspace selectors raising BundleError."""
    return resolve_cli_workspace_target(
        repository=repository,
        workspace=workspace,
        worktree=worktree,
        workspace_kind=workspace_kind,
        error_cls=BundleError,
    )


def sha256(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def contained(repository, path):
    raw = Path(path)
    if ".." in raw.parts:
        raise BundleError("unsafe", "Definition path cannot contain parent traversal")
    repository = Path(repository).resolve()
    path = Path(os.path.abspath(repository / raw))
    try:
        relative = path.relative_to(repository)
    except ValueError as exc:
        raise BundleError("unsafe", "Definition path leaves the worktree") from exc
    if relative.parts and relative.parts[0] == ".git":
        raise BundleError("unsafe", "Definition path is not a source location")
    return path


@contextlib.contextmanager
def directory(repository, path, *, create=False, allow_missing=False, dir_mode=0o777):
    repository = Path(repository).resolve()
    path = contained(repository, path)
    descriptors = []
    missing = False
    try:
        try:
            descriptor = os.open(
                repository, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            )
            descriptors.append(descriptor)
            for part in path.relative_to(repository).parts:
                if create:
                    try:
                        os.mkdir(part, dir_mode, dir_fd=descriptor)
                    except FileExistsError:
                        pass
                try:
                    descriptor = os.open(
                        part,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=descriptor,
                    )
                except FileNotFoundError:
                    if not allow_missing:
                        raise
                    missing = True
                    break
                descriptors.append(descriptor)
        except OSError as exc:
            raise BundleError(
                "missing" if exc.errno == errno.ENOENT else "unsafe",
                f"Unsafe or unavailable definition directory: {path}",
            ) from exc
        yield None if missing else descriptor
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def read_regular(repository, path):
    path = contained(repository, path)
    with directory(repository, path.parent) as parent:
        return read_member(parent, path.name, path)


def read_member(parent, name, label):
    try:
        descriptor = os.open(
            name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent
        )
    except OSError as exc:
        raise BundleError(
            "missing" if exc.errno == errno.ENOENT else "unsafe",
            f"Cannot read definition: {label}",
        ) from exc
    with os.fdopen(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise BundleError("unsafe", f"Definition is not a regular file: {label}")
        return stream.read()


def read_approved_plan(repository, plan):
    from adaptive_channel import valid_plan_reference

    if not valid_plan_reference(plan):
        raise BundleError("authority-required", "Exact approved plan is unavailable")
    if isinstance(plan, str):
        return plan.encode("utf-8")
    raw = read_regular(repository, Path(plan["path"]))
    if sha256(raw) != plan["sha256"] or len(raw) != plan["bytes"]:
        raise BundleError("source-drift", "Approved plan bytes differ from their pin")
    return raw


def git(repository, *arguments):
    result = subprocess.run(
        [
            "git",
            *(["--literal-pathspecs"] if arguments[0] == "ls-files" else []),
            "-C",
            str(repository),
            *arguments,
        ],
        capture_output=True,
        check=False,
    )
    if result.returncode not in {0, 1}:
        raise BundleError("git-error", result.stderr.decode(errors="replace").strip())
    return result


def roots_for(repository, roots):
    result = sorted({contained(repository, Path(root)) for root in roots})
    if not result:
        raise BundleError("unsupported", "The approved searched roots are required")
    for root in result:
        with directory(repository, root, allow_missing=True):
            pass
    return result


def bundle_members(generation):
    if generation == 3:
        return ("procedure.yaml", "group.yaml", "binding.json")
    return ("procedure.yaml", "binding.json")


def verified_bundle(repository, path, *, generation=3):
    binding_bytes = read_regular(repository, path / "binding.json")
    try:
        binding = parse_definition(binding_bytes)
    except DefinitionError as exc:
        code = (
            "unsupported"
            if exc.code in {"unsupported-schema", "unsupported-compatibility"}
            else "corrupt"
        )
        raise BundleError(code, str(exc)) from exc
    expected = (
        {BINDING_V3}
        if generation == 3
        else {
            "aquarium.procedure-binding/v1",
            "aquarium.procedure-binding/v2",
        }
    )
    if binding["schema"] not in expected:
        raise BundleError("unsupported", "Retained definition is not a binding")
    if binding_bytes != canonical_json(binding) or path.name != definition_id(binding):
        raise BundleError(
            "corrupt", "Retained binding canonical bytes or bundle ID differ"
        )
    source = read_regular(repository, path / "procedure.yaml")
    extra = {}
    if generation == 3:
        group_source = read_regular(repository, path / "group.yaml")
        for part, raw, schema in (
            ("base", source, BASE_V3),
            ("group", group_source, GROUP_V1),
        ):
            key = binding[part]
            try:
                document = native_document(raw, schema)
            except DefinitionError as exc:
                raise BundleError("corrupt", f"Invalid retained {part}") from exc
            if sha256(raw) != key["source_sha256"] or (
                document.get("id"),
                document.get("version"),
            ) != (key["id"], key["version"]):
                raise BundleError("corrupt", f"Retained {part} differs from binding")
        extra = {
            "group_source": group_source,
            "base_key": member_key(binding["base"]),
            "group_key": member_key(binding["group"]),
        }
    elif sha256(source) != binding["procedure"]["source_sha256"]:
        raise BundleError("corrupt", "Retained source bytes differ from the binding")
    return {
        **extra,
        "path": str(path),
        "binding": binding,
        "bundle_id": path.name,
        "source": source,
    }


def local_status(repository, path, *, generation=3):
    paths = [
        str((path / name).relative_to(repository))
        for name in bundle_members(generation)
    ]
    if git(repository, "ls-files", "-z", "--", *paths).stdout:
        raise BundleError(
            "tracked-conflict", "Selected retained definitions are tracked"
        )
    for relative in paths:
        if git(repository, "check-ignore", "-q", "--", "./" + relative).returncode:
            raise BundleError(
                "ignore-conflict", "Selected retained definitions are not ignored"
            )


def _key_hints(repository, path, native_identity, generation):
    if generation == 3:
        try:
            value = json.loads(read_regular(repository, path / "binding.json"))
            key = (member_key(value["base"]), member_key(value["group"]))
            if all(isinstance(field, str) for member in key for field in member):
                return {key}
        except (BundleError, ValueError, KeyError, TypeError):
            pass
        return set()
    keys = set()
    try:
        value = json.loads(read_regular(repository, path / "binding.json"))
        procedure = value.get("procedure") if isinstance(value, dict) else None
        if isinstance(procedure, dict):
            key = tuple(procedure.get(field) for field in ("id", "version", "digest"))
            if all(isinstance(part, str) for part in key):
                keys.add(key)
    except (BundleError, ValueError):
        pass
    if native_identity is not None:
        try:
            read_regular(repository, path / "procedure.yaml")
            key = tuple(native_identity(path / "procedure.yaml"))
            if len(key) == 3 and all(isinstance(part, str) for part in key):
                keys.add(key)
        except (BundleError, ValueError):
            pass
    return keys


def resolve_bundle(
    repository,
    roots,
    key,
    *,
    native_identity=None,
    bootstrap=None,
    bundle_id=None,
    generation=3,
    workspace_kind="git_worktree",
):
    """Resolve valid adopted content; unrelated invalid entries remain diagnostics."""
    if workspace_kind not in WORKSPACE_KINDS:
        raise BundleError("invalid-input", "Unsupported workspace kind")
    if workspace_kind == "directory":
        repository = validate_directory_workspace_path(repository)
        with directory(repository, repository) as root_fd:
            _check_private_directory_mode(os.fstat(root_fd).st_mode, repository)
    else:
        repository = Path(repository).resolve()
    roots = roots_for(repository, roots)
    key = tuple(tuple(member) for member in key) if generation == 3 else tuple(key)
    binding_key = pair_key if generation == 3 else native_key
    matches, failures, diagnostics = [], [], []
    for root in roots:
        local = root / ".local"
        with directory(repository, local, allow_missing=True) as descriptor:
            if descriptor is None:
                continue
            names = sorted(os.listdir(descriptor))
        for name in names:
            if not re.fullmatch(r"[0-9a-f]{64}", name):
                continue
            path = local / name
            try:
                bundle = verified_bundle(repository, path, generation=generation)
                current_key = binding_key(bundle["binding"])
                if generation == 3 and current_key != key:
                    if name == bundle_id:
                        raise BundleError("corrupt", "Selected bundle key differs")
                    continue
                if native_identity is None:
                    if current_key == key:
                        failures.append(
                            {
                                "path": str(path),
                                "code": "not-established",
                                "key_established": True,
                            }
                        )
                    continue
                members = [path / file for file in bundle_members(generation)[:-1]]
                if tuple(native_identity(*members)) != current_key:
                    raise BundleError(
                        "corrupt",
                        "Retained binding tuple differs from native source identity",
                    )
                if current_key == key:
                    if workspace_kind == "directory":
                        check_directory_bundle_permissions(
                            repository, path, generation=generation
                        )
                    else:
                        local_status(repository, path, generation=generation)
                    matches.append(bundle)
            except BundleError as exc:
                hints = _key_hints(repository, path, native_identity, generation)
                selected = key in hints or name == bundle_id
                diagnostic = {
                    "path": str(path),
                    "code": "corrupt"
                    if selected and exc.code == "missing"
                    else exc.code,
                    "key_established": bool(hints) or name == bundle_id,
                }
                diagnostics.append(diagnostic)
                if selected:
                    failures.append(diagnostic)
    if failures:
        return {
            "status": failures[0]["code"],
            "diagnostics": diagnostics,
            "aliases": [],
        }
    if not matches:
        return {"status": "missing", "diagnostics": diagnostics, "aliases": []}
    if len({bundle["bundle_id"] for bundle in matches}) != 1:
        return {
            "status": "ambiguous",
            "diagnostics": diagnostics,
            "aliases": [b["path"] for b in matches],
        }
    bundle = matches[0]
    aliases = [match["path"] for match in matches]
    selected_damage = [
        entry
        for entry in diagnostics
        if Path(entry["path"]).name == bundle["bundle_id"]
    ]
    if selected_damage:
        for entry in selected_damage:
            entry["key_established"] = True
            if entry["code"] == "missing":
                entry["code"] = "corrupt"
        return {
            "status": selected_damage[0]["code"],
            "diagnostics": diagnostics,
            "aliases": aliases,
        }
    if bootstrap is not None:
        selected = contained(repository, Path(bootstrap))
        if selected.name == "binding.json":
            selected = selected.parent
        try:
            crosscheck = verified_bundle(repository, selected, generation=generation)
        except BundleError as exc:
            return {"status": exc.code, "diagnostics": diagnostics, "aliases": aliases}
        if (
            crosscheck["bundle_id"] != bundle["bundle_id"]
            or str(selected) not in aliases
        ):
            return {
                "status": "ambiguous",
                "diagnostics": diagnostics,
                "aliases": aliases,
            }
    return {
        "status": "resolved",
        **bundle,
        "aliases": aliases,
        "diagnostics": diagnostics,
    }


@contextlib.contextmanager
def publication_lock(repository, *, workspace_kind="git_worktree", lock_timeout=5.0):
    """Serialize publication across all roots in the physical workspace."""
    if workspace_kind not in WORKSPACE_KINDS:
        raise BundleError("invalid-input", "Unsupported workspace kind")
    if workspace_kind == "directory":
        if (
            not isinstance(lock_timeout, (int, float))
            or isinstance(lock_timeout, bool)
            or lock_timeout < 0
        ):
            raise BundleError("invalid-input", "Invalid publication lock timeout")
        worktree = validate_directory_workspace_path(repository)
        descriptor = os.open(
            worktree, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        )
        try:
            locked = os.fstat(descriptor)
            _check_private_directory_mode(locked.st_mode, worktree)

            def verify_directory():
                try:
                    current = worktree.stat(follow_symlinks=False)
                except OSError as exc:
                    raise BundleError(
                        "unsafe", "Directory workspace changed during publication"
                    ) from exc
                if not os.path.samestat(locked, current):
                    raise BundleError(
                        "unsafe", "Directory workspace changed during publication"
                    )
                _check_private_directory_mode(current.st_mode, worktree)
                validate_directory_workspace_path(worktree)

            deadline = time.monotonic() + float(lock_timeout)
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as exc:
                    if exc.errno not in {errno.EAGAIN, errno.EWOULDBLOCK}:
                        raise BundleError(
                            "unsafe", "Cannot acquire directory workspace lock"
                        ) from exc
                    if time.monotonic() >= deadline:
                        raise BundleError(
                            "workspace-busy",
                            "Another Aquarium writer holds the directory workspace publication lock",
                        ) from exc
                    time.sleep(min(0.02, max(0.0, deadline - time.monotonic())))
            verify_directory()
            yield verify_directory
            verify_directory()
        finally:
            os.close(descriptor)
        return

    repository = Path(repository).resolve(strict=True)
    result = git(repository, "rev-parse", "--show-toplevel")
    if result.returncode:
        raise BundleError("git-error", "Cannot locate worktree publication lock")
    worktree = Path(os.fsdecode(result.stdout).removesuffix("\n"))
    if not worktree.is_absolute():
        raise BundleError("unsafe", "Publication needs an absolute Git worktree root")
    worktree = worktree.resolve(strict=True)
    if not repository.is_relative_to(worktree):
        raise BundleError("unsafe", "Publication is outside the Git worktree root")

    descriptor = os.open(
        worktree, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    )
    try:
        locked = os.fstat(descriptor)

        def verify_worktree():
            try:
                current = worktree.stat(follow_symlinks=False)
            except OSError as exc:
                raise BundleError(
                    "unsafe", "Worktree changed during publication"
                ) from exc
            if not os.path.samestat(locked, current):
                raise BundleError("unsafe", "Worktree changed during publication")

        fcntl.flock(descriptor, fcntl.LOCK_EX)
        verify_worktree()
        yield verify_worktree
        verify_worktree()
    finally:
        os.close(descriptor)


def _ignored_local(
    repository,
    root,
    bundle_id,
    local_name=".local",
    *,
    generation=3,
    workspace_kind="git_worktree",
):
    if workspace_kind not in WORKSPACE_KINDS:
        raise BundleError("invalid-input", "Unsupported workspace kind")
    local = root / local_name
    if workspace_kind == "directory":
        with directory(repository, local, create=True, dir_mode=0o700) as descriptor:
            _check_private_directory_mode(os.fstat(descriptor).st_mode, local)
        return local
    relative = str(local.relative_to(repository))
    target = local / bundle_id
    paths = [
        str((target / name).relative_to(repository))
        for name in bundle_members(generation)
    ]
    if git(repository, "ls-files", "-z", "--", *paths).stdout:
        raise BundleError(
            "tracked-conflict", "Selected retention target contains tracked definitions"
        )
    with directory(repository, local, create=True) as descriptor:
        if any(
            git(repository, "check-ignore", "-q", "--", "./" + path).returncode
            for path in paths
        ):
            if git(repository, "ls-files", "-z", "--", relative + "/.gitignore").stdout:
                raise BundleError(
                    "ignore-conflict",
                    "Tracked ignore policy needs its own authorized update",
                )
            try:
                ignore = os.open(
                    ".gitignore",
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600,
                    dir_fd=descriptor,
                )
            except FileExistsError as exc:
                raise BundleError(
                    "ignore-conflict",
                    "Existing ignore policy does not cover retained bundles",
                ) from exc
            with os.fdopen(ignore, "wb") as stream:
                stream.write(b"*\n")
                stream.flush()
                os.fsync(stream.fileno())
        local_status(repository, target, generation=generation)
    return local


def _rename_exclusive(descriptor, source, destination):
    library = ctypes.CDLL(None, use_errno=True)
    name, flag = ("renameatx_np", 4) if sys.platform == "darwin" else ("renameat2", 1)
    function = getattr(library, name, None)
    if function is None:
        raise BundleError(
            "unsupported", "Atomic non-replacing directory publication is unavailable"
        )
    function.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    ]
    function.restype = ctypes.c_int
    if function(
        descriptor, os.fsencode(source), descriptor, os.fsencode(destination), flag
    ):
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number))


def publish_bundle(
    repository,
    roots,
    write_root,
    source,
    binding,
    *,
    qualify,
    native_identity=None,
    generation=3,
    group_source=None,
    workspace_kind="git_worktree",
):
    """Publish only an exact qualified candidate, atomically and without replacement."""
    if type(generation) is not int or generation != 3:
        raise BundleError("unsupported", "Publication requires Aquarium generation 3")
    if workspace_kind not in WORKSPACE_KINDS:
        raise BundleError("invalid-input", "Unsupported workspace kind")
    if not callable(native_identity):
        raise BundleError(
            "not-established", "Publication needs native identity verification"
        )
    if workspace_kind == "directory":
        repository = validate_directory_workspace_path(repository)
        with directory(repository, repository) as root_fd:
            _check_private_directory_mode(os.fstat(root_fd).st_mode, repository)
    else:
        repository = Path(repository).resolve()
    roots = roots_for(repository, roots)
    write_root = contained(repository, Path(write_root))
    if write_root not in roots:
        raise BundleError(
            "unsupported", "Write root is outside the approved searched roots"
        )
    key = pair_key(binding)
    if (
        group_source is None
        or sha256(source) != binding["base"]["source_sha256"]
        or sha256(group_source) != binding["group"]["source_sha256"]
    ):
        raise BundleError("corrupt", "Candidate pair bytes differ from binding")
    names = bundle_members(generation)
    bundle_id = definition_id(binding)

    def check(raw, actual_binding, group):
        qualify(raw, actual_binding, group_source=group)

    check(source, binding, group_source)
    preflight = resolve_bundle(
        repository,
        roots,
        key,
        native_identity=native_identity,
        bundle_id=bundle_id,
        generation=generation,
        workspace_kind=workspace_kind,
    )
    if preflight["status"] not in {"resolved", "missing"}:
        raise BundleError(
            preflight["status"],
            "Existing exact-key content requires recovery",
            preflight,
        )
    with publication_lock(repository, workspace_kind=workspace_kind) as verify_worktree:
        resolved = resolve_bundle(
            repository,
            roots,
            key,
            native_identity=native_identity,
            bundle_id=bundle_id,
            generation=generation,
            workspace_kind=workspace_kind,
        )
        if resolved["status"] == "resolved":
            check(resolved["source"], resolved["binding"], resolved.get("group_source"))
            original = json.loads(canonical_json(resolved["binding"]))
            candidate = json.loads(canonical_json(binding))
            for part in ("base", "group") if generation == 3 else ("procedure",):
                original[part].pop("source_sha256")
                candidate[part].pop("source_sha256")
            if original != candidate:
                raise BundleError(
                    "ambiguous", "A changed mapping requires a distinct native revision"
                )
            return resolved
        if resolved["status"] != "missing":
            raise BundleError(
                resolved["status"], "Existing exact-key content requires recovery"
            )
        verify_worktree()
        local = _ignored_local(
            repository,
            write_root,
            bundle_id,
            generation=generation,
            workspace_kind=workspace_kind,
        )
        with directory(repository, local) as descriptor:
            if workspace_kind == "directory":
                _check_private_directory_mode(os.fstat(descriptor).st_mode, local)

            def verify_retention_parent():
                with directory(repository, local) as current:
                    if not os.path.samestat(os.fstat(current), os.fstat(descriptor)):
                        raise BundleError(
                            "unsafe", "Retention directory changed during publication"
                        )

            try:
                existing = os.stat(bundle_id, dir_fd=descriptor, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise BundleError(
                    "unsafe" if stat.S_ISLNK(existing.st_mode) else "corrupt",
                    "Candidate bundle path already exists and needs recovery",
                )
            owned_name = ".prepare-" + uuid.uuid4().hex
            os.mkdir(
                owned_name,
                0o700 if workspace_kind == "directory" else 0o777,
                dir_fd=descriptor,
            )
            stage = os.open(
                owned_name,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                dir_fd=descriptor,
            )
            published = False

            def owns_stage_name():
                try:
                    current = os.stat(
                        owned_name, dir_fd=descriptor, follow_symlinks=False
                    )
                except FileNotFoundError:
                    return False
                return os.path.samestat(current, os.fstat(stage))

            try:
                members = [source, group_source] if generation == 3 else [source]
                contents = dict(zip(names, [*members, canonical_json(binding)]))
                for name, content in contents.items():
                    output = os.open(
                        name,
                        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                        0o600,
                        dir_fd=stage,
                    )
                    with os.fdopen(output, "wb") as stream:
                        stream.write(content)
                        stream.flush()
                        os.fsync(stream.fileno())
                os.fsync(stage)
                verify_retention_parent()
                check(source, binding, group_source)
                staged_paths = [local / owned_name / name for name in names[:-1]]
                if tuple(native_identity(*staged_paths)) != key:
                    raise BundleError(
                        "corrupt", "Staged native tuple differs from the binding"
                    )
                verify_worktree()
                verify_retention_parent()
                if generation == 3:
                    for name, raw in contents.items():
                        if read_member(stage, name, local / owned_name / name) != raw:
                            raise BundleError(
                                "source-drift",
                                "Staged pair bytes changed before publication",
                            )
                    if not owns_stage_name():
                        raise BundleError(
                            "unsafe", "Staging directory changed before publication"
                        )
                try:
                    _rename_exclusive(descriptor, owned_name, bundle_id)
                except FileExistsError as exc:
                    raise BundleError(
                        "publication-conflict", "A competing target was preserved"
                    ) from exc
                published = True
                os.fsync(descriptor)
            finally:
                if not published and owns_stage_name():
                    for name in names:
                        with contextlib.suppress(FileNotFoundError):
                            os.unlink(name, dir_fd=stage)
                    with contextlib.suppress(OSError):
                        os.rmdir(owned_name, dir_fd=descriptor)
                os.close(stage)
        result = resolve_bundle(
            repository,
            roots,
            key,
            native_identity=native_identity,
            generation=generation,
            workspace_kind=workspace_kind,
        )
        if result["status"] != "resolved":
            raise BundleError(
                result["status"], "Published bundle could not be verified"
            )
        return result


def _verify_physical_contained_path(repo_path, raw_path):
    """Verify an evidence path stays physically inside repo_path without symlink escape."""
    raw = Path(raw_path)
    if ".." in raw.parts:
        raise BundleError(
            "unsafe", f"Evidence path cannot contain parent traversal: {raw_path}"
        )
    real_repo = Path(os.path.realpath(repo_path))
    lexical = contained(real_repo, raw)
    relative = lexical.relative_to(real_repo)
    if ".aquarium" in relative.parts:
        raise BundleError(
            "unsafe", "Project repository evidence cannot reference .aquarium"
        )
    current = real_repo
    for part in relative.parts:
        current = current / part
        try:
            st = os.lstat(current)
        except FileNotFoundError:
            break
        except OSError as exc:
            raise BundleError(
                "unsafe", f"Cannot inspect evidence path component: {raw_path}"
            ) from exc
        if stat.S_ISLNK(st.st_mode):
            raise BundleError(
                "unsafe", f"Evidence path traverses a symlink: {raw_path}"
            )
    real_target = Path(os.path.realpath(lexical))
    try:
        real_relative = real_target.relative_to(real_repo)
    except ValueError as exc:
        raise BundleError(
            "unsafe", f"Evidence path escapes repository via symlink: {raw_path}"
        ) from exc
    if ".aquarium" in real_relative.parts:
        raise BundleError(
            "unsafe", "Project repository evidence cannot reference .aquarium"
        )
    return real_relative.as_posix()


def normalize_repository_provenance(entries, *, dirws_workspace=None):
    """Validate and key per-repository commit and evidence provenance without mixing repos."""
    if not isinstance(entries, (list, tuple)) or not entries:
        raise BundleError(
            "invalid-input",
            "Multi-repository provenance requires at least one repository entry",
        )
    dirws_root = (
        validate_directory_workspace_path(dirws_workspace)
        if dirws_workspace is not None
        else None
    )
    allowed_fields = {"repository", "head_sha", "epic_id", "evidence", "commits"}
    required_fields = {"repository", "head_sha", "epic_id", "evidence"}
    repositories = {}
    repo_paths = []
    for entry in entries:
        if (
            not isinstance(entry, dict)
            or not required_fields <= set(entry) <= allowed_fields
        ):
            raise BundleError("invalid-input", "Malformed repository provenance entry")
        raw_repo = entry["repository"]
        if (
            not isinstance(raw_repo, str)
            or not raw_repo.strip()
            or "\x00" in raw_repo
            or "\n" in raw_repo
            or "\r" in raw_repo
        ):
            raise BundleError("unsafe", "Repository provenance path is invalid")
        candidate_repo = Path(raw_repo).expanduser()
        if not candidate_repo.is_absolute():
            raise BundleError("unsafe", "Repository provenance path must be absolute")
        if candidate_repo.is_symlink():
            raise BundleError(
                "unsafe", "Repository provenance path cannot be a symlink leaf"
            )
        repo_path = Path(os.path.realpath(candidate_repo))
        if repo_path == repo_path.parent or ".aquarium" in repo_path.parts:
            raise BundleError(
                "unsafe", "Repository provenance path violates repository boundaries"
            )
        if dirws_root is not None and (
            repo_path == dirws_root
            or dirws_root.is_relative_to(repo_path)
            or repo_path.is_relative_to(dirws_root)
        ):
            raise BundleError(
                "unsafe",
                "DIRWS workspace cannot overlap a participating Git repository",
            )
        repo_key = str(repo_path)
        if repo_key in repositories:
            raise BundleError(
                "ambiguous", f"Duplicate repository provenance entry: {repo_key}"
            )
        for existing_repo in repo_paths:
            if repo_path.is_relative_to(existing_repo) or existing_repo.is_relative_to(
                repo_path
            ):
                raise BundleError(
                    "unsafe",
                    "Participating Git repositories cannot overlap or nest",
                )
        repo_paths.append(repo_path)
        head_sha = entry["head_sha"]
        epic_id = entry["epic_id"]
        if (
            not isinstance(head_sha, str)
            or not _COMMIT_SHA_RE.fullmatch(head_sha)
            or not isinstance(epic_id, str)
            or not _EPIC_ID_RE.fullmatch(epic_id)
        ):
            raise BundleError(
                "invalid-input",
                "Repository provenance requires valid head_sha and epic_id",
            )
        raw_commits = entry.get("commits", [head_sha])
        if (
            not isinstance(raw_commits, list)
            or not raw_commits
            or any(
                not isinstance(commit, str) or not _COMMIT_SHA_RE.fullmatch(commit)
                for commit in raw_commits
            )
            or len(set(raw_commits)) != len(raw_commits)
            or head_sha not in raw_commits
        ):
            raise BundleError(
                "invalid-input",
                "Repository provenance commits must be unique SHAs including head_sha",
            )
        raw_evidence = entry["evidence"]
        if not isinstance(raw_evidence, list):
            raise BundleError(
                "invalid-input", "Repository provenance evidence must be a list"
            )
        normalized_evidence = []
        for item in raw_evidence:
            if not isinstance(item, dict):
                raise BundleError(
                    "invalid-input", "Repository evidence entry must be an object"
                )
            item_copy = dict(item)
            if "repository" in item_copy:
                item_repo = item_copy["repository"]
                if (
                    not isinstance(item_repo, str)
                    or not item_repo.strip()
                    or "\x00" in item_repo
                ):
                    raise BundleError(
                        "unsafe", "Evidence entry references an invalid repository"
                    )
                item_repo_path = Path(item_repo).expanduser()
                if (
                    item_repo_path.is_symlink()
                    or Path(os.path.realpath(item_repo_path)) != repo_path
                ):
                    raise BundleError(
                        "unsafe",
                        "Evidence entry references a different repository",
                    )
                item_copy["repository"] = repo_key
            if "path" in item_copy:
                raw_ev_path = item_copy["path"]
                if (
                    not isinstance(raw_ev_path, str)
                    or not raw_ev_path.strip()
                    or "\x00" in raw_ev_path
                    or "\n" in raw_ev_path
                    or "\r" in raw_ev_path
                ):
                    raise BundleError("unsafe", "Evidence path is invalid")
                item_copy["path"] = _verify_physical_contained_path(
                    repo_path, raw_ev_path
                )
            if "sha256" in item_copy:
                digest = item_copy["sha256"]
                if not isinstance(digest, str) or not _SHA256_DIGEST_RE.fullmatch(
                    digest
                ):
                    raise BundleError("invalid-input", "Invalid evidence sha256 digest")
            normalized_evidence.append(item_copy)
        repositories[repo_key] = {
            "repository": repo_key,
            "head_sha": head_sha,
            "epic_id": epic_id,
            "commits": list(raw_commits),
            "evidence": normalized_evidence,
        }
    return {
        "schema": MULTI_REPO_PROVENANCE_SCHEMA,
        "repositories": dict(sorted(repositories.items())),
    }
