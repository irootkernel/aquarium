# Antigravity (AGY) Host Variation Profile

This profile defines Antigravity (`agy`, 1st-priority host) runtime delegation mechanics under the [host-neutral runtime adapter contract](../host-runtime-adapter.md) (`ADR-0015`, amending `ADR-0014` Decision 3; narrowed by `ADR-0017` for owner-level Sorage collaboration and Track 2 `P03`/`P06` proposals). The AGY-autoloaded operational rule [rules/aquarium-agy-runtime.md](../../rules/aquarium-agy-runtime.md) (`trigger: model_decision`) stays synchronized with this profile.

> **Verification boundary:** Live AGY tool-level isolation, worker `task_commit_gate.py` firing, `workspace: "share"` patch-harvest, `research` shell limits, and Master-authorized `epic-handler` selective `swarm` pinning remain `runtime unverified` until UTM macOS VM `four-host-qualification` and Master's functional verification.

## Manifest, Gating, Commit Gate, and Hard Prohibitions

- **Plugin manifest and hooks:** `.antigravity-plugin/plugin.json` (`$schema` v1) pairs with root `hooks.json` (`matcher: "run_command"`, relative `./hooks/task_commit_gate.py`) enforcing `AQUARIUM_COMMIT_GATE=task-commit-v1` on roadmap repositories (allow: empty stdout + exit `0`; deny: `stdout` JSON `{"decision": "deny", "reason": "..."}` + exit `0`). Shell commands run via `run_command`.
- **Direct-read gated skills:** `$aquarium:<skill>` maps to `/<skill>`, and paired `$use-*` skills load directly from `~/.agents/skills/`. Honor `disable-model-invocation: true` on Class 1 and Class 2 skills under [skill-invocation-gating.md](../skill-invocation-gating.md) by resolving `<plugin-root>` from `<skill-directory>/../..` and reading gated `SKILL.md` and `references/*.md` files directly by absolute path during authorized transitions.
- **Strict prohibitions:** Never ship or use `plugins/aquarium/agents/` (four-host packaging isolation), never invoke `/teamwork` (conflicting external lifecycle), and never hardcode transient model IDs into skills, references, or rules.

## Invoke-First Native Delegation (Primary Default)

Routine AGY delegation in `epic-handler`, `epic-squad`, `task-handler`, `release-handler`, `release-qa`, and `subagent-review` defaults to `invoke_subagent` with private 1:1 replies to the Coordinator (`CO`):

1. **Static read-only roles** (`subagent-review`, isolated static first assessments, persistent static `EE` continued via `send_message`, initial static `TE`, ordinary v3 report-only `Evaluator`, and Release `EV`):
   - Dispatch via `invoke_subagent(TypeName="research")` (defaulting to `Model="inherit"` unless an explicitly supported tier override is requested).
   - `subagent-review` remains strictly on `research` and reports unsupported overrides fail-closed.
   - Return reports directly without writing `/tmp` JSON result files. Because `research` is treated as a read-only, no-shell, no-network sandbox (while AGY `1.5.26` `research` prompts mention read-only `run_command`), CO runs read-only target inspection (`inspect_review_target.py`, `git diff`) first, embeds the exact diff, file list, and bounded Brief in each prompt, and explicitly prohibits check execution and `podway`/`sorage`/`haeryong` CLI mutations.
2. **Shell-executing verifiers and factual helpers** (Squad-scoped `TE` explicitly granted non-mutating check permission, verification `EX`, `SO`, and all `release-qa` scenario clusters writing `aquarium-release-qa-cluster-result/v1` JSON):
   - Dispatch via **narrowed `define_subagent`** (`EnableWriteTools: true`, `EnableMCPTools: false`, `EnableSubagentTools: false`) + `invoke_subagent(Model="inherit", Workspace="inherit")`.
   - Tool-level exclusion blocks Sorage MCP, `agy-fast` `run_checks` commit-gate bypass, and nested spawning. Because `define_subagent` rules and `SessionStart` inheritance remain unverified, pass self-contained briefs that explicitly instruct workers not to apply Coordinator orchestration clauses and prohibit repository writes and `podway`/`sorage`/`haeryong` CLI mutations against the real repository, workspace, and user global state (`HOME`)—preserving the narrow `release-qa` exception for CLI and Git operations confined strictly inside each cluster's `/tmp` fixture (`HOME`/tool home redirected under `/tmp`).
   - Fall back to `TypeName: "self"` (carrying all sole-Writer prohibitions plus repo-write prohibition and the same `release-qa` `/tmp`-fixture exception) only if `define_subagent` is unavailable or quota-penalized.
