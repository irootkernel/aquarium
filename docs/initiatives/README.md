# Aquarium Initiatives Registry

This directory is the **hub-owned Initiative Home** for cross-project **Initiatives** (`INIT-*`) governed by `$aquarium:initiative-commander` under [`initiative-sot.md`](../../plugins/aquarium/skills/initiative-commander/references/initiative-sot.md) and [`ADR-0016`](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md). Only this hub repository records Initiatives; participating satellite repositories retain sole authority over their own `docs/roadmap/README.md`, commits, and `<repo>/.podway/` runtime slots ([`ADR-0002`](../architecture-decision-records/0002-separate-workflow-authorities.md), [`ADR-0003`](../architecture-decision-records/0003-no-central-aquarium-state.md)).

> **Layout Guardrail (`single-scope` Profile):** Keep only `README.md` and `INIT-NNN-<slug>.md` detail files inside `docs/initiatives/`. Do **not** create `roadmap/` or role subdirectories under `docs/initiatives/`, so [`inspect_docs.py`](../../plugins/aquarium/skills/docs-setup/scripts/inspect_docs.py) preserves `profile == "single-scope"` for this repository.

## Index-Only Single Status SOT

This `README.md` is the **sole authoritative owner** of Initiative lifecycle status using Aquarium's 6-state lifecycle vocabulary (`Planned` | `In Progress` | `In Review` | `Completed` | `Deferred` | `Blocked`). Detail files (`INIT-NNN-<slug>.md`) intentionally omit duplicate status headers so status cannot drift.

Execution order is expressed strictly by the Dependency column and each Initiative's Stage/Wave DAG, never by numeric ID. IDs are monotonic (`INIT-[0-9]{3,}`) and never reused.

## Registry

| ID | Title | Detail SOT | Participating Repositories / Components | Key Dependencies | Status |
| --- | --- | --- | --- | --- | --- |
| `INIT-001` | First Impact (`Aquarium v0.2.0`) — Ecosystem `TIDE` Adoption, 21-Skill Demolition, and Reversible Host Cutover | [INIT-001-first-impact-delegation.md](INIT-001-first-impact-delegation.md) | `aquarium` (hub), `haepari`, `podway`, `sorage`, `gaori`, `mulgae`, `sanho`, `dolgorae`, `haeryong`, `gaebokchi`, `herdr-zcode`, `gul` *(cutover consumer)* | [`EPIC-063`](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations); `INIT-002` ([`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews) + `mulgae:EPIC-023`); `irootkernel/tide v0.1.0`; `Gul INIT-08`; Phase 2 adoption & Phase 3 `v0.1.25` release | Planned |
| `INIT-002` | Cross-Project Review Proportionality, Prompt Calibration, and Single-Ledger Triage | [INIT-002-review-proportionality-and-triage.md](INIT-002-review-proportionality-and-triage.md) | `aquarium` (hub: [`EPIC-064`](../roadmap/README.md#epic-064-enforce-proportional-review-scope-anti-oververification-guardrails-and-coordinator-triage-across-herdr-subagent-and-mulgae-reviews)), `mulgae` (`mulgae:EPIC-023`, isolated `/tmp` dev-binary Tier-2 E2E) | [`EPIC-063`](../roadmap/README.md#epic-063-execute-aquarium-phase-1-pre-tide-self-improvements-guardrail-hardening-and-demolition-foundations); `mulgae:EPIC-022` | Completed |

## Related Durable Blueprints

- [`TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md`](../todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md) — Durable Phase 4 (`INIT-001` Wave 4B) consolidation blueprint mapping `34 -> 21` skills, ZCode `metadataBudget`, exact `agent-work` negative-trigger contract, and the row-by-row invariant audit across all `59` shipped `.py` files under `plugins/aquarium/`.
- [`ADR-0018`](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md) — Ecosystem Naming Law, `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` Home Law (`ADR-0008` transition clause), `config.template.yaml`/gitignored `/config.yaml` Law, Stage-First verification discipline, and single-plugin 21-skill + soft-slot target.
