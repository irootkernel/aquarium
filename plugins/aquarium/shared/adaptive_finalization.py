"""Recover original work sources through approved finalization changes."""

import copy
import json
import os
import stat
from hashlib import file_digest
from hashlib import new as hash_object
from pathlib import Path

from adaptive_bundles import BundleError, contained, git, read_regular, sha256
from adaptive_definitions import canonical_json, definition_id
from adaptive_design import approved_targets, current_targets
from adaptive_preparation import object_rows, object_value, read_basis, requirements


def identity(value):
    """Ordinary target maps may render the same SHA-256 with or without its prefix."""
    if isinstance(value, str) and len(value) == 64:
        return "sha256:" + value
    return value


def same_work(repository, expected, actual):
    actual = object_value(actual, "Current ordinary work")
    if (
        actual.get("repository") not in (None, "unknown")
        and (
            not isinstance(actual["repository"], str)
            or Path(actual["repository"]).expanduser().resolve() != repository
        )
        or any(
            (None if actual.get(key) == "none" else actual.get(key))
            != (None if expected[key] == "none" else expected[key])
            for key in ("epic", "task")
            if key in expected
        )
    ):
        raise BundleError("reassessment-required", "Finalization work identity differs")


def finalization_observation(client, observation):
    status = client.read(
        ["status", "--verbose"], "session.status", {"podway.status-result/v5"}
    )
    initial = observation["status"]
    if (
        not isinstance(status, dict)
        or not isinstance(status.get("procedure"), dict)
        or not isinstance(status.get("current_trace_history"), dict)
        or not isinstance(status["current_trace_history"].get("entries"), list)
    ):
        raise BundleError(
            "unsupported-runtime", "Native finalization status is unavailable"
        )
    if (
        status.get("session") != initial["session"]
        or status.get("current") != initial.get("current")
        or status.get("goal_revision") != initial.get("goal_revision")
        or tuple(status["procedure"].get(key) for key in ("id", "version", "digest"))
        != tuple(initial["procedure"].get(key) for key in ("id", "version", "digest"))
    ):
        raise BundleError(
            "reassessment-required", "Native session changed during recovery"
        )
    return {**observation, "status": status}


def current_attempt(observation):
    """Pending work needs current native placement/attempt facts, never its future report."""
    status = observation["status"]
    guidance = object_value(observation.get("guidance"), "Current native guidance")
    node = object_value(guidance.get("node"), "Current native guidance node").get(
        "graph_node_id"
    )
    if not isinstance(node, str) or not node:
        raise BundleError(
            "unsupported-runtime", "Current native placement is unavailable"
        )
    current = status.get("current")
    if current is None:
        raise BundleError("not-established", "Current native attempt is absent")
    current = object_value(current, "Current native placement")
    if (
        object_value(current.get("node"), "Current native node").get("graph_node_id")
        != node
    ):
        raise BundleError("reassessment-required", "Current native placement changed")
    attempt = current.get("attempt")
    if attempt is None:
        raise BundleError("not-established", "Current native attempt is absent")
    attempt = object_value(attempt, "Current native attempt")
    identifier = attempt.get("attempt_id")
    if not isinstance(identifier, str) or not identifier:
        raise BundleError(
            "unsupported-runtime", "Current native attempt is unavailable"
        )
    entries = status["current_trace_history"]["entries"]
    if not any(
        isinstance(entry, dict)
        and entry.get("graph_node_id") == node
        and entry.get("attempt_id") == identifier
        and (
            "attempt_number" not in attempt
            or entry.get("attempt_number") == attempt["attempt_number"]
        )
        and entry.get("goal_revision") == status["goal_revision"]
        and entry.get("validity") == "valid"
        and entry.get("lifecycle") in {"active", "completed"}
        for entry in entries
    ):
        raise BundleError(
            "not-established", "Current native attempt is absent or invalidated"
        )


