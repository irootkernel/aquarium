# ADR-0014: Route Antigravity Roles Through Two-Track Native Delegation

**Status:** `Accepted`

**Recorded:** `2026-12-04`

**Acceptance scope:** Covers the Antigravity (AGY) delegation contract established in [TASK-249 and TASK-251](../roadmap/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode), qualified on candidate VM runs under `--dangerously-skip-permissions` and accepted by Master within overall `EPIC-052` closeout on `2026-12-04`. Separate non-bypass interactive AGY UI checks remain an independent boundary.

## Context

In Antigravity (AGY), `invoke_subagent(TypeName="research")` executes in a read-only, network-free sandbox without command execution or shared mutable workspaces, while AGY Issue `#1890` renders runtime-registered custom subagents via `define_subagent`, CLI `--agent`, `.agents/agents/*`, plugin-bundled `plugins/aquarium/agents/`, and `/teamwork` unreliable or incompatible across single-repo four-host packaging. Coordinators driving `epic-squad`, `release-qa`, and file-editing Writers still need parallel isolated worktrees (`workspace:"share"`) and shell-backed test/lint execution without losing role independence.

## Decision

Adopt explicit two-track native delegation in AGY via [`rules/aquarium-agy-runtime.md`](../../plugins/aquarium/rules/aquarium-agy-runtime.md) (`trigger: model_decision`):

1. **Track A (`invoke_subagent(TypeName="research")`) for read-only / non-shell roles:** Dispatch static code/doc reviewers, static `Epic Evaluator` passes, and initial read-only `Task Evaluator` / `Evaluator` assessments via built-in `research` subagents returning bounded text reports.
2. **Track B (native `swarm`) for shell execution and Writers:** Dispatch shell-dependent evaluators, verifiers, and implementation Writers using AGY's native `/swarm` primitives:
   - Writers use `workspace:"share"` with self-contained briefs (explicit task identity, canonical references, and definition of done), while read-only checkers keep `workspace:"inherit"`.
   - Subagents write structured reports only under `/tmp` paths outside the repository working tree and coordinate via short swarm-board status signals rather than mutating repo files or shared state.
   - Model selection respects `swarm{action:"models"}` pinning rules (inheriting Coordinator model unless explicitly overridden).
   - Procedure-backed workflows (`podway.procedure/v3` + Execution Group `v1`) enforce normal Design Regression settlement checks on Track B workers before advancing.
3. **Strict prohibition of legacy custom-agent mechanisms:** Prohibit `define_subagent`, CLI `--agent` flags, `.agents/agents/*`, `plugins/aquarium/agents/`, and `/teamwork` across Aquarium AGY workflows, references, and packaging validation (`tests/validate.rb`).

## Consequences

- AGY workflows run reliably within Antigravity's native sandbox and swarm isolation boundaries without failing on unimplemented custom agent files or leaking dirty state across parallel Writers.
- Reviewers stay strictly isolated from Writers (`research` read-only sandbox or dedicated `inherit` swarm verifiers), preserving independent evaluation.
- Packaging stays compatible with Claude Code (`hosts/claude/agents/*.md`), Codex, and ZCode because zero plugin-root `agents/` files are shipped.

## Rejected Alternatives

- **Registering custom runtime agents via `define_subagent` or `.agents/agents/*`:** Rejected due to AGY Issue `#1890` compatibility limits and root-collision risks across hosts.
- **Running Writers inside the Coordinator's shared workspace without `workspace:"share"`:** Rejected because concurrent edits corrupt working trees and bypass explicit settlement checks.
- **Granting `research` subagents write/shell escalation:** Rejected to preserve built-in read-only safety for static review passes.

## References

- [AGY runtime adapter rule](../../plugins/aquarium/rules/aquarium-agy-runtime.md)
- [Agent orchestration specification](../specs/agent-orchestration.md)
- [ADR-0013: Unify four-host plugin delivery in one repository](0013-single-repo-four-host-plugin-unification.md)
