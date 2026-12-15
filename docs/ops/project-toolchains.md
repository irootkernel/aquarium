# Project Setup and Toolchain Operations

Use this runbook to diagnose and recover project-local `mise` toolchain selections,
prepared test-runner refusals, and interrupted single-project `$aquarium:setup`
continuations.

## Target, Environment, and Owner

- **Target:** One canonical local Git repository using Aquarium project setup
  (`$aquarium:setup`, `$aquarium:dev-setup`, `$aquarium:test-setup`) and optional
  project-local `mise` toolchain declarations.
- **Supported environment:** Local development workstations supported by the
  installed Aquarium plugin and user-selected `mise` executable.
- **Owner:** Local repository operator owns setup approvals, `mise` trust, and
  runtime preparation; Aquarium maintainers own defects in
  [project-toolchains.md](../../plugins/aquarium/references/project-toolchains.md),
  [setup-orchestration.md](../../plugins/aquarium/references/setup-orchestration.md),
  and [test profiles](../../plugins/aquarium/skills/test-setup/references/profiles.md#runtime-and-dependency-preparation).

## Prerequisites and Authority

- Diagnosis is read-only and never installs runtimes, evaluates untrusted
  configuration, or mutates repository files.
- Missing `mise` executables route to separately approved global setup
  (`$aquarium:dev-setup-global`).
- An outdated `aquarium-status` managed runtime requires its separately approved
  update before submitting a `mise`-scoped terminal record.
- Native `mise trust`, runtime preparation, dependency installation, and
  repository configuration changes each keep separate explicit approvals.

## Read-Only Diagnosis

1. Run repository inspection (`$aquarium:dev-setup` or `$aquarium:setup` read-only
   discovery) to separate static `mise` declarations, native support constraints,
   and neutral `PATH` observations.
2. When a prepared test handler refuses an adopted `mise` runtime, distinguish a
   successful nonempty missing-runtime mapping from a failed or unrecognized
   inspection. Only a verified nonempty mapping identifies missing selections to
   prepare.
3. Never assume that disabling auto-install alone prevents `PATH` fallback; verify
   both the effective `mise` environment and the prepared-runner guard.

## Resolution and Recovery

### Untrusted `mise` Configuration

1. Resolve any inspection failure before retrying test execution.
2. If inspection reports untrusted configuration, review the exact configuration
   file and propose native `mise trust` separately under the
   [trust and reversal procedure](../../plugins/aquarium/references/project-toolchains.md#preparation-and-selection).
3. Trust permits configuration evaluation, requires its own covered approval, and
   can be reversed through an approved native `mise untrust` action for that exact
   file.

### Missing Runtimes or Dependencies

1. Prepare the exact missing runtime or project dependency through a separate
   authorized setup action rather than installing prerequisites from tests.
2. Use the verified absolute bootstrap interpreter with isolated Python invocation
   (`python3 -I -B`) and apply native no-install controls after `mise` environment
   evaluation.
3. Resolve any configuration that would re-enable implicit installation before
   adopting the test handler, then rerun the guard and the same native handler
   under the [test preparation profile](../../plugins/aquarium/skills/test-setup/references/profiles.md#runtime-and-dependency-preparation).

### Single-Project Setup Continuation and Record-Only Retry

1. Under [setup orchestration](../../plugins/aquarium/references/setup-orchestration.md),
   continue development, documentation, and testing setup independently where
   their prerequisites allow.
2. Resume a failed development-setup status recording through that child's exact
   record-only continuation (`aquarium-status record` with the returned closed
   `retry_request`); never replay repository configuration mutations or record
   from the parent `$aquarium:setup` coordinator. See
   [Production Setup Status Operations](production-status.md#recover-a-recording-failure)
   for exact retry and conflict rules.

## Success Verification

- Re-run read-only discovery (`$aquarium:dev-setup` / `$aquarium:test-setup`) to
  confirm the expected `mise` runtime selection, zero untrusted-config blockers,
  and passing prepared-runner preflight without implicit downloads.
- Verify the target native test command exits cleanly with its native output
  preserved.
- When recovering a failed development-setup status recording, confirm that
  `aquarium-status record` returns a `recorded` or exact-replay `replayed`
  receipt matching the original attempt; if it returns a stale-revision,
  changed-payload, or superseded-attempt conflict, stop and route to a fresh
  setup decision rather than editing `retry_request`
  ([production-status.md](production-status.md#recover-a-recording-failure)).

## Rollback and Escalation

- Reverse an unwanted `mise trust` grant with native `mise untrust` on the exact
  configuration path under explicit approval.
- Revert unwanted repository-local config edits via normal Git review without
  mutating unrelated dirty work.
- Escalate to an Aquarium maintainer if `inspect_tools.py` or `run_prepared.py`
  misclassifies a supported `mise` configuration, or to upstream `mise` for native
  CLI defects. Keep installed scenario verification separate under the
  [installed project-setup scenario](../../tests/vm/recipes/scenarios/project-setup.md).
