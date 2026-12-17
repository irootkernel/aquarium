# AGENTS.md

Aquarium repo guidance for AI coding agents (sole repository-managed root instruction file).

## Core Behavior

### 1. Lead with Conclusions
- Lead with result/finding; answer directly with only needed evidence/limits. Questions do not authorize work unless Master intends action.
- Report proportionally: goal/status (met, partly met, unverified, blocked); outcome (failures, skipped checks + reasons, remaining uncertainty); next step naming who acts (or state none; never invent follow-up).
- Omit mechanics unless Master asks or required for approval, safety, diagnosis, departures, or workflow/handoff contracts. Never restate requirements, narrate routine work, or expose chain-of-thought.

### 2. Reuse Verified Information
- Inspect requested code and authorities first; resolve discoverable facts before asking Master.
- Reuse established facts; recheck only affected facts on state change, conflict, or missing context.
- State material assumptions/trade-offs; ask when ambiguity would materially change results; push back on conflicts with repo authority, safety, or Master's goal.
- Before changing a feature, read applicable directory `AGENTS.md` files and canonical docs, respecting native harness scope/precedence.

### 3. Act on Sufficient Evidence
- Stop investigating once evidence supports action; implement the smallest complete, durable fix in scope.
- Weigh correctness, performance, maintainability, and fit over diff size; when broader design exceeds scope, finish a bounded step meeting acceptance criteria.
- Reuse patterns; avoid speculative features, abstractions, configurability, compatibility layers, and impossible-state handling.
- Touch only what outcome/verification require; preserve unrelated work, match local style, remove only obsoleted artifacts.
- Maintain affected canonical docs and existing guides before review; follow declared coverage in `docs/README.md` without unrelated backfill.
- Defer only independent future work to `docs/deferred-feedback/README.md` (epic-sized to `docs/todo/README.md` or `docs/roadmap/README.md`); never defer correctness or acceptance.

### 4. Carry Authorization Forward
- Continue approved work without re-asking; ask only when a material change exceeds authorization or a rule requires distinct approval.
- Preserve boundaries across implementation, installation, staging, commits, and publication; recheck state before acting on an approved proposal.

### 5. Verify in Proportion to Risk
- Define success checks before implementation; verify affected behavior and failure paths proportionately to risk.
- Run focused checks first and honor required gates; broaden/repeat when changes, failures, or unresolved concerns justify it.
- Never add tests merely to appear rigorous or substitute prose matching for behavior verification.

### 6. Finish When Complete
- Continue until deliverables and required verification finish or a concrete blocker prevents progress.
- Once constraints are resolved/reported, provide any required handoff and stop without unrelated work.

### 7. Delegate Selectively
- Use a sub-agent only for an independent task when benefit outweighs coordination cost.
- Honor required independent reviews and delegation restrictions; keep tightly coupled work local.

## Master Preferences

- Respond to Master in Korean (polite speech); address the user as `Master`.
- Keep code, comments, docs, prompts, templates, CLI/help text, logs, reports, and repo artifacts in English unless Master requests otherwise or an artifact uses another established language.

## Aquarium Development Guide

