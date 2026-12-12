# Haeryong and `stack-diagram` installed adoption

This single-host manual suite qualifies Aquarium's optional Haeryong (`v0.1.0`,
native Apple Silicon macOS headless archive) and `caru-ini/stack-diagram`
(`v0.8.0`, 19-file skill tree) adoption in one held Haepari UTM macOS VM Job
over headless SSH.

Follow [guest selection and native evidence](single-host-qualification.md)
for `agy` (default), `claude`, `codex` or `zcode`. The selected Aquarium
agent runs the draft workflow. Haeryong's internal AI stays off. Do not
substitute a different CLI when the guest session cannot authenticate.
The AGY and Claude inspector checks below exercise configuration layouts
and need no additional live AI sessions.

Select `make test-vm-host SUITE=haeryong-adoption MODE=manual` under Master's
explicit VM-test authority (`epic-054-task263-explicit-vm-test-authority`) and
the [host runbook](../../../../docs/ops/haepari-vm-verification.md).
`haeryong-adoption` is excluded from `SUITE=all` and requires a clean exact
candidate checkout, an explicit matching released baseline profile
(`AQUARIUM_VM_BASELINE_PROFILE`), and the host-sealed release input directory
`AQUARIUM_VM_HAERYONG_ADOPTION_INPUT`.

## Sealed host input (`AQUARIUM_VM_HAERYONG_ADOPTION_INPUT`)

Prepare a physical absolute directory on the host containing only the verified
upstream release payloads (without mutating host `~/.agents/skills/`,
`~/.local/bin/`, or `~/Library/LaunchAgents/`):

- `SHA256SUMS`: official Haeryong `v0.1.0` outer checksum sheet
  (`e84b85482c0a55208b0ff4dccd25f560f4c10b4c3745cc26def638a639081108`).
- `haeryong-0.1.0-darwin-arm64.tar.gz`: official Haeryong `v0.1.0` headless
  macOS ARM64 archive
  (`133bdb782e93041b5b9a1a994674806e3794b7156a43f1c3d622cd1f03b761c2`),
  containing inner `SHA256SUMS`, `compatibility.json`
  (`haeryong-macos-distribution/v1`), `haeryong`, and
  `skills/use-haeryong/SKILL.md` (`v1.2.0`,
  `d978260a241dbaa7eea5b4d84ac5d4f9911e5a5db0205fbfac46b72ca859aec6`).
- `skills/stack-diagram/`: exact 19-file `caru-ini/stack-diagram` `v0.8.0` tree.

`host_bundle.py` double-verifies Haeryong outer `SHA256SUMS`, archive bytes,
inner `SHA256SUMS`, `compatibility.json`, and bundled `use-haeryong/SKILL.md`,
and checks exact 19-file membership while recording the
`aquarium-skill-tree-sha256/v1` tree digest for `skills/stack-diagram/` (not
pinned against an external tree hash) as it seals
`dependencies/haeryong-adoption/`.

## SSH-safe execution boundaries

Haepari VM Jobs run over headless SSH without a macOS Aqua GUI login session:

- **Foreground `haeryong daemon run`:** Use an isolated profile name, data
  directory under the Job workspace, and ephemeral localhost port with
  foreground `haeryong daemon run` instead of macOS LaunchAgents. Record the
  graphical-session LaunchAgent boundary explicitly in `tests/vm/README.md`.
- **Headless CLI pairing (`v0.1.0`):** Pair the isolated profile via the
  four-step synchronous flow: (1) first `haeryong auth connect --profile <p> --data-dir <d> --client-dir <c> --json`
  creates the pending pairing and exits `0` with `connected: false`,
  `state: "pending"`, `pairing_id`, `code`, `origin`, and `etag`;
  (2) `haeryong auth pairings --profile <p> --data-dir <d> --json` confirms the
  matching `pairing_id` row (no `code` field); (3) `haeryong auth approve <pairing_id> --profile <p> --data-dir <d> --json`
  reads the exact 4-field JSON intent on stdin using `code` from step (1) plus
  `origin`/`etag` and a fresh `operation_id`:
  `{"code":"...","origin":"...","etag":"...","operation_id":"..."}` (no extra
  keys, no nulls, no duplicates); and (4) second `haeryong auth connect --profile <p> --data-dir <d> --client-dir <c> --json`
  redeems the token, writes `credential.json`, and returns `connected: true`.
