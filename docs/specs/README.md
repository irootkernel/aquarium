# Specifications

This directory owns the **AS-IS** maintainer-facing catalog of Aquarium's
implemented behavior and durable product contracts. Each document states current
shipped behavior and links the exact owning source; a summary never overrides its
owning skill, reference, Procedure, script, manifest, or test runner.

## Version Scope

The synchronized four-host plugin manifests own the current package version and
the root [`CHANGELOG.md`](../../CHANGELOG.md) owns release history and the one
open candidate when present. Specifications describe the implemented checkout
without duplicating release state or TO-BE backlog items. Planned work belongs in
[`docs/roadmap/`](../roadmap/README.md) or [`docs/todo/`](../todo/README.md)
until implemented; an active roadmap task may temporarily freeze a reserved
interface here only when explicitly labeled unimplemented.

## Detailed Specifications

| Document | Scope |
| --- | --- |
| [Capabilities](capabilities.md) | Public and delegated skills (34 bundled entrypoints), invocation gating, and effect boundaries |
| [Workflow contracts](workflow-contracts.md) | Shaping, Task, Epic, Squad, Validation, Initiative, Tool-Adoption, Haeryong authoring, Setup, and Release lifecycles |
| [Tool integrations](tool-integrations.md) | Supported tool versions, platforms, readiness dimensions, MCP scopes, and ownership boundaries |
| [Local interfaces](local-interfaces.md) | Managed Procedure IDs, local CLIs, inspectors, hooks, adaptive v3/role/Channel helpers, and JSON schemas |
| [Safety and evidence](safety-and-evidence.md) | Authority planes, approval boundaries, review/check evidence, and evidence-residency contracts |
| [Production setup status](production-status.md) | Pointer to the shipped user-global setup ledger, recorder, and breaking scoped-component contract |
| [Workflow review routing](review-routing.md) | Selectable routing, recovery, evidence, Low-finding settlement, and waiver contract for Mulgae, Herdr, Subagent Review, and coordinator waiver |
| [Supervised agent orchestration](agent-orchestration.md) | Ordinary v3 roles, four-host runtime adapter, native/Herdr Squad collaboration, and retained formal v1 compatibility |

## Exact Authorities

| Domain | Exact authority |
| --- | --- |
| Workflow triggers, effects, approval boundaries, and failure behavior | [`plugins/aquarium/skills/*/SKILL.md`](../../plugins/aquarium/skills/) and each skill's linked references |
| Shared workflow, review, evidence, adaptive Procedure, documentation, design, and release contracts | [`plugins/aquarium/references/`](../../plugins/aquarium/references/) |
| Installed Procedure source bytes and declarations | [`plugins/aquarium/assets/podway/procedures/`](../../plugins/aquarium/assets/podway/procedures/) and [`plugins/aquarium/assets/adaptive/`](../../plugins/aquarium/assets/adaptive/) |
| Published plugin metadata and version (synchronized four-host manifests resolved via [`plugin_manifest.py`](../../plugins/aquarium/shared/plugin_manifest.py)) | [`plugins/aquarium/.antigravity-plugin/plugin.json`](../../plugins/aquarium/.antigravity-plugin/plugin.json), [`plugins/aquarium/.claude-plugin/plugin.json`](../../plugins/aquarium/.claude-plugin/plugin.json), [`plugins/aquarium/.codex-plugin/plugin.json`](../../plugins/aquarium/.codex-plugin/plugin.json), and [`plugins/aquarium/.zcode-plugin/plugin.json`](../../plugins/aquarium/.zcode-plugin/plugin.json) |
| Executable test behavior and enrolled test meaning | [`Makefile`](../../Makefile) and [`TESTING.md`](../../TESTING.md) |
| Public behavior, privacy, and authority boundaries | [`README.md`](../../README.md), [`PRIVACY.md`](../../PRIVACY.md), and [`TERMS.md`](../../TERMS.md) |
| Release outcomes and next stable version | [`CHANGELOG.md`](../../CHANGELOG.md) |

Add another specification only for a durable cross-cutting contract with no more
exact shipped owner. Planned behavior stays in the roadmap or TODO until it
becomes current.
