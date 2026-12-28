# Ouroboros Integration Contract

Read this reference and [evidence-residency.md](evidence-residency.md) whenever `new-project`, `new-feature`, `refactor`, or `war-room` is invoked through an explicit request or one of the bounded design routes below, including when Podway is opted out or unavailable. Aquarium owns repository authority, approvals, exact diffs, Podway orchestration, and final artifact application. Installed upstream Ouroboros skills and MCP tools are leaf capabilities: use them for requirements discovery, PM shaping, and QA, but do not copy, emulate, or silently replace them.

Support stable Ouroboros releases `>=0.51.1`. Before the first provider-backed operation, establish the installed CLI version, Codex skill health, MCP registration, and runtime readiness independently. Use the global v3 inspector's `current_home_readiness`, not `all_discovered_homes_readiness`. Require rules and skills in the current Codex home, the matching MCP package, and a `home_binding` to that same home; shared `~/.agents/skills` copies prevent readiness until migrated. A missing or degraded component blocks these Ouroboros-assisted workflows: record the evidence gap and offer repair through `$aquarium:dev-setup-global` or end the workflow. Do not continue without Ouroboros, install it, or refresh it from this workflow.

Configuration checks do not verify an already-running MCP process. After a home switch or registration update, report whether a restart or evidence of the running process's home is still needed. Do not infer quota recovery or clear a persisted pause from a configuration-only success. In 0.53, Seed QA is advisory; preserve the upstream interface without adding a mandatory QA-until-PASS loop.

## Keep Invocation Explicit

These four Aquarium skills require an explicit request, except for two bounded routes:

