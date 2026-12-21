# Unified Initiative SOT Format Standard

This reference defines the canonical cross-project **Initiative Execution SOT** (`INIT-*`) consumed by [initiative-commander](../SKILL.md). It synthesizes the hub-owned layout (`docs/initiatives/`) and shared-docs/multi-scope layout (`docs/project/initiatives/`) while preserving single-repository roadmap sole authority (`ADR-0002`, `ADR-0003`, `ADR-0016`) and reconciling [documentation-governance.md](../../../references/documentation-governance.md).

## 1. Initiative Home Layouts and Authority Separation

Support both Initiative Home layouts natively without forcing repository migration:

| Layout | Canonical Home | Ownership Model | Participating Repositories |
| --- | --- | --- | --- |
| **Hub-owned** | `docs/initiatives/` inside the hub repository | Only the hub repository records Initiatives; tool or satellite repositories stay Initiative-unaware. | Each participating repository retains sole authority over its own `docs/roadmap/README.md`, commits, and `<repo>/.podway/` slot. |
| **Shared-docs / Multi-scope** | `docs/project/initiatives/` inside a shared documentation scope (including Sanho-synced docs trees) | Shared `project` scope coordinates delivery scopes (for example `server`, `app`, `web`, `dashboard`). | Each delivery scope owns its own canonical roadmap and complete eight-role documentation set; the Initiative Home is never a synthetic repository roadmap. |
| **Explicit path** | Path declared in `docs/README.md` or explicit invocation input | Follows the declared home's repository rules without inventing `.aquarium` or central state files. | Same per-repository roadmap sole authority (`ADR-0002`). |

Resolve exactly one Initiative Home per invocation during read-only Phase 0 discovery from `docs/README.md` or the explicit user invocation, applying Track 1 read-only `$lore-query`/`$use-gaori-status` auto-enrichment ([planning-capabilities.md](../../../references/planning-capabilities.md)) with zero mutations in `plan-only` (and failing closed on unsupported `mode=plan-handoff`). Stop fail-closed on ambiguous or competing Initiative Homes.

## 2. Initiative Identity and Registry Index

- **Default ID scheme:** `INIT-[0-9]{3,}-<slug>.md` (3+ digit monotonic sequence matching `EPIC-[0-9]{3,}`). IDs are monotonic, never encode execution order, and are never reused after deletion, deferral, or archival.
- **`legacy-adopt` ID compatibility:** Accept existing `INIT-[0-9]{2,}-<slug>.md` (2-digit) files without requiring renumbering unless migration is separately authorized.
- **Registry index (`initiatives/README.md`):** Maps every `INIT-*` ID to its title, active detail SOT or post-closeout `Canonical Outcomes` links, participating repositories/scopes, dependency links, and lifecycle status. Execution order lives strictly in the Registry table and dependency DAG, never in numeric IDs. Because `initiatives/README.md` is the sole monotonic ID registry for `INIT-*`, keep every `Completed` Initiative row in the Registry table even after retiring its temporary detail dossier so IDs are never reused.

## 3. Index-Only Single Status SOT

`initiatives/README.md` is the **sole authoritative owner** of Initiative lifecycle status using Aquarium's 6-state lifecycle vocabulary:

`Planned` | `In Progress` | `In Review` | `Completed` | `Deferred` | `Blocked`

- **New Initiatives:** Detail files (`INIT-NNN-<slug>.md`) omit duplicate status fields so status can never drift between index and detail file.
- **`legacy-adopt` compatibility:**
  - Accept legacy `Active` as an alias for `In Progress` when reading existing `legacy-adopt` indexes.
  - When a `legacy-adopt` hub retains a legacy status header inside detail files, **update `initiatives/README.md` first as primary SOT** and synchronize the legacy detail-file status header explicitly under Master's approved status-update grant. Never let a detail header override `initiatives/README.md`.
- **Independence from child Epics:** Completing all child Epics does not automatically mark an Initiative `Completed`; `Completed` requires Tier-2 E2E settlement, post-Tier-2 child Epic Validation and closeouts, Master's final Initiative acceptance, and an explicit status-update grant.

