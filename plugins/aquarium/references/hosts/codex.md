# Codex Host Variation Profile

This profile defines Codex (`codex`, 3rd-priority host) runtime delegation mechanics under the [host-neutral runtime adapter contract](../host-runtime-adapter.md) (`ADR-0015`, `ADR-0013`; narrowed by `ADR-0017` on owner-level Sorage collaboration) and [ordinary-agent-orchestration.md](../ordinary-agent-orchestration.md).

## Manifest, Native Delegation, and Formal v1 Separation

- **Plugin manifest and hooks:** `.codex-plugin/plugin.json` points `"skills"` to `./skills/` and `"hooks"` to [hosts/codex/hooks.json](../../hosts/codex/hooks.json) (`matcher: "^Bash$"`, `python3 "${PLUGIN_ROOT}/hooks/task_commit_gate.py"`), keeping plugin-root `plugins/aquarium/agents/` absent. Paired `$use-*` skills load directly from `~/.agents/skills/`.
- **Ordinary v3 native subagents:** A Codex Coordinator dispatches ordinary v3 Delivery (`EE`, `TE`, `TO`, `SO`) and Release (`EX`, `EV`, `SO`) roles through Codex native subagents (Codex Executors plus an independent report-only Codex Evaluator) using private 1:1 Coordinator handoffs. Preserve explicitly selected supported native model options and otherwise use harness defaults without hardcoding transient model IDs; unavailable internal model telemetry remains `unknown` without blocking ordinary work.
- **Formal v1 scope boundary:** Keep [native-agent-mappings.md](../native-agent-mappings.md) (`aquarium.codex-native/v1`, `skills/goal-evaluator/scripts/bind_prepared_delivery.py`) strictly reserved for declared formal v1 delegation and historical receipts. Ordinary v3 delegation never synthesizes formal v1 provenance, configuration digests, or native receipts.

## Sandbox, Shared-Checkout Worktree, and Settlement Constraints

- **Sequential sole Writer on shared checkout:** Codex native Executors operate sequentially on the active repository checkout with at most **one active mutating Writer** at a time. Respect active Codex sandbox and approval settings (`-s read-only`, workspace-write, `-a on-request`) without altering host defaults or bypassing denials.
- **Settlement before transfer or Design Regression:** Before replacing a mutating Executor, transferring Writer authority, or issuing a Podway `v3` Design Regression (`group replan`, Base `execution_group.replan_decisions`, or `goal revise`), establish full settlement of the active Executor and all descendants.
- **Commit gate and gated skill handoffs:** [hosts/codex/hooks.json](../../hosts/codex/hooks.json) enforces `AQUARIUM_COMMIT_GATE=task-commit-v1` on roadmap repositories; never bypass it outside an authorized `$aquarium:task-commit` handoff. Class 1 and Class 2 skills follow the direct-read handoff contract ([skill-invocation-gating.md](../skill-invocation-gating.md)), while `agents/openai.yaml` remains UI/policy compatibility metadata without carrying host-specific workflow logic.

## Plan Mode vs. Execution Mode Sorage MCP Boundaries

- Preserve user-global MCP registrations (`mulgae`, `gaori`, `sorage`) in `$CODEX_HOME/config.toml` ([tool-catalog.md](../tool-catalog.md)).
- Sorage `v0.1.6` annotates all 59 MCP tools with `readOnlyHint: true`, which describes internal broker communication rather than physical zero writes ([sorage-collaboration.md](../sorage-collaboration.md)):
  - In Codex `0.172.0` interactive Plan Mode, read-only Sorage MCP calls were admitted while persistent Sorage writes were declined in model reasoning under Plan Mode's non-mutating instructions.
  - In non-interactive `codex -a on-request -s read-only exec`, `mcp__sorage__channel_post` was admitted while direct CLI writes were refused.
  - Always respect actual host or Plan Mode refusals without altering approval settings or falling back to CLI to bypass a tool denial; switch to Execution Mode only with explicit user approval.

## Herdr-Paired `epic-squad` and `herdr-review` Routing

- In `$aquarium:epic-squad`, omitted role profiles inherit Codex native delegation through this profile, whereas **any** explicit `CLI + model` role profile (including same-CLI Codex profiles or cross-CLI Claude/ZCode pools) **always** routes fail-closed through Herdr (`herdr-tui` / `herdr-core`) + Sorage Channel ([epic-squad-collaboration.md](../epic-squad-collaboration.md), [epic-squad-native.md](../epic-squad-native.md)).
- `$aquarium:epic-handler` exposes no `CLI + model` role-profile interface and uses no Sorage Channel for internal single-host role delegation ([epic-orchestration.md](../epic-orchestration.md)); refuse explicit `CLI + model` role profiles fail-closed and redirect them to `$aquarium:epic-squad`, while honoring Master-authorized or Commander-mediated owner-level Sorage Channel/Exchange collaboration under [sorage-collaboration.md](../sorage-collaboration.md) (preserving delegated and leaf exclusions).
- Separately selected technical completion reviews—including `$aquarium:herdr-review` (such as invoking Claude through Herdr for a Codex workflow), `$aquarium:mulgae-review`, or `$aquarium:subagent-review`—retain their own provider and topology independently of role profiles.
