# Skill Invocation Gating and Direct-Read Handoff Contract

Aquarium uses a host-neutral three-class invocation gating model across all 34 bundled skills. The `SKILL.md` frontmatter field `disable-model-invocation: true` is the single source of truth for non-implicit skills, while `agents/openai.yaml` remains unchanged for Codex UI/policy compatibility.

## Three-Class Gating Matrix

### Class 1: User-Only Entrypoints (`disable-model-invocation: true`, 15 skills)

Users invoke these workflows explicitly; models must not auto-trigger them from natural language or invoke them via a model `Skill` tool call:

- `dev-setup-bundle`
- `dev-setup-global`
- `epic-handler`
- `epic-squad`
- `epic-validator`
- `initiative-commander`
- `mulgae-review`
- `new-project`
- `refactor`
- `release-handler`
- `setup`
- `status`
- `task-handler`
- `tool-adoption`
- `war-room`

### Class 2: Delegated Transition and Child Skills (`disable-model-invocation: true`, 13 skills)

Parent workflows or explicit user requests enter these skills; models must not implicitly auto-invoke them or invoke them through model `Skill` calls:

- `docs-setup`
- `document-update`
- `new-feature`
- `release-qa`
- `subagent-review`
- `task-close`
- `task-document`
- `task-implement`
- `task-plan`
- `task-refine`
- `task-review`
- `task-verify`
- `test-setup`

### Class 3: Implicit-Allowed Utilities (omit `disable-model-invocation`, 6 skills)

These bounded utility skills may be selected implicitly when their trigger matches and their negative triggers do not exclude the request. Each Class 3 `SKILL.md` omits `disable-model-invocation` and keeps its `description` within 160–240 characters with explicit negative triggers:

- `dev-setup`
- `goal-evaluator`
- `herdr-review`
- `herdr-review-repeat`
- `task-commit`
- `version`

## Direct-Read Handoff Contract

When an active Aquarium workflow transitions to a Class 1 or Class 2 skill (or delegates a child skill to a subagent/worker):

1. Resolve `<plugin-root>` from the currently executing skill's directory (`<skill-directory>/../..`).
2. Read the target skill's `<plugin-root>/skills/<name>/SKILL.md` and any required `<plugin-root>/skills/<name>/references/*.md` directly by absolute filesystem path.
3. Never issue a model `Skill` tool invocation for a Class 1 or Class 2 skill, and never rely on frontmatter `skills:` preloading to enter gated skills across hosts.
4. Keep relative markdown links inside `plugins/aquarium/` valid within the plugin package root so installed packages resolve without a repository checkout.
5. **Envelope-authorized child Class 1 launch (`$aquarium:initiative-commander`):** Master's approved `Initiative Execution Envelope` explicitly authorizes `$aquarium:initiative-commander` to launch child Class 1 `$aquarium:epic-handler` and `$aquarium:epic-squad` sessions in their target repository checkouts via nested Herdr. This permitted path does not weaken implicit auto-trigger suppression or permit unapproved model `Skill` tool invocations.

## Host Enforcement and Accepted ZCode 0.18.0 Limitation

- Hosts that honor `disable-model-invocation: true` hide Class 1 and Class 2 skills from automatic model invocation while still allowing explicit user invocation and direct file reads during authorized workflow transitions.
- **Claude Code:** `disable-model-invocation: true` hides Class 1 and Class 2 skills from Claude's `Skill` tool and blocks subagent `skills:` preloading. Handler-to-handler transitions are classified as `delegated-transition` and read `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/references/<file>` directly via `Read` ([adapter.md](../hosts/claude/adapter.md)).
- **Accepted host limitation (ZCode `0.18.0`, Master-approved 2026-12-02):** `zcode.cjs 0.18.0` parses `disable-model-invocation: true` in `SKILL.md` frontmatter without error, but does not enforce model-invocation suppression at runtime. Aquarium retains `disable-model-invocation: true` as the host-neutral SSOT across all 28 Class 1/2 skills, relies on explicit invocation guidance in skill instructions plus the ZCode `PreToolUse` hook (`hosts/zcode/hooks.json` invoking `task_commit_gate.py`) for commit-boundary enforcement, and keeps every skill description `<= 1,024` chars within ZCode's `skills.metadataBudget` (`20,000` chars combined across plugin + `~/.agents/skills/` + `~/.zcode/skills/`). In `TASK-252` UTM VM qualification, `hosts/zcode/hooks.json` and live `zcode hooks trust` commit-gate enforcement passed while live standalone `zcode -p` `disable-model-invocation` runtime invocation remained `unverified` due to guest CLI auth limits.
