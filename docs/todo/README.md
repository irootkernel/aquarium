# TODO Candidates and Roadmap Work Dossiers

This index owns **TO-BE** future epic-sized development candidates that have not entered the roadmap and catalogs optional temporary work dossiers referenced by complex adopted roadmap epics or standing-group tasks. It never assigns roadmap IDs, dependencies, ordering, or lifecycle status; [`docs/roadmap/README.md`](../roadmap/README.md) remains the sole authority for those fields.

When the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) requires one, an adopted work dossier declares its exact consumer roadmap epics or standing-group tasks and temporarily owns their detailed goal, purpose, scope, approach, task checklists, exclusions, and acceptance evidence contract. Checklist state is review evidence, not roadmap lifecycle state. Each task promotes accepted durable information to AS-IS canonical owners (`specs/`, `architecture/`, `architecture-decision-records/`, `implementation-tips/`, `ops/`, or root public docs) while keeping the dossier current for all remaining consumers.

Before an epic becomes `Completed`, its final closeout classifies and promotes that epic's remaining durable statements and replaces only that epic's `Detailed SOT` with valid `Canonical Outcomes` links. Before changing or deleting a dossier, inventory all canonical roadmap references (both epic and task links) to that exact dossier; if another non-terminal consumer epic or another canonical roadmap reference remains, keep the shared dossier and this index entry. Only the last consumer epic's closeout removes the index entry and deletes the declared dossier file without archiving a copy, after every declared consumer epic is successfully terminal, no other canonical roadmap reference remains, and the approved destructive/deletion envelope includes that action. Git history preserves deleted dossiers. For a dossier linked only from a task in the standing `EPIC-000`, inventory both task and epic references, settle its durable content and replace only its task-level link at that task's closeout, and remove the index entry and delete the dossier only when no other consumer or canonical roadmap reference remains and the approved last-consumer deletion envelope includes the deletion.

## Adopted Roadmap Work Dossiers

