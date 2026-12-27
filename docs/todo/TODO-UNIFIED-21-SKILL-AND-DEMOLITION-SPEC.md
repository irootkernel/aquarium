# TODO Candidate: Unified 21-Skill Consolidation and Wave 4B Demolition Spec

> **Durable Phase 4 Candidate (Unadopted):** This blueprint specifies the `34 -> 21` skill consolidation and the row-by-row Invariant-to-New-Owner audit across all **`59` shipped `.py` files** (`78,928` total lines) under `plugins/aquarium/` ahead of [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md) Wave 4B (*Aquarium `v0.2.0` demolition & `TIDE` adoption*). It allocates **no** roadmap Epic or Task IDs and authorizes **no** deletion, rename, or refactor during Phase 1 (`EPIC-063`).
>
> **Audited Baseline:** `HEAD=ef8cd365` (`Aquarium v0.1.24` post-release `main`, `34` bundled skills, `59` `.py` files = `78,928` lines; post-baseline `TASK-320` addition `shared/probe_herdr_core.py` `802` lines at `HEAD=a08db44d` recorded as `RETAINED` in §2.2 / §2.6). Retained after `EPIC-063` closeout as a durable input to Wave 4B.
>
> **Governing ADR:** [`ADR-0018`](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md) (single unified four-host plugin in `plugins/aquarium/`, `21`-skill ceiling, `18` general + `3` gated maintainer skills, non-blocking soft capability slots).

---

## Part 1: `34 -> 21` Skill Consolidation Specification

**Accounting Equation:** `34` baseline skills (`15` Class 1 + `13` Class 2 + `6` Class 3) `- 14` retired/absorbed skills (`2` Class 1 + `9` Class 2 + `3` Class 3) `+ 1` new Class 3 skill (`agent-work`) = **`21` surviving skills** (`18` General Workflows + `3` `disable-model-invocation: true` Ecosystem-Maintainer Skills).

### 1.1 ZCode `skills.metadataBudget` Impact (`20,000`-Char Combined Budget)

Measured live from `plugins/aquarium/skills/*/SKILL.md` frontmatter `description` fields at `HEAD=ef8cd365` (shared budget across plugin + `~/.agents/skills/` + `~/.zcode/skills/` per [`skill-invocation-gating.md`](../../plugins/aquarium/references/skill-invocation-gating.md)):

| Metric | Baseline (`34` Skills) | Wave 4B Target (`21` Skills) | Delta |
| --- | ---: | ---: | ---: |
| Total bundled skill count | `34` | `21` | `-13` (`-38.2%`) |
| `disable-model-invocation: true` skills | `28` (`15` C1 + `13` C2) | `17` (`14` general C1/C2 + `3` maintainer C1; `11` retired) | `-11` |
| Combined `description` chars (est. using unmodified surviving descriptions + `223`-char `agent-work`) | `8,616` (`43.1%` of `20,000`) | `5,205` (`26.0%` of `20,000`) | `-3,411` (`-39.6%`) |

