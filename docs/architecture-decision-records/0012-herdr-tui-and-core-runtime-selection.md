# ADR-0012: Select Herdr TUI or Core from verified caller context

**Status:** `Accepted`

**Recorded:** `2026-11-29`

**Acceptance scope:** The approved TASK-232 architecture record covers the
selector and handle contracts adopted in TASK-229 through TASK-231.
Installed qualification and overall Epic acceptance have separate authority.

## Context

[EPIC-049](../roadmap/archive/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad)
extends standalone review, delegated review checkpoints and explicitly profiled
Epic Squad roles to local Herdr TUI and Core. A shell can inherit stale pane
markers, and a reachable Core alias can resolve to a different daemon after
restart. Retained TUI operations need continuity across this change.

## Decision

Apply the [shared selector](../../plugins/aquarium/references/herdr-supervision.md#select-a-runtime-for-new-work)
in caller order. A TUI identity claim outside the enabled TUI context
(`HERDR_ENV=1`) is a refusal.
With `HERDR_ENV=1`, verify the caller pane and session upstream before
selection, including on an explicit Core request. A verified caller defaults
to TUI and may explicitly select Core. A genuinely external caller defaults
to Core and an explicit TUI request refuses. Stale claims, readiness gaps
and preflight identity drift hold the operation before dispatch. Recovery
uses the original binding. A seeded Repeat replacement needs current caller
verification and the original adapter and TUI session or Core identity.

For Core, pin the selected local routing context. Verify compatible methods
with a non-starting `hello` and corroborate the daemon's `core.id` and process
identity with `server.status` before dispatch and recovery. Prefer the upstream
non-starting flag or transport when available. An auto-starting `hc` command
can race with daemon loss between check and use. Aquarium cannot make that
upstream sequence atomic. Lost or changed identity holds recovery. Explicit
server start or restart is outside dispatch and recovery.

Use the [Herdr operation handles](../specs/local-interfaces.md#herdr-operation-handles)
unchanged through admission, continuity and owned cleanup. The Channel runtime
envelope contains explicit `adapter`, `public_handle`, `runtime_session` and
`address`. Core's address is `{endpoint, terminal, occupant}`. Record verified
`core.id` as `endpoint`, the launch receipt address as `terminal` and
receipt-backed occupant evidence. Keep routing aliases and socket paths private.
TUI uses `{herdr_session, pane, occupant}`. Flat role, Writer and producer
proofs use the same adapter-specific fields. Complete flat TUI proofs may omit
`adapter`. Pinned original TUI assessments may also omit `pane`. Retained
records keep their original bytes. Both nested Channel envelopes require an
explicit adapter.

Upstream `herdr` owns TUI allocation, caller proof and control. Upstream
`hc` owns Core readiness, terminal lifecycle and supervision.
Upstream `herdr-zcode` and its paired skill own wrapper transport and
control. Aquarium owns selection, evidence admission and assignment authority.
Mulgae owns its isolated Core sessions.

In Epic Squad, exact `cli: "herdr-zcode"` with explicit model and effort
is limited to an approved read-only factual `Support Operators` assignment
with zero effects and no Writer or commit authority. All other profile
roles refuse it. Native ZCode host roles are independent work under
[EPIC-030 / TASK-167](../roadmap/archive/README.md#epic-030-unify-aquarium-delivery-across-five-agent-hosts).

## Consequences

Between [TASK-198](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad)
and TASK-231, the second landing reconciles Release Squad adoption of the
selector, both shared handles and installed observations. The regression
contract covers Release Evaluator and Release Executor regardless of order.
Ordinary Handler roles keep native execution. Their Herdr review checkpoints
use the shared selector and close their owned reviewer after admission.
Standalone review retains its owned reviewer by default for Repeat.

The dedicated [TASK-233 verification scenario](../../tests/vm/recipes/scenarios/herdr-runtimes.md#guest-prerequisites)
defines the guest prerequisites. The
[installed TASK-233 observations](../../tests/vm/README.md#task-233-installed-herdr-runtime-observations)
record the Core/TUI and ZCode outcomes and limits for the exact candidate and
runtime versions. Publication and host activation require separate authority.
