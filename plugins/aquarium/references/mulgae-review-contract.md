# Mulgae Review Contract

Use a stable Mulgae release at or above the supported minimum below. The
same-release `$use-mulgae` skill owns native execution, waiting, retention,
cancellation, and recovery.
This contract owns how Aquarium consumes those results in an approved Task or
Epic review and in the explicitly requested standalone report-only entrypoint.
Read [finding-disposition.md](finding-disposition.md) and
[evidence-residency.md](evidence-residency.md) before adjudication or handoff.
Read [review-intent-contract.md](review-intent-contract.md) before dispatch to
select `change` or `completion`, construct the Review Brief, assign criterion
responsibility, and preserve the separate aggregate assessment.

## Scoped review and native result ownership

Apply [review strategies](review-strategy-contract.md) to the existing Brief:
carry the original goal and due criteria, keep native specialist scopes focused,
and aggregate assigned coverage. Preserve configured roles/providers and use
the native artist for UI-related work when applicable. Keep accepted/rejected
finding responses and their reasons in the next authorized root Brief.

Mulgae alone owns generation, storage, publication and retention. Aquarium's
[result handoff](review-result-handoff.md) checks native publication facts and
reads the returned run under its existing verified-read contract. It does not
add exports, private artifact discovery or another producer receipt protocol.

## Delegate Native Execution

Use `$use-mulgae` for asynchronous execution and every native lifecycle decision,
including transport selection, waiting, cancellation, retention, and recovery.
Aquarium supplies the canonical repository, exact complete target, Review Brief
through the native objective input, roles, and approved source-transmission
scope. An owning workflow also supplies its goal revision, review ordinal, and
mode. A standalone invocation includes those values only when the request
provides them as context and never manufactures them. Bind preflight and
execution to those same inputs.

Before preflight, check the selected native transport's objective size, encoding, and line constraints against the complete Review Brief. Follow the same-release paired skill and tool schema; MCP and CLI limits can differ. If one transport cannot carry the Brief, select another eligible native transport within the existing execution and transmission authority, then use identical inputs for its preflight and execution. Remove only redundant wording, never criteria, scope, provenance, or recovery context. If no eligible input can carry the complete Brief, stop with the exact input gap and request a bounded decision. Do not truncate the Brief, split one assessment into undisclosed reviews, invent a file-input flag, or treat an artifact path as transmitted content without a supported native contract.

### Review Brief Focus Clauses, Sanitized Excerpts, and Resume Guard

Mulgae `v0.1.29` enforces a single-line (`\x00`/`\r`/`\n`-free) UTF-8 `validObjective` budget (`<= 4,096` bytes on MCP, `<= 12,000` bytes on CLI) and retired earlier English prose keyword heuristics from `LintObjective` (MCP now accepts objectives starting with `--`, while CLI flag grammar still rejects leading `--`; `live-review/common.v1.txt` continues to restrict `--objective` to narrowing review focus without changing role, evidence, or output rules). Therefore, `mulgae-review` omits prompt meta-instruction overrides, embeds one of the two single-line `<= 500`-byte `LintObjective`-safe focus clauses below, and carries `ordinal 2+` context cleanly through `Previous finding responses` (switching from MCP to eligible CLI via the transport overflow rule above when a complete Brief exceeds the MCP budget, without truncating the Brief):

- **`change` focus clause (449 B):** `Focus (change): check the target diff, Brief authority, and plausible affected callers, contracts, and tests for concrete correctness, concurrency, security, privacy, compatibility, data-integrity, contract-contradiction, or omission defects (report concrete static-uncertainty risks at lower severity); omit style, equivalents, caller-guarded re-checks, unmandated hardening, and mechanism-free speculation; zero findings on sound work is complete.`
- **`completion` focus clause (465 B):** `Focus (completion): verify every applicable criterion against its required observable outcome and direct integration seams, reporting concrete correctness, security, privacy, data-integrity, contract-contradiction, or required-omission gaps (concrete static-uncertainty risks at lower severity); avoid partially_met or findings over style, equivalents, caller-guarded re-checks, or unmandated hardening of unrelated modules; zero findings on sound work is complete.`

