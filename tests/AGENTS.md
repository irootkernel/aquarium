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
| `run_prepared.py`, `check_test_requirements.py` | Stage-level `mise exec --` enforcement (repo-owned byte-identical copy of `plugins/aquarium/skills/test-setup/scripts/run_prepared.py` with bounded `DF-009` preflight deadline and owned-child reaping) and `.venv` / `mise.toml` Python + `requirements.txt` verification | [TESTING.md](../TESTING.md#canonical-commands), [Runtime preparation profile](../plugins/aquarium/skills/test-setup/references/profiles.md#runtime-and-dependency-preparation), [Verification architecture](../docs/architecture/verification.md) |
| `validate.rb`, `support/local_references.rb` | Structural validator for 34 skills, 4 host manifests, isolated hooks, byte budgets, Procedure graphs, released `.podway/procedures/` bytes, release-version identity, and all tracked `*.md` local links (native host CLI validation lives exclusively in `tests/verify_release_native_clis.py` under `make test-release`) | [TESTING.md](../TESTING.md), [Verification architecture](../docs/architecture/verification.md), [Testing and releasing](../docs/implementation-tips/testing-and-releasing.md) |
| `unit/`, `e2e/`, `fixtures/` | Isolated helper/inspector/adaptive/status unit suites and black-box CLI/package E2E suites run in parallel via `pytest` (`-p xdist -n auto --dist worksteal`); includes the four waived pre-existing `unittest.TestCase` VM helper suites (`unit/test_vm_*_unit.py`) under `AQ-WAIVER-001` | [TESTING.md](../TESTING.md), [Changing inspectors](../docs/implementation-tips/changing-inspectors.md), [Verification architecture](../docs/architecture/verification.md) |
| `test_inspect_*.py`, `test_task_commit_gate.py`, `test_normalize_manifest.py`, `test_aquarium_status_integration.py`, `test_vm_profiles.py` | Unified parallel `pytest` (`make test-int`) integration suites: native `pytest` suites (including migrated `test_normalize_manifest.py`, `test_task_commit_gate.py`, and `test_vm_profiles.py`) plus the sole integration-layer `AQ-WAIVER-001` `unittest.TestCase` suite (`test_inspect_tools.py`) | [TESTING.md](../TESTING.md#test-frameworks), [Local interfaces](../docs/specs/local-interfaces.md) |
| `run_deploy_compat.py`, `verify_podway_compatibility.py`, `podway_runtime_qualification.py`, `verify_gaori_compatibility.py`, `verify_sanho_compatibility.py` | Zero-config dirty-worktree-safe Tier-2 `make test-deploy` wrapper (`run_deploy_compat.py`) and explicit external-artifact compatibility gates (`make test-podway-compat`, `make test-gaori-compat`, `make test-sanho-compat`, Sanho `0.2.10+`) | [TESTING.md](../TESTING.md), [Changing Procedures](../docs/implementation-tips/changing-procedures.md#compatibility-evidence), [Release policy](../docs/ops/release-policy.md#pre-qa-reconciliation-and-compatibility-gates) |
| `verify_release_native_clis.py` | Strictly disjoint, fail-closed Tier-3 `make test-release` validator for staged four-host packages and source root via native `agy`/`claude`/`zcode` CLIs | [TESTING.md](../TESTING.md), [Release policy](../docs/ops/release-policy.md) |
| `vm/` | Managed Haepari UTM macOS VM suites, candidate builder, profiles, and guest recipes | [`tests/vm/AGENTS.md`](vm/AGENTS.md), [`tests/vm/README.md`](vm/README.md) |

## Local Working Rules

- **Structure and executable behavior only:** Keep Ruby and Python tests minimal and focused on structure, schemas, safe paths, and executable helper behavior. Never encode skill prose, sentence wording, or LLM evaluation inside automated tests; Master verifies skill behavior separately.
- **Stage-level `mise exec` enforcement and parity:** Common and compatibility stages in `Makefile` run through `tests/run_prepared.py --repository . -- ...` with zero-auto-install exports (`MISE_AUTO_INSTALL=0`, `MISE_EXEC_AUTO_INSTALL=0`) and `.venv/bin/python` matching `mise.toml`. Keep `tests/run_prepared.py` byte-identical to `plugins/aquarium/skills/test-setup/scripts/run_prepared.py`.
- **Native `pytest` and strict 5-suite `AQ-WAIVER-001` scope:** Write all new and migrated tests using native `pytest` fixtures, plain `assert` statements, and `pytest-xdist`-safe temporary directories (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, explicit `-p xdist -n auto --dist worksteal`). `AQ-WAIVER-001` covers strictly five pre-existing `unittest.TestCase` suites (`tests/test_inspect_tools.py` plus the four `tests/unit/test_vm_*_unit.py` suites); `test_normalize_manifest.py`, `test_task_commit_gate.py`, and `test_vm_profiles.py` are native `pytest` outside the waiver.
- **Focused checks first & `v2` outer-layer Gaori:** Run `ruby tests/validate.rb` and narrow `.venv/bin/python -m pytest <target>` checks before invoking `$use-gaori` (`full`, `deploy`, `test-release`). `make test-prepare` is strictly read-only (`ruff format --check`); use authoring-only `make fmt` to reformat Python files.
- **Disposable `/tmp` checkouts for compatibility gates:** Run `make test-podway-compat`, `make test-gaori-compat`, and `make test-sanho-compat` only with verified physical external binaries against disposable `/tmp` checkouts/fixtures — never against live `.podway/runtime/` or host configuration.
- **No host mutation or VM runs in local suites:** Ordinary tests must never touch user-global tool installations, host configs, credentials, or trigger Haepari UTM VM jobs.
- **Keep `TESTING.md`, `.gaori/tester.yaml`, and `Makefile` aligned:** When adding/removing enrolled test stages, compatibility targets, or waivers, update [`Makefile`](../Makefile), [`.gaori/tester.yaml`](../.gaori/tester.yaml), and [`TESTING.md`](../TESTING.md) in the same change.
