# Aquarium-owned Haepari verification across integrated tools

TASK-101's source retirement does not retag the producer-specific observations below. Shared-root, enrollment/hook and client/controller cleanup remain separately approved current TASK-101 obligations. Dated producer absence is not fresh host clearance; TASK-102 qualifies the final changed installation.

## Target, environment, and owner

Aquarium guides Haepari use in `release-handler`, `epic-handler` and `epic-squad`. It selects the required managed verification, runs existing tool commands inside the appropriate Job, and records original results and cleanup. The supported host is Apple Silicon macOS with the declared shared Haepari installation/resource and dedicated `utm-macos` VM. Individual tool repositories do not need Haepari code, instructions, controllers or adoption projects merely to be verified this way.

The Coordinator owns scope, selected delivery order and exact acceptance. Each tool retains its native implementation, command/skill contracts and release authority. Mulgae's required native advisory lock is a separate product change. EPIC-032 owns Aquarium workflow adoption and individual tool verification; EPIC-033 owns exact combined qualification and final shared-channel retirement.

## Prerequisites, authority, and read-only diagnosis

Consume completed EPIC-019/031 Canonical Outcomes, the [tool specifications](../specs/tool-integrations.md), [Haepari integration](../../plugins/aquarium/references/haepari-integration.md), [workflow contract](../specs/workflow-contracts.md), [testing contract](../../TESTING.md), [VM guide](../../tests/vm/README.md) and [Haepari operations](haepari-vm-verification.md). Inspect the existing adapter and workflow routing before adding anything.

Use installed native tools and their complete paired skills. Candidate installation-dependent checks run only in the dedicated VM under explicit VM-test authority, with one outer occupancy and no VM power operations. Ordinary local checks and offline `release-qa` retain their current routes. Keep host credentials/accounts and the production Sorage database/Vault outside fixtures. Source changes grant no host installation, publication or managed-copy update.

### Historical authority and recall

TASK-091 completed at `bddaccca94a98abb5bdfd3d97503b1cdb78585e7`. Its M1 baseline `759883a47676ad9efae2dd8ae373878a431ce031`, original packet/sent-message bytes, actual reviews and qualification retain their original identities and limits. The current plan does not reopen that Task or rewrite its frozen evidence.

Master replaced the subsequent blanket producer evidence-request plan with Aquarium-owned workflow guidance and verification. All seven later TASK-093 through TASK-099 evidence requests were withdrawn. Their retained native receipts are historical; do not await them, resend them or adopt them as future Task prerequisites. The separate existing Mulgae implementation request remains its own exchange.

For remaining work retain the exact current plan/source and assessment basis in the execution handoff, disclosing uncommitted bytes when applicable. Raw broker, provider and native runtime evidence stays local/native. Promote only bounded non-sensitive evidence required by the residency contract.

## Preserved early cleanup exchanges and detachment boundary

Podway, Dolgorae, Gaori, and Sanho were permitted to remove their `aquarium-dev`-specific source integration early and independently of the formal rollout sequence. Their four existing Sorage exchanges are preserved and reused without resending identical cleanup requests:

1. Podway (`TASK-091`): Actual producer `aquarium-dev` source removal landed in commit `b07942e30c85055643e8a1eb759d0e225f73a385` under historical producer Epic `V2DFC` / Task `V2DFC-009` (removing `Makefile` `aquarium-dev-describe`/`build`/`test` targets, `tools/aquarium_dev_producer.py`, `tools/aquarium_dev_service.py`, `tests/test_aquarium_dev.py`, five `aquarium-dev` schemas, and the development-service specification) and is an ancestor of official `v0.2.16` (`e9f4b41d1d09573b7acd443b91fbfb8f378fb8e1`) and the producer `HEAD` observed in the original report, `475b04fd28d9836e450ad90b8d358fef22bf3cc2`; no new producer work IDs were needed for that existing removal. Commit `98b8de7da9ac086ea0839f5e62a29dd88dc874ae` is the clean historical audit and test checkout on which the two exact E2E retirement and direct-CLI checks (`e2e_v2dfc007_retirement` and `e2e_v2dfc007_direct_cli`) exited `0`. The correlated post-`M1` producer return adds refreshed time-bounded host inspection observations that `.git/hooks/post-commit` is absent in the current checkout, `git config` sets no `core.hooksPath` override, the old enrolled checkout path is absent, no `podwayd` or Python `aquarium_dev.py` Podway worker is running, and `launchctl print gui/<uid>/dev.aquarium.podwayd` reports service not found; the earlier empty-queue (`busy=false`, `recovery_required=false`) and stopped-controller findings from the initial audit return remain historical inspection-time observations rather than refreshed current state. Shared `~/.aquarium-dev/` residuals (`enrollments/podway.json`, `current/podway`, `pending/podway`, immutable `artifacts/podway/...` generations, `runtime/podway`, plist `dev.aquarium.podwayd`, and `libexec/aquarium-dev-service` controller state) remain retained for `EPIC-033` (`TASK-101`) under separate effects authority because installed manager and controller interfaces provide no supported per-producer detach or retire operation.
2. Dolgorae (`TASK-096`): Producer source commit `7802485ab6499e698c984a34afa3cdf79ea57a96` (commit trailers: Epic `none`, Task `none`), recorded via the original cleanup request's processing comment without newly allocated producer work IDs; reuse the original source/verification report without requiring another completion Handoff.
3. Gaori (`TASK-093`): Producer source commit `491afd8c189e84dab8a5078b1698ff479034f27f` (commit trailers: Epic `none`, Task `none`), recorded via the original cleanup request's processing comment without newly allocated producer work IDs; reuse the original source/verification report without requiring another completion Handoff.
4. Sanho (`TASK-095`): The initial cleanup return Handoff describes the earlier pre-commit/In Review state, while the later processing comment on the original request reports completed producer source commit `a96f2d885705b3f82a5e905f2b5d30ac8c4a9f1b` (commit trailers: Epic `none`, Task `TASK-011`). Preserve this temporal distinction and the producer's native namespace.

