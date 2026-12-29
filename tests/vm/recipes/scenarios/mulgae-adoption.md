# Mulgae v0.1.29 and herdr-zcode v0.2.1 installed adoption

Use the [host runbook](../../../../docs/ops/haepari-vm-verification.md) and one
managed manual Job on the registered UTM macOS guest. The suite measures the
released-to-candidate transition under `TASK-348` (`mulgae v0.1.29` in lockstep
with `TASK-346` `haepari v0.1.2` and `TASK-347` `herdr-zcode v0.2.1`). Master
controls VM power. Keep the original run directory, Job ID and request key on
reconnect.

## Seal the inputs

Select the clean, exact committed Aquarium candidate and provide a private
baseline profile with Aquarium v0.1.24 at
`d51e8035c0634fff6e003d703ab7cb74da6d85bf`, Mulgae v0.1.28 at
`6f2b3d5568e6654f8d734320334d35233eba3e0d`, its actual executable SHA-256
and its complete six-file skill. Supply the physical profile path as
`AQUARIUM_VM_BASELINE_PROFILE`. This suite has its own baseline gate.

Set `AQUARIUM_VM_MULGAE_ADOPTION_INPUT` to a physical absolute directory
outside the repository. Use the release pins in
[the shared payload validator](../mulgae_payload.py). The root consists of:

- `provenance.json` and `mulgae-darwin-arm64.gz` built using native Apple
  Silicon Go ≥1.27.1 and `go install github.com/irootkernel/mulgae@v0.1.29`.
  Capture `go version -m` and use `gzip -n`. The closed provenance contains
  `mulgae_tag`, `mulgae_tag_commit`, `mulgae_module`, `mulgae_module_sum`,
  `go_version` (including its `go` prefix), `platform` (`darwin-arm64`),
  `binary_gzip_sha256`, `binary_sha256`, `binary_size` (raw bytes),
  `mulgae_skill_git_tree`, `mulgae_skill_tree_sha256`, `herdr_zcode_tag`
  and `herdr_zcode_tag_commit`.
- The complete release-tag `skills/use-mulgae/`. It contains `SKILL.md` and
  `references/{authoring,legacy,lifecycle,recovery,verified-reads}.md`.
- The official herdr-zcode v0.2.1 tarball `herdr-zcode-0.2.1.tgz` (`19`-file
  companion manifest, single `core` runtime excluding `tui`) and its official
  `SHA256SUMS`, already fetched under separate download authority.
- Optional `baseline/` carrying the same Go executable, provenance and
  skill layout for v0.1.28. Omit the two herdr-zcode provenance fields from
  its record. Its executable must match the released profile.

Upstream `mulgae v0.1.29` deleted `internal/testsupport/historical/testdata/corpus.json`
and pre-`v7`/`v4` retired-provider readers (`a7f502f1`); the retired `historical/`
corpus input and `materialize-history` phase are no longer part of this suite.

The host stages the official release-tag `use-herdr-zcode` tree from
`~/.agents/skills/use-herdr-zcode` or physical
`AQUARIUM_VM_USE_HERDR_ZCODE_SOURCE`. The tree must contain exactly `SKILL.md`
and `references/herdr-core.md` matching the official `v0.2.1` release-tag
commit (`6e53f3b5f5c3035a5ea89eb7febb54732e01db8d`) bytes.
Checksum metadata stays outside the skill source. Haepari receives all
verified files, subject to the 48 MiB selected input limit. Check the guest's
version before packing. An additional previous binary can exceed this
limit. Pre-align an older guest outside the Job only under separate
authority or use the sealed previous payload when it fits. An upgraded
guest stays upgraded.

## Observe the installation

The initial workload runs `ready` with no installation. It creates the
mode-0700 external custody directory and captures
starting observations. Derive the path from the guest home and actual
Job/lease:

~~~sh
custody="$HOME/.local/state/aquarium-vm/mulgae-adoption/$job_id-$lease_generation"
~~~

Run the phases from the managed `harness` using the saved workload environment
(including the inherited shared `HAEPARI_HOME`, `HAEPARI_LOCK_GRANT`, and
`HAEPARI_PARENT_CONTEXT`) and private `operator-parent-context.json`. Reserve mutable projects under
`fixtures/` and npm cache under `scratch/` before use. Keep pending inputs and
recovery originals under `recovery/` and refusal receipts under `receipts/`.
Never copy host credentials or start a second controller against the shared
installation.

- For an older guest with a sealed baseline, capture its actual starting state
  first, then use `prepare-payload --fixture baseline` and the sealed prior
  Aquarium and skill artifacts for a separately approved forward alignment.
  Use `prepare` to verify the released identities after alignment or when
  the guest was already aligned. If the released basis is missing, `prepare`
  records it as unobserved. Skip installation and complete the partial
  observation. On an already upgraded rerun, record the applicable retained
  state and leave `released-baseline` and `installed-discovery` unobserved.
