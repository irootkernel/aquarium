# Aquarium Documentation

This index adopts one canonical documentation model for the Aquarium repository without moving or duplicating its established code-adjacent authorities.

## Audience and Version Scope

This tree is written for Aquarium maintainers and workflow authors. The root [`README.md`](../README.md) remains the user-facing product overview, while [`README.ko.md`](../README.ko.md) remains its maintained Korean translation.

The synchronized four-host plugin manifests own the current package version, the root [`CHANGELOG.md`](../CHANGELOG.md) owns release history and the one open candidate when present, and the roadmap owns active and planned delivery work. Maintainer documents strictly separate **AS-IS** current truth from **TO-BE** planned work by role directory without duplicating release state.

## Profile and Scope

- Profile: `single-scope`
- Delivery scope: `Aquarium`
- Canonical roadmap: [`docs/roadmap/README.md`](roadmap/README.md)
- Roadmap archive: [`docs/roadmap/archive/README.md`](roadmap/archive/README.md) (51 Completed/Cancelled Epics preserved for historical traceability and monotonic ID reservation)
- Roadmap namespace: `docs/roadmap/README.md`

## Role Ownership

| Role | Canonical owner | Boundary | Purpose |
| --- | --- | --- | --- |
| Specifications | [`docs/specs/README.md`](specs/README.md) | **AS-IS** | Current requirements, implemented behavior, durable contracts, and their exact owning sources |
| Architecture | [`docs/architecture/README.md`](architecture/README.md) | **AS-IS** | Current components, boundaries, workflow runtime, state/evidence planes, and verification layers |
| Architecture decision records | [`docs/architecture-decision-records/README.md`](architecture-decision-records/README.md) | **AS-IS** | Accepted, superseded, deprecated, and rejected decisions with durable rationale |
| Implementation tips | [`docs/implementation-tips/README.md`](implementation-tips/README.md) | **AS-IS** | Non-normative guidance for changing skills, Procedures, inspectors, tests, and releases |
| Operations | [`docs/ops/README.md`](ops/README.md) | **AS-IS** | Environment setup, diagnosis, recovery runbooks, and normative repository release policy |
| Roadmap | [`docs/roadmap/README.md`](roadmap/README.md) | **TO-BE / Delivery State** | Active and planned epic/task identity, ordering, dependencies, lifecycle vocabulary, and status (archived history in [`archive/README.md`](roadmap/archive/README.md)) |
| TODO and work dossiers | [`docs/todo/README.md`](todo/README.md) | **TO-BE** | Unadopted future epic candidates plus temporary execution SOT dossiers for active/planned complex epics (promoted to AS-IS and deleted at closeout) |
| Deferred feedback | [`docs/deferred-feedback/README.md`](deferred-feedback/README.md) | **TO-BE** | Small actionable findings intentionally postponed from current work |

## Maintainer Navigation

- Start with [Specifications](specs/README.md) for current implemented behavior, capabilities, workflow contracts, tool integrations, local interfaces, review routing, and orchestration rules.
- Use [Architecture](architecture/README.md) to trace package components, four-host runtime dispatch, authority/evidence planes, and verification layers.
- Read [Architecture decision records](architecture-decision-records/README.md) (`ADR-0001`–`ADR-0019`) for durable design rationale behind current boundaries.
- Follow [Implementation tips](implementation-tips/README.md) when modifying skills, Procedures, inspectors, Herdr qualification, tests, or releases.
- Use [Operations](ops/README.md) for normative [release policy](ops/release-policy.md), [Haepari VM verification](ops/haepari-vm-verification.md), [production setup status](ops/production-status.md), [Herdr migration](ops/herdr-migration.md), and [project toolchains](ops/project-toolchains.md).
- Use the [Roadmap](roadmap/README.md) for active/planned delivery identity and status, [Roadmap archive](roadmap/archive/README.md) for completed/cancelled delivery history, [Initiatives](initiatives/README.md) for hub-owned cross-project Initiative registry and status, [TODO and work dossiers](todo/README.md) for active execution SOTs and future candidates, and [Deferred feedback](deferred-feedback/README.md) for postponed smaller findings.

## Directory Agent Guidance Coverage

This repository explicitly adopts whole-repository directory `AGENTS.md` coverage under [`directory-agent-guidance.md`](../plugins/aquarium/references/directory-agent-guidance.md), while keeping the distributed plugin root (`plugins/aquarium/`) free of maintainer-only guides so shipped four-host packages remain clean and pass `tests/validate.rb`'s plugin link-containment boundary:

