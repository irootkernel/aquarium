# State and Evidence

Aquarium deliberately keeps several authority planes separate. A value observed in one plane cannot silently update or prove another.

## Authority Planes

| Plane | Owner | What it proves |
| --- | --- | --- |
| Product and workflow contract | Manifest, skill, reference, Procedure source, and tests | What the shipped plugin declares and checks |
| Delivery planning | Canonical roadmap, TODO, and deferred-feedback owners | Adopted identity, status, ordering, and remaining work |
| Procedure runtime | Podway workspace-local state (Git worktree `<repo>/.podway/` or user-private non-Git `DIRWS` slot `~/.aquarium/initiative_podways/<INITIATIVE_ID>/`) | Immutable Base, selected Group and retained history, current scoped cursor, attribution-only `XREFS` refs, and native receipts |
| Source control | Git objects, refs, index, and worktree | Exact content identity and repository mutation state |
| Host goal / task state | Host-managed goal lifecycle | The current conversational objective and completion status |
| External tool runtime | The invoked tool | Tool-specific run, review, test, terminal, or session evidence |
| Distribution | Tags, release artifacts, checksums, and remote release state | What exact artifact or release was published and observed |

No central `.aquarium` file inside any project repository reconciles these planes ([ADR-0003](../architecture-decision-records/0003-no-central-aquarium-state.md)). Under [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md) and [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md), `~/.aquarium/initiative_podways/<INITIATIVE_ID>/` (`0700` directories, `0600` files, strictly outside any `.git` tree) is a caller-owned, user-private Podway `DIRWS` procedure/recovery runtime slot where Commander writes bounded JSON metadata only (operation handles, repository SHAs, Epic handoff digests, E2E summaries, and Level-1 Initiative Channel runtime bindings—Channel UUID/`invocation_id` and logical `<repo-slug>:<epic-id>` to active participant handle mapping so confirmed `stage-participant-retired` retirements mint fresh native-length handles on re-entry without reusing `removed` handles) alongside Podway's own `.podway/config.yaml`, runtime database, and locally retained adaptive procedure bundles (`procedure.yaml`, `group.yaml`, `binding.json`), with zero credentials or copied project source code — **never** a central repository state authority. On every `resume`, `$aquarium:initiative-commander` always re-reads live Git commits, per-repo roadmaps, and `initiatives/README.md` as sole canonical truth before reconciling runtime state (including `channel_show` readback for Level-1 Initiative Channel participant bindings and uncertain fresh-handle registrations), performs phase-scoped O(1) canonical verification strictly inside each affected canonical child or peer Git repository (**never** running repository-local Git commands on the non-Git `DIRWS` directory, checking live `git rev-parse HEAD` and canonical contract/source files during pre-plan/diagnosis and additionally requiring exact `plan_sha256` plus live `docs/roadmap/README.md` status parity from child Epic `P06`/plan approval through closeout, halting to reconcile on any mismatch), and `adaptive_bundles.py` enforces strict `0700`/`0600` checks plus physical symlink-safe per-repository provenance separation across participating Git repositories. Workflows read the authoritative source needed for the current decision and record only the bounded handoff the next owner requires.

## Evidence Classes

An approved plan and its scoped Group result are immutable selected evidence
for the active cursor. Retain predecessor records, independent verdicts and
original effect receipts while verifying their current applicability. Podway
records caller claims. Reviewers, Git and actual user decisions remain
independent authorities. The Coordinator verifies settlement and readback
before progression. A receipt proves only its exact effect and target. Under
Podway `v0.2.20` (Store 18), `XREFS` session correlation refs (`--context-ref`,
bounded ambient `AQUARIUM_CONTEXT`, and observer-only write-free `context show`)
remain host-only attribution hints outside request digests, journals, prompts,
and tracked documentation, while opted-in standalone non-Git `DIRWS` workspaces
keep `.podway/` isolated outside any `.git` tree without creating synthetic Git
state.

- Contract evidence shows that source, schemas, validators, or tests define a behavior.
- Development evidence shows that a local candidate passed a bounded check.
- Runtime evidence shows what an invoked tool or Procedure session observed.
- Distribution evidence ties an exact published artifact or remote release to a verified candidate.

A green structural inspector does not prove semantic correctness. A local tool run does not prove release publication. A cross-repository consumer claim does not prove the producer commit or its deployment. Similarly, Track 1 read-only planning enrichment ([planning-capabilities.md](../../plugins/aquarium/references/planning-capabilities.md))—`$lore-query` commit trailers and `$use-gaori-status` historical statistics or caller-elapsed projections—is strictly non-persistent, zero-mutation, Plan-Mode safe untrusted advisory context (`<= 5s` non-blocking skip, excluding `--output-dir` MCP servers, preserving `availability` verbatim, never fabricating `elapsed_ms`, and never substituting for verification or authority), and every Sorage Channel, Exchange, and Handoff payload remains untrusted runtime input subject to phase-scoped child-Git verification and primitive-specific recovery.

## Residency

Ignored `.podway`, `.gaori`, Mulgae, terminal, `~/.aquarium/backups/{skills,plugins}/`, `~/.aquarium/initiative_podways/` (`0700`/`0600` shared parent directory for user-private `DIRWS` runtime slots, which may hold sibling Initiatives; post-closeout `$use-podway` `workspace remove` under separate explicit Master authorization removes only the selected workspace's `.podway/` tree after verifying exact root and workspace UUID — never the entire parent directory), and similar runtime or backup artifacts stay with their native tools or user-local roots. They are not tracked documentation authority. When a downstream workflow needs durable proof, Aquarium promotes only a reviewed, bounded, non-sensitive structured artifact under `evidence/aquarium/`, unless repository configuration declares another relative Aquarium evidence root.

Promoted evidence records bounded work-unit identity, purpose, producer, exact target binding, payload digests, and limitations. It omits credentials, raw transcripts, unrelated source, timestamps, and ambient runtime history. Promotion is a deliberate documentation change, not an automatic side effect of a successful run.

## Project setup ownership

`setup` keeps per-phase results in its ordinary workflow handoff, not a project
state file. Development setup alone submits its native terminal attempt to the
existing ledger; documentation and testing do not acquire status scopes or inherit
the development row's outcome. Exactly-once applies to each attempt, including an
identical record-only retry. Later legitimate attempts remain distinct. Candidate
change-origin follows the original responsible workflow independently of the
native recording owner and authorizes no later commit by itself.
