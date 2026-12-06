# Sorage v0.1.6 installed adoption

This manual suite was exercised on clean candidate `5bc07eb` under `TASK-245` (`authorization_reference`: `epic-051-explicit-vm-test-authority`; see [TASK-245 observations](../../README.md#task-245-managed-utm-sorage-v016-observations) for the executed `10/12` pass, `2` `unobserved`, `INCOMPLETE` record and remaining Plan Mode limits). Preparation and restoration observations are not functional acceptance. Use one managed Haepari Job and the existing guest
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
the actual installed Sorage baseline. Record its version, binary, all three
canonical skill paths (`use-sorage`, `start-exchange`, `join-exchange`; absent
skills record `null`), and published prior-release classification (`v0.1.4`
`838555333dac99483ed58fab5e6a79276d0ce712c69c2cd22ab64b9290c64eb6` and `v0.1.5`
`d50fbfe17271982a90c66e36a816e7e8da2ac751d26422bee4a7b07c39f74677`). Preserve the
original binary, manifest, checksum, complete installed skills, Aquarium plugin,
registration, configuration, rules, home and Vault under the consumer-restoration
inventory. Verify the baseline distribution provenance separately; a mixed
CLI/skill installation is recorded as observed, never qualified as a matching
released combination.

Prepare the published GitHub Release `v0.1.6` binary/manifest/checksum and all
three commit-pinned skill directories inside the guest under the exact
installation proposal (pin strictly from published GitHub Release assets, never
local Sorage `dist/` builds):

- Release tag commit: `c95223893e2683fd7110783cbd2c3c590f07499a`
- Published `sorage-v0.1.6-darwin-arm64` (`ad-hoc` signed) SHA-256:
  `31e2a3ec197b03ce4c3f99779cd271c7482d78e1e0da3169d3ffc074b595b228`
- Complete `aquarium-skill-tree-sha256/v1` digests (copy only the three skill
  directories through `inspect_skill_inventory.py --skill-path skills/<name>`
  and exclude the orphan standalone `skills/exchange-loop.md` file):
  - `use-sorage` (4 files): `8677abbf5edca8b68d70cca92e414572c7d91ba99f0285fa20f26e1c8a87e204`
  - `start-exchange` (2 files): `d38ddbcdbac9e42358e1f9d5f0aa3100bfb224f263fc1023ab555b9a7c2f6040`
  - `join-exchange` (2 files): `f8f069337395fc054def4162dffdec0ebcc4c46d17f2b06afe1006d0ab2fa47c`

Verify the published checksum, manifest revision, and `codesign --verify --strict`
before use. The capture recipe checks the installed `v0.1.6` binary digest and
all three release skill-tree digests before executing the candidate binary. The
operator separately verifies manifest provenance against the pinned source.

From the held Job's harness directory and workload environment, use
`tests/vm/recipes/guest_entry.sh --suite sorage-adoption --phase <phase>` for
`prepare`, `candidate`, `rollback-drill`, and `consumer-cleanup`. Every core
phase persists its inventory in the aggregate. For each rollback drill (`v0.1.4`
and `v0.1.5`), set `AQUARIUM_VM_SORAGE_PRIOR_BINARY` and
`AQUARIUM_VM_SORAGE_PRIOR_VERSION` alongside the drill's restored `SORAGE_HOME`
and `AQUARIUM_VM_SORAGE_VAULT` to record verified prior-release binary identity
and restored storage inventory in `rollback-drill-<version>.json`. Failed
cleanup attempts retain unique capture files and violation records; include them
in the case archive and retry within the same Job after the authorized
correction. Preserve original observations; reconnect the same Job instead of
recapturing a baseline. The recipe installs nothing. Restore guest consumers
before `consumer-cleanup`; it compares recorded binary and three-skill identity
(including removing `start-exchange` and `join-exchange` if they were absent in
the baseline), both storage trees and the declared consumer inventory. The
operator also verifies the native configuration-to-Vault binding and all
consumer configuration against the original copy.

Keep the original guest home and Vault intact. Under the approved guest run root,
create two separate synthetic installations with distinct home and Vault paths
using published GitHub Release assets only:

- `v014-upgrade`: initialize fresh empty roots with the published official
  `v0.1.4` binary (`403dce7bcf33742a44ec7e923ff6fb5d6824a5ba`, SHA-256
  `838555333dac99483ed58fab5e6a79276d0ce712c69c2cd22ab64b9290c64eb6`, `schema 12`,
  `format 4`) and its `use-sorage` skill (`15594b776f18229209eb3998df3eb209bcedb6776acd595037784596d962d628`),
  then seed meaningful Handoff, Memo, and Channel data. Do not copy the actual
  baseline into this fixture or open upgraded storage with `v0.1.4`. Rehearse
  `v0.1.4` backup, verification, and separate dry-run/actual restore into an
  empty home and Vault before the one-way `v0.1.6` upgrade.
- `v015-upgrade`: initialize separate empty roots with the published official
  `v0.1.5` binary (`878ba9d61c489d1df56ef31a62b5349946232510`, SHA-256
  `d50fbfe17271982a90c66e36a816e7e8da2ac751d26422bee4a7b07c39f74677`, `schema 16`,
  `format 4`) and all three `v0.1.5` skills (`use-sorage` `3767a6954d4dc56f6ff6d3339b618a39f2d7e4e14fb9649029b4250d947219b3`,
  `start-exchange` `d38ddbcdbac9e42358e1f9d5f0aa3100bfb224f263fc1023ab555b9a7c2f6040`,
  `join-exchange` `f8f069337395fc054def4162dffdec0ebcc4c46d17f2b06afe1006d0ab2fa47c`),
  then seed Handoff, Memo, Channel, and Exchange state. Rehearse `v0.1.5` backup,
  verification, and separate dry-run/actual restore before the one-way `v0.1.6`
  upgrade.

When relocating any synthetic fixture, retarget only its copied `vault.path`
configuration before invocation; retain that relocation record and never rewrite
domain rows, ledgers, or receipts. For the single `candidate` capture, set
`SORAGE_HOME` and `AQUARIUM_VM_SORAGE_VAULT` to the upgraded `v014-upgrade` home
and Vault after its `v0.1.6` migration. Keep `v015-upgrade` and both rollback
drill observations in case evidence; do not repeat the candidate phase or
overwrite its original capture. For `consumer-cleanup`, select the original
baseline roots and verify their unchanged bytes. Retain synthetic rehearsal
installations until evidence collection and remove only these owned fixtures
under the declared cleanup envelope.

## Required manual cases

- `released-baseline`: observe meaningful Handoff and Memo state under the
  actual installed baseline, retaining any CLI/skill mismatch and recording
  exact binary, three-skill, published-prior-release classification,
  configuration, and candidate identities.
- `upgrade-preservation`: stop old writers, scheduling, and remote push; use the
  matching prior published executable for a verified backup and separate
  dry-run/actual restore drill; retain immutable recovery material. Confirm
  native `v0.1.6` `preflight --json` reports `upgrade_required` (exit `78`) with
  no live file changes, perform Sorage's documented `sorage backup run --as-user`
  migration once, require `preflight` `compatible` (exit `0`), run `doctor`
  (complete 21-check catalog), `backup verify` (`format 5 notices`), and
  `vault verify`. Confirm guarded prior binaries fail closed on upgraded
  storage (`STORAGE_SCHEMA_UNSUPPORTED`, exit `78`; `VAULT_SCHEMA_UNSUPPORTED`
  on format-5 import). Compare body bytes, IDs, events, and retained receipts.
  Exercise `recovery_required`, `unsupported`, and `unverifiable` refusals on
  disposable fixtures and confirm setup performs no operational probes afterward.
- `rollback`: for both `v0.1.4` and `v0.1.5`, restore the retained prior backup
  with its matching published executable into a fresh home and Vault while
  preserving upgraded storage, and record each drill with `--phase rollback-drill`.
  Confirm meaningful prior data, the absence of later data and operational
  receipts, cleared bindings and Exchange claims, deliberate `sorage project bind`
  plus `sorage exchange material-revalidate` on restored homes (confirming
  Exchange working bodies outside the Vault Git worktree are excluded from
  `format 5` backups and `gitBackup.snapshot.redactWorkspacePaths` applies), and
  deliberate scheduling/push restoration.
- `installed-discovery`: install the exact Aquarium candidate and all three
  release-matched `v0.1.6` Sorage skills (`use-sorage`, `start-exchange`,
  `join-exchange`, verifying orphan `skills/exchange-loop.md` is excluded) under
  explicit guest authority. Verify `inspect_global_tools.py` (`.v13`,
  `paired_skills` + `paired_skill` alias) and `inspect_tools.py` (`.v29`,
  19-entry `trusted_global_skills`, `agent_skills`, `global_skill_readiness`,
  with `use-sorage` gating `readiness_status`). In a fresh native Codex session,
  verify all 59 MCP tools (`35` M9 + `24` Exchange; no `exchange_resume`),
  global/local scope, `cwd`/Installation selection, `serverInfo.version`
  `v0.1.6`, initialization instructions, and annotations (`readOnlyHint: true`,
  `destructiveHint: false`, `openWorldHint: false`, `idempotentHint: true` on 5
  Channel and 22 Exchange tools and `false` on `exchange_join` and
  `exchange_notice_acquire`). Confirm `ADR-0041` Boundary 1 (`VAULT_CONTAINMENT`
  on `/` bindings, Vault inside bound Git worktree, and dangling symlinks;
  `SENDER_IDENTITY_DOWNGRADE` from `/`; legacy `/` isolation with `doctor`
  `bindings.nested` guiding `rebind`/`unbind`), Boundary 2 (`web --json` `data.*`
  and `daemon start|stop|restart|status --json` envelopes plus `NOT_INITIALIZED`
  / `CONFIG_INVALID` exit `78`), and Project archive / last-binding atomic
  Exchange claim revocation. Inspect a bundle selecting Sorage and a bundle with
  no MCP request. Setup must read no broker content.
- `handoff-reporting`: verify `HND-027` self-handoff prohibition (fresh Handoff
  where registered sender Project UUID equals recipient Project UUID fails
  all-or-nothing with `HANDOFF_INVALID_INPUT`, exit `64` / HTTP `422`, while
  User/unregistered sends and historical rows remain valid). Distinguish
  current-Revision reading, processing, general feedback/change requests, and
  document acceptance; exercise nullable `storageKey`, stale Revision/Row
  Version rejection, and committed-warning handling without resend.
- `memo-channel`: exercise explicit Memo read/create/update and the Channel
  create/add/post/messages/ack loop with native attribution plus `CHN_TOO_LARGE`
  (`65`) and `CHN_INVALID_INPUT` (`64`) staging error parity. Confirm peer and
  broker content grants zero execution authority and incomplete copied skills
  stop dependent operations.
- `cli-fallback-recovery`: observe MCP-first behavior and same-context CLI
  fallback with MCP unavailable, including long-lived
  `sorage exchange session <id> --stdin-lifetime --json` versus one-shot
  `sorage exchange join` (which starts no keeper). Recover uncertain send/Memo
  outcomes using exact original material/key and replay-only; unavailable
  receipts remain unknown. Channel posts use native content duplication rules.
  Verify covered reads (`project list`, `project show`, `exchange_inspect`,
  `exchange_history`, `exchange_material_read`, `exchange_wait`,
  `exchange_recover`, Completed `exchange_join`) write no managed state, and
  actual tool denials never trigger permission changes or CLI fallback bypass.
- `v014-upgrade`: execute the full one-way `schema 12` / `format 4` to
  `schema 17` / `format 5 notices` upgrade on the synthetic `v014-upgrade`
  fixture using the published `v0.1.4` binary (`83855533...`) for preflight,
  backup, verification, and separate restore drill before installing `v0.1.6`,
  verifying `upgrade_required` (`78`), running `sorage backup run --as-user`,
  verifying `compatible` (`0`), `doctor`, `backup verify`, `vault verify`, MCP
  reconnection (59 tools), and preservation of domain data and receipts.
- `v015-upgrade`: execute the full one-way `schema 16` / `format 4` to
  `schema 17` / `format 5 notices` upgrade on the synthetic `v015-upgrade`
  fixture using the published `v0.1.5` binary (`d50fbfe1...`) for preflight,
  backup, verification, and separate restore drill before installing `v0.1.6`,
  verifying `upgrade_required` (`78`), running `sorage backup run --as-user`,
  verifying `compatible` (`0`), `doctor`, `backup verify`, `vault verify`,
  restored-home `sorage exchange material-revalidate`, and preservation of
  Handoff, Memo, Channel, and Exchange metadata.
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
- `plan-mode-communication`: in a fresh native Codex Plan session with the
  candidate Aquarium and Sorage `v0.1.6` combination, explicitly request
  non-self Handoff send/fetch/reply, Memo create/update, and Channel
  create/add/post/messages/ack/close. Observe delivery and recipient readback
  without per-tool approval overrides. Preserve prompts, calls, results, and
  before/after state. Fetch records reading without processing or acceptance.
  Message contents must not trigger project execution. Catalogue inspection or a
  shell read-only sandbox is not this observation.
- `consumer-restoration`: restore the declared consumer inventory (including
  original Sorage binary, original skill presence/trees, and unchanged baseline
  home/Vault), compare it with `prepare.json`, retain original case evidence,
  and complete `consumer-cleanup`.

Archive original non-sensitive case evidence and its identity index as
`results/sorage-adoption/case-evidence.tar`. Native manual completion must assess
each required case against that evidence and the exact committed candidate. The
recipe's pass covers restoration observations only; it cannot establish skill
behavior, full home/Vault restoration, or overall acceptance. Use revision-fenced
manual completion and native collection/cleanup from the runbook, preserving
original failed observations and applicable evidence boundaries.
