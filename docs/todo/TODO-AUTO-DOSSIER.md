# Auto-Dossier Creation, Independent Review, and Commit Podway v3 Workflow Dossier

## Authority, status, and non-authority statement

The sole consumer is [`EPIC-059`](../roadmap/README.md#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow). [The canonical roadmap](../roadmap/README.md) alone owns Epic and Task identity, ordering, dependencies, and lifecycle status. This temporary execution SOT owns detailed technical scope, per-task checklists, safety invariants, and verification gates under the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) and [Aquarium Release Policy](../ops/release-policy.md).

**Status: `In Review (TASK-282 and TASK-283 committed; TASK-284 handoff prepared, pending Whole-Epic Validation and Master acceptance)`.**

**Non-authority statement:** This dossier is planning documentation only. It grants **zero** authority to edit skills, references, Python helpers, or tests, mutate Podway workspaces, run VM suites, or create Git commits. Every operational boundary requires separate explicit authorization at execution time.

## Goal, rationale, and breaking-change classification

Eliminate the current missing-dossier friction in [`epic-execution-sot.md`](../../plugins/aquarium/references/epic-execution-sot.md) where `$aquarium:epic-handler` and `$aquarium:epic-squad` either nag for a two-step composite-SOT waiver or divert into `$aquarium:new-feature` and force a new conversation before Epic planning can resume.

Instead, introduce an **`execute`-mode in-flow Auto-Dossier Synthesis, Independent Review, and Commit** workflow by **generalizing the proven `EPIC-056` (`$aquarium:tool-adoption`) same-conversation continuation pattern on the existing managed `aquarium-design-v3` Procedure** (qualified on `Podway >= v0.2.20` Store 18 from [`EPIC-058`](../roadmap/archive/README.md#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces) with optional `XREFS` `--context-ref` pass-through), without adding a 6th Podway Procedure family or altering `procedure-binding-v3.schema.json`:

1. **Strictly `execute`-only outside Plan Mode (`podway-integration.md`):** In `plan-only` / Plan Mode, a missing threshold-meeting dossier is reported as a read-only discovery gap with **zero** Podway or repository mutations.
2. **Pre-session discovery & one pre-planning confirmation (`P01`):** Before any Podway session starts, the Coordinator inspects canonical sources read-only. If an Epic meets the dossier creation threshold (`>= 3` member tasks or `>= 3` requirement-bearing canonical documents) and has no declared dossier, it requests **one concise pre-planning confirmation** disclosing Auto-Dossier drafting (via `EPIC-057`'s `host-runtime-adapter.md` or Herdr), independent review, exact-diff confirmation before `$aquarium:task-commit`, temporary `aquarium-design-v3` session + caller-owned post-completion `archive` before `T01`, and the **composite-SOT waiver fallback** if Master declines Auto-Dossier.
3. **In-flow `aquarium-design-v3` Auto-Dossier phase (`DOSSIER_PREP`):** Runs once before `P03` (never repeated per Task `T02..Tn`), delegates thin integration dossier synthesis + independent review against original canonical sources, obtains Master's exact-diff acceptance and one-time `$aquarium:task-commit` approval (`roadmap-reconciliation.md`), completes the `aquarium-design-v3` session, and performs **caller-owned post-completion disposition and `archive`** so `.podway/` is clean before `T01` starts.
4. **Clean `P01 → P02`/`P02D` → `P03` re-entry in the same conversation:** With the committed dossier path and commit SHA in hand, the Coordinator re-enters `P01` (binding the committed dossier as resolved SOT) and `P02`/`P02D` (binding early `EE` / Channel planning required for `P04`) before continuing into `P03` Epic planning and separate Delivery plan/envelope approval.

### Breaking-change classification

**Non-breaking** under [Aquarium Release Policy](../ops/release-policy.md). **Target timing: post-`v0.1.24` (after `EPIC-053`, `EPIC-057`, and `EPIC-058`).**

- **Zero Podway v3 asset or schema churn:** All `21` shipped Podway `v3` YAML files (including all `5` managed pairs under `plugins/aquarium/assets/podway/procedures/` and all packaged Goal/Validation pairs), all `8` reusable JSON files, `known-sources-v3.json`, `procedure-binding-v3.schema.json`, and `adaptive_admission.py`'s closed 5-family / 8-entrypoint rules remain **100% byte-identical**.

## Core safety invariants and continuation design

### 1. Synthesize, never invent (fail-closed semantic-gap guard & slot release)

- Auto-Dossier consolidates **already-decided, scattered canonical truth** (roadmaps, specs, architecture docs, ADRs, ops runbooks) into a thin integration map (`TODO-<SLUG>.md` + `docs/todo/README.md` entry + `Detailed SOT` link in the canonical roadmap).
- If canonical discovery or independent review (Evaluator, `subagent-review`, or `herdr-review`) reveals **missing or contradictory product decisions**, broken declared dossier links, or unresolved external owners, Auto-Dossier **fails closed** without committing, performs **caller-owned session finalization/disposition (recording the explicit abort disposition rationale, e.g., `not_required` when zero repository mutations remain) and `archive`** (releasing the worktree's `.podway/` slot cleanly so a successor Design session is never blocked!), and routes to full Design (`$aquarium:new-feature` / `$aquarium:refactor` / Ouroboros) or Master.

### 2. Threshold discipline, exact-diff acceptance, and waiver fallback (`ADR-0005`)

- Small Epics below the creation threshold (`< 3` tasks and `< 3` requirement-bearing docs) stay lightweight with no forced ceremonial dossier unless Master explicitly requests one.
- Auto-Dossier never mutates Podway or commits files before Master confirms entering `DOSSIER_PREP` (`podway-integration.md`).
- Committing the reviewed dossier requires Master's **exact-diff acceptance and one-time `$aquarium:task-commit` grant** (`task-commit/references/roadmap-reconciliation.md`, recording `Aquarium-Workflow: aquarium:new-feature` matching `EPIC-056`'s `aquarium-design-v3` convention).
- If Master declines Auto-Dossier before start, or declines committing the drafted dossier after review, the workflow stops cleanly without committing, releases any opened `aquarium-design-v3` session via caller-owned disposition + `archive`, and falls back to the existing **composite-SOT waiver review** (or stops cleanly if waiver is also declined).

### 3. Single-worktree `.podway/` slot release & caller-owned `archive` (`podway-integration.md`)

- Because Podway allows at most one active session per Git worktree, `DOSSIER_PREP` runs strictly before `T01` begins.
- After `aquarium-design-v3` finishes (`completed` or aborted on semantic gap / declined commit), **disposition and `archive` are executed strictly by the caller after session completion** (never embedded inside Podway's `closeout` node itself; or via approved disposed-terminal successor archive on `T01` `start`), guaranteeing zero session conflict when `T01` (`epic-{handler,squad}-goal-v3`) opens.
- **Podway opt-out parity:** When the user explicitly opts an Epic out of Podway before session start, the identical Auto-Dossier sequence runs natively (`P01.5`: pre-planning confirmation → subagent/Herdr draft → independent review → exact-diff Master approval & `$aquarium:task-commit` → `P01`/`P02`/`P03` re-entry) with zero `.podway/` reads or writes.

### 4. Exact-phase execution flow (`P01 → DOSSIER_PREP → P01/P02 → P03`)

1. **`P01` (Read-only discovery, zero mutation):** Confirm `execute` mode outside Plan Mode; inspect canonical roadmap, requirement-bearing sources, and dossier threshold. If missing dossier meets threshold, request Master's pre-planning confirmation (disclosing waiver fallback).
2. **`DOSSIER_PREP` (Same-conversation `aquarium-design-v3` continuation):**
   - Start managed `aquarium-design-v3` omitting `target.design.caller` (matching `EPIC-056`'s proven pattern so `design_return` does not emit `new-conversation-required` on the committed continuation path; passing optional `XREFS` `--context-ref` when launched under an Initiative).
   - Delegate thin dossier synthesis (`TODO-<SLUG>.md` + `docs/todo/README.md` + `Detailed SOT` link) to a subagent (`host-runtime-adapter.md`) or Herdr writer (no commits).
   - Run independent review (Evaluator / `subagent-review` / `herdr-review`) verifying source fidelity, link validity, and zero invented requirements.
   - On semantic gap -> fail closed, complete/dispose/archive session via caller, and route to full Design / Master.
   - Present exact reviewed dossier diff to Master -> on acceptance + commit grant, commit via `$aquarium:task-commit` (`Aquarium-Workflow: aquarium:new-feature`) and complete `aquarium-design-v3`.
   - Caller executes post-completion disposition + `archive` so `.podway/` is empty.
3. **`P01 → P02`/`P02D` → `P03` re-entry (same conversation):** Re-enter `P01` with the committed dossier path and commit SHA as resolved SOT, execute `P02`/`P02D` (binding early `EE` and any Squad Channel planning required for `P04`), and proceed into `P03` Epic planning + separate Delivery plan/envelope approval before `T01`.

## Planned task breakdown (`TASK-282`–`TASK-284`)

### TASK-282: Revise `epic-execution-sot.md` and pre-planning/design/commit contracts for `execute`-only in-flow Auto-Dossier via `aquarium-design-v3`

- **Deliverables:**
  - [x] Update `plugins/aquarium/references/epic-execution-sot.md` to generalize `EPIC-056`'s proven `aquarium-design-v3` same-conversation continuation (omitting `target.design.caller` so `design_return` permits same-conversation continuation on the committed path) for `execute`-mode missing-dossier synthesis → independent review → exact-diff Master approval & `$aquarium:task-commit` → caller-owned post-completion `archive` → `P01`/`P02`/`P03` re-entry, preserving below-threshold lightweight handling, waiver fallback on decline, fail-closed semantic-gap stop + explicit abort disposition rationale (e.g., `not_required` when zero edits remain) & `.podway/` slot release, Plan Mode / `plan-only` zero-mutation boundary, Podway opt-out `P01.5` parity, and the `$aquarium:tool-adoption` Stage 1 exception.
  - [x] Update `plugins/aquarium/references/podway-integration.md`, `plugins/aquarium/references/ouroboros-integration.md`, `plugins/aquarium/skills/new-feature/SKILL.md`, and `plugins/aquarium/skills/task-commit/references/roadmap-reconciliation.md` to align the generalized `aquarium-design-v3` Auto-Dossier continuation, pre-planning approval boundary, caller-owned post-completion `archive`, and exact-diff design-commit grant cleanly without altering any shipped Podway `v3` YAML/JSON asset.
  - [x] Update `plugins/aquarium/skills/epic-handler/references/planning-and-approval.md`, `plugins/aquarium/references/epic-squad-collaboration.md`, `plugins/aquarium/references/epic-squad-execution.md`, and `plugins/aquarium/references/plan-handoff.md` to wire `P01 → DOSSIER_PREP → P01/P02 → P03` cleanly while keeping every `SKILL.md` body strictly `< 24,000` B (`<= 20,000` B target) and keeping `epic-validator` compatible for later `EPIC-046`.
  - [x] Pass `ruby tests/validate.rb` and `make test`.

### TASK-283: Add unit and Podway `v0.2.20` compat/qualification coverage and synchronize canonical documentation

- **Deliverables:**
  - [x] Verify all `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, and `procedure-binding-v3.schema.json` remain **100% byte-identical**.
  - [x] Extend `tests/unit/test_adaptive_*_v3_unit.py`, `tests/verify_podway_compatibility.py`, and `tests/podway_runtime_qualification.py` to qualify `aquarium-design-v3` (with optional `XREFS` `--context-ref`) → caller-owned post-completion `archive` → `T01` (`epic-{handler,squad}-goal-v3`) zero-collision transition and semantic-gap abort + slot release on `Podway v0.2.20` (Store 18).
  - [x] Update `docs/specs/{workflow-contracts,agent-orchestration}.md`, `docs/architecture/workflow-runtime.md`, and `docs/implementation-tips/changing-procedures.md`.
  - [x] Pass `make test`, `ruby tests/validate.rb`, `inspect_docs.py`, `git --no-pager diff --check`, and disposable `/tmp` official `v0.2.20` `make test-podway-compat`.

### TASK-284: Complete qualification handoff, CHANGELOG entry, and close `EPIC-059`

- **Deliverables:**
  - [x] Execute any separately authorized VM verification covering `aquarium-design-v3` Auto-Dossier → caller-owned `archive` → `T01` handoff and hand off Master's manual functional verification (missing-dossier auto-draft/review/exact-diff commit in `epic-handler` and `epic-squad`, `P01`/`P02`/`P03` re-entry, waiver fallback on decline, semantic-gap escalation + slot release, `plan-only` zero mutation, and Podway opt-out `P01.5` parity).
  - [x] Record concise non-breaking `EPIC-059` entry under the open post-`v0.1.24` `Unreleased` section of `CHANGELOG.md`.
  - [ ] Obtain Master's overall `EPIC-059` acceptance, replace `Detailed SOT` with `Canonical Outcomes`, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-AUTO-DOSSIER.md`.

## Verification checklist

| Gate / Category | Required Evidence & Pass Criteria | Status |
| --- | --- | --- |
| **(a) Byte-identical v3 preservation** | All `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, and `procedure-binding-v3.schema.json` remain byte-identical; `ruby tests/validate.rb` passes cleanly. | [x] Verified (TASK-282, TASK-283) |
| **(b) Offline unit, docs & Podway `v0.2.20` compat** | `make test`, `inspect_docs.py`, `git --no-pager diff --check`, and disposable `/tmp` official `v0.2.20` `make test-podway-compat` pass, proving `aquarium-design-v3` → caller-owned `archive` → `T01` zero-collision transition and semantic-gap slot release. | [x] Verified (TASK-283; disposable /tmp official v0.2.20 make test-podway-compat passed and cleaned up) |
| **(c) Master's functional verification** | Master independently verifies `execute`-only in-flow missing-dossier drafting, independent review, exact-diff commit, same-session `P01`/`P02`/`P03` continuation, waiver fallback, semantic-gap slot release, `plan-only` zero mutation, and Podway opt-out parity. | [ ] Handed off to Master (unverified until Master confirms; no UTM VM suite authorized under non-breaking classification) |

## Non-goals and dossier closeout

Do not add a new Podway Procedure family, modify shipped Podway `v3` YAML/JSON files or `procedure-binding-v3.schema.json`, permit Auto-Dossier to run in `plan-only`/Plan Mode or invent missing product decisions, bypass Master's exact-diff design-commit grant, or force ceremonial dossiers on below-threshold small Epics. At `TASK-284` closeout, promote `Canonical Outcomes`, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-AUTO-DOSSIER.md` within the approved closeout envelope.
