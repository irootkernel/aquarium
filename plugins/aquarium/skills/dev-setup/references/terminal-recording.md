# Bundle Intake, Terminal Status Attempts, Recording, and Reporting

Read this reference before creating an `aquarium-production-status-attempt/v1`, handling `dev-setup-bundle` or continuation intake, submitting `aquarium-production-status-record/v1`, or formatting the final setup report.

## Prepare the Status Attempt

Before preparing any terminal attempt, require the scoped global inspector to report `aquarium-status` as `current`. A missing, outdated, or broken runtime is a `$aquarium:dev-setup-global` continuation with its own proposal and approval; an unsafe or unknown launcher is a blocker. Do not begin repository mutation until the current runtime can read the predecessor row revision.

After canonical Git identity and full or scoped component intent are fixed, use the canonical Git root's final NFC-normalized path component as the project label. General setup without an explicit component limit is full; every explicit component request or continuation is scoped to its sorted unique component names, including `agents-guidance` when guidance is selected. Then create one `aquarium-production-status-attempt/v1` immediately before the first approved persistent setup mutation. Terminal no-op recording is also a persistent action. Before creating its attempt or writing its record, show the concrete scoped settlement and bundled recorder command, disclose the ledger and language-observation effects, and obtain approval covering that recording. Carry forward existing approval when it covers the recording; setup intent, component scope, or approval for another attempt does not accept an unseen record. Re-read the current row revision through `aquarium-status show --format json` after approval; a missing row uses revision 0. A bundle-supplied attempt replaces local creation and must be preserved byte-for-byte; use recording authority from its approved handoff when that authority covers the action. Diagnosis, Plan Mode, and work stopped before execution approval do not create an attempt.

Herdr readiness diagnosis creates no terminal attempt. For an approved migration write, record managed Procedure changes under `podway` and root guidance changes under `agents-guidance`, combining those components when both are selected. Do not invent a `herdr` component in the recorder's closed vocabulary. Native Herdr host setup and successor session lifecycle remain with their upstream tool and owning workflow handler.

## Bundle and Continuation Intake

A `dev-setup-bundle` handoff must name the requesting skill, manifest digest, target index, canonical Git root, effective tools, effective `global_mcp` and `local_mcp` lists, `sorage_project_slug` (or null), `mulgae_artist` boolean, and repository-guidance policy. When guidance is proposed, it must also supply the separately resolved requested working directory. Verify that directory still belongs to the canonical Git root and use it as the starting point for Claude loading-blocker checks. If it is missing or mismatched, stop guidance work for that target without substituting the root; continue independent components. Accept the full effective tool list only as target intent: process repository components and guidance here, while the bundle owner sends the global union once to `$aquarium:dev-setup-global`.

Reject unsupported tools, malformed or conflicting MCP scope lists, invalid Sorage slugs or artist values, or any request to read the manifest. Preserve per-target partial failure and return `ready`, `partial`, `failed`, `declined`, or `skipped` with an exact resumption request.

## Record Terminal Setup

The recording requirement does not authorize the write. Keep a terminal no-op settlement pending until approval covers its record; create no attempt while waiting for that approval.

For every attempt created here or supplied by the bundle, submit exactly one `aquarium-production-status-record/v1` after the target reaches `ready`, `partial`, `failed`, or `declined`. Populate completion time and only settled `sanho` component observations. Preserve historical `aquarium_dev` records; do not manufacture a new channel observation or infer host detachment. Run the current bundled recorder through the verified `aquarium-status` dependency runtime so the recorded Aquarium version belongs to this plugin, not a stale PATH payload. Use `python3 <plugin-root>/tools/aquarium-status/install.py run-bundled --source <plugin-root>/tools/aquarium-status record` with the closed document on standard input; do not import a cache path into the current agent process.

The recorder observes Go, Rust, Python, TypeScript, and Dart declarations from the target repository during a new accepted record. Its v2 receipt reports `language_status` separately. An unavailable language scan preserves any previous observation and does not turn a successful setup record into a failed recording. An exact record replay does not repeat the scan.

Return `aquarium-production-status-recording-result/v1` with exactly `schema`, `status`, `attempt_id`, `receipt`, `retry_request`, and `problem_code`. Preserve setup success if recording fails: return `failed`, the exact original record document as `retry_request`, a closed problem code, and make the enclosing setup result `partial`. A retry submits only that identical document to `record`; it must not re-enter or repeat setup. If canonical identity was unavailable, return `not_recordable` with a null attempt ID and do not write a row. Use the exact fields, nullability rules, and closed problem codes in the [production-status specification](../../../references/production-status.md).

## Report

Lead the user-facing report with the setup goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, then provide the required workflow evidence below; keep `change-origin` and closed JSON result schemas unchanged.

When approved repository files changed, include their verified `change-origin` in the workflow result for a later separately authorized commit. Preserve an inherited coordinator owner when applicable. Report the origin separately from native receipts and closed JSON result schemas; it grants no staging or commit authority.

Report selected and out-of-scope repository components, diagnostic evidence, proposed or completed repository changes, deferred side-effectful diagnostics, global continuation gaps, status-recording result or exact record-only retry, verification, preserved worktree state, and whether staging, commit, or publication occurred. Do not report a global component as current or exact-upstream-verified; that claim belongs to `$aquarium:dev-setup-global`.