def approved_sources(
    repository, assignment, recovery, observation, *, continuation=False
):
    """Keep original extraction intact through approved changes or deletion."""
    recovery = object_value(recovery, "Approved source recovery")
    status = observation["status"]
    lifecycles = {"running"} if continuation else {"running", "completed", "cancelled"}
    if status["session"]["lifecycle"] not in lifecycles:
        raise BundleError(
            "invalid-input", "Source retirement is not pre-start recovery"
        )
    checkpoint = object_value(recovery.get("checkpoint"), "Finalization checkpoint")
    same_work(repository, assignment["work"], checkpoint.get("work"))
    # Ordinary v3 separates public workflow context from native agent metadata.
    # Older local captures put the public status in native; retain those only
    # when no canonical procedure field was declared.
    context_field = "procedure" if "procedure" in checkpoint else "native"
    native = object_value(checkpoint.get(context_field), "Checkpoint Procedure context")
    if context_field == "procedure" and "native" in native:
        # Existing mapped dispatches wrap the same public status in procedure.native.
        native = object_value(native["native"], "Checkpoint dispatched native context")
    native_procedure = object_value(native.get("procedure"), "Checkpoint procedure")
    if (
        checkpoint.get("schema") != "aquarium.orchestration-checkpoint/v3"
        or native.get("session") != status["session"]
        or type(status.get("goal_revision")) is not int
        or native.get("goal_revision") != status.get("goal_revision")
        or ("current" in native and native["current"] != status.get("current"))
        or tuple(native_procedure.get(key) for key in ("id", "version", "digest"))
        != tuple(status["procedure"].get(key) for key in ("id", "version", "digest"))
    ):
        raise BundleError(
            "reassessment-required", "Finalization checkpoint is not current"
        )
    if continuation:
        current_attempt(observation)
    if "work" in recovery:
        same_work(repository, assignment["work"], recovery["work"])
    return _approved_original_reader(
        repository, assignment, {**recovery, "work": checkpoint["work"]}
    )


def approved_original_sources(repository, assignment, recovery):
    """Verify ordinary approved postimages and recover the exact original bytes."""
    source_reader, context = _approved_original_reader(repository, assignment, recovery)
    prepared = (
        assignment["target"]
        .get("prepared_definition", {})
        .get("coverage_plan", {})
        .get("criteria")
    )
    if (
        prepared is not None
        and requirements(
            repository, assignment, verify_sources=False, source_reader=source_reader
        )
        != prepared
    ):
        raise BundleError(
            "reassessment-required",
            "Current extracted original requirements differ from the approved basis",
        )
    return source_reader, context


