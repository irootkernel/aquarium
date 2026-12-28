# Architecture

Aquarium is distributed from `irootkernel/aquarium` across four official plugin hosts—Antigravity (AGY, 1st / Primary), Claude Code (2nd), Codex (3rd), and ZCode/GLM (4th)—whose declarative workflows coordinate independently installed tools while preserving repository-local authority and explicit mutation boundaries. These **AS-IS** documents describe the current implementation; they do not override the linked executable sources.

## Detailed Architecture

| Document | Scope |
| --- | --- |
| [Components](components.md) | Plugin package layout, workflow skill layer, instruction ownership, Squad boundary, directory documentation flow, and external tool boundaries |
| [Workflow runtime](workflow-runtime.md) | Invocation path, three-tier four-host runtime adapter, isolated hooks, Podway v3 Procedure lifecycles, adaptive Procedure composition, release orchestration, setup phases, and tool-adoption composition |
| [State and evidence](state-and-evidence.md) | Authority planes, evidence classes, residency rules (`evidence/aquarium/`), and single-project setup recording ownership |
| [Verification](verification.md) | Layered local, compatibility, and managed VM test architecture, determinism/effect bounds, and candidate identity |

## Core Boundaries

- **Upstream non-vendoring:** Aquarium coordinates supported host runtimes (AGY, Claude Code, Codex, and ZCode) alongside Dolgorae, Herdr, Podway, Sanho, Mulgae, Gaori, Sorage, Haepari, Haeryong, `stack-diagram`, Ouroboros, Lora, Deslop, Humanizer, im-not-ai, and AGY companions (`agy-fast`, `gemini-frontend-design`), without vendoring their upstream implementations.
- **External tool ownership:** Herdr Core (`hc`) owns native terminal and reviewer execution ([supervision contract](../../plugins/aquarium/references/herdr-supervision.md), [ADR-0019](../architecture-decision-records/0019-single-herdr-core-runtime-and-c-prefix-agent-panes.md)). Haepari owns the per-user release controller, registered resources, managed Job lifecycles, and advisory locks, while Aquarium owns the immutable consumer VM profiles (`tests/vm/profiles/`), sealed host-bundle wrapper (`make test-vm-host`), outer-boundary occupancy rules, and guest verification/cleanup recipes ([Haepari integration](../../plugins/aquarium/references/haepari-integration.md), [Haepari VM operations](../ops/haepari-vm-verification.md)). Haeryong and `stack-diagram` remain optional integrations outside the production-binary baseline with no MCP server: Haeryong owns its local CLI/daemon, library SQLite state, unpublished drafts, published versions, and reader reviews (never read directly by Aquarium), while Aquarium owns the explicit-authorization workflow authoring contract ([Haeryong integration](../../plugins/aquarium/references/haeryong-integration.md)), the closed 8-skill owner allowlist, strict Plan Mode zero-write boundaries, and non-blocking `$stack-diagram` local fallback.
- **Separate effect authorities:** Skills preserve separate authority for diagnosis, network lookup, installation, provider transmission, repository mutation, commits, and publication.
- **Native runtime residency:** Podway and native tools own runtime and execution evidence. Sorage owns its Vault, Project identity, Handoffs, Project Memos, Channels, Exchanges (storing detailed Exchange working bodies and workspace-confined material copies in its Installation state directory outside the Vault Git worktree), and derived inbox marker. Haeryong drafts, library versions, and reviews remain user-owned library artifacts outside repository authority and are never promotion sources for `evidence/aquarium/`.
- **Private status ledger:** `aquarium-status` alone owns the private production setup ledger (`~/.aquarium/status.yaml`) and its installed reporting runtime. Setup skills submit closed terminal-attempt documents; they do not write YAML.
- **No shadow authority:** Canonical documentation describes current structure and delivery intent; it does not replace executable source, Git history, external release proof, or runtime activation evidence.

## Exact Authorities

Package layout and synchronized release version come from the four host manifests (`.antigravity-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.zcode-plugin/plugin.json`) resolved via [`plugin_manifest.py`](../../plugins/aquarium/shared/plugin_manifest.py). Workflow behavior comes from [skill entrypoints](../../plugins/aquarium/skills/) and their linked references. Installed Procedure bytes come from [Procedure assets](../../plugins/aquarium/assets/podway/procedures/) and [adaptive assets](../../plugins/aquarium/assets/adaptive/). The [Makefile](../../Makefile), [TESTING.md](../../TESTING.md), and [`tests/`](../../tests/) own executable verification.
