# Aquarium Operations

This directory owns **AS-IS** maintainer and operator guidance for configuring, diagnosing, recovering, and safely updating Aquarium's real development and local runtime environments. It does not replace the user-facing installation and upgrade guidance in the root [README](../../README.md), implementation-changing guidance in [`docs/implementation-tips/`](../implementation-tips/README.md), or executable authority in skills, Procedures, the Makefile, and repository instructions (except [`release-policy.md`](release-policy.md), which root [`AGENTS.md`](../../AGENTS.md) explicitly designates as Aquarium's normative repository release policy).

## Current Operational Surface

Aquarium is a local single-repository four-host plugin (AGY 1st / Primary, Claude Code 2nd, Codex 3rd, and ZCode/GLM 4th) rather than an independently hosted service. Its operational surface consists of:

- installed per-host plugins (`agy`, `claude`, `codex`, `zcode`) and AGY companions (`agy-fast`, `gemini-frontend-design`);
- paired local tool integrations (`Podway`, `Mulgae`, `Gaori`, `Sorage`, `Sanho`, `Dolgorae`, `Haepari`, `Haeryong`, `herdr-zcode`, `stack-diagram`, `Ouroboros`, `mise`);
- managed Podway Procedure files (`.podway/procedures/aquarium-*.yaml`);
- the private user-global setup ledger (`~/.aquarium/status.yaml`) and externalized backup roots (`~/.aquarium/backups/`); and
- the dedicated Apple Silicon macOS UTM guest supervised through Haepari.

The root [README](../../README.md) owns user-facing installation and migration steps; [Implementation tips](../implementation-tips/README.md) own how maintainers change and release those components. Add a new runbook here only when repository evidence establishes a recurring environment operation or recovery case.

## Operations Runbooks and Policy

| Document | Scope and Ownership |
| --- | --- |
| [Release policy](release-policy.md) | Normative repository release policy designated by root `AGENTS.md`: active release prerequisites, pre-QA CHANGELOG settlement, compatibility and managed installed-VM gates, Full/Light release commands, and ordered publication. |
| [Haepari VM verification](haepari-vm-verification.md) | Read-only controller/resource diagnosis, `PATH`/`.venv` interpreter selection for `make test-vm-host`, automatic and manual (`manual-hold`, `release-acceptance`, `podway-upgrade`, `project-setup`, `mulgae-adoption`) VM suites, same-Job reconnect, revision-fenced cancellation, consumer cleanup verification, and macOS UTM operator notes. |
| [Production setup status](production-status.md) | Local `~/.aquarium/status.yaml` ledger reporting, language refresh, separately authorized managed runtime install/repair, record-only retry, and digest-bound row removal. |
| [Herdr migration](herdr-migration.md) | Selected-route readiness, preserved Orca-era review evidence and Procedure snapshots, safe legacy-executor settlement, and separately approved repository updates. |
| [Project setup and toolchains](project-toolchains.md) | Project-local `mise` diagnosis, native trust/reversal, missing-runtime/offline test-guard recovery, and single-project `$aquarium:setup` record-only continuation. |

## Runbook Requirements

Every runbook in this directory must state:

- the target, supported environment, symptom or intended outcome, and owner;
- prerequisites, required authority, expected impact, and safe read-only diagnosis;
- the bounded procedure and its success checks; and
- rollback or failure recovery, escalation conditions, and the escalation owner.

Never record credentials, tokens, private keys, live secret values, or copied secret-bearing output. Use descriptive placeholders and reference the owning secret-management authority. A runbook documents an operation but never grants approval to perform installation, authentication, network, production, destructive, publication, or third-party control-plane effects.
