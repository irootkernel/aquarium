# Production Setup Status

The shipped [production status contract](../../plugins/aquarium/references/production-status.md) owns the user-global setup ledger, reporter, recorder, retention, and installation behavior. It lives inside the published plugin so installed setup skills can read the same authority.

Expanding the closed scoped-component vocabulary in `status_contract.py` (`COMPONENTS`, including `haeryong` and `stack-diagram`) is a **breaking** managed-runtime contract change: existing users must apply a separately approved `aquarium-status` managed runtime update via `$aquarium:dev-setup-global` before submitting setup records naming newly added scoped components to an older installed recorder. Historical ledger rows retain their original meaning and are not rewritten.
