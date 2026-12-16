"""Fit selection and source-only preparation; never admission or execution."""

import contextlib
import copy
import importlib.util
import json
import os
import re
import stat
import sys
import uuid
from pathlib import Path

import yaml
from adaptive_admission import (
    explicit_binding,
    installed_package,
    read_package,
    read_pair_package,
    selection_contract,
    source_records,
    squad_package_binding,
)
from adaptive_bundles import (
    BundleError,
    _ignored_local,
    _rename_exclusive,
    bundle_members,
    check_directory_bundle_permissions,
    contained,
    directory,
    local_status,
    publication_lock,
    read_regular,
    roots_for,
    sha256,
    verified_bundle,
)
from adaptive_definitions import (
    ASSETS,
    BASE_V3,
    BINDING_V3,
    FAMILY_ENTRYPOINTS,
    GROUP_V1,
    DefinitionError,
    canonical_json,
    capability_signatures,
    definition_id,
    native_document,
    yaml_safe_load,
)


class ProcedureDumper(yaml.SafeDumper):
    """Keep multiline values escaped on one native authoring source line."""


def native_string(dumper, value):
    return dumper.represent_scalar(
        "tag:yaml.org,2002:str",
        value,
        style='"' if any(char in value for char in "\r\n\x85\u2028\u2029") else None,
    )


ProcedureDumper.add_representer(str, native_string)


def usable_reason(value):
    return isinstance(value, str) and bool(value.strip())


def object_value(value, name):
    if not isinstance(value, dict):
        raise BundleError("invalid-input", name + " must be an object")
    return value


def object_rows(value, name):
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise BundleError("invalid-input", name + " must be a list of objects")
    return value


def markdown_section(text, selector):
    if not usable_reason(selector):
        raise BundleError(
            "invalid-input", "Markdown section must be a nonempty heading selector"
        )
    lines = text.splitlines(keepends=True)
    headings, fence = [], None
    paragraph_lines = set()
    for index, line in enumerate(lines):
        content = line.rstrip("\r\n")
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", content)
        if fence is not None:
            if re.fullmatch(
                r" {0,3}" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}[ \t]*",
                content,
            ):
                fence = None
            continue
        if marker:
            fence = (marker[1][0], len(marker[1]))
            continue
        atx = re.match(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?)|[ \t]*)$", content)
        if atx:
            title = re.sub(r"[ \t]+#+[ \t]*$", "", atx[2] or "").strip()
            headings.append((index, index + 1, len(atx[1]), content.strip(), title))
        elif index and re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", content):
            previous = lines[index - 1].rstrip("\r\n")
            if index - 1 in paragraph_lines:
                headings.append(
                    (
                        index - 1,
                        index + 1,
                        1 if content.lstrip().startswith("=") else 2,
                        previous.strip(),
                        previous.strip(),
                    )
                )
        elif (
            content.strip()
            and not content.startswith(("    ", "\t"))
            and not re.match(
                r"^ {0,3}(?:>[ \t]?|[-+*][ \t]+|[0-9]+[.)][ \t]+)", content
            )
            and not re.fullmatch(
                r" {0,3}(?:(?:\*[ \t]*){3,}|(?:_[ \t]*){3,}|(?:-[ \t]*){3,})", content
            )
        ):
            paragraph_lines.add(index)
    selected = [
        row
        for row in headings
        if selector.strip() == row[3]
        or (not selector.lstrip().startswith("#") and selector.strip() == row[4])
    ]
    if len(selected) != 1:
        raise BundleError(
            "not-established",
            "Markdown section selector is missing, ambiguous or unsupported",
        )
    begin, body, level, _, _ = selected[0]
    end = next(
        (row[0] for row in headings if row[0] > begin and row[2] <= level), len(lines)
    )
    return "".join(lines[body:end])


def source_authority(repository, assignment, *, generation=3):
    """Read the actual managed slot and explicit adopted authority, not templates."""
    if type(generation) is not int or generation != 3:
        raise BundleError(
            "unsupported", "Source authority requires Aquarium generation 3"
        )
    return pair_source_authority(repository, assignment)


def read_basis(repository, reference):
    """Read original bytes, not a generated plan's replacement requirements."""
    raw = read_regular(repository, Path(reference["path"]))
    if sha256(raw) != reference["sha256"]:
        raise BundleError(
            "source-drift", "Original source changed", {"path": reference["path"]}
        )
    return raw


def member_scope(assignment, criteria):
    """Validate an optional member projection without repartitioning its sources."""
    plan = assignment["target"]["procedure_plan"]
    if "member_scope" not in plan:
        return None
    scope = object_value(plan["member_scope"], "member_scope")
    if (
        plan["entrypoint"] != "epic-squad"
        or not usable_reason(scope.get("task"))
        or scope["task"] != assignment["work"].get("task")
    ):
        raise BundleError(
            "incompatible", "Member scope must identify the actual Squad Task"
        )
    expected = {
        (identifier, part["id"]): part.get("text")
        for identifier, row in criteria.items()
        for part in row["parts"]
    }
    if any(not usable_reason(text) for text in expected.values()):
        raise BundleError(
            "not-established", "Member scope needs readable original part text"
        )
    observed = set()
    for row in object_rows(scope.get("criteria"), "member_scope.criteria"):
        key = (row.get("criterion"), row.get("part"))
        if (
            any(not isinstance(value, str) for value in key)
            or key not in expected
            or key in observed
        ):
            raise BundleError(
                "not-established", "Member scope needs every original pair exactly once"
            )
        original = criteria[key[0]]
        if (
            row.get("source") != original["source"]
            or row.get("source_sha256") != original["source_sha256"]
        ):
            raise BundleError(
                "source-drift", "Member scope original source identity changed"
            )
        observed.add(key)
        count = 0
        for category in ("due", "later", "gates"):
            clauses = object_rows(row.get(category), "Member " + category + " clauses")
            count += len(clauses)
            for clause in clauses:
                if (
                    not usable_reason(clause.get("clause"))
                    or clause["clause"] not in expected[key]
                    or not usable_reason(clause.get("basis"))
                ):
                    raise BundleError(
                        "not-established",
                        "Member applicability needs original clause text and a basis",
                    )
        if not count:
            raise BundleError(
                "not-established", "An original pair lacks member applicability"
            )
    if observed != set(expected):
        raise BundleError(
            "not-established", "Member scope omits original criterion parts"
        )
    return copy.deepcopy(scope)


