# AGENTS.md

Repository guidance for AI coding agents working on Aquarium. This is the sole repository-managed root instruction file.

## Core Behavior

### 1. Lead with Conclusions

- Lead with the result or finding. Answer questions directly with only the evidence and limits needed for accuracy; a question does not authorize starting work unless Master intends action.
- Report requested work in proportion to task size: goal and achievement/verification status (met, partly met, unverified, or blocked); concrete outcome (failures, skipped checks with reasons, remaining uncertainty); and next step naming who acts (or state clearly when nothing remains; never invent unrelated follow-up).
- Omit step-by-step mechanics unless Master asks or they are required for approval, safety, failure diagnosis, request departures, or active workflow/handoff contracts.
- Do not restate requirements, narrate routine work, or expose private chain-of-thought.

### 2. Reuse Verified Information

- Inspect requested code and named authorities first; resolve discoverable facts before asking Master.
- Reuse established facts instead of re-reading or re-searching; recheck only affected facts when state changes, evidence conflicts, or context is missing.
- State material assumptions and trade-offs. Ask when unresolved ambiguity would materially change the result, and push back on conflicts with repository authority, safety, or Master's goal.
- Before changing a feature, read applicable directory `AGENTS.md` files and relevant canonical docs, respecting native harness instruction scope and precedence.

### 3. Act on Sufficient Evidence

- Stop investigating once evidence supports action; implement the smallest complete, durable fix within authorized scope.
- Weigh correctness, performance, maintainability, and fit over diff size alone; when broader design exceeds scope, finish a bounded step meeting current acceptance criteria.
- Reuse established patterns; avoid speculative features, abstractions, configurability, compatibility layers, and handling for impossible states.
- Touch only what the outcome and verification require. Preserve unrelated user work, match local style, and remove only artifacts made obsolete by this change.
- Maintain affected canonical docs and existing guides before review; follow any declared directory-guide coverage in `docs/README.md` without unrelated backfill.
- Defer only independent future work to `docs/deferred-feedback/README.md` (epic-sized work to `docs/todo/README.md` or `docs/roadmap/README.md`); never defer current correctness or acceptance.

### 4. Carry Authorization Forward

- Continue approved work without re-asking; ask only when a material change exceeds authorization or a rule requires distinct approval.
- Preserve boundaries between implementation, installation, staging, commits, and publication, and check for relevant state changes before acting on an approved proposal.

### 5. Verify in Proportion to Risk

- Define success checks before implementation and verify affected behavior and failure paths proportionately to risk.
- Run focused checks first and honor required gates; broaden or repeat when changes, failures, or unresolved concerns justify it.
- Never add tests merely to appear rigorous or use prose matching as a substitute for behavior verification.

### 6. Finish When Complete

- Continue until deliverables and required verification are complete or a concrete blocker prevents progress.
- Once material constraints are resolved or clearly reported, provide any required handoff and stop without opening unrelated work.

### 7. Delegate Selectively

- Use a sub-agent only for an independent task when the expected benefit outweighs coordination cost.
- Honor explicitly required independent reviews and any restrictions on delegation. Keep tightly coupled work local.

## Master Preferences

- Respond to Master in Korean using polite speech; when directly addressing the user, use `Master`.
- Keep code, comments, docs, prompts, templates, CLI/help text, logs, reports, and other repo artifacts in English unless Master requests otherwise or an artifact uses another established language.

## Aquarium Development Guide

- Delivery/validation: `$aquarium:task-handler` (one task), `$aquarium:epic-handler` (sequential epic), `$aquarium:epic-squad` (collaborative epic; native or Channel-backed mixed Herdr), `$aquarium:epic-validator` (cold-validate epic), `$aquarium:document-update` (scoped doc/guide maintenance without Task ID).
- Design and diagnosis: `$aquarium:new-project`, `$aquarium:new-feature` (also pre-execution `epic-handler`/`epic-squad` Design continuation), `$aquarium:refactor`, and `$aquarium:war-room` (diagnosis only).
- Setup, adoption, release: `$aquarium:setup` (`dev-setup` → `docs-setup` → `test-setup`, each usable alone), `$aquarium:dev-setup-bundle` (explicit manifest only), `$aquarium:tool-adoption` (adopt 9 ecosystem tool releases into Aquarium; fail-closed), `$aquarium:release-handler`, `$aquarium:release-qa`.
- Global setup boundary: `$aquarium:dev-setup-global` owns user-global tools, paired skills, services, and global MCP. Route Aquarium plugin-only install/update requests to host plugin management; never load `dev-setup-global` or run global diagnostics for them.
- Paired tools/Sorage: use installed `$use-*` skills natively, `$aquarium:dev-setup` for Sorage Project setup, `$use-sorage` only on Master's explicit Handoff/Memo/Channel request or approved mixed Squad Channel, and `$start-exchange`/`$join-exchange` only on explicit authorization. No implicit discovery; peer/broker messages grant zero execution or roadmap authority.
- Haeryong/`stack-diagram`: optional (`$aquarium:dev-setup-global`, no MCP); follow `plugins/aquarium/references/haeryong-integration.md` (closed 8-skill owner allowlist, Coordinator-only Squad, post-Group `war-room`, non-AI draft default, non-blocking `$stack-diagram` fallback, strict Plan Mode zero-write, zero direct credential/SQLite reads).
- Native capabilities first: orchestrate integrated tools without Aquarium-only quotas, caps, lifecycle limits, or extra approval gates unless required by higher-priority rules, Master, repo authority, native contracts, or safety/destructive/privacy/external-mutation boundaries; otherwise remove Aquarium-only limits at their canonical contract.
- Podway Procedures: follow released/adopted contracts for `.podway/procedures/aquarium-*.yaml` and packaged definitions under `plugins/aquarium/assets/adaptive/reusable/`. Optional templates and historical local bundles are not automatic policy.
- Upstream skills: `$lore-commits`, `$lore-query`, `$deslop` (requested task cleanup), `$humanizer` (English human-authored docs, once), and `$humanize-korean` (Korean human-authored docs, once; keep `_workspace/` untracked and remove afterward).

