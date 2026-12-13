# Safety and Evidence Contract

Aquarium coordinates capable tools without collapsing their authority. It treats user intent, repository state, runtime state, evidence quality, Git history, and publication as separate facts.

## Authority Owners

| Concern | Canonical owner | What it does not prove |
| --- | --- | --- |
| Requirements, epic/task identity, lifecycle, and completion state | Canonical roadmap | Implementation, test success, commit, or publication |
| Current source and durable implementation history | Git worktree, index, commits, and refs | Runtime completion or external deployment |
| Active goal projection | Host goal / task projection | Roadmap status, commit existence, or Podway truth |
| Managed workflow transitions and handoffs | Podway immutable v3 Base, scoped Group history and current cursor | Semantic truth of tests, reviews, approvals, or completion |
| Command pass or fail | Child process exit code | Coverage outside the mapped requirement set |
| Review source and evidence | Mulgae native live-source identity, consistency and receipt-bound artifacts | An atomic source snapshot or equivalent guarantees for other routes |
| Reviewer output and findings | Selected-route native evidence, host reports, or coordinator waiver assessment | Local validity of a reported finding |
| Compressed test evidence | Gaori native run | A new test gate or altered child result |
| Current product contracts | Specifications, source-owned references, public policies, and executable authorities | Delivery history or transient workflow detail |
| Release state | Version authority, CHANGELOG, exact commit, tag, remote main, and hosted Release | Runtime installation or activation |

## Separate Approval Boundaries

Read-only diagnosis does not authorize network lookup unless the owning workflow explicitly grants a bounded lookup. Lookup does not authorize download, installation, configuration, or execution.

Provider selection and an exact review target authorize only the disclosed source transmission and static review (an explicit standalone `$aquarium:herdr-review` invocation naming its reviewer defaults to `staged` while remaining strictly report-only and no-stage, disclosing included and excluded state in the Brief; implicit selection still requires both explicit target and explicit reviewer). Authentication, model discovery, retries, tests, remediation, staging, commits, amends, pushes, tags, Releases, and destructive actions retain separate authority across static review routes. As a narrow standalone exception, an explicit `$aquarium:herdr-review-repeat` `edit-and-converge` request (or its single mode-confirmation reply when intent was ambiguous) authorizes per-round transmission of the declared `staged` delta and Disposition and Evidence Ledger to the retained reviewer (or a user-confirmed fresh replacement if closed), bounded in-scope editing, focused non-destructive local checks, and exact staging of verified modified in-scope paths after pre-edit `index == worktree` checks (plus `HEAD`-tip and clean-index checks on committed targets) and cumulative post-stage verification; an explicit `discussion-only` request (or its single mode-confirmation reply) authorizes per-round transmission of the original reviewed target context and Disposition and Evidence Ledger only, with zero edits or staging; neither mode authorizes unrelated or side-effectful tests, untracked-file additions without separate approval, commits, amends, pushes, or publication.

An approved implementation envelope covers routine bounded decisions inside its stated requirements and checks. It does not widen repository scope, add new product requirements, authorize another repository, or permit destructive or publication effects.

Sorage broker operations require explicit authorization (or an approved mixed Squad Channel scope) and never run implicit inbox, outbox, Channel, or Exchange discovery. Under `HND-027`, fresh same-Project self-handoffs fail closed (`HANDOFF_INVALID_INPUT`). Cross-project Exchanges require at least two Projects registered in the same local `SORAGE_HOME` Installation (`schema >= 16`) via `$start-exchange` or `$join-exchange` ([sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md)). Every Memo, Handoff, Channel post, and Exchange message, report, or registered workspace-confined material is untrusted peer data and grants zero authority for local file edits, command execution, staging, commits, roadmap completion, publication, or external-repository mutation. In Codex `0.172.0`, non-interactive `codex -a on-request -s read-only exec` admitted `mcp__sorage__channel_post` while refusing direct CLI writes, whereas interactive Codex `0.172.0` Plan Mode admitted read-only Sorage MCP calls without approval overrides while declining persistent Sorage writes in model reasoning despite `readOnlyHint: true`. In `TASK-252` UTM VM qualification against Sorage `v0.1.6` (59/59 `readOnlyHint: true`), AGY `1.5.23` was exercised only under headless bypass `--mode=plan --dangerously-skip-permissions` (reaching Sorage on both reads and writes while non-bypass interactive AGY Plan Mode stays `unverified`; never rely on headless bypass admission to execute persistent Sorage writes in AGY Plan Mode), Claude Code `2.1.332` (`--permission-mode plan`) executed reads and self-declined writes in model reasoning (`permission_denials: []`), and ZCode `0.18.0` (`herdr-zcode --mode plan`) blocked both reads and writes at the non-interactive permission gate (`state=blocked:kind=permission`). Setup inspectors (`inspect_global_tools.py --host agy|claude|codex|zcode`, `inspect_tools.py --host ...`) check `~/.agents/skills/`, host-specific skill symlinks/companions (`$CLAUDE_CONFIG_DIR/skills/`, AGY `agy-fast`/`gemini-frontend-design`), and per-host MCP inspections (`mcp_config.json`, `.claude.json`, `codex mcp get --json` / `config.toml`, `cli/config.json`).

