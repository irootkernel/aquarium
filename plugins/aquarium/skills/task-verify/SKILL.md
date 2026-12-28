---
name: task-verify
description: "Verify evidence for one implemented roadmap task. Use when $aquarium:task-handler delegates verification or when the user explicitly invokes $aquarium:task-verify to resume that phase with an implemented task diff and exact task identity."
disable-model-invocation: true
---

# Task Verify

Under an ordinary `task-handler`, follow [Task orchestration](../../references/task-orchestration.md). Return the node-specific `aquarium.executor-handoff/v3` with exact target, original requirements, actual results, available public handles, performed and omitted checks, authority and gaps. The Coordinator owns Podway records and Decisions; the independent Evaluator assesses coherent delivery phases. Admitted formal snapshots retain their original v1 contract. Direct invocation keeps this phase's existing authority.

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Verify the implemented task established by `$aquarium:task-handler`. When invoked directly, require the repository, roadmap path, task ID, approved requirements, and exact task-owned diff. Read [evidence-residency.md](../../references/evidence-residency.md) before consuming or returning runtime evidence.

## Build the Requirement-to-Test Matrix

When root `TESTING.md` registers `aquarium-test-contract/v2`, read it with root `Makefile` and tracked `.gaori/tester.yaml` (`version: 2`). Execute everyday verification via mandatory outer-layer `$use-gaori` (`prepare`, `unit`, `int`, `e2e`, `e2e-system`/`e2e-ui`, and `base`; run `deploy` only when the task modifies deploy/compat suites; never invoke `gaori` inside `Makefile` recipes), failing closed if `$use-gaori` is unavailable on a `v2` repo and routing to `$aquarium:dev-setup-global`, except as allowed by [gaori-integration.md](../../references/gaori-integration.md). Reject stale or unapproved waivers, and keep any required stage that did not run as an evidence gap. On unmigrated `aquarium-test-contract/v1` repositories, retain direct `make test` fallback while emitting a `v1 -> v2 migration required ($aquarium:test-setup)` warning. A disagreement between `TESTING.md` and the executable handlers is a contract defect; do not choose whichever command is easier to run. An unenrolled repository retains its established local test authority and is not enrolled implicitly during task verification.

Build a requirement-to-test matrix from the roadmap rather than assuming fixed test folders. Consider only applicable layers:

- formatting, linting, static analysis, type checking, architecture rules, and builds;
- unit, component, widget, or module tests;
- integration, contract, protocol, persistence, and migration tests;
- end-to-end, system, smoke, device, browser, or live-service tests;
- security, concurrency, recovery, performance, and regression checks.

Execute existing and task-implemented checks mapped to the approved requirement-to-test matrix to prove requirement passage. Add only the minimal direct regression check—or return an explicit `evidence gap` / rework handoff—when an approved mandatory requirement genuinely lacks verification proof. Do not create unrequested test suites or a test layer the project does not use merely to satisfy a label; record inapplicable layers with evidence.

## Account for Existing Evidence

Before running a check, account for current user-run evidence:

- When the user explicitly confirms that an exact command or equivalent applicable test passed against the current task diff, record it as user-run evidence and do not rerun the same check merely to duplicate it.
- Ask whether the evidence covers the current diff when its revision or scope is unclear.
- Any affected task-owned change after that run makes the evidence stale.
- Repository-mandated agent checks, uncovered requirements, and checks needed to diagnose task-caused failures still run normally.

## Run Checks in Order

Read [artifact cleanup](../../references/artifact-cleanup.md) before producing
check outputs. Reuse applicable builds, clean disposable outputs after the last
consumer, and return cleanup results and justified retention separately from
command exits. Unresolved cleanup remains a workflow gap even when checks pass.

Run focused checks first, then repository-required broader gates. Treat the underlying process exit status as authoritative when Gaori or another evidence-compression wrapper is used. If an applicable E2E gate cannot run under repository policy or the current environment, request or accept explicit user-run evidence and keep the phase incomplete until it exists. Stop and escalate to the coordinator when a required gate is permanently blocked by repository policy, environment, or authority; never substitute a narrower check for it.

When a selected check uses Gaori, read [gaori-integration.md](../../references/gaori-integration.md). The agent that performs the check must load and follow the installed `$use-gaori` skill before selecting a transport or starting work. Supply the exact repository-owned command and current target. Preserve an existing invocation across continuation and consume its terminal result through the shared contract.

When the target repository's verification policy routes a selected check to installed or shared-VM execution, follow [Haepari workflow verification routing](../../references/haepari-integration.md#workflow-verification-routing) for outer occupancy, original-Job reconnect, independent outer cleanup, and direct-versus-managed evidence limits. Local-only checks stay on their native route.

Return command results, evidence quality, and verification acceptance separately. Apply the shared prerequisite routing and optional direct-command fallback without recreating the native execution procedure here.

Apply the three-part **Caller-Safe & Post-Pass Stop Rule** ([workflow-roles.md](../../references/workflow-roles.md#scope-ceiling-and-stop-rules), [gaori-integration.md](../../references/gaori-integration.md#caller-safe--post-pass-stop-rule)):

1. *Mandatory caller and regression check:* verify real callers of modified symbols or contracts are inspected and run affected existing regression checks.
2. *No duplicate invariant defense or scope creep:* never add or demand internal `try/catch`, null checks, or re-parsers/schema validation for invariants already guaranteed by static types, callers, version pins, or outer gates; never create unrequested helpers or tangential test suites.
3. *Immediate post-pass stop:* once required checks exit `0` (`status == "passed"`) on the exact candidate tree/SHA (or staged index) and environment—preserving `summary_json` redacted `command_argv` verification on ad-hoc Gaori runs—stop and return immediately; never re-run passing suites `"just to be sure"` when zero relevant bytes changed.

Do not stage, update lifecycle documentation, invoke Mulgae, commit, or publish in this phase.

Return the matrix, agent-run and user-run commands, exit codes, Gaori evidence metadata when applicable, skipped layers, task-caused failures, pre-existing failures, and unresolved evidence gaps to the coordinator.
