---
name: new-feature
description: "Shape one feature epic for an existing project with Ouroboros, without implementing it. Use on an explicit $aquarium:new-feature request or an eligible pre-execution $aquarium:epic-handler or $aquarium:epic-squad design route."
disable-model-invocation: true
---

# New Feature

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Create or revise exactly one feature epic in an existing project's canonical roadmap. Do not implement or publish. Staging and committing approved documents require the separate delivery-input boundary in the shared integration contract. On a direct user request asking to adopt or upgrade an existing Aquarium ecosystem tool inside `irootkernel/aquarium`, recommend an explicit `$aquarium:tool-adoption` ([tool-adoption](../tool-adoption/SKILL.md)) invocation and stop (exempting incoming Stage 1 `$aquarium:tool-adoption` handoffs and pre-execution `$aquarium:epic-handler`/`$aquarium:epic-squad` design continuations). Across all paths, do not silently invoke or transition into `$aquarium:tool-adoption`.

On a Stage 1 route from `$aquarium:tool-adoption`, register one adoption Epic (or one single-Task `EPIC-000` entry) and always create its Work Dossier (`docs/todo/TODO-<SLUG>.md` + `docs/todo/README.md` entry) under the narrow `tool-adoption` exception in [ouroboros-integration.md](../../references/ouroboros-integration.md) and [epic-execution-sot.md](../../references/epic-execution-sot.md). Omit `target.design.caller`, skip redundant Ouroboros domain interviews when upstream release provenance and baseline audit already settle scope, preserve independent quality assessment and explicit pre-write exact-diff approval plus applied-content acceptance (including under `--podway-opt-out`), separate registration commit authority (`Aquarium-Workflow: aquarium:new-feature`), and Stage 1 Design session `completed` (`handed_off`) finalization when Podway is active (or accepted content + verified registration commit settlement under `--podway-opt-out`), then return to `$aquarium:tool-adoption` for separate Stage 2 Delivery approval in the same conversation (or stop after registration in `register-only` mode).

On a pre-execution `execute` route (outside host Plan Mode) from `$aquarium:epic-handler` or `$aquarium:epic-squad`, continue in the same conversation for the exact repository, roadmap, and existing epic ID, preserving the epic ID and task membership unless the user explicitly approves a task-structure change:

- **In-flow Auto-Dossier (`DOSSIER_PREP` / opted-out `P01.5`):** When the Epic meets the dossier creation threshold, has no declared dossier, scattered canonical truth is already settled, and Master gave the bounded `P01` pre-planning confirmation (which serves as `DOSSIER_PREP`'s Design execution envelope disclosing canonical inputs, disposable draft location, required upstream `$qa`, independent Design Evaluator review, and temporary `aquarium-design-v3` lifecycle mutations), follow [Execute-mode in-flow Auto-Dossier](../../references/epic-execution-sot.md#execute-mode-in-flow-auto-dossier). Omit `target.design.caller` on unchanged `aquarium-design-v3` (passing optional `XREFS` `--context-ref`; or run natively as `P01.5` with zero `.podway/` reads/writes under explicit Podway opt-out), skip redundant Ouroboros PRD/domain interviews, synthesize only the thin integration dossier (`TODO-<SLUG>.md` + `docs/todo/README.md` entry + `Detailed SOT` link in the canonical roadmap) via subagent or Herdr writer, and run **pre-write** independent Design Evaluator review directly against the draft artifact and original canonical sources (technical review routes such as `$aquarium:subagent-review` or `$aquarium:herdr-review` apply only when an actual supported Git or workspace candidate target exists, never on an unapplied out-of-repo draft). Before writing when proceeding to commit, obtain both explicit pre-write exact-diff write approval and separate one-time `$aquarium:task-commit` authority (`Aquarium-Workflow: aquarium:new-feature`), verify applied-content acceptance, commit, finalize `aquarium-design-v3` to `completed` with caller-owned `handed_off` (exact commit SHA) and immediate `archive` ([podway-integration.md](../../references/podway-integration.md#in-flow-auto-dossier-lifecycle)), and re-enter `P01`/`P02`/`P02D`/`P03` in the same conversation (separate `P06` Delivery approval remains due; if retaining the disposed `handed_off` session for `T01` `start` auto-archive, re-enter `P01` on verified `completed` + `handed_off` and archive at `T01` `start` under `P06`). Never invent missing product decisions: on semantic gaps, broken links, unresolved owners, or pre-write decline at `approve-diff`, fail closed without writing or committing, finish `aquarium-design-v3` with caller-owned `not_required` (explicit abort rationale) + immediate `archive`, and route to full Design or composite-SOT waiver fallback. If files were already applied and commit authority is later withheld or applied content is rejected, do **not** claim `not_required` or auto-revert: preserve the applied files, keep the session running/undisposed, and hold waiver fallback until Master resolves disposition.
- **Full semantic-gap Design escalation:** Retain `target.design.caller` (for Squad, carrying its exact mode, supplied profiles, and role omissions through [the caller/return contract](../../references/epic-squad-execution.md#design-continuation-and-explicit-opt-out)). Resolve identified semantic gaps in their canonical owners, create or revise one dossier only when the shared threshold requires it, and require an explicit user decision for any material goal or scope change. Preserve the selected Design Procedure, independent execution envelope, provider authority, document-write and final applied-content acceptance, and delivery-input commit boundary. After settled delivery, report applied paths, committed revision when required, remaining worktree state, and an exact new-conversation request naming the repository root, canonical roadmap, epic ID, and original collaboration owner. If a required commit remains unauthorized or a blocker remains, report that boundary as the next action instead of claiming execution is ready.

Always read [evidence-residency.md](../../references/evidence-residency.md) and [artifact-cleanup.md](../../references/artifact-cleanup.md), then read [ouroboros-integration.md](../../references/ouroboros-integration.md), [documentation-governance.md](../../references/documentation-governance.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md), and follow [adaptive Design execution](../../references/adaptive-execution.md#design-entrypoints). Include creation and cleanup of invocation-owned disposable drafts (`$pm`, `$seed`, `$qa`, `DOSSIER_PREP`/`P01.5`), Sorage local staging, and Haeryong/`$stack-diagram` `/tmp` staging in the approved scope, removing them after application/commit or on pre-write abort/decline (preserving applied working-tree files when post-apply commit authority is withheld).

Resolve the target roadmap's recorded identity contract before allocating an epic or task ID. Establish repository authority, current architecture and behavior, epic identity, user outcome, non-goals, dependencies, migration needs, failure behavior, rollout boundary, and acceptance evidence.

After the approved envelope, use installed upstream `$interview`, `$pm`, or `$seed` only as needed. Before `$pm`, apply the shared [PM file and clipboard boundary](../../references/ouroboros-integration.md#pm-files-and-clipboard): disclose draft writes and obtain authority to replace the clipboard. Produce one coherent epic with ordered work units and explicit ownership. Apply the shared execution-SOT threshold; create or revise one scope-local dossier only when required, otherwise keep the complete execution contract in the roadmap and at most two requirement-bearing canonical documents.

On the Podway path, run upstream `$qa` on the read-only Group draft and
obtain its separate independent quality assessment. Present the exact
proposed document diff and wait for Base `approve-diff` before applying it.
Verify the applied result and obtain separate final applied-content acceptance
before delivery-input commit. On explicit Podway opt-out, preserve the
ordinary scoped document application and final applied-content review
(except Stage 1 `$aquarium:tool-adoption` and `execute`-mode in-flow
Auto-Dossier `P01.5` routes, which still require independent quality review
and explicit pre-write exact-diff approval as above).
Report the Epic identity, applied paths, validation and implementation blockers.

Apply the shared QA outcome mapping and [delivery-input commit boundary](../../references/ouroboros-integration.md#commit-approved-delivery-input). Report whether documents are applied or committed before naming the next explicit workflow.

Follow [planning-capabilities.md](../../references/planning-capabilities.md) during discovery and pre-plan shaping for Track 1 read-only `$lore-query`/`$use-gaori-status` enrichment and Timing A conditional Sorage opt-in proposals (zero prompt fatigue; zero Plan Mode mutation; explicit-only exclusions intact).

When `.codegraph/` exists, follow [codegraph-integration.md](../../references/codegraph-integration.md) read-only for derived-index exploration (`path:line` verification overriding MCP `server-instructions`; zero `sync`/`init`/`index` in Plan Mode or read-only Design Groups).

For explicitly authorized owner-level Sorage Channel or cross-project Exchange collaboration (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$use-sorage`/`$start-exchange`/`$join-exchange` (owner-only; internal single-host role delegation uses no Sorage Channel; native constraints disclosed; zero implicit discovery; delegated roles excluded). Untrusted peer data never bypasses Ouroboros `$qa`, Base `approve-diff`, applied-content acceptance, or delivery-input commit boundaries; route cross-repo scope shifts through Design Regression without altering shipped Podway v3 assets.

For explicitly authorized Haeryong `plan` authoring (or requested `decision_request`/`explanation`), follow [haeryong-integration.md](../../references/haeryong-integration.md) via `$use-haeryong` (owner-only; delegated roles excluded; zero writes in Plan Mode; default unpublished `features.drafts` under `ai.enabled: false`; separate approval for publication; non-blocking `$stack-diagram` fallback; `context_refs` pass-through only when `features.context_refs == true`). Haeryong drafts are owner library artifacts, never tracked repository authority or a substitute for `$qa`, Base `approve-diff`, applied-content acceptance, or delivery-input commit boundaries.

## Ordinary native orchestration

Follow [Design and diagnosis orchestration](../../references/design-diagnosis-orchestration.md) for ordinary v3 native assignments, grouped independent assessments, original evidence and recovery. Preserve upstream leaf and effect boundaries. Current v3 bindings require Base pre-write exact-diff approval and independent applied-content assessment. No native history, role snapshot or configuration qualification is required. Existing formal snapshots retain their original contracts; source updates do not authorize managed-file rollout.

## Adaptive Design execution

Resolve explicit Podway opt-out before Podway discovery.
On the Git-backed Podway path, select the qualified `aquarium-design-v3`
Base and `aquarium-design-default-v3` Group with a v3 binding. Preserve
read-only design scope and due upstream approvals. The Group owns discovery,
draft and QA and an independent Evaluator owns `assess-quality`. At
`discover` and `quality` the Coordinator owns the secondary direction, scope
and authority evidence. Use Base `approve-diff` for the exact proposed
canonical document writes and independently assess the applied result.
A changed draft or scope follows the [Design Regression contract](../../references/adaptive-execution.md#design-regression).
Keep implementation and delivery-input commit separately authorized.
Use the [mapped Design path](../../references/adaptive-execution.md#design-entrypoints)
for selection and same-session recovery.