## 4. Execution Stages, Parallel Waves, and Whole-Task Checkpoints

An Initiative SOT defines cross-repository execution topology using whole-Epic stages by default and explicit whole-Task checkpoints when cross-stage producer work spans stages:

- **Sequential whole-Epic stages:** Numbered stages (`Stage 1`, `Stage 2`, ...) declaring participating repository/scope, canonical Epic ID, producer/consumer contracts, and entry/exit conditions.
- **Cross-repo parallel wave notation (`;`):** Semicolon-separated Epic entries inside one stage (for example `repo-a:EPIC-012 ; repo-b:EPIC-007`) denote parallel-eligible Epics strictly across **distinct repositories**. Never place two Epics from the same Git checkout in the same parallel wave.
- **External and predecessor notation:**
  - `[non-member predecessor]` (bracketed entries): committed prerequisite work outside the Initiative's delivery scope that must already exist at its pinned revision before dependent stages begin.
  - **Explicit external members:** Read-only external dependencies, upstream tools, or third-party releases whose versions or digests constrain verification but are not mutated by Commander.
  - **Baseline revision and binary digest pins:** Record exact starting commit SHAs, release tags, or artifact SHA-256 digests for participating repositories and external inputs before execution starts.
- **Optional pre-start Design Verification table (`D1`–`Dn`):** Records pre-execution contract checks (schema compatibility, API/IPC boundary agreements, auth/port invariants, migration preconditions) that must resolve before `Stage 1` dispatch. Unresolved design contradictions are semantic gaps that block `execute`.
- **Whole-Task-only Stage Pause/Resume checkpoints:**
  - When a producer repository must deliver Phase A before a consumer repository runs Stage 2, and then deliver Phase B in Stage 3, the producer's work **MUST be split into distinct committed roadmap Tasks** in that repository's canonical roadmap.
  - Commander **NEVER pauses mid-Task with temporary or checkpoint commits** (preserving [planning-and-approval.md](../../epic-handler/references/planning-and-approval.md)).
  - Before resuming or launching another managed session in a repository checkout, Commander verifies `<repo>/.podway/` slot availability and clean committed Task state.

## 5. Structured Acceptance, Isolated E2E, and Carryover Sections

Every Initiative Execution SOT should define concise, machine-checkable sections covering:

1. **Goal, Scope, and Non-Goals:** Participating repositories, explicit out-of-scope systems, and non-goals carried forward to a `Next Initiative Handoff` section during active execution (promoted to durable owners, follow-on `TODO`/`INIT`, or `initiatives/README.md` carryover pointers before dossier deletion at closeout).
2. **Delivery Map & Baseline Pins:** Per-repo canonical roadmap path, member Epic IDs, starting Git branches/SHAs, and external pinned builds/digests.
3. **Stage/Wave DAG & Optional Design Verification (`D1`–`Dn`):** Stage order, `;` cross-repo parallel waves, `[non-member predecessor]` gates, and whole-Task Stage Pause/Resume boundaries if any.
4. **Verification Environment & Lane Separation:**
   - **Automated test lane (Tier-1):** Per-repository full-test commands and dependency inputs.
   - **Isolated cross-project E2E / demo lane (Tier-2):** Isolated temporary homes, non-colliding local ports, explicit real builds vs. fakes, and strict prohibition on mutating live user state, live tool homes, or production/canary environments (`Demo` / `Demo-E2E` strictly separated from `Canary` / `Production`).
5. **Acceptance Criteria & Numbered E2E Scenarios:**
   - Numbered happy-path cross-repo scenarios (`S1`, `S2`, ...).
   - **Negative, security, and privacy checks:** Unauthorized/malformed inputs, permission boundaries, secret/PII exclusion, and fail-closed refusals.
   - **Absence, busy, and incompatibility states:** Missing dependencies, occupied ports/locks, version/schema mismatches, and clean recovery paths.
