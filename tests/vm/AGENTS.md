# Managed VM Verification Guidance (`tests/vm/`)

This directory guide covers Aquarium's host-submitted Haepari UTM macOS VM
verification harness, committed-candidate package builder, immutable guest
profiles, and guest recipes under `tests/vm/`. General automated test rules
remain in [`tests/AGENTS.md`](../AGENTS.md) and root [`AGENTS.md`](../../AGENTS.md).

## Area-to-Canonical-Document Map

| Path under `tests/vm/` | Responsibility | Canonical Authorities & Guides |
| --- | --- | --- |
| `host_wrapper.py`, `host_bundle.py`, `host_suites.json` | Host-side Haepari Job submission (`SOURCE=committed\|worktree` / `AQUARIUM_VM_SOURCE`), committed-only release/adoption gate enforcement, spec/input sealing, same-Job reconnect, revision-fenced cancellation, and receipt-bound export verification (`make test-vm-host`) | [Haepari VM verification runbook](../../docs/ops/haepari-vm-verification.md), [haepari-integration.md](../../plugins/aquarium/references/haepari-integration.md), [ADR-0010](../../docs/architecture-decision-records/0010-haepari-vm-verification-and-advisory-locks.md) |
| `candidate_artifact.py` | Host-only deterministic builder producing `-dev.<sha12>` committed payloads from clean `main`, `-dev.worktree.<payload_sha12>` pre-commit worktree snapshots, and read-only `payload-digest` (`aquarium-payload-tree-sha256/v1` + `aquarium-skill-tree-sha256/v1`) post-commit succession checks | [Verification architecture](../../docs/architecture/verification.md), [Release policy](../../docs/ops/release-policy.md), [Local interfaces](../../docs/specs/local-interfaces.md) |
| `profiles/` | Immutable baseline and target VM dependency/skill pin profiles (`AQUARIUM_VM_BASELINE_PROFILE`) | [Haepari VM verification runbook](../../docs/ops/haepari-vm-verification.md), [Release policy](../../docs/ops/release-policy.md#managed-installed-vm-gate) |
| `recipes/`, `recipes/scenarios/`, `fixtures/`, `run_acceptance.py`, `adaptive_cases.py`, `native_observation.py` | Guest installation/upgrade/cleanup entrypoints (`guest_entry.sh`), 19 named suites, and reusable manual scenario specifications | [`tests/vm/README.md`](README.md), [`TESTING.md`](../../TESTING.md), [Qualifying Herdr review](../../docs/implementation-tips/qualifying-herdr-review.md) |

## Local Working Rules

- **Explicit VM-test authority required:** Never submit Haepari Jobs (`make test-vm-host`) or run installation-dependent checks during ordinary local `make test` or without explicit release-handler / Master VM-test authority. Master controls VM power; agents never start, stop, or reset the VM.
- **No machine-local secrets or bindings in Git:** Keep `GUEST_CONTEXT`, guest UUIDs, resource IDs, SSH aliases, and personal `HAEPARI_HOME` operator notes strictly outside this repository.
- **Physical paths and bytecode hygiene:** Supply physical `/private/tmp/...` paths for `RUN_DIR`, sealed roots, and contexts on macOS, write caller logs outside `RUN_DIR`, and run Python with `PYTHONDONTWRITEBYTECODE=1` / `-B` so `__pycache__/*.pyc` drift never fails `consumer-cleanup`.
- **AGY primary & zero-drift restoration:** Default guest host is `AQUARIUM_GUEST_HOST=agy`; preserve zero-drift consumer cleanup across all four host roots and distinguish workload outcome, evidence completeness, Job cleanup, and consumer restoration separately.
- **Separate definitions from results:** Scenario specs under `recipes/scenarios/` define test methods only; actual candidate-bound observations live in [`tests/vm/README.md`](README.md) and private Job exports.
