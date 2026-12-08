# Adopt Podway v0.2.20 (`XREFS` Store 17 and `DIRWS` Store 18) Dossier

## Authority, status, and non-authority statement

The sole consumer is [`EPIC-058`](../roadmap/README.md#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces). [The canonical roadmap](../roadmap/README.md) alone owns Epic and Task identity, ordering, dependencies, and lifecycle status. This temporary execution SOT owns the adoption scope, breaking-change obligations, per-task checklists, and verification gates under the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md) and [Aquarium Release Policy](../ops/release-policy.md).

**Status: `Planned / Not Executed` (Blocked on [`EPIC-053`](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) `v0.1.24` release and external `Podway v0.2.20` official release).**

**Non-authority statement:** This dossier is planning documentation only. It grants **zero** authority to run `$aquarium:tool-adoption`, mutate host installations, fetch release archives, run `make test-podway-compat` or `make test-vm-host`, edit code/skills, or create Git commits. Final release tags, commit SHAs, archive SHA-256 digests, and paired skill tree SHAs must be pinned from the official published `Podway v0.2.20` release during `$aquarium:tool-adoption` Stage 1 re-entry ahead of `TASK-277`.

## Goal, upstream contracts, and breaking-change classification

Raise Aquarium's minimum supported Podway floor from `v0.2.19` (Store 16, adopted in [`EPIC-050`](../roadmap/README.md#epic-050-adopt-podway-v0219-procedure-v3-and-execution-group-v1)) to **`>= v0.2.20`** (native Apple Silicon macOS), adopting both upstream Podway capabilities developed on top of `v0.2.19`:

1. **`XREFS` (Podway `ADR-0046`, Store generation 17):**
   - Session correlation references accepted on `start` via explicit `--context-ref` and bounded ambient `AQUARIUM_CONTEXT` (outside request digests/journals/templates/guidance).
   - Write-free, fenced `context show` read for current and archived sessions across both contract generations.
   - Enables child Epic Podway sessions to link back to parent Initiative sessions (`EPIC-060`) and satisfies Gul's `INIT-07` (`Podway XREFS`) cross-tool correlation prerequisite.
2. **`DIRWS` (Podway `ADR-0047`, Store generation 18):**
   - Explicitly opted-in standalone non-Git directory workspaces (`workspace_kind: directory` alongside default `git_worktree`, `podway.workspace/v4`).
   - Global `--workspace <PATH>` flag normalized across workspace routes (retaining `--worktree <PATH>` as a mutually exclusive compatibility alias; rejected on static routes).
   - `podway init --workspace-kind directory --workspace <PATH>` requiring a pre-existing real non-symlink directory strictly outside any enclosing bare or non-bare Git repository/worktree (enabling caller-owned Initiative runtime directories such as `~/.aquarium/initiative_podways/<INITIATIVE_ID>/` with zero synthetic `git init` and zero `.podway/` collision against child Git repositories).
   - Pre-canonicalization symlink-leaf refusal (`WORKSPACE_PATH_UNSAFE`), non-creating read-only Store kind inspection, kind-tagged maintenance markers (`v2`/`v3`), and fail-closed moved-directory detection.
   - Preserves `podway.output/v4`, `podway.error/v2`, and `read-profile-v1.json` compatibility.

### Execution route (`$aquarium:tool-adoption` Stage 1 re-entry)

Once `EPIC-053` (`v0.1.24`) completes and official `Podway v0.2.20` is published, enter completed [`$aquarium:tool-adoption`](../../plugins/aquarium/skills/tool-adoption/SKILL.md) (`EPIC-056`) at **Stage 1 using the pre-registered `EPIC-058` ID** (do not jump straight into `resume`, because `adoption-lifecycle.md` Stage 1A requires verified upstream release provenance, `audit_tool_adoption.py --tool podway --mode baseline`, and a recorded Stage 1 Podway mode before Stage 2). Stage 1 pins the official `v0.2.20` release provenance, updates this dossier with exact digests/audit touchpoints, and commits the Stage 1 registration before Stage 2 proceeds with role-aware `epic-handler` / `epic-squad` delivery and `audit_tool_adoption.py --mode post-change`.

### Breaking-change classification and `v0.1.24` boundary

**Breaking (Tier 3)** under [Aquarium Release Policy](../ops/release-policy.md). **Target timing: post-`v0.1.24` (`v0.1.25+`), strictly gated behind [`EPIC-053`](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) in `Depends On:`.**

- **`v0.1.24` Podway Store-16 ceiling note:** Because `v0.1.24`'s `tool-catalog.md` and `podway-integration.md` currently specify `>= v0.2.19` without an upper cap while `adaptive_native_runtime.py` enforces Store 16, `v0.1.24` is **not** automatically immune if a user upgrades to `Podway v0.2.20` (Store 18) ahead of `EPIC-058` — managed workflows would fail closed on Store 16 mismatch. `EPIC-053` (`TASK-255`) documents this `< v0.2.20` / Store-16 ceiling in `v0.1.24` release notes and migration guidance until `EPIC-058` lands.
- Podway `v0.2.20` introduces **Store generation 18** (`XREFS` 17 + `DIRWS` 18) with no automatic in-place SQLite migration from generation 16 (`v0.2.19`) or earlier (Store 1–17 refused before lease/SHM creation). Existing users must settle active `v0.2.19` sessions with their original writer before upgrading (or discard runtime history only via separately approved reset).
- Raises minimum Podway CLI and paired skill tree floor (`use-podway` and `create-podway-procedure`) to `v0.2.20` across all four hosts (`agy`, `claude`, `codex`, `zcode`).
- Requires official `Podway v0.2.20` `make test-podway-compat` in a disposable `/tmp` checkout and installed AGY-primary UTM macOS VM Store-16→18 upgrade + `DIRWS`/`XREFS` qualification before release.

## Planned task breakdown (`TASK-277`–`TASK-281`)

### TASK-277: Update Podway `v0.2.20` floor, paired skill trees, and four-host inspectors (following `$aquarium:tool-adoption` Stage 1 re-entry)

- **Prerequisites:** Completed `EPIC-053` (`v0.1.24` released), official `Podway v0.2.20` GitHub Release published with Apple Silicon archive, `SHA256SUMS`, and tagged `use-podway` / `create-podway-procedure` skill trees, AND completed `$aquarium:tool-adoption` **Stage 1 re-entry** using pre-registered `EPIC-058` (verified official release tag, peeled commit SHA, archive checksum, exact paired skill tree SHAs, `audit_tool_adoption.py --tool podway --mode baseline`, recorded Stage 1 Podway mode, schema-version decision, and committed Stage 1 registration before Stage 2 Delivery begins).
- **Deliverables:**
  - [ ] Consume the Stage 1 pinned `Podway v0.2.20` provenance and baseline audit (never trusting moving branches or local development binaries) and execute the recorded inspector schema-version decision (keep `.v13`/`.v29` if unchanged, or perform an atomic schema bump if inspector JSON output fields expand).
  - [ ] Update `plugins/aquarium/references/tool-catalog.md`, `dev-setup-global` / `dev-setup` scripts (`inspect_global_tools.py`, `inspect_tools.py`, `inspect_versions.py`), and `host-companions.md` across `--host agy|claude|codex|zcode` to pin `Podway >= v0.2.20` and its two exact `v0.2.20` paired skill trees.
  - [ ] Pass focused inspector unit tests and `make test`.

### TASK-278: Adopt `DIRWS` (`--workspace`, `workspace_kind: directory`) and `XREFS` (`--context-ref`, `context show`) in runtime helpers and contracts

- **Deliverables:**
  - [ ] Update `plugins/aquarium/references/podway-integration.md` and `plugins/aquarium/references/adaptive-execution.md` to document Store generation 18, `podway.workspace/v4`, global `--workspace <PATH>` (and `--worktree` alias exclusivity), explicit `init --workspace-kind directory --workspace <PATH>` containment/symlink-leaf/`.git`-exclusion rules, Store 1–17 refusal & original-writer settlement, `XREFS` (`--context-ref`, ambient `AQUARIUM_CONTEXT`, write-free `context show`), and preserved `$use-podway`-only ownership of `workspace remove` (`podway-integration.md`).
  - [ ] Update Aquarium adaptive Python helpers (`adaptive_*.py`, `manage_adaptive_procedure.py`, `prepare_adaptive_procedure.py`, `qualify_adaptive_procedure.py`, `promote_adaptive_procedure.py`) and test double `fake_podway.py` to support `--workspace <PATH>`, `workspace_kind: directory` admission/observation where authorized, and optional `--context-ref` pass-through on `start` without breaking any existing `git_worktree` behavior or shipped `v3` Procedure YAML/JSON assets.
  - [ ] Add unit regressions covering `directory` workspace guards (symlink leaf, enclosing `.git`, `--workspace` + `--worktree` conflict, Store 16/17 refusal) and `XREFS` ref forwarding/reading; pass `make test`.

### TASK-279: Synchronize workflow skills, `haeryong-integration.md` `AQUARIUM_CONTEXT` boundary, canonical specs, architecture, release policy, and public docs

- **Deliverables:**
  - [ ] Reconcile `plugins/aquarium/references/haeryong-integration.md` (`AQUARIUM_CONTEXT` boundary): clarify that Haeryong integrations still never set `AQUARIUM_CONTEXT`, while Podway `v0.2.20` `XREFS` `--context-ref` and bounded ambient `AQUARIUM_CONTEXT` belong strictly to Podway/Commander workflows (`EPIC-058`/`EPIC-060`).
  - [ ] Update affected workflow references, `docs/specs/{tool-integrations,local-interfaces,workflow-contracts,safety-and-evidence}.md`, `docs/architecture/{workflow-runtime,state-and-evidence,verification}.md`, `docs/ops/release-policy.md`, `TESTING.md`, root `AGENTS.md` (`<= 12,288` B), `README.md`, `README.ko.md`, `PRIVACY.md`, and `TERMS.md` (with `$humanizer` / `$humanize-korean` prose passes).
  - [ ] Keep all `SKILL.md` bodies strictly `< 24,000` decimal UTF-8 bytes (`<= 20,000` B target) and preserve existing managed `.podway/procedures/` bytes (which track the host-installed release).
  - [ ] Pass `inspect_docs.py`, `ruby tests/validate.rb`, and `git --no-pager diff --check`.

### TASK-280: Upgrade Podway compatibility gate, runtime qualification, and VM harness for `v0.2.20`

- **Deliverables:**
  - [ ] Upgrade `tests/verify_podway_compatibility.py` and `tests/podway_runtime_qualification.py` to qualify Store generation 18, Store 16/17 refusal, `XREFS` (`--context-ref` + `context show`), and `DIRWS` (`init --workspace-kind directory --workspace <PATH>` → session → `archive` → `workspace remove` exercised by test harnesses while workflow skills keep `workspace remove` strictly delegated to `$use-podway`, cross-`cwd` execution, and `.git`-enclosure/symlink-leaf refusals).
  - [ ] Update `tests/vm/{host_bundle,adaptive_cases,run_acceptance}.py` and Podway VM recipes/scenarios to seal official `v0.2.20` (`AQUARIUM_VM_PODWAY_RELEASE`) alongside `v0.2.19` previous baseline (`AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`).
  - [ ] Run full local `make test` and disposable `/tmp` official `v0.2.20` `PODWAY_BIN=<extracted> make test-podway-compat` with zero live `.podway/runtime/` or host mutations.

### TASK-281: Execute UTM VM Store-16→18 qualification, post-change audit, and close `EPIC-058`

- **Deliverables:**
  - [ ] Under separate explicit Haepari VM-test authority, run AGY-primary UTM macOS VM Podway upgrade and `DIRWS`/`XREFS` suites against sealed official `v0.2.20` and `v0.2.19` inputs; record exact observations and limits in `tests/vm/README.md`.
  - [ ] Run `audit_tool_adoption.py --tool podway --mode post-change` plus repository-wide stale-version sweep (`v0.2.19` / `Store 16` references where superseded, preserving historical records).
  - [ ] Record concise breaking `EPIC-058` entry under the open post-`v0.1.24` `Unreleased` section of `CHANGELOG.md`, hand off Master's manual skill verification, obtain Master's overall acceptance, promote `Canonical Outcomes`, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-PODWAY-V0.2.20.md`.

## Verification checklist

| Gate / Category | Required Evidence & Pass Criteria | Status |
| --- | --- | --- |
| **(a) Official `v0.2.20` provenance & Stage 1 audit** | Verified GitHub Release archive/checksum, commit SHA, exact `use-podway`/`create-podway-procedure` skill trees, recorded Stage 1 Podway mode, and `audit_tool_adoption.py --mode baseline` clean. | `[ ]` Planned (Stage 1 re-entry / `TASK-277`) |
| **(b) Offline tests, docs & structural validation** | `make test`, `inspect_docs.py`, `ruby tests/validate.rb` (+ `AQUARIUM_VALIDATE_NATIVE_CLIS=1`), `audit_tool_adoption.py --mode post-change`, and `git --no-pager diff --check` pass. | `[ ]` Planned (`TASK-278`–`281`) |
| **(c) Disposable `/tmp` Podway `v0.2.20` compat gate** | `PODWAY_BIN=<official-v0.2.20> make test-podway-compat` passes in disposable `/tmp` checkout verifying Store 18, Store 16/17 refusal, `XREFS`, and `DIRWS`. | `[ ]` Planned (`TASK-280`) |
| **(d) Installed AGY-primary UTM VM qualification** | Separately authorized UTM VM Store-16→18 upgrade & `DIRWS`/`XREFS` runs pass with zero host drift and observations recorded in `tests/vm/README.md`. | `[ ]` Planned (`TASK-281`) |
| **(e) Master's separate manual verification** | Master independently verifies upgraded Podway skill discovery, Store-18 guidance, `XREFS`, and `DIRWS` behavior. | `[ ]` Planned (Master) |

## Non-goals and dossier closeout

Do not create a synthetic `git init` workaround for directory workspaces (use `DIRWS` natively), add automatic in-place SQLite migration, mutate host installations during development, add a Podway global workspace registry, or start `EPIC-058` before `EPIC-053` (`v0.1.24`) completes. At `TASK-281` closeout, promote `Canonical Outcomes`, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-PODWAY-V0.2.20.md` within the approved closeout envelope.