3. **Sole Writer (`TO` / `EX`):**
   - Default to `invoke_subagent(TypeName="self", Model="inherit", Workspace="inherit")` (or narrowed `define_subagent` when MCP is unneeded), preserving the single active Writer invariant.
   - Assignment prompts must explicitly state that delegated `self` workers do **not** apply Coordinator orchestration clauses and strictly forbid Podway, Sorage Channel/Exchange, Haeryong, Git staging/commits (`git add` / `git commit` via `run_command` or `agy-fast` `run_checks`/`apply_edits(verify)`), and unauthorized nested spawning.

## Opt-In `workspace: "share"` Patch-Harvest Protocol

Default to a sole Writer on `Workspace: "inherit"`. Keep at most **one active `share` Writer at a time** (matching `adaptive_roles.py`'s single active Writer grant). Under [planning-capabilities.md](../planning-capabilities.md#track-2-conditional-plan-time-opt-in-matrix), CO may conditionally propose post-dispatch Writer `workspace: "share"` isolation at `P03`/`P06` when concrete isolation signals justify it (zero prompt fatigue on routine small single-repo work; never re-propose a declined offer in the same planning scope)—**omitting** `workspace: "share"` proposals whenever the parent checkout already has staged, unstaged, or untracked changes at proposal time. Before any Writer transfer or Podway `v3` Design Regression, verify settlement of every active `invoke_subagent` and `swarm` worker and descendant. Whenever `workspace: "share"` is explicitly used (`invoke_subagent` or selective `swarm`):

1. Require **both** a verified clean parent checkout **and** a recorded base commit SHA before dispatch—holding dispatch if a previously clean parent checkout becomes dirty before dispatch (AGY `1.5.5+` copies parent staged, unstaged, and untracked state into `share` worktrees).
2. Require `self` workers using `agy-fast` to pass an explicit worktree `cwd` so the parent checkout is never mutated, and explicitly forbid worker `git add` / `git commit` inside worker briefs (overriding AGY's built-in `swarm` guidance).
3. Receive the handoff, settle the worker and all descendants, and end write authority **before** harvesting.
4. Harvest `git diff --binary <base>` plus any newly created untracked files without worker commits.
5. Have CO apply and verify the harvested changes in the parent checkout—or, on conflict, rejection, or `group replan` discard, preserve the harvested patch and record its disposition without applying rejected edits to the parent checkout.
6. Only then release or `kill` the `share` worker.

## Selective `swarm` Scopes (Master-Gated Only)

CO calls `swarm` **only** when Master explicitly invokes `/swarm` or approves CO's `swarm` proposal; Invoke-First remains the primary default. Under [planning-capabilities.md](../planning-capabilities.md#track-2-conditional-plan-time-opt-in-matrix), CO may conditionally surface a concise `P03`/`P06` Track 2 proposal for selective `swarm` on large multi-Task `epic-handler` live-catalog pinning or broad `epic-squad` same-model sharding, with zero prompt fatigue on small single-repo work and zero repeated re-proposals if Master declines.

- **`$aquarium:epic-handler` (single-host AGY-native live-catalog pinning):**
  - `$aquarium:epic-handler` exposes **no** `CLI + model` role-profile interface and uses **no** Sorage Channel for internal single-host role delegation ([epic-orchestration.md](../epic-orchestration.md)); explicit `CLI + model` role profiles are refused fail-closed and redirected to `$aquarium:epic-squad`, while Master-authorized or Commander-mediated owner-level Sorage Channel/Exchange collaboration is honored under [sorage-collaboration.md](../sorage-collaboration.md) (preserving delegated and leaf exclusions).
  - When Master authorizes `swarm` in single-host AGY-native `$aquarium:epic-handler`, CO may pin `EE`, `TE`, `TO`, and `SO` strictly via AGY's live model catalog (`swarm{action:"models"}`, never CO-self-selected and never hardcoded transient model IDs) paired with an explicitly selected technical completion review route (such as `$aquarium:herdr-review`), without internal role-delegation Sorage Channel overhead.
  - Leave `plugins/aquarium/shared/adaptive_roles.py` (`route: "native"`, `configuration: "current-coordinator"`, `requested: None`) unchanged; record Master-authorized `swarm` model pinning strictly as Coordinator runtime execution provenance under [evidence-residency.md](../evidence-residency.md).
- **`$aquarium:epic-squad` (profile-omitted AGY-native same-model only):**
  - Any explicit `CLI + model` role profile (including same-CLI profiles) **always** routes fail-closed through Herdr + Sorage Channel ([epic-squad-collaboration.md](../epic-squad-collaboration.md)) and is never substituted by AGY `swarm`.
  - Profile-omitted AGY-native roles run on CO's current model (`configuration: "current-coordinator"`). Master-gated `swarm` is scoped strictly to same-model broad parallel board coordination (`tasks`/`n` sharding, `@mention`, live `/swarm board`), **without per-role model pinning or cross-model switching** (cross-model quota switching is forbidden here), keeping at most one active `share` Writer at a time.
- **`$aquarium:release-qa`:**
  - Master-gated `swarm` may coordinate broad parallel scenario clusters or Master-directed live-catalog model pinning via `swarm{action:"models"}` (never CO-self-selected), with active-swarm `swarm{action:"model"}` quota recovery permitted only under **pre-disclosed quota-recovery authority** in the execution approval.
- **Quota recovery and no silent model swaps:**
  - Across all AGY selective `swarm` workflows, CO must **never** silently invoke `swarm{action:"model"}` to replace a Master-pinned or Coordinator-locked model, and `swarm{action:"model"}` is never a launch trigger. In single-host AGY-native `$aquarium:epic-handler`, active-swarm quota/capacity recovery requires either **explicit Master direction** at the failure boundary or **pre-disclosed quota-recovery authority** granted in the execution approval.
- **Mandatory `swarm` worker and board controls:**
  - `swarm` workers mount zero MCP servers, rules, or `SessionStart` snapshots; supply self-contained briefs with explicit paths, verification commands, direct CLI/tool instructions, and explicit prohibitions on `git add`, `git commit`, `swarm add` (nested helpers survive worker `kill`), and `swarm model`.
  - Isolate independent evaluator/reviewer assessments to dedicated `/tmp` files with completion notices on the public board until CO collects all expected reports.
  - Patch-harvest `workspace: "share"` Writers after settlement and before `kill`; keep read-only verifiers on `workspace: "inherit"`; check `swarm{action:"status"}` at settlement to confirm zero stray helpers.
  - Omit `narrator`; keep any optional `monitor` strictly read-only status-only and settled/killed before closeout; keep real-repo/workspace/global Podway, Sorage, Haeryong, staging, and commit mutations CO-only (preserving `release-qa`'s `/tmp`-fixture exception).

## `agy-fast`, Lazy-Load MCP Bounds, and Plan Mode Caveat

- **`agy-fast` routing:** When `agy-fast` is active in CO, prefer batched read/search/edit/check tools for multi-file operations while keeping single short reads on `read_file`. `invoke_subagent(TypeName="self")` inherits active MCP (`agy-fast`), rules, and `SessionStart` (passing explicit worktree `cwd` under `Workspace: "share"` and forbidding `git add`/`git commit` via `run_checks` or `apply_edits(verify)`).
- **Mandatory lazy-load MCP bounds:** Configure Aquarium MCP servers with lazy-loading in AGY's user-global `mcp_config.json` (preserving host `$typeName` fields) or workspace `.agents/mcp_config.json` when repository `cwd` binding is needed: `mulgae` (`timeoutSeconds: 7501` with `HAEPARI_HOME` propagation), `gaori` (`timeoutSeconds: 1800` or `-1`), and `sorage` (59 tools, mandatory lazy-load protecting AGY's 20,000-token customization budget; see [tool-catalog.md](../tool-catalog.md) and [sorage-collaboration.md](../sorage-collaboration.md)).
- **Plan Mode Sorage MCP caveat:** Interactive AGY Plan Mode without headless bypass remains `unverified` for Sorage's `readOnlyHint: true` tools; never rely on `--mode=plan --dangerously-skip-permissions` admission to execute persistent Sorage writes in AGY Plan Mode.
