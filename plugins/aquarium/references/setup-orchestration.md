# Single-project setup orchestration

`aquarium:setup` is a phased coordinator over three independently usable skills.
The [development](../skills/dev-setup/SKILL.md),
[documentation](../skills/docs-setup/SKILL.md) and
[testing](../skills/test-setup/SKILL.md) entrypoints own their effects and criteria.
It does not replace their contracts or make one child's success stand for another.

## Phase handoff

Start with repository identity, applicable instructions and worktree state. At
entry to each phase, discover that phase's current authorities and prerequisites.
Carry bounded established facts: authority paths and relevant revisions, selected
runtime versions and paths, existing pins, approved actions and snapshots,
changed paths, check results and unresolved dependencies. Keep evidence references
instead of repeating full discovery output or treating an old snapshot as current.
Refresh a fact when an intervening mutation can affect it, a target changes, or
new evidence conflicts with it. Re-read applicable instructions when their scope
or bytes change. A child remains responsible for its own required checks.

An approval is reusable only when its concrete actions, targets, candidate and
side effects still match. Before a write, reconcile proposals touching the same
file or authority; produce one coherent current proposal rather than applying
incompatible snapshots. Preserve prior unrelated edits. Obtain the missing
approval when the reconciled action exceeds the covered scope, including a new
waiver, migration, installation or persistent external effect. An approved
execution envelope can already cover those exact effects; do not ask again merely
because control passes to a child.

Documentation adoption preserves established canonical paths, roadmap IDs and
history. Choose migration explicitly, with its reference updates and approval.
Missing source implementation blocks test setup proposals, not an independent
AGENTS.md or documentation adoption. A missing mise runtime or dependency blocks
its dependent handler; it does not justify an implicit install or cancel unrelated
work. After a scoped child failure or declined proposal, identify dependent
actions before continuing independent work in the next phase. An explicit request
to stop ends that continuation.

## Results, recording and later commits

Report one row per area: outcome and its meaning, authority/candidate identity,
applied paths, actual verification and skipped checks, missing prerequisites,
and an exact next action or child invocation. For example, development can be
ready while documentation is adopted and testing is blocked on implementation.
Do not report an overall ready result for that project. If recording failed after
successful development configuration, preserve both facts and the child's exact
record-only continuation; documentation and testing can proceed independently.

The [production status contract](production-status.md) belongs to development
setup. `dev-setup` creates, completes and records standalone attempts.
`dev-setup-bundle` creates each bundle attempt and passes it unchanged to
`dev-setup` for completion and recording. The child returns its original closed
result. Exactly-once recording is
per attempt; a legitimate later attempt can produce another ledger row. The parent
neither creates a rollup attempt nor retries recording itself. It never adds docs,
tests or setup scopes, edits a receipt, or widens a component scope. Resume the
same child's prescribed record-only retry without reapplying setup changes.

[Change-origin](commit-attribution.md) identifies who originally owned each
candidate; it is independent of the development attempt's recording owner. Carry
an existing independently approved child candidate's original owner, approval and
identity when resuming it. For new changes originally coordinated by
setup, pass `workflow-owner: aquarium:setup` to the children unless an established
parent owner already applies. Return origins outside closed native schemas.
Mixed origins remain separate until the later commit workflow reconciles the
approved candidate. This handoff grants no Git or roadmap lifecycle effect.

## Verification boundary

Inspectors and disposable fixture checks establish their executable and structural
properties. They do not execute this declarative workflow or prove its decisions,
approval reuse or failure reporting. The tracked
[installed scenarios](https://github.com/irootkernel/aquarium/blob/main/tests/vm/recipes/scenarios/project-setup.md)
cover fresh discovery, upgrade preservation, standalone children and scoped
failure. Actual candidate installation and manual skill execution require their
separate VM authority; source checks cannot mark those outcomes passed.