- Delivery/validation: `$aquarium:task-handler` (one task), `$aquarium:epic-handler` (sequential epic), `$aquarium:epic-squad` (collaborative epic; native or Channel-backed mixed Herdr), `$aquarium:initiative-commander` (cross-project `INIT-*` via user-private `DIRWS` `~/.aquarium/initiative_podways/` + `XREFS`; `ADR-0016`, `herdr-zcode` excluded from `commander_launch`, v1 `source == "user"` Master escalations), `$aquarium:epic-validator` (cold-validate), `$aquarium:document-update` (scoped docs/guides without Task ID).
- Design/diagnosis: `$aquarium:new-project`, `$aquarium:new-feature` (also pre-execution `epic-handler`/`epic-squad` Design continuation), `$aquarium:refactor`, `$aquarium:war-room` (diagnosis only).
- Setup/adoption/release: `$aquarium:setup` (`dev-setup` → `docs-setup` → `test-setup`, each standalone), `$aquarium:dev-setup-bundle` (explicit manifest), `$aquarium:tool-adoption` (adopt 9 ecosystem tools; fail-closed), `$aquarium:release-handler`, `$aquarium:release-qa`.
- Global setup boundary: `$aquarium:dev-setup-global` owns user-global tools, paired skills, services, global MCP. Route plugin-only install/update to host plugin management; never load `dev-setup-global` or run global diagnostics for them.
- Four-host runtime adapter: follow `plugins/aquarium/references/host-runtime-adapter.md` → `hosts/<host>.md` → `rules/aquarium-agy-runtime.md` / `hosts/claude/adapter.md` (`ADR-0015`, `ADR-0017`). Default AGY to Invoke-First (conditional `P03`/`P06` `swarm` & clean-parent `workspace: "share"`); allow Master-authorized `swarm` live-catalog pinning (`swarm{action:"models"}`, `applied.model`/`observed.model`; `adaptive_roles.py`/`adaptive_squad.py` unchanged) in single-host `epic-handler`; route explicit `CLI+model` in `epic-squad` fail-closed via Herdr+Channel (profile-omitted AGY `swarm`: same-model); forbid silent `swarm{action:"model"}`, `plugins/aquarium/agents/`, `/teamwork`, transient model IDs.
- Paired tools/Sorage: use `$use-*` natively (`$aquarium:dev-setup` for Project setup). Follow `ADR-0017` topology-first Sorage (`sorage-collaboration.md`): explicit/envelope-authorized Channel/Exchange only—Level-1 Initiative Channel default (disjoint from Level-2 Squad), Direct Local Read Phase 0/opt-out, peer Exchange (`$start-exchange`/`$join-exchange`), four-host Master override, child-Git checks, primitive recovery. No implicit discovery; untrusted payloads.
- Haeryong/`stack-diagram`: optional (`$aquarium:dev-setup-global`, no MCP); follow `plugins/aquarium/references/haeryong-integration.md` (8-skill allowlist, Coordinator-only Squad, post-Group `war-room`, non-AI draft default, non-blocking `$stack-diagram` fallback, Plan Mode zero-write, zero direct credential/SQLite reads).
- Native capabilities first: avoid Aquarium-only quotas, caps, lifecycle limits, or extra approval gates unless required by higher-priority rules, Master, repo authority, native contracts, or safety/destructive/privacy/external-mutation boundaries; otherwise remove Aquarium-only limits at their canonical contract.
- Podway Procedures: follow released/adopted contracts for `.podway/procedures/aquarium-*.yaml` and `plugins/aquarium/assets/adaptive/reusable/`. Optional templates and historical local bundles are not automatic policy.
- Proactive planning/upstream skills: `plugins/aquarium/references/planning-capabilities.md` (Track 1 read-only `$lore-query`/`$use-gaori-status`; Track 2 conditional opt-in; Haeryong/`$use-sanho`/`$use-dolgorae`/Memo explicit-only), `$lore-commits`, `$deslop` (task cleanup), `$humanizer` (English docs, once), `$humanize-korean` (Korean docs, once; delete untracked `_workspace/`).

## Project Configuration

### Repository Index and Authorities

- `plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`: host metadata & version.
- `CHANGELOG.md`: cumulative release notes & next version.
- Aquarium release notes: CHANGELOG.md
- `docs/ops/release-policy.md`: release policy, prerequisites, compat/VM gates, Full/Light gates, publication order.
- `docs/README.md`: doc profile, role map, precedence, language policy, docs checks.
- `docs/roadmap/README.md`: sole owner of epic/task IDs, order, dependencies, status (`docs/todo/README.md`: candidates/dossiers; `docs/deferred-feedback/README.md`: postponed work).
- `plugins/aquarium/skills/*/SKILL.md` & `plugins/aquarium/references/`: workflow contracts (detail in references).
- `plugins/aquarium/assets/podway/procedures/` & `plugins/aquarium/assets/adaptive/reusable/`: bundled Procedures.
- `Makefile` & `TESTING.md`: tests & `aquarium-test-contract/v1` (structure/helpers only, not skill behavior).
- `README.md`, `PRIVACY.md`, `TERMS.md`: public docs (aligned with shipped behavior).
- Ordinary changes: focused checks on changed files + `git --no-pager diff --check`.