VALIDATION_STAGES = (
    "integration",
    "epic-closeout",
    "acceptance",
    "conditional-closeout",
)


def validation_scope(assignment, criteria):
    """Validate the approved Squad phase mapping against the issued requirement parts."""
    target = assignment["target"]
    plan = target["procedure_plan"]
    scope = plan.get("validation_scope")
    prepared = target.get("prepared_definition")
    if (
        prepared is not None
        and prepared.get("coverage_plan", {}).get("validation_scope") != scope
    ):
        raise BundleError("source-drift", "Validation scope changed after preparation")
    if "validation_scope" not in plan:
        return None
    scope = object_value(scope, "validation_scope")
    if (
        set(scope) != {"epic", "criteria"}
        or plan["entrypoint"] != "epic-squad"
        or plan["family"] != "validation"
        or not usable_reason(scope.get("epic"))
        or scope["epic"] != assignment["work"].get("epic")
    ):
        raise BundleError(
            "incompatible", "Validation scope must identify its actual Squad Epic"
        )
    expected = {
        (criterion, part["id"]): (row, part.get("text"))
        for criterion, row in criteria.items()
        for part in row["parts"]
    }
    rows = object_rows(scope["criteria"], "Validation scope criteria")
    seen = set()
    for row in rows:
        key = (row.get("criterion"), row.get("part"))
        if (
            set(row) != {"criterion", "part", "source", "source_sha256", "due", "later"}
            or not all(usable_reason(item) for item in key)
            or key not in expected
            or key in seen
        ):
            raise BundleError(
                "not-established", "Validation scope needs unique original parts"
            )
        seen.add(key)
        original, text = expected[key]
        if (
            row["source"] != original["source"]
            or row["source_sha256"] != original["source_sha256"]
        ):
            raise BundleError(
                "source-drift", "Validation scope original source identity changed"
            )
        clauses, identifiers = set(), set()
        for category in ("due", "later"):
            entries = object_rows(row[category], "Validation " + category + " clauses")
            fields = {"id", "clause", "stage", "basis"}
            stages = (
                VALIDATION_STAGES[:2] if category == "due" else VALIDATION_STAGES[1:]
            )
            if not entries:
                raise BundleError(
                    "not-established",
                    "Validation projection needs due and later clauses",
                )
            for entry in entries:
                clause = entry.get("clause")
                identifier = entry.get("id")
                if (
                    set(entry) != fields
                    or not usable_reason(identifier)
                    or identifier in identifiers
                    or not usable_reason(clause)
                    or not usable_reason(text)
                    or clause not in text
                    or any(clause in other or other in clause for other in clauses)
                    or entry["stage"] not in stages
                    or not usable_reason(entry["basis"])
                ):
                    raise BundleError(
                        "not-established",
                        "Validation scope needs distinct original clauses and their stages",
                    )
                clauses.add(clause)
                identifiers.add(identifier)
        if not any(entry["stage"] == "integration" for entry in row["due"]):
            raise BundleError(
                "not-established", "A projected part needs a due integration clause"
            )
    if not rows:
        raise BundleError("not-established", "Validation scope needs original criteria")
    return copy.deepcopy(scope)


def requirements(repository, assignment, *, verify_sources=True, source_reader=None):
    if source_reader is not None and verify_sources:
        raise BundleError(
            "invalid-input", "Original source recovery cannot replace pre-start reads"
        )
    result = {}
    sources = object_rows(
        assignment["work"]["requirement_sources"], "requirement_sources"
    )
    for source in sources:
        role = source.get("role", "requirements")
        family = source.get("family")
        if not isinstance(role, str) or role not in {
            "requirements",
            "adopted-customization",
            "template",
            "historical",
        }:
            raise BundleError("invalid-input", "Unknown requirement-source role")
        if family is not None and (
            not isinstance(family, str) or family not in FAMILY_ENTRYPOINTS
        ):
            raise BundleError("invalid-input", "Unknown requirement-source family")
        if role in {"template", "historical"} or family not in {
            None,
            assignment["target"]["procedure_plan"]["family"],
        }:
            continue
        raw = (
            source_reader(source)
            if source_reader is not None
            else read_basis(repository, source)
            if verify_sources
            else read_regular(repository, Path(source["path"]))
        )
        text = raw.decode("utf-8")
        # Structured original sources retain their own criterion and part identity.
        if source.get("format") == "json":
            rows = object_rows(
                object_value(json.loads(text), "Original JSON source")["criteria"],
                "Original criteria",
            )
        else:
            if source.get("section") is not None:
                text = markdown_section(text, source["section"])
            # Keep paragraphs, nested bullets and compound clauses in the basis.
            rows = [{"id": "whole", "text": text.strip()}]
        for row in rows:
            identifier = source["id"] + ":" + row["id"]
            if identifier in result or not row["text"]:
                raise BundleError(
                    "incompatible", "Original criterion identity is ambiguous"
                )
            parts = object_rows(
                row.get("parts") or [{"id": "whole", "text": row["text"]}],
                "Criterion parts",
            )
            if len({part["id"] for part in parts}) != len(parts):
                raise BundleError(
                    "incompatible", "Compound criterion part identity is ambiguous"
                )
            result[identifier] = {
                "source": source["path"],
                "source_sha256": source["sha256"],
                "text": row["text"],
                "parts": parts,
                "adopted": source.get("role") == "adopted-customization",
            }
    if not result:
        raise BundleError(
            "not-established", "No original requirement inventory is available"
        )
    links = object_value(
        assignment["target"]["procedure_plan"].get("criterion_links", {}),
        "criterion_links",
    )
    for criterion in assignment["success_criteria"]:
        matched = links.get(
            criterion,
            [
                identifier
                for identifier, row in result.items()
                if criterion in {identifier, row["text"]}
            ],
        )
        if not matched or any(identifier not in result for identifier in matched):
            raise BundleError(
                "not-established",
                "Assigned criterion lacks original-source trace",
                {"criterion": criterion},
            )
    member_scope(assignment, result)
    validation_scope(assignment, result)
    return result