def _approved_original_reader(repository, assignment, recovery):
    """Keep source and approval checks separate from prepared-basis consumption."""
    recovery = object_value(recovery, "Approved source recovery")
    same_work(repository, assignment["work"], recovery.get("work"))
    family = assignment["target"]["procedure_plan"]["family"]
    approval_sources = (
        ("user",) if family in {"design", "diagnosis"} else ("user", "epic-delegation")
    )
    if "changes" in recovery:
        if "proposal" in recovery or "approval" in recovery:
            raise BundleError(
                "invalid-input", "Use one approval or its ordered change history"
            )
        changes = object_rows(recovery["changes"], "Approved source changes")
        if not changes:
            raise BundleError("invalid-input", "Approved source changes are empty")
    else:
        changes = [
            {"proposal": recovery.get("proposal"), "approval": recovery.get("approval")}
        ]
    first_targets, targets = {}, {}
    for index, change in enumerate(changes):
        if "document_write" in change:
            from adaptive_design import scoped_targets

            if (
                family != "design"
                or assignment["target"]["procedure_plan"]["entrypoint"] != "new-feature"
            ):
                raise BundleError(
                    "incompatible",
                    "Source recovery needs its original feature write grant",
                )
            approved = scoped_targets(
                assignment["work"],
                change.get("targets"),
                change["document_write"],
                changes=changes[:index],
            )
        else:
            approved = approved_targets(
                change.get("proposal"),
                change.get("approval"),
                approval_sources=approval_sources,
            )
        if approved["status"] != "approved":
            raise BundleError(
                approved["status"],
                "Source change lacks its exact actual approval",
                approved,
            )
        for path, images in approved["targets"].items():
            if path in targets and images["before"] != targets[path]["after"]:
                raise BundleError(
                    "not-established", "Approved source changes are not continuous"
                )
            first_targets.setdefault(path, images)
            targets[path] = images
    applied = current_targets(repository, targets, applied=True)
    if applied["status"] != "verified-applied":
        raise BundleError(
            applied["status"],
            "Approved finalization postimages are not current",
            applied,
        )
    rows = object_rows(recovery.get("sources"), "Affected original sources")
    references = {row["path"]: row for row in assignment["work"]["requirement_sources"]}
    recovered = {}
    readable = []
    for row in rows:
        path = row.get("path")
        if not isinstance(path, str):
            raise BundleError("invalid-input", "Retired source path must be a string")
        original = references.get(path)
        images = targets.get(path)
        if (
            original is None
            or path in recovered
            or images is None
            or first_targets[path]["before"] != original["sha256"]
            or ("sha256" in row and row["sha256"] != original["sha256"])
            or ("applied" in row and row["applied"] != images)
        ):
            raise BundleError(
                "not-established",
                "Affected source lacks its original approved before-image",
            )
        if row.get("capture") is not None:
            if not isinstance(row["capture"], str) or not row["capture"]:
                raise BundleError(
                    "invalid-input", "Retained capture needs its existing path"
                )
            raw = read_regular(repository, Path(row["capture"]))
        else:
            commit = row.get("commit")
            if (
                not isinstance(commit, str)
                or len(commit) not in {40, 64}
                or any(char not in "0123456789abcdef" for char in commit)
                or Path(path).is_absolute()
                or ".." in Path(path).parts
            ):
                raise BundleError(
                    "invalid-input",
                    "Recovery needs an exact capture or immutable commit",
                )
            verified = git(
                repository,
                "--no-replace-objects",
                "rev-parse",
                "--quiet",
                "--verify",
                commit + "^{commit}",
            )
            if verified.returncode or verified.stdout.decode().strip() != commit:
                raise BundleError(
                    "not-established", "Original immutable commit is unavailable"
                )
            blob = git(
                repository,
                "--no-replace-objects",
                "rev-parse",
                "--quiet",
                "--verify",
                commit + ":" + path,
            )
            if blob.returncode or not blob.stdout.strip():
                raise BundleError(
                    "not-established", "Original immutable source is unavailable"
                )
            blob_id = blob.stdout.decode().strip()
            kind = git(
                repository, "--no-replace-objects", "cat-file", "-t", blob_id
            ).stdout.strip()
            if kind != b"blob":
                raise BundleError(
                    "not-established", "Original immutable source is not a blob"
                )
            raw = git(
                repository, "--no-replace-objects", "cat-file", "blob", blob_id
            ).stdout
        if sha256(raw) != original["sha256"]:
            raise BundleError(
                "source-drift", "Retained original source differs from approved bytes"
            )
        recovered[path] = raw
        readable.append(
            {
                "path": path,
                "sha256": original["sha256"],
                **(
                    {"capture": row["capture"]}
                    if row.get("capture") is not None
                    else {"commit": row["commit"]}
                ),
                "applied": copy.deepcopy(images),
            }
        )
    if not recovered:
        raise BundleError(
            "invalid-input", "No approved affected original source was supplied"
        )
    prepared = (
        assignment["target"]
        .get("prepared_definition", {})
        .get("coverage_plan", {})
        .get("criteria")
    )

    def source_reader(reference):
        if reference["path"] in recovered:
            return recovered[reference["path"]]
        if prepared is None:
            return read_basis(repository, reference)
        return read_regular(repository, Path(reference["path"]))

    if prepared is None:
        requirements(
            repository, assignment, verify_sources=False, source_reader=source_reader
        )

    context = {"sources": readable, "work": copy.deepcopy(assignment["work"])}
    if "changes" in recovery:
        context.update(changes=copy.deepcopy(changes), targets=copy.deepcopy(targets))
    else:
        context.update(
            proposal=copy.deepcopy(recovery["proposal"]),
            approval_source=recovery["approval"]["source"],
            approval=copy.deepcopy(recovery["approval"]),
        )
    return source_reader, context


