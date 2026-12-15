# ADR-0011: Stage adoption of role-aware workflows

**Status:** `Accepted`

**Recorded:** `2026-11-18`

**Acceptance scope:** The Coordinator's delegated TASK-217 member acceptance
covers the shared role contract and this staged compatibility decision.
Overall Epic acceptance, activation, release and installation require their own
authority.

## Context

Epic and Release workflows need common rules for independent assessment,
shared-checkout writes and recovery of failed or uncertain assignments. Each
released workflow already defines its roles, Procedure bindings and recovery
behavior. Projects may have retained definitions or active sessions when they
choose to adopt a new workflow.

## Decision

[EPIC-042](../roadmap/archive/README.md#epic-042-establish-shared-role-aware-execution-foundations)
adds the [shared role contract](../../plugins/aquarium/references/workflow-roles.md)
without requiring current consumers to migrate, update a tool or take a manual
step. The current machine roles and report schemas continue to apply. Each
subsequent stage owns qualification and activation of its selected route.

| Planned stage | Compatibility requirement on adoption |
| --- | --- |
| [EPIC-043](../roadmap/archive/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution) | Switching to the new Handler definitions requires regenerating and requalifying existing adopted bindings for role-slot dispatch. Retained definitions and active sessions continue under their original contracts without automatic migration. |
| [EPIC-044](../roadmap/archive/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration) | Mixed Squad adoption requires compatible Sorage Channel support and invocation setup for Herdr upstream reports. Native-only and retained legacy invocations keep their original contracts. Silent transport fallback is prohibited. |
| [EPIC-045](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad) | Adopting the new Release workflow requires supported Podway setup or an explicit opt-out. Mixed Release Squad requires compatible Channel support. Active `procedure: null` releases finish under their installed workflow before upgrade. |

## Consequences

The roadmap owns delivery status. Later integrations must establish exact
source fit and applicable installed verification under their own approvals.
Candidate installation for verification takes place in the dedicated UTM VM.
Retained sessions keep their original evidence, bindings and interpretation.
Each Epic still needs its own overall acceptance, including any applicable
final closeout grant. Publication and host activation require separate authority.
