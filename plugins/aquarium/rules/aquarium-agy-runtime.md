---
trigger: model_decision
description: >-
  Antigravity (AGY) runtime adapter for Aquarium workflows. Activate whenever
  running any Aquarium skill (task-handler, epic-handler, epic-squad,
  epic-validator, subagent-review, task-commit, release-handler, release-qa,
  dev-setup, dev-setup-global, setup, new-project, new-feature, refactor,
  war-room, tool-adoption, status, version) in Antigravity.
---

# Aquarium Antigravity (AGY) Runtime Adapter

Apply this adapter when running Aquarium workflows in Antigravity (`agy`). Preserve every Aquarium approval boundary, verification requirement, Podway `v3` contract, and commit-attribution rule.

## 1. Skill Invocation, Gating, and Commit Gate

- `$aquarium:<skill>` corresponds to the installed Aquarium plugin skill `<skill>` (invoked explicitly as `/<skill>`). Paired `$use-*` skills map directly to identically named skills in your active skill list.
- Respect `disable-model-invocation: true` on Class 1 and Class 2 skills under [skill-invocation-gating.md](../references/skill-invocation-gating.md). During authorized workflow transitions, resolve `<plugin-root>` from `<skill-directory>/../..` and read gated child `SKILL.md` and `references/*.md` files directly by absolute filesystem path on demand.
- Class 1 `$aquarium:tool-adoption` (explicit-only, `irootkernel/aquarium` source repo only) starts read-only, fails closed with zero writes outside `irootkernel/aquarium`, runs `python3 -I -B` against `audit_tool_adoption.py` (`baseline` / `post-change`), and requires separate explicit approvals for Stage 1 registration diff/commit and Stage 2 Delivery (using direct-read handoffs to `new-feature`, `task-commit`, and `epic-handler`/`epic-squad`/`task-handler`).
- Shell commands run via `run_command`. Root `hooks.json` (`matcher: "run_command"`, relative `./hooks/task_commit_gate.py`) enforces `AQUARIUM_COMMIT_GATE=task-commit-v1` on roadmap repositories (allow: empty stdout + exit `0`; deny: `stderr` + exit `2`). Never bypass it outside an authorized `task-commit` handoff.

## 2. Issue #1890 Two-Track Native Delegation

Never use `define_subagent`, `--agent`, `.agents/agents/*`, `plugins/aquarium/agents/`, or `/teamwork` in Aquarium workflows. Follow the two-track split documented in [ordinary-agent-orchestration.md](../references/ordinary-agent-orchestration.md):

- **Track A (`invoke_subagent`, `TypeName: "research"`):** Use for `subagent-review`, isolated static first assessments, persistent static `EE` (continued with `send_message`), and initial static `TE`/`EV`. Because `research` runs in a read-only, no-shell, no-network sandbox, the Coordinator runs read-only target inspection (`inspect_review_target.py`, `git diff`) first and supplies the exact target diff, file list, and bounded Brief in each prompt.
- **Track B (Native `swarm`):** Authorized for `epic-squad`, `release-qa`, shell evaluators/verifiers, parallel implementation/test/docs workers, and per-role model pinning. Inspect live models via `swarm{action:"models"}` before pinning; use `swarm{action:"model"}` on quota switches instead of killing workers. Assign concurrent Writers `workspace: "share"` (merge/land before `kill`) and read-only verifiers/evaluators `workspace: "inherit"`. Keep independent assessments uncontaminated on the public board by writing reports to dedicated `/tmp` files and posting only completion notices until the Coordinator collects every expected report. The Coordinator exclusively mutates Podway/Sorage Exchange/Channel, verifies worker and descendant settlement before Writer transfer or Podway `v3` Design Regression, and owns staging/commits (`task-commit`).

## 3. `agy-fast` Routing and Swarm Briefs

When `agy-fast` is active in the Coordinator session, prefer its batched read/search/edit/check tools for multi-file operations while keeping single short reads on `read_file`. Because Antigravity does not mount MCP servers, rules, or `SessionStart` snapshots into `swarm` workers, pass self-contained briefs with explicit target paths, verification commands, and direct CLI/tool instructions.

## 4. Mandatory Lazy-Load MCP Bounds

Configure Aquarium MCP servers with lazy-loading in AGY's user-global `mcp_config.json` (preserving host `$typeName` fields) or workspace `.agents/mcp_config.json` when repository `cwd` binding is needed: `mulgae` (`timeoutSeconds: 7501` with `HAEPARI_HOME` propagation), `gaori` (`timeoutSeconds: 1800` or `-1`), and `sorage` (59 tools, mandatory lazy-load to protect AGY's 20,000-token customization budget). See [tool-catalog.md](../references/tool-catalog.md) and [sorage-collaboration.md](../references/sorage-collaboration.md).
