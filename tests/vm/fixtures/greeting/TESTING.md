# Testing

## Contract

- Contract: `aquarium-test-contract/v2`
- Profile: `make`

## Canonical Commands

Use `make test` for the complete serial gate (`test-prepare`, `test-unit`,
`test-int`, `test-e2e`), `make test-deploy` and `make test-release` for the
higher verification tiers, and `make fmt` for authoring-only formatting.

## Stage Mapping

| Stage | Checks |
| --- | --- |
| test-prepare | Read-only Ruff format check, Ruff lint, and AST parse check. |
| test-unit | Run native pytest greeting-function tests (`tests/unit`). |
| test-int | Run native pytest CLI subprocess tests (`tests/integration`). |
| test-e2e | Invoke the CLI help interface through native pytest (`tests/e2e`). |
| test-deploy | `not applicable` (`AQTEST-007`): single-script fixture has no cross-binary, race, or release-mode deploy workload beyond `make test`. |
| test-release | `not applicable` (`AQTEST-007`): single-script fixture has no soak/scale, live online advisory, or release-only matrix. |
| release | Omitted (`AQTEST-007`): fixture publishes no distributable binary, archive, or package. |

## Test Frameworks

Python unit, integration and E2E tests use native pytest. `requirements.txt`
declares pytest and Ruff; install them before the gate. Make uses
`.venv/bin/python` when available and otherwise `python3`, exports
`NO_NETWORK_ENV` (`PIP_NO_INDEX=1`, `GIT_TERMINAL_PROMPT=0`,
`GIT_ALLOW_PROTOCOL=file`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`), and clears
`PYTEST_ADDOPTS`. Dependency installation is outside test targets.

## Gaori Mapping

Tracked `.gaori/tester.yaml` (`version: 2`) wraps the seven canonical short
command IDs (`full`, `prepare`, `unit`, `int`, `e2e`, `deploy`, `test-release`)
with `generic` for aggregate/prepare/deploy/test-release and `pytest` for
`unit`, `int`, and `e2e`.

## E2E Environment

The production artifact is `greet.py`. Tests invoke it locally through the
selected Python interpreter, without services, credentials, network access, or
external resources.

## Language Diagnostics

Read-only Ruff format check, Ruff lint, Python AST parsing, and pytest import
failures stop their stage. `.NOTPARALLEL:` and zero-prerequisite recursive
aggregates enforce strict stage order.

## Legacy Waivers

None.
