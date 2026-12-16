# Plugin Package Maintainer Guidance (`plugins/`)

This directory guide covers the entire distributed four-host plugin tree under
[`plugins/aquarium/`](aquarium/). It intentionally lives one level above
`plugins/aquarium/` so maintainer instructions never ship inside end-user AGY
`.zip` or Claude Code, Codex, and ZCode marketplace packages and can link cleanly
to repository-root [`docs/`](../docs/README.md) without violating
[`tests/validate.rb`](../tests/validate.rb)'s plugin link-containment boundary.

Repository-wide workflow, approval, commit-attribution, and release rules remain
in root [`AGENTS.md`](../AGENTS.md).

## Subsystem-to-Canonical-Document Map

| Area under `plugins/aquarium/` | Responsibility | Canonical Authorities & Guides |
| --- | --- | --- |
| `.{antigravity,claude,codex,zcode}-plugin/plugin.json`, `assets/{logo.svg,hero.png}`, `.claude-plugin/icon.png`, `README.md` | Four-host package discovery, synchronized version metadata, and branding | [ADR-0013](../docs/architecture-decision-records/0013-single-repo-four-host-plugin-unification.md), [Components](../docs/architecture/components.md#package-map), [Workflow contracts](../docs/specs/workflow-contracts.md#cross-host-skill-invocation-commit-gate-and-manifest-contracts), [Changing inspectors](../docs/implementation-tips/changing-inspectors.md) |
| `skills/*/SKILL.md`, `skills/*/references/`, `skills/*/agents/openai.yaml`, `skills/*/scripts/` | 34 public and delegated skill entrypoints, 3-class invocation gating, and read-only/local helper scripts | [Capabilities](../docs/specs/capabilities.md), [Workflow contracts](../docs/specs/workflow-contracts.md), [Local interfaces](../docs/specs/local-interfaces.md), [Changing skills](../docs/implementation-tips/changing-skills.md), [Changing inspectors](../docs/implementation-tips/changing-inspectors.md), [skill-invocation-gating.md](aquarium/references/skill-invocation-gating.md) |
| `references/`, `references/hosts/` | Shared cross-skill contracts (review, evidence, Podway, Sorage, Haeryong, Ouroboros, setup, four-host runtime adapter) | [Workflow runtime](../docs/architecture/workflow-runtime.md), [Tool integrations](../docs/specs/tool-integrations.md), [Review routing](../docs/specs/review-routing.md), [Safety and evidence](../docs/specs/safety-and-evidence.md), [Agent orchestration](../docs/specs/agent-orchestration.md), [host-runtime-adapter.md](aquarium/references/host-runtime-adapter.md) |
| `rules/aquarium-agy-runtime.md`, `hosts/claude/adapter.md`, `hosts/claude/agents/` | Synchronized AGY `model_decision` runtime rule and Claude Code adapter + 4 `aquarium:*` subagent definitions | [ADR-0014](../docs/architecture-decision-records/0014-agy-two-track-native-delegation.md), [ADR-0015](../docs/architecture-decision-records/0015-unified-four-host-runtime-adapter.md), [Workflow runtime](../docs/architecture/workflow-runtime.md#host-native-dispatch-gating-and-hooks), [Changing skills](../docs/implementation-tips/changing-skills.md#cross-host-skill-budgets-gating-and-root-hygiene) |
| `hooks.json`, `hosts/{claude,codex,zcode}/hooks.json`, `hooks/task_commit_gate.py` | Host-isolated PreToolUse commit-gate bindings and payload normalizer | [Workflow contracts](../docs/specs/workflow-contracts.md#cross-host-skill-invocation-commit-gate-and-manifest-contracts), [Local interfaces](../docs/specs/local-interfaces.md#roadmap-commit-hook) |
| `shared/` | Stdlib `plugin_manifest.py`, `adaptive_*.py` role/channel/bundle/execution helpers, and shared validators | [Local interfaces](../docs/specs/local-interfaces.md), [Components](../docs/architecture/components.md), [Changing inspectors](../docs/implementation-tips/changing-inspectors.md) |
| `tools/aquarium-python/`, `tools/aquarium-status/` | Shared Python helper runtime bootstrap and private production setup ledger CLI/contract | [Production status spec](../docs/specs/production-status.md), [production-status.md](aquarium/references/production-status.md), [python-runtime.md](aquarium/references/python-runtime.md), [Production status ops](../docs/ops/production-status.md) |
| `assets/podway/procedures/`, `assets/adaptive/` | Five managed Podway v3 Base/Group pairs, packaged Epic Handler/Squad v3 pairs, reusable `initiative-v3` `DIRWS` pair, bindings, fragments, and catalog | [Changing Procedures](../docs/implementation-tips/changing-procedures.md), [Local interfaces](../docs/specs/local-interfaces.md#managed-podway-procedures), [State and evidence](../docs/architecture/state-and-evidence.md) |

## Local Working Rules

- **Plugin-internal link boundary:** Every Markdown file inside `plugins/aquarium/` is validated with `boundary = plugins/aquarium/` by [`tests/validate.rb`](../tests/validate.rb). Never link from inside `plugins/aquarium/` to `../docs/` or repository-root files.
- **Forbidden plugin root paths:** Never add `plugins/aquarium/hooks/hooks.json`, `plugins/aquarium/agents/`, `CLAUDE.md`, `commands/`, `.mcp.json`, `settings.json`, `bin/`, `.lsp.json`, or `output-styles/`.
- **Skill body budgets & gating:** Keep every `SKILL.md` body strictly below `24,000` decimal UTF-8 bytes (target `<= 20,000`) by offloading detail into `skills/<name>/references/*.md`. Maintain 3-class `disable-model-invocation: true` gating under [`skill-invocation-gating.md`](aquarium/references/skill-invocation-gating.md).
- **Four-host manifest parity & bytecode hygiene:** Always resolve versions via `plugins/aquarium/shared/plugin_manifest.py` across all four hidden manifests. Invoke helpers with `python3 -I -B` and guard dynamic `importlib` loaders with `sys.dont_write_bytecode = True` restored in `finally` so read-only installed trees stay free of `.pyc` writes.
- **Installed `.podway/procedures/` isolation:** Never copy candidate Procedure YAML changes from `plugins/aquarium/assets/podway/procedures/` directly into this repository's `.podway/procedures/`; `.podway/procedures/` tracks the installed host release only.
- **Verification after edits:** Run `ruby tests/validate.rb` plus focused pytest targets for modified helpers/skills; see [`tests/AGENTS.md`](../tests/AGENTS.md) and [`docs/implementation-tips/testing-and-releasing.md`](../docs/implementation-tips/testing-and-releasing.md).