| Implementation Area | Guide Path | Coverage Status | Notes |
| --- | --- | --- | --- |
| Distributed plugin package (`plugins/aquarium/*`) | [`plugins/AGENTS.md`](../plugins/AGENTS.md) | Complete | Ancestor guide placed at `plugins/` (outside `plugins/aquarium/`) so zero maintainer instructions leak into AGY `.zip` or Claude/Codex/ZCode marketplaces |
| Automated validation, unit, integration, E2E, and compatibility tests (`tests/*`) | [`tests/AGENTS.md`](../tests/AGENTS.md) | Complete | Covers `tests/validate.rb`, Python suites, and disposable `/tmp` tool compatibility gates |
| Managed Haepari UTM macOS VM suites (`tests/vm/*`) | [`tests/vm/AGENTS.md`](../tests/vm/AGENTS.md) | Complete | Covers `host_wrapper.py`, `host_bundle.py`, `candidate_artifact.py`, profiles, and guest recipes |

- **Declared coverage:** Whole repository (`plugins/`, `tests/`, `tests/vm/`).
- **Remaining gaps:** None. Root [`AGENTS.md`](../AGENTS.md) remains the sole repository-wide governance instruction file; no maintainer nested `CLAUDE.md` files exist (preserving the intentional test fixture under `tests/vm/fixtures/directory-guidance/src/exports/CLAUDE.md`).

## Source-of-Truth Precedence

- [`docs/roadmap/README.md`](roadmap/README.md) alone owns delivery identity and lifecycle state; TODO and deferred feedback never act as competing status authorities.
- The [Epic Execution SOT contract](../plugins/aquarium/references/epic-execution-sot.md) governs temporary `docs/todo/TODO-*.md` dossiers for complex active/planned epics; accepted durable information is promoted to AS-IS owners and settled dossiers are deleted at closeout.
- [`docs/specs/README.md`](specs/README.md) catalogs durable specifications and points to their exact executable owners without overriding them.
- [`docs/architecture/README.md`](architecture/README.md) and ADRs own current structure and design rationale without overriding executable behavior.
- [`docs/implementation-tips/README.md`](implementation-tips/README.md) owns maintainer development/release tips; [`docs/ops/README.md`](ops/README.md) owns operator runbooks, and [`docs/ops/release-policy.md`](ops/release-policy.md) (designated by root `AGENTS.md`) owns Aquarium's normative release policy and gates.
- Synchronized four-host plugin manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), skill entrypoints (`plugins/aquarium/skills/*/SKILL.md`) and shared references (`plugins/aquarium/references/`), bundled Procedure assets (`plugins/aquarium/assets/`), and `Makefile` + `TESTING.md` own executable plugin and test behavior.
- [`CHANGELOG.md`](../CHANGELOG.md) owns cumulative release notes and the planned stable version; [`README.md`](../README.md), [`PRIVACY.md`](../PRIVACY.md), and [`TERMS.md`](../TERMS.md) own the public product, privacy, and authority contracts.
- [`tests/vm/README.md`](../tests/vm/README.md) owns reusable manual VM scenarios and historical candidate-bound execution observations.
- Resolve conflicts at the exact domain owner first, then reconcile affected indexes and guides. Generated output and ignored runtime evidence never become canonical documentation.

## Roadmap Identity

- Epic IDs match `EPIC-[0-9]{3,}` and task IDs match `TASK-[0-9]{3,}`.
- Epic and task sequences are independent and monotonic across [`docs/roadmap/README.md`](roadmap/README.md), [`docs/roadmap/archive/README.md`](roadmap/archive/README.md), and any migration records.
- Task numbering does not restart per epic, and no number is reused after deletion, deferral, completion, archival, or migration.
- Identity does not encode execution order; roadmap order and explicit dependencies do.
- `docs/roadmap/README.md` is the namespace. Cross-scope machine-readable references use `scope:ID` if another scope is introduced later.

## Language

English is canonical for repository documentation and artifacts. [`README.ko.md`](../README.ko.md) is the maintained Korean translation of the public product overview and stays aligned with [`README.md`](../README.md).

## Documentation Checks

Run these non-writing checks from the canonical Git root:

```bash
python3 -I plugins/aquarium/skills/docs-setup/scripts/inspect_docs.py --repository "$(pwd -P)"
ruby -c tests/validate.rb
ruby tests/validate.rb
git --no-pager diff --check
```

The inspector checks conservative structure and active roadmap-reference rules only. Semantic review must separately confirm that indexes, AS-IS specs, and directory guides match current implementation and authority.
