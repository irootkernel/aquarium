# TODO Candidates and Roadmap Work Dossiers

This index owns future epic-sized development candidates that have not entered the roadmap and catalogs optional detailed work dossiers referenced by complex adopted roadmap epics or standing-group tasks. It never assigns roadmap IDs, dependencies, ordering, or lifecycle status; [`docs/roadmap/README.md`](../roadmap/README.md) remains the sole authority for those fields.

When the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) requires one, an adopted work dossier declares its exact consumer roadmap epics or standing-group tasks and temporarily owns their detailed goal, purpose, scope, approach, task checklists, exclusions, and acceptance evidence contract. Checklist state is review evidence, not roadmap lifecycle state. Each task promotes accepted durable information to specifications, architecture, ADRs, implementation tips, operations, or public documentation while keeping the dossier current for all remaining consumers.

Before an epic becomes `Completed`, its final closeout must classify and promote that epic's remaining durable statements and replace its `Detailed SOT` with valid `Canonical Outcomes` links. If another non-terminal consumer epic or canonical roadmap reference remains, keep the shared dossier and this index entry. Only the last consumer epic's closeout removes the index entry and deletes the declared dossier file without archiving a copy, after every consumer is successfully terminal and the approved deletion envelope includes that action. Git history preserves a deleted dossier.

For a dossier linked only from a task in the standing `EPIC-000`, settle its durable content and remove its task link and index entry at that task's approved closeout. Delete the dossier then if no other roadmap consumer remains.

## Adopted Roadmap Work Dossiers

- [Aquarium v0.1.24 release and legacy repository retirement dossier](TODO-RELEASE-V0.1.24.md) defines the planned `v0.1.24` pre-release preparation, Podway `v0.2.19` compatibility gate, offline Release QA, pre-publication AGY-primary VM acceptance, four-host release publication, post-publication distribution verification, and `aquarium-for-{claude,glm,grok}` retirement for `EPIC-053` and `TASK-255` through `TASK-257` (sole consumer `EPIC-053`; `Planned / Not Executed`).

- [EPIC-045 dossier](TODO-RELEASE-PROCEDURES.md): Common Release Procedures and Release Squad. Sole consumer `EPIC-045`; settle the dossier and entry at its accepted closeout.

- [Unified four-host runtime adapter and `epic-handler` / `epic-squad` alignment dossier](TODO-HOST-RUNTIME-ADAPTER.md) defines `ADR-0015` (amending `ADR-0014` Decision 3 for single-host AGY `epic-handler` selective `swarm`), `references/host-runtime-adapter.md` (Delivery + Release `EX`/`EV` role slots), four per-host variation references (`agy`, `claude`, `codex`, `zcode`), `supervision_hints`, and operational guardrails for `EPIC-057` and `TASK-272` through `TASK-276` (sole consumer `EPIC-057`; `Target Release: v0.1.24`; `Planned / Not Executed`; non-breaking).

- [Adopt Podway v0.2.20 (`XREFS` Store 17 and `DIRWS` Store 18) dossier](TODO-PODWAY-V0.2.20.md) defines the post-`v0.1.24` breaking Tier-3 Podway `v0.2.20` cutover (gated behind `EPIC-053` via `$aquarium:tool-adoption` Stage 1 re-entry) adopting Store 18, `XREFS` (`--context-ref`, `context show`), and `DIRWS` (`--workspace`, `workspace_kind: directory`, `podway.workspace/v4`) for `EPIC-058` and `TASK-277` through `TASK-281` (sole consumer `EPIC-058`; `Planned / Not Executed`; blocked on `EPIC-053` and external `Podway v0.2.20` release).

- [Auto-Dossier creation, independent review, and commit Podway v3 workflow dossier](TODO-AUTO-DOSSIER.md) defines the revised `epic-execution-sot.md` `execute`-only in-flow missing-dossier synthesis → independent review → Master exact-diff `$aquarium:task-commit` → caller-owned post-completion `archive` → same-session `P01`/`P02`/`P03` continuation path reusing existing `aquarium-design-v3` (keeping all shipped `v3` YAML/JSON assets byte-identical) for `EPIC-059` and `TASK-282` through `TASK-284` (sole consumer `EPIC-059`; `Planned / Not Executed`; non-breaking).

- [`$aquarium:initiative-commander` skill and cross-project Initiative governance dossier](TODO-INITIATIVE-COMMANDER.md) defines `ADR-0016`, the Class 1 `$aquarium:initiative-commander` skill (`baseline + 1` bundled skills), unified `sudal-server` + `gul` Initiative format standard, reusable `initiative-v3` (`aquarium-initiative-v3`) in native `DIRWS` `~/.aquarium/initiative_podways/<INITIATIVE_ID>/` + non-Git `adaptive_bundles.py` + `XREFS` child correlation, upfront Master Envelope preserving v1 `source == "user"` Master escalation for child `P06`/closeout/interactive prompts, nested Herdr supervision, and Tier-1/Tier-2 verification (holding child Epics `In Review` post-Task-`handed_off`/pre-Validation until Tier-2 passes) for `EPIC-060` and `TASK-285` through `TASK-291` (sole consumer `EPIC-060`; `Planned / Not Executed`; non-breaking).

[EPIC-052 Canonical Outcomes](../roadmap/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) landed ahead of `EPIC-045` (followed by completed `EPIC-054`, `EPIC-055`, `EPIC-056`, and amended `ADR-0014` Invoke-First + selective `swarm`); `EPIC-045` remains `Planned` for `v0.1.24` and reconciles its Release Procedures and Release Squad outputs against `EPIC-052`'s four-host package pipeline, completed `EPIC-049` (`herdr-tui`/`herdr-core`) and `EPIC-051` (`Sorage v0.1.6+` Channel and Exchange) Canonical Outcomes, `EPIC-054` (overlapping `epic-handler`/`epic-squad` references, VM suite registry/count `17` -> `18`, `TESTING.md` `SUITE=all` exclusions, and suite-count assertions), and `EPIC-053` `v0.1.24` cadence coordination alongside its dependencies on `EPIC-044` and
[EPIC-050](../roadmap/README.md#epic-050-adopt-podway-v0219-procedure-v3-and-execution-group-v1)
(`Podway >=v0.2.19`, Procedure v3 + Execution Group v1) alongside the
[EPIC-042 Canonical Outcomes](../roadmap/README.md#epic-042-establish-shared-role-aware-execution-foundations),
[EPIC-043 Canonical Outcomes](../roadmap/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution),
and [EPIC-044 Canonical Outcomes](../roadmap/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration).
`EPIC-057` targets `v0.1.24` without blocking `EPIC-045` (if `EPIC-057` lands earlier, `EPIC-045` `TASK-198` and `TASK-212` consume `references/host-runtime-adapter.md` directly), while post-`v0.1.24` `EPIC-058`–`EPIC-060` are gated behind `EPIC-053` and sit strictly outside `v0.1.24`. `EPIC-046` reserves follow-up role-aware orchestration on top of `EPIC-045` and `EPIC-050` without a release commitment and will consume whichever of `EPIC-057`, `EPIC-058`, and `EPIC-059` have landed ahead of it while keeping `EPIC-060` independent. The active dossiers retain their planning identity maps and baseline compatibility requirements.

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
