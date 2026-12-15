# Aquarium Roadmap

This file alone owns Aquarium's adopted epic and task identity, ordering, dependencies, lifecycle vocabulary, and current delivery status. Linked work dossiers own detailed scope and acceptance criteria without becoming a second lifecycle authority.

## Identity Contract

- Epic IDs match `EPIC-[0-9]{3,}` and task IDs match `TASK-[0-9]{3,}`.
- Epic and task sequences are independent and monotonic in this roadmap namespace, including [`archive/README.md`](archive/README.md) and any migration records.
- Task numbering never restarts per epic, and no number is reused after deletion, deferral, completion, archival, or migration.
- IDs do not encode execution order; the task table and explicit dependencies define order.
- New IDs use the greatest number ever observed for the same kind across this file and [`archive/README.md`](archive/README.md) plus one.
- Archived sequence high-water marks permanently reserved in [`archive/README.md`](archive/README.md): `EPIC-058` and `TASK-281` (active entries extend to `EPIC-060` and `TASK-291`).
- `EPIC-000` is the reserved standing home for independent tasks; it is outside the numbered delivery-epic sequence.

## Lifecycle

| Status | Meaning |
| --- | --- |
| Planned | Adopted but implementation has not started |
| In Progress | Implementation is active |
| In Review | Implementation is complete and acceptance evidence is under review |
| Completed | The work unit passed its explicit acceptance and closeout |
| Deferred | Adopted work is intentionally postponed with a re-entry condition |
| Cancelled | Adopted work is withdrawn; its ID and decision remain recorded, but completion is no longer required |
| Blocked | Progress cannot continue until a named condition changes |

Epic status is independent of child task status. Completing every child does not complete an epic without explicit epic acceptance.
`EPIC-000` stays `In Progress` and is never closed. Each member task has its own acceptance and lifecycle.

## Archived Roadmap History

Completed and Cancelled Epics (`EPIC-001`–`EPIC-037`, `EPIC-042`–`EPIC-044`, `EPIC-047`–`EPIC-052`, `EPIC-054`–`EPIC-058` — 47 Completed, 4 Cancelled) and the satisfied `v0.1.23` release prerequisite are preserved in [`docs/roadmap/archive/README.md`](archive/README.md). Consult the archive only when tracing historical Canonical Outcomes or verifying reserved IDs.

## Epic Summary

| Epic | Title | Status |
| --- | --- | --- |
| EPIC-000 | Independent tasks | In Progress |
| EPIC-045 | Adopt common Release Procedures and Release Squad | Planned |
| EPIC-046 | Improve Podway orchestration across Task, Validation, Design and Diagnosis workflows | Planned |
| EPIC-053 | Release Aquarium v0.1.24 and Retire Legacy aquarium-for-* Repositories | In Progress |
| EPIC-059 | Implement Auto-Dossier Creation, Independent Review, and Commit Podway v3 Workflow | Planned |
| EPIC-060 | Add initiative-commander Skill and Cross-Project Initiative Governance | Planned |

## EPIC-000: Independent Tasks

**Status:** `In Progress`

