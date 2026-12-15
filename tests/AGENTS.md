# Verification and Test Suite Guidance (`tests/`)

This directory guide covers Aquarium's package validator, Python unit,
integration, and E2E suites, fixtures, and external-tool compatibility harnesses
under `tests/`. Managed Haepari UTM macOS VM suites under `tests/vm/` have their
own dedicated guide in [`tests/vm/AGENTS.md`](vm/AGENTS.md).

Repository-wide workflow, approval, commit-attribution, and release rules remain
in root [`AGENTS.md`](../AGENTS.md).

## Area-to-Canonical-Document Map

| Path under `tests/` | Responsibility | Canonical Authorities & Guides |
| --- | --- | --- |
| `validate.rb`, `support/local_references.rb` | Structural validator for 33 skills, 4 host manifests, isolated hooks, byte budgets, Procedure graphs, released `.podway/procedures/` bytes, optional native CLI strict checks, and all tracked `*.md` local links | [TESTING.md](../TESTING.md), [Verification architecture](../docs/architecture/verification.md), [Testing and releasing](../docs/implementation-tips/testing-and-releasing.md) |
| `unit/`, `e2e/`, `fixtures/` | Isolated helper/inspector/adaptive/status unit suites and black-box CLI/package E2E suites (`pytest`) | [TESTING.md](../TESTING.md), [Changing inspectors](../docs/implementation-tips/changing-inspectors.md), [Verification architecture](../docs/architecture/verification.md) |
| `test_inspect_*.py`, `test_task_commit_gate.py`, `test_normalize_manifest.py`, `test_aquarium_status_integration.py`, `test_vm_profiles.py` | Integration suites (including `AQ-WAIVER-001` legacy `unittest` suites: `test_inspect_tools.py`, `test_task_commit_gate.py`, `test_normalize_manifest.py`) | [TESTING.md](../TESTING.md#test-frameworks), [Local interfaces](../docs/specs/local-interfaces.md) |
| `verify_podway_compatibility.py`, `podway_runtime_qualification.py`, `verify_gaori_compatibility.py`, `verify_sanho_compatibility.py` | Official external-artifact compatibility gates (`make test-podway-compat`, `make test-gaori-compat`, `make test-sanho-compat`) | [TESTING.md](../TESTING.md), [Changing Procedures](../docs/implementation-tips/changing-procedures.md#compatibility-evidence), [Release policy](../docs/ops/release-policy.md#pre-qa-reconciliation-and-compatibility-gates) |
| `vm/` | Managed Haepari UTM macOS VM suites, candidate builder, profiles, and guest recipes | [`tests/vm/AGENTS.md`](vm/AGENTS.md), [`tests/vm/README.md`](vm/README.md) |

## Local Working Rules

- **Structure and executable behavior only:** Keep Ruby and Python tests minimal and focused on structure, schemas, safe paths, and executable helper behavior. Never encode skill prose, sentence wording, or LLM evaluation inside automated tests; Master verifies skill behavior separately.
- **Focused checks first:** Run `ruby tests/validate.rb` and narrow `.venv/bin/python -m pytest <target>` checks before invoking the full `make test` aggregate gate (note `make test` begins with `test-prepare`).
- **Disposable `/tmp` checkouts for compatibility gates:** Run `make test-podway-compat`, `make test-gaori-compat`, and `make test-sanho-compat` only with verified physical external binaries against disposable `/tmp` checkouts/fixtures — never against live `.podway/runtime/` or host configuration.
- **No host mutation or VM runs in local suites:** Ordinary tests must never touch user-global tool installations, host configs, credentials, or trigger Haepari UTM VM jobs.
- **Keep `TESTING.md` and `Makefile` aligned:** When adding/removing enrolled test stages, compatibility targets, or waivers, update [`Makefile`](../Makefile) and [`TESTING.md`](../TESTING.md) in the same change.