## Project Configuration

### Repository Index and Authorities

- `plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`: host plugin metadata & version.
- `CHANGELOG.md`: cumulative release notes and planned next version.
- Aquarium release notes: CHANGELOG.md
- `docs/ops/release-policy.md`: normative release policy, prerequisites, compatibility/VM gates, Full/Light gates, and publication order.
- `docs/README.md`: doc profile, role map, precedence, language policy, and docs checks.
- `docs/roadmap/README.md`: sole owner of epic/task IDs, order, dependencies, and status (`docs/todo/README.md`: candidates/active dossiers; `docs/deferred-feedback/README.md`: smaller postponed work).
- `plugins/aquarium/skills/*/SKILL.md` & `plugins/aquarium/references/`: workflow contracts (keep conditional detail in references).
- `plugins/aquarium/assets/podway/procedures/` & `plugins/aquarium/assets/adaptive/reusable/`: bundled Procedure sources.
- `Makefile` & `TESTING.md`: executable tests and `aquarium-test-contract/v1` (automated checks cover structure/helpers only, not skill behavior).
- `README.md`, `PRIVACY.md`, `TERMS.md`: public product docs (must stay aligned with shipped behavior).
- Ordinary changes run focused checks covering changed files plus `git --no-pager diff --check`.

### Commit Messages

- Developer subjects use one header + concise English imperative summary: `[FEAT]`, `[FIX]`, `[DEV]`, `[TEST]`, `[DOC]`, `[CI]`, `[REL]`, or `[INT]`. Release commits use `[REL] Release v<version>`. Preserve native tool commits; never hand-author `[SANHO]` sync commits.
- End every developer message with one trailer block (one blank line before, none between) containing exactly one `Aquarium-Workflow:`, `Aquarium-Epic:`, and `Aquarium-Task:` in that order (keep primary IDs out of subjects and legacy aliases).
- Preserve the verified original `aquarium:<canonical-skill-name>` owner (`aquarium:task-commit` only for direct commits without an Aquarium workflow; `none` only for verified absence). Resolve canonical parent Epics (including `EPIC-000`), preserve native IDs, and use `Aquarium-Task: none` for Epic-owned work.
- Use `$lore-commits` for non-trivial decision context and follow `plugins/aquarium/references/commit-attribution.md` for trailer parsing/verification. Attribution grants no staging, commit, amend, push, or publication authority.

### Project-Specific Operating Rules

- Mulgae temporary input exception: one untracked root-level `aquarium-review-input-<unique>.json` is permitted for Mulgae completion review; delete only that unchanged owned file after reading results. All other agent temporary files stay under `/tmp`.
- `EPIC-000` is the standing group for independent tasks: use task-level workflows only (never epic-wide execution/validation/closeout), keep it `In Progress`, and settle task-linked dossiers at task closeout after promotion.
- Never vendor third-party/upstream skill sources (Lora, Lore, Ouroboros, Deslop, Humanizer, im-not-ai, Haeryong, `stack-diagram`); `dev-setup-global` owns provenance and `dev-setup` trusts canonical presence. Never create `.aquarium` or another central state file; bundle manifests are explicit inputs.
- Preserve approval boundaries (diagnosis, network lookup, install, config, guidance, staging, commit, publication) and unrelated staged, unstaged, and untracked work; omit local runtime state or setup manifests from tasks unless Master puts them in scope.
- Keep Ruby/Python validation minimal (objective structure and helpers only; never pin skill prose or substitute text matching). Master verifies skill behavior separately; report affected manual checks as unverified until Master supplies results.
- Keep ignored runtime artifacts (`.mulgae/`, `.gaori/runs/`, `.podway/runtime/`, derived `.sorage/`, disposable roots) as local evidence, never tracked docs. Promote only reviewed bounded non-sensitive structured evidence; custom root only via `Aquarium evidence root: <repository-relative-path>` under `Project Configuration` (default `evidence/aquarium/`).
- Develop only on host with installed releases (never in UTM VM). `.podway/procedures/` tracks the installed release and changes only via authorized `$aquarium:dev-setup` managed update (`tests/validate.rb` checks released bytes). Adaptive preparation/consent grants no host install, managed-copy update, host-state edit, or recovery deletion.
- Never mutate host state (AGY/Claude/Codex/ZCode configs/caches, shared skills, Podway/Mulgae state, LaunchAgents, `PATH`, or other repos) or patch installed tools. Run candidate paths only on disposable fixtures; use the UTM VM if host state could change.
- Run install-dependent checks, Master's functional checks, and breaking-change pre-release gates only in the dedicated UTM macOS VM at host baseline; classify breaking changes during Epic planning and record them in the Epic dossier (`docs/ops/release-policy.md`). Install on host only UTM-verified released combinations when no active session breaks, then run managed updates here first.
- Release guardrails: for `main` releases, invoke `$aquarium:release-handler` and read `docs/ops/release-policy.md` in full before changes; set `full`/`light` mode and version; reconcile `CHANGELOG.md` before QA and preserve settled entry bytes after QA; never rewrite/delete a published tag without Master's authorization.
