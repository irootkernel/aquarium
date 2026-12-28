# Initiative Commander (`$aquarium:initiative-commander`) manual and VM qualification

This reusable scenario specification defines the installed VM checks and
separate Master manual functional checks for
[`$aquarium:initiative-commander`](../../../../plugins/aquarium/skills/initiative-commander/SKILL.md)
and cross-project Initiative governance under
[ADR-0016](../../../../docs/architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md).

`initiative-commander` is **not** a separate automated `SUITE=all` suite in
`tests/vm/host_suites.json`. Installed package and discovery checks reuse
`make test-vm-host SUITE=four-host-qualification MODE=manual` under Master's
explicit VM-test authority and the
[host runbook](../../../../docs/ops/haepari-vm-verification.md); disposable
Podway `v0.2.20` `DIRWS` + `XREFS` runtime proofs run locally in
`make test-podway-compat` (`aquarium-podway-compatibility.v15`; see
[TESTING.md](../../../../TESTING.md#podway-v0220-adoption)); and live
multi-repository workflow behavior remains Master's separate manual verification.
Never substitute local compatibility receipts or scenario prose for installed VM
observations or Master's functional acceptance, and record any unexecuted
scenario explicitly as `unverified`.

## 1. Installed four-host discovery and gating (`four-host-qualification`)

Run `make test-vm-host SUITE=four-host-qualification MODE=manual` (see
[Four-host qualification](four-host-qualification.md)) against the exact clean
committed candidate, an explicit matching released baseline profile, and all
four guest host binaries (`guest_agy`, `guest_claude`, `guest_codex`,
`guest_zcode`). In addition to the six required `four-host-qualification` cases,
observe and record the following `EPIC-060` bindings in
[`tests/vm/README.md`](../../README.md):

| Check | Observe in the held Job |
| --- | --- |
| Four-host `34`-skill discovery | All four sealed host packages (`agy`, `claude`, `codex`, `zcode`) install cleanly and discover all `34` bundled skills, including `aquarium:initiative-commander` (with `agy plugin validate --strict --json` clean, `zcode skills list` exit `0`, and ZCode plugin skill description total `< 20,000` bytes). |
| Class 1 explicit-only gating | Confirm `skills/initiative-commander/SKILL.md` carries `disable-model-invocation: true` (`< 24,000` B body, `<= 250` char description, plugin-contained links only) and `skills/initiative-commander/agents/openai.yaml` carries `allow_implicit_invocation: false`; confirm `rules/aquarium-agy-runtime.md` includes `initiative-commander` in its activation list. |
| Zero-drift restoration | Uninstall all four candidate packages, restore the released baseline host environment, and remove any owned disposable `DIRWS` test directories, then run `consumer-cleanup` to verify exact zero-drift baseline inventory restoration across AGY, Claude, Codex, ZCode, `~/.agents/skills`, `~/.aquarium`, and `~/.local/bin/aquarium-status` with zero violations and record the result. |

## 2. Isolated `DIRWS` + `XREFS` coexistence and multi-Epic sequence

Within the disposable `/tmp` Podway `v0.2.20` compatibility gate
(`PODWAY_BIN=<physical-v0.2.20> make test-podway-compat`, receipt
`aquarium-podway-compatibility.v15`) and any separately authorized installed VM
check using disposable guest fixtures (never mutating host
`~/.aquarium/initiative_podways/` or live `.podway/runtime/`), verify:

1. **Isolated `DIRWS` non-Git runtime:** Initialize
   `podway init --workspace-kind directory --workspace <disposable-dirws>` with
   strict `0700` directory mode and zero `.git` inside or enclosing it. Verify
   `podway.workspace/v4`, Store 18 (`PRAGMA user_version = 18`), zero
   `.podway/.gitignore`, and non-Git `adaptive_bundles.py` lock contention
   (`workspace-busy`), `0700`/`0600` retention hygiene, and
   `normalize_repository_provenance` separation (refusing `DIRWS` overlap with
   any participating Git repository).
2. **Concurrent `aquarium-initiative-v3` and child Git worktree (`XREFS`):**
   Drive `aquarium-initiative-v3` + `aquarium-initiative-default-v3` inside the
   `DIRWS` workspace from an unrelated `caller_cwd` via `--workspace <dirws>`
   while concurrently operating a child Git worktree's `.podway/` Store 18
   session linked via `--context-ref aq:aquarium:initiative:<INIT_ID>` and
   `--context-ref aq:aquarium:epic:<EPIC_ID>`. Confirm distinct workspace UUIDs,
   zero slot collision, and write-free `context show` on active and archived
   sessions without leaking refs into observations or prompts.
3. **Multi-Epic same-repo archived-predecessor Validation `start`:** Inside the
   same child Git worktree, complete Epic A's final member-Task Goal session
   (`completed` + `achieved`) and record `disposition handed-off` (left
   unarchived while held `In Review` pre-Validation); start and complete Epic B
   in the same worktree (archiving Epic A's disposed session on Epic B's
   eligible successor `start`); then verify `adaptive_execution.py`
   `scoped_apply` refuses a mismatched `validation_predecessor` fail-closed
   before admitting Epic A's `aquarium-epic-handler-validation-v3` `start` from
   real Podway `v0.2.20` archived terminal/`handed_off`/commit proof while
   archiving Epic B.
4. **Fenced `DIRWS` teardown:** Complete, dispose, and archive
   `aquarium-initiative-v3`, then remove the `DIRWS` Podway workspace via
   `$use-podway` (`workspace remove --force --if-workspace-uuid ... --yes`).
   Confirm outside files in the `DIRWS` directory and the child Git worktree's
   `.podway/` session remain completely intact.

## 3. Master live cross-project functional verification (manual handoff)

Automated unit tests, `make test-podway-compat`, and headless VM packaging
checks do **not** establish multi-step cross-project skill judgment, interactive
escalation UX, or real-repository orchestration. Master independently verifies
the scenarios below across AGY, Claude Code, Codex, and ZCode (or records any
unrun item as `unverified` in the Epic closeout handoff):

| Scenario | Required Master observation |
| --- | --- |
| `plan-only` zero-mutation discovery | Invoke `$aquarium:initiative-commander` in `plan-only` mode against a multi-repo Initiative (both with an existing `INIT-*` SOT and with a missing SOT). Confirm read-only cross-repo discovery, accurate missing-SOT gap reporting, zero Podway `init`/`start`, zero `~/.aquarium/initiative_podways/` creation, and zero repository writes or commits. |
| Missing-SOT `execute` gate and upfront Envelope | In `execute` mode with a missing `INIT-*` SOT, confirm Commander requests separate explicit Master approval before drafting, independently reviewing, and exact-diff committing the SOT in the Initiative Home repo (declining stops cleanly). Confirm `DIRWS` initialization occurs only after Master approves the upfront Initiative Execution Envelope. |
| Sequential stages, `;` parallel wave, and whole-Task Stage Pause/Resume | Exercise a `sudal-server`-style shared-docs Initiative (`docs/project/initiatives/`, whole-Task Stage Pause/Resume with distinct committed roadmap Tasks and zero mid-Task checkpoint pauses, `Demo` vs `Demo-E2E` separation) and a `gul`-style hub-owned Initiative (`docs/initiatives/`, `;` cross-repo parallel wave with shared-resource serialization and optional Sorage Handoff/Exchange). |
| v1 `source == "user"` Master escalations | Confirm Commander escalates every child Epic `P06` plan/graph approval (presenting exact plan file path and `plan_sha256`), every child Epic final acceptance/closeout, every child CLI interactive permission prompt, and final Initiative acceptance to Master — delivering `source == "user"` either directly in the child session or via verbatim Master-response relay with explicit provenance (never Commander-synthesized text). |
| Nested Herdr supervision and `ADR-0012` / `ADR-0019` boundary | Confirm persist-before-dispatch `herdr-core` handles (`c-co-<id>` <-> `[C] co-<id>`, `{endpoint, terminal, occupant}`), Level-2-before-Level-1 terminal cleanup order, strict `ADR-0012` exclusion (preserved by `ADR-0019`) of `herdr-zcode` from `commander_launch` (requiring an explicit Coordinator-eligible CLI profile when Commander runs on ZCode), and child `CO` -> `TO` repair / `SO` factual / report-only `TE`/`EE` delegation. |
| Tier-1 reuse, `In Review` hold, Tier-2 E2E, `pre-validation-remediation`, and mid-Initiative cleanup | Confirm dependency-aware exact-SHA Tier-1 reuse, holding participating child Epics `In Review` pre-Validation (`completed` + `handed_off`, unarchived), mid-Initiative cleanup of no-longer-needed cross-stage builds/fixtures and Sorage local staging at Stage/Wave boundaries and after remediation rounds (carrying justified retentions with `path`/`reason`/`next consumer`/`end condition`), isolated Tier-2 demo/E2E verification and teardown per `artifact-cleanup.md`, owning-repo remediation via `pre-validation-remediation` Goal + explicit correction grant (zero cross-repo hand-patching by Commander), and post-Tier-2 child Epic Validation + Master closeout. |
| Closeout Initiative dossier retirement and two-step `DIRWS` teardown | After Master's final Initiative acceptance, confirm Commander promotes remaining durable outcomes/`Next Initiative Handoff`/`unverified` carryover, inventories and updates canonical backlinks, preserves the `Completed` row in `initiatives/README.md` with `Canonical Outcomes` replacing `Detail SOT` (preserving monotonic ID non-reuse), deletes `INIT-NNN-<slug>.md` only under Master's explicit deletion grant (preserving declared `legacy-adopt` retention when applicable), removes `<DIRWS>/.podway/` strictly via `$use-podway workspace remove`, and cleans Commander-owned non-`.podway/` runtime files and the empty `<INITIATIVE_ID>/` directory only after `.podway/` removal succeeds and Master approves. |
| Live-re-read `resume` and Podway opt-out | Interrupt and resume an Initiative session; confirm `resume` re-reads live Git commits, per-repo `docs/roadmap/README.md`, and `initiatives/README.md` as sole canonical truth rather than trusting cached runtime state. Confirm explicit Podway opt-out skips creating `~/.aquarium/initiative_podways/` while keeping full orchestration and escalation rules intact. |

## Record and cleanup boundaries

Keep private Job outputs, guest UUIDs, machine-local paths, and raw runtime
directories outside Git. Promote only bounded, reviewed, non-sensitive
observations to [`tests/vm/README.md`](../../README.md), keeping automated
compatibility proofs, installed VM checks, and Master's live functional
verification clearly separated.
