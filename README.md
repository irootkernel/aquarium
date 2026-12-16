# Aquarium

<img alt="Aquarium AI Fleet engineering ecosystem" src="plugins/aquarium/assets/hero.png" width="100%">

**Software engineering with AI Fleets, not vibe coding.**

English · [한국어](README.ko.md)

By [Root Kernel](https://rootkernel.xyz) · Support: [cs@rootkernel.xyz](mailto:cs@rootkernel.xyz)

Architected by Claude · Built by an AI Fleet

Aquarium is a plugin for engineering reliable software with AI Fleets across **Antigravity (AGY)**, **Claude Code**, **Codex**, and **ZCode (GLM)**. This repository is Aquarium's single source and ships first-class plugin packaging for all four hosts. Aquarium connects specialized agents, models, and development tools into workflows with three rules: every task has a tracked state, completion needs verified evidence, and consequential actions wait for your approval.

Aquarium is growing beyond vibe coding toward Agentic Engineering, Loop Engineering, Graph Engineering, and the practices that come next. These are not separate products or a rigid maturity model. They name a direction: AI work that is more specialized, more iterative, more connected, and more accountable.

## Supported Agent Hosts

Aquarium packages all four host editions directly from this single repository (`irootkernel/aquarium`), adapting manifests, isolated hooks, role routing through a shared four-host runtime adapter (`plugins/aquarium/references/host-runtime-adapter.md` and `plugins/aquarium/references/hosts/{agy,claude,codex,zcode}.md`), and companion checks per host:

- **Antigravity (AGY)**: `.antigravity-plugin/`, root `hooks.json`, `rules/aquarium-agy-runtime.md` (`trigger: model_decision`), Invoke-First native delegation (`research` static reviewers, narrowed `define_subagent` shell verifiers/`SO`/`release-qa` clusters, sole-Writer `self` with opt-in single-Writer `workspace: "share"` patch-harvest) plus Master-authorized selective `swarm` (single-host `epic-handler` live-catalog pinning via `swarm{action:"models"}`, same-model `epic-squad`, and `release-qa`)
- **Claude Code**: `.claude-plugin/`, `hosts/claude/hooks.json`, `hosts/claude/adapter.md`, `hosts/claude/agents/*.md` (`model: inherit`), `$CLAUDE_CONFIG_DIR/skills/` canonical symlinks
- **Codex**: `.codex-plugin/`, `hosts/codex/hooks.json`, ordinary native subagents, `[features].hooks` and `/hooks` trust
- **ZCode (GLM)**: `.zcode-plugin/`, root marketplace source, `hosts/zcode/hooks.json`, built-in `Agent` role routing (separate from external Herdr `herdr-zcode` factual `SO`)

## How Aquarium Is Built

Aquarium itself is built by an AI Fleet, with Claude as its architect. Claude sets the design inside this single source repository, and the fleet implements and qualifies every change across AGY, Claude Code, Codex, and ZCode.

## Why Aquarium

Even capable AI tools, used one at a time, leave the engineer to track context, approvals, task state, and evidence by hand. Aquarium connects them into one workflow and keeps these rules:

- **Work has identity.** A delivery task or epic lives in your roadmap with an ID and a lifecycle state. Commits go through `task-commit`, which records the lifecycle change you confirm instead of skipping it. Their trailers identify the responsible Aquarium skill, Epic, and Task, preserving the original skill when setup changes are committed later.
- **Delivery is phased and gated.** Task, Epic Goal, Validation, feature/project/refactor Design and Diagnosis select a Procedure that fits the actual work, reusing adequate definitions or preparing a qualified adaptation or composition. Applicable work, checks, independent assessments and selected reviews remain due. Nothing changes before you approve the plan. Every applicable roadmap requirement must map to current evidence. Closeout waits for your explicit approval. Adopted definitions stay local for recovery. After successful use, Aquarium can offer a useful whole Procedure or fragment for your library; its exact content needs your consent, application follows original finalization, and its commit needs separate authority. Declining keeps the completed work and local recovery material.
- **Evidence is verified.** A command's exit code decides pass or fail. Review findings stay advisory until Aquarium validates and reprioritizes them locally. Approved handlers fix and verify valid issues. Simple corrections with direct proof settle locally; changes requiring further independent judgment receive another review. Depending on scope, a Low issue is fixed locally, recorded as deferred feedback, or turned into a TODO candidate; once that finite set is settled and checked, its historical count does not trigger another review.
- **Evidence has a residence.** Ignored Mulgae, Gaori, Podway, and Sorage runtime artifacts (including derived `.sorage/**` markers and Installation-directory Exchange working bodies outside the Vault Git worktree) support the active workflow but never become roadmap history or durable repository authority. When downstream correctness truly requires retained evidence, Aquarium promotes only reviewed bounded artifacts into a tracked package outside canonical documentation.
- **Loops are bounded.** A clean review ends the loop at once. Review budgets are maxima rather than targets, eligible corrections settle locally, and changes requiring further independent judgment receive their authorized confirmation.
- **Invariants and tests are contracts.** Release QA re-runs repository-owned active Design Gates when they are enrolled. The test contract runs prepare, unit, integration, and E2E in order, fails on a missing prerequisite instead of skipping it, and gives a new project no waivers.
- **You keep authority.** Installing tools, sending source to a provider, staging, committing, pushing, and publishing each need their own approval. New-feature writes design documents within the requested scope for review in your working tree; you accept the final content before delivery. Other design workflows and setup files retain exact-diff approval. A local hook catches direct shell commits in roadmap repositories and points them to `task-commit`.
- **Work can pause, resume, and hand off.** `task-handler` and `epic-handler` support plan-only runs, explicit plan handoff to another agent, and resuming a matching session. A plan by itself creates no runtime state.

This single repository adapts workflows natively for Antigravity (AGY), Claude Code, Codex, and ZCode. Aquarium deliberately integrates a defined toolchain instead of abstracting over interchangeable tools. It owns the contracts among the four plugin hosts, Dolgorae, Herdr, Podway, Sanho, Mulgae, Gaori, Sorage, Haepari, Haeryong, `stack-diagram`, Ouroboros, Lora, Deslop, Humanizer, and im-not-ai. Each contract says when a tool runs, what it may decide, and how its output becomes evidence for the next step.

## Install

Install Aquarium directly from `irootkernel/aquarium` for your host (new users only run these install steps and the first-time setup checklist below; if you previously installed an older single-host edition or a manual `v0.1.23` package, follow [Upgrading and Legacy Migration](#upgrading-and-legacy-migration) first):

- **Antigravity (AGY):** Install from a local checkout (or the unpacked `aquarium-v0.1.24-agy.zip` release archive), or from the Partner Marketplace once listed (`rules/aquarium-agy-runtime.md` and root `hooks.json` activate with the plugin):

  ```bash
  git clone https://github.com/irootkernel/aquarium.git
  agy plugin install ./aquarium/plugins/aquarium
  # Or once Partner Marketplace listing is active:
  # agy plugin install aquarium@antigravity-plugins-partners
  ```

- **Claude Code:** Add the `root-kernel` marketplace from `irootkernel/aquarium` and install `aquarium@root-kernel` (`hosts/claude/hooks.json` and `hosts/claude/agents/*.md` apply per host; pass `--sparse .claude-plugin plugins` before the source for a sparse checkout):

  ```bash
  claude plugin marketplace add irootkernel/aquarium
  claude plugin install aquarium@root-kernel
  ```

- **Codex:**

  ```bash
  codex plugin marketplace add irootkernel/aquarium --ref main
  codex plugin add aquarium@root-kernel
  ```

  Restart Codex after installing or upgrading, then open `/hooks` and explicitly trust Aquarium's roadmap commit guard (`hosts/codex/hooks.json`).
- **ZCode (GLM):** Clone `irootkernel/aquarium`, register the repository root catalog, and install `aquarium@root-kernel`:

  ```bash
  git clone https://github.com/irootkernel/aquarium.git
  zcode plugins marketplace add ./aquarium
  zcode plugins install aquarium@root-kernel
  ```

  Installed marketplace plugins execute `hosts/zcode/hooks.json` directly without `workspace-hook-trust-v1.json`, while `zcode hooks trust` manages workspace hooks in `.zcode/config.json` or `zcode.json` (ZCode `0.18.0` ignores `disable-model-invocation: true` as a documented host limitation).

### First-time setup after installing

Installing the plugin registers skills, rules, and hooks only (it does not auto-install external CLIs or modify your workspace). Before running feature or task workflows on a machine for the first time:

1. Start a new host session (on Codex, trust `/hooks` first).
2. Run `$aquarium:dev-setup-global` once (with your active `--host agy|claude|codex|zcode`) to inspect and, after approval, prepare `aquarium-python`, user-global tools and the 19 canonical trusted skills in `~/.agents/skills/` (including optional `use-haeryong` and `stack-diagram`), required host companions (`agy-fast` + `gemini-frontend-design`/`demolab` on AGY; `$CLAUDE_CONFIG_DIR/skills/` canonical absolute symlinks on Claude Code, where absent optional skills report `not_installed` without degrading readiness), and host-scoped MCP configuration.
3. Inside each project repository, run `$aquarium:setup` (or `$aquarium:dev-setup` for development setup only) to apply managed Podway v3 Procedures, `AGENTS.md`, documentation settings, and test contracts.

The local commit guard catches direct shell commits in roadmap repositories across all four hosts, though indirect commits created by another tool may bypass it.

Install or update the Aquarium plugin through your host's plugin-management flow. A plugin-only request does not invoke `$aquarium:dev-setup-global` or start global tool diagnostics. Request global development tool setup separately when needed.

Aquarium does not vendor third-party skill or documentation sources. `$aquarium:dev-setup-global` checks and updates user-global tools in `~/.agents/skills/` (including unified `humanize-korean`, optional `use-haeryong` and `stack-diagram`, `$CLAUDE_CONFIG_DIR/skills/` canonical absolute symlinks, `~/.aquarium/backups/` collision handling, and `--host agy|claude|codex|zcode` companion inspection) from exact upstream sources, while `$aquarium:dev-setup` trusts canonical global skill presence and configures repository state plus `AGENTS.md` guidance. Project guidance can opt English documentation into a final Humanizer pass and Korean documentation into a final im-not-ai pass. The upstream `$deslop` skill is required when Task refinement is due, including canonical and direct phase execution.

Aquarium's Python helpers that need third-party packages use a shared user-global virtual environment prepared by `$aquarium:dev-setup-global`. It supplies PyYAML and `jsonschema` across projects without changing project environments or global Python packages. Existing users must prepare this environment once after updating; plugin installation does not install it automatically. An installed Python 3.11 or newer is required for bootstrap; environment creation uses the matching Apple Silicon CPython wheel coverage described in the runtime contract. Standard-library setup inspection remains available before runtime preparation. Podway opt-out and non-Git `new-project` paths retain their dependency-free behavior. See [Python runtime setup](plugins/aquarium/references/python-runtime.md).

## Development Without the Shared Channel

Aquarium removes the optional `aquarium-dev` manager, launcher, MCP server and producer targets. Develop with supported installed releases and disposable fixtures; run installation-dependent checks in the dedicated UTM VM. The host-only VM adapter builds exact committed plugin artifacts without the channel.

Existing installations need a separately approved native transition, session/client settlement, and exact cleanup; source removal alone does not establish host inactivity. Historical transition records remain in [`tests/vm/README.md`](tests/vm/README.md), and the production-namespace separation decision lives in [ADR-0008](docs/architecture-decision-records/0008-separate-development-and-production-environments.md).

## Main Workflows

1. **Shape** — `$aquarium:new-project` turns a goal into an approved PRD and a first roadmap. `$aquarium:new-feature` and `$aquarium:refactor` create or revise one epic. `$aquarium:war-room` diagnoses a hard bug and proposes the next work unit, confirms that no corrective work is needed, or reports an incomplete investigation. It does not implement the fix.
2. **Deliver** — `$aquarium:task-handler` runs one roadmap task through the stages above. With an approved execution envelope, `$aquarium:epic-handler` routes single-host native delegation across AGY, Claude Code, Codex, and ZCode through the [four-host runtime adapter](plugins/aquarium/references/host-runtime-adapter.md) (defaulting to Invoke-First on AGY, with opt-in Master-authorized selective `swarm` role pinning via `swarm{action:"models"}` and opt-in single-Writer `workspace: "share"` patch-harvest, no Sorage Channel, and explicit `CLI + model` profiles redirected to `$aquarium:epic-squad`), implements, verifies, reviews, and commits each Task through `$aquarium:task-commit`, then audits and corrects the whole epic. Task completion and internal validation proceed under your delegation. The handler asks for your overall acceptance after preparing final closeout.

3. **Validate** — `$aquarium:epic-validator` re-checks a completed epic from a clean start and fixes the gaps it confirms. Task, Epic and validation plans recommend Mulgae for small work, Subagent Review for medium work, and Herdr for large work, adjusted for difficulty and impact. The user selects the route or explicitly waives delegated review. Each route checks its own prerequisites and has no automatic fallback. `$aquarium:mulgae-review` provides one report-only review of an exact change or completion target. `$aquarium:herdr-review` uses a fresh, explicitly requested reviewer on a verified Herdr TUI or Core runtime for staged, HEAD, commit, or range targets. Explicit standalone reviews default to `staged`, stay report-only, and retain their reviewer for optional `$aquarium:herdr-review-repeat` consensus dialogue. Handler-delegated and direct `task-review` checkpoints close their owned reviewer immediately after admission and any Squad Channel recovery. `$aquarium:subagent-review` uses three fresh base reviewers in the current harness, adding a UI/UX specialist for UI-related work, with one target and shared Review Brief, standalone or embedded. Aquarium adjudicates findings and keeps technical verdicts separate from completion assessment.
4. **Release** — `$aquarium:release-handler` assigns bounded preparation, edits, gates and corrections to Executors. Independent assessments cover plan, exact-candidate QA readiness, publication readiness before the first mutation and publication completion from original evidence. The same Coordinator calls `$aquarium:release-qa`, delegates bounded finding fixes to one correction Executor, and preserves actual confirmation and separate commit/publication authority. Retarget-only and separately requested next-cycle headings keep their bounded paths.

Finish active releases with their installed workflow before updating, then start
new invocations under the updated release contract. This unified source integrates
[preparation and QA](plugins/aquarium/skills/release-handler/references/release-preparation.md),
[both gate orders and post-hook binding](plugins/aquarium/skills/release-handler/references/gate-convergence.md),
and [publication assessments/recovery](plugins/aquarium/skills/release-handler/references/publication-recovery.md).
Original publication and policy-due VM cleanup evidence remain distinct from
assessment and authority; recovery reconciles the same Job before replacement.
See [actual `v0.1.24` pre-publication UTM VM observations](tests/vm/README.md#v0124-pre-publication-vm-acceptance-and-four-host-qualification-epic-053-task-256)
for the passing AGY-primary `release-acceptance` (`12/12`) and `four-host-qualification` (`6/6`) records (while earlier [EPIC-031 directed closeout notes](tests/vm/README.md#epic-031-verification-and-directed-closeout) stay preserved as historical context). Live post-publication host install checks and Master's independent manual skill verification remain separate.

The development source includes explicitly invoked `$aquarium:epic-squad` for one roadmap Epic. Separate Task and Epic Evaluators assess plans and results; Task Operators deliver or independently review work, with one active Writer. Required first assessments remain due, while corrections retain applicable evidence and revisit affected scopes. Omitted role profiles inherit native host delegation through the [four-host runtime adapter](plugins/aquarium/references/host-runtime-adapter.md) (on AGY, Invoke-First by default, with Master-authorized selective `swarm` limited to same-model board coordination and opt-in single-Writer `workspace: "share"` patch-harvest; per-role pinning and cross-model switching are forbidden). Any explicit `CLI + model` role profile (including same-CLI profiles matching the Coordinator) routes fail-closed through the shared Herdr TUI/Core selector and Sorage `v0.1.6+` Channel. New Squad
runs use dedicated Goal and Validation procedures. Mixed teams need compatible
Sorage `v0.1.6+` Channel support when the first Herdr role is due, and
cross-project Exchange in Squad stays Coordinator-only. Native-only and
retained runs keep their existing transport, and explicit Podway opt-outs
follow ordinary Squad execution. Only an approved `Support Operators` profile
with exact `cli: "herdr-zcode"`, model, and effort may use the wrapper on the
selected runtime. Its scope is read-only factual work with reporting through
the bound Sorage Channel. Pre-publication UTM macOS VM `four-host-qualification` (`6/6 PASS`, covering AGY `workspace: "share"` patch-harvest and Master-authorized `epic-handler` selective `swarm` pinning) and `release-acceptance` (`12/12 PASS`) passed ahead of `v0.1.24`, while live post-publication four-host installs and Master's independent manual four-host verification remain separate. See the [collaboration contract](plugins/aquarium/references/epic-squad-collaboration.md),
[Sorage collaboration contract](plugins/aquarium/references/sorage-collaboration.md),
the [native Squad observations](tests/vm/README.md#native-squad-installed-cases),
and the [installed TASK-233 observations](tests/vm/README.md#task-233-installed-herdr-runtime-observations).
The retired `epic-squad` scenario was consolidated into the
[Squad Channel scenario](tests/vm/recipes/scenarios/squad-channel.md), which
covers the packaged workflows against Sorage `v0.1.6+`, including default-policy Plan Mode.

When an `execute`-mode ordinary feature Epic outside Plan Mode meets the dossier threshold and its canonical requirements are settled, `$aquarium:epic-handler` or `$aquarium:epic-squad` runs in-flow Auto-Dossier (`aquarium-design-v3`, omitting `target.design.caller`) after one `P01` pre-planning confirmation, reviews the draft pre-write with an independent Design Evaluator, obtains exact-diff approval and a separate one-time `$aquarium:task-commit` grant (`Aquarium-Workflow: aquarium:new-feature`), completes and releases the Design session via caller-owned `archive` (or retained `T01` plain `start` auto-archive), and re-enters `P01 → P02/P02D → P03` in the same conversation (with native `P01.5` parity on Podway opt-out, and composite-SOT waiver fallback on decline). If discovery or review finds missing or contradictory product decisions or a broken declared dossier link (a semantic gap), it fails closed without committing, releases any opened Design session, and escalates to full `$aquarium:new-feature` Design (retaining `target.design.caller`), which finishes with an exact new-conversation request once its approved documents and any required commit are complete.

Use `$aquarium:setup` for one project’s development, documentation and testing setup, in that order. It reuses an approval while its concrete actions, targets, candidate and effects still match, preserves existing documentation paths and IDs by default, and reports each area separately. A planning-only project can finish development and documentation work while testing remains blocked on implementation. The children remain independently usable; development-only bundles still require an explicit manifest.

Foundations: `$aquarium:docs-setup` governs canonical documentation structure, roadmap IDs, and explicitly adopted directory `AGENTS.md` guides. `$aquarium:test-setup` enrolls a repository in the common test contract. `$aquarium:dev-setup-global` maintains user-global tools; `$aquarium:dev-setup` automatically diagnoses repository configuration and agent guidance (with opt-in `--include-haeryong` read-only checks when Haeryong is requested or present), proposing changes only when needed. `$aquarium:dev-setup-bundle` delegates those two scopes across several repositories from one v2 manifest with per-target MCP scope, Sorage Project slug, Mulgae artist intent, and additive `haeryong` and `stack-diagram` tool tokens (neither is an MCP tool; `stack-diagram` selects global skill readiness and optional guidance routing only).

Optional Haeryong (`v0.1.0`/`v0.1.x`) and `stack-diagram` (`>=v0.8.0`) authoring follows [haeryong-integration.md](plugins/aquarium/references/haeryong-integration.md). Only eight workflow-owner skills may initiate explicitly authorized Haeryong writes: Design (`new-project`, `new-feature`, `refactor`), Delivery (`task-handler`, `epic-handler`, and `epic-squad` Coordinator-only), Diagnosis (`war-room`, strictly after its read-only Podway Group finishes), and Validation (`epic-validator`). Plan Mode permits only zero-write probes; authorized writes default to local unpublished non-AI drafts (`features.drafts`, `ai.enabled: false`), and direct publication requires separate explicit approval. If `$stack-diagram` is absent or offline, workflows fall back to inline SVG or local static assets without blocking delivery.

General development setup and mise-scoped requests inspect existing project mise
configuration and language version declarations. They separately observe tools
from inherited PATH with working directory `/`, refusing relative or
repository-resolving executables. mise preparation, local adoption and runtime
or dependency installation require their disclosed approvals and preserve
existing versions and environments. If the installed status runtime predates
the `mise` scope, approve its update before recording that setup result. See
[project toolchains](plugins/aquarium/references/project-toolchains.md).

`$aquarium:version` compares the current plugin and supported tools with their
official GitHub latest stable releases. It includes installed CLI and external
skill versions, reports missing or unverifiable values, and supports offline
requests. It does not install or upgrade anything.

`$aquarium:status` reports the local production setup ledger, including stored
Go, Rust, Python, TypeScript, and Dart version declarations for each recorded
repository. Setup records those declarations automatically; an explicit
`aquarium-status refresh-languages` updates existing rows. Reporting does not
rerun setup or check installed toolchains. Optional release refresh is explicit,
and forgetting one recorded checkout requires approval bound to its current
revision and digest. Global setup diagnoses the managed `aquarium-status`
runtime; a plugin update alone does not replace it. Submitting scoped `haeryong`
or `stack-diagram` setup records requires an approved managed `aquarium-status`
runtime update first.
The ledger contains development setup attempts; a development `ready` result does
not establish documentation, testing or coordinator-wide readiness.

Aquarium ships 34 bundled skills, including `$aquarium:initiative-commander` for multi-repository Initiatives and `$aquarium:tool-adoption` for adopting released versions of its nine `irootkernel/*` ecosystem tools (`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, and `herdr-zcode`) inside `irootkernel/aquarium`. `$aquarium:tool-adoption` rejects any other repository with zero writes and supports five modes (`execute`, `plan-only`, `register-only`, `audit-only`, and `resume`). Stage 1 runs read-only release intake and the stdlib-only [`audit_tool_adoption.py`](plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py) auditor, then registers one roadmap Epic or `EPIC-000` Task with a temporary Work Dossier through `new-feature` and settles the Design session. After a separate Delivery approval, Stage 2 continues in the same conversation through `epic-handler` (default), `epic-squad`, or `task-handler`, keeps each executing handler's commit attribution, and deletes the temporary Dossier at closeout.

`$aquarium:initiative-commander` (explicit Class 1 entrypoint; `execute`, `plan-only`, and `resume`) coordinates multi-repository Initiatives (`INIT-*`) across hub-owned (`docs/initiatives/`) or shared-docs/multi-scope (`docs/project/initiatives/`) Initiative Homes, keeping each participating repository sole authority over its own roadmap, commits, and `<repo>/.podway/` slot. Phase 0 runs read-only discovery (`plan-only` and host Plan Mode make zero writes), and `execute` requires separate approval before drafting or committing a missing `INIT-*` SOT. Once you approve the upfront `Initiative Execution Envelope`, Commander creates a user-private non-Git Podway `DIRWS` workspace (`~/.aquarium/initiative_podways/<INITIATIVE_ID>/`, `0700`/`0600`) for `aquarium-initiative-v3`; an explicit pre-session Podway opt-out skips that directory and all Podway commands. Commander launches child `$aquarium:epic-handler` and `$aquarium:epic-squad` sessions via nested Herdr with `XREFS` `--context-ref` (excluding `herdr-zcode` from `commander_launch`), runs Tier-1 per-repo full tests, and holds completed child Epics `In Review` before Epic Validation so `<repo>/.podway/` stays free for follow-on same-repo Epics. It then runs isolated Tier-2 cross-project E2E, routes any cross-repo defects back to the owning repository via `pre-validation-remediation` without cross-repo hand-patching, and runs post-Tier-2 Validation before closeout. In v1, child Epic `P06` plan approvals (with exact plan path and `plan_sha256`), child and final closeouts (`source == "user"`), interactive CLI prompts, and status updates always escalate to you. Live multi-repo Initiative execution remains unverified until UTM macOS VM `four-host-qualification` and live cross-project verification.

## How the Ecosystem Connects

- [Podway v0.2.20](https://github.com/irootkernel/podway/releases/tag/v0.2.20) or a later stable version supplies local execution memory on Apple Silicon macOS. Store 18 uses `podway.workspace/v4`, supports attribution-only `XREFS` (`--context-ref`, bounded ambient `AQUARIUM_CONTEXT`, and write-free `context show`), and adds opt-in standalone non-Git directory workspaces (`DIRWS`) selected via global `--workspace` strictly outside `.git` trees. Git-backed `task-handler`, `epic-handler`, `epic-squad`, `epic-validator`, `new-project`, `new-feature`, `refactor` and `war-room` use Procedure v3 Bases and Execution Group v1 by default, while `$aquarium:initiative-commander` runs the additive reusable `aquarium-initiative-v3` pair inside user-private non-Git `DIRWS` (`~/.aquarium/initiative_podways/`) with `XREFS` child correlation so participating `<repo>/.podway/` slots stay collision-free. Opt out before the first managed-session mutation. Global setup verifies [use-podway](https://github.com/irootkernel/podway/tree/d323777460080b2a31f52cf3cbf589067d5f7b78/skills/use-podway) for lifecycle and [create-podway-procedure](https://github.com/irootkernel/podway/tree/d323777460080b2a31f52cf3cbf589067d5f7b78/skills/create-podway-procedure) for authoring at the fixed v0.2.20 commit across supported CLI versions. Store 18 refuses Store 1 through 17 without automatic migration: for this breaking upgrade, settle sessions with their original writer, update the CLI and both skills through approved setup, and use a separate `dev-setup` managed-pair update. Runtime history discard and `$use-podway`-owned exact-workspace `workspace remove` require explicit approval.
- [Gaori](https://github.com/irootkernel/gaori) runs your existing checks, keeps the raw logs, and returns a bounded summary as evidence. Gaori integration is optional, and the command's exit code stays the pass/fail authority.
- [Mulgae](https://github.com/irootkernel/mulgae) v0.1.28 or newer gives completed tasks and epics, plus explicitly requested standalone targets, an advisory multi-provider review of the original workspace, index or resolved Git objects through native read-only restrictions. Live reviews use a capacity-one `mulgae-review` advisory lock in the selected private `HAEPARI_HOME`; a validated inherited `HAEPARI_LOCK_GRANT` is borrowed read-only within that installation. Mulgae owns this coordination without an outer Aquarium wrapper. Local preflight, receipt-bound inspection and no-change reviews need no lock. Providers run from a neutral reviewer home. Mulgae retains reports and selected evidence under `.mulgae/`, without a full-source snapshot or replay archive. Callers keep workspace/index unchanged through completion; the native source identity describes selection metadata. Aquarium supplies the purpose and Review Brief, then verifies and reprioritizes findings without rewriting native lifecycle state. Completion reviews automatically submit the original criteria for native requirements assessment and consume every item under the publication receipt. Config v5 requires deliberate migration, and `.mulgaeignore` no longer excludes files.
- New Mulgae projects default to ZCode GLM-5.4 at `max` and Grok `grok-4.7` at `high`. Retired Cursor, Codex, AGY and legacy Kimi policies require an approved shared configuration edit and `mulgae init --refresh-local`. Reads and exports of retired-provider history are refused.
- [herdr-zcode](https://github.com/irootkernel/herdr-zcode) v0.2.0 is an official checksum-verified GitHub archive. Its package declares `private: true` and `license: UNLICENSED`. Aquarium installs the dependency-free archive with offline npm and lifecycle scripts disabled. The approved two-file `use-herdr-zcode` source is separate for v0.2.0. Later releases can supply their own verified tagged tree. Scoped setup and version inventory cover the CLI. Herdr Core, ZCode Desktop and Grok CLI remain upstream prerequisites.
- [Sorage](https://github.com/irootkernel/sorage) brokers local document handoffs (`HND-027` forbids fresh same-Project self-handoffs), Project Memos, Channels, and cross-project Exchanges across at least two Projects registered in the same local `SORAGE_HOME` Installation (`schema >= 16`). Aquarium supports stable `v0.1.6` through `v0.1.x` on Apple Silicon macOS with all three release-matched skills (`use-sorage`, `start-exchange`, and `join-exchange`, excluding the orphan `skills/exchange-loop.md` file in Sorage tags). Sorage `v0.1.6` exposes 59 MCP tools (`35` M9 plus `24` Exchange) with optional global or host-scoped MCP configuration (`--host agy|claude|codex|zcode`), MCP-first execution with an automatic in-server Exchange session keeper, and same-context CLI fallback (`sorage exchange session <id> --stdin-lifetime --json` for active Exchange sessions). CLI diagnosis and installation, local installation initialization, and Project registration each require separate approval, and the paired skills handle recovery when write outcomes are uncertain. Upgrading `v0.1.4` (`schema 12`) or `v0.1.5` (`schema 16`) storage to `v0.1.6` (`schema 17`, `format 5 notices`) is one-way. Complete a matching-prior-binary backup, verification, and separate restore drill before installing `v0.1.6` and all three skills, confirming `preflight` reports `upgrade_required`, running Sorage's `backup run --as-user` migration step, verifying `doctor` and backups, and reconnecting MCP. Roll back only by restoring that retained backup with its matching prior binary into fresh home and Vault directories. Detailed Exchange working bodies and registered workspace-confined material copies live in the Installation state directory outside the Vault Git worktree and are excluded from `format 5` backups (`gitBackup.snapshot.redactWorkspacePaths` applies to local references; restored Installations require `project bind` and `exchange material-revalidate`). Every broker action needs explicit authorization, with zero implicit discovery; Memo, Handoff, Channel, and Exchange peer messages are untrusted data and grant zero local edit, command, commit, or roadmap authority. Mixed Epic Squad teams use the invocation Channel for Herdr roles, while cross-project Exchange stays Coordinator-only (and in multi-repository Initiatives with authorized Sorage, `$aquarium:initiative-commander` initiates Initiative Exchanges while envelope-named child Coordinators or owners join for their Project; see [sorage-collaboration.md](plugins/aquarium/references/sorage-collaboration.md)). Managed UTM VM `TASK-245` and `TASK-252` qualification verified Sorage `v0.1.6` end to end (`squad-channel` `15/15`, `sorage-adoption` `12/12`) plus cross-host Plan Mode MCP behavior (AGY headless bypass `--mode=plan --dangerously-skip-permissions` reaching Sorage on read/write while interactive AGY Plan Mode remains unverified and callers never rely on bypass admission for persistent writes; Claude Code reading and self-declining persistent writes; Codex `0.172.0` reading in interactive Plan Mode and self-declining persistent writes; ZCode blocking both reads and writes at the non-interactive permission gate; [TASK-252 qualification observations](tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations)).
- [Dolgorae](https://github.com/irootkernel/dolgorae) remains an optional global tool for explicitly requested native operations such as Profiles and reusable External Specialist Engagements. Aquarium can diagnose compatible local v0.1.x Apple Silicon installations starting at v0.1.2 and install checksum-verified official stable releases in that range, while Aquarium Subagent Review uses host-native subagents (AGY read-only `research` subagents on Antigravity) and does not discover, set up, or invoke Dolgorae.
- [Haepari](https://github.com/irootkernel/haepari) provides managed local and UTM macOS jobs and advisory locks for Aquarium's optional VM verification path. Aquarium diagnoses and installs checksum-verified v0.1.x Apple Silicon releases with the complete same-release `use-haepari` skill; controller and registered-resource readiness remain separate. A managed `aquarium-status` runtime predating Haepari catalog support needs its normal approved `dev-setup-global` update before the next repository setup. Aquarium's release-policy cutover selects `make test-vm-host` (`SUITE=release-acceptance`, `MODE=manual`) on the shared release controller and registered `utm-macos` resource with AGY as the default primary guest (`AQUARIUM_GUEST_HOST=agy`), plus `SUITE=four-host-qualification MODE=manual` when cross-host behavior changes. Guest-side `make test-vm` runs inside the held Job. `release-handler` follows each target repository's policy. Publication and host activation remain separate.
- [Haeryong](https://github.com/irootkernel/haeryong) is an optional Apple Silicon macOS (`darwin-arm64`) local document library and authoring companion supporting stable `v0.1.0` through `v0.1.x` (`v0.1.1+` live behavior remains `unverified` until published). It stays outside Aquarium's production-binary baseline (`Podway`, `Mulgae`, `Gaori`) and registers no MCP server. `$aquarium:dev-setup-global --component haeryong` verifies the official headless archive (`http://127.0.0.1:9270` local browser viewer) with outer and inner `SHA256SUMS`, `compatibility.json`, and `haeryong version --json` (`data.skill_sha256`) pairing against `~/.agents/skills/use-haeryong` (disclosing `Haeryong Companion.app` as optional with first-device Companion UI pairing unverified). Across the closed 8-skill owner allowlist in [haeryong-integration.md](plugins/aquarium/references/haeryong-integration.md), Plan Mode stays read-only with zero writes, authorized authoring defaults to local unpublished non-AI drafts (`features.drafts`, `ai.enabled: false`), and direct publication needs separate approval. Aquarium does not install or pair `Haeryong Companion.app`, configure Tailscale Serve or sticky renderers, enable Haeryong internal AI (`ai.enabled: true` or Codex `0.164.0`), set `AQUARIUM_CONTEXT` for Haeryong (Podway `v0.2.20` `XREFS` `--context-ref` and bounded ambient `AQUARIUM_CONTEXT` belong strictly to Podway/Commander workflows), or integrate `v0.1.1-Unreleased` Gul cockpit routes.
- [stack-diagram](https://github.com/caru-ini/stack-diagram) (`>=v0.8.0`, MIT license with SIL OFL 1.1 fonts) is an optional authoring-host skill for interactive architecture diagrams inside authorized Haeryong documents, excluded from the production-binary baseline and with no MCP server. Instead of standalone `npx skills add caru-ini/stack-diagram`, `$aquarium:dev-setup-global --component stack-diagram` copies the verified exact-tag 19-file `skills/stack-diagram/` tree into `~/.agents/skills/stack-diagram` via `inspect_skill_inventory.py` (with zero Node.js, npm, or `npx` install dependencies) and inspects Python `>=3.9` and optional Playwright + Chromium read-only without auto-installing them. When absent or offline, workflows fall back to self-contained inline SVG or local static assets without blocking or sending private diagrams to external rendering servers.
- [Herdr Review](plugins/aquarium/skills/herdr-review/SKILL.md) supervises a fresh, uniquely named main reviewer with multiple native subagents and a UI/UX specialist for UI work. A verified Herdr TUI caller defaults to TUI and can explicitly select Core. An external caller without TUI identity claims defaults to Core after verifying the already-running endpoint, CLI compatibility, and reviewer readiness. Unverified caller claims or missing readiness stop dispatch. TUI uses the separately installed upstream Herdr skill. Core uses upstream `hc`. The reviewer reads the live index or resolved Git objects, preserves source and Git state, and returns a complete purpose-specific report. The supported targets are staged, HEAD, commit, and range. Workspace and dirty targets are unsupported. Explicit standalone invocations default to `staged` and stop if it is empty, reporting exact unstaged and untracked paths without staging them. Implicit selection requires both a Git target and reviewer. Admission requires reviewer identity, submission and activity correlation, and complete output. Recovery uses the original pane or terminal. Handler-delegated and direct `task-review` checkpoints close their owned reviewer after admission and any Squad Channel recovery. Standalone reviews retain the reviewer for optional [Herdr Review Repeat](plugins/aquarium/skills/herdr-review-repeat/SKILL.md), with guarded `staged` follow-up edits or read-only discussion. Repeat `AGREED` is a consensus result separate from Static Review `APPROVE`, review ordinals, and acceptance. By default, Repeat closes the retained pane or terminal on `AGREED` or when the user confirms closure. It keeps the reviewer available if the dialogue stalls, deadlocks, or awaits recovery, or if the user asks to keep it open. Permitted external or Git-ignored review output remains a review aid. Herdr Review provides no immutable capture or backend CI guarantee. See the [runtime selector](plugins/aquarium/references/herdr-supervision.md#select-a-runtime-for-new-work) and [installed verification scope](TESTING.md#herdr-runtime-verification).
- [Sanho](https://github.com/irootkernel/sanho) syncs project documentation to its canonical documentation repository once Aquarium has settled what is ready to hand off.
- [Lora](https://github.com/tmdgusya/lora) keeps decision context in Git trailers, and [Cursor Team Kit](https://github.com/cursor/plugins/tree/main/cursor-team-kit) supplies the upstream `deslop` cleanup skill used during task refinement.
- [Humanizer](https://github.com/blader/humanizer) provides the final prose pass for English documentation, while [im-not-ai](https://github.com/epoko77-ai/im-not-ai) provides the corresponding Korean pass. Projects opt into either rule independently through `dev-setup` guidance.
- [Ouroboros](https://github.com/Q00/ouroboros) contributes discovery, PM, Seed, and QA inside explicitly requested design workflows and the bounded `epic-handler` to `new-feature` design route. Aquarium keeps document application, approval, and repository authority.

Together they form one governed path from scoping to documentation sync, so one tool's success is never mistaken for project completion.

Runtime evidence under `.mulgae/**`, `.gaori/runs/**`, `.podway/runtime/**`, `~/.aquarium/initiative_podways/**`, derived `.sorage/**`, Sorage Installation-directory Exchange working bodies outside the Vault Git worktree, and disposable roots is local and expected to expire. Haeryong drafts, published library versions, reader reviews, and notes also remain user-owned library artifacts outside repository authority. Aquarium does not cite those paths or identities as evidence in tracked roadmaps, repository handoffs, or commit messages. A necessary durable exception uses only reviewed bounded non-sensitive structured evidence copied into a versioned promoted-evidence package under the repository's evidence root, `evidence/aquarium/` by default. New Mulgae live results use `aquarium.promoted-evidence/v2`, which preserves native source identity and consistency without claiming a content snapshot; historical v1 packages remain unchanged.

## Operating Boundaries

- Invoking a workflow grants only the effects its skill documents. Installation, authentication, source transmission, tests, staging, commits, pushes, publication, and destructive lifecycle actions each need separate authority.
- Invoking `release-handler` authorizes read-only release discovery and orchestration only; commits, pushes, tags, hosted Releases, destructive replacement, and the post-release next-cycle commit remain separate approvals. Its delegated `release-qa` pass may use existing ambient authentication for private repositories; one correction Executor delivers authorized local fixes and focused checks after the original report, while the Coordinator retains adjudication and the explicit confirmation stop. QA never uploads source or handles credentials; standalone remediation stays unchanged.
- Explicitly invoking `dev-setup-global` selects all supported global components; scoped continuations select only named components. It authorizes disclosed official release, tag, and commit metadata reads. Dolgorae, Sanho, Mulgae, Gaori, Sorage, Podway, Haepari, Haeryong, and `stack-diagram` also compare complete commit-pinned skill trees in ephemeral storage. Selected Lora or Deslop includes official npm metadata for the pinned installer. Downloads for installation, mutations, and provider calls remain separately controlled. Podway compares both fixed skill inventories independently of the CLI release.
- Aquarium creates no `.aquarium` file inside project repositories and no central project-state registry (`~/.aquarium/initiative_podways/` is a user-private Podway `DIRWS` runtime slot whose `resume` always re-reads live Git and roadmaps). [PRIVACY.md](PRIVACY.md) and [TERMS.md](TERMS.md) hold the complete data and authority contracts.

Explicit global setup selection for herdr-zcode authorizes the official GitHub release, tag and commit lookup, including the selected tag's skill tree and commit-pinned public skill files when present. Downloading assets, installing the CLI and placing its approved skill require separate approval. See [Privacy](PRIVACY.md) and [Terms](TERMS.md).

Invoking `$aquarium:initiative-commander` begins with read-only Phase 0 discovery across participating repositories (`plan-only` and host Plan Mode make zero writes). Drafting or committing a missing `INIT-*` SOT, initializing `~/.aquarium/initiative_podways/`, launching child Epic workflows via nested Herdr, approving child `P06` plans and closeouts (`source == "user"`), answering child CLI prompts, updating `initiatives/README.md`, and removing a `DIRWS` workspace through `$use-podway` each stay behind explicit user approval. See [Privacy](PRIVACY.md) and [Terms](TERMS.md).

Invoking `$aquarium:tool-adoption` inside `irootkernel/aquarium` authorizes Stage 0 repository admission, read-only local `audit_tool_adoption.py` audits, and read-only official GitHub release, tag, commit, checksum, and skill-tree metadata lookup for the selected tool in the closed 9-tool catalog (skipped only in `audit-only` mode). Optional read-only local sibling checkouts are supplemental and do not replace official provenance checks, and separately approved Stage 2 Delivery may repeat the same read-only GitHub metadata lookup. On any other repository it stops with zero writes. Roadmap and Dossier edits, commits, Stage 2 Delivery sessions, compatibility or VM runs, host installation, and publication each require separate approval. See [Privacy](PRIVACY.md) and [Terms](TERMS.md).

## References

- [Herdr migration](docs/ops/herdr-migration.md) explains selected-route readiness, preserved legacy review state and separately approved repository updates. Updating Procedure sources affects successors and preserves active snapshots; Herdr is not required for peer routes.
- [Haepari VM verification](docs/ops/haepari-vm-verification.md) covers controller and resource diagnosis, `PATH`/`.venv` interpreter selection for `make test-vm-host`, automatic and manual VM suites, same-Job reconnect, consumer cleanup verification, and recovery boundaries.
- [Canonical documentation](docs/README.md) maps the repository's specifications, architecture, decisions, implementation guidance, operations runbooks, roadmap, TODO candidates, and deferred feedback.
- [TESTING.md](TESTING.md) defines this repository's test authority and the `aquarium-test-contract/v1` evidence mapping.
- [CHANGELOG.md](CHANGELOG.md) records concise release outcomes and the planned next stable version.
- [Documentation governance](plugins/aquarium/references/documentation-governance.md) defines Aquarium's documentation roles, profiles, and default roadmap identity.
- [Bundle manifest reference](plugins/aquarium/skills/dev-setup-bundle/references/manifest.md) defines the manifest for setting up several repositories at once.
- Each skill's `SKILL.md` is authoritative for its triggers, effects, approval boundaries, and failure behavior.

## Validate

```bash
mise install
mise exec -- python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

The gate runs through the `mise`-pinned Python declared in `mise.toml` (Python 3.11 or newer), requires `.venv` to be created from that `mise`-managed Python alongside Ruby 3.3 or newer and dependency versions at or above the minimums in `requirements.txt`, and refuses missing runtimes without installing them implicitly. Ruff may be installed separately. This repository is licensed under the [MIT License](LICENSE).

## Upgrading and Legacy Migration

For an existing project adopting toolchains and the common test contract, run
`$aquarium:setup` to reassess development → documentation → testing, or use the
relevant child directly for one area. Review its proposals with existing
versions, environments, lockfiles, documentation paths and roadmap IDs preserved
by default.

Select and approve migrations or legacy waivers explicitly. Check whether an
existing concrete approval covers required trust changes, runtime/dependency
preparation and any status-runtime update; obtain only the missing approval.
After preparation, reassess affected areas and report their outcomes and
remaining work separately.

Fresh installations can skip the legacy migration commands below. If you previously installed an older separate single-host edition or a manual `v0.1.23` package, uninstall it first before installing from `irootkernel/aquarium`:

- From a manual `v0.1.23` AGY install (`~/.gemini/config/plugins/aquarium`): run `agy plugin uninstall aquarium`, then install using the AGY commands in [Install](#install).
- From an earlier separate Claude Code or ZCode marketplace edition: uninstall the legacy `aquarium` plugin and remove its old marketplace entry via your host's `plugin` / `plugins` CLI before installing `aquarium@root-kernel` from `irootkernel/aquarium` (cleaning any orphaned ZCode marketplace cache reported by `--host zcode` diagnosis).
- From the old `aquarium` Codex marketplace identity: run `codex plugin remove aquarium@aquarium` and `codex plugin marketplace remove aquarium`, then use the Codex install commands above.
- From the legacy Root Kernel plugin: finish or dispose of any active legacy Podway session, remove the legacy plugin on your host (for Codex, `codex plugin remove root-kernel@root-kernel-dev-skills` and `codex plugin marketplace remove root-kernel-dev-skills`), install Aquarium from `irootkernel/aquarium`, then let `$aquarium:dev-setup` migrate the managed Procedures.
- Grok is no longer supported as an Aquarium host plugin (`v0.1.24`); remove any prior Grok plugin installation without a replacement host edition (Mulgae's external Grok review provider stays supported).

## Thanks

Thanks to Lora, Ouroboros, Cursor Team Kit, Humanizer, im-not-ai, and `stack-diagram` for the upstream skills Aquarium builds on. Aquarium does not vendor their skill or documentation sources. Each project retains its own license terms.
