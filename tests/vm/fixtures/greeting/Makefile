ifneq ($(wildcard .venv/bin/python),)
override PYTHON := .venv/bin/python
else
override PYTHON := python3
endif

export GIT_PAGER := cat
export GIT_TERMINAL_PROMPT := 0
export GIT_ALLOW_PROTOCOL := file
export PAGER := cat
export PIP_NO_INDEX := 1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD := 1
export PYTHONDONTWRITEBYTECODE := 1
override PYTEST_ADDOPTS :=
export PYTEST_ADDOPTS

.NOTPARALLEL:
.PHONY: test test-prepare test-unit test-int test-e2e test-deploy test-release fmt

test:
	@$(MAKE) --no-print-directory test-prepare
	@$(MAKE) --no-print-directory test-unit
	@$(MAKE) --no-print-directory test-int
	@$(MAKE) --no-print-directory test-e2e

test-prepare:
	$(PYTHON) -m ruff format --check greet.py tests
	$(PYTHON) -m ruff check --no-cache greet.py tests
	$(PYTHON) -B -c 'import ast, pathlib; ast.parse(pathlib.Path("greet.py").read_text())'

test-unit:
	$(PYTHON) -m pytest tests/unit

test-int:
	$(PYTHON) -m pytest tests/integration

test-e2e:
	$(PYTHON) -m pytest tests/e2e

test-deploy:
	@echo "not applicable: greeting fixture has no deploy-tier workload"

test-release:
	@echo "not applicable: greeting fixture has no release-tier workload"

fmt:
	$(PYTHON) -m ruff format greet.py tests
