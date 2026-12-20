# Architecture Decision Records

This directory preserves **AS-IS** durable Aquarium architecture decisions after they are explicitly accepted. The initial records (`ADR-0001`–`ADR-0006`) are retrospective descriptions of authority already implemented by the repository; `2026-08-25` is the recording date, not necessarily the original adoption date.

## Decision Index

| ID | Title | Status | Notes |
| --- | --- | --- | --- |
| [ADR-0001](0001-codex-primary-runtime-and-defined-toolchain.md) | Use Codex as the Primary Runtime and Keep the Toolchain Upstream | `Accepted` (Partially Superseded) | Codex-only primary-runtime choice superseded by [ADR-0013](0013-single-repo-four-host-plugin-unification.md); upstream no-vendoring and separate readiness dimensions remain in force |
| [ADR-0002](0002-separate-workflow-authorities.md) | Keep Workflow Authority Planes Separate | `Accepted` | Separates roadmap, Git, Podway, host, tool, and distribution authority planes |
| [ADR-0003](0003-no-central-aquarium-state.md) | Do Not Create Central Aquarium Project State | `Accepted` | Prohibits `.aquarium` or central state registries |
| [ADR-0004](0004-bounded-evidence-residency.md) | Keep Runtime Evidence Native and Promote Only Bounded Artifacts | `Accepted` | Keeps runtime artifacts native/ignored; allows only bounded promotion under `evidence/aquarium/` |
| [ADR-0005](0005-separate-effect-approvals.md) | Require Separate Approval for Distinct Effects | `Accepted` | Preserves separate approval boundaries across diagnosis, lookup, install, mutation, commit, and publication |
| [ADR-0006](0006-local-exact-candidate-verification.md) | Use Local Deterministic and Exact-Candidate Verification | `Accepted` | Establishes layered local checks and exact-SHA release binding |
| [ADR-0007](0007-host-local-immutable-development-artifacts.md) | Use Host-Local Immutable Development Artifacts | `Superseded` | Superseded by [ADR-0008](0008-separate-development-and-production-environments.md) |
| [ADR-0008](0008-separate-development-and-production-environments.md) | Separate Development and Production Environments | `Accepted` (Channel Retired) | Production/development namespace separation remains in force; shared `aquarium-dev` channel mechanisms retired in `EPIC-033`; live `~/.aquarium/` transition clause for `v0.2.0` cutover recorded in [ADR-0018](0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md) |
| [ADR-0009](0009-supervised-agent-orchestration.md) | Use Supervised Agent Orchestration | `Accepted` | Establishes Coordinator/Evaluator/Executor roles and independent assessment |
| [ADR-0010](0010-haepari-vm-verification-and-advisory-locks.md) | Use Haepari for Managed VM Verification and Advisory Locks | `Accepted` | Adopts Haepari managed VM Jobs and `mulgae-review` advisory locks |
| [ADR-0011](0011-staged-role-aware-workflow-adoption.md) | Stage Adoption of Role-Aware Workflows | `Accepted` | Additive staged adoption and compatibility requirements across Delivery and Release workflows; `EPIC-045` Release Squad deferral/rescoping recorded in [ADR-0018](0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md) |
| [ADR-0012](0012-herdr-tui-and-core-runtime-selection.md) | Select Herdr TUI or Core from Verified Caller Context | `Accepted` | Defines caller-verified `herdr` TUI vs. `hc` Core selection |
| [ADR-0013](0013-single-repo-four-host-plugin-unification.md) | Unify Four-Host Plugin Delivery in One Repository | `Accepted` | Unifies AGY (1st), Claude Code (2nd), Codex (3rd), and ZCode (4th) in `irootkernel/aquarium` |
| [ADR-0014](0014-agy-two-track-native-delegation.md) | Route Antigravity Roles Through Invoke-First Native Delegation with Selective Swarm | `Accepted` (Amended) | Decision 3 amended by [ADR-0015](0015-unified-four-host-runtime-adapter.md) |
| [ADR-0015](0015-unified-four-host-runtime-adapter.md) | Unified Four-Host Runtime Adapter and Selective Swarm Alignment | `Accepted` | Establishes three-tier four-host runtime adapter and Master-authorized selective `swarm` pinning in single-host AGY `epic-handler`; Decision 1 "adopts no Sorage Channel" clause narrowed to internal single-host role transport by [ADR-0017](0017-topology-first-sorage-and-proactive-planning-capabilities.md); `EPIC-045` Release role consumption deferred/rescoped per [ADR-0018](0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md) |
| [ADR-0016](0016-cross-project-initiative-commander-and-dirws-runtime.md) | Cross-Project Initiative Commander and Isolated DIRWS Runtime | `Accepted` (Amended) | Establishes cross-project Initiative governance, user-private `DIRWS` runtime slot, `XREFS` child correlation, and non-breaking v1 Master escalation boundary; Decision 6 Sorage clause (and Decision 3 envelope Sorage scope) amended by [ADR-0017](0017-topology-first-sorage-and-proactive-planning-capabilities.md) |
| [ADR-0017](0017-topology-first-sorage-and-proactive-planning-capabilities.md) | Topology-First Sorage Collaboration and Two-Track Proactive Planning Capabilities | `Accepted` | Adopts topology-first Sorage selection (Level-1 Initiative Channel default, fresh-handle re-entry, phase-scoped canonical verification, primitive-specific recovery), four-host Master explicit override, two-track proactive planning, and explicit-only exclusions |
| [ADR-0018](0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md) | First Impact Rearchitecture and Root Kernel Workspace Hygiene | `Accepted` | Codifies Ecosystem Naming Law, `${ROOT_KERNEL_HOME:-~/.root-kernel}/<tool>/` home root (preserving live `~/.aquarium/` until `v0.2.0` cutover), `config.template.yaml`/gitignored `/config.yaml` isolation config, Stage-First verification & honest commit-gate guardrail boundary (`DF-002`), and single-plugin 21-skill + soft-slot target; cross-links `ADR-0008`, `ADR-0011`, and `ADR-0015` |

## Record Contract

Each record must state its context, decision, consequences, and one lifecycle state: `Accepted`, `Superseded`, `Deprecated`, or `Rejected`. A superseding record links the prior decision without rewriting its history.

Proposed decisions remain in the owning roadmap task or TODO candidate until accepted. Implementation history and transient workflow evidence are not architecture decision records.