*(Note: Individual `description` fields remain strictly `<= 1,024` chars and target `<= 250` chars during Wave 4B rewrite, leaving generous headroom for paired `use-*` skills inside ZCode's `20,000`-char combined budget.)*

### 1.2 Retired / Absorbed Skills (`14` Skills Removed in Wave 4B)

| # | Current Skill | Current Class | Current Desc (chars) | Wave 4B Disposition | Replacement / Absorption Target |
| ---: | --- | --- | ---: | --- | --- |
| 1 | `task-handler` | Class 1 (`dmi: true`) | `453` | **DELETE** | Implicit `$aquarium:agent-work` (direct edits without Podway task ceremony) |
| 2 | `task-plan` | Class 2 (`dmi: true`) | `241` | **DELETE** | Implicit `$aquarium:agent-work` |
| 3 | `task-implement` | Class 2 (`dmi: true`) | `241` | **DELETE** | Implicit `$aquarium:agent-work` |
| 4 | `task-refine` | Class 2 (`dmi: true`) | `315` | **DELETE** | Implicit `$aquarium:agent-work` (+ `$deslop` when requested) |
| 5 | `task-verify` | Class 2 (`dmi: true`) | `253` | **DELETE** | Implicit `$aquarium:agent-work` (+ targeted checks / `Gaori`) |
| 6 | `task-document` | Class 2 (`dmi: true`) | `258` | **DELETE** | Implicit `$aquarium:agent-work` / `$aquarium:document-update` |
| 7 | `task-review` | Class 2 (`dmi: true`) | `307` | **DELETE** | `$aquarium:mulgae-review` / `$aquarium:herdr-review` |
| 8 | `task-close` | Class 2 (`dmi: true`) | `305` | **DELETE** | Implicit `$aquarium:agent-work` + `$aquarium:agent-commit` |
| 9 | `goal-evaluator` | Class 3 | `200` | **DELETE** | Retired together with `map_native_delivery.py` and native delivery binding scripts |
| 10 | `release-qa` | Class 2 (`dmi: true`) | `265` | **ABSORB** | Skill entrypoint removed in Wave 4B (keeping `21` skill dirs); `manage_release_qa.py` temporarily relocates under `release-handler/scripts/` until Wave 4C rescoped [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) replaces it with `--qa-only` + `Haepari` VM receipts and deletes it |
| 11 | `setup` | Class 1 (`dmi: true`) | `155` | **DELETE** | Umbrella retired; invoke `setup-upgrade`, `setup-tools`, `setup-docs`, or `setup-tests` directly |
| 12 | `herdr-review-repeat` | Class 3 | `219` | **ABSORB** | `$aquarium:herdr-review --continue` (preserving unified `WS-9` ledger — see §1.5) |
| 13 | `subagent-review` | Class 2 (`dmi: true`) | `230` | **ABSORB** | Internal host-native review route inside `$aquarium:herdr-review` / workflow evaluation (no standalone skill) |
| 14 | `version` | Class 3 | `192` | **ABSORB** | `$aquarium:status` (single version + doctor report surface) |

Subtotal retired/absorbed: **`14` skills**, **`3,634` description chars** removed (`8,616 - 3,634 = 4,982` chars across the `20` pre-existing surviving skills; `+ 223` chars for `agent-work` = **`5,205` chars**).

### 1.3 Surviving Unified Plugin Skills (`21` Skills in `plugins/aquarium/`)

#### A. General Workflows (`18` Skills)

| # | Target `v0.2.0` Skill | Source `v0.1.x` Skill | Category | Current Class | Baseline Desc (chars) | Key Wave 4B Responsibility & Delta |
| ---: | --- | --- | --- | --- | ---: | --- |
| 1 | `new-project` | `new-project` | Design & Diagnosis | Class 1 (`dmi: true`) | `168` | Greenfield PRD + initial roadmap shaping with Ouroboros |
| 2 | `new-feature` | `new-feature` | Design & Diagnosis | Class 2 (`dmi: true`) | `226` | Feature epic shaping & pre-execution Design continuation |
| 3 | `refactor` | `refactor` | Design & Diagnosis | Class 1 (`dmi: true`) | `146` | Major refactor / behavior-change epic shaping |
| 4 | `war-room` | `war-room` | Design & Diagnosis | Class 1 (`dmi: true`) | `156` | Difficult-bug diagnosis & next work-unit shaping |
| 5 | `epic-handler` | `epic-handler` | Governed Delivery & Validation | Class 1 (`dmi: true`) | `452` | Sequential roadmap epic delivery via lean Podway `v3` + `TIDE` |
| 6 | `epic-squad` | `epic-squad` | Governed Delivery & Validation | Class 1 (`dmi: true`) | `212` | Collaborative multi-role epic execution (native or Herdr + Channel) |
| 7 | `epic-validator` | `epic-validator` | Governed Delivery & Validation | Class 1 (`dmi: true`) | `503` | Cold validation of completed roadmap epic (re-wired in Wave 4C `EPIC-046`) |
| 8 | `initiative-commander` | `initiative-commander` | Governed Delivery & Validation | Class 1 (`dmi: true`) | `228` | Cross-project `INIT-*` orchestration via `DIRWS` + `XREFS` |
| 9 | `agent-work` | *(new)* | Implicit Agent Hygiene | **Class 3** | **`223`** | Direct ad-hoc edits (`< 100` lines MD, `0` lines Python, `0` Podway sessions); see §1.4 |
| 10 | `agent-commit` | `task-commit` | Implicit Agent Hygiene | **Class 3** | `225` | Renamed from `task-commit`; Stage-First `v0.2.0` commit gate (`receipt_gate.py`) |
| 11 | `mulgae-review` | `mulgae-review` | Review & Docs | Class 1 (`dmi: true`) | `221` | Report-only static Mulgae review (+ valid-first `WS-9` reporting & `--resume-run` in 4C) |
| 12 | `herdr-review` | `herdr-review` | Review & Docs | **Class 3** | `193` | Pre-split in [`EPIC-067`](../roadmap/README.md#epic-067-add-post-order-test-stage-timelines-package-hygiene-and-wave-4b-pre-split-foundations) `TASK-328` (`<= 12,500` B router keeping `## Prompt and supervise` Reporting Block inline + `skills/herdr-review/references/`); Wave 4B absorbs `herdr-review-repeat` (`--continue`) + internal subagent procedures into `skills/herdr-review/references/` (`< 24,000` B); preserves unified `WS-9` ledger (§1.5) |
| 13 | `document-update` | `document-update` | Review & Docs | Class 2 (`dmi: true`) | `169` | Scoped canonical doc/guide maintenance without Task ID |
| 14 | `setup-upgrade` | `dev-setup-global` | Setup & Status | Class 1 (`dmi: true`) | `427` | Renamed from `dev-setup-global`; manages `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` & global tools |
| 15 | `setup-tools` | `dev-setup` | Setup & Status | **Class 3** | `222` | Renamed from `dev-setup`; repo tool setup + **`<repo>/config.yaml` scaffolding** from `config.template.yaml` |
| 16 | `setup-docs` | `docs-setup` | Setup & Status | Class 2 (`dmi: true`) | `203` | Renamed from `docs-setup`; **adds root `AGENTS.md` + legacy `CLAUDE.md` merge-and-delete ownership** (§1.6) |
| 17 | `setup-tests` | `test-setup` | Setup & Status | Class 2 (`dmi: true`) | `241` | Renamed from `test-setup`; `aquarium-test-contract/v2` (`EPIC-065` Stage A: 3 disjoint gates `test`/`test-deploy`/`test-release` + `make release`, retired `typescript-bun`/`dist*`/`test-offline`, 7-Point Optimization & Seam Protocol; Wave 4B delegates structural `AQTEST-*` diagnosis to `gaori v0.3.0 doctor --target <repo> --contract --json` via `tide_client.py` while retaining `run_prepared.py`) |
| 18 | `status` | `status` | Setup & Status | Class 1 (`dmi: true`) | `301` | Absorbs `version`; switches to `TIDE-1` live doctor probes (`tide_client.py`) |

#### B. Ecosystem-Maintainer Skills (`3` Skills — `disable-model-invocation: true` + Line-1 Fail-Closed Repo-Admission Guard)

| # | Target `v0.2.0` Skill | Source `v0.1.x` Skill | Category | Gate Contract | Baseline Desc (chars) | Key Wave 4B Responsibility & Delta |
| ---: | --- | --- | --- | --- | ---: | --- |
| 19 | `release-handler` | `release-handler` | Maintainer | `dmi: true` + line-1 repo-admission guard | `209` | Absorbs `release-qa` via `--qa-only`; Wave 4C `EPIC-045` atop `Haepari` VM receipts |
| 20 | `setup-tools-targets` | `dev-setup-bundle` | Maintainer | `dmi: true` + line-1 repo-admission guard | `267` | Renamed from `dev-setup-bundle`; multi-repo explicit manifest setup |
| 21 | `tool-adoption` | `tool-adoption` | Maintainer | `dmi: true` + line-1 repo-admission guard | `213` | Ecosystem tool release adoption via fail-closed repo admission |

*Verification:* `18 + 3 = 21` skills; `4,982` (20 existing surviving descriptions) `+ 223` (`agent-work`) = **`5,205` chars** (`26.0%` of `20,000` ZCode `metadataBudget`).

### 1.4 Exact `agent-work` Contract (Verbatim 223-Character Description & Line-1 Yield Guard)

`agent-work` is a new **Class 3** implicit-allowed skill targeting **`< 100` lines Markdown**, **`0` lines Python**, and **`0` Podway sessions**:

```text
Apply direct ad-hoc code, config, or doc edits with local AGENTS.md context, targeted checks, and gated commit handoff. Not for read-only Q&A, code explanation, sizing, diagnosis, or active Epic/Initiative/Design workflows.
```

*(Verified character length: **`223` chars** — strictly within the `160–240` char Class 3 target and `<= 1,024` char hard limit.)*

**Mandatory Line-1 Active-Workflow / Plan-Mode Yield Guard (ZCode `0.18.0` Safety):**
Because `zcode.cjs 0.18.0` does not enforce `disable-model-invocation: true` at runtime, line 1 of `plugins/aquarium/skills/agent-work/SKILL.md` (immediately after frontmatter) must include a fail-closed yield guard instructing the model to **stop immediately and yield without editing files** whenever:
- the host is in read-only Plan Mode,
- the request is read-only Q&A, explanation, sizing, or diagnosis, or
- an active `epic-handler`, `epic-squad`, `epic-validator`, `initiative-commander`, `new-project`, `new-feature`, `refactor`, `war-room`, or `release-handler` workflow is already executing in the session.

### 1.5 Preservation of `WS-9` and `EPIC-064` Review Contracts Across `herdr-review --continue` and `mulgae-review`

When Wave 4B absorbs `herdr-review-repeat` into `$aquarium:herdr-review --continue` (and retires standalone `subagent-review` into an internal host-native review route inside `$aquarium:herdr-review` / workflow evaluation while retaining `$aquarium:mulgae-review` and explicitly retaining `plugins/aquarium/hosts/claude/agents/subagent-reviewer.md` across Wave 4B as Claude Code's single static read-only subagent-route agent definition), **`herdr-review`, `mulgae-review`, and shared review contracts MUST preserve all `WS-9` (`TASK-308`) and shipped [`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews) invariants intact**:
1. **Unified Pre-Report Evidence Verification Ledger:** Initial and `--continue` repeat reviews share one ledger schema reconciling `F1`, `F2`, ... (and follow-up regressions `R<round>-<n>`) against direct read-only `path:line` source bytes, production callers, boundaries, tests, and canonical authorities (merging `finding-disposition.md` and `herdr-review-repeat.md` § `Disposition and evidence ledger`: `Accepted & Changed`, `Partially Accepted (Goal-Preserving Alternative)`, `Disputed (Not Changed)` for positive `non-goal`/quoted-authority/caller-guard citations, `Agreed Non-Blocking / Deferred` for valid minor future observations tracked as `low-deferred-feedback`/`low-todo-candidate`, and `Needs Master Decision` for genuine scope expansion or product trade-offs).
2. **Active Alternative-Solution Benchmarking:** On every verified `Valid` finding, audit the reviewer's suggested fix for goal preservation, side effects, and architectural fit; actively inspect neighboring modules/helpers for a cleaner or lower-risk alternative; and record a **Recommended Optimal Solution** with rationale rather than copying `smallest remediation`.
3. **Valid-First Curated User Report Ordering:** Present goal verdict (surfacing the `rejected/downgraded Medium+ count` directly next to the top-line verdict) -> prioritized verified `Valid` findings + Recommended Optimal Solutions -> `Needs confirmation` (exact missing runtime/external check) -> separated `Invalid` falsification summary -> Herdr handle & `--continue` continuation metadata, preserving embedded handler route-neutral handoff fields (`review-operation`, `review-evidence-reference`, `backend-check-result=not-provided`, and `rejected count`).
4. **Shipped Route-Differentiated Prompt-Delivery, Single-Ledger Role Pipeline, and Re-Review Invariants (`EPIC-064` / [`INIT-002`](../initiatives/README.md#registry)):**
   - **Direct prompt-delivery invariant:** Deliver the canonical ~1.5–2 KB Reviewer Reporting & Re-Review Block directly in dispatched reviewer prompts while preserving each route's identity: AGY/Codex/ZCode include-in-every-prompt directive plus the single static copy in `hosts/claude/agents/subagent-reviewer.md` (explicitly retained across Wave 4B without duplication); Herdr main embedding plus mandatory forwarding of the `## Prompt and supervise` reporting/stopping rules alongside the Brief to every native child; `herdr-review-repeat` -> Wave 4B `herdr-review --continue` extended `No stubbornness` over-reach/unmandated-preference self-check and non-edit status boundaries; and single-line `LintObjective`-safe `mulgae-review` focus clauses (`change` `449` B, `completion` `465` B, focus-only without meta-instruction overrides), sanitized double-quoted `"..."` `Previous finding responses` excerpts (stripping/replacing internal `"` and never starting with `'`), and the `resume_objective_mismatch` guard forbidding `--resume-run` across changed Brief bytes.
   - **Single-ledger role pipeline without duplicate benchmarking:** Standalone `herdr-review` / `--continue` / `mulgae-review` and Wave 4B `$aquarium:agent-work` build one Ledger and run 3-step optimal solution benchmarking once directly; embedded multi-role workflows (`$aquarium:epic-handler`, `$aquarium:epic-squad`, `$aquarium:epic-validator`, plus Wave 4C `$aquarium:release-handler` with `EV`/`EX`) run `CO` (building one initial Ledger recording reviewer's suggested remedy verbatim and skipping 3-step benchmarking) -> independent report-only `TE`/`EE` (confirming/reclassifying without rebuilding a second Ledger; `EE` out of routine Task-review rounds unless cross-Task contracts, dependencies, downstream premises, Epic scope, or `EE`'s finding are affected) -> `TO`/`EX` (running the 3-step benchmark once and executing authorized `Needs confirmation` checks) -> `CO` (retaining product/architectural inspection, non-recursive tie-breaking, effective priority / `Low` dispositions, and Podway Decisions).
   - **Re-review handoff & Podway `v0.2.20` Disputed Native CI / Verdict Escape Hatch:** Preserve concrete-mechanism precedence over unmandated-hardening omission, positive No-Appeasement & uniform `Low`-deferral envelopes (`docs/deferred-feedback/README.md`, `docs/todo/`), mandatory `ordinal 2+` `Previous finding responses` handoffs (`ordinal 2–3` `work-unit` and `ordinal 4+` `remediation-confirmation`), retained-vs-fresh conditional re-review evaluation anchored to the Stage 1 reporting definition, standalone Advisory Disputed-CI Note, and Podway `v0.2.20` escape-hatch qualification boundaries (qualified zero-diff in-Group `fix-and-review` on packaged `epic-handler`/`epic-squad` across `ordinal 4 -> 5` and `5 -> 6`, managed `task-handler` `herdr`/`waived` `ordinal 4 -> 5` + `ordinals 1–3` Base replan to `record-plan` for `subagent-review`, and managed `epic-validator` `subagent-review` `ordinals 1–3` + Base replan to `capture-baseline` for `waived`; fail-closed unavailable on the five unexercised branches: `epic-validator` in-Group `waive`, `epic-validator` in-Group `herdr`, `epic-validator` `ordinal 4 -> 5`, `task-handler` in-Group `subagent-review`, and `task-goal-control-v3.yaml` `task-plan` Base replan anchor).

### 1.6 `setup-docs` (`CLAUDE.md -> AGENTS.md`) and `setup-tools` (`config.yaml`) Ownership Expansion

- **`$aquarium:setup-docs` (renamed from `docs-setup`):** Absorbs explicit ownership for migrating legacy maintainer `CLAUDE.md` files into canonical root (and applicable directory) `AGENTS.md` files — merging unique durable instructions, verifying byte budget compliance (`<= 12,288` B on Aquarium root), deleting obsolete `CLAUDE.md` files only after verified merge and authorization, and preserving intentional test fixtures (e.g., `tests/vm/fixtures/directory-guidance/src/exports/CLAUDE.md`).
- **`$aquarium:setup-tools` (renamed from `dev-setup`):** Adds opt-in scaffolding of machine-local gitignored `<repo>/config.yaml` from committed `config.template.yaml` (`aquarium.repo-config/v1`), verifying `.gitignore` contains `/config.yaml` and never writing secrets or central workflow state ([`ADR-0018`](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md)).

---

## Part 2: Row-by-Row Invariant-to-New-Owner Audit Across All `59` Shipped Python Files

### Inventory Summary (Verified Live via `find plugins/aquarium -name '*.py' -type f | sort | xargs wc -l` at `HEAD=ef8cd365`)

| Group | File Count | Total Lines | Wave 4B Summary |
| --- | ---: | ---: | --- |
| `plugins/aquarium/hooks/` | `1` | `738` | `RETAINED` + evolved into `receipt_gate.py` (`TIDE-2`) |
| `plugins/aquarium/shared/` | `24` | `45,551` | Heavy Wave 4B demolition: most `adaptive_*.py` ceremony retired to `Podway` / `Sorage` / `RETIRED_THEATER` |
| `plugins/aquarium/skills/*/scripts/` | `25` | `28,876` | Split between `RETAINED` inspectors, `tide_client.py` replacements, and retired `goal-evaluator` / `release-qa` scripts |
| `plugins/aquarium/tools/` | `9` | `3,763` | `RETAINED` core (`aquarium-status` / `aquarium-python`), rewired to `tide_client.py` & `~/.root-kernel/aquarium/` |
| **Total Shipped Python** | **`59`** | **`78,928`** | Exact match with `TASK-303` / `TODO-PHASE1-BEFORE-TIDE.md` baseline |

*Post-TIDE Owner Vocabulary:* `Podway` | `receipt_gate.py` | `tide_client.py` | `4-host MCP adapter renderer` | `Mulgae` | `Gaori` | `Sorage` | `inspect_docs.py`/`seachart` | `RETAINED` | `RETIRED_THEATER`.

### 2.1 Hooks (`1` File, `738` Lines)

| Path (`plugins/aquarium/...`) | Lines | Real Safety / Engineering Invariants | Self-Attestation / Ceremony to Shed | Post-TIDE Owner | Wave 4B Action |
| --- | ---: | --- | --- | --- | --- |
| `hooks/task_commit_gate.py` | `738` | Blocks unapproved direct roadmap-repo `git commit`, 4-host deny payloads; *(pending `TASK-304`: subshell `-c`/`eval` bypasses, `--no-verify`, partial/pathspec flags)* | Relies on `AQUARIUM_COMMIT_GATE` env flag instead of cryptographic staged-tree receipt | `receipt_gate.py` (with `RETAINED` anti-sloppiness shell parser) | **EVOLVE / KEEP** (pair with `tide.receipt/v1` `tree_oid` check) |

### 2.2 Shared Modules (`24` Files, `45,551` Lines)

| Path (`plugins/aquarium/...`) | Lines | Real Safety / Engineering Invariants | Self-Attestation / Ceremony to Shed | Post-TIDE Owner | Wave 4B Action |
| --- | ---: | --- | --- | --- | --- |
| `shared/adaptive_admission.py` | `2,327` | Podway version guard *(lower bound at `ef8cd365`; closed `0.2.x` pending `TASK-307`)*, `context_ref` (`XREFS`) validation, known-source digest check, pair interface check | Legacy v1/v2 dynamic `known-sources-v{version}.json` admission branches & multi-layer JSON self-attestation | `Podway` + `tide_client.py` (version bound via `tool-catalog-v1.schema.json`) | **DELETE** |
| `shared/adaptive_bundles.py` | `1,054` | Non-Git `DIRWS` `0700` permission check, path containment (`contained()`), lock/retention hygiene, SHA-256 integrity | Local bundle manifest choreography duplicating Podway native workspace tracking | `Podway` (`DIRWS` + `PRAGMA user_version` clean-reset admission) | **DELETE** |
| `shared/adaptive_channel.py` | `2,421` | Level-1 / Level-2 Channel disjointness (`channel-mismatch`), per-participant `bodyFile` confinement, `alreadyHandled` ACK idempotency, fresh-handle re-entry | Client-side Channel state-machine simulation & synthetic participant ledger re-validation | `Sorage` (native Channel / Exchange / Handoff contracts) | **DELETE** |
| `shared/adaptive_composition.py` | `1,530` | Import flattening and composition wiring (duplicate-key rejection lives in `adaptive_definitions.py`'s `UniqueNativeLoader`) | Custom DSL importer re-checking v2 `operation-contracts-v2.json` fragments | `Podway` (native Procedure v3 / Group v1 composition) | **DELETE** |
| `shared/adaptive_definitions.py` | `458` | `YAML_SAFE_LOADER` (`CSafeLoader` w/ fallback), `UniqueNativeLoader`, canonical JSON, `(ASSETS, schema_name)` validator cache | Dynamic v1/v2 `operation-contracts-v{version}.json` & `capability-signatures-v{version}.json` loaders + v1/v2 schema table | `Podway` (tiny `yaml_safe_load` helper `RETAINED` in surviving tools if needed) | **DELETE** (extract minimal `yaml_safe_load` only if still referenced) |
| `shared/adaptive_design.py` | `770` | Design-only approval boundary (zero provider/doc execution), approved-target digest checks | Python re-encoding of Design artifact prose/evidence checklists | `RETIRED_THEATER` (owned by `new-project`/`new-feature`/`refactor` + `Podway` v3) | **DELETE** |
| `shared/adaptive_diagnosis.py` | `159` | Diagnostic-only boundary (zero product repair/QA execution), scoped cause route | Synthetic diagnostic-quality JSON envelope checks | `RETIRED_THEATER` (owned by `war-room` + `Podway` v3) | **DELETE** |
| `shared/adaptive_entrypoint.py` | `309` | Workspace kind detection (`git` vs `DIRWS`), lexical path containment, CLI selector syntax validation | Multi-generation (`v1`/`v2`/`v3`) dispatch selector matrix | `Podway` | **DELETE** |
| `shared/adaptive_execution.py` | `16,664` | Pre-Validation `In Review` hold, archived-predecessor check for multi-Epic same-repo Initiatives, conditional UI/review applicability | Massive `16.6k`-line Python state-machine mirroring Podway runtime transitions & role-assignment JSON attestations | `Podway` (`v0.3.0` native runtime) + `Mulgae`/`Gaori` (`TIDE-2` receipts) | **DELETE** |
| `shared/adaptive_finalization.py` | `1,166` | Work identity continuity across approved finalization changes, original source preservation | Redundant Python attestation of finalization source-approval envelopes | `Podway` | **DELETE** |
| `shared/adaptive_native_runtime.py` | `1,744` | Podway runtime version guard *(lower bound at `ef8cd365`; closed `0.2.x` pending `TASK-307`)*, strict JSON decoding, bounded text/identifier checks, definitive refusal classification | Gen2 transport shim wrapping Podway v3 runtime requests | `Podway` (`v0.3.0` native CLI/wire) + `tide_client.py` | **DELETE** |
| `shared/adaptive_predicates.py` | `411` | Closed predicate domain checks, guarded-path expressions | Custom client-side v3 predicate evaluator duplicating Podway engine | `Podway` | **DELETE** |
| `shared/adaptive_preparation.py` | `1,646` | Non-executing source-only preparation, deterministic YAML serialization | Selection/fit-scoring boilerplate & Markdown section extraction ceremony | `RETIRED_THEATER` (`Podway` native procedure templates) | **DELETE** |
| `shared/adaptive_promotion.py` | `713` | Explicit-consent gate before reusable-definition promotion after closeout | Client-side promotion-diff packaging duplicating native Podway library ops | `Podway` | **DELETE** |
| `shared/adaptive_qualification.py` | `4,510` | Guarantee-minima validation, local settlement rework gating, node-count budget (`AnalysisLimit`, `node_budget=200000`) | `4.5k`-line static obligation/qualification proof engine over YAML/JSON prose | `RETIRED_THEATER` (`Podway` schema + `TIDE-2` receipts) | **DELETE** |
| `shared/adaptive_roles.py` | `4,029` | `is_zcode_cli` / `ADR-0012` exclusion, role-slot correlation, `known-sources-v2.json` check | `4k`-line Python role-initialization & assignment-attestation simulation | `Podway` (runtime slots) + `4-host MCP adapter renderer` | **DELETE** |
| `shared/adaptive_squad.py` | `2,789` | Squad profile/pool resolution, collaboration evidence consumption (`DF-006` lives here — retired by deletion) | Client-side Squad mapping & assignment-scope JSON ceremony | `Podway` + `Sorage` | **DELETE** |
| `shared/adaptive_suitability.py` | `1,308` | Pre-start Evaluator target binding, `operation-contracts-v2.json` check | Bootstrap-import suitability checklist theater | `RETIRED_THEATER` | **DELETE** |
| `shared/adaptive_supersede.py` | `543` | Consented atomic preserve-start & same-request recovery (without implicit begin) | Python wrapper over Podway native supersede/recovery ops | `Podway` | **DELETE** |
| `shared/manage_adaptive_procedure.py` | `510` | CLI entrypoint for inspecting/recovering admitted work | Thin wrapper coupling skills to deleted `adaptive_*.py` | `Podway` | **DELETE** |
| `shared/plugin_manifest.py` | `60` | Thin re-export of fail-closed multi-host plugin manifest resolver | None (tiny shim) | `RETAINED` | **KEEP** (or import `tools/aquarium-status/plugin_manifest.py` directly) |
| `shared/prepare_adaptive_procedure.py` | `178` | CLI wrapper for source-only Procedure preparation | Coupling shim over `adaptive_preparation.py` | `Podway` | **DELETE** |
| `shared/promote_adaptive_procedure.py` | `114` | CLI wrapper for consented Procedure promotion | Coupling shim over `adaptive_promotion.py` | `Podway` | **DELETE** |
| `shared/qualify_adaptive_procedure.py` | `138` | CLI wrapper for Procedure qualification | Coupling shim over `adaptive_qualification.py` | `RETIRED_THEATER` | **DELETE** |

**Post-`ef8cd365` Baseline Shared-Module Addendum (`HEAD=e0a6f15d`+, `TASK-320`, [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps) `codegraph` Adoption & Pre-`v0.1.25` Single-Core `[C]` Unification):**
- `shared/probe_herdr_core.py` (`802` lines, added in `TASK-320` after the `59`-file `ef8cd365` snapshot): Stdlib-only non-starting `AF_UNIX` JSON-RPC 2.0 (`hello` + `server.status`) readiness probe for `herdr-core` session sockets (`${XDG_STATE_HOME:-~/.local/state}/herdr-core/<session>/<session>.sock`). Post-TIDE Owner: **`RETAINED`** (`KEEP` across Wave 4B alongside any companion `herdr-core` `[C]` Space/Tab spawn helper introduced by [`TODO-HERDR-CORE-UNIFICATION-AND-C-PREFIX.md`](TODO-HERDR-CORE-UNIFICATION-AND-C-PREFIX.md) ahead of `Aquarium v0.1.25`). Never delete `shared/probe_herdr_core.py` via wildcard `shared/*.py` sweeps in Wave 4B.
- `shared/probe_codegraph.py` (adopted pre-`v0.1.25` under [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps) `TASK-322`–`TASK-325`): Stdlib-only read-only inspector (`aquarium.codegraph-probe/v1`) for optional `colbymchenry/codegraph` CLI version, 4-host `codegraph serve --mcp --no-telemetry` MCP registration, and `.codegraph/` `codegraph status --json` readiness (paired with `references/codegraph-integration.md`, `KEEP`, and `tool-catalog-v1.schema.json` with Aquarium-only `<= 12` / `<= 16384` MCP `maximum` refusal caps removed). Post-TIDE Owner: **`RETAINED`** (`KEEP` across Wave 4B backing `codegraph` `probe_mode: "legacy_inspector"` and the `code-intelligence` soft capability slot). Never delete `shared/probe_codegraph.py` via wildcard `shared/*.py` sweeps in Wave 4B.

### 2.3 Skill Scripts (`25` Files, `28,876` Lines)

| Path (`plugins/aquarium/...`) | Lines | Real Safety / Engineering Invariants | Self-Attestation / Ceremony to Shed | Post-TIDE Owner | Wave 4B Action |
| --- | ---: | --- | --- | --- | --- |
| `skills/dev-setup-bundle/scripts/normalize_manifest.py` | `564` | Strict duplicate-key YAML parsing, read-only external setup-bundle normalization, zero mutation | Legacy v1/v2 bundle compat branches once v2 is sole target | `RETAINED` (moves with `setup-tools-targets`) | **KEEP / RENAME** |
| `skills/dev-setup-global/scripts/inspect_global_tools.py` | `2,342` | Read-only user-global tool inspection, paired-skill checks, symlink safety | Hand-rolled per-tool CLI probing, version regexes, MCP config parsers | `tide_client.py` (`TIDE-1` doctor) + `4-host MCP adapter renderer` | **DELETE / REPLACE** |
| `skills/dev-setup-global/scripts/inspect_ouroboros.py` | `970` | Read-only Ouroboros package and per-Codex-home inspection, path safety | Custom Ouroboros asset verifier outside `TIDE-1` | `tide_client.py` / `RETAINED` minimal upstream check (if Ouroboros stays non-TIDE) | **SLIM / AUDIT** |
| `skills/dev-setup-global/scripts/inspect_skill_inventory.py` | `140` | Git-SHA-pinned safe-path paired-skill inventory selection | None (compact, deterministic helper) | `RETAINED` (consumed by `setup-upgrade` / `tool-adoption`) | **KEEP** |
| `skills/dev-setup/scripts/inspect_tools.py` | `9,360` | SemVer bounds *(closed `podway` `0.2.x` & `mulgae` `0.1.x` preserving `+build` landed in `TASK-307`)*, `sorage_preflight`, strict JSON decoding, no `int()` overflow on huge numeric components | `9.3k`-line bespoke per-tool version/doctor/MCP/preflight scraper | `tide_client.py` (`TIDE-1` doctor) + `tool-catalog-v1.schema.json` + `4-host MCP adapter renderer` | **DELETE / REPLACE** |
| `skills/dev-setup/scripts/project_toolchains.py` | `433` | Static project toolchain declaration reader & bounded inherited-`PATH` observation, repo containment *(sole runtime importer at `ef8cd365` is `inspect_tools.py:8952`)* | Duplicate toolchain detection once `TIDE-1` / `seachart` covers repo probe | `RETAINED` (or `tide_client.py` slot) | **KEEP / SLIM** |
| `skills/docs-setup/scripts/inspect_docs.py` | `843` | Canonical doc profile (`single-scope`/`multi-scope`), symlink checks, roadmap ID/status parity, local link integrity | None (lean read-only structural inspector) | `inspect_docs.py`/`seachart` (`docs-governance` soft slot fallback; moves to `skills/setup-docs/scripts/` in Wave 4B) | **KEEP / MOVE** |
| `skills/goal-evaluator/scripts/bind_claude_delivery.py` | `697` | Correlates Claude SDK Agent delivery to prepared dispatch | Client-side transcript-binding attestation ceremony | `RETIRED_THEATER` | **DELETE** |
| `skills/goal-evaluator/scripts/bind_prepared_delivery.py` | `377` | Recomputes digest binding prepared role + assignment to delivery | Client-side dispatch-binding attestation ceremony | `RETIRED_THEATER` | **DELETE** |
| `skills/goal-evaluator/scripts/map_native_delivery.py` | `2,831` | Parses public native host records without dispatching/accepting | `2.8k`-line fragile host-log/transcript scraper masquerading as proof | `RETIRED_THEATER` (`Podway` + `TIDE-2` receipts replace transcript mapping) | **DELETE** |
| `skills/goal-evaluator/scripts/ordinary_assignment.py` | `69` | Validates/renders ordinary v3 assignment envelope | Retired with `goal-evaluator` & `task-*` leaves | `RETIRED_THEATER` | **DELETE** |
| `skills/goal-evaluator/scripts/ordinary_assignment_v2.py` | `69` | Validates/renders ordinary v2 assignment envelope | Legacy v2 compatibility shim | `RETIRED_THEATER` | **DELETE** |
| `skills/goal-evaluator/scripts/prepare_assignment.py` | `287` | Canonical UTF-8 assignment bytes preparation | Local dispatch-prep ceremony duplicating Podway v3 | `RETIRED_THEATER` | **DELETE** |
| `skills/goal-evaluator/scripts/read_codex_thread.py` | `376` | Reads hydrated Codex thread from explicitly supplied socket | Host-private socket capture retired with `goal-evaluator` | `RETIRED_THEATER` | **DELETE** |
| `skills/goal-evaluator/scripts/render_dispatch.py` | `253` | Deterministic UTF-8 dispatch text rendering + digest | Retired with `goal-evaluator` | `RETIRED_THEATER` | **DELETE** |
| `skills/mulgae-review/scripts/prepare_requirements.py` | `182` | Builds caller-owned native Mulgae input without prose inference; cleanup helper | None (small, honest adapter) | `Mulgae` (kept until `mulgae v0.2.0` natively absorbs) | **KEEP / AUDIT** |
| `skills/release-handler/scripts/inspect_publication_state.py` | `346` | Read-only release publication state & Git ref/object-ID classifier | None (small, fail-closed safety guard) | `RETAINED` | **KEEP** |
| `skills/release-handler/scripts/inspect_release_notes.py` | `508` | Read-only release-note enrollment, SemVer ordering, canonical Git root checks | None (small, fail-closed safety guard) | `RETAINED` | **KEEP** |
| `skills/release-qa/scripts/manage_release_qa.py` | `1,742` | Freezes & validates release-QA evidence hashes & confirmation admission | `1.7k`-line Python QA-evidence ledger replacing real VM/receipt artifacts | `RETIRED_THEATER` (Wave 4B relocates temporarily under `release-handler/scripts/` while removing `release-qa` skill dir; Wave 4C `EPIC-045` deletes it once `--qa-only` + `Haepari` `TIDE-2` VM receipts ship) | **MOVE (4B) -> DELETE (4C)** |
| `skills/subagent-review/scripts/inspect_review_target.py` | `712` | Read-only exact Git target inspection (`staged`/`HEAD`/commit/range), safe UTF-8 decoding | None (reused by `herdr-review` internal subagent route) | `RETAINED` (moves into `herdr-review/scripts/` on `subagent-review` absorption) | **KEEP / MOVE** |
| `skills/task-commit/scripts/source_identity_digest.py` | `52` | Computes native-JSON Mulgae live-source identity SHA-256 | Tiny shim superseded by `tide.receipt/v1` `tree_oid` | `receipt_gate.py` / `Mulgae` | **DELETE / ABSORB** |
| `skills/test-setup/scripts/inspect_testing.py` | `2,594` | Structural test-contract checks, sensitive-path exclusion, language detection, strict JSON *(current count; baseline `2,627` at `ef8cd365`, totals remain baseline; upgraded in `EPIC-065` `TASK-316` to `aquarium-test-setup-inspection.v2`, `2,594` ruff-formatted lines, for `AQTEST-001`..`015` & `.gaori/tester.yaml` `version: 2`, and extended in [`EPIC-067`](../roadmap/README.md#epic-067-add-post-order-test-stage-timelines-package-hygiene-and-wave-4b-pre-split-foundations) `TASK-326` `<= 2,600`L for `run_prepared.py --stage`/`--substages` unwrapping & `make.stage_timing_enrolled`)* | Duplicated structural `AQTEST-*` checks once `gaori v0.3.0 doctor --target <repo> --contract --json` lands in Wave 4A | `Gaori` (`doctor --contract` via `tide_client.py`) + `RETAINED` slim language/waiver fallback in `setup-tests` | **SLIM / DELEGATE TO GAORI** |
| `skills/test-setup/scripts/run_prepared.py` | `236` | Bounded zero-auto-install `mise exec` stage runner, child-reap on interruption (`DF-009`), byte-parity w/ `tests/run_prepared.py` *(extended in [`EPIC-067`](../roadmap/README.md#epic-067-add-post-order-test-stage-timelines-package-hygiene-and-wave-4b-pre-split-foundations) `TASK-326` with `--stage`/`--substages`/`--no-mise` post-order stage timeline output)* | None (essential hermetic execution & stage-timeline guard) | `RETAINED` (moves with `setup-tests`) | **KEEP** |
| `skills/tool-adoption/scripts/audit_tool_adoption.py` | `2,308` | Stdlib-only read-only ecosystem tool-adoption auditor, repo containment, AST constant check | AST/path coupling to `inspect_tools.py`, `inspect_global_tools.py`, `inspect_versions.py`, and `adaptive_*` | `RETAINED` (re-point to `tool-catalog-v1.schema.json` + `tide_client.py`) | **KEEP / REFACTOR** |
| `skills/version/scripts/inspect_versions.py` | `552` | Local version + official GitHub release metadata check without setup | Duplicates `status` + `tide_client.py` version probing | `tide_client.py` (absorbed into `$aquarium:status`) | **DELETE / ABSORB** |

### 2.4 Bundled Tools (`9` Files, `3,763` Lines)

| Path (`plugins/aquarium/...`) | Lines | Real Safety / Engineering Invariants | Self-Attestation / Ceremony to Shed | Post-TIDE Owner | Wave 4B Action |
| --- | ---: | --- | --- | --- | --- |
| `tools/aquarium-python/runtime.py` | `358` | Isolated shared Aquarium Python runtime management without project deps, SHA-256 verification | Migrate path root from `~/.aquarium/` to `${ROOT_KERNEL_HOME:-~/.root-kernel}/aquarium/` (`0700`) | `RETAINED` | **KEEP / MIGRATE HOME** |
| `tools/aquarium-status/aquarium_status.py` | `531` | Production setup status ledger CLI, plugin version, Git identity, language observation | Switch legacy inspector reads to `tide_client.py` (`TIDE-1` `probe_mode: "tide_v1"`) | `RETAINED` (+ `tide_client.py`) | **KEEP / REWIRE** |
| `tools/aquarium-status/install.py` | `813` | User-global `aquarium-status` runtime diagnostics & safe install (`0700`, digest check) | Migrate install root to `${ROOT_KERNEL_HOME:-~/.root-kernel}/aquarium/` at Wave 4C cutover | `RETAINED` | **KEEP / MIGRATE HOME** |
| `tools/aquarium-status/language_inventory.py` | `461` | Bounded read-only repository language declaration scanner (`PubspecLoader`, size caps) | None (clean read-only helper) | `RETAINED` | **KEEP** |
| `tools/aquarium-status/plugin_manifest.py` | `292` | Fail-closed synchronized 4-host plugin manifest resolver | None (authoritative single resolver) | `RETAINED` | **KEEP** |
| `tools/aquarium-status/runtime_entry.py` | `222` | Isolated verified installed entrypoint for `aquarium-status` | None (security/isolation shim) | `RETAINED` | **KEEP** |
| `tools/aquarium-status/status_contract.py` | `376` | Closed schema validation & canonicalization for `aquarium-status` ledger | Extend cleanly for `tide_v1` probe payloads | `RETAINED` (+ `tide_client.py`) | **KEEP / EXTEND** |
| `tools/aquarium-status/status_report.py` | `228` | Read-only report joins (`freshness`, `release_version`, `source_versions`) | Fold in `$aquarium:version` official-release summary on absorption | `RETAINED` | **KEEP / EXTEND** |
| `tools/aquarium-status/status_store.py` | `482` | Locked safe local ledger storage (`0700`, atomic writes, schema upgrade) | Migrate `~/.aquarium/status.yaml` -> `${ROOT_KERNEL_HOME:-~/.root-kernel}/aquarium/status.yaml` at Wave 4C cutover | `RETAINED` | **KEEP / MIGRATE HOME** |

---

### 2.5 Dynamically Loaded `v1`/`v2` JSON Assets & Orphan Directories

Do **not** delete these JSON assets solely on static filename grep results (Trap 8); retire them **atomically in Wave 4B** together with their Python loaders (`adaptive_admission.py`, `adaptive_definitions.py`, `adaptive_roles.py`, `adaptive_composition.py`, `adaptive_qualification.py`, `adaptive_suitability.py`):

| Asset Pattern (`plugins/aquarium/assets/...`) | Live Readers Verified at `HEAD=ef8cd365` | Wave 4B Disposition |
| --- | --- | --- |
| `adaptive/known-sources-v1.json`, `adaptive/known-sources-v2.json` | `shared/adaptive_admission.py:1292` (`f"adaptive/known-sources-v{version}.json"`), `shared/adaptive_roles.py:241` (`v2`) | **DELETE** with `adaptive_*.py` |
| `adaptive/capability-signatures-v1.json`, `adaptive/capability-signatures-v2.json` | `shared/adaptive_definitions.py:361` (`f"capability-signatures-v{version}.json"`) | **DELETE** with `adaptive_*.py` |
| `adaptive/operation-contracts-v1.json`, `adaptive/operation-contracts-v2.json` | `shared/adaptive_definitions.py:340` (`operation_contracts(version)` allows `{2, 3}` only; `v1` read solely by `tests/unit/test_adaptive_bundles_unit.py:1143`), `adaptive_composition.py:335`, `adaptive_qualification.py:241,4426`, `adaptive_suitability.py:1165` | **DELETE** with `adaptive_*.py` |
| `schemas/procedure-binding-v1.schema.json`, `schemas/procedure-binding-v2.schema.json` | `shared/adaptive_definitions.py:42,44` | **DELETE** with `adaptive_*.py` |
| `schemas/procedure-fragment-v1.schema.json`, `schemas/procedure-fragment-v2.schema.json` | `shared/adaptive_definitions.py:43,45` | **DELETE** with `adaptive_*.py` |
| `schemas/promoted-evidence-v2.schema.json` | Separate promoted-evidence contract (outside `adaptive_definitions.py` dynamic v1/v2 loop) | **AUDIT SEPARATELY** (retain unless explicitly replaced by `TIDE-2`) |
| `schemas/tool-catalog-v1.schema.json` | `TASK-302` (`aquarium.tool-catalog/v1`, Draft 2020-12) | **RETAINED** (primary `v0.2.0` catalog contract) |

- **Orphan Untracked Directory:** `plugins/aquarium/tools/aquarium-dev/` contains **only** stale `__pycache__/*.pyc` files (`0` tracked files via `git ls-files plugins/aquarium/tools/aquarium-dev`). Scheduled for untracked local cleanup in `TASK-309`.

### 2.6 Verified Wave 4B / 4C Line-Count Reduction

Computed directly from live line counts at `HEAD=ef8cd365`:
- **Wave 4B Deletions (`62,756` lines at `ef8cd365` baseline):** the `23` `adaptive_*.py` / `*_adaptive_procedure.py` modules in `shared/` (`45,491`L — explicitly **excluding** `shared/plugin_manifest.py` `60`L and post-`ef8cd365` `TASK-320` `shared/probe_herdr_core.py` `802`L, any `[C]` `herdr-core` spawn helper, and [`EPIC-066`](../roadmap/README.md#epic-066-adopt-codegraph-external-code-intelligence-tool-and-remove-aquarium-imposed-mcp-schema-caps) `shared/probe_codegraph.py`) + `skills/goal-evaluator/scripts/*.py` (`4,959`L) + `inspect_tools.py` (`9,360`L) + `inspect_global_tools.py` (`2,342`L) + `inspect_versions.py` (`552`L) + `source_identity_digest.py` (`52`L).
- **Wave 4C Deletion (`1,742` lines):** `skills/release-qa/scripts/manage_release_qa.py` (`1,742`L, retired under rescoped `EPIC-045`).
- **Combined Retired Baseline:** **`64,498` lines** (`81.7%` of the `78,928` shipped Python lines, before adding compact `tide_client.py` / `receipt_gate.py` adapters).

### 2.7 Wave 4B Deletion Verification Command

Run from the repository root during Wave 4B immediately after removing retired modules, legacy `v1`/`v2` JSONs, and `@pytest.mark.legacy_v01_adaptive` tests:

```bash
set -euo pipefail

# 1. Confirm zero surviving imports or dynamic references to deleted v0.1.x modules/assets
#    (rg exits 1 on no matches, 0 on matches, 2 on error — fail on anything other than 1!)
rg_pattern='adaptive_(admission|bundles|channel|composition|definitions|design|diagnosis|entrypoint|execution|finalization|native_runtime|predicates|preparation|promotion|qualification|roles|squad|suitability|supersede)|manage_adaptive_procedure|prepare_adaptive_procedure|promote_adaptive_procedure|qualify_adaptive_procedure|inspect_tools|inspect_global_tools|inspect_versions|map_native_delivery|bind_claude_delivery|bind_prepared_delivery|read_codex_thread|ordinary_assignment|prepare_assignment|render_dispatch|source_identity_digest|known-sources-v[12]|capability-signatures-v[12]|operation-contracts-v[12]|procedure-(binding|fragment)-v[12]'
if rg -n "$rg_pattern" plugins/aquarium tests; then
  echo "ERROR: surviving legacy v0.1.x references found" >&2
  exit 1
else
  rg_rc=$?
  test "$rg_rc" -eq 1
fi

# 2. Confirm exact 21 surviving skill directories and zero tracked or untracked orphan files in aquarium-dev
test "$(find plugins/aquarium/skills -maxdepth 1 -mindepth 1 -type d | wc -l | tr -d ' ')" -eq 21
test -z "$(git ls-files plugins/aquarium/tools/aquarium-dev)"
test ! -e plugins/aquarium/tools/aquarium-dev
find plugins/aquarium -name '*.py' -type f | sort | xargs wc -l

# 3. Verify forward-surviving test core, package validators, and single-scope docs
.venv/bin/python -m pytest -p xdist -n auto --dist worksteal -m "not legacy_v01_adaptive" tests/unit tests/e2e
.venv/bin/python -m pytest -p xdist -n auto --dist worksteal -m "not legacy_v01_adaptive" --ignore=tests/unit --ignore=tests/e2e --ignore=tests/vm tests
.venv/bin/python -I plugins/aquarium/skills/setup-docs/scripts/inspect_docs.py --repository "$(pwd -P)" | \
  .venv/bin/python -c 'import json,sys; d=json.load(sys.stdin); assert d["documentation"]["profile"]=="single-scope" and d["structural_status"]=="conforming" and d["findings"]==[], d'
ruby tests/validate.rb
make test-release
git --no-pager diff --check
```

**Observed `TASK-309` Disposable Removal-Proof Baseline (12 Expected Wave-4B-Only Failures):**
In `EPIC-063` `TASK-309`, running `-m "not legacy_v01_adaptive"` inside a disposable `/tmp` copy with Wave 4B modules, `skills/goal-evaluator/`, and the `54` whole-file legacy suites deleted produced **`0` import-time collection errors**, **`630/630` integration passes**, and **`1,626` unit+e2e passes** alongside **`12` expected Wave-4B-only failures** (intentionally left **untagged** so Wave 4B fixes or updates them atomically rather than deleting live coverage):
1. **`9` failures** in `tests/unit/test_tool_adoption_audit_unit.py::test_live_repository_baseline_all_nine_tools[*]` — `audit_tool_adoption.py` still checks `inspect_tools.py` as part of its repository-identity guard until refactored in Wave 4B.
2. **`1` failure** in `tests/unit/test_setup_package_contracts.py::test_published_plugin_resolves_without_repository` — `local_references.rb` detects surviving plugin doc references to `shared/adaptive_native_runtime.py` until Wave 4B updates those docs.
3. **`2` failures** in `tests/e2e/test_agy_plugin_package_cli.py` — hardcoded `34` skill count vs. `33` when `goal-evaluator/` is deleted ahead of Wave 4B's `34 -> 21` consolidation.
4. **Wave 4B/4C scope notes:** Also expect `4` additional untagged test failures if `source_identity_digest.py` is deleted before its tests are updated or retired in Wave 4B; keep `test_manage_release_qa_unit.py` / `test_release_qa_confirmation_cli.py` until Wave 4C (`manage_release_qa.py` retirement), and retain `test_project_toolchains_unit.py` whenever `project_toolchains.py` is retained.
