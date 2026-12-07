# TODO Candidates and Roadmap Work Dossiers

This index owns future epic-sized development candidates that have not entered the roadmap and catalogs optional detailed work dossiers referenced by complex adopted roadmap epics or standing-group tasks. It never assigns roadmap IDs, dependencies, ordering, or lifecycle status; [`docs/roadmap/README.md`](../roadmap/README.md) remains the sole authority for those fields.

When the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) requires one, an adopted work dossier declares its exact consumer roadmap epics or standing-group tasks and temporarily owns their detailed goal, purpose, scope, approach, task checklists, exclusions, and acceptance evidence contract. Checklist state is review evidence, not roadmap lifecycle state. Each task promotes accepted durable information to specifications, architecture, ADRs, implementation tips, operations, or public documentation while keeping the dossier current for all remaining consumers.

Before an epic becomes `Completed`, its final closeout must classify and promote that epic's remaining durable statements and replace its `Detailed SOT` with valid `Canonical Outcomes` links. If another non-terminal consumer epic or canonical roadmap reference remains, keep the shared dossier and this index entry. Only the last consumer epic's closeout removes the index entry and deletes the declared dossier file without archiving a copy, after every consumer is successfully terminal and the approved deletion envelope includes that action. Git history preserves a deleted dossier.

For a dossier linked only from a task in the standing `EPIC-000`, settle its durable content and remove its task link and index entry at that task's approved closeout. Delete the dossier then if no other roadmap consumer remains.

## Adopted Roadmap Work Dossiers

- [Astra skill modernization dossier](TODO-ASTRA-SKILLS.md) defines the scope and
  acceptance for `EPIC-012`, `TASK-043` through `TASK-046`, and the local producer
  source checks needed for integration.
- [Web Pro Review dossier](TODO-WEB-PRO-REVIEW.md) defines the standalone review,
  primary-account boundary, selectable `web-pro` route, and acceptance contract for
  `EPIC-017` and `TASK-072` through `TASK-075`.
- [Workflow review corrections dossier](TODO-WORKFLOW-REVIEW-CORRECTIONS.md) maps
  the 2026-09-25 review findings, Aquarium-owned corrections, producer requests,
  and acceptance for `EPIC-018` and `TASK-077` through `TASK-085`.
- [Aquarium v0.1.24 release and legacy repository retirement dossier](TODO-RELEASE-V0.1.24.md) defines the planned `v0.1.24` pre-release preparation, Podway `v0.2.19` compatibility gate, offline Release QA, pre-publication AGY-primary VM acceptance, four-host release publication, post-publication distribution verification, and `aquarium-for-{claude,glm,grok}` retirement for `EPIC-053` and `TASK-255` through `TASK-257` (sole consumer `EPIC-053`; `Planned / Not Executed`).
- [Aquarium ecosystem tool-adoption skill dossier](TODO-TOOL-ADOPTION.md) defines the four-host Class 1 `$aquarium:tool-adoption` skill (`32` -> `33` bundled skills), closed 9-tool `irootkernel/*` profile matrix, Option 2 non-breaking Podway `v3` composition (`aquarium-design-v3` mandatory Roadmap+Dossier registration, commit & Design finalization -> same-conversation `$aquarium:epic-handler` default / `epic-squad` opt-in / `task-handler` single-task with `CO/EE/TE/TO/SO` under separate Delivery approval -> dossier-deleting closeout), and stdlib-only `audit_tool_adoption.py` helper for `EPIC-056` and `TASK-268` through `TASK-271` (sole consumer `EPIC-056`; `Planned`; prerequisite for `EPIC-053` `v0.1.24`).

- [EPIC-045 dossier](TODO-RELEASE-PROCEDURES.md): Common Release Procedures and Release Squad. Sole consumer EPIC-045; settle the dossier and entry at its accepted closeout.

[EPIC-052 Canonical Outcomes](../roadmap/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) landed ahead of `EPIC-045`; `EPIC-045` remains `Planned` for `v0.1.24` and reconciles its Release Procedures and Release Squad outputs against `EPIC-052`'s four-host package pipeline, completed `EPIC-049` (`herdr-tui`/`herdr-core`) and `EPIC-051` (`Sorage v0.1.6+` Channel and Exchange) Canonical Outcomes, `EPIC-054` (overlapping `epic-handler`/`epic-squad` references, VM suite registry/count `17` -> `18`, `TESTING.md` `SUITE=all` exclusions, and suite-count assertions), and `EPIC-053` `v0.1.24` cadence coordination alongside its dependencies on `EPIC-044` and
[EPIC-050](../roadmap/README.md#epic-050-adopt-podway-v0219-procedure-v3-and-execution-group-v1)
(`Podway >=v0.2.19`, Procedure v3 + Execution Group v1) alongside the
[EPIC-042 Canonical Outcomes](../roadmap/README.md#epic-042-establish-shared-role-aware-execution-foundations),
[EPIC-043 Canonical Outcomes](../roadmap/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution),
and [EPIC-044 Canonical Outcomes](../roadmap/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration).
EPIC-046 reserves follow-up role-aware orchestration on top of `EPIC-045` and `EPIC-050` without a release commitment. The active dossier retains the
planning identity map and baseline compatibility requirements.

## Unadopted TODO Candidates

- [Stop and resume Aquarium work across projects](TODO-HERDR-STOP-RESUME.md)
  follows [`EPIC-049`](../roadmap/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad)
  (Herdr TUI and Core support) and adds host-wide maintenance commands.

### Dolgorae and Gul adoption

Master deferred EPIC-032's TASK-096 and TASK-097 until Dolgorae and Gul are ready
for adoption together with Aquarium. A separate future Epic will select exact
released artifacts, compatible Gul/Dolgorae interfaces and complete applicable
skills, then verify native lifecycle/configuration preservation, recovery and
Gul's actual application/backend behavior. Preserve the original deferred Task
scope and prior cleanup evidence; neither Task is completed by this decision.

Retained adoption scope:

- Dolgorae: use the actual released controller/broker/CLI and complete
  `use-dolgorae`; verify durable run/session/configuration preservation and native
  recovery. Preserve stable host/provider accounts and reuse source-removal
  evidence. Retain independent Haepari Job observation, collection and cleanup
  when Dolgorae cannot supervise work.
- Gul: select the exact compatible Dolgorae backend and existing application/web
  checks; verify test endpoints, applicable configuration migration and actual GUI
  behavior. Inventory shipped skills with evidenced `not_applicable` where absent,
  preserve legacy absence/removal facts and keep host production backends outside
  fixtures.

Re-entry requires Master's adoption decision and release-ready compatible
products. This candidate allocates no Epic or Task IDs and starts no producer
work, installation or verification campaign. Dolgorae remains optional in common
Aquarium readiness, its Independent Review route remains disabled, and Gul adds
no dependency to current execution. Existing explicit setup/operation contracts
remain available. Any actual legacy references still need safe detachment or
verified absence before EPIC-033 removes shared infrastructure.

A work-definition workflow promotes an approved candidate by allocating the next
roadmap-local Epic and Task IDs, applying the shared dossier threshold, and moving
or linking only the resulting approved documents in one reviewed change.
