# TODO Candidates and Roadmap Work Dossiers

This index owns **TO-BE** future epic-sized development candidates that have not entered the roadmap and catalogs optional temporary work dossiers referenced by complex adopted roadmap epics or standing-group tasks. It never assigns roadmap IDs, dependencies, ordering, or lifecycle status; [`docs/roadmap/README.md`](../roadmap/README.md) remains the sole authority for those fields.

When the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) requires one, an adopted work dossier declares its exact consumer roadmap epics or standing-group tasks and temporarily owns their detailed goal, purpose, scope, approach, task checklists, exclusions, and acceptance evidence contract. Checklist state is review evidence, not roadmap lifecycle state. Each task promotes accepted durable information to AS-IS canonical owners (`specs/`, `architecture/`, `architecture-decision-records/`, `implementation-tips/`, `ops/`, or root public docs) while keeping the dossier current for all remaining consumers.

Before an epic becomes `Completed`, its final closeout classifies and promotes that epic's remaining durable statements and replaces only that epic's `Detailed SOT` with valid `Canonical Outcomes` links. Before changing or deleting a dossier, inventory all canonical roadmap references (both epic and task links) to that exact dossier; if another non-terminal consumer epic or another canonical roadmap reference remains, keep the shared dossier and this index entry. Only the last consumer epic's closeout removes the index entry and deletes the declared dossier file without archiving a copy, after every declared consumer epic is successfully terminal, no other canonical roadmap reference remains, and the approved destructive/deletion envelope includes that action. Git history preserves deleted dossiers. For a dossier linked only from a task in the standing `EPIC-000`, inventory both task and epic references, settle its durable content and replace only its task-level link at that task's closeout, and remove the index entry and delete the dossier only when no other consumer or canonical roadmap reference remains and the approved last-consumer deletion envelope includes the deletion.

## Adopted Roadmap Work Dossiers

| Dossier | Sole Consumer | Scope Summary |
| --- | --- | --- |
| [TODO-RELEASE-PROCEDURES.md](TODO-RELEASE-PROCEDURES.md) | [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) (`Deferred`) | Common Release Procedures and Release Squad, reconciled against the released `v0.1.24` four-host baseline (completed [`EPIC-053`](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories)), `Podway >= v0.2.20` (Store 18), `Sorage v0.1.6+`, `Herdr TUI/Core`, `host-runtime-adapter.md` (`EPIC-057`), and archived `EPIC-042`–`EPIC-044`, `EPIC-050`–`EPIC-052`, and `EPIC-054` Canonical Outcomes. Deferred to post-`TIDE` Wave 4C per [ADR-0018](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md). |
| [TODO-REVIEW-PROPORTIONALITY-AND-TRIAGE.md](TODO-REVIEW-PROPORTIONALITY-AND-TRIAGE.md) | [`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews) (`In Progress`) | Route-differentiated anti-oververification, single-ledger role pipeline, `Previous finding responses` handoff, and re-review evaluation guardrails across `$aquarium:herdr-review` (`+ herdr-review-repeat`), `$aquarium:subagent-review`, and `$aquarium:mulgae-review` coordinated under [`INIT-002`](../initiatives/INIT-002-review-proportionality-and-triage.md) with `mulgae:EPIC-023`: canonical ~1.5–2 KB Reviewer Reporting & Re-Review Block delivered directly in dispatched prompts (explicit AGY/Codex/ZCode prompt inclusion + single static copy in Claude `subagent-reviewer.md`, Herdr child rule forwarding, `reported severity` scale, concrete-mechanism precedence, and retained-vs-fresh re-review evaluation anchored to the Stage 1 reporting definition), single-ledger multi-role pipeline (`CO` building the initial Ledger without duplicate 3-step benchmarking, `TE`/`EE` confirming rows without rebuilding a second Ledger, `TO`/`EX` running 3-step optimal solution benchmarking once & executing checks, and `CO` owning product inspection, non-recursive tie-breaking, effective priority / `Low` dispositions, and Decisions), positive `Invalid` citations, uniform handler `Low`-deferral envelopes, single-line `<= 500`-byte `LintObjective`-safe Mulgae Brief focus + sanitized double-quoted excerpts, Squad/handler escape-hatch cross-links and reproducible in-Group `fix-and-review` Podway `v3` qualification (`tests/podway_runtime_qualification.py`), and isolated `/tmp` `mulgae` dev-binary Tier-2 E2E (`TASK-310`–`TASK-313`). |

### Sequencing Notes

- Completed baselines landed in `v0.1.24` ahead of `EPIC-045` (Master's `2026-12-11` cadence `EPIC-058` -> `EPIC-053` -> `EPIC-045`); their Canonical Outcomes are preserved in [`docs/roadmap/archive/README.md`](../roadmap/archive/README.md) (including [`EPIC-042`](../roadmap/archive/README.md#epic-042-establish-shared-role-aware-execution-foundations), [`EPIC-043`](../roadmap/archive/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution), [`EPIC-044`](../roadmap/archive/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration), [`EPIC-049`](../roadmap/archive/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad), [`EPIC-050`](../roadmap/archive/README.md#epic-050-adopt-podway-v0219-procedure-v3-and-execution-group-v1), and [`EPIC-052`](../roadmap/archive/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode)).
- Post-`v0.1.24` completed epics [`EPIC-059`](../roadmap/README.md#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow), [`EPIC-060`](../roadmap/README.md#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance), [`EPIC-061`](../roadmap/README.md#epic-061-optimize-aquarium-test-environment-adopt-mise-preflight-and-accelerate-local-test-suites), [`EPIC-062`](../roadmap/README.md#epic-062-adopt-topology-first-sorage-collaboration-and-proactive-planning-capabilities), and [`EPIC-063`](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations) are closed in [`docs/roadmap/README.md`](../roadmap/README.md). In Progress [`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews) ([`TODO-REVIEW-PROPORTIONALITY-AND-TRIAGE.md`](TODO-REVIEW-PROPORTIONALITY-AND-TRIAGE.md)) pairs with `mulgae:EPIC-023` under [`INIT-002`](../initiatives/INIT-002-review-proportionality-and-triage.md) ahead of Wave 4B to extend `EPIC-063` `TASK-308`'s review ledger and report contracts with route-differentiated dispatched reviewer guardrails, the single-ledger `CO`–`TE`/`EE`–`TO`/`EX`–`CO` role pipeline, `ordinal 2+` `Previous finding responses` handoffs and retained-vs-fresh re-review evaluation, reproducible in-Group `fix-and-review` Podway `v3` disputed Mulgae CI recovery, and isolated `/tmp` `mulgae` dev-binary Tier-2 E2E verification. [`EPIC-045`](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) and [`EPIC-046`](../roadmap/README.md#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) remain `Deferred` per [ADR-0018](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md).

## Unadopted TODO Candidates

- [Unified 21-skill consolidation and Wave 4B demolition spec](TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md)
  is the durable Phase 4 blueprint for [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md)
  Wave 4B (authored under [`EPIC-063`](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations) `TASK-303`):
  `34 - 14 + 1 = 21` skill mapping, ZCode `metadataBudget`, exact 223-char
  `agent-work` negative-trigger contract, unified `WS-9` review ledger
  preservation across `herdr-review --continue`, and the row-by-row
  Invariant-to-New-Owner audit across all `59` shipped `.py` files under
  `plugins/aquarium/`.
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