def finalization_sources(repository, assignment, recovery, observation):
    """Settled finalization additionally needs the actual current affected assessment."""
    source_reader, context = approved_sources(
        repository, assignment, recovery, observation
    )
    status = observation["status"]
    targets = (
        context["targets"] if "changes" in recovery else recovery["proposal"]["targets"]
    )
    reference = object_value(
        recovery.get("assessment"), "Affected assessment reference"
    )
    if not all(
        isinstance(reference.get(key), str) and reference[key]
        for key in ("path", "sha256")
    ):
        raise BundleError(
            "invalid-input", "Assessment reference needs its path and SHA-256"
        )
    # This is the existing ordinary report, never a replacement pre-start report.
    report = object_value(
        json.loads(read_basis(repository, reference)), "Affected assessment"
    )
    same_work(repository, assignment["work"], report.get("work"))
    target = object_value(report.get("target"), "Affected assessment target")
    files = object_value(target.get("files", {}), "Affected assessment files")
    checkpoint_result = report.get("checkpoint_result")
    if checkpoint_result is None:
        checkpoint_result = report.get("verdict")
    if (
        report.get("schema") != "aquarium.evaluator-assessment/v3"
        or checkpoint_result != "pass"
        or not report.get("criteria")
        or not report.get("evidence")
    ):
        raise BundleError(
            "not-established", "Current affected ordinary assessment is missing"
        )
    # Only approved affected postimages are mechanically checked here. Other
    # candidate/check-input applicability remains the ordinary Coordinator/Evaluator
    # contract; this helper does not introduce another report/freshness engine.
    deleted = object_value(
        target.get("deleted_before", {}), "Assessment deleted targets"
    )
    for path, images in targets.items():
        expected = images["after"]
        if expected is None:
            if identity(deleted.get(path)) != images["before"]:
                raise BundleError(
                    "not-established", "Assessment does not cover approved deletion"
                )
        elif identity(files.get(path)) != expected:
            raise BundleError(
                "not-established", "Assessment does not cover approved postimage"
            )
    evidence = object_value(
        recovery.get("selected_evidence"), "Selected native evidence"
    )
    value = object_value(evidence.get("result"), "Selected native evidence result")
    source = object_value(value.get("source"), "Selected native producer")
    consumer = object_value(value.get("consumer"), "Selected native consumer")
    workspace = object_value(evidence.get("workspace"), "Selected evidence workspace")
    procedure = object_value(
        report.get("procedure") or {}, "Affected assessment procedure"
    )
    report_session = object_value(
        procedure.get("session") or {}, "Affected assessment session"
    )
    report_attempt = object_value(
        procedure.get("attempt") or {}, "Affected assessment attempt"
    )
    page = object_value(value.get("page"), "Selected native page")
    data = object_value(page.get("data"), "Selected native artifact")
    item = object_value(value.get("item"), "Selected native item")
    location = data.get("location")
    if not isinstance(location, str) or not location:
        raise BundleError("invalid-input", "Selected artifact needs its existing path")
    if (
        evidence.get("schema") != "podway.output/v4"
        or not isinstance(workspace.get("root"), str)
        or Path(workspace["root"]).resolve() != repository
        or any(
            declared not in (None, "unknown") and declared != actual
            for declared, actual in (
                (report_session.get("id"), status["session"]["id"]),
                (procedure.get("goal_revision"), status["goal_revision"]),
                (procedure.get("node"), source.get("graph_node_id")),
                (report_attempt.get("attempt_id"), source.get("attempt_id")),
                (report_attempt.get("attempt_number"), source.get("attempt_number")),
            )
        )
        or value.get("schema") != "podway.evidence-read-result/v1"
        or item.get("type") != "artifact"
        or value.get("truncated") is not False
        or not isinstance(source.get("attempt_id"), str)
        or not source["attempt_id"]
        or data.get("sha256_digest") != reference.get("sha256")
        or data.get("location_type") != "path"
        or contained(repository, Path(location))
        != contained(repository, Path(reference["path"]))
    ):
        raise BundleError(
            "not-established", "Current selected native assessment is not established"
        )
    history = object_value(status.get("current_trace_history"), "Current native trace")
    entries = object_rows(history.get("entries"), "Current native attempts")
    for endpoint, lifecycles in (
        (source, {"completed"}),
        (consumer, {"active", "running", "completed"}),
    ):
        if not any(
            all(
                entry.get(key) == endpoint.get(key)
                for key in ("graph_node_id", "attempt_id", "attempt_number")
            )
            and entry.get("goal_revision") == status["goal_revision"]
            and entry.get("validity") == "valid"
            and entry.get("lifecycle") in lifecycles
            for entry in entries
        ):
            raise BundleError(
                "not-established", "Selected native attempt is absent or invalidated"
            )
    return source_reader, report


def selected_assessment(binding, recovery, report):
    """A native record cannot borrow an unrelated producer's Evaluator role."""
    producer = recovery["selected_evidence"]["result"]["source"]["graph_node_id"]
    if binding["nodes"].get(producer, {}).get("role") != "evaluator":
        raise BundleError(
            "not-established", "Selected report is not from a mapped Evaluator"
        )
    procedure = object_value(report.get("procedure") or {}, "Assessment procedure")
    for field, expected in (
        ("source", binding["procedure"]["source_sha256"]),
        ("binding", "sha256:" + definition_id(binding)),
    ):
        declared = object_value(procedure.get(field) or {}, "Assessment " + field).get(
            "sha256"
        )
        if declared not in (None, "unknown") and identity(declared) != expected:
            raise BundleError(
                "not-established", "Affected report definition identity differs"
            )


def scoped_finalization_observation(client, observation):
    """Corroborate v8 identity with the verbose v7 history snapshot."""
    from adaptive_native_runtime import require

    cursor = observation["cursor"]
    status = client.verbose_status(
        if_workspace_uuid=observation["workspace"], if_session_id=cursor["session"]
    )
    observed = status["observation"]
    fields = (
        "workspace",
        "workspace_sequence",
        "base",
        "cursor",
        "lifecycle",
        "goal",
        "selection",
    )
    require(
        all(observed.get(key) == observation.get(key) for key in fields),
        "Finalization observation changed",
        "stale-observation",
    )
    return status


