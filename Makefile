override VENV_DIR := .venv

ifneq ($(wildcard $(VENV_DIR)/bin/python),)
override PYTHON := $(VENV_DIR)/bin/python
else
override PYTHON := python3
endif

ifneq ($(wildcard $(VENV_DIR)/bin/ruff),)
override RUFF := $(VENV_DIR)/bin/ruff
else
override RUFF := ruff
endif

override BOOTSTRAP_PYTHON := $(firstword $(wildcard /usr/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3))
override RUN_PREPARED := $(BOOTSTRAP_PYTHON) -I -B tests/run_prepared.py --repository . --

export MISE_AUTO_INSTALL := 0
export MISE_EXEC_AUTO_INSTALL := 0
export GOTOOLCHAIN := local
export RUSTUP_AUTO_INSTALL := 0
export GIT_PAGER := cat
export PAGER := cat
export PYTEST_DISABLE_PLUGIN_AUTOLOAD := 1
override PYTEST_ADDOPTS :=
export PYTEST_ADDOPTS

.PHONY: test test-requirements test-prepare test-unit test-int test-e2e test-podway-compat test-sanho-compat test-gaori-compat test-vm test-vm-host
test:
	$(MAKE) test-prepare
	$(MAKE) test-unit
	$(MAKE) test-int
	$(MAKE) test-e2e

test-requirements:
	@test -n "$(BOOTSTRAP_PYTHON)" && test -x "$(BOOTSTRAP_PYTHON)" || { echo "error: verified bootstrap python3 is unavailable outside mise shims" >&2; exit 2; }
	@test -x "$(VENV_DIR)/bin/python" || { echo "error: repository $(VENV_DIR)/bin/python is unavailable; create $(VENV_DIR) with mise-managed Python and install requirements.txt" >&2; exit 2; }
	@command -v ruby >/dev/null 2>&1 || { echo "error: Ruby is unavailable; install Ruby 3.3+ (macOS: brew install ruby)" >&2; exit 2; }
	@command -v "$(RUFF)" >/dev/null 2>&1 || { echo "error: Ruff is unavailable; run $(VENV_DIR)/bin/python -m pip install -r requirements.txt" >&2; exit 2; }
	@$(RUN_PREPARED) $(VENV_DIR)/bin/python tests/check_test_requirements.py "$(RUFF)" || { echo "error: test dependencies are unavailable or below minimum; run $(VENV_DIR)/bin/python -m pip install -r requirements.txt" >&2; exit 2; }

test-prepare: test-requirements
	$(RUN_PREPARED) $(RUFF) format plugins tests
	$(RUN_PREPARED) $(RUFF) check plugins tests
	$(RUN_PREPARED) $(PYTHON) -B plugins/aquarium/tools/aquarium-status/plugin_manifest.py plugins/aquarium >/dev/null
	$(RUN_PREPARED) ruby -c tests/validate.rb
	$(RUN_PREPARED) ruby tests/validate.rb
	$(RUN_PREPARED) git --no-pager diff --check

test-unit: test-requirements
	$(RUN_PREPARED) $(PYTHON) -m pytest tests/unit

test-int: test-requirements
	$(RUN_PREPARED) $(PYTHON) -m pytest tests/test_aquarium_status_integration.py tests/test_inspect_docs.py tests/test_inspect_global_tools.py tests/test_inspect_testing.py tests/test_vm_profiles.py
	$(RUN_PREPARED) $(PYTHON) -m unittest tests/test_inspect_tools.py tests/test_task_commit_gate.py tests/test_normalize_manifest.py

test-e2e: test-requirements
	$(RUN_PREPARED) $(PYTHON) -m pytest tests/e2e

test-podway-compat: test-requirements
	PODWAY_BIN="$(PODWAY_BIN)" $(RUN_PREPARED) $(PYTHON) tests/verify_podway_compatibility.py

test-gaori-compat: test-requirements
	GAORI_BIN="$(GAORI_BIN)" $(RUN_PREPARED) $(PYTHON) tests/verify_gaori_compatibility.py

test-sanho-compat: test-requirements
	SANHO_BIN="$(SANHO_BIN)" $(RUN_PREPARED) $(PYTHON) tests/verify_sanho_compatibility.py

test-vm:
	$(PYTHON) -B tests/vm/run_acceptance.py run

test-vm-host:
	HAEPARI="$(HAEPARI)" AQUARIUM_VM_RESOURCE="$(RESOURCE)" AQUARIUM_VM_MODE="$(MODE)" \
	AQUARIUM_VM_SUITE="$(SUITE)" AQUARIUM_VM_RUN_DIR="$(RUN_DIR)" \
	AQUARIUM_VM_GUEST_CONTEXT="$(GUEST_CONTEXT)" $(PYTHON) -B tests/vm/host_wrapper.py
