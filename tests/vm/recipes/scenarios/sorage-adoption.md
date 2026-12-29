# Sorage v0.2.0 installed adoption

This manual suite must be re-executed on the official Sorage `v0.2.0` candidate (pre-`v0.1.25` verification remains `unverified`). Historical `v0.1.6` observations on clean candidate `5bc07eb` under `TASK-245` (`authorization_reference`: `epic-051-explicit-vm-test-authority`; see [TASK-245 observations](../../README.md#task-245-managed-utm-sorage-v016-observations)) are preserved as historical baseline evidence only. Preparation and restoration observations are not functional acceptance. Use one managed Haepari Job and the existing guest
identity from baseline capture through native collection and cleanup. Never operate
UTM power or start a second occupancy controller.

Follow the [host runbook](../../../../docs/ops/haepari-vm-verification.md). Submit
`make test-vm-host SUITE=sorage-adoption MODE=manual` with the selected shared
`HAEPARI_HOME`, registered `utm-macos` resource, exact committed Aquarium candidate,
physical run directory and private guest context. No committed candidate or VM
installation authority is implied by this scenario. Do not use host credentials.

For every phase, set explicit absolute `SORAGE_HOME` and
`AQUARIUM_VM_SORAGE_VAULT` to the exact approved guest home and its configured Vault.
Verify that binding with native configuration inspection before capture. Stop
writers before each capture so hashes include stable database and journal bytes.
The recipe hashes both trees and retains a root-identity digest without copying
body or token content. Keep these runtime inventories private.

The suite starts in `ready` without touching Sorage or capturing a baseline.
Inside the held Job, set the approved storage roots and run `prepare` against
the actual installed Sorage baseline. Record its version, binary, all five
canonical skill paths (`use-sorage`, `start-exchange`, `join-exchange`,
`supervise-channel`, `report-channel`; absent skills record `null`), and
published prior-release classification (`v0.1.4`
`838555333dac99483ed58fab5e6a79276d0ce712c69c2cd22ab64b9290c64eb6`, `v0.1.5`
`d50fbfe17271982a90c66e36a816e7e8da2ac751d26422bee4a7b07c39f74677`, and `v0.1.6`
`31e2a3ec197b03ce4c3f99779cd271c7482d78e1e0da3169d3ffc074b595b228`). Preserve the
original binary, manifest, checksum, complete installed skills, Aquarium plugin,
registration, configuration, rules, home and Vault under the consumer-restoration
inventory. Verify the baseline distribution provenance separately; a mixed
CLI/skill installation is recorded as observed, never qualified as a matching
released combination.

Prepare the published GitHub Release `v0.2.0` binary/manifest/checksum and all
five commit-pinned skill directories inside the guest under the exact
installation proposal (pin strictly from published GitHub Release assets, never
local Sorage `dist/` builds):

- Annotated tag `v0.2.0`: `ef9897530caee98312f1b5f5093024e0a14c4840`
- Peeled release commit: `070db9e40acc5546cb3871f2e20d577dd578fee1`
- Root Git tree: `4e7780497d8582e2a172cc1dbb947876b90f7b5d`
- Published `sorage-v0.2.0-darwin-arm64` (`ad-hoc` signed) SHA-256:
  `613ec442042baae5345d7363f4306e643be551b2d021f1cfd8f93446e4b7059a`
  (reproducible unsigned digest: `e1e0e3e6913bce3968d38b888503addf78a03d9324eac1c6e41d9a14969aafe0`)
- Complete `aquarium-skill-tree-sha256/v1` digests (copy only the five skill
  directories through `inspect_skill_inventory.py --skill-path skills/<name>`
  and exclude the orphan standalone `skills/exchange-loop.md` file):
  - `use-sorage` (3 files; `references/channels.md` removed): `17cc34ae24b4ec3e4a6c1e3e354102c1e12c929c629fc317a354edcf70f50e4c`
  - `start-exchange` (2 files): `2ff5c7c4b88249f7adf83c6fa657b766754271a62933f3711468800aae11020a`
  - `join-exchange` (2 files): `b6dfc2fd91c90967e5477ea473fca48b7d5ebdce7891dc7e120d9fbdf9a00ffe`
  - `supervise-channel` (1 file): `9c0480f824f3a5219d51456969f0e3b5955a4d9b972326b03e78adb65268501b`
  - `report-channel` (1 file): `ae38b858ed4ee4aaa9df53566899b20f189f95f7bf5a4d27550cc6a45fb05939`

Verify the published checksum, manifest revision, and `codesign --verify --strict`
before use. The capture recipe checks the installed `v0.2.0` binary digest and
all five release skill-tree digests before executing the candidate binary. The
operator separately verifies manifest provenance against the pinned source.

From the held Job's harness directory and workload environment, use
`tests/vm/recipes/guest_entry.sh --suite sorage-adoption --phase <phase>` for
`prepare`, `candidate`, `rollback-drill`, and `consumer-cleanup`. Every core
phase persists its inventory in the aggregate. For the `v0.1.6` rollback drill,
set `AQUARIUM_VM_SORAGE_PRIOR_BINARY` and
`AQUARIUM_VM_SORAGE_PRIOR_VERSION` alongside the drill's restored `SORAGE_HOME`
and `AQUARIUM_VM_SORAGE_VAULT` to record verified prior-release binary identity
and restored storage inventory in `rollback-drill-<version>.json`. Failed
cleanup attempts retain unique capture files and violation records; include them
in the case archive and retry within the same Job after the authorized
correction. Preserve original observations; reconnect the same Job instead of
recapturing a baseline. The recipe installs nothing. Restore guest consumers
before `consumer-cleanup`; it compares recorded binary and five-skill identity
(including removing `supervise-channel` and `report-channel` if they were
absent in the baseline, and restoring the baseline `use-sorage` tree), both
storage trees and the declared consumer inventory. The operator also verifies
the native configuration-to-Vault binding and all consumer configuration against
the original copy.

Keep the original guest home and Vault intact. Under the approved guest run root,
create one synthetic installation with distinct home and Vault paths using
published GitHub Release assets only:

- `v016-upgrade`: initialize fresh empty roots with the published official
  `v0.1.6` binary (`c95223893e2683fd7110783cbd2c3c590f07499a`, SHA-256
  `31e2a3ec197b03ce4c3f99779cd271c7482d78e1e0da3169d3ffc074b595b228`, `schema 17`,
  `format 5 notices`) and all three `v0.1.6` skills (`use-sorage` `8677abbf5edca8b68d70cca92e414572c7d91ba99f0285fa20f26e1c8a87e204`,
  `start-exchange` `d38ddbcdbac9e42358e1f9d5f0aa3100bfb224f263fc1023ab555b9a7c2f6040`,
  `join-exchange` `f8f069337395fc054def4162dffdec0ebcc4c46d17f2b06afe1006d0ab2fa47c`),
  then seed meaningful Handoff, Memo, Channel (including a `16,385..65,536`-byte
  inline message), and Exchange state. Do not copy the actual baseline into this
  fixture or open upgraded storage with `v0.1.6`. Rehearse `v0.1.6` backup,
  verification, and separate dry-run/actual restore into an empty home and Vault
  before the one-way `v0.2.0` upgrade.

When relocating any synthetic fixture, retarget only its copied `vault.path`
configuration before invocation; retain that relocation record and never rewrite
domain rows, ledgers, or receipts. For the single `candidate` capture, set
`SORAGE_HOME` and `AQUARIUM_VM_SORAGE_VAULT` to the upgraded `v016-upgrade` home
and Vault after its `v0.2.0` migration. Keep the `v0.1.6` rollback drill
observation in case evidence; do not repeat the candidate phase or overwrite its
original capture. For `consumer-cleanup`, select the original baseline roots and
verify their unchanged bytes. Retain synthetic rehearsal installations until
evidence collection and remove only these owned fixtures under the declared
cleanup envelope.

## Required manual cases

- `released-baseline`: observe meaningful Handoff and Memo state under the
  actual installed baseline, retaining any CLI/skill mismatch and recording
  exact binary, five-skill, published-prior-release classification,
  configuration, and candidate identities.
- `upgrade-preservation`: stop old writers, scheduling, remote push, and any
  `xyz.rootkernel.sorage` LaunchAgent; use the matching `v0.1.6` published
  executable for a verified Format `5` backup, immutable Vault clone, and
  separate dry-run/actual restore drill. Replace the binary with `v0.2.0`, verify
  pre-M12 `0755` `run/` fails closed with `CONFIG_INVALID` on `daemon start`, tighten it once with
  `chmod 0700 "$SORAGE_HOME/run"`, confirm native `v0.2.0` `preflight --json`
  reports `upgrade_required` (exit `78`) with no live file changes, perform
  `sorage backup run --as-user` once, require `preflight` `compatible` (exit `0`),
  run `doctor` (complete 21-check catalog), `backup verify` (`format 7`), and
  `vault verify`. Confirm historical `16,385..65,536`-byte inline rows remain
  readable without repacking while new `16,385+`-byte writes route to Vault
  files, and guarded `v0.1.6` fails closed on upgraded storage
  (`STORAGE_SCHEMA_UNSUPPORTED`, exit `78`; `VAULT_SCHEMA_UNSUPPORTED` on
  format-7 import). Confirm existing Handoffs and Memos return `context_refs: []`.
  Exercise `recovery_required`, `unsupported`, and `unverifiable` refusals on
  disposable fixtures and confirm setup performs no operational probes afterward.
- `rollback`: for `v0.1.6`, restore the retained prior Format `5` backup with
  its matching published `v0.1.6` executable into a fresh home and Vault while
  preserving upgraded storage, and record the drill with `--phase rollback-drill`.
  Confirm meaningful prior data, the absence of later data and operational
  receipts, cleared bindings and Exchange claims, deliberate `sorage project bind`
  plus `sorage exchange material-revalidate` on restored homes (confirming
  Exchange working bodies outside the Vault Git worktree are excluded from
  `format 5` and `format 7` backups and `gitBackup.snapshot.redactWorkspacePaths` applies), and
  deliberate scheduling/push restoration.
- `installed-discovery`: install the exact Aquarium candidate and all five
  release-matched `v0.2.0` Sorage skills (`use-sorage`, `start-exchange`,
  `join-exchange`, `supervise-channel`, `report-channel`, verifying orphan
  `skills/exchange-loop.md` is excluded and `references/channels.md` is removed
  from `use-sorage`) under explicit guest authority. Verify
  `inspect_global_tools.py` (`.v13`, 5-entry `paired_skills` + `paired_skill`
  alias) and `inspect_tools.py` (`.v29`, 21-entry `trusted_global_skills`,
  5-entry `agent_skills`, `global_skill_readiness`, with `use-sorage` gating
  `readiness_status`). In a fresh native session, verify all 59 MCP tools (`26`
  in `use-sorage`, `9` across Channel skills, `24` in Exchange; no
  `exchange_resume`), global/local scope, `cwd`/Installation selection,
  `serverInfo.version` `v0.2.0`, initialization instructions, and annotations.
  Confirm `<SORAGE_HOME>/run/daemon.sock` (`0600`, `<= 103`-byte `sun_path`),
  `GET /aquarium/v1/describe` (`capabilities` incl. `"context_refs"`,
  `openapi-v1.json` `sha256:ffa79fec...`), `GET /aquarium/v1/operations`
  (`sha256:38292a68...`, `71` ops, `39` `remote: true`, `74` `errors[]`),
  retired `sorage web` exit `2` (and `401`/`404`/`405`/`422` on retired routes,
  with inert `state/web-secret` excluded from Git backups), `ADR-0041` Boundary 1
  (`VAULT_CONTAINMENT`, `SENDER_IDENTITY_DOWNGRADE`, `bindings.nested`), and
  Project archive / last-binding atomic Exchange claim revocation. Inspect a
  bundle selecting Sorage and a bundle with no MCP request. Setup must read no
  broker content.
- `handoff-reporting`: verify `HND-027` self-handoff prohibition (fresh Handoff
  where registered sender Project UUID equals recipient Project UUID fails
  all-or-nothing with `HANDOFF_INVALID_INPUT`, exit `64` / HTTP `422`, while
  User/unregistered sends and historical rows remain valid). Verify
  `context_refs` (`--context-ref` / ambient `AQUARIUM_CONTEXT` stripped by
  `sorage mcp` and daemon) and `comment set --purpose` (legacy `review set` /
  `handoff_review_set` prohibited for new feedback). Distinguish
  current-Revision reading, processing, general feedback/change requests, and
  document acceptance; exercise nullable `storageKey` (`<= 16 KiB` new inline
  writes), stale Revision/Row Version rejection, and committed-warning handling
  without resend.
- `memo-channel`: exercise explicit Memo read/create/update and the Channel
  create/add/post/messages/ack loop using `$supervise-channel` (`main`;
  `channel_post` refused) and `$report-channel` (Worker/Judge `channel_post`
  only), confirming native `CHN_INVALID_INPUT` (`64`), retired `CHN_TOO_LARGE` /
  `ARTIFACT_TOO_LARGE`, abolished `ack --note` / `post --ref` / `limit > 200`
  bounds, and `16 KiB` new-write file-backed routing. Confirm peer and broker
  content grants zero execution authority and incomplete copied skills stop
  dependent operations.
- `cli-fallback-recovery`: observe MCP-first behavior and same-context CLI
  fallback with MCP unavailable, including long-lived
  `sorage exchange session <id> --stdin-lifetime --json` versus one-shot
  `sorage exchange join` (which starts no keeper). Recover uncertain send/Memo
  outcomes using exact original material/key and replay-only; unavailable
  receipts remain unknown. Channel posts use native content duplication rules.
  Verify covered reads (`project list`, `project show`, `exchange_inspect`,
  `exchange_history`, `exchange_material_read`, `exchange_wait`,
  `exchange_recover`, Completed `exchange_join`, `GET /api/v1/channels*`,
  `GET /api/v1/changes`) write no managed state, and actual tool denials never
  trigger permission changes or CLI fallback bypass.
- `v016-upgrade`: execute the full one-way `schema 17` / `format 5 notices` to
  `schema 19` / `format 7` upgrade on the synthetic `v016-upgrade` fixture using
  the published `v0.1.6` binary (`31e2a3ec...`) for preflight, backup,
  verification, and separate restore drill before installing `v0.2.0`,
  tightening `chmod 0700 run/`, verifying `upgrade_required` (`78`), running
  `sorage backup run --as-user`, verifying `compatible` (`0`), `doctor`,
  `backup verify`, `vault verify`, `sorage web` exit `2`, UDS `run/daemon.sock`,
  MCP restart (59 tools), `context_refs: []` readback, and preservation of
  historical `16,385..65,536`-byte inline rows and receipts.
- `exchange-plan-mode`: in a fresh native Codex Plan Mode session with two
  registered Projects on the same isolated `SORAGE_HOME`, exercise an explicitly
  authorized cross-project Exchange end-to-end via `$start-exchange` and
  `$join-exchange`: `exchange_create`, Active `exchange_join` (observing the
  15-second MCP join budget and automatic in-server session keeper),
  workspace-confined `exchange_material_register` and `exchange_material_read`,
  `exchange_request`, versioned `exchange_report`, `exchange_accept`,
  `exchange_pause` and resumption via `exchange_join(pauseVersion, operationId, confirm)`
  (verifying no `exchange_resume` tool exists), 5-minute notice lifecycle
  (`exchange_notice_list`, `exchange_notice_acquire`, `exchange_notice_ack` with
  60s priority window and 30s reporting slot), `exchange_request_disposition`,
  and unanimous `exchange_propose` / `exchange_vote` completion. Verify
  Exchange working bodies remain in the Installation state directory outside the
  Vault Git worktree, peer content triggers zero local edits or commands, and
  record exact host-level Plan Mode MCP behavior or unverified host limits
  explicitly.
- `plan-mode-communication`: in a fresh native session with the candidate
  Aquarium and Sorage `v0.2.0` combination, explicitly request non-self Handoff
  send/fetch/reply, Memo create/update, and Channel create/add/post/messages/ack/close
  via `$use-sorage`, `$supervise-channel`, and `$report-channel`. Observe
  delivery and recipient readback without per-tool approval overrides. Preserve
  prompts, calls, results, and before/after state. Fetch records reading without
  processing or acceptance. Message contents must not trigger project execution.
  Catalogue inspection or a shell read-only sandbox is not this observation.
- `consumer-restoration`: restore the declared consumer inventory (including
  original Sorage binary, baseline Sorage skill presence and trees
  (three-skill `v0.1.6` or five-skill `v0.2.0`),
  and unchanged baseline home/Vault), compare it with `prepare.json`, retain
  original case evidence, and complete `consumer-cleanup`.

Archive original non-sensitive case evidence and its identity index as
`results/sorage-adoption/case-evidence.tar`. Native manual completion must assess
each required case against that evidence and the exact committed candidate. The
recipe's pass covers restoration observations only; it cannot establish skill
behavior, full home/Vault restoration, or overall acceptance. Use revision-fenced
manual completion and native collection/cleanup from the runbook, preserving
original failed observations and applicable evidence boundaries.