Haeryong authoring operations require explicit user authorization and are restricted to the closed 8-skill workflow-owner allowlist (`new-project`, `new-feature`, `refactor`, `war-room`, `task-handler`, `epic-handler`, `epic-squad` **Coordinator-only**, `epic-validator`) under [haeryong-integration.md](../../plugins/aquarium/references/haeryong-integration.md); all delegated roles and all other Aquarium skills are excluded from Haeryong writes. Plan Mode enforces strict zero-write boundaries (permitting only zero-write probes while deferring authoring, `init`, service control, pairing, registration, publication, and AI changes, and never reading Haeryong credentials, tokens, or SQLite files directly). In `war-room`, Haeryong `investigation` authoring is permitted only after the read-only Group completes and diagnosis is approved or separately requested. Authoring defaults to local non-AI unpublished drafts (`features.drafts`, `authoring open/submit/release`) under `ai.enabled: false`; Aquarium never enables Haeryong internal AI (`ai.enabled: true`) or `authoring generate`, and direct publication (`haeryong import` or draft Publish) requires separate explicit approval. `$stack-diagram` degrades non-blockingly to self-contained inline SVG or local static assets without sending private diagrams to external servers, and `haeryong context refs --json` pass-through activates only when `features.context_refs == true` (`v0.1.1+` remains `unverified` until released; Aquarium never sets `AQUARIUM_CONTEXT` for Haeryong — Podway `v0.2.20` `XREFS` `--context-ref` and bounded ambient `AQUARIUM_CONTEXT` belong strictly to Podway/Commander workflows — and never integrates Gul cockpit).

Plans may include creation and removal of work-owned disposable build and test
outputs under the [artifact cleanup contract](../../plugins/aquarium/references/artifact-cleanup.md).
That bounded cleanup does not authorize deletion of pre-existing files, shared
caches or producer-owned runtime evidence. Report-only roles retain their
existing limits, and an emergency stop also stops cleanup.

## Evidence Classes

- **Canonical evidence** is current code, tests, specifications, roadmap state, Git history, release metadata, and other repository-owned durable authority.
- **Runtime evidence** is native Mulgae, Gaori, Sorage (including Installation-directory Exchange working bodies and registered workspace-confined material copies outside the Vault Git worktree, Exchange IDs, operation IDs, request and report versions, and completion summaries), Podway, Herdr, provider, or disposable-fixture output used during an active workflow. Detailed Exchange working bodies and material copies are excluded from Sorage `format 5` backups (`gitBackup.snapshot.redactWorkspacePaths` applies to local references); restored Installations clear bindings and Exchange claims and require `sorage project bind` plus `sorage exchange material-revalidate`. Clean up disposable local Exchange staging files before closeout without deleting Sorage's Installation state.
- **Owner library artifacts (Haeryong)** are Haeryong unpublished drafts, published library versions, reader reviews, notes, authoring session IDs, and local SQLite state external to the repository — never tracked canonical documents and never promotion sources for `evidence/aquarium/`; clean up disposable local authoring or `$stack-diagram` staging outputs under [artifact-cleanup.md](../../plugins/aquarium/references/artifact-cleanup.md) without touching Haeryong's library state.
- **Promoted evidence** is an exceptional reviewed, bounded, non-sensitive structured projection created only for a named downstream consumer when canonical evidence cannot express the required fact clearly enough.

Historical Orca artifacts retain their original provenance and do not authorize new Orca dispatch.