- **Non-AI draft default:** Verify `haeryong v0.1.0` `status --json` reports
  `provider.enabled: false` with `provider.reason: ai_disabled` and
  `scheduler.available: false` (and `features.drafts: true` when `features` is
  present, or established via `authoring` + `drafts` proof under AI OFF),
  register a smoke project (`projects register`), then exercise local
  `authoring open --project <project_id>` -> write draft (`report.html`) ->
  `authoring submit --input <open.json> --name <title> --document-purpose plan` ->
  `drafts list` -> `authoring release --input <submit.json>`. Never enable internal
  AI, install Codex `0.164.0`, pair `Haeryong Companion.app`, or claim live
  `v0.1.1+` qualification.
- **Zero credential/SQLite reads:** Inspect Haeryong only through its JSON CLI
  envelopes (`--json`); never read credential files, tokens, or SQLite DBs.

## Required manual scenarios

| Case | Observe in the held Job |
| --- | --- |
| `archive-and-skill-install` | Verify double-`SHA256SUMS` + `compatibility.json` + ARM64 Mach-O extraction of `haeryong-0.1.0-darwin-arm64.tar.gz`, install `haeryong` + `use-haeryong` (`v1.2.0`, `data.skill_sha256` match) and `stack-diagram` (`v0.8.0`, 19 files) into guest roots, and verify Claude `19`-skill absolute-symlink and `not_installed` semantics. |
| `global-and-version-inspection` | Run candidate `inspect_global_tools.py` (`.v13`, `--host <selected-host>` plus AGY and Claude layout checks, once per distinct host) and `inspect_versions.py`, verifying Haeryong envelope parsing (`data.binary`, `data.skill_sha256`), `stack-diagram` 19-file + Python/Playwright diagnostics, and report-only external skill size diagnostics. |
| `status-runtime-and-repo-setup` | Apply approved `aquarium-status` managed runtime update in the guest, submit scoped `haeryong` and `stack-diagram` setup records against the fixture repository, and run `inspect_tools.py` (`.v29`) with `--host <selected-host> --include-haeryong --haeryong-profile <isolated-profile>`. |
| `headless-daemon-and-pairing` | Initialize an isolated profile, mode-`0700` data/client dirs, and ephemeral port; launch foreground `haeryong daemon run` over SSH; execute synchronous `auth connect` (`state: "pending"`, `pairing_id`/`code`) -> `auth pairings` (`pairing_id`) -> `auth approve <pairing_id>` (exact 4-field JSON stdin intent) -> second `auth connect` (`connected: true`). |
| `local-non-ai-drafts-smoke` | Verify `haeryong v0.1.0` `status --profile <isolated-profile> --data-dir <dir> --client-dir <dir> --json` reports `provider.enabled: false`, `provider.reason: ai_disabled`, and `scheduler.available: false` (plus `features.drafts: true` when `features` is present, or via `authoring` + `drafts` proof under AI OFF); have the selected native agent use `use-haeryong` to run `projects register` -> `authoring open --project <project_id>` -> `authoring submit --input <open.json> --name <title> --document-purpose plan` -> `drafts list` (matching returned `draft.draft_id`) -> `authoring release --input <submit.json>`; pin the native turn and matching `execution.draft_id` under `native-draft-turn`, then stop the foreground daemon cleanly and verify process exit. |
| `zero-drift-restoration` | Remove temporary `haeryong` binary, `use-haeryong` / `stack-diagram` guest skills, Claude symlinks, isolated profile/data dir, and candidate plugin/runtime updates; verify exact zero-drift restoration against the baseline inventory. |

For each case, use its
[required observation keys](../../fixtures/haeryong-adoption/cases.json)
and store exact native originals under `results/haeryong-adoption/originals/`.

## Phases

1. `prepare` (automatic): checks the selected CLI, unpacks its sealed package, records the released
   Aquarium baseline, baseline Haeryong/`stack-diagram` surfaces, and seeds
   `fixtures/haeryong-adoption/released`.
2. `released-baseline`: verifies the original baseline capture
   (`originals/released-baseline.json` with check `haeryong-adoption-baseline`).
3. `candidate`: verifies the installed Aquarium candidate and all sealed files
   under `dependencies/haeryong-adoption/`, and seeds
   `fixtures/haeryong-adoption/gen2`.
4. `capture --fixture <case-id>`: freezes each observed case receipt.
5. `stage-evidence`: seals `originals.tar` and `originals.manifest.json`.
6. `consumer-cleanup`: verifies exact zero-drift restoration across Aquarium,
   `~/.local/bin/haeryong`, `~/.agents/skills/`, `$CLAUDE_CONFIG_DIR/skills/`
   (default `~/.claude/skills/`), `~/Library/LaunchAgents/*haeryong*`, and
   `~/Library/Application Support/haeryong` (entry metadata only, zero
   credential/SQLite reads), and emits `consumer-cleanup.json`,
   `inventories.json`, and `result.json`.