def scoped_hardening(disposition, evidence, candidate, original):
    """Verify original ordinal-two review evidence for a selected result."""
    from adaptive_native_runtime import require

    if disposition == "none":
        require(
            evidence is None and not original,
            "Hardening evidence contradicts the selected disposition",
        )
        return
    require(
        disposition == "deferred"
        and isinstance(evidence, dict)
        and isinstance(original, dict)
        and set(original) == {"review", "authority", "deferral"},
        "Current original hardening deferral is unverified",
        "not-established",
    )
    review, authority, deferral = (
        original[key] for key in ("review", "authority", "deferral")
    )
    findings = review["original_result"].get("findings")
    require(
        review.get("provider") == "mulgae"
        and review.get("ordinal") == 2
        and review.get("candidate")
        == deferral.get("candidate")
        == authority.get("candidate")
        == candidate
        and review.get("operation")
        == deferral.get("operation")
        == authority.get("operation")
        and authority.get("source") in {"user", "coordinator"}
        and authority.get("decision") == "approved-hardening-deferral"
        and authority.get("finding_ids") == deferral.get("finding_ids")
        and isinstance(findings, list)
        and bool(findings)
        and all(
            isinstance(row, dict)
            and row.get("id")
            and row.get("status") in {"resolved", "open"}
            for row in findings
        ),
        "Hardening approval, candidate or original Mulgae finding lineage differs",
        "not-established",
    )
    open_findings = [row for row in findings if row["status"] == "open"]
    require(
        bool(open_findings)
        and all(
            row.get("severity") == "low"
            and all(
                row.get(flag, False) is False
                for flag in (
                    "completion_required",
                    "completion-required",
                    "blocking",
                    "mandatory",
                )
            )
            and not row.get("required_criteria")
            for row in open_findings
        )
        and sorted(row["id"] for row in open_findings)
        == sorted(deferral["finding_ids"]),
        "Hardening deferral does not cover the exact eligible open findings",
        "not-established",
    )


def scoped_git_images(repository, paths):
    """Read immutable Git composition and the declared target bytes."""
    from adaptive_native_runtime import require

    require(
        isinstance(paths, list) and len(set(paths)) == len(paths),
        "Invalid effect path scope",
    )
    head = git(repository, "rev-parse", "--verify", "HEAD")
    index = git(repository, "--no-optional-locks", "ls-files", "--stage", "-z")
    require(
        head.returncode == index.returncode == 0, "Git effect baseline is unavailable"
    )
    targets = {}
    for name in paths:
        require(
            isinstance(name, str)
            and name == Path(name).as_posix()
            and not Path(name).is_absolute()
            and ".." not in Path(name).parts,
            "Invalid effect path",
        )
        try:
            targets[name] = sha256(read_regular(repository, Path(name)))
        except BundleError as error:
            if error.code != "missing":
                raise
            targets[name] = None
    return {
        "head": head.stdout.decode().strip(),
        "index_digest": sha256(index.stdout),
        "targets": targets,
    }


def scoped_worktree_fingerprint(repository, paths, ticket):
    """Hash all non-target working-tree files, including ignored files and links."""
    from adaptive_native_runtime import require

    repository = Path(repository)
    # Podway's transient SQLite read-side files and this owner's own journal
    # ticket are control state. Git HEAD and index are verified separately.
    excluded = {
        *paths,
        ticket.relative_to(repository).as_posix(),
        ".podway/runtime/state.sqlite3-shm",
        ".podway/runtime/state.sqlite3-wal",
    }
    digest = hash_object("sha256")

    def fail(error):
        raise BundleError(
            "source-drift", "Cannot snapshot the complete working tree"
        ) from error

    try:
        for parent, dirs, files in os.walk(repository, onerror=fail, followlinks=False):
            parent = Path(parent)
            dirs[:] = sorted(name for name in dirs if name != ".git")
            for name in sorted(
                set(files) | {name for name in dirs if (parent / name).is_symlink()}
            ):
                file = parent / name
                relative = file.relative_to(repository).as_posix()
                if name == ".git" or relative in excluded:
                    continue
                before = file.lstat()
                if stat.S_ISLNK(before.st_mode):
                    body = sha256(os.fsencode(os.readlink(file)))
                else:
                    require(
                        stat.S_ISREG(before.st_mode),
                        "Working tree has an unsupported file",
                        "unsafe",
                    )
                    fd = os.open(
                        file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
                    )
                    with os.fdopen(fd, "rb") as stream:
                        opened = os.fstat(stream.fileno())
                        require(
                            stat.S_ISREG(opened.st_mode)
                            and os.path.samestat(opened, before),
                            "Working-tree file identity changed during snapshot",
                            "source-drift",
                        )
                        body = file_digest(stream, "sha256").hexdigest()
                after = file.lstat()
                require(
                    os.path.samestat(before, after)
                    and before.st_mtime_ns == after.st_mtime_ns
                    and before.st_ctime_ns == after.st_ctime_ns,
                    "Working-tree file changed during snapshot",
                    "source-drift",
                )
                digest.update(
                    canonical_json([os.fsencode(relative).hex(), before.st_mode, body])
                )
    except OSError as error:
        fail(error)
    return "sha256:" + digest.hexdigest()