1. An explicit `epic-handler` or `epic-squad` `execute` request (outside host Plan Mode) may route to `new-feature` in the same conversation before Epic execution under [epic-execution-sot.md](epic-execution-sot.md#execute-mode-in-flow-auto-dossier) along two distinct paths:
   - **In-flow Auto-Dossier (`DOSSIER_PREP` / opted-out `P01.5`):** When an ordinary feature epic meets the dossier creation threshold, has no declared dossier, and scattered canonical truth is already settled, CO obtains Master's one `P01` pre-planning confirmation — which serves as `DOSSIER_PREP`'s bounded Design execution envelope (disclosing canonical source inputs, disposable draft location, required upstream `$qa` when the managed `aquarium-design-v3` QA step runs, independent Design Evaluator review, and temporary `aquarium-design-v3` Podway lifecycle mutations, while still requiring separate pre-write exact-diff approval + separate one-time design-commit grant and carrying zero authority into `P06` Delivery) — and enters `new-feature` on unchanged `aquarium-design-v3` **omitting `target.design.caller`** (passing optional `XREFS` `--context-ref` when applicable; running once before `P03`, never repeated per Task `T02..Tn`). Skip redundant Ouroboros PRD/domain interviews when canonical truth is settled; synthesize only the thin integration dossier via a [host-runtime-adapter.md](host-runtime-adapter.md) subagent or Herdr writer, run **pre-write** independent Design Evaluator review directly against the draft artifact and original canonical sources (technical review routes such as `$aquarium:subagent-review` or `$aquarium:herdr-review` apply only when an actual supported Git or workspace candidate target exists per [review-contract.md](review-contract.md), never on an unapplied out-of-repo draft), obtain both explicit pre-write exact-diff write approval and separate one-time `$aquarium:task-commit` authority (`Aquarium-Workflow: aquarium:new-feature`) before writing when proceeding to commit (plus applied-content acceptance, even under explicit Podway opt-out `P01.5`, overriding the no-displayed-diff scoped-write opt-out rule below), then complete `aquarium-design-v3` with caller-owned post-completion disposition (`handed_off` with exact commit SHA) and immediate `archive` ([podway-integration.md](podway-integration.md#in-flow-auto-dossier-lifecycle)) before same-conversation `P01`/`P02`/`P02D`/`P03` re-entry (or, if a disposed `handed_off` terminal session is retained for `T01` plain `start` auto-archive, re-enter `P01` on the verified `completed` + `handed_off` disposition and archive at `T01` `start` under `P06`). On semantic gap, broken link, unresolved owner, or pre-write decline at `approve-diff`, fail closed without writing or committing, finish `aquarium-design-v3` with caller-owned `not_required` (explicit abort rationale) + immediate `archive`, and route to full Design escalation or composite-SOT waiver fallback. If documents have already been applied and commit authority is later withheld or applied content is rejected, do **not** claim zero-edit `not_required` or auto-revert files: preserve the applied working-tree changes, keep the session running or undisposed per [Commit Approved Delivery Input](#commit-approved-delivery-input), and hold waiver fallback until Master resolves disposition of those applied files.
   - **Full semantic-gap Design escalation:** When discovery or review finds missing or contradictory product decisions, a broken declared dossier link, or an unresolved external owner for that ordinary feature epic, `new-feature` retains `target.design.caller`, skips ceremonial `$interview`, `$pm` (and its clipboard-replacement prompt), and `$seed` passes when the user request and read-only code/canonical-document discovery already settle goal, non-goals, and contract boundaries (invoking those leaves only for genuine unresolved ambiguity, missing product requirements, or unvalidated work specs, while preserving required upstream `$qa` on Podway `v3` `quality` paths), and returns an exact new-conversation request for the original owner after settled delivery.
2. An explicit `$aquarium:tool-adoption` request inside `irootkernel/aquarium` on **Track B** (Tier 2/3 breaking including any `CANONICAL_TRUSTED_SKILLS` alteration, multi-Task `EPIC-NNN`, `squad`, `register-only`, `--with-dossier`, or `Track A -> Track B` escalation) may route Stage 1 to `new-feature` (`aquarium-design-v3` + `aquarium-design-default-v3`, omitting `target.design.caller`) to register one ecosystem tool-adoption Epic or single `EPIC-000` Task and always create its temporary Work Dossier without duplicating Ouroboros's PRD/domain interview when verified upstream release provenance and baseline audit already settle the adoption scope. Tier 1 non-breaking **Track A** adoptions skip `new-feature` and Dossier creation entirely, entering `task-handler` directly on a pre-allocated `EPIC-000` `TASK-NNN`. Even when Podway is explicitly opted out (`--podway-opt-out`), the Track B Stage 1 route still requires independent quality assessment and explicit pre-write exact-diff approval before applying `docs/roadmap/README.md` or Work Dossier changes (overriding the no-displayed-diff scoped-write opt-out rule in [New-feature: apply scoped documents for review](#new-feature-apply-scoped-documents-for-review)).

Each exception supplies the design entrypoint only. The design workflow still requires its own execution envelope (satisfied for `DOSSIER_PREP` by Master's bounded `P01` pre-planning confirmation disclosing canonical inputs, disposable draft location, required upstream `$qa`, independent Design Evaluator review, and temporary `aquarium-design-v3` lifecycle mutations), provider-operation authority whenever an Ouroboros leaf is invoked, Podway lifecycle choices, entrypoint-specific document authority, exact-diff / applied-content acceptance, and any separate commit grant (`Aquarium-Workflow: aquarium:new-feature`), followed, when Podway is active, by Design session `completed` finalization (and caller-owned post-completion `archive` for `DOSSIER_PREP`, or `T01` `start` auto-archive when explicitly retained under `P06`). No handler implementation, Epic execution (`P06` Delivery), or Stage 2 Delivery approval carries over. Other design skills remain explicit-only. An invocation authorizes only its approved goal, repository or non-repository document scope, provider operations, and local writes. It does not authorize `auto`, `run`, `ralph`, or `evolve`, implementation work, external publication, authentication, installation, or transmission of a wider source set. Obtain fresh approval before widening any of those boundaries.

When the user request and read-only code/canonical-document discovery already settle goal, non-goals, and contract boundaries, skip ceremonial `$interview`, `$pm` (and its clipboard-replacement prompt), and `$seed` passes and proceed directly to draft synthesis. Invoke `$interview` only for genuine ambiguity and trade-offs, `$pm` only for unsettled product requirements, and `$seed` only when a validated work specification is required and still missing. Preserve required upstream `$qa` on the Podway `v3` `quality` path so `aquarium-design-v3` and `aquarium-war-room-v3` node contracts stay intact. Keep upstream-generated files in the approved draft location outside the repository. Capture its output as draft evidence, verify it against repository authority, and follow the invoking entrypoint's document-write boundary before applying durable changes.

### PM files and clipboard

Before invoking `$pm`, read its installed contract and disclose its native effects in the execution envelope. PM generates a document and seed handoff files, and its completion step copies the PM document to the system clipboard. Document approval alone does not authorize replacing the clipboard. Obtain authority for that distinct effect before invocation; do not read or save the previous clipboard contents.

Use a supported output or working-directory input to direct generated files to an approved disposable location outside the repository. Confirm the selected upstream operation supports that destination before starting. Record the expected files, any native session residue, and the cleanup boundary in the envelope. If the installed capability cannot honor the approved file or clipboard boundaries, stop that invocation and offer a compatible upstream capability or an explicit change to the envelope. Do not patch upstream files, invent a clipboard-disable option, or silently omit a required upstream step.

Treat returned paths as draft locations, verify them against the approved destination, and inspect the output before proposing canonical documents. Report unexpected writes and stop further mutation. Apply [artifact-cleanup.md](artifact-cleanup.md) to all invocation-owned disposable drafts — not only `$pm` files, but also `$seed`, `$qa`, and `DOSSIER_PREP`/`P01.5` thin-synthesis drafts — removing them immediately after accepted text is applied/committed or on pre-write decline or semantic-gap abort (preserving applied working-tree files if post-apply commit authority is withheld, and leaving native session retention to Ouroboros). Follow [evidence-residency.md](evidence-residency.md) for draft and runtime handling.

## Use Podway as the Outer Workflow

For a Git-backed invocation, use Podway by default through [podway-integration.md](podway-integration.md). `new-project`, `new-feature`, and `refactor` select a qualified Design Procedure through [adaptive Design execution](adaptive-execution.md#design-entrypoints), preferring adequate unchanged `aquarium-design-v3`; `war-room` selects a qualified Diagnosis Procedure, preferring adequate unchanged `aquarium-war-room-v3`, through the same mapped admission and recovery contract. Use the canonical work identity directly without a skill-name prefix. No Aquarium skill owns the session. The current Aquarium invocation observes and advances it while Ouroboros remains Podway-blind and returns only leaf evidence to its caller.
Use each qualified Base with its Default Group. The Group owns read-only draft
and QA, with a separate independent quality assessment. The Base owns exact
pre-write `approve-diff` and authorized document application.

Branch on explicit Podway opt-out and non-Git `new-project` before native discovery, source rendering or initialization. A non-Git `new-project` invocation must not inspect, initialize, or mutate Podway and must not create a Git repository merely to enable Podway. It still follows the same approval and exact-diff rules for its requested output files.

Before the first provider call, show one execution envelope containing canonical identity, current authority, bounded source inputs, every planned Ouroboros operation, every planned Podway mutation, target document paths, and excluded actions. Obtain explicit approval, then create or resume the matching prepared session. Use a verified first-submission successor observation or re-observe before beginning attempt 1 with the approved goal, and coordinate with an explicitly requested host goal under its own creation and lifecycle rules.

Record bounded identifiers, digests, paths, decisions, and evidence gaps in Podway, not full provider prompts, transcripts, source payloads, or generated documents. Verify every provider result locally before recording it. After verifying the exact approved repository artifacts, their digests, repository status, and any required authoritative commit, follow [Finalize Before Reporting Completion](podway-integration.md#finalize-before-reporting-completion). Verify the session is `completed` and apply only a supported terminal disposition before reporting workflow completion or handing off to another workflow. Include the shared finalization report fields, name the next explicit Aquarium skill when follow-up work is needed, and retain the stable artifact reference. Preserve a completed session undisposed when no disposition is supported and report why.

When a later task, epic, or validation workflow needs a different Podway session, follow the existing-session choice in [podway-integration.md](podway-integration.md). Preserve the current session unless the user explicitly authorizes its lifecycle action, deletion, or eligible replacement; never route by prior skill ownership.

## New-feature: apply scoped documents for review

On explicit Podway opt-out or a compatible original scoped-write release, the request can grant creation and revision of that feature's design documents. Capture the actual request reference, repository, roadmap, Epic and exact paths/operations in the existing envelope. Reuse that authority; do not ask for a second application approval. A handler route identifies the work but does not itself grant the separate provider or clipboard effects.

After QA and local adjudication, apply the candidate to the working tree and validate it. Report file links, key decisions and checks. No standalone patch or displayed diff is required. Reflect user corrections within the same scope and rerun affected checks. Read current files before writing and preserve concurrent user edits. Scope expansion, a changed Epic goal or changes to existing Task membership still need their applicable user decision.

Application is reviewable draft delivery. Final design acceptance binds the actual applied files and their SHA-256 values, independently of write authority and Evaluator passage. Do not commit or report implementation readiness before acceptance and any required separately authorized delivery-input commit. A changed accepted file invalidates that content acceptance, not the same-scope write grant. If a rejected design remains applied, report that state; do not reset user files automatically. Record an applicable `not-achieved` or `superseded` outcome through the negative-only Design path, without inventing content acceptance. If rejection follows the current final assessment, refresh that assessment through `reassess` before recording the negative outcome.

The original Design version 13 route retains its original writer and approval contract. Current v3 Podway-backed new-feature uses Base pre-write exact-diff approval. Both Stage 1 `$aquarium:tool-adoption` and `execute`-mode in-flow Auto-Dossier (`DOSSIER_PREP` / opted-out `P01.5`) likewise require independent quality review and explicit pre-write exact-diff approval before applying dossier or roadmap writes, even under explicit Podway opt-out. Provider-generated drafts remain in the approved disposable location; Aquarium applies the locally adjudicated documents.

## Propose Before Applying

Current v3 Design and War Room separate read-only Group drafting and QA from exact-diff Base-approved repository writes. The applicable opted-out and original-release paths retain their own approval rules.

1. Discover authority and create a draft without repository writes.
2. Run the applicable Ouroboros quality pass, adjudicate its output and obtain independent `assess-quality` on the current Podway path.
3. Show the exact target paths and complete proposed diff.
4. Obtain explicit user approval for that exact diff.
5. Re-read the target snapshot, invalidate approval if it changed, apply only the approved diff, and run document validation.

For this exact-diff path, no approval is implied by skill invocation, provider approval, prior plan approval, or approval of a different file. For v3, record Base `approve-diff` and keep independent applied-result review separate.

## Interpret QA Outcomes

Keep the upstream artifact verdict and the quality operation outcome separate.
Preserve the raw `PASS`, `REVISE`, or `FAIL` verdict with the exact draft identity
in the applicable scoped QA evidence. A completed QA operation with output that can be adjudicated
locally records a `pass` check result, including when the artifact verdict is
`REVISE` or `FAIL`.

Record every locally valid unresolved issue in the matching discovery/draft or
investigation/proposal count and list. Select the existing owner route and correct
that evidence or draft before another QA pass. Do not convert artifact `FAIL`
into an operational failure that repeats QA on unchanged input. Zero owner counts
require a documented disposition for every issue; they cannot discard the raw
verdict. Quality acceptance and user approval remain separate.

Failed invocation, missing output, or output that cannot be adjudicated records
`fail` or `inconclusive` with the actual evidence gap. Only supported, authorized
operation recovery may retry unchanged input. A missing recovery path stops the
operation with its exact blocker.

## Commit Approved Delivery Input

After applying the approved documentation diff, report either committed delivery
input or applied documents awaiting commit. If repository policy requires a
commit before delivery, prepare the exact documentation, lifecycle, record, and
release-note candidate and obtain separate one-commit authority. Reuse an existing
grant for that exact candidate; approval of the document diff alone does not
authorize a commit. Hand the accepted candidate to `$aquarium:task-commit` using
its design or diagnostic delivery-input handoff. State explicitly when no task
or epic applies and retain the owning workflow's quality and approval evidence.
On the Podway path, include the current session's continuation from the
[commit handoff requirements](../skills/task-commit/SKILL.md#reconcile-roadmap-context).

Verify the accepted bytes, Git identity, returned commit, and remaining worktree
state before reporting committed delivery input. Without required commit
authority, preserve the applied documents and report the commit boundary; on the
Podway path, leave finalization pending and the session running. The next action
is the explicit commit boundary, not implementation. When repository policy
requires no commit, verify the approved artifacts and report that boundary.

On the Podway path, apply the shared finalization after the verified required
commit, permitted no-commit delivery, or approved no-change result. Observe the
session as `completed` before recording its disposition. For verified delivery
artifacts, record `handed_off` with their paths and digests plus the commit when
required. An approved no-change war-room outcome needs no artificial commit;
record `not_required` after verifying that no durable artifact is owed. Verify
the disposition and include the shared finalization report fields and stable
artifact reference in any downstream handoff. Non-Git outputs remain non-Git.
A design or diagnostic commit grants no authority to implement, push, or publish.