`EPIC-000` groups tasks with independent scope and acceptance. Its status stays `In Progress` even when every current task is complete. Use task workflows for its members; do not run epic-wide execution, validation, or closeout. Link any detailed scope from the task row and settle that task's dossier at task closeout.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-076 | Implement target-specific bundle setup intent | Replace bundle v1 with v2 MCP scope lists, Sorage Project slug, and Mulgae artist intent; route and verify the selected setup scopes. [Bundle manifest](../../plugins/aquarium/skills/dev-setup-bundle/references/manifest.md). | Completed | TASK-037 |
| TASK-103 | Use worktree observation for Podway session admission | Replace routine global readiness polling with worktree observation while keeping setup diagnostics and session safeguards. [Podway integration](../../plugins/aquarium/references/podway-integration.md). | Completed | — |
| TASK-104 | Adopt Sanho v0.2.9 | Raise the supported release floor and align setup with the release-matched CLI, skill, diagnostics, and build prerequisites. [Tool catalog](../../plugins/aquarium/references/tool-catalog.md#sanho). | Completed | External Sanho v0.2.9 release |
| TASK-105 | Adopt Sorage v0.1.2 | Raise the release floor, route explicit Project Memo requests through the paired skill, align Project commands, and protect the format-1 upgrade before native diagnosis. [Tool catalog](../../plugins/aquarium/references/tool-catalog.md#sorage). | Completed | External Sorage v0.1.2 release |

## EPIC-045: Adopt common Release Procedures and Release Squad

**Status:** `Planned`

**Target Release:** Unscheduled (post-`v0.1.24`)

**Depends On:** EPIC-044; EPIC-050; EPIC-052; EPIC-053

Delivers only this stage of the four-Epic role-aware workflow change on top of `EPIC-050`'s accepted `podway.procedure/v3` + `podway.execution-group/v1` contracts at the Podway `>= v0.2.20` (Store 18) floor delivered by [EPIC-058](archive/README.md#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces), completed [EPIC-052](archive/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) (four-host unification + amended [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Invoke-First AGY delegation with selective `swarm`), completed [EPIC-054](archive/README.md#epic-054-adopt-haeryong-v01x-and-stack-diagram-authoring-integration), completed [EPIC-055](archive/README.md#epic-055-adopt-gaori-v02x-i4-observation-dual-read-across-four-hosts), and completed [EPIC-056](archive/README.md#epic-056-add-aquariumtool-adoption-skill-for-aquarium-ecosystem-tool-releases) (`33` bundled skills). Per Master's `2026-12-11` ordering (`EPIC-058` -> `EPIC-053` -> `EPIC-045`), [EPIC-053](#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) publishes `v0.1.24` and retires legacy `aquarium-for-*` repositories ahead of `EPIC-045`, so `EPIC-045` ships after `v0.1.24` and reconciles Release Procedures, Release Squad, and `TODO-RELEASE-PROCEDURES.md` onto `EPIC-052`'s four-host package pipeline alongside completed `EPIC-049`/`EPIC-051` Canonical Outcomes (`TASK-254`). This entry supersedes the earlier forward statements in completed `EPIC-050` (Release Procedures building directly on Podway `v0.2.19`) and `EPIC-052` (`EPIC-045` retaining a `v0.1.24` target), which remain historical records. Completed non-breaking [EPIC-057](archive/README.md#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad) (`v0.1.24` four-host runtime adapter) does not block `EPIC-045`: `TASK-198` and `TASK-212` consume `references/host-runtime-adapter.md` directly. [EPIC-059](#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow) (Auto-Dossier) and [EPIC-060](#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) (`initiative-commander`) are outside `EPIC-045`. Complete affected documentation/reference migration and this Epic's own due integration/installed Validation before actual overall acceptance. Reuse applicable earlier evidence; no program-wide test wall is deferred to EPIC-045.

Release will reuse candidate evidence where Release policy permits and obtain
the required QA, installed verification and distribution identity evidence for
the final candidate. This Epic's own record-only closeout follows the installed
Epic Squad owner's admitted definition and its separate acceptance and commit
gates.

**Detailed SOT:** [Adopt common Release Procedures and Release Squad dossier](../todo/TODO-RELEASE-PROCEDURES.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-214 | Resolve Release role profiles and assignments | Resolve EX/EV/SO profiles, pools and duties using accepted instance contracts. | Planned | TASK-203; TASK-204 |
| TASK-209 | Implement Release preparation and QA work | Define preparation, candidate binding, original QA scenarios and admitted correction/confirmation work. | Planned | TASK-219; TASK-202; TASK-193; TASK-201; TASK-214 |
| TASK-210 | Implement Release gates and publication recovery | Preserve gate/commit orders, installed-Job and distribution identity, publication recovery and the separate post-terminal next-cycle question. | Planned | TASK-209 |
| TASK-196 | Integrate the Release family and admission | Activate and qualify Release Handler with complete acceptance/finalization/recovery gates; Squad activation is TASK-198. | Planned | TASK-209; TASK-210; TASK-214 |
| TASK-216 | Integrate Release planning and approval | Deliver shared Release planning, native Handler plan-only and a pre-entrypoint Squad fixture. | Planned | TASK-218; TASK-196; TASK-205; TASK-214 |
| TASK-212 | Integrate Release Handler execution | Connect native CO/EX/EV/SO and shared Release work while preserving original policy and assessment boundaries. | Planned | TASK-216; TASK-196 |
| TASK-198 | Add Release Squad execution | Create/register Release Squad with distinct source/binding, role dispatch, mixed planning and execution across `EPIC-052`'s four-host package pipeline, consuming completed `EPIC-049` (`herdr-tui`/`herdr-core`) and `EPIC-051` (`v0.1.6+` Channel/Exchange) Canonical Outcomes plus four-host installed observations. | Planned | TASK-216; TASK-196; TASK-205; TASK-214 |
| TASK-213 | Complete reference migration and compatibility | Finish Release reference migration and remaining changed shared-consumer compatibility. | Planned | TASK-220; TASK-211; TASK-212; TASK-198; TASK-201 |
| TASK-194 | Qualify integrated execution and installed upgrade | Verify remaining Release installed/integration behavior; reuse earlier Epic receipts. | Planned | TASK-213 |
| TASK-195 | Promote outcomes and close the Epic | Promote Release outcomes and close EPIC-045 after actual overall acceptance. | Planned | TASK-194 |

## EPIC-046: Improve Podway orchestration across Task, Validation, Design and Diagnosis workflows

**Status:** `Planned`

**Target Release:** Unscheduled (reserved)

**Depends On:** EPIC-045; EPIC-050

Reserved for follow-up after EPIC-042 through EPIC-045 and EPIC-050. Build role-aware orchestration and evidence reuse in
`task-handler`, `epic-validator`, `new-project`, `new-feature`, `refactor` and
`war-room` on top of the optimized five managed `podway.procedure/v3` Base + `podway.execution-group/v1` DAGs delivered by `EPIC-050` and the common role contracts from `EPIC-042` through `EPIC-045`.

When scheduled, `EPIC-046` planning will also consume whichever of [EPIC-057](archive/README.md#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad) (unified four-host runtime adapter), [EPIC-058](archive/README.md#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces) (Podway `v0.2.20` Store 18 / `XREFS` / `DIRWS`), and [EPIC-059](#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow) (revised `epic-execution-sot.md` Auto-Dossier synthesis/escalation boundary affecting `new-feature` and `epic-validator`) have landed ahead of it. [EPIC-060](#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) (`initiative-commander`) remains independent of `EPIC-046` so multi-project delivery is not blocked behind these six workflows.

Task breakdown and detailed design remain for later planning.

## EPIC-053: Release Aquarium v0.1.24 and Retire Legacy aquarium-for-* Repositories

**Status:** `In Progress`

**Target Release:** `v0.1.24`

**Depends On:** EPIC-052; EPIC-054; EPIC-056; EPIC-057; EPIC-058

Execute the separately authorized **Aquarium `v0.1.24`** four-host release cutover and legacy repository retirement split out of `EPIC-052` `TASK-253` on `2026-12-04`, following completed `EPIC-052`, [EPIC-054](archive/README.md#epic-054-adopt-haeryong-v01x-and-stack-diagram-authoring-integration), [EPIC-055](archive/README.md#epic-055-adopt-gaori-v02x-i4-observation-dual-read-across-four-hosts), completed [EPIC-056](archive/README.md#epic-056-add-aquariumtool-adoption-skill-for-aquarium-ecosystem-tool-releases), completed non-breaking [EPIC-057](archive/README.md#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad), and [EPIC-058](archive/README.md#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces). Master's `2026-12-11` ordering (`EPIC-058` -> `EPIC-053` -> [EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad)) settles the release cadence: `v0.1.24` releases after `EPIC-058` and ahead of `EPIC-045`. Covers every breaking change since `v0.1.23` (`aquarium:setup`, Mulgae `v0.1.28`, Herdr Core, Podway `v0.2.20` Store 18 / Procedure v3 / Execution Group v1 / `XREFS` / `DIRWS` from `EPIC-050` and `EPIC-058`, Sorage `v0.1.6` 3-skill / 59-tool MCP / schema 17 / format 5, `EPIC-052` four-host single-repo cutover + Grok removal + `aquarium-for-*` retirement, and `EPIC-054` Haeryong `v0.1.x` / `stack-diagram` `.v13`/`.v29` 19-skill cutover + `aquarium-status` scoped-component runtime update) alongside additive `EPIC-055`, `EPIC-056` (`33` bundled skills), and `EPIC-057` (unified four-host runtime adapter + `ADR-0015`). Post-`v0.1.24` `EPIC-045`, [EPIC-059](#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow), and [EPIC-060](#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) sit strictly outside `v0.1.24`. `TASK-255` and `TASK-256` completed publication of `v0.1.24` (`d51e8035`, `v0.1.25 - Unreleased` opened at `e168c9a9`), while `TASK-257` remains `In Progress` pending post-publication live distribution checks, Master's deferred deletion of `irootkernel/aquarium-for-{claude,glm,grok}`, and Master's independent Gate `(g)` verification before closeout.

**Detailed SOT:** [Aquarium v0.1.24 release and legacy repository retirement dossier](../todo/TODO-RELEASE-V0.1.24.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-255 | Prepare `v0.1.24` candidate, run Podway `v0.2.20` compat gate, reconcile `CHANGELOG.md`, and run offline Release QA | Verify official Apple Silicon Podway `v0.2.20` archive/checksum and run `PODWAY_BIN=<extracted> make test-podway-compat` in a disposable `/tmp` checkout with zero live `.podway/runtime/`; semantically reconcile `CHANGELOG.md` against `v0.1.23..HEAD` (including `EPIC-057` and `EPIC-058`) with Master's exact diff approval and `$aquarium:task-commit` (`intentional no-note`, `a448a48c`); prove live `origin/main` ancestry without fetching; complete offline `$aquarium:release-qa` full pass (`24/24`) with frozen confirmation evidence. | Completed | EPIC-052; EPIC-054; EPIC-056; EPIC-057; EPIC-058 |
| TASK-256 | Run pre-publication VM acceptance, full `v0.1.24` gate, four-host artifacts, and ordered GitHub publication | Run AGY-primary `make test-vm-host SUITE=release-acceptance MODE=manual` (`12/12 PASS`) and `SUITE=four-host-qualification MODE=manual` (`6/6 PASS`) on `a448a48c` in the dedicated UTM macOS VM; bump `0.1.24` across all four host manifests, `tests/validate.rb`, and `CHANGELOG.md` heading; pass uninterrupted `RELEASE_TAG=v0.1.24 make test`, diff check, mismatch rejection, and `AQUARIUM_VALIDATE_NATIVE_CLIS=1`; verify deterministic 4-host repro, strict-validated `aquarium-v0.1.24-agy.zip`, and Final Distribution Identity; commit `[REL] Release v0.1.24` (`d51e8035`), execute ordered `inspect_publication_state.py` publication (`v0.1.24` GitHub Release), and open `v0.1.25 - Unreleased` (`e168c9a9`). | Completed | TASK-255 |
| TASK-257 | Verify four-host live distribution, retire `aquarium-for-*` repositories, and close `EPIC-053` | Verify post-publication installs across AGY (`.zip` + Partner Marketplace), Claude Code (`--sparse`), Codex (`.agents/plugins/marketplace.json`), and ZCode (repo-root `.claude-plugin/marketplace.json`); confirm live `aquarium-for-*` `origin/main` baselines (`031e88cd`, `9af63ecb`, `f7a78d20` verified unchanged); delete `irootkernel/aquarium-for-{claude,glm,grok}` per Master's deferred schedule with zero mirrors or sync redirects; verify retired status and close out `EPIC-053` and its dossier after Master's Gate `(g)`. | In Progress | TASK-256 |

## EPIC-059: Implement Auto-Dossier Creation, Independent Review, and Commit Podway v3 Workflow

**Status:** `Planned`

**Target Release:** Unscheduled (post-`v0.1.24`)

**Depends On:** EPIC-053; EPIC-057; EPIC-058

Upgrade [`epic-execution-sot.md`](../../plugins/aquarium/references/epic-execution-sot.md) and `$aquarium:epic-handler` / `$aquarium:epic-squad` pre-planning (`P01 → DOSSIER_PREP → P01/P02 → P03`) so `execute`-mode missing dossiers meeting threshold execute an in-flow **subagent/Herdr synthesis → independent review → Master exact-diff approval & `$aquarium:task-commit` → caller-owned post-completion `archive` → seamless same-session `P01`/`P02`/`P03` continuation** by **generalizing `EPIC-056`'s proven `aquarium-design-v3` same-conversation continuation pattern** (with optional `XREFS` `--context-ref` on `Podway v0.2.20` Store 18), without adding a new Podway Procedure family or altering `procedure-binding-v3.schema.json`. Strictly `execute`-only outside Plan Mode (`plan-only` reports missing dossier gaps with zero mutations), preserves composite-SOT waiver fallback on decline, enforces fail-closed semantic-gap stop with `.podway/` slot release before routing to full Design/Master, keeps below-threshold small Epics lightweight, and provides identical native `P01.5` parity on Podway opt-out.

This change is **non-breaking** under [`docs/ops/release-policy.md`](../ops/release-policy.md): all `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, and `procedure-binding-v3.schema.json` remain **100% byte-identical**. Later [EPIC-046](#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) planning will align `epic-validator` and remaining workflows with this revised Auto-Dossier contract.

**Detailed SOT:** [Auto-Dossier creation, independent review, and commit Podway v3 workflow dossier](../todo/TODO-AUTO-DOSSIER.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-282 | Revise `epic-execution-sot.md` and pre-planning/design/commit contracts for `execute`-only in-flow Auto-Dossier via `aquarium-design-v3` | Update `epic-execution-sot.md`, `podway-integration.md`, `ouroboros-integration.md`, `new-feature/SKILL.md`, `task-commit/references/roadmap-reconciliation.md`, `epic-handler/references/planning-and-approval.md`, `epic-squad-collaboration.md`, `epic-squad-execution.md`, and `plan-handoff.md` for `execute`-only `aquarium-design-v3` same-conversation continuation (omitting `target.design.caller` so `design_return` continues cleanly; `P01` confirmation -> `DOSSIER_PREP` -> Master exact-diff commit -> caller-owned `archive` -> `P01`/`P02`/`P03` re-entry, waiver fallback, semantic-gap abort disposition rationale & slot release, `plan-only` zero mutation, Podway opt-out `P01.5` parity) while keeping `SKILL.md < 24,000` B and all shipped `v3` assets byte-identical; pass `make test`. | Planned | EPIC-053; EPIC-057; EPIC-058 |
| TASK-283 | Add unit and Podway `v0.2.20` compat/qualification coverage and synchronize canonical documentation | Verify all `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, and `procedure-binding-v3.schema.json` remain byte-identical; extend `test_adaptive_*_v3_unit.py`, `verify_podway_compatibility.py`, and `podway_runtime_qualification.py` for `aquarium-design-v3` (`+ XREFS --context-ref`) → caller-owned `archive` → `T01` zero-collision transition and semantic-gap slot release; update `docs/specs/{workflow-contracts,agent-orchestration}.md`, `docs/architecture/workflow-runtime.md`, and `changing-procedures.md`; pass `make test`, `ruby tests/validate.rb`, `inspect_docs.py`, and disposable `/tmp` official `v0.2.20` `make test-podway-compat`. | Planned | TASK-282 |
| TASK-284 | Complete qualification handoff, CHANGELOG entry, and close `EPIC-059` | Execute any separately authorized VM verification and hand off Master's manual functional checks (`execute`-only Auto-Dossier synthesis/review/exact-diff commit, `P01`/`P02`/`P03` re-entry, waiver fallback, semantic-gap slot release, `plan-only` zero mutation, Podway opt-out parity); add post-`v0.1.24` `CHANGELOG.md` Unreleased entry; obtain Master acceptance, promote `Canonical Outcomes`, and delete `TODO-AUTO-DOSSIER.md`. | Planned | TASK-283 |

## EPIC-060: Add initiative-commander Skill and Cross-Project Initiative Governance

**Status:** `Planned`

**Target Release:** Unscheduled (post-`v0.1.24`)

**Depends On:** EPIC-057; EPIC-058; EPIC-059

Add a new Class 1 User-Only Entrypoint skill, **`$aquarium:initiative-commander`** (`plugins/aquarium/skills/initiative-commander/`, `disable-model-invocation: true`, expanding bundled skills by `baseline + 1`: `33 -> 34`, Class 1 `14 -> 15`, Class 1/2 `27 -> 28`, or `34 -> 35` if `EPIC-045` lands earlier), enabling a top-level **Commander** to orchestrate multi-project, multi-epic **Initiatives** (`INIT-*`) across participating Git repositories. Synthesizes the proven Initiative models from `sudal-server` (`docs/project/initiatives/`, index-only Single Status SOT, whole-Task Stage Pause/Resume checkpoints, pre-start Design Verification table, `Demo`/`Demo-E2E` separation, `live-unverified` carryover) and `gul` (`docs/initiatives/` hub-owned home, `;` cross-repo parallel waves, `[non-member predecessor]`, structured Acceptance scenarios and negative/security checks, pinned commit/binary digests, Sorage Handoff coordination).

Performs read-only cross-repo discovery and upfront Master approval before any Podway session or commit (`plan-only` reports missing SOT gaps with zero mutation), then runs a dedicated reusable Podway `v3` package (`initiative-v3.yaml`, ID `aquarium-initiative-v3`) natively inside a caller-owned `Podway v0.2.20` `DIRWS` standalone non-Git directory workspace (`~/.aquarium/initiative_podways/<INITIATIVE_ID>/`, `0700`, zero `.git`, backed by non-Git `adaptive_bundles.py` lock/retention and per-repo evidence provenance separation, with live Git/roadmap re-read on `resume` per `ADR-0003`) linked to child Epic Podway sessions via `XREFS` `--context-ref`, with full Podway opt-out parity. Preserves non-breaking v1 `source == "user"` contracts by escalating child Epic `P06` plan approvals (with exact plan path + `plan_sha256`, delivered via direct Master reply in the child session or verbatim Master-response relay with explicit provenance), child Epic final acceptance/closeout, child CLI interactive permission prompts (`herdr-supervision.md`), missing-SOT commits, scope drift, remote pushes, destructive Git, and final Initiative acceptance to Master; enforces `ADR-0012` (`herdr-zcode` excluded from `commander_launch`), persist-before-dispatch nested Herdr TUI/Core supervision, parallel-wave partial-failure & shared-resource serialization, layered Sorage Exchange participation (Commander initiates; envelope-named child Coordinators/owners join as their Project's participant with unanimous voting), dependency-aware exact-SHA Tier-1 reuse, and pre-Validation `In Review` child holds (terminating the final member-Task Goal session with `completed` + `handed_off` disposition and leaving it unarchived for the next approved eligible `start` to archive per `adaptive-execution.md`, remediating Tier-2 defects via `pre-validation-remediation` Goal + correction grant, then running Validation — including archived-predecessor proof when multiple Epics share a repo — and Master closeout after Tier-2 passes).

This change is **non-breaking** under [`docs/ops/release-policy.md`](../ops/release-policy.md): it adds one Class 1 skill, additively extends `procedure-binding-v3.schema.json` (`initiative` family / `initiative-commander` entrypoint) and `adaptive_bundles.py` (`DIRWS`), and adds one additive reusable Podway `v3` package while keeping existing single-repo `source == "user"` runtime contracts and managed `.podway/procedures/` byte-identical, remaining independent of [EPIC-046](#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows).

**Detailed SOT:** [`$aquarium:initiative-commander` skill and cross-project Initiative governance dossier](../todo/TODO-INITIATIVE-COMMANDER.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-285 | Author `ADR-0016` defining cross-project Initiative orchestration, `DIRWS` runtime, `XREFS`, and v1 Master escalation boundary | Author `docs/architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md` (`~/.aquarium/initiative_podways/` non-central-state `ADR-0003` reconciliation + live Git/roadmap `resume` re-read, `XREFS`, v1 non-breaking Master escalation with exact plan path + `plan_sha256` and direct-answer or verbatim-provenance relay for child `P06`/closeout, envelope-authorized child Class 1 skill launch under `skill-invocation-gating.md`, `ADR-0012` `herdr-zcode` exclusion, whole-Task-only Stage Pause/Resume, and pre-Validation `In Review` hold -> `pre-validation-remediation` Goal -> post-Tier-2 Validation & acceptance) and register in `docs/architecture-decision-records/README.md`. | Planned | EPIC-057; EPIC-058; EPIC-059 |
| TASK-286 | Author `$aquarium:initiative-commander` skill entrypoint, domain references, gating updates, and same-commit package tests | Create Class 1 `plugins/aquarium/skills/initiative-commander/{SKILL.md,agents/openai.yaml}` (`<= 12,000` B target / `< 24,000` B, `description <= 250` chars, `disable-model-invocation: true`, `allow_implicit_invocation: false`) and `references/{initiative-sot.md,commander-orchestration.md,provisioning-profiles.md,cross-project-e2e.md}` (pre-session discovery + zero-mutation `plan-only`, v1 Master escalation with exact plan path/`plan_sha256` & direct/verbatim relay, persist-before-dispatch Herdr + parallel-wave partial-failure/shared-resource rules, layered Sorage Exchange where Commander starts and envelope-named child Coordinators/owners join as their Project's participant, legacy status-write rule, `ADR-0012` `herdr-zcode` guard, `TO`-only repair / `TE`/`EE` report-only, whole-Task Stage Pause/Resume, dependency-aware Tier-1 reuse, pre-Validation `In Review` hold + `pre-validation-remediation` Goal for Tier-2 defects); in the same commit update `skill-invocation-gating.md` (`baseline + 1` + envelope-authorized child Class 1 launch path), `tests/validate.rb`, `test_agy_plugin_package_cli.py` (`baseline + 1`), and `test_setup_package_contracts.py` and pass `make test`. | Planned | TASK-285 |
| TASK-287 | Extend Podway v3 schema/admission, non-Git `DIRWS` `adaptive_bundles.py`, and reusable `initiative-v3` assets | Additively extend `procedure-binding-v3.schema.json` (`family: "initiative"`, `entrypoint: "initiative-commander"`), `shared/adaptive_definitions.py` (`FAMILY_ENTRYPOINTS`), `shared/adaptive_execution.py` (`ACTIVATED` + archived-predecessor Validation `start` verification for multi-Epic same-repo Initiatives), `adaptive_admission.py`, `qualify_adaptive_procedure.py`, `manage_adaptive_procedure.py`, and `shared/adaptive_bundles.py` (non-Git `DIRWS` lock/retention without `git rev-parse`/`ls-files`/`check-ignore` + per-repo evidence provenance separation); create `plugins/aquarium/assets/adaptive/reusable/{initiative-v3.yaml,initiative-default-v3.yaml,initiative-v3.binding.json}` (ID `aquarium-initiative-v3`, `known-sources-v3.json`, caller-owned post-closeout `archive`, `$use-podway`-delegated workspace removal) keeping existing single-repo `v3` assets byte-identical; in the same commit update `tests/validate.rb` (reusable-inventory assertions + `initiative` governance-suffix branch) + unit tests and pass `make test`. | Planned | TASK-286 |
| TASK-288 | Align cross-cutting governance and child-workflow contracts (`sorage-collaboration`, `herdr-supervision`, `aquarium-agy-runtime`, `documentation-governance`, `epic-handler`/`epic-squad`, `docs-setup`) | Update `sorage-collaboration.md` (Commander initiates Initiative-level Exchanges/Handoffs; envelope-named child `epic-squad` Coordinators/`epic-handler` owners join as their Project's participant with unanimous voting while unnamed children/delegated roles stay excluded), `herdr-supervision.md` (cross-repo launch `cwd`, persist-before-dispatch handles, Level-2-before-Level-1 cleanup, mandatory Master prompt escalation), `rules/aquarium-agy-runtime.md`, `documentation-governance.md` (optional hub-owned & multi-scope Initiative Homes preserving single-repo roadmap sole authority and `ADR-0003`), `epic-handler`/`epic-squad` references (`ADR-0016` `XREFS`, pre-Validation `In Review` hold -> `pre-validation-remediation` Goal -> post-Tier-2 Validation, and `source == "user"` verification requiring exact plan path/`plan_sha256` + direct Master reply or verbatim-provenance relay), and verify `inspect_docs.py` on both layouts; pass `make test`. | Planned | TASK-287 |
| TASK-289 | Synchronize specifications, architecture, root `AGENTS.md`, and public/legal documentation | Update `docs/specs/{capabilities,workflow-contracts,agent-orchestration,local-interfaces}.md`, `docs/architecture/{components,workflow-runtime,state-and-evidence}.md`, `plugins/aquarium/README.md`, root `AGENTS.md` (`<= 12,288` B), `README.md`, `README.ko.md`, `PRIVACY.md`, and `TERMS.md` with prose passes; pass `inspect_docs.py`, `ruby tests/validate.rb`, and `make test`. | Planned | TASK-288 |
| TASK-290 | Add Podway `v0.2.20` `DIRWS`+`XREFS` compat/qualification tests and VM scenario documentation | Extend `verify_podway_compatibility.py` and `podway_runtime_qualification.py` (verifying `aquarium-initiative-v3` in a `DIRWS` directory alongside a concurrent child Git worktree `.podway/` session linked via `XREFS`, non-Git retention/lock hygiene, and multi-Epic same-repo A-held-`handed_off` -> B-run -> A-Validation-`start` from archived proof); add `tests/vm/recipes/scenarios/initiative-commander.md` and update `TESTING.md`/`tests/vm/README.md`; pass `make test`, `ruby tests/validate.rb` (+ `AQUARIUM_VALIDATE_NATIVE_CLIS=1`), and disposable `/tmp` official `v0.2.20` `make test-podway-compat`. | Planned | TASK-289 |
| TASK-291 | Complete qualification handoff, CHANGELOG entry, and close `EPIC-060` | Run separately authorized UTM VM checks (`four-host-qualification` `baseline + 1` skills / `DIRWS`+`XREFS` coexistence) and record observations; hand off Master's manual functional verification across four hosts and real multi-repo Initiatives (`sudal-server` / `gul`); record post-`v0.1.24` `CHANGELOG.md` Unreleased entry; obtain Master acceptance, promote `Canonical Outcomes`, and delete `TODO-INITIATIVE-COMMANDER.md`. | Planned | TASK-290 |
