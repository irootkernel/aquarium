# Changing Skills

Skill changes are contract changes, even when the implementation is Markdown. Treat triggers, ordering, approval language, evidence claims, and handoff fields as executable interfaces.

## Before Editing

1. Read the complete owning `SKILL.md`, its directly linked references, and the matching Procedure if one exists.
2. Identify whether the rule belongs in one entrypoint or a shared reference. Put cross-skill semantics in one shared owner and keep entrypoints focused on routing and lifecycle order.
3. Trace callers and consumers. A leaf skill can be correct in isolation while breaking a Coordinator's handoff or approval boundary.
4. Confirm the public disclosure impact in the root README, privacy policy, terms, testing contract, and changelog.

## Preserve Contract Shape

- Keep invocation and implicit-handoff rules accurate in front matter. `version` supports natural-language version lookup; `task-commit` permits implicit workflow execution; `herdr-review` defaults to `staged` on explicit standalone calls naming a reviewer (strictly report-only/no-stage) while permitting implicit discovery only from an explicit target-and-reviewer request; `herdr-review-repeat` permits implicit follow-up discovery after an admitted standalone `herdr-review` for iterative consensus dialogue; `dev-setup` supports natural-language repository setup requests, including Sorage Project setup, within the selected component scope.
- Separate read-only discovery from network lookup, installation, native configuration, repository edits, provider transmission, Git mutation, and publication.
- Make stale-approval conditions concrete. If the displayed diff, target SHA, tool version, or remote state changes, obtain approval again where required.
- State the evidence boundary with the success path. A command exit, schema match, tool result, runtime observation, and distribution proof are different claims.
- Preserve upstream ownership. Do not copy Lora, Lore, Ouroboros, Deslop, Humanizer, im-not-ai, or tool implementation sources into Aquarium.

## Shared Handoffs

When adding or changing a handoff, define the producer, consumer, required fields, failure states, and authority that remains with each side. Prefer a bounded structured artifact only when another durable workflow needs it. Otherwise keep transient output in the native runtime.

For cross-repository work, carry the exact repository and commit identity. A downstream statement that work exists is not proof until the owning repository and required independent validation confirm the exact candidate.

### Release contract integration

The [release target contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md)
owns four boundaries across the 5-stage `aquarium-test-contract/v2` pre-freeze
convergence lifecycle (and standalone `--manual-e2e [ID|domain|all]` /
`--qa-only` mode). Keep [preparation/QA handoffs](../../plugins/aquarium/skills/release-handler/references/release-preparation.md)
aligned with Stage 1–3 convergence, Stage 5 [gate convergence](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md)
(dieted `make release` on packaged repos vs. `AQTEST-007` metadata checks), and
[publication evidence/recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md)
(`v5` `exact` or single `tests/manual-e2e/**`-only
`approved_qa_neutral_descendant`, `ADR-0008` zero-`~/.local` overwrite) in
entrypoints, shared v3 maps and canonical summaries. Trace independent
publication readiness before the first mutation and completion from original
readback, including note highlights separately from validation text.

Preserve the retarget-only branch before mandatory role dispatch. On `v2`
repositories, route manual E2E defects back through both Stage 1 and Stage 2
via separate attributed fix commits without `manage_release_qa.py`'s legacy
1-attempt confirmation stop lock; retain `release-qa` confirmation-manifest
binding (same current manifest path, helper-native canonical digest, unchanged
bytes, claim readback) strictly for unmigrated `v1` repositories until Wave
4B/4C deletion. Retain immutable prior manifests and native same-operation
recovery; never select a superseded manifest or replay an already dispatched
scenario to recover a receipt.

Trace original requirements, Executor results and Evaluator criteria through all
four boundaries. Preserve QA-native briefs/verdicts, create-once confirmation
evidence, both gate orders and post-hook binding. Existing v3 fields carry release
identity and Haepari request/spec/Job/result/cleanup evidence; do not add a report
engine or commit-leaf schema. Review semantic applicability separately from link
checks. Operational activation owns the breaking note requiring active releases to
finish before updating. Review commit-first failure preservation, all six QA-neutral
eligibility conditions before actual equivalence approval, per-action v5 routing,
settled Writer replacement and original-Job/result/cleanup handoffs. Trace normal
post-publication continuation versus separately requested next-cycle and retarget
headings, including branch synchronization and separate grants; heading edits,
bookkeeping and diagnostic suffixes add no Evaluator cycle. Integrated and
installed release verification remain separate from structural checks.

## Extend Squad collaboration

Use the [collaboration contract](../../plugins/aquarium/references/epic-squad-collaboration.md),
[native instructions](../../plugins/aquarium/references/epic-squad-native.md) and
[execution contract](../../plugins/aquarium/references/epic-squad-execution.md)
when implementing Squad. Keep
its first assessments, permitted local closures and current evidence composition separate from additional technical-review operations. Extend actual
owner admission, qualified definitions and commit/recovery consumers together;
do not present a Handler handoff or provider waiver as Squad evidence. Preserve
existing binding identities, machine roles and immutable snapshots. Verify changed
executable boundaries with behavioral tests, and reserve native collaboration
claims for exact installed observations under repository VM authority.