When a Mulgae Review Brief includes `Previous finding responses`, keep double-quoted `"..."` excerpt hygiene (stripping or replacing internal `"` and avoiding leading `'`) for clean single-line readability and compatibility with pre-`v0.1.29` parsing.

Never pass `--resume-run` / MCP `resume_run_id` across changed Review Brief bytes (`resume_objective_mismatch`). Updating `Previous finding responses`, target scope, or the focus clause requires a fresh authorized root rather than `--resume-run`.

The seven verified read commands (`runs list`, `status`, `inspect`, `findings`, `read-finding`, `read-report`, `context`) accept canonical `--project-root` (`PATH`-only, exit `2` on aliases, while `review`, `excerpt`, `report`, `export`, and `clean` must run from the canonical root). Up to 14 explicit caller-supplied `--context-ref` / `context_refs` entries (16 total with CLI-only `AQUARIUM_CONTEXT`, never inherited) may be attached when gated (`version --json` `read_schemas` / MCP tool schema) as attribution-only hints. Agents must **never** read `--output aquarium-json` output into model context (it may carry caller-supplied context refs); use `--output json` and MCP instead.

Establish the requested Git worktree independently and obtain its native `project_binding` through CLI `context`. Compare it with an attached server's `get_context` before using MCP. Require `project_binding: v1` and `live_source: v1` on the selected Git transport. Pass the independently obtained binding to preflight and execution with identical target, objective, roles and selectors. Select the capable CLI before starting if the attached server cannot establish that root. A binding mismatch stops execution; never bypass it. Current execution intentionally advertises empty `execution_guard` and `capture_identity` capabilities and accepts no request-digest guard. An explicitly requested non-Git workspace uses the native CLI from its independently established canonical root without an expected Git binding. Its empty project binding is an unguarded native workspace path, not evidence of a guarded Git operation.

Select one native target: `workspace`, `stage`, `head`, `commit`, or `diff`. Workspace reads eligible current files, including non-ignored untracked files; tracked files participate regardless of Git ignore patterns. Stage reads the HEAD-to-index transition and index context. Head reads the whole resolved HEAD tree. Commit reads its first-parent transition, with an empty base for a root commit. Diff preserves direct `..` or merge-base `...` semantics. Resolve committed operands once and never substitute workspace or index bytes for them. Empty transitions retain the native provider-free no-change result. Whole-tree workspace and head reviews need no diff.

Mulgae reads the original project through a neutral reviewer home and native read-only restrictions. It creates no source snapshot or full-source replay archive. Its `source_identity_sha256` identifies selector metadata and resolved Git operands, not source content. Keep workspace/index unchanged from preflight until terminal completion, including work by other agents; Mulgae supplies no atomic view, full-tree fingerprint, lock or drift monitor. Report an observed source change as an evidence gap. Reviewers may read relevant support under the native read plan; target selection and Git ignore are not filesystem read barriers. `.mulgaeignore` has no effect and must not be proposed as an exclusion policy.

For a staged Task, the owning handler records base HEAD, the exact index tree OID and complete staged path inventory immediately before preflight and after terminal completion. Compute the tree with `git write-tree` only under the handler's existing staging authority: it writes tree objects without changing refs or index, and a report-only reviewer must not prepare it. Record the caller observation as `unchanged`, `changed` or `unknown`; changed or unknown blocks claims requiring a stable reviewed candidate. Equal endpoint bindings do not erase an intervening change or prove stable worktree context. Preserve relevant workspace/index state throughout the review.

Carry this content binding into reviewed-to-final comparison alongside the separate native selector identity. The final candidate must equal the reviewed basis plus the exact authorized local-settlement, lifecycle and promoted-evidence deltas allowed by the shared finding-disposition contract.

Retain the exact public preflight `target` and metadata digest for downstream v2 evidence. Match that digest to receipt-bound inspection after completion. Inspection exposes the digest but not the full identity or consistency; the shared evidence contract defines canonical digest recomputation and scope-derived consistency without private artifact reads.

Follow native source admission without weakening it: regular files only, whole-selection rejection of unsupported source symlinks, skipped gitlinks, and data-only local Git configuration admission. A conflicted index rejects stage; an unrelated index conflict does not by itself reject a fixed committed target. Preserve typed native reasons rather than rewriting configuration or substituting another target.

