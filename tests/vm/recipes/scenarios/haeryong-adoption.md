# Haeryong and `stack-diagram` installed adoption

This single-host manual suite qualifies Aquarium's optional Haeryong (`v0.1.1`,
headless-only native Apple Silicon macOS archive) and `caru-ini/stack-diagram`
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

- `SHA256SUMS`: official Haeryong `v0.1.1` outer checksum sheet
  (`cdde0e1298c81c35e7a1f6cb25c739eb4fa49ae91b20b0f7a24ea92451f5b5bf`).
- `haeryong-0.1.1-darwin-arm64.tar.gz`: official Haeryong `v0.1.1` headless
  macOS ARM64 archive
  (`5398b5c90b6ba54975ff969b0881195c8b1bf5a237c901e284c5b6ccc20207dd`),
  containing inner `SHA256SUMS`, `compatibility.json`
  (`haeryong-macos-distribution/v1`, declaring `companion_skills: [stack-diagram]`),
  `haeryong`, and `skills/use-haeryong/SKILL.md` (`v1.4.1`, `24,910` B total /
  `24,555` B body advisory,
  `9b5bcbe796ea27fa4f7cfa47b5cf7d99a6b0b5a77b35de2745e6db2f19140da8`).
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
- **Headless local-control auth (`v0.1.1`):** Authenticate the isolated
  profile via `haeryong auth connect --profile <p> --data-dir <d> --client-dir <c> --json`
  (HMAC-signed loopback `POST /local/v1/owner-sessions`, returning
  `connected: true`, `session_id`, `library_id`, `principal_id`, and
  `endpoint` without leaking raw tokens), then verify credential reuse via
  `haeryong auth connect --no-input --profile <p> --data-dir <d> --client-dir <c> --json`.
  Confirm retired `v0.1.0` browser-pairing commands (`auth pairings`,
  `auth approve`, `auth reject`) fail closed with exit `2`.
- **Non-AI draft default:** Verify `haeryong v0.1.1` `status --json` reports
  `provider.enabled: false` with `provider.reason: ai_disabled` and
  `scheduler.available: false` (and `features.drafts: true` when `features` is
  present, or established via `authoring` + `drafts` proof under AI OFF),
  register a smoke project (`projects register`), then exercise local
  `authoring open --project <project_id>` -> write draft (`report.html`) ->
  `authoring submit --input <open.json> --name <title> --document-purpose plan` ->
  `drafts list` -> `authoring release --input <submit.json>`. Never enable internal
  AI, install Codex `0.164.0`, auto-register `manager-mcp`, or claim live
  **Gul** WKWebView UI qualification inside this headless suite.
- **Zero credential/SQLite reads:** Inspect Haeryong only through its JSON CLI
  envelopes (`--json`); never read credential files, tokens, or SQLite DBs.

## Required manual scenarios

| Case | Observe in the held Job |
| --- | --- |
| `archive-and-skill-install` | Verify double-`SHA256SUMS` + `compatibility.json` (`companion_skills: [stack-diagram]`) + ARM64 Mach-O extraction of `haeryong-0.1.1-darwin-arm64.tar.gz`, confirm any `v0.1.0` executable fails closed as `unsupported_version` / `degraded`, install `haeryong` + `use-haeryong` (`v1.4.1`, `data.skill_sha256` match, advisory `exceeds_24000_bytes: true`) and `stack-diagram` (`v0.8.0`, 19 files) into guest roots, and verify Claude `21`-skill `host_skill_links` absolute-symlink and `not_installed` semantics. |
| `global-and-version-inspection` | Run candidate `inspect_global_tools.py` (`.v13`, `--host <selected-host>` plus AGY and Claude layout checks, once per distinct host) and `inspect_versions.py`, verifying Haeryong envelope parsing (`data.binary`, `data.skill_sha256`), `stack-diagram` 19-file + Python/Playwright diagnostics, and report-only external skill size diagnostics (`use-haeryong v1.4.1` `24,555` B body advisory without degradation). |
| `status-runtime-and-repo-setup` | Apply approved `aquarium-status` managed runtime update in the guest, submit scoped `haeryong` and `stack-diagram` setup records against the fixture repository, and run `inspect_tools.py` (`.v29`) with `--host <selected-host> --include-haeryong --haeryong-profile <isolated-profile>`. |
| `headless-daemon-and-pairing` | Initialize an isolated profile, mode-`0700` data/client dirs, and ephemeral port; launch foreground `haeryong daemon run` over SSH; execute HMAC loopback `haeryong auth connect` (`connected: true`, `session_id`, zero raw token leak) and `auth connect --no-input` reuse, and confirm retired `auth pairings`/`approve`/`reject` exit `2`. |
| `local-non-ai-drafts-smoke` | Verify `haeryong v0.1.1` `status --profile <isolated-profile> --data-dir <dir> --client-dir <dir> --json` reports `provider.enabled: false`, `provider.reason: ai_disabled`, and `scheduler.available: false` (plus `features.drafts: true` when `features` is present, or via `authoring` + `drafts` proof under AI OFF); have the selected native agent use `use-haeryong` to run `projects register` -> `authoring open --project <project_id>` -> `authoring submit --input <open.json> --name <title> --document-purpose plan` -> `drafts list` (matching returned `draft.draft_id`) -> `authoring release --input <submit.json>`; pin the native turn and matching `execution.draft_id` under `native-draft-turn`, then stop the foreground daemon cleanly and verify process exit. |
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