6. **Cross-Project Collaboration & Handoff Contract:** Specifies topology-first Sorage collaboration ([sorage-collaboration.md](../../../references/sorage-collaboration.md)): recommended **Level-1 Initiative Channel** default during execution in the `Initiative Execution Envelope` (with Direct Local Read opt-out, keeping Phase 0 pre-spawn discovery and inactive sibling lookups on Direct Local Read), **Exchange** for Commander ↔ unsupervised external peer Projects or optional peer Exchanges, and one-way **Handoff** when live iteration is unnecessary—including required exact version/commit/SHA-256 pins and explicit no-change comparison proof when a participating repository needs zero code edits.
7. **Evidence, `unverified`/`live-unverified` Carryover, and Progress Log:**
   - Pinned delivery identities (commit SHAs, artifact digests) and concise outcome status (keeping raw runtime paths and provider logs out of tracked docs per [evidence-residency.md](../../../references/evidence-residency.md)).
   - Explicit **`unverified` / `live-unverified` carryover**: environments, external providers, or live production checks not exercised in the isolated E2E lane must be named explicitly and carried forward to canonical release/ops/follow-on owners before closeout retirement rather than silently marked passed.

## 6. Initiative Dossier Closeout, Canonical Promotion, and Retirement

Under Aquarium's default profile (hub-owned `docs/initiatives/` and shared-docs `docs/project/initiatives/`), an `INIT-NNN-<slug>.md` detail file is a **temporary cross-project execution dossier**, mirroring [epic-execution-sot.md](../../../references/epic-execution-sot.md#close-out-without-manufacturing-documentation). Close it out cleanly after Master's final Initiative acceptance without leaving stale execution dossiers or broken links behind:

1. **Promote durable outcomes and carryover first:** Before deleting `INIT-NNN-<slug>.md`, classify and promote all remaining durable cross-project contracts, architectural decisions, operational runbooks, `Next Initiative Handoff` items, and unresolved `unverified`/`live-unverified` carryover to their canonical owners (participating repositories' `specs/`, `architecture/`, `architecture-decision-records/`, `ops/`, `docs/todo/`, `docs/deferred-feedback/`, a follow-on `INIT-*`, or concise outcomes/carryover links in `initiatives/README.md`). Stop on unowned durable content rather than silently dropping it.
2. **Inventory every canonical backlink and consumer:** Scan the entire Initiative Home repository (including `initiatives/README.md`, `docs/roadmap/README.md`, `docs/todo/`, `docs/specs/`, `docs/implementation-tips/`, sibling `INIT-*` files, `docs/README.md`, and any other tracked docs) and any known references in participating repositories for links to that exact `INIT-NNN-<slug>.md` path.
   - If another non-terminal Initiative or active work unit still depends on that exact file as its execution SOT, retain the file until the last consumer finishes.
   - Replace or settle every remaining canonical reference so zero broken Markdown links remain after deletion.
3. **Preserve the `initiatives/README.md` Registry row (`Canonical Outcomes`):** Unlike `docs/todo/README.md`, `initiatives/README.md` is the sole monotonic ID registry for `INIT-*`. Keep the `INIT-NNN` row in `initiatives/README.md`, set its status to `Completed`, and replace its `Detail SOT` link to `INIT-NNN-<slug>.md` with valid `Canonical Outcomes` links (and any follow-on carryover pointer).
4. **Require explicit destructive/deletion approval and commit atomically:** Disclose the closeout dossier deletion policy in the upfront `Initiative Execution Envelope` and obtain Master's explicit destructive/deletion grant at final closeout (distinct from child Epic closeouts and `Completed` status transition). Delete `INIT-NNN-<slug>.md` without creating an archive copy — Git history preserves deleted dossiers — and commit the deletion together with the `initiatives/README.md` update and backlink replacements via `$aquarium:task-commit` (`Aquarium-Workflow: aquarium:initiative-commander`).
5. **`legacy-adopt` retention and non-completed guards:**
   - On `legacy-adopt` hubs whose declared repository policy retains completed `INIT-*` detail files as historical records, preserve that repository policy (updating `initiatives/README.md` first and synchronizing any legacy detail status header under Master's status-update grant) unless Master explicitly authorizes deletion.
   - Never delete an `INIT-NNN-<slug>.md` dossier automatically on `Deferred`, `Blocked`, or stopped non-achievement outcomes; retain it for resumption or explicit separate deletion approval.