The agent that will select the transport or start the review must first load the
installed `$use-mulgae` skill in its own execution context and follow its
same-release instructions. Naming the skill or loading it only in a coordinator
does not load it for a delegated executor. Already loaded guidance may be reused
while its version, scope, and relevant state remain applicable. If the skill or
a required capability is missing, use the prerequisite and fallback contracts
below; do not reconstruct a Mulgae lifecycle from memory or Aquarium examples.

Aquarium supports this minimum release and later stable `0.1.x` releases that preserve
or advance its machine contracts:

| Mulgae release | Command envelope | Doctor | Review preflight | Provider heartbeat | Configuration |
| --- | --- | --- | --- | --- | --- |
| Stable `>=v0.1.29` within `0.1.x` | `mulgae-command-result.v27` or later | `mulgae-doctor-result.v9` or later | `mulgae-review-preflight.v14` or later | `mulgae-provider-heartbeat-result.v6` or later | Native supported configuration, Config v5 at the minimum |

Reject prereleases and releases below the minimum. SemVer build metadata does
not make an otherwise stable release ineligible. Bound eligibility to `0.1.x`
(reject `0.2.0+` and `1.0.0+`): a later stable `0.1.x` CLI remains eligible when its command, Doctor, and
preflight schemas meet these floors. The heartbeat floor applies to separately
authorized live heartbeat requests. Accept additive fields, reason codes,
and canonical provider family identifiers while preserving the required typed
fields on every reported provider row. Provider membership and order remain
native Doctor authority. A breaking removal of a required field or another
incompatible shape remains an unsupported contract, not a reason to reject a
release number by itself within `0.1.x`.
Doctor v9 still exposes the field named
`config_v3`; consume that native field name without treating it as the project
configuration version.

Global CLI or required paired-skill gaps belong to `$aquarium:dev-setup-global`;
repository configuration and required project MCP gaps belong to
`$aquarium:dev-setup`. Preserve independent CLI, registration, and connected-tool
readiness. A registered server is not proof that this session exposes its tools.
When the paired skill is optional and unavailable, disclose the gap and use the
selected release's native help and documentation for supported execution. If
that authority cannot be established, return the missing prerequisite rather
than reconstructing a lifecycle from Aquarium examples.