Keep missing composition evidence distinct from feature verdict/counts. Conditional
count presence must retain actual zero-count and passing-check guards on every
success route. Test scoped Validation commits as intermediate steps with
whole-Epic confirmation pending, and preserve original reports through rework.
Use the consolidated [VM suite](../../tests/vm/recipes/scenarios/squad-channel.md) for
installed observation; it adds no automatic LLM evaluation to the local gate.

## Maintain directory guidance

Use the [shared contract](../../plugins/aquarium/references/directory-agent-guidance.md)
and the target repository's documentation index to establish existing coverage.
For routine delivery, read applicable native instructions and their original
canonical sources from the affected paths. Maintain existing guides even when
adoption is undeclared; create guides for new meaningful boundaries only within
approved coverage. Keep useful local rules and managed blocks intact. A directory
name or an absent guide does not justify setup or adoption expansion.

For an explicit `docs-setup` operation, choose audit, bootstrap, adopt or migrate
from the requested effect. Inspect ordinary implementation responsibilities and
existing specifications, including valid legacy and code-adjacent owners. Separate
ordinary authentication code from credential-bearing files and exclude secrets
and unrelated ignored runtime material. Show exact guide mappings, coverage,
source links and the complete proposed diff before applying it. Resume partial
adoption from the existing declaration after checking current sources; preserve
completed areas.

When moving a canonical document, include every affected guide and index link in
the migration mapping. An absent destination is valid when its existing source
and approved destination content are known. Recheck affected sources, targets,
ancestors and Git state before application; affected drift requires a fresh
proposal. Apply the approved composition together. For a feature move, maintain
its guides and canonical references within the delivery Task rather than using
the move to expand coverage.

Check relative links, canonical ownership, preserved exceptions and coverage
meaning separately. The local-reference helper checks containment, symlinks and
existence, not section anchors or semantic accuracy. If an application partially
writes, stop with the actual changed and pending paths, retain its handle and
reconcile the observed state before approving a changed recovery diff. A repeated
operation whose declaration and guides already match current sources should leave
a reasoned no-op.

## Cross-Host Skill Budgets, Gating, and Root Hygiene

