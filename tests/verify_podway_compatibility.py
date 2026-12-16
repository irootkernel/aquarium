"""Verify the exact Podway v0.2.20 release from a disposable Aquarium checkout."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml

RUNTIME_SCRIPT = Path(__file__).with_name("podway_runtime_qualification.py")
RUNTIME_SPEC = importlib.util.spec_from_file_location(
    "podway_runtime_qualification", RUNTIME_SCRIPT
)
if RUNTIME_SPEC is None or RUNTIME_SPEC.loader is None:
    raise RuntimeError("cannot load Podway runtime qualification helper")
podway_runtime_qualification = importlib.util.module_from_spec(RUNTIME_SPEC)
RUNTIME_SPEC.loader.exec_module(podway_runtime_qualification)

EXPECTED_VERSION = "v0.2.20"
OUTPUT_SCHEMA = "podway.output/v4"
AUTHORING_SCHEMA = "podway.successor-authoring-result/v1"
RESULT_SCHEMA = "aquarium-podway-compatibility.v15"
COMMAND_TIMEOUT_SECONDS = 30
BASE_SCHEMA = "podway.procedure/v3"
GROUP_SCHEMA = "podway.execution-group/v1"
MANAGED = Path("plugins/aquarium/assets/podway/procedures")
PACKAGED = Path("plugins/aquarium/assets/adaptive/reusable")
FIXTURES = Path("tests/fixtures/podway")
PROCEDURE_NAMES = (
    "aquarium-design-v3.yaml",
    "aquarium-goal-v3.yaml",
    "aquarium-task-v3.yaml",
    "aquarium-validation-v3.yaml",
    "aquarium-war-room-v3.yaml",
)


class CompatibilityError(RuntimeError):
    """A bounded Podway compatibility check failed."""


def exact_binary(value: str | None) -> Path:
    if not value:
        raise CompatibilityError("PODWAY_BIN is required")
    path = Path(value)
    if not path.is_absolute():
        raise CompatibilityError("PODWAY_BIN must be an absolute path")
    # macOS names its physical temporary root through the system /tmp alias.
    temporary = Path("/tmp")
    if path.is_relative_to(temporary):
        path = temporary.resolve() / path.relative_to(temporary)
    if path.is_symlink() or path.resolve() != path:
        raise CompatibilityError(
            "PODWAY_BIN and its path components must not be symlinks"
        )
    if not path.is_file() or not os.access(path, os.X_OK):
        raise CompatibilityError("PODWAY_BIN must be an executable regular file")
    if podway_runtime_qualification.sha256_file(path) != (
        podway_runtime_qualification.RELEASE_BINARY_SHA256
    ):
        raise CompatibilityError("PODWAY_BIN does not match the official binary digest")
    return path


def pair_inventory():
    def group(base):
        return base.with_name(base.stem.removesuffix("-v3") + "-default-v3.yaml")

    pairs = [(MANAGED / name, group(MANAGED / name), None) for name in PROCEDURE_NAMES]
    for owner in ("handler", "squad"):
        for family in ("goal", "validation"):
            base = PACKAGED / f"epic-{owner}-{family}-v3.yaml"
            pairs.append((base, group(base), base.with_suffix(".binding.json")))
    initiative = PACKAGED / "initiative-v3.yaml"
    pairs.append(
        (initiative, group(initiative), initiative.with_suffix(".binding.json"))
    )
    for fixture in ("agent-interaction", "delegated-example"):
        base = FIXTURES / f"{fixture}-v3.yaml"
        pairs.append((base, group(base), None))
    control = PACKAGED / "task-goal-control-v3.yaml"
    pairs.append(
        (
            control,
            MANAGED / "aquarium-task-default-v3.yaml",
            control.with_suffix(".binding.json"),
        )
    )
    return pairs


def child(arguments, repository):
    runtime = podway_runtime_qualification
    with tempfile.TemporaryDirectory(
        dir=Path("/tmp").resolve(), prefix="aquarium-podway-cli-"
    ) as directory:
        return runtime.bounded_process(
            arguments,
            cwd=repository,
            environment=runtime.fixture_environment(Path(directory)),
            timeout_seconds=COMMAND_TIMEOUT_SECONDS,
            expected_exit=None,
        )


def run(binary: Path, arguments: list[str], repository: Path) -> tuple[int, Any]:
    completed = child(
        [str(binary), "--contract-generation", "2", *arguments], repository
    )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise CompatibilityError("Podway did not return one JSON value") from error
    return completed.returncode, payload


def require_version(binary: Path, repository: Path, name: str = "podway") -> None:
    exit_code, payload = run(binary, ["version", "--json"], repository)
    if exit_code != 0 or payload != {"name": name, "version": EXPECTED_VERSION}:
        raise CompatibilityError(f"{name} must report exactly {EXPECTED_VERSION}")


def authoring_result(payload, stage):
    command = f"procedure.{stage}"
    result = payload.get("result") if isinstance(payload, dict) else None
    if (
        not isinstance(result, dict)
        or payload.get("schema") != OUTPUT_SCHEMA
        or payload.get("command") != command
        or result.get("schema") != AUTHORING_SCHEMA
        or result.get("operation") != command
    ):
        raise CompatibilityError(f"incompatible {stage} authoring envelope")
    return result


def procedure_result(payload):
    return authoring_result(payload, "check")


def require_valid_procedure(binary: Path, repository: Path, procedure: Path):
    relative = procedure.relative_to(repository).as_posix()
    raw = procedure.read_bytes()
    document = yaml.safe_load(raw)
    stages = (
        ("format", ["--check"]),
        ("validate", []),
        ("vet", []),
        ("lint", ["--warnings-as-errors"]),
        ("check", ["--warnings-as-errors"]),
        ("preview", []),
    )
    digest = None
    for stage, flags in stages:
        exit_code, payload = run(
            binary, ["--json", "procedure", stage, *flags, relative], repository
        )
        result = authoring_result(payload, stage)
        observed = result.get("digest")
        if (
            exit_code != 0
            or result.get("file") != relative
            or result.get("document_schema") != document["schema"]
            or not isinstance(observed, str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", observed) is None
            or (digest is not None and observed != digest)
        ):
            raise CompatibilityError(
                f"canonical Procedure failed {stage}: {relative}: {result.get('diagnostics')}"
            )
        digest = observed
        if stage == "format":
            ready = result.get("mode") == "check" and result.get("changed") is False
        elif stage == "preview":
            ready = (
                result.get("admissible") is True
                and result.get("checks")
                == {"validate": True, "vet": True, "lint": True}
                and result.get("document_id") == document["id"]
                and result.get("document_version") == document["version"]
            )
            if document["schema"] == BASE_SCHEMA:
                ready &= result.get("start_argv") == [
                    "podway",
                    "start",
                    "--procedure",
                    relative,
                    "--expect-procedure-digest",
                    digest,
                    "--task",
                    "<task>",
                ]
            else:
                ready &= (
                    document["schema"] == GROUP_SCHEMA and "start_argv" not in result
                )
        else:
            ready = result.get("valid") is True and result.get("diagnostics_total") == 0
        if not ready:
            raise CompatibilityError(f"incompatible {stage} result for {relative}")
    return document, {
        "id": document["id"],
        "version": document["version"],
        "digest": digest,
        "source_sha256": "sha256:" + hashlib.sha256(raw).hexdigest(),
    }


def replace_once(source: bytes, old: bytes, new: bytes, contract: str) -> bytes:
    if source.count(old) != 1:
        raise CompatibilityError(f"canonical fixture drifted for {contract}")
    return source.replace(old, new, 1)


def negative_declarations(binary, repository):
    control = (repository / MANAGED / "aquarium-task-v3.yaml").read_bytes()
    design = (repository / MANAGED / "aquarium-design-default-v3.yaml").read_bytes()
    goal = (repository / MANAGED / "aquarium-goal-default-v3.yaml").read_bytes()
    rejected = {
        "v2-schema": (
            control.replace(b"podway.procedure/v3", b"podway.procedure/v2", 1),
            "schema",
        ),
        "unguarded-replan": (
            re.sub(
                rb"(?ms)(^      - id: replan\n.*?)(^        guards:\n.*?)(?=^      - id:|^    reason:)",
                rb"\1",
                goal,
                count=1,
            ),
            "graph.nodes.routes",
        ),
        "max_item_length=8193": (
            replace_once(
                design, b"max_item_length: 200", b"max_item_length: 8193", "list item"
            ),
            "list",
        ),
        "max_total_length=1000001": (
            replace_once(
                design,
                b"max_total_length: 2400",
                b"max_total_length: 1000001",
                "list total",
            ),
            "list",
        ),
        "unknown_top_level_field": (
            b"unknown_field: true\n" + control,
            "$",
        ),
    }
    if rejected["unguarded-replan"][0] == goal:
        raise CompatibilityError(
            "replan guard negative fixture did not change its source"
        )
    results = {}
    with tempfile.TemporaryDirectory(
        dir=Path("/tmp").resolve(), prefix="aquarium-podway-negative-"
    ) as directory:
        parent = Path(directory)
        root = parent / "worktree"
        root.mkdir()
        if child(["git", "init", "-q"], root).returncode != 0:
            raise CompatibilityError("could not initialize the declaration fixture")
        for index, (contract, (contents, expected)) in enumerate(rejected.items()):
            path = root / f"negative-{index}.yaml"
            path.write_bytes(contents)
            exit_code, payload = run(
                binary,
                ["--json", "procedure", "check", "--warnings-as-errors", path.name],
                root,
            )
            result = procedure_result(payload)
            codes = [row["code"] for row in result.get("diagnostics", [])]
            if (
                exit_code == 0
                or result.get("valid") is not False
                or not any(
                    row["code"] == "AUTHORING_SCHEMA_INVALID"
                    and (
                        expected == row["field"]
                        or row["field"] == f"list {contract.split('=')[0]}"
                    )
                    for row in result.get("diagnostics", [])
                )
            ):
                raise CompatibilityError(
                    f"unexpected diagnostics for {contract}: {codes}"
                )
            if path.read_bytes() != contents:
                raise CompatibilityError(f"refused declaration changed: {contract}")
            results[contract] = codes
        outside = parent / "outside.yaml"
        outside.write_bytes(control)
        link = root / "escape.yaml"
        link.symlink_to(outside)
        for path, error in (
            (str(outside), "REQUEST_INVALID"),
            (link.name, "PATH_OUTSIDE_WORKTREE"),
        ):
            exit_code, payload = run(
                binary, ["--json", "procedure", "preview", path], root
            )
            if (
                exit_code == 0
                or payload.get("schema") != "podway.error/v2"
                or payload.get("code") != error
            ):
                raise CompatibilityError(
                    f"worktree escape was not specifically refused: {payload}"
                )
        if outside.read_bytes() != control or (root / ".podway/runtime").exists():
            raise CompatibilityError("authoring refusal changed the fixture")
        results["worktree-escaping-path"] = ["REQUEST_INVALID", "PATH_OUTSIDE_WORKTREE"]
    return results


def verify(binary: Path, repository: Path) -> dict[str, Any]:
    if sys.flags.optimize != 0:
        raise CompatibilityError("compatibility requires Python without optimization")
    aquarium_head, aquarium_tree_sha = podway_runtime_qualification.check_repository(
        repository
    )
    binary = exact_binary(str(binary))
    require_version(binary, repository)
    code, payload = run(binary, ["--json", "version", "--identity"], repository)
    if code != 0:
        raise CompatibilityError("official CLI identity failed")
    runtime = podway_runtime_qualification
    identity = runtime.release_identity(runtime.process_for_payload(code, payload))

    pairs = pair_inventory()
    paths = dict.fromkeys(path for base, group, _ in pairs for path in (base, group))
    verified = {}
    for relative in paths:
        path = runtime.checkout_input(repository, relative)
        verified[relative] = require_valid_procedure(binary, repository, path)
    shared = repository / "plugins/aquarium/shared"
    sys.path.insert(0, str(shared))
    try:
        from adaptive_admission import check_pair_interface
        from adaptive_definitions import parse_definition
    finally:
        sys.path.remove(str(shared))
    pair_results = []
    for base, group, binding_path in pairs:
        base_doc, base_identity = verified[base]
        group_doc, group_identity = verified[group]
        check_pair_interface(base_doc, group_doc)
        if binding_path:
            binding = parse_definition(
                runtime.checkout_input(repository, binding_path).read_bytes()
            )
            if binding["base"] != base_identity or binding["group"] != group_identity:
                raise CompatibilityError(
                    f"packaged binding does not match native authoring: {binding_path}"
                )
        pair_results.append(
            {
                "base": str(base),
                "group": str(group),
                "binding": str(binding_path) if binding_path else None,
                "base_identity": base_identity,
                "group_identity": group_identity,
            }
        )

    negatives = negative_declarations(binary, repository)
    runtime_result = runtime.qualify_runtime(binary, repository)
    store18_generation = runtime_result.get("store18_runtime", {}).get(
        "store_generation"
    )
    if store18_generation != runtime.EXPECTED_STORE_GENERATION:
        raise CompatibilityError(
            f"store18_runtime reported store_generation={store18_generation!r}, "
            f"expected {runtime.EXPECTED_STORE_GENERATION}"
        )
    auto_dossier = runtime_result.get("auto_dossier_transition")
    if (
        not isinstance(auto_dossier, dict)
        or auto_dossier.get("committed_handler_t01_zero_collision") is not True
        or auto_dossier.get("committed_squad_t01_zero_collision") is not True
        or auto_dossier.get("semantic_gap_abort_slot_released") is not True
    ):
        raise CompatibilityError(
            "auto_dossier_transition did not satisfy all required v0.2.20 transition proofs"
        )
    initiative_coexistence = runtime_result.get("initiative_dirws_coexistence")
    if (
        not isinstance(initiative_coexistence, dict)
        or initiative_coexistence.get("dirws_initiative_v3_completed_and_archived")
        is not True
        or initiative_coexistence.get("dirws_child_worktree_zero_collision") is not True
        or initiative_coexistence.get("dirws_non_git_bundle_hygiene_verified")
        is not True
        or initiative_coexistence.get("multi_epic_archived_validation_start_verified")
        is not True
        or initiative_coexistence.get("multi_epic_invalid_predecessor_refused")
        is not True
    ):
        raise CompatibilityError(
            "initiative_dirws_coexistence did not satisfy all required v0.2.20 DIRWS+XREFS and multi-Epic proofs"
        )
    return {
        "schema": RESULT_SCHEMA,
        "podway_version": EXPECTED_VERSION,
        "podway_identity": identity,
        "aquarium_head": aquarium_head,
        "aquarium_tree_sha": aquarium_tree_sha,
        "aquarium_worktree_clean": True,
        "binary_sha256": runtime.sha256_file(binary),
        "canonical_procedure_count": len(paths),
        "pair_check_count": len(pair_results),
        "packaged_binding_check_count": sum(
            row["binding"] is not None for row in pair_results
        ),
        "pair_checks": pair_results,
        "negative_declaration_contracts": negatives,
        **runtime_result,
    }


def main() -> int:
    repository = Path(__file__).resolve().parents[1]
    try:
        result = verify(Path(os.environ.get("PODWAY_BIN", "")), repository)
    except (
        CompatibilityError,
        podway_runtime_qualification.RuntimeQualificationError,
        OSError,
        ValueError,
        RuntimeError,
    ) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