Mulgae `v0.1.29` admits routes offline without live LLM turns or credential-root walks (isolating synthetic live probes to `mulgae heartbeat --authorize-live-request` with a `2m` cap; ZCode startup budget is raised to `120s`, at most half an invocation's limit), enforces `herdr-zcode >= 0.2.1` (`19`-file manifest), `ZCode Desktop >= 4.2.1`, and `Grok CLI >= 2.0.25` (exit `4` on below-minimum builds), and sends capability-gated lock attribution (`mulgae-haepari-lock-intent.v4`) when Haepari `v0.1.2+` advertises `attribution/v1`. Restart long-lived `mulgae mcp` servers after upgrading to `v0.1.29`.

New live-provider reviews (`mulgae review`, `run_review`, and `start_review`)
require an existing selected private `HAEPARI_HOME` providing Haepari
`advisory-lock/v1` and a registered capacity-one `mulgae-review` lock resource
whose maximum hold policy covers the admitted native execution and cleanup
budget. The selected `HAEPARI_HOME` (and any intentional inherited
`HAEPARI_LOCK_GRANT`) must reach the actual CLI or attached MCP server process.
Local `--preflight`, receipt-bound inspection (`runs status/show/findings`),
and provider-free no-change reviews require no lock grant or controller contact.
Offline Mulgae Doctor and separate opt-in Haepari setup dimensions keep their
distinct meanings; neither claims live-review lock readiness.

Mulgae alone owns `mulgae-review` lock acquisition, persisted-key replay across
observation timeouts, queued request cancellation and raced-grant release,
in-process renewal, read-only `HAEPARI_LOCK_GRANT` borrower validation and
monitoring, and terminal release after protected provider and extraction work
and verified local drain end (`local_drain_state`). Neither Aquarium nor
`$use-mulgae` adds an outer lock wrapper or second scheduler. When the
controller is unavailable, a borrowed grant is invalid, or renewal/hold is lost,
Mulgae fails the coordinated path without silent direct execution, stops new
provider dispatch, requests native cancellation and drain, and blocks runtime
cleanup with `haepari_local_drain_unverified` whenever local drain is unproven.
Advisory grant expiry does not forcibly terminate surviving work, so overlap
remains possible if work outlives its grant; serialization reduces competing
reviews on the same `HAEPARI_HOME` without eliminating provider rate limits,
containing unknown execution, or policing uncoordinated callers. Keep native
coverage, publication, findings, CI, grant disposition, and cleanup separate.
Partial-role failures preserve accepted role reports in the original run and
release the lock after native termination before waiting for a user decision;
any authorized new full review acquires a fresh FIFO grant without importing
prior role coverage.

A pending invocation represents unfinished work. It establishes neither review
completion nor a durable run ID. Preserve its identity and delegate continuation
and completion waiting to the paired skill. Do not advance a workflow from a
start or cancellation acknowledgement, or infer live state from completed run
inventory. Return terminal run identity and evidence only when the native result
supplies them.

Let one attached Mulgae process manage its native invocation window. Terminal
identities may be discarded for later admissions; `invocation_limit_reached`
means 64 reviews are still running, not that 64 historical invocations exist.

Once the paired skill starts an operation, Aquarium does not add a competing
observation loop. Do not issue recurring status queries, inspect files or
processes for liveness, start another observer while an earlier observer remains
pending, or start another review to produce a progress update. Repeated bounded
host waits on the same deferred handle are not native polling. If an observer
actually times out or fails, let `$use-mulgae` continue or recover the existing
operation under its native contract. A user-requested progress response uses
only the observation that contract permits and leaves the original operation
authoritative. Aquarium defines no polling interval, universal wait duration,
retry quota, or timeout policy.

Before delegating a new root, the Aquarium caller must establish an independent
reason and remaining authority for that exact target. When an owning workflow
supplies a mode, ordinal, and goal revision, bind the root to them. Eligible local
settlement and its permitted verified delta are
explicit negative authorization for another root. Do not replace a pending or
uncertain invocation, reset an ordinal after context restoration, or run a broad
self-audit under another name to make historical Low findings disappear. A
required first review and a confirmation owed by a correction ineligible for local
settlement remain independent reasons to dispatch.

## Automatic completion requirements

For every new `completion` review, prepare native requirements from the original
work unit's criteria and current checkpoint. Task, Epic, validation and standalone completion callers use the same contract. Ordinary `change` review keeps its objective-only
behavior unless requirements were explicitly supplied. The Review Brief still
carries constraints, authority, verification provenance and previous responses.

Assign each due criterion one primary owner from the selected enabled roles using
the existing responsibility map. If a due criterion has no selected owner,
report it as `unverified` and resolve that input gap before dispatch; do not
invent ownership, omit the criterion or add a role without authority.
Retain supporting roles and legitimate
`not-applicable` dispositions separately. Preserve original IDs and sources;
use invocation-local IDs with an explicit source mapping when native ID syntax
requires it. Remediation confirmation submits only invalidated criteria and
retains applicable earlier assessments under the shared intent contract.

Use [the input helper](../skills/mulgae-review/scripts/prepare_requirements.py)
with `prepare --repository <canonical-root>`. Stdin is an object with `roles`
and `criteria`; every criterion has `id`, `source`, `text`, `acceptance_criteria`
and `owner_role`. The caller resolves authority and selected enabled roles first;
the helper does not discover requirements or grant permissions. It returns the
project-relative path, native input digest, original mapping and cleanup identity.
Retain that output in the existing private runtime handoff under the repository's
temporary-file policy. Existing explicit native input may be reused only after
reconciling its complete criteria and owners with the original authority; never
overwrite a supplied file or delete it through this helper.

The caller may create exactly one untracked root-level
`aquarium-review-input-<unique>.json` as dispatch input, even for standalone
report-only completion. This narrow exception covers preparation and cleanup,
not source edits. Observe stronger local file policies and obtain a specific
exception where needed. Aquarium's own repository has Master's approval for
this input exception to its `/tmp` rule. Never stage it or change ignore rules;
workspace selection includes it and the Brief must disclose that fact. Create it
before preflight and keep its bytes and workspace/index stable through terminal
completion. After terminal completion and supported result consumption, pass the original helper output
to `cleanup --repository <same-root>` on stdin. Cleanup refuses replaced or
changed files. Pending or uncertain execution retains its input for recovery.
An authoritatively not-started failure may clean up its owned input. Cleanup
failure remains an explicit owned residue with its exact recovery path.

Use CLI `--requirements PATH` or MCP `requirements_path` with identical path,
roles, target, objective and independent binding in preflight and execution.
Require preflight v14 and `requirements_assessment: v1`; non-Git requirements
execution is unsupported. Preserve native admission limits (100 items, 32 criteria
per item), without truncation, hidden splitting or extra provider calls. Match
preflight's `input_sha256` to the prepared bytes and completed receipt-bound
requirements metadata; an input change leaves the assessment unqualified.

Read requirements independently of findings using the release-matched skill's
requirements pages and content reads. Follow both pagination streams and every
content chunk under the same publication receipt. Retain all selected IDs,
owners, original verdicts, reasons, origins, rationale, evidence and limitations.
A missing item, derived placeholder, historical unavailable support or
`unverified/no_change_target` cannot itself establish fulfillment, including with
zero findings or operational success. Missing/corrupt support fails consumption.

Map native `partially_met` to Aquarium `unmet`, retaining the supported and
missing parts. Preserve all native verdicts; derive `not-applicable` only from
approved authority. Read original role reports as well and reconcile conflicts
under the shared intent contract. Coordinator conclusions retain their
provenance and cannot replace missing provider responsibility coverage.
Check native assessment, coverage, findings, CI, extraction and publication
independently. Do not enable extraction, change routes or retry reviews to
obtain a structured answer. Preserve extraction-disabled and exhausted-allowance
limitations. Existing promoted-evidence schemas remain unchanged; exact input
mapping, digest, publication receipt and detailed assessments stay in native
runtime and existing orchestration handoffs.

### Assess criteria when native answers are omitted

Mulgae v0.1.27 reconciles the initial requirements and extraction output
contracts so accepted role assessments survive extraction as native v3
requirement answers. For new runs at the v0.1.29 minimum and later supported releases, the former
v0.1.26 report-based override for derived `answer_omitted` rows is retired:
consume the receipt-bound native requirement answers directly, and treat any
derived `answer_omitted` row in a new supported run as missing native coverage
(`unverified`) rather than substituting an Aquarium `met` judgment from report
prose. Preserve explicit native `unmet` and `partially_met` gaps and resolve
conflicting provider assessments under the intent contract. Historical v0.1.26
native rows, report provenance, and already-recorded judgments remain preserved
as recorded.

## Reconcile Incomplete Reviews

Delegate uncertain outcomes and publication inspection to the same-release `$use-mulgae` skill. Preserve one pending invocation and await it before terminal inspection. Inspect only the exact returned run; an unknown identity or `run_status_unavailable` remains an operational gap. Runs commit atomically via `manifest.json` (`run-manifest v7`, `composite v4`, `runtime-run-status v5`), replacing earlier `P0/P1/P2` journals and `.mulgae/store/epochs/` files, and do not replay source or complete missing role coverage.

Live selective recovery accepts an exact partial live Git-backed parent via CLI `--resume-run <run_id>` or MCP `resume_run_id` after provider-free preflight (`selective_recovery: v1` in preflight `v14`), identical objective bytes, and explicit authorization, publishing a new live composite bound to source and policy. Legacy child, replay, and compose creation remain retired. Supported `failed_run_recovery`, accepted roles, attempts, manifests, and composite lineage provide inspection evidence only. Unrecognized pre-`v7`/`v4` or retired-provider (`kimi`, `cursor`, `codex`, `agy`) run directories are omitted from `runs list` (`omitted_count`), fail closed on direct reads and exports (earlier `retired_provider_artifact` readers were removed in `v0.1.29`), do not interfere with new `v0.1.29` runs, and stay protected as `corrupt` in `mulgae clean` (`DF-038`). Narrow pre-`v0.1.29` upgrade exception under separate operator approval: preserve `.mulgae/config.yaml` and `.mulgae/local.yaml` and remove legacy `.mulgae/s_*`, `.mulgae/diagnostics`, `.mulgae/store/epochs`, and `.mulgae/store/lineage-edges` manually. Never delete active or supported runtime files manually. See the [Mulgae migration guidance](tool-catalog.md#mulgae).

An authoritatively not-started preflight or prerequisite failure retains the unused review grant and pending ordinal. `resume-current` returns to preflight and first execution on that same route, preserving the selected arrangement and source-transmission scope. Require native evidence that no invocation or run was created; an uncertain start or `review_preparation_failed` cannot use this path. Refresh the Brief, target, affected verification and applicable staged content binding before the new preflight.

A terminal incomplete or failed review does not consume an assessment ordinal. After native work started, `resume-current` can continue its existing invocation or reconcile publication, but cannot create a replacement run. An explicit `new-review-current-route` direction may authorize one fresh root after the previous operation is authoritatively settled. Preserve its evidence, findings, pending ordinal, goal revision and remaining authority; refresh the authorized Brief, target, affected verification and preflight for current source. The new root must cover the full selected reviewer arrangement. Do not merge accepted roles from separate live runs or silently substitute a provider. A standalone report returns the missing authority rather than granting another review.

## Classify Provider Rate Limits and Login Failures

When trusted ZCode authentication signals (`blocked(auth)`, account or keychain
unavailable) block qualification or execution, Mulgae `v0.1.29` reports
`provider_login_required` (exit `4`, MCP non-retryable, heartbeat auth) rather
than exit `2`. When an admitted peer publishes, inspect the committed incomplete
result to preserve verified peer results and report the blocked provider
instances for operator sign-in outside Mulgae. With zero accepted roles,
trusted login takes precedence over a peer rate limit.

When MCP `run_review` or terminal `await_review` returns
`provider_rate_limited`, every selected-role qualification failure was a rate
limit and no higher failure class took precedence. Inspect the exact returned
run once. This diagnostic-only result has no accepted role, failed attempt, or
source replay. Do not use doctor or heartbeat to probe the limit, replay a
role, substitute another provider, or start another root without independent
review authority. The non-retryable mutation result does not mean the provider
condition is permanent. Apply the same rule to a CLI
`provider_qualification_failed` result whose listed reasons are all
`rate_limit`.

A rate limit during provider execution is different. MCP completes with a
successful tool outcome, terminal exit 4, and a `rate_limit` reason; the CLI
reports the attributed `provider_rate_limited` failure. Reconcile the returned
run. When it committed with incomplete coverage, retain that result and require explicit authority for a fresh current-source review. Transport success does not make the review clean.

Treat CLI exit 10 with `review_preparation_failed` as an internal failure after
accepted planning but before a durably recorded run start. Preserve its
diagnostic run identity and closed stage, and diagnose that run instead of
substituting Doctor or starting another review. Preserve
`provider_protocol_event_decode_failed` as a typed malformed-event reason while
allowing additive provider telemetry that does not violate the required
protocol event shape. Provider stdout and stderr may use variable-sized
publication support and must not be rejected merely for exceeding the former
fixed-size boundary.

## Count and Verify Review Evidence

A new round completes only when its exact current-source root has
terminal authoritative status, `coverage_status=complete`,
`publication_status=committed`, and a successful findings query. Count it once
for that root within the current goal revision. Preflight, reads, native internal retry or extraction, and provider-free publication reconciliation add no ordinals. A completed `request_changes` outcome or failing CI consumes the
round but cannot approve the work.

Record the exact new root ID in `review-run-id`, its native source identity, consistency mode and publication receipt in bounded runtime evidence. Completed historical evidence may retain its original root/composite lineage; verify it under the original artifact contract and count it once. Reconstruct ordinals from exact recorded evidence without `latest`, objective inference, or counting the same historical root and composite twice. An unprovable chain stops before provider work. Existing sessions retain their admitted snapshots; changed sources require an authorized compatible successor when the snapshot cannot record the current contract.

Approval also requires passing CI and the owning workflow's completed finding
dispositions. Track `structured_extraction_status` independently; `reports_only`
does not waive coverage, publication, CI, or adjudication requirements. After code or other target changes, an old result cannot establish current review evidence. Use the next authorized assessment kind against the precisely supplied current target; no retired child operation substitutes for its root round.

Mulgae runtime-log v4, run-status v5 (retaining v3/v4 read compatibility where present), and invocation-status v2 remain native
diagnostic contracts owned by the same-release paired skill. Safe public
fingerprints and diagnostic summaries do not establish review completion,
coverage, publication, CI, findings, or approval. Keep raw provider session and
turn identifiers private.

When every effective Medium-or-higher finding and confirmation gap is resolved,
the selected review is operationally complete with passing CI, and its finite local
settlement has verified dispositions, the owning workflow may advance even though the
source Low count is nonzero. Preserve the original target and report that the
review predates any permitted locally verified correction bytes. Do not describe those
bytes as provider-reviewed.

Inspect the exact committed publication through the paired skill's verified
read contract. Preserve its `publication_receipt` across every finding page,
finding detail, role report, and indexed-evidence continuation. Read every page
and complete content chunk needed for the judgment; a summary or first chunk is
not a complete finding or report. A changed receipt, cursor, content digest, or
project binding stops that read. Use the capable CLI from the requested root
when the MCP host does not expose a supported resource. Do not read private
runtime files or write a report merely to obtain verified content.

A live result advertises `source_evidence: v1` and `capture_availability=not_captured`; that expected state is not incomplete coverage. Read excerpts with the inspected `source_identity_sha256` and publication receipt. Historical results retain their target-digest selectors. Neither selector hashes today's worktree. Never fill unavailable retained evidence from current files or promote a metadata identity into a content hash.

For a supported composite, use its retained source findings, receipts, role reports,
and indexed evidence when the native read marks each item available. Its copied
evidence does not depend on continued source-run retention. Unrecognized
pre-`v7`/`v4` or retired-provider composites fail closed on direct reads and
exports, and a composite lacking copied item support reports the evidence gap
and withholds any disposition that requires the missing material. Compare verified retained
evidence with current code and authority before disposition. Report and export
writes retain the paired skill's explicit user-request boundary. Keep raw
provider output and runtime artifacts private under the evidence contract.

For completion review, consume every accepted selected-role Markdown report and
aggregate criterion states under the review-intent contract. A clean finding
query does not establish criterion coverage. Missing, unreadable, conflicting,
or silent role evidence remains an assessment gap without changing Mulgae's
native CI, coverage, publication, extraction, finding, or lifecycle facts.

When a completed Mulgae run (`coverage_status=complete`,
`publication_status=committed`, complete findings and requirements reads) has
zero unresolved `Valid` `Medium+` findings and zero open `Needs confirmation`
items yet blocks progression solely because `ci_decision=fail`
(`backend-check-result=fail`) was triggered by `High+` findings adjudicated in
the verified Ledger as `Invalid` or `Effective priority: Low`, and/or a
completion criterion was marked native `partially_met` (mapped to `unmet`) over
unmandated stylistic or future-hardening preferences while readable target
evidence and due checks satisfy the required outcome, preserve
`backend-check-result=fail` and native criterion rows verbatim without
rewriting them or self-waiving. Standalone `$aquarium:mulgae-review` and direct
`$aquarium:task-review` runs present the separated `Invalid` / downgraded-`Low`
proof (and any disputed `partially_met` row alongside target `path:line` and
check evidence) plus an **Advisory Disputed-CI Note** naming the exact handler
continuation options; embedded workflows route through Master's explicit
decision under
[Disputed Native CI and Verdict Escape Hatch](review-routing-contract.md#disputed-native-ci-and-verdict-escape-hatch).

An owning execution envelope may settle a `local-verified-fix` through the shared finding-disposition contract after this operation is complete and all native admission and CI requirements pass. Preserve the exact root, publication and original criterion assessment. Current completion uses the locally verified composition without calling corrected bytes Mulgae-reviewed. This exception creates no capture, native result, CI pass or hardening-deferral evidence.