- Keep every `plugins/aquarium/skills/<name>/SKILL.md` body strictly below `24,000` decimal UTF-8 bytes excluding YAML frontmatter (`<= 20,000` bytes target), offloading detail into `skills/<name>/references/*.md` and resolving helpers via `<skill-directory>` (`<plugin-root>` = `<skill-directory>/../..`).
- Follow the [skill invocation gating contract](../../plugins/aquarium/references/skill-invocation-gating.md): explicit workflows (`28` Class 1/2 skills out of `34` bundled skills, including `$aquarium:initiative-commander`'s envelope-authorized child Class 1 launch of `epic-handler` and `epic-squad` via nested Herdr) declare `disable-model-invocation: true`, Class 3 implicit utilities (`6` skills) omit it with concise `160–240`-character negative-triggered descriptions, and parent transitions or subagents read gated `SKILL.md` / `references/*.md` directly. Remember ZCode `0.18.0` does not enforce `disable-model-invocation: true` at runtime, so keep explicit invocation instructions, commit-gate protections, and repository-specific admission guards (such as `$aquarium:tool-adoption`'s Stage 0 fail-closed source-repo check) intact; keep descriptions `<= 250` chars where possible to avoid ZCode listing truncation.
- Preserve host isolation at the plugin root: never reintroduce shared `hooks/hooks.json`, `plugins/aquarium/agents/`, `CLAUDE.md`, `commands/`, `.mcp.json`, `settings.json`, or `bin/`. Keep `plugins/aquarium/README.md` links internal to the plugin package.
- Keep four-host delegation rules inside the three-tier runtime adapter ([ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md), amending [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3) rather than duplicating host prose across workflow `SKILL.md` files: host-neutral [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) (Delivery plus `EPIC-045`-ready Release `EX`/`EV`/`SO` role slots), four per-host profiles ([AGY](../../plugins/aquarium/references/hosts/agy.md), [Claude Code](../../plugins/aquarium/references/hosts/claude.md), [Codex](../../plugins/aquarium/references/hosts/codex.md), and [ZCode](../../plugins/aquarium/references/hosts/zcode.md)), and synchronized host entrypoints ([rules/aquarium-agy-runtime.md](../../plugins/aquarium/rules/aquarium-agy-runtime.md) and [hosts/claude/adapter.md](../../plugins/aquarium/hosts/claude/adapter.md)).
- When aligning workflow skills with the adapter, keep AGY Invoke-First as the default, preserve fail-closed Herdr + Sorage Channel routing for explicit `CLI + model` profiles in `epic-squad` (refused and redirected in `epic-handler`), keep profile-omitted AGY `epic-squad` `swarm` locked to same-model coordination (per-role pinning and cross-model switching forbidden), and record Master-authorized AGY `epic-handler` `swarm{action:"models"}` role pins as local Coordinator runtime `settings` provenance (`applied.model` / `observed.model`) without altering `adaptive_roles.py` (`configuration: "current-coordinator"` route label) or `adaptive_squad.py` (`resolve_profiles` closed keys). Never silently call `swarm{action:"model"}`, invoke `/teamwork`, or hardcode transient model IDs. Keep cross-project provisioning aligned with [`$aquarium:initiative-commander`](../../plugins/aquarium/skills/initiative-commander/SKILL.md) ([ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md)), excluding `herdr-zcode` from `commander_launch` per `ADR-0012`. Support optional non-authoritative `supervision_hints`, strict role separation, anti-over-verification, and exact-SHA whole-candidate vs. bounded-delta slice check reuse.

## Verification

Run `ruby tests/validate.rb` (plus `RELEASE_TAG=v<version> ruby tests/validate.rb` for release-tag parity and `$use-gaori` `test-release` / `make test-release` for fail-closed native `agy`/`claude`/`zcode` validation) for package structure, host-manifest parity, byte budgets, and local references. Run focused Python tests when executable helpers change. For Aquarium ecosystem tool adoptions, also run the read-only stdlib auditor (`python3 -I -B plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py --repository . --tool <tool> --mode baseline|post-change`), pairing `--mode post-change` with repository-wide `rg` for retired versions and manual short schema shorthand checks per [tool-profiles.md](../../plugins/aquarium/skills/tool-adoption/references/tool-profiles.md#auditor-scope-boundaries). Keep these checks minimal: do not encode skill sentences, ordering, whitespace, or private source fragments as assertions.

Master performs skill functional verification separately after updates. Report which multi-step workflows, decision points, recommendations, approval boundaries, recovery paths, and handoffs need manual verification. Structural checks (`tests/validate.rb` and `tests/unit/test_setup_package_contracts.py`) verify adapter file containment and plugin-local links only; live four-host delegation—including AGY `workspace: "share"` patch-harvest and Master-authorized `epic-handler` selective `swarm` pinning—remains `runtime unverified` until UTM macOS VM `four-host-qualification` and Master's independent four-host verification. Do not add an automated LLM gate or treat a passing structural check as a functional result.

For Herdr changes, use the [qualification guide](qualifying-herdr-review.md).
Cover both reviewer kinds, all supported targets and purposes, context gaps,
recovery of the same operation, legacy state and isolation between peer routes.
Record each actual outcome separately from static checks and Master's manual acceptance.

### Review result handoffs

Use the [result handoff contract](../../plugins/aquarium/references/review-result-handoff.md)
to distinguish production, submission and recipient readback. Check the actual
native surface and its expected participant set:

- For inline, API or host-returned results, read the complete report through the
  returned handle or receipt. A Markdown file is not required.
- For temporary-file delivery, confirm that the producer finished and read back
  the file, returned its actual absolute path, and the recipient opened it in
  its own filesystem view. Check missing or unreadable paths and different
  working directories; preserve the file until the recipient reads it.
- For console, pipe or captured output, distinguish report content from
  diagnostics. Recover truncated or interrupted content from the same operation
  before considering a fresh assessment. An exit or completion notice is not
  the report.
- Collect every expected base, native child and applicable UI report. Carry
  the original goal, finding decisions, reasons and correction evidence into
  the next authorized Brief. Recovery preserves findings and ordinals.

Use disposable fixtures where executable interfaces own changed behavior,
including paths with spaces or non-ASCII characters and temporary-root choice
when applicable. For instruction-only handoffs, review producer/consumer
contracts and available native observations. Do not build a synthetic relay or
prose-matching tests to test instructions. Review quality remains a qualitative
judgment against the original goal and evidence.

These handoff checks add no dedicated VM campaign, route-by-host matrix or
automated LLM evaluation. Existing candidate-installation, breaking-update and
release verification requirements remain under their current owners. Record
unperformed native scenarios as unverified; one successful review establishes
only its own observed operation.

## Coordinating project setup

Keep `setup` short and leave detailed discovery, proposals and checks in dev,
docs and test setup. Review both producer and consumer handoffs when changing
phase facts, approval reuse, overlapping writes or failure continuations. Preserve
independent child invocation, adoption without path/ID migration, development-only
bundle scope and per-attempt native recording. Existing independently approved
child candidates retain their original attribution. Do not add an executable
orchestrator or prose assertions merely to simulate instruction execution.

The [project-setup manual suite](../../tests/vm/recipes/scenarios/project-setup.md)
separates released baseline, installed candidate decisions and cleanup from
source-only inspector/fixture checks. Keep these outcomes unverified until actual
installed execution supplies evidence.
