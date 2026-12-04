# Aquarium Operations

Use [project toolchains](../../plugins/aquarium/references/project-toolchains.md)
to diagnose mise declarations and PATH differences, prepare versions through
separate approved actions, and recover a failed project adoption. A missing mise
executable routes to scoped global setup. An outdated status recorder requires
its approved update before a mise-scoped terminal record.

For a test handler that refuses an adopted mise runtime, first distinguish a
successful nonempty missing mapping from a failed or unrecognized inspection.
Only the mapping identifies missing selections to prepare. Resolve an inspection
failure before retrying; if it reports untrusted configuration, review that exact
configuration and propose native trust separately under the
[trust and reversal procedure](../../plugins/aquarium/references/project-toolchains.md#preparation-and-selection).
Trust permits configuration evaluation, needs its own covered approval, and can
be reversed through an approved native untrust action for that exact change.

A disabled auto-install setting alone can still allow PATH fallback. Prepare the
exact missing runtime or dependency through a separate authorized setup action,
then rerun the guard and the same native handler. Use the verified absolute
bootstrap interpreter with isolated Python invocation and apply native no-install
controls after mise environment evaluation; resolve any configuration that would
reenable installation before adopting the handler. The
[test profile](../../plugins/aquarium/skills/test-setup/references/profiles.md#runtime-and-dependency-preparation)
defines the guard and language-specific offline dependency policies.

This directory owns maintainer and operator guidance for configuring, diagnosing, recovering, and safely updating Aquarium's real development and local runtime environments. It does not replace the user-facing installation and upgrade guidance in the root README, implementation-changing guidance in `docs/implementation-tips/`, or executable authority in skills, Procedures, the Makefile, and repository instructions (except [`release-policy.md`](release-policy.md), which root [`AGENTS.md`](../../AGENTS.md) explicitly designates as Aquarium's normative repository release policy).

## Current Operational Surface

Aquarium is a local single-repository multi-host plugin (AGY 1st / Primary, Claude Code 2nd, Codex 3rd, and ZCode/GLM 4th) rather than an independently hosted service. Its current operational surface is the installed per-host plugin, paired local tool integrations (and AGY companions `agy-fast` / `gemini-frontend-design`), managed Procedure files, externalized `~/.aquarium/backups/` roots, and disposable workflow runtime state. The root [README](../../README.md) owns supported per-host installation, companion, and separate-edition cutover instructions (`aquarium-for-*` retirement without mirrors). [Implementation tips](../implementation-tips/README.md) own how maintainers change and release those components. Add focused runbooks here when repository evidence establishes a recurring environment operation or recovery case.

The [development-channel runbook](development-channel.md) covers diagnosis, approved enrollment, exact builds, launcher installation, and bounded recovery on Apple Silicon macOS.

The [production-status runbook](production-status.md) covers local ledger
reporting, separately authorized release refresh, managed runtime diagnosis and
repair, record-only retry, and exact approved row removal.

The [Herdr migration runbook](herdr-migration.md) covers selected-route readiness,
preserved Orca evidence and Procedure snapshots, safe legacy-executor handling,
and separately authorized repository updates.

The [Haepari VM verification runbook](haepari-vm-verification.md) covers
read-only controller and resource diagnosis, `PATH`/`.venv` interpreter selection
for `make test-vm-host`, automatic and manual (`manual-hold` and
`release-acceptance`) suite execution, same-Job reconnect, revision-fenced
cancellation, consumer cleanup verification, and escalation boundaries.

The [integrated tool rollout runbook](integrated-tool-rollout.md) owns the
Aquarium-owned Haepari workflow routing, verification through existing tool
commands, conditional producer correction protocol, reusable cleanup and [Podway qualification outcomes](../../tests/vm/README.md#podway-v0216-managed-qualification-and-epic-032-reuse),
and the handoff to `EPIC-033`.

The [release policy](release-policy.md) owns Aquarium's normative repository
release rules, prerequisites, compatibility and managed installed-VM gates,
Full/Light release commands, and publication order designated by root
[`AGENTS.md`](../../AGENTS.md).

## Runbook Requirements

Every runbook must state:

- the target, supported environment, symptom or intended outcome, and owner;
- prerequisites, required authority, expected impact, and safe read-only diagnosis;
- the bounded procedure and its success checks;
- rollback or failure recovery, escalation conditions, and the escalation owner.

Never record credentials, tokens, private keys, live secret values, or copied secret-bearing output. Use descriptive placeholders and reference the owning secret-management authority. A runbook documents an operation but never grants approval to perform installation, authentication, network, production, destructive, publication, or third-party control-plane effects.

For one repository, use [setup orchestration](../../plugins/aquarium/references/setup-orchestration.md)
to continue development, documentation and testing setup independently where their
prerequisites allow. Resume a failed development record through that child's exact
record-only continuation; never replay configuration or record from the parent.
The [installed project-setup scenario](../../tests/vm/recipes/scenarios/project-setup.md)
prepares the TASK-224 upgrade checks through one managed Job; it does not authorize
or establish an installed result.
