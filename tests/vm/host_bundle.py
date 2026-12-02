#!/usr/bin/env python3
"""Seal the Aquarium VM host bundle and build its Haepari job specs.

The candidate plugin artifact always comes from a clean committed checkout,
never from the dirty working tree. The TASK-088 harness rides along as a
labelled development snapshot whose tree digest is recorded with every suite.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

REPOSITORY = Path(__file__).resolve().parents[2]
PROFILES_ROOT = REPOSITORY / "tests/vm/profiles"
STABLE_PROFILE_NAME = (
    "proposed-stable-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0-podway-0.2.14.json"
)
PODWAY_RELEASE_VERSION = "v0.2.19"
PODWAY_PREVIOUS_RELEASE_VERSION = "v0.2.17"
PODWAY_RELEASE_COMMIT = "669c6f86866df4141af54970b24a59c0f1ea3f55"
PODWAY_PREVIOUS_RELEASE_COMMIT = "31cbd110573271ea3376cb07eb961f3dc257a05d"
PODWAY_RELEASE_MANIFEST = (
    "sha256:5adf1b330eadafaf6f5e72f3741d0289c76a6d1753fb39a88ee0fd3ccae0c5ea"
)
PODWAY_PREVIOUS_RELEASE_MANIFEST = (
    "sha256:f5e56e344a79022766fb69af7991c60d57e7793495b2599c1c3d3ef296309100"
)
PODWAY_SKILLS = ("use-podway", "create-podway-procedure")
PODWAY_RELEASE_FILES = {
    "archive.tar.gz": "c1350e0aefff99c3e33dfb3a06d88883db99a96ddcd9a3e766f32ff93712c81d",
    "archive.tar.gz.sha256": "a0c3c6ddd58ad8ceb9e7d582d3b71c74cb1e257e28c9da5402b30334436fb6f4",
    "bin/podway": "f28ab86d469643797c95f66a8f0148884435374237b6f89409f0b9f682f98615",
    "provenance.json": "1f652c18ab0d5d60f080f5b896e0df1e1f2f804312f1a1ca327a25b93b999a36",
    "skills/use-podway/SKILL.md": "a285a12d4ad5e854d1510ec434c2d029a06d7ad719d4ed7e6ffeea9996a5915c",
    "skills/use-podway/references/delegation.md": "4a306bdcc0c5639ed604d9d894281cf7552112f11f6355e5c713d65ad8e3870d",
    "skills/use-podway/references/goal.md": "fc8bcad7a5dee087ce886168df6f1efbb74391651058147a0631898b6c94ad9d",
    "skills/use-podway/references/lifecycle.md": "b80f8614bfc3349494cc965e53cf4de2c78b05f986e62d710e9081f06349a980",
    "skills/use-podway/references/recovery.md": "fa7e3c83683c8a4596ecc00cd739e76e527e0546a54562f050f00c5ca6be0997",
    "skills/create-podway-procedure/SKILL.md": "c659abab74849b8fec4947de20b4c089432ed3ac69f6712bf61c42ea2941e6f4",
    "skills/create-podway-procedure/agents/openai.yaml": "7d7bd2181f662e5911b3f55af74dd31c039a8a0b1b0fa0569ad6e92bafb96167",
    "skills/create-podway-procedure/references/authoring.md": "4226db83b75a652e9029e30dd627f25f717d38649e7e3298d3d294d4ea901deb",
    "skills/create-podway-procedure/references/capabilities.md": "3fd3d4c8803c0f80e64664c971e1e97ed3b01fb7e390ffa59db9235f051fa605",
    "skills/create-podway-procedure/references/delegation.md": "db3c25d4f57927fff4a8990214f0c1bf42ecb88e3589a26dbc8f9c0c599391cb",
    "skills/create-podway-procedure/references/distribution.md": "7391323f895447ddab1178f3391b5271e8fdccf2c95c887edc062b2babd37d18",
}
# Both complete v0.2.19 skill trees are 100644 in the release tag.
PODWAY_RELEASE_SKILL_MODES = {
    name: 0o644 for name in PODWAY_RELEASE_FILES if name.startswith("skills/")
}
PODWAY_PREVIOUS_RELEASE_FILES = {
    "archive.tar.gz": "4ca62ec943aa21e59c3173201c1f2e80cf274bb459dbb2ff3af0f01e34926546",
    "archive.tar.gz.sha256": "ee9dd6295032d0e9d9ad67a11b532a0a62ad2c56a34a213434d78fd01c7f8cd0",
    "bin/podway": "c9923c6c1fee8c31e595c8163863051ebc5d62ae651c3a947b8662cd3aa927a7",
    "provenance.json": "703d6baf3957d95634f6d0680d95293ae8e2ef9471b37970b6ebc3c021c6b975",
    "skills/use-podway/SKILL.md": "6949e7513cc699ef2bd445cbaf834b726ea7e25ed39141813c547b7b1f650871",
    "skills/use-podway/references/delegation.md": "1ccc52365a6f83091a42e38fab6bb4398a78e881df1254401b20522cd2401272",
    "skills/use-podway/references/goal.md": "dbd4f7a5188d507526bf9da216839eb22b3114a8f4d32f17edfef70027ff8846",
    "skills/use-podway/references/lifecycle.md": "b5460fd4eb5f101cc3f63412dc2e1d52be33902f835baa1df029412e0e81d83b",
    "skills/use-podway/references/recovery.md": "1153c6b60ddb1831b7a726ea0f1f63ca3e29962514183e0e85d3a4fe7262b83a",
}
# Every use-podway member in the v0.2.17 tag is a regular 100644 file.
PODWAY_PREVIOUS_RELEASE_SKILL_MODES = {
    name: 0o644 for name in PODWAY_PREVIOUS_RELEASE_FILES if name.startswith("skills/")
}
HARNESS_ROOT = REPOSITORY / "tests/vm/recipes"
SUITES_PATH = REPOSITORY / "tests/vm/host_suites.json"
INPUTS_SCHEMA = "aquarium.vm-host-inputs/v1"
SUITES_SCHEMA = "aquarium.vm-host-suites/v1"
GUEST_CONTEXT_SCHEMA = "aquarium.vm-guest-context/v1"
JOB_SCHEMA = "haepari.job/v2"
TRACKED_ROOTS = (".agents/plugins/marketplace.json", "plugins/aquarium")
TREE_ALGORITHM = "haepari-tree-sha256/v1"
SPEC_SCHEMA_KEYS = frozenset(
    {
        "schema",
        "execution_mode",
        "resource_id",
        "mode",
        "suite",
        "input",
        "environment",
        "workload",
        "setup",
        "manual",
        "deadlines",
        "effects",
        "provenance",
    }
)
DEADLINE_KEYS = {
    "queue_seconds",
    "prepare_seconds",
    "run_seconds",
    "manual_seconds",
    "collect_seconds",
    "cleanup_seconds",
}
GUEST_CONTEXT_REQUIRED = (
    "expected_guest_uuid",
    "guest_home",
    "guest_path",
    "guest_python",
    "guest_codex",
    "guest_podway",
    "guest_marketplace_name",
)
CONTEXT_TOKENS = frozenset(GUEST_CONTEXT_REQUIRED) | {"driver_python"}
UUID_RE = re.compile(
    r"^[0-9A-Za-z]{8}-[0-9A-Za-z]{4}-[0-9A-Za-z]{4}-[0-9A-Za-z]{4}-[0-9A-Za-z]{12}$"
)
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
LOCK_PIN_RE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*=="
    r"[A-Za-z0-9.!+_-]+(?: --hash=sha256:[0-9a-f]{64})+$"
)


class BundleError(RuntimeError):
    pass


def _git(repository: Path, *arguments: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise BundleError(
            f"git {' '.join(arguments)} failed: {result.stderr.strip()[:400]}"
        )
    return result.stdout


def _copy_tree(source: Path, target: Path, refuse_links: bool = True) -> list[str]:
    copied: list[str] = []
    for path in sorted(source.rglob("*")):
        if "__pycache__" in path.relative_to(source).parts:
            continue
        if refuse_links and path.is_symlink():
            raise BundleError(f"symlink in sealed input source: {path}")
        relative = path.relative_to(source).as_posix()
        if path.is_dir():
            continue
        if not path.is_file():
            raise BundleError(f"nonregular sealed input: {path}")
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        mode = stat.S_IMODE(path.stat().st_mode)
        destination.chmod(0o755 if mode & 0o111 else 0o644)
        copied.append(relative)
    return copied


def _copy_git_visible(repository: Path, source: Path, target: Path) -> list[str]:
    """Seal exactly the git-visible files under the harness root.

    The listing is `git ls-files --cached --others --exclude-standard`, so
    tracked files and untracked-but-not-ignored candidate files are sealed
    while ignored local state (`__pycache__/`, `.omc/`, ...) never is. A
    listed path missing on disk — an unstaged deletion — is refused
    explicitly, never silently skipped. Every listed path is walked
    component by component with os.lstat: each ancestor must be a real
    directory, the leaf a regular file, any symlink at any level is
    refused, and the resolved leaf must stay inside the source root."""
    try:
        relative_root = source.resolve().relative_to(repository.resolve())
    except ValueError as error:
        raise BundleError(
            f"sealed input source is outside the repository: {source}"
        ) from error
    listing = _git(
        repository,
        "ls-files",
        "-z",
        "--cached",
        "--others",
        "--exclude-standard",
        "--",
        relative_root.as_posix(),
    )
    copied: list[str] = []
    for entry in listing.split("\0"):
        if not entry:
            continue
        try:
            relative = Path(entry).relative_to(relative_root).as_posix()
        except ValueError as error:
            raise BundleError(
                f"listed sealed input outside the root: {entry}"
            ) from error
        path = source / relative
        parts = Path(relative).parts
        current = source
        for part in parts[:-1]:
            current = current / part
            try:
                info = os.lstat(current)
            except OSError as error:
                raise BundleError(
                    f"listed sealed input is missing on disk: {path}"
                ) from error
            if stat.S_ISLNK(info.st_mode):
                raise BundleError(f"symlink in sealed input source: {path}")
            if not stat.S_ISDIR(info.st_mode):
                raise BundleError(f"nonregular sealed input: {path}")
        try:
            info = os.lstat(current / parts[-1])
        except OSError as error:
            raise BundleError(
                f"listed sealed input is missing on disk: {path}"
            ) from error
        if stat.S_ISLNK(info.st_mode):
            raise BundleError(f"symlink in sealed input source: {path}")
        if not stat.S_ISREG(info.st_mode):
            raise BundleError(f"nonregular sealed input: {path}")
        if not (current / parts[-1]).resolve().is_relative_to(source.resolve()):
            raise BundleError(f"sealed input escapes the source root: {path}")
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        mode = stat.S_IMODE(path.stat().st_mode)
        destination.chmod(0o755 if mode & 0o111 else 0o644)
        copied.append(relative)
    if not copied:
        raise BundleError(f"no git-visible sealed inputs under {relative_root}")
    return copied


def _load_recipe_module(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(
        f"aquarium_vm_{name}", REPOSITORY / "tests/vm/recipes" / f"{name}.py"
    )
    if spec is None or spec.loader is None:
        raise BundleError("the shared recipe module is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _load_profile_validator() -> Any:
    """The single implementation of `aquarium-skill-tree-sha256/v1`."""
    spec = importlib.util.spec_from_file_location(
        "aquarium_vm_profile_validator_bundle",
        REPOSITORY / "tests/vm/profiles/validate_profiles.py",
    )
    if spec is None or spec.loader is None:
        raise BundleError("the profile validator is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_TREE_DIGEST = _load_recipe_module("tree_digest")
TreeDigestError = _TREE_DIGEST.TreeDigestError
MULGAE = _load_recipe_module("mulgae_payload")
HERDR_RUNTIMES = _load_recipe_module("herdr_runtimes")
tree_sha256 = _TREE_DIGEST.tree_sha256
_PROFILE_VALIDATOR = _load_profile_validator()
skill_tree_digest_from_directory = _PROFILE_VALIDATOR.tree_digest_from_directory


def load_guest_context(path: Path) -> dict[str, str]:
    try:
        context = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BundleError(f"guest context is unreadable: {error}") from error
    if not isinstance(context, dict) or context.get("schema") != GUEST_CONTEXT_SCHEMA:
        raise BundleError(f"guest context schema must be {GUEST_CONTEXT_SCHEMA}")
    for field in GUEST_CONTEXT_REQUIRED:
        value = context.get(field)
        if not isinstance(value, str) or not value:
            raise BundleError(f"guest context field {field} is required")
    if not UUID_RE.fullmatch(context["expected_guest_uuid"]):
        raise BundleError("guest context expected_guest_uuid must be a UUID")
    for field in ("guest_home", "guest_python", "guest_codex", "guest_podway"):
        if not context[field].startswith("/"):
            raise BundleError(f"guest context {field} must be absolute")
    if "driver_python" not in context:
        context["driver_python"] = context["guest_python"]
    elif not context["driver_python"].startswith("/"):
        raise BundleError("guest context driver_python must be absolute")
    return context


def load_suites(path: Path = SUITES_PATH) -> dict[str, Any]:
    try:
        declarations = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BundleError(f"host suite declarations are unreadable: {error}") from error
    if (
        not isinstance(declarations, dict)
        or declarations.get("schema") != SUITES_SCHEMA
    ):
        raise BundleError(f"host suite schema must be {SUITES_SCHEMA}")
    if not isinstance(declarations.get("common_env"), dict):
        raise BundleError("host suite common_env must be an object")
    suites = declarations.get("suites")
    if not isinstance(suites, dict) or not suites:
        raise BundleError("host suites must be a non-empty object")
    return declarations


def validate_suite(name: str, suite: Any, selected_files: set[str]) -> None:
    label = f"suite {name}"
    if not isinstance(suite, dict):
        raise BundleError(f"{label} must be an object")
    allowed = {
        "modes",
        "environment_profile",
        "argv",
        "setup_argv",
        "cwd",
        "required_outputs",
        "manual",
        "effects_mode",
        "authorization_reference",
        "deadlines",
    }
    unknown = sorted(set(suite) - allowed)
    if unknown:
        raise BundleError(f"{label} has unknown keys: {', '.join(unknown)}")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise BundleError(f"{label} name is not a suite identity")
    modes = suite.get("modes")
    if not isinstance(modes, list) or not modes or set(modes) - {"auto", "manual"}:
        raise BundleError(f"{label} modes must be auto/manual entries")
    if suite.get("environment_profile") not in {
        "stable",
        "candidate",
        "podway-candidate",
        "combination-candidate",
        MULGAE.PROFILE,
        "retained",
    }:
        raise BundleError(f"{label} environment_profile must select a declared profile")
    argv = suite.get("argv")
    if (
        not isinstance(argv, list)
        or not argv
        or any(not isinstance(item, str) for item in argv)
    ):
        raise BundleError(f"{label} argv must be a non-empty string list")
    if suite.get("cwd") != "harness":
        raise BundleError(f"{label} cwd must stay inside the sealed harness")
    outputs = suite.get("required_outputs")
    if not isinstance(outputs, list) or not outputs:
        raise BundleError(f"{label} required_outputs must be non-empty")
    for output in outputs:
        if (
            not isinstance(output, str)
            or not output.startswith("results/")
            or output.endswith("/")
            or ".." in output
        ):
            raise BundleError(f"{label} required output is unsafe: {output}")
    if suite.get("effects_mode") not in {"offline", "live"}:
        raise BundleError(f"{label} effects_mode must be offline or live")
    if (
        not isinstance(suite.get("authorization_reference"), str)
        or not suite["authorization_reference"]
    ):
        raise BundleError(f"{label} authorization_reference is required")
    deadlines = suite.get("deadlines")
    if not isinstance(deadlines, dict) or not deadlines:
        raise BundleError(f"{label} deadlines are required")
    manual = "manual" in modes
    for key, value in deadlines.items():
        if key not in DEADLINE_KEYS:
            raise BundleError(f"{label} deadline {key} is unknown")
        pinned_zero = manual and key == "run_seconds" and value == 0
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or (value < 1 and not pinned_zero)
        ):
            raise BundleError(f"{label} deadline {key} must be positive")
    if manual:
        if "manual_seconds" not in deadlines:
            raise BundleError(f"{label} manual deadline is required")
        if deadlines.get("run_seconds", 0) != 0:
            raise BundleError(f"{label} manual Jobs pin run_seconds to zero")
    elif "run_seconds" not in deadlines or "manual_seconds" in deadlines:
        raise BundleError(f"{label} run/manual deadline does not match its mode")
    if manual:
        block = suite.get("manual")
        if not isinstance(block, dict):
            raise BundleError(f"{label} manual block is required")
        document = block.get("scenario_document")
        scenarios = block.get("required_scenarios")
        if not isinstance(document, str) or document not in selected_files:
            raise BundleError(f"{label} scenario document must be a sealed input")
        if (
            not isinstance(scenarios, list)
            or not scenarios
            or any(
                not isinstance(item, str)
                or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", item)
                for item in scenarios
            )
        ):
            raise BundleError(f"{label} required_scenarios must be suite identities")
    else:
        if "manual" in suite:
            raise BundleError(f"{label} manual block belongs to manual mode only")


def resolve_tokens(value: str, context: dict[str, str]) -> str:
    token = re.fullmatch(r"\{([a-z_]+)\}", value)
    if token is None:
        return value
    field = token[1]
    if field not in CONTEXT_TOKENS:
        raise BundleError(f"unknown guest context token: {value}")
    return context[field]


def _materialize_tree_at(
    repository: Path,
    revision: str,
    target: Path,
    roots: tuple[str, ...] = TRACKED_ROOTS,
) -> list[str]:
    listing = _git(repository, "ls-tree", "-r", "-z", revision, "--", *roots)
    written: list[str] = []
    for record in listing.split("\0"):
        if not record:
            continue
        metadata, raw_path = record.split("\t", 1)
        mode, kind, _object = metadata.split(" ", 2)
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise BundleError(f"unsupported Git entry at {revision}: {raw_path}")
        blob = subprocess.run(
            ["git", "-C", str(repository), "show", f"{revision}:{raw_path}"],
            capture_output=True,
            check=False,
        )
        if blob.returncode != 0:
            raise BundleError(f"cannot read {revision}:{raw_path}")
        destination = target / raw_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(blob.stdout)
        destination.chmod(0o755 if mode == "100755" else 0o644)
        written.append(raw_path)
    if not written:
        raise BundleError(
            f"revision {revision} carries no files under {', '.join(roots)}"
        )
    return written


def _load_plugin_manifest():
    path = REPOSITORY / "plugins/aquarium/shared/plugin_manifest.py"
    spec = importlib.util.spec_from_file_location(
        "aquarium_bundle_plugin_manifest", path
    )
    if spec is None or spec.loader is None:
        raise BundleError(f"plugin manifest resolver is unavailable: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_candidate_artifact(
    repository: Path, git_sha: str, scratch: Path, output: Path
) -> dict[str, Any]:
    subprocess.run(
        ["git", "clone", "--no-hardlinks", "--quiet", str(repository), str(scratch)],
        capture_output=True,
        check=True,
    )
    _git(scratch, "checkout", "--quiet", "-B", "main", git_sha)
    status = _git(scratch, "status", "--porcelain=v1")
    if status.strip():
        raise BundleError("scratch clone at the candidate is not clean")
    builder_path = Path(__file__).with_name("candidate_artifact.py")
    spec = importlib.util.spec_from_file_location(
        "aquarium_candidate_artifact", builder_path
    )
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    try:
        manifest = builder.build(scratch.resolve(), git_sha, output.resolve())
    except ValueError as error:
        raise BundleError(f"candidate artifact build failed: {error}") from error
    if (
        manifest.get("schema") != "aquarium-dev-artifact-manifest/v1"
        or manifest.get("git_sha") != git_sha
    ):
        raise BundleError("candidate artifact manifest does not bind the candidate")
    return manifest


def derive_candidate_profile(
    stable: dict[str, Any],
    tree_digest: str,
    development_version: str,
    candidate_skill_tree_digest: str,
) -> dict[str, Any]:
    """Derive the candidate profile from the stable bytes and sealed inputs.

    Every overridden Aquarium identity comes from the sealed candidate unit:
    the version, provenance, sealed artifact and the plugin's own skill-tree
    pin computed from the sealed artifact's skills tree. Unchanged
    dependency pins stay verbatim, and the candidate id derives from the
    stable id rather than a hard-coded prefix.
    """
    stable_id = stable.get("profile_id")
    stable_prefix = "proposed-stable-"
    if not isinstance(stable_id, str) or not stable_id.startswith(stable_prefix):
        raise BundleError("the stable profile id does not follow the stable prefix")
    sha12 = development_version.rsplit(".", 1)[-1]
    profile = json.loads(json.dumps(stable))
    profile["profile_id"] = (
        f"proposed-candidate-{stable_id[len(stable_prefix) :]}-dev-{sha12}"
    )
    stable_plugin_version = None
    for component in stable.get("components", []):
        if (
            isinstance(component, dict)
            and component.get("name") == "aquarium-plugin"
            and isinstance(component.get("version"), str)
        ):
            stable_plugin_version = component["version"]
    plugin_seen = False
    for component in profile.get("components", []):
        if isinstance(component, dict) and component.get("name") == "aquarium-plugin":
            plugin_seen = True
            component["version"] = development_version.removeprefix("v")
            component.pop("provenance", None)
            component["sealed_artifact"] = {
                "tree_sha256": tree_digest,
                "development_version": development_version,
            }
            skill_tree = component.get("skill_tree")
            if not isinstance(skill_tree, dict):
                raise BundleError(
                    "the stable plugin component carries no skill-tree pin to "
                    "rebind to the candidate's own skills"
                )
            skill_tree["sha256"] = candidate_skill_tree_digest
    if not plugin_seen:
        raise BundleError("the stable profile has no aquarium-plugin component")
    # The candidate upgrades from the stable profile's own plugin release,
    # not from the earlier release the stable profile upgrades from.
    for state in profile.get("starting_states", []):
        if state.get("kind") == "prior_version" and stable_plugin_version:
            state["aquarium"] = stable_plugin_version
    return profile


def seal_release_files(
    source: Path,
    bundle: Path,
    prefix: str,
    inventory: dict[str, str],
    *,
    modes: dict[str, int] | None = None,
) -> list[str]:
    """Copy only an exact pinned release inventory, checking both sides."""
    if not source.is_absolute() or source.resolve() != source or not source.is_dir():
        raise BundleError("Podway release input must be a physical absolute directory")
    members = list(source.rglob("*"))
    if any(
        path.is_symlink() or not (path.is_file() or path.is_dir()) for path in members
    ):
        raise BundleError("Podway release input contains unsafe members")
    files = {path.relative_to(source).as_posix() for path in members if path.is_file()}
    if files != set(inventory):
        raise BundleError(
            "Podway release input must contain the exact archive, provenance, binary and complete skill tree"
        )
    modes = modes or {}
    for relative, expected in inventory.items():
        if (
            relative in modes
            and stat.S_IMODE((source / relative).stat().st_mode) != modes[relative]
        ):
            raise BundleError(f"Podway release input file mode differs: {relative}")
        if hashlib.sha256((source / relative).read_bytes()).hexdigest() != expected:
            raise BundleError(f"Podway release input digest differs: {relative}")
    copied = _copy_tree(source, bundle / prefix)
    if set(copied) != set(inventory) or any(
        hashlib.sha256((bundle / prefix / relative).read_bytes()).hexdigest()
        != expected
        for relative, expected in inventory.items()
    ):
        raise BundleError("Podway release input changed while sealing")
    if any(
        stat.S_IMODE((source / relative).stat().st_mode) != mode
        or stat.S_IMODE((bundle / prefix / relative).stat().st_mode) != mode
        for relative, mode in modes.items()
    ):
        raise BundleError("Podway release input file mode changed while sealing")
    return [f"{prefix}/{name}" for name in copied]


def seal_podway_release(
    source: Path, bundle: Path, profile: dict[str, Any]
) -> tuple[list[str], dict[str, Any]]:
    """Seal one qualified release without changing the historical baseline."""
    prefix = f"dependencies/podway-{PODWAY_RELEASE_VERSION.removeprefix('v')}"
    copied = seal_release_files(
        source, bundle, prefix, PODWAY_RELEASE_FILES, modes=PODWAY_RELEASE_SKILL_MODES
    )
    components = {row["name"]: row for row in profile["components"]}
    if not {"podway", "use-podway"} <= set(components):
        raise BundleError("candidate profile lacks Podway and its runtime skill")
    baseline_version = components["podway"]["version"].removeprefix("v")
    components["podway"].update(
        version=PODWAY_RELEASE_VERSION,
        executable_sha256="sha256:" + PODWAY_RELEASE_FILES["bin/podway"],
        archive_sha256=PODWAY_RELEASE_FILES["archive.tar.gz"],
        provenance={
            "release_tag": PODWAY_RELEASE_VERSION,
            "tag_commit": PODWAY_RELEASE_COMMIT,
        },
    )
    digests = {}
    for name in PODWAY_SKILLS:
        skill_prefix = f"skills/{name}/"
        digest = _PROFILE_VALIDATOR.tree_digest(
            [
                {
                    "relative_path": path.removeprefix(skill_prefix),
                    "sha256": digest,
                    "executable": bool(PODWAY_RELEASE_SKILL_MODES[path] & 0o111),
                }
                for path, digest in PODWAY_RELEASE_FILES.items()
                if path.startswith(skill_prefix)
            ]
        )
        if (
            skill_tree_digest_from_directory(bundle / prefix / "skills" / name)
            != digest
        ):
            raise BundleError(f"sealed skill differs from release identity: {name}")
        if name not in components:
            components[name] = {
                "name": name,
                "role": "guest",
                "installation_scope": "shared-agents-skills",
                "skill_tree": {
                    "name": name,
                    "installation_scope": "shared-agents-skills",
                    "digest_algorithm": _PROFILE_VALIDATOR.TREE_DIGEST_ALGORITHM,
                },
            }
            profile["components"].append(components[name])
        components[name]["pin"] = {"commit": PODWAY_RELEASE_COMMIT}
        components[name]["skill_tree"]["sha256"] = digest
        digests[name] = digest
    if "absent_components" in profile:
        profile["absent_components"] = [
            row
            for row in profile["absent_components"]
            if row["name"] not in PODWAY_SKILLS
        ]
    if problems := _PROFILE_VALIDATOR.validate_profile(profile):
        raise BundleError(
            "invalid sealed Podway candidate profile: " + "; ".join(problems)
        )
    profile["profile_id"] = (
        profile["profile_id"].replace(
            f"-podway-{baseline_version}-",
            f"-podway-{PODWAY_RELEASE_VERSION.removeprefix('v')}-",
            1,
        )
        + "-podway-upgrade"
    )
    return copied, {
        "payload_root": prefix,
        "version": PODWAY_RELEASE_VERSION,
        "source_commit": PODWAY_RELEASE_COMMIT,
        "contract_generation": 2,
        "contract_manifest_digest": PODWAY_RELEASE_MANIFEST,
        "binary_sha256": PODWAY_RELEASE_FILES["bin/podway"],
        "skill_tree_sha256": digests["use-podway"],
        "paired_skill_tree_sha256": digests,
    }


def seal_previous_podway_release(source, bundle):
    prefix = f"dependencies/podway-{PODWAY_PREVIOUS_RELEASE_VERSION.removeprefix('v')}"
    copied = seal_release_files(
        source,
        bundle,
        prefix,
        PODWAY_PREVIOUS_RELEASE_FILES,
        modes=PODWAY_PREVIOUS_RELEASE_SKILL_MODES,
    )
    skill_root = "skills/use-podway/"
    expected = _PROFILE_VALIDATOR.tree_digest(
        [
            {
                "relative_path": name.removeprefix(skill_root),
                "sha256": PODWAY_PREVIOUS_RELEASE_FILES[name],
                "executable": bool(mode & 0o111),
            }
            for name, mode in PODWAY_PREVIOUS_RELEASE_SKILL_MODES.items()
        ]
    )
    if skill_tree_digest_from_directory(bundle / prefix / skill_root) != expected:
        raise BundleError("previous Podway skill differs from its tagged tree")
    return copied, expected


def _check_fixture_lock(path: Path) -> None:
    """Accept pip's standard hash-locked requirements, continuations included."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as error:
        raise BundleError(
            f"fixture requirements lock is unreadable: {error}"
        ) from error
    pins: list[str] = []
    pending = ""
    for line in raw.splitlines():
        if line.lstrip().startswith("#"):
            continue
        if line.rstrip().endswith("\\"):
            pending += line.rstrip()[:-1].strip() + " "
            continue
        pending += line.strip()
        if pending.strip():
            pins.append(" ".join(pending.split()))
        pending = ""
    if pending.strip():
        pins.append(" ".join(pending.split()))
    if not pins:
        raise BundleError("fixture requirements lock is empty")
    for pin in pins:
        if not LOCK_PIN_RE.fullmatch(pin):
            raise BundleError(
                "fixture requirements lock must be pip exact pins with sha256 hashes"
            )


