---
name: task-implement
description: "Implement the approved plan for one named roadmap task. Use when $aquarium:task-handler delegates implementation or when the user explicitly invokes $aquarium:task-implement to resume that phase with an approved plan and exact task identity."
disable-model-invocation: true
---

# Task Implement

Under an ordinary `task-handler`, follow [Task orchestration](../../references/task-orchestration.md). Return the node-specific `aquarium.executor-handoff/v3` with exact target, original requirements, actual results, available public handles, performed and omitted checks, authority and gaps. The Coordinator owns Podway records and Decisions; the independent Evaluator assesses coherent delivery phases. Admitted formal snapshots retain their original v1 contract. Direct invocation keeps this phase's existing authority.

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Implement only the approved plan for the task established by `$aquarium:task-handler`. On the v3 path, take the current Task Group `implement` handoff from the activated `record-plan` Anchor evidence, including the exact approved scope and current role assignments. Verify the selected attempt and Writer grant before editing. When invoked directly, require the repository, roadmap path, task ID, and explicit plan approval; stop if the plan or current task-owned boundary cannot be reconstructed safely.

## Re-establish the Baseline

Before editing, re-read applicable instructions, the task entry, approved plan, current Git state, and affected architecture. Report material drift that invalidates the plan instead of silently redesigning it.

## Implement the Approved Scope

Follow [artifact cleanup](../../references/artifact-cleanup.md) for disposable
build and focused-check outputs. Clean after their last consumer and return
retained paths with their reason, next owner and retention end condition, plus
any cleanup failure. Preserve outputs still needed by verification or review.

Implement the smallest maintainable change that satisfies the approved requirements:

- follow local architecture, naming, error, data, and dependency patterns;
- avoid speculative configuration, extensibility, compatibility layers, and unrelated cleanup;
- remove imports, variables, helpers, and branches made unused by the task;
- preserve all pre-existing staged, unstaged, and untracked work;
- add a focused reproducer before a bug fix when practical;
- verify each meaningful increment with the narrowest authoritative check.

Apply the three-part **Caller-Safe & Post-Pass Stop Rule** ([workflow-roles.md](../../references/workflow-roles.md#scope-ceiling-and-stop-rules), [gaori-integration.md](../../references/gaori-integration.md#caller-safe--post-pass-stop-rule)):

1. *Mandatory caller and regression check:* inspect real callers of modified symbols or contracts and run affected existing regression checks.
2. *No duplicate invariant defense or scope creep:* never add internal `try/catch`, null checks, or re-parsers/schema validation for invariants already guaranteed by static types, callers, version pins, or outer gates; never create unrequested helpers or tangential test suites.
3. *Immediate post-pass stop:* once required checks exit `0` (`status == "passed"`) on the exact candidate tree/SHA (or staged index) and environment, stop and return immediately—never re-run passing suites `"just to be sure"` when zero relevant bytes changed.

Continue diagnosing task-caused failures until the focused implementation is sound or a real authority or environment blocker appears. Do not stage, update lifecycle documentation, invoke Mulgae, commit, or publish in this phase.

Return the implemented requirements, task-owned paths, focused commands and exit codes, remaining verification work, and blockers to the coordinator.