def document(repository, entry):
    entry = object_value(entry, "Procedure source reference")
    if entry.get("installed"):
        name = entry["installed"]
        if not isinstance(name, str):
            raise BundleError("incompatible", "Invalid installed source")
        if "/" in name:
            raw = read_package(installed_package(name))
        else:
            if name not in {
                path.name for path in (ASSETS / "podway/procedures").glob("*-v2.yaml")
            }:
                raise BundleError("incompatible", "Unknown installed default")
            raw = read_regular(ASSETS, Path("podway/procedures") / name)
        if entry.get("sha256") is not None and sha256(raw) != entry["sha256"]:
            raise BundleError("source-drift", "Installed source changed")
    else:
        raw = read_basis(repository, entry)
    try:
        value = yaml_safe_load(raw)
    except (yaml.YAMLError, UnicodeError, ValueError, RecursionError) as error:
        raise BundleError(
            "native-invalid", "Selected Procedure source is malformed YAML"
        ) from error
    if not isinstance(value, dict) or value.get("schema") != "podway.procedure/v2":
        raise BundleError(
            "native-invalid", "Selected source is not a native Procedure v2"
        )
    return raw, value


def discover(repository, plan):
    entries, diagnostics = [], []
    for root in roots_for(repository, plan["discovery_roots"]):
        with directory(repository, root, allow_missing=True) as descriptor:
            if descriptor is None:
                continue
        for path in sorted(root.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            try:
                raw = read_regular(repository, path)
                value = yaml_safe_load(raw)
                if (
                    isinstance(value, dict)
                    and value.get("schema") == "podway.procedure/v2"
                ):
                    identifier, version = value.get("id"), value.get("version")
                    if (
                        not isinstance(identifier, str)
                        or not 1 <= len(identifier) <= 64
                        or not re.fullmatch(
                            r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", identifier
                        )
                        or not isinstance(version, str)
                        or not 1 <= len(version) <= 64
                    ):
                        raise BundleError(
                            "native-invalid",
                            "Historical native identity has invalid types or bounds",
                        )
                    entries.append(
                        {
                            "path": str(path.relative_to(repository)),
                            "sha256": sha256(raw),
                            "id": value["id"],
                            "version": value["version"],
                        }
                    )
            except (
                BundleError,
                yaml.YAMLError,
                UnicodeError,
                KeyError,
                ValueError,
                RecursionError,
            ) as error:
                diagnostics.append(
                    {
                        "path": str(path.relative_to(repository)),
                        "status": getattr(error, "code", "native-invalid"),
                    }
                )
    for path in sorted((ASSETS / "podway/procedures").glob("*-v2.yaml")):
        if path.is_symlink():
            continue
        raw = path.read_bytes()
        value = yaml_safe_load(raw)
        if not isinstance(value, dict) or value.get("schema") != "podway.procedure/v2":
            continue
        entries.append(
            {
                "installed": path.name,
                "sha256": sha256(raw),
                "id": value["id"],
                "version": value["version"],
            }
        )
    for version, record in source_records(generation=2):
        if "binding" not in record and "package" not in record:
            continue
        if plan.get("family") is not None and record["family"] != plan["family"]:
            continue
        binding = explicit_binding(version, record)
        if (
            plan.get("entrypoint") is not None
            and plan["entrypoint"] not in binding["entrypoints"]
        ):
            continue
        entries.append(
            {
                "installed": record["package"]["source"],
                "sha256": record["source_sha256"],
                "id": record["id"],
                "version": record["version"],
            }
        )
    return entries, diagnostics


def endpoint(document, reference):
    placements = {node["id"]: node for node in document["graph"]["nodes"]}
    placement = placements.get(reference["node"])
    if placement is None:
        return False
    definition = document["node_definitions"][placement["use"]]
    return definition.get("type") == "action" and any(
        item["id"] == reference["item"] for item in definition.get("items", [])
    )


def review_fit(document, mapping, review):
    """Check declared route choices without inferring capabilities from item names."""
    signatures = {
        **capability_signatures(),
        **mapping.get("capability_definitions", {}),
    }
    placements = {node["id"]: node for node in document["graph"]["nodes"]}
    checked = []
    squad_package = squad_package_binding(mapping)
    if squad_package:
        selection_contract(
            None, mapping, "epic-squad", review["route"], None, document=document
        )
    for identifier, node in mapping["nodes"].items():
        placement = placements.get(identifier)
        if placement is None:
            continue
        definition = document["node_definitions"][placement["use"]]
        items = {item["id"]: item for item in definition.get("items", [])}
        for capability in node["capabilities"]:
            declared = signatures.get(capability["signature"], {}).get("fields", {})
            aliases = capability["fields"]
            for logical in {"review-route", "effective-review-route"} & (
                declared.keys()
            ):
                actual = aliases.get(logical, logical)
                item = items.get(actual)
                if item is None or item.get("type") != "choice":
                    continue
                if (
                    squad_package
                    and review["route"] == "not-required"
                    and {"item": "review-evidence-kind", "equals": "native-review"}
                    in item.get("required_when", [])
                ):
                    continue
                if review["route"] != "not-applicable" and review[
                    "route"
                ] not in item.get("choices", []):
                    raise BundleError(
                        "incompatible",
                        "Mapped route declaration contradicts the selected review",
                        {"node": identifier, "item": actual, "route": review["route"]},
                    )
                checked.append({"node": identifier, "item": actual})
    return {
        "status": "not-established",
        "declarations_checked": checked,
        "next_owner": "qualify_adaptive_procedure",
        "reason": "Mapped choices can show contradiction; independent review-control continuity is not established by a selector or its absence.",
    }


def fit(assignment, criteria, document, mapping, coverage):
    """Mechanical fit, with semantic sufficiency left to the original assessor."""
    plan = assignment["target"]["procedure_plan"]
    object_value(mapping, "mapping")
    if (
        mapping.get("schema") == "aquarium.procedure-binding/v1"
        or mapping.get("compatibility") == "aquarium.adaptive/v1"
    ):
        raise BundleError(
            "retained-contract",
            "Retained definitions require their original execution contract",
        )
    for node in object_value(mapping["nodes"], "mapping.nodes").values():
        object_value(node, "mapping node")
        for capability in object_rows(node["capabilities"], "node.capabilities"):
            object_value(capability["fields"], "capability.fields")
    object_value(document, "native document")
    for definition in object_value(
        document["node_definitions"], "node_definitions"
    ).values():
        object_value(definition, "node definition")
        object_rows(definition.get("items", []), "definition.items")
    object_rows(object_value(document["graph"], "graph")["nodes"], "graph.nodes")
    object_rows(coverage, "coverage")
    for obligation in object_value(mapping["obligations"], "obligations").values():
        object_value(obligation, "obligation")
        object_rows(obligation["producers"], "obligation.producers")
        object_rows(obligation["evidence"], "obligation.evidence")
    object_value(assignment["authority"]["review"], "authority.review")
    if (
        mapping["family"] != plan["family"]
        or plan["entrypoint"] not in mapping["entrypoints"]
    ):
        raise BundleError("incompatible", "Definition family or entrypoint differs")
    requested = set(plan["effects"])
    permitted = set(assignment["authority"]["effects"])
    if not requested <= permitted:
        raise BundleError(
            "authority-required", "Work effects exceed the existing envelope"
        )
    effects = set().union(*(set(node["effects"]) for node in mapping["nodes"].values()))
    if not effects <= requested | {"covered-work"}:
        raise BundleError(
            "incompatible",
            "Definition carries effects outside the work scope",
            {"effects": sorted(effects - requested - {"covered-work"})},
        )
    review = assignment["authority"]["review"]
    if plan["review"] != review:
        raise BundleError(
            "authority-required",
            "Selected review, team or transmission differs from the envelope",
        )
    review_continuity = review_fit(document, mapping, review)
    if squad_package_binding(mapping):
        from adaptive_squad import validate_mappings

        validate_mappings(mapping, assignment)
    expected = {
        (identifier, part["id"])
        for identifier, row in criteria.items()
        for part in row["parts"]
    }
    supplied = {(row["criterion"], row["part"]) for row in coverage}
    if supplied != expected or len(supplied) != len(coverage):
        raise BundleError(
            "not-established",
            "Original or compound requirement coverage is incomplete",
            {
                "missing": sorted(expected - supplied),
                "unexpected": sorted(supplied - expected),
            },
        )
    for row in coverage:
        obligation = mapping["obligations"].get(row["obligation"])
        if obligation is None or not usable_reason(row.get("reason")):
            raise BundleError(
                "not-established",
                "Coverage needs an actual obligation and concrete fit reason",
            )
        if not all(
            endpoint(document, value)
            for value in obligation["producers"] + obligation["evidence"]
        ):
            raise BundleError(
                "incompatible", "Coverage endpoint is absent from the actual source"
            )
        placements = {node["id"]: node for node in document["graph"]["nodes"]}
        decision = placements.get(obligation["decision"])
        if (
            decision is None
            or document["node_definitions"][decision["use"]]["type"] != "decision"
        ):
            raise BundleError(
                "incompatible", "Coverage lacks a consuming native Decision"
            )
    adopted = {identifier for identifier, row in criteria.items() if row["adopted"]}
    if adopted and not usable_reason(plan.get("customization_disposition")):
        raise BundleError(
            "not-established",
            "Adopted obligations need the existing envelope disposition",
        )
    from adaptive_execution import validate_phase_mappings

    validate_phase_mappings(document, mapping, assignment)
    result = {
        "criteria": criteria,
        "coverage": coverage,
        "effects": plan["effects"],
        "review": copy.deepcopy(review),
        "review_continuity": review_continuity,
        "customization_disposition": plan.get("customization_disposition"),
        "semantic_completeness": "requires-independent-original-source-assessment",
    }
    scope = member_scope(assignment, criteria)
    if scope is not None:
        result["member_scope"] = scope
    validation = validation_scope(assignment, criteria)
    if validation is not None:
        result["validation_scope"] = validation
    return result


def select(repository, assignment, *, client=None, generation=3, workspace_kind=None):
    """Use caller-approved locations only; plan-only never calls a native tool."""
    validator_path = (
        Path(__file__).resolve().parents[1]
        / "skills/goal-evaluator/scripts/ordinary_assignment.py"
    )
    specification = importlib.util.spec_from_file_location(
        "adaptive_ordinary_assignment", validator_path
    )
    validator = importlib.util.module_from_spec(specification)
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        specification.loader.exec_module(validator)
    finally:
        sys.dont_write_bytecode = previous_bytecode
    try:
        assignment = validator.prepare(assignment)
    except validator.AssignmentError as error:
        raise BundleError("incompatible", str(error)) from error
    if assignment["role"] != "executor":
        raise BundleError(
            "incompatible", "Preparation requires its ordinary Executor assignment"
        )
    plan = object_value(assignment["target"]["procedure_plan"], "procedure_plan")
    from adaptive_entrypoint import EntryPointError, generation_for

    try:
        generation_for(generation, plan.get("generation"))
    except EntryPointError as error:
        raise BundleError(error.code, str(error)) from error
    effective_kind = (
        workspace_kind
        if workspace_kind is not None
        else (
            "directory"
            if getattr(client, "workspace_kind", None) == "directory"
            else "git_worktree"
        )
    )
    return select_pair(repository, assignment, workspace_kind=effective_kind)


def author_checks(client, path, *, format_source, stage_descriptor=None):
    relative = str(Path(path).relative_to(client.repository))
    identity = client.read(
        ["version", "--identity"], "version", {"podway.version-result/v2"}
    )
    if not format_source:
        preview = client.preview(path)
        return preview, {
            "identity": identity,
            "checks": [],
            "check_and_preview": preview,
        }
    formatted = client.read(
        ["procedure", "format", "--", relative],
        "procedure.format",
        {"podway.procedure-source-result/v1", "podway.procedure-diagnostics-result/v1"},
    )
    if not isinstance(formatted.get("document"), str):
        raise BundleError(
            "unsupported-runtime", "Native formatter lacks canonical source"
        )
    if stage_descriptor is not None:
        verify_directory(client.repository, path.parent, stage_descriptor)
    with directory(client.repository, path.parent) as opened:
        parent = stage_descriptor if stage_descriptor is not None else opened
        descriptor = os.open(
            path.name, os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent
        )
        with os.fdopen(descriptor, "wb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise BundleError("unsafe", "Formatter target is not a regular file")
            os.ftruncate(stream.fileno(), 0)
            stream.write(formatted["document"].encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
    results = []
    for operation, flags in [
        ("format", ["--check"]),
        ("validate", []),
        ("vet", []),
        ("lint", ["--warnings-as-errors"]),
    ]:
        payload = client.read(
            ["procedure", operation, *flags, "--", relative],
            "procedure." + operation,
            {
                "podway.procedure-source-result/v1",
                "podway.procedure-diagnostics-result/v1",
            }
            if operation == "format"
            else {"podway.procedure-diagnostics-result/v1"},
        )
        results.append({"command": "procedure." + operation, "result": payload})
    preview = client.preview(path)
    return preview, {
        "identity": identity,
        "checks": results,
        "check_and_preview": preview,
    }


def allocate_identity(repository, roots, family, draft):
    used = {}
    entries, _ = discover(
        repository,
        {"discovery_roots": [str(root.relative_to(repository)) for root in roots]},
    )
    for entry in entries:
        used.setdefault(entry["id"], set()).add(str(entry["version"]))
    if draft.get("revision_of"):
        _, base = document(repository, draft["revision_of"])
        identifier = base["id"]
        if not re.fullmatch(
            r"aquarium-adapt-" + family + r"-[a-z0-9]+(?:-[a-z0-9]+)*", identifier
        ) or not re.fullmatch(r"[1-9][0-9]*", base["version"]):
            raise BundleError(
                "incompatible",
                "Only an adaptive identity can receive an authored revision",
            )
        versions = used.get(identifier, set()) | {base["version"]}
        if any(not re.fullmatch(r"[1-9][0-9]*", version) for version in versions):
            raise BundleError(
                "incompatible", "Adaptive revision history is not positive decimal"
            )
        version = str(max(map(int, versions)) + 1)
    else:
        identifier = "aquarium-adapt-" + family + "-" + uuid.uuid4().hex
        while identifier in used:
            identifier = "aquarium-adapt-" + family + "-" + uuid.uuid4().hex
        version = "1"
    if len(identifier) > 64 or len(version) > 64:
        raise BundleError("incompatible", "Generated identity exceeds native limits")
    return identifier, version


def check_basis(repository, assignment, selected):
    if selected.get("composition_bases"):
        from adaptive_composition import check_bases

        check_bases(repository, selected["composition_bases"])
    requirements(repository, assignment)
    if source_authority(repository, assignment) != selected["plan"]["source_authority"]:
        raise BundleError(
            "source-drift", "Managed source authority changed during preparation"
        )
    if selected["kind"] == "reuse":
        raw, _ = document(repository, selected["entry"])
        if raw != selected["source"]:
            raise BundleError("source-drift", "Reuse source changed during preparation")
        if selected["entry"].get("binding"):
            read_basis(repository, selected["entry"]["binding"])
    for key in ("base", "revision_of"):
        if selected["entry"].get(key):
            document(repository, selected["entry"][key])


def verify_directory(repository, path, descriptor):
    with directory(repository, path) as current:
        if (os.fstat(current).st_dev, os.fstat(current).st_ino) != (
            os.fstat(descriptor).st_dev,
            os.fstat(descriptor).st_ino,
        ):
            raise BundleError(
                "unsafe", "Candidate directory changed during preparation"
            )


def cleanup_owned(parent, name, stage, failure, *, generation=3):
    try:
        entry = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return
    if (entry.st_dev, entry.st_ino) != (os.fstat(stage).st_dev, os.fstat(stage).st_ino):
        return
    try:
        for filename in bundle_members(generation):
            with contextlib.suppress(FileNotFoundError):
                os.unlink(filename, dir_fd=stage)
        os.rmdir(name, dir_fd=parent)
    except OSError as error:
        raise BundleError(
            "runtime-failure",
            "Owned preparation stage could not be cleaned",
            {
                "stage": name,
                "cleanup_error": str(error),
                "preparation_failure": getattr(failure, "code", None),
            },
        ) from error


def write_new(descriptor, name, content):
    output = os.open(
        name,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
        0o600,
        dir_fd=descriptor,
    )
    with os.fdopen(output, "wb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    os.fsync(descriptor)


def pair_source_authority(repository, assignment):
    plan = assignment["target"]["procedure_plan"]
    family = "war-room" if plan["family"] == "diagnosis" else plan["family"]
    sources = []
    pair_files = (
        (
            ("aquarium-initiative-v3.yaml", "adaptive/reusable/initiative-v3.yaml"),
            (
                "aquarium-initiative-default-v3.yaml",
                "adaptive/reusable/initiative-default-v3.yaml",
            ),
        )
        if family == "initiative"
        else (
            (
                f"aquarium-{family}-v3.yaml",
                f"podway/procedures/aquarium-{family}-v3.yaml",
            ),
            (
                f"aquarium-{family}-default-v3.yaml",
                f"podway/procedures/aquarium-{family}-default-v3.yaml",
            ),
        )
    )
    for filename, asset_rel in pair_files:
        path = Path(".podway/procedures") / filename
        try:
            raw = read_regular(repository, path)
        except BundleError as error:
            if error.code != "missing":
                raise
            continue
        packaged = read_regular(ASSETS, Path(asset_rel))
        current = raw == packaged
        sources.append(
            {
                "path": str(path),
                "sha256": sha256(raw),
                "classification": "current_canonical"
                if current
                else "local_customization",
                "original_text": raw.decode(),
            }
        )
    if any(
        row["classification"] == "local_customization" for row in sources
    ) and not usable_reason(plan.get("customization_disposition")):
        raise BundleError(
            "not-established", "Adopted v3 source needs a preservation basis"
        )
    return {
        "managed_sources": sources,
        "preservation_basis": plan.get("customization_disposition"),
        "semantic_completeness": "requires-independent-original-source-assessment",
    }


def pair_directories(repository, roots, *, prepared=False):
    for root in roots:
        for slot in (".local", ".candidates") if prepared else (".local",):
            parent = root / slot
            with directory(repository, parent, allow_missing=True) as descriptor:
                if descriptor is None:
                    continue
                names = os.listdir(descriptor)
            for name in sorted(names):
                if re.fullmatch(r"[0-9a-f]{64}", name):
                    yield parent / name


def discover_pairs(repository, plan, *, workspace_kind="git_worktree"):
    entries, diagnostics = [], []
    for _, record in source_records(generation=3):
        binding = explicit_binding(3, record)
        if (
            binding["family"] == plan["family"]
            and plan["entrypoint"] in binding["entrypoints"]
        ):
            read_pair_package(record)
            entries.append(
                {
                    "installed": record["package"]["base"],
                    "base": record["base"],
                    "group": record["group"],
                }
            )
    for path in pair_directories(
        repository, roots_for(repository, plan["discovery_roots"])
    ):
        try:
            value = verified_bundle(repository, path, generation=3)
            if workspace_kind != "directory":
                local_status(repository, path, generation=3)
        except BundleError as error:
            if error.code != "unsupported":
                diagnostics.append({"path": str(path), "status": error.code})
            continue
        binding = value["binding"]
        if (
            binding["family"] == plan["family"]
            and plan["entrypoint"] in binding["entrypoints"]
        ):
            entries.append(
                {
                    "path": str(path.relative_to(repository)),
                    "base": binding["base"],
                    "group": binding["group"],
                }
            )
    return entries, diagnostics


def fit_pair(assignment, criteria, base, group, binding, coverage):
    """Check exact criterion incidence, scopes and the existing work envelope."""
    from adaptive_qualification import PairQualification

    plan = assignment["target"]["procedure_plan"]
    if (
        binding["family"] != plan["family"]
        or plan["entrypoint"] not in binding["entrypoints"]
    ):
        raise BundleError("incompatible", "Pair scope differs from the assignment")
    if plan["review"] != assignment["authority"]["review"]:
        raise BundleError(
            "authority-required", "Review route differs from the envelope"
        )
    requested = set(plan["effects"])
    permitted = set(assignment["authority"]["effects"])
    if not requested <= permitted:
        raise BundleError(
            "authority-required", "Work effects exceed the existing envelope"
        )
    effects = {
        effect
        for declarations in binding["nodes"].values()
        for declaration in declarations.values()
        for effect in declaration["effects"]
    }
    if not effects <= requested | {"covered-work"}:
        raise BundleError(
            "incompatible",
            "Pair carries effects outside scoped work",
            {"effects": sorted(effects - requested)},
        )
    expected = {
        (name, part["id"]) for name, row in criteria.items() for part in row["parts"]
    }
    covered = {(row["criterion"], row["part"]) for row in coverage}
    if covered != expected or len(coverage) != len(expected):
        raise BundleError(
            "not-established", "Original or compound coverage is incomplete"
        )
    checker = PairQualification(base, group, binding, {}, None, None, {}, 200000)
    checker.index()
    for row in coverage:
        obligation = binding["obligations"].get(row["obligation"])
        if obligation is None or not usable_reason(row.get("reason")):
            raise BundleError(
                "not-established", "Coverage needs a current scoped obligation"
            )
        checker.inspect_obligation(row["obligation"])
    if any(row["adopted"] for row in criteria.values()) and not usable_reason(
        plan.get("customization_disposition")
    ):
        raise BundleError(
            "not-established", "Adopted requirements need their disposition"
        )
    review = plan["review"]
    result = {
        "criteria": criteria,
        "coverage": copy.deepcopy(coverage),
        "effects": plan["effects"],
        "review": copy.deepcopy(review),
        "customization_disposition": plan.get("customization_disposition"),
        "semantic_completeness": "requires-independent-original-source-assessment",
    }
    for key, value in (
        ("member_scope", member_scope(assignment, criteria)),
        ("validation_scope", validation_scope(assignment, criteria)),
    ):
        if value is not None:
            result[key] = value
    return result


def select_pair(repository, assignment, *, workspace_kind="git_worktree"):
    from adaptive_composition import compose, load_pair_sources
    from adaptive_qualification import qualify

    plan = assignment["target"]["procedure_plan"]
    if (
        plan["family"] not in FAMILY_ENTRYPOINTS
        or plan["entrypoint"] not in FAMILY_ENTRYPOINTS[plan["family"]]
    ):
        raise BundleError("incompatible", "Unsupported family/entrypoint pair")
    criteria = requirements(repository, assignment)
    authority = source_authority(repository, assignment, generation=3)
    discovered, diagnostics = discover_pairs(
        repository, plan, workspace_kind=workspace_kind
    )
    candidates = object_rows(plan.get("candidates", []), "candidates")
    dismissed = object_value(plan.get("source_dispositions", {}), "source dispositions")
    declared = {
        row.get("installed")
        or row.get("bundle")
        or object_value(row.get("base", {}), "Candidate Base reference").get("path")
        for row in candidates
    }
    missing = [
        row
        for row in discovered
        if (row.get("installed") or row.get("path")) not in declared
        and not usable_reason(dismissed.get(row.get("installed") or row.get("path")))
    ]
    if missing:
        raise BundleError(
            "not-established",
            "Discovered pair needs current fit consideration",
            {"discovered": missing, "considered": diagnostics},
        )

    attempts = [("reuse", row) for row in candidates] + [
        ("draft", row) for row in object_rows(plan.get("drafts", []), "drafts")
    ]
    for kind, entry in attempts:
        try:
            if entry.get("kind") == "compose":
                composed = compose(repository, entry, generation=3)
                raw, group_raw = composed["source"], composed["group_source"]
                binding = composed["mapping"]
                base, group = composed["base"], composed["group"]
            else:
                composed = None
                if "bundle" in entry:
                    path = contained(repository, entry["bundle"])
                    if (
                        path.parent.name != ".local"
                        or path.parent.parent
                        not in roots_for(repository, plan["discovery_roots"])
                    ):
                        raise BundleError(
                            "authority-required",
                            "Reuse bundle is outside approved roots",
                        )
                    value = verified_bundle(repository, path, generation=3)
                    if workspace_kind != "directory":
                        local_status(repository, path, generation=3)
                    raw, group_raw, binding = (
                        value["source"],
                        value["group_source"],
                        value["binding"],
                    )
                else:
                    raw, group_raw, binding = load_pair_sources(repository, entry)
                base = entry.get("base_document") or native_document(raw, BASE_V3)
                group = entry.get("group_document") or native_document(
                    group_raw, GROUP_V1
                )
                if kind == "reuse" and (
                    entry.get("base_document") or entry.get("group_document")
                ):
                    raise BundleError(
                        "incompatible", "Reuse requires the original native pair"
                    )
            coverage = fit_pair(
                assignment,
                criteria,
                base,
                group,
                binding,
                entry.get("coverage", plan.get("coverage", [])),
            )
            coverage["source_authority"] = authority
            if not usable_reason(entry.get("reason")):
                raise BundleError(
                    "not-established", "Pair selection needs a current fit reason"
                )
            result = qualify(
                base,
                binding,
                group=group,
                context=assignment["target"].get("qualification_context"),
            )
            if result["status"] == "incompatible":
                raise BundleError(
                    "incompatible", "Pair is structurally incompatible", result
                )
            return {
                "kind": kind,
                "entry": entry,
                "reason": entry["reason"],
                "base": base,
                "group": group,
                "source": raw,
                "group_source": group_raw,
                "binding": binding,
                "coverage_plan": coverage,
                "structural": result,
                "composition_bases": composed["bases"] if composed else [],
                "considered": diagnostics,
            }
        except BundleError as error:
            if error.code in {
                "unsafe",
                "source-drift",
                "authority-required",
                "corrupt",
            }:
                raise
            diagnostics.append(
                {"code": error.code, "message": str(error), "details": error.details}
            )
    raise BundleError(
        "not-established",
        "No exact pair fits the approved assignment",
        {"considered": diagnostics},
    )


def reserved_pair_versions(repository, roots):
    used = {}
    for path in pair_directories(repository, roots, prepared=True):
        try:
            bundle = verified_bundle(repository, path, generation=3)
        except BundleError:
            try:
                binding = json.loads(read_regular(repository, path / "binding.json"))
            except (BundleError, ValueError):
                binding = None
            if isinstance(binding, dict) and binding.get("schema") == BINDING_V3:
                for part in ("base", "group"):
                    member = binding.get(part)
                    if isinstance(member, dict) and isinstance(member.get("id"), str):
                        used.setdefault((part, member["id"]), set()).add(None)
            if path.parent.name == ".candidates":
                for part, file, schema in (
                    ("base", "procedure.yaml", BASE_V3),
                    ("group", "group.yaml", GROUP_V1),
                ):
                    try:
                        member = native_document(
                            read_regular(repository, path / file), schema
                        )
                    except (BundleError, DefinitionError):
                        continue
                    if isinstance(member.get("id"), str):
                        used.setdefault((part, member["id"]), set()).add(None)
            continue
        for part in ("base", "group"):
            member = bundle["binding"][part]
            used.setdefault((part, member["id"]), set()).add(member["version"])
    return used


def allocate_pair_identity(used, part, document, family, *, fresh=False):
    identifier = document["id"]
    if not fresh and identifier.startswith(f"aquarium-adapt-{family}-"):
        versions = used.get((part, identifier), set()) | {document["version"]}
        if not all(
            isinstance(ver, str) and re.fullmatch(r"[1-9][0-9]*", ver)
            for ver in versions
        ):
            raise BundleError("corrupt", "Adaptive member history needs recovery")
        version = str(max(map(int, versions)) + 1)
    else:
        suffix = "" if part == "base" else "-group"
        identifier = f"aquarium-adapt-{family}-{uuid.uuid4().hex}{suffix}"
        while (part, identifier) in used:
            identifier = f"aquarium-adapt-{family}-{uuid.uuid4().hex}{suffix}"
        version = "1"
    if len(identifier) > 64 or len(version) > 64:
        raise BundleError(
            "incompatible", "Adaptive member identity exceeds native limits"
        )
    document["id"], document["version"] = identifier, version


def prepare_pair(repository, assignment, client, *, workspace_kind=None):
    from adaptive_composition import check_bases, load_pair_sources
    from adaptive_qualification import qualify
    from adaptive_suitability import BOOTSTRAP_SIGNATURE_V3, add_pair_bootstrap

    plan = assignment["target"]["procedure_plan"]
    selected = select(
        repository,
        assignment,
        client=client,
        generation=3,
        workspace_kind=workspace_kind,
    )
    if plan["mode"] == "plan-only":
        return {
            "status": "planned",
            "writes": [],
            "native_checks": "not-run",
            "selection": {
                key: selected[key]
                for key in (
                    "kind",
                    "reason",
                    "coverage_plan",
                    "considered",
                    "structural",
                )
            },
        }
    if plan["mode"] != "prepare":
        raise BundleError("invalid-input", "Unsupported preparation mode")
    grant = assignment["authority"].get("preparation", {})
    if (
        grant.get("native_authoring") is not True
        or client is None
        or client.generation != 3
    ):
        raise BundleError(
            "authority-required", "v3 preparation requires native authoring authority"
        )
    if Path(client.repository).resolve() != repository:
        raise BundleError("unsafe", "Native authoring worktree differs")
    roots = roots_for(repository, grant["roots"])
    write_root = contained(repository, grant["write_root"])
    if write_root not in roots or not set(
        roots_for(repository, plan["discovery_roots"])
    ) <= set(roots):
        raise BundleError(
            "authority-required", "Preparation roots differ from the envelope"
        )
    client.successor_identity()
    entry = selected["entry"]

    effective_workspace_kind = (
        workspace_kind
        if workspace_kind is not None
        else getattr(client, "workspace_kind", "git_worktree")
    )
    if (
        plan.get("family") == "initiative"
        or plan.get("entrypoint") == "initiative-commander"
    ) and effective_workspace_kind != "directory":
        raise BundleError(
            "incompatible",
            "Initiative preparation requires an isolated non-Git directory workspace (DIRWS)",
        )

    def recheck():
        if (
            requirements(repository, assignment)
            != selected["coverage_plan"]["criteria"]
            or source_authority(repository, assignment, generation=3)
            != selected["coverage_plan"]["source_authority"]
        ):
            raise BundleError("source-drift", "Original pair preparation basis changed")
        check_bases(repository, selected["composition_bases"])
        orig = entry.get("bundle")
        if orig:
            orig_path = contained(repository, orig)
            bundle = verified_bundle(repository, orig_path, generation=3)
            if effective_workspace_kind == "directory":
                check_directory_bundle_permissions(repository, orig_path, generation=3)
            sources = bundle["source"], bundle["group_source"]
        else:
            sources = load_pair_sources(repository, entry)[:2]
        if sources != (selected["source"], selected["group_source"]):
            raise BundleError(
                "source-drift", "Original pair changed before preparation"
            )

    files = {"base": "procedure.yaml", "group": "group.yaml"}
    schemas = {"base": BASE_V3, "group": GROUP_V1}
    with publication_lock(
        repository, workspace_kind=effective_workspace_kind
    ) as verify_worktree:
        recheck()
        base, group, binding = (
            copy.deepcopy(selected[k]) for k in ("base", "group", "binding")
        )
        existing = {"base": selected["source"], "group": selected["group_source"]}
        original = {
            part: native_document(raw, schemas[part]) for part, raw in existing.items()
        }
        changed = {
            "base": base != original["base"],
            "group": group != original["group"],
        }
        if selected["kind"] != "reuse" and not any(changed.values()):
            # Binding-only revisions need a new native mapping identity.
            changed["base"] = True
        has_bootstrap = any(
            cap["signature"] == BOOTSTRAP_SIGNATURE_V3
            for row in binding["nodes"]["base"].values()
            for cap in row["capabilities"]
        )
        group_only = changed["group"] and not changed["base"]
        derived = any(changed.values()) and not has_bootstrap
        if derived:
            base, binding = add_pair_bootstrap(base, binding)
            changed["base"] = True
        if any(changed.values()):
            used = reserved_pair_versions(repository, roots)
            for part, document in (("base", base), ("group", group)):
                if changed[part]:
                    allocate_pair_identity(
                        used,
                        part,
                        document,
                        binding["family"],
                        fresh=part == "base"
                        and derived
                        and (
                            group_only
                            or not original["base"]["id"].startswith("aquarium-adapt-")
                        ),
                    )
        local = _ignored_local(
            repository,
            write_root,
            "pending",
            local_name=".candidates",
            generation=3,
            workspace_kind=effective_workspace_kind,
        )
        staging = ".prepare-" + uuid.uuid4().hex
        with directory(repository, local) as parent:
            os.mkdir(staging, 0o700, dir_fd=parent)
            stage = local / staging
            with directory(repository, stage) as descriptor:
                try:
                    for part, document in (("base", base), ("group", group)):
                        filename = files[part]
                        raw = (
                            yaml.dump(
                                document,
                                Dumper=ProcedureDumper,
                                sort_keys=False,
                                allow_unicode=True,
                                width=float("inf"),
                            ).encode()
                            if changed[part]
                            else existing[part]
                        )
                        write_new(descriptor, filename, raw)
                        if changed[part]:
                            formatted = client.author_v3(
                                stage / filename, "format", schema=schemas[part]
                            )
                            verify_directory(repository, stage, descriptor)
                            os.unlink(filename, dir_fd=descriptor)
                            write_new(
                                descriptor, filename, formatted["document"].encode()
                            )
                            for verb, flags in (
                                ("format", ("--check",)),
                                ("validate", ()),
                                ("vet", ()),
                                ("lint", ("--warnings-as-errors",)),
                            ):
                                result = client.author_v3(
                                    stage / filename, verb, *flags, schema=schemas[part]
                                )
                                if result["digest"] != formatted["digest"]:
                                    raise BundleError(
                                        "source-drift", "Formatter and checks disagree"
                                    )
                    checked = client.preview_pair(
                        stage / files["base"], stage / files["group"]
                    )
                    documents = {}
                    for part, filename in files.items():
                        raw = read_regular(repository, stage / filename)
                        member = checked[part]
                        if sha256(raw) != member["source_sha256"]:
                            raise BundleError(
                                "source-drift", "Checked pair bytes changed"
                            )
                        documents[part] = native_document(raw, schemas[part])
                        native_id, version, digest = member["key"]
                        key = {
                            "id": native_id,
                            "version": version,
                            "digest": digest,
                            "source_sha256": member["source_sha256"],
                        }
                        if not changed[part] and key != binding[part]:
                            raise BundleError(
                                "source-drift", "Reused member identity differs"
                            )
                        binding[part] = key
                    structural = qualify(
                        documents["base"],
                        binding,
                        group=documents["group"],
                        normalized_pair=(
                            checked["base"]["document"],
                            checked["group"]["document"],
                        ),
                        context=assignment["target"].get("qualification_context"),
                    )
                    if structural["status"] != "compatible" and not all(
                        row["property"] == "operation-proof"
                        for row in structural["issues"]
                    ):
                        raise BundleError(
                            structural["status"],
                            "Prepared pair proof failed",
                            structural,
                        )
                    bundle_id = definition_id(binding)
                    output = local / bundle_id
                    _ignored_local(
                        repository,
                        write_root,
                        bundle_id,
                        local_name=".candidates",
                        generation=3,
                        workspace_kind=effective_workspace_kind,
                    )
                    write_new(descriptor, "binding.json", canonical_json(binding))
                    os.fsync(descriptor)
                    recheck()
                    verify_worktree()
                    verify_directory(repository, local, parent)
                    verify_directory(repository, stage, descriptor)
                    try:
                        _rename_exclusive(parent, staging, bundle_id)
                    except FileExistsError:
                        prior = verified_bundle(repository, output, generation=3)
                        if prior["binding"] != binding:
                            raise BundleError(
                                "publication-conflict",
                                "Existing pair candidate differs",
                            )
                    os.fsync(parent)
                    if effective_workspace_kind == "directory":
                        check_directory_bundle_permissions(
                            repository, output, generation=3
                        )
                    else:
                        local_status(repository, output, generation=3)
                    verified_bundle(repository, output, generation=3)
                finally:
                    cleanup_owned(
                        parent, staging, descriptor, sys.exc_info()[1], generation=3
                    )
    prepared = copy.deepcopy(assignment)
    prepared["target"]["prepared_definition"] = {
        "kind": selected["kind"],
        "reason": selected["reason"],
        "generation": 3,
        "bundle_id": bundle_id,
        "base": binding["base"],
        "group": binding["group"],
        "path": str(output),
        "source_path": str(output / "procedure.yaml"),
        "group_path": str(output / "group.yaml"),
        "binding_path": str(output / "binding.json"),
        "coverage_plan": selected["coverage_plan"],
        "assessment": structural,
        "adoption": "not-performed",
        **(
            {"prior_suitability": entry["prior_suitability"]}
            if "prior_suitability" in entry
            else {}
        ),
    }
    return {
        "status": "prepared",
        "assignment": prepared,
        "binding": binding,
        "considered": selected["considered"],
        "qualification": structural,
        "activation": "unchanged-handlers",
    }


def prepare(
    repository,
    assignment,
    *,
    client=None,
    bootstrap=False,
    opt_out=False,
    generation=3,
    workspace_kind=None,
):
    from adaptive_entrypoint import EntryPointError, branch, generation_for

    target = assignment.get("target", {}) if isinstance(assignment, dict) else {}
    plan = target.get("procedure_plan", {}) if isinstance(target, dict) else {}
    entrypoint = plan.get("entrypoint") if isinstance(plan, dict) else None
    try:
        skipped = branch(repository, entrypoint, opt_out=opt_out)
    except EntryPointError as error:
        raise BundleError(error.code, str(error)) from error
    if skipped is not None:
        return skipped
    repository = Path(repository).expanduser().resolve()
    generation_for(generation, plan.get("generation"))
    return prepare_pair(repository, assignment, client, workspace_kind=workspace_kind)
