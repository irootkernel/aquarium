# Architecture Decision Records

This directory preserves durable Aquarium architecture decisions after they are explicitly accepted. The initial records are retrospective descriptions of authority already implemented by the current repository; `2026-08-25` is the recording date, not necessarily the original adoption date.

## Accepted Decisions

- [ADR-0001: Use Codex as the Primary Runtime and Keep the Toolchain Upstream](0001-codex-primary-runtime-and-defined-toolchain.md) (Codex-only primary-runtime choice superseded by [ADR-0013](0013-single-repo-four-host-plugin-unification.md); upstream no-vendoring and separate readiness dimensions remain in force)
- [ADR-0002: Keep Workflow Authority Planes Separate](0002-separate-workflow-authorities.md)
- [ADR-0003: Do Not Create Central Aquarium Project State](0003-no-central-aquarium-state.md)
- [ADR-0004: Keep Runtime Evidence Native and Promote Only Bounded Artifacts](0004-bounded-evidence-residency.md)
- [ADR-0005: Require Separate Approval for Distinct Effects](0005-separate-effect-approvals.md)
- [ADR-0006: Use Local Deterministic and Exact-Candidate Verification](0006-local-exact-candidate-verification.md)
- [ADR-0008: Separate Development and Production Environments](0008-separate-development-and-production-environments.md)
- [ADR-0009: Use supervised agent orchestration](0009-supervised-agent-orchestration.md), accepted; candidate integrations are implemented with bounded native qualification, exact-snapshot applicability and separate upgrade and activation gates.
- [ADR-0010: Use Haepari for managed VM verification and advisory locks](0010-haepari-vm-verification-and-advisory-locks.md), accepted for Aquarium's qualified adapter and release-policy cutover, with separate overall Epic acceptance, publication and host activation.
- [ADR-0011: Stage adoption of role-aware workflows](0011-staged-role-aware-workflow-adoption.md), additive foundation and compatibility requirements for later adoption.
- [ADR-0012: Select Herdr TUI or Core from verified caller context](0012-herdr-tui-and-core-runtime-selection.md)
- [ADR-0013: Unify Four-Host Plugin Delivery in One Repository](0013-single-repo-four-host-plugin-unification.md)
- [ADR-0014: Route Antigravity Roles Through Invoke-First Native Delegation with Selective Swarm](0014-agy-two-track-native-delegation.md) (Decision 3 amended by [ADR-0015](0015-unified-four-host-runtime-adapter.md))
- [ADR-0015: Unified Four-Host Runtime Adapter and Selective Swarm Alignment](0015-unified-four-host-runtime-adapter.md) (amends [ADR-0014](0014-agy-two-track-native-delegation.md) Decision 3 to admit Master-authorized selective `swarm` role pinning in single-host AGY-native `$aquarium:epic-handler`)

## Superseded Decisions

- [ADR-0007: Use Host-Local Immutable Development Artifacts](0007-host-local-immutable-development-artifacts.md), superseded by ADR-0008

## Record Contract

Each record must state its context, decision, consequences, and one lifecycle state: `Accepted`, `Superseded`, `Deprecated`, or `Rejected`. A superseding record links the prior decision without rewriting its history.

Proposed decisions remain in the owning roadmap task or TODO candidate until accepted. Implementation history and transient workflow evidence are not architecture decision records.