| Dossier | Sole Consumer | Scope Summary |
| --- | --- | --- |
| [TODO-RELEASE-V0.1.24.md](TODO-RELEASE-V0.1.24.md) | [`EPIC-053`](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) (`In Progress`) | `v0.1.24` publication (`d51e8035`) and `v0.1.25 - Unreleased` opening (`e168c9a9`) completed in `TASK-255`–`TASK-256`; `TASK-257` tracks post-publication live four-host install verification, Master's deferred deletion of `irootkernel/aquarium-for-{claude,glm,grok}`, and Master's independent Gate `(g)` verification. |
| [TODO-RELEASE-PROCEDURES.md](TODO-RELEASE-PROCEDURES.md) | [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) (`Planned`) | Common Release Procedures and Release Squad, reconciled against the released `v0.1.24` four-host baseline (active [`EPIC-053`](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories)), `Podway >= v0.2.20` (Store 18), `Sorage v0.1.6+`, `Herdr TUI/Core`, `host-runtime-adapter.md` (`EPIC-057`), and archived `EPIC-042`–`EPIC-044`, `EPIC-050`–`EPIC-052`, and `EPIC-054` Canonical Outcomes. |
| [TODO-AUTO-DOSSIER.md](TODO-AUTO-DOSSIER.md) | [`EPIC-059`](../roadmap/README.md#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow) (`Planned`) | `execute`-only in-flow missing-dossier synthesis, independent review, exact-diff `$aquarium:task-commit`, caller-owned `archive`, and same-session continuation reusing `aquarium-design-v3` (`TASK-282`–`TASK-284`, non-breaking). |
| [TODO-INITIATIVE-COMMANDER.md](TODO-INITIATIVE-COMMANDER.md) | [`EPIC-060`](../roadmap/README.md#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) (`Planned`) | `ADR-0016`, Class 1 `$aquarium:initiative-commander` skill, unified Initiative format, reusable `aquarium-initiative-v3` on `DIRWS` + non-Git `adaptive_bundles.py` + `XREFS`, upfront Master Envelope, nested Herdr supervision, and Tier-1/Tier-2 verification (`TASK-285`–`TASK-291`, non-breaking). |
| [TODO-TEST-ENV-OPTIMIZATION.md](TODO-TEST-ENV-OPTIMIZATION.md) | [`EPIC-061`](../roadmap/README.md#epic-061-optimize-aquarium-test-environment-adopt-mise-preflight-and-accelerate-local-test-suites) (`Planned`) | Repair `test-prepare` drift and `[tool.ruff]` `.py` scope, add bounded `mise` preflight (`DF-009`) + mise Python `3.14.6` `.venv` with `pytest-xdist`, optimize `CSafeLoader`/schema caching + Git fixture templates (`DF-010`), migrate 3 integration suites to native `pytest`, and reconcile `.gaori/tester.yaml` and `TESTING.md` (`TASK-292`–`TASK-295`, non-breaking). |

### Sequencing Notes

- Completed baselines landed in `v0.1.24` ahead of `EPIC-045` (Master's `2026-12-11` cadence `EPIC-058` -> `EPIC-053` -> `EPIC-045`); their Canonical Outcomes are preserved in [`docs/roadmap/archive/README.md`](../roadmap/archive/README.md) (including [`EPIC-042`](../roadmap/archive/README.md#epic-042-establish-shared-role-aware-execution-foundations), [`EPIC-043`](../roadmap/archive/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution), [`EPIC-044`](../roadmap/archive/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration), [`EPIC-049`](../roadmap/archive/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad), [`EPIC-050`](../roadmap/archive/README.md#epic-050-adopt-podway-v0219-procedure-v3-and-execution-group-v1), and [`EPIC-052`](../roadmap/archive/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode)).
- Post-`v0.1.24` `EPIC-059`, `EPIC-060`, and `EPIC-061` sit outside `v0.1.24`. [`EPIC-046`](../roadmap/README.md#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) reserves follow-up role-aware orchestration without a release commitment and keeps `EPIC-060` and `EPIC-061` independent.

## Unadopted TODO Candidates

- [Stop and resume Aquarium work across projects](TODO-HERDR-STOP-RESUME.md)
  follows [`EPIC-049`](../roadmap/archive/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad)
  (Herdr TUI and Core support) and adds host-wide maintenance commands.

### Dolgorae and Gul adoption

Master deferred `EPIC-032`'s `TASK-096` and `TASK-097` until Dolgorae and Gul are ready
for adoption together with Aquarium. A separate future Epic will select exact
released artifacts, compatible Gul/Dolgorae interfaces, and complete applicable
skills, then verify native lifecycle/configuration preservation, recovery, and
Gul's actual application/backend behavior. Preserve the original deferred Task
scope and prior cleanup evidence; neither Task is completed by this decision.

Retained adoption scope:

- **Dolgorae:** Use the actual released controller/broker/CLI and complete
  `use-dolgorae`; verify durable run/session/configuration preservation and native
  recovery. Preserve stable host/provider accounts and reuse source-removal
  evidence. Retain independent Haepari Job observation, collection, and cleanup
  when Dolgorae cannot supervise work.
- **Gul:** Select the exact compatible Dolgorae backend and existing application/web
  checks; verify test endpoints, applicable configuration migration, and actual GUI
  behavior. Inventory shipped skills with evidenced `not_applicable` where absent,
  preserve legacy absence/removal facts, and keep host production backends outside
  fixtures.

Re-entry requires Master's adoption decision and release-ready compatible
products. This candidate allocates no Epic or Task IDs and starts no producer
work, installation, or verification campaign. Dolgorae remains optional in common
Aquarium readiness, its Independent Review route remains disabled, and Gul adds
no dependency to current execution. Existing explicit setup/operation contracts
remain available.

A work-definition workflow promotes an approved candidate by allocating the next
roadmap-local Epic and Task IDs, applying the shared dossier threshold, and moving
or linking only the resulting approved documents in one reviewed change.