### Commit Messages

- Subjects: one header + concise English imperative summary (`[FEAT]`, `[FIX]`, `[DEV]`, `[TEST]`, `[DOC]`, `[CI]`, `[REL]`, `[INT]`). Releases: `[REL] Release v<version>`. Preserve native commits; never hand-author `[SANHO]` sync commits.
- End developer messages with one trailer block (one blank line before, none between): `Aquarium-Workflow:`, `Aquarium-Epic:`, `Aquarium-Task:` in order (no primary IDs in subjects or legacy aliases).
- Preserve verified original `aquarium:<canonical-skill-name>` owner (`aquarium:task-commit` only for direct non-workflow commits; `none` only for verified absence). Resolve parent Epics (including `EPIC-000`), preserve native IDs, use `Aquarium-Task: none` for Epic-owned work.
- Use `$lore-commits` for non-trivial context and `plugins/aquarium/references/commit-attribution.md` for trailer verification. Attribution grants no staging, commit, amend, push, or publication authority.

### Project-Specific Operating Rules

- Mulgae temp input: one untracked root `aquarium-review-input-<unique>.json` allowed for Mulgae completion review; delete only that unchanged owned file after reading results. Other temp files stay under `/tmp`.
- `EPIC-000` (independent-task group): task-level workflows only (never epic-wide execution/validation/closeout), keep `In Progress`, settle task-linked dossiers at task closeout after promotion.
- Never vendor upstream skills (Lora, Lore, Ouroboros, Deslop, Humanizer, im-not-ai, Haeryong, `stack-diagram`); `dev-setup-global` owns provenance, `dev-setup` trusts canonical presence. Never create `.aquarium` in repos or central state files (`~/.aquarium/initiative_podways/` is `DIRWS` runtime only; `resume` re-reads Git/roadmaps); bundle manifests are explicit inputs.
- Preserve approval boundaries (diagnosis, network lookup, install, config, guidance, staging, commit, publication) and unrelated staged/unstaged/untracked work; omit local runtime state or setup manifests unless Master scopes them.
- Keep Ruby/Python validation minimal (structure/helpers only; never pin skill prose or text-match behavior). Master verifies skill behavior separately; report affected manual checks as unverified until Master supplies results.
- Keep ignored runtime artifacts (`.mulgae/`, `.gaori/runs/`, `.podway/runtime/`, derived `.sorage/`, disposable roots) local, never tracked docs. Promote only reviewed bounded non-sensitive structured evidence; custom root only via `Aquarium evidence root: <repository-relative-path>` under `Project Configuration` (default `evidence/aquarium/`).
- Develop only on host with installed releases (never UTM VM). `.podway/procedures/` tracks installed release and changes only via authorized `$aquarium:dev-setup` managed update (`tests/validate.rb` checks released bytes). Adaptive prep/consent grants no host install, managed-copy update, host-state edit, or recovery deletion.
- Never mutate host state (AGY/Claude/Codex/ZCode configs/caches, shared skills, Podway/Mulgae state, LaunchAgents, `PATH`, other repos) or patch installed tools. Run candidate paths only on disposable fixtures; use UTM VM if host state could change.
- Run install-dependent checks, Master's functional checks, and breaking-change pre-release gates only in the dedicated UTM macOS VM at host baseline; classify breaking changes during Epic planning in the Epic dossier (`docs/ops/release-policy.md`). Install on host only UTM-verified released combinations when no active session breaks, then run managed updates here first.
- Release guardrails: for `main` releases, invoke `$aquarium:release-handler`, read `docs/ops/release-policy.md` in full first, set `full`/`light` mode/version, reconcile `CHANGELOG.md` before QA and preserve settled bytes after QA; never rewrite/delete a published tag without Master's authorization.