def scoped_staged_paths(repository):
    from adaptive_native_runtime import require

    names = git(
        repository,
        "--no-optional-locks",
        "diff",
        "--cached",
        "--name-only",
        "--no-renames",
        "--no-ext-diff",
        "--no-textconv",
        "-z",
        "--",
    )
    require(names.returncode == 0, "Staged path inventory is unavailable")
    return {os.fsdecode(name) for name in names.stdout.split(b"\0") if name}


def scoped_owner_inputs(
    client, *, roots, entrypoint, qualification, expected, grant_id
):
    """Load the scoped owner's verified inputs from a public runtime qualification."""
    from adaptive_execution import scoped_execution_context, scoped_runtime_packet
    from adaptive_native_runtime import checked_observation, require

    require(client.generation == 3, "The effect owner requires explicit generation 3")
    repository = client.repository
    view = scoped_execution_context(
        repository,
        roots=roots,
        entrypoint=entrypoint,
        qualification=qualification,
        client=client,
    )
    frame = view.get("expected") or {}
    require(
        isinstance(expected, dict) and frame.get("cursor") == expected,
        "Effect owner cursor changed",
        "stale-observation",
    )
    _, packet = scoped_runtime_packet(repository, entrypoint, qualification, roots)
    workspace = frame["workspace_uuid"]
    observation = checked_observation(
        client.observe(if_workspace_uuid=workspace, if_session_id=expected["session"]),
        workspace,
        expected["session"],
    )
    grant = (packet.get("_retained_effect_grants") or {}).get(grant_id)
    require(
        isinstance(grant, dict),
        "Effect owner has no original admitted grant",
        "authority-required",
    )
    return client, observation, packet, grant


def apply_owner_effect(
    client,
    *,
    roots,
    entrypoint,
    qualification,
    expected,
    grant_id,
    kind,
    perform,
):
    """Public v3 entry point for the separate record, stage or task-commit owner."""
    from adaptive_native_runtime import require

    owners = {
        "records": (scoped_write_records, "write_records"),
        "stage": (scoped_stage, "stage"),
        "commit": (scoped_task_commit, "task_commit"),
    }
    require(kind in owners and callable(perform), "Unknown external effect owner")
    owner, callback = owners[kind]
    inputs = scoped_owner_inputs(
        client,
        roots=roots,
        entrypoint=entrypoint,
        qualification=qualification,
        expected=expected,
        grant_id=grant_id,
    )
    return owner(*inputs, expected=expected, **{callback: perform})


def scoped_run_owner(client, observation, packet, grant, *, kind, expected, perform):
    """Run the existing owner's effect only inside the checked authorization."""
    from adaptive_execution import scoped_effect_owner, scoped_reconcile_effect_owner
    from adaptive_native_runtime import require

    operation = grant.get("operation")
    require(
        isinstance(operation, str) and operation.strip(),
        "Effect owner needs its exact original operation",
    )
    with scoped_effect_owner(
        client, observation, packet, grant, kind=kind, expected=expected
    ) as preflight:
        perform()
        admitted = grant | {"preflight": preflight, "consumed_by": operation}
        receipt = scoped_owner_receipt(
            client.repository, observation, packet["effect_approval"], admitted
        )
        scoped_reconcile_effect_owner(
            client, observation, packet, admitted, receipt=receipt
        )
        return admitted, receipt


def scoped_write_records(
    client, observation, packet, grant, *, expected, write_records
):
    return scoped_run_owner(
        client,
        observation,
        packet,
        grant,
        kind="records",
        expected=expected,
        perform=write_records,
    )


def scoped_stage(client, observation, packet, grant, *, expected, stage):
    return scoped_run_owner(
        client,
        observation,
        packet,
        grant,
        kind="stage",
        expected=expected,
        perform=lambda: stage(tuple(grant["paths"])),
    )


def scoped_task_commit(client, observation, packet, grant, *, expected, task_commit):
    return scoped_run_owner(
        client,
        observation,
        packet,
        grant,
        kind="commit",
        expected=expected,
        perform=task_commit,
    )