- Use `prepare-payload --fixture candidate` to verify and materialize the
  new binary in external scratch. Install from its verified path and
  place the complete staged skills from
  `../dependencies/mulgae-adoption/skills/` under applicable approvals.
  Use the sealed `../artifact` for the committed plugin and verify a fresh
  installed session. Preserve unrelated config, routes, registries and
  staged/unstaged sentinels. Use the read-only Git inventory from
  `record-git-sentinel --fixture fixtures/<sentinel>` for a disposable
  project whose state must stay fixed through cleanup.
- In a new installed guest session invoke
  `$aquarium:dev-setup-global --component herdr-zcode`. Record its scoped
  initial diagnosis, proposal, separate approval and readback. Under the
  approved installation, run offline npm from the verified payload directory.
  Use the guest's validated Node ≥20 and npm with ambient startup overrides
  disabled. Reserve the disposable cache before running npm in the foreground:

  ~~~sh
  cat > "$custody/recovery/npm-cache-ownership.json" <<'JSON'
  {"path":"scratch/npm-cache","consumer":null,"source":null,"mutable":true}
  JSON
  /bin/sh tests/vm/recipes/guest_entry.sh --suite mulgae-adoption --phase register-owned \
    --fixture recovery/npm-cache-ownership.json

  (
    cd ../dependencies/mulgae-adoption
    npm install --global --prefix "$HOME/.local" --offline --ignore-scripts \
      --no-audit --no-fund --update-notifier=false \
      --cache "$custody/scratch/npm-cache" ./herdr-zcode-0.2.1.tgz
  )
  ~~~

  The released launcher needs exact nvm Node `26.7.0` or the bundled
  ZCode Desktop runtime for its version check. The Desktop check is
  independent. `hc`, ZCode Desktop ≥4.2.1, Grok CLI ≥2.0.25 (retiring `1.x`)
  and provider accounts are upstream guest preparation. Record each unavailable
  prerequisite and dependent observation as unverified. Missing interactive
  skill observation remains unverified even if the machine-level install
  was verified. Offline failure supplies no registry retry authority.
- Use `candidate` to capture installed CLI/package hashes, approved skill
  bytes and installed plugin identity. The external custody root is
  excluded from protected install state drift. Its own inventory, active
  consumer state, and retained recovery artifacts remain independently
  verified.

## Cases and evidence

Keep original bounded and sanitized observations in external custody. Pass
`--fixture` to the phase as a path relative to this root. For manual
observations, `record-case` reads JSON with `id`, `status`
(`pass|fail|unobserved`), `reason` and `originals` (relative paths to
available evidence files). It stages copies inside the Job. Passing or
failing cases require evidence. Manually unavailable cases remain
`unobserved`. The recipe derives the cleanup case.

- `released-baseline` and `installed-discovery` — capture actual transition,
  exact binaries/skills/plugin, native v27/v9 (plus `version --json`
  `read_schemas`/`errors`), fresh installed skill, long-lived `mulgae mcp`
  restart guidance, and relevant MCP discovery. Distinguish retained-only
  observations.
- `herdr-zcode-installation` — capture the installed global skill and approval
  steps, the checksum, hardened version and Desktop (`>=4.2.1`) receipts,
  single `core` runtime (`tui` excluded), strict skill and offline version
  report (`aquarium-version-report/v1`, 19 rows).
- `retired-provider-migration` — on an authentic disposable Config v5 Codex
  pair, capture `config_provider_identity_invalid` (emitted by `v0.1.29` Go
  config validation; upstream `use-mulgae` prose still mentions legacy
  `config_provider_retired`) and unchanged files. Remove retired
  providers, role routes and obsolete credential/fallback fields from
  shared policy, configure active routes and run
  `mulgae init --refresh-local --output json`. Re-read policy/provenance and
  prove the shared bytes were preserved across refresh and local mode is 0600.
- `provider-prerequisites` — capture `herdr_zcode_missing` and its continuation
  when visible, before installing or with a disposable HOME and safe PATH, plus
  exit-4 `provider_cli_version_below_minimum` / `zcode_application_version_below_minimum`
  on older builds. Record any earlier provider blocker natively. Capture
  installed offline eligibility and explicit missing guest dependencies.
- `native-lock-exclusions` — use provider-free preflight, receipt reads and
  no-change review without controller/grant. A coordinated path with invalid
  grant or unavailable controller refuses without direct provider execution.
  With Haepari `v0.1.2+` advertising `attribution/v1`, verify
  `mulgae-haepari-lock-intent.v4` attribution fields (`send_attribution`,
  optional `context_refs`).