COMBINATION_BINARIES = {
    "mulgae": "bin/mulgae",
    "gaori": "bin/gaori",
    "sorage": "official/sorage-v0.1.4/sorage-v0.1.4-darwin-arm64",
    "sanho": "bin/sanho",
    "seongge": "bin/seongge",
    "schema-decode": "bin/schema-decode",
    "gaebokchi": "bin/gaebokchi",
}
COMBINATION_SKILLS = (
    "use-haepari",
    "use-mulgae",
    "use-gaori",
    "use-gaori-status",
    "use-sorage",
    "use-sanho",
    "use-seongge",
    "use-gaebokchi",
)


HAEPARI_COMBINATION_VERSIONS = ("0.1.0", "0.1.1")
SORAGE_COMBINATION_URL = "https://github.com/irootkernel/sorage/releases/download/v0.1.4/sorage-v0.1.4-darwin-arm64"


def combination_binary_paths(haepari_version: str) -> dict[str, str]:
    return {
        "haepari": f"official/haepari-v{haepari_version}/haepari",
        **COMBINATION_BINARIES,
    }


def combination_document(path: Path) -> dict:
    try:
        document = json.loads(path.read_text())
    except (OSError, ValueError) as error:
        raise BundleError(f"unreadable combination JSON: {path.name}") from error
    if not isinstance(document, dict):
        raise BundleError(f"combination JSON object required: {path.name}")
    return document


