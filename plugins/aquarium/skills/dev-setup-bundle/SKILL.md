---
name: dev-setup-bundle
description: "Apply Aquarium global and repository development setup across explicit Git repos from an aquarium.dev-setup-bundle/v2 manifest. Not for single repositories or implicit workspace discovery."
disable-model-invocation: true
---

# Development Setup Bundle

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries. Read [skill-invocation-gating.md](../../references/skill-invocation-gating.md) for direct-read handoffs when delegating to gated skills such as `dev-setup-global`.

Normalize one explicit external manifest, prepare its user-global components once through `$aquarium:dev-setup-global`, and configure repository components in target order through `$aquarium:dev-setup`.

Read [manifest.md](references/manifest.md), [the global setup skill](../dev-setup-global/SKILL.md), [the repository setup skill](../dev-setup/SKILL.md), and only the selected sections of [the shared tool catalog](../../references/tool-catalog.md).

## Normalize and Confirm

1. Require an explicit manifest path. Before parsing it, use a scoped `dev-setup-global` handoff to inspect and, when approved, prepare `aquarium-python` once under the [runtime contract](../../references/python-runtime.md). This bootstrap uses only the standard library and does not read the manifest. If preparation is declined or fails, report that scoped outcome and stop before normalization. Then run `python3 -I <plugin-root>/tools/aquarium-python/runtime.py run skills/dev-setup-bundle/scripts/normalize_manifest.py --manifest <path>`. Do not install project dependencies or parse the manifest approximately. Reuse this environment during the later global setup handoff.
2. Never create, copy, edit, stage, or commit the manifest. Preserve its absolute path and SHA-256 only for this request.
3. Inspect applicable instructions and worktree state for every ready target. Invalid targets remain isolated failures.
4. Show the normalized digest, ordered targets, effective tools, target MCP scopes, Sorage slug and artist intent, guidance policy, and worktree state. Confirm this exact selection before its authorized network comparisons or Sorage diagnostic side effects. A refusal stops the bundle without mutation.
5. Immediately before confirmation and before the first mutation or each later target, rerun normalization and require the original digest and target identities to match. A mismatch stops all remaining work and requires a fresh invocation.

Confirmation authorizes the documented bounded official metadata and raw-file reads and selected native Sorage preflight. Operational doctor and Project resolution require execution mode and disclosed effects. Follow the Sorage catalog (`v0.2.0+`) for matching-prior-binary backup, verification, and separate restore drill preparation, `chmod 0700 <SORAGE_HOME>/run`, the separately approved new-binary `backup run --as-user` migration (Schema `17/18` to `19` / Format `5/6` to `7`), and 5-skill co-management (`use-sorage`, `start-exchange`, `join-exchange`, `supervise-channel`, `report-channel`). This authorization grants no installation, replacement, initialization, repository mutation, broker access, staging, commit or publication.

## Prepare Global Components Once

Pass the normalized `shared_tools` union, `required_global_mcp` union, manifest digest, requesting skill, and
the infrastructure component `aquarium-status` to `$aquarium:dev-setup-global`.
The global skill maps each selected name to one `--component <name>` inspector
argument and runs no other component. `aquarium-status` is common bundle
infrastructure, not a new manifest tool.

Prepare each selected global CLI, paired skill, Sorage initialization, third-party writing or Lore skill, and Ouroboros component at most once. Prepare a Mulgae, Gaori, or Sorage global MCP only when that name is in `required_global_mcp`; local-only targets do not depend on global MCP readiness for that tool. For Ouroboros, this means one CLI upgrade and one integration update per distinct discovered Codex home, not one installation per repository. Preserve every exact proposal, backup, approval, stale-target, verification, and cleanup boundary from `dev-setup-global`.

If a shared action fails or is declined, record the dependent targets as partial, failed, or declined while continuing independent components and targets.

## Configure Targets in Order

Carry `workflow-owner: aquarium:dev-setup-bundle` as orchestration context for each bundle-owned repository candidate. Preserve it in the delegated setup result and any later authorized commit, without adding fields to the manifest or native status documents.

For a ready target with `agents_guidance: propose`, resolve its retained
`path` to an absolute requested working directory, relative to the normalized
manifest path's parent when needed. Before the guidance handoff, require that
directory to still belong to the target's canonical Git root. If it is missing
or resolves to a different root, report the mismatch and stop that target's
guidance work; continue its independent selected components. Do not substitute
the canonical root for the requested directory. Keep the canonical root as the
target identity and status-recording root.