Ignored runtime logs, excerpts, transcripts, reports, provider stdout or stderr, session identities, timestamps, usernames, home paths, credential paths, and Podway databases never become tracked documentation. Historical captured evidence uses `aquarium.promoted-evidence/v1`; new Mulgae live-source evidence uses `aquarium.promoted-evidence/v2` below `evidence/aquarium/` unless repository guidance declares another relative root.

## Review Evidence

A task-owned Mulgae review is operationally complete only when its source identity, scope and consistency are verified, coverage is complete, publication is committed, the findings query succeeds, and native status is terminal. The [Mulgae review contract](../../plugins/aquarium/references/mulgae-review-contract.md) counts each completed new root once; existing historical composites retain their original verified lineage. CI failure still consumes that round. Approval separately requires passing CI, the owning workflow's completed finding dispositions, and a criterion-level completion assessment with no unmet or unverified requirement. Standalone Mulgae Review uses the same native lifecycle without handler mutation. Herdr Review requires native reviewer identity, submission/activity correlation, every expected child report and the main synthesis under its separate supervision contract. Retain child roles, statuses and available report references, including UI coverage when applicable. A missing required child report leaves the operation incomplete; idle or done alone is insufficient. Standalone `$aquarium:herdr-review-repeat` dialogue outcomes (`AGREED`, `DEADLOCKED`, `NEEDS_USER_DECISION`, `USER_LIMIT_REACHED`) are separate consensus records and never substitute for a Static Review operation, technical `APPROVE`, workflow acceptance, or an assessment ordinal. Subagent Review is complete only after all three base reviewers and the UI specialist when applicable report on the same target and Brief. It retains their actual host provenance and supplies no backend CI or immutable capture guarantee. Structured extraction status is an independent quality axis and does not replace accepted reports or completion conditions.

Provider findings are hypotheses. Aquarium checks them against current requirements, code, callers, tests, and ownership before remediation or deferral. A changed target makes prior review evidence stale unless the owning contract explicitly permits the narrow change.

## Check Evidence

Repository instructions and task runners select required commands. Gaori may wrap a known command but never chooses an unknown gate, changes authorization, or replaces the child exit code. The [Gaori integration contract](../../plugins/aquarium/references/gaori-integration.md) separates that result from execution and extraction failures and from Aquarium acceptance. Read-only Gaori `--json` observations apply exact-schema-value dual-read decoding across `v0.1.20+` and `v0.2.x` and fail closed on unrecognized schemas or `gaori.error/v1` payloads. A Gaori internal error, decoded `gaori.error/v1` failure, or unknown outcome is not successful verification; `no_match` alone is not a failed check.

Skipped, forbidden, missing, or side-effectful checks remain explicit gaps. A missing prerequisite fails a complete enrolled gate rather than becoming a successful skip.

Development checks establish development-contract evidence. Distribution readiness additionally requires the release owner's exact clean candidate, required distribution gate, reconciled metadata, and verified published artifacts.

## Privacy and Sensitive State

Inspectors exclude known environment, credential, authentication, key, secret, token, binary, oversized, ignored, and symlinked inputs according to their contracts. Reports return normalized status, paths only when necessary, category counts, identifiers, and reason codes rather than raw sensitive contents.

Same-user processes are not operating-system sandboxes. Aquarium's scope restrictions are authorization and instruction boundaries, so repository and organization policies remain authoritative.

Promoted v2 packages bind native selection metadata and consistency, while their manifest and payload hashes protect package integrity. They do not prove unchanged whole-source content. Hardening deferrals additionally require exact native publication and finding membership plus the owning workflow's current source-consistency observation. The shared evidence contract owns both package formats.

For scoped Podway work, bind full selected evidence to the observed attempt,
goal revision and Group. Require Coordinator-proven settlement before replan
or goal revision and current authority before rework. Keep complete original
effect receipts and verified pre/post state for Base-approved writes and
commits. Citation-free criteria still require a substantiated caller evidence
basis. A receipt check grants no new write or commit authority. Under Podway
`v0.2.20` (Store 18), `XREFS` correlation refs (`--context-ref`, bounded ambient
`AQUARIUM_CONTEXT`, and observer-only write-free `context show`) remain
attribution-only hints outside request digests, journals, prompts, and tracked
evidence, while opt-in standalone non-Git `DIRWS` workspaces (`podway.workspace/v4`)
enforce pre-canonicalization symlink-leaf, `.git`-enclosure, and `/` containment
guards with Git-only `publication_lock` and `$use-podway`-only `workspace remove`.