def combination_delivery(
    source: Path, components: dict, files: dict, haepari_version: str
) -> dict | None:
    path = source / "delivery.json"
    if not path.exists():
        return None
    delivery = combination_document(path)
    if set(delivery) != {"haepari", *COMBINATION_BINARIES}:
        raise BundleError(
            "delivery must name exactly the existing combination executables"
        )
    haepari_archive = f"haepari-{haepari_version}-darwin-arm64"
    official = {
        "haepari": (
            f"https://github.com/irootkernel/haepari/releases/download/v{haepari_version}/{haepari_archive}.tar.gz",
            f"{haepari_archive}/haepari",
            components["haepari"].get("archive_sha256"),
        ),
        "sorage": (
            SORAGE_COMBINATION_URL,
            None,
            components["sorage"].get("executable_sha256", "").removeprefix("sha256:"),
        ),
    }
    for name, row in delivery.items():
        component = components[name]
        expected = component.get("executable_sha256", "").removeprefix("sha256:")
        provenance = component.get("provenance", {})
        source_commit = (
            provenance.get("tag_commit")
            or provenance.get("build_revision")
            or component.get("pin", {}).get("commit")
        )
        if (
            not isinstance(row, dict)
            or not expected
            or not source_commit
            or row.get("binary_sha256") != expected
            or row.get("source_commit") != source_commit
            or not isinstance(row.get("binary_bytes"), int)
            or isinstance(row["binary_bytes"], bool)
            or row["binary_bytes"] <= 0
        ):
            raise BundleError(f"delivery executable/source pin differs: {name}")
        mode = row.get("mode")
        if name in official and mode != "official-download":
            raise BundleError(
                f"selected official tool requires its pinned download: {name}"
            )
        common = {"mode", "binary_sha256", "binary_bytes", "source_commit"}
        if mode == "official-download":
            allowed = common | {"url", "checksum_url", "download_sha256", "member"}
            if (
                name not in official
                or set(row) != allowed
                or (row["url"], row["member"], row["download_sha256"]) != official[name]
                or row["checksum_url"] != row["url"] + ".sha256"
            ):
                raise BundleError(f"official delivery pin differs: {name}")
        elif mode == "whole-archive":
            if (
                set(row) != common | {"archive", "archive_sha256", "member"}
                or row["member"] != name
                or not isinstance(row["archive"], str)
                or files.get(row["archive"]) != row["archive_sha256"]
            ):
                raise BundleError(f"whole archive is not sealed: {name}")
        elif mode == "guest-custody":
            if (
                set(row)
                != common | {"custody_root", "manifest_file", "manifest_sha256"}
                or not isinstance(row["manifest_file"], str)
                or not isinstance(row["custody_root"], str)
                or files.get(row["manifest_file"]) != row["manifest_sha256"]
            ):
                raise BundleError(f"custody manifest is not sealed: {name}")
            custody = Path(row["custody_root"])
            if (
                not custody.is_absolute()
                or ".." in custody.parts
                or custody.parent.name != "haepari-artifact-custody"
                or not custody.name.startswith("task100-")
            ):
                raise BundleError(
                    "custody root is outside the disclosed Task-owned domain"
                )
            manifest = combination_document(source / row["manifest_file"])
            tools = manifest.get("tools")
            selected = tools.get(name) if isinstance(tools, dict) else None
            if (
                not isinstance(selected, dict)
                or manifest.get("custody_root") != str(custody)
                or any(
                    selected.get(k) != row[k]
                    for k in ("binary_sha256", "binary_bytes", "source_commit")
                )
            ):
                raise BundleError(f"custody declaration differs: {name}")
        else:
            raise BundleError(f"unsupported combination delivery: {name}")
    allowed_prefixes = ("skills/", "archives/")
    allowed_records = {"delivery.json", "case-requirements.json"} | {
        row["manifest_file"]
        for row in delivery.values()
        if row["mode"] == "guest-custody"
    }
    if any(
        name not in allowed_records and not name.startswith(allowed_prefixes)
        for name in files
    ):
        raise BundleError(
            "slim combination root contains undeclared payload/provenance copies"
        )
    return delivery