For each ready target, after manifest revalidation and canonical identity freeze,
read its current row through `aquarium-status show --format json` and create one
`aquarium-production-status-attempt/v1` with exactly `schema`, a new UUIDv4
`attempt_id`, that `expected_row_revision` or 0, the canonical `git_root`, the
project label equal to the canonical Git root's final NFC-normalized path
component, the UTC `started_at`, and a scoped component `scope`. Its component
list is the sorted unique effective `tools` list plus `agents-guidance` exactly
when the effective guidance policy is `propose`. A bundle target is never a
full attempt, because the manifest is an explicit component selection; this
prevents it from advancing `last_full_ready`. The
[production-status specification](../../references/production-status.md)
owns this closed envelope. Pass it with the requesting
skill, manifest digest, target index, canonical Git root, the separately resolved
requested working directory when guidance is proposed, complete effective tool
list, effective `global_mcp` and `local_mcp` lists, `sorage_project_slug`,
`mulgae_artist`, and guidance policy to `$aquarium:dev-setup`.
The repository skill interprets the list as target intent, preserves that attempt
unchanged, and never repeats global installation or freshness work.

- Process only repository portions: workspace/configuration readiness, selected project MCP, Sorage Project binding and ignore state, Mulgae artist role, Podway managed Procedures, selected Haeryong read-only readiness (`stack-diagram`: no repo-local config), and root AGENTS.md guidance with migration of an existing root CLAUDE.md. Compare each requested MCP scope with the effective Codex registration; a configured registration at another scope is a mismatch. Diagnose and propose a bounded correction without deleting or replacing either registration silently. An MCP omitted from both lists is unrequested, not disabled; preserve any existing registration and do not claim its tools are hidden.
- Compare an explicit Sorage slug with native Project resolution. A different binding is a mismatch requiring a separate bounded proposal; the slug grants no registration, rebind, unarchive, Handoff, Memo, Channel, Exchange, or Vault authority. Compare the artist boolean with effective Mulgae roles. A mismatch requires an exact native configuration proposal under existing approval rules, without changing provider or model selection. Neither a configured registration nor a role config proves live exposure in this Codex session.
- `agents_guidance: propose` requests the complete repository guidance proposal. `skip` suppresses that proposal. Effective Humanizer and im-not-ai selections still determine target-specific writing rules without repeating their global setup.
- Ask only for identifiers or conflicts that repository evidence and the manifest cannot decide. Do not ask each target to select install, diagnose, or skip.
- Use native Sorage preflight for selected diagnosis, including in Plan Mode. Defer doctor and Project resolution until execution; only compatible `v0.2.0+` storage admits them. Follow the catalog for matching-prior-binary backup/restore preparation, separately approved `backup run --as-user` migration, `VAULT_CONTAINMENT` and legacy `/` `rebind`/`unbind`, and Project archive/last-binding Exchange claim revocation. Pass Sorage MCP scope through the same global/local/none handoffs as Mulgae and Gaori.
- Do not roll back successful actions, retry unchanged failures, stage, commit, push, invoke providers, start reviews or tests, or activate a Podway workflow.

Once a target enters `dev-setup`, accept its recording receipt only when the
attempt ID, canonical root, predecessor row revision, and resulting revisions
match the handoff contract. Never record that target a second time. If a target
settles before entry, complete and record the bundle-owned original attempt once.
The recorder's v2 receipt reports language observation separately; an
unavailable scan does not invalidate an otherwise successful setup record.
On recording failure, preserve the exact record-only retry request and never
repeat target mutations. Validate the closed recording-result fields and problem
codes against the same specification. Continue independent targets.

## Report

Lead the user-facing report with the bundle setup goal targeted and whether it was achieved and verified, the concrete outcome (including partial, failed, or skipped targets), and any remaining next step naming who acts, then provide the full target evidence below; keep closed recording-result schemas unchanged.

Report global actions once, then every target as `ready`, `partial`, `failed`, `declined`, or `skipped`. Include the manifest digest, commands and exits, changed paths, verification, preserved worktree state, unmet dependencies, cleanup, and exact resumption requests. State staging, commit, push, and publication separately.