- `native-input` — verify v14 preflight (`selective_recovery: v1` for resume
  preflight) and all five targets, canonical `--project-root` on the seven read
  commands, original requirement owners and exact digests/Git/backend bindings,
  and `--context-ref` / `AQUARIUM_CONTEXT` (do not read `--output aquarium-json`
  into model context). Exercise owner, limits, unsafe input and non-Git
  requirements refusal.
- `native-results` — on disposable mutable Git projects initialized with
  Config v5 pairs, verify atomic `manifest.json` (`run-manifest v7`,
  `composite v4`, `runtime-run-status v5`), `runs list` (`omitted_count` for
  unrecognized pre-`v7`/`v4` or retired-provider run directories), fail-closed
  direct reads/exports for unrecognized legacy directories, and `corrupt`
  protection in `mulgae clean --all --dry-run --output json` (leaving
  `.mulgae/config.yaml` and `.mulgae/local.yaml` preserved).
- `completion-review` — with separately approved account and an isolated
  Haepari `v0.1.2+` controller, observe exact installed
  Task/Epic/standalone/affected remediation paths, native owner/verdict and
  receipt, and trusted `provider_login_required` (exit 4, peer preservation
  when a peer publishes). Retain derived `answer_omitted` unverified, native
  negatives and affected criteria only. Separately selected live heartbeat uses
  v6 (2m cap).
- `failure-recovery` — exercise live selective recovery (`--resume-run` /
  MCP `resume_run_id`) with identical objective bytes on an eligible exact
  partial live Git-backed parent (and verify `resume_objective_mismatch` on
  changed bytes). Preserve extraction-disabled and failed observations,
  original ordinal and pending inputs until settlement. Keep unexercised
  live branches unobserved.
- `consumer-cleanup` — use `register-owned --fixture recovery/<request>.json`
  to create a new disposable path. The JSON contains `path` under
  `fixtures/`, `scratch/` or `providers/`, `source` under `recovery/` or
  null for an empty directory, and `consumer` naming a registered consumer
  or null for synchronous work. Set `mutable: true` with a null source for
  a new mutable project or cache directory. The recipe records the
  directory's creation identity and includes generated descendants in
  cleanup after all consumers exit. Provision a frozen copy for a Git
  sentinel and keep pending requests and native recovery originals under
  `recovery/`. An existing path cannot acquire deletion authority through
  registration.
- Use `register-consumer --fixture recovery/<request>.json` with `name`,
  `session_id`, `run_id`, `invocation_id`, `installation_id`, `lock_id`,
  `request_id`, `grant_id`, `generation` and `pids` from the scoped native
  consumer, together with `controller_pid` for its running isolated Haepari
  daemon. The recipe records that process's start identity at registration.
  For `settle-consumer`, supply `name` and an `originals` map with
  four `{path, sha256}` entries under `recovery/`: Mulgae's native
  `invocation` and `run` status files, its `coordination` lock-intent file
  and the Haepari owner's native `release` envelope. The recipe reads the
  native receipts for matching invocation, run, grant and controller
  identities, terminal process/run state, verified drain and owner release.
  The registered controller must also have exited. Live processes or
  unverifiable receipts block removal and completion. Use
  `preserve-path` for a recovery path that must survive.

Run `stage-evidence` before cleanup, `consumer-cleanup` and
`complete-template` for the final generation. Owned disposable entries are
removed only after settlement and whole-area checks. The clean external
postcondition is `remaining_disposable: []`, including removal of mutable
projects and npm cache, with retained ledger, refusal receipts
and verified recovery material kept under the Job/lease custody root.
An attempted cleanup that is refused remains an original observation.
The native Job directory stages copies and can be deleted by Haepari even
on manual deadline expiry. Pending/recovery originals remain external.

Use the host's `submit-complete` as described in the runbook. It rechecks
the original Job and live guest custody before invoking native completion.
When blocked, keep diagnostics and the recovery location. A transient SSH
failure leaves guest phases immutable and records a host retryable log.
Re-run the same command after reconnect. A settled cleanup refusal may
complete with a truthful non-PASS result. Native collection, its transport
integrity, the suite's consumer cleanup and Master acceptance are distinct.
If the native completion response was lost, the wrapper checks the original
Job. A Job that advanced out of the hold is acknowledged only when its
`manual_completed` event matches the saved request. Expiry and cancellation
retain their nonzero outcomes. At the same awaiting revision, the wrapper
verifies the guest again and replays the saved input bytes. An awaiting
revision or lease change requires a fresh admission before a new fenced
submission.