def load_combination(profile_path: Path, source: Path) -> dict[str, Any]:
    """Validate the finite TASK-100 input against existing profile identities."""
    if (
        not profile_path.is_absolute()
        or profile_path != profile_path.resolve()
        or not profile_path.is_file()
    ):
        raise BundleError(
            "combination profile must be a physical absolute regular file"
        )
    profile_bytes = profile_path.read_bytes()
    try:
        profile = json.loads(profile_bytes)
    except ValueError as error:
        raise BundleError("combination profile is invalid JSON") from error
    errors = _PROFILE_VALIDATOR.validate_profile(profile)
    if errors:
        raise BundleError("invalid combination profile: " + "; ".join(errors))
    components = {row["name"]: row for row in profile["components"]}
    required = (
        set(COMBINATION_BINARIES)
        | (set(COMBINATION_SKILLS) - {"use-haepari"})
        | {
            "haepari",
            "aquarium-plugin",
            "codex",
            "guest-python",
            "podway",
            *PODWAY_SKILLS,
        }
    )
    if not required <= set(components):
        raise BundleError("combination profile lacks complete tool/skill components")
    haepari = components["haepari"]
    haepari_version = haepari.get("version", "").removeprefix("v")
    provenance = haepari.get("provenance", {})
    if (
        haepari_version not in HAEPARI_COMBINATION_VERSIONS
        or provenance.get("release_tag") != f"v{haepari_version}"
        or not provenance.get("tag_commit")
        or not haepari.get("archive_sha256")
        or provenance.get("archive_sha256", haepari["archive_sha256"])
        != haepari["archive_sha256"]
    ):
        raise BundleError("combination profile requires a pinned Haepari release")
    if not source.is_absolute() or source != source.resolve() or not source.is_dir():
        raise BundleError("combination input must be a physical absolute directory")
    files = {}
    for path in source.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise BundleError("combination input contains unsafe members")
        if path.is_file():
            files[path.relative_to(source).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    delivery = combination_delivery(source, components, files, haepari_version)
    bindings = {}
    for name, relative in combination_binary_paths(haepari_version).items():
        if delivery is not None:
            bindings[name] = {"delivery": name}
            continue
        expected = components[name].get("executable_sha256", "").removeprefix("sha256:")
        if (
            not expected
            or files.get(relative) != expected
            or not os.access(source / relative, os.X_OK)
        ):
            raise BundleError(f"combination executable differs or is missing: {name}")
        bindings[name] = {"binary": relative}
    for name in COMBINATION_SKILLS:
        component = components["haepari" if name == "use-haepari" else name]
        skill = component.get("skill_tree", {})
        relative = f"skills/{name}"
        tree = source / relative
        if not tree.is_dir() or not (tree / "SKILL.md").is_file():
            raise BundleError(f"combination complete skill is missing: {name}")
        try:
            digest = skill_tree_digest_from_directory(tree)
        except ValueError as error:
            raise BundleError(f"unsafe combination skill: {name}") from error
        if skill.get("name") != name or digest != skill.get("sha256"):
            raise BundleError(f"combination complete skill differs: {name}")
        bindings[name] = {"skill": relative}
    return {
        "profile": profile,
        "profile_bytes": profile_bytes,
        "components": components,
        "files": files,
        "bindings": bindings,
        "delivery": delivery,
    }


def mulgae_baseline(profile: dict[str, Any]) -> str:
    components = {row["name"]: row for row in profile["components"]}
    plugin = components.get("aquarium-plugin", {})
    cli = components.get("mulgae", {})
    skill = components.get("use-mulgae", {})
    commit, _, skill_sha = MULGAE.RELEASES[MULGAE.OLD]
    if (
        plugin.get("version") != "0.1.23"
        or plugin.get("provenance", {}).get("tag_commit")
        != "695fe30cd403daaea88c81156340c4aa546127f3"
        or plugin.get("skill_tree", {}).get("sha256")
        != "abf0156d80b7030755ed4aa0185701508d177ec206aa5a8724d39170fc702337"
        or cli.get("version", "").removeprefix("v") != "0.1.27"
        or cli.get("role") != "guest"
        or cli.get("provenance", {}).get("release_tag") != MULGAE.OLD
        or cli.get("provenance", {}).get("tag_commit") != commit
        or skill.get("role") != "guest"
        or skill.get("pin", {}).get("commit") != commit
        or skill.get("skill_tree", {}).get("name") != "use-mulgae"
        or skill.get("skill_tree", {}).get("sha256") != skill_sha
        or not cli.get("executable_sha256", "").startswith("sha256:")
    ):
        raise BundleError(
            "Mulgae adoption needs the exact released Aquarium and Mulgae baseline"
        )
    return MULGAE.sha_pin(cli["executable_sha256"].removeprefix("sha256:"))


def seal_mulgae(source, skill, bundle, baseline_sha, candidate_profile):
    if MULGAE.inventory(skill) != MULGAE.HERDR_SKILL.keys():
        raise BundleError(
            "use-herdr-zcode source must contain exactly the approved two files"
        )
    source_files = MULGAE.inventory(source)
    historical = MULGAE.corpus(source)
    expected = {
        "provenance.json",
        MULGAE.BINARY,
        MULGAE.HERDR_ARCHIVE,
        "SHA256SUMS",
        "historical/corpus.json",
        *("skills/use-mulgae/" + name for name in MULGAE.SKILL),
        *(
            "historical/" + row["data"]
            for case in historical.values()
            for row in case["files"]
        ),
    }
    has_prior = (source / "baseline").exists()
    if has_prior:
        expected |= {
            "baseline/provenance.json",
            "baseline/" + MULGAE.BINARY,
            *("baseline/skills/use-mulgae/" + name for name in MULGAE.SKILL),
        }
    if source_files != expected:
        raise BundleError("Mulgae adoption input inventory differs")
    target = bundle / MULGAE.PAYLOAD
    files = {}
    for root, names, prefix in (
        (source, expected, ""),
        (skill, MULGAE.HERDR_SKILL, "skills/use-herdr-zcode/"),
    ):
        for name in sorted(names):
            raw, executable = MULGAE.read(root, name)
            sha = MULGAE.digest(raw)
            if prefix and (
                sha != MULGAE.sha_pin(MULGAE.HERDR_SKILL[name]) or executable
            ):
                raise BundleError("approved local use-herdr-zcode bytes or mode differ")
            path = target / (prefix + name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
            path.chmod(0o755 if executable else 0o644)
            if MULGAE.read(target, prefix + name) != (raw, executable):
                raise BundleError("Mulgae adoption input changed while copying")
            files[prefix + name] = sha
        if MULGAE.inventory(root) != set(names):
            raise BundleError("Mulgae adoption source membership changed")
    if MULGAE.corpus(target) != historical:
        raise BundleError("Mulgae historical inputs changed while copying")
    release = MULGAE.provenance(target, MULGAE.NEW)
    prior = MULGAE.provenance(target, MULGAE.OLD, "baseline/") if has_prior else None
    if prior and prior["binary_sha256"] != baseline_sha:
        raise BundleError(
            "sealed previous Mulgae executable differs from baseline profile"
        )
    package = MULGAE.herdr_package(target)
    with tempfile.TemporaryDirectory(
        prefix="mulgae-build-info-", dir=bundle.parent
    ) as tmp:
        for prefix, version in (("", release), ("baseline/", prior)):
            if version is None:
                continue
            binary = Path(tmp) / "mulgae"
            with binary.open("wb") as stream:
                MULGAE.unpack_binary(target, version, stream, prefix)
            MULGAE.verify_go_build(binary, version)
    profile = json.loads(json.dumps(candidate_profile))
    profile["profile_id"] += "-mulgae-adoption"
    components = {row["name"]: row for row in profile["components"]}
    components["mulgae"].update(
        version=MULGAE.NEW,
        executable_sha256="sha256:" + release["binary_sha256"],
        provenance={
            "release_tag": MULGAE.NEW,
            "tag_commit": release["mulgae_tag_commit"],
        },
    )
    components["use-mulgae"]["pin"] = {"commit": release["mulgae_tag_commit"]}
    components["use-mulgae"]["skill_tree"]["sha256"] = release[
        "mulgae_skill_tree_sha256"
    ]
    for name in ("herdr-zcode", "use-herdr-zcode"):
        if name in components:
            profile["components"].remove(components[name])
    profile["components"].extend(
        [
            {
                "name": "herdr-zcode",
                "role": "guest",
                "installation_scope": "user-global",
                "version": "0.2.0",
                "archive_sha256": MULGAE.HERDR_ARCHIVE_SHA,
                "executable_sha256": "sha256:" + package["bin/herdr-zcode"],
                "provenance": {
                    "release_tag": MULGAE.HERDR_TAG,
                    "tag_commit": MULGAE.HERDR_COMMIT,
                },
            },
            {
                "name": "use-herdr-zcode",
                "role": "guest",
                "installation_scope": "shared-agents-skills",
                "pin": {"commit": MULGAE.HERDR_SKILL_COMMIT},
                "skill_tree": {
                    "name": "use-herdr-zcode",
                    "installation_scope": "shared-agents-skills",
                    "sha256": MULGAE.skill_digest(
                        target, "skills/use-herdr-zcode", MULGAE.HERDR_SKILL
                    ),
                    "digest_algorithm": "aquarium-skill-tree-sha256/v1",
                },
            },
        ]
    )
    if "absent_components" in profile:
        profile["absent_components"] = [
            row
            for row in profile["absent_components"]
            if row["name"] not in {"herdr-zcode", "use-herdr-zcode"}
        ]
    errors = _PROFILE_VALIDATOR.validate_profile(profile)
    if errors:
        raise BundleError("invalid Mulgae candidate profile: " + "; ".join(errors))
    return profile, {
        "payload_root": MULGAE.PAYLOAD,
        "files": files,
        "target": release,
        "baseline": prior,
        "baseline_binary_sha256": baseline_sha,
        "package_files": package,
        "historical_cases": list(MULGAE.CORPUS_CASES),
        "local_skill_commit": MULGAE.HERDR_SKILL_COMMIT,
    }


def require_selected_size(bundle: Path, paths: list[str], suite: str) -> None:
    selected_bytes = sum((bundle / name).stat().st_size for name in paths)
    if selected_bytes > 48 * 1024 * 1024:
        raise BundleError(
            f"{suite} selected input is {selected_bytes} bytes; native aggregate maximum is 50331648; preserve this unsubmitted preparation"
        )


def build_bundle(
    run_dir: Path,
    context_path: Path,
    suites_selection: str,
    resource_id: str,
    mode: str,
    *,
    repository: Path = REPOSITORY,
    candidate_sha: str | None = None,
    artifact_dir: Path | None = None,
    artifact_manifest: dict[str, Any] | None = None,
    prior_tag: str = "v0.1.21",
    fixture_requirements: Path | None = None,
    queue_override: int | None = None,
    podway_release: Path | None = None,
    podway_previous_release: Path | None = None,
    baseline_profile: Path | None = None,
    combination_profile: Path | None = None,
    combination_input: Path | None = None,
    mulgae_adoption_input: str | None = None,
    use_herdr_zcode_source: str | None = None,
) -> dict[str, Any]:
    context = load_guest_context(context_path)
    declarations = load_suites()
    suite_map = declarations["suites"]
    # Role procedure qualification requires explicit manual selection.
    names = (
        sorted(
            set(suite_map)
            - {
                "epic-role-procedures",
                "squad-channel",
                MULGAE.SUITE,
                HERDR_RUNTIMES.SUITE,
            }
        )
        if suites_selection == "all"
        else [suites_selection]
        if suites_selection in suite_map
        else []
    )
    if not names:
        raise BundleError("select a consumer-declared suite or all")
    mulgae_selected = MULGAE.SUITE in names
    if mulgae_selected:
        if baseline_profile is None or not mulgae_adoption_input:
            raise BundleError(
                "Mulgae adoption requires a released baseline profile and exact input"
            )
        try:
            mulgae_source = MULGAE.physical(mulgae_adoption_input)
            local_skill = MULGAE.physical(
                use_herdr_zcode_source
                or os.fspath(Path.home() / ".agents/skills/use-herdr-zcode")
            )
        except (OSError, ValueError) as error:
            raise BundleError(f"Mulgae adoption input refused: {error}") from error
    elif mulgae_adoption_input is not None or use_herdr_zcode_source is not None:
        raise BundleError(
            "Mulgae adoption inputs require explicit mulgae-adoption selection"
        )
    exact_suites = {
        "role-foundations",
        "epic-role-procedures",
        "squad-channel",
        MULGAE.SUITE,
        HERDR_RUNTIMES.SUITE,
    } & set(names)
    exact_harness = bool(exact_suites)
    status = ("status", "--porcelain=v1")
    if exact_harness:
        status += ("--untracked-files=all",)
        head = _git(repository, "rev-parse", "HEAD").strip()
        if (candidate_sha or head) != head or _git(repository, *status).strip():
            raise BundleError(
                f"{', '.join(sorted(exact_suites))} requires the clean exact candidate checkout"
            )
        candidate_sha = head
    dependency_suites = {
        "podway-upgrade",
        "epic-squad",
        "release-acceptance",
        "release-orchestration",
        "haepari-combination",
        "role-foundations",
        "epic-role-procedures",
        "squad-channel",
        HERDR_RUNTIMES.SUITE,
    }
    combination = None
    if "haepari-combination" in names:
        if combination_profile is None or combination_input is None:
            raise BundleError(
                "haepari-combination requires its profile and complete input root"
            )
        combination = load_combination(combination_profile, combination_input)
        for row in (combination["delivery"] or {}).values():
            if (
                row["mode"] == "guest-custody"
                and Path(row["custody_root"]).parent
                != Path(context["guest_home"]) / "haepari-artifact-custody"
            ):
                raise BundleError("custody root differs from selected guest home")
    elif combination_profile is not None or combination_input is not None:
        raise BundleError("combination inputs require the haepari-combination suite")
    if dependency_suites.intersection(names) and baseline_profile is None:
        raise BundleError(
            "Podway upgrade suites require an explicit matching released baseline profile"
        )
    if baseline_profile is not None and (
        not baseline_profile.is_absolute()
        or baseline_profile != baseline_profile.resolve()
        or not baseline_profile.is_file()
    ):
        raise BundleError("baseline profile must be a physical absolute regular file")
    stable_bytes = (
        baseline_profile or (PROFILES_ROOT / STABLE_PROFILE_NAME)
    ).read_bytes()
    stable_profile = json.loads(stable_bytes)
    if baseline_profile is not None:
        errors = _PROFILE_VALIDATOR.validate_profile(stable_profile)
        if errors:
            raise BundleError("invalid baseline profile: " + "; ".join(errors))
        plugin = next(
            (
                row
                for row in stable_profile["components"]
                if row["name"] == "aquarium-plugin"
            ),
            None,
        )
        if plugin is None or not isinstance(plugin.get("version"), str):
            raise BundleError("baseline must pin the released Aquarium plugin version")
        provenance = plugin.get("provenance", {})
        prior_tag = provenance.get("release_tag", "")
        if prior_tag != "v" + plugin["version"] or not plugin.get("skill_tree", {}).get(
            "sha256"
        ):
            raise BundleError(
                "baseline requires released tag/version and complete plugin skill-tree provenance"
            )
        if _git(
            repository, "rev-parse", prior_tag + "^{commit}"
        ).strip() != provenance.get("tag_commit"):
            raise BundleError("baseline release tag commit differs from profile")
    if mulgae_selected:
        try:
            baseline_mulgae_sha = mulgae_baseline(stable_profile)
        except (TypeError, ValueError) as error:
            raise BundleError(f"invalid Mulgae baseline profile: {error}") from error
    if podway_release is not None and not dependency_suites.intersection(names):
        raise BundleError(
            "Podway release inputs require an explicit manual dependency suite"
        )
    if dependency_suites.intersection(names) and podway_release is None:
        raise BundleError("selected suite requires the verified Podway release input")
    if podway_previous_release is not None and not dependency_suites.intersection(
        names
    ):
        raise BundleError("previous Podway release requires a manual dependency suite")
    if "podway-upgrade" in names and podway_previous_release is None:
        raise BundleError("podway-upgrade requires the sealed previous Podway release")
    if dependency_suites.intersection(names):
        baseline_components = {row["name"]: row for row in stable_profile["components"]}
        baseline_podway = baseline_components["podway"]
        version = baseline_podway["version"].removeprefix("v")
        historical = version == "0.2.14" and not {
            "epic-role-procedures",
            "squad-channel",
            HERDR_RUNTIMES.SUITE,
        }.intersection(names)
        exact_previous = (
            version == PODWAY_PREVIOUS_RELEASE_VERSION.removeprefix("v")
            and podway_previous_release is not None
            and baseline_podway["executable_sha256"]
            == "sha256:" + PODWAY_PREVIOUS_RELEASE_FILES["bin/podway"]
        )
        if not historical and not exact_previous:
            raise BundleError(
                "release baseline requires its matching sealed Podway input"
            )
    if combination is not None:
        baseline_components = {row["name"]: row for row in stable_profile["components"]}
        for name in ("haepari", "codex", "guest-python"):
            if (
                name in baseline_components
                and baseline_components[name] != combination["components"][name]
            ):
                raise BundleError(
                    f"combination must preserve the observed {name} baseline identity"
                )
        baseline_podway = (
            baseline_components.get("podway", {}).get("version", "").removeprefix("v")
        )
        if (
            baseline_podway == PODWAY_PREVIOUS_RELEASE_VERSION.removeprefix("v")
            and podway_previous_release is None
        ):
            raise BundleError(
                "combination baseline requires its original Podway writer input"
            )
    suite_modes: dict[str, str] = {}
    for name in names:
        declared = suite_map[name]["modes"]
        if suites_selection == "all":
            suite_modes[name] = declared[0]
        elif mode in declared:
            suite_modes[name] = mode
        else:
            raise BundleError(f"requested mode is not declared for suite {name}")

    git_sha = candidate_sha or _git(repository, "rev-parse", "HEAD").strip()
    bundle = run_dir / "bundle"
    if bundle.exists():
        raise BundleError("run directory already holds a bundle; reconnect instead")

    harness_path = Path("tests/vm/recipes")
    if exact_harness:
        harness_files = [
            Path(path).relative_to(harness_path).as_posix()
            for path in _materialize_tree_at(
                repository, git_sha, bundle / "harness", (harness_path.as_posix(),)
            )
        ]
    else:
        harness_files = _copy_git_visible(
            repository, HARNESS_ROOT, bundle / "harness" / harness_path
        )
    manifest = artifact_manifest
    if artifact_dir is None:
        scratch = run_dir / "scratch"
        output = run_dir / "build-output"
        output.mkdir(parents=True, exist_ok=True)
        manifest = build_candidate_artifact(repository, git_sha, scratch, output)
        artifact_source = output / manifest["artifact_path"]
    else:
        artifact_source = artifact_dir
        if manifest is None:
            raise BundleError("a prebuilt artifact needs its manifest")
        if manifest.get("git_sha") != git_sha:
            raise BundleError("prebuilt artifact manifest does not bind the candidate")
    artifact_files = _copy_tree(artifact_source, bundle / "artifact")
    prior_files = _materialize_tree_at(repository, prior_tag, bundle / "prior-artifact")
    if baseline_profile is not None:
        prior_plugin = bundle / "prior-artifact/plugins/aquarium"
        manifest_resolver = _load_plugin_manifest()
        try:
            version = manifest_resolver.resolve_plugin_manifests(prior_plugin).version
        except manifest_resolver.ManifestError as error:
            raise BundleError(
                f"baseline plugin manifest is invalid: {error}"
            ) from error
        if (
            version != plugin["version"]
            or skill_tree_digest_from_directory(prior_plugin / "skills")
            != plugin["skill_tree"]["sha256"]
        ):
            raise BundleError("baseline profile differs from the released plugin bytes")
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "bundle",
            "create",
            str(bundle / "checkout.bundle"),
            "--all",
        ],
        capture_output=True,
        check=True,
    )
    (bundle / "profile").mkdir(parents=True, exist_ok=True)
    (bundle / "profile/stable.json").write_bytes(stable_bytes)
    development_version = manifest["development_version"]
    candidate_digest = tree_sha256(bundle / "artifact", artifact_files)
    candidate_skill_digest = skill_tree_digest_from_directory(
        bundle / "artifact/plugins/aquarium/skills"
    )
    candidate_profile = derive_candidate_profile(
        stable_profile, candidate_digest, development_version, candidate_skill_digest
    )
    dependency_files: list[str] = []
    podway_upgrade = None
    if podway_release is not None:
        podway_profile = json.loads(json.dumps(candidate_profile))
        dependency_files, podway_upgrade = seal_podway_release(
            podway_release, bundle, podway_profile
        )
        (bundle / "profile/podway-candidate.json").write_text(
            json.dumps(podway_profile, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        podway_upgrade["archive_sha256"] = PODWAY_RELEASE_FILES["archive.tar.gz"]
        podway_upgrade["extract_binary"] = True
        dependency_files.remove(podway_upgrade["payload_root"] + "/bin/podway")
        dependency_files.append("profile/podway-candidate.json")
    if podway_previous_release is not None:
        copied, previous_skill = seal_previous_podway_release(
            podway_previous_release, bundle
        )
        dependency_files.extend(copied)
    if dependency_suites.intersection(names) and exact_previous:
        baseline_components = {row["name"]: row for row in stable_profile["components"]}
        if previous_skill != baseline_components.get("use-podway", {}).get(
            "skill_tree", {}
        ).get("sha256"):
            suite_label = (
                HERDR_RUNTIMES.SUITE if HERDR_RUNTIMES.SUITE in names else "Squad"
            )
            raise BundleError(
                f"{suite_label} baseline Podway skill differs from its matching sealed release"
            )
    if combination is not None:
        combined = derive_candidate_profile(
            combination["profile"],
            candidate_digest,
            development_version,
            candidate_skill_digest,
        )
        combined["starting_states"] = [
            {"kind": "product_absent"},
            {
                "kind": "prior_version",
                "aquarium": manifest_stable_version(stable_profile),
            },
        ]
        errors = _PROFILE_VALIDATOR.validate_profile(combined)
        if errors:
            raise BundleError(
                "invalid derived combination profile: " + "; ".join(errors)
            )
        # The released Podway input is independently sealed above. Do not silently
        # replace a mismatching declaration with the desired release identity.
        sealed_podway = {row["name"]: row for row in podway_profile["components"]}
        for name in ("podway", *PODWAY_SKILLS):
            declared = combination["components"][name]
            if name == "podway":
                if (
                    declared.get("executable_sha256")
                    != sealed_podway[name]["executable_sha256"]
                    or declared.get("archive_sha256")
                    != PODWAY_RELEASE_FILES["archive.tar.gz"]
                    or declared.get("provenance", {}).get("tag_commit")
                    != PODWAY_RELEASE_COMMIT
                ):
                    raise BundleError(
                        "combination Podway declaration differs from the official sealed release"
                    )
            elif declared.get("skill_tree") != sealed_podway[name].get(
                "skill_tree"
            ) or declared.get("pin") != sealed_podway[name].get("pin"):
                raise BundleError(
                    "combination Podway skill differs from the official sealed release"
                )
        prefix = "dependencies/combination"
        copied = seal_release_files(
            combination_input, bundle, prefix, combination["files"]
        )
        dependency_files.extend(copied)
        (bundle / "profile/combination-original.json").write_bytes(
            combination["profile_bytes"]
        )
        (bundle / "profile/combination-candidate.json").write_text(
            json.dumps(combined, indent=2) + "\n"
        )
        dependency_files.extend(
            ["profile/combination-original.json", "profile/combination-candidate.json"]
        )
    mulgae_delivery = None
    if mulgae_selected:
        try:
            mulgae_profile, mulgae_delivery = seal_mulgae(
                mulgae_source,
                local_skill,
                bundle,
                baseline_mulgae_sha,
                candidate_profile,
            )
        except (OSError, TypeError, ValueError, subprocess.SubprocessError) as error:
            raise BundleError(f"Mulgae adoption input refused: {error}") from error
        profile_name = f"profile/{MULGAE.PROFILE}.json"
        (bundle / profile_name).write_text(
            json.dumps(mulgae_profile, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        dependency_files.extend(
            f"{MULGAE.PAYLOAD}/{path}" for path in mulgae_delivery["files"]
        )
        dependency_files.append(profile_name)
        mulgae_delivery.update(
            profile_sha256=MULGAE.file_digest(bundle, profile_name),
            stable_profile_sha256=MULGAE.file_digest(bundle, "profile/stable.json"),
            checkout_bundle_sha256=MULGAE.file_digest(bundle, "checkout.bundle"),
        )
    (bundle / "profile/candidate.json").write_text(
        json.dumps(candidate_profile, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    prior_tag_commit = _git(repository, "rev-parse", f"{prior_tag}^{{commit}}").strip()
    prior_digest = tree_sha256(bundle / "prior-artifact", prior_files)
    (bundle / "artifact-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    lock_relative = None
    if fixture_requirements is not None:
        _check_fixture_lock(fixture_requirements)
        (bundle / "requirements").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(
            fixture_requirements, bundle / "requirements/fixture-requirements.lock"
        )
        lock_relative = "requirements/fixture-requirements.lock"

    harness_tree = tree_sha256(bundle / "harness/tests/vm/recipes", harness_files)
    dirty = bool(_git(repository, *status).strip())
    if exact_harness and (
        dirty or _git(repository, "rev-parse", "HEAD").strip() != git_sha
    ):
        raise BundleError(
            f"{', '.join(sorted(exact_suites))} requires the clean exact candidate checkout"
        )
    selected = [
        *(f"harness/tests/vm/recipes/{name}" for name in harness_files),
        "checkout.bundle",
        "artifact-manifest.json",
        *(f"artifact/{name}" for name in artifact_files),
        *(f"prior-artifact/{name}" for name in prior_files),
        "profile/stable.json",
        "profile/candidate.json",
        *dependency_files,
    ]
    if lock_relative:
        selected.append(lock_relative)
    for name in selected:
        if (bundle / name).is_symlink() or not (bundle / name).is_file():
            raise BundleError(f"sealed input is missing or unsafe: {name}")
    inputs = {
        "schema": INPUTS_SCHEMA,
        "candidate": {
            "git_sha": git_sha,
            "base_commit": git_sha,
            "dirty_harness_snapshot": dirty,
            "development_version": development_version,
            "artifact_tree_sha256": candidate_digest,
        },
        "prior": {
            "version": manifest_stable_version(stable_profile),
            "tag": prior_tag,
            "tag_commit": prior_tag_commit,
            "artifact_tree_sha256": prior_digest,
        },
        "harness_tree_sha256": harness_tree,
        "fixture_requirements": lock_relative,
    }
    if mulgae_delivery is not None:
        inputs["mulgae_adoption"] = mulgae_delivery
    if combination is not None or mulgae_delivery is not None:
        inputs["host_harness_sha256"] = {
            name: hashlib.sha256(
                (Path(__file__).parent / name).read_bytes()
            ).hexdigest()
            for name in (
                "host_bundle.py",
                "host_wrapper.py",
                "host_suites.json",
                "candidate_artifact.py",
            )
        }
    if combination is not None:
        inputs["combination"] = {
            "payload_root": "dependencies/combination",
            "candidate_profile_sha256": hashlib.sha256(
                (bundle / "profile/combination-candidate.json").read_bytes()
            ).hexdigest(),
            "profile_sha256": hashlib.sha256(combination["profile_bytes"]).hexdigest(),
            "files": combination["files"],
            "bindings": combination["bindings"],
        }
        if combination["delivery"] is not None:
            inputs["combination"]["delivery"] = combination["delivery"]
    if podway_upgrade is not None:
        inputs["podway_upgrade"] = podway_upgrade
        if podway_previous_release is not None:
            inputs["podway_upgrade"]["previous_payload_root"] = (
                f"dependencies/podway-{PODWAY_PREVIOUS_RELEASE_VERSION.removeprefix('v')}"
            )
            inputs["podway_upgrade"]["previous_release"] = {
                "version": PODWAY_PREVIOUS_RELEASE_VERSION,
                "source_commit": PODWAY_PREVIOUS_RELEASE_COMMIT,
                "contract_manifest_digest": PODWAY_PREVIOUS_RELEASE_MANIFEST,
                "binary_sha256": PODWAY_PREVIOUS_RELEASE_FILES["bin/podway"],
                "contract_generation": 2,
            }
    (bundle / "harness/inputs.json").write_text(
        json.dumps(inputs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    selected = ["harness/inputs.json", *selected]
    for name in selected:
        if (bundle / name).is_symlink() or not (bundle / name).is_file():
            raise BundleError(f"sealed input is missing or unsafe: {name}")
    if combination is not None or mulgae_delivery is not None:
        require_selected_size(bundle, selected, suites_selection)
    for name in names:
        validate_suite(name, suite_map[name], set(selected))
    inventory_digest = tree_sha256(bundle, selected)

    common_env = {
        key: resolve_tokens(value, context)
        for key, value in declarations["common_env"].items()
    }
    jobs: list[dict[str, Any]] = []
    run_id = uuid.uuid4().hex
    for index, name in enumerate(names):
        suite = suite_map[name]
        profile_relative = f"profile/{suite['environment_profile']}.json"
        profile_bytes = (bundle / profile_relative).read_bytes()
        profile = json.loads(profile_bytes.decode("utf-8"))
        deadlines = dict(suite["deadlines"])
        if queue_override is not None:
            deadlines["queue_seconds"] = queue_override
        workload_environment = dict(common_env)
        suite_mode = suite_modes[name]
        spec = {
            "schema": JOB_SCHEMA,
            "execution_mode": "managed",
            "resource_id": resource_id,
            "mode": suite_mode,
            "suite": name,
            "input": {
                "root": str(bundle.resolve()),
                "selected_files": selected,
                "inventory_digest": inventory_digest,
            },
            "environment": {
                "profile_id": profile["profile_id"],
                "profile_digest": hashlib.sha256(profile_bytes).hexdigest(),
            },
            "workload": {
                "argv": [resolve_tokens(item, context) for item in suite["argv"]],
                "cwd": suite["cwd"],
                "environment": workload_environment,
                "required_outputs": list(suite["required_outputs"]),
            },
            "deadlines": deadlines,
            "effects": {
                "mode": suite["effects_mode"],
                "authorization_reference": suite["authorization_reference"],
            },
            "provenance": {
                "candidate_digest": candidate_digest,
                "tests_digest": harness_tree,
                "target_profile_digest": hashlib.sha256(profile_bytes).hexdigest(),
                "evidence_class": "development",
            },
        }
        if suite_mode == "manual" and "setup_argv" in suite:
            spec["setup"] = {
                "argv": [resolve_tokens(item, context) for item in suite["setup_argv"]]
            }
        if suite_mode == "manual":
            spec["manual"] = {
                "scenario_document": suite["manual"]["scenario_document"],
                "required_scenarios": list(suite["manual"]["required_scenarios"]),
            }
        unknown = sorted(set(spec) - SPEC_SCHEMA_KEYS)
        if unknown:
            raise BundleError(f"spec for {name} has unknown keys: {unknown}")
        spec_path = run_dir / f"spec-{index}.json"
        encoded = json.dumps(spec, indent=2, ensure_ascii=False) + "\n"
        spec_path.write_text(encoded, encoding="utf-8")
        jobs.append(
            {
                "suite": name,
                "mode": suite_mode,
                "request_key": f"aquarium-vm-{run_id}-{index}",
                "spec": spec_path.name,
                "spec_sha256": hashlib.sha256(encoded.encode()).hexdigest(),
                "profile_id": profile["profile_id"],
                "submission_started": False,
                "probe": False,
            }
        )
    return {
        "installation_binding": {
            "candidate_git_sha": git_sha,
            "development_version": development_version,
            "artifact_tree_sha256": candidate_digest,
            "prior_artifact_tree_sha256": prior_digest,
            "harness_tree_sha256": harness_tree,
            "inventory_digest": inventory_digest,
            "dirty_harness_snapshot": dirty,
        },
        "declared_suites": names,
        "jobs": jobs,
    }


def manifest_stable_version(stable: dict[str, Any]) -> str:
    for component in stable.get("components", []):
        if isinstance(component, dict) and component.get("name") == "aquarium-plugin":
            version = component.get("version")
            if isinstance(version, str) and VERSION_RE.fullmatch(version):
                return version
    raise BundleError("stable profile does not pin an aquarium version")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--guest-context", required=True)
    parser.add_argument("--suite", required=True)
    parser.add_argument("--resource", required=True)
    parser.add_argument("--mode", choices=("auto", "manual"), required=True)
    parser.add_argument("--candidate-sha")
    parser.add_argument("--artifact-dir")
    parser.add_argument("--fixture-requirements")
    parser.add_argument("--queue-seconds", type=int)
    parser.add_argument("--podway-release")
    parser.add_argument("--podway-previous-release")
    parser.add_argument("--baseline-profile", type=Path)
    parser.add_argument("--combination-profile", type=Path)
    parser.add_argument("--combination-input", type=Path)
    parser.add_argument("--mulgae-adoption-input")
    parser.add_argument("--use-herdr-zcode-source")
    arguments = parser.parse_args()
    try:
        record = build_bundle(
            Path(arguments.run_dir),
            Path(arguments.guest_context),
            arguments.suite,
            arguments.resource,
            arguments.mode,
            candidate_sha=arguments.candidate_sha,
            artifact_dir=Path(arguments.artifact_dir)
            if arguments.artifact_dir
            else None,
            fixture_requirements=(
                Path(arguments.fixture_requirements)
                if arguments.fixture_requirements
                else None
            ),
            queue_override=arguments.queue_seconds,
            podway_previous_release=Path(arguments.podway_previous_release)
            if arguments.podway_previous_release
            else None,
            podway_release=Path(arguments.podway_release)
            if arguments.podway_release
            else None,
            baseline_profile=arguments.baseline_profile,
            combination_profile=arguments.combination_profile,
            combination_input=arguments.combination_input,
            mulgae_adoption_input=arguments.mulgae_adoption_input,
            use_herdr_zcode_source=arguments.use_herdr_zcode_source,
        )
    except (BundleError, OSError, subprocess.SubprocessError) as error:
        print(f"aquarium host bundle: {error}", file=sys.stderr)
        return 2
    print(json.dumps(record, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
