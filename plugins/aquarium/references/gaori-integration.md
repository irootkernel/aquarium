# Gaori Integration

Use the supported Gaori release and matching `$use-gaori` skill from
[tool-catalog.md](tool-catalog.md). The paired skill owns asynchronous execution,
waiting, cancellation, transport fallback, retention, and recovery. Aquarium owns
which check is required, its authorization, and how its result supports the
current task. Follow [evidence-residency.md](evidence-residency.md) for handoffs.

## Select and Delegate a Check

Resolve the exact command from repository authority and the current verification
requirements. Pass its configured command ID or authorized argv, canonical
repository root, required environment values, selected config and output-directory
overrides, parser and tags, and applicable timeout to `$use-gaori`. Parser mapping belongs
to `test-setup`; neither a parser nor Gaori chooses a test gate. Preserve existing
user-run evidence when the owning workflow accepts it for the exact target.

The agent that will select the transport or start the check must first load the
installed `$use-gaori` skill in its own execution context and follow the
applicable release-matched instructions. Naming the skill or loading it only in
a coordinator does not load it for a delegated executor. Already loaded guidance
may be reused while its version, scope, and relevant state remain applicable.
If the skill or a required capability is missing, use the prerequisite and
fallback routing below; do not reconstruct Gaori lifecycle behavior from memory.

Before requesting a new execution, preserve any already-started invocation and
its command scope. Let the paired skill continue that execution and own both
execution and completion waiting. Only a native terminal result establishes
completion; a pending invocation, observer timeout, or cancellation
acknowledgement leaves the outcome open. Completed run inventory identifies
durable evidence, not a live invocation that can be reattached. Keep invocation
identity separate from the returned command and artifact identities.

Once the paired skill starts an operation, Aquarium preserves its invocation or
process identity and does not add a competing observation loop. Do not issue
recurring native status queries, inspect files or processes for liveness, start
another observer while an earlier observer remains pending, or restart work to
produce a progress update. Repeated bounded host waits on the same deferred
handle are not native polling. If an observer actually ends, let `$use-gaori`
apply its supported re-await, revision-wait, recovery, or fallback behavior to
the existing operation. A user-requested progress observation uses only the
one-off native observation allowed by the paired skill and leaves the original
operation authoritative. Aquarium defines no polling interval, universal wait
duration, retry quota, or timeout policy.

CLI availability, connected MCP capability, and registration are independent.
Use the paired skill's transport requirements; do not require unrelated tools or
a PATH CLI for a usable MCP execution. A required global CLI or paired-skill gap
routes to `$aquarium:dev-setup-global`; a required project MCP or repository
configuration gap routes to `$aquarium:dev-setup`. On repositories enrolled in
`aquarium-test-contract/v2`, outer-layer `$use-gaori` execution is mandatory
(fail closed and route missing `$use-gaori` to `$aquarium:dev-setup-global`
except `irootkernel/gaori` self-bootstrap or explicit per-run Master
authorization); `Makefile` recipes never invoke `gaori`. Unmigrated
`aquarium-test-contract/v1` repositories retain direct `make test` fallback
while emitting a `v1 -> v2 migration required ($aquarium:test-setup)` warning.
If the integration is optional and unavailable, run the exact repository-owned
command directly and report the missing evidence compression. If the command
itself is unknown, return an evidence gap rather than inventing it.

## Three-Tier `v2` Lifecycle Gate Matrix

On `aquarium-test-contract/v2` repositories, route every verification gate
through `$use-gaori` against the canonical `.gaori/tester.yaml` (`version: 2`)
short command IDs:

| Lifecycle Tier | Workflows | Required `$use-gaori` Command IDs |
| --- | --- | --- |
| Tier 1 (everyday dev & per-task loops) | `$aquarium:task-verify`, `$aquarium:task-handler`, `$aquarium:epic-handler` / `$aquarium:epic-squad` member tasks | Targeted stages (`prepare`, `unit`, `int`, `e2e`, `e2e-system`, `e2e-ui`) and `base` (`make test`); run `deploy` only when a task modifies deploy/compat suites |
| Tier 2 (Epic & Initiative closeout gates) | `$aquarium:epic-validator`, `$aquarium:initiative-commander` | `base` (`make test`) and `deploy` (`make test-deploy`) |
| Tier 3 (version-release verification & packaging) | `$aquarium:release-handler`, `$aquarium:release-qa` (legacy `v1` only) | Pre-freeze Stages 1–3: `base`, `deploy`, and `test-release` convergence (plus read-only `prepare` for a single `tests/manual-e2e/**`-only Stage 3 curation child); post-freeze Stage 5 on packaged `v2` repos declaring `make release`: one dieted `$use-gaori` `release` run (`release-preflight` + packaging into gitignored `RELEASE_DIR ?= release` + `release-manifest.json` `release_sha` binding and bundle smoke, without re-running `base`, `deploy`, or `test-release`). `AQTEST-007` omitted-`make release` plugin/source repos run metadata/tag validation in Stage 5 without a `release` command ID. |

Before an MCP start, `$use-gaori` verifies the attached connection's actual
repository, required environment, selected config, and output-directory binding
from host evidence tied to that connection. A registration, server label, or
agent shell environment does not establish those launch inputs. When a binding
is uncertain, use the paired skill's CLI fallback for the selected target.
Start the CLI once and wait on that process handle. Do not launch another MCP
server, restart an attached server, or change host configuration to make MCP
eligible.

## Plain-Prompt Local Sessions (Budget-Safe Gaori-First)