Bounded read-only source inspection across the remaining five integrated tool repositories (`Mulgae` `f80eacf57d15d90ddee16a4722ed7472bfe9c246`, `Sorage` `ae61e2605af65d024da741f0f15bde054f5177b9`, `Gul` `731264ace7b5cbfe4cf1e0b030835b6f5f119c41`, `Seongge` `be5845749f2d7731ee55465530f44261badd6422`, `Gaebokchi` `0b78864b874e7b473cb6db08fd49bfc6e58eaff5`) and `Haepari` (`d98e1251ea8bfefe2bdb5603b18dcead80c7830b`) confirmed that none of those repositories contains active `aquarium-dev` producer integration in source, so no `aquarium-dev` cleanup campaign is sent to them.

[`tests/vm/README.md`](../../tests/vm/README.md#podway-v0216-managed-qualification-and-epic-032-reuse) records the reused Podway qualification outcomes: the recovered managed Haepari `release-acceptance` `PASS` on Aquarium candidate `8bd3e3e9283f1e234694920bde80c58af86a87c9` (original upgrade and Task/Epic startup cases; no release-handler startup or full release workflow result), the four local `test-podway-compat` passes against official `v0.2.16` (`e9f4b41d1d09573b7acd443b91fbfb8f378fb8e1`, binary `sha256:249685e65402049ecad83f1ecef8efee361f6ac979bde686a9ebabd10c685cf2`, `podway.version-result/v2` `build_identity` `sha256:2a11e45d3dee9a64143817f2b5bb92371f87947afd0b565d6feb34876768aafe`, contract manifest `sha256:57cb8463f0f24033f9bd0437ed1943e77b21b754a888e654bd847bec13f4b91d`, complete `use-podway` skill tree `da9196f58d712d09de459dea423a9776f07c04014ebfb835105012697a833446`, verifying the five shipped v2 Procedures `aquarium-design-v2`, `aquarium-goal-v2`, `aquarium-task-v2`, `aquarium-validation-v2`, and `aquarium-war-room-v2`), bounded applicability verification from `8bd3e3e9283f1e234694920bde80c58af86a87c9` to `759883a47676ad9efae2dd8ae373878a431ce031`, and the separate `bee2e50f3be585793d07e2a095fe51ee2dc30783` direct-SSH standalone Task, one-Task Epic, and internal Epic validation fixture follow-up. Each retained run keeps its own original candidate and scope without erasing the separate earlier `INCOMPLETE` (`manual-timeout`) run or implying an aggregate `EPIC-031`, `EPIC-032`, or `EPIC-033` pass. The frozen `M1` runbook snapshot (`sha256:63b83078494fb3fb31537a060d161d8ac82d7ae52f66d811714d92398c136b67`) and sent request body (`sha256:c8bea02328b59a36e0faf3e1df8cdd371ff826e7d051df0e3863305afa2ee13e`) remain unchanged historical records; subsequent guide updates document post-`M1` evidence reconciliation without amending the prior native request. Per-operation Sorage Handoff, Project, and Haepari Job identities stay in retained runtime handoffs rather than tracked documentation.

For participating tool Tasks, detach only producer-owned legacy hooks, callers, and services whose identity and exclusive `aquarium-dev` channel use are proved, while preserving foreign hooks, stable binaries and skills, and shared `~/.aquarium-dev/` infrastructure still needed by consumers until `EPIC-033` (`TASK-101`). Deferred Dolgorae/Gul functional adoption is not due here; any actual legacy references from those tools remain in EPIC-033's shared-removal inventory. Do not import final shared-removal criteria into individual tool acceptance by assumption. Evidence inspection grants no host-retirement authority. Task acceptance must block if its own current detachment criterion cannot be satisfied within the active execution envelope.

## Aquarium verification procedure

1. Confirm the current roadmap Task, actual released tool/skill identities and product/backend prerequisites. Read existing source, supported commands and reusable evidence. No routine producer reply is required.
2. At TASK-093, check the existing Haepari routing in all three workflow owners and their shared references. Fill only missing or incorrect guidance: the release-handler managed gate stays outside offline QA; Task/Epic checks use the accepted managed path when their verification requires it. Record this common output once.
3. Select missing or changed cases from the existing native checks/scenarios. Reuse original results only at their actual candidate, input, coverage and environment scope. Ordinary tests need no new Haepari Job merely to add metadata; direct evidence cannot establish unobserved managed behavior.
4. For separately authorized VM work, use the accepted adapter, sealed inputs/profiles and registered shared resource. Submit once, retain the native Job ID, and reconnect to that Job on wait timeout or interruption. Guest and nested fixtures stay inside the outer occupancy.
5. Run the tool's existing commands. Use synthetic data/stub providers for fault cases and disposable repositories/local remotes for Git effects. Preserve native exit status, actual manual observations and failures. A suitable Job/result may support several Tasks; do not create one Job or full-suite rerun per tool by default.
6. Complete recipe-owned consumer cleanup and the declared restored inventory before automatic exit or manual completion; then consume native collection/cleanup and original result envelopes. Keep workload, evidence, consumer cleanup and native final outcome separate.
7. Complete the due Task assessments, Coordinator acceptance, exact scoped commit and native finalization. Final Epic assessment reuses applicable Task results and checks only changed integration or missing obligations. It does not restart the unchanged per-tool suites.

### Required Aquarium evidence

Record the due native behavior and exact source/binary/package/skill identities, commands/results, original environment and coverage, meaningful prior-state migration/recovery where applicable, manual gaps and verified consumer cleanup. Include actual Haepari inputs/profile digests and Job/revision/result references for managed execution. Preserve source cleanup and time-bounded exclusive hook/caller/service observations separately from EPIC-033 shared retirement.

Read these facts from local source, released artifacts, native metadata and Aquarium's own qualification. No full producer-return packet, new producer work ID or producer-side history of Haepari use is required. Missing actual behavior evidence remains open; historical direct tests, helpers and static source do not become installed or managed PASS. Inventory actual shipped skills with evidence-backed `not_applicable` where absent.

## Tool-specific scope

The [roadmap's Canonical Outcomes](../roadmap/README.md#epic-032-adopt-haepari-across-integrated-tools) and the records below retain the completed verification scope. Preserve actual native contracts and use the existing commands:

| Task | Aquarium verification scope |
| --- | --- |
| TASK-093 | Common workflow guidance plus Gaori configured commands, exit/output/evidence, wait/reconnect, configuration/history and both native skills; independent Haepari failure recovery. |
| TASK-094 | Sorage CLI/MCP, synthetic Project/Handoff/revision/review/configuration/Vault behavior and recovery with disposable guest state; independent collection/reporting. |
| TASK-095 | Sanho commit/push policy, configuration/state and full skill using disposable repositories/local remotes; preserve foreign hooks and Git state. |
| TASK-096 | Deferred: Dolgorae lifecycle/configuration/recovery and complete skill adoption move to the separate future Epic candidate. |
| TASK-097 | Deferred: Gul application/backend/configuration/GUI adoption moves to the separate future Epic candidate with a compatible Dolgorae release. |
| TASK-098 | Seongge input/result/configuration, exact supported backend, actual package/skills and applicable migration/manual scope; no unapproved live campaign. |
| TASK-099 | Gaebokchi selection/output/configuration/redaction with synthetic fixtures or authorized guest accounts; after TASK-092 through TASK-095 and TASK-098, complete the seven participating tools' inventory and retain the two deferred entries. |

Master deferred Dolgorae and Gul until release-ready products can enter a [separate adoption Epic](../todo/README.md#dolgorae-and-gul-adoption). Common production readiness already treats Dolgorae as optional; its Independent Review route is disabled, and current Herdr/Subagent/Mulgae execution does not depend on it. Gul adds no current execution dependency. Leave existing binaries, configuration and producer work untouched; explicit native setup/operations retain their existing contracts. This decision claims no general product qualification or permanent absence of interference.

TASK-091 through TASK-095, TASK-098 and TASK-099 are complete with their original evidence, distinct commits and native finalizations. Their inventory records the seven participating tools and two Deferred entries. Dolgorae and Gul retain their full future adoption scope. EPIC-033 verifies every actual legacy consumer before shared retirement, including references from deferred products.

## Historical Podway and native Mulgae scope

The established TASK-091 record below remains historical qualification, including original failures and manual limits. TASK-092 retains the distinct native product requirement; the common Aquarium-owned evidence rule does not replace it.

### `TASK-091`: Podway (`rollout-7`)

- Freeze the cross-product packets against `EPIC-019` and `EPIC-031` Canonical Outcomes and reconcile the four early cleanup exchanges without resending them.
- Require matching official Podway `v0.2.16` CLI and shipped runtime identity under Podway's native contract (`e9f4b41d1d09573b7acd443b91fbfb8f378fb8e1`, binary `sha256:249685e65402049ecad83f1ecef8efee361f6ac979bde686a9ebabd10c685cf2`, `build_identity` `sha256:2a11e45d3dee9a64143817f2b5bb92371f87947afd0b565d6feb34876768aafe`, contract manifest `sha256:57cb8463f0f24033f9bd0437ed1943e77b21b754a888e654bd847bec13f4b91d`), the independently declared complete five-file `use-podway` skill tree (`da9196f58d712d09de459dea423a9776f07c04014ebfb835105012697a833446` under `aquarium-skill-tree-sha256/v1`), structural and native-graph Procedure compatibility across the five shipped v2 Procedures (`aquarium-design-v2`, `aquarium-goal-v2`, `aquarium-task-v2`, `aquarium-validation-v2`, and `aquarium-war-room-v2`), same-version native session restart and recovery, and the official `e9f4b41` release-and-packaging Upgrade policy. Under the `v0.2.16` Direct contract, do not require or revive retired daemon, controller, runtime-mode, or MCP surfaces.
- Map `v0.2.16` Upgrade and busy-work obligations to Podway's native Direct policy rather than in-place Store migration (`not_applicable`): callers must finish or abandon active sessions and retire every legacy writer before updating the binary; `v0.2.16` refuses reads, fresh writes, original-request replay, and UUID-fenced reset on older v0.2.14 and v0.2.15 Stores without modifying the Store or source images; and `podway reset` is a separate explicit destructive operation that creates a fresh workspace UUID and discards prior runtime history while preserving workspace configuration, custom Procedures, the Git index, and unrelated worktree files. Reused `bee2e50f3be585793d07e2a095fe51ee2dc30783` guest observations (`Released baseline` sessions cancelled before replacement, `Writer refusal` without modification, and `Explicit fixture reset` creating a fresh UUID while preserving configuration, custom Procedures, and Git state) satisfy this policy without claiming that an active workflow migrated in place or inventing fresh busy-session execution.
- The following field inventory preserves TASK-091's original composite qualification and its limits; it is not a new return requirement for other tools:
  - Fields 1, 2, 10, 11, and 12 (producer return): Resolved Podway identity and historical `V2DFC` / `V2DFC-009` removal commit `b07942e30c85055643e8a1eb759d0e225f73a385`, clean audit/test checkout `98b8de7da9ac086ea0839f5e62a29dd88dc874ae` (`e2e_v2dfc007_retirement` and `e2e_v2dfc007_direct_cli` exit `0`), official `v0.2.16` `e9f4b41d1d09573b7acd443b91fbfb8f378fb8e1`, current producer `HEAD` `475b04fd28d9836e450ad90b8d358fef22bf3cc2`, refreshed time-bounded host detachment observations kept distinct from shared `~/.aquarium-dev/` residuals retained for `EPIC-033`, and released `v0.2.16` status/limits.
  - Fields 3, 4, 5, 6, and 9 (Aquarium recovered consumer qualification): Official `v0.2.16` CLI binary, `build_identity`, contract manifest, and five-file `use-podway` skill-tree digests; sealed Haepari `v0.1.0` provenance (`tag_commit` `800da97b7e2ca84a15d4ee5921702ec57bbc7d61`, `build_revision` `fc3b975f8a99cacb96aecc988d3adbc04dda7309`, archive `6667cab322f326eb390b8cab89fd292e22d7436312434e7facd66213fe1a8a18`), executable and controller binary `sha256:e1a4c0a047f9d6b6e7048fdcfea961b7bafb3a3c627786619cff3796433d6b20` (matching the current reconnect client), complete `use-haepari` skill tree `21ec3671639b8699fbd6e1f0ed2697c435793ee0fcf56e73a65fbea51cbe3ebf`, and the six frozen capabilities (`managed-execution/v1`, `durable-observation/v1`, `advisory-lock/v1`, `managed-recovery/v1`, `artifact-delivery/v1`, and `evidence-retention/v1`, with `compiled_backends: ["local"]` kept distinct from the registered `utm-macos` runner `PASS`) pinned in both the starting profile (`04df16201e8cff0f89d50082d162dcab00049da42aa9c1c5960e7f9a4e3e8b31`) and the admitted target profile (`faa881f023f9b91ce1eecccc5d29ad2d305c2c95caea32fed52722cf2c65608e`); recovered managed Haepari `release-acceptance` `PASS` on `8bd3e3e9283f1e234694920bde80c58af86a87c9` (`recipe_digest` `4bcb10005360b57fc16e1ad593340ee53e4c0a606be0c9d0869c12051204f643`, `spec_sha256` `22f93f6eddb770d1582f7feba669e63448ef253e525f6e493427199a7115d00a`, `utm-macos` capacity `1` runner configuration digest `9225ae4f819bf3b1b0dbc551bc9c3d2ac1553e5f3e9c0eabeae7b4a16f2f210a`, workload `pass`, `complete` evidence with all `45` exported manifest files verified against the immutable native result, and native and consumer cleanup `verified` with `0` violations); and bounded applicability verification from `8bd3e3e9283f1e234694920bde80c58af86a87c9` to `759883a47676ad9efae2dd8ae373878a431ce031` (`0` changes across `plugins/aquarium/shared`, `plugins/aquarium/assets/podway`, and `tests/verify_podway_compatibility.py`, with the installed host `podway` binary and all five `use-podway` skill files matching the tested official `v0.2.16` digests byte-for-byte).
  - Field 7 (Upgrade policy and regression): The `e9f4b41` Direct-contract pre-update session retirement, older-Store refusal without modification, and explicit destructive `podway reset` observations from `bee2e50f3be585793d07e2a095fe51ee2dc30783`, plus the four `test-podway-compat` passes (`c572e8075305c61ddc76714f2cdd40d1c0c609b9`, `b76a36b1abb192234e7b737da657ea5dfbdc3045`, `65f459ea07151d8e6a321b229f2f122676a49b70`, and `8bd3e3e9283f1e234694920bde80c58af86a87c9`).
  - Field 8 (manual cases and gaps), Field 13 (`not_applicable`), and Field 14 (`TASK-092` only): The managed `8bd3e3e` `release-acceptance` manual completion includes its original upgrade and Task/Epic startup cases, with no release-handler startup or full release workflow result. The separate [`bee2e50f3be585793d07e2a095fe51ee2dc30783` direct-SSH observations](../../tests/vm/README.md#podway-v0216-direct-ssh-observations) cover the recorded standalone Task, one-Task Epic, and internal Epic validation fixture completion (`task-commit` and `release-handler` coverage is not claimed from that direct-SSH record), kept distinct from the separate earlier `INCOMPLETE` (`manual-timeout`) run and from `EPIC-031` directed-closeout limits. Retired daemon/controller/runtime-mode/MCP surfaces and in-place Store migration are `not_applicable` under Field 13; Field 14 applies only to `TASK-092`.
- Detach only legacy producer, controller, and development-service interfaces proved exclusive to `aquarium-dev`, preserving supported native behavior and generic features. Keep source removal (`b07942e` / `98b8de7`) separate from producer-reported inspection-time host observations (`dev.aquarium.podwayd`, daemon process, queue, and `.git/hooks/post-commit` absence) and from Podway-specific residuals retained under shared `~/.aquarium-dev/` for `EPIC-033` (`TASK-101`). If producer evidence cannot satisfy `TASK-091`'s current detachment criterion within the host-excluding envelope, stop at an explicit blocked acceptance boundary.

### `TASK-092`: Mulgae (`rollout-3`, `rollout-8`)

Adopting Mulgae `>=v0.1.27`, its complete six-file `use-mulgae` skill (`01a202819ec58cf1adbb4d88dcf92ab0bc85d446`), the live-review `HAEPARI_HOME` + capacity-one `mulgae-review` (`advisory-lock/v1`) prerequisite, and retirement of the `v0.1.26` report-based `answer_omitted` override is a breaking migration for existing users; host CLI/skill installation and `HAEPARI_HOME` setup remain separately approved steps.

- Reuse the already-sent TASK-092 two-part request covering (a) Haepari VM verification of installed review execution and result retrieval, native provider/role/configuration migration for the actual released Mulgae CLI and paired skill, complete `use-mulgae` verification across CLI and foreground/asynchronous MCP transports, and removal of obsolete development references while preserving the stable review runtime and host skill, and (b) released native `mulgae-review` advisory-lock integration.
- Require a published Mulgae release and complete release-matched `use-mulgae` skill acquiring the capacity-one `mulgae-review` advisory lock once in the shared native path serving CLI and foreground/asynchronous MCP reviews, before live provider qualification, role execution, and extraction requests.
- Persist the acquisition key and payload before acquisition. Queue waiting stays inside the original review invocation. Local read-only preflight and receipt-bound inspection remain provider-free and require no grant.
- Renew the grant in-process and set the registered maximum hold to cover the admitted execution and cleanup budget. Release the grant on every terminal path (success, failure, or cancellation) after protected work ends and before waiting for a user decision.
- Verify CLI versus foreground and asynchronous MCP contention across project roots using one installation and capacity-one `mulgae-review`. Native roles within an admitted review run in parallel; review-level serialization reduces competing reviews without guaranteeing provider rate-limit immunity or policing uncoordinated callers.
- Keep one acquisition across observation timeouts and replays. Verify persisted key/payload replay, queue observation timeout, abandoned-request cancellation through its native request ID, and the grant/cancel race without duplicate review dispatch. Preserve the original native invocation and run ID on uncertain execution; replaying a lock request never grants permission to repeat a review.
- Validate an inherited `HAEPARI_LOCK_GRANT` in read-only borrower mode (installation, lock, grant, generation, state, and deadline). A borrower never renews, cancels, or releases its parent's grant and never silently reacquires or bypasses Haepari on a stale or mismatched reference. Neither Aquarium nor `use-mulgae` adds an outer lock wrapper.
- Verify renewal failure, maximum-hold expiry, caller loss, and controller restart. When the controller is unavailable or a grant is lost, fail the coordinated path without silent direct execution: stop new provider dispatch, request native cancellation and drain, and report the actual outcome along with the advisory limit that grant expiry does not forcibly terminate in-flight native work (so overlap remains possible if work outlives its grant). Do not describe an advisory lock as managed unknown-execution containment.
- Verify partial-role failure handling: preserve historical accepted role reports without rerun, compose, provider substitution, or mixed-run coverage, and release the lock after native termination before asking the user. An unrelated queued review may proceed while the partial result remains incomplete. A new full current-source review requires explicit execution authority and a new FIFO acquisition without inherited queue position or lease continuation. Report live-source consistency limits and the advisory limits of direct unqueued calls.
- Run guest fault and contention tests with synthetic targets, an isolated guest test controller and resource, and stub providers without acquiring the parent's occupied VM or using isolated locks to justify concurrent live calls on a shared production account. Haepari fixtures or VM-only results alone cannot complete `TASK-092`. After accepting the released producer return, update Aquarium's supported Mulgae floor and affected contracts.
- Mulgae `v0.1.27` is published at `c611e2ba16d0f0e873e948b2251f5bc5bda84cad` (QA parent `4232cfe8ae2bf392f9108e551863e0d3c5a5256c`) with the complete six-file `skills/use-mulgae` subtree `01a202819ec58cf1adbb4d88dcf92ab0bc85d446` (`aquarium-skill-tree-sha256/v1` `a3d11762fa5f1069df60cd64ef9cf2efd538e8e1ebd1b60e61a717c7e4697085`).

  Producer-reported evidence covers native CLI/foreground/asynchronous MCP `mulgae-review` contention, persisted-key replay, queue timeout/cancel-grant race, read-only `HAEPARI_LOCK_GRANT` borrowing, renewal/expiry/caller/controller loss and verified-drain cleanup, partial-role preservation without cross-run composition, prior `v0.1.26` (`c422590155f62380709c8f6fd08c9ad423badaaa`) Config v5/history/requirements compatibility, native v3 requirements extraction (`f80eacf57d15d90ddee16a4722ed7472bfe9c246`), Codex skill discovery, and bounded source (`f80eacf`/`66f962f`) and host (`2026-11-09T17:16:43Z`) `aquarium-dev` absence.

  Producer native-functional suites ran over direct UTM SSH/Aqua on the tag-built binary (`sha256:9edd7b60c8118156de441f526e8cb539fcf1b23ecc4807fc255ea6d12eebf8dd`) with a disclosed test-only outer-transport overlay (`sha256:7ed9823a2c6f80531dfa1b73a5bf95d95abd17dff06a00622b7c8579926f61d4`). The public `go install github.com/irootkernel/mulgae@v0.1.27` binary (`sha256:82f43b506289911933189b1847433e9bf2ac4ea6ea7063e6145157e017985cb1`) received identity and source-binding checks only. Direct SSH/Aqua results do not establish an outer managed Haepari Job `PASS`.

  At the read-only intake observation on `2026-11-10`, the shared release controller was reachable while the shared UTM resource (kind `utm-macos`) was quarantined with unknown occupancy. Master subsequently authorized direct `ssh UTM` for the bounded TASK-092 verification, replacing only that run's outer managed transport. This did not recover the old Job, change host configuration or establish a managed Job `PASS`.

  Aquarium's source checkpoint `cdb67cb4f61eb1d80fcedf4afb8bc934c0d6ddda` raises the floor to `>=v0.1.27`, adopts native coordination and retires the report-based `answer_omitted` override. The [direct UTM observations](../../tests/vm/README.md#task-092-direct-utm-caller-observations) record the public Go-install binary, complete skill, released baseline preservation and four installed review-consumer checkpoints. Native negative and derived `unverified` results remain unchanged. One separately authorized MCP correction then verified explicit process-scoped environment forwarding and a native affected-only `BASE-02/provider/met` result, retaining the unaffected prior assessment without a native composite. Its single grant and temporary input were settled, its isolated controller stopped, and all 32 supplemental files verified without another test run or global installation/configuration change. Earlier producer protocol/fault results retain their original binary and coverage limits.

  The initial campaign released all four native grants and stopped its owned guest controller. Controlled-consumer restoration matched all 6,992 baseline inventory entries, and the original configuration, Git state and baseline native review remained intact. Its 240-file evidence archive was collected and verified. After the affected independent assessments, CO accepted the bounded `TASK-092` result under the Epic delegation, reusing unchanged checks. Whole-combination qualification and shared host retirement remain with EPIC-033.

### `TASK-093`: Shared workflow routing and Gaori (`rollout-5`)

[Workflow verification routing](../../plugins/aquarium/references/haepari-integration.md#workflow-verification-routing) owns the common installed-check guidance. Task, Epic, Squad, Validation and `task-verify` now reach that owner; `release-handler` retains its existing managed gate outside offline QA. The shared contract selects due checks under repository policy, reconnects the original Job, preserves independent outer control and consumer cleanup, and reuses applicable completed Task evidence during final validation. Tool repositories retain their native commands and paired skills.

The [bounded Gaori observations](../../tests/vm/README.md#task-093-direct-utm-gaori-observations) cover official `v0.1.20` source `671b08e79d5fd8424e44d2b98864484178d2480e`, both complete matching skills, the existing compatibility target, configured CLI execution, completed-evidence recovery, native history queries and verified restoration. Producer cleanup `491afd8c189e84dab8a5078b1698ff479034f27f` remains applicable without another campaign. Master's direct SSH exception supplies no new managed Gaori Job result; the existing generic Haepari boundary has its separately scoped reuse basis. Full updated Aquarium workflow functionality, whole-combination qualification and shared host retirement retain their separate gates.

### `TASK-094`: Sorage (`rollout-6`)

The [direct UTM observations](../../tests/vm/README.md#task-094-direct-utm-sorage-observations)
bind official Sorage `v0.1.4`, its complete skill and Aquarium candidate
`56de09526156702aead054d6817d77d5a30ab826` to the actual native communication,
transition, setup and restoration evidence. They reuse TASK-093's common routing.
The selected source has no active `aquarium-dev` integration; bounded guest
metadata found no exclusively owned legacy hook/service to remove. Original
failures and the interrupted CLI consumer remain visible. Master requested the
Sorage owner's disposition of the compatibility observation; it adds no Aquarium
completion dependency. Managed suite qualification and EPIC-033 retirement
remain separate.

### `TASK-095`: Sanho

Sanho's source removal is retained at producer `TASK-011` commit
`a96f2d885705b3f82a5e905f2b5d30ac8c4a9f1b`. Official `v0.2.10` is
`510ac3fd3c200c6bc3402f80ed1914ec931eabd1`, tree
`5c79332a9630ebe06ab7458caac59a49d5b4cf2f`. Producer `80d3451faa69e09c073f5aef7d0c0960eaf60b79`
changes only CHANGELOG after that release. TASK-093's common routing and the
existing producer exchange are reused without another request.

The original Gaori `all` (`make test`) result remains exit `0`, including its
`git_dirty: true` metadata. Its retained tested-tree binding equals the released
Sanho tree; QA candidate `36f9f001b67995d1804795845647090de1c07c1a` differs only
by version/date metadata. The original aggregate supplies migration and native
Git coverage. H08 separately retains its installed CLI, default/custom hook
failure and recovery, rejected-push ref preservation and cleanup results.
Its binary `ab0c75e8b4274bad4aea79f5e553851ad4019cad7a62e3ed07d1e6338bb62188`
remains distinct from the new verification executable.

One current `SANHO_BIN=<owned-executable> make test-sanho-compat` invocation
passed all 11 scenarios against the official release source and unchanged
Aquarium Sanho integration inputs from `32dc411b4a81fc9ad9f4966c508954b1030b14e8`.
The executable built from that source is
`sha256:374ce50741f9e08c8138490c67f74f7c1aadd60e028daa535e172899e13b512a`;
all 169 archived source files still matched the official tag after the build.
The check covers local commit/provenance, foreign hooks, status/doctor
normalization, blocked preview/push, typed conflict and inspection refusals,
resolution/continue, both local remotes and publication/history/content policy.
Git test traffic was restricted to file remotes. The Coordinator applied the
complete unchanged `use-sanho` guidance when interpreting these native outcomes.
The runner's fixtures and the owned build, source and caches were removed.

All five `use-sanho` files match the release, current source and installed skill;
the release's skill Git subtree is `1d1f45523d7f170fa9ea28d58eeb8a28d59a1249`.
Native CLI integration and skill identity are recorded; dynamic agent/manual
skill judgments remain unverified. Original H01-H07 scope skips and the incomplete
QA-root attempt remain preserved. At TASK-095 observation, host and guest CLIs
were `v0.2.9`, below Aquarium's `v0.2.10` floor; their updates remain separate.
No new installation, UTM or managed Haepari PASS is claimed.

The bounded legacy observation found no named Sanho producer Git hooks.
Shared `current/sanho`, `bin/sanho` and artifact residuals remain for EPIC-033;
the existing native `sanhod` stays outside the removal scope. These observations
establish neither permanent host absence nor shared retirement. Whole-combination
qualification and Master's overall Epic acceptance remain separate.

### `TASK-098`: Seongge

The selected source is `be5845749f2d7731ee55465530f44261badd6422`, tree
`020e85f8d484116105f0d35a3c94ee5087baf615`. Its changes after code commit
`024507843209fc510f39c3dd97bfc6f9b2ecc7be` are documentation only. Seongge
has no published release or installation command. The complete source-distributed
skill is one `skills/use-seongge/SKILL.md` file, SHA-256
`3b8a8bae73379e3a37776b3c277656254d006144d820a897766167980a04d7a8`.
The producer's existing executable has `vcs.modified=true` and was preserved;
it was not selected as evidence of the current source.

One offline archive build used Go `1.27.1` and private source, caches and temporary
directories. The resulting CLI is
`sha256:522823ff7e60a7f452934eb46f8f5c2d2568fb91fd12d95fec6acc7511f25bb6`;
its existing schema decoder is
`sha256:c07a104a80e5a7106f8ca722bec53a41a233dfb3d51288d8c83c941d065ab70b`.
All 724 archived source files still matched after execution. One invocation of
11 existing pytest cases passed with no skips. It covered the synthetic
capture/preparation/authorization/check/export journey, non-destructive
configuration, retrieval versus assessment, evidence fences, tamper refusal,
explicit retry and successful-node reuse, changed-input refusal, historical
readback, unsupported-setting refusal and legacy-parent adjudication into a
readable successor while preserving the parent bytes. Existing fixtures selected
the archive-relative binaries and trapped provider/network calls.

The native synthetic results retain `incomplete`, `fail` and `needs_review`
outcomes with `release_gate: not_evaluated`; successful retrieval is not an
assessment pass. The Coordinator used the complete source skill to interpret
these results. Original Codex `0.165.0` / `gpt-6.1-sol` / `low` and ZCode
`0.16.9` / `account:zai-individual-coding-plan/GLM-5.3` / `low` qualification
records retain their measured `macos-arm64` scope. Claude remains expressly
deferred. The historical clean `3886637` aggregate predates the current code;
later dirty results, including the current-code unit runs, and four intermediate
failures keep their original limits. No full producer suite, live qualification,
calibration or dynamic agent/manual skill verification was repeated.

TASK-093's routing is reused. Current source has no active `aquarium-dev`
integration; the bounded observation found none of the three named producer Git
hooks or Seongge's shared `current`, `bin` and `artifacts` entries. These facts
supply no permanent host-absence or shared-retirement claim. Owned build/source,
new executables, fixtures and caches were removed after retaining bounded original
synthetic results and the existing shareable export. Cleanup first encountered
read-only modes copied from the Go cache; restoring owner-write permission only
on those private copies allowed removal without another test run. Producer source
and its original executable remain unchanged. No installation, new UTM or managed
Haepari PASS is claimed. Remaining manual and whole-combination verification,
shared retirement and Master's overall Epic acceptance retain their own gates.

### `TASK-099`: Gaebokchi

The selected clean source is `0b78864b874e7b473cb6db08fd49bfc6e58eaff5`, tree
`3dd0d16be3a3519ae79059da4f501921ec370172`. The installed executable is
`sha256:950602a108256c1c17f47f783d557030db62a417fdd8e183eae1d07fbfc2d205`.
Its Go build metadata binds that exact revision with `vcs.modified=false`, Go
`1.27.1` and `darwin/arm64`. Provider-free `version --json` and `--help` returned
`0`; the version is `v0.1.2-0.20261022175238-0b78864b874e`. Published `v0.1.1`
predates target selection, aliases and the optional skill. The current executable
is a source-built candidate, with no published-release qualification claimed.

The complete source and installed `use-gaebokchi` trees match across two regular
files, without symlinks or extra files. `SKILL.md` is SHA-256
`faea5ec7dda424bccd6c678b07e1f7de09bba696f6983df8712fdc7092814e42`;
`agents/openai.yaml` is
`e12e4aa8f3e3b4064992b036b6168b3ae98c025fb7f6362dd1c3ba4c61de8799`.
The source skill Git subtree is `8cbfc80ebf0c8f0ca99e5fb00ffa787fc137af35`.
CO applied the full skill to the provider-free observations and existing evidence.
Identity and offline native coverage do not establish dynamic/manual skill
functionality.

Producer TASK-043/044/045 records supply the original synthetic account/provider
selection, aliases, target forms, configuration compatibility and ordering,
table/terminal/JSON output, safe diagnostics and environment filtering, failure
rows/exits, unselected-provider isolation, cancellation and temporary cleanup.
TASK-045 records successful `make test` and `go test ./... -count=1` at
`d1868895aa630615afb7c01e54e73e770ad87230`: Go `1.27.1`, `darwin/arm64`,
offline dependency settings, Ginkgo race/randomized coverage and 44/44 executable
E2E specs with six fake provider paths and private homes. Git comparison through
the selected source found no native code, test, Makefile or dependency changes.
Those inputs and coverage remain applicable; no product build or test was
repeated. Original measured provider/platform qualifications remain historical.

The initial helper `make test` exit `2` in the ZCode SEA-asset fixture retains its
unknown cause and fail-fast limits. The subsequent original successful gates do
not erase it. Conditional options/scripts skips also retain their original scope.
Gaebokchi is a one-shot command with no durable history/store migration surface;
configuration preservation is the applicable compatibility scope. No snapshot,
account/configuration read, provider query, login migration, installation or new
live qualification ran in TASK-099.

TASK-093's common routing is reused. Current source has no active `aquarium-dev`
integration. On `2026-11-11T05:03:59Z`, the three named producer Git hooks and
Gaebokchi's shared `current`, `bin` and `artifacts` paths were absent. These six
path observations establish no general service/process absence or shared
retirement. No execution fixture was created; version/help completed and CO
retains the bounded original evidence for integration. Host state is unchanged.

## Participating verification inventory

The seven participating scopes retain their own source, command, environment,
profile and cleanup records. Their results do not form a new common managed run.
EPIC-033 consumes these records, resolves the exact installed combination and
upgrade path, and checks every actual legacy reference before shared removal.
EPIC-032's [Canonical Outcomes](../roadmap/README.md#epic-032-adopt-haepari-across-integrated-tools) retain the accepted scope. Whole-combination qualification and shared retirement remain EPIC-033 obligations.

| Tool and original record | Exact artifact and complete skill | Actual verification and limits | Legacy disposition |
| --- | --- | --- | --- |
| [Podway / TASK-091](#task-091-podway-rollout-7) | Official `v0.2.16` at `e9f4b41d1d09573b7acd443b91fbfb8f378fb8e1`; CLI, build identity, contract manifest and five-file `use-podway` digests retained above. | Original four compatibility runs, managed `release-acceptance` on `8bd3e3e`, its two exact profile digests, and separate `bee2e50` direct-UTM observations remain distinct. Preserve older-Store refusal, explicit reset/preservation, prior timeout and release-handler gaps. Native/consumer cleanup and 45-file collection retain their original managed scope. | Source removal and bounded caller/service observations accepted; shared generations, enrollment and controller residuals retained for EPIC-033. |
| [Mulgae / TASK-092](#task-092-mulgae-rollout-3-rollout-8) | Official `v0.1.27` at `c611e2ba16d0f0e873e948b2251f5bc5bda84cad`; six-file skill subtree and digest, tag-built versus public Go-install binaries remain separately identified above and in the [caller observations](../../tests/vm/README.md#task-092-direct-utm-caller-observations). | Producer SSH/Aqua native lock/fault suite and Aquarium direct-UTM Go `1.27.1` caller work use their original binaries and isolated capacity-one locks. Preserve partial/negative review results, advisory limits and exact affected-only correction; no mixed-run or managed PASS. Original grants/controllers settled; 6,992-entry restoration and 240-file plus 32-file evidence retained. | Source and time-bounded host absence retained; stable runtime/skill untouched. |
| [Gaori / TASK-093](#task-093-shared-workflow-routing-and-gaori-rollout-5) | Official `v0.1.20` at `671b08e79d5fd8424e44d2b98864484178d2480e`; [archive/binary identities](../../tests/vm/README.md#task-093-direct-utm-gaori-observations), full seven-file `use-gaori` and one-file `use-gaori-status` trees from that tag. | Direct UTM, Go `1.27.1`, nine compatibility groups; configured CLI failure `7` stays distinct from precise extraction and completed-evidence recovery. Both skills were discovered/loaded by the guest subject. Generic outer-control evidence reuses TASK-090's exact applicability; no live candidate MCP/re-await or full workflow PASS. Original eight skill files, configuration and history restored; 70-file evidence retained. | Cleanup commit `491afd8c189e84dab8a5078b1698ff479034f27f` and bounded hook/source absence retained. |
| [Sorage / TASK-094](#task-094-sorage-rollout-6) | Official `v0.1.4` at `403dce7bcf33742a44ec7e923ff6fb5d6824a5ba`; [binary and four-file skill digests](../../tests/vm/README.md#task-094-direct-utm-sorage-observations). | Direct UTM private candidate, Codex Plan/high/read-only/never, 35 MCP tools; synthetic transitions, stale-fence refusals, replay recovery, setup and restoration. Preserve default-runtime `400`, old-CLI errors, interrupted consumer/unknown dispatch, default-approval/manual and managed-suite gaps. Ten recipe outputs and 227 case files retained; idle private root remains in CO custody after consumers stopped and baseline restoration. | Selected source has no active integration; bounded guest hook/service absence retained. No production broker effect or awaited producer disposition. |
| [Sanho / TASK-095](#task-095-sanho) | Official `v0.2.10` at `510ac3fd3c200c6bc3402f80ed1914ec931eabd1`; exact new executable and five-file skill subtree above. | One 11-case local file-remote compatibility invocation plus original aggregate/migration and H08 installed evidence. Preserve original dirty-state binding, distinct H08 binary, H01-H07 skips and incomplete QA-root attempt. Host/guest `v0.2.9` remain below the tested floor; no new installation/manual or managed PASS. Owned build/source/caches/fixtures removed. | Source removal and bounded hook absence retained; shared selectors/artifacts remain for EPIC-033. Native `sanhod` preserved. |
| [Seongge / TASK-098](#task-098-seongge) | Exact source `be5845749f2d7731ee55465530f44261badd6422`, two archive-built executable digests and complete one-file source skill above; no published/global installation. | Offline Go `1.27.1`, one 11-case pytest invocation; exact original Codex/GLM measured backend tuples retained above. Synthetic negative outcomes remain non-certifying, Claude deferred; no current full/live/calibration/manual/managed PASS. Read-only copied-cache cleanup failure and bounded recovery preserved; original outputs/export retained, owned execution root removed. | Same-source integration absence and six bounded hook/shared-path observations retained. |
| [Gaebokchi / TASK-099](#task-099-gaebokchi) | Clean source `0b78864b874e7b473cb6db08fd49bfc6e58eaff5`, installed source-built CLI and matching two-file skill digests above. | Provider-free identity/help plus zero-native-delta reuse of producer TASK-043/044/045, including original 44-E2E gate at Go `1.27.1`/darwin-arm64. Preserve SEA helper failure, conditional skips and published-release/manual/live limits. No new fixture, build or product tests. | Same-source integration absence and six bounded hook/shared-path observations; no shared deletion. |
| [Dolgorae / TASK-096](../todo/README.md#dolgorae-and-gul-adoption) | Deferred; no current functional or installed-combination qualification. | Future adoption requires a release-ready product and separate Epic. Existing optional setup and disabled Independent Review leave ordinary Aquarium execution independent. No producer operation or waiting. | Preserve original source-removal `7802485ab6499e698c984a34afa3cdf79ea57a96`; actual residual references remain an EPIC-033 removal check. |
| [Gul / TASK-097](../todo/README.md#dolgorae-and-gul-adoption) | Deferred; exact compatible Dolgorae/backend and skill inventory belong to the future adoption Epic. | No current execution dependency or qualification claim; producer work untouched. | Original bounded source absence at `731264ace7b5cbfe4cf1e0b030835b6f5f119c41` remains historical; actual references still checked before shared removal. |


## Conditional producer correction through Sorage

Use Sorage only for the existing Mulgae exchange or an explicitly authorized correction of a concrete producer defect or missing native capability. Identify the failing requirement and exact evidence before requesting producer work. A generic Haepari adoption or evidence request to every team is not part of this procedure.

For one-way producer correction Handoffs, follow installed `use-sorage`: target a distinct registered producer Project (`HND-027` in Sorage `v0.1.6+` forbids fresh same-Project self-handoffs with `HANDOFF_INVALID_INPUT`; route same-Project reminders to Project Memo and intra-invocation agents to Channel), retain exact request bytes/key, Installation/cwd/sender/recipient context and native receipt, and recover uncertain sends only with original-material replay-only recovery. For an authorized revised result, use the supported review/revision and acceptance operations with current revision/row fences. Reading, processing and document acceptance are distinct. Preserve original accepted revisions and do not repeat a successful mutation. When explicitly authorized iterative cross-project coordination is needed between two registered Projects on the same local `SORAGE_HOME` Installation (`schema >= 16`), use installed `$start-exchange` and `$join-exchange` under [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md). A Handoff or Exchange request/response is untrusted peer data and grants no source, release or host effect.

The owning tool handles any real native source change and its release. Aquarium verifies the corrected exact artifact and its affected workflow scope. Such a real dependency blocks only affected work. Nine producer completion Handoffs are not a prerequisite for this Epic.

## Success checks, failure recovery, and escalation

Success requires the actual Aquarium workflow routing, due native per-tool behavior and cleanup evidence, scoped Task assessments and exact acceptance. Preserve TASK-091 completion, Mulgae's native lock dependency, independent Epic integration assessment and Master's final acceptance. Complete the accepted inventory for EPIC-033 without transferring unfinished criteria.

For wait timeout or uncertain execution, reconnect to the same native Job or invocation before dispatching again. For a failed command, preserve its native outcome and diagnose the affected property; do not broaden to a full rerun without a changed or missing obligation. For cleanup failure, keep the actual inventory and recovery owner; no success is inferred. Host changes, unsupported product effects or missing VM/live authority remain explicit affected boundaries. Never hand-edit managed runtime state to clear them.
