# Podway Integration Contract

Read this reference whenever `task-handler`, `epic-handler`, `epic-squad`, `epic-validator`, `new-project`, `new-feature`, `refactor`, or `war-room` uses its default Podway path. Each workflow reads [evidence-residency.md](evidence-residency.md) independently even when Podway is opted out or unavailable. Skip only this Podway reference when the current user explicitly opts the workflow out before its managed session starts or a higher-priority instruction prohibits Podway. A non-Git `new-project` also skips Podway completely. Podway records and guards procedure state; it does not run commands, validate the truth of evidence, mutate Git, or replace repository authority.

Follow the pinned [Podway runtime skill](tool-catalog.md#podway) (`use-podway`)
for lifecycle, goal and recovery mechanics. Use the separately pinned
`create-podway-procedure` skill for authoring. Route missing or invalid paired
skills to `$aquarium:dev-setup-global`. Aquarium selects workflows and verifies
their evidence. Podway owns native lifecycle and Store semantics.

## Native command contract

Use `--contract-generation 2` on every current Aquarium Podway invocation. The
native default is generation 1. Use `--json` for automation and the exact
absolute `--workspace <absolute-root>` for workspace commands (`--worktree
<absolute-root>` remains a mutually exclusive compatibility alias on Git
worktree routes; never pass both, and static routes `help`, `version`,
`completions`, `preset`, and `procedure` reject both). Require
`podway.output/v4` and `podway.error/v2`. Gen2 `observe` returns
`podway.observation-result/v8`. Setup's `status` probe instead accepts
observation v7 or `podway.scoped-compact-status-result/v1` and
`podway.scoped-verbose-status-result/v1` (whose embedded observation is v7).
Human `status` and `next` summarize guidance for operators.

`podway --contract-generation 2 version --json` is the flat inventory query.
`podway --contract-generation 2 --json version --identity` returns structured
`podway.version-result/v2` with the exact writer and `podway.contract-manifest/v2`
identity (`sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804`
for `v0.2.20`). `podway --contract-generation 2 --json version --read-schemas`
returns `podway.read-profile-result/v1`, whose `(route: "session.context",
command: "context show")` entry is the producer capability signal for
`--context-ref` and `context show`. The v0.2.20 command documents use
`podway.successor-authoring-result/v1` for check/preview and other authoring
operations. Native templates and error recovery recipes (`podway.recovery-recipe/v2`
and `podway.recovery-recipe/v3` inside `podway.workspace-maintenance-details/v2`)
describe available commands and preconditions; recipes omit host paths and
cross-`cwd` standalone-directory invocations must prepend `--workspace
<absolute-root>`. Check current authority independently.

### Standalone directory workspaces (`DIRWS`) and correlation refs (`XREFS`)

Podway `v0.2.20` (Store generation 18) supports two workspace kinds reported by
`workspace show` alongside `schema_generation: 18`, `contract_manifest_digest`,
`stored_root`, `root_rebind_required`, and kind-specific identity fingerprints:
default `git_worktree` (`podway.workspace/v1`–`v4`) and explicitly opted-in
standalone non-Git `directory` workspaces (`podway.workspace/v4`,
`workspace_kind: directory`).

- Initialize a standalone directory workspace only with explicit authority via
  `podway --contract-generation 2 --workspace <absolute-root> --json init --workspace-kind directory --idempotency-key <key>`.
  The target must be an existing real non-symlink leaf directory (pre-canonicalization
  symlink-leaf selectors fail with `WORKSPACE_PATH_UNSAFE`, exit 5), strictly
  outside any bare or non-bare Git repository (no enclosing `.git`), and never `/`.
  Directory `init` rejects `--worktree` and implicit `cwd`, writes closed
  `podway.workspace/v4` (`workspace_kind: directory`), and creates no
  `.podway/.gitignore`.
- Whenever invoking a standalone directory workspace from another working
  directory (such as a child Git worktree), always prepend the exact absolute
  `--workspace <absolute-root>` and `--if-workspace-uuid <uuid>` on routes that
  accept workspace-UUID fences (or preserve `context.workspace_uuid` in scoped
  `--stdin` documents). Running a path-free directory `init` recovery recipe
  without `--workspace` fails closed with `REQUEST_INVALID`.
- Repeatable `start --context-ref <REF>` records up to 16 unique bounded
  correlation refs (`aq:<tool>:<kind>:<native-id>`, `<= 256` UTF-8 bytes each)
  on the newly created session only. Explicit refs fail closed before workspace
  access, including on `--dry-run`. Non-dry-run starts also merge valid ambient
  `AQUARIUM_CONTEXT` refs fail-open after explicit refs. Context refs never
  enter request identity, idempotency digests, journals, templates, recovery
  recipes, guidance, or delegation packages.
- Write-free `context show [--session <uuid> [--archived]]` returns
  `podway.session-context-result/v1` in both contract generations and never
  reads `AQUARIUM_CONTEXT`. Context refs are attribution hints only: agents must
  not run `context show`, and recorded `context_refs` must never be loaded into
  model prompts or forwarded to model providers. Observers keep `context_refs`
  host-only by default and withhold handle-bearing foreign refs from remote
  projections.

### Atomic criteria and successor observations

Use `record --stdin` with `podway.scoped-item-record-many-input/v1` and
`goal assess-criteria --stdin` with `podway.scoped-criterion-assessment-input/v1`.
Keep the scoped cursor, workspace UUID and key in the native stdin context
without adding a separate top-level session. Atomically record only values
selected from the observed attempt and its current item revisions. Each
criterion permits up to four unique citations from the authorized current
evidence. Preserve negative results and applicability. The caller must verify
and substantiate a citation-free assessment even when Podway accepts it.

On routes supporting `--with-observation` require
`podway.mutation-observation-result/v2`, check the route's mutation result and
the enclosed v8 observation, and verify the current readback before
progression. Separate prepared start (`podway.successor-session-start-result/v1`)
from fenced begin. Cursor mutations use
`podway.successor-cursor-mutation-result/v1` where the route does not supply a
specialized result. Terminal disposition uses
`podway.terminal-disposition-result/v2`. Preserve u64 revisions and sequence
values as exact integers.

### Scoped evidence and authoring

Use `podway --contract-generation 2 --workspace <absolute-root> --json evidence read --source <node|@plan|@execution-result> --item <id>`
for `podway.scoped-evidence-read-result/v1` (`--worktree <absolute-root>`
remains a mutually exclusive compatibility alias on Git worktrees). A node selects local evidence.
`@plan` selects the approved plan scope and `@execution-result` selects the
returned Group result. Check the workspace, session revision, scoped consumer
and source attempt, item revision and value digest. For paginated evidence,
retain the preceding page and submit `--page-token`. Re-observe and restart
at the first page on stale pagination.

New `init` configurations omit `default_preset`. `start --procedure` and
`procedure preview` accept absolute paths contained in the worktree.
`procedure scaffold --template minimal` emits the editable v3 Base
`custom-procedure-v3` with its own digest. For a dry-run mismatch, inspect the
expected and actual digest and the refresh recipes in
`podway.procedure-digest-mismatch-details/v3`. Recheck exact source, consent
and fences before acting. The author's [joined-definition contract](adaptive-procedures.md)
describes Base and Group authoring and qualification.

### Group lifecycle and history

At the Base Anchor, `group activate --stdin` consumes
`podway.group-activate-input/v1` and binds the approved Group, ordered plan
inputs and worktree basis. `group return` publishes the terminal Group items to
the Base continuation using the current cursor. Both return
`podway.successor-group-boundary-result/v1`. `group replan --stdin` consumes
`podway.group-replan-input/v1` and returns
`podway.successor-group-replan-result/v1`. A replacement activation binds
its predecessor and 1–128 prior-work dispositions. Use `group list`,
`group show`, `group prior-work` and `history dag`, `history attempts`,
`history blockers`, `history item` and `history goal-revisions` for exact
retained evidence. [Design Regression](adaptive-execution.md#design-regression)
owns authority, settlement and review-budget carryover.

## Select Per Workflow

Select Podway by default for every Git-backed invocation of `task-handler`, `epic-handler`, `epic-squad`, `epic-validator`, `new-project`, `new-feature`, `refactor`, and `war-room`. Exclude it only when:

- the current user explicitly asks to omit Podway from this workflow before its managed session starts; or
- a higher-priority system or repository instruction prohibits Podway.

Treat an opt-out in the plan or execution-envelope approval as approval of the same disclosed envelope without its Podway operations; do not require another approval merely to remove them. Keep the opt-out local to the named workflow. Re-select Podway by default for every later workflow; never carry an opt-out forward implicitly.

For an opted-out workflow, do not load or reference `$use-podway`, run a Podway command, inspect workspace, Procedure, or session state, or let any Podway condition affect the workflow. A healthy, degraded, mismatched, or unfinished Podway session is invisible to that workflow.

## Check Readiness on the Default Path

An explicit request for a Podway-backed workflow or Podway diagnosis authorizes the read-only observations needed to prepare its proposal. It does not authorize initialization, configuration changes, session start, or other mutations before the execution envelope is approved. Follow the paired skill's activation and observation contract within that request.

For Task, Goal, Validation, Design and Diagnosis, use [adaptive execution](adaptive-execution.md) and its exact selected-source readiness after read-only fit planning. Runtime/workspace compatibility and the selected source/route are required; unrelated library completeness and unselected provider availability are not startup prerequisites. Preserve full library diagnostics and adopted source obligations.

For new sessions require stable Podway `>=v0.2.20` within `0.2.x` on native Apple Silicon
macOS, compatible Store 18 state, and the exact qualified v3 Base/Group and
binding for the selected family, entrypoint and route. Reject `0.3.0+` and `1.0.0+`.
Observe Gen2 and verify the workspace and current session.
`SESSION_NOT_FOUND` reports absence of a current session. Initialization
requires separate authority.

Repository setup also inventories all five installed managed pairs as tracked
regular, non-symlink files with the expected identity and a compatible
interface. Check each member and the [joined handler contract](procedure-node-contracts.md).
Keep unselected routes and library completeness out of
[selected admission](adaptive-procedures.md#selected-admission-retention-and-recovery).
Resolve adopted pairs by their exact retained native identities and binding
across approved roots. Hold when material is missing, corrupt, ambiguous or
unsupported. Preserve valid same-ID customizations and keep source provenance
separate from compatibility, session identity and independent suitability.

Use `doctor` for explicit health diagnosis. Route missing or unsupported global
CLI and paired-skill dependencies to `$aquarium:dev-setup-global`. Route
repository configuration and managed-pair gaps to `$aquarium:dev-setup`.
Follow the existing approval or explicit opt-out path. Aggregate readiness can
coexist with diagnosed v2 files under `migration_kinds.procedure_v3`.
`migration_kinds.product_rename` still blocks it. Never delete old files as part
of v3 diagnosis.

Store 18 refuses Store 1–17 (including `v0.2.18`–`v0.2.19` Store 16) before
SQLite admission or SHM creation with `LEGACY_RUNTIME_STATE_UNSUPPORTED`
(`podway.legacy-runtime-state-unsupported-details/v4`, exit 5), and refuses
prior-schema maintenance markers with `WORKSPACE_MAINTENANCE`
(`podway.workspace-maintenance-details/v2`, exit 4, `diagnose_writer`). Older
writers refuse Store 18. Continue or settle an old session with its original
writer and released workflow before upgrading. Current execution refuses v1/v2
bindings, classifies unsafe or symlink workspace selectors as
`WORKSPACE_PATH_UNSAFE` (exit 5) and bare/symlinked bare repositories as
`BARE_GIT_REPOSITORY` (exit 5), and returns `SESSION_ID_MISMATCH` (exit 4) when
history or group reads name an archived session without `--archived`. Use the
[upgrade contract](tool-catalog.md#upgrade-from-older-writers) for separately
authorized unfenced `reset --all`. Setup diagnosis cannot authorize discard.

Neither a setup repair nor an Aquarium workflow may invoke `workspace remove`. That command deletes the selected workspace's complete `.podway` tree (whether a Git worktree or an opted-in standalone non-Git directory workspace) and belongs only to the pinned `$use-podway` flow after an explicit exact-workspace request, complete deletion disclosure, fresh root and workspace-UUID validation, and a `podway.workspace-removal-result/v2` success. It preserves the Git worktree or standalone directory files outside `.podway` and grants no global cleanup, Git cleanup, commit, or publication authority.

`readiness_status` is separate from compatible CLI and paired-skill status.
A missing library with no detected migration can be `not_configured`.
Detected migration with missing v3 files is `degraded`. A diagnosed v2 file
can coexist with an otherwise ready v3 library. `product_rename` blocks
aggregate readiness. Preserve incompatible state and route repository
diagnosis to `$aquarium:dev-setup`. Approved discard belongs to
`$use-podway` under the [catalog upgrade contract](tool-catalog.md#upgrade-from-older-writers).

For Orca-era sources and snapshots, distinguish recognized provenance, native
validity, complete handler compatibility and selected-route membership. Preserve
custom source bytes and session snapshots; prior-source identity alone cannot
admit a new checkpoint. Retired `herdr-tui` / `dev-herdr` and Orca executors
cannot start new checkpoints; see [herdr-supervision.md](herdr-supervision.md)
for single `herdr-core` readiness, and use `$aquarium:dev-setup` and
[tool-catalog.md](tool-catalog.md#initialize-and-install-managed-procedures) for
separately approved repository updates.

## Keep Authorities Separate

- The canonical roadmap owns requirements, task and epic identity, lifecycle vocabulary, and official completion state.
- Podway owns the active procedure snapshot, attempt and rework history, recorded evidence, goal revisions, criterion assessments, and procedural terminal outcome.
- Codex goals and Podway goals have separate creation rules and lifecycles. Create a Codex goal only when explicitly requested under its current tool contract; a Podway goal does not authorize one. When both are authorized, keep their scope consistent with the user objective and roadmap without copying the complete criteria or status history. A bounded Podway session may cover only part of the Codex goal.
- Git commits, upstream publication, provider publication, live rollout, and external validation remain separate evidence states.

Podway evidence is a caller-recorded claim. Verify tests, reviews, approvals, revisions, and artifacts against their native authorities before recording them or making a decision.

## Resume and Coordinate Goals

Follow the pinned skill's context recovery guidance when resuming an authorized Podway workflow. Read its `references/goal.md` when a Codex goal accompanies that workflow. Context restoration or automatic continuation of the same workflow retains its established authorization and boundaries; it does not repeat activation or the entry archive advisory.

Before the next Podway action after restoration, observe the authorized owning worktree and compare its workspace UUID and session ID with the recorded workflow identities. Stop session mutations on an identity mismatch unless existing authorization covers it. Within the same authorized session, use the current attempt and revisions without renewed activation. Recover an uncertain submitted mutation with its original canonical request and idempotency key before issuing another mutation.

Keep notes focused on the objective, scope, decisions, unresolved dependencies, evidence locations, and identity or request-recovery information. Historical observations are lookup hints, not current mutation templates. Context loss alone does not invalidate external checks whose target and relevant inputs still match and whose reuse the Procedure permits; preserve required readback and freshness checks.

A terminal session, null guidance, or an `achieved` assessment does not independently prove the Codex objective complete. Verify the actual requirements and external results, and continue any remaining authorized work. A Podway blocker does not automatically block a Codex goal: follow the current Codex tool contract, including any recurrence threshold, and continue useful independent work. Never change Podway lifecycle state to synchronize goal statuses.

## Read and Mutate Safely

Use v8 `observe` with the exact worktree, and bind the selected Group, current
session, goal revision and scoped attempt to the approved operation. Use
`--if-cursor` on current cursor-fenced mutations and command-specific stdin
contexts for the scoped batches. A fresh start creates a prepared session at
revision zero. Verify its identity before separate fenced `begin` and dispatch
only from the running attempt.

Aquarium preflights the native request and response schema contracts before
mutation and validates the actual response after the call. If the response
mismatches or submission is uncertain, look up the retained response via
`outcome lookup --idempotency-key <original-key> --if-workspace-uuid <uuid>`
(`podway.outcome-lookup-result/v1`). Verify the original request scope and
digest and re-observe the session to reconcile the receipt. The v3 Aquarium
wrapper only looks up and reads back an existing pending request. It rejects
`--replay`. A lookup miss leaves `outcome-unknown` with the original journal,
key and scope. Do not repeat the mutation or replace the key. See the
[local apply interface](adaptive-execution.md#scoped-apply-and-effect-receipts).

Record bounded summaries and references, not source contents, credentials, raw provider payloads, or full logs. For checks record the exact command, actor provenance, exit status, current source revision or dirty-tree identity, and a digest or stable evidence reference. For review record the ordinal and mode, exact target and run identity, coverage and publication status, findings-query status, reported severity, effective priority, validity, disposition, unresolved valid findings, findings that still need confirmation, whether prior review predates changed bytes, and any deferred run and finding identities.

These records are local runtime and orchestration evidence. Never copy them, their `.podway/runtime/**` location, or their Mulgae or Gaori runtime references into tracked documentation as a validation or remediation log. When a later repository consumer requires durable evidence, verify and promote the native evidence through the shared residency contract and use only a tracked promoted manifest and digest; Podway's recorded claim is not a promotion source.

## Reconcile an Existing Session Only When Starting Another

Aquarium does not own Podway sessions and does not assign them to skills. A skill name, actor label, Procedure ID, task title, or canonical identity is descriptive metadata, not an access-control principal. Do not route the user to a matching owner, require an owner-prefixed identity, or create a cross-owner handoff protocol.

Before delegating work inside an already selected session, re-observe and verify its immutable Procedure ID, canonical identity, lifecycle, revision, attempt, goal revision, and current graph node as applicable. After delegation, independently verify the leaf postcondition, record only supported bounded evidence with fresh fences, and select only a transition allowed by current guidance and a current mutation template. Leaf capabilities such as upstream Ouroboros remain Podway-blind and return native evidence to their Aquarium caller.

Inspect an existing session conflict only when the current Aquarium invocation is about to start a different Podway session. If the current session's Procedure and canonical identity match the requested work, resume it normally. Otherwise report the current session ID, Procedure ID, lifecycle, revision, current node and attempt when present, disposition, and canonical identity, then obtain an explicit user choice before changing it:

- **Preserve:** Leave the existing session unchanged and either stop the new workflow or continue the new workflow with an explicit Podway opt-out. Do not let the preserved session otherwise affect the opted-out workflow.
- **Finish or cancel while preserving history:** Follow `$use-podway` for the exact current lifecycle action and its required approval. Do not claim that Aquarium must find or invoke the skill that previously used the session.
- **Delete:** Follow `$use-podway`'s current-session discard flow, including observation, fenced dry-run, disclosure of history loss, and separate explicit deletion authorization.
- **Start after an eligible terminal session:** Verify its disposition and current `session.start` template, disclose that plain `start` automatically archives the predecessor, obtain explicit approval, and execute the template's current argv with fresh fences.

Never cancel, delete, reset, replace, or invent a terminal disposition merely to free the slot. A healthy existing session is a lifecycle choice for the user, not degraded Aquarium readiness and not a reason to route to `$aquarium:dev-setup`.

Never cancel, reset, force-replace, reopen, or reinterpret a blocking lifecycle conflict automatically. When deletion itself is the user's intent and no approved successor will replace the session, provide an exact `$use-podway` current-session discard handoff naming the repository and observed session ID; that handoff grants no cleanup authority by itself. Reset is deletion, not preparation for a successor workflow.

Do not mutate Podway before the workflow's existing plan or execution-envelope approval. On the default path, disclose prepared session start or resume, the separate fenced `begin`, all bounded workflow mutations, any terminal disposition, and any eligible replacement or reset in that plan or envelope; approval covers only those disclosed operations. Accept an explicit opt-out until the first managed-session mutation.

After the session starts, classify later stop and opt-out requests through the
flow below. Route a changed desired outcome through separately approved
`goal revise` and the [Base Anchor regression contract](adaptive-execution.md#design-regression).

## Finalize Before Reporting Completion

The current Aquarium caller must finish its approved Podway closeout before reporting the managed workflow complete or starting an approved successor. Final closeout is relative to the current session: its accepted terminal Action result, including a member Task or `pre-validation-remediation` Goal, must be finalized even when the enclosing Epic still requires validation. When `$aquarium:task-close` or `$aquarium:task-commit` returns that result, continue from it. A roadmap completion, commit SHA, achieved assessment, or terminal graph node does not prove that the session is `completed`.

A commit is intermediate only when required work remains inside the same session, such as correction groups within an active Validation session. Continue that work and keep the session running. The caller states this session-relative continuation in its commit handoff; the leaf returns it with the verified commit result.

1. Verify the exact accepted result, required checks and goal assessment, roadmap state when applicable, any required post-hook commit, and remaining worktree state. A permitted closeout without commit retains its approved uncommitted diff; do not demand a clean tree or invent a commit for that path. A missing required result remains a closeout gap.
2. Observe the same authorized workspace and session with fresh fences. Record the verified result in the remaining closeout items and complete the terminal Action through its current mutation template. Follow any unfinished graph prerequisites under existing authority; do not skip approval, assessment, or required evidence to reach the terminal node.
3. Re-observe and verify that the same session's lifecycle is `completed` with the expected assessed outcome. Reaching a terminal node or filling its items leaves this check pending until the terminal Action has actually completed.
4. Apply [terminal disposition](#record-terminal-disposition-conservatively) from the verified result, then re-observe the same session to verify any recorded `handed_off` or `not_required` disposition. When neither is supported, preserve the completed session undisposed and report the concrete reason and remaining handoff. An allowed no-commit path does not justify `not_required` merely because it has no commit SHA.
5. Report these finalization fields: session ID and revision, observed lifecycle, disposition or undisposed reason, final commit or approved no-commit/no-change result, and remaining finalization work. Finalization is verified when the same session is observed `completed` and either its supported, approved disposition is verified or the concrete reason no disposition is supported is reported. A failed or uncertain supported disposition leaves finalization pending. Report workflow completion only after these postconditions hold, and preserve the final session and its history under the native contract.

If a commit succeeds but session completion or disposition fails or is uncertain, report the verified commit separately from incomplete Podway finalization. Reconcile any uncertain submitted mutation through [Read and Mutate Safely](#read-and-mutate-safely) using its original request, key and fences before deriving a new mutation from a fresh observation. Preserve the commit SHA and resume the same session from the first unproven step in the numbered procedure above. After context restoration, re-verify an existing accepted final result and resume these steps instead of repeating `$aquarium:task-close` or `$aquarium:task-commit` whose result is already proven. Do not repeat the commit, replace the session, reopen completed work, or rerun valid checks merely to recover finalization. Completion and disposition already disclosed and approved in the workflow envelope need no additional approval. If the user explicitly limits the continuation to a commit, return that result with finalization pending; do not perform the withheld lifecycle actions.

Reuse acceptance after context restoration only when its actual decision, authority and exact candidate binding remain recoverable. A commit SHA or workflow attribution alone does not prove the user's closeout answers or delegated acceptance. If that proof is unavailable, preserve the existing result and session, report the acceptance gap, and obtain the required decision before recording approval or advancing an acceptance-dependent action. This does not authorize another commit.

After these finalization postconditions hold, apply any exact specifically
consented pending [Procedure preservation](procedure-promotion.md#decision-and-post-finalization-application)
under its original closeout handoff. Content consent permits only its selected
library writes; a separate matching promotion grant is required for its commit.
Without that grant leave content uncommitted. Skip promotion when there is no eligible candidate or consent was declined. A promotion failure does not undo the
original completed workflow or its retained recovery material.

## Record Terminal Disposition Conservatively

Treat terminal disposition as a caller assertion about the result outside the session, not as workflow success, evidence publication, or a durable Aquarium record. It does not create a roadmap edit, commit, push, or agent handoff. Record one only after re-observing the exact completed or cancelled revision and verifying the asserted semantics against native authority.

- Use `handed_off` only when an exact authoritative external result already exists. For a roadmap task, re-read its successful lifecycle, required evidence, clean task-owned residue, and actual commit, then use a bounded summary plus a stable reference containing the exact commit SHA. The presence of a roadmap entry without that completed external result is insufficient.
- Use `not_required` only when no final external handoff or repository result is required and current roadmap, Git, review, and worktree evidence has been re-read. This covers a disclosed internal epic boundary, an epic closeout with no final repository diff, an approved war-room no-work outcome with verified no-change, an aborted zero-edit in-flow Auto-Dossier (`DOSSIER_PREP`) session on semantic gap or pre-write decline with an explicit abort rationale (never when documents have already been applied to the working tree), and an achieved validation run whose lifecycle, current requirements, accepted risks, and actionable handoffs require no final repository result. Earlier task or remediation commits do not prevent this disposition; record them as verified predecessors and record the concrete no-final-result reason. Never use `not_required` merely because no handoff reference is available.
- Otherwise leave the terminal revision undisposed. Do not invent a reference or reason, and never choose force reset or force replacement automatically. A final session may remain terminal after `handed_off` or remain undisposed when no disposition is supported.

After a fresh supported disposition, re-observe and use only the archive, reset or `session.start` template exposed for that exact revision. Select the start variant matching the approved preset or custom Procedure. When an approved successor workflow needs the worktree slot, execute the current plain `start` template so Podway atomically archives the disposed predecessor and creates the prepared successor; then use a verified first-submission successor observation or re-observe before `begin`. Prepared and running sessions follow the current start policy and are preserved unless an explicit `--on-existing delete` choice is authorized. Inspect inactive history through flagless `archive list`
(`podway.session-archive-list-result/v2`), paged `archive list --limit <1..64>`
/ `--page-token` (`podway.session-archive-list-result/v3`), and `archive show`.
The v2 list reports the exact count, the bounded newest-first window, and
whether that window is truncated. Purge only through separately authorized
`archive purge`; never auto-purge or evict history. A standalone task,
validation, design, war-room, or final epic session is not reset merely because
it is terminal.

### In-flow Auto-Dossier lifecycle

When an executing `$aquarium:epic-handler` or `$aquarium:epic-squad` outside host Plan Mode runs one-time in-flow `DOSSIER_PREP` under [epic-execution-sot.md](epic-execution-sot.md#execute-mode-in-flow-auto-dossier):

- **Pre-planning confirmation & zero-mutation boundaries:** Never start or mutate a Podway session before Master's concise `P01` pre-planning confirmation (which serves as `DOSSIER_PREP`'s bounded Design execution envelope, disclosing the temporary `aquarium-design-v3` Podway lifecycle mutations, caller-owned post-completion `archive`, and pre-write composite-SOT waiver fallback). In `plan-only`, `plan-handoff`, host Plan Mode, or explicit pre-session Podway opt-out (`P01.5`), perform **zero** Podway reads or writes.
- **Unchanged managed `aquarium-design-v3` with optional `XREFS`:** Run `DOSSIER_PREP` once before `P03` (never repeated per Task `T02..Tn`) on unchanged `aquarium-design-v3` omitting `target.design.caller`, passing optional repeatable `start --context-ref <REF>` on Podway `>= v0.2.20` within `0.2.x` Store 18 when launched under an Initiative or correlation context.
- **Single-worktree caller-owned post-completion disposition & `archive`:** Because Podway permits at most one active session per worktree, `DOSSIER_PREP` settles strictly before `T01`. Standardize on **caller-owned post-completion `archive` immediately after `aquarium-design-v3` reaches `completed` and terminal disposition is verified** (never inside Podway's `closeout` node itself): `handed_off` with exact commit SHA on the committed path, or `not_required` with an explicit abort rationale strictly when zero repository mutations remain (semantic-gap abort or pre-write decline at `approve-diff`). If an implementation instead retains a disposed `handed_off` terminal `aquarium-design-v3` session for `T01` plain `start` auto-archive, `P01`/`P02`/`P02D`/`P03` re-entry proceeds on the verified `completed` + `handed_off` disposition (not waiting for `archive`), and actual archival occurs at `T01` `start` under `P06`'s disclosed successor-archive envelope. If documents have already been applied to the working tree and commit authority is later withheld or applied content is rejected, do **not** claim `not_required` or auto-revert files: preserve the applied files and keep the session running or undisposed until Master explicitly resolves disposition.

## Handle In-Progress Stop Requests

When the user asks to stop after the first managed-session mutation, stop Aquarium work and clarify the intended disposition from the choices below. Do not interpret an unqualified stop request as permission to cancel or reset, and do not use `podway block` for an ordinary pause.

- **Resume later:** Leave the session active without a Podway mutation. Report its identity, lifecycle and revision, current node and attempt when present, recorded progress, queue state, and the exact continuation request. A later Aquarium invocation may resume it; only a request that needs a different Podway session triggers the explicit existing-session choice above.
- **Abandon and preserve history:** Explain that `cancel` ends the task rather than pausing it and that a cancelled session never reactivates. Reference `$use-podway`, observe and summarize the exact current session, obtain explicit authorization to cancel that session, use only the fresh supported mutation template, then re-observe and report the terminal state.
- **Delete the session:** Explain that `reset` irreversibly deletes session-scoped history while preserving workspace initialization. Follow `$use-podway`'s current-session discard flow: observe and summarize the exact session, preview the fenced reset with `--dry-run`, show its `none`, `record_disposition`, or `force` requirement and the history loss, obtain every required semantic value, then obtain separate explicit authorization, re-observe, execute the fresh fenced eligible or explicitly confirmed force reset, and verify `SESSION_NOT_FOUND`. Do not cancel first when deletion or freeing the session slot is the goal.

Keep Podway lifecycle, the roadmap, Git, and the Codex goal separate. None of these dispositions commits work, changes roadmap state, or proves the goal achieved. If the user wants remaining Aquarium work to continue without Podway, finish the selected disposition and start a new explicitly opted-out workflow; never switch the current workflow in place.

For sequential Epic delivery, use qualified Goal sessions for approved
members or pre-Validation corrections. Continue audit, correction and final
Epic closeout within packaged Validation. Master acceptance remains at
its Base `epic-master-acceptance`.

For an ordinary successor, replace an Aquarium session only after it is successfully terminal, its authoritative artifacts, roadmap state, evidence, required commit, and worktree have been re-read, and the exact terminal revision has a supported disposition. The approved successor envelope may authorize that exact eligible replacement. A Procedure update never migrates an active snapshot and applies only to a later session. The sole running-session topology exception is the [explicitly consented atomic supersede](adaptive-execution.md#consented-atomic-supersede): qualify and retain the successor first, disclose the exact old/new identities and effects, obtain actual replacement consent, then use released fenced `start --on-existing preserve --supersede-reason`. Running observations need not advertise a start-replace template; native preview and the supported released grammar supply its source/command contract. Preserve the exact request/key for unknown-outcome lookup and verify archived superseded lineage before the separately authorized begin. No cancel/start or deletion substitute is permitted.

## Map the Managed Procedures

Each managed Base has an identically named companion with `-default-v3.yaml`
in place of `-v3.yaml`. The pair is installed from the five
[packaged exemplars](adaptive-procedures.md#managed-base-and-group-exemplars).
Epic Handler and Epic Squad use their dedicated packaged Goal and Validation
pairs and bindings.

Read [Procedure Node Contracts](procedure-node-contracts.md) for the concise
capability, input, prohibited-effect, return-evidence, rework, and resume contract
used by action instructions and handler compatibility inspection.

- `aquarium-task-v3` anchors at `record-plan` and activates the qualified
  Task Group. Native return supplies completion and review evidence to
  `task-proof-decision` and the Base approval/closeout path.
- `aquarium-goal-v3` anchors at `record-goal-plan` for a bounded Goal.
  The Group returns current delivery, review and hardening evidence to
  `goal-proof-decision`. Packaged Handler member work uses its dedicated pair.
- `aquarium-validation-v3` anchors at `capture-baseline` and checks audit,
  correction and independent final review before Base
  `validation-proof-decision` and actual cold Validation acceptance.
- `aquarium-design-v3` and `aquarium-war-room-v3` keep discovery or investigation,
  draft and QA in their read-only Groups and apply canonical documents only
  after the Base's exact pre-write `approve-diff`. Unchanged `aquarium-design-v3`
  also serves `execute`-mode in-flow `DOSSIER_PREP` (omitting `target.design.caller`,
  with caller-owned post-completion disposition and `archive`) without adding a
  new Procedure family or altering shipped v3 YAML/JSON assets.

The shipped v3 Task, Handler and Squad pairs lack qualified Markdown
attachment and first-work evidence endpoints. Hold `plan-handoff`
before starting a session or creating a file. Attachment applies only
to compatible original releases or definitions exposing both qualified
endpoints with a compatible consumer. See [Plan Handoff](plan-handoff.md).

The caller records a leaf report only after independently checking the leaf postcondition. A failed check stays on its failure route. Valid findings follow the shared finding-disposition contract: current Task, Goal and Validation snapshots classify eligible local corrections before provider-rework authority, while corrections requiring further independent judgment use the authorized rework and review path. A completed local settlement may advance with its exact required checks and an explicit record that the preceding review predates changed bytes. Epic-handler's second-review member-task deferral remains limited to small independent Low future risks with a canonical deferred-feedback owner. Confirmation-only corrections need user direction only for uncovered effects or a necessary provider assessment with no remaining grant. Local settlement preserves the source review and supplies separate current evidence; deferral does not create clean review evidence. A final Podway `achieved` outcome cannot make a non-successful roadmap task successful, replace required approval, create a commit, or establish publication.

### Epic acceptance provenance

The v3 Goal and Validation pairs use native document version `"1"` for both
members. Preserve actual delegated member or correction approval and its exact
scope. The packaged Validation Base records actual Master acceptance at
`epic-master-acceptance` and settles authorized final records and commit in
that session. Independent managed Validation uses actual user acceptance.
Workflow owner is assignment and commit-attribution context. Earlier
immutable snapshots can continue only through a compatible original release
with recoverable authority.
