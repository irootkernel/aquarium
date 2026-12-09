# Claude Code Host Variation Profile

This profile defines Claude Code (`claude`, 2nd-priority host) runtime delegation mechanics under the [host-neutral runtime adapter contract](../host-runtime-adapter.md) (`ADR-0015`, `ADR-0013`). It pairs directly with the host-local adapter [hosts/claude/adapter.md](../../hosts/claude/adapter.md) and the four bundled agent definitions under `hosts/claude/agents/`.

## Manifest and Four Bundled Namespaced Agents

`.claude-plugin/plugin.json` keeps plugin-root `plugins/aquarium/agents/` absent and explicitly declares four namespaced agents pinned to `model: inherit` (with no hardcoded transient model IDs and no default `isolation: worktree`):

| Namespaced Agent | Definition | Role Mapping | Tool / Isolation Enforcement |
| --- | --- | --- | --- |
| `aquarium:evaluator` | [evaluator.md](../../hosts/claude/agents/evaluator.md) | Independent read-only `TE`, `EE`, `EV` | `model: inherit`; `tools: Read, Grep, Glob, Bash` (omits mutating tools, `Agent`, and `mcp__sorage__*`; instruction-level read-only `Bash` discipline; `/tmp` report isolation). |
| `aquarium:subagent-reviewer` | [subagent-reviewer.md](../../hosts/claude/agents/subagent-reviewer.md) | Static report-only `subagent-review` reviewers | `model: inherit`; `tools: Read, Grep, Glob, Bash` (omits mutating tools, `Agent`, and `mcp__sorage__*`; instruction-level read-only `Bash`; fail-closed intake requiring Review Brief, exact target, and authority paths). |
| `aquarium:operator` | [operator.md](../../hosts/claude/agents/operator.md) | Scoped `TO` and Release `EX` (sole Writer) | `model: inherit`; `disallowedTools: Agent` (retains Writer/shell tools for scoped grants while blocking nested delegation; no default `isolation: worktree`). |
| `aquarium:support-operator` | [support-operator.md](../../hosts/claude/agents/support-operator.md) | Scoped factual `SO` | `model: inherit`; `disallowedTools: Agent` (no read-only tool allowlist at frontmatter level; instruction-level zero-mutation/factual-only boundaries; keeps `$use-herdr-zcode` strictly scoped to Herdr Squad `cli: "herdr-zcode"`). |

- **No default `isolation: worktree`:** Bundled agents intentionally omit `isolation: worktree` because Claude Code worktrees branch from `origin/<default-branch>` and drop uncommitted local context. Ordinary Writers operate sequentially on the shared checkout (at most one active mutating Writer) unless a caller explicitly requests isolated checkout execution.
- **Formal v1 isolation (`bind_claude_delivery.py`):** Formal Claude SDK v1 delivery binding (`skills/goal-evaluator/scripts/bind_claude_delivery.py`) remains strictly pinned to built-in `general-purpose` (`subagent_type: "general-purpose"` / `agentType: "general-purpose"`). Never synthesize formal v1 provenance, configuration digests, or receipts from ordinary v3 `aquarium:*` delegation ([ordinary-agent-orchestration.md](../ordinary-agent-orchestration.md), [native-agent-mappings.md](../native-agent-mappings.md)).

## Model Pinning and Fail-Closed Herdr Routing

- All four bundled `aquarium:*` agents run with `model: inherit` (matching the active Claude Coordinator).
- In `$aquarium:epic-squad`, omitted role profiles inherit these native `aquarium:*` agents, whereas any explicit `CLI + model` role profile or cross-provider pool **always** routes fail-closed through Herdr + Sorage Channel ([epic-squad-collaboration.md](../epic-squad-collaboration.md)).
- `$aquarium:epic-handler` exposes no `CLI + model` role-profile interface and adopts no Sorage Channel ([epic-orchestration.md](../epic-orchestration.md)); refuse explicit `CLI + model` role profiles and redirect them to `$aquarium:epic-squad`, while separately selected technical completion reviews remain independent.

## Direct-Read Gated Skills, Hooks, Paired Skills, and MCP

- **Direct-read gated references:** Class 1 and Class 2 skills set `disable-model-invocation: true`, hiding them from Claude's `Skill` tool and blocking subagent `skills:` preloading ([skill-invocation-gating.md](../skill-invocation-gating.md)). During authorized handler transitions (`delegated-transition`) or delegated work, read target `SKILL.md` and `references/*.md` files directly via `Read` at `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/...` (or resolved `<plugin-root>/skills/<skill>/...`).
- **Commit gate hook:** [hosts/claude/hooks.json](../../hosts/claude/hooks.json) (`matcher: "^Bash$"`, `python3 "${CLAUDE_PLUGIN_ROOT}/hooks/task_commit_gate.py"`) enforces `AQUARIUM_COMMIT_GATE=task-commit-v1` on roadmap repositories (allow: empty stdout + exit `0`; deny: JSON `hookSpecificOutput.permissionDecision: "deny"` + exit `0`).
- **19 canonical paired-skill symlinks:** Claude Code does not read `~/.agents/skills/`. Maintain all 19 canonical trusted skills as absolute per-skill symlinks `$CLAUDE_CONFIG_DIR/skills/<name>` -> `~/.agents/skills/<name>` whenever installed (while the 5 optional host-companion skills may report `not_installed` unless enabled by the user) via `$aquarium:dev-setup-global --host claude` (backups outside skill roots under `~/.aquarium/backups/skills/`; see [host-companions.md](../../skills/dev-setup-global/references/host-companions.md)).
- **User-scoped MCP & Plan Mode `readOnlyHint` caveat:** Register `mulgae`, `gaori`, and `sorage` in user scope (`claude mcp add --scope user ...`; `$CLAUDE_CONFIG_DIR/.claude.json` when `CLAUDE_CONFIG_DIR` is set, else `~/.claude.json`), avoiding duplicate `command + args` signatures across scopes or Ouroboros setups ([tool-catalog.md](../tool-catalog.md)). Because `aquarium:evaluator` and `aquarium:subagent-reviewer` ship fixed `tools: Read, Grep, Glob, Bash` allowlists, `mcp__sorage__*` tools are excluded there. Even where Sorage MCP is mounted, treat Sorage's `readOnlyHint: true` annotations as non-binding and honor host or Plan Mode refusals without altering approval settings ([sorage-collaboration.md](../sorage-collaboration.md)).
