# ADR-0013: Unify Four-Host Plugin Delivery in One Repository

**Status:** `Accepted`

**Recorded:** `2026-12-04`

**Acceptance scope:** Covers the architectural decisions delivered across [TASK-246 through TASK-254](../roadmap/archive/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) and `2026-12-04` UTM VM qualification (accepted by Master at `EPIC-052` overall closeout on `2026-12-04`). Separate host installations and `v0.1.24` publication / legacy repository retirement (`EPIC-053`) remain independent boundaries. Partially supersedes [ADR-0001](0001-codex-primary-runtime-and-defined-toolchain.md)'s Codex-only primary-runtime decision while keeping its upstream-ownership and no-vendoring invariants intact.

## Context

Previously Aquarium shipped Codex-first from `irootkernel/aquarium` alongside three downstream per-host edition repositories (`aquarium-for-claude`, `aquarium-for-glm`, `aquarium-for-grok`). Maintaining four repositories multiplied synchronization lag, drift in skill bodies and hook schemas, and manual porting overhead. Later, Antigravity (AGY) imposed a decimal `24,000`-byte cap on standalone `SKILL.md` bodies, Claude Code required explicit agent descriptors and user-skill symlinks, Codex relocated plugin hooks under host-specific paths, and ZCode introduced `.strict()` MCP schema validation alongside non-enforcement of `disable-model-invocation: true`.

## Decision

1. **Single repository and host priority order:** Deliver all first-class host plugins from `irootkernel/aquarium` in priority order: **Antigravity (AGY, 1st / Primary)**, **Claude Code (2nd)**, **Codex (3rd)**, and **ZCode / GLM (4th)**. Remove Grok as an Aquarium plugin host (distinct from Mulgae's external Grok review provider, which stays supported) and cleanly retire `aquarium-for-{claude,glm,grok}` without temporary mirrors or sync redirects in [EPIC-053](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories).
2. **Isolated host manifests, marketplaces, and PreToolUse hooks:** Publish four synchronized host manifests under `plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`, backed by host-specific marketplaces and isolated PreToolUse commit hooks: root [`hooks.json`](../../plugins/aquarium/hooks.json) for AGY (`run_command`), [`hosts/claude/hooks.json`](../../plugins/aquarium/hosts/claude/hooks.json), [`hosts/codex/hooks.json`](../../plugins/aquarium/hosts/codex/hooks.json), and [`hosts/zcode/hooks.json`](../../plugins/aquarium/hosts/zcode/hooks.json). Remove the conflicting shared `hooks/hooks.json`, prohibit `plugins/aquarium/agents/`, route Claude native agents solely via [`hosts/claude/agents/`](../../plugins/aquarium/hosts/claude/agents/), and keep ZCode on shared skills plus built-in `Agent` tools (`$use-herdr-zcode` remains scoped to Herdr Squad `Support Operators`).
3. **Fail-closed manifest resolution and deterministic host builds:** All runtime tools, build gates, and VM scripts resolve the four explicit hidden manifest paths through [`plugin_manifest.py`](../../plugins/aquarium/shared/plugin_manifest.py), requiring `1..4` valid non-symlink manifests with matching `name` and `version`. Uncompressed deterministic host packages are built by `tests/vm/candidate_artifact.py` without foreign-host metadata.
4. **Skill body budget and host-neutral gating:** Move oversized skill details into `skills/<name>/references/` so every `SKILL.md` body stays strictly below `24,000` decimal bytes (`<= 20,000` bytes target). Apply 3-class host-neutral invocation gating (`disable-model-invocation: true` on 26 explicit workflows, concise `160–240`-character descriptions on 6 implicit utilities), accepting ZCode `0.18.0` non-enforcement of `disable-model-invocation` as a documented host limitation compensated by explicit invocation guidance and `task_commit_gate.py`.
5. **Host-scoped global companion and skill layout:** Scope `dev-setup-global` and `dev-setup` via `--host agy|claude|codex|zcode` (`.v12` / `.v28`), managing `host_companions` (`agy-fast` + `gemini-frontend-design`/`demolab` for AGY, excluding Aquarium), unifying `humanize-korean` inside the 17 trusted canonical skills under `~/.agents/skills/`, symlinking `$CLAUDE_CONFIG_DIR/skills/<name>` to canonical targets, externalizing backups under `~/.aquarium/backups/` to prevent dot-dir skill shadowing, and guarding dynamic Python module loaders with `sys.dont_write_bytecode = True` so read-only installed skill trees never accumulate `__pycache__/*.pyc`.
6. **AGY-primary E2E and Haepari UTM VM harness:** Default `tests/vm/` to `AQUARIUM_GUEST_HOST=agy`, consolidate redundant Codex-only suites from `20` to `17`, add `four-host-qualification`, adopt current verified companion floors (`podway >= v0.2.19`, `sorage >= v0.1.6`, `mulgae >= v0.1.28`, `herdr >= 0.9.5`, `herdr-zcode >= v0.2.0`), run `herdr-zcode` / Mulgae at `GLM-5.4$max`, and treat `--dangerously-skip-permissions` as the standard AGY headless execution premise.

## Consequences

- One canonical codebase and test pipeline validates all four hosts together (`ruby tests/validate.rb`, optional `AQUARIUM_VALIDATE_NATIVE_CLIS=1`, offline `make test`, and AGY-primary UTM VM suites).
- Legacy separate-edition users perform a one-time clean uninstall/orphan-cleanup cutover to `irootkernel/aquarium`, and Codex users complete one interactive `Hooks need review` approval for relocated `hosts/codex/hooks.json`.
- Workflow instructions stay decoupled from host-specific frontmatter quirks by keeping invocation prose inside `SKILL.md` and `references/`.

## Rejected Alternatives

- **Maintaining separate downstream `aquarium-for-*` forks with sync scripts or mirrors:** Rejected because cross-repo drift, duplicate CI, and divergent bug fixes increase maintenance overhead and break cross-host parity.
- **Sharing a single `hooks/hooks.json` or `plugins/aquarium/agents/` directory across hosts:** Rejected because AGY, Claude Code, Codex, and ZCode enforce incompatible hook schemas, matchers, and agent-file discovery rules.
- **Bundling `agy-fast`, `gemini-frontend-design`, or upstream CLI tools inside Aquarium:** Rejected to preserve [ADR-0001](0001-codex-primary-runtime-and-defined-toolchain.md)'s upstream-ownership and no-vendoring boundary.

## References

- [Capabilities specification](../specs/capabilities.md)
- [Workflow contracts specification](../specs/workflow-contracts.md)
- [Tool integrations specification](../specs/tool-integrations.md)
- [VM acceptance observations](../../tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations)
- [ADR-0014: AGY Invoke-First native delegation with selective swarm](0014-agy-two-track-native-delegation.md)
