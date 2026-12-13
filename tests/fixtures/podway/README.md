# Historical Podway input

`generation-13-populated.sql` is the frozen legacy Store dump shipped by Podway
v0.2.14 at `tests/fixtures/storage/daemon-era-v2dfc/generation-13-populated.sql`.
Its SHA-256 is `5ddef98c1d92a88eb16ed3ef83fd3fbfb808280203fcbbdb75d8254429c617f3`.
Its original producer commit is `6e771f265391309733d9aef796056bcabac7f047`.
It contains a current session, a completed job and a delegation receipt. The
compatibility helper materializes it only in its disposable fixture to check
unchanged legacy refusal and an explicitly scoped destructive reset. This is
rejected historical input, not current DDL or a production conversion path.

`generation-15-populated.sql` restores a populated Store 15 with one prepared
`small-change-v2` session. The producer was official Apple Silicon Podway
v0.2.17 at `31cbd110573271ea3376cb07eb961f3dc257a05d`, binary SHA-256
`c9923c6c1fee8c31e595c8163863051ebc5d62ae651c3a947b8662cd3aa927a7` and
contract manifest `sha256:f5e56e344a79022766fb69af7991c60d57e7793495b2599c1c3d3ef296309100`.
The SQL SHA-256 is `2f278911018c334bb777a2b25c1b521ae8fb38ea2314348d4dde8e5756d995cb`.

In a physical disposable Git directory under `/tmp`, using a hash-verified copy
of that executable and isolated `HOME`, `TMPDIR` and Git configuration, the
generation commands were:

```sh
git init -q
podway --worktree "$fixture_root" --contract-generation 2 --json init --idempotency-key init
podway --worktree "$fixture_root" --contract-generation 2 --json start \
  --preset small-change-v2 --task 'Aquarium TASK-239 Store 15 fixture' --idempotency-key start
```

After both Podway commands exited, Python's `sqlite3` ran
`PRAGMA wal_checkpoint(TRUNCATE)` and exported `Connection.iterdump()` in its
stable table and row order. The export prepends `PRAGMA user_version=15`, drops
mutation outcome, operational journal and journal sequence rows, replaces UUIDs
by order of first appearance with `00000000-0000-4000-8000-` plus a twelve-digit
counter, sets state/session/writer timestamps to `1700000000000`, and replaces
the two Git fingerprints with zero digests and the bound root with the encoded
synthetic path `/fixture`. The original Procedure snapshot and writer manifest
stay intact. Independent SQLite restores verify `integrity_check`,
`foreign_key_check`, generation, and the prepared session.

Qualification materializes an independent database for v0.2.17 and four
synthetic v0.2.13–v0.2.16 cases that change only the writer-manifest digest,
synthetic Store 16 (`v0.2.18`, `v0.2.19`) and Store 17 databases refused as
`LEGACY_RUNTIME_STATE_UNSUPPORTED` (`v4` details, exit `5`), and a synthetic
Store 18 database with the `v0.2.19` writer-manifest digest refused as
`WORKSPACE_CONTRACT_MISMATCH`. Each refused case must keep its original bytes
and inodes intact with no SHM file before or after refusal. The installed
upgrade and skill functionality need separate UTM verification.


`agent-interaction-v3.yaml` and `agent-interaction-default-v3.yaml` exercise
scoped recording, a Group return and Base goal assessment in disposable workspaces.
`delegated-example-v3.yaml` and `delegated-example-default-v3.yaml` exercise
package, acceptance, receipt and return with a synthetic reviewer. The Role digest
is the SHA-256 of the following line including its final newline:

```text
Review only the scoped synthetic input. Return the exact review result. Perform no external actions.
```