def scoped_recover_owner(client, observation, packet, grant, *, receipt=None):
    from adaptive_execution import scoped_reconcile_effect_owner, scoped_store_lock

    ws_kwargs = (
        {"workspace_kind": "directory"}
        if getattr(client, "workspace_kind", None) == "directory"
        else {}
    )
    with scoped_store_lock(client.repository, observation["workspace"], **ws_kwargs):
        scoped_reconcile_effect_owner(
            client, observation, packet, grant, receipt=receipt
        )


def scoped_owner_receipt(repository, observation, approval, grant):
    from adaptive_native_runtime import require

    def capture(*args):
        result = git(repository, "--no-optional-locks", *args)
        require(
            result.returncode == 0,
            "Effect owner Git readback is unavailable",
            "outcome-unknown",
        )
        return result.stdout

    cursor = observation["cursor"]
    kind = grant["kind"]
    images = scoped_git_images(repository, grant["paths"])
    receipt = {
        "kind": kind,
        "cursor": cursor,
        "attempt": cursor["attempt"],
        "approval": approval,
        "candidate": grant["target"],
        "grant": grant["id"],
        "operation": grant["consumed_by"],
        "postimages": images["targets"],
        "preflight_digest": sha256(canonical_json(grant["preflight"])),
    }
    if kind == "document" and not grant["paths"]:
        receipt["no_change"] = True
    if kind == "stage":
        receipt["index_digest"] = sha256(
            capture("diff", "--cached", "--binary", "--no-ext-diff", "--no-textconv")
        )
    if kind == "commit":
        commit = images["head"]
        receipt.update(
            commit=commit,
            tree=grant["tree"],
            parent=grant["parent"],
            trailers=grant["trailers"],
            diff_digest=sha256(
                capture("diff-tree", "--no-commit-id", "-p", "--binary", "-r", commit)
            ),
            residue_digest=sha256(
                capture("-c", "core.fsmonitor=false", "status", "--porcelain=v1", "-z")
            ),
        )
    if kind in {"records", "document"}:
        require(
            grant.get("after") == images["targets"]
            and images["head"] == grant["before"]["head"]
            and images["index_digest"] == grant["before"]["index_digest"],
            "Writer result does not match the approved postimages",
            "outcome-unknown",
        )
    return receipt


def scoped_staged_tree(repository):
    """Compute the exact staged tree without invoking a Git command that writes it."""
    from adaptive_native_runtime import require

    index = git(repository, "--no-optional-locks", "ls-files", "--stage", "-z")
    algorithm = git(repository, "rev-parse", "--show-object-format")
    require(
        index.returncode == algorithm.returncode == 0,
        "Staged composition is unavailable",
    )
    name = algorithm.stdout.decode().strip()
    require(name in {"sha1", "sha256"}, "Git object format is unsupported")
    root = {}
    for row in index.stdout.rstrip(b"\0").split(b"\0") if index.stdout else ():
        metadata, path = row.split(b"\t", 1)
        mode, oid, stage = metadata.split()
        require(stage == b"0", "Unmerged Git index cannot authorize a commit")
        parts = path.split(b"/")
        tree = root
        for part in parts[:-1]:
            tree = tree.setdefault(part, {})
        tree[parts[-1]] = (mode, bytes.fromhex(oid.decode()))

    def tree_digest(tree):
        data = b""
        for key, entry in sorted(
            tree.items(),
            key=lambda row: row[0] + (b"/" if isinstance(row[1], dict) else b""),
        ):
            mode, oid = (
                (b"40000", tree_digest(entry)) if isinstance(entry, dict) else entry
            )
            data += mode + b" " + key + b"\0" + oid
        return hash_object(name, f"tree {len(data)}\0".encode() + data).digest()

    return tree_digest(root).hex()