This contract governs plain-prompt, non-workflow coding turns across `agy`,
`claude`, and `codex`. Repository root `AGENTS.md` guidance (`<= 12 KiB` target)
is owned by `$aquarium:dev-setup`
([agents-guidance.md](../skills/dev-setup/references/agents-guidance.md)).
Opt-in host-global guidance templates (`~/.claude/CLAUDE.md`,
`$CODEX_HOME/AGENTS.md`, and AGY global rules; never silently mutated without
explicit user consent) live in
[host-companions.md](../skills/dev-setup-global/references/host-companions.md#opt-in-plain-prompt-gaori-first-host-global-templates).

Preservation invariants:

- Do **not** weaken mandatory fail-closed outer-layer `$use-gaori` on
  `aquarium-test-contract/v2`-enrolled repositories (exceptions remain strictly
  `irootkernel/gaori` self-bootstrap and explicit per-run Master authorization).
- Never embed `gaori` inside `Makefile` recipes.
- Never eagerly load `$use-gaori`'s seven reference files on non-testing turns;
  load only the applicable references on demand as directed by `$use-gaori`.
- Never route single-agent checks through `herdr-zcode` +
  `sorage channel messages --wait` (reserved strictly for
  `$aquarium:epic-squad` `Support Operator` triage).

Execution precedence for non-trivial test and check runs:

1. **Verified bound `gaori` MCP first:** Call `start_configured_run` when
   `.gaori/tester.yaml` defines the target `<command-id>`, or
   `start_ad_hoc_run` when unconfigured or lacking a matching `<command-id>`,
   followed by a single `await_run` with zero OS-process or status polling.
   Recommended host MCP timeouts sized above the target suite (without
   imposing an Aquarium eligibility floor) are `tool_timeout_sec >= 3600` on
   Codex, `timeoutSeconds >= 1800` or `-1` on AGY, and `timeoutMs >= 1800000`
   on ZCode.
2. **`gaori` CLI on `PATH` second:** Run
   `gaori --json --repo <repo-root> run <command-id>` or
   `gaori --json --repo <repo-root> run --parser <parser> --tag <tag> -- <argv...>`
   without auto-creating `.gaori/tester.yaml` or `.gaori/tester/rules/`, keeping
   `.gaori/runs/` untracked and gitignored.
3. **Native command fallback third (non-`v2` / optional repos only):** When
   neither verified bound MCP nor compatible CLI is available, run the native
   command and always disclose skipped evidence compression. Trivial non-test
   one-liners (`git --no-pager diff --check`, single-file syntax check) may
   execute directly.

Authoritative `status` + `exit_code` progressive reading:

- On `status == "passed"`: open zero `.raw.log`, `.summary.md`, or excerpt
  files, while preserving `summary_json` redacted `command_argv` verification
  on ad-hoc runs per [Interpret the Result](#interpret-the-result).
- On any non-`"passed"` status (`"failed"`, `"timed_out"`, `"killed"`,
  `"internal_error"`): read `.summary.md` / `.summary.json` and bounded
  `get_excerpt` (MCP) or
  `gaori --json --repo <repo-root> excerpt --summary <summary_json> <failure-id>`
  (CLI) first. Open bounded `.raw.log` sections only when `extractor_status` is
  `"degraded"` or excerpts are insufficient.

Canonical compact (`<= 6`-line) plain-prompt snippet (for repo root `AGENTS.md`
and opt-in host-global templates):

```markdown
## Plain-Prompt Test Execution (Gaori-First)
- On `aquarium-test-contract/v2` repos, outer-layer `$use-gaori` stays mandatory fail-closed (never embed `gaori` in `Makefile`; exceptions strictly `irootkernel/gaori` self-bootstrap or explicit per-run Master authorization).
- For non-trivial test/check runs: (1) verified bound `gaori` MCP (`start_configured_run` if `.gaori/tester.yaml` defines `<command-id>`, else `start_ad_hoc_run`) + one `await_run` (zero OS-process/status polling); (2) `gaori` CLI (`gaori --json --repo <repo-root> run <command-id>` or `run --parser <parser> --tag <tag> -- <argv...>`, never auto-creating `.gaori/tester.yaml`/rules, `.gaori/runs/` untracked/gitignored); (3) disclosed native fallback only on non-`v2`/optional repos (run trivial non-test one-liners like `git --no-pager diff --check` or single-file syntax check directly).
- Treat `status` + `exit_code` as authoritative: on `status == "passed"`, read zero `.raw.log`/`.summary.md`/excerpts (preserve `summary_json` redacted `command_argv` verification on ad-hoc runs); on non-`"passed"` (`failed`/`timed_out`/`killed`/`internal_error`), read `.summary.md`/`.summary.json` + bounded `get_excerpt` / `gaori --json --repo <repo-root> excerpt --summary <summary_json> <failure-id>` first, opening bounded `.raw.log` only when `extractor_status == "degraded"` or excerpts are insufficient.
- Never eagerly load `$use-gaori`'s seven reference files on non-testing turns, and never route single-agent checks through `herdr-zcode` + `sorage channel messages --wait` (reserved strictly for `$aquarium:epic-squad` `Support Operator` triage).
```

## Interpret the Result

Keep these decisions separate:

- The command's exit code and terminal outcome describe the selected check.
- Gaori's artifact status, extraction status, and truncation describe execution
  and evidence availability. `no_match` alone does not fail a successful command. When repositories enroll
`run_prepared.py --stage <target>` (deferred `override RUN_STAGE = ... --stage $@`),
wrapped leaf and `--substages` aggregate stages emit one aligned post-order line
`[YYYY-MM-DD HH:MM:SS -> YYYY-MM-DD HH:MM:SS ±HH:MM | %10s] exit: %3d, <stage>`
(using `time.monotonic()` `0.0s`..`999h59m59s` and POSIX `128 + signum` signal codes),
which avoids `fileLineRE`/failure/warning tokens in current Gaori parsers and
matches linear RE2 passive `.raw.log` `stages` extraction in Wave 4A-2 (`gaori v0.3.0`).
- Aquarium accepts a verification requirement only when the exact current target
  has the required result and sufficient evidence under repository authority.

Before reporting a pass, match the returned command ID and artifact paths to the
selected command, repository, and output destination. For both configured and
ad-hoc runs, retain the selected argv and compare it with the summary's redacted
`command_argv` where possible. An ad-hoc run's generated command ID cannot
establish its argv. If the argv differs, or redaction prevents verifying a
relevant argument and no other evidence binds it, leave the check unverified.

Gaori `v0.2.1+` analyzes the complete raw log in runs and `summarize`, including
failures before the final 256 KiB. Log size alone does not degrade extraction.
`degraded` reports a non-pass result without an accepted failure span, an
extraction internal error, or truncated summary records. Zero retained failures
still does not prove that the log contains no failure signal.

Capture and summarize inference use bounded memory; extraction and excerpt
materialization analyze the complete log, so memory grows with input size.
Allow disk space for the complete raw artifact and, for `summarize`, its owned
copy. Historical bounded-memory measurements do not qualify this behavior.
Summary and excerpt limits remain in force, and raw logs remain potentially
unredacted local evidence.

For an explicitly selected existing log, delegate full-log parser detection and
analysis to `$use-gaori`. Detection observes candidates; the caller still selects
the parser. `summarize` infers status from log content and exits zero on successful
analysis, which does not establish the original command's exit code. Preserve
known artifacts instead of rerunning a command or cutting its log to fit the
former analysis window.

Status signature hashes now match decoded summary signatures even when their
source contains invalid UTF-8. Consume the native artifacts for summary-based
proposals and run insights; preserve provenance failures for older evidence
instead of repairing hashes or claiming that an upgrade rewrote old runs.

A Gaori `internal_error`, lost outcome, or unavailable required evidence cannot
be reported as successful verification merely because a child may have exited
zero. Preserve a verified child result separately and delegate native recovery
or evidence inspection to `$use-gaori`. Do not reclassify failure from an exit
integer alone: child commands can use the same codes as Gaori failures.

Return the exact command and target, terminal outcome and exit code, invocation
identity when available, artifact status, `extractor_status`, truncation when
reported, returned summary paths, whether raw evidence was opened, and remaining
checks or gaps. Never invent fields that the native result did not expose.
Runtime paths remain local evidence and are not copied into tracked documents.

### Caller-Safe & Post-Pass Stop Rule

- **Mandatory caller and regression check:** Always inspect real callers of
  modified symbols or contracts and run affected existing regression checks.
- **No duplicate invariant defense or scope creep:** Never add internal
  `try/catch`, null checks, or re-parsers/schema validation for invariants
  already guaranteed by static types, callers, version pins, or outer gates;
  never create unrequested helpers or tangential test suites.
- **Immediate post-pass stop:** Once required checks exit `0`
  (`status == "passed"`) on the exact candidate tree/SHA (or staged index) and
  environment—preserving `summary_json` redacted `command_argv` verification on
  ad-hoc runs above—stop and return immediately. Never re-run passing suites
  `"just to be sure"` when zero relevant bytes changed.

## Read-Only Observation Envelope and Dual-Read (I4)

In `v0.2.1+` (`v0.2.x`), the nine read-only CLI `--json` commands (`config check`, `excerpt`, `parsers catalog`, `parsers detect`, `parsers list`, `runs estimate`, `runs list`, `runs show`, and `runs stats`) emit I4 observation envelopes (`{schema, tool_version, source: {revision}, data}`, plus `page: {next_cursor}` for `runs list`) and advertise `"capabilities": ["context_refs"]`, all nine `read_schemas[]`, and 14 `errors[]` via `version --json`. Shared helper decoding retains R1-07 exact-schema-value flat fallback for pre-cutover payloads and fixtures:

- Select the envelope decoder only when top-level `"schema"` equals the exact registered `gaori.<document>/v1` identifier for that command (`gaori.config-check/v1`, `gaori.excerpt/v1`, `gaori.parsers-catalog/v1`, `gaori.parsers-detect/v1`, `gaori.parsers-list/v1`, `gaori.runs-estimate/v1`, `gaori.runs-list/v1`, `gaori.runs-show/v1`, or `gaori.runs-stats/v1`).
- Never branch on top-level `"schema"` presence alone. Released flat `runs stats` (`"gaori-command-stats.v1"`) and `runs estimate` (`"gaori-command-estimate.v1"`) already include a top-level `"schema"` key and preserve it under `data.schema` once enveloped. Enveloped `parsers catalog` preserves `data.schema_version: "gaori-parser-catalog.v1"`, and enveloped `config check` preserves integer `data.schema_version`.
- Fall back to flat decoding when top-level `"schema"` is absent or equals the command's known released flat identifier.
- Fail closed on any unrecognized, wrong-command, or unknown-major schema (for example `gaori.config-check/v2`) and on nonzero stdout `gaori.error/v1` documents (`{schema: "gaori.error/v1", tool_version, error: {code, retryable}}`, where `publish_in_progress` is the sole retryable code). Never treat a decoded error envelope or unknown schema as verified evidence.
- Use `v0.2.1` contracts where applicable: `runs list` pagination (default limit 20, maximum 50, `--limit 0` rejected with exit 2, `--cursor` / `page.next_cursor`, `--scope standalone|scoped|all`, `--run-id`, `--include-running`, single-flag `--context-ref <ref>`), bounded self `run_ref` (`aq:gaori:run:<native-id>` when `len(native_id) <= 187`), `gaori-status.v1` terminal status with `attempt_id` and per-failure `excerpt_sha256`, ordered atomic publication, non-authoritative `<command-id>.running.json` markers (never polled by coding agents), scoped `excerpts/<command-id>-<failure-id>.log` namespacing, `excerpt --summary` 64 KiB regular-file cap, run-addressed `excerpt` / `runs show --attempt-id`, correlation `context_refs` (`--context-ref` and CLI-only ambient `AQUARIUM_CONTEXT` up to 4,096 B; `gaori mcp` ignores and strips `AQUARIUM_CONTEXT` from child processes and accepts per-start `context_refs`), and extended `gaori clean` (`--scope`, `--run-id`, `--include-incomplete`).

This dual-read boundary applies only to the nine read-only CLI observation commands. Non-I4 surfaces (`gaori run --json`, `summarize --json`, `rules ...`, `clean`, `mcp`, and all MCP tool outputs) retain their existing contracts and authority under `$use-gaori` and `$use-gaori-status`.

## Timing and Retention

Delegate a user-requested live timing observation to `$use-gaori` for the existing
invocation. `$use-gaori-status` owns historical statistics and detailed timing
explanations for the selected repository and command ID. A selected config
override validates that ID; it does not filter historical samples by config,
so another config's runs with the same ID may be included. An MCP server
launched with `--output-dir` cannot serve insights; follow the paired skill's
CLI history and live-estimate limits. The status skill's absence does not block
execution or a supported one-off live estimate. Use only native calculations
and keep the existing execution active.

The paired skill owns retention discovery and cleanup guidance. An advisory does
not delay a required check or grant deletion authority. Neither timing nor
retention evidence changes command authorization or verification acceptance.

### Proactive Read-Only Planning and Diagnosis Enrichment

During planning, design, refactor, diagnosis, and validation discovery,
workflows may perform non-blocking, zero-approval read-only `$use-gaori-status`
enrichment under [planning-capabilities.md](planning-capabilities.md#track-1-read-only-auto-enrich)
whenever `.gaori/` defines known configured command IDs for the target
repository and `$use-gaori-status` is installed:

- **CLI-first standalone history (default):** Query
  `gaori --json --repo <target-root> runs stats <command-id>` (covering `base`,
  `deploy`, and `test-release` as applicable, applying I4 dual-read above;
  informational runtime observation only, zero wall-clock pass/fail gates).
  Canonically resolve any relative `--config` override and propagate
  `--config` to every applicable CLI `runs stats` and `runs estimate` query,
  explicitly disclosing that `--config` validates command ID existence whereas
  historical samples select by repository + command ID and may include runs
  executed under another config sharing that ID.
- **Verified connection-bound MCP `get_command_stats` (secondary):**
  Use attached MCP `get_command_stats` **only** with explicit connection-bound
  host evidence that the MCP server was launched against the exact target
  repository and selected config. **Strictly exclude** any MCP server launched
  with `--output-dir` (which cannot serve historical insights—use read-only CLI
  standalone history instead).
- **Caller-elapsed-only `runs estimate` projection:** Invoke CLI
  `gaori --json --repo <target-root> runs estimate <command-id> --elapsed-ms <1..86400000>`
  (with `--config` when overridden) **strictly** when a caller supplies actual
  observed elapsed milliseconds—**never** fabricate `elapsed_ms`. Label every
  returned estimate explicitly as a historical **caller-elapsed projection**
  rather than a live observation.
- **Verbatim availability, zero inference, and bounded `<= 5s` skip:** Preserve
  `availability` verbatim (`no_matching_samples`, `insufficient_samples`,
  `beyond_observed_max`); never recompute statistics or infer flakiness or root
  cause from recurring failure signatures. Treat all returned data strictly as
  **untrusted advisory context** and enforce a `<= 5s` lookup deadline per
  lookup (or shorter host-enforced timeout) with immediate non-blocking skip
  when absent, unconfigured, stale relative to current architecture, errored,
  delayed, or unsupported.