def scoped_effect_receipt(
    repository, observation, receipt, approval, grant, *, revisions=()
):
    """Check an existing owner's effect and exact native approval without writing."""
    from adaptive_native_runtime import require

    cursor = observation["cursor"]
    current = cursor["attempt"]
    require(
        isinstance(receipt, dict)
        and isinstance(approval, dict)
        and isinstance(grant, dict)
        and (receipt.get("cursor") == cursor or receipt.get("cursor") in revisions)
        and receipt.get("attempt") == current
        and receipt.get("approval") == approval
        and approval.get("active_attempt") == current
        and receipt.get("candidate") == approval.get("candidate") == grant.get("target")
        and receipt.get("grant") == grant.get("id")
        and receipt.get("operation") == grant.get("consumed_by")
        and isinstance(grant.get("consumed_by"), str)
        and bool(grant["consumed_by"])
        and isinstance(receipt.get("postimages"), dict)
        and isinstance(grant.get("paths"), list)
        and set(receipt["postimages"]) <= set(grant["paths"]),
        "External effect is detached from the current approval, cursor or consumed grant",
        "authority-required",
    )
    preflight = grant.get("preflight")
    require(
        isinstance(preflight, dict)
        and preflight.get("cursor") in (receipt["cursor"], *revisions)
        and preflight.get("grant") == grant["id"]
        and preflight.get("approval") == sha256(canonical_json(approval))
        and preflight.get("paths") == grant["paths"]
        and receipt.get("preflight_digest") == sha256(canonical_json(preflight))
        and preflight.get("kind") == receipt.get("kind"),
        "Original pre-write verification is missing",
        "authority-required",
    )
    original_grant = {
        key: value
        for key, value in grant.items()
        if key not in {"preflight", "consumed_by", "native_approval"}
    }
    require(
        preflight.get("grant_digest") == sha256(canonical_json(original_grant)),
        "Original effect grant changed after the owner's verification",
        "authority-required",
    )
    for path, digest in receipt["postimages"].items():
        try:
            actual = sha256(read_regular(repository, Path(path)))
        except BundleError as error:
            if error.code != "missing":
                raise
            actual = None
        require(
            actual == digest,
            "External effect postimage changed",
            "source-drift",
        )
    kind = receipt.get("kind")
    require(
        kind in {"document", "records", "stage", "commit", "no-new-commit"},
        "Unknown external effect receipt",
    )
    if kind == "document":
        no_change = not grant["paths"] and current.get("node") == "document"
        require(
            (receipt.get("no_change") is True and no_change)
            or ("no_change" not in receipt and bool(grant["paths"])),
            "Document receipt does not match its write or War Room no-change scope",
            "authority-required",
        )
    if kind == "stage":
        index = git(
            repository,
            "--no-optional-locks",
            "diff",
            "--cached",
            "--binary",
            "--no-ext-diff",
            "--no-textconv",
        )
        names = git(
            repository,
            "--no-optional-locks",
            "diff",
            "--cached",
            "--name-only",
            "--no-renames",
            "-z",
        )
        require(
            not index.returncode
            and names.returncode == 0
            and set(os.fsdecode(names.stdout).rstrip("\0").split("\0")) - {""}
            <= set(grant["paths"])
            and sha256(index.stdout) == receipt.get("index_digest"),
            "Staged receipt differs",
        )
    if kind == "commit":
        commit = receipt.get("commit")
        require(
            isinstance(commit, str)
            and len(commit) in {40, 64}
            and all(c in "0123456789abcdef" for c in commit),
            "Invalid commit receipt",
        )
        observed = git(
            repository,
            "--no-replace-objects",
            "show",
            "-s",
            "--format=%T%n%P%n%B",
            commit,
        )
        require(not observed.returncode, "Commit receipt is unreadable")
        tree, parent, message = observed.stdout.decode().split("\n", 2)
        diff = git(
            repository,
            "--no-replace-objects",
            "diff-tree",
            "--no-commit-id",
            "-p",
            "--binary",
            "-r",
            commit,
        )
        names = git(
            repository,
            "--no-replace-objects",
            "diff-tree",
            "--no-commit-id",
            "--name-only",
            "--no-renames",
            "-r",
            "-z",
            parent,
            commit,
        )
        head = git(repository, "rev-parse", "--verify", "HEAD")
        actual_paths = set(os.fsdecode(names.stdout).rstrip("\0").split("\0")) - {""}
        require(
            not diff.returncode
            and names.returncode == head.returncode == 0
            and head.stdout.decode().strip() == commit
            and actual_paths
            and actual_paths <= set(grant["paths"])
            and set(receipt["postimages"]) == actual_paths
            and sha256(diff.stdout) == receipt.get("diff_digest")
            and tree == receipt.get("tree") == grant.get("tree")
            and parent
            == receipt.get("parent")
            == grant.get("parent")
            == preflight["before"]["head"],
            "Commit paths, HEAD, approved tree, parent or diff differs",
        )
        trailers = receipt.get("trailers")
        require(
            isinstance(trailers, dict)
            and set(trailers) == {"Aquarium-Workflow", "Aquarium-Epic", "Aquarium-Task"}
            and all(
                [line for line in message.splitlines() if line.startswith(key + ":")]
                == [f"{key}: {value}"]
                for key, value in trailers.items()
            ),
            "Commit attribution differs",
        )
    if "residue_digest" in receipt or kind in {"commit", "no-new-commit"}:
        residue = git(
            repository,
            "--no-optional-locks",
            "-c",
            "core.fsmonitor=false",
            "status",
            "--porcelain=v1",
            "-z",
        )
        require(
            not residue.returncode
            and sha256(residue.stdout) == receipt.get("residue_digest"),
            "Git residue differs",
        )
    return True
